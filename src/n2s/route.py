"""Grid maze router for schematic wires (10 px grid).

Rules that make the drawing unambiguous to a human (and to image->netlist readers):
  * wires never overlap symbols, labels, or collinear segments of another net
  * a crossing of two nets is allowed only where both pass straight (no bend/junction/end there)
  * a net may join its own tree with a T (marked with a junction dot); never with a 4-way joint
  * pins are entered only from their escape direction

Round 3 (WP-F; I5 §5.4.7, I2 §3.3, I6 §4.13). Every addition is off unless the caller asks for it, so the round-2 call
`route_all(terms, blocked, bounds, **route_kw)` is unchanged:
  * `route_all(..., cfg=RouterConfig)` takes the A* costs and the junction-rule switch from the configuration
    (explicit keyword arguments still win); `junction_rules=False` lifts the crossing-axis / foreign-node entry rule and
    the T-only / pin-axis join rule (ablation 'nojunction'); legacy N2S_ABL=norrr is honoured only without cfg;
  * per-stage statistics in `RouteResult.stats`: crossings and failed terminals after the initial pass and after each
    rip-up round, the round kept, the number of nets;
  * routing keys may be `RouteKey(net, kind, index)` tuples (I2 §3.3) instead of decorated strings ('VDD#3', 'x@1',
    'x!'); `base_net` returns the net of either form, so a net named 'vdd!' or 'k#2' is never cut;
  * `regions` (I6 §4.13 region cost): {'cell_block': {cell: block}, 'net_block': {net: block}, 'weight': w} charges
    `w` per step through the interior of a container the net does not belong to.

Round 6b (dev audit: close junction dots, latch loops over the supply). Both are off unless the caller asks:
  * `join_gap=k`: a T-junction is never made within k cells (along the tree) of another junction of the same net, so
    two dots of one net do not read as one blob or a 4-way joint; a net that would leave a terminal unconnected under
    the rule is ripped and routed again without it (the rule never costs a connection; connect_to_tree likewise);
  * `rrr_pick='tradeoff'`: rip-up and reroute keeps, besides the round with the fewest crossings (lexicographic
    (failed, crossings, wire cells), the default 'fewest'), the round with the best TRADE-OFF (failed, 20 x crossings
    + wire cells + 4 x bends) and returns that one. One crossing is then no longer bought at any wire cost (the
    designers' 2-crossing latch X instead of a loop over the supply symbols). `stats` records both rounds and
    `picks_differ`, so a caller can draw the second pick only when it differs.
Round 6b: `hpen` {cell: {net | '*'}} charges `hpen_cost` per horizontal step of those nets through those cells (the
bulk-exit lanes of realize: a bulk wire leaves its pin by a short stub and turns off the gate line); cost only.
"""
from __future__ import annotations

import heapq
import itertools
from dataclasses import dataclass, field
from typing import NamedTuple

G = 10
DIRS = {"R": (1, 0), "L": (-1, 0), "U": (0, -1), "D": (0, 1)}
AXIS = {"R": "H", "L": "H", "U": "V", "D": "V"}


@dataclass
class Terminal:
    net: str
    cell: tuple          # (cx, cy) in grid units
    escape: str          # R/L/U/D
    owner: tuple         # ('pin', inst_id, role)


@dataclass
class RouteResult:
    net_edges: dict = field(default_factory=dict)     # net -> set of ((x,y),(x2,y2)) unit edges
    failed: dict = field(default_factory=dict)        # net -> list of terminals left unconnected (components)
    joins: dict = field(default_factory=dict)         # net -> set of junction cells
    crossings: int = 0
    router: object = None
    stats: dict = field(default_factory=dict)         # per-stage statistics (round 3; see route_all)


class RouteKey(NamedTuple):
    """Tuple routing key (I2 §3.3): the net name is never decorated, so no separator character can be cut off."""
    net: str
    kind: str = "net"          # net | rail | label | fix (leftover reconnection) | port
    index: object = 0


def base_net(key) -> str:
    """Routing keys decorate nets (rail stubs 'VDD#3', label stubs 'x@1', retries 'x!'); strip that.
    Tuple keys (RouteKey) carry the net verbatim."""
    if isinstance(key, tuple):
        return key[0]
    for sep in ("#", "@", "!"):
        key = key.split(sep)[0]
    return key


