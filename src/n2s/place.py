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
    placer: str = ""                        # WP-F placer registry name (placers.py sets it)
    fidelity: dict | None = None            # placers.from_drawing slot-mapping fidelity (I5 §5.3)
    src_flips: dict | None = None           # source drawing flips of a mapped foreign drawing
    # round 5 (review 2): vertical alignment rules of a template placement, applied by realize after the glyph / text
    # clearances: ("center_between", dev, (a, role), (b, role)) centres dev between two pins; ("pin_to_pin", dev,
    # role, anchor, anchor_role) puts dev's pin on the anchor pin's height. Empty for every engine placement.
    align: list = field(default_factory=list)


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


def analyze_devices(c: Circuit, roles=None, order=None, extra_edges=()):
    """DevInfo per device and net levels. `roles` (RoleMap) replaces the name-based rail test; `order` (device names)
    fixes the iteration order (canonical order in profile 'r3'); both None = round 2.
    extra_edges (round 7, rf R5): further (upper net, lower net) current-flow edges - a supply-to-node passive chain
    (n2s.mirror_pairs.chain_edges) - so its members get levels and stand vertical along the chain; () = as before."""
    devs = c.devices if order is None else [d for d in sorted(c.devices, key=_order_key(order))]
    infos = {}
    oriented = list(extra_edges)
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
        hard_keys.update(frozenset(p) for p in getattr(st, "protected_pairs", ()))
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



