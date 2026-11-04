"""Mirror-pair detection by net-involution propagation (round 5, ALIGN review).

A differential circuit is drawn around one vertical axis: every device on one half has a mirror partner on the other
half. Starting from the differential port pairs (vin/vip, von/vop, din/dip, voutn/voutp, in1/in2 ...: names that differ
only by n/p or 1/2) and with rails and every other port fixed, the swap sigma of the two halves is extended device by
device: a device d is paired with the unique device e of the same kind and model whose pins are sigma(d)'s pins (MOS
drain/source and two-terminal ends interchangeable); each accepted pair extends sigma with the nets it binds. A device
that maps to itself lies on the axis. Ambiguous candidates are never guessed (no pair).

  detect(c, rails) -> {"pairs": [(a, b), ...], "axis": [d, ...], "sigma": {net: net}}
"""
from __future__ import annotations
import re

from .intent import _lr_rank

MOS = ("nmos", "pmos")
SWAP_ENDS = ("res", "cap", "ind")


def _sig(d, canon=False):
    """Size signature of a device. canon (round 7): a value that names the device itself (w='m5_w*1', l=m5_l - a
    netlist that gives every device its own size parameters) carries no matching information, so the device's own
    name is replaced by '@' before comparing."""
    p = d.params or {}
    keys = sorted(k for k in p if k not in ("inst",))
    if canon:
        pat = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(str(d.name)) + r"(?=_)", re.I)
        return (d.kind, str(d.model or "").lower(), tuple((k, pat.sub("@", str(p[k]))) for k in keys))
    return (d.kind, str(d.model or "").lower(), tuple((k, str(p[k])) for k in keys))


def _port_pairs(c, fixed, roles=None):
    """Differential port pairs: signal ports (when roles are given) whose names differ in one character, n/p or 1/2."""
    ports = [p.name for p in (getattr(c.interface, "ports", None) or [])] or []
    roles = roles or {}
    out, used = [], set()
    for i, a in enumerate(ports):
        for b in ports[i + 1:]:
            if a in used or b in used or a in fixed or b in fixed or len(a) != len(b):
                continue
            diff = [k for k in range(len(a)) if a[k].lower() != b[k].lower()]
            if len(diff) != 1 or not _lr_rank(a, b):
                continue
            if roles and not (roles.get(a) in ("signal_in", "signal_out")
                              and roles.get(b) in ("signal_in", "signal_out")):
                continue                  # bias pins (vbiasn / vbiasp, vbiasp1 / vbiasp2) are not a differential pair
            out.append((a, b))
            used.update((a, b))
    return out


