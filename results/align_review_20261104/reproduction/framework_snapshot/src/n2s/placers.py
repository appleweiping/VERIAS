"""Placer registry (WP-F; I5 §5.4.5; ROUND3_DECISIONS.md amendment 9 template placer).

Interface: PLACERS[name](c, st, *, seed=0, cfg=None, source=None, col_gap=45) -> place.Placement

| name          | definition                                                                                      |
| anchor        | CP-SAT with cfg.conv and the I5/I6 symmetry protocol (place.place; WP-P owns the model)         |
| reduced       | use_rows=False, symmetry off, port sides off; keeps stack, HPWL, vspan, width ("reduced-convention") |
| cfree         | reduced + stack=0, R = ceil(sqrt(n)) + 1, gate_side=none ("convention-free")                   |
| template      | recognised blocks by fixed templates, no CP-SAT (Hsu & Lin spirit, not a reimplementation)     |
| elk / weave   | layout-only runs of the baselines, then from_drawing                                            |
| from_drawing  | slot mapping of a drawing (x-clusters -> columns, y order kept); records fidelity tau_x/tau_y   |
| hier          | I6 place_hier (after the MVP; not registered)                                                   |

Orientation is a separate factor (I5 §5.4.3): every placer except `anchor` (place.py applies cfg.gate_side itself)
finishes with `orient(c, pl, st, level)`: 'none' = every device in its default orientation (gate/base left), pairs
included; 'mirror_only' = recognised symmetric pairs mirrored (gates outward), nothing else chosen; 'heuristic' and
'heuristic+local' = place._choose_orientations (the local search runs later, in realize); 'native' = the source
drawing's flips (from_drawing / elk / weave; equals 'none' for drawings without mirrored devices).

Every returned Placement carries `placer` and, for slot mappings, `fidelity` = {tau_x, tau_y, col_gap, n_cols, n_rows,
merged_rows, n_dev} (Kendall tau-b between the slot columns/rows and the source x/y centres; I5 flags tau < 0.8) and
`src_flips`.
"""
from __future__ import annotations

import dataclasses
import inspect
import math

PLANNED = ("anchor", "reduced", "cfree", "template", "elk", "weave", "from_drawing", "hier")
FIDELITY_MIN = 0.8   # I5 §5.4.7: cells below are flagged and excluded from same-placement contrasts

PLACERS: dict = {}   # name -> callable(c, st, *, seed=0, cfg=None, source=None, col_gap=45) -> Placement


def register(name: str):
    """Decorator: PLACERS[name] = fn."""
    def deco(fn):
        PLACERS[name] = fn
        return fn
    return deco


def _cfg(cfg):
    from .config import EngineConfig
    return EngineConfig.active(cfg)


def kendall_tau_b(x, y) -> float:
    """Kendall tau-b (ties in x and y corrected); 1.0 for fewer than two distinct pairs."""
    n = len(x)
    conc = disc = tx = ty = 0
    for i in range(n):
        for j in range(i + 1, n):
            dx = (x[i] > x[j]) - (x[i] < x[j])
            dy = (y[i] > y[j]) - (y[i] < y[j])
            if dx == 0 and dy == 0:
                continue
            if dx == 0:
                tx += 1
            elif dy == 0:
                ty += 1
            elif dx == dy:
                conc += 1
            else:
                disc += 1
    den = math.sqrt((conc + disc + tx) * (conc + disc + ty))
    return 1.0 if den == 0 else (conc - disc) / den


# --------------------------------------------------------------------------------------------- orientation levels
def orient(c, pl, st, level: str, src_flips=None):
    """Apply orientation level `level` to placement `pl` in place (see the module docstring); returns pl."""
    from .place import _choose_orientations, symmetry_groups
    TR = ("nmos", "pmos", "npn", "pnp")
    for d in pl.info:
        pl.flipH[d] = False
        pl.flipV[d] = False
    if level in ("none", None):
        return pl
    if level == "native":
        for d in pl.info:
            pl.flipH[d] = bool((src_flips or {}).get(d, False))
        return pl
    if level == "mirror_only":
        kind = {d.name: d.kind for d in c.devices}
        for a, b in (st.sym_pairs if st is not None else ()):
            if a in pl.col and b in pl.col and kind.get(a) in TR and kind.get(b) in TR and pl.row[a] == pl.row[b]:
                left, right = (a, b) if pl.col[a] < pl.col[b] else (b, a)
                pl.flipH[left], pl.flipH[right] = False, True          # gates outward
        return pl
    if level in ("heuristic", "heuristic+local"):
        groups = []
        if st is not None and st.sym_pairs:
            groups = [[p for p in g if pl.row.get(p[0]) == pl.row.get(p[1])] for g in symmetry_groups(st, c)[0]]
        _choose_orientations(c, pl, st, groups)
        return pl
    raise ValueError(f"unknown orientation level {level!r}")


