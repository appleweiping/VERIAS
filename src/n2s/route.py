"""Grid maze router for schematic wires (10 px grid).

Rules that make the drawing unambiguous to a human (and to image->netlist readers):
  * wires never overlap symbols, labels, or collinear segments of another net
  * a crossing of two nets is allowed only where both pass straight (no bend/junction/end there)
  * a net may join its own tree with a T (marked with a junction dot); never with a 4-way joint
  * pins are entered only from their escape direction
"""
from __future__ import annotations

import heapq
import itertools
from dataclasses import dataclass, field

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


def base_net(key: str) -> str:
    """Routing keys decorate nets (rail stubs 'VDD#3', label stubs 'x@1', retries 'x!'); strip that."""
    for sep in ("#", "@", "!"):
        key = key.split(sep)[0]
    return key


class Router:
    def __init__(self, bounds, blocked, bend_cost=4.0, cross_cost=10.0, near_cost=0.6, par_cost=0.8, reserved=None):
        self.x0, self.y0, self.x1, self.y1 = bounds        # grid-unit bounds (inclusive)
        self.blocked = blocked                              # set of cells
        self.reserved = reserved or {}                      # cell -> base net allowed to use it (pin exits)
        self.hedge = {}      # (x,y) -> net using edge (x,y)-(x+1,y)
        self.vedge = {}      # (x,y) -> net using edge (x,y)-(x,y+1)
        self.node = {}       # cell -> net (bend / endpoint / junction / terminal of that net)
        self.cells = {}      # cell -> set(nets) passing
        self.term_cells = {} # cell -> net (pin cells)
        self.bend_cost, self.cross_cost, self.near_cost, self.par_cost = bend_cost, cross_cost, near_cost, par_cost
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

    # --- commit ------------------------------------------------------------------------
    def commit(self, net, path, tree, tree_deg, edges):
        for a, b in zip(path, path[1:]):
            self._set_edge(a, b, net)
            edges.add((min(a, b), max(a, b)))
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


def route_all(terminals_by_net: dict, blocked: set, bounds, net_order=None, router=None, **kw) -> RouteResult:
    """Route all nets. Pass an existing `router` to keep occupancy from earlier passes."""
    rt = router or Router(bounds, blocked, **kw)
    for net, terms in terminals_by_net.items():
        for t in terms:
            rt.term_cells[t.cell] = net
    res = RouteResult()
    order = net_order or sorted(terminals_by_net, key=lambda n: _hpwl(terminals_by_net[n]))
    for net in order:
        terms = terminals_by_net[net]
        if len(terms) < 2:
            continue
        edges, tree, deg = set(), set(), {}
        tree_terms = {}
        # start from the terminal nearest the centroid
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
        res.net_edges[net] = edges
        if unconnected:
            res.failed[net] = unconnected
        res.joins[net] = {c for c, k in deg.items() if k >= 3}
    res.crossings = sum(1 for c, ns in rt.cells.items() if len(ns) >= 2)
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
    path = rt.search(net_key, term, tree, deg, tree_terms)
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