def detect(c, rails=(), roles=None, r7=False, seed=None, refuse=None) -> dict:
    """r7 (round 7): sizes compared by canonical signature (`_sig(canon=True)`), and partnership also crosses to the
    single transistor of ANY kind on each partner's private drain node (a cascode / load above an input pair).
    seed (round 7, rf R4): {"sigma": {net: net}, "pairs": [(a, b)]} known before propagation (a commutating quad's
    main-axis map: tails swapped, outputs swapped, gate nets fixed, same-gate switches paired); None = as before.
    refuse (round 7, rf R5): a predicate (d, e) -> True for device pairs that are never partners (passive chains of
    different length); None = as before."""
    devs = [d for d in c.devices if d.pins]
    sig = (lambda d: _sig(d, canon=True)) if r7 else _sig
    ports = {p.name for p in (getattr(c.interface, "ports", None) or [])}
    fixed = set(rails)
    seeds = _port_pairs(c, fixed, roles)
    sigma = {n: n for n in fixed}
    for a, b in seeds:
        sigma[a], sigma[b] = b, a
    if seed:                 # round 7 (rf R4): the quad's map (a fixed net is its own image, no evidence)
        for x, y in (seed.get("sigma") or {}).items():
            sigma[x], sigma[y] = y, x
    roles = roles or {}
    for n in ports:          # clock / bias / rail ports are their own image; other pins are learned by propagation
        if roles.get(n) in ("clock", "bias", "supply", "ground") or (not roles and n not in {x for ab in seeds for x in ab}):
            sigma.setdefault(n, n)
    weak = {n for n, m in sigma.items() if n == m}          # identity nets: no evidence of a mirror

    def ends(d):
        if d.kind in MOS:
            return ("d", "s")
        if d.kind in SWAP_ENDS:
            return ("p", "n")
        return ()

    def options(d, e):
        """[(new sigma entries, evidence)] for each way e can be sigma(d) (straight / swapped ends); evidence = number
        of already-known non-identity nets the mapping agrees with."""
        out = []
        sw = ends(d)
        variants = [None] if not sw else [(sw[0], sw[1]), (sw[1], sw[0])]
        for var in variants:
            new, known, ok = {}, 0, True
            pairs = [(d.pins[r], e.pins.get(r)) for r in d.pins if r not in sw]
            if var:
                pairs += [(d.pins[sw[0]], e.pins.get(var[0])), (d.pins[sw[1]], e.pins.get(var[1]))]
            for x, y in pairs:
                if y is None:
                    ok = False
                    break
                s = sigma.get(x)
                if s is None and x in new:          # consistent with this option's own new entries: no evidence
                    if new[x] != y:
                        ok = False
                        break
                    continue
                if s is not None:
                    if s != y:
                        ok = False
                        break
                    # review 2: only nets mapped BEFORE this option count, and identities learned on the way
                    # (a clock net mapped to itself) are no evidence of a mirror
                    if x not in weak and s != x:
                        known += 1
                    continue
                r = sigma.get(y, new.get(y))
                if r is not None and r != x:
                    ok = False
                    break
                new[x], new[y] = y, x
            if ok:
                out.append((new, known))
        return out

    paired = {}
    for a, b in (seed or {}).get("pairs", ()):     # round 7 (rf R4): partners known from the quad
        paired[a], paired[b] = b, a
    while True:
        best = None
        for d in devs:
            if d.name in paired:
                continue
            cands = []
            for e in devs:
                if (e.name in paired) or sig(e) != sig(d) or (refuse is not None and refuse(d, e)):
                    continue
                for new, known in options(d, e):
                    if known > 0:
                        cands.append((known, e, new))
            if not cands:
                continue
            top = max(k for k, _, _ in cands)
            tops = [x for x in cands if x[0] == top]
            if len(tops) != 1:
                continue                      # ambiguous: never guessed
            if best is None or top > best[0]:
                best = (top, d, tops[0][1], tops[0][2])
        if best is None:
            break
        _, d, e, new = best
        for x, y in new.items():
            sigma.setdefault(x, y)
        paired[d.name] = e.name
        paired[e.name] = d.name
    # review 2: partnership propagates along series stacks - the same-kind, same-size device that a partner shares a
    # PRIVATE series node with (a node no other device of the pair touches) is a partner of the corresponding device
    # of the other half, even where the strict net map breaks further down (a single-ended output branch)
    by = {d.name: d for d in devs}
    rails_ = set(rails)

    def series_mates(x, other):
        dx = by[x]
        nodes = {dx.pins.get(r) for r in ends(dx)} - rails_ - set(by[other].pins.values())
        out = []
        for n in nodes:
            for e in devs:
                if e.name in (x, other) or e.kind != dx.kind or e.name in paired:
                    continue
                if n in {e.pins.get(r) for r in ends(e)}:
                    out.append(e.name)
        return sorted(set(out))
    grown = True
    while grown:
        grown = False
        for a, b in sorted({tuple(sorted((a, b))) for a, b in paired.items() if a != b}):
            ma, mb = series_mates(a, b), series_mates(b, a)
            if (len(ma) == 1 and len(mb) == 1 and ma[0] != mb[0] and sig(by[ma[0]]) == sig(by[mb[0]])
                    and ma[0] not in paired and mb[0] not in paired
                    and not (refuse is not None and refuse(by[ma[0]], by[mb[0]]))):    # round 7 (rf R5)
                paired[ma[0]], paired[mb[0]] = mb[0], ma[0]
                grown = True
    if r7:
        # round 7: across kinds on private DRAIN nodes - the only transistor with a channel end on a partner's own
        # drain node (no other device of the pair touches it) pairs with its counterpart when the sizes agree
        def drain_mate(x, other):
            dx = by[x]
            n = dx.pins.get("d")
            if n is None or n in rails_ or n in set(by[other].pins.values()):
                return None
            ms = sorted({e.name for e in devs if e.name not in (x, other) and e.kind in MOS
                         and n in (e.pins.get("d"), e.pins.get("s"))})
            return ms[0] if len(ms) == 1 else None
        grown = True
        while grown:
            grown = False
            for a, b in sorted({tuple(sorted((a, b))) for a, b in paired.items() if a != b}):
                if by[a].kind not in MOS or by[b].kind not in MOS:
                    continue
                ma, mb = drain_mate(a, b), drain_mate(b, a)
                if (ma and mb and ma != mb and ma not in paired and mb not in paired
                        and by[ma].kind == by[mb].kind and sig(by[ma]) == sig(by[mb])):
                    paired[ma], paired[mb] = mb, ma
                    grown = True
    pairs = sorted({tuple(sorted((a, b))) for a, b in paired.items() if a != b})
    axis = sorted(a for a, b in paired.items() if a == b)
    return {"pairs": pairs, "axis": axis, "sigma": sigma, "seeds": seeds}


def context_refuse(ctx):
    """Round 7 (rf R5): the partner refusal of the context's passive chains (flag chains), else None."""
    chains = getattr(ctx, "_r7_chains", None)
    return chain_refuse(chains, ctx.c) if chains else None


def add_to_context(ctx) -> list:
    """Round 5: add detected mirror pairs that the recognizer did not accept as soft pairs of the context's default
    PairSet, each joining the axis group that shares the most nets with it (one axis per group). Returns the added
    pairs. Hard pairs and existing soft pairs are never changed."""
    from probe.m3.roles import PairSet
    roles = getattr(ctx, "_r5_roles", None)
    det = detect(ctx.c, set(ctx.rm.supply) | set(ctx.rm.ground), roles, r7=getattr(ctx, "_r7_pairs", False),
                 refuse=context_refuse(ctx))
    have = set(ctx.pairs0.hard) | set(ctx.pairs0.soft)
    by = {d.name: d for d in ctx.c.devices}
    rails = set(ctx.rm.supply) | set(ctx.rm.ground)
    add = []
    for p in det["pairs"]:
        if tuple(sorted(p)) in {tuple(sorted(x)) for x in have}:
            continue
        if any(by[d].kind in ("subckt", "blackbox") for d in p):
            continue                 # blocks (gate glyphs) are drawn as a stack beside the core, not mirrored
        add.append(tuple(sorted(p)))
    if not add:
        return []
    ctx.pairs0 = PairSet(ctx.pairs0.hard, frozenset(set(ctx.pairs0.soft) | set(add)),
                         tuple(ctx.pairs0.edits) + tuple((p, "add", "mirror_detect") for p in add))

    def nets(pair):
        return {n for d in pair for n in by[d].pins.values() if n not in rails}
    groups = [list(g) for g in (ctx.groups or [])]
    for p in add:
        best, score = None, 0
        for gi, g in enumerate(groups):
            s = len(nets(p) & set().union(*(nets(q) for q in g))) if g else 0
            if s > score:
                best, score = gi, s
        if best is None:
            groups.append([p])
        else:
            groups[best].append(p)
    ctx.groups = groups
    return add


