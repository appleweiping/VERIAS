"""Exemplar transfer (round 7, LLM_SPEC.md R1): candidate C, a close dev exemplar's official arrangement re-keyed to
the query's devices. No model call.

Steps (exemplar_transfer):
  1. the top dev exemplar of the query (n2s.topo_sim.exemplars: the query's family and near duplicates with
     sim >= 0.99 excluded, never a val / test pair);
  2. the gate: similarity sim >= C_MIN_SIM and match coverage (matched query devices / query devices) >= C_MIN_COVERAGE;
  3. the device correspondence query -> exemplar (`match`), the net correspondence exemplar -> query (`net_map`);
  4. the exemplar's official drawing read as a pinned plan (n2s.studio.draft.plan_from_drawing(..., pin=True)) and
     re-keyed to the query (`transfer_plan`). Unmatched query devices get no slot: pinned placement (n2s.pinplace)
     puts them next to their connected neighbours.

Device correspondence (`match`; ported from the context lens's matcher, refine-logs/round7/llmdiag_tools/):
  score(q, e) = base(q, e) + LAMBDA * neighbourhood term (similarity flooding over shared non-rail nets, ITERS
  rounds), then a Hungarian assignment; devices of incompatible kind classes are never matched.
  base(q, e) =  kind term (same kind 1.0, same class 0.5; blocks with another pin count 0.2)
              + WL agreement over rounds 1..3 (same colour at round k: weights 0.6, 0.9, 1.2; colours as topo_sim:
                anonymous device-net graph, MOS d/s merged, two-terminal ends interchangeable, bulk dropped)
              + role-net-class agreement (Jaccard of the (pin role, net class) multisets; net classes ground /
                supply / input / output / bias / clock / internal, from the net names)
              + structural-role agreement (Jaccard of the recognised roles: diff half, mirror diode / output,
                cascode lower / upper, tail, cross-coupled, inverter n / p, symmetric pair, on the symmetry axis)
              + names: exact name equal 0.4, closeness of the name-number rank within the kind up to 0.2.
  Symmetric devices (a swap of two assignments leaves the name-free structural score unchanged, i.e. the structure
  cannot tell them apart) are then re-assigned by mirror symmetry with the query's own pairs (`_coherent`): a swap
  is kept when it raises the coherence, the number of the query's adjacencies whose images are adjacent in the
  exemplar plus twice the number of the query's pairs (symmetric pairs, differential pairs, cross-coupled pairs)
  whose images are one pair of the exemplar. A query drawn from the exemplar thus keeps each symmetric half on one
  side and each of its pairs on one exemplar pair, so it is drawn mirrored where the exemplar is. Where the
  coherence cannot tell either (e.g. which half goes left), a tied swap is kept when it raises the name terms.
  The name terms are inside the Hungarian score, so they can outweigh a real structural difference, which the
  tie-only coherence step never revisits. `match` therefore also makes the name-free assignment (structure only,
  names breaking ties) and keeps whichever of the two has the higher coherence over the whole map (the named one on
  a tie): a name match can no longer put a device on the other branch of a structure (review r7-llm, ar-4585).

The lens measured the prototype (without the coherence step) on dev_confirm90: the gated copy at sim >= 0.6 gave
0.674 against 0.640 for Claude's draft pinned (DF-X version 1; LLM_SPEC.md R1). The threshold was chosen on those 90
pairs and is confirmed on val before test.
"""
from __future__ import annotations

import hashlib
import re
from collections import Counter, defaultdict
from pathlib import Path

C_MIN_SIM = 0.6                 # gate: similarity of the top exemplar (LLM_SPEC R1; tuned on dev90, confirm on val)
C_MIN_COVERAGE = 0.5            # gate: matched share of the query's devices
LAMBDA = 0.6                    # weight of the neighbourhood term
ITERS = 4                       # similarity-flooding rounds
ROUND_W = (0.0, 0.6, 0.9, 1.2)  # WL agreement weight per round (round 0 is the kind term)
NAME_EQ = 0.4                   # exact name equal
NAME_RANK = 0.2                 # closeness of the name-number rank within the kind
INVALID = -1e3                  # score of an incompatible pair (never matched)
TIE_TOL = 1e-6                  # structural tie: a swap changes the name-free score by at most this (relative)
PAIR_W = 2                      # coherence weight of a query pair mapped onto one exemplar pair
MAX_SWEEPS = 20                 # coherence refinement sweeps
TRANSISTORS = ("nmos", "pmos", "npn", "pnp", "njfet", "pjfet")
MOS = ("nmos", "pmos", "njfet", "pjfet")


