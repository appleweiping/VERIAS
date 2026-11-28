"""Drawing checker (round 7): localized structural errors and reviewer micro-defects on the drawing IR.

`check(d)` returns a list of findings, each a dict
    {code, severity: 'error' | 'warning' | 'info', gate: bool, objects: [ids], box: (x0, y0, x1, y1), message}
so a look -> fix step can point at the smallest responsible area. Only structural errors are gate-eligible; warnings
and info are observations that are reported, never optimised as an objective.

Object ids: a device by its name, `pin:<dev>.<role>`, `wire:<i>` (index into `d.wires`), `wire:<i>/<k>` (segment k of
wire i), `junction:<j>`, `label:<i>`.

Rules (thresholds in grid units, `d.unit` = one grid step; re-implemented from the practitioner rules documented by
analog-canvas: its reviewer checks and ERC classes, ideas only, no code):

errors (gate)
  terminal_on_foreign_wire   a device pin of net A lies on a wire segment of net B
  terminal_on_foreign_pin    pins of two devices on different nets coincide (parts abutting pin to pin across nets)
  wire_end_on_foreign_wire   a wire end of net A lies on a segment of net B (reads as a connection that is not one)
  overlapping_nets           collinear overlap of segments of two different nets (reads as a short)
  ambiguous_junction         a junction dot lies on a segment of another net
  ambiguous_wire             a group of wires of unknown net touches objects of several nets (`resolve_nets`)
  label_on_foreign_net       a net label, port, power or ground marker of net A has its connection point on a wire,
                             pin or junction of net B
  device_overlap             two devices' symbol boxes (ink box with pin box, cut back at the pins: see
                             `overlap_box`) intersect by more than 0.25 grid on both axes; parts joined pin to pin
                             (same-net pins <= 1 grid apart) may overlap by up to 1 grid at that joint; a block's
                             full ink box (kept away from its pins) is an overlap only when the other part reaches
                             more than 1 grid into it (penetration depth; less is the slack of triangle corners)
warnings
  wire_through_device        a segment runs through a device box inset by 0.15 grid (info when the wire's net is one
                             of that device's own nets: a wire running back across its own part)
  short_segment              a wire segment shorter than 1 grid
  jog                        a middle run <= 2 grid between two runs of the same direction (per net, wires joined
                             through plain corners)
  near_row / near_col        two devices of the same kind and rotation class side by side (dx 4..20 grid, dy <= 4) or
                             stacked (dy 4..16, dx <= 4) whose nearest pin rows / columns miss by 0.1..1.5 grid
                             (analog-canvas: 1..15 units at grid 10)
  close_dots                 two junctions of one net <= 1 grid apart (Manhattan)
  wire_loop                  a wire joining two points of a net already joined by other wires
  same_net_overlap           collinear overlap of segments of the same net (one finding per overlapping bundle)
  label_collision            a label point within 1 grid of another label, or closer than 1 grid to a device box
                             it is not attached to
info
  detached_marker            a power or ground marker that touches no wire, pin or junction at all

Unknown nets ('' / None, e.g. a drawing read back from draw.io without wire nets) are resolved first
(`resolve_nets`): wires, junctions and labels take the net of the named objects they touch; a wire group touching
nothing gets a pseudo net `?w<i>` (it joins nothing, its geometry is still checked); a group touching several nets is
an `ambiguous_wire` and keeps the unknown net. What stays unknown takes part in no rule that compares nets.

Geometry is plain O(n^2) (segment pairs through a bounding-box sweep), fine for drawings of a few hundred devices.
"""
from __future__ import annotations

import math
from itertools import combinations

from .drawing import DDevice, DLabel, Drawing, DWire, orientation_descriptor

Point = tuple[float, float]

# thresholds in grid units
TOL = 0.25                  # coincidence / on-segment tolerance (same as drawing.net_components)
SHORT = 1.0
JOG = 2.0
MISS_LO, MISS_HI = 0.1, 1.5
NEAR_ROW_DX = (4.0, 20.0)
NEAR_ROW_DY = 4.0
NEAR_COL_DY = (4.0, 16.0)
NEAR_COL_DX = 4.0
CLOSE_DOTS = 1.0
LABEL_CLEAR = 1.0
THROUGH_INSET = 0.15
OVERLAP_MIN = 0.25          # device boxes must overlap by more than this on both axes
JOINT = 1.0                 # parts joined pin to pin (same-net pins <= JOINT apart) may overlap by <= JOINT there

ERRORS = ("terminal_on_foreign_wire", "terminal_on_foreign_pin", "wire_end_on_foreign_wire", "overlapping_nets",
          "ambiguous_junction", "ambiguous_wire", "label_on_foreign_net", "device_overlap")
WARNINGS = ("wire_through_device", "short_segment", "jog", "near_row", "near_col", "close_dots", "wire_loop",
            "same_net_overlap", "label_collision")
INFOS = ("detached_marker",)
TRANSISTORS = ("nmos", "pmos", "npn", "pnp")


# ============================================================================ geometry helpers (shared with fidelity)
def segments(d: Drawing) -> list[tuple[int, int, str, Point, Point]]:
    """[(wire index, segment index, net, a, b)] of every non-degenerate wire segment."""
    out = []
    for i, w in enumerate(d.wires):
        for k in range(len(w.pts) - 1):
            a, b = tuple(w.pts[k]), tuple(w.pts[k + 1])
            if a != b:
                out.append((i, k, w.net, a, b))
    return out


def _dist(p: Point, q: Point) -> float:
    return math.hypot(p[0] - q[0], p[1] - q[1])


def point_seg_dist(p: Point, a: Point, b: Point) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    n2 = dx * dx + dy * dy
    if n2 <= 0:
        return _dist(p, a)
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n2))
    return _dist(p, (a[0] + t * dx, a[1] + t * dy))


def on_segment(p: Point, a: Point, b: Point, tol: float) -> bool:
    """p lies on segment ab (end points included) within tol."""
    if p[0] < min(a[0], b[0]) - tol or p[0] > max(a[0], b[0]) + tol or \
            p[1] < min(a[1], b[1]) - tol or p[1] > max(a[1], b[1]) + tol:
        return False
    return point_seg_dist(p, a, b) <= tol


def on_interior(p: Point, a: Point, b: Point, tol: float) -> bool:
    """p lies on segment ab and more than tol away from both of its ends."""
    return on_segment(p, a, b, tol) and _dist(p, a) > tol and _dist(p, b) > tol


def collinear_overlap(a: Point, b: Point, c: Point, e: Point, tol: float):
    """(p, q) end points of the shared stretch of two collinear segments when it is longer than tol, else None."""
    L = _dist(a, b)
    if L <= 0 or _dist(c, e) <= 0:
        return None
    if point_seg_line(c, a, b) > tol or point_seg_line(e, a, b) > tol:
        return None
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L

    def t(p):
        return (p[0] - a[0]) * ux + (p[1] - a[1]) * uy
    lo = max(0.0, min(t(c), t(e)))
    hi = min(L, max(t(c), t(e)))
    if hi - lo <= tol:
        return None
    return ((a[0] + lo * ux, a[1] + lo * uy), (a[0] + hi * ux, a[1] + hi * uy))