def axis_bridges(ctx) -> list:
    """Round 7 (cmp-place E, official drawings: the equaliser switch between the input-pair drains, the tank inductor
    between outp and outm - all four official drawings with such a device centre it on the axis): a device in no
    mirror pair whose two channel nets (MOS drain / source; resistor, capacitor, inductor ends) are mirror images of
    each other under its axis group's net map - built from the group's pairs, pin by pin - bridges the two halves and
    is self-symmetric. Returns [(group index of ctx.groups, device), ...]; the leaves of an intent proposal add them to
    the group's tails (probe.m3.place.leaf_spec, the W_SYM pull onto the axis). Nets that two pairs map to different
    images are ambiguous and never used."""
    from .netlist import is_ground_r3 as is_ground, is_supply
    rails = set(ctx.rm.supply) | set(ctx.rm.ground)

    def rail(n):
        return n in rails or is_ground(n) or is_supply(n)
    by = {d.name: d for d in ctx.c.devices}
    paired = {d for p in list(ctx.pairs0.hard) + list(ctx.pairs0.soft) for d in p}
    taken = {d for v in (ctx.selfs or {}).values() for d in v}
    ends = {"nmos": ("d", "s"), "pmos": ("d", "s"), "res": ("p", "n"), "cap": ("p", "n"), "ind": ("p", "n")}
    out = []
    for gi, grp in enumerate(ctx.groups or []):
        sigma, bad = {}, set()
        for a, b in grp:
            da, db = by.get(a), by.get(b)
            if da is None or db is None or da.kind != db.kind:
                continue
            for role in da.pins:
                if role == "b":
                    continue
                x, y = da.pins.get(role), db.pins.get(role)
                if x is None or y is None or x == y or rail(x) or rail(y):
                    continue
                for u, v in ((x, y), (y, x)):
                    if sigma.get(u, v) != v:
                        bad.add(u)
                    sigma[u] = v
        sigma = {u: v for u, v in sigma.items() if u not in bad and v not in bad}
        for d in ctx.c.devices:
            if d.name in paired or d.name in taken or d.kind not in ends:
                continue
            u, v = (d.pins.get(r) for r in ends[d.kind])
            if u is None or v is None or u == v or rail(u) or rail(v):
                continue
            if sigma.get(u) == v and sigma.get(v) == u:
                taken.add(d.name)
                out.append((gi, d.name))
    return out


# round 7 (rungs): drawing order of the rungs on one node pair, top to bottom (outermost from the node's devices
# first): by the kind of the rung's end member - inductor, resistor, cell, capacitor, switch - then netlist order
# (the official drawings: tank inductor, capacitor bank, varactors; resistive rungs above capacitive ones)
RUNG_KIND_RANK = {"ind": 0, "res": 1, "subckt": 2, "blackbox": 2, "cap": 3, "nmos": 4, "pmos": 4}
RUNG_MAX = 5


