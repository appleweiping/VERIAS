"""Pinned placement (round 7): realise a drawing's arrangement exactly, in slot terms.

The CP-SAT placer (place.py) treats a plan's rows / cols as soft targets (W_PLAN 6 against W_ORDER 60, W_SYM 40), so
on medium and complex circuits its structural terms win and a drawn arrangement is not kept. A plan with
`"pin": true` is placed here instead, without any optimisation:

  rows / cols   HARD slots: every device keeps its drawn row and column order. Two devices given the same (row, col)
                cell are split deterministically along the axis where their drawn centres (plan["xy"]) differ more:
                new columns (rows) are inserted at that cell and the split devices take them in drawn order. Every
                other device of that column (row) joins the new column (row) nearest to its own drawn centre (the
                first one without a centre), so a split CAN break a drawn column (row) into several; each split in
                pin_report["splits"] lists who joined which line ("joined"). Every other device keeps its relative
                order. Without drawn centres the cell is split into columns in name order. Empty rows / columns are
                dropped. A device the plan gives no slot (e.g. one a draft left out) goes next to its connected
                neighbours (median row / column), in a new column when that cell is taken. A block whose symbol is
                taller (wider) than even the largest pitch of the exactness ladder gets empty rows below (columns
                beside) it when it would cover another device's slot (pin_report["room"]).
  orient        per transistor (MOS, BJT, JFET): gate / base side (-> flipH; every transistor with a requested side is
                in Placement.fixed, so realize never re-optimises it) and flip_v (drawn upside down; MOS / BJT only).
  axis          per two-terminal part {dev: "V" | "H"}: drawn vertically or horizontally (DevInfo.vertical). Only
                res / cap / ind / diode have a horizontal symbol; a horizontal source stays vertical (reported).
  first         per two-terminal part {dev: role}: the pin drawn on top (V) or on the left (H) (the 'first' of
                drawing.orientation_descriptor), so the drawn direction is kept too; per switch: the pin drawn on the
                left (the engine's switch is horizontal). A vertical part with a ground pin on top or a supply pin at
                the bottom gets its rail marker drawn upside down (Placement.flipV, realize._place_rail_upside).
                A value may also be the net on one of the part's pins (first_role).
                axis / first are SOFT_KEYS too: the soft placer honours them for the parts they name, with the same
                helper (two_terminal_pose; readability step s2), so they are not pin-only keys (PIN_ONLY_KEYS).
  flip_h        per block (sub-circuit) {dev: bool}: drawn mirrored left/right.
  xy            {dev: [x, y]}: drawn device centres in device pitches; only used to split shared cells.
  not_carried   [{dev, what, why}]: drawn intent the plan cannot express (e.g. a transistor drawn rotated by 90
                degrees); copied into pin_report["unsupported"] so an adherence figure cannot hide it.
  port_side, pairs, label_nets   as for the placer (Placement.port_sides / pairs; label nets are engine7's).

No automatic island-bridge labels are added (the drawing's own label decisions are in plan["label_nets"]). Rails,
upper / lower nets and the symmetric-pair mirroring of transistors without a requested side come from the same code as
the placer (place.analyze_devices, place._choose_orientations), so realize sees an ordinary Placement.

`pin_place(c, st, plan)` returns that Placement (status "pinned"); its `pin_report` lists what was split, filled in,
ignored (malformed or unknown entries, with their key) or not honourable, and the realised slots. engine7.realize_plan
calls it when plan.get("pin") is true and the plan gives a full slot to at least PIN_MIN_COVERAGE of the devices
(pin_coverage; below that the pin is refused and the soft placer draws the plan), and records the report in
Realized.info. Plans without "pin" never reach this module.
"""
from __future__ import annotations

import math
from fractions import Fraction

from .netlist import Circuit, is_ground, is_supply

