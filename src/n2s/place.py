"""Convention-aware slot placement with CP-SAT.

Every device occupies one slot (row r, column x) of a coarse grid. Analog drawing conventions are
encoded as constraints/costs:
  * current flows downward: a device whose *upper* net is the *lower* net of another sits below it
  * supply-connected devices on the top row, ground-connected devices on the bottom row
  * single series connections are column-aligned (vertical stacks)
  * mirror-symmetric pairs share a row and are mirrored about a common axis; axis devices on it
  * inputs to the left, outputs to the right; nets short (HPWL in slots)
An optional plan (from the LLM planner) adds soft row/column targets and relative relations.

Presentation requests of a plan (round 7, studio ops) that the placement carries to `realize`:
  * plan["orient"] = {dev: {"gate": "L"|"R", "flip_v": bool}}: the gate/base side is fixed (never re-optimised;
    a symmetric partner takes the mirrored side) and flip_v draws the device upside down relative to its symbol's
    convention (NMOS/NPN drain/collector up, PMOS/PNP source/emitter up, polar two-terminals first pin up): the
    device's upper/lower nets (current-flow rows) follow the requested orientation;
  * plan["pairs"] = [[a, b], ...]: extra mirror-symmetric pairs (same row, one axis, opposite gate sides); a
    recognised pair sharing a device with a plan pair is dropped (the plan wins);
  * plan["port_side"] = {net: "L"|"R"|"T"|"B"}: carried as `Placement.port_sides` (honoured by realize);
  * plan["port_side"] also pulls the net's device nearest to the requested side toward that side (CP-SAT weight
    plan["port_policy"]["pull"], n2s.portpolicy; readability step s4, spec C4a);
  * plan["wire_nets"] = [net] (and the nets of plan["port_side"]): never cut as automatic island-bridge labels;
  * plan["islands"] = true | false: whether the circuit is cut into islands (`plan_islands`). Default: a plan with
    rows or cols (an arrangement: the oracle, a draft read back, an LLM's slots) is placed as ONE placement - its
    label nets are still drawn as labels, but they no longer cut the circuit and no island-bridge net is labelled
    automatically; a plan without rows / cols (relations only, e.g. the prior, propose(); or empty) keeps the island
    cut of round 2 (its label nets and the automatic in / bias / clk bridges cut, islands laid out as a strip).
  * plan["axis"] = {dev: "V"|"H"} and plan["first"] = {dev: role | net} (two-terminal parts; switches: first only):
    drawn vertically / horizontally, and the pin (role, or the net on it) drawn on top / on the left
    (`two_terminal_plan_pose`, the helper pinned placement uses too: n2s.pinplace.two_terminal_pose). Before
    placement a vertical part with a direction gets that part's upper / lower nets, so it joins the current-flow rows
    and the vertical stacks (and the row count follows) - except for a current-flow edge to a device that the plan's
    own rows put the other way round (plan rows win there); after placement a horizontal part (or switch) with `first`
    gets its side as flipH and is fixed, so realize's "p toward its connections" heuristic keeps it. Parts the plan
    does not name keep the engine's own axis and direction.
An empty plan gives exactly the placement of a call without a plan.
"""
from __future__ import annotations

import dataclasses
import itertools
import math
from dataclasses import dataclass, field

from ortools.sat.python import cp_model

from .netlist import Circuit, Device, is_ground, is_ground_by_name, is_supply, is_supply_by_name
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
    level_edge: bool | None = None  # counts as a current-flow level edge: None = the round-2 rule (devices with an
                                    # upper_lower), True / False = set by the axis policy (readability step s8)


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
    fixed: set = field(default_factory=set)        # devices whose gate/base side the plan fixed (plan["orient"])
    port_sides: dict = field(default_factory=dict)  # net -> L|R|T|B requested by the plan (plan["port_side"])
    pairs: list = field(default_factory=list)       # extra mirror pairs from the plan (plan["pairs"])


# ----------------------------------------------------------------------------- orientation of devices
def _net_levels(c: Circuit, oriented):
    """Rough top-down level per net via longest path over oriented channel edges (cycle-safe)."""
    import networkx as nx
    g = nx.DiGraph()
    for up, lo in sorted(set(oriented)):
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
        if is_supply(n):
            lvl[n] = 0
    mx = max(lvl.values(), default=0)
    for n in g.nodes:
        if is_ground(n):
            lvl[n] = max(mx, 1)
    return lvl


def requested_flip_v(orient, name):
    """plan["orient"][name]["flip_v"] as a bool, or None when the plan does not decide it."""
    o = (orient or {}).get(name)
    if not isinstance(o, dict) or o.get("flip_v") is None:
        return None
    return bool(o.get("flip_v"))