# ============================================================================ device features
def kind_class(kind: str) -> str:
    """Kinds that may correspond: n-type and p-type transistors (MOS, BJT, JFET), independent sources, controlled
    sources; every other kind only with itself."""
    if kind in ("nmos", "npn", "njfet"):
        return "ntr"
    if kind in ("pmos", "pnp", "pjfet"):
        return "ptr"
    if kind in ("vsrc", "isrc"):
        return "src"
    if kind in ("vcvs", "vccs", "cccs", "ccvs"):
        return "ctrl"
    return kind


def _h(s: str) -> str:
    return hashlib.blake2b(s.encode(), digest_size=5).hexdigest()


def net_class(net: str) -> str:
    """gnd / vdd / in / out / bias / clk / int of a net, from its name (n2s.recognize.classify_port)."""
    from .netlist import is_ground, is_supply
    from .recognize import classify_port

    if not net:
        return "none"
    if is_ground(net):
        return "gnd"
    if is_supply(net):
        return "vdd"
    return classify_port(net) or "int"


def _rail_class(net: str) -> str:
    from .netlist import is_ground, is_supply

    return "gnd" if is_ground(net) else "vdd" if is_supply(net) else "sig"


def _role(kind: str, role: str, pos: int) -> str:
    if kind in MOS and role in ("d", "s"):
        return "ds"
    if kind in ("res", "cap", "ind") or (kind == "switch" and role in ("p", "n")):
        return "t"
    if kind == "subckt":
        return f"x{pos}"
    return role


def _skip(kind: str, role: str) -> bool:
    return kind in ("nmos", "pmos") and role == "b"


def wl_colors(c, rounds: int = 3) -> list:
    """[{device: colour}] for rounds 0..rounds of the anonymous device-net graph (as n2s.topo_sim.signature)."""
    col, adj = {}, {}
    for d in c.devices:
        dn = ("d", d.name)
        col[dn] = f"D:{d.kind}" + (f"{len(d.pins)}" if d.kind == "subckt" else "")
        adj.setdefault(dn, [])
        for pos, (role, net) in enumerate(d.pins.items()):
            if not net or _skip(d.kind, role):
                continue
            nn = ("n", net)
            if nn not in col:
                col[nn] = "N:" + _rail_class(net)
                adj[nn] = []
            lab = _role(d.kind, role, pos)
            adj[dn].append((lab, nn))
            adj[nn].append((lab, dn))
    hist = [{v[1]: col[v] for v in col if v[0] == "d"}]
    for _ in range(rounds):
        new = {}
        for v, c0 in col.items():
            nb = sorted(f"{lab}>{col[u]}" for lab, u in adj[v])
            new[v] = _h(c0 + "|" + ",".join(nb))
        col = new
        hist.append({v[1]: col[v] for v in col if v[0] == "d"})
    return hist


def struct_roles(st) -> dict:
    """{device: {recognised structural roles}} of n2s.recognize Structures."""
    R: dict = defaultdict(set)
    for a, b, _s in st.diff_pairs:
        R[a].add("diff")
        R[b].add("diff")
    for devs, _g, diode in st.mirrors:
        for x in devs:
            R[x].add("mir_diode" if x == diode else "mir_out")
    for lo, up in st.cascodes:
        R[lo].add("casc_lo")
        R[up].add("casc_hi")
    for t in st.cross_coupled:
        for x in t:
            R[x].add("xc")
    for n, p in st.inverters:
        R[n].add("inv_n")
        R[p].add("inv_p")
    for x in st.tails:
        R[x].add("tail")
    for a, b in st.sym_pairs:
        R[a].add("sym")
        R[b].add("sym")
    for x in st.self_sym:
        R[x].add("selfsym")
    return R


