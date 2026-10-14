"""Router registry (WP-F; I5 §5.4.7; libavoid approved by decision U1).

Grid-level interface (realize calls it between terminal collection and wire emission):
    ROUTERS[name](terms_by_net, blocked, bounds, reserved, cfg: config.RouterConfig, **ctx) -> route.RouteResult
Drawing-level interface (the router re-draws the whole schematic from a placement; LEVEL[name] == 'drawing'):
    ROUTERS[name](c, pl, st, cfg: config.EngineConfig, **ctx) -> schematic.Schematic
Native (LEVEL 'native'): ROUTERS['native'](c, pl=None, st=None, cfg=None, source=Schematic) returns the baseline's own
drawing unchanged.

| name         | level   | definition                                                                                    |
| anchor       | grid    | route.route_all with RouterConfig (A* costs, junction rules, negotiated RRR)                  |
| anchor_rrr0  | grid    | the same with rrr_iters = 0 (no rip-up)                                                       |
| blind0       | grid    | rrr_iters = 0 and cross_cost = 0 (crossing-unaware maze router)                               |
| libavoid     | grid    | scripts/libavoid_route.js in a separate Node process (LGPL, never linked): every symbol and   |
|              |         | text box an obstacle, orthogonal connectors between named pins (pin direction = visibility),  |
|              |         | shapeBufferDistance 10, nudging on; multi-pin nets as Manhattan-MST pin pairs (this build has |
|              |         | no hyperedge router); output snapped to the 10 px grid and checked against the extraction     |
|              |         | semantics (no shared edge, no foreign pin / node / bend on the path, crossings straight);     |
|              |         | a connector that breaks them is dropped and its pins go to `failed` (realize labels them)     |
| elk_ia       | drawing | elkjs layered INTERACTIVE seeded with the slot positions and flips; rails are ELK nodes next  |
|              |         | to their pin (adapter fix of I5 §2.4 B); placement fidelity recorded (baselines/elk.layout)   |
| native       | native  | the baseline's own drawing                                                                    |

Every external drawing gets contacts.contact_audit and the certificate (the caller does both). Per-stage statistics
(`RouteResult.stats`): initial crossings, crossings after each rip-up round, failed terminals; libavoid adds the
connector counts, the dropped connectors by reason and its own run time.
"""
from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

PLANNED = ("anchor", "anchor_rrr0", "blind0", "elk_ia", "libavoid", "native")
EXTERNAL = ("elk_ia", "libavoid")

ROUTERS: dict = {}   # name -> callable (see LEVEL for the interface)
LEVEL: dict = {}     # name -> 'grid' | 'drawing' | 'native'

SRV = Path("/media/lenovo/data2/netlist2schematic")
LIBAVOID_DIR = Path(os.environ.get("N2S_LIBAVOID_DIR", str(SRV / "tools" / "libavoid")))
LIBAVOID_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "libavoid_route.js"
LIBAVOID_PARAMS = {"shapeBufferDistance": 10, "idealNudgingDistance": 10, "segmentPenalty": 50}


def register(name: str, level: str = "grid"):
    """Decorator: ROUTERS[name] = fn, LEVEL[name] = level."""
    def deco(fn):
        ROUTERS[name] = fn
        LEVEL[name] = level
        return fn
    return deco


def _rcfg(cfg):
    from .config import EngineConfig, RouterConfig
    if cfg is None:
        return EngineConfig.active().router
    if isinstance(cfg, EngineConfig):
        return cfg.router
    if not isinstance(cfg, RouterConfig):
        raise TypeError(f"expected RouterConfig, got {type(cfg).__name__}")
    return cfg


def _route_anchor(terms_by_net, blocked, bounds, reserved, cfg, route_kw=None, regions=None):
    from .route import route_all
    kw = dict(route_kw or {})
    rrr = kw.pop("rrr_iters", cfg.rrr_iters)
    return route_all(terms_by_net, blocked, bounds, rrr_iters=rrr, cfg=cfg, regions=regions, reserved=reserved, **kw)


