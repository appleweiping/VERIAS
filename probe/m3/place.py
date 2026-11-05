"""Block-wise placement: leaf CP-SAT, LeafCache, composition, orientation, route-only moves, compose-only proxy.
Port target: `n2s/place.py` (WP-P).  METHOD_V3 §2.3 (`Pool.add`), §2.8 (composition), §3.1 M2-M7, M10.

Leaf model = the I6 review-2 / method-B CP-SAT model (`common_I6r.solve_model`, `b_place.solve_g`) with:
  - global rows (method B): every leaf is solved on the WHOLE circuit's row levels (`analyze_devices(c)`: rail rows
    and current-flow levels), so compose can align rows across blocks by current-flow level (PORT 5);
  - the M7 split: hard symmetry only for the PairSet's hard pairs (r_a = r_b, x_a + x_b = A, x_a != x_b), a W_SYM
    term for soft pairs and for tails on the axis; one axis per (group, leaf);
  - PORT 3, the I6 feasibility lemma (I6 §4.10.1-4.10.4): C >= n, slack domains that contain the maximal violation,
    the constructive witness W as a hint; UNKNOWN -> retry at 4x budget -> return W as status 'CONSTRUCTIVE';
    INFEASIBLE raises PlacementBug; symmetry-preserving column compaction;
  - satellite precedences (heavy soft, weight 50: method B's ordered satellite merge) and the `col_mode='level'`
    soft column precedence (weight W_LVL = one unit of the per-net wirelength term);
  - PORT 1: the model is built in canonical device order; deterministic search (N2S_CPSAT_WORKERS workers,
    deterministic time, interleaved search) and no wall-clock cap that can bind (I5 §5.4.4, ACCEPTANCE K8).
PORT 4 (gate-side heuristic): `orient` = round-2 `place._choose_orientations` on the composed placement; the HPWL flip
local search (`realize._optimize_flips`) is never called by the probe engine (see drawing.py).
"""
from __future__ import annotations

import copy
import hashlib
import os
import time
from collections import defaultdict
from dataclasses import dataclass, field

from ortools.sat.python import cp_model

W_ORDER, W_RAIL, W_STACK, W_SYM, W_HPWL, W_VSPAN, W_PORT, W_WIDTH, W_GND, W_PREC = 60, 12, 8, 40, 2, 3, 2, 1, 6, 50
W_LVL = 4            # = int(W_HPWL * 2 * 1): one unit of the leaf's per-net wirelength term (fixed, never tuned)
FLAT_BUDGET = 10.0   # det-s of the flat (M2 / C_flat8) model, as round 2
WALL_CAP_S = 3600.0  # safety only; never binds at the leaf budgets (determinism under load)


class PlacementBug(RuntimeError):
    pass


def leaf_budget(n_b: int) -> float:
    return max(0.3, 0.05 * n_b)


# --------------------------------------------------------------------------------------------- leaf spec / result
@dataclass(frozen=True)
class LeafSpec:
    members: tuple                    # canonical order
    hard: tuple = ()                  # ((a, b), ...) hard pairs inside the leaf
    soft: tuple = ()                  # soft pairs inside the leaf
    groups: tuple = ()                # axis groups: tuple of tuples of pairs (hard and soft mixed)
    selfs: tuple = ()                 # ((group index, device), ...) tails on the axis (soft)
    prec: tuple = ()                  # ((left devices, right devices), ...) satellite precedences (soft, heavy)
    col_mode: str = "free"
    levels: tuple = ()                # ((device, level), ...) for col_mode 'level'
    seed: int = 0
    budget: float = 0.3
    noorder: bool = False             # M4a
    norailrow: bool = False           # M4b
    # round 5: a complementary pair sharing drain and gate (a CMOS inverter) is stacked in one column even when its
    # output net has further devices on it (the plain stack term needs exactly one device above and one below)
    inv_cols: bool = field(default=False, repr=False)
    # round 6: a device alone on one side of a net is stacked in one column with its ONLY same-kind series partner on
    # the other side (an input transistor above its latch transistor, even with reset switches on the same node)
    series_cols: bool = field(default=False, repr=False)
    # round 7: a cross-coupled pair (each gate on the other's drain / source node) of an axis group is pulled towards
    # the axis (the latch of a comparator / sense amplifier drawn innermost, its cross wires short)
    xc_inner: bool = field(default=False, repr=False)
    # round 7: split transistors (two MOS of one kind in series through a node nothing else touches, one gate net:
    # ALIGN's Mx / Mxs) inside the leaf, as (upper, lower): drawn as one stack (same column, adjacent rows)
    splits: tuple = field(default=(), repr=False)
    # round 7: the leaf model sees the circuit's rails as the role map declares them (a topology supply such as the
    # wireline circuits' vps is a rail: top-row pull, no wire length), not by name only
    rail_aware: bool = field(default=False, repr=False)
    # round 7 (cmp-place A): nets of the leaf that the drawing shows by name labels only (the intent's label nets:
    # clock / phase nets) - they pull no devices together (no wire-length / vertical-span term)
    free_nets: tuple = field(default=(), repr=False)
    # round 7 (cmp-place B): ((device, half), ...) - the two-colouring of the paired members into the halves of their
    # differential path (n2s.intent.axis_halves, half 0 = the left port's half); solve_leaf keeps each pair's half-0
    # member on one side when that costs nothing
    halves: tuple = field(default=(), repr=False)
    # round 7 (R4): an inverter-like column (inverter_columns) inside the leaf: its MOS right above / below the middle
    # node in one column, as ((up, lo), ...), and each feedback element from the input to the middle node left of the
    # column in a row between its halves, as ((element, up, lo), ...)
    columns: tuple = field(default=(), repr=False)
    feedback: tuple = field(default=(), repr=False)
    # round 7 (R4): a load from a rail to the column's middle node right of the column (the output side, opposite the
    # input elements), as ((load, up, lo), ...)
    loads: tuple = field(default=(), repr=False)
    # round 7 (R4, flag biastee): a bias-tee resistor towards the top (or bottom) row, as ((resistor, 'top'), ...)
    tees: tuple = field(default=(), repr=False)
    # round 7 (rf R2, flag stagerow): one stage, one row - ((a, c), ...) members of two same-kind mirror pairs whose
    # drains sit on the same two differential nodes are drawn in one row (W_SYM per row apart)
    rowties: tuple = field(default=(), repr=False)
    # round 7 (rf R4, flag quad): commutating quads inside the leaf as ((P1, P2, main group index), ...): the two
    # source-coupled pairs are drawn side by side, each on its own side of the main axis (never interleaved)
    quads: tuple = field(default=(), repr=False)
    # round 7 (rungs): ((upper, lower), ...) - a member of a rung's source pair whose channel ends on the rung's nodes
    # and one whose channel starts there: a row is kept free between the two for the rung (place_rungs draws it
    # there; soft, W_ORDER per missing row)
    rung_gaps: tuple = field(default=(), repr=False)

    def key(self, cid: str) -> str:
        extra = (("inv_cols",) if self.inv_cols else ()) + (("series_cols",) if self.series_cols else ()) + \
                (("xc_inner",) if self.xc_inner else ()) + ((("splits",) + self.splits) if self.splits else ()) + \
                (("rail_aware",) if self.rail_aware else ()) + \
                ((("free_nets",) + self.free_nets) if self.free_nets else ()) + \
                ((("halves",) + self.halves) if self.halves else ()) + \
                ((("columns",) + self.columns + ("feedback",) + self.feedback + ("loads",) + self.loads)
                 if self.columns or self.feedback or self.loads else ()) + \
                ((("tees",) + self.tees) if self.tees else ())
        if self.rowties:                      # round 7 (rf): only when set, so every other key is unchanged
            extra = extra + (("rowties",) + self.rowties,)
        if self.quads:
            extra = extra + (("quads",) + self.quads,)
        if self.rung_gaps:                    # round 7 (rungs): only when set
            extra = extra + (("rung_gaps",) + self.rung_gaps,)
        return hashlib.sha256(repr((cid, self) + extra).encode()).hexdigest()[:20]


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

    def copy(self):
        return Leaf(dict(self.row), dict(self.col), self.w, self.status, self.det, self.wall, self.n_solves,
                    self.objective, self.budget_exhausted, self.spec_key)


# --------------------------------------------------------------------------------------------- the leaf model
def _solver_params(solver, seed, budget):
    solver.parameters.num_search_workers = int(os.environ.get("N2S_CPSAT_WORKERS", "2"))
    solver.parameters.random_seed = seed
    solver.parameters.max_deterministic_time = budget
    solver.parameters.interleave_search = True
    solver.parameters.max_time_in_seconds = WALL_CAP_S


def witness(spec: LeafSpec):
    """Constructive witness W of the feasibility lemma: every device on row 0; hard pair j at columns (j, n-1-j)
    (every hard axis is n-1), all other devices fill the middle in canonical order."""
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


def split_stacks(ctx) -> tuple:
    """Round 7: ((upper, lower), ...) - two MOS of one kind in series through a non-rail node whose only non-bulk
    terminals are the lower pin of one and the upper pin of the other (flow analysis), with the same gate net: one
    transistor split in two (ALIGN's Mx / Mxs; chains give consecutive pairs). Cached on the context."""
    got = getattr(ctx, "_split_stacks", None)
    if got is not None:
        return got
    from n2s.netlist import is_ground_r3 as is_ground, is_supply
    terms = defaultdict(list)
    for d in ctx.c.devices:
        for role, net in d.pins.items():
            if role != "b":
                terms[net].append((d.name, role))
    out = []
    for net, ts in sorted(terms.items()):
        if len(ts) != 2 or is_ground(net) or is_supply(net):
            continue
        (a, _), (b, _) = ts
        da, db = ctx.by.get(a), ctx.by.get(b)
        if da is None or db is None or a == b or da.kind not in ("nmos", "pmos") or da.kind != db.kind:
            continue
        if da.pins.get("g") is None or da.pins.get("g") != db.pins.get("g"):
            continue
        ia, ib = ctx.infos.get(a), ctx.infos.get(b)
        if ia is None or ib is None or not (ia.vertical and ib.vertical):
            continue
        if ia.lower == net and ib.upper == net:
            out.append((a, b))
        elif ib.lower == net and ia.upper == net:
            out.append((b, a))
    got = tuple(sorted(out))
    try:
        ctx._split_stacks = got
    except Exception:  # noqa: BLE001 - a frozen context just recomputes
        pass
    return got


def inverter_columns(ctx) -> tuple:
    """Round 7 (R4, flag invcolumn; official wireline TIA / adder / single-to-differential converter): an inverter-like
    column - one series column of vertical devices from a supply to a ground whose input drives gates in both halves -
    is drawn mirror-symmetric about a horizontal line through its input and its middle node. Returns
    ((X, up, lo, chain, inp, feedback, loads), ...):
      X         the middle node: a non-rail net with exactly one MOS right above it (`up`, its lower net is X) and one
                right below it (`lo`); other devices on X (a load from a rail, a feedback element) are allowed
      chain     the column top to bottom: from `up` through private series nodes (two non-bulk terminals) to a supply,
                from `lo` likewise to a ground
      inp       the one input port (a signal input by name when several qualify; never a bias / clock / output name)
                that reaches a gate above X and a gate below X, directly or through one two-terminal element per half,
                and carries only gate and two-terminal pins (no MOS channel: switched-capacitor inputs are excluded)
      feedback  the two-terminal devices between inp and X (the TIA's R0)
      loads     the two-terminal devices between a rail and X, in parallel with one half (the adder's R2)
    Cached on the context."""
    got = getattr(ctx, "_inv_columns", None)
    if got is not None:
        return got
    from n2s.netlist import is_ground_r3 as is_ground, is_supply
    from n2s.recognize_legacy import classify_port
    c, infos, by = ctx.c, ctx.infos, ctx.by
    two = ("res", "cap", "ind")
    mos = ("nmos", "pmos")
    ports = [p.name for p in (getattr(c.interface, "ports", None) or [])]
    sup = set(ctx.rm.supply)
    gnd = set(ctx.rm.ground)

    def is_sup(n):
        return n in sup or is_supply(n)

    def is_gnd(n):
        return n in gnd or is_ground(n)
    terms = defaultdict(list)
    for d in c.devices:
        for role, net in d.pins.items():
            if role != "b":
                terms[net].append((d.name, role))

    def vert(d):
        i = infos.get(d)
        return i is not None and i.vertical and i.upper is not None and i.lower is not None

    def walk(start, up):
        out, cur = [], start
        while True:
            out.append(cur)
            n = infos[cur].upper if up else infos[cur].lower
            if is_sup(n) if up else is_gnd(n):
                return out
            if is_sup(n) or is_gnd(n):
                return None
            nxt = [e for e, _ in terms[n] if e != cur and vert(e) and (infos[e].lower if up else infos[e].upper) == n]
            if len(terms[n]) != 2 or len(nxt) != 1 or nxt[0] in out:
                return None
            cur = nxt[0]

    def reach(n):
        """gate nets reached from net n: n itself and the far end of every two-terminal device on it"""
        out = {n}
        for e, role in terms[n]:
            if by[e].kind in two:
                out |= {m for r, m in by[e].pins.items() if r != role}
        return out
    res = []
    for X in sorted(terms):
        if is_sup(X) or is_gnd(X):
            continue
        ups = [d for d, _ in terms[X] if vert(d) and infos[d].lower == X and by[d].kind in mos]
        los = [d for d, _ in terms[X] if vert(d) and infos[d].upper == X and by[d].kind in mos]
        if len(ups) != 1 or len(los) != 1 or ups[0] == los[0]:
            continue
        cu, cl = walk(ups[0], True), walk(los[0], False)
        if cu is None or cl is None:
            continue
        g_up = {by[d].pins.get("g") for d in cu if by[d].kind in mos}
        g_lo = {by[d].pins.get("g") for d in cl if by[d].kind in mos}
        cands = [p for p in ports if p != X and not (is_sup(p) or is_gnd(p))
                 and classify_port(p) not in ("bias", "clk", "out")
                 and reach(p) & g_up and reach(p) & g_lo
                 and not any(by[e].kind in mos and role != "g" for e, role in terms[p])]
        named = [p for p in cands if classify_port(p) == "in"]
        pick = named if len(named) == 1 else cands
        if len(pick) != 1:
            continue
        inp = pick[0]
        fb = tuple(sorted(e for e, _ in terms[inp] if by[e].kind in two and X in by[e].pins.values()))
        loads = tuple(sorted(e for e, _ in terms[X] if by[e].kind in two
                             and any(is_sup(m) or is_gnd(m) for m in by[e].pins.values())))
        res.append((X, ups[0], los[0], tuple(cu[::-1] + cl), inp, fb, loads))
    got = tuple(res)
    try:
        ctx._inv_columns = got
    except Exception:  # noqa: BLE001 - a frozen context just recomputes
        pass
    return got