def own_pairs(st) -> set:
    """The circuit's own pairs as frozensets: symmetric pairs, differential pairs, cross-coupled pairs."""
    out = set()
    for a, b in st.sym_pairs:
        out.add(frozenset((a, b)))
    for a, b, _s in st.diff_pairs:
        out.add(frozenset((a, b)))
    for t in st.cross_coupled:
        if len(t) == 2:
            out.add(frozenset(t))
    return {p for p in out if len(p) == 2}


def _num(name: str) -> int:
    m = re.findall(r"\d+", name)
    return int(m[-1]) if m else -1


class Features:
    """Per-circuit features of the matcher."""

    def __init__(self, c, st=None):
        from .recognize import recognize

        self.c = c
        self.st = st if st is not None else recognize(c)
        self.devs = list(c.devices)
        self.by = {d.name: d for d in self.devs}
        self.index = {d.name: i for i, d in enumerate(self.devs)}
        self.wl = wl_colors(c)
        self.roles = struct_roles(self.st)
        self.pairs = own_pairs(self.st)
        self.rolenet = {}
        for d in self.devs:
            ms = Counter()
            for pos, (r, n) in enumerate(d.pins.items()):
                if _skip(d.kind, r):
                    continue
                ms[(_role(d.kind, r, pos), net_class(n))] += 1
            if d.kind in ("nmos", "pmos", "npn", "pnp"):
                g = d.pins.get("g", d.pins.get("b"))
                dr = d.pins.get("d", d.pins.get("c"))
                if g is not None and g == dr:
                    ms[("diode", "1")] += 1
            self.rolenet[d.name] = ms
        byk = defaultdict(list)
        for d in self.devs:
            byk[d.kind].append(d.name)
        self.rank = {}
        for _k, ns in byk.items():
            ns = sorted(ns, key=lambda s: (_num(s), s))
            for i, n in enumerate(ns):
                self.rank[n] = i / max(1, len(ns) - 1)
        bynet = defaultdict(set)
        for d in self.devs:
            for r, n in d.pins.items():
                if n and _rail_class(n) == "sig" and not _skip(d.kind, r):
                    bynet[n].add(d.name)
        self.nbr = defaultdict(set)
        for _n, ds in bynet.items():
            for a in ds:
                self.nbr[a] |= ds - {a}


def _jac(a: Counter, b: Counter) -> float:
    if not a and not b:
        return 1.0
    uni = sum((a | b).values())
    return sum((a & b).values()) / uni if uni else 0.0


# ============================================================================ the matcher
def _base(fq: Features, fe: Features, use_names: bool):
    import numpy as np

    B = np.full((len(fq.devs), len(fe.devs)), INVALID)
    for i, a in enumerate(fq.devs):
        for j, b in enumerate(fe.devs):
            if kind_class(a.kind) != kind_class(b.kind):
                continue
            if a.kind == "subckt" and len(a.pins) != len(b.pins):
                s = 0.2
            else:
                s = 1.0 if a.kind == b.kind else 0.5
            for k in range(1, len(fq.wl)):
                if fq.wl[k].get(a.name) == fe.wl[k].get(b.name):
                    s += ROUND_W[k]
            s += _jac(fq.rolenet[a.name], fe.rolenet[b.name])
            s += _jac(Counter(fq.roles.get(a.name, ())), Counter(fe.roles.get(b.name, ())))
            if use_names:
                if a.name.lower() == b.name.lower():
                    s += NAME_EQ
                s += NAME_RANK * (1 - min(1.0, abs(fq.rank.get(a.name, 0) - fe.rank.get(b.name, 0))))
            B[i, j] = s
    return B


def _flood(fq: Features, fe: Features, B):
    """Similarity flooding: each round adds LAMBDA * (mean over the query device's neighbours of their best score
    among the exemplar device's neighbours), with a degree-difference discount; rescaled to B's range."""
    import numpy as np

    valid = B > INVALID / 10
    S = np.where(valid, B, 0.0)
    if not valid.any():
        return S, valid
    top = float(B[valid].max())
    nq = [[fq.index[x] for x in sorted(fq.nbr.get(a.name, ()))] for a in fq.devs]
    ne = [[fe.index[x] for x in sorted(fe.nbr.get(b.name, ()))] for b in fe.devs]
    for _ in range(ITERS):
        S2 = B.copy()
        for i in range(len(fq.devs)):
            na = nq[i]
            if not na:
                continue
            for j in range(len(fe.devs)):
                nb = ne[j]
                if not valid[i, j] or not nb:
                    continue
                t = float(np.mean(S[np.ix_(na, nb)].max(axis=1)))
                deg_pen = abs(len(na) - len(nb)) / max(len(na), len(nb))
                S2[i, j] = B[i, j] + LAMBDA * t * (1 - 0.5 * deg_pen)
        S = np.where(valid, S2, 0.0)
        mx = S.max()
        if mx > 0:
            S = S / mx * top
    return S, valid