class Router:
    def __init__(self, bounds, blocked, bend_cost=4.0, cross_cost=10.0, near_cost=0.6, par_cost=0.8, reserved=None,
                 junction_rules=True, regions=None, hpen=None, hpen_cost=6.0, band=None, band_cost=0.0):
        self.x0, self.y0, self.x1, self.y1 = bounds        # grid-unit bounds (inclusive)
        self.blocked = blocked                              # set of cells
        self.reserved = reserved or {}                      # cell -> base net allowed to use it (pin exits)
        self.hist = {}                                      # negotiated-congestion history cost per cell
        self.hedge = {}      # (x,y) -> net using edge (x,y)-(x+1,y)
        self.vedge = {}      # (x,y) -> net using edge (x,y)-(x,y+1)
        self.node = {}       # cell -> net (bend / endpoint / junction / terminal of that net)
        self.cells = {}      # cell -> set(nets) passing
        self.term_cells = {} # cell -> net (pin cells)
        self.bend_cost, self.cross_cost, self.near_cost, self.par_cost = bend_cost, cross_cost, near_cost, par_cost
        self.junction_rules = junction_rules
        self.join_gap = 0                                   # round 6b: min spacing (cells) between junctions of a net
        self.gap_refused = 0                                # joins the spacing rule refused (retry only if > 0)
        regions = regions or {}
        self.cell_block = regions.get("cell_block") or {}  # cell -> container (block) id
        self.net_block = regions.get("net_block") or {}    # base net -> block id (absent = root-level net)
        self.region_w = float(regions.get("weight", 0.0)) if self.cell_block else 0.0
        # round 6b bulk exit (realize, representation.bulk_exit): cell -> nets ('*' = every net) that pay hpen_cost
        # per HORIZONTAL step there - the lane continuing a 4-terminal MOS's gate line beyond its bulk pin's stub
        self.hpen = hpen or {}
        self.hpen_cost = float(hpen_cost)
        # round 6b v3 outer band (realize._outer_band): rows above the highest supply glyph / device body (y < band[0])
        # and below the lowest ground glyph / device body (y > band[1]) cost band_cost per step, so a wire takes the
        # channels between the rails instead of looping around the drawing (house rule R7.2 'beyond_rails')
        self.band = band
        self.band_cost = float(band_cost)
        self.near = set()
        for (cx, cy) in blocked:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                self.near.add((cx + dx, cy + dy))

    # --- occupancy helpers -------------------------------------------------------
    def _edge_owner(self, a, b):
        (ax, ay), (bx, by) = a, b
        if ay == by:
            return self.hedge.get((min(ax, bx), ay))
        return self.vedge.get((ax, min(ay, by)))

    def _set_edge(self, a, b, net):
        (ax, ay), (bx, by) = a, b
        if ay == by:
            self.hedge[(min(ax, bx), ay)] = net
        else:
            self.vedge[(ax, min(ay, by))] = net
        self.cells.setdefault(a, set()).add(net)
        self.cells.setdefault(b, set()).add(net)

    def other_nets_at(self, cell, net):
        return {n for n in self.cells.get(cell, ()) if n != net}

    def _passes_axis(self, cell, net_other):
        """axis ('H'/'V') along which net_other passes straight through cell, or None."""
        x, y = cell
        h = self.hedge.get((x - 1, y)) == net_other and self.hedge.get((x, y)) == net_other
        v = self.vedge.get((x, y - 1)) == net_other and self.vedge.get((x, y)) == net_other
        if h and not v:
            return "H"
        if v and not h:
            return "V"
        return None

    # --- search --------------------------------------------------------------------
    def _inb(self, c):
        return self.x0 <= c[0] <= self.x1 and self.y0 <= c[1] <= self.y1

    def search(self, net, src: Terminal, tree: set, tree_deg: dict, tree_terms: dict, max_expand=200000):
        """A* from terminal src to any cell of tree. Returns list of cells (src..join) or None."""
        if not tree:
            return None
        tx = [c[0] for c in tree]
        ty = [c[1] for c in tree]
        bx0, bx1, by0, by1 = min(tx), max(tx), min(ty), max(ty)

        def h(c):
            dx = 0 if bx0 <= c[0] <= bx1 else min(abs(c[0] - bx0), abs(c[0] - bx1))
            dy = 0 if by0 <= c[1] <= by1 else min(abs(c[1] - by0), abs(c[1] - by1))
            return dx + dy

        ex, ey = DIRS[src.escape]
        start = src.cell
        first = (start[0] + ex, start[1] + ey)
        if not self._inb(first):
            return None
        # the first step out of the pin is forced
        if first in tree and self._can_join(net, first, src.escape, tree, tree_deg, tree_terms):
            return [start, first]
        if not self._can_enter(net, start, first, src.escape, tree):
            return None
        cnt = itertools.count()
        g0 = 1.0
        openq = [(g0 + h(first), next(cnt), g0, first, src.escape)]
        came = {(first, src.escape): None}
        gbest = {(first, src.escape): g0}
        expanded = 0
        while openq:
            f, _, gc, cell, d = heapq.heappop(openq)
            if gbest.get((cell, d), 1e18) < gc - 1e-9:
                continue
            expanded += 1
            if expanded > max_expand:
                return None
            for nd, (dx, dy) in DIRS.items():
                if (dx, dy) == (-DIRS[d][0], -DIRS[d][1]):
                    continue
                nxt = (cell[0] + dx, cell[1] + dy)
                if not self._inb(nxt):
                    continue
                bend = nd != d
                if bend and not self._can_bend(net, cell):
                    continue
                if nxt in tree:
                    if self._can_join(net, nxt, nd, tree, tree_deg, tree_terms) and self._edge_free(net, cell, nxt):
                        path = [nxt, cell]
                        k = (cell, d)
                        while came[k] is not None:
                            k = came[k]
                            path.append(k[0])
                        path.append(start)
                        return list(reversed(path))
                    continue
                if not self._can_enter(net, cell, nxt, nd, tree):
                    continue
                step = 1.0 + (self.bend_cost if bend else 0.0)
                if self.other_nets_at(nxt, net):
                    step += self.cross_cost
                if nxt in self.near:
                    step += self.near_cost
                if self._parallel_neighbor(net, nxt, nd):
                    step += self.par_cost
                if self.hist:
                    step += self.hist.get(nxt, 0.0)
                if self.hpen and AXIS[nd] == "H":
                    who = self.hpen.get(nxt)
                    if who and ("*" in who or base_net(net) in who):
                        step += self.hpen_cost
                if self.band is not None:
                    bt, bb = self.band
                    if (bt is not None and nxt[1] < bt) or (bb is not None and nxt[1] > bb):
                        step += self.band_cost
                if self.region_w:
                    blk = self.cell_block.get(nxt)
                    if blk is not None and blk != self.net_block.get(base_net(net)):
                        step += self.region_w
                ng = gc + step
                key = (nxt, nd)
                if ng < gbest.get(key, 1e18):
                    gbest[key] = ng
                    came[key] = (cell, d)
                    heapq.heappush(openq, (ng + h(nxt), next(cnt), ng, nxt, nd))
        return None

    def _edge_free(self, net, a, b):
        o = self._edge_owner(a, b)
        return o is None or o == net

    def _can_bend(self, net, cell):
        # no bending on top of another net's wire
        return not self.other_nets_at(cell, net)

    def _can_enter(self, net, a, b, d, tree):
        if b in self.blocked or b in self.term_cells:
            return False
        rv = self.reserved.get(b)
        if rv is not None and rv != base_net(net):
            return False
        if not self._edge_free(net, a, b):
            return False
        if not self.junction_rules:               # 'nojunction': crossings need not be straight / node-free
            return True
        others = self.other_nets_at(b, net)
        for o in others:
            if self.node.get(b) == o:
                return False
            ax = self._passes_axis(b, o)
            if ax is None or ax == AXIS[d]:
                return False
        return True

    def _can_join(self, net, cell, d, tree, tree_deg, tree_terms):
        if self.other_nets_at(cell, net):
            return False
        if not self.junction_rules:               # 'nojunction': 4-way joins and pin joins from any side
            return True
        if cell in tree_terms:                     # joining a pin cell: only along its escape axis, from outside
            esc = tree_terms[cell]
            ex, ey = DIRS[esc]
            dx, dy = DIRS[d]
            return (dx, dy) == (-ex, -ey) and tree_deg.get(cell, 0) == 0
        if tree_deg.get(cell, 0) > 2:
            return False
        if self.join_gap and tree_deg.get(cell, 0) == 2 and self._junction_near(cell, tree, tree_deg):
            self.gap_refused += 1
            return False
        return True

    def _junction_near(self, cell, tree, tree_deg):
        """round 6b: a junction of the net within join_gap cells of `cell` along the net's own cells"""
        x, y = cell
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for k in range(1, self.join_gap + 1):
                c = (x + dx * k, y + dy * k)
                if c not in tree:
                    break
                if tree_deg.get(c, 0) >= 3:
                    return True
        return False

    def _parallel_neighbor(self, net, cell, d):
        x, y = cell
        if AXIS[d] == "H":
            for yy in (y - 1, y + 1):
                o = self.hedge.get((x, yy)) or self.hedge.get((x - 1, yy))
                if o is not None and o != net:
                    return True
        else:
            for xx in (x - 1, x + 1):
                o = self.vedge.get((xx, y)) or self.vedge.get((xx, y - 1))
                if o is not None and o != net:
                    return True
        return False

    # --- commit ------------------------------------------------------------------------
    def commit(self, net, path, tree, tree_deg, edges, dedup=False):
        for a, b in zip(path, path[1:]):
            e = (min(a, b), max(a, b))
            self._set_edge(a, b, net)
            if dedup and e in edges:    # an edge the net already owns (external routers may retrace their tree)
                continue
            edges.add(e)
            tree_deg[a] = tree_deg.get(a, 0) + 1
            tree_deg[b] = tree_deg.get(b, 0) + 1
        for c in path:
            tree.add(c)
        # nodes: endpoints and bends
        self.node[path[0]] = net
        self.node[path[-1]] = net
        for p, c, n in zip(path, path[1:], path[2:]):
            if (c[0] - p[0], c[1] - p[1]) != (n[0] - c[0], n[1] - c[1]):
                self.node[c] = net


