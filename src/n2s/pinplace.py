"""Pinned placement (round 7): realise a drawing's arrangement exactly, in slot terms.

The CP-SAT placer (place.py) treats a plan's rows / cols as soft targets (W_PLAN 6 against W_ORDER 60, W_SYM 40), so
on medium and complex circuits its structural terms win and a drawn arrangement is not kept. A plan with
`"pin": true` is placed here instead, without any optimisation:

  rows / cols   HARD slots. Every device keeps its drawn row and column order; devices drawn in one row (column) stay
                in one row (column). Two devices given the same (row, col) cell are split deterministically along the
                axis where their drawn centres (plan["xy"]) differ more: new columns (rows) are inserted at that cell,
                the split devices take them in drawn order, every other device of that column (row) joins the new
                column (row) nearest to its own drawn centre, and every other device keeps its relative order.
                Without drawn centres the cell is split into columns in name order. Empty rows / columns are dropped.
                A device the plan gives no slot (e.g. one a draft left out) goes next to its connected neighbours
                (median row / column), in a new column when that cell is taken.
  orient        per transistor (MOS, BJT, JFET): gate / base side (-> flipH; every transistor with a requested side is
                in Placement.fixed, so realize never re-optimises it) and flip_v (drawn upside down; MOS / BJT only).
  axis          per two-terminal part {dev: "V" | "H"}: drawn vertically or horizontally (DevInfo.vertical). Only
                res / cap / ind / diode have a horizontal symbol; a horizontal source stays vertical (reported).
  first         per two-terminal part {dev: role}: the pin drawn on top (V) or on the left (H) (the 'first' of
                drawing.orientation_descriptor), so the drawn direction is kept too.
  flip_h        per block (sub-circuit) {dev: bool}: drawn mirrored left/right.
  xy            {dev: [x, y]}: drawn device centres in device pitches; only used to split shared cells.
  port_side, pairs, label_nets   as for the placer (Placement.port_sides / pairs; label nets are engine7's).

No automatic island-bridge labels are added (the drawing's own label decisions are in plan["label_nets"]). Rails,
upper / lower nets and the symmetric-pair mirroring of transistors without a requested side come from the same code as
the placer (place.analyze_devices, place._choose_orientations), so realize sees an ordinary Placement.

`pin_place(c, st, plan)` returns that Placement (status "pinned"); its `pin_report` lists what was split, filled in
or not honourable. engine7.realize_plan calls it when plan.get("pin") is true and records the report in
Realized.info. Plans without "pin" never reach this module.
"""
from __future__ import annotations

from .netlist import Circuit, is_ground, is_supply

PIN_KEYS = ("pin", "axis", "first", "flip_h", "xy")
PIN_DEVICE_KEYS = ("axis", "first", "flip_h", "xy")          # keyed by device name
PIN_SCHEMA = {
    "pin": {"type": "boolean",
            "description": "rows / cols are hard slots: the drawn arrangement is kept exactly (no placer)"},
    "axis": {"type": "object", "description": "two-terminal parts: drawn vertically (V) or horizontally (H)",
             "additionalProperties": {"type": "string", "enum": ["V", "H"]}},
    "first": {"type": "object", "description": "two-terminal parts: the pin role drawn on top (V) or on the left (H)",
              "additionalProperties": {"type": "string", "enum": ["p", "n", "a", "k"]}},
    "flip_h": {"type": "object", "description": "blocks drawn mirrored left/right",
               "additionalProperties": {"type": "boolean"}},
    "xy": {"type": "object", "description": "drawn device centres in device pitches (splits devices sharing a slot)",
           "additionalProperties": {"type": "array", "minItems": 2, "maxItems": 2, "items": {"type": "number"}}},
}
TWO_TERMINAL = ("res", "cap", "ind", "diode", "vsrc", "isrc", "cccs", "ccvs")
HORIZONTAL_OK = ("res", "cap", "ind", "diode")                # kinds with a horizontal symbol (symbols.LIB *_h)
TRANSISTORS = ("nmos", "pmos", "npn", "pnp", "njfet", "pjfet")
FLIP_V_OK = ("nmos", "pmos", "npn", "pnp")                    # transistors realize can draw upside down
PRIMITIVE = TRANSISTORS + TWO_TERMINAL + ("vcvs", "vccs", "switch")


