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


def detect(c, rails=(), roles=None, r7=False) -> dict:
    """r7 (round 7): sizes compared by canonical signature (`_sig(canon=True)`), and partnership also crosses to the
    single transistor of ANY kind on each partner's private drain node (a cascode / load above an input pair)."""
    devs = [d for d in c.devices if d.pins]
    sig = (lambda d: _sig(d, canon=True)) if r7 else _sig
    ports = {p.name for p in (getattr(c.interface, "ports", None) or [])}
    fixed = set(rails)
    seeds = _port_pairs(c, fixed, roles)
    sigma = {n: n for n in fixed}
    for a, b in seeds:
        sigma[a], sigma[b] = b, a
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
    while True:
        best = None
        for d in devs:
            if d.name in paired:
                continue
            cands = []
            for e in devs:
                if (e.name in paired) or sig(e) != sig(d):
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
                    and ma[0] not in paired and mb[0] not in paired):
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


def add_to_context(ctx) -> list:
    """Round 5: add detected mirror pairs that the recognizer did not accept as soft pairs of the context's default
    PairSet, each joining the axis group that shares the most nets with it (one axis per group). Returns the added
    pairs. Hard pairs and existing soft pairs are never changed."""
    from probe.m3.roles import PairSet
    roles = getattr(ctx, "_r5_roles", None)
    det = detect(ctx.c, set(ctx.rm.supply) | set(ctx.rm.ground), roles, r7=getattr(ctx, "_r7_pairs", False))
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
    from .netlist import is_ground, is_supply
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


__all__ = ["detect", "add_to_context", "unify_axis_groups", "replica_cells", "apply_replicas"]
