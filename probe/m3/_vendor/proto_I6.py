# Vendored verbatim from pw-server r3/I6/final/proto_I6.py (sha256 30f90e5d22bfa6df6953c577bf159688ce71709c0c203cb6793f03bf1d17d8e8),
# the I6 prototype recognizer (oracle for the production port, METHOD_V3 §2.5 prompt-hash gate). Do not edit: the
# probe engine must reproduce the prototype exactly. Only this three-line provenance header was added.
"""I6 final-design prototype: name-free roles, joint conflict-resolved recognition, stage hierarchy.

Read-only on the dev sources. It implements the MVP algorithms of refine-logs/round3/I6_design.md so that the
design's claims can be checked on the benchmark inputs before any tracked file is changed.

Fixed inference order (single pass, every step reads only the outputs of earlier steps, so it terminates):
  R  rails      topological supply/ground inference (SPICE node '0' is the only name used)
  M  mirrors    shared control + source net with a diode-connected reference (under R)
  P  seeds      diff-pair / cross-coupled seed candidates per common node (under R; same-node mirror outputs excluded)
  T  trees      per-seed isolated symmetry propagation -> derived pairs + net-mirror maps
  S  selection  CP-SAT weighted set packing: device-disjoint, map-compatible, child <= parent
  K  composites pair / multi-pair / latch / bank per common node; margins (uncalibrated) as confidence
  C  control    bias / signal_in / control roles of undriven gate nets, derived from accepted structures
  H  stages     channel-connected components, bias-generator merge, stage DAG, stage roles, feedback overlay
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

import networkx as nx
from ortools.sat.python import cp_model

MOS = ("nmos", "pmos")
BJT = ("npn", "pnp")
TR = MOS + BJT
SYM2T = ("res", "cap", "ind")
SCALE = 100            # integer weights for CP-SAT
DELTA_BANK = 0.5       # margin below which a k-way node with a competing device set becomes a bank (fixed a priori)


def ctrl(d):
    return d.pins.get("g") if d.kind in MOS else d.pins.get("b") if d.kind in BJT else None


def src(d):
    return d.pins.get("s") if d.kind in MOS else d.pins.get("e") if d.kind in BJT else None


def drn(d):
    return d.pins.get("d") if d.kind in MOS else d.pins.get("c") if d.kind in BJT else None


def side_of(d):
    return "P" if d.kind in ("pmos", "pnp") else "N" if d.kind in ("nmos", "npn") else None


def term_class(d, r):
    """g (senses the net), Ps/Pb/Pd, Ns/Nb/Nd (transistor terminals by polarity), R (two-terminal element)."""
    k = d.kind
    if k in MOS:
        if r == "g":
            return "g"
        return side_of(d) + r
    if k in BJT:
        if r == "b":
            return "g"
        return side_of(d) + ("s" if r == "e" else "d")
    if k in ("vcvs", "vccs") and r in ("cp", "cn"):
        return "g"
    if k == "subckt":
        return "X"
    return "R"


def conns_of(c):
    cn = defaultdict(list)
    for d in c.devices:
        for r, n in d.pins.items():
            cn[n].append((d, r))
    return cn


def other_end(d, r):
    ps = list(d.pins.items())
    if len(ps) != 2:
        return None
    return ps[1][1] if ps[0][0] == r else ps[0][1]


# ----------------------------------------------------------------------------------------------------------- R
@dataclass
class RailInfo:
    supply: set
    ground: set
    evidence: dict = field(default_factory=dict)      # net -> (side, score, strong)
    rejected: dict = field(default_factory=dict)      # net -> reason (only nets with some rail evidence)
    ambiguous: dict = field(default_factory=dict)     # net -> description (switched local supply vs tail, ...)


def infer_rails(c, named_ground=("0",), named_supply=(), exclude=()):
    """Rules (fixed order; side S in {P (supply), N (ground)}; 'opp' the other side):
       R0 body   : a net that only ties bulks is a body/well net (not a rail; drawn as an ordinary named net)
       R1 well   : >=2 S-bulks of devices whose channel is elsewhere (or 1 + an S-source), no S-drain  -> rail (gates allowed)
       R2 source : ideal V source to a known rail, no gate                                               -> rail
       R3 multi  : no gate, no S-drain, no opp source/bulk, no R/L/I element to a same-side rail (tail test),
                   >=2 distinct devices with an S-source/bulk (or >=3 incl. opp-drains: followers)      -> rail
       R4 hub    : (fallback, only if that side has no rail yet) >=3 R/L/I terminals and nothing else; side by
                   the far ends (Nd/Ps -> supply, Ns/Pd -> ground)                                       -> rail
       Ambiguity : a non-rail net fed by exactly one S-channel device from a rail, carrying >=2 S-sources incl. a
                   diode reference -> recorded as 'switched local supply vs tail' (never silently a rail)."""
    cn = conns_of(c)
    gnd = {n for n in named_ground if n in cn}
    sup = {n for n in named_supply if n in cn}
    info = RailInfo(set(sup), set(gnd))
    info.body = set()
    # exclude (round 7, n2s): nets never inferred as rails (output ports - a rail is never a circuit's output)
    nets = [n for n in cn if n not in sup and n not in gnd and n not in set(exclude)]
    cnts = {n: Counter(term_class(d, r) for d, r in cn[n]) for n in cn}

    def anchors(side):
        return info.supply if side == "P" else info.ground

    def excl(n, side):
        cnt = cnts[n]
        opp = "N" if side == "P" else "P"
        return bool(cnt[opp + "b"] or cnt[opp + "s"] or cnt["X"])

    def dominant(n, side):
        """overwhelming same-side tie evidence tolerates a few odd terminals (rail-tied gates, a PMOS diode to VSS)"""
        cnt = cnts[n]
        opp = "N" if side == "P" else "P"
        own = cnt[side + "s"] + cnt[side + "b"]
        odd = cnt["g"] + cnt[opp + "s"] + cnt[opp + "b"] + cnt[side + "d"]
        return cnt[side + "s"] >= 4 and 4 * odd <= own and not cnt["X"]

    def r1(n, side):
        cnt = cnts[n]
        foreign = sum(1 for d, r in cn[n] if term_class(d, r) == side + "b" and src(d) != n and drn(d) != n)
        ok = (foreign >= 2 or (foreign >= 1 and cnt[side + "s"] >= 1)) and not cnt[side + "d"] and not excl(n, side)
        return ok or (foreign >= 2 and dominant(n, side))

    def r2(n, side):
        cnt = cnts[n]
        if cnt["g"] or excl(n, side) or cnt[side + "d"]:
            return False
        vs = [d for d, r in cn[n] if d.kind == "vsrc" and other_end(d, r) in (info.supply | info.ground)
              and not re.search(r"\b(sine?|pulse|pwl|ac|exp|sffm)\b", str(d.params.get("value", "")), re.I)]
        if not vs or len(cn[n]) - len(vs) < 2:          # DC source feeding >= 2 element terminals
            return False
        has_pol = cnt["Ps"] + cnt["Pb"] + cnt["Ns"] + cnt["Nb"]
        return bool(cnt[side + "s"] + cnt[side + "b"]) or (not has_pol and side == "P")

    def tail_test(n, side, extra=()):
        return any(d.kind in ("res", "ind", "isrc") and other_end(d, r) in (anchors(side) | set(extra)) for d, r in cn[n])

    def r3(n, side, extra=()):
        cnt = cnts[n]
        opp = "N" if side == "P" else "P"
        if cnt[side + "d"] or tail_test(n, side, extra):        # a same-side drain/collector always means 'fed': tail
            return 0
        if (cnt["g"] or excl(n, side)) and not dominant(n, side):
            return 0
        own = {d.name for d, r in cn[n] if term_class(d, r) in (side + "s", side + "b")}
        tied = {d.name for d in c.devices if d.kind in MOS and side_of(d) == side and src(d) == n and d.pins.get("b") == n}
        fol = {d.name for d, r in cn[n] if term_class(d, r) == opp + "d"}
        if fol and len(own) <= 3 and not dominant(n, side):   # opposite drain + few sources: externally fed node
            return 0
        # >= 2 devices with source AND bulk on the net, or >= 3 devices (sources/bulks/follower drains)
        return len(own) if len(tied) >= 2 else (len(own | fol) if len(own | fol) >= 3 else 0)

    while True:                       # monotone fixpoint (R2 only gains from new anchors): order-independent
        new = {}
        for n in nets:
            if n in info.supply or n in info.ground:
                continue
            for side in ("P", "N"):
                if r1(n, side) or r2(n, side):
                    new[n] = (side, "R1" if r1(n, side) else "R2")
                    break
        if not new:
            break
        for n, (side, rule) in new.items():
            anchors(side).add(n)
            info.evidence[n] = (side, rule)
    cand = {}
    for n in nets:
        if n in info.supply or n in info.ground:
            continue
        for side in ("P", "N"):
            k = r3(n, side)
            if k:
                cand[n] = (side, k)
    for n, (side, k) in cand.items():
        stronger = {m for m, (s2, k2) in cand.items() if s2 == side and k2 > k}
        if r3(n, side, stronger):
            anchors(side).add(n)
            info.evidence[n] = (side, "R3")
        else:
            info.rejected[n] = "R3 tail test against a stronger candidate"
    for side in ("P", "N"):
        if anchors(side):
            continue
        hubs = []
        for n in nets:
            if n in info.supply or n in info.ground:
                continue
            cnt = cnts[n]
            opp = "N" if side == "P" else "P"
            if set(cnt) - {"R", opp + "d"} or cnt["R"] + cnt[opp + "d"] < 3:
                continue
            ends = [other_end(d, r) for d, r in cn[n] if d.kind in ("res", "ind", "isrc")]
            far = Counter(term_class(d2, r2) for e in ends if e is not None for d2, r2 in cn[e])
            up, dn = far["Nd"] + far["Ps"] + 2 * cnt["Nd"], far["Ns"] + far["Pd"] + 2 * cnt["Pd"]
            if (side == "P" and up > dn) or (side == "N" and dn > up):
                if not tail_test(n, side):
                    hubs.append(n)
        for n in hubs:                # all qualifying hubs at once: no dependence on net order
            anchors(side).add(n)
            info.evidence[n] = (side, "R4")
    rails = info.supply | info.ground
    for n in nets:
        if n in rails:
            continue
        for side in ("P", "N"):
            cnt = cnts[n]
            feeders = [d for d, r in cn[n] if term_class(d, r) == side + "d"]
            if cnt["g"] or len(feeders) != 1 or cnt[side + "s"] < 2:
                continue
            f = feeders[0]
            if src(f) not in rails:
                continue
            ref = [d for d, r in cn[n] if r in ("s", "e") and d.kind in TR and ctrl(d) == drn(d)]
            if ref:
                info.ambiguous[n] = (f"{side}: fed by {f.name} (source on rail {src(f)}, gate {ctrl(f)}), carries "
                                     f"{cnt[side + 's']} sources incl. diode {ref[0].name}: switched local supply vs tail")
    return info

# ----------------------------------------------------------------------------------------------------------- WL
def wl_keys(c, rails):
    G = nx.Graph()
    for d in c.devices:
        diode = d.kind in TR and ctrl(d) == drn(d)
        G.add_node(("d", d.name), l=d.kind + ("D" if diode else ""))
        for r, n in d.pins.items():
            if ("n", n) not in G:
                G.add_node(("n", n), l="S" if n in rails.supply else "G" if n in rails.ground else "N")
            rr = "t" if d.kind in SYM2T else r
            e = (("d", d.name), ("n", n))
            if G.has_edge(*e):
                G.edges[e]["r"] = "".join(sorted(G.edges[e]["r"] + rr))
            else:
                G.add_edge(*e, r=rr)
    h = nx.weisfeiler_lehman_subgraph_hashes(G, edge_attr="r", node_attr="l", iterations=4, digest_size=8)
    dk = {k[1]: v[-1] for k, v in h.items() if k[0] == "d"}
    nk = {k[1]: v[-1] for k, v in h.items() if k[0] == "n"}
    return dk, nk


# ----------------------------------------------------------------------------------------------------------- M
def find_mirrors(c, rails):
    rl = rails.supply | rails.ground
    groups = defaultdict(list)
    for d in c.devices:
        if d.kind in TR and ctrl(d) not in rl:
            groups[(d.kind, ctrl(d), src(d))].append(d)
    out = []
    for (kind, g, s), ds in groups.items():
        if len(ds) >= 2:
            diode = [d for d in ds if drn(d) == g]
            if diode:
                out.append({"devices": sorted(d.name for d in ds), "gate": g, "source": s, "ref": diode[0].name})
    return out


# ----------------------------------------------------------------------------------------------------------- P/T
@dataclass
class Cand:
    key: tuple                  # sorted device pair
    kind: str                   # diff | cc | derived
    node: str | None            # common node for seeds
    entries: list               # [(u, v)] mirrored net correspondences (both directions added in the map)
    weight: float = 0.0
    parents: set = field(default_factory=set)
    features: dict = field(default_factory=dict)
    x: object = None
    status: str = "rejected"
    margin: float = 0.0
    reason: str = ""


def seeds_and_trees(c, rails, mirrors, dk, nk, extend=True):
    by = {d.name: d for d in c.devices}
    cn = conns_of(c)
    rl = rails.supply | rails.ground
    mirror_out = {(m["source"], x) for m in mirrors for x in m["devices"]}
    diode_gate = {ctrl(d) for d in c.devices if d.kind in TR and ctrl(d) == drn(d)}

    def drive_class(n):
        return any(term_class(d, r) not in ("g",) for d, r in cn[n])          # driven by some element

    def canon(names):
        return tuple(sorted(names, key=lambda x: (dk[x], x)))

    trans = sorted((d for d in c.devices if d.kind in TR), key=lambda d: (dk[d.name], d.name))
    by_node = defaultdict(list)
    for d in trans:
        s = src(d)
        if s not in rl or True:
            by_node[s].append(d)
    seeds = {}
    node_devs = {}
    for s, ds in by_node.items():
        for i, a in enumerate(ds):
            for b in ds[i + 1:]:
                if a.kind != b.kind:
                    continue
                # round 7 (generality, NSX diagnosis cause 2): a channel-free MOS (drain = source on a non-rail net: a MOS
                # capacitor or charge-injection dummy) carries no current and is never half of a diff or cc seed;
                # rail-tied dummies keep their handling
                if any(d.kind in MOS and drn(d) == src(d) and drn(d) not in rl for d in (a, b)):
                    continue
                cc = ctrl(a) == drn(b) and ctrl(b) == drn(a)
                if not cc:
                    if s in rl:
                        continue
                    if ctrl(a) == ctrl(b) or drn(a) == drn(b) or ctrl(a) == drn(a) or ctrl(b) == drn(b):
                        continue
                    if any(_off(d, rails) for d in (a, b)):      # gate tied to the rail that switches it off
                        continue
                    if (s, a.name) in mirror_out or (s, b.name) in mirror_out:
                        continue
                key = canon((a.name, b.name))
                f = {}
                w = 2.5 if cc else 2.0
                tail_el = [d for d, r in cn[s] if d.name not in (a.name, b.name) and
                           ((d.kind in TR and r in ("d", "c")) or
                            (d.kind in ("res", "isrc", "ind") and other_end(d, r) in rl))]
                if not cc:
                    f["tail_element"] = bool(tail_el)
                    w += 1.0 if tail_el else 0.0
                    ga, gb = ctrl(a), ctrl(b)
                    f["gate_bias_like"] = (ga in diode_gate) + (gb in diode_gate)
                    w -= 1.5 * f["gate_bias_like"]
                    f["gate_drive_homog"] = drive_class(ga) == drive_class(gb)
                    w += 0.5 if f["gate_drive_homog"] else 0.0
                pa, pb = by[key[0]].params, by[key[1]].params
                geo = [k for k in ("w", "l", "m", "nf") if k in pa or k in pb]
                if geo or (by[key[0]].model and by[key[1]].model and by[key[0]].model != by[key[1]].model):
                    same = all(pa.get(k) == pb.get(k) for k in geo) and by[key[0]].model == by[key[1]].model
                    f["params_match"] = same
                    w += 1.0 if same else -2.0
                ents = [(a.pins[r], b.pins[r]) for r in a.pins if a.pins[r] != b.pins.get(r)]
                seeds[key] = Cand(key, "cc" if cc else "diff", s, ents, w, set(), f)
                node_devs.setdefault(s, set()).update(key)
    # per-seed isolated propagation trees
    derived = {}
    order = trans + sorted((d for d in c.devices if d.kind not in TR and d.kind != "subckt"),
                           key=lambda d: (dk[d.name], d.name))
    for sk, sd in seeds.items():
        net_pair = {}
        for u, v in sd.entries:
            net_pair.setdefault(u, v)
            net_pair.setdefault(v, u)
        in_pair = set(sk)
        frontier = [sk]
        while frontier:
            a, b = frontier.pop(0)
            da, db = by[a], by[b]
            touched = [da.pins[r] for r in da.pins if db.pins.get(r) is not None and da.pins[r] != db.pins.get(r)]
            if da.kind in SYM2T:
                touched = [n for n in set(da.pins.values()) ^ set(db.pins.values())]
            for na in touched:
                if na in rl:
                    continue
                xs = [x for x in order if x.name not in in_pair and na in x.pins.values()]
                for x in xs:
                    if x.name in in_pair:
                        continue
                    for y in order:
                        if y.name in in_pair or y.name == x.name or y.kind != x.kind:
                            continue
                        ents = _match(x, y, net_pair, rl, extend)
                        if ents is None:
                            continue
                        q = canon((x.name, y.name))
                        for u, v in ents:
                            net_pair.setdefault(u, v)
                            net_pair.setdefault(v, u)
                        in_pair.update(q)
                        frontier.append(q)
                        if q in seeds:
                            seeds[sk].features.setdefault("tree_reaches_seed", []).append(q)   # evidence only
                        else:
                            dc = derived.setdefault(q, Cand(q, "derived", None, ents, 0.5 if x.kind in TR else 0.3))
                            dc.parents.add(sk)
                        break
    return seeds, derived, node_devs


def _off(d, rails):
    g = ctrl(d)
    return (d.kind in ("nmos", "npn") and g in rails.ground) or (d.kind in ("pmos", "pnp") and g in rails.supply)


def _match(x, y, net_pair, rl, extend):
    orients = [{r: r for r in x.pins}]
    if x.kind in SYM2T:
        orients.append({"p": "n", "n": "p"})
    for om in orients:
        ok, mir, fresh, ents = True, 0, [], []
        for r, u in x.pins.items():
            v = y.pins.get(om[r])
            if v is None:
                ok = False
                break
            if u == v:
                continue
            if net_pair.get(u) == v:
                mir += 1
                ents.append((u, v))
                continue
            if extend and u not in net_pair and v not in net_pair and u not in rl and v not in rl:
                fresh.append((u, v))
                continue
            ok = False
            break
        if ok and mir and len(fresh) <= 1:
            return ents + fresh
    return None


# ----------------------------------------------------------------------------------------------------------- S
BETA_AGREE = 1.0       # reward: two selected candidates share a consistent mirrored-net correspondence (same axis)
GAMMA_CONFLICT = 0.0   # no penalty across axes: different stages may legitimately map one net differently (HIER)


def select(seeds, derived, workers=1):
    """Weighted set packing. Hard: each device in <= 1 selected pair; a derived pair needs a selected parent seed.
    Soft: +BETA per consistent shared correspondence, -GAMMA per conflicting one (between non parent/child candidates)."""
    cands = list(seeds.values()) + list(derived.values())
    m = cp_model.CpModel()
    for i, k in enumerate(cands):
        k.x = m.NewBoolVar(f"x{i}")
    for k in derived.values():
        ps = [seeds[p].x for p in k.parents if p in seeds]
        if ps:
            m.Add(k.x <= sum(ps))
        else:
            m.Add(k.x == 0)
    by_dev = defaultdict(list)
    for k in cands:
        for d in k.key:
            by_dev[d].append(k)
    for ks in by_dev.values():
        if len(ks) > 1:
            m.Add(sum(k.x for k in ks) <= 1)
    img = defaultdict(lambda: defaultdict(list))
    for k in cands:
        for u, v in k.entries:
            img[u][v].append(k)
            img[v][u].append(k)

    def related(p, q):
        return p.key in q.parents or q.key in p.parents or bool(p.parents & q.parents) and p.kind == q.kind == "derived"
    agree, clash = set(), set()
    for u, ims in img.items():
        vs = list(ims)
        for v in vs:
            ks = ims[v]
            for i in range(len(ks)):
                for j in range(i + 1, len(ks)):
                    p, q = ks[i], ks[j]
                    if p is not q and not related(p, q) and not (set(p.key) & set(q.key)):
                        agree.add((min(id(p), id(q)), max(id(p), id(q))))
        for i in range(len(vs)):
            for j in range(i + 1, len(vs)):
                for p in ims[vs[i]]:
                    for q in ims[vs[j]]:
                        if p is not q and not (set(p.key) & set(q.key)):
                            clash.add((min(id(p), id(q)), max(id(p), id(q))))
    agree -= clash
    pid = {id(k): k for k in cands}
    terms = [int(round(SCALE * k.weight)) * k.x for k in cands]
    for a, b in agree:
        y = m.NewBoolVar("")
        m.Add(y <= pid[a].x)
        m.Add(y <= pid[b].x)
        terms.append(int(SCALE * BETA_AGREE) * y)
    hard = 0
    for a, b in clash:
        p, q = pid[a], pid[b]
        if p.node is not None and p.node == q.node:          # coaxial by construction: one axis, one mirror map
            m.Add(p.x + q.x <= 1)
            hard += 1
        elif GAMMA_CONFLICT:
            z = m.NewBoolVar("")
            m.Add(z >= p.x + q.x - 1)
            terms.append(-int(SCALE * GAMMA_CONFLICT) * z)
    m.Maximize(sum(terms))

    def solve(fix=None):
        m.ClearAssumptions()
        if fix is not None:
            k, val = fix
            m.AddAssumptions([k.x if val else k.x.Not()])
        s = cp_model.CpSolver()
        s.parameters.num_workers = workers
        s.parameters.random_seed = 0
        st = s.Solve(m)
        val = s.ObjectiveValue() if st in (cp_model.OPTIMAL, cp_model.FEASIBLE) else None
        sol = {id(k): s.Value(k.x) for k in cands} if val is not None else None
        m.ClearAssumptions()
        return val, sol

    best, sol = solve()
    for k in cands:
        k.status = "accepted" if sol[id(k)] else "rejected"
    alt = {}
    for k in seeds.values():
        v2, sol2 = solve((k, 0 if k.status == "accepted" else 1))
        k.margin = (best - v2) / SCALE if v2 is not None else math.inf
        alt[k.key] = sol2
        if k.status == "rejected":
            why = []
            for o in cands:
                if sol[id(o)] and o is not k:
                    pr = (min(id(o), id(k)), max(id(o), id(k)))
                    if set(o.key) & set(k.key):
                        why.append(f"shares device with {o.kind} {o.key}")
                    elif pr in clash and o.node is not None and o.node == k.node:
                        why.append(f"mirror map conflicts with coaxial {o.kind} {o.key}")
                    elif pr in clash:
                        why.append(f"no agreement: {o.kind} {o.key} maps a shared net differently")
            k.reason = "; ".join(why[:3]) or "negative score"
    return cands, best, alt, (agree, clash), pid


def conf(margin):
    return 1.0 / (1.0 + math.exp(-margin)) if margin != math.inf else 1.0


# ----------------------------------------------------------------------------------------------------------- K
def _sides(c, pairs):
    """2-colouring of the devices of a common node: pair members opposite, devices sharing a drain or a gate net same."""
    by = {d.name: d for d in c.devices}
    devs = sorted({d for p in pairs for d in p})
    g = nx.Graph()
    g.add_nodes_from(devs)
    for a, b in pairs:
        g.add_edge(a, b, opp=1)
    for a in devs:
        for b in devs:
            if a < b and not g.has_edge(a, b) and (drn(by[a]) == drn(by[b]) or ctrl(by[a]) == ctrl(by[b])):
                g.add_edge(a, b, opp=0)
    col = {}
    for comp in nx.connected_components(g):
        r = min(comp)
        col[r] = 0
        for u, v in nx.bfs_edges(g, r):
            col[v] = col[u] ^ g.edges[u, v]["opp"]
    parts = defaultdict(set)
    for comp in nx.connected_components(g):
        side0 = frozenset(d for d in comp if col[d] == 0)
        side1 = frozenset(d for d in comp if col[d] == 1)
        parts[frozenset(comp)] = frozenset((side0, side1))
    return frozenset(parts.values())


def composites(c, seeds, derived, node_devs, alt, pid):
    out = []
    banks = []
    for node, devs in node_devs.items():
        acc = [k for k in seeds.values() if k.node == node and k.status == "accepted"]
        free = sorted(devs)
        is_bank = False
        uncertain = False
        if len(free) >= 3 and acc:
            for k in acc:
                if k.margin < DELTA_BANK:
                    sol2 = alt[k.key]
                    acc2 = [o for o in seeds.values() if o.node == node and sol2 and sol2[id(o)]]
                    devs1 = {d for o in acc for d in o.key}
                    devs2 = {d for o in acc2 for d in o.key}
                    if devs1 != devs2 or _sides(c, [o.key for o in acc]) != _sides(c, [o.key for o in acc2]):
                        is_bank = True
                    else:
                        uncertain = True
        if is_bank:
            for k in acc:
                k.status = "bank"
            banks.append({"node": node, "devices": free})
            continue
        if not acc:
            continue
        kinds = sorted(k.kind for k in acc)
        kind = {("diff",): "pair", ("cc",): "cc_pair", ("diff", "diff"): "multi_pair", ("cc", "diff"): "latch"}.get(
            tuple(kinds), "composite:" + "+".join(kinds))
        out.append({"node": node, "kind": kind, "pairs": [k.key for k in acc], "uncertain_pairing": uncertain,
                    "margin": min(k.margin for k in acc)})
    for k in derived.values():
        if k.status == "accepted" and not any(seeds[p].status == "accepted" for p in k.parents if p in seeds):
            k.status = "rejected"
            k.reason = "parent seed demoted to bank"
    return out, banks

# ----------------------------------------------------------------------------------------------------------- full
def analyze(c, named_ground=("0",), named_supply=(), extend=False, exclude=(), glyph_io=None):
    rails = infer_rails(c, named_ground, named_supply, exclude)
    rl = rails.supply | rails.ground
    dk, nk = wl_keys(c, rails)
    mirrors = find_mirrors(c, rails)
    seeds, derived, node_devs = seeds_and_trees(c, rails, mirrors, dk, nk, extend)
    cands, best, alt, excl, pid = select(seeds, derived) if (seeds or derived) else ([], 0, {}, (set(), set()), {})
    comps, banks = composites(c, seeds, derived, node_devs, alt, pid) if seeds else ([], [])
    pairs = sorted([k.key for k in cands if k.status == "accepted"])
    use = Counter(d for p in pairs for d in p)
    assert all(v == 1 for v in use.values()), use
    by = {d.name: d for d in c.devices}
    # tails (deduplicated) of accepted seeds and banks
    cn = conns_of(c)
    tails = set()
    for k in seeds.values():
        if k.status in ("accepted", "bank") and k.kind == "diff":
            for d, r in cn[k.node]:
                if d.kind in TR and r in ("d", "c") and d.name not in k.key:
                    tails.add(d.name)
    # cascodes: single-fan-out intermediate net, lower device not a tail
    cascodes = []
    for a in c.devices:
        if a.kind not in TR:
            continue
        mid = drn(a) if a.kind in ("nmos", "npn") else None
        for b in c.devices:
            if b is a or b.kind != a.kind:
                continue
            if a.kind in ("nmos", "npn") and drn(a) == src(b) and drn(a) not in rl:
                if len(cn[drn(a)]) == 2 and a.name not in tails:
                    cascodes.append((a.name, b.name))
            if a.kind in ("pmos", "pnp") and drn(a) == src(b) and drn(a) not in rl:
                if len(cn[drn(a)]) == 2 and a.name not in tails:
                    cascodes.append((a.name, b.name))
    # axis groups: union through shared mirrored-net correspondences or a shared common node of accepted seeds
    acc = [k for k in cands if k.status == "accepted"]
    uf = {k.key: k.key for k in acc}

    def find(x):
        while uf[x] != x:
            uf[x] = uf[uf[x]]
            x = uf[x]
        return x
    ent_owner = defaultdict(list)
    for k in acc:
        for u, v in k.entries:
            ent_owner[frozenset((u, v))].append(k.key)
        if k.kind in ("diff", "cc") and k.node not in rl:
            ent_owner[("node", k.node)].append(k.key)
    for ks in ent_owner.values():
        for a_, b_ in zip(ks, ks[1:]):
            uf[find(a_)] = find(b_)
    groups = defaultdict(list)
    for k in acc:
        groups[find(k.key)].append(k.key)
    roles = control_roles(c, rails, pairs, seeds, tails, mirrors, cascodes, banks, glyph_io=glyph_io)
    stages = stage_hierarchy(c, rails, mirrors, pairs, roles, glyph_io=glyph_io)
    res = {"rails": rails, "mirrors": mirrors, "seeds": seeds, "derived": derived, "pairs": pairs,
           "composites": comps, "banks": banks, "tails": sorted(tails), "cascodes": cascodes,
           "groups": sorted(sorted(g) for g in groups.values()), "roles": roles, "stages": stages,
           "dk": dk}
    if glyph_io:                # round 7 (n2s, flag glyphio): read by common_I6r.refine_blocks
        res["glyph_io"] = glyph_io
    return res


# ----------------------------------------------------------------------------------------------------------- C
def _glyph_term(glyph_io):
    """round 7 (n2s, flag glyphio): term_class with gate-glyph inputs as senses ('g'); outputs and supplies stay 'X'
    (drivers). glyph_io = {device: (input roles, output roles, rail roles)} (n2s.cell_symbols.gate_pins)."""
    def tc(d, r):
        if d.name in glyph_io and r in glyph_io[d.name][0]:
            return "g"
        return term_class(d, r)
    return tc


def control_roles(c, rails, pairs, seeds, tails, mirrors, cascodes, banks=(), glyph_io=None):
    """Roles of undriven (gate-only) nets, from accepted structures only:
       signal_in : gates a device of an accepted differential seed or a bank
       bias      : every gated device is a tail, a mirror member, a cascode upper, or a member of an accepted pair
                   whose two devices share this gate net (matched current sources / cascodes)
       control_in: anything else (switch gates, clocks, single-ended inputs: no structural evidence either way)
       glyph_io (round 7, n2s): gate-glyph inputs read their nets like transistor gates (None: every subckt pin drives)"""
    tclass = _glyph_term(glyph_io) if glyph_io else term_class      # round 7 (flag glyphio)
    cn = conns_of(c)
    by = {d.name: d for d in c.devices}
    rl = rails.supply | rails.ground
    in_pair = {d for k in seeds.values() if k.status in ("accepted", "bank") and k.kind == "diff" for d in k.key}
    in_pair |= {d for b in banks for d in b["devices"]}
    mir = {x for m in mirrors for x in m["devices"]}
    casc_up = {u for _, u in cascodes}
    shared_gate = {d for a, b in pairs for d in (a, b) if by[a].kind in TR and ctrl(by[a]) == ctrl(by[b])}
    biasdev = set(tails) | mir | casc_up | shared_gate
    roles = {}
    for n, cs in cn.items():
        if n in rl:
            roles[n] = "supply" if n in rails.supply else "ground"
            continue
        if n in getattr(rails, "body", ()):
            roles[n] = "body"
            continue
        senses = [d for d, r in cs if tclass(d, r) == "g"]
        driven = [d for d, r in cs if tclass(d, r) != "g" and d.kind != "cap"]
        if driven:
            roles[n] = "internal"
            continue
        gated = {d.name for d in senses}
        railsrc = {d.name for d in senses if d.kind in TR and src(d) in rl}
        if gated & in_pair:
            roles[n] = "signal_in"
        elif gated and gated & biasdev and gated <= biasdev | railsrc:
            roles[n] = "bias"          # biases >= 1 tail/mirror/cascode and otherwise only rail-sourced current sources
        elif gated:
            roles[n] = "control_in"
        else:
            roles[n] = "internal"
    return roles

# ----------------------------------------------------------------------------------------------------------- H
def stage_hierarchy(c, rails, mirrors, pairs, roles, glyph_io=None):
    """glyph_io (round 7, n2s, flag glyphio): {device: (input roles, output roles, rail roles)} of gate glyphs - a
    glyph's channel is its output (a stage breaks at a glyph: it joins the stage it drives), its inputs gate it like
    transistor gates (stage inputs, signal reach, DAG edges). None: every subckt pin is a channel net."""
    gio = glyph_io or {}
    rl = rails.supply | rails.ground
    by = {d.name: d for d in c.devices}

    def gin(d):          # round 7: the nets a gate glyph reads (empty for every other device)
        return [d.pins[r] for r in gio[d.name][0] if d.pins.get(r) is not None] if d.name in gio else []
    g = nx.Graph()
    g.add_nodes_from(d.name for d in c.devices if d.kind != "cap")
    bynet = defaultdict(list)
    for d in c.devices:
        if d.kind == "cap":
            continue
        if d.kind in TR:
            ch = [drn(d), src(d)]
        elif d.kind in ("vcvs", "vccs"):
            ch = [d.pins.get("p"), d.pins.get("n")]
        elif d.name in gio:                     # round 7 (flag glyphio): a gate glyph drives its output only
            ch = [d.pins.get(r) for r in gio[d.name][1]]
        else:
            ch = list(d.pins.values())
        for n in ch:
            if n is not None and n not in rl:
                bynet[n].append(d.name)
    for ds in bynet.values():
        for a, b in zip(ds, ds[1:]):
            g.add_edge(a, b)
    for a, b in pairs:
        if a in g and b in g:
            g.add_edge(a, b)
    comps = [set(cc) for cc in nx.connected_components(g)]
    where = {d: i for i, cc in enumerate(comps) for d in cc}
    drives = defaultdict(set)     # stage -> nets it drives (channel)
    for n, ds in bynet.items():
        for d in ds:
            drives[where[d]].add(n)
    gated_by = defaultdict(set)   # net -> stages whose devices it gates
    for d in c.devices:
        if d.kind in TR and ctrl(d) not in rl and d.name in where:
            gated_by[ctrl(d)].add(where[d.name])
        if d.kind in ("vcvs", "vccs"):
            for r in ("cp", "cn"):
                if d.pins.get(r) not in rl and d.name in where:
                    gated_by[d.pins[r]].add(where[d.name])
        for n in gin(d):                        # round 7 (flag glyphio): glyph inputs gate their stage
            if n not in rl and d.name in where:
                gated_by[n].add(where[d.name])
    mir_dev = {x for m in mirrors for x in m["devices"]}
    # bias-only stage: every net it drives only gates mirror/tail-type devices (or nothing), and no signal input gates it
    sig_in = {n for n, r in roles.items() if r == "signal_in"} or {n for n, r in roles.items() if r == "control_in"}
    stage_in = defaultdict(set)
    for d in c.devices:
        if d.kind in TR and d.name in where:
            stage_in[where[d.name]].add(ctrl(d))
        if gio and d.name in where:             # round 7 (flag glyphio)
            stage_in[where[d.name]].update(gin(d))

    # signal-reachable stages: gated by a signal_in net, closed forward under 'drives a net that gates'
    reach = {i for i in range(len(comps)) if stage_in[i] & sig_in}
    frontier = list(reach)
    while frontier:
        i = frontier.pop()
        for n in drives[i]:
            for j in gated_by.get(n, ()):
                if j not in reach:
                    reach.add(j)
                    frontier.append(j)
    bias_only = set()
    for i in range(len(comps)):
        dn = [n for n in drives[i] if gated_by.get(n)]
        has_ref = any(by[d].kind in TR and ctrl(by[d]) == drn(by[d]) for d in comps[i]) or \
            any(by[d].kind == "isrc" for d in comps[i])
        if i not in reach and has_ref and dn:
            bias_only.add(i)    # merge bias-only stages that drive each other (bias generator), keep the rest
    bg = nx.Graph()
    bg.add_nodes_from(bias_only)
    for i in bias_only:
        for n in drives[i]:
            for j in gated_by.get(n, ()):
                if j in bias_only and j != i:
                    bg.add_edge(i, j)
    blocks = []
    for cc in nx.connected_components(bg):
        blocks.append({"devices": set().union(*(comps[i] for i in cc)), "role": "bias", "members": sorted(cc)})
    for i in range(len(comps)):
        if i not in bias_only:
            blocks.append({"devices": set(comps[i]), "role": None, "members": [i]})
    # capacitors: to a rail -> stage of the other node; bridging two blocks -> compensation relation
    bidx = {d: bi for bi, b in enumerate(blocks) for d in b["devices"]}
    net_block = defaultdict(set)
    for n, ds in bynet.items():
        for d in ds:
            net_block[n].add(bidx[d])
    comp_rel = []
    for d in c.devices:
        if d.kind != "cap":
            continue
        ends = [n for n in d.pins.values() if n not in rl]
        bs = sorted({b for n in ends for b in net_block.get(n, ())})
        if len(bs) >= 2:
            comp_rel.append((d.name, tuple(sorted(frozenset(blocks[b]["devices"]) for b in bs))))   # parent-level relation
        elif bs:
            blocks[bs[0]]["devices"].add(d.name)
        else:
            blocks.append({"devices": {d.name}, "role": "other", "members": []})
    bidx = {d: bi for bi, b in enumerate(blocks) for d in b["devices"]}
    # stage DAG (signal blocks): A -> B if a net driven by A gates a device in B
    dag = nx.DiGraph()
    sigb = [bi for bi, b in enumerate(blocks) if b["role"] != "bias"]
    dag.add_nodes_from(sigb)
    for bi in sigb:
        for n in {n for d in blocks[bi]["devices"] for n in by[d].pins.values()} & set(bynet):
            if bi not in {bidx[d] for d in bynet[n]}:
                continue
            for d in c.devices:
                if d.name in bidx and bidx[d.name] != bi and blocks[bidx[d.name]]["role"] != "bias":
                    if (d.kind in TR and ctrl(d) == n) or (d.kind in ("vcvs", "vccs") and n in (d.pins.get("cp"), d.pins.get("cn"))) \
                            or n in gin(d):     # round 7 (flag glyphio): a glyph input is a gate
                        dag.add_edge(bi, bidx[d.name])
    inputs = [bi for bi in sigb if any(ctrl(by[d]) in sig_in for d in blocks[bi]["devices"] if by[d].kind in TR)
              or any(n in sig_in for d in blocks[bi]["devices"] for n in gin(by[d]))]     # round 7: glyph inputs
    if not inputs:      # no differential input: single-ended inputs (undriven control_in nets) start the signal flow
        ctl_in = {n for n, r in roles.items() if r == "control_in"}
        inputs = [bi for bi in sigb if any(ctrl(by[d]) in ctl_in for d in blocks[bi]["devices"] if by[d].kind in TR)
                  or any(n in ctl_in for d in blocks[bi]["devices"] for n in gin(by[d]))]   # round 7: glyph inputs
    # canonical (order-free) signal flow: multi-source BFS distance from the input stages; an edge u->v is a
    # feedback edge iff dist[v] <= dist[u]; roles follow from the forward graph
    dist = {s: 0 for s in inputs}
    q = list(inputs)
    while q:
        u = q.pop(0)
        for v in dag.successors(u):
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    back = [(u, v) for u, v in dag.edges if u in dist and v in dist and dist[v] <= dist[u]]
    seen = set(dist)
    fwd = dag.copy()
    fwd.remove_edges_from(back)
    for bi in sigb:
        b = blocks[bi]
        if b["role"]:
            continue
        if bi in inputs:
            b["role"] = "input"
        elif bi in seen and fwd.out_degree(bi) == 0:
            b["role"] = "output"
        elif bi in seen:
            b["role"] = "gain"
        else:
            b["role"] = "other"
    for bi in inputs:
        if fwd.out_degree(bi) == 0 and len(inputs) == 1 and len([b for b in sigb if b in seen]) == 1:
            blocks[bi]["role"] = "input"       # single-stage circuit: input stage is also the output stage
    return {"blocks": [{"role": b["role"], "devices": sorted(b["devices"]),
                        **({"compensation": b["compensation"]} if b.get("compensation") else {})} for b in blocks],
            "feedback_edges": sorted((blocks[a]["role"], blocks[b]["role"]) for a, b in back),
            "compensation": comp_rel, "n_inputs": len(inputs)}


def summary(res):
    seeds = res["seeds"]
    out = {
        "rails_inferred": {"supply": sorted(res["rails"].supply), "ground": sorted(res["rails"].ground)},
        "ambiguous_rails": res["rails"].ambiguous,
        "mirrors": [(m["devices"], m["gate"], m["ref"]) for m in res["mirrors"]],
        "seeds": [(k.key, k.kind, k.node, k.status, round(k.weight, 2), round(k.margin, 2) if k.margin != math.inf else "inf",
                   round(conf(k.margin), 3), k.reason) for k in seeds.values()],
        "accepted_pairs": res["pairs"],
        "composites": res["composites"], "banks": res["banks"], "tails": res["tails"], "cascodes": res["cascodes"],
        "axis_groups": res["groups"],
        "control_roles": {n: r for n, r in res["roles"].items() if r in ("bias", "signal_in", "control_in")},
        "stages": res["stages"],
    }
    return out
