"""Convention-aware slot placement with CP-SAT.

Every device occupies one slot (row r, column x) of a coarse grid. Analog drawing conventions are
encoded as constraints/costs:
  * current flows downward: a device whose *upper* net is the *lower* net of another sits below it
  * supply-connected devices on the top row, ground-connected devices on the bottom row
  * single series connections are column-aligned (vertical stacks)
  * mirror-symmetric pairs share a row and are mirrored about a common axis; axis devices on it
  * inputs to the left, outputs to the right; nets short (HPWL in slots)
An optional plan (from the LLM planner) adds soft row/column targets and relative relations.

Profiles (WP-P; ROUND3_PLAN.md §3.2, I6 §4.10, I5 §5.4.1-5.4.4, I8 §4.9, METHOD_V3 §2.8):
  * place(c, st, ...) resolves its EngineConfig from `cfg` or the environment (config.EngineConfig.from_env:
    N2S_PROFILE, default 'r2'; N2S_ABL flags). `cfg.symmetry_protocol == 'r2_retry'` runs the round-2 model and
    protocol unchanged (_place_single; bit-identical under profile 'r2', regression gate R-3); the convention weights
    (cfg.conv), the wall-clock cap (cfg.wall_cap_factor) and the gate-side levels (cfg.gate_side) are read from the
    configuration in both paths (their profile-'r2' values equal the round-2 constants).
  * `cfg.symmetry_protocol == 'i6'` (profile 'r3') runs the round-3 placer:
      - explicit RoleMap (`roles`, else Structures.roles, else roles.infer_roles) for every rail test;
      - devices, variables and constraints in canonical order (canon.canonical_order; cfg.canonical_order), so the
        layout does not depend on the device line order (I8 E6);
      - symmetry record (I5 §5.3.3): recognised pairs that share a device are dropped with a 'conflict' reason (never
        softened, never one pinned arbitrarily); bank pairs are recorded with 'bank:<node>'; 'nosym' drops, 'softsym'
        softens; the rest is enforced hard, one axis per Structures.axis_groups group;
      - feasibility lemma (I6 §4.10.1): slack domains contain their maximal violation (plan rows/cols in
        [0, max(R, |t|) + R] / [0, max(C, |t|) + C]); the constructive witness W (one row, pair j of a block at
        columns (s+j, s+n-1-j)) is the solution hint;
      - solve protocol (I6 §4.10.2): solve at T det-s; UNKNOWN -> recorded in `fallbacks`, re-solved at 4T with the
        hint; still UNKNOWN -> W is returned with status 'CONSTRUCTIVE' and budget_exhausted=True; INFEASIBLE ->
        PlacementBug (the round-2 retry without symmetry, place.py L333-335 at HEAD, is gone); `relaxed == []`;
      - deterministic mode without a wall-clock cap when cfg.wall_cap_factor is None (I5 §5.4.4; `time_capped`);
      - symmetry-preserving column compaction (I6 §4.10.4);
      - gate-side levels (I5 §5.3.7): 'heuristic+local' / 'heuristic' (heuristic here; the local search lives in
        realize), 'mirror_only' (pairs mirrored, nothing else chosen), 'none' (default orientation everywhere);
      - rule L1 (I6 §4.10.7): plan['label_nets'] never changes the placement; island_split is a shim returning the
        connected components after rails and no auto labels; components are top-level siblings ordered by signal
        flow with WL tie-breaks;
      - PlacementCache (I6 §4.10.7): one solve per (structures, roles, plan without labels, partition, seed, budget,
        configuration);
      - block-wise placement H and flat + contiguity FC (I6 §4.10.5; METHOD_V3 M2): place(..., blocks=...) /
        place_blockwise; leaves solved alone (budget max(0.3, 0.05 n_b) det-s, hint W_b, same protocol) with
        block-local symmetry (one axis per (group, block); policy 'hard_soft' = METHOD_V3 M7: hard only for
        accepted differential / cross-coupled pairs with margin >= 0.5) and composed by `compose` (bands, block
        mirror, satellites, relation devices between the blocks they join, rows aligned by current-flow level or
        local); LeafCache makes an order / band / mirror change re-use leaves (0 new CP-SAT solves); apply_move
        (route-only moves, no CP-SAT, symmetry preserved) and prox_score (straight-line crossings of per-net pin
        MSTs, inter-block HPWL; no routing) serve the arrangement search (METHOD_V3 §2.3-2.4).
"""
from __future__ import annotations

import copy
import hashlib
import itertools
import json
import math
import os
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from ortools.sat.python import cp_model

from .netlist import Circuit, Device, is_ground, is_supply
from .ablation import on as abl
from .recognize import Structures, recognize, upper_lower


@dataclass
class DevInfo:
    name: str
    kind: str
    upper: str | None = None      # net at the top pin (channel devices / vertical passives)
    lower: str | None = None
    vertical: bool = True
    flippable: bool = False       # gate/base side may be mirrored


@dataclass
class Placement:
    row: dict                      # dev -> row
    col: dict                      # dev -> col
    flipH: dict = field(default_factory=dict)
    flipV: dict = field(default_factory=dict)
    info: dict = field(default_factory=dict)       # dev -> DevInfo
    n_rows: int = 0
    n_cols: int = 0
    status: str = ""
    objective: float = 0.0
    solve_time: float = 0.0
    # ---- round 3 (I6 §4.10.2, I5 §5.3); None / empty on the round-2 path ----
    relaxed: list | None = None             # relaxed soft symmetry groups ([] in the rule path, lemma)
    budget_exhausted: bool | None = None    # True iff the constructive witness was returned
    det_time: float = 0.0                   # deterministic time spent (sum over solves)
    n_solves: int = 0                       # CP-SAT solve calls
    fallbacks: list = field(default_factory=list)          # protocol events ('unknown: ...', 'constructive: ...')
    symmetry_enforced: list | None = None   # pairs kept hard
    symmetry_softened: list | None = None   # pairs kept as soft terms
    symmetry_dropped: dict | None = None    # pair -> reason ('conflict: ...', 'ablation: ...')
    symmetry_banks: dict = field(default_factory=dict)     # bank candidate pair -> 'bank:<node>' (never enforced)
    time_capped: bool | None = None         # a wall-clock cap was hit
    axis_groups: list = field(default_factory=list)        # hard axis groups used ((group, block) split in H/FC)
    blocks: list = field(default_factory=list)             # [(block id, [devices])] in composed order (H / FC)
    block_boxes: dict = field(default_factory=dict)        # block id -> (col0, col1, row0, row1) in slots
    mode: str = "r2"                        # r2 | flat | H | FC
    cache_hit: bool = False


class PlacementBug(RuntimeError):
    """An INFEASIBLE / invalid model under the feasibility lemma: a bug, never a reason to drop symmetry."""


# ----------------------------------------------------------------------------- rail tests (names or RoleMap)
def _isg(n, roles):
    return roles.is_ground(n) if roles is not None else is_ground(n)


def _iss(n, roles):
    return roles.is_supply(n) if roles is not None else is_supply(n)


def _israil(n, roles):
    return _isg(n, roles) or _iss(n, roles)


def _cfg(cfg):
    if cfg is not None:
        return cfg
    from .recognize import env_cfg
    return env_cfg()


# ----------------------------------------------------------------------------- orientation of devices
def _net_levels(c: Circuit, oriented, roles=None):
    """Rough top-down level per net via longest path over oriented channel edges (cycle-safe)."""
    import networkx as nx
    g = nx.DiGraph()
    for up, lo in oriented:
        if up != lo:
            g.add_edge(up, lo)
    # break cycles
    while True:
        try:
            cyc = nx.find_cycle(g)
        except nx.NetworkXNoCycle:
            break
        g.remove_edge(*cyc[-1][:2])
    lvl = {}
    for n in nx.topological_sort(g):
        preds = list(g.predecessors(n))
        lvl[n] = 0 if not preds else max(lvl[p] for p in preds) + 1
    for n in g.nodes:
        if _iss(n, roles):
            lvl[n] = 0
    mx = max(lvl.values(), default=0)
    for n in g.nodes:
        if _isg(n, roles):
            lvl[n] = max(mx, 1)
    return lvl


def analyze_devices(c: Circuit, roles=None, order=None):
    """DevInfo per device and net levels. `roles` (RoleMap) replaces the name-based rail test; `order` (device names)
    fixes the iteration order (canonical order in profile 'r3'); both None = round 2."""
    devs = c.devices if order is None else [d for d in sorted(c.devices, key=_order_key(order))]
    infos = {}
    oriented = []
    for d in devs:
        ul = upper_lower(d)
        if ul is not None:
            # rail-aware drawing orientation: ground terminal at the bottom, supply at the top.
            # Two-terminal sources/diodes are flipped; MOSFETs swap drain/source (physically symmetric,
            # and equivalent under our 'ds' role matching), BJTs keep their orientation.
            if d.kind in ("diode", "vsrc", "isrc", "cccs", "ccvs", "nmos", "pmos") and (_isg(ul[0], roles) or _iss(ul[1], roles)):
                ul = (ul[1], ul[0])
            infos[d.name] = DevInfo(d.name, d.kind, ul[0], ul[1], True, d.kind in ("nmos", "pmos", "npn", "pnp"))
            oriented.append(ul)
    lvl = _net_levels(c, oriented, roles)
    for d in devs:
        if d.name in infos:
            continue
        if d.kind in ("res", "cap", "ind"):
            a, b = d.pins["p"], d.pins["n"]
            la, lb = _lvl_of(a, lvl, roles), _lvl_of(b, lvl, roles)
            if la is not None and lb is not None and la != lb:
                up, lo = (a, b) if la < lb else (b, a)
                infos[d.name] = DevInfo(d.name, d.kind, up, lo, True)
            elif _iss(a, roles) or _isg(b, roles):
                infos[d.name] = DevInfo(d.name, d.kind, a, b, True)
            elif _iss(b, roles) or _isg(a, roles):
                infos[d.name] = DevInfo(d.name, d.kind, b, a, True)
            else:
                infos[d.name] = DevInfo(d.name, d.kind, None, None, False)
        else:  # subckt, controlled sources w/o orientation
            infos[d.name] = DevInfo(d.name, d.kind, None, None, True)
    return infos, lvl


def _order_key(order):
    rk = {n: i for i, n in enumerate(order)}
    return lambda d: (rk.get(d.name, len(rk)), d.name)


def _lvl_of(n, lvl, roles=None):
    if _iss(n, roles):
        return 0
    if _isg(n, roles):
        return 10 ** 6
    return lvl.get(n)