def requested_gate(orient, name):
    """plan["orient"][name]["gate"] ('L' or 'R'), or None when the plan does not decide it."""
    o = (orient or {}).get(name)
    g = o.get("gate") if isinstance(o, dict) else None
    g = str(g).upper()[:1] if g else None
    return g if g in ("L", "R") else None


def analyze_devices(c: Circuit, orient=None, axis_ctx: dict | None = None):
    """(DevInfo per device, net levels for the row count). axis_ctx (n2s.axispolicy.context; readability step s8,
    spec C7; None = the round-2 rule): with its `levels` setting,
      * a diode whose cathode sits on a supply-like port is drawn cathode up and is no level edge;
      * supply-like ports are level 0, and a passive between one and a non-rail net stands under it;
      * nets reached through R / L chains get interpolated levels (axispolicy.interpolated_levels): a passive whose
        nets then differ stands vertically, the higher net on top;
      * the returned levels count the rows of the passives stood up this way."""
    levels_on = bool(axis_ctx and axis_ctx["settings"].get("levels"))
    sl = set(axis_ctx.get("supply_like") or ()) if levels_on else set()
    infos = {}
    oriented = []
    for d in c.devices:
        ul = upper_lower(d)
        fv = requested_flip_v(orient, d.name) if ul is not None else None
        if ul is not None:
            level_edge = True
            if fv is not None:
                # plan orientation: the symbol's convention (fv False) or upside down (fv True), rails notwithstanding
                if fv:
                    ul = (ul[1], ul[0])
            # rail-aware drawing orientation: ground terminal at the bottom, supply at the top.
            # Two-terminal sources/diodes are flipped; MOSFETs swap drain/source (physically symmetric,
            # and equivalent under our 'ds' role matching), BJTs keep their orientation.
            elif d.kind in ("diode", "vsrc", "isrc", "cccs", "ccvs", "nmos", "pmos") and (is_ground(ul[0]) or is_supply(ul[1])):
                ul = (ul[1], ul[0])
            elif d.kind == "diode" and ul[1] in sl:
                # readability step s8 (spec C7): a (reverse-biased) diode whose cathode sits on a supply-like port is
                # drawn cathode up, as on a named supply, and does not push that port below the nets it feeds
                ul = (ul[1], ul[0])
                level_edge = False
            infos[d.name] = DevInfo(d.name, d.kind, ul[0], ul[1], True, d.kind in ("nmos", "pmos", "npn", "pnp"),
                                    None if level_edge else False)
            if level_edge:
                oriented.append(ul)
    lvl = _net_levels(c, oriented)
    ilvl = {}
    if levels_on:
        for n in sl:
            if n in lvl:
                lvl[n] = 0
        from .axispolicy import interpolated_levels
        ilvl = interpolated_levels(c, lvl, sl, oriented)
    new_edges = []
    for d in c.devices:
        if d.name in infos:
            continue
        if d.kind in ("res", "cap", "ind"):
            a, b = d.pins["p"], d.pins["n"]
            la, lb = _lvl_of(a, lvl), _lvl_of(b, lvl)
            if levels_on and a != b and not any(is_supply(n) or is_ground(n) for n in (a, b)):
                # readability step s8: a supply-like port on top; else the levels interpolated along R / L chains
                if (a in sl) != (b in sl):
                    up, lo = (a, b) if a in sl else (b, a)
                    infos[d.name] = DevInfo(d.name, d.kind, up, lo, True, False, True)
                    new_edges.append((up, lo))
                    continue
                if a in ilvl or b in ilvl:      # (a root of the channel graph fed through R / L is re-levelled)
                    la_ = ilvl.get(a, la)
                    lb_ = ilvl.get(b, lb)
                    if la_ is not None and lb_ is not None and abs(la_ - lb_) > 1e-6:
                        up, lo = (a, b) if la_ < lb_ else (b, a)
                        infos[d.name] = DevInfo(d.name, d.kind, up, lo, True, False, True)
                        new_edges.append((up, lo))
                        continue
            if la is not None and lb is not None and la != lb:
                up, lo = (a, b) if la < lb else (b, a)
                infos[d.name] = DevInfo(d.name, d.kind, up, lo, True)
            elif is_supply(a) or is_ground(b):
                infos[d.name] = DevInfo(d.name, d.kind, a, b, True)
            elif is_supply(b) or is_ground(a):
                infos[d.name] = DevInfo(d.name, d.kind, b, a, True)
            else:
                infos[d.name] = DevInfo(d.name, d.kind, None, None, False)
        else:  # subckt, controlled sources w/o orientation
            infos[d.name] = DevInfo(d.name, d.kind, None, None, True)
    if new_edges:                   # the row count follows the passives stood up by the policy's levels
        lvl = _net_levels(c, oriented + new_edges)
        for n in sl:
            if n in lvl:
                lvl[n] = 0
    return infos, lvl