def _coherence_terms(fq: Features, fe: Features):
    """(adjacency of the exemplar as index sets, the exemplar's pairs as index frozensets, the query's adjacency
    edges and pairs as index tuples)."""
    adj_e = [set(fe.index[x] for x in fe.nbr.get(b.name, ())) for b in fe.devs]
    pairs_e = {frozenset(fe.index[x] for x in p) for p in fe.pairs if all(x in fe.index for x in p)}
    edges_q = defaultdict(list)
    for a in fq.devs:
        i = fq.index[a.name]
        for x in fq.nbr.get(a.name, ()):
            edges_q[i].append(fq.index[x])
    pairs_q = defaultdict(list)
    for p in fq.pairs:
        if all(x in fq.index for x in p):
            a, b = (fq.index[x] for x in sorted(p))
            pairs_q[a].append(b)
            pairs_q[b].append(a)
    return adj_e, pairs_e, edges_q, pairs_q


def _names(fq: Features, fe: Features):
    """The name terms of the base score alone (exact name, name-number rank)."""
    import numpy as np

    N = np.zeros((len(fq.devs), len(fe.devs)))
    for i, a in enumerate(fq.devs):
        for j, b in enumerate(fe.devs):
            N[i, j] = (NAME_EQ if a.name.lower() == b.name.lower() else 0.0) + \
                NAME_RANK * (1 - min(1.0, abs(fq.rank.get(a.name, 0) - fe.rank.get(b.name, 0))))
    return N


def _coherent(fq: Features, fe: Features, m: dict, S_struct, valid, N=None) -> tuple[dict, int]:
    """Re-assign structurally tied devices (module doc) by coherence with the query's own adjacencies and pairs, then
    by names: a swap of tied devices is kept when it raises the coherence, or keeps it and raises the name terms `N`.
    `m` maps query index -> exemplar index. Returns (new map, number of swaps kept)."""
    adj_e, pairs_e, edges_q, pairs_q = _coherence_terms(fq, fe)
    m = dict(m)
    inv = {j: i for i, j in m.items()}
    scale = max(1.0, float(abs(S_struct[valid]).max()) if valid.any() else 1.0)
    tol = TIE_TOL * scale

    def local(i, j, skip=()):
        """Coherence contributed by query device i when mapped to exemplar j (neighbours in `skip` ignored)."""
        if j is None:
            return 0
        s = 0
        for x in edges_q.get(i, ()):
            if x in skip:
                continue
            y = m.get(x)
            if y is not None and y in adj_e[j]:
                s += 1
        for x in pairs_q.get(i, ()):
            if x in skip:
                continue
            y = m.get(x)
            if y is not None and frozenset((j, y)) in pairs_e:
                s += PAIR_W
        return s

    def gain(i1, j1, i2, j2):
        """Coherence change of mapping i1 -> j2 (and i2 -> j1) instead of i1 -> j1 (and i2 -> j2); i2 is None when
        j2 is free. A relation between i1 and i2 themselves keeps its image (the same unordered exemplar pair), so
        it is left out of both sides."""
        before = local(i1, j1, skip=(i2,)) + (local(i2, j2, skip=(i1,)) if i2 is not None else 0)
        after = local(i1, j2, skip=(i2,)) + (local(i2, j1, skip=(i1,)) if i2 is not None else 0)
        return after - before

    kinds_q = [d.kind for d in fq.devs]
    kinds_e = [d.kind for d in fe.devs]
    swaps = 0
    for _ in range(MAX_SWEEPS):
        changed = False
        qs = sorted(m)
        for a_ in range(len(qs)):
            i1 = qs[a_]
            j1 = m[i1]
            # candidate targets: every exemplar device of the same kind as j1 (assigned to i2, or free)
            for j2 in range(len(fe.devs)):
                if j2 == j1 or kinds_e[j2] != kinds_e[j1] or not valid[i1, j2]:
                    continue
                i2 = inv.get(j2)
                if i2 is not None and (kinds_q[i2] != kinds_q[i1] or not valid[i2, j1]):
                    continue
                d_struct = S_struct[i1, j2] - S_struct[i1, j1]
                if i2 is not None:
                    d_struct += S_struct[i2, j1] - S_struct[i2, j2]
                if abs(d_struct) > tol:
                    continue                   # not a tie: the structure decides, as in the score
                g = gain(i1, j1, i2, j2)
                if g < 0:
                    continue
                if g == 0:                     # coherence cannot tell: the names decide
                    dn = 0.0 if N is None else N[i1, j2] - N[i1, j1] + (N[i2, j1] - N[i2, j2] if i2 is not None
                                                                       else 0.0)
                    if dn <= 1e-9:
                        continue
                m[i1] = j2
                inv[j2] = i1
                if i2 is not None:
                    m[i2] = j1
                    inv[j1] = i2
                else:
                    inv.pop(j1, None)
                j1 = j2
                swaps += 1
                changed = True
        if not changed:
            break
    return m, swaps