# ----------------------------------------------------------------------------- symmetry groups
def symmetry_groups(st: Structures, c: Circuit, roles=None):
    """Group symmetric pairs that are linked through shared (non-rail) nets; one axis per group.
    Round-3 structures (st.version == 'r3'): the recognizer's axis groups restricted to a one-partner matching (pairs
    that share a device are left out; see _symmetry_plan), self-symmetric devices from the composites."""
    if getattr(st, "version", "r2") == "r3":
        rm = roles if roles is not None else st.roles
        order = [d.name for d in c.devices]
        plan = _symmetry_plan(c, st, None, True, {n: i for i, n in enumerate(order)}, rm)
        return plan["groups"], plan["selfs"]
    import networkx as nx
    by = {d.name: d for d in c.devices}
    g = nx.Graph()
    for p in st.sym_pairs:
        g.add_node(p)
    for p, q in itertools.combinations(st.sym_pairs, 2):
        nets_p = {n for x in p for n in by[x].pins.values() if not (is_ground(n) or is_supply(n))}
        nets_q = {n for x in q for n in by[x].pins.values() if not (is_ground(n) or is_supply(n))}
        if nets_p & nets_q:
            g.add_edge(p, q)
    groups = [sorted(comp) for comp in nx.connected_components(g)]
    selfs = {}
    for d in st.self_sym:
        nets_d = {n for n in by[d].pins.values() if not (is_ground(n) or is_supply(n))}
        for gi, grp in enumerate(groups):
            nets_g = {n for p in grp for x in p for n in by[x].pins.values()}
            if nets_d & nets_g:
                selfs.setdefault(gi, []).append(d)
                break
    return groups, selfs


# ----------------------------------------------------------------------------- CP-SAT model (round 2)
def _place_single(c: Circuit, st: Structures | None = None, plan: dict | None = None, time_limit: float = 10.0,
                  seed: int = 0, use_symmetry: bool = True, use_rows: bool = True, workers: int = 4,
                  *, cfg=None) -> Placement:
    """The round-2 model and protocol (profile 'r2'). `cfg` (keyword-only; None = round-2 constants) supplies the
    convention weights, the gate-side level and the wall-clock cap."""
    st = st or recognize(c)
    infos, lvl = analyze_devices(c)
    names = [d.name for d in c.devices]
    n = len(names)
    by = {d.name: d for d in c.devices}

    # rows: longest chain of stacked channel devices
    above = {}   # net -> devices whose lower net is net
    below = {}   # net -> devices whose upper net is net
    for nm, inf in infos.items():
        if inf.upper is not None and inf.vertical:
            below.setdefault(inf.upper, []).append(nm)
            above.setdefault(inf.lower, []).append(nm)
    chain = 1
    if oriented_levels := [v for k, v in lvl.items() if not is_ground(k)]:
        chain = max(oriented_levels) + 1
    R = max(1, min(chain, n)) + (1 if any(not i.vertical for i in infos.values()) else 0)
    if plan and plan.get("rows"):
        R = max(R, max(plan["rows"].values()) + 1)
    C = max(2, n)

    m = cp_model.CpModel()
    r = {d: m.NewIntVar(0, R - 1, f"r_{d}") for d in names}
    x = {d: m.NewIntVar(0, C - 1, f"x_{d}") for d in names}
    m.AddAllDifferent([r[d] * C + x[d] for d in names])
    cost = []

    W_ORDER, W_RAIL, W_STACK, W_SYM, W_HPWL, W_VSPAN, W_PORT, W_PLAN, W_WIDTH = 60, 12, 8, 40, 2, 3, 2, 6, 1
    W_GND = 6
    if cfg is not None:      # profile-'r2' values equal the constants above (config.ConvWeights)
        cw = cfg.conv
        W_ORDER, W_RAIL, W_STACK, W_SYM, W_HPWL, W_VSPAN, W_PORT, W_PLAN, W_WIDTH = (
            cw.order, cw.rail, cw.stack, cw.sym, cw.hpwl, cw.vspan, cw.port, cw.plan, cw.width)
        W_GND = cw.gnd

    # current-flow ordering (soft, large weight -> robust to cycles)
    if use_rows:
        for net, tops in above.items():
            if is_ground(net) or is_supply(net):
                continue
            for t in tops:
                for b in below.get(net, []):
                    if t == b:
                        continue
                    s = m.NewIntVar(0, R, f"so_{t}_{b}")
                    m.Add(r[t] + 1 <= r[b] + s)
                    cost.append(W_ORDER * s)
        for nm, inf in infos.items():
            if inf.upper is not None and inf.vertical:
                if is_supply(inf.upper):
                    cost.append(W_RAIL * r[nm])
                if is_ground(inf.lower) and not is_supply(inf.upper):
                    dv = m.NewIntVar(0, R, f"gb_{nm}")
                    m.Add(dv == (R - 1) - r[nm])
                    cost.append(W_GND * dv)

    # vertical stacks: pure series connections column-aligned
    for net, tops in above.items():
        bots = below.get(net, [])
        if len(tops) == 1 and len(bots) == 1 and not (is_ground(net) or is_supply(net)):
            t, b = tops[0], bots[0]
            dx = m.NewIntVar(0, C, f"st_{t}_{b}")
            m.AddAbsEquality(dx, x[t] - x[b])
            cost.append(W_STACK * dx)

    # symmetry
    groups, selfs = symmetry_groups(st, c) if use_symmetry else ([], {})
    for gi, grp in enumerate(groups):
        A2 = m.NewIntVar(0, 2 * (C - 1), f"axis_{gi}")
        for a, b in grp:
            m.Add(r[a] == r[b])
            m.Add(x[a] + x[b] == A2)
            m.Add(x[a] != x[b])
        for d in selfs.get(gi, []):
            dv = m.NewIntVar(0, 2 * C, f"sa_{d}")
            m.AddAbsEquality(dv, 2 * x[d] - A2)
            cost.append(W_SYM * dv)

    # nets: HPWL in slots (rails excluded: drawn with local symbols)
    nets = {}
    for d in c.devices:
        for role, net in d.pins.items():
            if is_ground(net) or is_supply(net):
                continue
            nets.setdefault(net, set()).add(d.name)
    for net, ds in nets.items():
        ds = sorted(ds)
        if len(ds) < 2:
            continue
        lo = m.NewIntVar(0, C - 1, f"xl_{net}")
        hi = m.NewIntVar(0, C - 1, f"xh_{net}")
        rlo = m.NewIntVar(0, R - 1, f"rl_{net}")
        rhi = m.NewIntVar(0, R - 1, f"rh_{net}")
        for d in ds:
            m.Add(lo <= x[d])
            m.Add(hi >= x[d])
            m.Add(rlo <= r[d])
            m.Add(rhi >= r[d])
        w = 1 if len(ds) <= 4 else 0.5
        cost.append(int(W_HPWL * 2 * w) * (hi - lo))
        cost.append(W_VSPAN * (rhi - rlo))

    # ports: inputs left, outputs right
    width = m.NewIntVar(0, C - 1, "width")
    for d in names:
        m.Add(width >= x[d])
    cost.append(W_WIDTH * 3 * width)
    for d in names:
        dv = by[d]
        nets_d = set(dv.pins.values())
        if any(nn in st.ports_in for nn in nets_d) and not any(d in p for g in groups for p in g):
            cost.append(W_PORT * x[d])
        if any(nn in st.ports_out for nn in nets_d):
            dvx = m.NewIntVar(0, C, f"po_{d}")
            m.Add(dvx == width - x[d])
            cost.append(W_PORT * dvx)

    # plan (LLM): soft targets and relations
    if plan:
        for d, pr in (plan.get("rows") or {}).items():
            if d in r:
                dv = m.NewIntVar(0, R, f"pr_{d}")
                m.AddAbsEquality(dv, r[d] - int(pr))
                cost.append(W_PLAN * dv)
        for d, pc in (plan.get("cols") or {}).items():
            if d in x:
                dv = m.NewIntVar(0, C + 64, f"pc_{d}")
                m.AddAbsEquality(dv, x[d] - int(pc))
                cost.append(W_PLAN * dv)
        for rel in plan.get("relations") or []:
            try:
                a, op, b = rel
            except (TypeError, ValueError):
                continue
            if a not in x or b not in x:
                continue
            s = m.NewIntVar(0, max(C, R), f"rel_{a}_{op}_{b}")
            if op == "left_of":
                m.Add(x[a] + 1 <= x[b] + s)
            elif op == "right_of":
                m.Add(x[b] + 1 <= x[a] + s)
            elif op == "above":
                m.Add(r[a] + 1 <= r[b] + s)
            elif op == "below":
                m.Add(r[b] + 1 <= r[a] + s)
            elif op == "same_row":
                m.AddAbsEquality(s, r[a] - r[b])
            elif op == "same_col":
                m.AddAbsEquality(s, x[a] - x[b])
            else:
                continue
            cost.append(W_PLAN * 2 * s)

    # plan (LLM): functional blocks stay compact; block centroids follow the signal-flow order
    if plan and plan.get("blocks"):
        W_BLOCK, W_BORDER = 3, 4
        if cfg is not None:
            W_BLOCK, W_BORDER = cfg.conv.block, cfg.conv.border
        bdev = {}
        for b in plan["blocks"]:
            ds = [d for d in b.get("devices", []) if d in x]
            if len(ds) >= 2:
                lo = m.NewIntVar(0, C - 1, f"bl_{b['name']}")
                hi = m.NewIntVar(0, C - 1, f"bh_{b['name']}")
                for d in ds:
                    m.Add(lo <= x[d])
                    m.Add(hi >= x[d])
                cost.append(W_BLOCK * (hi - lo))
            if ds:
                bdev[b["name"]] = ds
        order = [b for b in (plan.get("block_order") or []) if b in bdev]
        for a, b in zip(order, order[1:]):
            da, db = bdev[a], bdev[b]
            s_ = m.NewIntVar(0, C * len(da) * len(db) + 1, f"bo_{a}_{b}")
            # centroid(a) + 1 <= centroid(b)  <=>  |b|*sum(a) + |a||b| <= |a|*sum(b) + slack
            m.Add(len(db) * sum(x[d] for d in da) + len(da) * len(db) <= len(da) * sum(x[d] for d in db) + s_)
            cost.append(W_BORDER * s_)

    m.Minimize(sum(cost))
    solver = cp_model.CpSolver()
    env = __import__("os").environ
    solver.parameters.num_search_workers = int(env.get("N2S_CPSAT_WORKERS", workers))
    solver.parameters.random_seed = seed
    if env.get("N2S_CPSAT_DET", "1") == "1":
        # reproducible: deterministic time budget + deterministic interleaved multi-worker search
        # (wall-clock cap only as a safety net; same seed -> same placement)
        solver.parameters.max_deterministic_time = time_limit
        solver.parameters.interleave_search = True
        if cfg is None or cfg.wall_cap_factor is not None:
            solver.parameters.max_time_in_seconds = 12 * time_limit if cfg is None else cfg.wall_cap_factor * time_limit
    else:
        solver.parameters.max_time_in_seconds = time_limit
    status = solver.Solve(m)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        if use_symmetry:   # symmetry over-constrained -> retry without hard symmetry
            return _place_single(c, st, plan, time_limit, seed, use_symmetry=False, use_rows=use_rows, workers=workers,
                                 **({"cfg": cfg} if cfg is not None else {}))
        raise RuntimeError(f"placement infeasible: {solver.StatusName(status)}")
    row = {d: solver.Value(r[d]) for d in names}
    col = {d: solver.Value(x[d]) for d in names}
    # compact: drop empty columns/rows
    used_c = sorted(set(col.values()))
    remap_c = {v: i for i, v in enumerate(used_c)}
    used_r = sorted(set(row.values()))
    remap_r = {v: i for i, v in enumerate(used_r)}
    pl = Placement(row={d: remap_r[v] for d, v in row.items()}, col={d: remap_c[v] for d, v in col.items()},
                   info=infos, n_rows=len(used_r), n_cols=len(used_c), status=solver.StatusName(status),
                   objective=solver.ObjectiveValue(), solve_time=solver.WallTime())
    _choose_orientations(c, pl, st, groups, gate_side=cfg.gate_side if cfg is not None else "heuristic+local")
    return pl


