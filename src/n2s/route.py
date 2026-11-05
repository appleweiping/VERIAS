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
"""
from __future__ import annotations

import heapq
import itertools
import time
from dataclasses import dataclass, field
from typing import NamedTuple

G = 10
TREE_HEURISTIC_MAX_CELLS = 2_000_000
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


class RoutingRejection(ValueError):
    """A caption guard rejected an atomic routing mutation."""


class Router:
    def __init__(self, bounds, blocked, bend_cost=4.0, cross_cost=10.0, near_cost=0.6, par_cost=0.8, reserved=None,
                 junction_rules=True, regions=None, tree_heuristic="bbox", caption_guard=None):
        if tree_heuristic not in ("bbox", "tree_l1"):
            raise ValueError(f"Unknown tree_heuristic: {tree_heuristic!r}; expected bbox or tree_l1")
        if caption_guard is not None:
            from .caption_envelope import CaptionEnvelopeIndex
            if not isinstance(caption_guard, CaptionEnvelopeIndex):
                raise TypeError("caption_guard must be an immutable CaptionEnvelopeIndex")
        self._caption_guard = caption_guard
        self._caption_edges = {}
        self.tree_heuristic = tree_heuristic
        self.last_search_stats = None
        self.heuristic_stats = {"requested": tree_heuristic, "scope": "router_lifetime",
                                "searches": 0, "expanded": 0, "expansion_cap_hits": 0,
                                "effective_searches": {}, "fallback_reasons": {}}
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
        regions = regions or {}
        self.cell_block = regions.get("cell_block") or {}  # cell -> container (block) id
        self.net_block = regions.get("net_block") or {}    # base net -> block id (absent = root-level net)
        self.region_w = float(regions.get("weight", 0.0)) if self.cell_block else 0.0
        self.near = set()
        for (cx, cy) in blocked:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                self.near.add((cx + dx, cy + dy))

    @property
    def caption_guard(self):
        return self._caption_guard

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

    def _tree_l1_field(self, tree):
        """One fixed tree's obstacle-free integer L1 distances, or an explicit guard reason."""
        import math
        from numbers import Integral

        if not all(isinstance(v, Integral) for v in (self.x0, self.y0, self.x1, self.y1)):
            return None, "noninteger_bounds"
        width, height = int(self.x1) - int(self.x0) + 1, int(self.y1) - int(self.y0) + 1
        if width <= 0 or height <= 0:
            return None, "invalid_bounds"
        if width * height > TREE_HEURISTIC_MAX_CELLS:
            return None, "field_cell_cap"
        if not tree:
            return None, "empty_tree"
        if any(not self._inb(c) for c in tree):
            return None, "out_of_bounds_tree"
        if any(not all(isinstance(v, Integral) for v in c) for c in tree):
            return None, "noninteger_tree"
        costs = (self.bend_cost, self.cross_cost, self.near_cost, self.par_cost, self.region_w)
        if any(not math.isfinite(value) or value < 0 for value in itertools.chain(costs, self.hist.values())):
            return None, "negative_or_nonfinite_penalty"
        import numpy as np
        from scipy.ndimage import distance_transform_cdt

        try:
            mask = np.ones((height, width), dtype=np.uint8)
            for x, y in tree:
                mask[y - self.y0, x - self.x0] = 0
            return distance_transform_cdt(mask, metric="taxicab"), None
        except MemoryError:
            return None, "field_allocation_failed"

    def search(self, net, src: Terminal, tree: set, tree_deg: dict, tree_terms: dict, max_expand=200000):
        """A* from terminal src to any cell of tree. Returns list of cells (src..join) or None."""
        expanded = 0
        diagnostic = {"requested": self.tree_heuristic, "effective": "not_used",
                      "fallback_reason": None, "expanded": 0, "expansion_cap_hit": False}

        def finish(path):
            diagnostic["expanded"] = expanded
            diagnostic["found"] = path is not None
            self.last_search_stats = diagnostic
            totals = self.heuristic_stats
            totals["searches"] += 1
            totals["expanded"] += expanded
            totals["expansion_cap_hits"] += int(diagnostic["expansion_cap_hit"])
            effective = diagnostic["effective"]
            totals["effective_searches"][effective] = totals["effective_searches"].get(effective, 0) + 1
            reason = diagnostic["fallback_reason"]
            if reason is not None:
                totals["fallback_reasons"][reason] = totals["fallback_reasons"].get(reason, 0) + 1
            return path

        if not tree:
            return finish(None)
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
            return finish(None)
        # the first step out of the pin is forced
        if first in tree and self._can_join(net, first, src.escape, tree, tree_deg, tree_terms, incoming=start):
            return finish([start, first])
        if not self._can_enter(net, start, first, src.escape, tree):
            return finish(None)
        diagnostic["effective"] = "bbox"
        if self.tree_heuristic == "tree_l1":
            distances, reason = self._tree_l1_field(tree)
            diagnostic["fallback_reason"] = reason
            if distances is not None:
                diagnostic["effective"] = "tree_l1"

                def h(c):
                    return int(distances[c[1] - self.y0, c[0] - self.x0])

        cnt = itertools.count()
        g0 = 1.0
        openq = [(g0 + h(first), next(cnt), g0, first, src.escape)]
        came = {(first, src.escape): None}
        gbest = {(first, src.escape): g0}
        while openq:
            f, _, gc, cell, d = heapq.heappop(openq)
            if gbest.get((cell, d), 1e18) < gc - 1e-9:
                continue
            expanded += 1
            if expanded > max_expand:
                diagnostic["expansion_cap_hit"] = True
                return finish(None)
            for nd, (dx, dy) in DIRS.items():
                if (dx, dy) == (-DIRS[d][0], -DIRS[d][1]):
                    continue
                nxt = (cell[0] + dx, cell[1] + dy)
                if not self._inb(nxt):
                    continue
                if self.caption_guard is not None:
                    px, py = DIRS[d]
                    previous = (cell[0]-px,cell[1]-py)
                    if not self._caption_edge_clear(net,cell,nxt,previous=previous):
                        continue
                bend = nd != d
                if bend and not self._can_bend(net, cell):
                    continue
                if nxt in tree:
                    if self._can_join(net, nxt, nd, tree, tree_deg, tree_terms, incoming=cell) and self._edge_free(net, cell, nxt):
                        path = [nxt, cell]
                        k = (cell, d)
                        while came[k] is not None:
                            k = came[k]
                            path.append(k[0])
                        path.append(start)
                        return finish(list(reversed(path)))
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
        return finish(None)

    def _edge_free(self, net, a, b):
        o = self._edge_owner(a, b)
        return o is None or o == net

    def _can_bend(self, net, cell):
        # no bending on top of another net's wire
        return not self.other_nets_at(cell, net)

    def _can_enter(self, net, a, b, d, tree):
        if not self._caption_edge_clear(net, a, b):
            return False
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

    def _can_join(self, net, cell, d, tree, tree_deg, tree_terms, incoming=None):
        if self.caption_guard is not None:
            dx, dy = DIRS[d]
            incoming = incoming if incoming is not None else (cell[0]-dx, cell[1]-dy)
            if not self._caption_edge_clear(net, incoming, cell):
                return False
        if self.other_nets_at(cell, net):
            return False
        if not self.junction_rules:               # 'nojunction': 4-way joins and pin joins from any side
            return True
        if cell in tree_terms:                     # joining a pin cell: only along its escape axis, from outside
            esc = tree_terms[cell]
            ex, ey = DIRS[esc]
            dx, dy = DIRS[d]
            return (dx, dy) == (-ex, -ey) and tree_deg.get(cell, 0) == 0
        return tree_deg.get(cell, 0) <= 2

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

    def _caption_edge_clear(self, net, a, b, previous=None):
        if self.caption_guard is None:
            return True
        edge = (min(a, b), max(a, b))
        retained = self._caption_edges.get(net, set())
        if not self.caption_guard.edge_clear((a[0]*G, a[1]*G), (b[0]*G, b[1]*G)):
            return False
        for point in (a, b):
            incident = {e for e in retained if point in e} | {edge}
            if point==a and previous is not None:
                incident.add((min(previous,a),max(previous,a)))
            neighbours={q if p==point else p for p,q in incident}
            world=(point[0]*G,point[1]*G)
            if (not self.caption_guard.junction_clear(world,len(incident)) or
                    not self.caption_guard.join_clear(world,((q[0]*G,q[1]*G) for q in neighbours))):
                return False
        return True

    def validate_edges(self, net, edges):
        """Check complete prospective unique geometry without changing occupancy."""
        if self.caption_guard is None:
            return
        merged = set(self._caption_edges.get(net, ())) | {(min(a,b), max(a,b)) for a,b in edges}
        degree = {}
        neighbours = {}
        for a, b in merged:
            if abs(a[0]-b[0])+abs(a[1]-b[1]) != 1:
                raise RoutingRejection("caption_guard_nonunit_edge")
            if not self.caption_guard.edge_clear((a[0]*G,a[1]*G), (b[0]*G,b[1]*G)):
                raise RoutingRejection("caption_edge_collision")
            for point in (a,b):
                degree[point] = degree.get(point,0)+1
            neighbours.setdefault(a,set()).add(b)
            neighbours.setdefault(b,set()).add(a)
        for point, deg in degree.items():
            world=(point[0]*G,point[1]*G)
            if not self.caption_guard.junction_clear(world,deg):
                raise RoutingRejection("caption_junction_collision")
            if not self.caption_guard.join_clear(world,((q[0]*G,q[1]*G) for q in neighbours[point])):
                raise RoutingRejection("caption_miter_collision")

    # --- commit ------------------------------------------------------------------------
    def commit(self, net, path, tree, tree_deg, edges, dedup=False):
        if self.caption_guard is not None:
            if len(path) < 2:
                raise RoutingRejection("caption_guard_empty_path")
            proposed = {(min(a,b),max(a,b)) for a,b in zip(path,path[1:])}
            self.validate_edges(net, set(edges) | proposed)
            # Unique edge identity, rather than historical aggregate degree.
            dedup = True
            self._caption_edges.setdefault(net,set()).update(set(edges) | proposed)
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
        try:
            rt.commit(net, path, tree, deg, edges)
        except RoutingRejection:
            unconnected.append(t)
            continue
        tree_terms[t.cell] = t.escape
    return edges, deg, unconnected