def coherence(fq: Features, fe: Features, m: dict) -> int:
    """Reference-free coherence of a device map `m` (query index -> exemplar index): the query's adjacencies (two
    devices on one non-rail net) whose images are adjacent in the exemplar, plus PAIR_W x the query's own pairs
    (symmetric, differential, cross-coupled) whose images are one pair of the exemplar. The quantity `_coherent`
    raises swap by swap, counted over the whole map."""
    adj_e, pairs_e, edges_q, pairs_q = _coherence_terms(fq, fe)
    s = 0
    for i, xs in edges_q.items():
        for x in xs:
            if i < x and i in m and x in m and m[x] in adj_e[m[i]]:
                s += 1
    for i, xs in pairs_q.items():
        for x in xs:
            if i < x and i in m and x in m and frozenset((m[i], m[x])) in pairs_e:
                s += PAIR_W
    return s


def match(cq, ce, *, use_names: bool = True, tiebreak: bool = True, stq=None, ste=None, detail: dict | None = None):
    """({query device: exemplar device}, {query device: match score}) (module doc). `tiebreak` False gives the lens
    prototype's assignment (no coherence step, names in the score). With the tie-break and names (the default) two
    assignments are made: the named one (names in the Hungarian score) and the name-free one (structure only, the
    names breaking structural ties in the coherence step); the one of higher reference-free `coherence` is kept, the
    named one on a tie. Names can thus never split a structure the name-free map keeps whole (review: ar-4585 ->
    ar-3583, whose exact names put each collector resistor on the other branch). `detail`, when given, receives the
    number of coherence swaps, the variant kept ('names' | 'name_free') and both coherences."""
    import numpy as np
    from scipy.optimize import linear_sum_assignment

    if not cq.devices or not ce.devices:
        return {}, {}
    fq, fe = Features(cq, stq), Features(ce, ste)
    S, valid = _flood(fq, fe, _base(fq, fe, use_names))
    ri, ci = linear_sum_assignment(np.where(valid, -S, 1e6))
    m = {int(i): int(j) for i, j in zip(ri, ci) if valid[i, j]}
    swaps = 0
    variant = "names" if use_names else "name_free"
    coh: dict = {}
    if tiebreak and m:
        if use_names:
            S_struct, _v = _flood(fq, fe, _base(fq, fe, False))
            N = _names(fq, fe)
            m, swaps = _coherent(fq, fe, m, S_struct, valid, N)
            ri2, ci2 = linear_sum_assignment(np.where(valid, -S_struct, 1e6))
            m2 = {int(i): int(j) for i, j in zip(ri2, ci2) if valid[i, j]}
            m2, swaps2 = _coherent(fq, fe, m2, S_struct, valid, N)
            coh = {"names": coherence(fq, fe, m), "name_free": coherence(fq, fe, m2)}
            if coh["name_free"] > coh["names"]:
                m, swaps, variant = m2, swaps2, "name_free"
        else:
            m, swaps = _coherent(fq, fe, m, S, valid, None)
    if detail is not None:
        detail["coherence_swaps"] = swaps
        detail["variant"] = variant
        if coh:
            detail["coherence"] = coh
    return ({fq.devs[i].name: fe.devs[j].name for i, j in sorted(m.items())},
            {fq.devs[i].name: float(S[i, j]) for i, j in sorted(m.items())})


