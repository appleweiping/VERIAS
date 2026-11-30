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


TREE_MODES = ("centroid", "extreme", "cheapest")
DEFAULT_TREE = "centroid"
# the plan key `route_tree` (n2s.studio.tools MODEL_PLAN_SCHEMA)
TREE_SCHEMA = {"type": "string", "enum": list(TREE_MODES),
               "description": "how each net's wire tree grows: \"centroid\" (default) from the pin nearest the pins' "
                              "centroid, nearest pin next; \"extreme\" from the pin at one end of the net's longer "
                              "extent; \"cheapest\" the pin whose connection costs least (length, bends, crossings) next"}


def tree_mode(plan: dict | None) -> str:
    """plan["route_tree"] when it is one of TREE_MODES (any case), else DEFAULT_TREE."""
    v = (plan or {}).get("route_tree")
    if isinstance(v, str) and v.strip().lower() in TREE_MODES:
        return v.strip().lower()
    return DEFAULT_TREE


class Router:
    def __init__(self, bounds, blocked, bend_cost=4.0, cross_cost=10.0, near_cost=0.6, par_cost=0.8, reserved=None,
                 tree=DEFAULT_TREE, rail_envelope=None):
        self.x0, self.y0, self.x1, self.y1 = bounds        # grid-unit bounds (inclusive)
        # how a net's tree grows (readability step s8, spec C8; plan key route_tree): "centroid" (round 2, the
        # default) from the terminal nearest the terminals' centroid, nearest terminal next; "extreme" from the
        # terminal at one end of the net's longer extent, nearest next; "cheapest" from the centroid terminal, the
        # terminal whose connection costs least next (tree_start, _route_net)
        self.tree = tree if tree in TREE_MODES else DEFAULT_TREE
        self.rail_envelope = rail_envelope                  # optional (top_y, bot_y) rail y-envelope in grid units
        self.blocked = blocked                              # set of cells
        self.reserved = reserved or {}                      # cell -> base net allowed to use it (pin exits)
        self.hist = {}                                      # negotiated-congestion history cost per cell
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
        x0, y0, x1, y1 = self.x0, self.y0, self.x1, self.y1
        ex, ey = DIRS[src.escape]
        start = src.cell
        first = (start[0] + ex, start[1] + ey)
        if not (x0 <= first[0] <= x1 and y0 <= first[1] <= y1):
            return None
        # the first step out of the pin is forced
        if first in tree and self._can_join(net, first, src.escape, tree, tree_deg, tree_terms):
            return [start, first]
        if not self._can_enter(net, start, first, src.escape, tree):
            return None
        tx = [c[0] for c in tree]
        ty = [c[1] for c in tree]
        bx0, bx1, by0, by1 = min(tx), max(tx), min(ty), max(ty)
        dx0 = 0 if bx0 <= first[0] <= bx1 else (bx0 - first[0] if first[0] < bx0 else first[0] - bx1)
        dy0 = 0 if by0 <= first[1] <= by1 else (by0 - first[1] if first[1] < by0 else first[1] - by1)
        if (x1 - x0 + 1) * (y1 - y0 + 1) > 40000:
            if dx0 + dy0 > 96:
                return None
            sx0 = max(x0, min(first[0], bx0) - 48)
            sx1 = min(x1, max(first[0], bx1) + 48)
            sy0 = max(y0, min(first[1], by0) - 48)
            sy1 = min(y1, max(first[1], by1) + 48)
            w_area = max(1, (sx1 - sx0 + 1) * (sy1 - sy0 + 1))
            cap = min(max_expand, 2500, max(1200, 2 * w_area))
        else:
            sx0, sy0, sx1, sy1 = x0, y0, x1, y1
            area = max(1, (x1 - x0 + 1) * (y1 - y0 + 1))
            cap = min(max_expand, max(2500, min(6500, 2 * area)))
        blocked = self.blocked
        term_cells = self.term_cells
        reserved = self.reserved
        hedge = self.hedge
        vedge = self.vedge
        cells = self.cells
        node = self.node
        near = self.near
        hist = self.hist
        bnet = base_net(net)
        is_rail_stub = "#" in net
        env_top, env_bot = self.rail_envelope if (self.rail_envelope and not is_rail_stub) else (None, None)
        bend_cost = self.bend_cost
        cross_cost = self.cross_cost
        near_cost = self.near_cost
        par_cost = self.par_cost
        dir_list = (("R", 1, 0, "H"), ("L", -1, 0, "H"), ("U", 0, -1, "V"), ("D", 0, 1, "V"))
        opp = {"R": "L", "L": "R", "U": "D", "D": "U"}

        # Fast static pocket check (<=64 cells): fail immediately if `first` is sealed in a local pocket without `tree`
        q_chk = [first]
        seen_chk = {first}
        reach = False
        qi = 0
        while qi < len(q_chk) and qi <= 64:
            cx, cy = q_chk[qi]
            qi += 1
            for _nd, dx, dy, _ax in dir_list:
                nx_, ny_ = cx + dx, cy + dy
                if not (sx0 <= nx_ <= sx1 and sy0 <= ny_ <= sy1):
                    continue
                nc = (nx_, ny_)
                if nc in tree:
                    reach = True
                    break
                if nc in seen_chk or nc in blocked or nc in term_cells:
                    continue
                rv = reserved.get(nc)
                if rv is not None and rv != bnet:
                    continue
                seen_chk.add(nc)
                q_chk.append(nc)
            if reach:
                break
        if not reach and qi <= 64:
            return None

        cnt = itertools.count()
        dx0 = 0 if bx0 <= first[0] <= bx1 else (bx0 - first[0] if first[0] < bx0 else first[0] - bx1)
        dy0 = 0 if by0 <= first[1] <= by1 else (by0 - first[1] if first[1] < by0 else first[1] - by1)
        g0 = 1.0
        openq = [(g0 + dx0 + dy0, next(cnt), g0, first, src.escape)]
        came = {(first, src.escape): None}
        gbest = {(first, src.escape): g0}
        expanded = 0
        heappop = heapq.heappop
        heappush = heapq.heappush
        while openq:
            _f, _, gc, cell, d = heappop(openq)
            if gbest.get((cell, d), 1e18) < gc - 1e-9:
                continue
            expanded += 1
            if expanded > cap:
                return None
            cx, cy = cell
            od = opp[d]
            cell_others = cells.get(cell)
            can_bend_here = not cell_others or (len(cell_others) == 1 and net in cell_others)
            for nd, dx, dy, nax in dir_list:
                if nd == od:
                    continue
                nx_, ny_ = cx + dx, cy + dy
                if not (sx0 <= nx_ <= sx1 and sy0 <= ny_ <= sy1):
                    continue
                bend = nd != d
                if bend and not can_bend_here:
                    continue
                nxt = (nx_, ny_)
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
                if nxt in blocked or nxt in term_cells:
                    continue
                rv = reserved.get(nxt)
                if rv is not None and rv != bnet:
                    continue
                if cy == ny_:
                    eo = hedge.get((cx if cx < nx_ else nx_, cy))
                else:
                    eo = vedge.get((cx, cy if cy < ny_ else ny_))
                if eo is not None and eo != net:
                    continue
                nxt_cells = cells.get(nxt)
                has_other = False
                if nxt_cells:
                    ok_cross = True
                    for o in nxt_cells:
                        if o == net:
                            continue
                        has_other = True
                        if node.get(nxt) == o:
                            ok_cross = False
                            break
                        if nax == "H":
                            if not (vedge.get((nx_, ny_ - 1)) == o and vedge.get((nx_, ny_)) == o
                                    and hedge.get((nx_ - 1, ny_)) != o and hedge.get((nx_, ny_)) != o):
                                ok_cross = False
                                break
                        else:
                            if not (hedge.get((nx_ - 1, ny_)) == o and hedge.get((nx_, ny_)) == o
                                    and vedge.get((nx_, ny_ - 1)) != o and vedge.get((nx_, ny_)) != o):
                                ok_cross = False
                                break
                    if not ok_cross:
                        continue
                step = 1.0 + (bend_cost if bend else 0.0)
                if has_other:
                    step += cross_cost
                if nxt in near:
                    step += near_cost
                if (env_top is not None and ny_ <= env_top) or (env_bot is not None and ny_ >= env_bot):
                    step += 85.0
                if nax == "H":
                    o1 = hedge.get((nx_, ny_ - 1)) or hedge.get((nx_ - 1, ny_ - 1))
                    o2 = hedge.get((nx_, ny_ + 1)) or hedge.get((nx_ - 1, ny_ + 1))
                else:
                    o1 = vedge.get((nx_ - 1, ny_)) or vedge.get((nx_ - 1, ny_ - 1))
                    o2 = vedge.get((nx_ + 1, ny_)) or vedge.get((nx_ + 1, ny_ - 1))
                if (o1 is not None and o1 != net) or (o2 is not None and o2 != net):
                    step += par_cost
                if hist:
                    step += hist.get(nxt, 0.0)
                ng = gc + step
                key = (nxt, nd)
                if ng < gbest.get(key, 1e18):
                    gbest[key] = ng
                    came[key] = (cell, d)
                    dxh = 0 if bx0 <= nx_ <= bx1 else (bx0 - nx_ if nx_ < bx0 else nx_ - bx1)
                    dyh = 0 if by0 <= ny_ <= by1 else (by0 - ny_ if ny_ < by0 else ny_ - by1)
                    heappush(openq, (ng + dxh + dyh, next(cnt), ng, nxt, nd))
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