PIN_KEYS = ("pin", "axis", "first", "flip_h", "xy", "not_carried")
PIN_DEVICE_KEYS = ("axis", "first", "flip_h", "xy")          # keyed by device name
# pin keys the soft (CP-SAT) placer honours as well (readability step s2, spec C3): two_terminal_pose is shared by
# pin_place and place._place_single, and they are model-facing plan keys (n2s.studio.tools.MODEL_PLAN_KEYS)
SOFT_KEYS = ("axis", "first")
PIN_ONLY_KEYS = tuple(k for k in PIN_KEYS if k not in SOFT_KEYS)
PIN_MIN_COVERAGE = 0.5          # share of devices with a full (row, col) plan slot below which a pin is refused
PIN_SCHEMA = {
    "pin": {"type": "boolean",
            "description": "rows / cols are hard slots: the drawn arrangement is kept exactly (no placer)"},
    "axis": {"type": "object", "description": "two-terminal parts (R, C, L, diode; sources are vertical): drawn "
                                              "vertically (V) or horizontally (H)",
             "additionalProperties": {"type": "string", "enum": ["V", "H"]}},
    "first": {"type": "object", "description": "two-terminal parts: the pin drawn on top (V) or on the left (H), as "
                                               "its role (p/n; diode a/k) or the net on that pin; switches: the pin "
                                               "drawn on the left",
              "additionalProperties": {"type": "string"}},
    "flip_h": {"type": "object", "description": "blocks drawn mirrored left/right",
               "additionalProperties": {"type": "boolean"}},
    "xy": {"type": "object", "description": "drawn device centres in device pitches (splits devices sharing a slot)",
           "additionalProperties": {"type": "array", "minItems": 2, "maxItems": 2, "items": {"type": "number"}}},
    "not_carried": {"type": "array", "description": "drawn intent the plan cannot carry (reported, not drawn)",
                    "items": {"type": "object", "required": ["dev", "what"],
                              "properties": {"dev": {"type": "string"}, "what": {"type": "string"},
                                             "why": {"type": "string"}}}},
}
TWO_TERMINAL = ("res", "cap", "ind", "diode", "vsrc", "isrc", "cccs", "ccvs")
HORIZONTAL_OK = ("res", "cap", "ind", "diode")                # kinds with a horizontal symbol (symbols.LIB *_h)
TRANSISTORS = ("nmos", "pmos", "npn", "pnp", "njfet", "pjfet")
FLIP_V_OK = ("nmos", "pmos", "npn", "pnp")                    # transistors realize can draw upside down
FLIP_H_OK = ()                  # primitives that take flip_h besides blocks (none: a mirrored vcvs / vccs symbol puts
                                # its control pins under its label, so they do not route)
FIRST_KINDS = TWO_TERMINAL + ("switch",)                      # kinds that take `first`
ROLE_NAMES = ("p", "n", "a", "k")                             # the pin roles a `first` value can name
PRIMITIVE = TRANSISTORS + TWO_TERMINAL + ("vcvs", "vccs", "switch")
MAX_WALK = 4096                 # fill: steps of the walk to a free cell before a far-right column is used instead


def two_roles(kind: str) -> tuple:
    """(first, second) pin role of a two-terminal part's (or switch's) symbol: the first is on top (vertical) / left
    (horizontal)."""
    return ("a", "k") if kind == "diode" else ("p", "n")


def first_role(dev, value) -> tuple:
    """(role, why) of a plan's `first` value for `dev` (a two-terminal part or a switch): the value itself when it is
    one of the two pin roles (two_roles), else the role of the one pin whose net the value names (exactly, else
    case-insensitively unless the value is a pin-role name: "a" on a capacitor is a wrong role, not net A), so a plan
    can name the net it wants on top / on the left (first {"R1": "VDD"}). role is None when the value names neither,
    or a net on both pins; `why` then says so."""
    r1, r2 = two_roles(dev.kind)
    if value in (r1, r2):
        return value, ""
    nets = {r: dev.pins.get(r) for r in (r1, r2)}
    if isinstance(value, str) and value:
        tests = [lambda n: n == value]
        if value not in ROLE_NAMES:
            tests.append(lambda n: n.casefold() == value.casefold())
        for same in tests:
            hit = [r for r in (r1, r2) if isinstance(nets[r], str) and same(nets[r])]
            if len(hit) == 1:
                return hit[0], ""
            if len(hit) == 2:
                return None, f"net {value!r} is on both pins of {dev.name}: give a pin role ({r1}/{r2})"
    return None, (f"{value!r} is not a pin role of {dev.name} ({r1}/{r2}) nor the net of one of its pins "
                  f"({nets[r1]} / {nets[r2]})")