def _route_net(rt: Router, net, terms):
    """Route one net as a tree (nearest terminal first). Round 6b: under a junction-spacing rule (rt.join_gap) a net
    that leaves a terminal unconnected is ripped and routed again without the rule."""
    gap = rt.join_gap
    rt.gap_refused = 0
    edges, deg, unconnected = _route_net_once(rt, net, terms)
    if unconnected and gap and rt.gap_refused:      # no refused join: the search without the rule is the same
        _rip(rt, net, edges)
        rt.join_gap = 0
        try:
            edges, deg, unconnected = _route_net_once(rt, net, terms)
        finally:
            rt.join_gap = gap
    return edges, deg, unconnected


def _route_net_once(rt: Router, net, terms):
    edges, tree, deg = set(), set(), {}
    tree_terms = {}
    cx = sum(t.cell[0] for t in terms) / len(terms)
    cy = sum(t.cell[1] for t in terms) / len(terms)
    start = min(terms, key=lambda t: abs(t.cell[0] - cx) + abs(t.cell[1] - cy))
    tree.add(start.cell)
    tree_terms[start.cell] = start.escape
    rt.node[start.cell] = net
    pending = [t for t in terms if t is not start]
    unconnected = []
    while pending:
        pending.sort(key=lambda t: min(abs(t.cell[0] - c[0]) + abs(t.cell[1] - c[1]) for c in tree))
        t = pending.pop(0)
        path = rt.search(net, t, tree, deg, tree_terms)
        if path is None:
            unconnected.append(t)
            continue
        rt.commit(net, path, tree, deg, edges)
        tree_terms[t.cell] = t.escape
    return edges, deg, unconnected