def bias_tees(ctx) -> dict:
    """Round 7 (R4 part c, flag biastee; official adder / single-to-differential converter): {resistor: (where, port)}
    - a resistor from a bias port (by name) to a gate node of an inverter-like column (inverter_columns) that also
    carries a capacitor from the column's input port: an AC-coupled gate biased through a resistor. The designers draw
    the resistor vertical with the bias pin at the drawing's edge: 'bottom' when every column gate on the node lies below
    the middle node, else 'top' (gates above it, or on both sides). Cached on the context."""
    got = getattr(ctx, "_bias_tees", None)
    if got is not None:
        return got
    from n2s.recognize_legacy import classify_port
    ports = {p.name for p in (getattr(ctx.c.interface, "ports", None) or [])}
    out = {}
    for X, up, lo, chain, inp, fb, loads in inverter_columns(ctx):
        below = set(chain[chain.index(up) + 1:])
        for d in ctx.c.devices:
            if d.kind != "res" or sorted(d.pins) != ["n", "p"] or d.name in out:
                continue
            for bias, node in ((d.pins["p"], d.pins["n"]), (d.pins["n"], d.pins["p"])):
                if bias not in ports or classify_port(bias) != "bias" or node == bias:
                    continue
                gated = {e.name for e in ctx.c.devices if e.kind in ("nmos", "pmos") and e.pins.get("g") == node}
                coupled = any(e.kind == "cap" and node in e.pins.values() and inp in e.pins.values()
                              for e in ctx.c.devices)
                if not (gated & set(chain)) or not coupled:
                    continue
                out[d.name] = ("bottom" if gated & set(chain) <= below else "top", bias)
                break
    try:
        ctx._bias_tees = out
    except Exception:  # noqa: BLE001 - a frozen context just recomputes
        pass
    return out


def apply_bias_tees(ctx) -> dict:
    """Round 7 (R4 part c): every bias-tee resistor is drawn vertical, its bias pin at the top (or bottom) end -
    ctx.infos gets upper / lower accordingly (n2s.place.DevInfo; the leaf, orientation and realize read it).
    Returns bias_tees(ctx)."""
    from n2s.place import DevInfo
    tees = bias_tees(ctx)
    for t, (where, bias) in tees.items():
        d = ctx.by[t]
        node = d.pins["n"] if d.pins["p"] == bias else d.pins["p"]
        up, lo = (bias, node) if where == "top" else (node, bias)
        ctx.infos[t] = DevInfo(t, d.kind, up, lo, True)
    return tees


def cross_coupled(da, db) -> bool:
    """Two MOS whose gates sit on each other's drain / source node (not a rail): a latch pair."""
    from n2s.netlist import is_ground_r3 as is_ground, is_supply
    if da.kind not in ("nmos", "pmos") or db.kind not in ("nmos", "pmos"):
        return False

    def on(g, dev):
        return g is not None and not (is_ground(g) or is_supply(g)) and g in (dev.pins.get("d"), dev.pins.get("s"))
    return on(da.pins.get("g"), db) and on(db.pins.get("g"), da)


def no_inverter_half(devs, rails=()) -> set:
    """Round 7 (generality, NSX layout diagnosis cause 2): names of the MOS that are never half of a CMOS inverter
    column (spec.inv_cols): a channel-free MOS (drain = source: a MOS capacitor or a charge-injection / matching
    dummy carries no channel current) and the members of a transmission gate (an nmos and a pmos whose channel nets
    are the same two non-rail nets). Without it the column term paired the halves of two different transmission gates
    on their shared node, and a gate's dummies with its switches."""
    from n2s.netlist import is_ground_r3 as is_ground, is_supply
    rails = set(rails)
    out, chan = set(), {}
    for d in devs:
        if d.kind not in ("nmos", "pmos"):
            continue
        dn, sn = d.pins.get("d"), d.pins.get("s")
        if dn == sn:
            out.add(d.name)
            continue
        if any(n in rails or is_ground(n) or is_supply(n) for n in (dn, sn)):
            continue
        chan.setdefault(frozenset((dn, sn)), {}).setdefault(d.kind, []).append(d.name)
    for k in chan.values():
        if "nmos" in k and "pmos" in k:
            out.update(k["nmos"] + k["pmos"])
    return out


def _build(ctx, spec: LeafSpec, R):
    infos = ctx.infos
    names = list(spec.members)
    by = ctx.by
    from n2s.netlist import is_ground_r3 as is_ground, is_supply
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
            if is_ground(net) or is_supply(net):
                continue
            for t in above[net]:
                for b in below.get(net, []):
                    if t != b:
                        s = m.NewIntVar(0, R, "")
                        m.Add(r[t] + 1 <= r[b] + s)
                        cost.append(W_ORDER * s)
    if not spec.norailrow:
        for nm in names:
            inf = infos[nm]
            if inf.upper is not None and inf.vertical:
                if is_supply(inf.upper):
                    cost.append(W_RAIL * r[nm])
                if is_ground(inf.lower) and not is_supply(inf.upper):
                    dv = m.NewIntVar(0, R, "")
                    m.Add(dv == (R - 1) - r[nm])
                    cost.append(W_GND * dv)
    nocol = no_inverter_half(by.values(), getattr(ctx.rm, "rails", ()) or ()) if spec.inv_cols else set()
    for net in sorted(above):
        bots = below.get(net, [])
        tops = above[net]
        if len(tops) == 1 and len(bots) == 1 and not (is_ground(net) or is_supply(net)):
            t, b = tops[0], bots[0]
            dx = m.NewIntVar(0, C, "")
            m.AddAbsEquality(dx, x[t] - x[b])
            cost.append(W_STACK * dx)
        elif spec.series_cols and not (is_ground(net) or is_supply(net)) and \
                any(len(one) == 1 and sum(by[d].kind == by[one[0]].kind for d in many) == 1
                    for one, many in ((tops, bots), (bots, tops))):
            for one, many in ((tops, bots), (bots, tops)):
                if len(one) != 1:
                    continue
                same = [d for d in many if by[d].kind == by[one[0]].kind and d != one[0]]
                if len(same) == 1:
                    dx = m.NewIntVar(0, C, "")
                    m.AddAbsEquality(dx, x[one[0]] - x[same[0]])
                    cost.append(W_STACK * dx)
            if spec.inv_cols:
                for t in tops:
                    for b in bots:
                        dt, db = by[t], by[b]
                        if t in nocol or b in nocol:
                            continue
                        if ({dt.kind, db.kind} == {"nmos", "pmos"} and dt.pins.get("g") == db.pins.get("g")
                                and net in (dt.pins.get("d"), dt.pins.get("s"))
                                and net in (db.pins.get("d"), db.pins.get("s"))):
                            dx = m.NewIntVar(0, C, "")
                            m.AddAbsEquality(dx, x[t] - x[b])
                            cost.append(W_STACK * dx)
        elif spec.inv_cols and not (is_ground(net) or is_supply(net)):
            for t in tops:
                for b in bots:
                    dt, db = by[t], by[b]
                    if t in nocol or b in nocol:
                        continue
                    if ({dt.kind, db.kind} == {"nmos", "pmos"} and dt.pins.get("g") == db.pins.get("g")
                            and net in (dt.pins.get("d"), dt.pins.get("s")) and net in (db.pins.get("d"), db.pins.get("s"))):
                        dx = m.NewIntVar(0, C, "")
                        m.AddAbsEquality(dx, x[t] - x[b])
                        cost.append(W_STACK * dx)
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
                cost.append(W_SYM * dr)
                cost.append(W_SYM * ds)
    for u, lo in spec.columns:                # round 7 (R4): an inverter-like column's two halves in one column
        if u in x and lo in x:
            dxc = m.NewIntVar(0, C, "")
            m.AddAbsEquality(dxc, x[u] - x[lo])
            cost.append(W_STACK * dxc)
    for f, u, lo in spec.feedback:            # round 7 (R4): a feedback element left of its column, between its halves
        if f in x and u in x and lo in x:
            for d in (u, lo):
                s = m.NewIntVar(0, C + 1, "")
                m.Add(x[f] + 1 <= x[d] + s)
                cost.append(W_PREC * s)
            s1, s2 = m.NewIntVar(0, R, ""), m.NewIntVar(0, R, "")
            m.Add(r[u] + 1 <= r[f] + s1)
            m.Add(r[f] + 1 <= r[lo] + s2)
            cost.append(W_ORDER * (s1 + s2))
    for ld, u, lo in spec.loads:              # round 7 (R4): a parallel load right of its column (the output side)
        if ld in x and u in x and lo in x:
            for d in (u, lo):
                s = m.NewIntVar(0, C + 1, "")
                m.Add(x[d] + 1 <= x[ld] + s)
                cost.append(W_PREC * s)
    for t, where in spec.tees:                # round 7 (R4, biastee): a bias-tee resistor towards its pin's edge row
        if t in r:
            if where == "top":
                cost.append(W_RAIL * r[t])
            else:
                dv = m.NewIntVar(0, R, "")
                m.Add(dv == (R - 1) - r[t])
                cost.append(W_RAIL * dv)
    for u, lo in spec.splits:                 # round 7: a split transistor is one stack (column, adjacent rows)
        if u in x and lo in x:
            dr = m.NewIntVar(0, R, "")
            m.AddAbsEquality(dr, r[lo] - r[u] - 1)
            dxs = m.NewIntVar(0, C, "")
            m.AddAbsEquality(dxs, x[u] - x[lo])
            cost.append(W_SYM * dr)
            cost.append(W_SYM * dxs)
    for t, b in spec.rung_gaps:               # round 7 (rungs): a free row between for the rung (soft, W_ORDER)
        if t in r and b in r:
            s = m.NewIntVar(0, R + 1, "")
            m.Add(r[t] + 2 <= r[b] + s)
            cost.append(W_ORDER * s)
    for a, c2 in spec.rowties:                # round 7 (rf R2): one stage, one row (soft, W_SYM per row apart)
        if a in r and c2 in r:
            dr = m.NewIntVar(0, R, "")
            m.AddAbsEquality(dr, r[a] - r[c2])
            cost.append(W_SYM * dr)
    for p1, p2, g0 in spec.quads:             # round 7 (rf R4): the quad's pairs side by side about the main axis
        A0 = axes.get(g0)
        if A0 is None or not all(d in x for d in p1 + p2):
            continue
        left = m.NewBoolVar("")               # P1 left of the main axis (then P2, its mirror image, right)
        for mine in (p1, p2):
            lit = left if mine is p1 else left.Not()
            for d in mine:                    # 2x <= A0 - 1 on its side, 2x >= A0 + 1 on the other (soft)
                s1 = m.NewIntVar(0, 4 * C, "")
                m.Add(2 * x[d] + 1 <= A0 + s1).OnlyEnforceIf(lit)
                m.Add(2 * x[d] >= A0 + 1 - s1).OnlyEnforceIf(lit.Not())
                cost.append(W_SYM * s1)
    if spec.xc_inner:
        for grp in spec.groups:
            for a, b in grp:
                if cross_coupled(by[a], by[b]):
                    dd = m.NewIntVar(0, C, "")
                    m.AddAbsEquality(dd, x[a] - x[b])
                    cost.append(W_STACK * dd)
                    # the two orders of a cross-coupled pair cost the same wire length (each member touches both
                    # nodes); designers put each member on the side of its own drain node: a light pull towards the
                    # other devices whose drain / source is on that node decides the tie
                    for u in (a, b):
                        dn = by[u].pins.get("d")
                        if dn is None or is_ground(dn) or is_supply(dn):
                            continue
                        for v in names:
                            if v not in (a, b) and dn in (by[v].pins.get("d"), by[v].pins.get("s")):
                                t = m.NewIntVar(0, C, "")
                                m.AddAbsEquality(t, x[u] - x[v])
                                cost.append(t)
    for gi, d in spec.selfs:
        if gi in axes and d in x:
            dv = m.NewIntVar(0, 4 * C, "")
            m.AddAbsEquality(dv, 2 * x[d] - axes[gi])
            cost.append(W_SYM * dv)
    nets = defaultdict(set)
    for d in names:
        for role, net in by[d].pins.items():
            if is_ground(net) or is_supply(net):
                continue
            nets[net].add(d)
    free = set(spec.free_nets)            # round 7 (cmp-place A): label-only nets carry no wire length
    for net in sorted(nets):
        if net in free:
            continue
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
        cost.append(int(W_HPWL * 2 * w) * (hi - lo))
        cost.append(W_VSPAN * (rhi - rlo))
    width = m.NewIntVar(0, C - 1, "width")
    for d in names:
        m.Add(width >= x[d])
    cost.append(W_WIDTH * 3 * width)
    paired = {d for g in spec.groups for p in g for d in p}
    st = ctx.st
    for d in names:
        nets_d = set(by[d].pins.values())
        if any(nn in st.ports_in for nn in nets_d) and d not in paired:
            cost.append(W_PORT * x[d])
        if any(nn in st.ports_out for nn in nets_d):
            dvx = m.NewIntVar(0, C, "")
            m.Add(dvx == width - x[d])
            cost.append(W_PORT * dvx)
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
    m._n2s_cost = cost                    # round 7 (cmp-place B): the cost terms, for the halves re-solve
    return m, r, x


def _compact(row, col, spec: LeafSpec):
    """Symmetry-preserving column compaction (I6 §4.10.4): an empty column inside the span of a hard axis group is
    removed only together with its mirror column(s); every hard pair keeps a common axis."""
    hard_groups = []
    hard = {tuple(sorted(p)) for p in spec.hard}
    for grp in spec.groups:
        hp = [p for p in grp if tuple(sorted(p)) in hard]
        if hp:
            hard_groups.append(hp)
    cols = dict(col)
    while True:
        used = set(cols.values())
        if not used:
            break
        mx = max(used)
        empty = [c for c in range(mx + 1) if c not in used]
        removed = False
        for c0 in empty:
            rm = {c0}
            ok = True
            frontier = [c0]
            while frontier and ok:
                c = frontier.pop()
                for hp in hard_groups:
                    A = cols[hp[0][0]] + cols[hp[0][1]]
                    lo = min(min(cols[a], cols[b]) for a, b in hp)
                    hi = max(max(cols[a], cols[b]) for a, b in hp)
                    if lo < c < hi:
                        mc = A - c
                        if mc in used:
                            ok = False
                            break
                        if mc not in rm:
                            rm.add(mc)
                            frontier.append(mc)
            if not ok:
                continue
            for d in cols:
                cols[d] -= sum(1 for c in rm if c < cols[d])
            removed = True
            break
        if not removed:
            break
    # final check (lemma): every hard pair of a group keeps one axis
    for hp in hard_groups:
        if len({cols[a] + cols[b] for a, b in hp}) > 1:
            return dict(col)
    return cols


def half_pairs(spec: LeafSpec) -> list:
    """Round 7 (cmp-place B): [(half-0 member, half-1 member), ...] for the leaf's grouped pairs whose two members lie
    in different halves of `spec.halves`."""
    hv = dict(spec.halves)
    out = []
    for grp in spec.groups:
        for a, b in grp:
            if a in hv and b in hv and hv[a] != hv[b]:
                out.append((a, b) if hv[a] == 0 else (b, a))
    return out