@register("anchor")
def anchor(terms_by_net, blocked, bounds, reserved, cfg=None, *, route_kw=None, regions=None, **ctx):
    """ANCHOR's own A* router with negotiated rip-up and reroute (round-2 router under RouterConfig)."""
    return _route_anchor(terms_by_net, blocked, bounds, reserved, _rcfg(cfg), route_kw, regions)


@register("anchor_rrr0")
def anchor_rrr0(terms_by_net, blocked, bounds, reserved, cfg=None, *, route_kw=None, regions=None, **ctx):
    """ANCHOR's A* without rip-up and reroute."""
    import dataclasses
    return _route_anchor(terms_by_net, blocked, bounds, reserved, dataclasses.replace(_rcfg(cfg), rrr_iters=0),
                         {k: v for k, v in (route_kw or {}).items() if k != "rrr_iters"}, regions)


@register("blind0")
def blind0(terms_by_net, blocked, bounds, reserved, cfg=None, *, route_kw=None, regions=None, **ctx):
    """Crossing-unaware maze router: ANCHOR's A* with cross_cost 0 and no rip-up."""
    import dataclasses
    kw = {k: v for k, v in (route_kw or {}).items() if k not in ("rrr_iters", "cross_cost")}
    return _route_anchor(terms_by_net, blocked, bounds, reserved,
                         dataclasses.replace(_rcfg(cfg), rrr_iters=0, cross_cost=0.0), kw, regions)


# --------------------------------------------------------------------------------------------- libavoid
def _snap_cells(pts, g):
    """Polyline in px -> list of grid cells with unit steps (oblique pieces after snapping become an L)."""
    snapped = []
    for x, y in pts:
        c = (int(round(x / g)), int(round(y / g)))
        if not snapped or snapped[-1] != c:
            snapped.append(c)
    cells = [snapped[0]] if snapped else []
    for b in snapped[1:]:
        a = cells[-1]
        if a[0] != b[0] and a[1] != b[1]:
            mids = [(b[0], a[1])]
        else:
            mids = []
        for tgt in mids + [b]:
            cur = cells[-1]
            while cur != tgt:
                dx = (tgt[0] > cur[0]) - (tgt[0] < cur[0])
                dy = (tgt[1] > cur[1]) - (tgt[1] < cur[1])
                cur = (cur[0] + dx, cur[1] + dy)
                cells.append(cur)
    return cells


def _check_path(rt, key, cells, junction_rules=True):
    """Reason the snapped connector breaks the extraction semantics against already accepted nets, else None."""
    from .route import AXIS
    if len(cells) < 2:
        return "degenerate"
    seen = set()
    for i in range(1, len(cells)):
        a, b = cells[i - 1], cells[i]
        if b in seen and b != cells[-1]:
            return "self_loop"
        seen.add(a)
        o = rt._edge_owner(a, b)
        if o is not None and o != key:
            return "shared_edge"
        last = i == len(cells) - 1
        if last:
            continue
        t = rt.term_cells.get(b)
        if t is not None and t != key:
            return "foreign_pin"
        others = rt.other_nets_at(b, key)
        if not others:
            continue
        nxt = cells[i + 1]
        bend = (b[0] - a[0], b[1] - a[1]) != (nxt[0] - b[0], nxt[1] - b[1])
        if bend:
            return "bend_on_wire"
        if not junction_rules:
            continue
        d = "H" if a[1] == b[1] else "V"
        for o in others:
            if rt.node.get(b) == o:
                return "foreign_node"
            ax = rt._passes_axis(b, o)
            if ax is None or ax == d:
                return "not_straight_crossing"
    return None