def net_map(cq, ce, dmap: dict) -> dict:
    """{exemplar net: query net} by majority vote of the matched devices' pins. MOS drain / source and the two ends
    of a res / cap / ind are read straight or crossed, whichever agrees better with the rail / port classes of the
    nets."""
    bq = {d.name: d for d in cq.devices}
    be = {d.name: d for d in ce.devices}
    swap_of = {"d": "s", "s": "d", "p": "n", "n": "p"}
    votes: dict = defaultdict(Counter)
    for q, e in dmap.items():
        dq, de = bq[q], be[e]
        roles = [r for r in de.pins if r in dq.pins and not _skip(dq.kind, r)]

        def ok(rq, re_):
            return net_class(dq.pins[rq]) == net_class(de.pins[re_])

        swap = False
        if dq.kind in MOS and "d" in roles and "s" in roles:
            swap = (ok("d", "s") + ok("s", "d")) > (ok("d", "d") + ok("s", "s"))
        if dq.kind in ("res", "cap", "ind") and "p" in roles and "n" in roles:
            swap = (ok("p", "n") + ok("n", "p")) > (ok("p", "p") + ok("n", "n"))
        for r in roles:
            rq = swap_of.get(r, r) if swap else r
            ne, nq = de.pins.get(r), dq.pins.get(rq)
            if ne and nq:
                votes[ne][nq] += 1
    out = {}
    for ne, cnt in sorted(votes.items(), key=lambda kv: -max(kv[1].values())):
        out[ne] = cnt.most_common(1)[0][0]
    return out


# ============================================================================ the transfer
def transfer_plan(cq, ce, eref, *, use_names: bool = True, tiebreak: bool = True, stq=None, ste=None) -> tuple:
    """(plan, info): the pinned plan of the exemplar's official drawing `eref` (circuit `ce`), re-keyed to the query
    circuit `cq` through the device and net correspondences. Unmatched query devices are left out (pinned placement
    fills them in). info: n_q, n_e, matched, coverage, slotted, slot_cov, mean_match_score, kind_exact, name_equal,
    coherence_swaps, match_variant ('names' | 'name_free', match's detail), coherence (both maps' coherence), dmap.
    Label nets: the exemplar's, mapped to the query's nets, without rails and without the query's auto-named
    internal nets (R4: wired, not labelled)."""
    from .netlist import is_ground, is_supply
    from .pinplace import TWO_TERMINAL, two_roles
    from .studio.brief import net_class as brief_net_class
    from .studio.draft import plan_from_drawing

    det: dict = {}
    dmap, sc = match(cq, ce, use_names=use_names, tiebreak=tiebreak, stq=stq, ste=ste, detail=det)
    inv = {e: q for q, e in dmap.items()}
    nm = net_map(cq, ce, dmap)
    ep = plan_from_drawing(eref, ce, pin=True)
    bq = {d.name: d for d in cq.devices}
    be = {d.name: d for d in ce.devices}
    plan: dict = {"pin": True}
    for key in ("rows", "cols", "orient", "axis", "flip_h", "xy"):
        if key not in ep:
            continue
        out = {}
        for e, v in ep[key].items():
            q = inv.get(e)
            if q is None:
                continue
            if key == "orient":
                v = dict(v)
                if bq[q].kind != be[e].kind:   # flip_v keeps its meaning only for the same transistor kind
                    v.pop("flip_v", None)
            if key == "axis" and bq[q].kind not in TWO_TERMINAL:
                continue
            out[q] = v
        plan[key] = out
    first = {}
    for e, r in (ep.get("first") or {}).items():          # the role drawn on top / left, re-bound through the nets
        q = inv.get(e)
        if q is None or r not in bq[q].pins:
            continue
        dq, de = bq[q], be[e]
        mapped = nm.get(de.pins.get(r))
        other = [x for x in two_roles(dq.kind) if x != r and x in dq.pins] if dq.kind in TWO_TERMINAL + ("switch",) \
            else []
        if mapped is not None and other and dq.pins.get(other[0]) == mapped and dq.pins.get(r) != mapped:
            first[q] = other[0]
        else:
            first[q] = r
    plan["first"] = first
    qnets = set(cq.nets())
    # R4 on the query's side too: plan_from_drawing drops the EXEMPLAR's auto-named internal nets, but an exemplar
    # label net can map to a query net with an auto-generated name (n5, net7); such a net is wired, not labelled, as
    # in B and B' (and as transferred_grid shows it to the model)
    plan["label_nets"] = sorted({nm[n] for n in ep.get("label_nets", []) if n in nm and nm[n] in qnets
                                 and not (is_ground(nm[n]) or is_supply(nm[n]))
                                 and brief_net_class(nm[n]) != "internal"})
    ports = {p for p in (cq.ports or []) if p}
    ps = {}
    for n, s in (ep.get("port_side") or {}).items():
        qn = nm.get(n)
        if qn in ports and qn not in ps:
            ps[qn] = s
    plan["port_side"] = ps
    nc = [{**x, "dev": inv[x["dev"]]} for x in ep.get("not_carried", []) or [] if inv.get(x.get("dev"))]
    if nc:
        plan["not_carried"] = nc
    n_q = len(cq.devices)
    slotted = sum(1 for q in bq if q in plan.get("rows", {}) and q in plan.get("cols", {}))
    info = {"n_q": n_q, "n_e": len(ce.devices), "matched": len(dmap), "coverage": round(len(dmap) / max(1, n_q), 4),
            "slotted": slotted, "slot_cov": round(slotted / max(1, n_q), 4),
            "mean_match_score": round(sum(sc.values()) / len(sc), 4) if sc else 0.0,
            "kind_exact": round(sum(1 for q, e in dmap.items() if bq[q].kind == be[e].kind) / max(1, len(dmap)), 4),
            "name_equal": round(sum(1 for q, e in dmap.items() if q.lower() == e.lower()) / max(1, len(dmap)), 4),
            "coherence_swaps": det.get("coherence_swaps", 0), "match_variant": det.get("variant"),
            "coherence": det.get("coherence"), "dmap": dmap}
    return plan, info


