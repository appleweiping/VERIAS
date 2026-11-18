"""Compaction after routing (readability step s5, spec C5 stage 1 "gl1"): remove the empty grid lines of a routed,
verified drawing.

The engine places devices on one pitch for every slot (realize: 160 x 140 at rung 0, wider on the ladder's later
rungs) and routes on a 10-unit grid, so most drawings carry whole rows and columns of the grid on which nothing lies.
Stage 1 removes them: a vertical grid line x = k * G (a horizontal one y = k * G) is *occupied* when

  * it crosses or touches the extent of an instance: a device's symbol box, its texts as xschem draws them (name,
    value, model: n2s.realize.device_text_boxes), a marker or port glyph and its text, a net label's text (the side
    xschem draws it on follows the wires at its point, as the xschem writer turns the record); an extent occupies
    every line from the one at or below its low edge to the one at or above its high edge, so whatever lies between
    two extents keeps at least one free line between their bracketing lines (two extents end at least 2 G apart);
  * a wire has a vertex on it (a bend, an end, a junction dot), or a wire segment runs along it (a perpendicular
    wire for the other axis).

Wires that cross a free line are only shortened. Every maximal run of free lines between two occupied lines (a gap)
keeps one line; the others are removed and everything beyond them moves by G per removed line. No coordinate changes
order and no two occupied lines merge, so every pin stays on its wire, every crossing stays a crossing and every text
stays clear of what it was clear of. engine7.realize_plan (_compact) nevertheless checks the compacted drawing again
- the ladder's own exactness check, the same rows and columns read back (fidelity / plan_from_drawing clustering
tolerances are in the drawing's device pitch, which compaction shrinks: two parts of one slot column whose centres sit
a gate width apart could read as two columns), no port tail above the port policy's cap (also in device pitches) -
and falls back to the columns only, the rows only, or the routed drawing.

Plan key `compact` (n2s.studio.tools MODEL_PLAN_SCHEMA):
  absent    DEFAULT ("lines")
  "lines"   stage 1: remove the empty grid lines
  "off"     no compaction (the drawing as routed)
Stage 2 (constraint compaction, "full") is a later step.
"""
from __future__ import annotations

import copy
import math

from .route import G

MODES = ("off", "lines")
DEFAULT = "lines"
SCHEMA = {"type": "string", "enum": list(MODES),
          "description": "compaction after routing: \"lines\" (default) removes every grid row and column on which "
                         "nothing lies (no part, text, wire bend or wire along it), keeping one empty line per gap; "
                         "\"off\" keeps the drawing as routed"}


def params(plan: dict | None) -> tuple[str, str]:
    """(mode, how): how = 'default' (key absent or malformed: draft.sanitize_plan drops a malformed value,
    tools.plan_problems rejects it) or 'explicit'."""
    v = (plan or {}).get("compact")
    if isinstance(v, str) and v.strip().lower() in MODES:
        return v.strip().lower(), "explicit"
    return DEFAULT, "default"


# ============================================================================ extents
def _wire_dirs(sch) -> dict:
    """{(x, y): set of directions L/R/U/D in which wire segments leave that point} (end points of segments, as the
    xschem writer's io.xschem._wire_dirs reads the drawing)."""
    out: dict = {}
    for w in sch.wires:
        for a, b in zip(w.pts, w.pts[1:]):
            for p, q in ((a, b), (b, a)):
                dx, dy = q[0] - p[0], q[1] - p[1]
                if dx == 0 and dy == 0:
                    continue
                d = ("R" if dx > 0 else "L") if abs(dx) >= abs(dy) else ("D" if dy > 0 else "U")
                out.setdefault((round(p[0]), round(p[1])), set()).add(d)
    return out


def _label_boxes(inst, dirs: dict) -> list:
    """Glyph and text boxes of a marker / port / net label as the xschem writer draws it (io.xschem.label_orient)."""
    from .io.xschem import house_symdef, label_orient, sym_text_boxes, xs_xf
    kind = {"gnd": "ground", "vdd": "power", "port": "port", "netlabel": "net"}.get(inst.role)
    if kind is None:
        return []
    px, py = inst.pin_xy(next(iter(inst.sym.pins)))
    f, rot, flip = label_orient(kind, dirs.get((round(px), round(py)), set()))
    sd = house_symdef(f)

    def xf(p):
        d = xs_xf(p, rot, flip)
        return (px + d[0], py + d[1])
    lab = inst.net or inst.label or ""
    out = [b for _t, _s, b in sym_text_boxes(sd, lambda k: lab if k == "lab" else "", xf)]
    x0, y0, x1, y1 = sd.bbox()
    pts = [xf(q) for q in ((x0, y0), (x1, y1))]
    out.append((min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts)))
    return out