def _libavoid_job(terms_by_net, insts, obstacles, g):
    from .realize import _label_box
    order_keys = list(terms_by_net)
    pid_of, shapes, by_inst, extra = {}, [], {}, []
    pid = 0
    for k in order_keys:
        for t in terms_by_net[k]:
            pid += 1
            pid_of[id(t)] = pid
            own = t.owner if isinstance(t.owner, tuple) else None
            iid = own[1] if own and len(own) >= 2 and own[0] == "pin" else None
            pin = {"pid": pid, "x": t.cell[0] * g, "y": t.cell[1] * g, "dir": t.escape}
            if iid is not None and insts is not None and iid in insts:
                by_inst.setdefault(iid, []).append(pin)
            else:
                extra.append(pin)
    for iid, inst in (insts or {}).items():
        if inst.role == "dot":
            continue
        x0, y0, x1, y1 = inst.bbox()
        shapes.append({"id": iid, "box": [x0, y0, x1, y1], "pins": by_inst.get(iid, [])})
    for p in extra:           # terminals without a known owner: a 2 px pin box at the point
        shapes.append({"id": f"pt{p['pid']}", "box": [p["x"] - 1, p["y"] - 1, p["x"] + 1, p["y"] + 1],
                       "pins": [dict(p)]})
    obs = [list(map(float, b)) for b in (obstacles or [])]
    if insts is not None and obstacles is None:
        for inst in insts.values():
            lb = _label_box(inst)
            if lb:
                obs.append([float(v) for v in lb])
    nets = []
    for ki, k in enumerate(order_keys):
        ts = terms_by_net[k]
        if len(ts) >= 2:
            nets.append({"key": ki, "pins": [pid_of[id(t)] for t in ts]})
    return order_keys, pid_of, {"shapes": shapes, "obstacles": obs, "nets": nets}


@register("libavoid")
def libavoid(terms_by_net, blocked, bounds, reserved, cfg=None, *, insts=None, obstacles=None, params=None,
             timeout=600, route_kw=None, regions=None, **ctx):
    """Orthogonal connectors from libavoid (separate Node process), snapped to the 10 px grid and checked against the
    extraction semantics; see the module table. Returns a RouteResult whose `router` holds the accepted occupancy, so
    realize's leftover labelling (connect_to_tree) works unchanged."""
    from .route import G, RouteResult, Router, _cross_cells, _hpwl, base_net
    rc = _rcfg(cfg)
    order_keys, pid_of, job = _libavoid_job(terms_by_net, insts, obstacles, G)
    job["params"] = dict(LIBAVOID_PARAMS, **(params or {}))
    t0 = time.time()
    p = subprocess.run(["node", str(LIBAVOID_SCRIPT)], input=json.dumps(job), capture_output=True, text=True,
                       timeout=timeout, env=dict(os.environ, N2S_LIBAVOID_DIR=str(LIBAVOID_DIR)))
    if p.returncode != 0:
        raise RuntimeError("libavoid_route.js failed: " + (p.stderr or "")[-600:])
    out = json.loads(p.stdout)
    t_call = time.time() - t0
    rt = Router(bounds, blocked, bend_cost=rc.bend_cost, cross_cost=rc.cross_cost, near_cost=rc.near_cost,
                par_cost=rc.par_cost, reserved=reserved, junction_rules=rc.junction_rules)
    for k, ts in terms_by_net.items():
        for t in ts:
            rt.term_cells[t.cell] = k
    paths = {order_keys[n["key"]]: n for n in out["nets"]}
    term_of = {pid_of[id(t)]: t for ts in terms_by_net.values() for t in ts}
    res = RouteResult()
    dropped: dict = {}
    n_conn = 0
    for k in sorted(paths, key=lambda kk: (_hpwl(terms_by_net[kk]), kk)):
        ts = terms_by_net[k]
        edges, tree, deg = set(), set(), {}
        uf = {pid_of[id(t)]: pid_of[id(t)] for t in ts}

        def find(a):
            while uf[a] != a:
                uf[a] = uf[uf[a]]
                a = uf[a]
            return a
        for pts, (pa, pb) in zip(paths[k]["paths"], paths[k]["pairs"]):
            n_conn += 1
            cells = _snap_cells(pts, G)
            ta, tb = term_of[pa], term_of[pb]
            if cells and (cells[0] != ta.cell or cells[-1] != tb.cell):
                why = "endpoint_moved"
            else:
                why = _check_path(rt, k, cells, rc.junction_rules)
            if why is not None:
                dropped[why] = dropped.get(why, 0) + 1
                continue
            rt.commit(k, cells, tree, deg, edges, dedup=True)
            uf[find(pa)] = find(pb)
        comps: dict = {}
        for t in ts:
            comps.setdefault(find(pid_of[id(t)]), []).append(t)
        main = max(comps.values(), key=len) if comps else []
        left = [t for t in ts if t not in main]
        res.net_edges[k] = edges
        if left:
            res.failed[k] = left
        res.joins[k] = {cc for cc, kk in deg.items() if kk >= 3}
    res.crossings = len(_cross_cells(rt))
    res.router = rt
    res.stats = {"router": "libavoid", "n_nets": len(paths), "connectors": n_conn,
                 "dropped": sum(dropped.values()), "dropped_by": dropped, "t_libavoid_ms": out.get("t_ms"),
                 "t_call_s": round(t_call, 3), "final_crossings": res.crossings,
                 "final_failed": sum(len(v) for v in res.failed.values()),
                 "failed_nets": sorted({base_net(k) for k in res.failed}, key=str)}
    return res