def _lvl_of(n, lvl):
    if is_supply(n):
        return 0
    if is_ground(n):
        return 10 ** 6
    return lvl.get(n)


# ----------------------------------------------------------------------------- symmetry groups
def symmetry_groups(st: Structures, c: Circuit):
    """Group symmetric pairs that are linked through shared (non-rail) nets; one axis per group."""
    import networkx as nx
    by = {d.name: d for d in c.devices}
    g = nx.Graph()
    by_net_pairs: dict[str, list] = {}
    pair_nets: dict = {}
    for p in st.sym_pairs:
        g.add_node(p)
        ns = {n for x in p if x in by for n in by[x].pins.values() if n and not (is_ground(n) or is_supply(n))}
        pair_nets[p] = ns
        for n in ns:
            by_net_pairs.setdefault(n, []).append(p)
    for ps in by_net_pairs.values():
        if len(ps) >= 2:
            p0 = ps[0]
            for q in ps[1:]:
                g.add_edge(p0, q)
    groups = [sorted(comp) for comp in nx.connected_components(g)]
    grp_nets = [{n for p in grp for n in pair_nets.get(p, ())} for grp in groups]
    selfs = {}
    for d in st.self_sym:
        if d not in by:
            continue
        nets_d = {n for n in by[d].pins.values() if n and not (is_ground(n) or is_supply(n))}
        for gi, gns in enumerate(grp_nets):
            if nets_d & gns:
                selfs.setdefault(gi, []).append(d)
                break
    return groups, selfs


# ----------------------------------------------------------------------------- CP-SAT model
def plan_pairs(plan, names) -> list:
    """Valid extra mirror pairs of a plan (both devices known, distinct, each device in at most one pair)."""
    out, used = [], set()
    for p_ in (plan or {}).get("pairs") or []:
        try:
            a, b = p_[0], p_[1]
        except (TypeError, IndexError, KeyError):
            continue
        if a == b or a not in names or b not in names or a in used or b in used:
            continue
        out.append((a, b))
        used.update((a, b))
    return out


def _with_plan_pairs(st: Structures, pairs) -> Structures:
    """A copy of `st` whose symmetric pairs include the plan's pairs (recognised pairs sharing a device dropped)."""
    if not pairs:
        return st
    used = {d for p_ in pairs for d in p_}
    keep = [p_ for p_ in st.sym_pairs if not (set(p_) & used)]
    return dataclasses.replace(st, sym_pairs=keep + [tuple(p_) for p_ in pairs],
                               self_sym=[d for d in st.self_sym if d not in used])