def two_roles(kind: str) -> tuple:
    """(first, second) pin role of a two-terminal part's symbol: the first is on top (vertical) / left (horizontal)."""
    return ("a", "k") if kind == "diode" else ("p", "n")


def _int(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    if isinstance(v, float) and v.is_integer():
        return int(v)
    return None


def _xy(v):
    try:
        x, y = float(v[0]), float(v[1])
    except (TypeError, ValueError, IndexError, KeyError):
        return None
    return (x, y)


# ============================================================================================ slots
def split_collisions(row: dict, col: dict, xy: dict | None = None) -> list[dict]:
    """Split every cell shared by several devices (in place on `row` / `col`); returns the splits in order:
    {"cell": [r, c], "devices": [...in the new order], "axis": "col" | "row"}.

    The first shared cell (by row, then column) is split along the axis where its devices' drawn centres differ more
    (columns on a tie or without centres for all of them): k devices -> k adjacent columns (rows) in drawn order (name
    order without centres); later columns (rows) shift by k - 1; the other devices of the split column (row) take the
    new column (row) nearest to their own drawn centre (the first one without a centre). Repeats until no cell is
    shared; a split never makes a new shared cell, so it ends."""
    xy = xy or {}
    splits = []
    while True:
        cells: dict = {}
        for d in sorted(row):
            cells.setdefault((row[d], col[d]), []).append(d)
        shared = sorted((k, v) for k, v in cells.items() if len(v) > 1)
        if not shared:
            return splits
        (r, c), ds = shared[0]
        known = all(d in xy for d in ds)
        if known:
            sx = max(xy[d][0] for d in ds) - min(xy[d][0] for d in ds)
            sy = max(xy[d][1] for d in ds) - min(xy[d][1] for d in ds)
            axis = "col" if sx >= sy else "row"
        else:
            axis = "col"
        k_ax = 0 if axis == "col" else 1
        order = sorted(ds, key=lambda d: (xy[d][k_ax], xy[d][1 - k_ax], d)) if known else sorted(ds)
        coord = col if axis == "col" else row
        line = c if axis == "col" else r
        others = sorted(d for d in coord if coord[d] == line and d not in ds)
        k = len(order)
        for d in coord:
            if coord[d] > line:
                coord[d] += k - 1
        for i, d in enumerate(order):
            coord[d] = line + i
        for d in others:
            if known and d in xy:
                v = xy[d][k_ax]
                i = min(range(k), key=lambda j: (abs(xy[order[j]][k_ax] - v), j))
            else:
                i = 0
            coord[d] = line + i
        splits.append({"cell": [r, c], "devices": order, "axis": axis})


def compact(vals: dict) -> dict:
    """Dense ranks 0.. of the used values (empty rows / columns dropped)."""
    used = {v: i for i, v in enumerate(sorted(set(vals.values())))}
    return {d: used[v] for d, v in vals.items()}


def _neighbours(c: Circuit) -> dict:
    """device -> devices sharing a non-rail net with it (sorted)."""
    by_net: dict = {}
    for d in c.devices:
        for n in set(d.pins.values()):
            if n and not (is_ground(n) or is_supply(n)):
                by_net.setdefault(n, set()).add(d.name)
    out = {d.name: set() for d in c.devices}
    for ds in by_net.values():
        for d in ds:
            out[d] |= ds - {d}
    return {d: sorted(v) for d, v in out.items()}


def _median(vals: list) -> int:
    vals = sorted(vals)
    return vals[(len(vals) - 1) // 2]


def pin_slots(c: Circuit, rows: dict | None, cols: dict | None, xy: dict | None = None) -> tuple[dict, dict, dict]:
    """(row, col, report): one free (row, col) slot per device of `c`, dense from 0, from the plan's rows / cols kept
    as hard slots (see split_collisions); devices without a full slot are filled in next to their neighbours.
    report = {"splits": [...], "filled": {dev: {"row": r, "col": c, "from": "plan row" | ...}}, "ignored": [...]}."""
    names = [d.name for d in c.devices]
    known = set(names)
    ignored = []
    row, col = {}, {}
    for src, dst, key in ((rows, row, "rows"), (cols, col, "cols")):
        for d, v in (src or {}).items():
            iv = _int(v)
            if d not in known or iv is None:
                ignored.append({"key": key, "dev": d, "value": v})
                continue
            dst[d] = iv
    pts = {d: p for d, p in ((d, _xy(v)) for d, v in (xy or {}).items()) if d in known and p is not None}
    full = [d for d in names if d in row and d in col]
    r0 = {d: row[d] for d in full}
    c0 = {d: col[d] for d in full}
    splits = split_collisions(r0, c0, pts)
    # devices without a full slot: a plan row / column they do have is kept (as the line of the planned devices with
    # that value, or a new line between); the rest goes next to their placed neighbours (median), in a new column
    # right of that cell when it is taken. Fractional lines are new lines; compaction makes them integers.
    orig_r = {d: row[d] for d in full}
    orig_c = {d: col[d] for d in full}
    nbr = _neighbours(c)
    filled = {}
    todo = [d for d in names if d not in r0]
    while todo:
        # the device with the most placed neighbours first (then name): deterministic, grows from the drawing
        todo.sort(key=lambda d: (-sum(o in r0 for o in nbr[d]), d))
        d = todo.pop(0)
        placed = [o for o in nbr[d] if o in r0]
        if d in row and orig_r:
            rr, how_r = _line_of(row[d], orig_r, r0), "plan row"
        elif placed:
            rr, how_r = _median([r0[o] for o in placed]), "neighbours"
        else:
            rr, how_r = 0, "default"
        if d in col and orig_c:
            cc, how_c = _line_of(col[d], orig_c, c0), "plan col"
        elif placed:
            cc, how_c = _median([c0[o] for o in placed]), "neighbours"
        else:
            cc, how_c = (max(c0.values()) + 1 if c0 else 0), "new column"
        taken = {(r0[o], c0[o]) for o in r0}
        step = 0.5
        while (rr, cc) in taken:           # a new column right of the target (before the next one)
            cc += step
            step /= 2
            how_c = how_c.split(" +")[0] + " + new column"
        r0[d], c0[d] = rr, cc
        filled[d] = {"from": f"{how_r} / {how_c}"}
    if r0:
        r0, c0 = compact(r0), compact(c0)
    for d, f in filled.items():
        f["row"], f["col"] = r0[d], c0[d]
    return r0, c0, {"splits": splits, "filled": filled, "ignored": ignored}


def _line_of(v, orig: dict, now: dict):
    """The current line (row or column) for plan value `v`: that of the planned devices whose plan value is v, else
    a new line just after the planned devices with smaller values (before all when there are none)."""
    same = [now[d] for d in orig if orig[d] == v]
    if same:
        return min(same)
    lo = [now[d] for d in orig if orig[d] < v]
    return max(lo) + 0.5 if lo else min(now.values()) - 0.5


# ============================================================================================ placement
def pin_place(c: Circuit, st=None, plan: dict | None = None):
    """Placement of `c` with the plan's arrangement as hard slots and its orientations as given (module doc)."""
    from .place import (
        Placement,
        _choose_orientations,
        _with_plan_pairs,
        analyze_devices,
        plan_pairs,
        requested_flip_v,
        requested_gate,
        symmetry_groups,
    )
    from .recognize import recognize

    st = st or recognize(c)
    plan = plan or {}
    names = [d.name for d in c.devices]
    by = {d.name: d for d in c.devices}
    orient = dict(plan.get("orient") or {})
    infos, _lvl = analyze_devices(c, orient)
    row, col, rep = pin_slots(c, plan.get("rows"), plan.get("cols"), plan.get("xy"))
    pl = Placement(row=row, col=col, info=infos, n_rows=max(row.values(), default=-1) + 1,
                   n_cols=max(col.values(), default=-1) + 1, status="pinned", objective=0.0, solve_time=0.0)
    extra_pairs = plan_pairs(plan, set(names))
    st2 = _with_plan_pairs(st, extra_pairs)
    groups, _ = symmetry_groups(st2, c)
    _choose_orientations(c, pl, st2, groups, orient)          # sides of transistors the plan leaves open; fixed set
    unsupported = []
    for d in names:
        if requested_flip_v(orient, d) and infos[d].upper is not None:
            if by[d].kind in FLIP_V_OK or by[d].kind in TWO_TERMINAL:
                pl.flipV[d] = True
            else:
                unsupported.append({"dev": d, "what": "orient.flip_v", "why": f"{by[d].kind} has no upside-down "
                                                                                "drawing in the engine"})
    # JFETs: the gate side as drawn (realize mirrors any symbol by flipH; JFETs are not in the flip optimiser)
    for d in names:
        if by[d].kind in ("njfet", "pjfet"):
            g = requested_gate(orient, d)
            if g is not None:
                pl.flipH[d] = g == "R"
                pl.fixed.add(d)
    # two-terminal parts: axis and drawn direction
    axis = plan.get("axis") or {}
    first = plan.get("first") or {}
    for d in names:
        dev, inf = by[d], infos[d]
        if dev.kind not in TWO_TERMINAL or len(dev.pins) != 2:
            if d in axis or d in first:
                unsupported.append({"dev": d, "what": "axis/first", "why": f"{dev.kind} is not a two-terminal part"})
            continue
        r1, r2 = two_roles(dev.kind)
        if r1 not in dev.pins or r2 not in dev.pins:
            continue
        ax = str(axis.get(d) or "").upper()[:1]
        if ax == "H" and dev.kind not in HORIZONTAL_OK:
            unsupported.append({"dev": d, "what": "axis H", "why": f"no horizontal {dev.kind} symbol; drawn vertical"})
            ax = "V"
        if ax == "H":
            inf.vertical = False
        elif ax == "V":
            inf.vertical = True
        f = first.get(d)
        if f is not None and f not in (r1, r2):
            unsupported.append({"dev": d, "what": "first", "why": f"{f!r} is not a pin role of {d} ({r1}/{r2})"})
            f = None
        if inf.vertical:
            top = f
            if top is None and ax == "V" and inf.upper is None:
                top = r1                                     # vertical requested, no direction given: symbol default
            if top is not None:
                bot = r2 if top == r1 else r1
                inf.upper, inf.lower = dev.pins[top], dev.pins[bot]
                pl.flipV[d] = top == r2                      # upside-down rail markers where the drawing needs them
        elif f is not None:
            pl.flipH[d] = f == r2                            # the first role drawn on the right
            pl.fixed.add(d)                                  # realize keeps the side (no p-towards-neighbours flip)
    # blocks drawn mirrored
    for d, v in (plan.get("flip_h") or {}).items():
        if d not in by:
            continue
        if by[d].kind in PRIMITIVE:
            unsupported.append({"dev": d, "what": "flip_h", "why": "only blocks take flip_h (transistors: orient.gate, "
                                                                    "two-terminal parts: first)"})
            continue
        pl.flipH[d] = bool(v)
    pl.pairs = list(extra_pairs)
    pl.port_sides = dict(plan.get("port_side") or {})
    pl.auto_labels = set()
    pl.n_islands = 1
    rep["unsupported"] = unsupported
    rep["n_rows"], rep["n_cols"] = pl.n_rows, pl.n_cols
    pl.pin_report = rep
    return pl