def tree_start(terms, mode: str = DEFAULT_TREE):
    """The terminal a net's tree grows from. "centroid" (round 2) and "cheapest": the one nearest the terminals'
    centroid. "extreme" (readability step s8, spec C8): the first along the net's longer extent - the leftmost (then
    topmost) when the terminals spread wider than tall, else the topmost (then leftmost) - so the tree grows from one
    end and every later terminal joins the nearest point of a tree that already spans the net's run."""
    if mode in ("centroid", "cheapest"):
        cx = sum(t.cell[0] for t in terms) / len(terms)
        cy = sum(t.cell[1] for t in terms) / len(terms)
        return min(terms, key=lambda t: abs(t.cell[0] - cx) + abs(t.cell[1] - cy))
    xs = [t.cell[0] for t in terms]
    ys = [t.cell[1] for t in terms]
    if max(xs) - min(xs) >= max(ys) - min(ys):
        return min(terms, key=lambda t: (t.cell[0], t.cell[1]))
    return min(terms, key=lambda t: (t.cell[1], t.cell[0]))


def _route_net(rt: Router, net, terms):
    edges, tree, deg = set(), set(), {}
    tree_terms = {}
    start = tree_start(terms, getattr(rt, "tree", "centroid"))
    tree.add(start.cell)
    tree_terms[start.cell] = start.escape
    rt.node[start.cell] = net
    pending = [t for t in terms if t is not start]
    unconnected = []
    cheapest = getattr(rt, "tree", "centroid") == "cheapest"
    while pending:
        pending.sort(key=lambda t: min(abs(t.cell[0] - c[0]) + abs(t.cell[1] - c[1]) for c in tree))
        if cheapest:
            # the pending terminal whose connection costs least under the router's own costs (length, bends,
            # crossings, congestion) joins next; the nearest-first order breaks ties and bounds the search
            best = None
            for i, t in enumerate(pending):
                lb = min(abs(t.cell[0] - c[0]) + abs(t.cell[1] - c[1]) for c in tree)
                if best is not None and lb >= best[0]:
                    break
                path = rt.search(net, t, tree, deg, tree_terms)
                if path is None:
                    continue
                cost = _path_cost(rt, net, path)
                if best is None or cost < best[0]:
                    best = (cost, i, path)
            if best is None:
                unconnected.extend(pending)
                break
            t = pending.pop(best[1])
            rt.commit(net, best[2], tree, deg, edges)
            tree_terms[t.cell] = t.escape
            continue
        t = pending.pop(0)
        path = rt.search(net, t, tree, deg, tree_terms)
        if path is None:
            unconnected.append(t)
            continue
        rt.commit(net, path, tree, deg, edges)
        tree_terms[t.cell] = t.escape
    return edges, deg, unconnected