def _rip(rt: Router, net, edges):
    if rt.caption_guard is not None:
        rt._caption_edges.pop(net, None)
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
    snap = ({k: v for k, v in rt.hedge.items()}, {k: v for k, v in rt.vedge.items()}, dict(rt.node),
            {k: set(v) for k, v in rt.cells.items()}, {n: (set(e), dict(d), list(u)) for n, (e, d, u) in state.items()})
    if rt.caption_guard is not None:
        snap += (rt.caption_guard, {n:set(e) for n,e in rt._caption_edges.items()})
    return snap


def _restore(rt, snap):
    if rt.caption_guard is not None:
        if len(snap) != 7 or snap[5] is not rt.caption_guard:
            raise RoutingRejection("caption_guard_restore_mismatch")
        old = rt._caption_edges
        try:
            rt._caption_edges = {}
            for net, edges in snap[6].items():
                rt.validate_edges(net, edges)
        finally:
            rt._caption_edges = old
        rt._caption_edges = {n:set(e) for n,e in snap[6].items()}
    elif len(snap) != 5:
        raise RoutingRejection("caption_guard_restore_mismatch")
    rt.hedge, rt.vedge, rt.node = dict(snap[0]), dict(snap[1]), dict(snap[2])
    rt.cells = {k: set(v) for k, v in snap[3].items()}
    return {n: (set(e), dict(d), list(u)) for n, (e, d, u) in snap[4].items()}