def halves_mixed(col: dict, hp) -> bool:
    """Round 7 (cmp-place B): True when the half-0 members of the pairs `hp` are not all on one side of their
    partners (a pair drawn in one column says nothing)."""
    sides = {col[h0] < col[h1] for h0, h1 in hp if h0 in col and h1 in col and col[h0] != col[h1]}
    return len(sides) > 1


def half_misses(col: dict, hp) -> int:
    """Round 7 (cmp-place B): pairs off the majority side - min over the two orientations of the number of pairs whose
    half-0 member is not strictly on that side of its partner."""
    left = sum(1 for h0, h1 in hp if col[h0] < col[h1])
    right = sum(1 for h0, h1 in hp if col[h0] > col[h1])
    return len(hp) - max(left, right)


def _keep_halves(ctx, spec: LeafSpec, R, sol, obj):
    """Round 7 (cmp-place B, official drawings: 24 of 25 keep every mirror pair on its own half): stage 2 of the leaf
    solve. A hard pair only fixes x_a + x_b = A, so which member goes left is often a free tie. When the stage-1
    solution mixes the halves, the same model is solved again under 'cost <= the stage-1 objective', minimising the
    number of pairs whose half-0 member is off the leaf's common side (either side; cost as the second key); the hint
    is the stage-1 solution with the minority pairs' members swapped. None when the leaf's halves are consistent (the
    stage-1 leaf is kept bit-identical); otherwise (status, sol, obj, det, n_solves) - status None and the stage-1
    solution when stage 2 finds nothing better."""
    hp = half_pairs(spec)
    rows, cols = sol
    if not halves_mixed(cols, hp):
        return None
    m, r, x = _build(ctx, spec, R)
    cost = m._n2s_cost
    total = sum(cost)
    bound = int(round(obj))
    m.Add(total <= bound)
    o = m.NewBoolVar("")                  # True: half-0 members left of their partners
    miss = []
    for h0, h1 in hp:
        mk = m.NewBoolVar("")
        m.Add(x[h0] + 1 <= x[h1]).OnlyEnforceIf([mk.Not(), o])
        m.Add(x[h1] + 1 <= x[h0]).OnlyEnforceIf([mk.Not(), o.Not()])
        miss.append(mk)
    m.Minimize((bound + 1) * sum(miss) + total)
    left = sum(1 for h0, h1 in hp if cols[h0] < cols[h1]) >= sum(1 for h0, h1 in hp if cols[h0] > cols[h1])
    hr, hc = dict(rows), dict(cols)
    for h0, h1 in hp:                     # hint: the stage-1 leaf with the minority pairs' members swapped
        if (hc[h0] > hc[h1]) if left else (hc[h0] < hc[h1]):
            hr[h0], hr[h1] = hr[h1], hr[h0]
            hc[h0], hc[h1] = hc[h1], hc[h0]
    m.AddHint(o, left)
    for d in spec.members:
        m.AddHint(r[d], min(hr[d], R - 1))
        m.AddHint(x[d], hc[d])
    det, n = 0.0, 0
    for budget in (spec.budget, 4 * spec.budget):
        solver = cp_model.CpSolver()
        _solver_params(solver, spec.seed, budget)
        st = solver.Solve(m)
        n += 1
        det += solver.ResponseProto().deterministic_time
        if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            new = ({d: solver.Value(r[d]) for d in spec.members}, {d: solver.Value(x[d]) for d in spec.members})
            if half_misses(new[1], hp) < half_misses(cols, hp):
                return solver.StatusName(st), new, float(solver.Value(total)), det, n
            break
    return None, sol, obj, det, n


def solve_leaf(ctx, spec: LeafSpec) -> Leaf:
    if spec.rowties:
        # round 7 (rf R2): the leaf changes only where the rule applies - the leaf without the row ties is solved
        # first and kept when its rows already satisfy them (a zero-cost term would still move CP-SAT among equal
        # optima); otherwise the leaf is solved again with the ties
        from dataclasses import replace
        free = _solve_leaf_rails(ctx, replace(spec, rowties=()))
        if all(free.row.get(a) == free.row.get(c) for a, c in spec.rowties):
            return free
        tied = _solve_leaf_rails(ctx, spec)
        tied.det, tied.n_solves = round(tied.det + free.det, 4), tied.n_solves + free.n_solves
        return tied
    return _solve_leaf_rails(ctx, spec)


def _solve_leaf_rails(ctx, spec: LeafSpec) -> Leaf:
    if spec.rail_aware and hasattr(ctx, "rails_ctx"):
        with ctx.rails_ctx():
            return _solve_leaf(ctx, spec)
    return _solve_leaf(ctx, spec)


def _solve_leaf(ctx, spec: LeafSpec) -> Leaf:
    R = ctx.R
    t0 = time.perf_counter()
    det, n_solves = 0.0, 0
    W = witness(spec)
    if len(spec.members) == 1:
        d = spec.members[0]
        m, r, x = _build(ctx, spec, R)
        solver = cp_model.CpSolver()
        _solver_params(solver, spec.seed, spec.budget)
        st = solver.Solve(m)
        n_solves = 1
        det = solver.ResponseProto().deterministic_time
        row = {d: solver.Value(r[d]) if st in (cp_model.OPTIMAL, cp_model.FEASIBLE) else 0}
        return Leaf(row, {d: 0}, 1, solver.StatusName(st), det, time.perf_counter() - t0, n_solves)
    m, r, x = _build(ctx, spec, R)
    for d in spec.members:
        m.AddHint(r[d], min(W[0][d], R - 1))
        m.AddHint(x[d], W[1][d])
    status, sol, obj = None, None, 0.0
    for k, budget in enumerate((spec.budget, 4 * spec.budget)):
        solver = cp_model.CpSolver()
        _solver_params(solver, spec.seed, budget)
        st = solver.Solve(m)
        n_solves += 1
        det += solver.ResponseProto().deterministic_time
        if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            status = solver.StatusName(st)
            sol = ({d: solver.Value(r[d]) for d in spec.members}, {d: solver.Value(x[d]) for d in spec.members})
            obj = solver.ObjectiveValue()
            break
        if st == cp_model.INFEASIBLE:
            raise PlacementBug(f"leaf model INFEASIBLE under the lemma: {len(spec.members)} devices, "
                               f"{len(spec.hard)} hard pairs")
    exhausted = False
    if sol is None:
        status, sol, exhausted = "CONSTRUCTIVE", W, True
    elif spec.halves:                         # round 7 (cmp-place B): stage 2 only for a leaf whose halves are mixed
        got = _keep_halves(ctx, spec, R, sol, obj)
        if got is not None:
            st2, sol, obj, det2, n2 = got
            status = st2 or status
            det += det2
            n_solves += n2
    row, col = sol
    col = _compact(row, col, spec)
    # gaps that survive compaction lie inside a hard pair's span and are kept; only the offset is normalized
    mn = min(col.values())
    col = {d: v - mn for d, v in col.items()}
    w = max(col.values()) + 1
    return Leaf(row, col, w, status, round(det, 4), time.perf_counter() - t0, n_solves, obj, exhausted)


class LeafCache:
    """Leaves keyed by (circuit, members, pair subset, selfs, precedences, seed, col mode, budget, model flags):
    an order/band/mirror change re-uses leaves (0 new CP-SAT solves)."""

    def __init__(self, ctx):
        self.ctx = ctx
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
        leaf = solve_leaf(self.ctx, spec)
        leaf.spec_key = k
        self.store[k] = leaf
        self.n_solves += leaf.n_solves
        self.det_sum += leaf.det
        self.det_max = max(self.det_max, leaf.det)
        return leaf


def leaf_spec(ctx, members, pairs, seed, col_mode="free", prec=(), budget=None, cfg=None, free=(),
              conv=False) -> LeafSpec:
    """LeafSpec for a set of devices under a PairSet: axis groups restricted to the leaf (one axis per (group, leaf)),
    pairs that cross the leaf boundary are dropped from the model (hard pairs never cross a stage union).
    Round 7 (cmp-place), the leaves of an intent proposal drawn by the designer conventions (conv): free = the
    proposal's label nets, which carry no wire length (cfg.label_free, rule A); the halves of the mirror pairs
    (cfg.keep_halves, rule B); the bridges across the halves pulled onto the axis (cfg.bridge_axis, rule E)."""
    rank = ctx.rank
    mem = tuple(sorted(set(members), key=lambda d: rank[d]))
    ms = set(mem)
    hard = tuple(sorted(p for p in pairs.hard if p[0] in ms and p[1] in ms))
    soft = tuple(sorted(p for p in pairs.soft if p[0] in ms and p[1] in ms))
    inleaf = set(hard) | set(soft)
    groups, selfs = [], []
    seen = set()
    bridges = {}                                      # round 7 (cmp-place E): bridges join their group's tails
    if conv and cfg and getattr(cfg, "bridge_axis", False):
        for gi, d in getattr(ctx, "_r7_bridges", None) or ():
            bridges.setdefault(gi, []).append(d)
    lidx = {}                                         # round 7 (rf R4): context group index -> leaf group index
    for gi, grp in enumerate(ctx.groups):
        g = tuple(sorted(tuple(sorted(p)) for p in grp if tuple(sorted(p)) in inleaf))
        if g:
            groups.append(g)
            lidx[gi] = len(groups) - 1
            seen.update(g)
            for t in list(ctx.selfs.get(gi, [])) + bridges.get(gi, []):
                if t in ms:
                    selfs.append((len(groups) - 1, t))
    for p in sorted(inleaf - seen):                   # added soft pairs (verdicts / matched edits): own axis
        groups.append((p,))
    lv = ()
    if col_mode == "level":
        lv = tuple((d, ctx.z.levels[d]) for d in mem)
    noorder = bool(cfg and getattr(cfg, "noorder", False))
    norailrow = bool(cfg and getattr(cfg, "norailrow", False))
    free_nets, halves = (), ()
    if conv and free and cfg and getattr(cfg, "label_free", False):   # round 7 (cmp-place A): label nets of the leaf
        own = {n for d in mem for n in ctx.by[d].pins.values()}
        free_nets = tuple(sorted(set(free) & own))
    if conv and cfg and getattr(cfg, "keep_halves", False):    # round 7 (cmp-place B): halves of the grouped pairs
        hv = getattr(ctx, "_r7_halves", None) or {}
        inpair = {d for g in groups for p in g for d in p}
        halves = tuple((d, hv[d]) for d in mem if d in hv and d in inpair)
    cols = inverter_columns(ctx) if cfg and getattr(cfg, "inv_column", False) else ()   # round 7 (R4)
    reps = getattr(ctx, "_r7_replica_devs", None)
    if reps:
        # round 7 (R2, flag replicas): replica cells that share a leaf stay side by side in drawing order (a heavy
        # precedence, as for satellites); interleaved about two axes they cost fewer crossings but are not the
        # convention, so no arrangement may interleave them
        present = [tuple(d for d in mem if d in set(rd)) for rd in reps]
        present = [p for p in present if p]
        prec = tuple(prec) + tuple(zip(present, present[1:]))
    return LeafSpec(members=mem, hard=hard, soft=soft, groups=tuple(groups), selfs=tuple(selfs),
                    prec=tuple(prec), col_mode=col_mode, levels=lv, seed=seed,
                    budget=budget if budget is not None else leaf_budget(len(mem)), noorder=noorder,
                    norailrow=norailrow, inv_cols=bool(cfg and getattr(cfg, "inv_cols", False)),
                    series_cols=bool(cfg and getattr(cfg, "series_cols", False)),
                    xc_inner=bool(cfg and getattr(cfg, "xc_inner", False)),
                    splits=tuple(p for p in split_stacks(ctx) if p[0] in ms and p[1] in ms)
                    if cfg and getattr(cfg, "split_stack", False) else (),
                    rail_aware=bool(cfg and getattr(cfg, "rail_aware", False)),
                    free_nets=free_nets, halves=halves,
                    columns=tuple((u, lo) for _, u, lo, _, _, _, _ in cols if u in ms and lo in ms),
                    feedback=tuple((f, u, lo) for _, u, lo, _, _, fb, _ in cols for f in fb
                                   if f in ms and u in ms and lo in ms),
                    loads=tuple((ld, u, lo) for _, u, lo, _, _, _, lds in cols for ld in lds
                                if ld in ms and u in ms and lo in ms),
                    tees=tuple((t, w) for t, (w, _) in sorted(bias_tees(ctx).items()) if t in ms)
                    if cfg and getattr(cfg, "bias_tee", False) else (),
                    rowties=stage_row_ties(ctx, hard + soft) if cfg and getattr(cfg, "stage_row", False) else (),
                    quads=tuple((p1, p2, lidx[g0]) for p1, p2, g0 in getattr(ctx, "_r7_quads", ())
                                if g0 in lidx and all(d in ms for d in p1 + p2))
                    if cfg and getattr(cfg, "quad", False) else (),
                    rung_gaps=rung_gaps(ctx, ms) if cfg and getattr(cfg, "rungs", False) else ())


def rung_gaps(ctx, members) -> tuple:
    """Round 7 (rungs): ((upper, lower), ...) for LeafSpec.rung_gaps - for every rung (ctx._r7_rungs) and its source
    pairs, a member whose channel ends on the rung's nodes (vertical, lower net u or v: the input pair above an
    equalising switch) and one whose channel starts there (upper net u or v: the latch and reset devices under it),
    both in the leaf: the rung's row lies between them, as the switch itself kept it in the leaf before."""
    out = []
    for g in getattr(ctx, "_r7_rungs", None) or ():
        nodes = (g["u"], g["v"])
        above, below = [], []
        for p in g["srcs"]:
            for x in p:
                inf = ctx.infos.get(x)
                if x not in members or inf is None or not inf.vertical:
                    continue
                if inf.lower in nodes:
                    above.append(x)
                elif inf.upper in nodes:
                    below.append(x)
        out += [(t, b) for t in sorted(above, key=lambda d: ctx.rank[d])
                for b in sorted(below, key=lambda d: ctx.rank[d]) if (t, b) not in out]
    return tuple(out)


def stage_row_ties(ctx, pairs) -> tuple:
    """Round 7 (rf R2, one stage, one row): ((a, c), ...) - mirror pairs of one MOS kind whose drains are the same two
    (non-rail) nodes form one stage; the first member of each further pair is tied to the first pair's row."""
    from n2s.netlist import is_ground_r3 as is_ground, is_supply
    rails = set(getattr(ctx.rm, "rails", ()) or ())
    by_key = defaultdict(list)
    for a, b in sorted(tuple(sorted(p)) for p in pairs):
        da, db = ctx.by[a], ctx.by[b]
        if da.kind not in ("nmos", "pmos") or da.kind != db.kind:
            continue
        dn = (da.pins.get("d"), db.pins.get("d"))
        if None in dn or dn[0] == dn[1] or any(n in rails or is_ground(n) or is_supply(n) for n in dn):
            continue
        by_key[(da.kind, frozenset(dn))].append((a, b))
    return tuple((ps[0][0], q[0]) for _, ps in sorted(by_key.items(), key=lambda kv: kv[1][0]) for q in ps[1:]
                 if q[0] != ps[0][0])