def _rip(rt: Router, net, edges):
    for a, b in edges:
        if a[1] == b[1]:
            k = (min(a[0], b[0]), a[1])
            if rt.hedge.get(k) == net:
                del rt.hedge[k]
        else:
            k = (a[0], min(a[1], b[1]))
            if rt.vedge.get(k) == net:
                del rt.vedge[k]
        for c in (a, b):
            ns = rt.cells.get(c)
            if ns is not None:
                ns.discard(net)
                if not ns:
                    del rt.cells[c]
    for c in [c for c, n in rt.node.items() if n == net]:
        del rt.node[c]


def _cross_cells(rt: Router):
    return {c: ns for c, ns in rt.cells.items() if len(ns) >= 2}


def _snapshot(rt, state):
    return ({k: v for k, v in rt.hedge.items()}, {k: v for k, v in rt.vedge.items()}, dict(rt.node),
            {k: set(v) for k, v in rt.cells.items()}, {n: (set(e), dict(d), list(u)) for n, (e, d, u) in state.items()})


def _restore(rt, snap):
    rt.hedge, rt.vedge, rt.node = dict(snap[0]), dict(snap[1]), dict(snap[2])
    rt.cells = {k: set(v) for k, v in snap[3].items()}
    return {n: (set(e), dict(d), list(u)) for n, (e, d, u) in snap[4].items()}