def two_terminal_pose(c: Circuit, infos: dict, axis: dict | None, first: dict | None, every: bool = False) -> tuple:
    """Two-terminal axis and drawn direction, and switch direction (plan keys `axis` / `first`); shared by pinned
    placement (pin_place, every=True) and the soft placer (place._place_single; readability step s2, spec C3).

    Before placement, in place on `infos` (place.analyze_devices' DevInfo per device):
      axis V / H   the part is drawn vertically / horizontally (DevInfo.vertical); only HORIZONTAL_OK kinds have a
                   horizontal symbol (a horizontal source stays vertical, reported);
      first        the pin drawn on top (vertical) / on the left (horizontal): a pin role or the net of one pin
                   (first_role). A vertical part with `first`, or with axis V and no current-flow direction of its own
                   (then the symbol's first pin), gets upper / lower = the nets of its top / bottom pin, so it joins
                   the placer's current-flow rows and vertical stacks.
    Returns (post, unsupported, ignored):
      post         {dev: {"flipV": bool[, "flipH": bool]}} for apply_pose after placement. flipV only decides a
                   two-terminal part's rail markers (upside down where a rail is on the 'wrong' side of the drawn
                   direction: wrong_side_rail; False for a horizontal part); a horizontal part or a switch with
                   `first` gets flipH (its first role drawn on the right when that is the symbol's second pin) and is
                   FIXED, so realize's "p toward its connections" heuristic does not override it;
      unsupported  [{dev, what, why}] and ignored [{key, dev, value, why}], as in pin_report.
    every=False (the soft path) touches only the devices that `axis` or `first` names; every=True (pinned) also gives
    every other two-terminal part its rail-marker flipV. Devices the circuit lacks are skipped (a soft island
    sub-circuit sees the whole plan)."""
    axis, first = axis or {}, first or {}
    post: dict = {}
    unsupported, ignored = [], []
    for dev in c.devices:
        d = dev.name
        if not every and d not in axis and d not in first:
            continue
        inf = infos[d]
        if dev.kind == "switch":
            ax = str(axis.get(d) or "").upper()[:1]
            if ax == "V":
                unsupported.append({"dev": d, "what": "axis V", "why": "the engine's switch symbol is horizontal"})
            f = first.get(d)
            if f is not None:
                role, why = first_role(dev, f) if "p" in dev.pins and "n" in dev.pins else \
                    (None, f"{f!r} is not p or n of switch {d}")
                if role is not None:
                    post[d] = {"flipH": role == "n"}            # p drawn on the right
                else:
                    unsupported.append({"dev": d, "what": "first", "why": why})
            continue
        if dev.kind not in TWO_TERMINAL or len(dev.pins) != 2:
            if d in axis or d in first:
                unsupported.append({"dev": d, "what": "axis/first", "why": f"{dev.kind} is not a two-terminal part"})
            continue
        r1, r2 = two_roles(dev.kind)
        if r1 not in dev.pins or r2 not in dev.pins:
            continue
        ax = str(axis.get(d) or "").upper()[:1]
        if d in axis and ax not in ("V", "H"):
            ignored.append({"key": "axis", "dev": d, "value": axis[d], "why": "not V or H"})
        if ax == "H" and dev.kind not in HORIZONTAL_OK:
            unsupported.append({"dev": d, "what": "axis H", "why": f"no horizontal {dev.kind} symbol; drawn vertical"})
            ax = "V"
        if ax == "H":
            inf.vertical = False
        elif ax == "V":
            inf.vertical = True
        f = first.get(d)
        if f is not None:
            role, why = first_role(dev, f)
            if role is None:
                unsupported.append({"dev": d, "what": "first", "why": why})
            f = role
        if inf.vertical:
            top = f
            if top is None and ax == "V" and inf.upper is None:
                top = r1                                     # vertical requested, no direction given: symbol default
            if top is not None:
                bot = r2 if top == r1 else r1
                inf.upper, inf.lower = dev.pins[top], dev.pins[bot]
            # for a two-terminal part flipV only decides its rail markers: upside down where a rail is on the
            # 'wrong' side of the drawn direction (ground on top / supply at the bottom), as realize needs it
            post[d] = {"flipV": wrong_side_rail(inf.upper, inf.lower)}
        else:
            post[d] = {"flipV": False}
            if f is not None:
                post[d]["flipH"] = f == r2                   # the first role drawn on the right
    return post, unsupported, ignored