def _choose_orientations(c: Circuit, pl: Placement, st: Structures, groups, gate_side: str = "heuristic+local",
                         roles=None):
    """Gate/base side: face the column centroid of the control net's other connections.
    Symmetric pairs are mirrored (both outward or both inward, whichever is cheaper).
    gate_side levels (I5 §5.3.7): 'heuristic+local' and 'heuristic' (this heuristic; the local search runs in realize),
    'mirror_only' (each pair mirrored with gates outward, nothing else chosen), 'none' (default orientation)."""
    by = {d.name: d for d in c.devices}
    net_cols = {}
    for d in c.devices:
        for role, net in d.pins.items():
            net_cols.setdefault(net, []).append((d.name, role))

    def ctrl_role(d):
        return "g" if d.kind in ("nmos", "pmos") else "b" if d.kind in ("npn", "pnp") else None

    def side_cost(dname, flip):
        d = by[dname]
        role = ctrl_role(d)
        if role is None:
            return 0.0
        net = d.pins[role]
        if _isg(net, roles) or _iss(net, roles):
            return 0.0
        others = [pl.col[o] for o, rr in net_cols.get(net, []) if o != dname]
        if not others:
            return 0.0 if not flip else 0.5   # dangling/port gate: default left
        x0 = pl.col[dname]
        cost = 0.0
        for xo in others:
            if xo == x0:
                cost += 0.25
            elif (xo < x0) == (not flip):
                cost += 0.0
            else:
                cost += 1.0
        return cost

    for dname in pl.info:
        pl.flipH[dname] = False
        pl.flipV[dname] = False
    if gate_side == "none":
        return
    paired = set()
    for grp in groups:
        for a, b in grp:
            if a not in pl.col or b not in pl.col:
                continue
            left, right = (a, b) if pl.col[a] < pl.col[b] else (b, a)
            if gate_side == "mirror_only":
                pl.flipH[left], pl.flipH[right] = False, True
                paired.update((a, b))
                continue
            out_cost = side_cost(left, False) + side_cost(right, True)    # gates outward
            in_cost = side_cost(left, True) + side_cost(right, False)     # gates inward
            if out_cost <= in_cost:
                pl.flipH[left], pl.flipH[right] = False, True
            else:
                pl.flipH[left], pl.flipH[right] = True, False
            paired.update((a, b))
    if gate_side == "mirror_only":
        return
    for dname, inf in pl.info.items():
        if dname in paired or not inf.flippable:
            continue
        pl.flipH[dname] = side_cost(dname, True) < side_cost(dname, False)


# ----------------------------------------------------------------------------- islands
def island_split(c: Circuit, label_nets=(), auto_bridges=True, *, cfg=None, roles=None):
    """Independent sub-circuits ('islands'), as human drawers separate them. Devices are connected
    through non-rail nets that are not drawn as labels. With auto_bridges, named input/bias/clock nets
    whose removal separates groups of >= 3 devices are drawn as labels (returned) and cut.

    Rule L1 (profile 'r3', cfg.auto_bridges False): a shim returning the connected components after rails (RoleMap)
    and no auto labels, independent of `label_nets` (I6 §4.10.7)."""
    import networkx as nx
    cfg = _cfg(cfg)
    if not cfg.auto_bridges:
        return _components_r3(c, roles), set()
    from .recognize import classify_port

    def comps(cut):
        g = nx.Graph()
        g.add_nodes_from(d.name for d in c.devices)
        bynet = {}
        for d in c.devices:
            for n in d.pins.values():
                if not (is_ground(n) or is_supply(n)) and n not in cut:
                    bynet.setdefault(n, []).append(d.name)
        for ds in bynet.values():
            for a, b in zip(ds, ds[1:]):
                g.add_edge(a, b)
        return [sorted(cc) for cc in nx.connected_components(g)]

    cut = set(label_nets)
    auto = set()
    if auto_bridges:
        cand = {n for n in c.nets() if classify_port(n) in ("in", "bias", "clk") and n not in cut}
        parts = comps(cut | cand)
        big = [p_ for p_ in parts if len(p_) >= 3]
        if len(big) >= 2:
            where = {d: i for i, p_ in enumerate(parts) for d in p_}
            for n in cand:
                touched = {where[d.name] for d in c.devices if n in d.pins.values()}
                if len({i for i in touched if len(parts[i]) >= 3}) >= 2:
                    auto.add(n)
        cut |= auto
    return comps(cut), auto


def _components_r3(c, roles=None, order=None):
    """Connected components over non-rail, non-body nets, ordered by signal flow (components holding an input-class
    device first, output-only last) with WL tie-breaks; device lists in canonical order."""
    import networkx as nx

    from .canon import canonical_order, device_colours, set_signature
    from .recognize import _classify_port_r3
    from .roles import infer_roles
    rm = roles if roles is not None else infer_roles(c)
    order = order or canonical_order(c, rm)
    rk = {n: i for i, n in enumerate(order)}
    g = nx.Graph()
    g.add_nodes_from(order)
    bypins = {d.name: list(d.pins.values()) for d in c.devices}
    bynet = defaultdict(list)
    for name in order:
        for n in bypins[name]:
            if not (rm.is_rail(n) or rm.is_body(n)) and name not in bynet[n]:
                bynet[n].append(name)
    for n in sorted(bynet):
        ds = bynet[n]
        for a, b in zip(ds, ds[1:]):
            g.add_edge(a, b)
    parts = [sorted(cc, key=rk.get) for cc in nx.connected_components(g)]
    if len(parts) <= 1:
        return parts
    dk = device_colours(c, rm)
    by = {d.name: d for d in c.devices}

    def key(p):
        nets = {n for d in p for n in by[d].pins.values()}
        has_in = any(rm.role(n) in ("signal_in", "control_in") or _classify_port_r3(n, c) == "in" for n in nets)
        has_out = any(rm.role(n) == "signal_out" or _classify_port_r3(n, c) == "out" for n in nets)
        return (0 if has_in and not has_out else 2 if has_out and not has_in else 1, -len(p), set_signature(p, dk),
                rk[p[0]])
    return sorted(parts, key=key)



# ----------------------------------------------------------------------------- round-3 symmetry record
def _symmetry_plan(c, st, cfg, use_symmetry, rank, rm, policy="hard"):
    """Pairs enforced / softened / dropped (with reasons), hard axis groups and self-symmetric devices (I5 §5.3.3,
    I6 §4.10). policy 'hard' (every non-conflicting pair hard) or 'hard_soft' (METHOD_V3 M7)."""
    by = {d.name: d for d in c.devices}
    big = 1 << 30

    def canon(p):
        return tuple(sorted(p, key=lambda d: (rank.get(d, big), d)))
    pairs, seen = [], set()
    for p in st.sym_pairs:
        q = canon(p)
        if frozenset(q) not in seen:
            seen.add(frozenset(q))
            pairs.append(q)
    dropped = {}
    ok = []
    for p in pairs:
        if len(set(p)) != 2 or any(d not in by for d in p) or by[p[0]].kind != by[p[1]].kind:
            dropped[p] = "invalid: unknown device, self pair or kind mismatch"
        else:
            ok.append(p)
    use = Counter(d for p in ok for d in p)
    multi = {d for d, k in use.items() if k > 1}
    if multi:
        parent = {p: p for p in ok}

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        by_dev = defaultdict(list)
        for p in ok:
            for d in p:
                by_dev[d].append(p)
        for ps in by_dev.values():
            for a, b in zip(ps, ps[1:]):
                parent[find(a)] = find(b)
        bad_roots = {find(p) for p in ok if set(p) & multi}
        for p in ok:
            if find(p) in bad_roots:
                devs = sorted({d for q in ok if find(q) == find(p) for d in q} & multi, key=lambda d: (rank.get(d, big), d))
                dropped[p] = (f"conflict: {', '.join(f'{d} has {use[d]} recognised partners' for d in devs)}; "
                              f"no consistent subset is chosen arbitrarily")
        ok = [p for p in ok if p not in dropped]
    banks = {}
    for k in getattr(st, "candidates", None) or []:
        if getattr(k, "status", None) == "bank":
            banks[canon(k.devices)] = f"bank:{k.node} (ambiguous: no unique pairing)"
    sym_mode = cfg.symmetry if cfg is not None else "hard"
    if not use_symmetry or sym_mode == "off":
        for p in ok:
            dropped[p] = "ablation: symmetry off"
        enforced, softened = [], []
    elif sym_mode == "soft":
        enforced, softened = [], list(ok)
    elif policy == "hard_soft":
        hard_keys = {frozenset(k.devices) for k in getattr(st, "candidates", None) or []
                     if getattr(k, "status", None) == "accepted" and k.kind in ("diff", "cc") and k.margin >= 0.5}
        enforced = [p for p in ok if frozenset(p) in hard_keys]
        softened = [p for p in ok if frozenset(p) not in hard_keys]
    else:
        enforced, softened = list(ok), []

    def group(active):
        act = {frozenset(p): p for p in active}
        groups, covered = [], set()
        for g in getattr(st, "axis_groups", None) or []:
            gg = [act[frozenset(p)] for p in g if frozenset(p) in act and frozenset(p) not in covered]
            if gg:
                groups.append(gg)
                covered |= {frozenset(p) for p in gg}
        rest = [p for p in active if frozenset(p) not in covered]
        if rest:
            par = list(range(len(rest)))

            def f(i):
                while par[i] != i:
                    par[i] = par[par[i]]
                    i = par[i]
                return i
            nets = [{n for d in p for n in by[d].pins.values() if not (rm is not None and (rm.is_rail(n) or rm.is_body(n)))
                     and not (rm is None and (is_ground(n) or is_supply(n)))} for p in rest]
            for i, j in itertools.combinations(range(len(rest)), 2):
                if nets[i] & nets[j]:
                    par[f(i)] = f(j)
            comp = defaultdict(list)
            for i, p in enumerate(rest):
                comp[f(i)].append(p)
            groups += list(comp.values())
        groups = [sorted(g, key=lambda p: (rank.get(p[0], big), p)) for g in groups]
        groups.sort(key=lambda g: min(rank.get(d, big) for p in g for d in p))
        return groups
    groups = group(enforced)
    soft_groups = group(softened)
    paired = {d for p in enforced + softened for d in p}
    selfs = defaultdict(list)
    gi_of = {frozenset(p): gi for gi, g in enumerate(groups) for p in g}
    if getattr(st, "version", "r2") == "r3":
        for comp in getattr(st, "composites", None) or []:
            gis = sorted({gi_of[frozenset(p)] for p in comp["pairs"] if frozenset(p) in gi_of})
            if not gis:
                continue
            for d in list(comp["tail"]) + list(comp["extras"]):
                if d in by and d not in paired and d not in selfs[gis[0]]:
                    selfs[gis[0]].append(d)
    else:
        for d in st.self_sym:
            if d not in by or d in paired:
                continue
            nets_d = {n for n in by[d].pins.values() if not _israil(n, rm)}
            for gi, grp in enumerate(groups):
                nets_g = {n for p in grp for x in p for n in by[x].pins.values()}
                if nets_d & nets_g:
                    selfs[gi].append(d)
                    break
    return {"enforced": enforced, "softened": softened, "dropped": dropped, "banks": banks, "groups": groups,
            "soft_groups": soft_groups, "selfs": {k: sorted(v, key=lambda d: (rank.get(d, big), d))
                                                  for k, v in selfs.items()}}