def load_exemplar(eid: str, bench=None):
    """(circuit, official drawing) of a DEV exemplar; refuses any other split (n2s.topo_sim.dev_ids)."""
    from .bench7 import load_design
    from .drawing import Drawing
    from .topo_sim import BENCH, dev_ids

    if eid not in dev_ids():
        raise ValueError(f"{eid} is not a dev exemplar (exact reference) of the manifest")
    d = Path(bench or BENCH) / eid
    return (load_design((d / "input.sp").read_text(), eid, flatten=False),
            Drawing.from_json((d / "reference.json").read_text()))


def exemplar_transfer(session, *, min_sim: float = C_MIN_SIM, min_coverage: float = C_MIN_COVERAGE,
                      use_names: bool = True, tiebreak: bool = True, index=None) -> dict:
    """Candidate C's plan for a session (or anything with .circuit and .name; module doc).

    Returns {gated, why, gate {min_sim, min_coverage}, exemplar {id, rank, sim, source, type, complexity,
    same_family}, match (transfer_plan's info without the device map), dmap, plan}. `plan` is None unless gated."""
    from .topo_sim import _family_of, exemplars

    out = {"gated": False, "why": None, "gate": {"min_sim": min_sim, "min_coverage": min_coverage},
           "exemplar": None, "match": None, "dmap": None, "plan": None}
    ex = exemplars(session, 1, index=index)
    if not ex:
        out["why"] = "no dev exemplar (after the family and near-duplicate exclusion)"
        return out
    e = ex[0]
    fam = _family_of(getattr(session, "name", None))
    ef = _family_of(e["id"])
    out["exemplar"] = {"id": e["id"], "rank": e["rank"], "sim": e["sim"], "source": e.get("source"),
                       "type": e.get("type"), "complexity": e.get("complexity"),
                       "same_family": bool(fam and ef and fam == ef)}
    if out["exemplar"]["same_family"]:                  # never: topo_sim.exemplars excludes the family
        raise AssertionError(f"exemplar {e['id']} shares the query's family")
    if e["sim"] < min_sim:
        out["why"] = f"top exemplar {e['id']} sim {e['sim']:.3f} < {min_sim}"
        return out
    ce, eref = load_exemplar(e["id"])
    plan, info = transfer_plan(session.circuit, ce, eref, use_names=use_names, tiebreak=tiebreak,
                               stq=getattr(session, "st", None))
    out["dmap"] = info.pop("dmap")
    out["match"] = info
    if info["coverage"] < min_coverage:
        out["why"] = f"match coverage {info['coverage']:.2f} < {min_coverage} (exemplar {e['id']})"
        return out
    out["gated"] = True
    out["plan"] = plan
    return out