def _quality(rt, state):
    failed = sum(len(u) for _, _, u in state.values())
    wl = sum(len(e) for e, _, _ in state.values())
    return (failed, len(_cross_cells(rt)), wl)


def route_all(terminals_by_net: dict, blocked: set, bounds, net_order=None, router=None, rrr_iters=4, cfg=None,
              regions=None, deadline=None, **kw) -> RouteResult:
    """Route all nets, then negotiated rip-up-and-reroute (PathFinder-style history costs on
    crossing cells) to cut crossings; the best routing seen is kept.
    Pass an existing `router` to keep occupancy from earlier passes.
    cfg (config.RouterConfig): A* costs and junction rules unless given explicitly in **kw; the caller passes the
    configured rrr_iters itself. regions: I6 region cost (see the module docstring)."""
    if cfg is not None:
        for k in ("bend_cost", "cross_cost", "near_cost", "par_cost", "junction_rules"):
            kw.setdefault(k, getattr(cfg, k))
    if regions:
        kw["regions"] = regions
    if router is not None and "tree_heuristic" in kw:
        requested = kw["tree_heuristic"]
        if requested not in ("bbox", "tree_l1") or requested != getattr(router, "tree_heuristic", "bbox"):
            raise ValueError("Explicit tree_heuristic conflicts with the existing router policy")
    if router is not None and "caption_guard" in kw and kw["caption_guard"] is not router.caption_guard:
        raise ValueError("Explicit caption_guard conflicts with the existing router policy")
    rt = router or Router(bounds, blocked, **kw)
    for net, terms in terminals_by_net.items():
        for t in terms:
            rt.term_cells[t.cell] = net
    order = net_order or sorted(terminals_by_net, key=lambda n: (_hpwl(terminals_by_net[n]), n))
    order = [n for n in order if len(terminals_by_net[n]) >= 2]
    state = {}
    for net in order:
        state[net] = _route_net(rt, net, terminals_by_net[net])
    best_q, best = _quality(rt, state), _snapshot(rt, state)
    stats = {"n_nets": len(order), "initial_crossings": best_q[1], "initial_failed": best_q[0],
             "round_crossings": [], "round_failed": [], "best_round": 0}
    if cfg is None:
        from .ablation import on as abl
        if abl("norrr"):
            rrr_iters = 0
    hist = {}
    base_cross = rt.cross_cost
    for it in range(rrr_iters):
        if deadline is not None and time.perf_counter() > deadline:
            stats["deadline_stop"] = it          # round 7: the caller's time budget is spent; keep the best so far
            break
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
        if q < best_q:
            best_q, best = q, _snapshot(rt, state)
            stats["best_round"] = it + 1
    rt.cross_cost = base_cross
    rt.hist = {}
    state = _restore(rt, best)
    stats["final_crossings"], stats["final_failed"] = best_q[1], best_q[0]
    if getattr(rt, "tree_heuristic", "bbox") != "bbox":
        # Keep the live lifetime totals: realization may attach more terminals
        # with connect_to_tree after route_all returns. Legacy stats stay identical.
        stats["tree_heuristic"] = rt.heuristic_stats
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
    previous_terminal = rt.term_cells.get(term.cell)
    rt.term_cells[term.cell] = net_key
    path = rt.search(net_key, term, tree, deg, tree_terms)
    if path is not None:
        try:
            rt.commit(net_key, path, tree, deg, edges)
            return True
        except RoutingRejection:
            pass
    if rt.caption_guard is not None:
        if previous_terminal is None:
            rt.term_cells.pop(term.cell, None)
        else:
            rt.term_cells[term.cell] = previous_terminal
    return False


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