# ----------------------------------------------------------------------------- round-3 model
def _witness(names, pairs, blocks=None, gap=0):
    """Feasibility-lemma placement W: one row; inside each block the j-th pair at columns (s+j, s+n_b-1-j), unpaired
    devices in the middle; blocks consecutive, `gap` empty columns between blocks. Returns (row, col, axis per block
    index)."""
    order = blocks if blocks else [list(names)]
    col, axes, s = {}, {}, 0
    for bi, b in enumerate(order):
        bs = set(b)
        pin = [p for p in pairs if p[0] in bs and p[1] in bs]
        nb = len(b)
        used = set()
        for j, (a, bb) in enumerate(pin):
            col[a], col[bb] = s + j, s + nb - 1 - j
            used |= {a, bb}
        rest = [d for d in b if d not in used]
        for k, d in enumerate(rest):
            col[d] = s + len(pin) + k
        axes[bi] = 2 * s + nb - 1
        s += nb + gap
    return {d: 0 for d in col}, col, axes


def _build_model(c, names, st, sym, plan, cfg, rm, use_rows=True, blocks=None, col_levels=None, side_pref=None):
    """CP-SAT model of profile 'r3' over the devices `names` of `c` (canonical order). blocks: FC contiguity (device
    lists); col_levels: {device: level} soft column precedence (col_mode 'level'); side_pref: {device: ('L'|'R',
    host devices)} satellite precedence. Returns a dict with the model, variables and the witness."""
    sub = Circuit(name=c.name, devices=[d for d in sorted(c.devices, key=_order_key(names)) if d.name in set(names)])
    infos, lvl = analyze_devices(sub, roles=rm, order=names)
    n = len(names)
    by = {d.name: d for d in sub.devices}
    cw = cfg.conv
    W_ORDER, W_RAIL, W_STACK, W_SYM, W_HPWL, W_VSPAN, W_PORT, W_PLAN, W_WIDTH = (
        cw.order, cw.rail, cw.stack, cw.sym, cw.hpwl, cw.vspan, cw.port, cw.plan, cw.width)
    W_GND, W_BLOCK, W_BORDER = cw.gnd, cw.block, cw.border
    above, below = {}, {}
    for nm in names:
        inf = infos[nm]
        if inf.upper is not None and inf.vertical:
            below.setdefault(inf.upper, []).append(nm)
            above.setdefault(inf.lower, []).append(nm)
    chain = 1
    if oriented_levels := [v for k, v in lvl.items() if not rm.is_ground(k)]:
        chain = max(oriented_levels) + 1
    R = max(1, min(chain, n)) + (1 if any(not infos[d].vertical for d in names) else 0)
    prow = {d: int(v) for d, v in ((plan or {}).get("rows") or {}).items() if d in by}
    pcol = {d: int(v) for d, v in ((plan or {}).get("cols") or {}).items() if d in by}
    if prow:
        R = max(R, max(max(prow.values()) + 1, 1))
    nblk = len(blocks) if blocks else 0
    C = max(2, n) + nblk + (1 if nblk else 0)
    m = cp_model.CpModel()
    r = {d: m.NewIntVar(0, R - 1, f"r{i}") for i, d in enumerate(names)}
    x = {d: m.NewIntVar(0, C - 1, f"x{i}") for i, d in enumerate(names)}
    m.AddAllDifferent([r[d] * C + x[d] for d in names])
    cost = []
    idx = {d: i for i, d in enumerate(names)}
    if use_rows:
        for net, tops in above.items():
            if rm.is_rail(net):
                continue
            for t in tops:
                for b in below.get(net, []):
                    if t == b:
                        continue
                    s = m.NewIntVar(0, R, f"so{idx[t]}_{idx[b]}")
                    m.Add(r[t] + 1 <= r[b] + s)
                    cost.append(W_ORDER * s)
        for nm in names:
            inf = infos[nm]
            if inf.upper is not None and inf.vertical:
                if rm.is_supply(inf.upper):
                    cost.append(W_RAIL * r[nm])
                if rm.is_ground(inf.lower) and not rm.is_supply(inf.upper):
                    dv = m.NewIntVar(0, R, f"gb{idx[nm]}")
                    m.Add(dv == (R - 1) - r[nm])
                    cost.append(W_GND * dv)
    for net, tops in above.items():
        bots = below.get(net, [])
        if len(tops) == 1 and len(bots) == 1 and not rm.is_rail(net):
            t, b = tops[0], bots[0]
            dx = m.NewIntVar(0, C, f"st{idx[t]}_{idx[b]}")
            m.AddAbsEquality(dx, x[t] - x[b])
            cost.append(W_STACK * dx)
    # symmetry: hard groups (one axis per group, split per block in FC), soft groups, self-symmetric devices
    blk_of = {d: bi for bi, b in enumerate(blocks) for d in b} if blocks else {}
    hard_groups, axes = [], {}
    for gi, grp in enumerate(sym["groups"]):
        parts = defaultdict(list)
        for p in grp:
            if p[0] in by and p[1] in by:
                parts[blk_of.get(p[0], -1)].append(p)
        for bk in sorted(parts):
            hard_groups.append((gi, bk, parts[bk]))
    for k, (gi, bk, grp) in enumerate(hard_groups):
        A2 = m.NewIntVar(0, 2 * (C - 1), f"axis{k}")
        axes[k] = A2
        for a, b in grp:
            m.Add(r[a] == r[b])
            m.Add(x[a] + x[b] == A2)
            m.Add(x[a] != x[b])
        for d in sym["selfs"].get(gi, []):
            if d in by and blk_of.get(d, -1) == bk:
                dv = m.NewIntVar(0, 2 * C, f"sa{idx[d]}")
                m.AddAbsEquality(dv, 2 * x[d] - A2)
                cost.append(W_SYM * dv)
    by_g = defaultdict(list)
    for k, (gi, bk, grp) in enumerate(hard_groups):
        by_g[gi].append(k)
    for gi, ks in sorted(by_g.items()):            # FC: cross-block coaxiality is soft
        for i, j in zip(ks, ks[1:]):
            dv = m.NewIntVar(0, 4 * C, f"ca{i}_{j}")
            m.AddAbsEquality(dv, axes[i] - axes[j])
            cost.append(W_SYM * dv)
    for k, grp in enumerate(sym.get("soft_groups") or []):
        grp = [p for p in grp if p[0] in by and p[1] in by]
        if not grp:
            continue
        A2 = m.NewIntVar(0, 2 * (C - 1), f"saxis{k}")
        for a, b in grp:
            dr = m.NewIntVar(0, R, f"sr{idx[a]}_{idx[b]}")
            m.AddAbsEquality(dr, r[a] - r[b])
            dv = m.NewIntVar(0, 4 * C, f"sx{idx[a]}_{idx[b]}")
            m.AddAbsEquality(dv, x[a] + x[b] - A2)
            cost.append(W_SYM * dr)
            cost.append(W_SYM * dv)
    nets = {}
    for d in names:
        for role, net in by[d].pins.items():
            if rm.is_rail(net):
                continue
            nets.setdefault(net, []).append(d)
    for k, (net, ds) in enumerate(nets.items()):
        ds = sorted(set(ds), key=idx.get)
        if len(ds) < 2:
            continue
        lo = m.NewIntVar(0, C - 1, f"xl{k}")
        hi = m.NewIntVar(0, C - 1, f"xh{k}")
        rlo = m.NewIntVar(0, R - 1, f"rl{k}")
        rhi = m.NewIntVar(0, R - 1, f"rh{k}")
        for d in ds:
            m.Add(lo <= x[d])
            m.Add(hi >= x[d])
            m.Add(rlo <= r[d])
            m.Add(rhi >= r[d])
        w = 1 if len(ds) <= 4 else 0.5
        cost.append(int(W_HPWL * 2 * w) * (hi - lo))
        cost.append(W_VSPAN * (rhi - rlo))
    width = m.NewIntVar(0, C - 1, "width")
    for d in names:
        m.Add(width >= x[d])
    cost.append(W_WIDTH * 3 * width)
    paired = {d for _, _, grp in hard_groups for p in grp for d in p}
    pin_, pout = set(st.ports_in), set(st.ports_out)
    for d in names:
        nets_d = set(by[d].pins.values())
        if nets_d & pin_ and d not in paired:
            cost.append(W_PORT * x[d])
        if nets_d & pout:
            dvx = m.NewIntVar(0, C, f"po{idx[d]}")
            m.Add(dvx == width - x[d])
            cost.append(W_PORT * dvx)
    # plan: soft targets with lemma-safe slack domains (I6 §4.10.1)
    for d in sorted(prow, key=idx.get):
        t = prow[d]
        dv = m.NewIntVar(0, max(R, abs(t)) + R, f"pr{idx[d]}")
        m.AddAbsEquality(dv, r[d] - t)
        cost.append(W_PLAN * dv)
    for d in sorted(pcol, key=idx.get):
        t = pcol[d]
        dv = m.NewIntVar(0, max(C, abs(t)) + C, f"pc{idx[d]}")
        m.AddAbsEquality(dv, x[d] - t)
        cost.append(W_PLAN * dv)
    for k, rel in enumerate((plan or {}).get("relations") or []):
        try:
            a, op, b = rel
        except (TypeError, ValueError):
            continue
        if a not in x or b not in x:
            continue
        s = m.NewIntVar(0, max(C, R), f"rel{k}")
        if op == "left_of":
            m.Add(x[a] + 1 <= x[b] + s)
        elif op == "right_of":
            m.Add(x[b] + 1 <= x[a] + s)
        elif op == "above":
            m.Add(r[a] + 1 <= r[b] + s)
        elif op == "below":
            m.Add(r[b] + 1 <= r[a] + s)
        elif op == "same_row":
            m.AddAbsEquality(s, r[a] - r[b])
        elif op == "same_col":
            m.AddAbsEquality(s, x[a] - x[b])
        else:
            continue
        cost.append(W_PLAN * 2 * s)
    if plan and plan.get("blocks") and cfg.blocks:
        bdev = {}
        for k, b in enumerate(plan["blocks"]):
            ds = [d for d in b.get("devices", []) if d in x]
            if len(ds) >= 2:
                lo = m.NewIntVar(0, C - 1, f"bl{k}")
                hi = m.NewIntVar(0, C - 1, f"bh{k}")
                for d in ds:
                    m.Add(lo <= x[d])
                    m.Add(hi >= x[d])
                cost.append(W_BLOCK * (hi - lo))
            if ds:
                bdev[b["name"]] = ds
        order = [b for b in (plan.get("block_order") or []) if b in bdev]
        for k, (a, b) in enumerate(zip(order, order[1:])):
            da, db = bdev[a], bdev[b]
            s_ = m.NewIntVar(0, C * len(da) * len(db) + 1, f"bo{k}")
            m.Add(len(db) * sum(x[d] for d in da) + len(da) * len(db) <= len(da) * sum(x[d] for d in db) + s_)
            cost.append(W_BORDER * s_)
    if col_levels:                                 # METHOD_V3 col_mode 'level': lower level left of higher level
        W_LVL = int(W_HPWL * 2)
        lv = sorted((d for d in names if d in col_levels), key=idx.get)
        for a, b in itertools.permutations(lv, 2):
            if col_levels[a] < col_levels[b]:
                s = m.NewIntVar(0, C, f"cl{idx[a]}_{idx[b]}")
                m.Add(x[a] + 1 <= x[b] + s)
                cost.append(W_LVL * s)
    if side_pref:                                  # satellites: heavy soft precedence to the declared side
        for d in sorted(side_pref, key=idx.get):
            side, hosts = side_pref[d]
            hs = [h for h in hosts if h in x]
            if d not in x or not hs:
                continue
            lo = m.NewIntVar(0, C - 1, f"hl{idx[d]}")
            hi = m.NewIntVar(0, C - 1, f"hh{idx[d]}")
            for h in hs:
                m.Add(lo <= x[h])
                m.Add(hi >= x[h])
            s = m.NewIntVar(0, C, f"sp{idx[d]}")
            if side == "L":
                m.Add(x[d] + 1 <= lo + s)
            else:
                m.Add(hi + 1 <= x[d] + s)
            cost.append(W_ORDER * s)
    if blocks:                                     # FC: block boxes one slot wider than their members, disjoint
        ivx, ivy = [], []
        for bi, b in enumerate(blocks):
            bd = [d for d in b if d in x]
            if not bd:
                continue
            xl, xh = m.NewIntVar(0, C - 1, f"bxl{bi}"), m.NewIntVar(0, C - 1, f"bxh{bi}")
            yl, yh = m.NewIntVar(0, R - 1, f"byl{bi}"), m.NewIntVar(0, R - 1, f"byh{bi}")
            for d in bd:
                m.Add(xl <= x[d])
                m.Add(xh >= x[d])
                m.Add(yl <= r[d])
                m.Add(yh >= r[d])
            sx, ex = m.NewIntVar(1, C + 1, f"bsx{bi}"), m.NewIntVar(1, C + 1, f"bex{bi}")
            m.Add(sx == xh - xl + 2)
            m.Add(ex == xh + 2)
            sy, ey = m.NewIntVar(1, R, f"bsy{bi}"), m.NewIntVar(1, R, f"bey{bi}")
            m.Add(sy == yh - yl + 1)
            m.Add(ey == yh + 1)
            ivx.append(m.NewIntervalVar(xl, sx, ex, f"ix{bi}"))
            ivy.append(m.NewIntervalVar(yl, sy, ey, f"iy{bi}"))
        m.AddNoOverlap2D(ivx, ivy)
    m.Minimize(sum(cost))
    # witness W as the solution hint (blocks consecutive with one empty column between them)
    hard_pairs = [p for _, _, grp in hard_groups for p in grp]
    wb = [[d for d in b if d in by] for b in blocks] if blocks else None
    wrow, wcol, waxes = _witness(names, hard_pairs, wb, gap=1 if blocks else 0)
    for d in names:
        m.AddHint(r[d], wrow[d])
        m.AddHint(x[d], wcol[d])
    for k, (gi, bk, grp) in enumerate(hard_groups):
        m.AddHint(axes[k], waxes[bk if bk >= 0 else 0])
    return {"model": m, "r": r, "x": x, "R": R, "C": C, "infos": infos, "witness": (wrow, wcol),
            "hard_groups": [grp for _, _, grp in hard_groups], "sub": sub}