def _quality(rt, state):
    failed = sum(len(u) for _, _, u in state.values())
    wl = sum(len(e) for e, _, _ in state.values())
    return (failed, len(_cross_cells(rt)), wl)


TRADEOFF_C = 20.0          # round 6b: one crossing is worth 20 wire cells in the trade-off pick
TRADEOFF_BEND = 4.0        # ... and one bend 4 (the A* bend cost)


def _state_bends(state):
    """corner cells of every net's edge set (a cell with exactly two edges on different axes)"""
    n = 0
    for e, _, _ in state.values():
        adj = {}
        for a, b in e:
            adj.setdefault(a, []).append(b)
            adj.setdefault(b, []).append(a)
        for c, ns in adj.items():
            if len(ns) == 2 and ns[0][0] != ns[1][0] and ns[0][1] != ns[1][1]:
                n += 1
    return n


def _tradeoff(rt, state):
    """round 6b: (failed, C x crossings + wire cells + 4 x bends, crossings) - the rip-up round a drafter would keep"""
    failed = sum(len(u) for _, _, u in state.values())
    wl = sum(len(e) for e, _, _ in state.values())
    x = len(_cross_cells(rt))
    return (failed, TRADEOFF_C * x + wl + TRADEOFF_BEND * _state_bends(state), x)


