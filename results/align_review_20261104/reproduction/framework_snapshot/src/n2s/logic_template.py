"""Gate-network drawing template (round 5, review 2: the official ALIGN clock generator).

A circuit made only of logic gates (kept standard cells drawn as inverter / NAND / NOR glyphs, n2s.cell_symbols) is
drawn by designers as a logic diagram: signals flow left to right by logic depth, gates that feed each other (a
cross-coupled latch, two gates coupled through delay chains) are stacked in ONE column with their delay chains
beside them, and parallel branches are stacked vertically. A single row of gates joined by name labels (what the
block placer produces for a gate-only netlist) reads nothing like it.

`placement(ctx)` returns an n2s Placement or None (not a gate-only circuit). Layering: strongly connected components
of the gate graph (output net -> gates using it as an input) are condensed, components get the longest-path depth
from the primary inputs as their layer; inside a component the multi-input gates ('anchors') share the component's
first column, stacked, and every chain of single-input gates between two anchors runs in its own row between them,
in the following columns. Components of one layer are stacked by the mean row of their predecessors.
"""
from __future__ import annotations

import copy

GATES = ("inv", "nand", "nor")


def detect(c, rails=()):
    """{gate: (input nets, output net)} when every device is a gate glyph, else None."""
    from .cell_symbols import cell_function
    from .sc_template import formal_role_map
    fns = {str(k).lower(): cell_function(v) for k, v in (c.subckts or {}).items()}
    out = {}
    for d in c.devices:
        fn = fns.get(str(d.model).lower()) if d.kind == "subckt" else None
        if not fn or fn.get("kind") not in GATES:
            return None
        names = list(getattr(d, "pin_names", None) or [])
        if len(names) != len(d.pins):
            return None
        definition = next((v for k, v in c.subckts.items() if str(k).lower() == str(d.model).lower()), None)
        role = formal_role_map(d, getattr(definition, "ports", ()))
        if role is None:
            return None
        try:
            ins = [d.pins[role[n]] for n in fn["in"]]
            outn = [d.pins[role[n]] for n in fn["out"]]
        except KeyError:
            return None
        if len(outn) != 1:
            return None
        out[d.name] = (ins, outn[0])
    return out if len(out) >= 3 else None