def _path_cost(rt: Router, net, path) -> float:
    """The search cost of `path` (src pin .. join cell) under the router's step costs (Router.search)."""
    cost = 1.0
    for i in range(2, len(path)):
        a, b, c_ = path[i - 2], path[i - 1], path[i]
        d0 = (b[0] - a[0], b[1] - a[1])
        d1 = (c_[0] - b[0], c_[1] - b[1])
        nd = next(k for k, v in DIRS.items() if v == d1)
        step = 1.0 + (rt.bend_cost if d0 != d1 else 0.0)
        if i < len(path) - 1:                     # the join cell itself is the tree's
            if rt.other_nets_at(c_, net):
                step += rt.cross_cost
            if c_ in rt.near:
                step += rt.near_cost
            if rt._parallel_neighbor(net, c_, nd):
                step += rt.par_cost
            if rt.hist:
                step += rt.hist.get(c_, 0.0)
        cost += step
    return cost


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
    cx = len(_cross_cells(rt))
    ext = 0
    if rt.rail_envelope and (rt.rail_envelope[0] is not None or rt.rail_envelope[1] is not None):
        et, eb = rt.rail_envelope
        for net, (edges, _, _) in state.items():
            if "#" in net:
                continue
            for a, b in edges:
                if (et is not None and (a[1] <= et or b[1] <= et)) or (eb is not None and (a[1] >= eb or b[1] >= eb)):
                    ext += 1
    # Avoid exterior rail-envelope loops and >=10-cell perimeter detours around device columns!
    return (failed, ext, round(wl + 9.5 * cx, 3), cx)