# --------------------------------------------------------------------------------------------- placement state
@dataclass
class PState:
    """A candidate placement before routing: arrangement + its leaves (possibly edited by device-level moves) +
    gate-side overrides. `flat` states hold one leaf with every device (M2 / C_flat8)."""
    arr: object                       # Arrangement or None (flat)
    leaves: dict                      # block index (host block for satellites) -> Leaf; key 'flat' for flat
    pairs: object                     # PairSet
    seed: int
    flips: dict = field(default_factory=dict)
    edited: frozenset = frozenset()   # blocks whose leaf was edited by a device-level move
    flat: bool = False
    fixed: object = None              # round 5 (review 2): a template Placement (n2s.sc_template) used as is
    # round 7 (cmp-place): the leaves follow the intent's drawing conventions (leaf_spec conv); compose and the moves
    # keep the mirror pairs' halves for such a state and its descendants
    conv: bool = False

    def clone(self):
        return PState(self.arr, {k: v for k, v in self.leaves.items()}, self.pairs, self.seed, dict(self.flips),
                      self.edited, self.flat, self.fixed, self.conv)


def _inferred_gate_side_evidence(ctx):
    """Validate the current A099 layout evidence without changing source semantics."""
    from n2s.cell_symbols import gate_pins
    c = ctx.c
    if c.interface.source != "inferred" or c.interface.ports:
        return "requires_inferred_empty_interface"
    r = getattr(ctx, "_r7_convergence_report", None)
    if not isinstance(r, dict) or not all(r.get(k) is True for k in ("requested", "applied", "layout_only")):
        return "missing_successful_inferred_evidence"
    anchors = r.get("anchors", {})
    ins, output = anchors.get("inputs_left_to_right", []), anchors.get("output")
    if len(ins) != 2 or len(set(ins)) != 2 or output is None or output in ins:
        return "invalid_anchor_set"
    by = {d.name: d for d in c.devices}
    for net in list(ins) + [output]:
        actual = sorted((d.name, d.kind, role) for d in c.devices for role, n in d.pins.items() if n == net)
        recorded = r.get("incidences", {}).get(net)
        if not isinstance(recorded, list):
            return "missing_anchor_incidences"
        try:
            recorded = sorted((x["device"], x["kind"], x["role"]) for x in recorded)
        except (KeyError, TypeError):
            return "invalid_anchor_incidences"
        if actual != recorded:
            return "stale_anchor_incidences"
    outputs = anchors.get("output_devices", {})
    if set(outputs) != {"pmos", "nmos"} or len(set(outputs.values())) != 2:
        return "invalid_output_pair"
    for kind, name in outputs.items():
        d = by.get(name)
        if d is None or d.kind != kind or d.pins.get("d") != output:
            return "stale_output_pair"
    active = [(d.name, role) for d in c.devices if d.kind != "cap"
              for role, n in d.pins.items() if n == output]
    if sorted(active) != sorted((name, "d") for name in outputs.values()):
        return "invalid_output_incidences"
    sink = r.get("sink")
    sides = getattr(ctx, "_r7_converge_sink", None)
    if sink not in ctx.h.units or not sides or len(sides) != 3:
        return "missing_sink_evidence"
    members = set(ctx.h.units[sink].devices)
    if (set(sides[0]) != members or set(sides[1]) & set(sides[2]) or
            not sides[1] or not sides[2] or not (set(sides[1]) | set(sides[2])) <= members or
            any(ctx.h.stage_of.get(x) != sink for x in members | set(outputs.values()))):
        return "inconsistent_sink_evidence"
    for i, net in enumerate(ins):
        reach, cone = r.get("reachability", {}).get(net), r.get("cones", {}).get(net)
        if not isinstance(reach, list) or not isinstance(cone, list) or sink not in cone:
            return "missing_reachability_or_cones"
        if not set(reach) <= set(by) or not set(cone) <= set(ctx.h.stage_ids):
            return "stale_reachability_or_cones"
        if set(reach) & set(outputs.values()) != {outputs[("pmos", "nmos")[i]]}:
            return "inconsistent_output_reachability"
    gio = gate_pins(c)
    from n2s.intent import _reads_drives
    rd = {d.name: _reads_drives(d, gio) for d in c.devices}
    readers, drivers = defaultdict(set), defaultdict(set)
    for name, (reads, writes) in rd.items():
        for n in reads:
            readers[n].add(name)
        for n in writes:
            drivers[n].add(name)
    rails = set(ctx.rm.supply) | set(ctx.rm.ground) | {"0"}
    succ = defaultdict(set)
    for net, writes in drivers.items():
        if net in rails:
            continue
        for w in writes:
            for reader in readers[net]:
                ws, rs = ctx.h.stage_of.get(w), ctx.h.stage_of.get(reader)
                if ws is not None and rs is not None and ws != rs:
                    succ[ws].add(rs)
    for net in ins:
        reach, todo = set(readers[net]), list(readers[net])
        while todo:
            name = todo.pop()
            for n in rd[name][1] - rails - {output}:
                for reader in readers[n] - reach:
                    reach.add(reader)
                    todo.append(reader)
        cone = {ctx.h.stage_of.get(name) for name in readers[net]} - {None}
        todo = list(cone)
        while todo:
            stage = todo.pop()
            for nxt in succ[stage] - cone:
                cone.add(nxt)
                todo.append(nxt)
        if reach != set(r["reachability"][net]) or cone != set(r["cones"][net]):
            return "stale_reachability_or_cones"
    signature = (tuple(sorted((d.name, d.kind, str(getattr(d, "model", "")),
                               tuple(sorted(d.pins.items())), tuple(getattr(d, "pin_names", ()) or ()))
                              for d in c.devices)),
                 tuple(sorted((g, tuple(i), tuple(o), tuple(rails)) for g, (i, o, rails) in gio.items())),
                 tuple(sorted((d, stage) for d, stage in ctx.h.stage_of.items())))
    return signature


def arm_inferred_convergence_gate_side(ctx, *, enabled=True):
    """Explicitly bind A100 to the current successful inferred A099 context.

    Default/off callers create no metadata. Specs recheck the bound source/role/report evidence.
    """
    if not enabled:
        return False
    from copy import deepcopy
    evidence = _inferred_gate_side_evidence(ctx)
    report = {"requested": True, "effective": not isinstance(evidence, str),
              "decline_reason": evidence if isinstance(evidence, str) else None, "gates": {}}
    report["layout_only"] = True
    ctx._r7_convergence_gate_side_report = report
    ctx._r7_convergence_gate_side_arm = None
    if isinstance(evidence, str):
        return False
    import hashlib
    report["signature_sha256"] = hashlib.sha256(repr(evidence).encode()).hexdigest()
    ctx._r7_convergence_gate_side_arm = (evidence, deepcopy(ctx._r7_convergence_report),
                                        deepcopy(ctx._r7_converge_sink))
    return True


def _inferred_gate_side_active(ctx, a):
    arm = getattr(ctx, "_r7_convergence_gate_side_arm", None)
    if arm is None or getattr(a, "source", "") != "intent_converge":
        return False
    evidence = _inferred_gate_side_evidence(ctx)
    report = ctx._r7_convergence_gate_side_report
    if (isinstance(evidence, str) or evidence != arm[0] or ctx._r7_convergence_report != arm[1]
            or ctx._r7_converge_sink != arm[2]):
        report.update(effective=False, decline_reason="stale_inferred_evidence" +
                      (":" + evidence if isinstance(evidence, str) else ""))
        return False
    return True


def _inferred_sink_gate_order(ctx, g, gout, gio, devs, sink, mirrored):
    """A/B world direction, converted once to the current leaf's local direction."""
    report = ctx._r7_convergence_gate_side_report
    record = {"gate": g, "applied": False, "decline_reason": None}
    report["gates"][g] = record
    def decline(reason):
        record["decline_reason"] = reason
        return None
    net = ctx.by[g].pins.get(gout[0])
    rails = set(ctx.rm.supply) | set(ctx.rm.ground) | {"0"}
    if net is None or net in rails:
        return decline("rail_or_missing_output")
    readers = set()
    incidences = []
    for d in ctx.c.devices:
        for role, n in d.pins.items():
            if n != net:
                continue
            incidences.append({"device": d.name, "kind": d.kind, "role": role})
            if d.name == g and role in gout:
                continue
            if ((d.kind in ("nmos", "pmos") and role == "g") or
                    (d.name in gio and role in gio[d.name][0])):
                readers.add(d.name)
            else:
                record["incidences"] = incidences
                return decline("unsupported_output_incidence")
    record.update(incidences=incidences, loads=sorted(readers, key=lambda x: ctx.rank[x]))
    if not readers:
        return decline("no_actual_readers")
    if not readers <= set(devs):
        return decline("external_reader")
    side_a, side_b = set(sink[1]), set(sink[2])
    side = "A" if {g} | readers <= side_a else "B" if {g} | readers <= side_b else None
    if side is None:
        return decline("mixed_or_absent_sink_side")
    loads = tuple(record["loads"])
    world = ((g,), loads) if side == "A" else (loads, (g,))
    local = world[::-1] if mirrored else world
    record.update(applied=True, side=side, world_order=world, local_order=local, mirrored=mirrored)
    return local


def block_leaf_specs(ctx, a, pairs, seed, cfg=None, free=(), conv=False):
    """{host block index: LeafSpec} for every non-satellite block of arrangement a (satellites merged into their host
    with a heavy precedence that keeps their side). free, conv: round 7 (cmp-place), see leaf_spec."""
    h = ctx.h
    sats = defaultdict(list)
    for b, hst, side in a.satellites:
        sats[hst].append((b, side))
    # round 7 (flag converge): in the 'converge' arrangement the output stage's devices fed by the left path sit left
    # of those fed by the right path (n2s.intent.converging_paths)
    sink = getattr(ctx, "_r7_converge_sink", None) if getattr(a, "source", "") == "intent_converge" else None
    gate_side_active = _inferred_gate_side_active(ctx, a)
    out = {}
    for b in a.blocks_in_band():
        devs = h.devices_of(a.partition[b])
        prec = []
        for sb, side in sorted(sats.get(b, [])):
            sdevs = tuple(sorted(h.devices_of(a.partition[sb]), key=lambda d: ctx.rank[d]))
            hdevs = tuple(sorted(devs, key=lambda d: ctx.rank[d]))
            prec.append((sdevs, hdevs) if side == "L" else (hdevs, sdevs))
            devs = devs + list(sdevs)
        if sink is not None and set(sink[0]) <= set(devs):
            lft = tuple(sorted(sink[1], key=lambda d: ctx.rank[d]))
            rgt = tuple(sorted(sink[2], key=lambda d: ctx.rank[d]))
            prec.append((rgt, lft) if b in a.mirror else (lft, rgt))
        if sink is not None:
            # a gate glyph sits beside the devices it drives, on its input side (left in the leaf; a mirrored block
            # reflects it), never inside their column (a glyph between two stacked transistors blocks their wire)
            from n2s.cell_symbols import gate_pins
            gio = gate_pins(ctx.c)
            for g, (_, gout, _) in sorted(gio.items()):
                if g not in devs:
                    continue
                net = ctx.by[g].pins.get(gout[0])
                loads = tuple(sorted((x for x in devs if x != g and (
                    (ctx.by[x].kind in ("nmos", "pmos") and ctx.by[x].pins.get("g") == net)
                    or (ctx.by[x].kind == "subckt" and net in ctx.by[x].pins.values()))), key=lambda d: ctx.rank[d]))
                amended = None
                if gate_side_active and g in sink[0]:
                    amended = _inferred_sink_gate_order(ctx, g, gout, gio, devs, sink, b in a.mirror)
                if amended is not None:
                    prec.append(amended)
                elif loads:
                    prec.append(((g,), loads))
        out[b] = leaf_spec(ctx, devs, pairs, seed, a.col_mode, prec=tuple(prec), cfg=cfg, free=free, conv=conv)
    return out


def make_state(ctx, a, pairs, seed, cache: LeafCache, cfg=None, free=(), conv=False) -> PState:
    specs = block_leaf_specs(ctx, a, pairs, seed, cfg, free=free, conv=conv)   # round 7 (cmp-place): conv leaves
    leaves = {b: cache.get(s) for b, s in specs.items()}
    cache.n_leafsets += 1
    return PState(a, leaves, pairs, seed, conv=conv)


def make_flat_state(ctx, pairs, seed, cache: LeafCache, cfg=None) -> PState:
    skip = rung_members(ctx) if cfg is not None and getattr(cfg, "rungs", False) else set()   # round 7 (rungs)
    spec = leaf_spec(ctx, [d.name for d in ctx.c.devices if d.name not in skip], pairs, seed, "free",
                     budget=FLAT_BUDGET, cfg=cfg)
    leaf = cache.get(spec)
    cache.n_leafsets += 1
    return PState(None, {"flat": leaf}, pairs, seed, flat=True)


# --------------------------------------------------------------------------------------------- compose (§2.8)
def _local_rows(rows: dict):
    used = sorted(set(rows.values()))
    rr = {v: i for i, v in enumerate(used)}
    return {d: rr[v] for d, v in rows.items()}


def _leaf_half_sign(ctx, lf, hv) -> int:
    """Round 7 (cmp-place B): +1 when most mirror pairs of leaf `lf` have their half-0 member (hv) left of the partner,
    -1 when most have it right, 0 without such pairs (or a tie)."""
    s = 0
    for grp in ctx.groups or ():
        for u, v in grp:
            if u in lf.col and v in lf.col and u in hv and v in hv and hv[u] != hv[v] and lf.col[u] != lf.col[v]:
                h0, h1 = (u, v) if hv[u] == 0 else (v, u)
                s += 1 if lf.col[h0] < lf.col[h1] else -1
    return (s > 0) - (s < 0)


def _halves_mirror(ctx, state: PState) -> set:
    """Round 7 (cmp-place B): the arrangement's mirror set, with every top/bottom band block reflected whose halves
    (ctx._r7_halves) run the other way round than those of its host - the main-band block with halves that shares the
    most non-rail nets with it (the block it is stacked on, cf. coaxial_offset) - so a block stacked on its
    differential path is never mirrored against it. Main-band blocks keep the arrangement's mirror."""
    a = state.arr
    mir = set(a.mirror)
    hv = getattr(ctx, "_r7_halves", None) or {}
    if not hv:
        return mir

    def eff(b):
        s = _leaf_half_sign(ctx, state.leaves[b], hv)
        return -s if b in mir else s

    def nets(b):
        return {n for d in state.leaves[b].col for n in ctx.by[d].pins.values() if n not in ctx.rm.rails}
    main = [(mb, eff(mb), nets(mb)) for mb in a.order]
    for b in list(a.top) + list(a.bottom):
        e = eff(b)
        if not e:
            continue
        nb = nets(b)
        best = None
        for mb, em, nm in main:
            k = len(nm & nb)
            if em and k and (best is None or k > best[0]):
                best = (k, em)
        if best is not None and best[1] != e:
            mir ^= {b}
    return mir