# --------------------------------------------------------------------------------------------- CP-SAT placers
@register("anchor")
def anchor(c, st, *, seed: int = 0, cfg=None, source=None, col_gap: int = 45, plan=None):
    """ANCHOR's CP-SAT placement (place.place), configured by cfg (WP-P reads the fields it implements)."""
    from . import place as P
    cfg = _cfg(cfg)
    kw = dict(plan=plan, time_limit=cfg.det_time, seed=seed, workers=cfg.workers, islands=cfg.islands)
    if "cfg" in inspect.signature(P.place).parameters:
        kw["cfg"] = cfg
    pl = P.place(c, st, **kw)
    pl.placer = "anchor"
    return pl


@register("reduced")
def reduced(c, st, *, seed: int = 0, cfg=None, source=None, col_gap: int = 45):
    """Reduced-convention CP-SAT (the I5 pilot's 'cpsat_generic'): no current-flow rows, no symmetry, no port sides;
    stack, HPWL, vertical span and width terms remain. Orientation by cfg.gate_side."""
    from . import place as P
    from .recognize import recognize
    cfg = _cfg(cfg)
    st = st or recognize(c)
    stg = dataclasses.replace(st, sym_pairs=[], self_sym=[], ports_in=[], ports_out=[])
    pl = P._place_single(c, stg, None, cfg.det_time, seed, use_symmetry=False, use_rows=False, workers=cfg.workers)
    orient(c, pl, st, cfg.gate_side)
    pl.placer = "reduced"
    return pl