def extents(sch, circuit=None) -> list:
    """[(inst id, [boxes])]: every instance's symbol box and the boxes of what xschem draws for it."""
    from .realize import device_text_boxes
    by = {d.name: d for d in (circuit.devices if circuit is not None else [])}
    dirs = _wire_dirs(sch)
    out = []
    for iid, inst in sch.insts.items():
        boxes = [inst.bbox()]
        if inst.role == "device":
            boxes += device_text_boxes(inst, by.get(inst.dev))
        else:
            boxes += _label_boxes(inst, dirs)
        out.append((iid, boxes))
    return out


def _bracket(lo: float, hi: float) -> range:
    """Grid indices from the line at or below `lo` to the line at or above `hi`."""
    return range(math.floor(lo / G + 1e-9), math.ceil(hi / G - 1e-9) + 1)


def occupied(sch, circuit=None) -> tuple[set, set]:
    """(occupied column indices, occupied row indices) of a routed schematic (see the module doc)."""
    cols, rows = set(), set()
    for _iid, boxes in extents(sch, circuit):
        x0 = min(b[0] for b in boxes)
        y0 = min(b[1] for b in boxes)
        x1 = max(b[2] for b in boxes)
        y1 = max(b[3] for b in boxes)
        cols.update(_bracket(x0, x1))
        rows.update(_bracket(y0, y1))
    for w in sch.wires:
        for p in w.pts:
            cols.update(_bracket(p[0], p[0]))
            rows.update(_bracket(p[1], p[1]))
        for a, b in zip(w.pts, w.pts[1:]):
            if a[0] == b[0]:                     # vertical: occupies its column (the rows it crosses stay free)
                cols.update(_bracket(a[0], a[0]))
            if a[1] == b[1]:
                rows.update(_bracket(a[1], a[1]))
    for x, y, _net in sch.dots.values():
        cols.update(_bracket(x, x))
        rows.update(_bracket(y, y))
    return cols, rows


def removable(occ: set) -> list:
    """Free line indices to remove: in every run of free lines between two occupied ones, all but the first."""
    if not occ:
        return []
    lo, hi = min(occ), max(occ)
    out, run = [], []
    for k in range(lo, hi + 1):
        if k in occ:
            out += run[1:]
            run = []
        else:
            run.append(k)
    return out


def _shift_fn(removed: list):
    rem = sorted(removed)

    def shift(v: float) -> float:
        # lines removed below v (v never lies on a removed line: nothing touches one, except the interior of a
        # wire segment crossing it, whose end points are what is shifted)
        lo, hi = 0, len(rem)
        while lo < hi:
            m = (lo + hi) // 2
            if rem[m] * G < v - 1e-9:
                lo = m + 1
            else:
                hi = m
        return v - lo * G
    return shift


def compact_lines(sch, circuit=None, axes: str = "xy"):
    """(compacted copy of `sch`, report) with every removable grid line taken out (module doc); `axes` "x" removes
    columns only, "y" rows only. The report: removed_cols, removed_rows, area_before, area_after (ink box of the
    symbol boxes and wires, px^2). Without anything to remove, `sch` itself is returned."""
    cols, rows = occupied(sch, circuit)
    rx = removable(cols) if "x" in axes else []
    ry = removable(rows) if "y" in axes else []
    rep = {"removed_cols": len(rx), "removed_rows": len(ry)}
    if not rx and not ry:
        return sch, rep
    fx, fy = _shift_fn(rx), _shift_fn(ry)
    out = copy.deepcopy(sch)
    for inst in out.insts.values():
        # an instance moves as a whole: no removed line crosses its extent, so its anchor's shift is everyone's
        nx, ny = fx(inst.x), fy(inst.y)
        inst.x = int(nx) if float(nx).is_integer() else nx
        inst.y = int(ny) if float(ny).is_integer() else ny
    for w in out.wires:
        w.pts = [(_int(fx(x)), _int(fy(y))) for x, y in w.pts]
    out.dots = {k: (_int(fx(x)), _int(fy(y)), net) for k, (x, y, net) in out.dots.items()}
    rep["area_before"] = _area(sch)
    rep["area_after"] = _area(out)
    return out, rep


def _int(v):
    return int(v) if float(v).is_integer() else v


def _area(sch) -> float:
    xs, ys = [], []
    for inst in sch.insts.values():
        x0, y0, x1, y1 = inst.bbox()
        xs += [x0, x1]
        ys += [y0, y1]
    for w in sch.wires:
        for x, y in w.pts:
            xs.append(x)
            ys.append(y)
    return float((max(xs) - min(xs)) * (max(ys) - min(ys))) if xs else 0.0
