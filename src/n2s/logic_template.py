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
    fns = {str(k).lower(): cell_function(v) for k, v in (c.subckts or {}).items()}
    out = {}
    for d in c.devices:
        fn = fns.get(str(d.model).lower()) if d.kind == "subckt" else None
        if not fn or fn.get("kind") not in GATES:
            return None
        names = list(getattr(d, "pin_names", None) or [])
        if len(names) != len(d.pins):
            return None
        role = {nm: f"p{i}" for i, nm in enumerate(names)}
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
    """Variants of the template (stacking only; feeders moved beside the gates they drive), as candidates."""
    out = []
    for feeders in (False, True):
        pl = placement(ctx, feeders)
        if pl is not None and all(pl.row != o.row or pl.col != o.col for o in out):
            out.append(pl)
    return out


def placement(ctx, feeders=False):
    """Placement of the template for the analysis context `ctx` (probe.m3.context), or None."""
    from .place import Placement
    gates = detect(ctx.c)
    if gates is None:
        return None
    order = [d.name for d in ctx.c.devices]
    pos = layout(gates, order, feeders)
    if set(pos) != set(gates) or len(set(pos.values())) != len(pos):
        return None
    # every gate row is followed by a free row: the glyphs' supply (top) and ground (bottom) pins of two adjacent
    # gate rows would otherwise compete for one wiring channel
    row = {g: 2 * r for g, (r, c) in pos.items()}
    col = {g: c for g, (r, c) in pos.items()}
    info = {g: copy.copy(ctx.infos[g]) for g in pos}
    pl = Placement(row=row, col=col, flipH={g: False for g in pos}, flipV={g: False for g in pos}, info=info,
                   n_rows=max(row.values()) + 1, n_cols=max(col.values()) + 1, status="LOGIC_TEMPLATE")
    pl.auto_labels = set()
    return pl


__all__ = ["detect", "layout", "placement", "placements", "glyph_gates", "block_beside"]


# ---------------------------------------------------------------------------------- round 6: logic block beside a core
def glyph_gates(c):
    """{gate: (input nets, output net)} of the gate-glyph cell instances of a circuit that ALSO has transistor-level
    devices, when there are >= 2 of them, they form one connected network and no transistor-level device uses a gate
    output (the gates are a sink of the core: the comparator's SR latch), else None (n2s.logic_template.detect covers
    circuits made of gates only)."""
    from .cell_symbols import cell_function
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
        role = {nm: f"p{i}" for i, nm in enumerate(names)}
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