def _sccs(nodes, succ):
    """Tarjan's strongly connected components in a deterministic order (nodes in the given order)."""
    index, low, on, stack, comps = {}, {}, set(), [], []
    counter = [0]

    def visit(v):
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on.add(v)
        for w in succ[v]:
            if w not in index:
                visit(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                on.discard(w)
                comp.append(w)
                if w == v:
                    break
            comps.append(sorted(comp, key=nodes.index))
    for v in nodes:
        if v not in index:
            visit(v)
    return comps


def layout(gates, order, feeders=True):
    """{gate: (row, col)} (see module doc). Single inverters outside any loop are 'feeders': they sit in the column
    just left of the gates they drive (an inverted input next to the gate it feeds), at the mean row of those gates;
    the logic depth that orders the columns counts loops and multi-input gates only. feeders=False keeps the plain
    longest-path layering (every gate its own level)."""
    nodes = [g for g in order if g in gates]
    succ = {g: [h for h in nodes if h != g and gates[g][1] in gates[h][0]] for g in nodes}
    pred = {g: [h for h in nodes if g in succ[h]] for g in nodes}
    comps = _sccs(nodes, succ)
    comp_of = {g: i for i, cmp in enumerate(comps) for g in cmp}
    feeder = {i for i, cmp in enumerate(comps) if feeders and len(cmp) == 1 and len(gates[cmp[0]][0]) == 1}
    core = [i for i in range(len(comps)) if i not in feeder]

    def core_preds(i, seen=None):
        """components (not feeders) that reach component i, looking through feeders"""
        seen = set() if seen is None else seen
        out = set()
        for g in comps[i]:
            for h in pred[g]:
                j = comp_of[h]
                if j == i or j in seen:
                    continue
                seen.add(j)
                out |= core_preds(j, seen) if j in feeder else {j}
        return out
    cpred = {i: sorted(core_preds(i)) for i in core}
    layer = {}

    def lay(i):
        if i not in layer:
            layer[i] = 0
            layer[i] = 0 if not cpred[i] else 1 + max(lay(j) for j in cpred[i])
        return layer[i]
    for i in core:
        lay(i)
    # inside each component: anchors (multi-input gates, or gates fed from outside) stacked; chains between them
    local = {}
    for i in core:
        cmp = comps[i]
        if len(cmp) == 1:
            local[i] = ({cmp[0]: (0, 0)}, 1, 1)
            continue
        ext = {g for g in cmp if any(comp_of[h] != i for h in pred[g]) or
               any(n not in {gates[h][1] for h in nodes} for n in gates[g][0])}
        anchors = [g for g in cmp if len(gates[g][0]) >= 2] or [g for g in cmp if g in ext] or cmp[:1]
        chains = []
        for a in anchors:
            for s_ in succ[a]:
                if comp_of[s_] != i or s_ in anchors:
                    continue
                chain, cur, seen = [], s_, set()
                while cur not in anchors and cur not in seen and comp_of[cur] == i:
                    seen.add(cur)
                    chain.append(cur)
                    nxt = [h for h in succ[cur] if comp_of[h] == i]
                    if len(nxt) != 1:
                        break
                    cur = nxt[0]
                chains.append((a, chain))
        pos = {}
        row = 0
        for a in anchors:
            pos[a] = (row, 0)
            row += 1
            for src, chain in chains:                 # chains leaving this anchor run in the rows below it
                if src == a and chain:
                    for j, g in enumerate(chain):
                        if g not in pos:
                            pos[g] = (row, 1 + j)
                    row += 1
        for g in cmp:                                  # anything left (unusual cycles): one more row
            if g not in pos:
                pos[g] = (row, 1)
                row += 1
        local[i] = (pos, row, 1 + max(c for _, c in pos.values()))
    n_layers = 1 + max(layer.values()) if layer else 1
    lw = [max([local[i][2] for i in core if layer[i] == L] or [1]) for L in range(n_layers)]
    fcol = 1 if feeder else 0                          # one feeder column in front of every layer
    x0 = [sum(lw[:L]) + fcol * (L + 1) for L in range(n_layers)]
    place = {}
    for L in range(n_layers):
        cs = [i for i in core if layer[i] == L]

        def bary(i):
            ys = [place[h][0] for g in comps[i] for h in pred[g] if h in place]
            return (sum(ys) / len(ys) if ys else 0.0, nodes.index(comps[i][0]))
        cs.sort(key=bary)
        r = 0
        for i in cs:
            want = int(round(bary(i)[0])) if L > 0 else r
            r = max(r, want)
            pos, h, _ = local[i]
            for g, (rr, cc) in pos.items():
                place[g] = (r + rr, x0[L] + cc)
            r += h + 1
    # feeders: the column left of the first core gate they reach (through other feeders), at the mean row of the
    # gates they drive; feeders of nothing (output inverters) right of their driver
    def reach(g, seen=()):
        out = []
        for h in succ[g]:
            if h in seen:
                continue
            out += [h] if comp_of[h] not in feeder else reach(h, seen + (g,))
        return out
    for i in sorted(feeder, key=lambda i: nodes.index(comps[i][0])):
        g = comps[i][0]
        tg = [h for h in reach(g) if h in place]
        if tg:
            c = min(place[h][1] for h in tg) - 1
            want = int(round(sum(place[h][0] for h in succ[g] if h in place) / max(1, len([h for h in succ[g] if h in place]))
                             if any(h in place for h in succ[g]) else sum(place[h][0] for h in tg) / len(tg)))
        else:
            src = [place[h] for h in pred[g] if h in place]
            if not src:
                continue
            c, want = src[0][1] + 1, src[0][0]
        taken = set(place.values())
        r = want
        for k in range(0, 64):
            for cand in (want + k, want - k):
                if cand >= 0 and (cand, c) not in taken:
                    r = cand
                    break
            else:
                continue
            break
        place[g] = (r, c)
    for g in nodes:                                    # isolated feeders (no placed neighbour)
        if g not in place:
            place[g] = (1 + max([r for r, _ in place.values()] or [0]), 0)
    return place


def placements(ctx):
    """Variants of the template (stacking only; feeders moved beside the gates they drive), as candidates. Round 7
    (flag logicloop, ctx._r7_logicloop): the latch-with-delay-chains diagram (layout_loops) is proposed first."""
    out = []
    if getattr(ctx, "_r7_logicloop", False):          # round 7: candidate convention (gate pending)
        pl = placement(ctx, loops=True)
        if pl is not None:
            out.append(pl)
    for feeders in (False, True):
        pl = placement(ctx, feeders)
        if pl is not None and all(pl.row != o.row or pl.col != o.col for o in out):
            out.append(pl)
    return out


def placement(ctx, feeders=False, loops=False):
    """Placement of the template for the analysis context `ctx` (probe.m3.context), or None. loops (round 7): the
    layout of layout_loops, its left-pointing chains and mirrored lower halves as glyph flips (drawn when the
    representation allows gate-glyph flips, n2s.config.Repr.gate_flip)."""
    from .place import Placement
    gates = detect(ctx.c)
    if gates is None:
        return None
    order = [d.name for d in ctx.c.devices]
    fh, fv = set(), set()
    if loops:                                          # round 7 (flag logicloop)
        pos, fh, fv = layout_loops(gates, order)
    else:
        pos = layout(gates, order, feeders)
    if set(pos) != set(gates) or len(set(pos.values())) != len(pos):
        return None
    # every gate row is followed by a free row: the glyphs' supply (top) and ground (bottom) pins of two adjacent
    # gate rows would otherwise compete for one wiring channel
    row = {g: 2 * r for g, (r, c) in pos.items()}
    col = {g: c for g, (r, c) in pos.items()}
    if loops:
        # round 7: the supply pins are named stubs (pl.rail_names), so gate rows are adjacent (no free row); a spine
        # inverter at a half row (between two gate rows) takes a row of its own there
        rv = sorted({r for r, _ in pos.values()})
        row = {g: rv.index(r) for g, (r, c) in pos.items()}
        if len(set(zip(row.values(), col.values()))) != len(pos):
            return None
    info = {g: copy.copy(ctx.infos[g]) for g in pos}
    pl = Placement(row=row, col=col, flipH={g: g in fh for g in pos}, flipV={g: g in fv for g in pos}, info=info,
                   n_rows=max(row.values()) + 1, n_cols=max(col.values()) + 1, status="LOGIC_TEMPLATE")
    pl.auto_labels = set()
    if loops:
        pl.glyph_flips = (tuple(sorted(fh)), tuple(sorted(fv)))   # round 7: part of the placement hash
        pl.rail_names = frozenset(pos)              # round 7: gate supply pins drawn as named stubs (realize)
    return pl


# ------------------------------------------------------------------------- round 7: latch with delay chains (logicloop)
def _net_depth(gates, nodes):
    """{net: shortest gate distance from a primary input} (primary inputs 0; a gate's output 1 + its nearest input)."""
    outs = {gates[g][1] for g in nodes}
    depth = {n: 0 for g in nodes for n in gates[g][0] if n not in outs}
    changed = True
    while changed:
        changed = False
        for g in nodes:
            ds = [depth[n] for n in gates[g][0] if n in depth]
            if ds and depth.get(gates[g][1], 10 ** 6) > 1 + min(ds):
                depth[gates[g][1]] = 1 + min(ds)
                changed = True
    return depth


def layout_loops(gates, order):
    """Round 7 (official ALIGN non-overlapping clock generator): (pos {gate: (row, col)}, flipH set, flipV set).

    Components are the strongly connected components of the gate graph; single-input gates outside loops are feeders.
    A component with exactly two multi-input gates (a latch) draws them in one column, ordered top to bottom by the
    depth of their external inputs (the gate fed earlier from the primary inputs on top); when the two gates are
    coupled through two delay chains (a -> ... -> b and b -> ... -> a), both chains run BETWEEN them, each from the
    column right of the gates back towards them (first gate rightmost, glyphs pointing left): rows a, chain(a -> b),
    chain(b -> a), b. The lower chain is the vertical mirror image of the upper one, and so are the two gates: one of
    them is drawn upside down, the one that puts the feedback inputs on the inner pins (the lower one when the cell's
    input order already does). Every other
    component keeps the layout() rule (anchors stacked, chains below their anchor). Components of one layer are
    stacked by the depth of their external inputs, without a gap row. A feeder sits on the spine column left of the
    gates, at the centre row of the component of the topmost gate it reaches (rows x.5 fall in the free row between
    two gate rows); a feeder of nothing sits right of its driver. Rows may be halves: placement() doubles them."""
    nodes = [g for g in order if g in gates]
    succ = {g: [h for h in nodes if h != g and gates[g][1] in gates[h][0]] for g in nodes}
    pred = {g: [h for h in nodes if g in succ[h]] for g in nodes}
    comps = _sccs(nodes, succ)
    comp_of = {g: i for i, cmp in enumerate(comps) for g in cmp}
    feeder = {i for i, cmp in enumerate(comps) if len(cmp) == 1 and len(gates[cmp[0]][0]) == 1}
    core = [i for i in range(len(comps)) if i not in feeder]
    depth = _net_depth(gates, nodes)

    def ext_depth(g):
        """depth of the gate's inputs that come from outside its component (primary inputs 0)"""
        own = {gates[h][1] for h in comps[comp_of[g]]}
        ds = [depth.get(n, 10 ** 6) for n in gates[g][0] if n not in own]
        return min(ds) if ds else 10 ** 6

    def core_preds(i, seen=None):
        seen = set() if seen is None else seen
        out = set()
        for g in comps[i]:
            for h in pred[g]:
                j = comp_of[h]
                if j == i or j in seen:
                    continue
                seen.add(j)
                out |= core_preds(j, seen) if j in feeder else {j}
        return out
    cpred = {i: sorted(core_preds(i)) for i in core}
    layer = {}

    def lay(i):
        if i not in layer:
            layer[i] = 0
            layer[i] = 0 if not cpred[i] else 1 + max(lay(j) for j in cpred[i])
        return layer[i]
    for i in core:
        lay(i)
    fh, fv = set(), set()
    local = {}
    for i in core:
        cmp = comps[i]
        if len(cmp) == 1:
            local[i] = ({cmp[0]: (0, 0)}, 1, 1)
            continue
        anchors = [g for g in cmp if len(gates[g][0]) >= 2]
        chains = {}
        if len(anchors) == 2:
            for a in anchors:
                for s_ in succ[a]:
                    if comp_of[s_] != i or s_ in anchors:
                        continue
                    chain, cur, ok = [], s_, True
                    while cur not in anchors:
                        nxt = [h for h in succ[cur] if comp_of[h] == i]
                        if len(gates[cur][0]) != 1 or len(nxt) != 1 or cur in chain:
                            ok = False
                            break
                        chain.append(cur)
                        cur = nxt[0]
                    if ok and cur != a:
                        chains.setdefault(a, []).append(chain)
        two = (len(anchors) == 2 and set(anchors) | {g for cs in chains.values() for c_ in cs for g in c_} == set(cmp)
               and all(len(chains.get(a, [])) == 1 for a in anchors)) or \
            (len(anchors) == 2 and len(cmp) == 2)
        if not two:                                     # not a latch: the layout() rule for this component
            sub = layout({g: gates[g] for g in cmp}, cmp, feeders=False)
            h_ = 1 + max(r for r, _ in sub.values())
            local[i] = (sub, h_, 1 + max(c_ for _, c_ in sub.values()))
            continue
        a, b = sorted(anchors, key=lambda g: (ext_depth(g), nodes.index(g)))
        ca, cb = (chains.get(a) or [[]])[0], (chains.get(b) or [[]])[0]
        w = max(len(ca), len(cb))
        pos = {a: (0, 0)}
        row = 1
        for ch, lower in ((ca, False), (cb, True)):
            if not ch:
                continue
            for j, g in enumerate(ch):                 # first gate rightmost, pointing back to the anchors
                pos[g] = (row, w - j)
                fh.add(g)
                if lower:
                    fv.add(g)
            row += 1
        pos[b] = (row, 0)
        # one gate of the latch upside down (a mirror pair), chosen so that the feedback inputs sit on the inner pins
        # and the external inputs on the outer ones (official: clock inputs outside, cross-coupling inside); a glyph
        # draws its inputs top to bottom in cell order, so a gate whose feedback input comes first has it on top
        own = {gates[g][1] for g in cmp}

        def fb_first(g):
            fb = [k for k, n in enumerate(gates[g][0]) if n in own]
            return None if len(fb) != 1 or len(gates[g][0]) != 2 else fb[0] == 0
        fv.add(a if fb_first(a) else b)
        local[i] = (pos, row + 1, 1 + w)
    n_layers = 1 + max(layer.values()) if layer else 1
    lw = [max([local[i][2] for i in core if layer[i] == L] or [1]) for L in range(n_layers)]
    fcol = 1 if feeder else 0
    x0 = [sum(lw[:L]) + fcol * (L + 1) for L in range(n_layers)]
    place = {}
    comp_rows = {}
    for L in range(n_layers):
        cs = sorted((i for i in core if layer[i] == L),
                    key=lambda i: (min(ext_depth(g) for g in comps[i]), nodes.index(comps[i][0])))
        r = 0
        for i in cs:
            pos, h_, _ = local[i]
            for g, (rr, cc) in pos.items():
                place[g] = (r + rr, x0[L] + cc)
            comp_rows[i] = (r, r + h_ - 1)
            r += h_

    def reach(g, seen=()):
        out = []
        for h in succ[g]:
            if h in seen:
                continue
            out += [h] if comp_of[h] not in feeder else reach(h, seen + (g,))
        return out
    taken = set()
    for g, (rr, cc) in place.items():
        taken.add((rr, cc))
    for i in sorted(feeder, key=lambda i: nodes.index(comps[i][0])):
        g = comps[i][0]
        tg = [h for h in reach(g) if h in place]
        if tg:
            c_ = min(place[h][1] for h in tg) - 1
            top = min(tg, key=lambda h: (place[h][0], place[h][1]))
            lo, hi = comp_rows.get(comp_of[top], (place[top][0], place[top][0]))
            want = (lo + hi) / 2.0
        else:
            src = [place[h] for h in pred[g] if h in place]
            if not src:
                continue
            c_, want = src[0][1] + 1, src[0][0]
        r = want
        for k in range(0, 128):
            cand = [want + k / 2.0, want - k / 2.0]
            free = [x for x in cand if x >= 0 and (x, c_) not in taken]
            if free:
                r = free[0]
                break
        place[g] = (r, c_)
        taken.add((r, c_))
    for g in nodes:
        if g not in place:
            place[g] = (1 + max([r for r, _ in place.values()] or [0]), 0)
    return place, fh, fv


__all__ = ["detect", "layout", "placement", "placements", "glyph_gates", "block_beside"]


# ---------------------------------------------------------------------------------- round 6: logic block beside a core
def glyph_gates(c):
    """{gate: (input nets, output net)} of the gate-glyph cell instances of a circuit that ALSO has transistor-level
    devices, when there are >= 2 of them, they form one connected network and no transistor-level device uses a gate
    output (the gates are a sink of the core: the comparator's SR latch), else None (n2s.logic_template.detect covers
    circuits made of gates only)."""
    from .cell_symbols import cell_function
    from .sc_template import formal_role_map
    fns = {str(k).lower(): cell_function(v) for k, v in (c.subckts or {}).items()}
    gates, other = {}, 0
    for d in c.devices:
        fn = fns.get(str(d.model).lower()) if d.kind == "subckt" else None
        if not fn or fn.get("kind") not in GATES:
            other += 1 if d.pins else 0
            continue
        names = list(getattr(d, "pin_names", None) or [])
        if len(names) != len(d.pins):
            return None
        definition = next((v for k, v in c.subckts.items() if str(k).lower() == str(d.model).lower()), None)
        role = formal_role_map(d, getattr(definition, "ports", ()))
        if role is None:
            return None
        try:
            ins = [d.pins[role[n]] for n in fn["in"]]
            outn = [d.pins[role[n]] for n in fn["out"]]
        except KeyError:
            return None
        if len(outn) != 1:
            return None
        gates[d.name] = (ins, outn[0])
    if len(gates) < 2 or not other:
        return None
    # a sink of the core: no transistor-level device uses a gate output (gates that drive the core - input inverters,
    # NAND / NOR switch drivers as in the charge pump - are drawn next to the devices they drive, not as a block)
    outs = {o for _, o in gates.values()}
    if any(n in outs for d in c.devices if d.name not in gates and d.pins for n in d.pins.values()):
        return None
    # one connected network of gates (through their signal nets)
    names = sorted(gates)
    seen, todo = {names[0]}, [names[0]]
    while todo:
        g = todo.pop()
        nets = set(gates[g][0]) | {gates[g][1]}
        for h in names:
            if h not in seen and (nets & (set(gates[h][0]) | {gates[h][1]})):
                seen.add(h)
                todo.append(h)
    return gates if len(seen) == len(gates) else None


def block_beside(ctx, pl):
    """Round 6 (the official ALIGN clocked comparator, both drawings): a gate-glyph network driven by a transistor
    core is drawn as its own block beside the core - laid out as a logic diagram (layout(), feeders off), right of
    the core's columns and centred on its rows - and every net joining the block to the core is drawn by name: the
    core keeps its wire, each block pin gets a label (Placement.split_nets, realize). Returns a new Placement built
    from the engine placement `pl` (the core keeps its arrangement), or None."""
    import copy as _copy
    gates = glyph_gates(ctx.c)
    if gates is None or not all(g in pl.row for g in gates):
        return None
    core = [d for d in pl.row if d not in gates]
    if not core:
        return None
    order = [d.name for d in ctx.c.devices]
    pos = layout(gates, order, feeders=False)
    if set(pos) != set(gates):
        return None
    out = _copy.deepcopy(pl)
    for g in gates:
        out.row.pop(g, None)
        out.col.pop(g, None)
    # close the rows / columns the glyphs leave empty
    rows = sorted({out.row[d] for d in core})
    cols = sorted({out.col[d] for d in core})
    rmap = {r: i for i, r in enumerate(rows)}
    cmap = {c_: i for i, c_ in enumerate(cols)}
    for d in core:
        out.row[d] = rmap[out.row[d]]
        out.col[d] = cmap[out.col[d]]
    n_core_rows = len(rows)
    grow = {g: 2 * r for g, (r, c_) in pos.items()}          # a free row between gate rows (rail pins)
    span = max(grow.values()) + 1
    r0 = max(0, (n_core_rows - span) // 2)
    c0 = len(cols) + 1                                          # one empty column between core and block
    for g, (r, c_) in pos.items():
        out.row[g] = r0 + grow[g]
        out.col[g] = c0 + c_
        out.flipH[g] = False
        out.info[g] = _copy.copy(ctx.infos[g])
    out.n_rows = max(out.row.values()) + 1
    out.n_cols = max(out.col.values()) + 1
    rails = set(ctx.rm.supply) | set(ctx.rm.ground)
    gate_nets = {n for g in gates for n in ctx.by[g].pins.values()}
    core_nets = {n for d in core for n in ctx.by[d].pins.values()}
    out.split_nets = {n: frozenset(gates) for n in sorted(gate_nets & core_nets - rails)}
    out.status = (pl.status or "") + "+LOGIC_BLOCK"
    return out