def _branch_cols(ctx, local, lrows, sign, pairs, row, col, main):
    """Round 7 (flag branchcols, telescopic R2 b; official stacked telescopic OTA: the PMOS half drawn right on top of
    the NMOS half, each branch one column from vdd to the tail). For a band block stacked on the main band (local
    columns `local` = {device: column}, local rows `lrows`; sign -1 = top band, +1 = bottom band): ({device: column},
    row offset). Every mirror pair of the block whose two channel nodes towards the main band are the facing nodes of
    a main-band mirror pair (top band: the band pair's lower nets = the host pair's upper nets, m6 / m7 over m9 / m8 on
    vpgate / vout) puts its columns over (under) the host pair's columns; the block's other columns keep their distance
    to the nearest such column (between two of them: proportionally). The row offset puts the block right above
    (below) those host devices. None when no pair has such partners or the columns would not stay in order."""
    infos = ctx.infos

    def end(d, which):
        i = infos.get(d)
        return getattr(i, which) if i is not None and i.vertical else None
    near, far = ("lower", "upper") if sign < 0 else ("upper", "lower")
    host = [p for p in pairs if p[0] in main and p[1] in main]
    cmap, partners = {}, []
    for p, q in pairs:
        if p not in local or q not in local:
            continue
        hit = None
        for hp, hq in host:
            for u, v in ((hp, hq), (hq, hp)):
                if end(p, near) is not None and end(p, near) == end(u, far) and end(q, near) == end(v, far) \
                        and end(p, near) != end(q, near):
                    hit = (u, v)
                    break
            if hit:
                break
        if hit is None:
            continue
        for d, hd in ((p, hit[0]), (q, hit[1])):
            if cmap.get(local[d], col[hd]) != col[hd]:
                return None
            cmap[local[d]] = col[hd]
            partners.append((d, hd))
    if not cmap:
        return None
    ks = sorted(cmap)
    if any(cmap[u] >= cmap[v] for u, v in zip(ks, ks[1:])):
        return None

    def target(c):
        if c in cmap:
            return cmap[c]
        if c < ks[0]:
            return cmap[ks[0]] - (ks[0] - c)
        if c > ks[-1]:
            return cmap[ks[-1]] + (c - ks[-1])
        lo = max(k for k in ks if k < c)
        hi = min(k for k in ks if k > c)
        return cmap[lo] + int((c - lo) * (cmap[hi] - cmap[lo]) / (hi - lo) + 0.5)     # > 0: rounds half up
    cols = sorted(set(local.values()))
    tc = [target(c) for c in cols]
    if any(u >= v for u, v in zip(tc, tc[1:])):
        return None
    tcol = {d: target(c) for d, c in local.items()}
    if sign < 0:
        off = min(row[hd] - 1 - lrows[d] for d, hd in partners)
    else:
        off = max(row[hd] + 1 - lrows[d] for d, hd in partners)
    return tcol, off


def _tight_cols(members, tcol, lrows, off, pairs, taken):
    """Round 7 (flag branchrows): the columns of a branch-mapped band block (`_branch_cols`) placed at rows lrows + off,
    right against its series partners, or None when a paired member's cell is taken. An unpaired member whose cell is
    taken (a load capacitor on the output node) moves outward - away from the block's pairs - to the nearest free
    column of its row (at most three columns)."""
    paired = {x for p in pairs for x in p}
    pc = [tcol[x] for x in members if x in paired]
    ax = sum(pc) / len(pc) if pc else 0.0
    out, used = dict(tcol), set(taken)
    for d in sorted(members, key=lambda x: (x not in paired, x)):
        r = lrows[d] + off
        if (r, out[d]) in used and d not in paired:
            step = 1 if out[d] >= ax else -1
            free = [out[d] + step * k for k in range(1, 4) if (r, out[d] + step * k) not in used]
            if free:
                out[d] = free[0]
        if (r, out[d]) in used:
            return None
        used.add((r, out[d]))
    return out