def _workers(cfg):
    w = os.environ.get("N2S_CPSAT_WORKERS")
    return int(w) if w else int(cfg.workers)


def _solve_protocol(mod, budget, seed, cfg, label=""):
    """I6 §4.10.2: T, then 4T with the hint on UNKNOWN, then the constructive witness. Returns (row, col, status,
    events, n_solves, det_time, wall, objective, capped)."""
    m = mod["model"]
    events, n_solves, det, wall, capped = [], 0, 0.0, 0.0, False
    for k, T in enumerate((budget, 4 * budget)):
        solver = cp_model.CpSolver()
        solver.parameters.num_search_workers = _workers(cfg)
        solver.parameters.random_seed = seed
        if cfg.deterministic:
            solver.parameters.max_deterministic_time = T
            solver.parameters.interleave_search = True
            if cfg.wall_cap_factor is not None:
                solver.parameters.max_time_in_seconds = cfg.wall_cap_factor * T
        else:
            solver.parameters.max_time_in_seconds = T
        status = solver.Solve(m)
        n_solves += 1
        try:
            det += float(solver.ResponseProto().deterministic_time)
        except Exception:  # noqa: BLE001 -- a test double may not carry a response
            pass
        try:
            wt = float(solver.WallTime() or 0.0)
        except Exception:  # noqa: BLE001 -- a test double may return a status without solving
            wt = 0.0
        wall += wt
        cap_s = (cfg.wall_cap_factor * T) if (cfg.deterministic and cfg.wall_cap_factor is not None) else \
            (T if not cfg.deterministic else None)
        if cap_s is not None and status != cp_model.OPTIMAL and wt >= 0.98 * cap_s:
            capped = True
        if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            row = {d: solver.Value(v) for d, v in mod["r"].items()}
            col = {d: solver.Value(v) for d, v in mod["x"].items()}
            return row, col, solver.StatusName(status), events, n_solves, det, wall, solver.ObjectiveValue(), capped
        if status == cp_model.UNKNOWN:
            events.append(f"unknown{label}: no solution within {T:g} det-s (budget exhausted, not a symmetry failure); "
                          + ("re-solved at 4T with the lemma hint W" if k == 0 else "returned the constructive witness W"))
            continue
        raise PlacementBug(f"placement model status {status} (INFEASIBLE or invalid) under the feasibility "
                           f"lemma{label}: {len(mod['r'])} devices, R={mod['R']}, C={mod['C']}")
    wrow, wcol = mod["witness"]
    return dict(wrow), dict(wcol), "CONSTRUCTIVE", events, n_solves, det, wall, 0.0, capped


def _compact(row, col, groups):
    """Symmetry-preserving compaction (I6 §4.10.4): an empty column inside the span of a hard axis group is removed
    only if its mirror column (for every group whose span contains it) is empty too; empty rows are removed."""
    used = set(col.values())
    spans = []
    for grp in groups:
        cols = [col[d] for p in grp for d in p if d in col]
        if not cols:
            continue
        a, b = grp[0]
        spans.append((min(cols), max(cols), col[a] + col[b]))
    hi = max(used, default=-1)
    keep = set(used)
    for k in range(hi + 1):
        if k in used:
            continue
        for lo_, hi_, A in spans:
            if lo_ <= k <= hi_ and (A - k) in used:
                keep.add(k)
                break
    cmap = {v: i for i, v in enumerate(sorted(keep))}
    rmap = {v: i for i, v in enumerate(sorted(set(row.values())))}
    return {d: rmap[v] for d, v in row.items()}, {d: cmap[v] for d, v in col.items()}, len(rmap), len(cmap)


# ----------------------------------------------------------------------------- placement cache (rule L1)
class PlacementCache:
    """One placement per (structures, roles, plan without label_nets, partition, seed, budget, configuration)
    (I6 §4.10.7). `n_solves` counts placements computed (cache misses); hits return a deep copy."""

    def __init__(self):
        self._store = {}
        self.n_solves = 0
        self.hits = 0

    def get(self, key):
        pl = self._store.get(key)
        if pl is None:
            return None
        self.hits += 1
        out = copy.deepcopy(pl)
        out.cache_hit = True
        return out

    def put(self, key, pl):
        self.n_solves += 1
        self._store[key] = copy.deepcopy(pl)


class LeafCache(PlacementCache):
    """Leaf placements of block-wise placement keyed (circuit hash, block members, pair subset hash, seed, rows mode,
    col mode, satellites) (METHOD_V3 §2.3): an order / band / mirror change re-uses every leaf."""