def _orient_words(kind: str, code: str) -> str:
    """The exemplar index's orientation code ('gL dU', 'bR cU', 'V:p') as words for the transferred grid: a
    transistor's gate (base) side, and 'flipped' when its drain (collector) points against its kind's default (NMOS /
    NPN up, PMOS / PNP down); a two-terminal part's axis."""
    parts = (code or "").split()
    if parts and parts[0][:1] in ("g", "b") and len(parts[0]) == 2:
        side = parts[0][1]
        word = "base" if parts[0][0] == "b" else "gate"
        flipped = len(parts) > 1 and parts[1][1:] in ("U", "D") and \
            parts[1][1:] != ("U" if kind in ("nmos", "npn", "njfet") else "D")
        return f"{word} {side}" + (" flipped" if flipped else "")
    if code and code[0] in ("V", "H"):
        return code[0]
    return ""


def transferred_grid(session, ex: dict, *, min_coverage: float = C_MIN_COVERAGE) -> dict:
    """The exemplar's official arrangement re-keyed onto the query's devices for the draft request (LLM_SPEC R5 (b)):
    each matched query device at its counterpart's row and column of the exemplar's official drawing (the dev index's
    slot grid: 0.35-pitch clusters, as DF-X), with the counterpart's orientation; the unmatched query devices; the
    port sides and label nets of that drawing on the query's nets (transfer_plan's net map; the query's auto-named
    internal nets are left out of the label nets, as R4 leaves them out of the pinned plan). Every device is listed
    (no cut at 30). Returns {"text", "coverage", "matched", "n_q", "unmatched", "exemplar"}; text is "" when the
    match covers less than `min_coverage` of the query's devices."""
    ce, eref = load_exemplar(ex["id"])
    plan, info = transfer_plan(session.circuit, ce, eref, stq=getattr(session, "st", None))
    dmap = info["dmap"]
    bq = {d.name: d for d in session.circuit.devices}
    out = {"exemplar": ex["id"], "sim": ex["sim"], "coverage": info["coverage"], "matched": info["matched"],
           "n_q": info["n_q"], "unmatched": sorted(q for q in bq if q not in dmap), "text": ""}
    if info["coverage"] < min_coverage:
        return out
    rows: dict = {}
    for q, e in dmap.items():
        g = (ex.get("grid") or {}).get(e)
        if not g:
            continue
        r, c, _kind, code = g
        rows.setdefault(r, []).append((c, q, bq[q].kind, _orient_words(bq[q].kind, code)))
    L = [f"{ex['id']} ({ex.get('type')}, similarity {ex['sim']:.2f}); {info['coverage']:.0%} of your devices "
         "matched. Rows and columns of YOUR devices in that drawing:"]
    for r in sorted(rows):
        L.append(f"r{r}: " + " | ".join(f"c{c} {q} {k}{(' ' + o) if o else ''}" for c, q, k, o in sorted(rows[r])))
    L.append("Unmatched: " + (", ".join(out["unmatched"]) or "none"))
    if plan.get("port_side"):
        L.append("Port sides there (your nets): " + ", ".join(f"{n} {sd}" for n, sd in sorted(plan["port_side"].items())))
    lab = plan.get("label_nets") or []          # transfer_plan leaves the auto-named internal nets out (R4)
    if lab:
        L.append("Nets drawn with labels there (your nets): " + ", ".join(lab))
    out["text"] = "\n".join(L)
    return out


__all__ = ["C_MIN_COVERAGE", "C_MIN_SIM", "exemplar_transfer", "kind_class", "load_exemplar", "match", "net_map",
           "own_pairs", "transfer_plan", "transferred_grid", "wl_colors"]