def compose(ctx, state: PState, align_rows="flow_level", gap=1, coaxial=False, keep_halves=False, branch_cols=False,
            branch_rows=False, rungs=False):
    """Placement (round-2 `place.Placement`) for a state, plus the block geometry.
    Main band left to right with one gap column; mirrored blocks reflected in their slot; top/bottom band blocks
    above/below the x-centroid of the main-band blocks they connect to; relation devices in the gap column after the
    leftmost main-band block they join (row = median row of their neighbours, nearest free cell); rows aligned by
    current-flow level ('flow_level': the leaves' global rows) or per leaf ('local': rows compacted per leaf,
    top-aligned); empty rows removed globally.
    coaxial (round 4, off by default = R3b): a band block holding mirror pairs is shifted so that its symmetry axis
    falls on the axis of the paired main-band block it shares the most nets with (one drawing axis for a stacked
    differential circuit); blocks without pairs keep the centroid rule.
    branch_cols (round 7, with coaxial): a band block that the intent puts above (below) a main-band block
    (ctx._r7_vrel, the stacked halves of one core) and whose pairs are in series with that block's pairs puts each
    branch over (under) its partner's column (`_branch_cols`); branch_rows: such a block right against its partners
    when those cells are free (`_tight_cols`), else in the band rows.
    rungs (round 7, flag rungs): the members of the context's rungs, which no leaf holds (n2s.mirror_pairs.apply_rungs),
    are drawn last by place_rungs, a row of their own each, centred on their source pair's axis; Placement.rung_dirs
    records their left / right nets and Placement.info their horizontal orientation."""
    import n2s.place as P
    c, h = ctx.c, ctx.h
    row, col = {}, {}
    geom = {}
    if state.flat:
        lf = state.leaves["flat"]
        rows = lf.row if align_rows == "flow_level" else _local_rows(lf.row)
        for d in lf.col:
            row[d], col[d] = rows[d], lf.col[d]
        geom["flat"] = (0, lf.w - 1)
        block_of = {d: "flat" for d in row}
        if rungs and getattr(ctx, "_r7_rungs", None):     # round 7 (rungs)
            sides = {}
            dirs = place_rungs(ctx, row, col, block_of, pairs=_mirror_pairs_of(ctx, state), sides=sides)
            geom["flat"] = (min(col.values()), max(col.values()))      # after the columns place_rungs inserted
            return _rung_finish(ctx, _finish(ctx, state, row, col, geom, block_of), dirs, sides)
        return _finish(ctx, state, row, col, geom, block_of)
    a = state.arr
    # round 7 (cmp-place B): a band block is reflected to its host's halves; otherwise the arrangement's mirror set
    mirror = _halves_mirror(ctx, state) if keep_halves else a.mirror
    block_of = {}
    off = 0
    xr = {}
    order = list(a.order)
    reps = getattr(ctx, "_r7_replica_devs", None)
    if reps:
        # round 7 (R2, flag replicas): replica cells in the main band keep their drawing order (the always-on cell
        # first, then the switched cells by control port): the blocks that hold replicas take their slots in the
        # order of their first replica (a block swap or a generator order never puts a later gain step left of an
        # earlier one; inside a block the leaf's precedence keeps the order)
        rep_of = {}
        for b in order:
            devs = set(h.devices_of(a.partition[b]))
            hit = [j for j, rd in enumerate(reps) if devs & set(rd)]
            if hit:
                rep_of[b] = min(hit)
        slots = [i for i, b in enumerate(order) if b in rep_of]
        for i, b in zip(slots, sorted(rep_of, key=lambda b: (rep_of[b], b))):
            order[i] = b
    for b in order:
        lf = state.leaves[b]
        rows = lf.row if align_rows == "flow_level" else _local_rows(lf.row)
        for d, cc in lf.col.items():
            cc2 = (lf.w - 1 - cc) if b in mirror else cc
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
        nets_b = {n for d in devs_b for n in ctx.by[d].pins.values() if n not in ctx.rm.rails}
        for mb in a.order:
            devs = set(state.leaves[mb].col)
            nets = {n for d in devs for n in ctx.by[d].pins.values() if n not in ctx.rm.rails}
            k = len(nets & nets_b)
            if k:
                sh.append(((xr[mb][0] + xr[mb][1]) / 2.0, k))
        if not sh:
            return (main_w - 1) / 2.0
        return sum(x * k for x, k in sh) / sum(k for _, k in sh)

    pairs_all = state.pairs.all_pairs() if coaxial else []

    def _axis(devcols):
        prs = [p for p in pairs_all if p[0] in devcols and p[1] in devcols]
        return sum((devcols[p[0]] + devcols[p[1]]) / 2.0 for p in prs) / len(prs) if prs else None

    def coaxial_offset(b):
        """Left column for band block b that puts its pair axis on its host's axis, or None."""
        lf = state.leaves[b]
        local = {d: ((lf.w - 1 - cc) if b in mirror else cc) for d, cc in lf.col.items()}
        ax_b = _axis(local)
        if ax_b is None:
            return None
        nets_b = {n for d in lf.col for n in ctx.by[d].pins.values() if n not in ctx.rm.rails}
        best = None
        for mb in a.order:
            devs = state.leaves[mb].col
            ax_m = _axis({d: col[d] for d in devs if d in col})
            if ax_m is None:
                continue
            k = len({n for d in devs for n in ctx.by[d].pins.values() if n not in ctx.rm.rails} & nets_b)
            if k and (best is None or k > best[0]):
                best = (k, ax_m)
        return (best[1] - ax_b) if best else None

    main_devs = set(block_of)             # round 7 (flag branchcols): the main band's devices (series partners)
    vrel = getattr(ctx, "_r7_vrel", None) or ()     # round 7 (flag branchcols): the intent's (upper, lower) stages

    def stacked_on(b, sign):
        """Round 7 (flag branchcols): the main-band devices of the blocks the intent puts band block b right above
        (top band) or below (bottom band) - the stacked halves of one core; other band blocks keep the offset."""
        ub = set(a.partition[b])
        rel = {mb for mb in a.order
               if any((U & ub and L & set(a.partition[mb])) if sign < 0 else (U & set(a.partition[mb]) and L & ub)
                      for U, L in vrel)}
        return {d for d in main_devs if block_of.get(d) in rel}
    for band, sign in (("top", -1), ("bottom", 1)):
        bl = list(getattr(a, band))
        if not bl:
            continue
        placed = []
        hmax = 0
        want = []
        for b in bl:
            lf = state.leaves[b]
            off = coaxial_offset(b) if coaxial else None
            want.append((off if off is not None else centroid_for(b) - (lf.w - 1) / 2.0, b))
        want.sort()
        cur = None
        branch = {}                       # round 7 (flag branchcols): band block -> (columns, row offset, tight)
        tight_cells = set()               # round 7 (flag branchrows): cells of this band's tight blocks so far
        for x0, b in want:
            lf = state.leaves[b]
            s = int(round(x0))
            if cur is not None and s < cur:
                s = cur
            lrows = _local_rows(lf.row)
            hb = max(lrows.values()) + 1
            hmax = max(hmax, hb)
            if branch_cols and coaxial:
                # round 7 (flag branchcols): each branch of a stacked band block over (under) its series partners
                local = {d: ((lf.w - 1 - cc) if b in mirror else cc) for d, cc in lf.col.items()}
                host = stacked_on(b, sign)
                bc = _branch_cols(ctx, local, lrows, sign, pairs_all, row, col, host) if host else None
                if bc is not None and (cur is None or min(bc[0].values()) >= cur):
                    tcol, off = bc
                    tight = None
                    if branch_rows:
                        # round 7 (flag branchrows): the block right above (below) its series partners when those
                        # cells are free (one stack from the rail to the tail); else in the band rows
                        tight = _tight_cols(lf.col, tcol, lrows, off, pairs_all,
                                            {(row[d], col[d]) for d in row} | tight_cells)
                        if tight is not None and cur is not None and min(tight.values()) < cur:
                            tight = None
                    if tight is not None:
                        tcol = tight
                        tight_cells |= {(lrows[d] + off, tcol[d]) for d in lf.col}
                    branch[b] = (tcol, off, tight is not None)
                    placed.append((b, s, lrows, hb))
                    cur = max(tcol.values()) + 1 + gap
                    continue
            placed.append((b, s, lrows, hb))
            cur = s + lf.w + gap
        for b, s, lrows, hb in placed:
            lf = state.leaves[b]
            if b in branch:
                tcol, off, tight = branch[b]
                for d in lf.col:
                    col[d] = tcol[d]
                    if tight:
                        row[d] = lrows[d] + off
                    elif sign < 0:
                        row[d] = rmin - 1 - hmax + lrows[d]
                    else:
                        row[d] = rmax + 2 + lrows[d]
                    block_of[d] = b
                geom[b] = (min(tcol.values()), max(tcol.values()))
                continue
            for d, cc in lf.col.items():
                cc2 = (lf.w - 1 - cc) if b in mirror else cc
                col[d] = s + cc2
                if sign < 0:
                    row[d] = rmin - 1 - hmax + lrows[d]
                else:
                    row[d] = rmax + 2 + lrows[d]
                block_of[d] = b
            geom[b] = (s, s + lf.w - 1)
    # relation devices (owned by the design level): between the blocks they join
    occupied = {(row[d], col[d]) for d in row}
    rel = [d for d in h.relations if d not in row]
    rel += [d.name for d in c.devices if d.name not in row and d.name not in rel]
    if rungs:                                 # round 7 (rungs): rung members are drawn by place_rungs below
        skip = rung_members(ctx)
        rel = [d for d in rel if d not in skip]
    for d in rel:
        nets = {n for n in ctx.by[d].pins.values() if n not in ctx.rm.rails}
        joined = sorted({block_of[e.name] for e in c.devices if e.name in block_of
                         and nets & set(e.pins.values()) and block_of[e.name] in xr},
                        key=lambda b: xr[b][0])
        nbr_rows = sorted(row[e.name] for e in c.devices if e.name in row and nets & set(e.pins.values()))
        r0 = nbr_rows[len(nbr_rows) // 2] if nbr_rows else rmax
        if joined:
            cx = xr[joined[0]][1] + 1
        else:
            cx = max(col.values()) + 2 if col else 0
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
    if rungs and getattr(ctx, "_r7_rungs", None):     # round 7 (rungs): one row per rung, centred on its axis
        sides = {}
        dirs = place_rungs(ctx, row, col, block_of, pairs=_mirror_pairs_of(ctx, state), sides=sides)
        for b in list(geom):                  # block column ranges after the inserted columns
            cs = [col[d] for d, bb in block_of.items() if bb == b and d in col]
            if cs:
                geom[b] = (min(cs), max(cs))
        return _rung_finish(ctx, _finish(ctx, state, row, col, geom, block_of), dirs, sides)
    return _finish(ctx, state, row, col, geom, block_of)


def _rung_finish(ctx, out, dirs, sides=None):
    """Round 7 (rungs): the placement's device orientations with the rung members horizontal (a copy of ctx.infos and
    the rung orientations), their left / right nets (Placement.rung_dirs) and their control pins' sides
    (Placement.rung_pin_side, see place_rungs)."""
    pl = out[0]
    pl.info = {**ctx.infos, **(getattr(ctx, "_r7_rung_infos", None) or {})}
    pl.rung_dirs = dirs
    pl.rung_pin_side = dict(sides or {})
    return out


def rung_members(ctx) -> set:
    """Round 7 (rungs): the devices of the context's rungs (n2s.mirror_pairs.apply_rungs); empty without the flag."""
    return {m for g in (getattr(ctx, "_r7_rungs", None) or ()) for m in g["members"]}


def _mirror_pairs_of(ctx, state) -> list:
    """Round 7 (rungs): the mirror pairs a composition keeps symmetric - the state's pair set and the context's axis
    groups - for _shrink_freed_columns."""
    out = {tuple(sorted(p)) for p in state.pairs.all_pairs()}
    out |= {tuple(sorted(p)) for g in (ctx.groups or ()) for p in g}
    return sorted(out)


def _rung_slots(A2, k):
    """Round 7 (rungs): columns of a rung of k members centred on the doubled axis A2 (axis column = A2 / 2): k
    consecutive columns when A2 - (k - 1) is even; k even on an axis column: the axis column stays free (the members
    sit on both sides of it, as the varactor pair round its control node); None when A2 is odd and k odd."""
    if (A2 - (k - 1)) % 2 == 0:
        c0 = (A2 - (k - 1)) // 2
        return [c0 + j for j in range(k)]
    if A2 % 2 == 0:
        h = A2 // 2
        return [h - k // 2 + j for j in range(k // 2)] + [h + 1 + j for j in range(k // 2)]
    return None


def _shrink_freed_columns(col, pairs, freed) -> None:
    """Round 7 (rungs): a run of empty columns that the rung members left (freed) and that lies inside no mirror pair's
    span shrinks to one gap column (the composition's gap between blocks); the columns right of it move left, so every
    pair keeps its own axis and the pairs of one axis keep it shared (their spans all contain it)."""
    if not col:
        return
    used = set(col.values())
    spans = [(min(col[a], col[b]), max(col[a], col[b])) for a, b in pairs if a in col and b in col]
    drop, c, hi_c = [], min(used), max(used)
    while c <= hi_c:
        if c in used:
            c += 1
            continue
        run = []
        while c <= hi_c and c not in used:
            run.append(c)
            c += 1
        if freed & set(run) and not any(lo < run[0] < hi for lo, hi in spans):
            drop += run[1:]
    for c in sorted(drop, reverse=True):
        for d in col:
            if col[d] > c:
                col[d] -= 1


def place_rungs(ctx, row, col, block_of, pairs=(), sides=None) -> dict:
    """Round 7 (rungs; official drawings of both equalisers, both clocked comparators, the RF band-pass filter and
    oscillator): every rung of the context (n2s.mirror_pairs.bridge_rungs / apply_rungs) is drawn horizontally across
    the symmetry axis of its source pair, centred on it, in a row of its own at the height of the nodes it joins. No
    leaf holds its members (a member that has a slot leaves it: rows left empty are dropped by _finish, runs of
    columns left empty outside the mirror pairs' spans shrink to one gap column); every other device keeps its row
    and column order. Applied to the composed slots (row / col / block_of are updated in place):
      row     a new row is inserted where both nodes run: just below the lowest device above either node (lower net u
              or v; a node runs from there down to the lowest device hanging below it), else just above the topmost
              device below them (upper net u or v), else at the source pair's row; the rungs of one node pair keep
              their drawing order from the top (each later rung goes under the one before)
      columns the members in consecutive columns centred on the source pair's axis (its innermost pair with distinct
              columns); a column is inserted at the axis when the parity needs it, and two more at a time while the
              members do not fit strictly between the pair's columns where the nodes run on through the rung row
              (devices both above and below them) - devices right of the axis move right, devices on it by half
      side    the member at the u end goes on the side of the source pair's u member
      pin     (sides, a dict filled when given) the side of each member's control pin: towards the half that holds
              the intent's left port (n2s.intent.axis_halves half 0, ctx._r7_halves) - the delivered drawing's left
              once the final mirror decision has put that port on its side (the official equalisers: s0 .. s3
              above-left of their switches); 'L' without halves
    Returns {member: (left net, right net)} for the two-terminal members (orient_rungs, realize)."""
    rungs = getattr(ctx, "_r7_rungs", None) or ()
    infos = ctx.infos
    rinfos = getattr(ctx, "_r7_rung_infos", None) or {}
    hv = getattr(ctx, "_r7_halves", None) or {}
    dirs = {}
    mem_all = rung_members(ctx)
    freed = {col[m] for m in mem_all if m in col}
    for m in mem_all:                         # out of their leaf slots
        row.pop(m, None)
        col.pop(m, None)
        block_of.pop(m, None)
    _shrink_freed_columns(col, [p for p in pairs if not set(p) & mem_all], freed)

    def shift(t, A2):
        for d in col:
            if 2 * col[d] > A2:
                col[d] += t
            elif 2 * col[d] == A2:
                col[d] += t // 2
    prev = {}                                 # node pair -> the members of its last rung drawn
    for g in rungs:
        mem = list(g["members"])
        u, v = g["u"], g["v"]
        srcs = [(a, b) for a, b in g["srcs"] if a in col and b in col and col[a] != col[b]]
        others = [d for d in row if d not in mem_all]
        above = [d for d in others if infos.get(d) is not None and infos[d].vertical and infos[d].lower in (u, v)]
        below = [d for d in others if infos.get(d) is not None and infos[d].vertical and infos[d].upper in (u, v)]
        if above:
            r_ins = max(row[d] for d in above) + 1
        elif below:
            r_ins = min(row[d] for d in below)
        elif srcs:
            r_ins = min(row[srcs[0][0]], row[srcs[0][1]])
        else:
            r_ins = max(row.values()) + 1 if row else 0
        if (u, v) in prev:                    # under the rung of this node pair drawn before
            r_ins = max(r_ins, row[prev[(u, v)][0]] + 1)
        prev[(u, v)] = mem
        for d in row:
            if row[d] >= r_ins:
                row[d] += 1
        k = len(mem)
        if srcs:
            a, b = min(srcs, key=lambda p: (abs(col[p[0]] - col[p[1]]), min(col[p[0]], col[p[1]])))
            A2 = col[a] + col[b]
            s = _rung_slots(A2, k)
            if s is None:                     # A2 odd, k odd: one column at the axis (nothing sits on it)
                shift(1, A2)
                A2 = col[a] + col[b]
                s = _rung_slots(A2, k)
            strict = bool(above) and bool(below)
            while strict and (s[0] <= min(col[a], col[b]) or s[-1] >= max(col[a], col[b])):
                shift(2, A2)
                A2 = col[a] + col[b]
                s = _rung_slots(A2, k)
            left_u = col[a] < col[b]
            host = block_of.get(a, "rung")
            if a in hv or b in hv:            # half 0 drawn left here?
                h0_left = (hv[a] == 0) == left_u if a in hv else (hv[b] == 0) != left_u
            else:
                h0_left = True
        else:                                 # no source pair drawn apart: next to the drawing, as a relation
            c0 = (max(col.values()) + 2) if col else 0
            s = [c0 + j for j in range(k)]
            left_u, host, h0_left = True, "rung", True
        if sides is not None:
            sides.update({d: "L" if h0_left else "R" for d in mem})
        for d, cc in zip(mem if left_u else mem[::-1], s):
            row[d], col[d] = r_ins, cc
            block_of[d] = host
        for d in mem:
            inf = rinfos.get(d)
            if inf is not None:
                dirs[d] = (inf.upper, inf.lower) if left_u else (inf.lower, inf.upper)
    return dirs


def orient_rungs(ctx, pl) -> None:
    """Round 7 (rungs): a rung member's left pin on the net towards its left neighbour (Placement.rung_dirs): a passive
    is mirrored when its 'p' pin is not that net; a switch (drawn by realize with the horizontal switch glyph, whose
    left pin is the device's info.upper net) when info.upper is not; a switch's gate stands above it (flipV)."""
    for d, (left, _) in (getattr(pl, "rung_dirs", None) or {}).items():
        dev = ctx.by[d]
        if dev.kind in ("nmos", "pmos"):
            pl.flipH[d] = pl.info[d].upper != left
            pl.flipV[d] = True
        else:
            pl.flipH[d] = dev.pins.get("p") != left
            pl.flipV[d] = False


def _finish(ctx, state, row, col, geom, block_of):
    import n2s.place as P
    mn_c = min(col.values())
    used_r = sorted(set(row.values()))
    rr = {v: i for i, v in enumerate(used_r)}
    row = {d: rr[v] for d, v in row.items()}
    col = {d: v - mn_c for d, v in col.items()}
    pl = P.Placement(row=row, col=col, info=ctx.infos, n_rows=len(used_r), n_cols=max(col.values()) + 1,
                     status="M3_FLAT" if state.flat else "M3_BLOCKWISE")
    pl.auto_labels = set()            # rule L1: no name-based auto-bridges
    geom = {b: (x0 - mn_c, x1 - mn_c) for b, (x0, x1) in geom.items()}
    return pl, geom, block_of


def orient(ctx, pl, state: PState, gate_side="heuristic", mirror_face=False, face_lock=False, split_stack=False,
           quad=False):
    """PORT 4: gate side by the round-2 heuristic (`place._choose_orientations`) on the composed placement; pairs of
    the state's PairSet are mirrored. 'none' (M5 ablation): every gate faces left. Overrides from flip moves last.
    face_lock (round 7): a current mirror faced by `_face_mirrors` keeps its facing gates (no flip override; the
    flip moves skip it, see device_moves).
    quad (round 7, rf R4): a commutating quad drawn side by side in one row has its outer gates outward and its inner
    gates inward (the inner pair shares one gate net in the middle), so every local and main pair is mirrored."""
    import n2s.place as P
    groups = [[p] for p in state.pairs.all_pairs() if p[0] in pl.col and p[1] in pl.col]
    faced = set()
    if gate_side == "none":
        for d in pl.info:
            pl.flipH[d] = False
            pl.flipV[d] = False
    else:
        P._choose_orientations(ctx.c, pl, ctx.st, groups)
        for p1, p2, _ in (getattr(ctx, "_r7_quads", ()) if quad else ()):
            devs = list(p1) + list(p2)
            if not all(d in pl.col for d in devs) or len({pl.row[d] for d in devs}) != 1:
                continue
            xs = sorted(devs, key=lambda d: (pl.col[d], d))
            if {xs[0], xs[1]} not in (set(p1), set(p2)):
                continue                      # interleaved: the pair heuristic stays
            pl.flipH[xs[0]], pl.flipH[xs[1]], pl.flipH[xs[2]], pl.flipH[xs[3]] = False, True, False, True
        if mirror_face:
            faced = _face_mirrors(ctx, pl, {d for g in groups for p in g for d in p})
    if split_stack:                           # round 7: a split transistor's two halves share one gate side
        paired = {d for g in groups for p in g for d in p}
        for u, lo in split_stacks(ctx):
            if u in pl.col and lo in pl.col and pl.col[u] == pl.col[lo]:
                if lo in paired and u not in paired:
                    pl.flipH[u] = bool(pl.flipH.get(lo, False))
                elif lo not in paired:
                    pl.flipH[lo] = bool(pl.flipH.get(u, False))
        pl.split_locked = frozenset(d for p in split_stacks(ctx) for d in p)
    if face_lock:
        pl.faced = frozenset(faced)
    # round 7: the placed mirror partners, for realize's port sides (Repr.port_axis); template placements have none
    pl.mirror_partner = {**{a: b for a, b in (p for g in groups for p in g)},
                         **{b: a for a, b in (p for g in groups for p in g)}}
    locked = set(getattr(pl, "split_locked", ()))
    for d, v in state.flips.items():
        if (face_lock and d in faced) or d in locked:
            continue
        pl.flipH[d] = v
    if getattr(ctx, "_r7_glyph_face", False):  # round 7 (flag converge): gate glyphs face the devices they drive
        _face_glyphs(ctx, pl)
    return pl


def _face_glyphs(ctx, pl):
    """Round 7 (official ALIGN charge pump): an inverter / NAND / NOR glyph points towards the devices that read its
    output - mirrored (output on its left) when their mean column lies left of it. Drawn by realize when the
    representation allows gate-glyph flips (n2s.config.Repr.gate_flip)."""
    from n2s.cell_symbols import gate_pins
    gio = gate_pins(ctx.c)
    # their supply pins are named stubs (the official drawings' gate symbols; realize's Placement.rail_names), not a
    # supply bus drawn around every glyph of a row
    pl.rail_names = frozenset(g for g in gio if g in pl.col)
    for g, (_, outs, _) in gio.items():
        if g not in pl.col:
            continue
        net = ctx.by[g].pins.get(outs[0])
        cols = []
        for d in ctx.c.devices:
            if d.name == g or d.name not in pl.col:
                continue
            reads = ({d.pins.get("g")} if d.kind in ("nmos", "pmos") else {d.pins.get("b")} if d.kind in ("npn", "pnp")
                     else {d.pins.get(r) for r in gio[d.name][0]} if d.name in gio else set())
            if net in reads:
                cols.append(pl.col[d.name])
        if cols:
            pl.flipH[g] = sum(cols) / len(cols) < pl.col[g]


def _face_mirrors(ctx, pl, paired):
    """Round 5 (review 2, official drawings): a current mirror - two MOS of one kind sharing gate and source nets, one
    of them diode-connected - that sits in one row is drawn as a facing pair: the left device's gate on its right, the
    right device's gate on its left, the gate bar between them. Devices of symmetric pairs keep the pair rule; a
    reference that mirrors into several devices of its row faces the nearest one."""
    devs = [d for d in ctx.c.devices if d.kind in ("nmos", "pmos") and d.name in pl.col and d.name not in paired]
    done = set()
    for r in sorted(devs, key=lambda d: (pl.row[d.name], pl.col[d.name])):
        if r.name in done or r.pins.get("d") != r.pins.get("g"):
            continue
        outs = [o for o in devs if o is not r and o.name not in done and o.kind == r.kind
                and o.pins.get("g") == r.pins.get("g") and o.pins.get("s") == r.pins.get("s")
                and pl.row[o.name] == pl.row[r.name] and pl.col[o.name] != pl.col[r.name]]
        if not outs:
            continue
        o = min(outs, key=lambda o: (abs(pl.col[o.name] - pl.col[r.name]), pl.col[o.name]))
        left, right = (r, o) if pl.col[r.name] < pl.col[o.name] else (o, r)
        if not (pl.info[left.name].flippable and pl.info[right.name].flippable):
            continue
        pl.flipH[left.name], pl.flipH[right.name] = True, False
        done.update((left.name, right.name))
    return done


def _compensation_geometry_signature(pl, geom, block_of):
    return (tuple(sorted(pl.row.items())), tuple(sorted(pl.col.items())),
            tuple(sorted(pl.flipH.items())), tuple(sorted(pl.flipV.items())),
            tuple(sorted((d, i.upper, i.lower, i.vertical) for d, i in pl.info.items())),
            tuple(sorted((getattr(pl, "rung_dirs", None) or {}).items())),
            tuple(sorted(geom.items(), key=lambda x: str(x[0]))),
            tuple(sorted(block_of.items())), pl.n_rows, pl.n_cols)


def _bridge_group_order(groups):
    """A112 metadata only: retain key types and avoid set/hash-seed ordering."""
    keys = set(groups.values())
    # These are the actual engine's integer blocks and named synthetic groups.
    # Reject bool/int equality and other coercions before dictionary membership
    # could silently merge distinct group identities.
    if any(type(b) not in (int, str) for b in groups.values()):
        raise ValueError("unsupported_bridge_group_key")
    if len({str(b) for b in keys}) != len(keys):
        raise ValueError("bridge_group_serialization_collision")
    return sorted(keys, key=lambda b: (type(b).__name__, b))


def _gain_drain_rows(ctx, pl, proof, path, rows, cfg):
    """Prove D-facing clearance for every supported pitch, before inserting columns.

    Standard glyphs occupy at most 60px vertically. For strictly intermediate
    integer rows, every gap below is affine in PY with a positive coefficient.
    Its minimum occurs at the smallest renderer rung; extra nonnegative text
    pitch or monotone glyph-row expansion can only increase it.
    """
    from n2s.config import profile
    from n2s.netlist import rail_context
    from n2s.realize import _Rails, _bulk_on_pins, choose_symbol
    from n2s.route import G
    from n2s.symbols import LIB
    from probe.m3.drawing import PITCH_LADDER
    detail = {"profile": "r3", "rows_before": list(rows), "rows_after": [],
              "glyphs": {}, "grid_margin": G}
    if cfg is None or not cfg.production or cfg.gate != "verified":
        return [], detail, "requires_explicit_canonical_r3"
    ecfg = profile("r3")
    min_py = min(py for _, py in PITCH_LADDER)
    detail["minimum_pitch_y"] = min_py
    gain, load = proof["gain"], proof["load"]
    left_nets, net = {}, proof["driver_node"]
    for name in path:
        left_nets[name] = net
        dev = ctx.by[name]
        net = dev.pins["n"] if dev.pins["p"] == net else dev.pins["p"]
    variants = []
    with rail_context(ctx.rm.supply, ctx.rm.ground):
        rs = _Rails(ctx.c, ecfg)
        on_pins = _bulk_on_pins(ctx.c)
        # Rail-label rungs select 4T rather than implied bulk; body_final can
        # select an LT3. All are checked, including the actually requested view.
        for rail_labels in (False, True):
            for body_source in sorted({bool(cfg.body_source and not cfg.bulk4),
                                       bool((cfg.body_source or cfg.body_final) and not cfg.bulk4)}):
                offsets = {}
                for name in (gain, load, *path):
                    dev, info = ctx.by[name], copy.deepcopy(pl.info[name])
                    is_path = name in path
                    if is_path:
                        info.vertical = False
                    sym, pm = choose_symbol(dev, info, rs.r2,
                                            bulk_rule="bulk4" if cfg.bulk4 else ecfg.bulk_rule,
                                            planned=rs.planned(ctx.c, rail_labels),
                                            bulk_on_pin=dev.pins.get("b") in on_pins,
                                            switch=cfg.glyphs, body_source=body_source, rung=is_path)
                    fh = (dev.pins["p"] != left_nets[name]) if is_path else bool(pl.flipH.get(name, False))
                    # Match realize's canonical R3 serialization: standard MOS
                    # placement flipV is ignored; a D/S role swap reflects V.
                    fv = False
                    if not is_path:
                        allowed = {k + suffix for k in ("nmos", "pmos") for suffix in ("3", "4", "_lt3")}
                        if (sym.name not in allowed or sym is not LIB.get(sym.name) or sym.w != 40 or sym.h != 60
                                or not info.vertical or pm.get("g") != "g"
                                or set(pm.values()) not in ({"d", "g", "s"}, {"d", "g", "s", "b"})
                                or pm.get("d") not in ("d", "s") or pm.get("s") not in ("d", "s")
                                or pm.get("d") == pm.get("s")):
                            return [], detail, "unsupported_gain_or_load_glyph"
                        fv = pm["d"] == "s"
                        pm = {r: r for r in pm}
                        pts = {r: sym.pin(r, flipH=fh, flipV=fv) for r in ("d", "g", "s")}
                        if (pts["d"][0] != pts["s"][0] or {pts["d"][1], pts["s"][1]} != {0, 60}
                                or pts["g"][1] != 30 or pts["g"][0] == pts["d"][0]):
                            return [], detail, "unsupported_gain_or_load_offsets"
                        offsets[name] = {r: xy[1] for r, xy in pts.items()}
                    else:
                        allowed = {k + suffix for k in ("cap", "res") for suffix in ("_h", "_h_plus")}
                        if (sym.name not in allowed or sym is not LIB.get(sym.name) or sym.w != 60 or sym.h != 20
                                or pm != {"p": "p", "n": "n"}):
                            return [], detail, "unsupported_bridge_glyph"
                        pts = {r: sym.pin(r, flipH=fh) for r in ("p", "n")}
                        if {xy[1] for xy in pts.values()} != {10}:
                            return [], detail, "unsupported_bridge_offsets"
                        offsets[name] = {r: 20 + xy[1] for r, xy in pts.items()}
                    key = f"rail_labels={rail_labels},body_source={body_source}"
                    detail["glyphs"].setdefault(key, {})[name] = {
                        "symbol": sym.name, "source_role_to_glyph_pin": {v: k for k, v in pm.items()},
                        "flipH": fh, "flipV": fv, "pin_offsets": {r: list(xy) for r, xy in pts.items()},
                        "row_y_offsets": offsets[name]}
                variants.append(offsets)
    gr, lr = pl.row[gain], pl.row[load]
    if gr == lr:
        return [], detail, "gain_and_load_share_row"
    accepted = []
    for row in rows:
        if not min(gr, lr) < row < max(gr, lr):
            continue
        legal = True
        for offsets in variants:
            gd, gg = (gr * min_py + offsets[gain][r] for r in ("d", "g"))
            ld = lr * min_py + offsets[load]["d"]
            low, high = sorted((gd, ld))
            # D must face into the channel; G must lie outside that channel.
            if not ((gg < gd < ld) or (ld < gd < gg)):
                legal = False
                break
            ys = [row * min_py + v for name in path for v in offsets[name].values()]
            if not all(low + G <= y <= high - G and (y - gg) * (gd - gg) > 0 for y in ys):
                legal = False
                break
        if legal:
            accepted.append(row)
    detail.update(rows_after=accepted, gain_row=gr, load_row=lr,
                  minimum_pitch_drain_span=sorted([gr * min_py + variants[0][gain]["d"],
                                                   lr * min_py + variants[0][load]["d"]]),
                  invariance="strict interior integer rows; positive row-gap coefficients for PY>=minimum; "
                             "nonnegative affine text pitch and monotone glyph-row expansion increase gaps")
    return accepted, detail, None if accepted else "no_legal_gain_drain_side_row"


def compensation_drain_side_actual(sch, report):
    """Read actual saved glyph roles/positions, without trusting producer coordinates."""
    from n2s.route import G
    proof = report["source_proof"]
    observed = {}
    try:
        for name in (proof["gain"], proof["load"], *report["path"]):
            inst = sch.insts["dev_" + name]
            pm = inst.pin_map or {r: r for r in inst.sym.pins}
            if len(set(pm.values())) != len(pm):
                raise ValueError("ambiguous actual role map")
            if name in (proof["gain"], proof["load"]):
                if (inst.sym.name not in {k + suffix for k in ("nmos", "pmos") for suffix in ("3", "4", "_lt3")}
                        or (inst.sym.w, inst.sym.h) != (40, 60)):
                    raise ValueError("unsupported actual gain/load glyph")
            elif (inst.sym.name not in {k + suffix for k in ("cap", "res") for suffix in ("_h", "_h_plus")}
                  or (inst.sym.w, inst.sym.h) != (60, 20)):
                raise ValueError("unsupported actual bridge glyph")
            observed[name] = {r: list(inst.pin_xy(s)) for s, r in pm.items()}
        gd, gg = (observed[proof["gain"]][r][1] for r in ("d", "g"))
        ld = observed[proof["load"]]["d"][1]
        low, high = sorted((gd, ld))
        ys = [observed[d][r][1] for d in report["path"] for r in ("p", "n")]
        passed = ((gg < gd < ld) or (ld < gd < gg)) and len(set(ys)) == 1 and all(
            low + G <= y <= high - G and (y - gg) * (gd - gg) > 0 for y in ys)
        return {"passed": bool(passed), "actual_source_role_pins": observed, "grid_margin": G,
                "drain_span": [low, high], "gain_gate_y": gg, "bridge_endpoint_y": ys}
    except (KeyError, ValueError, TypeError) as exc:
        return {"passed": False, "reason": str(exc), "actual_source_role_pins": observed}


def compensation_bridge(ctx, pl, geom, block_of, *, fixed=False, cfg=None):
    """A109: place a proved C/RC chain between already separated source regions.

    Called before every proxy/hash/cache/render path. Failed prerequisites retain
    every placement fact; only the explicit request's diagnostic is attached.
    """
    if not getattr(ctx, "_r7_compensation_bridge_enabled", False):
        return pl, geom, block_of
    report = {"requested": True, "applied": False, "layout_only": True, "decline_reason": None}
    row_mode = getattr(ctx, "_r7_compensation_row_mode", "legacy_median")
    if row_mode != "legacy_median":
        report["row_mode"] = row_mode

    def decline(reason):
        report["decline_reason"] = reason
        pl.compensation_bridge_report = report
        return pl, geom, block_of

    if row_mode not in ("legacy_median", "gain_drain_side"):
        return decline("unknown_compensation_row_mode")
    if row_mode == "gain_drain_side" and (cfg is None or not cfg.production or cfg.gate != "verified"):
        return decline("requires_explicit_canonical_r3")
    if fixed:
        return decline("fixed_template_placement")
    from n2s.intent import Intent, _refine_roles_r5, _rule_port_roles, _single_ended_gain_stage
    armed = getattr(ctx, "_r7_gain_stage_report", None)
    if not armed or not armed.get("applied"):
        return decline("requires_applied_single_ended_gain_stage")
    rails = set(ctx.rm.supply) | set(ctx.rm.ground)
    ports = Intent(port_roles=_rule_port_roles(ctx.c, ctx.rm))
    _refine_roles_r5(ctx.c, ports, rails, glyph_out=getattr(ctx, "_r7_glyphio", False))
    proof = {}
    preserved = getattr(ctx, "_r7_complete_gain_stage_report", None)
    anchor = _single_ended_gain_stage(ctx, ports.port_roles, rails, proof,
                                      complete_core=bool(preserved and preserved.get("applied")))
    if not anchor:
        return decline("source_proof:" + proof["decline_reason"])
    if row_mode == "gain_drain_side" and any(armed.get(k) != v for k, v in proof.items()):
        return decline("source_proof_changed_since_context")
    # Bind all real source roles/attributes and the boundary, rather than stage IDs
    # from a prior report or any official drawing coordinates.
    source = (tuple(sorted((d.name, repr(d)) for d in ctx.c.devices)),
              tuple((p.name, p.index, p.direction, p.role, p.source) for p in ctx.c.interface.ports),
              tuple(sorted((k, str(v)) for k, v in ctx.c.params.items())),
              tuple(sorted((k, repr(v)) for k, v in ctx.c.models.items())),
              tuple(sorted(ctx.h.stage_of.items())), tuple(sorted(rails)))
    source_hash = hashlib.sha256(repr(source).encode()).hexdigest()
    signature = _compensation_geometry_signature(pl, geom, block_of)
    previous = getattr(pl, "_compensation_bridge_binding", None)
    if previous is not None:
        if (previous == (source_hash, signature)
                and getattr(pl, "_compensation_row_mode", "legacy_median") == row_mode):
            if row_mode == "gain_drain_side":
                old_physical = pl._compensation_drain_geometry
                _, current_physical, reason = _gain_drain_rows(
                    ctx, pl, proof, [d["device"] for d in proof["compensation"]["devices"]],
                    old_physical["rows_before"], cfg)
                if reason or current_physical != old_physical:
                    return decline("previously_processed_physical_profile_changed")
            return pl, geom, block_of
        return decline("previously_processed_source_or_geometry_changed")
    members = {d.name for d in ctx.c.devices}
    if (set(pl.row) != members or set(pl.col) != members or not members <= set(pl.info)
            or set(block_of) != members):
        return decline("incomplete_placement_membership")
    if (any(not isinstance(v, int) or not 0 <= v < pl.n_rows for v in pl.row.values())
            or any(not isinstance(v, int) or not 0 <= v < pl.n_cols for v in pl.col.values())):
        return decline("invalid_placement_grid")
    if (getattr(pl, "align", None) or getattr(pl, "rung_dirs", None)
            or getattr(pl, "rung_pin_side", None)):
        return decline("existing_alignment_or_rung_conflict")
    path = [d["device"] for d in proof["compensation"]["devices"]]
    path_set = set(path)
    if any(d in (getattr(pl, "toward", None) or {}) for d in path):
        return decline("existing_path_alignment_conflict")
    output_stage, driver_stage = anchor
    driver = set(ctx.h.units[driver_stage].devices) - path_set
    output = {proof["gain"], proof["load"]}
    boundary, output_left = max(pl.col[d] for d in driver), min(pl.col[d] for d in output)
    if boundary >= output_left:
        return decline("source_regions_not_strictly_left_to_right")
    lo = max(min(pl.row[d] for d in driver), min(pl.row[d] for d in output))
    hi = min(max(pl.row[d] for d in driver), max(pl.row[d] for d in output))
    if lo > hi:
        return decline("source_regions_have_no_overlapping_rows")
    if any(d.kind not in ("cap", "res", "ind") and d.name not in driver | output
           and boundary < pl.col[d.name] < output_left for d in ctx.c.devices):
        return decline("unexplained_active_region_between_stages")
    nonpath = members - path_set
    if len({(pl.row[d], pl.col[d]) for d in nonpath}) != len(nonpath):
        return decline("overlapping_nonpath_grid_slots")
    # The proof supplies traversal order, including R-before-C and either p/n
    # orientation. Recheck each real two-terminal edge as it is traversed.
    directions, net = {}, proof["driver_node"]
    for name in path:
        d = ctx.by[name]
        if d.kind not in ("cap", "res") or set(d.pins) != {"p", "n"} or net not in d.pins.values():
            return decline("invalid_source_path_traversal")
        other = d.pins["n"] if d.pins["p"] == net else d.pins["p"]
        directions[name] = (net, other)
        net = other
    if net != proof["output"]:
        return decline("source_path_does_not_reach_output")
    from statistics import median
    neighbors = {d.name for d in ctx.c.devices if d.name not in path_set
                 and {proof["driver_node"], proof["output"]} & set(d.pins.values())}
    target = median(pl.row[d] for d in neighbors)
    k = len(path)
    shifted = {d: pl.col[d] + (k if pl.col[d] > boundary else 0) for d in nonpath}
    occupied = {(pl.row[d], shifted[d]) for d in nonpath}
    choices = sorted(range(lo, hi + 1), key=lambda row: (abs(row - target), row))
    if row_mode == "gain_drain_side":
        choices = [r for r in choices if all((r, boundary + i + 1) not in occupied for i in range(k))]
        choices, physical, reason = _gain_drain_rows(ctx, pl, proof, path, choices, cfg)
        report["drain_side"] = physical
        if reason:
            return decline(reason)
    row = next((r for r in choices if all((r, boundary + i + 1) not in occupied for i in range(k))), None)
    if row is None:
        return decline("no_common_free_bridge_row")
    out = copy.deepcopy(pl)
    out.col.update(shifted)
    for i, name in enumerate(path):
        out.row[name], out.col[name] = row, boundary + i + 1
        out.info[name].upper, out.info[name].lower = directions[name]
        out.info[name].vertical = False
    out.rung_dirs = {**(getattr(out, "rung_dirs", None) or {}), **directions}
    orient_rungs(ctx, out)
    out.n_cols = max(out.col.values()) + 1
    bridge_group = "compensation_bridge"
    if bridge_group in block_of.values():
        return decline("existing_bridge_group_conflict")
    groups = {**block_of, **{d: bridge_group for d in path}}
    try:
        group_order = _bridge_group_order(groups)
    except ValueError as exc:
        return decline(str(exc))
    geometry = {b: (min(out.col[d] for d in groups if groups[d] == b),
                    max(out.col[d] for d in groups if groups[d] == b)) for b in group_order}
    if out.block_boxes:
        out.block_boxes = {b: (*geometry[b], min(out.row[d] for d in groups if groups[d] == b),
                               max(out.row[d] for d in groups if groups[d] == b)) for b in geometry}
    if out.blocks:
        out.blocks = [(b, sorted(d for d in groups if groups[d] == b)) for b in geometry]
    report.update(applied=True, source_sha256=source_hash, path=path,
                  source_directions={d: list(v) for d, v in directions.items()},
                  source_proof=proof, driver_members=sorted(driver), output_members=sorted(output),
                  insertion_boundary=boundary, inserted_columns=k, common_row=row, median_target=target,
                  before={"row": dict(pl.row), "col": dict(pl.col)},
                  after={"row": dict(out.row), "col": dict(out.col)},
                  placement_override=True, source_hierarchy_changed=False)
    out.compensation_bridge_report = report
    if row_mode == "gain_drain_side":
        out._compensation_row_mode = row_mode
        out._compensation_drain_geometry = physical
    out._compensation_bridge_binding = (source_hash, _compensation_geometry_signature(out, geometry, groups))
    return out, geometry, groups


def placement(ctx, state: PState, cfg):
    from n2s.layout_contracts import required, validate_reference_context
    from .reference_layout import plan_reference_layout, guard_reference_grid, reject
    validate_reference_context(ctx)
    if required(ctx) and state.fixed is not None:
        reject(ctx, "fixed_template")
    if state.fixed is not None:       # a template placement: rows, columns, orientations and alignment as given
        pl = copy.deepcopy(state.fixed)
        return compensation_bridge(ctx, pl, {"template": (0, pl.n_cols - 1)},
                                   {d: "template" for d in pl.row}, fixed=True, cfg=cfg)
    # round 7 (cmp-place B): the halves are kept in the composition of an intent proposal's state (conv)
    pl, geom, block_of = compose(ctx, state, align_rows=cfg.align_rows, coaxial=getattr(cfg, "coaxial", False),
                                 keep_halves=getattr(cfg, "keep_halves", False) and getattr(state, "conv", False),
                                 branch_cols=getattr(cfg, "branch_cols", False),        # round 7 (flag branchcols)
                                 branch_rows=getattr(cfg, "branch_rows", False),        # round 7 (flag branchrows)
                                 rungs=getattr(cfg, "rungs", False))
    pl, geom, block_of = plan_reference_layout(ctx, state, pl, geom, block_of, cfg)
    orient(ctx, pl, state, cfg.gate_side, mirror_face=getattr(cfg, "mirror_face", False),
           face_lock=getattr(cfg, "face_lock", False), split_stack=getattr(cfg, "split_stack", False),
           quad=getattr(cfg, "quad", False))
    if getattr(pl, "rung_dirs", None):        # round 7 (rungs): each member's left pin towards its left neighbour
        orient_rungs(ctx, pl)
    if getattr(cfg, "inv_column", False):
        # round 7 (R4): for realize - a feedback element's end on the column's middle node faces the column
        # (Placement.toward), and the column's input port enters at the free end of the two-terminal element(s) on
        # its net (Placement.port_ends: one element - in line with it; two in one column - midway between them)
        cols = inverter_columns(ctx)
        pl.toward = {f: X for X, _, _, _, _, fb, _ in cols for f in fb if f in pl.col}
        pl.port_ends = {inp: tuple(sorted(d.name for d in ctx.c.devices if d.kind in ("res", "cap", "ind")
                                          and inp in d.pins.values() and d.name in pl.col))
                        for _, _, _, _, inp, _, _ in cols}
        pl.port_ends = {n: e for n, e in pl.port_ends.items() if e}
    if getattr(cfg, "bias_tee", False):
        # round 7 (R4, biastee): a bias-tee port is a vertical pin above (below) its resistor (Placement.port_updown)
        pl.port_updown = {bias: ("U" if w == "top" else "D") for t, (w, bias) in bias_tees(ctx).items()
                          if t in pl.col}
    far = getattr(ctx, "_r7_split_far", None) if getattr(cfg, "side_split", False) else None
    if far:
        # round 7 (latch-side, flag sidesplit): a side-out stage is joined to its driver by name (n2s.intent: the
        # nets it shares with its driving stages); realize wires each block's piece and names it once (split_wired)
        sp = {n: f for n, f in sorted(far.items()) if any(d in pl.col for d in f)}
        if sp:
            pl.split_nets = {**(getattr(pl, "split_nets", None) or {}), **sp}
            pl.split_wired = frozenset(sp)
    if getattr(cfg, "bias_names", False) and getattr(ctx, "_r7_bias_split", None):
        # round 7 (flag biasnames): bias voltages joined by name (n2s.intent.bias_split_nets) - realize draws the
        # generator's piece and the other blocks' gate bars as two wired pieces, each named once
        pl.split_named = {n: frozenset(devs) for n, devs in sorted(ctx._r7_bias_split.items())}
    pl, geom, block_of = compensation_bridge(ctx, pl, geom, block_of, cfg=cfg)
    guard_reference_grid(ctx, state, pl, geom, block_of, cfg)
    return pl, geom, block_of


def placement_hash(pl) -> str:
    items = sorted((d, pl.row[d], pl.col[d], bool(pl.flipH.get(d))) for d in pl.row)
    if getattr(pl, "align", None) or getattr(pl, "port_vertical", False) or getattr(pl, "split_nets", None):
        # template placements (round 5, review 2; round 6 primitive cells); engine placements hash as before
        items = [items, pl.status, sorted((d, i.upper, i.lower, i.vertical) for d, i in pl.info.items()),
                 [repr(r) for r in (pl.align or [])], bool(getattr(pl, "port_vertical", False)),
                 sorted(getattr(pl, "split_nets", None) or {})]
    if getattr(pl, "glyph_flips", None):          # round 7 (logicloop / converge): gate-glyph flips (incl. vertical)
        items = [items, pl.glyph_flips]
    bridge = getattr(pl, "_compensation_bridge_binding", None)
    if bridge is not None:                       # A109 only: default hash bytes stay unchanged
        items = [items, "compensation_bridge", bridge[0],
                 sorted((d, pl.info[d].upper, pl.info[d].lower, pl.info[d].vertical,
                         bool(pl.flipV.get(d)), nets) for d, nets in pl.rung_dirs.items())]
    if getattr(pl, "_compensation_row_mode", None) == "gain_drain_side":
        items = [items, "gain_drain_side", pl._compensation_drain_geometry]
    reference = getattr(pl, "_reference_layout_binding", None)
    if reference is not None:
        items = [items, "reference_layout", reference]
    return hashlib.sha256(repr(items).encode()).hexdigest()[:16]


# --------------------------------------------------------------------------------------------- moves (M10)
def _half0_first(p, hv):
    """Round 7 (cmp-place B): pair p with its half-0 member first when both halves are known (else as given)."""
    if p[0] in hv and p[1] in hv and hv[p[0]] == 1 and hv[p[1]] == 0:
        return (p[1], p[0])
    return p


def device_moves(ctx, state: PState, pl, block_of, dscore):
    """Device-level moves of the language: swap two same-kind non-paired devices in one leaf row; swap two
    symmetric pairs (same leaf, same axis group) as units; flip a non-paired device's gate side. Ordered by crossing
    participation (descending), ties canonical."""
    rank = ctx.rank
    paired = {d for p in state.pairs.all_pairs() for d in p}
    moves = []
    gi = {}
    for k, grp in enumerate(ctx.groups):
        for p in grp:
            gi[tuple(sorted(p))] = k
    # round 7 (cmp-place B): halves (set only under the keep_halves flag) kept by the moves of a conv state
    hv = (getattr(ctx, "_r7_halves", None) or {}) if getattr(state, "conv", False) else {}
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
                sc = sum(dscore.get(d, 0) for d in p + q)
                # round 7 (cmp-place B): two pairs trade places half by half (half-0 member with half-0 member)
                moves.append((sc, ("pairswap", b, _half0_first(p, hv), _half0_first(q, hv))))
    faced = getattr(pl, "faced", ())          # round 7 (face_lock): a facing current mirror is never flipped apart
    faced = set(faced) | set(getattr(pl, "split_locked", ()))   # round 7 (split_stack): nor a split transistor
    for d in sorted(pl.info, key=lambda d: rank[d]):
        if d in paired or d in faced or not pl.info[d].flippable:
            continue
        moves.append((dscore.get(d, 0), ("flip", d, bool(pl.flipH.get(d, False)))))
    return moves


def block_moves(ctx, state: PState, bscore):
    """Block-level moves (no CP-SAT; leaves reused): swap two adjacent main-band blocks; move a block to the top or
    bottom band; mirror a block."""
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
    """Route-only move: never calls CP-SAT; the child inherits the parent's pair set."""
    from dataclasses import replace
    s = state.clone()
    kind = mv[0]
    if kind == "swap":
        _, b, x, y = mv
        lf = s.leaves[b].copy()
        lf.col[x], lf.col[y] = lf.col[y], lf.col[x]
        s.leaves[b] = lf
        fx, fy = s.flips.pop(x, None), s.flips.pop(y, None)
        if fy is not None:
            s.flips[x] = fy
        if fx is not None:
            s.flips[y] = fx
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
        _, x, y = mv
        o = list(s.arr.order)
        i, j = o.index(x), o.index(y)
        o[i], o[j] = o[j], o[i]
        s.arr = replace(s.arr, order=tuple(o))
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
        s.arr = replace(a, order=order, top=top, bottom=bottom)
    elif kind == "bmirror":
        b = mv[1]
        s.arr = replace(s.arr, mirror=s.arr.mirror ^ {b})
    else:
        raise ValueError(mv)
    return s


# --------------------------------------------------------------------------------------------- compose-only proxy
def pin_positions(ctx, pl):
    """{net: [(x, y), ...]} for non-rail nets from the slot placement and orientation, using the realize symbol
    geometry (no routing)."""
    from n2s.realize import OX, OY, PX, PY, choose_symbol
    rails = {"gnd": sorted({n for n in ctx.c.nets() if n in ctx.rm.ground}),
             "vdd": sorted({n for n in ctx.c.nets() if n in ctx.rm.supply})}
    out = defaultdict(list)
    rung = getattr(pl, "rung_dirs", None) or {}       # round 7 (rungs): rung members in their horizontal glyphs
    for d in ctx.c.devices:
        info = pl.info[d.name]
        sym, pm = choose_symbol(d, info, rails, rung=d.name in rung)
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
            if d.name in rung and sym.name.startswith("sw_") and pl.flipV.get(d.name):
                x0, y0, fv = xc - sym.w // 2, top, True
        else:
            x0, y0 = xc - sym.w // 2, top
        for srole, drole in pm.items():
            net = d.pins[drole]
            if net in ctx.rm.rails:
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
                d = abs(pts[j][0] - pts[i][0]) + abs(pts[j][1] - pts[i][1])
                if d < best[i][0]:
                    best[i] = (d, j)
    return segs


def _x(s1, s2):
    (a1, b1), (a2, b2) = s1, s2
    if a1[1] == b1[1] and a2[0] == b2[0]:
        hh, v = (a1, b1), (a2, b2)
    elif a1[0] == b1[0] and a2[1] == b2[1]:
        hh, v = (a2, b2), (a1, b1)
    else:
        return 0
    y, x = hh[0][1], v[0][0]
    hx0, hx1 = sorted((hh[0][0], hh[1][0]))
    vy0, vy1 = sorted((v[0][1], v[1][1]))
    return 1 if (hx0 < x < hx1 and vy0 < y < vy1) else 0


def proxy_score(ctx, pl, block_of):
    """(straight-line crossings of per-net pin MSTs (L-shaped), inter-block HPWL) -- compose-only, no routing."""
    pins = pin_positions(ctx, pl)
    segs = {n: _mst_L(sorted(p)) for n, p in sorted(pins.items())}
    names = sorted(segs)
    X = 0
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            for s1 in segs[a]:
                for s2 in segs[b]:
                    X += _x(s1, s2)
    hp = 0
    for n, p in pins.items():
        devs = {d.name for d in ctx.c.devices if n in d.pins.values()}
        if len({block_of.get(d) for d in devs}) >= 2 and len(p) >= 2:
            xs, ys = [q[0] for q in p], [q[1] for q in p]
            hp += (max(xs) - min(xs)) + (max(ys) - min(ys))
    return X, hp


__all__ = ["LeafSpec", "Leaf", "LeafCache", "PlacementBug", "leaf_budget", "witness", "solve_leaf", "leaf_spec",
           "PState", "block_leaf_specs", "make_state", "make_flat_state", "compose", "orient", "placement",
           "placement_hash", "device_moves", "block_moves", "apply_move", "pin_positions", "proxy_score"]