def apply_pose(pl, post: dict) -> None:
    """Set two_terminal_pose's `post` on a Placement after placement: flipV as given; flipH as given, and the device
    FIXED (realize keeps the side: no p-towards-neighbours flip)."""
    for d, a in post.items():
        if "flipV" in a:
            pl.flipV[d] = bool(a["flipV"])
        if "flipH" in a:
            pl.flipH[d] = bool(a["flipH"])
            pl.fixed.add(d)


def _int(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    if isinstance(v, float) and v.is_integer():
        return int(v)
    return None


def _xy(v):
    """(x, y) of a drawn centre [x, y] of two finite numbers, else None."""
    if not isinstance(v, (list, tuple)) or len(v) != 2 or any(isinstance(t, bool) for t in v):
        return None
    try:
        x, y = float(v[0]), float(v[1])
    except (TypeError, ValueError):
        return None
    if isinstance(v[0], (str, bytes)) or isinstance(v[1], (str, bytes)) or not (math.isfinite(x) and math.isfinite(y)):
        return None
    return (x, y)


def wrong_side_rail(upper, lower) -> bool:
    """A vertical part with a ground net on its top pin or a supply net on its bottom pin: realize draws such a
    rail marker upside down (on a straight stub) only for devices with Placement.flipV (realize._place_rail_upside)."""
    return bool((upper is not None and is_ground(upper)) or (lower is not None and is_supply(lower)))


# ============================================================================================ slots
def split_collisions(row: dict, col: dict, xy: dict | None = None) -> list[dict]:
    """Split every cell shared by several devices (in place on `row` / `col`); returns the splits in order:
    {"cell": [r, c], "devices": [...in the new order], "axis": "col" | "row", "joined": {other: split device}}.

    The first shared cell (by row, then column) is split along the axis where its devices' drawn centres differ more
    (columns on a tie or without centres for all of them): k devices -> k adjacent columns (rows) in drawn order (name
    order without centres); later columns (rows) shift by k - 1; the other devices of the split column (row) take the
    new column (row) nearest to their own drawn centre (the first one without a centre) - "joined" names, for each
    of them, the split device whose new line it joined, so a drawn line that ends up in several lines is visible.
    Repeats until no cell is shared; a split never makes a new shared cell, so it ends."""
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
        joined = {}
        for d in others:
            if known and d in xy:
                v = xy[d][k_ax]
                i = min(range(k), key=lambda j: (abs(xy[order[j]][k_ax] - v), j))
            else:
                i = 0
            coord[d] = line + i
            joined[d] = order[i]
        splits.append({"cell": [r, c], "devices": order, "axis": axis, "joined": joined})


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


def _median(vals: list):
    vals = sorted(vals)
    return vals[(len(vals) - 1) // 2]


def pin_slots(c: Circuit, rows: dict | None, cols: dict | None, xy: dict | None = None) -> tuple[dict, dict, dict]:
    """(row, col, report): one free (row, col) slot per device of `c`, dense from 0, from the plan's rows / cols kept
    as hard slots (see split_collisions); devices without a full slot are filled in next to their neighbours.
    report = {"splits": [...], "filled": {dev: {"row": r, "col": c, "from": "plan row" | ...}},
              "ignored": [{"key", "dev", "value", "why"}]}  (unknown devices, non-integer slots, malformed centres)."""
    names = [d.name for d in c.devices]
    known = set(names)
    ignored = []
    row, col = {}, {}
    for src, dst, key in ((rows, row, "rows"), (cols, col, "cols")):
        if src is not None and not isinstance(src, dict):
            ignored.append({"key": key, "dev": None, "value": src, "why": "not an object"})
            continue
        for d, v in (src or {}).items():
            iv = _int(v)
            if d not in known or iv is None:
                ignored.append({"key": key, "dev": d, "value": v,
                                "why": "unknown device" if d not in known else "not an integer"})
                continue
            dst[d] = iv
    pts = {}
    if xy is not None and not isinstance(xy, dict):
        ignored.append({"key": "xy", "dev": None, "value": xy, "why": "not an object"})
        xy = {}
    for d, v in (xy or {}).items():
        p = _xy(v)
        if d not in known or p is None:
            ignored.append({"key": "xy", "dev": d, "value": v,
                            "why": "unknown device" if d not in known else "not [x, y] of two finite numbers"})
            continue
        pts[d] = p
    full = [d for d in names if d in row and d in col]
    r0 = {d: row[d] for d in full}
    c0 = {d: col[d] for d in full}
    splits = split_collisions(r0, c0, pts)
    # devices without a full slot: a plan row / column they do have is kept (as the line of the planned devices with
    # that value, or a new line between); the rest goes next to their placed neighbours (median), in a new column
    # right of that cell when it is taken. Fractional lines are new lines (exact fractions: a walk to a free cell
    # always ends); compaction makes them integers.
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
        step, n = Fraction(1, 2), 0
        while (rr, cc) in taken:           # a new column right of the target (before the next one)
            n += 1
            if n > MAX_WALK:               # cannot happen with exact steps; a guard, reported
                cc, how_c = max(c0.values()) + 1, "new column (walk bound)"
                break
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
    return max(lo) + Fraction(1, 2) if lo else min(now.values()) - Fraction(1, 2)


def pin_coverage(c: Circuit, plan: dict | None) -> float:
    """Share of the circuit's devices that the plan gives a full integer (row, col) slot."""
    plan = plan or {}
    rows, cols = plan.get("rows"), plan.get("cols")
    if not isinstance(rows, dict) or not isinstance(cols, dict) or not c.devices:
        return 0.0
    n = sum(1 for d in c.devices if _int(rows.get(d.name)) is not None and _int(cols.get(d.name)) is not None)
    return n / len(c.devices)


# ============================================================================================ room for big blocks
def block_sizes(c: Circuit) -> dict:
    """block -> (w, h) of the symbol realize draws for it (n2s.realize.choose_symbol); primitives are at most one slot
    and are left out."""
    from .realize import block_name_widths, choose_symbol

    widths = block_name_widths(c)
    out = {}
    for d in c.devices:
        if d.kind in PRIMITIVE:
            continue
        try:
            sym, _pm = choose_symbol(d, None, None, widths)
        except Exception:  # noqa: BLE001 - no symbol, no size
            sym = None
        if sym is not None:
            out[d.name] = (sym.w, sym.h)
    return out


def make_room(row: dict, col: dict, sizes: dict, ladder=None, reach: int = 40, clear: int = 20) -> list:
    """Insert empty rows below / columns beside every block whose symbol does not fit one slot even at the largest
    pitch of the exactness ladder and would cover another device's slot (realize draws a block from its row's top
    downwards, centred on its column; `reach` is how far a neighbour's symbol extends from its column centre, `clear`
    the routing clearance). The number of lines is computed for the first pitch of the ladder. In place on row / col;
    returns [{"dev", "rows" | "cols": k, "after" | "before": line}]."""
    if ladder is None:
        from .engine7 import PITCH_LADDER as ladder
    (px0, py0), (pxm, pym) = ladder[0], (max(p[0] for p in ladder), max(p[1] for p in ladder))
    out = []
    for d in sorted(sizes, key=lambda d: (row.get(d, 0), col.get(d, 0), d)):
        if d not in row:
            continue
        w, h = sizes[d]
        r, cc = row[d], col[d]
        if h + clear > pym:
            k = math.ceil((h + clear) / py0) - 1
            half = w / 2 + reach + clear
            if any(o != d and r < row[o] <= r + k and abs(col[o] - cc) * px0 < half for o in row):
                for o, v in row.items():
                    if v > r:
                        row[o] = v + k
                out.append({"dev": d, "rows": k, "after": r})
        half = w / 2 + reach + clear
        if half > pxm:
            k = math.ceil(half / px0) - 1
            r_hi = r + max(0, math.ceil((h + clear) / py0) - 1)
            span = [o for o in row if o != d and r <= row[o] <= r_hi]
            if any(cc < col[o] <= cc + k for o in span):
                for o, v in col.items():
                    if v > cc:
                        col[o] = v + k
                out.append({"dev": d, "cols": k, "after": cc})
            if any(cc - k <= col[o] < cc for o in span):
                for o, v in col.items():
                    if v >= cc:
                        col[o] = v + k
                out.append({"dev": d, "cols": k, "before": cc})
    return out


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
    ignored = []

    def per_device(key) -> dict:
        """plan[key] as {known device: value}; everything else recorded in `ignored` with its key."""
        v = plan.get(key)
        if v is None:
            return {}
        if not isinstance(v, dict):
            ignored.append({"key": key, "dev": None, "value": v, "why": "not an object"})
            return {}
        out = {}
        for d, x in v.items():
            if d not in by:
                ignored.append({"key": key, "dev": d, "value": x, "why": "unknown device"})
            else:
                out[d] = x
        return out

    orient = per_device("orient")
    axis = per_device("axis")
    first = per_device("first")
    flip_h = per_device("flip_h")
    infos, _lvl = analyze_devices(c, orient)
    row, col, rep = pin_slots(c, plan.get("rows"), plan.get("cols"), plan.get("xy"))
    room = make_room(row, col, block_sizes(c)) if row else []     # empty lines it inserts are kept (no compaction)
    pl = Placement(row=row, col=col, info=infos, n_rows=max(row.values(), default=-1) + 1,
                   n_cols=max(col.values(), default=-1) + 1, status="pinned", objective=0.0, solve_time=0.0)
    extra_pairs = plan_pairs(plan, set(names))
    st2 = _with_plan_pairs(st, extra_pairs)
    groups, _ = symmetry_groups(st2, c)
    _choose_orientations(c, pl, st2, groups, orient)          # sides of transistors the plan leaves open; fixed set
    unsupported = []
    for d in orient:
        if requested_gate(orient, d) is not None and by[d].kind not in TRANSISTORS:
            unsupported.append({"dev": d, "what": "orient.gate", "why": f"a {by[d].kind} has no gate side"})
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
    # two-terminal parts: axis and drawn direction; switches: the pin drawn on the left (shared with the soft placer)
    post, uns_tt, ign_tt = two_terminal_pose(c, infos, axis, first, every=True)
    unsupported += uns_tt
    ignored += ign_tt
    apply_pose(pl, post)
    # blocks drawn mirrored
    for d, v in flip_h.items():
        if by[d].kind in PRIMITIVE and by[d].kind not in FLIP_H_OK:
            unsupported.append({"dev": d, "what": "flip_h", "why": "only blocks take flip_h (transistors: "
                                                                    "orient.gate, two-terminal parts and switches: "
                                                                    "first)"})
            continue
        if not isinstance(v, bool):
            ignored.append({"key": "flip_h", "dev": d, "value": v, "why": "not a boolean"})
            continue
        pl.flipH[d] = v
    # drawn intent the plan could not carry (plan_from_drawing records it): reported with the rest
    nc = plan.get("not_carried")
    if nc is not None and not isinstance(nc, list):
        ignored.append({"key": "not_carried", "dev": None, "value": nc, "why": "not a list"})
        nc = []
    for e in nc or []:
        if isinstance(e, dict) and e.get("dev") in by and e.get("what"):
            unsupported.append({"dev": e["dev"], "what": str(e["what"]), "why": str(e.get("why") or ""),
                                "from": "drawing"})
        else:
            ignored.append({"key": "not_carried", "dev": e.get("dev") if isinstance(e, dict) else None, "value": e,
                            "why": "not {dev (a device of the circuit), what, why}"})
    pl.pairs = list(extra_pairs)
    ps = plan.get("port_side")
    if ps is not None and not isinstance(ps, dict):
        ignored.append({"key": "port_side", "dev": None, "value": ps, "why": "not an object"})
        ps = {}
    pl.port_sides = dict(ps or {})
    pl.pin_align = bool(plan.get("pin_align", False))
    pl.auto_labels = set()
    pl.n_islands = 1
    pl.islands_cut = False                 # one pinned placement: plan["islands"] does not apply (place.plan_islands)
    rep["ignored"] = rep["ignored"] + ignored
    rep["unsupported"] = unsupported
    rep["room"] = room
    rep["coverage"] = round(pin_coverage(c, plan), 4)
    rep["n_rows"], rep["n_cols"] = pl.n_rows, pl.n_cols
    rep["slots"] = {d: [pl.row[d], pl.col[d]] for d in names}
    pl.pin_report = rep
    return pl