def _h(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _structures_key(st):
    return _h({"v": getattr(st, "version", "r2"), "sym": sorted(map(sorted, st.sym_pairs)),
               "self": sorted(st.self_sym), "ax": [sorted(map(sorted, g)) for g in getattr(st, "axis_groups", [])],
               "in": sorted(st.ports_in), "out": sorted(st.ports_out),
               "banks": sorted(sorted(b["devices"]) for b in getattr(st, "banks", []) or []),
               "comp": sorted((x["node"], sorted(x["tail"]), sorted(x["extras"])) for x in getattr(st, "composites", []) or [])})


def _cfg_key(cfg):
    keep = ("conv", "symmetry", "gate_side", "deterministic", "wall_cap_factor", "canonical_order", "containers",
            "roles", "blocks")
    d = cfg.to_dict()
    return _h({k: d[k] for k in keep})


def circuit_key(c) -> str:
    """Exact content hash of a circuit (device names, kinds, pins in role order)."""
    return _h([(d.name, d.kind, sorted(d.pins.items())) for d in sorted(c.devices, key=lambda d: d.name)])


# ----------------------------------------------------------------------------- entry point
def place(c: Circuit, st: Structures | None = None, plan: dict | None = None, time_limit: float = 10.0,
          seed: int = 0, use_symmetry: bool = True, use_rows: bool = True, workers: int = 4,
          islands: bool = True, *, cfg=None, roles=None, blocks=None, hierarchy=None, mode: str | None = None,
          cache: PlacementCache | None = None) -> Placement:
    """Place `c`. Profile 'r2' (cfg.symmetry_protocol == 'r2_retry'): the round-2 path. Profile 'r3': see the module
    docstring. blocks / hierarchy select block-wise (mode 'H') or flat + contiguity (mode 'FC') placement; without
    them the r3 placer is flat (one axis per recognised axis group)."""
    cfg = _cfg(cfg)
    if cfg.symmetry_protocol != "i6":
        return _place_r2(c, st, plan, time_limit, seed, use_symmetry, use_rows, workers, islands, cfg)
    st = st or recognize(c, cfg=cfg)
    from .canon import canonical_order
    from .roles import infer_roles
    rm = roles if roles is not None else (getattr(st, "roles", None) or
                                          infer_roles(c, mode=cfg.roles if cfg.roles in ("declared", "name_free", "gold")
                                                      else "declared"))
    order = canonical_order(c, rm) if cfg.canonical_order else [d.name for d in c.devices]
    plan = {k: v for k, v in (plan or {}).items() if k != "label_nets"}           # rule L1
    if not cfg.blocks:
        plan.pop("blocks", None)
        plan.pop("block_order", None)
    if hierarchy is not None and blocks is None and cfg.containers != "off":
        mode = mode or ("FC" if cfg.containers == "flat_contiguity" else "H")
        blocks = hierarchy if mode == "H" else hierarchy.partition()
    if blocks is not None:
        mode = mode or "H"
    key = None
    if cache is not None:
        key = ("place", circuit_key(c), _structures_key(st), rm.key(), _h(plan),
               _h(blocks.partition() if hasattr(blocks, "partition") else [sorted(b) for b in blocks])
               if blocks is not None else None, seed, time_limit, _cfg_key(cfg),
               use_symmetry, use_rows, mode)
        hit = cache.get(key)
        if hit is not None:
            return hit
    if mode == "H":
        pl = place_blockwise(c, st, blocks, seed=seed, cfg=cfg, roles=rm, use_symmetry=use_symmetry, order=order)
    else:
        pl = _place_flat(c, st, plan, time_limit, seed, use_symmetry, use_rows, cfg, rm, order,
                         blocks=blocks if mode == "FC" else None)
    pl.auto_labels = set()
    if cache is not None:
        cache.put(key, pl)
    return pl


def _place_r2(c, st, plan, time_limit, seed, use_symmetry, use_rows, workers, islands, cfg):
    """The round-2 entry point (profile 'r2'), unchanged except that non-default cfg fields reach _place_single."""
    st = st or recognize(c, cfg=cfg)
    if abl("nosym"):
        use_symmetry = False
    if abl("noislands"):
        islands = False
    if abl("noblocks") and plan:
        plan = dict(plan, blocks=[], block_order=[])
    from .config import R2
    extra = {}
    if (cfg.conv, cfg.gate_side, cfg.wall_cap_factor) != (R2.conv, R2.gate_side, R2.wall_cap_factor):
        extra = {"cfg": cfg}
    if not cfg.islands:
        islands = False
    label_nets = set((plan or {}).get("label_nets") or [])
    parts, auto = island_split(c, label_nets, cfg=cfg) if islands else ([[d.name for d in c.devices]], set())
    if len(parts) <= 1:
        pl = _place_single(c, st, plan, time_limit, seed, use_symmetry, use_rows, workers, **extra)
        pl.auto_labels = set()
        return pl
    from .netlist import Circuit as _C
    from .recognize import classify_port
    by = {d.name: d for d in c.devices}

    def order_key(p_):
        nets = {n for d in p_ for n in by[d].pins.values()}
        has_in = any(classify_port(n) == "in" for n in nets)
        has_out = any(classify_port(n) == "out" for n in nets)
        return (0 if has_in and not has_out else 2 if has_out and not has_in else 1, -len(p_))

    parts.sort(key=order_key)
    merged = Placement(row={}, col={}, info={}, n_rows=0, n_cols=0, status="ISLANDS", objective=0.0, solve_time=0.0)
    off = 0
    for p_ in parts:
        sub = _C(name=f"{c.name}_isl", devices=[by[d] for d in p_])
        keep = set(p_)
        st_k = Structures(
            diff_pairs=[t for t in st.diff_pairs if t[0] in keep and t[1] in keep],
            mirrors=[m_ for m_ in st.mirrors if set(m_[0]) <= keep], cascodes=[t for t in st.cascodes if set(t) <= keep],
            cross_coupled=[t for t in st.cross_coupled if set(t) <= keep], inverters=[t for t in st.inverters if set(t) <= keep],
            tails=[t for t in st.tails if t in keep], sym_pairs=[t for t in st.sym_pairs if set(t) <= keep],
            self_sym=[t for t in st.self_sym if t in keep], ports_in=st.ports_in, ports_out=st.ports_out,
            ports_bias=st.ports_bias, ports_clk=st.ports_clk)
        plan_k = None
        if plan:
            plan_k = dict(plan)
            plan_k["rows"] = {d: v for d, v in (plan.get("rows") or {}).items() if d in keep}
            plan_k["cols"] = {d: v for d, v in (plan.get("cols") or {}).items() if d in keep}
            plan_k["relations"] = [r_ for r_ in (plan.get("relations") or []) if r_[0] in keep and r_[2] in keep]
            plan_k["blocks"] = [dict(b, devices=[d for d in b.get("devices", []) if d in keep]) for b in plan.get("blocks") or []]
        tl = max(2.0, time_limit * len(p_) / max(1, len(c.devices)))
        pk = _place_single(sub, st_k, plan_k, tl, seed, use_symmetry, use_rows, workers, **extra)
        for d in p_:
            merged.row[d] = pk.row[d]
            merged.col[d] = pk.col[d] + off
            merged.flipH[d] = pk.flipH.get(d, False)
            merged.flipV[d] = pk.flipV.get(d, False)
            merged.info[d] = pk.info[d]
        off += pk.n_cols
        merged.n_rows = max(merged.n_rows, pk.n_rows)
        merged.solve_time += pk.solve_time
        merged.objective += pk.objective
    merged.n_cols = off
    merged.auto_labels = auto
    merged.n_islands = len(parts)
    return merged


def _restrict(st, keep):
    """Structures restricted to the devices in `keep` (pairs, composites, axis groups)."""
    st2 = copy.copy(st)
    st2.sym_pairs = [p for p in st.sym_pairs if set(p) <= keep]
    st2.self_sym = [d for d in st.self_sym if d in keep]
    st2.axis_groups = [[p for p in g if set(p) <= keep] for g in getattr(st, "axis_groups", []) or []]
    st2.axis_groups = [g for g in st2.axis_groups if g]
    st2.composites = [x for x in getattr(st, "composites", []) or [] if {d for p in x["pairs"] for d in p} <= keep]
    st2.candidates = [k for k in getattr(st, "candidates", []) or [] if set(k.devices) <= keep]
    return st2


def _place_flat(c, st, plan, time_limit, seed, use_symmetry, use_rows, cfg, rm, order, blocks=None):
    """Profile-'r3' flat placement (FC when `blocks` is given): components after rails placed side by side."""
    rank = {n: i for i, n in enumerate(order)}
    sym = _symmetry_plan(c, st, cfg, use_symmetry, rank, rm)
    parts = [list(order)] if blocks is not None else _components_r3(c, rm, order)
    out = Placement(row={}, col={}, info={}, status="", relaxed=[], budget_exhausted=False, fallbacks=[],
                    symmetry_enforced=list(sym["enforced"]), symmetry_softened=list(sym["softened"]),
                    symmetry_dropped=dict(sym["dropped"]), symmetry_banks=dict(sym["banks"]), time_capped=False,
                    mode="FC" if blocks is not None else "flat")
    off, statuses, used_groups = 0, [], []
    n_all = max(1, len(c.devices))
    for k, part in enumerate(parts):
        keep = set(part)
        blk = [[d for d in b if d in keep] for b in blocks] if blocks is not None else None
        blk = [b for b in blk if b] if blk is not None else None
        plan_k = _restrict_plan(plan, keep)
        tl = time_limit if len(parts) == 1 else max(1.0, time_limit * len(part) / n_all)
        sym_k = {**sym, "groups": [[p for p in g if set(p) <= keep] for g in sym["groups"]],
                 "soft_groups": [[p for p in g if set(p) <= keep] for g in sym["soft_groups"]]}
        sym_k["groups"] = [g for g in sym_k["groups"] if g]
        mod = _build_model(c, part, st, sym_k, plan_k, cfg, rm, use_rows=use_rows, blocks=blk)
        row, col, status, ev, ns, det, wall, obj, capped = _solve_protocol(mod, tl, seed, cfg,
                                                                            label=f" (component {k})" if len(parts) > 1 else "")
        groups_used = mod["hard_groups"]
        row, col, nr, nc = _compact(row, col, groups_used)
        for d in part:
            out.row[d] = row[d]
            out.col[d] = col[d] + off
            out.info[d] = mod["infos"][d]
        if blocks is not None:
            for bi, b in enumerate(blk):
                cs = [col[d] for d in b]
                rs = [row[d] for d in b]
                bid = f"b{bi}"
                out.blocks.append((bid, list(b)))
                out.block_boxes[bid] = (min(cs) + off, max(cs) + off, min(rs), max(rs))
        off += nc
        out.n_rows = max(out.n_rows, nr)
        out.fallbacks += ev
        out.n_solves += ns
        out.det_time += det
        out.solve_time += wall
        out.objective += obj
        out.time_capped = out.time_capped or capped
        statuses.append(status)
        used_groups += groups_used
    out.n_cols = off
    out.status = "CONSTRUCTIVE" if "CONSTRUCTIVE" in statuses else ("OPTIMAL" if all(s == "OPTIMAL" for s in statuses)
                                                                    else "FEASIBLE")
    out.budget_exhausted = "CONSTRUCTIVE" in statuses
    out.axis_groups = used_groups
    out.n_islands = len(parts)
    _choose_orientations(c, out, st, used_groups, gate_side=cfg.gate_side, roles=rm)
    return out


def _restrict_plan(plan, keep):
    if not plan:
        return {}
    p = dict(plan)
    p["rows"] = {d: v for d, v in (plan.get("rows") or {}).items() if d in keep}
    p["cols"] = {d: v for d, v in (plan.get("cols") or {}).items() if d in keep}
    p["relations"] = [r_ for r_ in (plan.get("relations") or [])
                      if isinstance(r_, (list, tuple)) and len(r_) == 3 and r_[0] in keep and r_[2] in keep]
    if plan.get("blocks"):
        p["blocks"] = [dict(b, devices=[d for d in b.get("devices", []) if d in keep]) for b in plan.get("blocks") or []]
    return p


# ----------------------------------------------------------------------------- block-wise placement (H)
def leaf_budget(n_b: int) -> float:
    """Leaf det-s budget max(0.3, 0.05 n_b) (I6 §4.10.5, METHOD_V3 §2.3)."""
    return max(0.3, 0.05 * n_b)


def solve_leaf(c, st, devices, *, seed=0, cfg=None, roles=None, rank=None, use_symmetry=True, sym_policy="hard",
               col_levels=None, side_pref=None, cache: LeafCache | None = None, rows_mode="flow_level",
               col_mode="free"):
    """One leaf of block-wise placement: CP-SAT over `devices` alone (C = n_b), budget leaf_budget(n_b), hint W_b,
    UNKNOWN -> 4T -> CONSTRUCTIVE. Returns a Placement in local slots (cached in `cache`)."""
    cfg = _cfg(cfg)
    rm = roles if roles is not None else st.roles
    devices = list(devices)
    rank = rank or {n: i for i, n in enumerate(devices)}
    names = sorted(devices, key=lambda d: (rank.get(d, 1 << 30), d))
    keep = set(names)
    st_b = _restrict(st, keep)
    sym = _symmetry_plan(Circuit(c.name, [d for d in c.devices if d.name in keep]), st_b, cfg, use_symmetry, rank, rm,
                         policy=sym_policy)
    key = None
    if cache is not None:
        key = ("leaf", circuit_key(c), tuple(names), _h([sym["enforced"], sym["softened"]]), seed, rows_mode, col_mode,
               _h(col_levels or {}), _h(side_pref or {}), _cfg_key(cfg), rm.key())
        hit = cache.get(key)
        if hit is not None:
            return hit
    mod = _build_model(c, names, st_b, sym, {}, cfg, rm, col_levels=col_levels, side_pref=side_pref)
    row, col, status, ev, ns, det, wall, obj, capped = _solve_protocol(mod, leaf_budget(len(names)), seed, cfg,
                                                                        label=" (leaf)")
    row, col, nr, nc = _compact(row, col, mod["hard_groups"])
    pl = Placement(row=row, col=col, info=mod["infos"], n_rows=nr, n_cols=nc, status=status, objective=obj,
                   solve_time=wall, relaxed=[], budget_exhausted=status == "CONSTRUCTIVE", det_time=det, n_solves=ns,
                   fallbacks=ev, symmetry_enforced=list(sym["enforced"]), symmetry_softened=list(sym["softened"]),
                   symmetry_dropped=dict(sym["dropped"]), symmetry_banks=dict(sym["banks"]), time_capped=capped,
                   axis_groups=mod["hard_groups"], mode="leaf")
    if cache is not None:
        cache.put(key, pl)
    return pl


def flow_levels(c, roles, order=None):
    """Global current-flow level per device (supply-connected 0; ground-connected at the bottom), from the net levels
    of the whole circuit (METHOD_V3 §2.8 align_rows='flow_level')."""
    infos, lvl = analyze_devices(c, roles=roles, order=order)
    mx = max([v for k, v in lvl.items() if not roles.is_ground(k)] + [0])
    out = {}
    for d in c.devices:
        inf = infos[d.name]
        if inf.upper is not None:
            if roles.is_supply(inf.upper):
                out[d.name] = 0
            elif roles.is_ground(inf.lower) and not roles.is_supply(inf.upper):
                out[d.name] = mx + 1
            else:
                out[d.name] = lvl.get(inf.upper, mx)
        else:
            ls = [lvl[n] for n in d.pins.values() if n in lvl and not roles.is_rail(n)]
            out[d.name] = min(ls) if ls else mx
    return out


def compose(c, leaves, order, *, roles, align_rows="flow_level", gap=1, mirror=(), top=(), bottom=(),
            relation_devices=(), flow=None):
    """Compose leaf placements (METHOD_V3 §2.8). leaves: {block id: Placement in local slots}; order: main-band block
    ids left to right; top / bottom: band block ids; mirror: block ids mirrored horizontally; relation_devices:
    design-level devices inserted between the blocks they join. Returns (row, col, boxes)."""
    by = {d.name: d for d in c.devices}
    rm = roles
    flow = flow if flow is not None else flow_levels(c, rm)

    def local_cols(bid):
        pl = leaves[bid]
        w = max(pl.col.values()) + 1 if pl.col else 1
        if bid in set(mirror):
            return {d: w - 1 - v for d, v in pl.col.items()}, w
        return dict(pl.col), w

    def map_rows(bid):
        pl = leaves[bid]
        if align_rows == "local":
            return dict(pl.row), False
        rows = sorted(set(pl.row.values()))
        g, prev, out, bottom_flag = {}, -1, {}, False
        for k in rows:
            ds = [d for d, v in pl.row.items() if v == k]
            lv = sorted(flow.get(d, 0) for d in ds)
            t = lv[len(lv) // 2]
            g[k] = max(t, prev + 1)
            prev = g[k]
        last = rows[-1] if rows else 0
        for d, v in pl.row.items():
            inf = pl.info.get(d)
            if v == last and inf is not None and inf.upper is not None and rm.is_ground(inf.lower) \
                    and not rm.is_supply(inf.upper):
                bottom_flag = True
        for d, v in pl.row.items():
            out[d] = g[v]
        return out, bottom_flag

    # relation devices: singleton slots right after the first main-band block they join
    seq = list(order)
    rel_after = defaultdict(list)
    members = {bid: set(leaves[bid].col) for bid in leaves}
    for dv in relation_devices:
        if dv not in by:
            continue
        nets = {n for n in by[dv].pins.values() if not (rm.is_rail(n) or rm.is_body(n))}
        joined = [i for i, bid in enumerate(seq) if any(nets & set(by[m].pins.values()) for m in members.get(bid, ()))]
        rel_after[seq[joined[0]] if joined else (seq[-1] if seq else None)].append(dv)
    row, col, boxes, bot = {}, {}, {}, {}
    x0 = 0
    for bid in seq:
        lc, w = local_cols(bid)
        lr, bf = map_rows(bid)
        for d in lc:
            col[d] = x0 + lc[d]
            row[d] = lr[d]
        boxes[bid] = [x0, x0 + w - 1]
        bot[bid] = bf
        x0 += w + gap
        for dv in rel_after.get(bid, []):
            col[dv] = x0
            row[dv] = flow.get(dv, 0)
            boxes[f"rel:{dv}"] = [x0, x0]
            x0 += 1 + gap
    for dv in rel_after.get(None, []):
        col[dv] = x0
        row[dv] = flow.get(dv, 0)
        x0 += 1 + gap
    main_rows = [row[d] for bid in seq for d in leaves[bid].row] or [0]
    gmax = max(main_rows)
    for bid in seq:
        if bot.get(bid):
            pl = leaves[bid]
            last = max(pl.row.values())
            for d, v in pl.row.items():
                if v == last:
                    row[d] = max(row[d], gmax)
    # bands: above / below the x-centroid of the main-band blocks they connect to
    for band, sign in ((list(top), -1), (list(bottom), 1)):
        if not band:
            continue
        placed = []
        for bid in band:
            lc, w = local_cols(bid)
            nets = {n for d in leaves[bid].col for n in by[d].pins.values() if not (rm.is_rail(n) or rm.is_body(n))}
            xs = [col[d] for d in col if d not in leaves[bid].col and nets & set(by[d].pins.values())]
            want = (sum(xs) / len(xs) - (w - 1) / 2) if xs else 0
            placed.append((want, bid, lc, w))
        placed.sort(key=lambda t: (t[0], seq.index(t[1]) if t[1] in seq else 0))
        cursor = -10 ** 9
        lo_main = min(row.values()) if row else 0
        hi_main = max(row.values()) if row else 0
        for want, bid, lc, w in placed:
            xs = max(int(round(want)), cursor)
            lr = leaves[bid].row
            h = max(lr.values()) + 1 if lr else 1
            for d in lc:
                col[d] = xs + lc[d]
                row[d] = (lo_main - 1 - gap - (h - 1) + lr[d]) if sign < 0 else (hi_main + 1 + gap + lr[d])
            boxes[bid] = [xs, xs + w - 1]
            cursor = xs + w + gap
    # normalise to non-negative slots, then collapse empty rows / columns monotonically (axes stay symmetric:
    # every leaf column set is shifted as a whole)
    mnx = min(col.values()) if col else 0
    mny = min(row.values()) if row else 0
    col = {d: v - mnx for d, v in col.items()}
    row = {d: v - mny for d, v in row.items()}
    ur = {v: i for i, v in enumerate(sorted(set(row.values())))}
    row = {d: ur[v] for d, v in row.items()}
    fboxes = {}
    for bid, (a, b) in boxes.items():
        ds = [d for d in (leaves[bid].col if bid in leaves else [bid[4:]])]
        rs = [row[d] for d in ds if d in row]
        fboxes[bid] = (a - mnx, b - mnx, min(rs) if rs else 0, max(rs) if rs else 0)
    return row, col, fboxes


def _default_block_order(c, blocks, rm, rank, roles_of=None):
    """Blocks in I6 role order (bias, input, gain, output, other; WL tie-break)."""
    from .canon import device_colours, set_signature
    dk = device_colours(c, rm)
    pri = {"bias": 0, "input": 1, "gain": 2, "output": 3, "other": 4}
    return sorted(range(len(blocks)), key=lambda i: (pri.get((roles_of or {}).get(i, "other"), 4),
                                                     set_signature(blocks[i], dk),
                                                     min(rank.get(d, 1 << 30) for d in blocks[i])))


def place_blockwise(c, st, blocks, *, seed=0, cfg=None, roles=None, use_symmetry=True, order=None, arrangement=None,
                    leaf_cache: LeafCache | None = None, align_rows="flow_level", sym_policy="hard", gap=1,
                    block_roles=None, col_levels=None) -> Placement:
    """Block-wise placement H (I6 §4.10.5; METHOD_V3 M2/§2.8). blocks: device lists, a Hierarchy, or (with an
    `arrangement`) the stage leaves its partition refers to. Singleton blocks of design-level devices are relation
    devices inserted between the blocks they join."""
    cfg = _cfg(cfg)
    st = st or recognize(c, cfg=cfg)
    rm = roles if roles is not None else st.roles
    from .canon import canonical_order
    order = order or canonical_order(c, rm)
    rank = {n: i for i, n in enumerate(order)}
    roles_of = dict(block_roles or {})
    relation = []
    if hasattr(blocks, "leaves"):
        h = blocks
        leaves_h = h.leaves()
        blist = [list(n.devices) for n in leaves_h]
        roles_of = {i: n.role for i, n in enumerate(leaves_h)}
        relation = [d for n in h.walk() if n.kind in ("design", "instance") for d in n.devices]
    else:
        blist = [list(b) for b in blocks]
    covered = {d for b in blist for d in b}
    relation += [d.name for d in c.devices if d.name not in covered and d.name not in relation]
    blist = [sorted(b, key=lambda d: (rank.get(d, 1 << 30), d)) for b in blist if b]
    ids = [f"b{i}" for i in range(len(blist))]
    if arrangement is not None:
        border = [ids[i] for i in arrangement.get("order", range(len(blist)))]
        top = [ids[i] for i in arrangement.get("top", ())]
        bottom = [ids[i] for i in arrangement.get("bottom", ())]
        mirror = [ids[i] for i in arrangement.get("mirror", ())]
        sats = {ids[b]: (ids[hb], side) for b, hb, side in arrangement.get("satellites", ())}
    else:
        border = [ids[i] for i in _default_block_order(c, blist, rm, rank, roles_of)]
        top, bottom, mirror, sats = [], [], [], {}
    leaves = {}
    total = Placement(row={}, col={}, info={}, relaxed=[], budget_exhausted=False, fallbacks=[], symmetry_enforced=[],
                      symmetry_softened=[], symmetry_dropped={}, symmetry_banks={}, time_capped=False, mode="H")
    sat_of_host = defaultdict(list)
    for s, (hb, side) in sats.items():
        sat_of_host[hb].append((s, side))
    for i, bid in enumerate(ids):
        if bid in sats:
            continue
        devs = list(blist[i])
        side_pref = {}
        for s, side in sat_of_host.get(bid, []):
            sdevs = blist[ids.index(s)]
            for d in sdevs:
                side_pref[d] = (side, tuple(blist[i]))
            devs += sdevs
        lv = {d: col_levels[d] for d in devs if col_levels and d in col_levels} if col_levels else None
        pl = solve_leaf(c, st, devs, seed=seed, cfg=cfg, roles=rm, rank=rank, use_symmetry=use_symmetry,
                        sym_policy=sym_policy, col_levels=lv or None, side_pref=side_pref or None, cache=leaf_cache,
                        rows_mode=align_rows, col_mode="level" if lv else "free")
        leaves[bid] = pl
        total.fallbacks += pl.fallbacks
        total.n_solves += 0 if pl.cache_hit else pl.n_solves
        total.det_time += 0.0 if pl.cache_hit else pl.det_time
        total.solve_time += 0.0 if pl.cache_hit else pl.solve_time
        total.symmetry_enforced += pl.symmetry_enforced
        total.symmetry_softened += pl.symmetry_softened
        total.symmetry_dropped.update(pl.symmetry_dropped)
        total.symmetry_banks.update(pl.symmetry_banks)
        total.budget_exhausted = total.budget_exhausted or pl.budget_exhausted
        total.time_capped = total.time_capped or bool(pl.time_capped)
        total.axis_groups += pl.axis_groups
        total.objective += pl.objective
        total.info.update(pl.info)
    border = [b for b in border if b not in sats]
    top = [b for b in top if b not in sats]
    bottom = [b for b in bottom if b not in sats]
    flow = flow_levels(c, rm, order)
    row, col, boxes = compose(c, leaves, [b for b in border if b not in set(top) | set(bottom)], roles=rm,
                              align_rows=align_rows, gap=gap, mirror=mirror, top=top, bottom=bottom,
                              relation_devices=relation, flow=flow)
    infos, _ = analyze_devices(c, roles=rm, order=order)
    for d in relation:
        total.info[d] = infos[d]
    for d in c.devices:
        total.info.setdefault(d.name, infos[d.name])
    total.row, total.col = row, col
    total.n_rows = max(row.values()) + 1 if row else 0
    total.n_cols = max(col.values()) + 1 if col else 0
    total.blocks = [(bid, sorted(leaves[bid].col, key=lambda d: (rank.get(d, 1 << 30), d))) for bid in ids if bid in leaves]
    total.block_boxes = {k: v for k, v in boxes.items()}
    sts = [pl.status for pl in leaves.values()]
    total.status = "CONSTRUCTIVE" if "CONSTRUCTIVE" in sts else ("OPTIMAL" if all(s == "OPTIMAL" for s in sts)
                                                                 else "FEASIBLE")
    _choose_orientations(c, total, st, total.axis_groups, gate_side=cfg.gate_side, roles=rm)
    for bid in mirror:                       # a mirrored block keeps its pairs mirrored (orientation recomputed)
        pass
    total.auto_labels = set()
    return total


# ----------------------------------------------------------------------------- moves and proxy scoring (METHOD_V3)
def apply_move(pl: Placement, move: tuple, c=None, st=None, roles=None, gate_side="heuristic+local") -> Placement:
    """A route-only placement move (METHOD_V3 §2.3; never calls CP-SAT; hard pairs stay mirrored). Moves:
    ('swap_blocks', bid_a, bid_b) adjacent main-band blocks; ('mirror_block', bid); ('swap_devices', a, b) two
    same-kind non-paired devices of one row; ('swap_pairs', (a1, b1), (a2, b2)) two symmetric pairs as units (same
    row, same axis); ('flip', dev) gate side of a non-paired device. Returns a new Placement."""
    out = copy.deepcopy(pl)
    kind = move[0]
    paired = {d for g in pl.axis_groups for p in g for d in p}
    if kind == "flip":
        d = move[1]
        if d in paired:
            raise ValueError(f"flip of paired device {d}")
        out.flipH[d] = not out.flipH.get(d, False)
        return out
    if kind == "swap_devices":
        a, b = move[1], move[2]
        if a in paired or b in paired or pl.row[a] != pl.row[b]:
            raise ValueError("swap_devices needs two non-paired devices of one row")
        if c is not None and c.device(a).kind != c.device(b).kind:
            raise ValueError("swap_devices needs two devices of one kind")
        out.col[a], out.col[b] = pl.col[b], pl.col[a]
        out.flipH[a], out.flipH[b] = pl.flipH.get(b, False), pl.flipH.get(a, False)
        return out
    if kind == "swap_pairs":
        (a1, b1), (a2, b2) = move[1], move[2]
        if pl.row[a1] != pl.row[a2] or pl.col[a1] + pl.col[b1] != pl.col[a2] + pl.col[b2]:
            raise ValueError("swap_pairs needs two pairs on one row and one axis")
        for u, v in ((a1, a2), (b1, b2)):
            out.col[u], out.col[v] = pl.col[v], pl.col[u]
            out.flipH[u], out.flipH[v] = pl.flipH.get(v, False), pl.flipH.get(u, False)
        return out
    boxes = dict(pl.block_boxes)
    members = dict(pl.blocks)
    if kind == "mirror_block":
        bid = move[1]
        x0, x1, _, _ = boxes[bid]
        for d in members[bid]:
            out.col[d] = x0 + x1 - pl.col[d]
            out.flipH[d] = not pl.flipH.get(d, False)
        return out
    if kind == "swap_blocks":
        a, b = move[1], move[2]
        (ax0, ax1, ay0, ay1), (bx0, bx1, by0, by1) = boxes[a], boxes[b]
        if ax0 > bx0:
            a, b, (ax0, ax1, ay0, ay1), (bx0, bx1, by0, by1) = b, a, boxes[b], boxes[a]
        between = [k for k, (x0, x1, _, _) in boxes.items() if ax1 < x0 and x1 < bx0 and k not in (a, b)]
        if between:
            raise ValueError("swap_blocks needs adjacent blocks")
        wa, wb = ax1 - ax0 + 1, bx1 - bx0 + 1
        gapw = bx0 - ax1 - 1
        for d in members[a]:
            out.col[d] = pl.col[d] - ax0 + ax0 + wb + gapw
        for d in members[b]:
            out.col[d] = pl.col[d] - bx0 + ax0
        out.block_boxes[a] = (ax0 + wb + gapw, ax0 + wb + gapw + wa - 1, ay0, ay1)
        out.block_boxes[b] = (ax0, ax0 + wb - 1, by0, by1)
        return out
    raise ValueError(f"unknown move {kind!r}")


def prox_score(c, pl: Placement, roles=None) -> tuple:
    """Compose-only proxy (METHOD_V3 `prox`): (straight-line crossings of per-net pin MSTs over slot centres,
    inter-block HPWL). No routing."""
    rm = roles
    pos = {d: (pl.col[d], pl.row[d]) for d in pl.col}
    nets = defaultdict(list)
    for d in c.devices:
        for n in d.pins.values():
            if rm is not None and (rm.is_rail(n) or rm.is_body(n)):
                continue
            if rm is None and (is_ground(n) or is_supply(n)):
                continue
            if d.name in pos and pos[d.name] not in nets[n]:
                nets[n].append(pos[d.name])
    segs = []
    for n in sorted(nets):
        pts = sorted(nets[n])
        if len(pts) < 2:
            continue
        inside, rest = [pts[0]], pts[1:]
        while rest:                                   # Prim's MST (Manhattan length, deterministic ties)
            best = min(((abs(a[0] - b[0]) + abs(a[1] - b[1]), a, b) for a in inside for b in rest))
            segs.append((n, best[1], best[2]))
            inside.append(best[2])
            rest.remove(best[2])

    def ccw(a, b, q):
        return (q[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (q[0] - a[0])

    def cross(s, t):
        (p1, p2), (q1, q2) = s, t
        if len({p1, p2, q1, q2}) < 4:
            return False
        d1, d2, d3, d4 = ccw(q1, q2, p1), ccw(q1, q2, p2), ccw(p1, p2, q1), ccw(p1, p2, q2)
        return d1 * d2 < 0 and d3 * d4 < 0
    xings = sum(1 for i in range(len(segs)) for j in range(i + 1, len(segs))
                if segs[i][0] != segs[j][0] and cross(segs[i][1:], segs[j][1:]))
    blk = {d: bid for bid, ds in pl.blocks for d in ds}
    hp = 0
    for n, pts in nets.items():
        ds = [d.name for d in c.devices if n in d.pins.values() and d.name in pos]
        if len({blk.get(d) for d in ds}) >= 2:
            xs = [pos[d][0] for d in ds]
            ys = [pos[d][1] for d in ds]
            hp += (max(xs) - min(xs)) + (max(ys) - min(ys))
    return xings, hp


def canonical_order(c: Circuit, roles=None) -> list:
    """Device names in canonical order (I8 §4.9; delegates to canon.canonical_order)."""
    from .canon import canonical_order as _co
    return _co(c, roles)


__all__ = ["DevInfo", "Placement", "PlacementBug", "PlacementCache", "LeafCache", "analyze_devices",
           "symmetry_groups", "island_split", "place", "place_blockwise", "solve_leaf", "compose", "flow_levels",
           "apply_move", "prox_score", "canonical_order", "leaf_budget", "circuit_key"]