def _barycenter_placement(c: Circuit, infos: dict, lvl: dict, R: int, st: Structures, groups, orient,
                          extra_pairs, pose, plan: dict | None) -> Placement:
    """Fast O(|E| + N log N) Spectral-Barycenter placement: exact fallback for large islands (N > 50) and
    conflict-free initial incumbent hint for CP-SAT."""
    import time as _time
    from .spectral_prior import compute_potentials

    t0 = _time.time()
    names = [d.name for d in c.devices]
    n = len(names)
    R = max(1, min(R, max(1, n)))
    v_net, h_net, v_dev, _dv, h_dev = compute_potentials(c)
    prow = {d: int(v) for d, v in ((plan or {}).get("rows") or {}).items()
            if isinstance(v, int) and not isinstance(v, bool)}
    pcol = {d: int(v) for d, v in ((plan or {}).get("cols") or {}).items()
            if isinstance(v, int) and not isinstance(v, bool)}

    # Assign vertical rows from plan["rows"] when given, else quantile-binned vertical potential `v_dev`
    raw_y = {}
    for d in c.devices:
        if d.name in prow:
            raw_y[d.name] = float(prow[d.name])
        else:
            raw_y[d.name] = v_dev.get(d.name, 0.5) * max(1, R - 1)
    # Co-row symmetric pairs
    for grp in groups:
        for a, b in grp:
            if a in raw_y and b in raw_y and a not in prow and b not in prow:
                m_y = 0.5 * (raw_y[a] + raw_y[b])
                raw_y[a] = raw_y[b] = m_y
    row_raw = {nm: max(0, min(R - 1, int(round(raw_y[nm])))) for nm in names}
    # Cap row width for very large flat blocks so aspect ratio stays balanced
    max_per_row = max(8, int(math.ceil(2.2 * math.sqrt(max(1, n)))))
    if n > 50 and len(set(row_raw.values())) * max_per_row < n:
        R_eff = max(R, int(math.ceil(n / max_per_row)))
        order_v = sorted(names, key=lambda nm: (raw_y[nm], h_dev.get(nm, 0.5), nm))
        row_raw = {nm: i // max_per_row for i, nm in enumerate(order_v)}
        R = max(row_raw.values(), default=0) + 1

    # Build device adjacency on non-rail nets for barycenter horizontal ordering
    nbrs: dict[str, list[str]] = {nm: [] for nm in names}
    by_net: dict[str, list[str]] = {}
    for d in c.devices:
        for net in set(d.pins.values()):
            if net and not (is_ground(net) or is_supply(net)):
                by_net.setdefault(net, []).append(d.name)
    for ds in by_net.values():
        if len(ds) <= 24:
            for i, a in enumerate(ds):
                for b in ds[i + 1:]:
                    nbrs[a].append(b)
                    nbrs[b].append(a)

    x_pos = {nm: (float(pcol[nm]) if nm in pcol else h_dev.get(nm, 0.5) * max(1, max_per_row)) for nm in names}
    for _it in range(6):
        new_x = {}
        for nm in names:
            if nm in pcol:
                new_x[nm] = x_pos[nm]
                continue
            nb = nbrs[nm]
            if nb:
                new_x[nm] = 0.65 * (sum(x_pos[o] for o in nb) / len(nb)) + 0.35 * x_pos[nm]
            else:
                new_x[nm] = x_pos[nm]
        x_pos = new_x

    # Assign unique columns within each row while keeping symmetric pairs side-by-side
    by_row: dict[int, list[str]] = {}
    for nm, rv in row_raw.items():
        by_row.setdefault(rv, []).append(nm)
    col_raw = {}
    for rv, rdevs in sorted(by_row.items()):
        rdevs.sort(key=lambda nm: (x_pos[nm], nm))
        for ci, nm in enumerate(rdevs):
            col_raw[nm] = ci

    used_r = sorted(set(row_raw.values()))
    remap_r = {v: i for i, v in enumerate(used_r)}
    used_c = sorted(set(col_raw.values()))
    remap_c = {v: i for i, v in enumerate(used_c)}
    pl = Placement(
        row={d: remap_r[row_raw[d]] for d in names},
        col={d: remap_c[col_raw[d]] for d in names},
        info=infos,
        n_rows=len(used_r),
        n_cols=len(used_c),
        status="BARYCENTER",
        objective=0.0,
        solve_time=_time.time() - t0,
    )
    _choose_orientations(c, pl, st, groups, orient)
    pl.pairs = list(extra_pairs)
    pl.port_sides = dict((plan or {}).get("port_side") or {})
    for d in names:
        if requested_flip_v(orient, d) and infos[d].upper is not None:
            pl.flipV[d] = True
    if pose:
        from .pinplace import apply_pose
        apply_pose(pl, pose)
    return pl


def _place_single(c: Circuit, st: Structures | None = None, plan: dict | None = None, time_limit: float = 10.0,
                  seed: int = 0, use_symmetry: bool = True, use_rows: bool = True, workers: int = 4,
                  rail_costs: bool | None = None, axis_ctx: dict | None = None) -> Placement:
    """rail_costs: whether the CP-SAT rail costs (W_RAIL / W_GND) apply to rails that are rails only by the rail
    context (netlist.rail_context: a plan's `rails`, the supply-like detector; n2s.railpolicy, readability step s7);
    None = rail_place_costs(plan). Rails named as such always have them. axis_ctx: the two-terminal axis policy's
    context for analyze_devices (n2s.axispolicy.context; readability step s8), None = the round-2 rule."""
    st = st or recognize(c)
    if rail_costs is None:
        rail_costs = rail_place_costs(plan)
    orient = (plan or {}).get("orient") or {}
    infos, lvl = analyze_devices(c, orient, axis_ctx)
    pose = two_terminal_plan_pose(c, infos, plan)       # plan axis / first: before the rows are counted
    prow = {d: v for d, v in ((plan or {}).get("rows") or {}).items()
            if isinstance(v, int) and not isinstance(v, bool)}
    if pose:
        lvl = _pose_levels(c, infos, pose)              # the row count follows the posed parts' current flow
    names = [d.name for d in c.devices]
    extra_pairs = plan_pairs(plan, set(names))
    st = _with_plan_pairs(st, extra_pairs)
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
    groups_init, _ = symmetry_groups(st, c)
    pl_bary = _barycenter_placement(c, infos, lvl, R, st, groups_init, orient, extra_pairs, pose, plan)
    if n > 50:
        return pl_bary
    C = max(2, n)

    m = cp_model.CpModel()
    r = {d: m.NewIntVar(0, max(R - 1, pl_bary.n_rows - 1), f"r_{d}") for d in names}
    x = {d: m.NewIntVar(0, C - 1, f"x_{d}") for d in names}
    m.AddAllDifferent([r[d] * C + x[d] for d in names])
    if not use_symmetry:
        for d in names:
            m.AddHint(r[d], min(max(R - 1, pl_bary.n_rows - 1), pl_bary.row[d]))
            m.AddHint(x[d], min(C - 1, pl_bary.col[d]))
    cost = []

    W_ORDER, W_RAIL, W_STACK, W_SYM, W_HPWL, W_VSPAN, W_PORT, W_PLAN, W_WIDTH = 60, 12, 8, 40, 2, 3, 2, 6, 1
    W_GND = 6

    # current-flow ordering (soft, large weight -> robust to cycles)
    if use_rows:
        for net, tops in above.items():
            if is_ground(net) or is_supply(net):
                continue
            for t in tops:
                for b in below.get(net, []):
                    if t == b:
                        continue
                    if pose and (t in pose or b in pose) and t in prow and b in prow and prow[t] >= prow[b]:
                        continue            # a posed part whose plan rows put it the other way: the plan wins
                    s = m.NewIntVar(0, R, f"so_{t}_{b}")
                    m.Add(r[t] + 1 <= r[b] + s)
                    cost.append(W_ORDER * s)
        for nm, inf in infos.items():
            if inf.upper is not None and inf.vertical:
                # readability step s7 (spec C6): a rail of the rail context only (not named as such) costs nothing
                # when the plan has rows - the plan's own rows place its devices
                up_rail = is_supply(inf.upper) and (rail_costs or is_supply_by_name(inf.upper))
                lo_rail = is_ground(inf.lower) and (rail_costs or is_ground_by_name(inf.lower))
                if up_rail:
                    cost.append(W_RAIL * r[nm])
                if lo_rail and not up_rail:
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
    # plan port sides (readability step s4, spec C4a): the device of each port_side net nearest to the requested side
    # is pulled toward it (L: its column, R: width - column, T: its row, B: R - 1 - row), so the port glyph realize
    # puts beyond the device extent on that side needs a short tail
    from .portpolicy import params as port_params, side_requests
    pp_ = port_params(plan)[0] if plan else {"pull": 0, "free": 0}
    w_ps, free = pp_["pull"], int(pp_.get("free") or 0)
    for net, side in (side_requests(plan, nets) if w_ps else {}).items():
        ds = sorted(nets[net])
        gap = m.NewIntVar(0, max(C, R), f"psg_{net}")       # slots between the net's outermost device and the side
        ext = m.NewIntVar(0, max(C, R), f"ps_{net}")
        if side == "L":
            m.AddMinEquality(ext, [x[d] for d in ds])
            m.Add(gap == ext)
        elif side == "R":
            m.AddMaxEquality(ext, [x[d] for d in ds])
            m.Add(gap == width - ext)
        elif side == "T":
            m.AddMinEquality(ext, [r[d] for d in ds])
            m.Add(gap == ext)
        else:
            m.AddMaxEquality(ext, [r[d] for d in ds])
            m.Add(gap == (R - 1) - ext)
        if free > 0:                    # only the slots beyond `free` cost (a port tail within the cap is fine)
            over = m.NewIntVar(0, max(C, R), f"pso_{net}")
            m.Add(over >= gap - free)
            cost.append(w_ps * over)
        else:
            cost.append(w_ps * gap)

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
            # [a, op, b] (LLM plan, weight W_PLAN*2) or [a, op, b, w] (learned prior: w = integer weight)
            try:
                a, op, b = rel[:3]
                w_rel = int(rel[3]) if len(rel) > 3 else W_PLAN * 2
            except (TypeError, ValueError, IndexError):
                continue
            if w_rel <= 0:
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
            cost.append(w_rel * s)

    # plan (LLM): functional blocks stay compact; block centroids follow the signal-flow order
    if plan and plan.get("blocks"):
        W_BLOCK, W_BORDER = 3, 4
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
    is_large_sheet = 35 <= len(c.devices) <= 50
    solver.parameters.num_search_workers = 4 if (is_large_sheet and env.get("N2S_CPSAT_DET", "1") == "1") else int(env.get("N2S_CPSAT_WORKERS", workers))
    solver.parameters.random_seed = seed
    if env.get("N2S_CPSAT_DET", "1") == "1":
        det_tl = max(time_limit, 5.0) if is_large_sheet else time_limit
        solver.parameters.max_deterministic_time = det_tl
        solver.parameters.interleave_search = True
        solver.parameters.max_time_in_seconds = min(3.0 * det_tl, 8.0)
    else:
        solver.parameters.max_time_in_seconds = time_limit
    status = solver.Solve(m)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        if use_symmetry:   # symmetry over-constrained -> retry without hard symmetry (with conflict-free hint)
            return _place_single(c, st, plan, time_limit, seed, use_symmetry=False, use_rows=use_rows, workers=workers,
                                 rail_costs=rail_costs, axis_ctx=axis_ctx)
        return pl_bary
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
    _choose_orientations(c, pl, st, groups, orient)
    pl.pairs = list(extra_pairs)
    pl.port_sides = dict((plan or {}).get("port_side") or {})
    for d in names:
        if requested_flip_v(orient, d) and infos[d].upper is not None:
            pl.flipV[d] = True
    if pose:
        from .pinplace import apply_pose
        apply_pose(pl, pose)                            # horizontal parts with `first`: side fixed (realize keeps it)
    return pl


def _pose_levels(c: Circuit, infos: dict, pose: dict) -> dict:
    """Net levels (as analyze_devices' `lvl`, used for the row count) when a plan poses two-terminal parts: the
    current-flow edges of analyze_devices (channel devices, diodes, sources), with each posed part's drawn direction
    instead (a posed vertical part adds or redirects its edge, a posed horizontal one drops it). Without a pose the
    levels are analyze_devices' own (plans without axis / first count their rows as before)."""
    edges = []
    for d in c.devices:
        inf = infos[d.name]
        if d.name in pose:
            if inf.vertical and inf.upper is not None and inf.lower is not None:
                edges.append((inf.upper, inf.lower))
        elif inf.level_edge is True or (inf.level_edge is None and upper_lower(d) is not None):
            edges.append((inf.upper, inf.lower))       # (level_edge: the axis policy's own edges, readability s8)
    return _net_levels(c, edges)


def two_terminal_plan_pose(c: Circuit, infos: dict, plan: dict | None) -> dict:
    """The soft path's share of plan["axis"] / plan["first"] (readability step s2, spec C3; n2s.pinplace.
    two_terminal_pose, also used by pinned placement): sets vertical / upper / lower of the named two-terminal parts in
    `infos` (in place, before placement: vertical parts join the current-flow rows and stacks, and the row count
    follows) and returns what apply_pose sets after placement ({} for a plan without the keys: the engine default)."""
    p = plan or {}
    axis, first = p.get("axis"), p.get("first")
    axis = axis if isinstance(axis, dict) else {}
    first = first if isinstance(first, dict) else {}
    if not axis and not first:
        return {}
    from .pinplace import two_terminal_pose
    post, _unsupported, _ignored = two_terminal_pose(c, infos, axis, first)
    return post


def _choose_orientations(c: Circuit, pl: Placement, st: Structures, groups, orient=None):
    """Gate/base side: face the column centroid of the control net's other connections.
    Symmetric pairs are mirrored (both outward or both inward, whichever is cheaper).
    A gate side fixed by the plan (orient) is kept; its symmetric partner takes the mirrored side."""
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
        if is_ground(net) or is_supply(net):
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
    fixed = {}
    for dname, inf in pl.info.items():
        g = requested_gate(orient, dname)
        if g is not None and inf.flippable:
            fixed[dname] = g == "R"
    pl.fixed = set(fixed)
    paired = set()
    for grp in groups:
        for a, b in grp:
            if a not in pl.col or b not in pl.col:
                continue
            if a in fixed or b in fixed:            # the plan decides one side; the partner mirrors it
                fa = fixed[a] if a in fixed else not fixed[b]
                fb = fixed[b] if b in fixed else not fa
                pl.flipH[a], pl.flipH[b] = fa, fb
                paired.update((a, b))
                continue
            left, right = (a, b) if pl.col[a] < pl.col[b] else (b, a)
            out_cost = side_cost(left, False) + side_cost(right, True)    # gates outward
            in_cost = side_cost(left, True) + side_cost(right, False)     # gates inward
            if out_cost <= in_cost:
                pl.flipH[left], pl.flipH[right] = False, True
            else:
                pl.flipH[left], pl.flipH[right] = True, False
            paired.update((a, b))
    for dname, inf in pl.info.items():
        if dname in paired or not inf.flippable:
            continue
        if dname in fixed:
            pl.flipH[dname] = fixed[dname]
            continue
        pl.flipH[dname] = side_cost(dname, True) < side_cost(dname, False)


# ----------------------------------------------------------------------------- islands
def island_split(c: Circuit, label_nets=(), auto_bridges=True, no_auto=()):
    """Independent sub-circuits ('islands'), as human drawers separate them. Devices are connected
    through non-rail nets that are not drawn as labels. With auto_bridges, named input/bias/clock nets
    whose removal separates groups of >= 3 devices are drawn as labels (returned) and cut; nets in `no_auto`
    (a plan's wire_nets) are never cut automatically."""
    import networkx as nx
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
        cand = {n for n in c.nets() if classify_port(n) in ("in", "bias", "clk") and n not in cut} - set(no_auto)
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


def rail_place_costs(plan: dict | None) -> bool:
    """Whether the CP-SAT rail costs apply to rails of the rail context only (readability step s7, spec C6): not when
    the plan has rows (the rail costs pulled a plan's own rows apart in the spec's diagnosis)."""
    return not (plan or {}).get("rows")


def plan_islands(plan: dict | None) -> bool:
    """Whether `place` cuts the circuit into islands for this plan: plan["islands"] when it is a boolean, else True
    unless the plan has rows or cols (readability step s1, spec C1: an arrangement's label nets must not split it)."""
    p = plan or {}
    v = p.get("islands")
    if isinstance(v, bool):
        return v
    return not (p.get("rows") or p.get("cols"))


def place(c: Circuit, st: Structures | None = None, plan: dict | None = None, time_limit: float = 10.0,
          seed: int = 0, use_symmetry: bool = True, use_rows: bool = True, workers: int = 4,
          islands: bool | None = None) -> Placement:
    """Slot placement of `c`. islands: True = cut the circuit into islands at the plan's label nets and the automatic
    bridge nets (each island placed on its own, laid out left to right); False = one placement of every device;
    None (default) = plan_islands(plan). The result carries n_islands, islands_cut (the mode used) and auto_labels.

    Two-terminal parts the plan does not name (readability step s8, spec C7; n2s.axispolicy, plan key axis_policy):
    in a circuit of at least min_devices devices their nets are levelled through R / L chains for the first solve;
    then the bridge rule decides each non-rail part's axis and top net from that placement, and the placement is
    solved again with those decisions as the plan's axis / first. The second placement is kept only when its slot
    grid (rows x columns) is no larger than the first's: a re-solve that spreads the circuit over more slots keeps the
    first placement (record: kept_first). The result carries axis_policy (the record)."""
    from .axispolicy import bridge_decisions, context, describe, params as axis_params, pose_plan
    st = st or recognize(c)
    if abl("nosym"):
        use_symmetry = False
    if islands is None:
        islands = plan_islands(plan)
    if abl("noislands"):
        islands = False
    if abl("noblocks") and plan:
        plan = dict(plan, blocks=[], block_order=[])
    ctx = context(c, plan)
    pol, mode = axis_params(plan)
    rec = {"mode": mode, "applied": ctx is not None, "min_devices": (pol or {}).get("min_devices"),
           "levels": bool(ctx and ctx["settings"]["levels"]), "bridge": bool(ctx and ctx["settings"]["bridge"]),
           "supply_like": list((ctx or {}).get("supply_like") or []), "decisions": {}, "resolved": False,
           "kept_first": False}
    pl = _place_once(c, st, plan, time_limit, seed, use_symmetry, use_rows, workers, islands, ctx)
    if ctx is not None and ctx["settings"]["bridge"] and len(c.devices) <= 150:
        dec = bridge_decisions(c, pl, ctx["parts"])
        rec["decisions"] = describe(dec)
        if dec:
            pl2 = _place_once(c, st, pose_plan(c, plan, dec), time_limit, seed, use_symmetry, use_rows, workers,
                              islands, ctx)
            rec["grid"] = [pl.n_rows * pl.n_cols, pl2.n_rows * pl2.n_cols]
            if pl2.n_rows * pl2.n_cols <= pl.n_rows * pl.n_cols:
                pl = pl2
                rec["resolved"] = True
            else:                       # the re-solve spreads the circuit over more slots: the first placement stays
                rec["kept_first"] = True
    pl.axis_policy = rec
    return pl


def _partition_huge_islands(c: Circuit, parts: list[list[str]], auto: set[str], keep_wired: set[str],
                            max_island: int = 36) -> tuple[list[list[str]], set[str]]:
    """Split any island exceeding `max_island` devices into balanced connected modularity communities, adding cut nets
    to `auto` (`auto_labels`) so routing stays local and scalable up to 1,000+ devices."""
    if all(len(p_) <= 60 for p_ in parts):
        return parts, auto
    import networkx as nx
    by = {d.name: d for d in c.devices}
    new_parts: list[list[str]] = []
    for p_ in parts:
        if len(p_) <= 60:
            new_parts.append(p_)
            continue
        g = nx.Graph()
        g.add_nodes_from(p_)
        net_devs: dict[str, list[str]] = {}
        for dn in p_:
            for net in set(by[dn].pins.values()):
                if net and not (is_ground(net) or is_supply(net)):
                    net_devs.setdefault(net, []).append(dn)
        for net, ds in net_devs.items():
            if 2 <= len(ds) <= 40:
                w = 1.0 / (len(ds) - 1)
                for i, u in enumerate(ds):
                    for v in ds[i + 1:]:
                        if g.has_edge(u, v):
                            g[u][v]["weight"] += w
                        else:
                            g.add_edge(u, v, weight=w)
        comms = [sorted(cm) for cm in nx.algorithms.community.greedy_modularity_communities(g, weight="weight")]
        chunks: list[list[str]] = []
        buf: list[str] = []
        for cm in sorted(comms, key=lambda x: (-len(x), x[0])):
            for start in range(0, len(cm), max_island):
                sl = cm[start:start + max_island]
                if len(buf) + len(sl) <= max_island:
                    buf.extend(sl)
                else:
                    if buf:
                        chunks.append(sorted(buf))
                    buf = list(sl)
        if buf:
            chunks.append(sorted(buf))
        new_parts.extend(chunks)
    # Any non-rail net spanning >= 2 chunks becomes an auto_label unless explicitly in plan["wire_nets"]
    where = {dn: idx for idx, ch in enumerate(new_parts) for dn in ch}
    explicit_wire = set(keep_wired)
    by_net_chunks: dict[str, set[int]] = {}
    for d in c.devices:
        ci = where.get(d.name)
        if ci is None:
            continue
        for net in set(d.pins.values()):
            if net and not (is_ground(net) or is_supply(net)):
                by_net_chunks.setdefault(net, set()).add(ci)
    new_auto = set(auto) | {
        net for net, cis in by_net_chunks.items()
        if len(cis) >= 2 and (net not in explicit_wire or len(cis) >= 3)
    }
    return new_parts, new_auto


def _place_once(c: Circuit, st: Structures, plan: dict | None, time_limit: float, seed: int, use_symmetry: bool,
                use_rows: bool, workers: int, islands: bool, axis_ctx: dict | None) -> Placement:
    """One placement of `c` (place: islands decided, ablations applied)."""
    label_nets = set((plan or {}).get("label_nets") or [])
    # nets the plan wants drawn as one wire tree, or with a port glyph on a given side, are never auto-labelled
    keep_wired = (set((plan or {}).get("wire_nets") or []) | set((plan or {}).get("port_side") or {})) - label_nets
    parts, auto = island_split(c, label_nets, no_auto=keep_wired) if islands else ([[d.name for d in c.devices]], set())
    if (islands or len(c.devices) > 150) and len(c.devices) > 60:
        explicit_only = set((plan or {}).get("wire_nets") or []) - label_nets
        parts, auto = _partition_huge_islands(c, parts, auto, explicit_only)
    rail_costs = rail_place_costs(plan)     # the whole plan's rows decide, also for an island without rows
    if len(parts) <= 1:
        pl = _place_single(c, st, plan, time_limit, seed, use_symmetry, use_rows, workers, rail_costs=rail_costs,
                           axis_ctx=axis_ctx)
        pl.auto_labels = set()
        pl.n_islands = 1
        pl.islands_cut = bool(islands)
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
    merged = Placement(row={}, col={}, info={}, n_rows=0, n_cols=0, status="ISLANDS", objective=0.0, solve_time=0.0,
                       port_sides=dict((plan or {}).get("port_side") or {}))
    merged.pin_align = bool((plan or {}).get("pin_align", False))
    huge_total = len(c.devices) > 150
    tile_2d = len(parts) > 6 and len(c.devices) > 80
    tiles_per_band = max(3, int(math.ceil(math.sqrt(len(parts))))) if tile_2d else len(parts)
    off_c = 0
    off_r = 0
    band_h = 0
    for idx_p, p_ in enumerate(parts):
        if tile_2d and idx_p > 0 and idx_p % tiles_per_band == 0:
            off_r += band_h + 1
            off_c = 0
            band_h = 0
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
        if (huge_total and len(p_) > 24) or len(c.devices) >= 250:
            # Fast Spectral-Barycenter directly on modularity/island tiles of >=250-device flat arrays
            infos_k, lvl_k = analyze_devices(sub, axis_ctx=axis_ctx)
            groups_k, _ = symmetry_groups(st_k, sub)
            orient_k = (plan_k or {}).get("orient") or {}
            pk = _barycenter_placement(sub, infos_k, lvl_k, max(2, min(6, len(p_))), st_k, groups_k, orient_k, [], {}, plan_k)
        else:
            min_tl = 0.4 if huge_total else 2.0
            tl = max(min_tl, time_limit * len(p_) / max(1, len(c.devices)))
            pk = _place_single(sub, st_k, plan_k, tl, seed, use_symmetry, use_rows, workers, rail_costs=rail_costs,
                               axis_ctx=axis_ctx)
        for d in p_:
            merged.row[d] = pk.row[d] + off_r
            merged.col[d] = pk.col[d] + off_c
            merged.flipH[d] = pk.flipH.get(d, False)
            merged.flipV[d] = pk.flipV.get(d, False)
            merged.info[d] = pk.info[d]
        merged.fixed |= pk.fixed
        merged.pairs += pk.pairs
        off_c += pk.n_cols + (1 if tile_2d else 0)
        band_h = max(band_h, pk.n_rows)
        merged.n_cols = max(merged.n_cols, off_c)
        merged.n_rows = max(merged.n_rows, off_r + band_h)
        merged.solve_time += pk.solve_time
        merged.objective += pk.objective
    merged.auto_labels = auto
    merged.n_islands = len(parts)
    merged.islands_cut = True
    return merged