def bridge_rungs(ctx, max_len: int = RUNG_MAX) -> list:
    """Round 7 (rungs; refine-logs/round7 diag_wireline R1, diag_rf R3, diag_comparators E - every official drawing
    with such a structure: both equalisers, both clocked comparators, the RF band-pass filter and oscillator). A RUNG
    is a device, or a series chain of two-terminal devices and MOS channels, that connects two mirror-image nodes of
    one differential circuit: switched degeneration R - switch - R, an equalising switch, a tank inductor, a varactor
    pair, a capacitor-bank cell. The designers draw it horizontally across the symmetry axis, centred on it, one rung
    per row between the two branches, at the height of the nodes it joins.

    Mirror-image nodes (u, v): the two channel nets of one role (drain / drain, source / source) of a MOS mirror pair
    of the context (ctx.pairs0), both off the rails, and the non-rail ends of a passive pair whose other ends are
    rails. A rung on (u, v) is a simple path u -> v of at most `max_len` members, each either
      - a two-terminal device (resistor / capacitor / inductor ends) or a MOS channel (drain - source), its other pins
        (gate, bulk, substrate, centre tap) off u, v and the path's inner nodes, or
      - (a path of one) a cell instance (subckt / blackbox) with one pin on u, one on v and every other pin on a rail
        or on a port that nothing else touches (a capacitor bank with its own code pins),
    whose inner nodes are private: no terminal other than the two path members' ends touches them (a port may be one:
    vtune between a varactor pair). The members mirror about the middle (member i and member k-1-i of one kind and
    canonical size); a member in a mirror pair is paired with its mirror position only, a middle member with nobody.
    A device is in at most one rung (shorter rungs first).

    Returns [{"members": (m0, ..., mk-1) from u to v, "u": u, "v": v, "srcs": ((a, b), ...) the mirror pairs that
    give (u, v), a's net on u}, ...] in drawing order: per node pair, by RUNG_KIND_RANK of the end member, then by
    the members' first netlist position."""
    from .netlist import is_ground_r3 as is_ground, is_supply
    c = ctx.c
    rails = set(ctx.rm.supply) | set(ctx.rm.ground) | {"0"}

    def rail(n):
        return n is None or n in rails or is_ground(n) or is_supply(n)
    ports = {p.name for p in (getattr(c.interface, "ports", None) or [])}
    by = {d.name: d for d in c.devices}
    rank = {d.name: i for i, d in enumerate(c.devices)}
    pairs = [tuple(p) for p in ctx.pairs0.all_pairs()]
    partner = {}
    for a, b in pairs:
        partner[a], partner[b] = b, a
    terms = {}
    for d in c.devices:
        for r, n in d.pins.items():
            terms.setdefault(n, []).append((d.name, r))

    def ends(d):
        if d.kind in MOS:
            return ("d", "s")
        if d.kind in SWAP_ENDS:
            return ("p", "n")
        return None
    # mirror-image node pairs and the pairs that give them
    nodes = {}
    for a, b in pairs:
        da, db = by.get(a), by.get(b)
        if da is None or db is None or da.kind != db.kind:
            continue
        if da.kind in MOS:
            cand = [(da.pins.get(r), db.pins.get(r)) for r in ("d", "s")]
        elif da.kind in SWAP_ENDS:
            xa = [n for n in (da.pins.get("p"), da.pins.get("n")) if not rail(n)]
            xb = [n for n in (db.pins.get("p"), db.pins.get("n")) if not rail(n)]
            cand = [(xa[0], xb[0])] if len(xa) == 1 and len(xb) == 1 else []
        else:
            continue
        for x, y in cand:
            if x is None or y is None or x == y or rail(x) or rail(y):
                continue
            key = tuple(sorted((x, y)))
            src = (a, b) if x == key[0] else (b, a)
            nodes.setdefault(key, [])
            if src not in nodes[key]:
                nodes[key].append(src)

    def private(n, e1, r1, e2, r2):
        """n is an inner node of a path: only the two members' ends touch it (no gate, no other device)."""
        return not rail(n) and sorted(terms.get(n, [])) == sorted([(e1, r1), (e2, r2)])

    def cell_ok(d, u, v):
        pins = list(d.pins.values())
        if pins.count(u) != 1 or pins.count(v) != 1:
            return False
        for n in pins:
            if n in (u, v) or rail(n):
                continue
            if n not in ports or any(e != d.name for e, _ in terms.get(n, [])):
                return False
        return True
    found = []
    for (u, v), srcs in sorted(nodes.items(), key=lambda kv: min(rank.get(x, 0) for p in kv[1] for x in p)):
        paths = []

        def walk(n, path, used_nets):
            if len(path) >= max_len:
                return
            for e, r in sorted(terms.get(n, []), key=lambda t: (rank.get(t[0], 0), t[1])):
                d = by[e]
                if e in path:
                    continue
                en = ends(d)
                if en is None or r not in en:
                    continue
                m = d.pins.get(en[1] if r == en[0] else en[0])
                if m is None or m == n or rail(m):
                    continue
                side = [x for rr, x in d.pins.items() if rr not in en]
                if any(x in (u, v) or x in used_nets for x in side):
                    continue
                if m == v:
                    paths.append(path + [e])
                    continue
                if m in used_nets or m == u:
                    continue
                walk(m, path + [e], used_nets | {m})
        walk(u, [], {u})
        # inner nodes private (checked on the complete path: both neighbours known)
        good = []
        for p in paths:
            nets, ok, cur = [], True, u
            for i, e in enumerate(p):
                d = by[e]
                en = ends(d)
                r_in = next(rr for rr in en if d.pins.get(rr) == cur)
                r_out = en[1] if r_in == en[0] else en[0]
                nxt = d.pins[r_out]
                if i < len(p) - 1:
                    d2 = by[p[i + 1]]
                    r2 = next((rr for rr in ends(d2) if d2.pins.get(rr) == nxt), None)
                    if r2 is None or not private(nxt, e, r_out, p[i + 1], r2):
                        ok = False
                        break
                cur = nxt
            if ok:
                good.append(p)
        for d in c.devices:                   # a cell bridging the two nodes (a path of one)
            if d.kind in ("subckt", "blackbox") and d.name not in partner and cell_ok(d, u, v):
                good.append([d.name])
        for p in good:
            k = len(p)
            ok = True
            for i in range(k // 2):
                x, y = by[p[i]], by[p[k - 1 - i]]
                if x.kind != y.kind or _sig(x, canon=True)[1:] != _sig(y, canon=True)[1:]:
                    ok = False
                    break
                if (p[i] in partner or p[k - 1 - i] in partner) and partner.get(p[i]) != p[k - 1 - i]:
                    ok = False
                    break
            if ok and k % 2 == 1 and p[k // 2] in partner:
                ok = False
            if ok:
                found.append((u, v, tuple(p), tuple(srcs)))
    out, taken = [], set()
    for u, v, p, srcs in sorted(found, key=lambda t: (len(t[2]), min(rank[x] for x in t[2]))):
        if taken & set(p):
            continue
        taken |= set(p)
        out.append({"members": p, "u": u, "v": v, "srcs": srcs})
    keyof = {}
    for g in out:
        keyof.setdefault((g["u"], g["v"]), len(keyof))
    out.sort(key=lambda g: (keyof[(g["u"], g["v"])], RUNG_KIND_RANK.get(by[g["members"][0]].kind, 5),
                            min(rank[x] for x in g["members"])))
    return out


def apply_rungs(ctx, rungs) -> dict:
    """Round 7 (rungs): the rungs (bridge_rungs) leave the stage hierarchy - no leaf places them; probe.m3.place.
    place_rungs (compose) draws each in a row of its own across the symmetry axis of its source pair, and the leaves
    keep that row free between the source pairs above and below it (place.rung_gaps) - and their two-terminal
    members become horizontal (ctx.infos and ctx._r7_rung_infos: upper = the net towards u, lower = the net towards
    v, vertical False, not flippable). Stages left empty are dropped and Z-src is recomputed on the new stages (as
    apply_replicas). Sets ctx._r7_rungs; returns a report."""
    from probe.m3.hierarchy import Hierarchy, Unit, zsrc
    from probe.m3.labels import label_space
    from .place import DevInfo
    if not rungs:
        return {}
    mem = {m for g in rungs for m in g["members"]}
    infos = {}
    for g in rungs:
        cur = g["u"]
        for m in g["members"]:
            d = ctx.by[m]
            en = ("d", "s") if d.kind in MOS else ("p", "n") if d.kind in SWAP_ENDS else None
            if en is None:
                continue                          # a cell: drawn as its block symbol, centred on the axis
            r_in = next(r for r in en if d.pins.get(r) == cur)
            nxt = d.pins[en[1] if r_in == en[0] else en[0]]
            infos[m] = DevInfo(m, d.kind, cur, nxt, False, False)
            cur = nxt
    ctx.infos.update(infos)
    h = ctx.h
    dk = ctx.rm.res["dk"]
    kind = {d.name: d.kind for d in ctx.c.devices}
    raw = []
    for s in h.stage_ids:
        u = h.units[s]
        devs = [d for d in u.devices if d not in mem]
        if devs:
            devs = sorted(devs, key=lambda d: ctx.rank[d])
            raw.append((tuple(sorted(str(dk.get(d, "")) for d in devs)), ctx.rank[devs[0]], devs, u.role))
    raw.sort(key=lambda t: (t[0], t[1]))
    units, ids, stage_of = {}, [], {}
    for i, (sig, _, devs, role) in enumerate(raw):
        uid = f"S{i + 1}"
        units[uid] = Unit(uid, tuple(devs), role, sig, sum(1 for d in devs if kind[d] != "cap"))
        ids.append(uid)
        for d in devs:
            stage_of[d] = uid
    ctx.h = Hierarchy(units=units, stage_ids=ids, relations=tuple(d for d in h.relations if d not in mem),
                      stage_of=stage_of, kind_of=h.kind_of)
    if getattr(ctx, "_r7_replicas", None):
        # stage ids set before this step (apply_replicas) follow their devices to the renumbered stages
        new_id = {s: stage_of[next(d for d in h.units[s].devices if d not in mem)] for s in h.stage_ids
                  if any(d not in mem for d in h.units[s].devices)}
        ctx._r7_replicas = [new_id[s] for s in ctx._r7_replicas if s in new_id]
        ctx._r7_replica_devs = [tuple(d for d in rd if d not in mem) for rd in (ctx._r7_replica_devs or ())]
    ctx._r7_rungs = tuple({**g, "members": tuple(g["members"]), "srcs": tuple(g["srcs"])} for g in rungs)
    ctx._r7_rung_infos = infos
    with ctx.rails_ctx():
        ctx.z = zsrc(ctx.c, ctx.rm, ctx.st, ctx.groups, ctx.h, ctx.rank, ctx.sroles_nl, use_names=ctx.cfg.use_names)
        gfree = label_space(ctx.c, "g_free")
        ctx.eligible = tuple(n for n in gfree if n not in ctx.z.main_path) if ctx.cfg.labels != "g_free_full" \
            else tuple(gfree)
    return {"rungs": [[list(g["members"]), g["u"], g["v"]] for g in rungs], "stages": len(ids)}


def unify_axis_groups(ctx, axis_groups) -> list:
    """Round 5 (review 2): the pair groups of the placement model (one symmetry axis per group and leaf) that belong
    to stages of ONE intent axis group (stages joined by nets: one differential signal path) are merged into one group,
    so that every mirror pair of the path shares one axis, as in the official drawings (the recognizer may split a
    comparator's input pair and its latch into two groups). Self-symmetric devices follow their group. Returns the
    merges made ([(old group indices) ...])."""
    stage_of = ctx.h.stage_of
    groups = [list(g) for g in (ctx.groups or [])]
    if len(groups) < 2:
        return []
    owner = {}
    for ai, ag in enumerate(axis_groups):
        for st in ag:
            owner[st] = ai
    gk = []
    for g in groups:
        ks = {owner.get(stage_of.get(d)) for p in g for d in p} - {None}
        gk.append(ks.pop() if len(ks) == 1 else None)
    merged, done = [], []
    by_key = {}
    for gi, k in enumerate(gk):
        if k is None:
            merged.append(gi)
            continue
        by_key.setdefault(k, []).append(gi)
    new_groups, remap = [], {}
    for gi in range(len(groups)):
        k = gk[gi]
        if k is not None and by_key[k][0] != gi:
            continue
        idx = len(new_groups)
        members = by_key[k] if k is not None else [gi]
        new_groups.append([p for m in members for p in groups[m]])
        for m in members:
            remap[m] = idx
        if len(members) > 1:
            done.append(tuple(members))
    if not done:
        return []
    selfs = {}
    for gi, devs in (ctx.selfs or {}).items():
        selfs.setdefault(remap.get(gi, gi), []).extend(d for d in devs if d not in selfs.get(remap.get(gi, gi), []))
    ctx.groups = new_groups
    ctx.selfs = selfs
    return done


def replica_cells(ctx) -> list:
    """Round 7 (R2, flag replicas; official wireline VGAs): parallel copies of one differential cell inside one pair
    group - the gain steps of a variable-gain amplifier: same devices and sizes, gates on the same input nets, drains on
    the same output nets, their own internal nodes and their own tail chain to the rail. The designers draw them side by
    side in one row, each mirrored about its own axis with its tail chain under that axis.

    Within a pair group, two pairs are linked only through a shared internal net (neither port nor rail); linked pairs
    form a cell. Cells with one signature - the multiset of (kind, size, the device's pins on ports / rails) - are
    replicas (their internal nets are disjoint by construction). A replica's tail chain is the group's self device on
    one of its internal nodes plus its private series successors down to a rail. A replica whose chain holds a device
    gated by a net nothing outside that chain uses is switched (its switch: that net). Returns
    [{"group", "pairs", "chain", "switch"}, ...] in drawing order - always-on cells first, then switched cells by switch
    net, ties canonical - or [] (no group with exactly one replicated cell type of two or more copies)."""
    c = ctx.c
    by = {d.name: d for d in c.devices}
    rails = set(ctx.rm.supply) | set(ctx.rm.ground)
    ports = {p.name for p in (getattr(c.interface, "ports", None) or [])}
    rank = getattr(ctx, "rank", None) or {d.name: i for i, d in enumerate(c.devices)}

    def internal(d):
        return {n for r, n in by[d].pins.items() if r != "b" and n not in rails and n not in ports}

    def outer(d):
        return tuple(sorted((r, n) for r, n in by[d].pins.items() if n in rails or n in ports))

    terms = {}
    for d in c.devices:
        for r, n in d.pins.items():
            if r != "b":
                terms.setdefault(n, []).append(d.name)
    infos = ctx.infos or {}

    def chain_from(head):
        out, cur = [], head
        while cur is not None and cur not in out:
            out.append(cur)
            inf = infos.get(cur)
            if inf is None or not inf.vertical or inf.lower is None or inf.lower in rails:
                break
            n = inf.lower
            nxt = [e for e in terms.get(n, []) if e != cur and infos.get(e) is not None and infos[e].upper == n]
            cur = nxt[0] if len(terms.get(n, [])) == 2 and len(nxt) == 1 else None
        return out

    for gi, grp in enumerate(ctx.groups or []):
        prs = sorted({tuple(sorted(p)) for p in grp})
        if len(prs) < 2:
            continue
        parent = list(range(len(prs)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        nets = [set().union(*(internal(d) for d in p)) for p in prs]
        for i in range(len(prs)):
            for j in range(i + 1, len(prs)):
                if nets[i] & nets[j]:
                    parent[find(i)] = find(j)
        comps = {}
        for i, p in enumerate(prs):
            comps.setdefault(find(i), []).append(p)
        by_sig = {}
        for comp in comps.values():
            s = tuple(sorted((by[d].kind, _sig(by[d], canon=True), outer(d)) for p in comp for d in p))
            by_sig.setdefault(s, []).append(comp)
        reps = [cs for cs in by_sig.values() if len(cs) >= 2]
        if len(reps) != 1:
            continue
        selfs = list((ctx.selfs or {}).get(gi, []))
        paired = {x for p in prs for x in p}
        cells, used = [], set()
        for comp in reps[0]:
            cn = set().union(*(internal(d) for p in comp for d in p))
            heads = [s for s in selfs if internal(s) & cn]
            if len(heads) > 1 or used & set(heads):
                cells = []
                break
            chain = chain_from(heads[0]) if heads else []
            if used & set(chain) or paired & set(chain):     # chains private to their cell, never paired devices
                cells = []
                break
            used.update(chain)
            inside = {d for p in comp for d in p} | set(chain)
            sw = sorted({by[d].pins.get("g") for d in chain if by[d].kind in MOS
                         and by[d].pins.get("g") not in rails
                         and all(e.name in chain for e in c.devices if e.pins.get("g") == by[d].pins.get("g"))})
            cells.append({"group": gi, "pairs": sorted(comp), "chain": chain, "switch": sw[0] if sw else None,
                          "devices": sorted(inside, key=lambda d: rank.get(d, 0))})
        if len(cells) < 2:
            continue
        cells.sort(key=lambda r: (r["switch"] is not None, str(r["switch"] or ""), min(rank.get(d, 0)
                                                                                     for d in r["devices"])))
        return cells
    return []


def apply_replicas(ctx, cells) -> dict:
    """Round 7 (R2): draw replica cells side by side, one axis each. (1) The pair group that holds them is split into
    one group per cell (the group's other pairs - the shared loads - go with the first cell, under which the designers
    draw them), each with its chain as self-symmetric devices; (2) the stages are re-cut so that each cell plus its
    chain (the first one also with the loads) is one stage, every other device keeping its stage; (3) Z-src is
    recomputed on the new stages (analysis only). Sets ctx._r7_replicas = the cells' stage ids in drawing order (read
    by n2s.intent.rule_intent). Returns a report."""
    from probe.m3.hierarchy import Hierarchy, Unit, zsrc
    from probe.m3.labels import label_space
    if not cells:
        return {}
    gi = cells[0]["group"]
    groups = [list(g) for g in (ctx.groups or [])]
    selfs = {k: list(v) for k, v in (ctx.selfs or {}).items()}
    cell_pairs = {tuple(sorted(p)) for r in cells for p in r["pairs"]}
    rest = [tuple(sorted(p)) for p in groups[gi] if tuple(sorted(p)) not in cell_pairs]
    new_groups, new_selfs = [], {}
    for k, g in enumerate(groups):
        if k == gi:
            continue
        if k in selfs:
            new_selfs[len(new_groups)] = selfs[k]
        new_groups.append(g)
    chained = {d for r in cells for d in r["chain"]}
    others = [d for d in selfs.get(gi, []) if d not in chained]
    first = len(new_groups)
    for j, r in enumerate(cells):
        new_selfs[len(new_groups)] = list(r["chain"]) + (others if j == 0 else [])
        new_groups.append(list(r["pairs"]) + (rest if j == 0 else []))
    ctx.groups, ctx.selfs = new_groups, new_selfs
    # stages
    h = ctx.h
    owner = {d: j for j, r in enumerate(cells) for d in r["devices"]}
    for p in rest:
        for d in p:
            owner.setdefault(d, 0)
    parts, cellparts, role_of = [], {j: [] for j in range(len(cells))}, {}
    for s in h.stage_ids:
        u = h.units[s]
        mine = [d for d in u.devices if d not in owner]
        for d in u.devices:
            if d in owner:
                cellparts[owner[d]].append(d)
                role_of.setdefault(owner[d], u.role)
        if mine:
            parts.append((mine, u.role, None))
    for j in range(len(cells)):
        if cellparts[j]:
            parts.append((cellparts[j], role_of.get(j, "other"), j))
    dk = ctx.rm.res["dk"]
    kind = {d.name: d.kind for d in ctx.c.devices}
    raw = []
    for devs, role, j in parts:
        devs = sorted(devs, key=lambda d: ctx.rank[d])
        raw.append((tuple(sorted(str(dk.get(d, "")) for d in devs)), ctx.rank[devs[0]], devs, role, j))
    raw.sort(key=lambda t: (t[0], t[1]))
    units, ids, stage_of, rep_ids = {}, [], {}, {}
    for i, (sig, _, devs, role, j) in enumerate(raw):
        uid = f"S{i + 1}"
        units[uid] = Unit(uid, tuple(devs), role, sig, sum(1 for d in devs if kind[d] != "cap"))
        ids.append(uid)
        for d in devs:
            stage_of[d] = uid
        if j is not None:
            rep_ids[j] = uid
    ctx.h = Hierarchy(units=units, stage_ids=ids, relations=h.relations, stage_of=stage_of, kind_of=h.kind_of)
    ctx._r7_replicas = [rep_ids[j] for j in range(len(cells)) if j in rep_ids]
    # the cells' devices in drawing order: a leaf holding two of them keeps them side by side (probe.m3.place.leaf_spec)
    ctx._r7_replica_devs = [tuple(units[rep_ids[j]].devices) for j in range(len(cells)) if j in rep_ids]
    with ctx.rails_ctx():
        ctx.z = zsrc(ctx.c, ctx.rm, ctx.st, ctx.groups, ctx.h, ctx.rank, ctx.sroles_nl, use_names=ctx.cfg.use_names)
        gfree = label_space(ctx.c, "g_free")
        ctx.eligible = tuple(n for n in gfree if n not in ctx.z.main_path) if ctx.cfg.labels != "g_free_full" \
            else tuple(gfree)
    return {"cells": [{k: r[k] for k in ("pairs", "chain", "switch")} for r in cells],
            "stages": ctx._r7_replicas, "groups": first}


def passive_chains(c, rails=(), ports=None) -> list:
    """Round 7 (rf R5): supply-to-node passive chains - two or more two-terminal passives in series through private
    nodes (a non-rail, non-port node whose only terminals, substrate / centre-tap pins aside, are the ends of two
    chain members) with exactly one rail end. Returns [{"members": [...], "nodes": [rail, n1, ..., end], "rail":
    rail, "end": end}, ...], members and nodes ordered from the rail end (empty when there is none)."""
    from .netlist import is_ground_r3 as is_ground, is_supply
    rails = set(rails) | {"0"}
    if ports is None:
        ports = {p.name for p in (getattr(c.interface, "ports", None) or [])}

    def rail(n):
        return n in rails or is_ground(n) or is_supply(n)
    two = {d.name: d for d in c.devices if d.kind in SWAP_ENDS and d.pins.get("p") is not None
           and d.pins.get("n") is not None and d.pins["p"] != d.pins["n"]}
    terms = {}
    for d in c.devices:
        for r, n in d.pins.items():
            if r not in ("b", "ct"):
                terms.setdefault(n, []).append((d.name, r))
    private = {}
    for n, ts in terms.items():
        if rail(n) or n in ports or len(ts) != 2:
            continue
        (a, ra), (b, rb) = ts
        if a != b and a in two and b in two and ra in ("p", "n") and rb in ("p", "n"):
            private[n] = (a, b)
    adj = {}
    for n, (a, b) in private.items():
        adj.setdefault(a, []).append((b, n))
        adj.setdefault(b, []).append((a, n))
    out, seen = [], set()
    for start in sorted(adj):
        if start in seen:
            continue
        comp, stack = set(), [start]
        while stack:
            x = stack.pop()
            if x not in comp:
                comp.add(x)
                stack.extend(y for y, _ in adj[x])
        seen |= comp
        if any(len(adj[x]) > 2 for x in comp) or sum(len(adj[x]) for x in comp) != 2 * (len(comp) - 1):
            continue                          # not a simple path
        ends = [x for x in comp if len(adj[x]) == 1]
        if len(ends) != 2:
            continue

        def outer(x):                         # the net of an end member that is not a private node
            inner = {n for _, n in adj[x]}
            return next(n for n in (two[x].pins["p"], two[x].pins["n"]) if n not in inner)
        e0, e1 = outer(ends[0]), outer(ends[1])
        if rail(e0) == rail(e1):
            continue                          # exactly one rail end
        first = ends[0] if rail(e0) else ends[1]
        members, nodes, prev = [first], [e0 if rail(e0) else e1], None
        while True:
            x = members[-1]
            nxt = [(y, n) for y, n in adj[x] if y != prev]
            if not nxt:
                break
            y, n = nxt[0]
            nodes.append(n)
            prev = x
            members.append(y)
        nodes.append(e1 if rail(e0) else e0)
        out.append({"members": members, "nodes": nodes, "rail": nodes[0], "end": nodes[-1]})
    return out


def chain_edges(chains, ground=()) -> list:
    """Round 7 (rf R5): current-flow edges (upper net, lower net) along each passive chain: from a supply end down to
    its signal node, from the signal node down to a ground end."""
    from .netlist import is_ground_r3 as is_ground
    out = []
    for ch in chains:
        ns = ch["nodes"]
        if ch["rail"] in set(ground) or is_ground(ch["rail"]) or ch["rail"] == "0":
            ns = ns[::-1]
        out += list(zip(ns, ns[1:]))
    return out


def chain_refuse(chains, c):
    """Round 7 (rf R5): predicate (d, e) -> True when two passives are never mirror partners member by member: a chain
    member and a passive that is not one, or members of chains whose signature sequences differ, or members at
    different positions of their chains."""
    by = {d.name: d for d in c.devices}
    key = {}
    for ch in chains:
        sigs = tuple(_sig(by[m], canon=True) for m in ch["members"])
        for i, m in enumerate(ch["members"]):
            key[m] = (sigs, i)

    def refuse(d, e):
        if d.kind not in SWAP_ENDS or e.kind not in SWAP_ENDS or (d.name not in key and e.name not in key):
            return False
        return key.get(d.name) != key.get(e.name)
    return refuse


def quads(c, rails=()) -> list:
    """Round 7 (rf R4): commutating quads (a Gilbert cell's switching core) as [((a1, b1), (a2, b2)), ...] - two
    source-coupled pairs of one MOS kind and one size (each on its own non-rail tail, different gates, different
    drains) whose drains are the same two nodes and whose gates are the same two nets, cross-connected: the
    same-gate device of the second pair has the other drain (parallel pairs are not a quad)."""
    from .netlist import is_ground_r3 as is_ground, is_supply
    rails = set(rails) | {"0"}

    def rail(n):
        return n is None or n in rails or is_ground(n) or is_supply(n)
    ms = [d for d in c.devices if d.kind in MOS]
    sc = []
    for i, a in enumerate(ms):
        for b in ms[i + 1:]:
            s = a.pins.get("s")
            if (a.kind == b.kind and s == b.pins.get("s") and not rail(s) and a.pins.get("g") != b.pins.get("g")
                    and a.pins.get("d") != b.pins.get("d") and not rail(a.pins.get("d")) and not rail(b.pins.get("d"))
                    and _sig(a, canon=True)[1:] == _sig(b, canon=True)[1:]):
                sc.append((a, b))
    out = []
    for i, (a1, b1) in enumerate(sc):
        for a2, b2 in sc[i + 1:]:
            if (a1.kind != a2.kind or a1.pins["s"] == a2.pins["s"] or {a1.name, b1.name} & {a2.name, b2.name}
                    or _sig(a1, canon=True)[1:] != _sig(a2, canon=True)[1:]):
                continue
            if {a1.pins["d"], b1.pins["d"]} != {a2.pins["d"], b2.pins["d"]}:
                continue
            if {a1.pins["g"], b1.pins["g"]} != {a2.pins["g"], b2.pins["g"]}:
                continue
            m = a2 if a2.pins["g"] == a1.pins["g"] else b2
            if m.pins["d"] == a1.pins["d"]:
                continue                      # parallel pairs, not commutating
            out.append(((a1.name, b1.name), (a2.name, b2.name)))
    return out


def nest_quads(ctx, it=None) -> list:
    """Round 7 (rf R4, flag quad; official drawings: a Gilbert cell's two source-coupled pairs side by side in one row,
    each mirrored about its own local axis with its tail on that axis, the two pairs mirror images of each other about
    the main axis). For every commutating quad whose two pairs are pairs of the context: the main-axis map (tails
    swapped, outputs swapped, gate nets fixed, same-gate switches paired) is propagated by `detect(seed=...)`; the
    pair group holding the quad becomes three groups - G1 = [P1] with P1's tail as its axis device, G2 = [P2] with
    P2's tail, G0 = the group's other pairs plus the main-axis pairs (soft) - and the main pairs join the context's
    soft pairs and the intent's pairs. Records ctx._r7_quads [(P1, P2, G0 index)] for the leaf model and
    it.quads [[P1, P2]] for the objective. Must run after `unify_axis_groups` (which would merge the groups again).
    Returns the quads nested."""
    from probe.m3.roles import PairSet
    rails = set(ctx.rm.supply) | set(ctx.rm.ground)
    by = {d.name: d for d in ctx.c.devices}
    norm = lambda p: tuple(sorted(p))   # noqa: E731
    have = {norm(p) for p in set(ctx.pairs0.hard) | set(ctx.pairs0.soft)}
    groups = [list(g) for g in (ctx.groups or [])]
    selfs = {gi: list(v) for gi, v in (ctx.selfs or {}).items()}
    done, add, quad_rec = [], [], []
    for P1, P2 in quads(ctx.c, rails):
        if norm(P1) not in have or norm(P2) not in have:
            continue
        gi = next((k for k, g in enumerate(groups) if norm(P1) in {norm(p) for p in g}
                   and norm(P2) in {norm(p) for p in g}), None)
        if gi is None:
            continue
        a1, b1 = P1
        g = {by[x].pins["g"]: x for x in P2}
        ma1, mb1 = g[by[a1].pins["g"]], g[by[b1].pins["g"]]
        t1, t2 = by[a1].pins["s"], by[P2[0]].pins["s"]
        seed = {"sigma": {t1: t2, by[a1].pins["d"]: by[b1].pins["d"], by[a1].pins["g"]: by[a1].pins["g"],
                          by[b1].pins["g"]: by[b1].pins["g"]}, "pairs": [(a1, ma1), (b1, mb1)]}
        det = detect(ctx.c, rails, getattr(ctx, "_r5_roles", None), r7=getattr(ctx, "_r7_pairs", False), seed=seed,
                     refuse=context_refuse(ctx))
        main = [norm(p) for p in det["pairs"]
                if not any(by[x].kind == "blackbox" or (by[x].kind == "subckt" and len(by[x].pins) > 2) for x in p)]
        old = [norm(p) for p in groups[gi]]
        local = {norm(P1), norm(P2)}
        g0 = [p for p in old if p not in local] + [p for p in main if p not in old and p not in local]
        tails = []
        for P, t in ((P1, t1), (P2, t2)):
            ts = [d.name for d in ctx.c.devices if d.kind in MOS and d.name not in P and d.pins.get("d") == t]
            tails.append(ts[0] if len(ts) == 1 else None)
        k1, k2 = len(groups), len(groups) + 1
        groups[gi] = g0
        groups += [[norm(P1)], [norm(P2)]]
        s0 = [d for d in selfs.get(gi, []) if d not in tails and not any(d in p for p in g0)]
        selfs[gi] = s0
        if not s0:
            selfs.pop(gi)
        for k, t in ((k1, tails[0]), (k2, tails[1])):     # each tail on its pair's local axis
            if t is not None:
                selfs[k] = [t]
        add += [p for p in main if p not in have and p not in add]
        quad_rec.append((norm(P1), norm(P2), gi))
        done.append((P1, P2))
        ctx._r7_quad_sigma = dict(det["sigma"])     # the main-axis net map (for axis devices of other rules)
    if not done:
        return []
    ctx.groups = groups
    ctx.selfs = selfs
    if add:
        ctx.pairs0 = PairSet(ctx.pairs0.hard, frozenset(set(ctx.pairs0.soft) | set(add)),
                             tuple(ctx.pairs0.edits) + tuple((p, "add", "quad_main") for p in add))
    ctx._r7_quads = tuple(quad_rec)
    if it is not None:
        cur = {norm(p) for p in it.pairs}
        it.pairs = [list(p) for p in sorted(cur | set(add))]
        it.quads = [[list(p1), list(p2)] for p1, p2, _ in quad_rec]
        it.repairs.append("r7: commutating quad(s) nested: " + "; ".join(f"{p1}|{p2}" for p1, p2 in done))
    return done


__all__ = ["detect", "add_to_context", "unify_axis_groups", "replica_cells", "apply_replicas",
           "passive_chains", "chain_edges", "chain_refuse", "quads", "nest_quads"]