@register("cfree")
def cfree(c, st, *, seed: int = 0, cfg=None, source=None, col_gap: int = 45):
    """Convention-free CP-SAT: reduced without the stack term, R = ceil(sqrt(n)) + 1 rows, orientation 'none'.
    Objective = HPWL (2 per slot column, 1 above 4 pins) + 3 x vertical span + 3 x width, as in place._place_single."""
    from ortools.sat.python import cp_model

    from .netlist import is_ground, is_supply
    from .place import Placement, analyze_devices
    cfg = _cfg(cfg)
    infos, _ = analyze_devices(c)
    names = [d.name for d in c.devices]
    n = len(names)
    R = math.ceil(math.sqrt(max(n, 1))) + 1
    C = max(2, n)
    m = cp_model.CpModel()
    r = {d: m.NewIntVar(0, R - 1, f"r_{d}") for d in names}
    x = {d: m.NewIntVar(0, C - 1, f"x_{d}") for d in names}
    m.AddAllDifferent([r[d] * C + x[d] for d in names])
    cost = []
    nets = {}
    for d in c.devices:
        for net in d.pins.values():
            if not (is_ground(net) or is_supply(net)):
                nets.setdefault(net, set()).add(d.name)
    for net in sorted(nets):
        ds = sorted(nets[net])
        if len(ds) < 2:
            continue
        lo, hi = m.NewIntVar(0, C - 1, f"xl_{net}"), m.NewIntVar(0, C - 1, f"xh_{net}")
        rlo, rhi = m.NewIntVar(0, R - 1, f"rl_{net}"), m.NewIntVar(0, R - 1, f"rh_{net}")
        for d in ds:
            m.Add(lo <= x[d])
            m.Add(hi >= x[d])
            m.Add(rlo <= r[d])
            m.Add(rhi >= r[d])
        w = 1 if len(ds) <= 4 else 0.5
        cost.append(int(cfg.conv.hpwl * 2 * w) * (hi - lo))
        cost.append(cfg.conv.vspan * (rhi - rlo))
    width = m.NewIntVar(0, C - 1, "width")
    for d in names:
        m.Add(width >= x[d])
    cost.append(cfg.conv.width * 3 * width)
    m.Minimize(sum(cost))
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = cfg.workers
    solver.parameters.random_seed = seed
    if cfg.deterministic:
        solver.parameters.max_deterministic_time = cfg.det_time
        solver.parameters.interleave_search = True
        if cfg.wall_cap_factor is not None:
            solver.parameters.max_time_in_seconds = cfg.wall_cap_factor * cfg.det_time
    else:
        solver.parameters.max_time_in_seconds = cfg.det_time
    status = solver.Solve(m)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        # no symmetry or other side constraint: the model is always feasible; UNKNOWN = budget exhausted before a
        # first solution -> the row-major constructive solution (recorded)
        row = {d: i // C for i, d in enumerate(names)}
        col = {d: i % C for i, d in enumerate(names)}
        stat = "UNKNOWN_CONSTRUCTIVE"
    else:
        row = {d: solver.Value(r[d]) for d in names}
        col = {d: solver.Value(x[d]) for d in names}
        stat = solver.StatusName(status)
    uc = {v: i for i, v in enumerate(sorted(set(col.values())))}
    ur = {v: i for i, v in enumerate(sorted(set(row.values())))}
    pl = Placement(row={d: ur[v] for d, v in row.items()}, col={d: uc[v] for d, v in col.items()}, info=infos,
                   n_rows=len(ur), n_cols=len(uc), status=stat,
                   objective=solver.ObjectiveValue() if stat != "UNKNOWN_CONSTRUCTIVE" else 0.0,
                   solve_time=solver.WallTime())
    orient(c, pl, st, "none")
    pl.placer = "cfree"
    return pl


# --------------------------------------------------------------------------------------------- slot mapping
def _read_source(source):
    from pathlib import Path

    from .drawio import read_drawio
    from .schematic import Schematic
    if isinstance(source, Schematic):
        return source
    if isinstance(source, Path):
        source = source.read_text(encoding="utf-8")
    if isinstance(source, str):
        if source.lstrip().startswith("<"):
            return read_drawio(source)
        if source.lstrip().upper().startswith(("VERSION", "SHEET", "WIRE", "SYMBOL")):
            from .baselines.weave import asc_to_schematic
            return asc_to_schematic(source)
        p = Path(source)
        if p.exists():
            return _read_source(p)
    raise ValueError(f"from_drawing: unsupported source {type(source).__name__}")


def _axis_x(inst):
    """x of a device's column axis: the channel pins (d/s, c/e) of a transistor (the slot column realize uses: a
    mirrored transistor keeps its channel on the axis), else the symbol centre."""
    roles = [r for r in ("d", "s", "c", "e") if r in inst.sym.pins]
    if inst.sym.name.startswith(("nmos", "pmos", "npn", "pnp")) and len(roles) >= 2:
        xs = [inst.pin_xy(r)[0] for r in roles]
        return sum(xs) / len(xs)
    return inst.x + inst.sym.w / 2


def slot_map(c, sch, col_gap: float = 45):
    """(row, col, pos, flips, merged_rows) of a drawing: x-clusters (gap > col_gap) -> columns, y order kept within a
    column, rows aligned across columns by the median within-column gap (port of r3/I5 fx_cert_factorial.slotify_t;
    a transistor's x is its channel axis, see _axis_x)."""
    names = {d.name for d in c.devices}
    pos, flips = {}, {}
    for i in sch.insts.values():
        if i.role != "device":
            continue
        key = (i.dev or (i.label or "").split("\n")[0] or "").split(":")[0].strip()
        if key not in names and key[1:] in names:
            key = key[1:]
        if key in names:
            pos[key] = (_axis_x(i), i.y + i.sym.h / 2)
            flips[key] = bool(i.flipH)
    missing = sorted(names - set(pos))
    if missing:
        raise ValueError(f"from_drawing: devices missing in the source drawing: {missing[:5]}")
    order = sorted(pos, key=lambda d: (pos[d][0], d))
    cols, cur, x0 = {}, 0, None
    for d in order:
        x = pos[d][0]
        if x0 is None:
            x0 = x
        elif x - x0 > col_gap:
            cur += 1
            x0 = x
        cols[d] = cur
    bycol = {}
    for d, k in cols.items():
        bycol.setdefault(k, []).append(d)
    gaps = []
    for ds in bycol.values():
        ys = sorted(pos[d][1] for d in ds)
        gaps += [b - a for a, b in zip(ys, ys[1:]) if b - a > 5]
    dy = sorted(gaps)[len(gaps) // 2] if gaps else 100.0
    ymin = min(p[1] for p in pos.values())
    rows, merged = {}, 0
    for k, ds in bycol.items():
        prev = -1
        for d in sorted(ds, key=lambda d: (pos[d][1], d)):
            want = int(round((pos[d][1] - ymin) / dy))
            r = max(prev + 1, want)
            merged += r != want
            rows[d] = r
            prev = r
    ur = {v: i for i, v in enumerate(sorted(set(rows.values())))}
    uc = {v: i for i, v in enumerate(sorted(set(cols.values())))}
    return ({d: ur[v] for d, v in rows.items()}, {d: uc[v] for d, v in cols.items()}, pos, flips, merged)


@register("from_drawing")
def from_drawing(c, st, *, seed: int = 0, cfg=None, source=None, col_gap: int = 45):
    """Slot mapping of an existing drawing (port of fx_cert_factorial.slotify_t) with fidelity statistics.
    source: Schematic, draw.io text, LTspice .asc text, or a path. Orientation by cfg.gate_side ('native' copies the
    source flips)."""
    from .place import Placement, analyze_devices
    from .recognize import recognize
    if source is None:
        raise ValueError("from_drawing needs source= (a drawing)")
    cfg = _cfg(cfg)
    sch = _read_source(source)
    row, col, pos, flips, merged = slot_map(c, sch, col_gap)
    infos, _ = analyze_devices(c)
    pl = Placement(row=row, col=col, info=infos, n_rows=len(set(row.values())), n_cols=len(set(col.values())),
                   status="SLOTIFIED")
    nm = sorted(pos)
    pl.fidelity = {"tau_x": round(kendall_tau_b([col[n] for n in nm], [pos[n][0] for n in nm]), 3),
                   "tau_y": round(kendall_tau_b([row[n] for n in nm], [pos[n][1] for n in nm]), 3),
                   "col_gap": col_gap, "n_cols": pl.n_cols, "n_rows": pl.n_rows, "merged_rows": merged,
                   "n_dev": len(nm)}
    pl.fidelity["ok"] = pl.fidelity["tau_x"] >= FIDELITY_MIN and pl.fidelity["tau_y"] >= FIDELITY_MIN
    pl.src_flips = flips
    orient(c, pl, st or recognize(c), cfg.gate_side, flips)
    pl.placer = "from_drawing"
    return pl


@register("elk")
def elk(c, st, *, seed: int = 0, cfg=None, source=None, col_gap: int = 45):
    """Layout-only run of the ELK baseline (native layered layout, rails as nodes), then from_drawing."""
    if source is None:
        from .baselines import elk as E
        source = E.run(c, fair=False)
    pl = from_drawing(c, st, seed=seed, cfg=cfg, source=source, col_gap=col_gap)
    pl.placer = "elk"
    return pl


@register("weave")
def weave(c, st, *, seed: int = 0, cfg=None, source=None, col_gap: int = 45, mode: str = "polarity_safe"):
    """Layout-only run of the Weave baseline (its official CLI on the polarity-safe netlist), then from_drawing."""
    if source is None:
        from .baselines import weave as W
        source, info = W.run(c, mode=mode, fair=False)
        if not source.insts:
            raise RuntimeError(f"weave produced no drawing: {info.get('stdout', '')[-200:]}")
    pl = from_drawing(c, st, seed=seed, cfg=cfg, source=source, col_gap=col_gap)
    pl.placer = "weave"
    return pl


# --------------------------------------------------------------------------------------------- template placer
@register("template")
def template(c, st, *, seed: int = 0, cfg=None, source=None, col_gap: int = 45):
    """Building-block template placer (no CP-SAT; I5 §5.4.5, in the spirit of Hsu & Lin, not a reimplementation).
    Blocks: each recognised differential pair with its tail (pair on one row, tail centred below, the mirror load of
    the pair mirrored on the row above, cascodes stacked above), each remaining current mirror (one row, equal
    pitch), and single devices. Rows come from the current-flow level (place.analyze_devices); blocks are ordered left
    to right by signal flow (breadth-first distance from the input ports over non-rail nets, bias blocks first) and
    packed greedily into columns. Uses the I6 hierarchy when hierarchy.build_hierarchy is available (stage order),
    else the round-2 structures."""
    from .netlist import is_ground, is_supply
    from .place import Placement, analyze_devices
    from .recognize import classify_port, recognize
    cfg = _cfg(cfg)
    st = st or recognize(c)
    infos, lvl = analyze_devices(c)
    by = {d.name: d for d in c.devices}
    names = [d.name for d in c.devices]

    def level(d):
        inf = infos[d]
        if inf.upper is None:
            return None
        v = lvl.get(inf.upper)
        if is_supply(inf.upper):
            v = 0
        return v

    # base rows: current-flow level of the upper net, compressed
    lv = {d: level(d) for d in names}
    known = sorted({v for v in lv.values() if v is not None})
    rank = {v: i for i, v in enumerate(known)}
    base_row = {d: (rank[lv[d]] if lv[d] is not None else len(known)) for d in names}
    # blocks
    used, blocks = set(), []
    for a, b, tail_net in st.diff_pairs:
        if a in used or b in used:
            continue
        blk = {"cells": {}, "kind": "pair"}
        r0 = max(base_row[a], base_row[b])
        blk["cells"][a] = (r0, 0)
        blk["cells"][b] = (r0, 2)
        used |= {a, b}
        tails = [t for t in st.tails if t not in used and tail_net in by[t].pins.values()]
        if tails:
            blk["cells"][tails[0]] = (r0 + 1, 1)
            used.add(tails[0])
        drains = {by[a].pins.get("d") or by[a].pins.get("c"), by[b].pins.get("d") or by[b].pins.get("c")}
        for devs, gate, diode in st.mirrors:
            load = [x for x in devs if x not in used and any(n in drains for n in by[x].pins.values())]
            if len(load) == 2:
                blk["cells"][load[0]] = (r0 - 1, 0)
                blk["cells"][load[1]] = (r0 - 1, 2)
                used |= set(load)
                break
        for lo, up in st.cascodes:
            for col_, dev in ((0, a), (2, b)):
                if lo == dev and up not in used:
                    rr = min(r for r, _ in blk["cells"].values()) - 1
                    blk["cells"][up] = (rr, col_)
                    used.add(up)
        blocks.append(blk)
    for devs, gate, diode in st.mirrors:
        rest = [x for x in devs if x not in used]
        if len(rest) >= 2:
            r0 = max(base_row[x] for x in rest)
            blocks.append({"kind": "mirror", "cells": {x: (r0, i) for i, x in enumerate(sorted(rest))}})
            used |= set(rest)
    for d in names:
        if d not in used:
            blocks.append({"kind": "single", "cells": {d: (base_row[d], 0)}})
            used.add(d)
    # signal-flow order: BFS distance from the input ports over non-rail nets
    net_devs = {}
    for d in c.devices:
        for n in d.pins.values():
            if not (is_ground(n) or is_supply(n)):
                net_devs.setdefault(n, []).append(d.name)
    dist = {}
    frontier = [d for n in sorted(net_devs) if classify_port(n) == "in" for d in net_devs[n]]
    for d in frontier:
        dist[d] = 0
    while frontier:
        nxt = []
        for d in frontier:
            for n in by[d].pins.values():
                for o in net_devs.get(n, ()):
                    if o not in dist:
                        dist[o] = dist[d] + 1
                        nxt.append(o)
        frontier = nxt
    far = max(dist.values(), default=0) + 1

    def bkey(b):
        ds = list(b["cells"])
        bias = all(any(classify_port(n) == "bias" for n in by[x].pins.values()) or x in st.tails for x in ds) \
            and b["kind"] != "pair"
        return (0 if bias else 1, min(dist.get(x, far) for x in ds), min(ds))
    blocks.sort(key=bkey)
    # greedy packing: blocks left to right, each in its own column range
    row, col, x = {}, {}, 0
    for b in blocks:
        cs = b["cells"]
        w = max(cc for _, cc in cs.values()) + 1
        for d, (r, cc) in cs.items():
            row[d], col[d] = r, x + cc
        x += w
    rmin = min(row.values()) if row else 0
    row = {d: r - rmin for d, r in row.items()}
    # resolve slot collisions inside a column by pushing down (keeps order)
    taken = set()
    for d in sorted(names, key=lambda d: (col[d], row[d], d)):
        while (row[d], col[d]) in taken:
            row[d] += 1
        taken.add((row[d], col[d]))
    ur = {v: i for i, v in enumerate(sorted(set(row.values())))}
    uc = {v: i for i, v in enumerate(sorted(set(col.values())))}
    pl = Placement(row={d: ur[v] for d, v in row.items()}, col={d: uc[v] for d, v in col.items()}, info=infos,
                   n_rows=len(ur), n_cols=len(uc), status="TEMPLATE")
    orient(c, pl, st, cfg.gate_side if cfg.gate_side != "native" else "none")
    pl.placer = "template"
    return pl


__all__ = ["PLANNED", "PLACERS", "FIDELITY_MIN", "register", "kendall_tau_b", "orient", "anchor", "reduced", "cfree",
           "slot_map", "from_drawing", "elk", "weave", "template"]