# --------------------------------------------------------------------------------------------- drawing level
@register("elk_ia", level="drawing")
def elk_ia(c, pl, st=None, cfg=None, *, direction="RIGHT", seed=1, rails="nodes", rail_seed=True, **ctx):
    """elkjs interactive layered routing seeded with the placement (adapter fix of I5 §2.4 B): baselines/elk.layout
    with the slot positions and flips of `pl`, rails as ELK nodes seeded next to their pin. Returns the drawing; its
    placement fidelity (Kendall tau-b of slot vs ELK order) is in sch.meta['fidelity']."""
    from .baselines import elk
    from .realize import OX, OY, PX, PY, choose_symbol
    from .netlist import is_ground, is_supply
    pitch = ctx.get("pitch") or (PX, PY)
    rails_ = {"gnd": sorted({n for n in c.nets() if is_ground(n)}), "vdd": sorted({n for n in c.nets() if is_supply(n)})}
    pos = {}
    for d in c.devices:
        sym, _ = choose_symbol(d, pl.info[d.name], rails_)
        pos[d.name] = (OX + pl.col[d.name] * pitch[0] - sym.w / 2, OY + pl.row[d.name] * pitch[1])
    return elk.layout(c, direction=direction, seed=seed, positions=pos, interactive=True, rails=rails,
                      rail_seed=rail_seed, flips=pl.flipH, slots=pl)


@register("native", level="native")
def native(c, pl=None, st=None, cfg=None, *, source=None, **ctx):
    """The baseline's own drawing (no re-routing)."""
    if source is None:
        raise ValueError("router 'native' needs source= (the baseline drawing)")
    return source


def route_grid(name, terms_by_net, blocked, bounds, reserved, cfg=None, **ctx):
    """Run grid router `name` (LEVEL 'grid')."""
    if LEVEL.get(name) != "grid":
        raise ValueError(f"router {name!r} is not a grid-level router (level={LEVEL.get(name)!r})")
    return ROUTERS[name](terms_by_net, blocked, bounds, reserved, cfg, **ctx)


__all__ = ["PLANNED", "EXTERNAL", "ROUTERS", "LEVEL", "register", "anchor", "anchor_rrr0", "blind0", "libavoid",
           "elk_ia", "native", "route_grid", "LIBAVOID_DIR", "LIBAVOID_SCRIPT", "LIBAVOID_PARAMS"]