def _h(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _structures_key(st):
    return _h({"v": getattr(st, "version", "r2"), "sym": sorted(map(sorted, st.sym_pairs)),
               "protected": sorted(map(sorted, getattr(st, "protected_pairs", ()))),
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
    place_mode = getattr(cfg, "place_mode", None) or cfg.get("place_mode", "flat")
    if mode is None and blocks is None and hierarchy is None and place_mode == "blockwise":
        mode = "H"                                    # METHOD_V3 M2: block-wise H is the r3 default placer
    if hierarchy is not None and blocks is None and (cfg.containers != "off" or mode == "H"):
        mode = mode or ("FC" if cfg.containers == "flat_contiguity" else "H")
        blocks = hierarchy if mode == "H" else hierarchy.partition()
    if blocks is not None:
        mode = mode or "H"
    key = None
    if cache is not None:
        key = ("place", circuit_key(c), _structures_key(st), rm.key(), _h(plan),
               _h(blocks.partition() if hasattr(blocks, "partition") else [sorted(b) for b in blocks])
               if blocks is not None else None, seed, time_limit, _cfg_key(cfg) + str(place_mode),
               use_symmetry, use_rows, mode)
        hit = cache.get(key)
        if hit is not None:
            return hit
    if mode == "H":
        pl = _place_h_contract(c, st, blocks, time_limit, seed, use_symmetry, cfg, rm, order)
    else:
        pl = _place_flat(c, st, plan, time_limit, seed, use_symmetry, use_rows, cfg, rm, order,
                         blocks=blocks if mode == "FC" else None)
    pl.auto_labels = set()
    pl.n_islands = len(island_split(c, cfg=cfg, roles=rm)[0])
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


def _place_h_contract(c, st, blocks, time_limit, seed, use_symmetry, cfg, rm, order):
    """Block-wise H behind the place() contract (I6 §4.10, I5 §5.3.3): the hierarchy leaves (or the given blocks) are
    placed alone and composed (default arrangement decorate(ZS), METHOD_V3 §2.3), with the same symmetry record as the
    flat placer: recognised pairs (st.sym_pairs) that share a device are dropped ('conflict'), banks recorded, 'nosym'
    drops, 'softsym' softens, and every other pair is hard (lemma per leaf; one axis per (group, leaf)). The METHOD_V3
    M7 split (hard only for accepted diff / cc pairs with margin >= 0.5) is selected with cfg.params sym_policy
    'hard_soft' and is the default of the arrangement search API (hierarchy.build_ctx / make_state). Leaf budgets:
    max(0.3, 0.05 n_b) det-s, capped by time_limit when time_limit < 0.3."""
    from dataclasses import replace as _rep

    from .arrangement import PairSet, build_ctx, decorate, with_blocks
    from .hierarchy import build_hierarchy
    rank = {n: i for i, n in enumerate(order)}
    policy = cfg.get("sym_policy", "hard")
    sym = _symmetry_plan(c, st, cfg, use_symmetry, rank, rm, policy=policy)
    h = blocks if hasattr(blocks, "leaves") else None
    st_r3 = st if getattr(st, "version", "r2") == "r3" else recognize(c, roles=rm)
    h_ctx = h if h is not None else build_hierarchy(c, st_r3, rm)
    ctx = build_ctx(c, st_r3, h_ctx, roles=rm, seed_block=seed, cfg=cfg)
    if blocks is not None and h is None:
        ctx = with_blocks(ctx, blocks)
    ctx.st = st
    ctx.pairs0 = PairSet(frozenset(sym["enforced"]), frozenset(sym["softened"]))
    ensure_place_ctx(ctx, cfg)
    a = decorate(ctx.z.ZS, ctx, ctx.side_fn)
    specs = block_leaf_specs(ctx, a, ctx.pairs0, seed, cfg)
    if time_limit < 0.3:
        specs = {b: _rep(s, budget=min(s.budget, time_limit)) for b, s in specs.items()}
    leaves = {b: ctx.cache.get(s) for b, s in specs.items()}
    state = PState(a, leaves, ctx.pairs0, seed)
    align = getattr(cfg, "align_rows", None) or cfg.get("align_rows", "flow_level")
    # containers need clearance between the main band and a band block (WP-G emits a container only when the member
    # boxes, rail glyphs and the title band do not intersect): two empty rows when containers are on, one otherwise
    pl, geom, block_of = compose(ctx, state, align_rows=align, band_gap=2 if cfg.containers != "off" else 1)
    gs = cfg.gate_side
    orient(ctx, pl, state, "none" if gs == "none" else "mirror_only" if gs == "mirror_only" else "heuristic")
    hard = {tuple(sorted(p)) for p in ctx.pairs0.hard}
    pl.symmetry_enforced = list(sym["enforced"])
    pl.symmetry_softened = list(sym["softened"])
    pl.symmetry_dropped = dict(sym["dropped"])
    pl.symmetry_banks = dict(sym["banks"])
    pl.axis_groups = [[p for p in g if tuple(sorted(p)) in hard] for spec in specs.values() for g in spec.groups]
    pl.axis_groups = [g for g in pl.axis_groups if g]
    pl.relaxed = []
    sts = [lf.status for lf in leaves.values()]
    pl.status = "CONSTRUCTIVE" if "CONSTRUCTIVE" in sts else ("OPTIMAL" if all(s == "OPTIMAL" for s in sts)
                                                              else "FEASIBLE")
    pl.arrangement = a
    pl.solve_time = sum(lf.wall for lf in leaves.values())
    pl.objective = sum(lf.objective for lf in leaves.values())
    pl.time_capped = False
    return pl


def _restrict(st, keep):
    """Structures restricted to the devices in `keep` (pairs, composites, axis groups)."""
    st2 = copy.copy(st)
    st2.sym_pairs = [p for p in st.sym_pairs if set(p) <= keep]
    st2.protected_pairs = [p for p in getattr(st, "protected_pairs", ()) if set(p) <= keep]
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
                out.blocks.append({"id": bid, "role": "", "devices": list(b)})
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


# ----------------------------------------------------------------------------- block-wise placement (H; METHOD_V3)
# Port of the probe engine's block-wise placement (branch r3/M3, probe/m3/place.py, commit 3965d98) onto production
# objects (RoleMap rails instead of rail_context, arrangement.ArrCtx). Leaf model = the I6 review-2 / method-B model:
#   - global rows: every leaf is solved on the whole circuit's row levels (analyze_devices over the circuit), so compose
#     aligns rows across blocks by current-flow level;
#   - the M7 split: hard symmetry only for the PairSet's hard pairs (r_a = r_b, x_a + x_b = A, x_a != x_b), a W_SYM
#     term for soft pairs and for tails on the axis; one axis per (group, leaf);
#   - the I6 feasibility lemma: C >= n, slack domains containing the maximal violation, witness hint, UNKNOWN -> 4x
#     budget -> CONSTRUCTIVE, INFEASIBLE -> PlacementBug, symmetry-preserving compaction;
#   - satellite precedences (heavy soft, W_PREC 50) and the col_mode 'level' precedence (W_LVL = one unit of the
#     per-net wirelength term);
#   - canonical build order, deterministic search, no binding wall-clock cap.
W_PREC = 50
W_LVL = 4
FLAT_BUDGET = 10.0
LEAF_WALL_CAP_S = 3600.0


def leaf_budget(n_b: int) -> float:
    """Leaf det-s budget max(0.3, 0.05 n_b) (I6 §4.10.5, METHOD_V3 §2.3)."""
    return max(0.3, 0.05 * n_b)


@dataclass(frozen=True)
class LeafSpec:
    members: tuple                    # canonical order
    hard: tuple = ()                  # hard pairs inside the leaf
    soft: tuple = ()                  # soft pairs inside the leaf
    groups: tuple = ()                # axis groups (hard and soft pairs mixed)
    selfs: tuple = ()                 # ((group index, device), ...) tails on the axis (soft)
    prec: tuple = ()                  # ((left devices, right devices), ...) satellite precedences (soft, heavy)
    col_mode: str = "free"
    levels: tuple = ()                # ((device, level), ...) for col_mode 'level'
    seed: int = 0
    budget: float = 0.3
    noorder: bool = False             # M4a
    norailrow: bool = False           # M4b

    def key(self, cid: str) -> str:
        return hashlib.sha256(repr((cid, self)).encode()).hexdigest()[:20]


@dataclass
class Leaf:
    row: dict                         # device -> global row (flow level)
    col: dict                         # device -> column 0..w-1 (compacted, symmetry preserved)
    w: int
    status: str
    det: float = 0.0
    wall: float = 0.0
    n_solves: int = 0
    objective: float = 0.0
    budget_exhausted: bool = False
    spec_key: str = ""
    fallbacks: tuple = ()

    def copy(self):
        return Leaf(dict(self.row), dict(self.col), self.w, self.status, self.det, self.wall, self.n_solves,
                    self.objective, self.budget_exhausted, self.spec_key, self.fallbacks)


def ensure_place_ctx(ctx, cfg=None):
    """Placement attributes of an arrangement.ArrCtx: device infos and the global row count R (current-flow levels of
    the whole circuit, RoleMap rails), axis groups and tails per group, the leaf cache."""
    if getattr(ctx, "infos", None) is not None:
        return ctx
    order = sorted(ctx.rank, key=ctx.rank.get)
    ctx.infos, lvl = analyze_devices(ctx.c, roles=ctx.rm, order=order)
    n = len(ctx.c.devices)
    chain = 1
    oriented = [v for k, v in lvl.items() if not ctx.rm.is_ground(k)]
    if oriented:
        chain = max(oriented) + 1
    ctx.R = max(1, min(chain, n)) + (1 if any(not i.vertical for i in ctx.infos.values()) else 0)
    st = ctx.st
    ctx.groups = [list(map(tuple, g)) for g in getattr(st, "axis_groups", []) or []]
    gi_of = {frozenset(p): gi for gi, g in enumerate(ctx.groups) for p in g}
    paired = {d for p in st.sym_pairs for d in p}
    selfs = defaultdict(list)
    for comp in getattr(st, "composites", []) or []:
        gis = sorted({gi_of[frozenset(p)] for p in comp["pairs"] if frozenset(p) in gi_of})
        if gis:
            for d in list(comp["tail"]) + list(comp["extras"]):
                if d not in paired and d not in selfs[gis[0]]:
                    selfs[gis[0]].append(d)
    ctx.selfs = dict(selfs)
    if getattr(ctx, "cache", None) is None:
        ctx.cache = LeafCache(ctx, cfg)
    if ctx.side_fn is None:
        ctx.side_fn = lambda host_block, shared, a: _side_from_leaf(ctx, host_block, shared, a)
    return ctx


def _side_from_leaf(ctx, host_block, shared, a):
    """Satellite side from the host's cached leaf (seed block, default pairs): left iff the mean column of the host's
    devices with a pin on a shared net is left of the leaf centre (ties: right)."""
    h = ctx.h
    members = tuple(sorted(h.devices_of(a.partition[host_block]), key=lambda d: ctx.rank[d]))
    memo = ctx.__dict__.setdefault("_side_memo", {})
    k = (members, a.col_mode, tuple(sorted(shared)))
    if k in memo:
        return memo[k]
    spec = leaf_spec(ctx, members, ctx.pairs0, ctx.seed_block, a.col_mode)
    lf = ctx.cache.get(spec)
    xs = [lf.col[d] for d in members if any(n in shared for n in ctx.by[d].pins.values())]
    side = "R"
    if xs and sum(xs) / len(xs) < (lf.w - 1) / 2.0:
        side = "L"
    memo[k] = side
    return side


def leaf_witness(spec: LeafSpec):
    """Constructive witness W: every device on row 0; hard pair j at columns (j, n-1-j) (every hard axis n-1), all
    other devices fill the middle in canonical order."""
    n = len(spec.members)
    col, used = {}, set()
    for j, (a, b) in enumerate(spec.hard):
        col[a], col[b] = j, n - 1 - j
        used |= {a, b}
    k = len(spec.hard)
    for d in spec.members:
        if d not in used:
            col[d] = k
            k += 1
    return {d: 0 for d in spec.members}, col


def _build_leaf(ctx, spec: LeafSpec, R, cw=None):
    from .config import ConvWeights
    cw = cw or ConvWeights()
    infos, by, rm = ctx.infos, ctx.by, ctx.rm
    names = list(spec.members)
    n = len(names)
    C = max(2, n)
    m = cp_model.CpModel()
    r = {d: m.NewIntVar(0, R - 1, f"r_{i}") for i, d in enumerate(names)}
    x = {d: m.NewIntVar(0, C - 1, f"x_{i}") for i, d in enumerate(names)}
    m.AddAllDifferent([r[d] * C + x[d] for d in names])
    cost = []
    above, below = defaultdict(list), defaultdict(list)
    for nm in names:
        inf = infos[nm]
        if inf.upper is not None and inf.vertical:
            below[inf.upper].append(nm)
            above[inf.lower].append(nm)
    if not spec.noorder:
        for net in sorted(above):
            if rm.is_rail(net):
                continue
            for t in above[net]:
                for b in below.get(net, []):
                    if t != b:
                        s = m.NewIntVar(0, R, "")
                        m.Add(r[t] + 1 <= r[b] + s)
                        cost.append(cw.order * s)
    if not spec.norailrow:
        for nm in names:
            inf = infos[nm]
            if inf.upper is not None and inf.vertical:
                if rm.is_supply(inf.upper):
                    cost.append(cw.rail * r[nm])
                if rm.is_ground(inf.lower) and not rm.is_supply(inf.upper):
                    dv = m.NewIntVar(0, R, "")
                    m.Add(dv == (R - 1) - r[nm])
                    cost.append(cw.gnd * dv)
    for net in sorted(above):
        bots = below.get(net, [])
        tops = above[net]
        if len(tops) == 1 and len(bots) == 1 and not rm.is_rail(net):
            t, b = tops[0], bots[0]
            dx = m.NewIntVar(0, C, "")
            m.AddAbsEquality(dx, x[t] - x[b])
            cost.append(cw.stack * dx)
    hard = {tuple(sorted(p)) for p in spec.hard}
    axes = {}
    for gi, grp in enumerate(spec.groups):
        A = m.NewIntVar(0, 2 * (C - 1), f"axis_{gi}")
        axes[gi] = A
        for a, b in grp:
            if tuple(sorted((a, b))) in hard:
                m.Add(r[a] == r[b])
                m.Add(x[a] + x[b] == A)
                m.Add(x[a] != x[b])
            else:
                dr = m.NewIntVar(0, R, "")
                m.AddAbsEquality(dr, r[a] - r[b])
                ds = m.NewIntVar(0, 4 * C, "")
                m.AddAbsEquality(ds, x[a] + x[b] - A)
                cost.append(cw.sym * dr)
                cost.append(cw.sym * ds)
    for gi, d in spec.selfs:
        if gi in axes and d in x:
            dv = m.NewIntVar(0, 4 * C, "")
            m.AddAbsEquality(dv, 2 * x[d] - axes[gi])
            cost.append(cw.sym * dv)
    nets = defaultdict(set)
    for d in names:
        for role, net in by[d].pins.items():
            if rm.is_rail(net):
                continue
            nets[net].add(d)
    for net in sorted(nets):
        ds = [d for d in names if d in nets[net]]
        if len(ds) < 2:
            continue
        lo, hi = m.NewIntVar(0, C - 1, ""), m.NewIntVar(0, C - 1, "")
        rlo, rhi = m.NewIntVar(0, R - 1, ""), m.NewIntVar(0, R - 1, "")
        for d in ds:
            m.Add(lo <= x[d])
            m.Add(hi >= x[d])
            m.Add(rlo <= r[d])
            m.Add(rhi >= r[d])
        w = 1 if len(ds) <= 4 else 0.5
        cost.append(int(cw.hpwl * 2 * w) * (hi - lo))
        cost.append(cw.vspan * (rhi - rlo))
    width = m.NewIntVar(0, C - 1, "width")
    for d in names:
        m.Add(width >= x[d])
    cost.append(cw.width * 3 * width)
    paired = {d for g in spec.groups for p in g for d in p}
    st = ctx.st
    for d in names:
        nets_d = set(by[d].pins.values())
        if any(nn in st.ports_in for nn in nets_d) and d not in paired:
            cost.append(cw.port * x[d])
        if any(nn in st.ports_out for nn in nets_d):
            dvx = m.NewIntVar(0, C, "")
            m.Add(dvx == width - x[d])
            cost.append(cw.port * dvx)
    for left, right in spec.prec:
        left = [d for d in left if d in x]
        right = [d for d in right if d in x]
        if not left or not right:
            continue
        hi_, lo_ = m.NewIntVar(0, C - 1, ""), m.NewIntVar(0, C - 1, "")
        for d in left:
            m.Add(hi_ >= x[d])
        for d in right:
            m.Add(lo_ <= x[d])
        s = m.NewIntVar(0, C + 1, "")
        m.Add(hi_ + 1 <= lo_ + s)
        cost.append(W_PREC * s)
    if spec.col_mode == "level" and spec.levels:
        lv = dict(spec.levels)
        present = sorted({lv[d] for d in names if d in lv})
        for L1, L2 in zip(present, present[1:]):
            g1 = [d for d in names if lv.get(d) == L1]
            g2 = [d for d in names if lv.get(d) == L2]
            hi_, lo_ = m.NewIntVar(0, C - 1, ""), m.NewIntVar(0, C - 1, "")
            for d in g1:
                m.Add(hi_ >= x[d])
            for d in g2:
                m.Add(lo_ <= x[d])
            s = m.NewIntVar(0, C + 1, "")
            m.Add(hi_ + 1 <= lo_ + s)
            cost.append(W_LVL * s)
    m.Minimize(sum(cost))
    return m, r, x


def _compact_leaf(row, col, spec: LeafSpec):
    """Symmetry-preserving column compaction (I6 §4.10.4): an empty column inside the span of a hard axis group is
    removed only together with its mirror column(s); every hard pair keeps a common axis."""
    hard = {tuple(sorted(p)) for p in spec.hard}
    hard_groups = [hp for hp in ([p for p in grp if tuple(sorted(p)) in hard] for grp in spec.groups) if hp]
    cols = dict(col)
    while True:
        used = set(cols.values())
        if not used:
            break
        mx = max(used)
        empty = [cc for cc in range(mx + 1) if cc not in used]
        removed = False
        for c0 in empty:
            rmv = {c0}
            ok = True
            frontier = [c0]
            while frontier and ok:
                cc = frontier.pop()
                for hp in hard_groups:
                    A = cols[hp[0][0]] + cols[hp[0][1]]
                    lo = min(min(cols[a], cols[b]) for a, b in hp)
                    hi = max(max(cols[a], cols[b]) for a, b in hp)
                    if lo < cc < hi:
                        mc = A - cc
                        if mc in used:
                            ok = False
                            break
                        if mc not in rmv:
                            rmv.add(mc)
                            frontier.append(mc)
            if not ok:
                continue
            for d in cols:
                cols[d] -= sum(1 for cc in rmv if cc < cols[d])
            removed = True
            break
        if not removed:
            break
    for hp in hard_groups:
        if len({cols[a] + cols[b] for a, b in hp}) > 1:
            return dict(col)
    return cols


def _leaf_params(solver, seed, budget, cfg=None):
    """Deterministic leaf search; no wall-clock cap when cfg.wall_cap_factor is None (profile r3, I5 §5.4.4), else
    the configured factor (the probe's 3600 s safety cap without a configuration)."""
    solver.parameters.num_search_workers = int(os.environ.get("N2S_CPSAT_WORKERS") or (cfg.workers if cfg else 2))
    solver.parameters.random_seed = seed
    solver.parameters.max_deterministic_time = budget
    solver.parameters.interleave_search = True
    if cfg is None:
        solver.parameters.max_time_in_seconds = LEAF_WALL_CAP_S
    elif cfg.wall_cap_factor is not None:
        solver.parameters.max_time_in_seconds = max(cfg.wall_cap_factor * budget, 1.0)


def solve_leaf(ctx, spec: LeafSpec, cfg=None) -> Leaf:
    """One leaf: CP-SAT over spec.members on the global rows, hint W, budget -> 4x budget -> CONSTRUCTIVE."""
    import time as _t
    R = ctx.R
    cw = cfg.conv if cfg is not None else None
    t0 = _t.perf_counter()
    det, n_solves, events = 0.0, 0, []
    W = leaf_witness(spec)
    m, r, x = _build_leaf(ctx, spec, R, cw)
    if len(spec.members) == 1:
        d = spec.members[0]
        solver = cp_model.CpSolver()
        _leaf_params(solver, spec.seed, spec.budget, cfg)
        st = solver.Solve(m)
        n_solves = 1
        det = _det(solver)
        row = {d: solver.Value(r[d]) if st in (cp_model.OPTIMAL, cp_model.FEASIBLE) else 0}
        return Leaf(row, {d: 0}, 1, solver.StatusName(st) if st in (cp_model.OPTIMAL, cp_model.FEASIBLE)
                    else "CONSTRUCTIVE", det, _t.perf_counter() - t0, n_solves)
    for d in spec.members:
        m.AddHint(r[d], min(W[0][d], R - 1))
        m.AddHint(x[d], W[1][d])
    status, sol, obj = None, None, 0.0
    for k, budget in enumerate((spec.budget, 4 * spec.budget)):
        solver = cp_model.CpSolver()
        _leaf_params(solver, spec.seed, budget, cfg)
        st = solver.Solve(m)
        n_solves += 1
        det += _det(solver)
        if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            status = solver.StatusName(st)
            sol = ({d: solver.Value(r[d]) for d in spec.members}, {d: solver.Value(x[d]) for d in spec.members})
            obj = solver.ObjectiveValue()
            break
        if st == cp_model.UNKNOWN:
            events.append(f"unknown (leaf of {len(spec.members)}): no solution within {budget:g} det-s"
                          + ("; re-solved at 4x" if k == 0 else "; constructive witness returned"))
            continue
        raise PlacementBug(f"leaf model status {st} under the lemma: {len(spec.members)} devices, "
                           f"{len(spec.hard)} hard pairs")
    exhausted = False
    if sol is None:
        status, sol, exhausted = "CONSTRUCTIVE", W, True
    row, col = sol
    col = _compact_leaf(row, col, spec)
    mn = min(col.values())
    col = {d: v - mn for d, v in col.items()}
    w = max(col.values()) + 1
    return Leaf(row, col, w, status, round(det, 4), _t.perf_counter() - t0, n_solves, obj, exhausted,
                fallbacks=tuple(events))


def _det(solver):
    try:
        return float(solver.ResponseProto().deterministic_time)
    except Exception:  # noqa: BLE001 -- a test double may return a status without solving
        return 0.0


class LeafCache:
    """Leaves keyed by (circuit, members, pair subset, selfs, precedences, seed, col mode, budget, model flags)
    (METHOD_V3 §2.3): an order / band / mirror change re-uses leaves (0 new CP-SAT solves)."""

    def __init__(self, ctx=None, cfg=None):
        self.ctx = ctx
        self.cfg = cfg
        self.store = {}
        self.n_solves = 0
        self.n_hits = 0
        self.det_sum = 0.0
        self.det_max = 0.0
        self.n_leafsets = 0

    def get(self, spec: LeafSpec) -> Leaf:
        k = spec.key(self.ctx.cid)
        if k in self.store:
            self.n_hits += 1
            return self.store[k]
        leaf = solve_leaf(self.ctx, spec, self.cfg)
        leaf.spec_key = k
        self.store[k] = leaf
        self.n_solves += leaf.n_solves
        self.det_sum += leaf.det
        self.det_max = max(self.det_max, leaf.det)
        return leaf


def leaf_spec(ctx, members, pairs, seed, col_mode="free", prec=(), budget=None, cfg=None) -> LeafSpec:
    """LeafSpec for a set of devices under a PairSet: axis groups restricted to the leaf (one axis per (group, leaf));
    pairs crossing the leaf boundary are left out (hard pairs never cross a stage union)."""
    ensure_place_ctx(ctx)
    rank = ctx.rank
    mem = tuple(sorted(set(members), key=lambda d: rank[d]))
    ms = set(mem)
    hard = tuple(sorted(p for p in pairs.hard if p[0] in ms and p[1] in ms))
    soft = tuple(sorted(p for p in pairs.soft if p[0] in ms and p[1] in ms))
    inleaf = set(hard) | set(soft)
    groups, selfs, seen = [], [], set()
    for gi, grp in enumerate(ctx.groups):
        g = tuple(sorted(tuple(sorted(p)) for p in grp if tuple(sorted(p)) in inleaf))
        if g:
            groups.append(g)
            seen.update(g)
            for t in ctx.selfs.get(gi, []):
                if t in ms:
                    selfs.append((len(groups) - 1, t))
    for p in sorted(inleaf - seen):                   # added soft pairs (verdicts / matched edits): own axis
        groups.append((p,))
    lv = tuple((d, ctx.z.levels[d]) for d in mem) if col_mode == "level" else ()
    noorder = bool(cfg is not None and (getattr(cfg, "noorder", False) or (hasattr(cfg, "conv") and cfg.conv.order == 0)))
    norailrow = bool(cfg is not None and (getattr(cfg, "norailrow", False)
                                          or (hasattr(cfg, "conv") and cfg.conv.rail == 0 and cfg.conv.gnd == 0)))
    return LeafSpec(members=mem, hard=hard, soft=soft, groups=tuple(groups), selfs=tuple(selfs), prec=tuple(prec),
                    col_mode=col_mode, levels=lv, seed=seed,
                    budget=budget if budget is not None else leaf_budget(len(mem)), noorder=noorder,
                    norailrow=norailrow)


@dataclass
class PState:
    """A candidate placement before routing: arrangement + its leaves (possibly edited by device-level moves) +
    gate-side overrides. Flat states hold one leaf with every device (M2 / C_flat8)."""
    arr: object                       # arrangement.Arrangement or None (flat)
    leaves: dict                      # block index (host block for satellites) -> Leaf; key 'flat' for flat
    pairs: object                     # arrangement.PairSet
    seed: int
    flips: dict = field(default_factory=dict)
    edited: frozenset = frozenset()
    flat: bool = False

    def clone(self):
        return PState(self.arr, {k: v for k, v in self.leaves.items()}, self.pairs, self.seed, dict(self.flips),
                      self.edited, self.flat)


def block_leaf_specs(ctx, a, pairs, seed, cfg=None):
    """{host block index: LeafSpec} for every non-satellite block of arrangement a (satellites merged into their host
    with a heavy precedence that keeps their side)."""
    h = ctx.h
    sats = defaultdict(list)
    for b, hst, side in a.satellites:
        sats[hst].append((b, side))
    out = {}
    for b in a.blocks_in_band():
        devs = h.devices_of(a.partition[b])
        prec = []
        for sb, side in sorted(sats.get(b, [])):
            sdevs = tuple(sorted(h.devices_of(a.partition[sb]), key=lambda d: ctx.rank[d]))
            hdevs = tuple(sorted(devs, key=lambda d: ctx.rank[d]))
            prec.append((sdevs, hdevs) if side == "L" else (hdevs, sdevs))
            devs = devs + list(sdevs)
        out[b] = leaf_spec(ctx, devs, pairs, seed, a.col_mode, prec=tuple(prec), cfg=cfg)
    return out


def make_state(ctx, a, pairs, seed, cache: LeafCache | None = None, cfg=None) -> PState:
    ensure_place_ctx(ctx)
    cache = cache or ctx.cache
    specs = block_leaf_specs(ctx, a, pairs, seed, cfg)
    leaves = {b: cache.get(s) for b, s in specs.items()}
    cache.n_leafsets += 1
    return PState(a, leaves, pairs, seed)


def make_flat_state(ctx, pairs, seed, cache: LeafCache | None = None, cfg=None) -> PState:
    """place(..., mode='flat') of METHOD_V3 (M2 ablation / C_flat8): one leaf with every device, FLAT_BUDGET det-s."""
    ensure_place_ctx(ctx)
    cache = cache or ctx.cache
    spec = leaf_spec(ctx, [d.name for d in ctx.c.devices], pairs, seed, "free", budget=FLAT_BUDGET, cfg=cfg)
    leaf = cache.get(spec)
    cache.n_leafsets += 1
    return PState(None, {"flat": leaf}, pairs, seed, flat=True)


def _local_rows(rows: dict):
    used = sorted(set(rows.values()))
    rr = {v: i for i, v in enumerate(used)}
    return {d: rr[v] for d, v in rows.items()}


def compose(ctx, state: PState, align_rows="flow_level", gap=1, band_gap=1):
    """Placement for a state, plus the block geometry (METHOD_V3 §2.8). Main band left to right with one gap column;
    mirrored blocks reflected in their slot; top / bottom band blocks above / below the x-centroid of the main-band
    blocks they connect to; relation devices in the gap column after the leftmost main-band block they join (row =
    median row of their neighbours, nearest free cell); rows aligned by current-flow level ('flow_level': the leaves'
    global rows) or per leaf ('local', rows compacted per leaf, top-aligned); 'switch:<n>' = flow_level up to n
    devices, local above (M3 redesign); empty rows removed. Returns (Placement, geom {block: (x0, x1)}, block_of)."""
    ensure_place_ctx(ctx)
    c, h = ctx.c, ctx.h
    if isinstance(align_rows, str) and align_rows.startswith("switch"):
        n_sw = int(align_rows.split(":")[1]) if ":" in align_rows else 25
        align_rows = "flow_level" if len(c.devices) <= n_sw else "local"
    rails = ctx.rails
    row, col, geom = {}, {}, {}
    if state.flat:
        lf = state.leaves["flat"]
        rows = lf.row if align_rows == "flow_level" else _local_rows(lf.row)
        for d in lf.col:
            row[d], col[d] = rows[d], lf.col[d]
        geom["flat"] = (0, lf.w - 1)
        return _finish(ctx, state, row, col, geom, {d: "flat" for d in row})
    a = state.arr
    block_of, off, xr = {}, 0, {}
    for b in a.order:
        lf = state.leaves[b]
        rows = lf.row if align_rows == "flow_level" else _local_rows(lf.row)
        for d, cc in lf.col.items():
            cc2 = (lf.w - 1 - cc) if b in a.mirror else cc
            row[d], col[d] = rows[d], off + cc2
            block_of[d] = b
        xr[b] = (off, off + lf.w - 1)
        geom[b] = xr[b]
        off += lf.w + gap
    main_w = max(1, off - gap)
    main_rows = [row[d] for d in row] or [0]
    rmin, rmax = min(main_rows), max(main_rows)

    def centroid_for(b):
        sh = []
        devs_b = set(state.leaves[b].col)
        nets_b = {n for d in devs_b for n in ctx.by[d].pins.values() if n not in rails}
        for mb in a.order:
            devs = set(state.leaves[mb].col)
            nets = {n for d in devs for n in ctx.by[d].pins.values() if n not in rails}
            k = len(nets & nets_b)
            if k:
                sh.append(((xr[mb][0] + xr[mb][1]) / 2.0, k))
        if not sh:
            return (main_w - 1) / 2.0
        return sum(x_ * k for x_, k in sh) / sum(k for _, k in sh)

    reserved = set()
    for band, sign in (("top", -1), ("bottom", 1)):
        bl = list(getattr(a, band))
        if not bl:
            continue
        placed, hmax, want, cur = [], 0, [], None
        for b in bl:
            lf = state.leaves[b]
            want.append((centroid_for(b) - (lf.w - 1) / 2.0, b))
        want.sort()
        for x0, b in want:
            lf = state.leaves[b]
            s = int(round(x0))
            if cur is not None and s < cur:
                s = cur
            lrows = _local_rows(lf.row)
            hb = max(lrows.values()) + 1
            hmax = max(hmax, hb)
            placed.append((b, s, lrows, hb))
            cur = s + lf.w + gap
        for b, s, lrows, hb in placed:
            lf = state.leaves[b]
            for d, cc in lf.col.items():
                cc2 = (lf.w - 1 - cc) if b in a.mirror else cc
                col[d] = s + cc2
                row[d] = (rmin - band_gap - hmax + lrows[d]) if sign < 0 else (rmax + 1 + band_gap + lrows[d])
                block_of[d] = b
            geom[b] = (s, s + lf.w - 1)
        # band_gap - 1 empty rows survive the final row compaction (band_gap 1 = the probe: no empty row)
        reserved |= set(range(rmin - band_gap + 1, rmin)) if sign < 0 else set(range(rmax + 1, rmax + band_gap))
    occupied = {(row[d], col[d]) for d in row}
    rel = [d for d in h.relations if d not in row]
    rel += [d.name for d in sorted(c.devices, key=lambda d: ctx.rank[d.name]) if d.name not in row and d.name not in rel]
    for d in rel:
        nets = {n for n in ctx.by[d].pins.values() if n not in rails}
        joined = sorted({block_of[e.name] for e in c.devices if e.name in block_of
                         and nets & set(e.pins.values()) and block_of[e.name] in xr}, key=lambda b: xr[b][0])
        nbr_rows = sorted(row[e.name] for e in c.devices if e.name in row and nets & set(e.pins.values()))
        r0 = nbr_rows[len(nbr_rows) // 2] if nbr_rows else rmax
        cx = xr[joined[0]][1] + 1 if joined else (max(col.values()) + 2 if col else 0)
        rr = r0
        for k in range(0, 64):
            for cand in ((r0 + k), (r0 - k)):
                if (cand, cx) not in occupied:
                    rr = cand
                    break
            else:
                continue
            break
        row[d], col[d] = rr, cx
        occupied.add((rr, cx))
        block_of[d] = "rel"
    return _finish(ctx, state, row, col, geom, block_of, reserved)


def _finish(ctx, state, row, col, geom, block_of, reserved=()):
    mn_c = min(col.values())
    used_r = sorted(set(row.values()) | set(reserved))
    rr = {v: i for i, v in enumerate(used_r)}
    row = {d: rr[v] for d, v in row.items()}
    col = {d: v - mn_c for d, v in col.items()}
    pl = Placement(row=row, col=col, info=dict(ctx.infos), n_rows=len(used_r), n_cols=max(col.values()) + 1,
                   status="M3_FLAT" if state.flat else "M3_BLOCKWISE", relaxed=[],
                   mode="flat" if state.flat else "H")
    pl.auto_labels = set()            # rule L1: no name-based auto-bridges
    geom = {b: (x0 - mn_c, x1 - mn_c) for b, (x0, x1) in geom.items()}
    leaves = list(state.leaves.values())
    pl.n_solves = sum(lf.n_solves for lf in leaves)
    pl.det_time = sum(lf.det for lf in leaves)
    pl.budget_exhausted = any(lf.budget_exhausted for lf in leaves)
    pl.fallbacks = [e for lf in leaves for e in lf.fallbacks]
    pl.time_capped = False
    pl.symmetry_enforced = sorted(state.pairs.hard)
    pl.symmetry_softened = sorted(state.pairs.soft)
    pl.symmetry_dropped = {}
    pl.axis_groups = [[p] for p in sorted(state.pairs.hard) if p[0] in row and p[1] in row]
    if not state.flat:
        a = state.arr
        for b in sorted(geom, key=lambda k: (str(type(k)), k)):
            devs = sorted((d for d, bb in block_of.items() if bb == b), key=lambda d: ctx.rank[d])
            sats = [sb for sb, hst, _ in a.satellites if hst == b]
            pl.blocks.append({"id": f"blk{b}", "role": a.titles[b], "devices": devs, "satellites": sats})
            rs = [row[d] for d in devs]
            pl.block_boxes[f"blk{b}"] = (geom[b][0], geom[b][1], min(rs) if rs else 0, max(rs) if rs else 0)
    return pl, geom, block_of


def orient(ctx, pl, state: PState, gate_side="heuristic"):
    """Gate side by the round-2 heuristic on the composed placement; every pair of the state's PairSet mirrored.
    'none': every gate faces left; 'mirror_only': pairs mirrored, nothing else. Flip-move overrides applied last."""
    groups = [[p] for p in state.pairs.all_pairs() if p[0] in pl.col and p[1] in pl.col]
    if gate_side == "none":
        for d in pl.info:
            pl.flipH[d] = False
            pl.flipV[d] = False
    else:
        _choose_orientations(ctx.c, pl, ctx.st, groups,
                             gate_side="mirror_only" if gate_side == "mirror_only" else "heuristic", roles=ctx.rm)
    for d, v in state.flips.items():
        pl.flipH[d] = v
    return pl


def state_placement(ctx, state: PState, cfg=None, align_rows=None):
    """compose + orient (gate_side from cfg; default 'heuristic')."""
    pl, geom, block_of = compose(ctx, state, align_rows=align_rows or "flow_level")
    orient(ctx, pl, state, getattr(cfg, "gate_side", "heuristic") if cfg is not None else "heuristic")
    return pl, geom, block_of


def placement_hash(pl) -> str:
    items = sorted((d, pl.row[d], pl.col[d], bool(pl.flipH.get(d))) for d in pl.row)
    return hashlib.sha256(repr(items).encode()).hexdigest()[:16]


def device_moves(ctx, state: PState, pl, block_of, dscore):
    """Device-level moves: swap two same-kind non-paired devices in one leaf row; swap two symmetric pairs (same leaf,
    same axis group, same axis) as units; flip a non-paired device's gate side. Scored by crossing participation."""
    rank = ctx.rank
    paired = {d for p in state.pairs.all_pairs() for d in p}
    moves, gi = [], {}
    for k, grp in enumerate(ctx.groups):
        for p in grp:
            gi[tuple(sorted(p))] = k
    for b, lf in sorted(state.leaves.items(), key=lambda kv: str(kv[0])):
        devs = sorted(lf.col, key=lambda d: rank[d])
        for i, a in enumerate(devs):
            if a in paired:
                continue
            for c2 in devs[i + 1:]:
                if c2 in paired or lf.row[a] != lf.row[c2] or ctx.by[a].kind != ctx.by[c2].kind:
                    continue
                moves.append((dscore.get(a, 0) + dscore.get(c2, 0), ("swap", b, a, c2)))
        prs = [p for p in state.pairs.all_pairs() if p[0] in lf.col and p[1] in lf.col]
        for i, p in enumerate(prs):
            for q in prs[i + 1:]:
                if gi.get(p, -1) != gi.get(q, -2):
                    continue
                if lf.col[p[0]] + lf.col[p[1]] != lf.col[q[0]] + lf.col[q[1]]:
                    continue
                moves.append((sum(dscore.get(d, 0) for d in p + q), ("pairswap", b, p, q)))
    for d in sorted(pl.info, key=lambda d: rank[d]):
        if d in paired or not pl.info[d].flippable:
            continue
        moves.append((dscore.get(d, 0), ("flip", d, bool(pl.flipH.get(d, False)))))
    return moves


def block_moves(ctx, state: PState, bscore):
    """Block-level moves (no CP-SAT; leaves reused): swap two adjacent main-band blocks; move a block to the top or
    bottom band (or back); mirror a block."""
    a = state.arr
    if a is None:
        return []
    out = []
    o = list(a.order)
    for i in range(len(o) - 1):
        out.append((bscore.get(o[i], 0) + bscore.get(o[i + 1], 0), ("bswap", o[i], o[i + 1])))
    if len(o) > 1:
        for b in o:
            out.append((bscore.get(b, 0), ("band", b, "top")))
            out.append((bscore.get(b, 0), ("band", b, "bottom")))
    for b in a.top + a.bottom:
        out.append((bscore.get(b, 0), ("band", b, "main")))
    for b in a.blocks_in_band():
        out.append((bscore.get(b, 0), ("bmirror", b)))
    return out


def apply_move(ctx, state: PState, mv) -> PState:
    """Route-only move: never calls CP-SAT; the child inherits the parent's pair set (hard pairs stay mirrored: a pair
    swap exchanges two pairs of one axis, block moves translate or reflect whole leaves)."""
    from dataclasses import replace as _rep
    s = state.clone()
    kind = mv[0]
    if kind == "swap":
        _, b, x_, y_ = mv
        lf = s.leaves[b].copy()
        lf.col[x_], lf.col[y_] = lf.col[y_], lf.col[x_]
        s.leaves[b] = lf
        fx, fy = s.flips.pop(x_, None), s.flips.pop(y_, None)
        if fy is not None:
            s.flips[x_] = fy
        if fx is not None:
            s.flips[y_] = fx
        s.edited = s.edited | {b}
    elif kind == "pairswap":
        _, b, p, q = mv
        lf = s.leaves[b].copy()
        for u, v in zip(p, q):
            lf.col[u], lf.col[v] = lf.col[v], lf.col[u]
            lf.row[u], lf.row[v] = lf.row[v], lf.row[u]
        s.leaves[b] = lf
        s.edited = s.edited | {b}
    elif kind == "flip":
        _, d, cur = mv
        s.flips[d] = not cur
    elif kind == "bswap":
        _, x_, y_ = mv
        o = list(s.arr.order)
        i, j = o.index(x_), o.index(y_)
        o[i], o[j] = o[j], o[i]
        s.arr = _rep(s.arr, order=tuple(o))
    elif kind == "band":
        _, b, where = mv
        a = s.arr
        order = tuple(x for x in a.order if x != b)
        top = tuple(x for x in a.top if x != b)
        bottom = tuple(x for x in a.bottom if x != b)
        if where == "top":
            top = tuple(sorted(top + (b,)))
        elif where == "bottom":
            bottom = tuple(sorted(bottom + (b,)))
        else:
            order = order + (b,)
        s.arr = _rep(a, order=order, top=top, bottom=bottom)
    elif kind == "bmirror":
        b = mv[1]
        s.arr = _rep(s.arr, mirror=s.arr.mirror ^ {b})
    else:
        raise ValueError(mv)
    return s


def pin_positions(ctx, pl):
    """{net: [(x, y), ...]} for non-rail nets from the slot placement and orientation, using the realize symbol
    geometry (no routing)."""
    from .realize import OX, OY, PX, PY, choose_symbol
    rails = {"gnd": sorted({n for n in ctx.c.nets() if ctx.rm.is_ground(n)}),
             "vdd": sorted({n for n in ctx.c.nets() if ctx.rm.is_supply(n)})}
    out = defaultdict(list)
    for d in ctx.c.devices:
        info = pl.info[d.name]
        sym, pm = choose_symbol(d, info, rails)
        xc = OX + pl.col[d.name] * PX
        top = OY + pl.row[d.name] * PY
        fh = bool(pl.flipH.get(d.name, False))
        fv = False
        if sym.name.startswith(("nmos", "pmos", "npn", "pnp")):
            x0, y0 = (xc if fh else xc - sym.w), top
        elif sym.name.endswith("_v") or sym.name in ("vsrc", "isrc", "cccs", "ccvs"):
            x0, y0 = xc - sym.w // 2, top
            first = list(pm)[0]
            if info.upper is not None and d.pins[first] != info.upper:
                fv = True
        elif sym.name.endswith("_h"):
            x0, y0 = xc - sym.w // 2, top + 20
        else:
            x0, y0 = xc - sym.w // 2, top
        for srole, drole in pm.items():
            net = d.pins[drole]
            if ctx.rm.is_rail(net):
                continue
            out[net].append(sym.pin(srole, x0, y0, fh, fv))
    return out


def _mst_L(pts):
    n = len(pts)
    if n < 2:
        return []
    inT = [False] * n
    inT[0] = True
    best = [(abs(pts[0][0] - p[0]) + abs(pts[0][1] - p[1]), 0) for p in pts]
    segs = []
    for _ in range(n - 1):
        j = min((i for i in range(n) if not inT[i]), key=lambda i: (best[i][0], i))
        inT[j] = True
        a, b = pts[best[j][1]], pts[j]
        corner = (b[0], a[1])
        if a != corner:
            segs.append((a, corner))
        if corner != b:
            segs.append((corner, b))
        for i in range(n):
            if not inT[i]:
                dd = abs(pts[j][0] - pts[i][0]) + abs(pts[j][1] - pts[i][1])
                if dd < best[i][0]:
                    best[i] = (dd, j)
    return segs


def _xing(s1, s2):
    (a1, b1), (a2, b2) = s1, s2
    if a1[1] == b1[1] and a2[0] == b2[0]:
        hh, v = (a1, b1), (a2, b2)
    elif a1[0] == b1[0] and a2[1] == b2[1]:
        hh, v = (a2, b2), (a1, b1)
    else:
        return 0
    y, x_ = hh[0][1], v[0][0]
    hx0, hx1 = sorted((hh[0][0], hh[1][0]))
    vy0, vy1 = sorted((v[0][1], v[1][1]))
    return 1 if (hx0 < x_ < hx1 and vy0 < y < vy1) else 0


def proxy_score(ctx, pl, block_of):
    """(straight-line crossings of per-net pin MSTs (L-shaped), inter-block HPWL): compose-only, no routing (prox)."""
    pins = pin_positions(ctx, pl)
    segs = {n: _mst_L(sorted(p)) for n, p in sorted(pins.items())}
    names = sorted(segs)
    X = 0
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            for s1 in segs[a]:
                for s2 in segs[b]:
                    X += _xing(s1, s2)
    hp = 0
    for n, p in pins.items():
        devs = {d.name for d in ctx.c.devices if n in d.pins.values()}
        if len({block_of.get(d) for d in devs}) >= 2 and len(p) >= 2:
            xs, ys = [q[0] for q in p], [q[1] for q in p]
            hp += (max(xs) - min(xs)) + (max(ys) - min(ys))
    return X, hp


def place_blockwise(c, st, hierarchy=None, *, seed=0, cfg=None, roles=None, arrangement=None, ctx=None,
                    sym="hard_soft", align_rows=None, decorate_zs=True, blocks=None) -> Placement:
    """Block-wise placement H for one arrangement (METHOD_V3 §2.3 Pool.add for one seed; I6 §4.10.5): default
    arrangement = decorate(ZS) (the anytime drawing); leaves from the context's LeafCache; compose; orient.
    locks (device lists) replaces the hierarchy leaves as the stage units (devices outside every block are relation
    devices). Returns a Placement with .blocks ([{'id', 'role', 'devices', 'satellites'}]) and .block_boxes."""
    from .arrangement import build_ctx, decorate, with_blocks
    cfg = _cfg(cfg)
    if ctx is None:
        ctx = build_ctx(c, st, hierarchy, roles=roles, seed_block=seed, sym=sym, cfg=cfg)
        if blocks is not None:
            ctx = with_blocks(ctx, blocks)
    ensure_place_ctx(ctx, cfg)
    a = arrangement
    if a is None:
        a = decorate(ctx.z.ZS, ctx, ctx.side_fn) if decorate_zs else ctx.z.ZS
    state = make_state(ctx, a, ctx.pairs0, seed, cfg=cfg)
    pl, geom, block_of = compose(ctx, state, align_rows=align_rows or cfg.get("align_rows", "flow_level"),
                                 band_gap=2 if cfg.containers != "off" else 1)
    orient(ctx, pl, state, "heuristic" if cfg.gate_side.startswith("heuristic") else cfg.gate_side)
    pl.arrangement = a
    pl.leaf_cache = {"n_solves": ctx.cache.n_solves, "hits": ctx.cache.n_hits}
    return pl


def canonical_order(c: Circuit, roles=None) -> list:
    """Device names in canonical order (I8 §4.9; delegates to canon.canonical_order)."""
    from .canon import canonical_order as _co
    return _co(c, roles)


__all__ = ["DevInfo", "Placement", "PlacementBug", "PlacementCache", "LeafCache", "analyze_devices",
           "symmetry_groups", "island_split", "place", "place_blockwise", "solve_leaf", "compose", "LeafSpec", "Leaf",
           "apply_move", "proxy_score", "canonical_order", "leaf_budget", "circuit_key", "ensure_place_ctx", "leaf_spec",
           "PState", "block_leaf_specs", "make_state", "make_flat_state", "orient", "state_placement", "placement_hash",
           "device_moves", "block_moves", "pin_positions"]