def route_all(terminals_by_net: dict, blocked: set, bounds, net_order=None, router=None, rrr_iters=4, cfg=None,
              regions=None, join_gap=0, rrr_pick="fewest", **kw) -> RouteResult:
    """Route all nets, then negotiated rip-up-and-reroute (PathFinder-style history costs on
    crossing cells) to cut crossings; the best routing seen is kept.
    Pass an existing `router` to keep occupancy from earlier passes.
    cfg (config.RouterConfig): A* costs and junction rules unless given explicitly in **kw; the caller passes the
    configured rrr_iters itself. regions: I6 region cost (see the module docstring).
    join_gap / rrr_pick (round 6b): junction spacing and which rip-up round is kept ('fewest' | 'tradeoff'); see the
    module docstring."""
    if rrr_pick not in ("fewest", "tradeoff"):
        raise ValueError(f"rrr_pick must be 'fewest' or 'tradeoff', not {rrr_pick!r}")
    if cfg is not None:
        for k in ("bend_cost", "cross_cost", "near_cost", "par_cost", "junction_rules"):
            kw.setdefault(k, getattr(cfg, k))
    if regions:
        kw["regions"] = regions
    rt = router or Router(bounds, blocked, **kw)
    rt.join_gap = int(join_gap or 0)
    for net, terms in terminals_by_net.items():
        for t in terms:
            rt.term_cells[t.cell] = net
    order = net_order or sorted(terminals_by_net, key=lambda n: (_hpwl(terminals_by_net[n]), n))
    order = [n for n in order if len(terminals_by_net[n]) >= 2]
    state = {}
    for net in order:
        state[net] = _route_net(rt, net, terminals_by_net[net])
    best_q, best = _quality(rt, state), _snapshot(rt, state)
    best_t, best_ts = _tradeoff(rt, state), best          # round 6b: the trade-off pick (same snapshot until beaten)
    stats = {"n_nets": len(order), "initial_crossings": best_q[1], "initial_failed": best_q[0],
             "round_crossings": [], "round_failed": [], "best_round": 0, "tradeoff_round": 0}
    if cfg is None:
        from .ablation import on as abl
        if abl("norrr"):
            rrr_iters = 0
    hist = {}
    base_cross = rt.cross_cost
    for it in range(rrr_iters):
        cc = _cross_cells(rt)
        if not cc and not any(u for _, _, u in state.values()):
            break
        for c in cc:
            hist[c] = hist.get(c, 0.0) + 2.0
        cnt = {}
        for c, ns in sorted(cc.items()):          # sorted: independent of string-hash order (PYTHONHASHSEED)
            for n in sorted(ns):
                if n in state:
                    cnt[n] = cnt.get(n, 0) + 1
        victims = [n for n, _ in sorted(cnt.items(), key=lambda x: (-x[1], x[0]))][:max(2, len(cnt) // 3)]
        victims += [n for n, (_, _, u) in state.items() if u and n not in victims]
        if not victims:
            break
        rt.hist = hist
        rt.cross_cost = base_cross * (1.0 + 0.5 * (it + 1))
        for n in victims:
            _rip(rt, n, state[n][0])
        for n in sorted(victims, key=lambda n: (_hpwl(terminals_by_net[n]), n)):
            state[n] = _route_net(rt, n, terminals_by_net[n])
        q = _quality(rt, state)
        stats["round_crossings"].append(q[1])
        stats["round_failed"].append(q[0])
        snap = None
        if q < best_q:
            best_q, best = q, (snap := _snapshot(rt, state))
            stats["best_round"] = it + 1
        t = _tradeoff(rt, state)
        if t < best_t:
            best_t, best_ts = t, snap or _snapshot(rt, state)
            stats["tradeoff_round"] = it + 1
    rt.cross_cost = base_cross
    rt.hist = {}
    stats["picks_differ"] = stats["tradeoff_round"] != stats["best_round"]
    stats["rrr_pick"] = rrr_pick
    if rrr_pick == "tradeoff":
        state = _restore(rt, best_ts)
        best_q = (best_t[0], best_t[2])
    else:
        state = _restore(rt, best)
    stats["final_crossings"], stats["final_failed"] = best_q[1], best_q[0]
    res = RouteResult(stats=stats)
    for net, (edges, deg, unconnected) in state.items():
        res.net_edges[net] = edges
        if unconnected:
            res.failed[net] = unconnected
        res.joins[net] = {c for c, k in deg.items() if k >= 3}
    res.crossings = len(_cross_cells(rt))
    res.router = rt
    return res


def connect_to_tree(rt: Router, net_key: str, term: Terminal, edges: set, pin_terms: list):
    """Connect one extra terminal (e.g. a net label) to an already-routed net tree using the
    router's current occupancy. Updates `edges` in place; returns True on success."""
    tree, deg = set(), {}
    for a, b in edges:
        tree.update((a, b))
        deg[a] = deg.get(a, 0) + 1
        deg[b] = deg.get(b, 0) + 1
    tree_terms = {}
    for t in pin_terms:
        tree.add(t.cell)
        tree_terms[t.cell] = t.escape
    rt.term_cells[term.cell] = net_key
    rt.gap_refused = 0
    path = rt.search(net_key, term, tree, deg, tree_terms)
    if path is None and rt.join_gap and rt.gap_refused:   # round 6b: the spacing rule never costs a connection
        gap, rt.join_gap = rt.join_gap, 0
        try:
            path = rt.search(net_key, term, tree, deg, tree_terms)
        finally:
            rt.join_gap = gap
    if path is None:
        return False
    rt.commit(net_key, path, tree, deg, edges)
    return True


def _hpwl(terms):
    xs = [t.cell[0] for t in terms]
    ys = [t.cell[1] for t in terms]
    return (max(xs) - min(xs)) + (max(ys) - min(ys))


def edges_to_polylines(edges: set, keep: set):
    """Decompose a net's unit edges into polylines between key cells (terminals, junctions, ends).
    `keep` = cells that must be polyline endpoints (pins / junction cells)."""
    adj = {}
    for a, b in edges:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    key = {c for c, ns in adj.items() if len(ns) != 2} | (keep & set(adj))
    seen = set()
    lines = []
    for k in key:
        for nb in adj[k]:
            e = (min(k, nb), max(k, nb))
            if e in seen:
                continue
            path = [k, nb]
            seen.add(e)
            prev, cur = k, nb
            while cur not in key:
                nxts = [n for n in adj[cur] if n != prev]
                if not nxts:
                    break
                nxt = nxts[0]
                seen.add((min(cur, nxt), max(cur, nxt)))
                prev, cur = cur, nxt
                path.append(cur)
            lines.append(_simplify(path))
    # cycles without key cells (rare)
    for a, b in edges:
        e = (min(a, b), max(a, b))
        if e not in seen:
            seen.add(e)
            lines.append([a, b])
    return lines


def _simplify(path):
    if len(path) <= 2:
        return path
    out = [path[0]]
    for p, c, n in zip(path, path[1:], path[2:]):
        if (c[0] - p[0], c[1] - p[1]) != (n[0] - c[0], n[1] - c[1]):
            out.append(c)
    out.append(path[-1])
    return out