def route_all(terminals_by_net: dict, blocked: set, bounds, net_order=None, router=None, rrr_iters=3, **kw) -> RouteResult:
    """Route all nets, then negotiated rip-up-and-reroute (PathFinder-style history costs on
    crossing cells) to cut local crossings without introducing long perimeter detour loops; the best routing seen is kept.
    Pass an existing `router` to keep occupancy from earlier passes."""
    kw.setdefault("bend_cost", 4.5)
    kw.setdefault("cross_cost", 7.5)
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
    from .ablation import on as abl
    if abl("norrr"):
        rrr_iters = 0
    elif sum(1 for _, _, u in state.values() if u) > max(3, len(order) // 3):
        rrr_iters = min(rrr_iters, 1)
    hist = {}
    base_cross = rt.cross_cost
    for it in range(rrr_iters):
        cc = _cross_cells(rt)
        if not cc and not any(u for _, _, u in state.values()):
            break
        for c in cc:
            hist[c] = hist.get(c, 0.0) + 1.5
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
        rt.cross_cost = base_cross * (1.0 + 0.25 * (it + 1))
        for n in victims:
            _rip(rt, n, state[n][0])
        for n in sorted(victims, key=lambda n: (_hpwl(terminals_by_net[n]), n)):
            state[n] = _route_net(rt, n, terminals_by_net[n])
        q = _quality(rt, state)
        if q < best_q:
            best_q, best = q, _snapshot(rt, state)
    rt.cross_cost = base_cross
    rt.hist = {}
    state = _restore(rt, best)
    res = RouteResult()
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