def point_seg_line(p: Point, a: Point, b: Point) -> float:
    """Distance of p from the infinite line through a, b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy)
    if n <= 0:
        return _dist(p, a)
    return abs((p[0] - a[0]) * dy - (p[1] - a[1]) * dx) / n


def proper_cross(a: Point, b: Point, c: Point, e: Point, tol: float):
    """Crossing point of two segments when it is interior to both (more than tol from every end point), else None."""
    d1x, d1y = b[0] - a[0], b[1] - a[1]
    d2x, d2y = e[0] - c[0], e[1] - c[1]
    den = d1x * d2y - d1y * d2x
    if abs(den) < 1e-12:
        return None
    t = ((c[0] - a[0]) * d2y - (c[1] - a[1]) * d2x) / den
    u = ((c[0] - a[0]) * d1y - (c[1] - a[1]) * d1x) / den
    if not (0.0 <= t <= 1.0 and 0.0 <= u <= 1.0):
        return None
    p = (a[0] + t * d1x, a[1] + t * d1y)
    if min(_dist(p, a), _dist(p, b), _dist(p, c), _dist(p, e)) <= tol:
        return None
    return p


def clip_segment(a: Point, b: Point, box) -> tuple[Point, Point] | None:
    """Liang-Barsky clip of segment ab to the closed box (x0, y0, x1, y1); None if they do not meet."""
    x0, y0, x1, y1 = box
    dx, dy = b[0] - a[0], b[1] - a[1]
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
        if abs(p) < 1e-15:
            if q < 0:
                return None
            continue
        r = q / p
        if p < 0:
            if r > t1:
                return None
            t0 = max(t0, r)
        else:
            if r < t0:
                return None
            t1 = min(t1, r)
    return ((a[0] + t0 * dx, a[1] + t0 * dy), (a[0] + t1 * dx, a[1] + t1 * dy))


def pin_box(dev: DDevice):
    if not dev.pins:
        return None
    xs = [p.x for p in dev.pins.values()]
    ys = [p.y for p in dev.pins.values()]
    return (min(xs), min(ys), max(xs), max(ys))


def device_box(dev: DDevice, unit: float):
    """Ink box with the pin box (a degenerate pin-only box gets half a grid on its thin axis)."""
    pb = pin_box(dev)
    boxes = [b for b in (dev.bbox, pb) if b]
    if not boxes:
        c = dev.center()
        return (c[0] - unit / 2, c[1] - unit / 2, c[0] + unit / 2, c[1] + unit / 2)
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
    if x1 - x0 < unit * 0.5:
        x0, x1 = (x0 + x1) / 2 - unit / 2, (x0 + x1) / 2 + unit / 2
    if y1 - y0 < unit * 0.5:
        y0, y1 = (y0 + y1) / 2 - unit / 2, (y0 + y1) / 2 + unit / 2
    return (x0, y0, x1, y1)


def overlap_box(dev: DDevice, unit: float):
    """Device box used by `device_overlap`, cut back at the pins so that parts meeting pin to pin only touch.

    Transistors and parts with <= 2 pins: trimmed to the outermost pins on every axis the pins span (>= 1 grid); their
    pins sit at the ends of their leads, so the pin box is the part. Blocks (op-amps, subcircuits, controlled sources,
    transformers ...): a side is cut back to the outermost pin only when that pin sits on the box edge (within 1 grid);
    the rest of the body keeps its full ink extent, so a part drawn across a block body is an overlap."""
    x0, y0, x1, y1 = device_box(dev, unit)
    pb = pin_box(dev)
    if not pb:
        return (x0, y0, x1, y1)
    if dev.kind in TRANSISTORS or len(dev.pins) <= 2:
        if pb[2] - pb[0] >= unit:
            x0, x1 = pb[0], pb[2]
        if pb[3] - pb[1] >= unit:
            y0, y1 = pb[1], pb[3]
        return (x0, y0, x1, y1)
    edge = JOINT * unit + 1e-9
    if pb[0] - x0 <= edge:
        x0 = pb[0]
    if x1 - pb[2] <= edge:
        x1 = pb[2]
    if pb[1] - y0 <= edge:
        y0 = pb[1]
    if y1 - pb[3] <= edge:
        y1 = pb[3]
    return (x0, y0, x1, y1)


def box_point_dist(box, p: Point) -> float:
    x0, y0, x1, y1 = box
    dx = max(x0 - p[0], 0.0, p[0] - x1)
    dy = max(y0 - p[1], 0.0, p[1] - y1)
    return math.hypot(dx, dy)


def _union_box(*pts_or_boxes, pad: float = 0.0):
    xs, ys = [], []
    for o in pts_or_boxes:
        if o is None:
            continue
        if len(o) == 4:
            xs += [o[0], o[2]]
            ys += [o[1], o[3]]
        else:
            xs.append(o[0])
            ys.append(o[1])
    if not xs:
        return (0.0, 0.0, 0.0, 0.0)
    return (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)


def _key(p: Point, q: float) -> tuple[int, int]:
    return (round(p[0] / q), round(p[1] / q))


def attach_points(d: Drawing) -> dict[str, list[Point]]:
    """net -> pin and junction positions (points where wires meet symbols or dots)."""
    out: dict[str, list[Point]] = {}
    for dev in d.devices.values():
        for p in dev.pins.values():
            if p.net:
                out.setdefault(p.net, []).append((p.x, p.y))
    for x, y, n in d.junctions:
        if n:
            out.setdefault(n, []).append((x, y))
    return out


class _HVSegGrid:
    def __init__(self, segs: list, tol: float, cs: float):
        self.grid: dict[tuple[int, int], list[int]] = {}
        for idx, s in enumerate(segs):
            a, b = s[3], s[4]
            x0 = int(math.floor((min(a[0], b[0]) - tol) / cs))
            x1 = int(math.floor((max(a[0], b[0]) + tol) / cs))
            y0 = int(math.floor((min(a[1], b[1]) - tol) / cs))
            y1 = int(math.floor((max(a[1], b[1]) + tol) / cs))
            for cx in range(x0, x1 + 1):
                for cy in range(y0, y1 + 1):
                    self.grid.setdefault((cx, cy), []).append(idx)

    def get(self, cell: tuple[int, int], default=()):
        return self.grid.get(cell, default)


def _seg_grid(segs: list, tol: float):
    """Exact 2D spatial index over segments grown by `tol` with 240-unit cells."""
    cs = max(24.0 * max(tol, 1.0), 240.0)
    return cs, _HVSegGrid(segs, tol, cs)


def net_pieces(d: Drawing, tol: float | None = None) -> dict[str, list[tuple[int, Point, Point]]]:
    """net -> [(wire index, a, b)]: every segment split at the same-net points lying on its interior (other segments'
    ends, pins, junctions), with exact duplicates removed (duplicates are same-net overlaps, reported separately)."""
    import bisect

    tol = d.unit * TOL if tol is None else tol
    segs = segments(d)
    att = attach_points(d)
    by_net: dict[str, list] = {}
    for s in segs:
        if s[2]:                                        # wires of unknown net take no part in per-net rules
            by_net.setdefault(s[2], []).append(s)
    out: dict[str, list] = {}
    q = max(tol, 1e-9)
    for net, ss in by_net.items():
        cuts = sorted([p for s in ss for p in (s[3], s[4])] + att.get(net, []))
        cut_xs = [p[0] for p in cuts]
        seen = set()
        pieces = []
        for i, _k, _n, a, b in ss:
            L = _dist(a, b)
            ts = {0.0, 1.0}
            x_lo = min(a[0], b[0]) - tol
            x_hi = max(a[0], b[0]) + tol
            lo_idx = bisect.bisect_left(cut_xs, x_lo)
            hi_idx = bisect.bisect_right(cut_xs, x_hi)
            for c_idx in range(lo_idx, hi_idx):
                p = cuts[c_idx]
                if on_interior(p, a, b, tol):
                    ts.add(((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / (L * L))
            ts_s = sorted(ts)
            pts = [(a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])) for t in ts_s]
            for p0, p1 in zip(pts, pts[1:]):
                if _dist(p0, p1) <= tol:
                    continue
                k = tuple(sorted((_key(p0, q), _key(p1, q))))
                if k in seen:
                    continue
                seen.add(k)
                pieces.append((i, p0, p1))
        out[net] = pieces
    return out


def bend_points(d: Drawing, tol: float | None = None) -> list[tuple[str, Point]]:
    """Geometric bends, independent of how wires are split into objects: a point where exactly two same-net wire
    pieces meet at an angle with no pin or junction of that net there."""
    tol = d.unit * TOL if tol is None else tol
    q = max(tol, 1e-9)
    att = attach_points(d)
    out = []
    for net, pieces in net_pieces(d, tol).items():
        ends: dict = {}
        for _i, a, b in pieces:
            for p, r in ((a, b), (b, a)):
                ends.setdefault(_key(p, q), []).append((p, (r[0] - p[0], r[1] - p[1])))
        akeys = {_key(p, q) for p in att.get(net, [])}
        for k, vs in sorted(ends.items()):
            if len(vs) != 2 or k in akeys:
                continue
            (p, (ux, uy)), (_, (vx, vy)) = vs
            nu, nv = math.hypot(ux, uy), math.hypot(vx, vy)
            if nu <= 0 or nv <= 0:
                continue
            if abs(ux * vy - uy * vx) / (nu * nv) > 1e-6:
                out.append((net, p))
    return out


def seg_pairs(segs: list, tol: float):
    """Pairs of segments whose bounding boxes, grown by tol, meet (x sweep; avoids testing every pair)."""
    packed = sorted(
        (min(s[3][0], s[4][0]), max(s[3][0], s[4][0]) + tol, min(s[3][1], s[4][1]), max(s[3][1], s[4][1]), (s[0], s[1]), s)
        for s in segs
    )
    n_it = len(packed)
    for i in range(n_it):
        _x0, x1_tol, y0_i, y1_i, id1, s1 = packed[i]
        y0 = y0_i - tol
        y1 = y1_i + tol
        for j in range(i + 1, n_it):
            p2 = packed[j]
            if p2[0] > x1_tol:
                break
            if p2[3] < y0 or p2[2] > y1:
                continue
            if id1 <= p2[4]:
                yield s1, p2[5]
            else:
                yield p2[5], s1


def crossing_points(d: Drawing, tol: float | None = None) -> list[tuple[str, str, Point]]:
    """Crossings: two segments of different nets meeting at a point interior to both, with no junction dot there.
    A wire of unknown net ('' / None, e.g. a baseline read back without net names) counts as its own net, so two
    different wire objects of unknown net crossing count (the round-2 rule)."""
    tol = d.unit * TOL if tol is None else tol
    segs = segments(d)
    cs_d = max(2.0 * max(tol, 1e-6), 1.0)
    dot_grid: dict[tuple[int, int], list[Point]] = {}
    for x, y, _n in d.junctions:
        dot_grid.setdefault((int(math.floor(x / cs_d)), int(math.floor(y / cs_d))), []).append((x, y))
    out = []
    for s1, s2 in seg_pairs(segs, tol):
        if s1[2] and s2[2] and s1[2] == s2[2]:
            continue
        if not (s1[2] and s2[2]) and s1[0] == s2[0]:
            continue
        p = proper_cross(s1[3], s1[4], s2[3], s2[4], tol)
        if p is not None:
            cx, cy = int(math.floor(p[0] / cs_d)), int(math.floor(p[1] / cs_d))
            has_dot = False
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for q in dot_grid.get((cx + dx, cy + dy), ()):
                        if _dist(p, q) <= tol:
                            has_dot = True
                            break
                    if has_dot:
                        break
                if has_dot:
                    break
            if not has_dot:
                out.append((s1[2], s2[2], p))
    return out


def chains(d: Drawing, tol: float | None = None) -> list[tuple[str, list[int], list[Point]]]:
    """Per-net wire chains: pieces joined through plain corners (vertices of degree 2 with no pin or junction), as
    (net, wire indices, polyline points with straight runs merged)."""
    tol = d.unit * TOL if tol is None else tol
    q = max(tol, 1e-9)
    att = attach_points(d)
    out = []
    for net, pieces in sorted(net_pieces(d, tol).items()):
        adj: dict = {}
        pos: dict = {}
        for idx, (_i, a, b) in enumerate(pieces):
            ka, kb = _key(a, q), _key(b, q)
            pos.setdefault(ka, a)
            pos.setdefault(kb, b)
            adj.setdefault(ka, []).append((idx, kb))
            adj.setdefault(kb, []).append((idx, ka))
        akeys = {_key(p, q) for p in att.get(net, [])}

        def through(k):
            return len(adj.get(k, ())) == 2 and k not in akeys
        used = set()
        starts = [k for k in sorted(adj) if not through(k)] + sorted(adj)
        for s in starts:
            for idx, nk in adj[s]:
                if idx in used:
                    continue
                used.add(idx)
                path = [s, nk]
                wires = [pieces[idx][0]]
                cur = nk
                while through(cur) and cur != s:
                    nxt = [(j, k2) for j, k2 in adj[cur] if j not in used]
                    if not nxt:
                        break
                    j, k2 = nxt[0]
                    used.add(j)
                    wires.append(pieces[j][0])
                    path.append(k2)
                    cur = k2
                out.append((net, wires, _merge_straight([pos[k] for k in path])))
    return out


def _merge_straight(pts: list[Point]) -> list[Point]:
    out: list[Point] = []
    for p in pts:
        if out and _dist(out[-1], p) <= 1e-9:
            continue
        if len(out) >= 2:
            a, b = out[-2], out[-1]
            u = (b[0] - a[0], b[1] - a[1])
            v = (p[0] - b[0], p[1] - b[1])
            nu, nv = math.hypot(*u), math.hypot(*v)
            if nu > 0 and nv > 0 and abs(u[0] * v[1] - u[1] * v[0]) / (nu * nv) < 1e-6 and \
                    (u[0] * v[0] + u[1] * v[1]) > 0:
                out[-1] = p
                continue
        out.append(p)
    return out


# ============================================================================ checker
def _finding(code, severity, objects, box, message, gate=None) -> dict:
    return {"code": code, "severity": severity, "gate": (severity == "error") if gate is None else gate,
            "objects": list(objects), "box": tuple(float(v) for v in box), "message": message}


def resolve_junctions(d: Drawing, tol: float | None = None) -> tuple[list, list]:
    """Junctions with an unknown net ('' / None, e.g. dots read back from draw.io) take the net of the wires and pins
    they touch. Returns (junctions, conflicts) where conflicts = [(index, sorted nets)] for dots touching several
    nets."""
    import bisect

    tol = d.unit * TOL if tol is None else tol
    segs = segments(d)
    cs_s, sgrid = _seg_grid(segs, tol)
    pin_pts = sorted((p.x, p.y, p.net) for dev in d.devices.values() for p in dev.pins.values() if p.net)
    pin_xs = [t[0] for t in pin_pts]
    out, bad = [], []
    for j, (x, y, n) in enumerate(d.junctions):
        if n:
            out.append((x, y, n))
            continue
        cell_idxs = sgrid.get((int(math.floor(x / cs_s)), int(math.floor(y / cs_s))), ())
        nets = {segs[si][2] for si in cell_idxs if segs[si][2] and on_segment((x, y), segs[si][3], segs[si][4], tol)}
        lo_p = bisect.bisect_left(pin_xs, x - tol)
        hi_p = bisect.bisect_right(pin_xs, x + tol)
        for pi in range(lo_p, hi_p):
            px, py, pn = pin_pts[pi]
            if _dist((x, y), (px, py)) <= tol:
                nets.add(pn)
        if len(nets) > 1:
            bad.append((j, sorted(nets)))
        out.append((x, y, next(iter(nets)) if len(nets) == 1 else n))
    return out, bad


PSEUDO = "?w"           # prefix of the pseudo net given to a wire group that touches no named object


def is_pseudo(net) -> bool:
    return bool(net) and str(net).startswith(PSEUDO)


def _wire_bbox(pts, tol):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs) - tol, min(ys) - tol, max(xs) + tol, max(ys) + tol)


def _boxes_meet(a, b) -> bool:
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def _in_box(p: Point, box) -> bool:
    return box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3]


def resolve_nets(d: Drawing, tol: float | None = None, pseudo_conflicts: bool = False) -> tuple[Drawing, dict]:
    """Counterpart of `resolve_junctions` for wires and labels read back without net names (e.g. draw.io files whose
    wires carry no net, as Weave's do).

    1. Wires of unknown net ('' / None) form groups: two such wires join when a vertex of one lies on the other, or a
       junction dot of unknown net lies on both. A group takes the net of the named objects it touches: device pins,
       labels / markers and junctions lying on it, and named wires it touches (a vertex of one on the other).
       Exactly one net -> that net. No net -> a pseudo net `?w<first wire index>` (a dangling group: it joins no pin,
       so every connectivity question is unaffected, but its bends and crossings are counted as one net).
       Several nets -> a conflict (the group visually joins different nets); its wires keep the unknown net, or get
       the pseudo net when `pseudo_conflicts` is set.
    2. Junctions of unknown net: `resolve_junctions` on the result.
    3. Labels and markers of unknown net take the one real net of the pins, wires or junctions at their point.

    Returns (drawing, report). The drawing is a new `Drawing` sharing the devices; when nothing is unknown it equals
    the input. report = {wires_unknown, wires_resolved, wires_unresolved, wire_conflicts: [{wires, nets, points}],
    junction_conflicts: [(index, nets)], labels_resolved, complete: bool} where complete means no conflicts.
    """
    import bisect

    tol = d.unit * TOL if tol is None else tol
    wires = d.wires
    unknown = [i for i, w in enumerate(wires) if not w.net and w.pts]
    report = {"wires_unknown": len(unknown), "wires_resolved": 0, "wires_unresolved": 0, "wire_conflicts": [],
              "junction_conflicts": [], "labels_resolved": 0, "complete": True}
    new_nets = {i: w.net for i, w in enumerate(wires)}
    if unknown:
        segs = {i: [(tuple(a), tuple(b)) for a, b in zip(wires[i].pts, wires[i].pts[1:])] for i in range(len(wires))}
        boxes = {i: _wire_bbox(wires[i].pts, tol) for i in range(len(wires)) if wires[i].pts}
        cs_w = max(24.0 * max(tol, 1.0), 240.0)
        w_seg_list = [
            (i, 0, "", a, b) if segs[i] else (i, 0, "", tuple(wires[i].pts[0]), tuple(wires[i].pts[0]))
            for i in boxes
            for (a, b) in (segs[i] or [(tuple(wires[i].pts[0]), tuple(wires[i].pts[0]))])
        ]
        w_hvg = _HVSegGrid(w_seg_list, tol, cs_w)

        class _WireGrid:
            def get(self, cell, default=()):
                s_idxs = w_hvg.get(cell, ())
                return sorted({w_seg_list[si][0] for si in s_idxs}) if s_idxs else default

        box_grid = _WireGrid()

        def on_wire(p, i) -> bool:
            if not _in_box(p, boxes[i]):
                return False
            pts = wires[i].pts
            if len(pts) == 1:
                return _dist(p, tuple(pts[0])) <= tol
            return any(on_segment(p, a, b, tol) for a, b in segs[i])

        def touch(i, j) -> bool:
            if not _boxes_meet(boxes[i], boxes[j]):
                return False
            return any(on_wire(tuple(p), j) for p in wires[i].pts) or any(on_wire(tuple(p), i) for p in wires[j].pts)

        parent = {i: i for i in unknown}

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[max(ra, rb)] = min(ra, rb)

        unk_sorted = sorted(unknown, key=lambda idx: boxes[idx][0])
        unk_x0 = [boxes[idx][0] for idx in unk_sorted]
        n_unk = len(unk_sorted)
        for a_pos in range(n_unk):
            i = unk_sorted[a_pos]
            bx_i = boxes[i]
            for b_pos in range(a_pos + 1, n_unk):
                if unk_x0[b_pos] > bx_i[2]:
                    break
                j = unk_sorted[b_pos]
                if find(i) != find(j) and touch(i, j):
                    union(i, j)

        src: dict[int, dict[str, Point]] = {i: {} for i in unknown}
        for x, y, n in d.junctions:
            cand_w = box_grid.get((int(math.floor(x / cs_w)), int(math.floor(y / cs_w))), ())
            on = [i for i in cand_w if on_wire((x, y), i)]
            unk = [i for i in on if i in parent]
            for a, b in zip(unk, unk[1:]):
                union(a, b)
            if n:
                for i in unk:
                    src[i].setdefault(n, (x, y))
            else:                                   # an unknown dot at a crossing joins the crossing wires
                for i in unk:
                    for k in on:
                        if wires[k].net:
                            src[i].setdefault(wires[k].net, (x, y))
        named_pts = [((p.x, p.y), p.net) for dev in d.devices.values() for p in dev.pins.values() if p.net]
        named_pts += [((lab.x, lab.y), lab.net) for lab in d.labels if lab.net]
        # Preserve insertion priority of named_pts by probing candidate wires per point in original named_pts order
        for p, n in named_pts:
            cand_w = box_grid.get((int(math.floor(p[0] / cs_w)), int(math.floor(p[1] / cs_w))), ())
            for i in cand_w:
                if i in parent and n not in src[i] and on_wire(p, i):
                    src[i].setdefault(n, p)
        named_wires = sorted([k for k in boxes if wires[k].net], key=lambda k: boxes[k][0])
        nw_x0 = [boxes[k][0] for k in named_wires]
        if named_wires:
            nw_max_w = max(boxes[k][2] - boxes[k][0] for k in named_wires)
            for i in unknown:
                bx_i = boxes[i]
                lo_nw = bisect.bisect_left(nw_x0, bx_i[0] - nw_max_w - 1e-9)
                hi_nw = bisect.bisect_right(nw_x0, bx_i[2] + 1e-9)
                cand_nws = sorted(named_wires[lo_nw:hi_nw])
                for k in cand_nws:
                    if wires[k].net in src[i] or not _boxes_meet(bx_i, boxes[k]):
                        continue
                    hit = next((tuple(p) for p in wires[i].pts if on_wire(tuple(p), k)), None)
                    if hit is None:
                        hit = next((tuple(p) for p in wires[k].pts if on_wire(tuple(p), i)), None)
                    if hit is not None:
                        src[i].setdefault(wires[k].net, hit)
        groups: dict[int, list[int]] = {}
        for i in unknown:
            groups.setdefault(find(i), []).append(i)
        for root, members in sorted(groups.items()):
            nets: dict[str, Point] = {}
            for i in members:
                for n, p in src[i].items():
                    nets.setdefault(n, p)
            if len(nets) == 1:
                net = next(iter(nets))
                report["wires_resolved"] += len(members)
            elif not nets:
                net = f"{PSEUDO}{root}"
                report["wires_unresolved"] += len(members)
            else:
                net = f"{PSEUDO}{root}" if pseudo_conflicts else ""
                report["wire_conflicts"].append({"wires": sorted(members), "nets": sorted(nets),
                                                 "points": [nets[n] for n in sorted(nets)]})
            for i in members:
                new_nets[i] = net
    out_wires = [w if new_nets[i] == w.net else DWire(new_nets[i], list(w.pts)) for i, w in enumerate(wires)]
    tmp = Drawing(name=d.name, devices=d.devices, wires=out_wires, junctions=list(d.junctions), labels=d.labels,
                  unit=d.unit, meta=d.meta)
    if any(not j[2] for j in d.junctions):
        tmp.junctions, report["junction_conflicts"] = resolve_junctions(tmp, tol)
    labels = list(d.labels)
    if any(not lab.net for lab in labels):
        segs_all = segments(tmp)
        cs_sa, sgrid_a = _seg_grid(segs_all, tol)
        pin_pts_a = sorted((q.x, q.y, q.net) for dev in d.devices.values() for q in dev.pins.values() if q.net)
        pin_xs_a = [t[0] for t in pin_pts_a]
        j_pts_a = sorted((x, y, n) for x, y, n in tmp.junctions if n and not is_pseudo(n))
        j_xs_a = [t[0] for t in j_pts_a]
        for k, lab in enumerate(labels):
            if lab.net:
                continue
            p = (lab.x, lab.y)
            c_idxs = sgrid_a.get((int(math.floor(p[0] / cs_sa)), int(math.floor(p[1] / cs_sa))), ())
            nets = {
                segs_all[si][2] for si in c_idxs
                if segs_all[si][2] and not is_pseudo(segs_all[si][2]) and on_segment(p, segs_all[si][3], segs_all[si][4], tol)
            }
            for pi in range(bisect.bisect_left(pin_xs_a, p[0] - tol), bisect.bisect_right(pin_xs_a, p[0] + tol)):
                if _dist(p, (pin_pts_a[pi][0], pin_pts_a[pi][1])) <= tol:
                    nets.add(pin_pts_a[pi][2])
            for ji in range(bisect.bisect_left(j_xs_a, p[0] - tol), bisect.bisect_right(j_xs_a, p[0] + tol)):
                if _dist(p, (j_pts_a[ji][0], j_pts_a[ji][1])) <= tol:
                    nets.add(j_pts_a[ji][2])
            if len(nets) == 1:
                labels[k] = DLabel(next(iter(nets)), lab.x, lab.y, lab.kind, lab.text, lab.direction)
                report["labels_resolved"] += 1
    tmp.labels = labels
    report["complete"] = not report["wire_conflicts"] and not report["junction_conflicts"]
    return tmp, report


def check(d: Drawing) -> list[dict]:
    """All findings of a drawing, errors first, then warnings, then info (stable order within a code).

    Unknown nets ('' or None) are first resolved with `resolve_nets` (wires, junctions and labels take the net of the
    named objects they touch; a wire group touching several nets is an `ambiguous_wire`). What stays unknown takes
    part in no rule that compares nets."""
    import bisect

    u = d.unit if d.unit and d.unit > 0 else 10.0
    tol = TOL * u
    pad = 0.5 * u
    F: list[dict] = []
    d, rep = resolve_nets(d, tol)
    d = Drawing(name=d.name, devices=d.devices, wires=d.wires, junctions=d.junctions, labels=d.labels, unit=u,
                meta=d.meta)
    segs = segments(d)
    cs_s, sgrid = _seg_grid(segs, tol)
    devs = sorted(d.devices.values(), key=lambda x: x.name)
    for c in rep["wire_conflicts"]:
        F.append(_finding("ambiguous_wire", "error", [f"wire:{i}" for i in c["wires"]],
                          _union_box(*c["points"], pad=pad),
                          f"wires of unknown net join objects of nets {', '.join(map(str, c['nets']))}"))
    for j, nets in rep["junction_conflicts"]:
        x, y, _n = d.junctions[j]
        F.append(_finding("ambiguous_junction", "error", [f"junction:{j}"], _union_box((x, y), pad=pad),
                          f"junction joins wires of nets {', '.join(nets)}"))

    # ---------------------------------------------------------------- errors
    pins = sorted(((p.x, p.y, dev.name, role, p.net) for dev in devs for role, p in dev.pins.items() if p.net),
                  key=lambda t: (t[0], t[1], t[2], t[3]))
    n_pins = len(pins)
    for i in range(n_pins):
        xa, ya, da, ra, na = pins[i]
        for j in range(i + 1, n_pins):
            xb, yb, db, rb, nb = pins[j]
            if xb - xa > tol:
                break
            if da != db and na != nb and _dist((xa, ya), (xb, yb)) <= tol:
                F.append(_finding("terminal_on_foreign_pin", "error", [f"pin:{da}.{ra}", f"pin:{db}.{rb}"],
                                  _union_box((xa, ya), (xb, yb), pad=pad),
                                  f"pins {da}.{ra} (net {na}) and {db}.{rb} (net {nb}) touch"))
    for dev in devs:
        for role, p in sorted(dev.pins.items()):
            if not p.net:
                continue
            cand_s = sgrid.get((int(math.floor(p.x / cs_s)), int(math.floor(p.y / cs_s))), ())
            for si in cand_s:
                i, k, net, a, b = segs[si]
                if net and net != p.net and on_segment((p.x, p.y), a, b, tol):
                    F.append(_finding("terminal_on_foreign_wire", "error", [f"pin:{dev.name}.{role}", f"wire:{i}/{k}"],
                                      _union_box((p.x, p.y), pad=pad),
                                      f"pin {dev.name}.{role} (net {p.net}) lies on a wire of net {net}"))
    same_overlaps = []
    seg_errs = []
    for s1, s2 in seg_pairs(segs, tol):
        if not s1[2] or not s2[2]:
            continue
        a1, b1 = s1[3], s1[4]
        a2, b2 = s2[3], s2[4]
        h1, v1 = abs(a1[1] - b1[1]) <= tol < abs(a1[0] - b1[0]), abs(a1[0] - b1[0]) <= tol < abs(a1[1] - b1[1])
        h2, v2 = abs(a2[1] - b2[1]) <= tol < abs(a2[0] - b2[0]), abs(a2[0] - b2[0]) <= tol < abs(a2[1] - b2[1])
        ov = None if ((h1 and v2) or (v1 and h2)) else collinear_overlap(a1, b1, a2, b2, tol)
        sid = [f"wire:{s1[0]}/{s1[1]}", f"wire:{s2[0]}/{s2[1]}"]
        if s1[2] == s2[2]:
            if ov is not None:
                same_overlaps.append((s1[2], sid, ov))
            continue
        ord_key = (s1[0], s1[1], s2[0], s2[1])
        if ov is not None:
            seg_errs.append((ord_key, _finding("overlapping_nets", "error", sid, _union_box(*ov, pad=pad),
                                               f"wires of nets {s1[2]} and {s2[2]} run along one line")))
            continue
        touch = next((p for (a, b, c, e) in ((a1, b1, a2, b2), (a2, b2, a1, b1))
                      for p in (a, b) if on_segment(p, c, e, tol)), None)
        if touch is not None:
            seg_errs.append((ord_key, _finding("wire_end_on_foreign_wire", "error", sid, _union_box(touch, pad=pad),
                                               f"wires of nets {s1[2]} and {s2[2]} touch end to line")))
    seg_errs.sort(key=lambda t: t[0])
    F.extend(f for _, f in seg_errs)
    for jn, (x, y, net) in enumerate(d.junctions):
        if not net:
            continue
        for si in sgrid.get((int(math.floor(x / cs_s)), int(math.floor(y / cs_s))), ()):
            i, k, n, a, b = segs[si]
            if n and n != net and on_segment((x, y), a, b, tol):
                F.append(_finding("ambiguous_junction", "error", [f"junction:{jn}", f"wire:{i}/{k}"],
                                  _union_box((x, y), pad=pad), f"junction of net {net} lies on a wire of net {n}"))
    pin_xs = [t[0] for t in pins]
    j_ord = sorted(((x, y, jn, n) for jn, (x, y, n) in enumerate(d.junctions) if n), key=lambda t: (t[0], t[2]))
    j_xs = [t[0] for t in j_ord]
    for li, la in enumerate(d.labels):
        if not la.net:
            continue
        p = (la.x, la.y)
        cand_s = sgrid.get((int(math.floor(p[0] / cs_s)), int(math.floor(p[1] / cs_s))), ())
        foreign = [
            (f"wire:{segs[si][0]}/{segs[si][1]}", segs[si][2]) for si in cand_s
            if segs[si][2] and segs[si][2] != la.net and on_segment(p, segs[si][3], segs[si][4], tol)
        ]
        pin_hits = []
        for pi in range(bisect.bisect_left(pin_xs, p[0] - tol), bisect.bisect_right(pin_xs, p[0] + tol)):
            px, py, dnm, rnm, pnet = pins[pi]
            if pnet != la.net and _dist(p, (px, py)) <= tol:
                pin_hits.append((dnm, rnm, (f"pin:{dnm}.{rnm}", pnet)))
        pin_hits.sort(key=lambda t: (t[0], t[1]))
        foreign += [t[2] for t in pin_hits]
        j_hits = []
        for ji in range(bisect.bisect_left(j_xs, p[0] - tol), bisect.bisect_right(j_xs, p[0] + tol)):
            jx, jy, jn, jnet = j_ord[ji]
            if jnet != la.net and _dist(p, (jx, jy)) <= tol:
                j_hits.append((jn, (f"junction:{jn}", jnet)))
        j_hits.sort(key=lambda t: t[0])
        foreign += [t[1] for t in j_hits]
        if foreign:
            nets = sorted({n for _o, n in foreign})
            F.append(_finding("label_on_foreign_net", "error", [f"label:{li}"] + [o for o, _n in foreign],
                              _union_box(p, pad=pad),
                              f"{la.kind} label of net {la.net} sits on {', '.join(nets)}"))
    oboxes = {dev.name: overlap_box(dev, u) for dev in devs}
    devs_by_ox = sorted(range(len(devs)), key=lambda idx: oboxes[devs[idx].name][0])
    ox0s = [oboxes[devs[idx].name][0] for idx in devs_by_ox]
    ov_pairs = []
    for p1 in range(len(devs_by_ox)):
        ia = devs_by_ox[p1]
        A = oboxes[devs[ia].name]
        for p2 in range(p1 + 1, len(devs_by_ox)):
            if ox0s[p2] >= A[2] - OVERLAP_MIN * u:
                break
            ib = devs_by_ox[p2]
            ov_pairs.append((ia, ib) if ia < ib else (ib, ia))
    for ia, ib in sorted(ov_pairs):
        a, b = devs[ia], devs[ib]
        A, B = oboxes[a.name], oboxes[b.name]
        ix0, iy0, ix1, iy1 = max(A[0], B[0]), max(A[1], B[1]), min(A[2], B[2]), min(A[3], B[3])
        if ix1 - ix0 > OVERLAP_MIN * u and iy1 - iy0 > OVERLAP_MIN * u:
            small = ix1 - ix0 <= JOINT * u + 1e-9 and iy1 - iy0 <= JOINT * u + 1e-9
            if small and _joined_at(a, b, (ix0, iy0, ix1, iy1), u):
                continue                                   # pin-to-pin joint
            if (_is_block(a) or _is_block(b)) and _separation(A, B) <= JOINT * u + 1e-9:
                continue                                   # edge slack of a block's full ink box (triangle corners)
            F.append(_finding("device_overlap", "error", [a.name, b.name], (ix0, iy0, ix1, iy1),
                              f"devices {a.name} and {b.name} overlap"))

    # ---------------------------------------------------------------- warnings
    dboxes = {dev.name: device_box(dev, u) for dev in devs}
    ins = THROUGH_INSET * u
    dev_tboxes = []
    for di, dev in enumerate(devs):
        x0, y0, x1, y1 = dev.bbox if dev.bbox else dboxes[dev.name]
        box = (x0 + ins, y0 + ins, x1 - ins, y1 - ins)
        if box[2] - box[0] > tol and box[3] - box[1] > tol:
            dev_tboxes.append((box[0], box[2], box[1], box[3], di, box))
    dev_tboxes.sort(key=lambda t: t[0])
    dt_x0 = [t[0] for t in dev_tboxes]
    dt_max_w = max((t[1] - t[0] for t in dev_tboxes), default=0.0)
    for i, k, net, a, b in segs:
        sx0, sx1 = min(a[0], b[0]), max(a[0], b[0])
        sy0, sy1 = min(a[1], b[1]), max(a[1], b[1])
        lo_d = bisect.bisect_left(dt_x0, sx0 - dt_max_w - 1e-9)
        hi_d = bisect.bisect_right(dt_x0, sx1 + 1e-9)
        cand_d = sorted(dev_tboxes[lo_d:hi_d], key=lambda t: t[4])
        for bx0, bx1, by0, by1, di, box in cand_d:
            if bx1 < sx0 or bx0 > sx1 or by1 < sy0 or by0 > sy1:
                continue
            dev = devs[di]
            cl = clip_segment(a, b, box)
            if cl is None or _dist(*cl) <= tol:
                continue
            inner = [(p.x, p.y) for p in dev.pins.values() if p.net == net and
                     box[0] < p.x < box[2] and box[1] < p.y < box[3]]
            if any(_dist(cl[0], q) <= tol or _dist(cl[1], q) <= tol for q in inner):
                continue                                   # the wire reaches a pin placed inside the symbol
            own = net in {p.net for p in dev.pins.values()}
            F.append(_finding("wire_through_device", "info" if own else "warning", [f"wire:{i}/{k}", dev.name],
                              _union_box(*cl, pad=pad),
                              f"a wire of net {net} runs through {dev.name}" + (" (its own part)" if own else "")))
    for i, k, net, a, b in segs:
        if _dist(a, b) < SHORT * u - 1e-9:
            F.append(_finding("short_segment", "warning", [f"wire:{i}/{k}"], _union_box(a, b, pad=pad),
                              f"wire segment of net {net} is shorter than one grid ({_dist(a, b) / u:.2f})"))
    for net, wires, pts in chains(d, tol):
        for t in range(len(pts) - 3):
            p0, p1, p2, p3 = pts[t:t + 4]
            v1 = (p1[0] - p0[0], p1[1] - p0[1])
            v3 = (p3[0] - p2[0], p3[1] - p2[1])
            n1, n2, n3 = math.hypot(*v1), _dist(p1, p2), math.hypot(*v3)
            if n1 <= 0 or n3 <= 0 or n2 <= tol or n2 > JOG * u + 1e-9:
                continue
            cosang = (v1[0] * v3[0] + v1[1] * v3[1]) / (n1 * n3)
            if cosang > 1 - 1e-6:
                F.append(_finding("jog", "warning", sorted({f"wire:{w}" for w in wires}),
                                  _union_box(p1, p2, pad=pad),
                                  f"net {net} jogs by {n2 / u:.2f} grid between two parallel runs"))
    devs_cx = sorted([(dev.center()[0], idx) for idx, dev in enumerate(devs)])
    cx_vals = [t[0] for t in devs_cx]
    max_near_dx = max(NEAR_ROW_DX[1], NEAR_COL_DX) * u + 1e-9
    near_pairs = []
    for p1 in range(len(devs_cx)):
        cx1, ia = devs_cx[p1]
        for p2 in range(p1 + 1, len(devs_cx)):
            if cx_vals[p2] - cx1 > max_near_dx:
                break
            ib = devs_cx[p2][1]
            near_pairs.append((ia, ib) if ia < ib else (ib, ia))
    for ia, ib in sorted(near_pairs):
        a, b = devs[ia], devs[ib]
        if a.kind != b.kind or not a.pins or not b.pins:
            continue
        if _rotation_class(a) != _rotation_class(b):
            continue
        ca, cb = a.center(), b.center()
        dx, dy = abs(ca[0] - cb[0]) / u, abs(ca[1] - cb[1]) / u
        if NEAR_ROW_DX[0] <= dx <= NEAR_ROW_DX[1] and dy <= NEAR_ROW_DY:
            miss = min(abs(p.y - q.y) for p in a.pins.values() for q in b.pins.values()) / u
            if MISS_LO <= miss <= MISS_HI:
                F.append(_finding("near_row", "warning", [a.name, b.name],
                                  _union_box(dboxes[a.name], dboxes[b.name]),
                                  f"pin rows of {a.name} and {b.name} miss by {miss:.2f} grid"))
        if NEAR_COL_DY[0] <= dy <= NEAR_COL_DY[1] and dx <= NEAR_COL_DX:
            miss = min(abs(p.x - q.x) for p in a.pins.values() for q in b.pins.values()) / u
            if MISS_LO <= miss <= MISS_HI:
                F.append(_finding("near_col", "warning", [a.name, b.name],
                                  _union_box(dboxes[a.name], dboxes[b.name]),
                                  f"pin columns of {a.name} and {b.name} miss by {miss:.2f} grid"))
    j_enum = sorted([(x, j_idx, y, n) for j_idx, (x, y, n) in enumerate(d.junctions) if n])
    jx_e = [t[0] for t in j_enum]
    cd_pairs = []
    for p1 in range(len(j_enum)):
        x1, j1, y1, n1 = j_enum[p1]
        for p2 in range(p1 + 1, len(j_enum)):
            if jx_e[p2] - x1 > CLOSE_DOTS * u + 1e-9:
                break
            x2, j2, y2, n2 = j_enum[p2]
            if n1 == n2 and abs(x1 - x2) + abs(y1 - y2) <= CLOSE_DOTS * u + 1e-9:
                cd_pairs.append((j1, j2) if j1 < j2 else (j2, j1))
    for j1, j2 in sorted(cd_pairs):
        x1, y1, n1 = d.junctions[j1]
        x2, y2, _ = d.junctions[j2]
        F.append(_finding("close_dots", "warning", [f"junction:{j1}", f"junction:{j2}"],
                          _union_box((x1, y1), (x2, y2), pad=pad),
                          f"two junctions of net {n1} are within one grid"))
    F += _wire_loops(d, tol, pad)
    F += _overlap_clusters(same_overlaps, pad)
    labs = list(enumerate(d.labels))
    labs_x = sorted([(la.x, idx_l, la) for idx_l, la in labs], key=lambda t: (t[0], t[1]))
    lx_vals = [t[0] for t in labs_x]
    lc_pairs = []
    for p1 in range(len(labs_x)):
        x1, i, la = labs_x[p1]
        for p2 in range(p1 + 1, len(labs_x)):
            if lx_vals[p2] - x1 > LABEL_CLEAR * u + 1e-9:
                break
            _, j, lb = labs_x[p2]
            if _dist((la.x, la.y), (lb.x, lb.y)) <= LABEL_CLEAR * u + 1e-9:
                lc_pairs.append((i, j) if i < j else (j, i))
    for i, j in sorted(lc_pairs):
        la, lb = d.labels[i], d.labels[j]
        F.append(_finding("label_collision", "warning", [f"label:{i}", f"label:{j}"],
                          _union_box((la.x, la.y), (lb.x, lb.y), pad=pad),
                          f"labels {la.text or la.net} and {lb.text or lb.net} are within one grid"))
    db_list = sorted([(dboxes[dev.name][0], dboxes[dev.name][2], di) for di, dev in enumerate(devs)])
    db_x0 = [t[0] for t in db_list]
    db_max_w = max((t[1] - t[0] for t in db_list), default=0.0)
    for i, la in labs:
        p = (la.x, la.y)
        lo_db = bisect.bisect_left(db_x0, p[0] - db_max_w - LABEL_CLEAR * u - 1.0)
        hi_db = bisect.bisect_right(db_x0, p[0] + LABEL_CLEAR * u + 1.0)
        for _, _, di in sorted(db_list[lo_db:hi_db], key=lambda t: t[2]):
            dev = devs[di]
            if any(_dist(p, (q.x, q.y)) <= tol for q in dev.pins.values()):
                continue                                   # attached to this device's pin
            if box_point_dist(dboxes[dev.name], p) < LABEL_CLEAR * u - 1e-9:
                F.append(_finding("label_collision", "warning", [f"label:{i}", dev.name],
                                  _union_box(p, dboxes[dev.name]),
                                  f"label {la.text or la.net} is closer than one grid to {dev.name}"))

    # ---------------------------------------------------------------- info
    j_all_ord = sorted((x, y) for x, y, _n in d.junctions)
    ja_xs = [t[0] for t in j_all_ord]
    for i, la in labs:
        if la.kind not in ("power", "ground"):
            continue
        p = (la.x, la.y)
        cand_s = sgrid.get((int(math.floor(p[0] / cs_s)), int(math.floor(p[1] / cs_s))), ())
        on_wire = any(on_segment(p, segs[si][3], segs[si][4], tol) for si in cand_s)
        on_pin = any(
            _dist(p, (pins[pi][0], pins[pi][1])) <= tol
            for pi in range(bisect.bisect_left(pin_xs, p[0] - tol), bisect.bisect_right(pin_xs, p[0] + tol))
        )
        on_dot = any(
            _dist(p, j_all_ord[ji]) <= tol
            for ji in range(bisect.bisect_left(ja_xs, p[0] - tol), bisect.bisect_right(ja_xs, p[0] + tol))
        )
        if not (on_wire or on_pin or on_dot):                  # touching a foreign net is label_on_foreign_net
            F.append(_finding("detached_marker", "info", [f"label:{i}"], _union_box(p, pad=pad),
                              f"{la.kind} marker of net {la.net} touches no wire, pin or junction"))

    order = {"error": 0, "warning": 1, "info": 2}
    return sorted(F, key=lambda f: order[f["severity"]])


def _separation(A, B) -> float:
    """Minimum translation that separates two intersecting boxes (the penetration depth)."""
    return min(min(A[2] - B[0], B[2] - A[0]), min(A[3] - B[1], B[3] - A[1]))


def _is_block(dev: DDevice) -> bool:
    """A multi-pin part whose `overlap_box` keeps its full ink extent away from the pins."""
    return dev.kind not in TRANSISTORS and len(dev.pins) > 2


def _joined_at(a: DDevice, b: DDevice, box, u: float) -> bool:
    """a and b have same-net pins <= JOINT grid apart, both within JOINT grid of the overlap box (a pin-to-pin joint:
    the box overlap there is symbol-box slack, e.g. a resistor zigzag beside a transistor's empty box corner)."""
    for p in a.pins.values():
        for q in b.pins.values():
            if p.net and p.net == q.net and max(abs(p.x - q.x), abs(p.y - q.y)) <= JOINT * u + 1e-9 and \
                    box_point_dist(box, (p.x, p.y)) <= JOINT * u + 1e-9 and \
                    box_point_dist(box, (q.x, q.y)) <= JOINT * u + 1e-9:
                return True
    return False


def _overlap_clusters(pairs: list, pad: float) -> list[dict]:
    """One same_net_overlap finding per cluster of mutually overlapping segments of one net (union-find), so a bundle
    of k overlapping wires is one finding, not k^2."""
    parent: dict = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for net, (a, b), _ov in pairs:
        ra, rb = find((net, a)), find((net, b))
        if ra != rb:
            parent[ra] = rb
    groups: dict = {}
    for net, (a, b), ov in pairs:
        g = groups.setdefault(find((net, a)), {"net": net, "segs": set(), "pts": []})
        g["segs"].update((a, b))
        g["pts"] += list(ov)
    out = []
    for g in sorted(groups.values(), key=lambda g: (g["net"], sorted(g["segs"]))):
        segs = sorted(g["segs"], key=lambda t: tuple(int(v) for v in t.split(":")[1].split("/")))
        out.append(_finding("same_net_overlap", "warning", segs, _union_box(*g["pts"], pad=pad),
                            f"{len(segs)} wire segments of net {g['net']} run along one line"))
    return out


def _rotation_class(dev: DDevice):
    """Orientation up to a horizontal mirror (analog-canvas compares rotation only)."""
    o = orientation_descriptor(dev)
    if dev.kind in TRANSISTORS:
        return o.get("drain")
    if "axis" in o:
        return o["axis"]
    return None


def _wire_loops(d: Drawing, tol: float, pad: float) -> list[dict]:
    """Per net, union-find over wire pieces (split at same-net points); a piece joining two points already joined
    closes a loop."""
    q = max(tol, 1e-9)
    out = []
    for net, pieces in sorted(net_pieces(d, tol).items()):
        parent: dict = {}

        def find(a):
            parent.setdefault(a, a)
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        for i, a, b in pieces:
            ra, rb = find(_key(a, q)), find(_key(b, q))
            if ra == rb:
                out.append(_finding("wire_loop", "warning", [f"wire:{i}"], _union_box(a, b, pad=pad),
                                    f"a wire of net {net} joins two points that are already joined"))
            else:
                parent[ra] = rb
    return out


def summary(findings: list[dict]) -> dict:
    """{'errors', 'warnings', 'info', 'gate_failed', 'by_code': {code: n}}."""
    by: dict[str, int] = {}
    for f in findings:
        by[f["code"]] = by.get(f["code"], 0) + 1
    return {"errors": sum(f["severity"] == "error" for f in findings),
            "warnings": sum(f["severity"] == "warning" for f in findings),
            "info": sum(f["severity"] == "info" for f in findings),
            "gate_failed": any(f["gate"] for f in findings), "by_code": by}


def gate_failed(findings: list[dict]) -> bool:
    return any(f["gate"] for f in findings)


__all__ = ["check", "summary", "gate_failed", "resolve_junctions", "resolve_nets", "is_pseudo", "segments",
           "seg_pairs", "crossing_points", "bend_points", "chains", "net_pieces", "on_segment", "on_interior",
           "collinear_overlap", "proper_cross", "clip_segment", "device_box", "overlap_box", "ERRORS", "WARNINGS",
           "INFOS", "PSEUDO"]
