# Portions adapted from virtuoso-bridge-lite (https://github.com/Arcadia-1/virtuoso-bridge-lite), src/virtuoso_bridge/virtuoso/schematic/exact_geometry.py and src/virtuoso_bridge/virtuoso/schematic/manifest.py, MIT License, Copyright (c) 2025-2026 Zhishuai Zhang, Xintian Li, Nan Sun, Lu Jie.
"""Exact-geometry transfer of a reference drawing onto our symbol set (round 7, plan P3.4).

A reference `Drawing` (an official drawing in any symbol set) is redrawn with OUR symbols while every horizontal and
vertical relation of its wires stays exact. Target symbols have other pin offsets than the reference symbols, so device
origins move; the wires follow.

Method (VB = virtuoso-bridge-lite, `exact_geometry.solve_exact_geometry` and `manifest.apply_terminal_escape_detours`)
  * Variables: device origins (`d:<name>`) and reference points (`p:<id>`: wire corners and ends, junctions, label
    points). Reference items that coincide (same net) share one point; a point on a device pin is not a variable but
    the expression origin + transform(offset) (VB "endpoint expression"). Pins of several devices that touch become
    contact equalities on both axes.
  * Equalities (VB `add_exact_edge`): a wire segment whose reference ends share x (y) gets x (y) equality of its
    solved ends. Ours on top: a point lying on the interior of a same-net segment (a T) shares that segment's
    perpendicular coordinate.
  * Each axis is solved by BFS over the equality components (VB `solve_axis`); an inconsistent cycle raises
    `ExactGeometryError` naming the conflicting edge. A component holding a device gets the least-squares translation
    toward the scaled reference coordinates (VB); a component without devices (label stubs, free corners) follows the
    displacement of what it is wired to, so stubs keep their reference length (ours). Translations are snapped to the
    grid (round half up), which keeps every equality exact.
  * Audit (VB `geometryAudit`): equality per edge; the direction sign of every segment (VB checks DX/DY on diagonals;
    we also flag collapsed or folded orthogonal segments).
  * Ours: (a) device-box overlaps, (b) order inversions of device pairs whose reference centres are more than half a
    pitch apart, (c) shorts (points of different nets coinciding, a point on the interior of a foreign wire -
    orthogonal or diagonal, as xschem joins a wire end lying on any wire -, collinear overlap of foreign wires),
    broken Ts and split nets. Optional repair (default on) shifts whole equality components by grid steps with
    CP-SAT (minimal weighted movement; soft priorities exact > overlap > order > alignment), so no equality is ever
    relaxed; a point that lands on a foreign diagonal is kept at or beyond the diagonal's extent on one axis when
    the reference allows it. What remains is returned in the audit, never raised.
  * Ours (VB rule, generalised): a wire segment passing over a pin of another net gets a deterministic dogleg; VB's
    terminal escape (shift the run away from the terminal's device, jogs at both ends, or move a free end unless that
    drops a same-net T) when the segment ends at a same-net terminal, else a local bump around the foreign pins away
    from their device. A diagonal segment over any foreign point gets one kink vertex that keeps its DX/DY signs.
    Every dogleg is logged; a dogleg that would split its net is reverted.
  * Ours: pins our symbol draws but the reference hides (controlled-source inputs; net in
    `ref.meta['implicit_pins']`) get a label of their net (and so does every other piece of that net without one),
    so the drawing is electrically complete under name joins; without it they are `unwired_pin` violations.

Public API
  transfer(ref, target_pins, *, orient, scale, grid, ...) -> TransferResult(drawing, audit, doglegs, orient)
  oracle_layout(ref, target_pins, ...)  -> {device: Placement(origin, rot, mirror)} (oracle-placement arm)
  choose_orientation(ref_dev, offsets)  -> (rot, mirror) of our symbol matching the reference pin arrangement
  suggest_scale(ref, target_pins)       -> reference -> our units scale (symbol size ratio)
  round2_targets(ref)                   -> (target_pins, target_boxes, symbols) from `symbols.LIB` (= xschem house pins)
  apply_doglegs(drawing), geometry_audit(drawing, ref) -> the foreign-terminal repair and the electrical audit alone
  ExactGeometryError                    -> inconsistent equalities (.edge, .axis)

Coordinates are screen coordinates (y down), as in `drawing.py`. `target_pins[dev][role]` is the pin offset of our
symbol in its local unrotated frame; `orient[dev] = (rot, mirror)` follows `drawing.transform` (clockwise rotation,
then horizontal mirror about the origin). Output device `x, y` is the origin of our symbol in that convention.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Iterable, NamedTuple

from .drawing import DDevice, DLabel, DPin, DWire, Drawing, net_components, orientation_descriptor, transform

Point = tuple[float, float]
Expr = tuple[str, Point]                 # (variable, offset): value = var + offset

ORIENTATIONS: tuple[tuple[int, bool], ...] = (
    (0, False), (0, True), (180, False), (180, True), (90, False), (90, True), (270, False), (270, True),
)
_AXES = ("x", "y")
_EPS = 1e-9
# soft priorities of the repair; deviation costs (1 + devices in the component) per grid step. Kept moderate:
# CP-SAT proves optimality ~100x slower with 1e9-scale coefficients.
_WEIGHTS = {"exact": 10 ** 6, "overlap": 10 ** 4, "order": 10 ** 3, "align": 10 ** 2}


class ExactGeometryError(ValueError):
    """Inconsistent exact equalities. `edge` is the conflicting edge's metadata, `axis` 'x' or 'y'."""

    def __init__(self, msg: str, edge: dict | None = None, axis: str | None = None):
        super().__init__(msg)
        self.edge = edge or {}
        self.axis = axis


class Placement(NamedTuple):
    origin: Point
    rot: int
    mirror: bool


@dataclass
class TransferResult:
    drawing: Drawing
    audit: dict
    doglegs: list
    orient: dict[str, tuple[int, bool]] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        """True when no exactness / electrical violation remains: equalities, direction signs, Ts, shorts (incl. points
        on foreign diagonals), foreign pins on wires, split nets and unwired pins. Overlaps, order inversions and
        misalignments are reported separately and do not affect `ok`."""
        return not self.audit.get("violations")

    def placements(self) -> dict[str, Placement]:
        return {n: Placement((d.x, d.y), d.rot, d.mirror) for n, d in self.drawing.devices.items()}


# ============================================================================ small helpers
def _r(v: float) -> float:
    v = round(float(v), 9)
    return 0.0 if v == 0 else v


def _snap(v: float, grid: float) -> float:
    """Round half up to the grid."""
    if grid <= 0:
        return _r(v)
    return _r(math.floor(round(v / grid, 9) + 0.5) * grid)


def _sign(v: float) -> int:
    return 0 if abs(v) <= _EPS else (1 if v > 0 else -1)


def _xf_box(box: tuple[float, float, float, float], rot: int, mirror: bool) -> tuple[float, float, float, float]:
    x0, y0, x1, y1 = box
    pts = [transform(x, y, rot, mirror) for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (_r(min(xs)), _r(min(ys)), _r(max(xs)), _r(max(ys)))


def _pin_box(offsets: dict[str, Point], pad: float) -> tuple[float, float, float, float]:
    if not offsets:
        return (-pad, -pad, pad, pad)
    xs = [p[0] for p in offsets.values()]
    ys = [p[1] for p in offsets.values()]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    if x1 - x0 <= _EPS:
        x0, x1 = x0 - pad, x1 + pad
    if y1 - y0 <= _EPS:
        y0, y1 = y0 - pad, y1 + pad
    return (x0, y0, x1, y1)


def _on_open_axis_segment(p: Point, a: Point, b: Point, eps: float = 1e-6) -> bool:
    """VB `_point_on_open_axis_segment` with a tolerance: p strictly inside an orthogonal segment."""
    if abs(a[0] - b[0]) <= eps and abs(p[0] - a[0]) <= eps:
        return min(a[1], b[1]) + eps < p[1] < max(a[1], b[1]) - eps
    if abs(a[1] - b[1]) <= eps and abs(p[1] - a[1]) <= eps:
        return min(a[0], b[0]) + eps < p[0] < max(a[0], b[0]) - eps
    return False


def _on_segment(p: Point, a: Point, b: Point, eps: float) -> bool:
    (x, y), (x0, y0), (x1, y1) = p, a, b
    if not (min(x0, x1) - eps <= x <= max(x0, x1) + eps and min(y0, y1) - eps <= y <= max(y0, y1) + eps):
        return False
    dx, dy = x1 - x0, y1 - y0
    n = math.hypot(dx, dy)
    if n <= eps:
        return math.hypot(x - x0, y - y0) <= eps
    return abs((x - x0) * dy - (y - y0) * dx) / n <= eps


def _on_open_segment(p: Point, a: Point, b: Point, eps: float = 1e-6) -> bool:
    """p on the open interior of any segment (orthogonal or diagonal): on the closed segment, not at an end."""
    if abs(p[0] - a[0]) <= eps and abs(p[1] - a[1]) <= eps:
        return False
    if abs(p[0] - b[0]) <= eps and abs(p[1] - b[1]) <= eps:
        return False
    return _on_segment(p, a, b, eps)


def _cross2(u: Point, v: Point) -> float:
    return u[0] * v[1] - u[1] * v[0]


def _fmt(p: Point) -> str:
    return f"({p[0]:g},{p[1]:g})"


# ============================================================================ orientation choice
def choose_orientation(ref_dev: DDevice, offsets: dict[str, Point],
                       box: tuple[float, float, float, float] | None = None,
                       candidates: Iterable[tuple[int, bool]] = ORIENTATIONS) -> tuple[int, bool]:
    """(rot, mirror) of our symbol whose pin arrangement best matches the reference device's pins.

    Primary key: agreement of `drawing.orientation_descriptor` (MOS gate side + drain direction, BJT base side +
    collector direction, two-terminal axis + first pin). Secondary: summed cosine between the reference and our pin
    directions from the pin centroid. Ties keep the earlier candidate (fewest transforms first).
    """
    roles = sorted(r for r in ref_dev.pins if r in offsets)
    cands = list(candidates)
    if not roles or not cands:
        return cands[0] if cands else (0, False)
    ref_desc = orientation_descriptor(ref_dev)
    rcx = sum(ref_dev.pins[r].x for r in roles) / len(roles)
    rcy = sum(ref_dev.pins[r].y for r in roles) / len(roles)

    def unit(dx, dy):
        n = math.hypot(dx, dy)
        return (0.0, 0.0) if n <= _EPS else (dx / n, dy / n)

    ref_dirs = {r: unit(ref_dev.pins[r].x - rcx, ref_dev.pins[r].y - rcy) for r in roles}
    best_key, best = None, cands[0]
    for idx, (rot, mir) in enumerate(cands):
        pts = {r: transform(offsets[r][0], offsets[r][1], rot, mir) for r in offsets}
        tmp = DDevice(ref_dev.name, ref_dev.kind, pins={r: DPin(r, x, y) for r, (x, y) in pts.items()},
                      bbox=_xf_box(box, rot, mir) if box else None)
        desc = orientation_descriptor(tmp)
        agree = sum(1 for k, v in ref_desc.items() if v is not None and desc.get(k) == v)
        ocx = sum(pts[r][0] for r in roles) / len(roles)
        ocy = sum(pts[r][1] for r in roles) / len(roles)
        align = 0.0
        for r in roles:
            u = unit(pts[r][0] - ocx, pts[r][1] - ocy)
            align += u[0] * ref_dirs[r][0] + u[1] * ref_dirs[r][1]
        key = (-agree, -round(align, 6), idx)
        if best_key is None or key < best_key:
            best_key, best = key, (rot, mir)
    return best


# ============================================================================ internal records
@dataclass
class _Dev:
    name: str
    ref: DDevice
    var: str
    rot: int
    mirror: bool
    offsets: dict[str, Point]          # transformed (screen) pin offsets, all target roles
    box: tuple[float, float, float, float]   # transformed box offsets
    pref: Point
    kept_reference: bool = False
    symbol: str = ""

    def centre_off(self) -> Point:
        x0, y0, x1, y1 = self.box
        return ((x0 + x1) / 2.0, (y0 + y1) / 2.0)


@dataclass
class _Group:
    gid: int
    net: str
    x: float                           # scaled reference coordinates
    y: float
    items: list = field(default_factory=list)
    pins: list = field(default_factory=list)   # [(dev, role)]
    expr: Expr = ("", (0.0, 0.0))

    @property
    def ref(self) -> Point:
        return (self.x, self.y)

    def desc(self) -> str:
        if self.pins:
            d, r = self.pins[0]
            return f"{d}.{r}"
        return f"{self.net or '?'}@{_fmt(self.ref)}"


@dataclass
class _Seg:
    wi: int
    k: int
    ga: int
    gb: int
    net: str

    @property
    def id(self) -> str:
        return f"w{self.wi}.{self.k}"


@dataclass(frozen=True)
class _Sep:
    """Order constraint on one axis: val(hi) - val(lo) > 0 (strict), >= gap, or == 0 (equal)."""
    axis: int
    lo: Expr
    hi: Expr
    cls: str
    tag: tuple
    strict: bool = False
    gap: float = 0.0
    equal: bool = False


# ============================================================================ the solver
class _Transfer:
    def __init__(self, ref: Drawing, target_pins, orient, scale, grid, target_boxes, symbols, pitch, repair,
                 orientations, clearance, tol, max_rounds, implicit_labels: bool = True):
        if not (math.isfinite(scale) and scale > 0):
            raise ValueError("scale must be a positive finite number")
        if not (math.isfinite(grid) and grid >= 0):
            raise ValueError("grid must be a non-negative finite number")
        self.ref = ref
        self.target_pins = target_pins or {}
        self.orient_in = orient or {}
        self.scale = float(scale)
        self.grid = float(grid)
        self.target_boxes = target_boxes or {}
        self.symbols = symbols or {}
        self.repair = repair
        self.orientations = tuple(orientations) if orientations else ORIENTATIONS
        self.clearance = float(clearance) if clearance else (self.grid or 10.0)
        self.tol = (float(tol) if tol is not None else 1e-3 * (ref.unit or 1.0)) * self.scale
        self.max_rounds = max_rounds
        self.devs: dict[str, _Dev] = {}
        self.groups: list[_Group] = []
        self.item_group: dict[tuple, int] = {}
        self.segs: list[_Seg] = []
        self.tees: list[tuple[int, _Seg]] = []
        self.pref: dict[str, Point] = {}
        self.eqs: dict[int, list] = {0: [], 1: []}
        self.edges: list[dict] = []
        self.audit_notes: dict = {"kept_reference_symbols": [], "extra_target_pins": []}
        self.pitch = pitch
        self.implicit_labels = bool(implicit_labels)
        self.added_labels: list[dict] = []

    # ------------------------------------------------------------------ setup
    def setup(self):
        s = self.scale
        for name in sorted(self.ref.devices):
            self._setup_device(self.ref.devices[name])
        if self.pitch is None:
            sides = []
            for d in self.ref.devices.values():
                if d.bbox:
                    x0, y0, x1, y1 = d.bbox
                else:
                    xs = [p.x for p in d.pins.values()] or [d.x]
                    ys = [p.y for p in d.pins.values()] or [d.y]
                    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
                sides.append(max(x1 - x0, y1 - y0, self.ref.unit or 0.0) * s)
            sides.sort()
            self.pitch = sides[len(sides) // 2] if sides else 4 * (self.grid or 10.0)
        self._build_groups()
        self._build_edges()

    def _setup_device(self, d: DDevice):
        s = self.scale
        name = d.name
        if name in self.target_pins:
            local = {r: (float(p[0]), float(p[1])) for r, p in self.target_pins[name].items()}
            missing = sorted(r for r in d.pins if r not in local)
            if missing:
                raise ValueError(f"target symbol of {name} has no pin offset for reference pin(s) {missing}")
            extra = sorted(r for r in local if r not in d.pins)
            if extra:
                implicit = (self.ref.meta.get("implicit_pins") or {}).get(name) or {}
                self.audit_notes["extra_target_pins"].append(
                    {"device": name, "roles": extra, "nets": {r: str(implicit.get(r, "") or "") for r in extra}})
            lbox = self.target_boxes.get(name)
            lbox = tuple(float(v) for v in lbox) if lbox else _pin_box(local, self.grid or 10.0)
            if name in self.orient_in:
                rot, mir = self.orient_in[name]
                rot, mir = int(rot) % 360, bool(mir)
            else:
                rot, mir = choose_orientation(d, local, lbox, self.orientations)
            offsets = {r: tuple(_r(v) for v in transform(p[0], p[1], rot, mir)) for r, p in local.items()}
            box = _xf_box(lbox, rot, mir)
            common = [r for r in sorted(d.pins) if r in offsets]
            if common:
                pref = (sum(d.pins[r].x * s - offsets[r][0] for r in common) / len(common),
                        sum(d.pins[r].y * s - offsets[r][1] for r in common) / len(common))
            else:
                pref = (d.x * s, d.y * s)
            dev = _Dev(name, d, f"d:{name}", rot, mir, offsets, box, pref, False, self.symbols.get(name, ""))
        else:
            # no target symbol: keep the reference symbol's own pin geometry (never guess an offset)
            ox, oy = d.x * s, d.y * s
            offsets = {r: (_r(p.x * s - ox), _r(p.y * s - oy)) for r, p in d.pins.items()}
            if d.bbox:
                box = (d.bbox[0] * s - ox, d.bbox[1] * s - oy, d.bbox[2] * s - ox, d.bbox[3] * s - oy)
            else:
                box = _pin_box(offsets, self.grid or 10.0)
            # the offsets are already in screen coordinates; rot/mirror are the reference's, for provenance only
            dev = _Dev(name, d, f"d:{name}", int(d.rot) % 360, bool(d.mirror), offsets, box, (ox, oy), True,
                       d.symbol)
            self.audit_notes["kept_reference_symbols"].append(name)
        self.devs[name] = dev
        self.pref[dev.var] = dev.pref

    def _build_groups(self):
        s, tol = self.scale, self.tol
        items: list[tuple[tuple, float, float, str]] = []
        for name in sorted(self.ref.devices):
            d = self.ref.devices[name]
            for role in sorted(d.pins):
                p = d.pins[role]
                items.append((("pin", name, role), p.x * s, p.y * s, p.net or ""))
        for i, w in enumerate(self.ref.wires):
            for k, (x, y) in enumerate(w.pts):
                items.append((("wire", i, k), x * s, y * s, w.net or ""))
        for j, (x, y, n) in enumerate(self.ref.junctions):
            items.append((("junction", j), x * s, y * s, n or ""))
        for li, lab in enumerate(self.ref.labels):
            items.append((("label", li), lab.x * s, lab.y * s, lab.net or ""))

        # 1) clusters of coincident items (any net)
        parent = list(range(len(items)))

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        cell = max(tol * 4.0, 1e-9)
        buckets: dict[tuple[int, int], list[int]] = {}
        for idx, (_, x, y, _) in enumerate(items):
            cx, cy = math.floor(x / cell), math.floor(y / cell)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for jdx in buckets.get((cx + dx, cy + dy), ()):
                        if abs(items[jdx][1] - x) <= tol and abs(items[jdx][2] - y) <= tol:
                            ra, rb = find(idx), find(jdx)
                            if ra != rb:
                                parent[max(ra, rb)] = min(ra, rb)
            buckets.setdefault((cx, cy), []).append(idx)
        clusters: dict[int, list[int]] = {}
        for idx in range(len(items)):
            clusters.setdefault(find(idx), []).append(idx)

        # 2) split each cluster by net; unnamed items join the single named net of the cluster
        parts: list[list[int]] = []
        for root in sorted(clusters):
            members = clusters[root]
            by_net: dict[str, list[int]] = {}
            for idx in members:
                by_net.setdefault(items[idx][3], []).append(idx)
            named = sorted(n for n in by_net if n)
            if "" in by_net and len(named) == 1:
                by_net[named[0]] = sorted(by_net[named[0]] + by_net.pop(""))
            parts.extend(sorted(by_net.values(), key=lambda m: m[0]))
        parts.sort(key=lambda m: m[0])

        for members in parts:
            gid = len(self.groups)
            first = items[members[0]]
            net = next((items[i][3] for i in members if items[i][3]), "")
            g = _Group(gid, net, first[1], first[2])
            for idx in members:
                key = items[idx][0]
                g.items.append(key)
                self.item_group[key] = gid
                if key[0] == "pin":
                    g.pins.append((key[1], key[2]))
            if g.pins:
                d0, r0 = g.pins[0]
                p0 = self.ref.devices[d0].pins[r0]
                g.x, g.y = p0.x * s, p0.y * s
                g.expr = (self.devs[d0].var, self.devs[d0].offsets[r0])
            else:
                var = f"p:{gid:05d}"
                g.expr = (var, (0.0, 0.0))
                self.pref[var] = (g.x, g.y)
            self.groups.append(g)

    def _pin_expr(self, dev: str, role: str) -> Expr:
        d = self.devs[dev]
        return (d.var, d.offsets[role])

    def _add_edge(self, kind: str, eid: str, net: str, ga: _Group, ea: Expr, gb: _Group, eb: Expr,
                  same_x: bool, same_y: bool):
        meta = {"kind": kind, "id": eid, "net": net, "a": ga.desc(), "b": gb.desc()}
        if same_x:
            self.eqs[0].append((ea, eb, meta))
        if same_y:
            self.eqs[1].append((ea, eb, meta))
        self.edges.append({**meta, "same_x": same_x, "same_y": same_y, "ea": ea, "eb": eb,
                           "ref_delta": (_r(gb.x - ga.x), _r(gb.y - ga.y))})

    def _build_edges(self):
        tol = self.tol
        # contacts: pins of several devices touching in the reference
        for g in self.groups:
            for dev, role in g.pins[1:]:
                d0, r0 = g.pins[0]
                self._add_edge("contact", f"{d0}.{r0}~{dev}.{role}", g.net, g, self._pin_expr(d0, r0), g,
                               self._pin_expr(dev, role), True, True)
        # wire segments (VB route edges)
        for i, w in enumerate(self.ref.wires):
            for k in range(len(w.pts) - 1):
                ga = self.groups[self.item_group[("wire", i, k)]]
                gb = self.groups[self.item_group[("wire", i, k + 1)]]
                seg = _Seg(i, k, ga.gid, gb.gid, w.net or "")
                self.segs.append(seg)
                if ga.gid == gb.gid:
                    continue
                same_x = abs(ga.x - gb.x) <= tol
                same_y = abs(ga.y - gb.y) <= tol
                self._add_edge("wire", seg.id, seg.net, ga, ga.expr, gb, gb.expr, same_x, same_y)
        # tees: a same-net point on the open interior of a segment shares its perpendicular coordinate
        segs_by_net: dict[str, list[_Seg]] = {}
        for seg in self.segs:
            if seg.ga != seg.gb:
                segs_by_net.setdefault(seg.net, []).append(seg)
        for g in self.groups:
            for seg in segs_by_net.get(g.net, ()):
                if g.gid in (seg.ga, seg.gb):
                    continue
                a, b = self.groups[seg.ga], self.groups[seg.gb]
                if not _on_segment(g.ref, a.ref, b.ref, tol):
                    continue
                if math.hypot(g.x - a.x, g.y - a.y) <= tol or math.hypot(g.x - b.x, g.y - b.y) <= tol:
                    continue
                self.tees.append((g.gid, seg))
                same_x = abs(a.x - b.x) <= tol
                same_y = abs(a.y - b.y) <= tol
                if same_x or same_y:
                    self._add_edge("tee", f"{g.desc()}@{seg.id}", g.net, a, a.expr, g, g.expr, same_x, same_y)

    # ------------------------------------------------------------------ axis solve (VB solve_axis)
    def solve(self):
        self.comp: dict[int, dict[str, int]] = {}
        self.rel: dict[int, dict[str, float]] = {}
        self.comps: dict[int, list[list[str]]] = {}
        for axis in (0, 1):
            graph: dict[str, list] = {v: [] for v in sorted(self.pref)}
            for ea, eb, meta in self.eqs[axis]:
                (va, oa), (vb, ob) = ea, eb
                delta = oa[axis] - ob[axis]
                graph[va].append((vb, delta, meta))
                graph[vb].append((va, -delta, meta))
            comp, rel, comps = {}, {}, []
            for root in sorted(graph):
                if root in comp:
                    continue
                cid = len(comps)
                relative = {root: 0.0}
                pending = [root]
                for cur in pending:
                    for nb, delta, meta in graph[cur]:
                        expected = _r(relative[cur] + delta)
                        if nb in relative:
                            if not math.isclose(relative[nb], expected, abs_tol=1e-6):
                                ax = _AXES[axis].upper()
                                raise ExactGeometryError(
                                    f"{self.ref.name}: inconsistent exact {ax} equalities at {meta['kind']} "
                                    f"{meta['id']} ({meta['a']} -> {meta['b']}, net {meta['net']!r}): "
                                    f"{nb} is at {relative[nb]:g} relative to {root} by one path and at "
                                    f"{expected:g} by this edge", edge=dict(meta), axis=_AXES[axis])
                            continue
                        relative[nb] = expected
                        pending.append(nb)
                for v in pending:
                    comp[v] = cid
                    rel[v] = relative[v]
                comps.append(pending)
            self.comp[axis], self.rel[axis], self.comps[axis] = comp, rel, comps
        self._translations()

    def _ref_coord(self, g: _Group, axis: int) -> float:
        return g.x if axis == 0 else g.y

    def val(self, e: Expr, axis: int) -> float:
        var, off = e
        return _r(self.t[axis][self.comp[axis][var]] + self.rel[axis][var] + off[axis])

    def point(self, e: Expr) -> Point:
        return (self.val(e, 0), self.val(e, 1))

    def _translations(self):
        """LSQ translation per device component (VB); free components follow their wired neighbours (ours)."""
        g = self.grid
        self.t = {0: {}, 1: {}}
        self.anchored = {0: set(), 1: set()}
        for axis in (0, 1):
            comps, rel = self.comps[axis], self.rel[axis]
            for cid, vars_ in enumerate(comps):
                devvars = sorted(v for v in vars_ if v.startswith("d:"))
                if not devvars:
                    continue
                t = sum(self.pref[v][axis] - rel[v] for v in vars_) / len(vars_)
                dev = self.devs[devvars[0][2:]]
                off = dev.offsets[sorted(dev.offsets)[0]][axis] if dev.offsets else 0.0
                rep = rel[dev.var] + off
                self.t[axis][cid] = _r(_snap(t + rep, g) - rep)
                self.anchored[axis].add(cid)
            # links between components through segments and tees (point-level displacement)
            links: dict[int, list] = {}
            for seg in self.segs:
                ga, gb = self.groups[seg.ga], self.groups[seg.gb]
                ca, cb = self.comp[axis][ga.expr[0]], self.comp[axis][gb.expr[0]]
                if ca != cb:
                    links.setdefault(ca, []).append(("seg", ga, gb))
                    links.setdefault(cb, []).append(("seg", gb, ga))
            for gid, seg in self.tees:
                p = self.groups[gid]
                cp = self.comp[axis][p.expr[0]]
                links.setdefault(cp, []).append(("tee", p, seg))
            resolved = set(self.anchored[axis])
            pending = [c for c in range(len(comps)) if c not in resolved]
            while pending:
                new = {}
                for cid in pending:
                    cands = []
                    for link in links.get(cid, ()):
                        if link[0] == "seg":
                            _, mine, other = link
                            co = self.comp[axis][other.expr[0]]
                            if co not in resolved or co == cid:
                                continue
                            disp = self._val_t(other.expr, axis) - self._ref_coord(other, axis)
                            target = self._ref_coord(mine, axis) + disp
                        else:
                            _, mine, seg = link
                            a, b = self.groups[seg.ga], self.groups[seg.gb]
                            ca, cb = self.comp[axis][a.expr[0]], self.comp[axis][b.expr[0]]
                            if ca not in resolved or cb not in resolved or cid in (ca, cb):
                                continue
                            ra, rb = self._ref_coord(a, axis), self._ref_coord(b, axis)
                            va, vb = self._val_t(a.expr, axis), self._val_t(b.expr, axis)
                            if abs(rb - ra) <= _EPS:
                                target = self._ref_coord(mine, axis) + (va - ra)
                            else:
                                frac = (self._ref_coord(mine, axis) - ra) / (rb - ra)
                                target = va + frac * (vb - va)
                        cands.append(target - self.rel[axis][mine.expr[0]] - mine.expr[1][axis])
                    if cands:
                        new[cid] = sum(cands) / len(cands)
                if not new:
                    break
                for cid, t in new.items():
                    rep = self.rel[axis][comps[cid][0]]
                    self.t[axis][cid] = _r(_snap(t + rep, g) - rep)
                    resolved.add(cid)
                pending = [c for c in pending if c not in new]
            for cid in pending:
                vars_ = comps[cid]
                t = sum(self.pref[v][axis] - rel[v] for v in vars_) / len(vars_)
                rep = rel[vars_[0]]
                self.t[axis][cid] = _r(_snap(t + rep, g) - rep)

    def _val_t(self, e: Expr, axis: int) -> float:
        var, off = e
        return self.t[axis][self.comp[axis][var]] + self.rel[axis][var] + off[axis]

    # ------------------------------------------------------------------ constraints & evaluation
    def _sep_ordered(self, axis: int, ea: Expr, eb: Expr, ref_delta: float, cls: str, tag: tuple,
                     strict: bool = True, gap: float = 0.0) -> _Sep:
        """Keep the reference order of ea -> eb on `axis` (ref_delta = ref(eb) - ref(ea), non-zero)."""
        if ref_delta > 0:
            return _Sep(axis, ea, eb, cls, tag, strict, gap)
        return _Sep(axis, eb, ea, cls, tag, strict, gap)

    def _cross(self, s: _Sep) -> bool:
        c = self.comp[s.axis]
        return c[s.lo[0]] != c[s.hi[0]]

    def _sat(self, s: _Sep) -> bool:
        d = self.val(s.hi, s.axis) - self.val(s.lo, s.axis)
        if s.equal:
            return abs(d) <= 1e-6
        if s.strict:
            return d > 1e-6
        return d >= s.gap - 1e-6

    def always_constraints(self) -> list[_Sep]:
        out = []
        tol = self.tol
        for seg in self.segs:
            ga, gb = self.groups[seg.ga], self.groups[seg.gb]
            if ga.gid == gb.gid:
                continue
            for axis in (0, 1):
                rd = self._ref_coord(gb, axis) - self._ref_coord(ga, axis)
                if abs(rd) > tol:
                    out.append(self._sep_ordered(axis, ga.expr, gb.expr, rd, "exact", ("seg", seg.id, axis)))
        for gid, seg in self.tees:
            p, a, b = self.groups[gid], self.groups[seg.ga], self.groups[seg.gb]
            for axis in (0, 1):
                ra, rb = self._ref_coord(a, axis), self._ref_coord(b, axis)
                if abs(rb - ra) <= tol or abs(a.x - b.x) > tol and abs(a.y - b.y) > tol:
                    continue          # perpendicular axis (equality) or diagonal host
                lo, hi = (a, b) if ra < rb else (b, a)
                out.append(_Sep(axis, lo.expr, p.expr, "exact", ("tee-lo", gid, seg.id), False, 0.0))
                out.append(_Sep(axis, p.expr, hi.expr, "exact", ("tee-hi", gid, seg.id), False, 0.0))
        return [s for s in out if self._cross(s)]

    def _dev_box(self, d: _Dev) -> tuple[float, float, float, float]:
        ox, oy = self.val((d.var, (0.0, 0.0)), 0), self.val((d.var, (0.0, 0.0)), 1)
        x0, y0, x1, y1 = d.box
        return (_r(ox + x0), _r(oy + y0), _r(ox + x1), _r(oy + y1))

    def _ref_centre(self, d: _Dev) -> Point:
        cx, cy = d.ref.center()
        return (cx * self.scale, cy * self.scale)

    def evaluate(self) -> dict:
        tol = self.tol
        violations, lazy = [], []
        # VB audit: equalities
        for axis in (0, 1):
            for ea, eb, meta in self.eqs[axis]:
                if abs(self.val(ea, axis) - self.val(eb, axis)) > 1e-6:
                    violations.append({"kind": "equality", "id": meta["id"], "net": meta["net"],
                                       "axes": [_AXES[axis].upper()], "a": meta["a"], "b": meta["b"]})
        # direction sign of every segment (VB DX/DY on diagonals; ours: collapse/fold of orthogonal runs)
        for seg in self.segs:
            ga, gb = self.groups[seg.ga], self.groups[seg.gb]
            if ga.gid == gb.gid:
                continue
            rdx, rdy = gb.x - ga.x, gb.y - ga.y
            diagonal = abs(rdx) > tol and abs(rdy) > tol
            pa, pb = self.point(ga.expr), self.point(gb.expr)
            axes, kinds = [], []
            for axis, rd in ((0, rdx), (1, rdy)):
                if abs(rd) <= tol:
                    continue
                d = pb[axis] - pa[axis]
                if _sign(d) != _sign(rd):
                    axes.append(("DX", "DY")[axis] if diagonal else _AXES[axis].upper())
                    kinds.append("collapse" if _sign(d) == 0 else "fold")
            if axes:
                kind = "diagonal" if diagonal else ("collapse" if all(k == "collapse" for k in kinds) else "fold")
                violations.append({"kind": kind, "id": seg.id, "net": seg.net, "axes": axes,
                                   "a": ga.desc(), "b": gb.desc(), "at": [pa, pb]})
        # tees stay on their host segment
        for gid, seg in self.tees:
            p, a, b = self.groups[gid], self.groups[seg.ga], self.groups[seg.gb]
            pp, pa, pb = self.point(p.expr), self.point(a.expr), self.point(b.expr)
            if not _on_segment(pp, pa, pb, 1e-6):
                violations.append({"kind": "detached", "id": f"{p.desc()}@{seg.id}", "net": p.net,
                                   "axes": [], "a": p.desc(), "b": f"{a.desc()}-{b.desc()}", "at": [pp]})
        # shorts at group level (repairable by order constraints)
        gpts = [(*self.point(g.expr), g.net, bool(g.pins)) for g in self.groups]
        gsegs = [(self.point(self.groups[s.ga].expr), self.point(self.groups[s.gb].expr), s.net) for s in self.segs]
        coinc, on_wire, overl = _geometry_conflicts(gpts, gsegs)
        for i, j in coinc:
            gi, gj = self.groups[i], self.groups[j]
            violations.append({"kind": "short", "id": f"{gi.desc()}~{gj.desc()}", "net": f"{gi.net}|{gj.net}",
                               "axes": [], "a": gi.desc(), "b": gj.desc(), "at": [gpts[i][:2]]})
            dx, dy = gj.x - gi.x, gj.y - gi.y
            axis, rd = (0, dx) if abs(dx) >= abs(dy) else (1, dy)
            if abs(rd) > tol:
                lazy.append(self._sep_ordered(axis, gi.expr, gj.expr, rd, "exact", ("short", i, j)))
            else:
                violations[-1]["in_reference"] = True
        for i, si in on_wire:
            g, seg = self.groups[i], self.segs[si]
            a, b = self.groups[seg.ga], self.groups[seg.gb]
            if g.pins:
                # a foreign terminal on a wire: first try to restore the reference separation by shifting
                # components; whatever remains gets a dogleg (and is audited on the final drawing)
                sep = self._separate_point_segment(g, a, b, ("pin-wire", i, seg.id))
                if sep is not None:
                    lazy.append(sep)
                continue
            violations.append({"kind": "short", "id": f"{g.desc()}@{seg.id}", "net": f"{g.net}|{seg.net}",
                               "axes": [], "a": g.desc(), "b": f"{a.desc()}-{b.desc()}", "at": [gpts[i][:2]]})
            if _on_segment(g.ref, a.ref, b.ref, tol):
                violations[-1]["in_reference"] = True
            sep = self._separate_point_segment(g, a, b, ("pt-wire", i, seg.id))
            if sep is not None:
                lazy.append(sep)
        for si, sj in overl:
            s1, s2 = self.segs[si], self.segs[sj]
            violations.append({"kind": "short", "id": f"{s1.id}={s2.id}", "net": f"{s1.net}|{s2.net}",
                               "axes": [], "a": s1.id, "b": s2.id, "at": [gsegs[si][0], gsegs[si][1]]})
            r1, r2 = (self.groups[s1.ga].ref, self.groups[s1.gb].ref), (self.groups[s2.ga].ref, self.groups[s2.gb].ref)
            if _collinear_overlap(r1[0], r1[1], r2[0], r2[1], tol):
                violations[-1]["in_reference"] = True
            sep = self._separate_segments(s1, s2, ("wire-wire", s1.id, s2.id))
            if sep is None:
                violations[-1]["unseparable"] = True
            else:
                lazy.append(sep)
        # device-level audit (ours): overlaps, order inversions, misalignments
        overlaps, inversions, misalign = [], [], []
        names = sorted(self.devs)
        boxes = {n: self._dev_box(self.devs[n]) for n in names}
        half = (self.pitch or 0.0) / 2.0
        for ia, na in enumerate(names):
            da, ba = self.devs[na], boxes[na]
            rca = self._ref_centre(da)
            cao = da.centre_off()
            for nb in names[ia + 1:]:
                db, bb = self.devs[nb], boxes[nb]
                rcb = self._ref_centre(db)
                cbo = db.centre_off()
                ix = min(ba[2], bb[2]) - max(ba[0], bb[0])
                iy = min(ba[3], bb[3]) - max(ba[1], bb[1])
                if ix > 1e-6 and iy > 1e-6:
                    overlaps.append({"a": na, "b": nb, "area": _r(ix * iy), "box_a": ba, "box_b": bb})
                    sep = self._separate_boxes(da, db, rca, rcb)
                    if sep is not None:
                        lazy.append(sep)
                for axis in (0, 1):
                    rd = rcb[axis] - rca[axis]
                    ea, eb = (da.var, cao), (db.var, cbo)
                    d = self.val(eb, axis) - self.val(ea, axis)
                    if abs(rd) > half:
                        if _sign(d) != _sign(rd):
                            inversions.append({"a": na, "b": nb, "axis": _AXES[axis], "ref_delta": _r(rd),
                                               "delta": _r(d)})
                            lazy.append(self._sep_ordered(axis, ea, eb, rd, "order", ("order", axis, na, nb)))
                    elif abs(rd) <= tol and da.ref.kind == db.ref.kind and abs(d) > 1e-6:
                        misalign.append({"a": na, "b": nb, "axis": _AXES[axis], "delta": _r(d)})
                        lazy.append(_Sep(axis, ea, eb, "align", ("align", axis, na, nb), equal=True))
        return {"violations": violations, "overlaps": overlaps, "order_inversions": inversions,
                "misalignments": misalign, "lazy": [s for s in lazy if self._cross(s)]}

    def _separate_point_segment(self, g: _Group, a: _Group, b: _Group, tag) -> _Sep | None:
        tol = self.tol
        horizontal = abs(a.y - b.y) <= tol
        vertical = abs(a.x - b.x) <= tol
        if not (horizontal or vertical):
            return self._separate_point_diagonal(g, a, b, tag)
        perp = 1 if horizontal else 0
        run = 1 - perp
        rd = self._ref_coord(g, perp) - self._ref_coord(a, perp)
        if abs(rd) > tol:
            return self._sep_ordered(perp, a.expr, g.expr, rd, "exact", tag)
        lo, hi = (a, b) if self._ref_coord(a, run) <= self._ref_coord(b, run) else (b, a)
        gp = self._ref_coord(g, run)
        if gp < self._ref_coord(lo, run) - tol:
            return _Sep(run, g.expr, lo.expr, "exact", tag, True)
        if gp > self._ref_coord(hi, run) + tol:
            return _Sep(run, hi.expr, g.expr, "exact", tag, True)
        return None

    def _separate_point_diagonal(self, g: _Group, a: _Group, b: _Group, tag) -> _Sep | None:
        """A point on the open interior of a diagonal segment a-b: keep it at or beyond the segment's extent on one
        axis, as in the reference (the open diagonal lies strictly inside its bounding box, and the direction signs
        of a-b are kept by the always-constraints). Linear, so the shift repair can enforce it. None when the
        reference point lies strictly inside the box on both axes (then only the output kink can clear it)."""
        tol = self.tol
        best = None
        for axis in (0, 1):
            ra, rb, rg = self._ref_coord(a, axis), self._ref_coord(b, axis), self._ref_coord(g, axis)
            lo, hi = (a, b) if ra < rb else (b, a)
            rlo, rhi = min(ra, rb), max(ra, rb)
            if rg <= rlo + tol:
                sep, margin = _Sep(axis, g.expr, lo.expr, "exact", tag, False, 0.0), rlo - rg
            elif rg >= rhi - tol:
                sep, margin = _Sep(axis, hi.expr, g.expr, "exact", tag, False, 0.0), rg - rhi
            else:
                continue
            key = (not self._cross(sep), -round(margin, 9), axis)
            if best is None or key < best[0]:
                best = (key, sep)
        return best[1] if best else None

    def _separate_segments(self, s1: _Seg, s2: _Seg, tag) -> _Sep | None:
        tol = self.tol
        a1, b1 = self.groups[s1.ga], self.groups[s1.gb]
        a2, b2 = self.groups[s2.ga], self.groups[s2.gb]
        if abs(a1.y - b1.y) <= tol and abs(a2.y - b2.y) <= tol:
            perp = 1
        elif abs(a1.x - b1.x) <= tol and abs(a2.x - b2.x) <= tol:
            perp = 0
        else:
            return None
        run = 1 - perp
        rd = self._ref_coord(a2, perp) - self._ref_coord(a1, perp)
        if abs(rd) > tol:
            return self._sep_ordered(perp, a1.expr, a2.expr, rd, "exact", tag)
        lo1, hi1 = sorted((a1, b1), key=lambda g: self._ref_coord(g, run))
        lo2, hi2 = sorted((a2, b2), key=lambda g: self._ref_coord(g, run))
        if self._ref_coord(hi1, run) < self._ref_coord(lo2, run) - tol:
            return _Sep(run, hi1.expr, lo2.expr, "exact", tag, True)
        if self._ref_coord(hi2, run) < self._ref_coord(lo1, run) - tol:
            return _Sep(run, hi2.expr, lo1.expr, "exact", tag, True)
        return None

    def _separate_boxes(self, da: _Dev, db: _Dev, rca: Point, rcb: Point) -> _Sep | None:
        wa, ha = da.box[2] - da.box[0], da.box[3] - da.box[1]
        wb, hb = db.box[2] - db.box[0], db.box[3] - db.box[1]
        dx, dy = rcb[0] - rca[0], rcb[1] - rca[1]
        sx = abs(dx) / max((wa + wb) / 2.0, _EPS)
        sy = abs(dy) / max((ha + hb) / 2.0, _EPS)
        if max(sx, sy) <= _EPS:
            return None
        axis, rd = (0, dx) if sx >= sy else (1, dy)
        lo, hi = (da, db) if rd > 0 else (db, da)
        lo_edge = (lo.var, (lo.box[2], 0.0) if axis == 0 else (0.0, lo.box[3]))
        hi_edge = (hi.var, (hi.box[0], 0.0) if axis == 0 else (0.0, hi.box[1]))
        return _Sep(axis, lo_edge, hi_edge, "overlap", ("overlap", da.name, db.name), False, 0.0)

    # ------------------------------------------------------------------ repair (ours): shift components by grid steps
    def run_repair(self) -> dict:
        info = {"enabled": bool(self.repair), "rounds": 0, "constraints": 0, "moved_components": {"x": 0, "y": 0},
                "status": "not-needed"}
        ev = self.evaluate()
        if not self.repair:
            info["status"] = "disabled"
            return ev | {"repair": info}
        try:
            from ortools.sat.python import cp_model  # noqa: F401
        except Exception:                                      # pragma: no cover - ortools is a project dependency
            info["status"] = "unavailable"
            return ev | {"repair": info}
        base = {0: dict(self.t[0]), 1: dict(self.t[1])}
        cons: dict[tuple, _Sep] = {s.tag: s for s in self.always_constraints()}
        solved_size = -1
        for _ in range(self.max_rounds):
            for s in ev["lazy"]:
                cons.setdefault(s.tag, s)
            if all(self._sat(s) for s in cons.values()):
                break
            if len(cons) == solved_size:
                break
            status = self._solve_shifts(list(cons.values()), base)
            solved_size = len(cons)
            info["rounds"] += 1
            info["status"] = status
            ev = self.evaluate()
        info["constraints"] = len(cons)
        if info["rounds"]:
            for axis in (0, 1):
                info["moved_components"][_AXES[axis]] = sum(
                    1 for c, v in self.t[axis].items() if abs(v - base[axis][c]) > 1e-9)
            info["unsatisfied"] = sorted({s.cls for s in cons.values() if not self._sat(s)})
        return ev | {"repair": info}

    def _solve_shifts(self, cons: list[_Sep], base: dict) -> str:
        from ortools.sat.python import cp_model

        g = self.grid or 1.0
        x0, y0, x1, y1 = self.ref.bounds()
        span = max(x1 - x0, y1 - y0, 1.0) * self.scale
        bound = int(math.ceil(span / g)) + 50
        statuses = []
        for axis in (0, 1):
            ax_cons = [s for s in cons if s.axis == axis]
            if not ax_cons:
                continue
            comp = self.comp[axis]
            model = cp_model.CpModel()
            kvars: dict[int, object] = {}

            def k(cid):
                if cid not in kvars:
                    kvars[cid] = model.NewIntVar(-bound, bound, f"k{axis}_{cid}")
                return kvars[cid]

            terms = []
            for i, s in enumerate(ax_cons):
                ca, cb = comp[s.lo[0]], comp[s.hi[0]]
                if ca == cb:
                    continue
                base_d = ((base[axis][cb] + self.rel[axis][s.hi[0]] + s.hi[1][axis])
                          - (base[axis][ca] + self.rel[axis][s.lo[0]] + s.lo[1][axis]))
                lit = model.NewBoolVar(f"c{i}")
                if s.equal:
                    q = -base_d / g
                    if abs(q - round(q)) > 1e-6:
                        continue
                    model.Add(k(cb) - k(ca) == int(round(q))).OnlyEnforceIf(lit)
                elif s.strict:
                    need = math.floor(-base_d / g + 1e-9) + 1
                    model.Add(k(cb) - k(ca) >= need).OnlyEnforceIf(lit)
                else:
                    need = math.ceil((s.gap - base_d) / g - 1e-9)
                    model.Add(k(cb) - k(ca) >= need).OnlyEnforceIf(lit)
                terms.append(_WEIGHTS[s.cls] * (1 - lit))
            if not kvars:
                continue
            for cid in sorted(kvars):
                a = model.NewIntVar(0, bound, f"a{axis}_{cid}")
                model.AddAbsEquality(a, kvars[cid])
                ndev = sum(1 for v in self.comps[axis][cid] if v.startswith("d:"))
                terms.append((1 + ndev) * a)
            model.Minimize(sum(terms))
            solver = cp_model.CpSolver()
            solver.parameters.num_search_workers = 1
            solver.parameters.random_seed = 0
            solver.parameters.linearization_level = 2     # the LP relaxation is (nearly) exact here: ~25x faster
            solver.parameters.max_time_in_seconds = 5.0
            st = solver.Solve(model)
            statuses.append(solver.StatusName(st))
            if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                for cid, var in kvars.items():
                    self.t[axis][cid] = _r(base[axis][cid] + g * solver.Value(var))
        return "/".join(statuses) or "not-needed"

    # ------------------------------------------------------------------ output
    def build_output(self) -> tuple[Drawing, list]:
        out = Drawing(name=self.ref.name, unit=self.grid or self.ref.unit,
                      meta={"source": "exact-transfer", "ref": self.ref.name, "scale": self.scale,
                            "grid": self.grid, "ref_meta": dict(self.ref.meta)})
        for name in sorted(self.devs):
            d = self.devs[name]
            ox, oy = self.val((d.var, (0.0, 0.0)), 0), self.val((d.var, (0.0, 0.0)), 1)
            pins = {}
            implicit = (self.ref.meta.get("implicit_pins") or {}).get(name) or {}
            for role in sorted(d.offsets):
                off = d.offsets[role]
                # a pin our symbol draws but the reference hides keeps the hidden pin's net when the reader recorded
                # it (Drawing.meta['implicit_pins'][dev][role], e.g. the Gallery reader); it is not wired
                net = d.ref.pins[role].net if role in d.ref.pins else str(implicit.get(role, "") or "")
                pins[role] = DPin(role, _r(ox + off[0]), _r(oy + off[1]), net)
            out.devices[name] = DDevice(
                name=name, kind=d.ref.kind, x=ox, y=oy, rot=d.rot, mirror=d.mirror, pins=pins,
                bbox=self._dev_box(d), model=d.ref.model, params=dict(d.ref.params),
                symbol=d.symbol)
        for i, w in enumerate(self.ref.wires):
            pts = []
            for k in range(len(w.pts)):
                p = self.point(self.groups[self.item_group[("wire", i, k)]].expr)
                if not pts or pts[-1] != p:
                    pts.append(p)
            if len(pts) == 1:
                pts.append(pts[0])
            out.wires.append(DWire(w.net, pts))
        for j, (_, _, n) in enumerate(self.ref.junctions):
            x, y = self.point(self.groups[self.item_group[("junction", j)]].expr)
            out.junctions.append((x, y, n))
        for li, lab in enumerate(self.ref.labels):
            x, y = self.point(self.groups[self.item_group[("label", li)]].expr)
            out.labels.append(DLabel(lab.net, x, y, lab.kind, lab.text, lab.direction))
        doglegs = apply_doglegs(out, clearance=self.clearance)
        self.added_labels = self._label_implicit_pins(out) if self.implicit_labels else []
        if self.added_labels:
            out.meta["added_labels"] = [dict(a) for a in self.added_labels]
        return out, doglegs

    def _label_implicit_pins(self, out: Drawing) -> list[dict]:
        """Pins our symbol draws but the reference hides (their net from `meta['implicit_pins']`) are wired to
        nothing. The reference joins them implicitly by name; we make that explicit: a label of the net at each such
        pin and on every other pin-bearing piece of the net that has none yet (xschem joins equal label names). The
        label kind follows the reference's markers of the net (power / ground), else 'net'. Returns the log."""
        extra = {(dev, role) for dev, d in self.devs.items() if not d.kept_reference
                 for role in d.offsets if role not in d.ref.pins}
        nets = sorted({out.devices[d].pins[r].net for d, r in extra if out.devices[d].pins[r].net})
        added = []
        for net in nets:
            pieces = _net_pieces(out, [net]).get(net, [])
            unjoined = [pc for pc in _unjoined_pieces(pieces) if all(p in extra for p in pc["pins"])]
            if not unjoined:
                continue
            kind = next((lab.kind for lab in self.ref.labels if lab.net == net and lab.kind in ("power", "ground")),
                        "net")
            for pc in pieces:
                if not pc["pins"] or pc["labels"]:
                    continue
                pins = sorted(pc["pins"], key=lambda p: (p not in extra, p))
                dev, role = pins[0]
                p = out.devices[dev].pins[role]
                out.labels.append(DLabel(net, p.x, p.y, kind, net))
                added.append({"label": len(out.labels) - 1, "net": net, "kind": kind, "at": (p.x, p.y),
                              "pin": f"{dev}.{role}", "reason": "implicit-pin" if (dev, role) in extra
                              else "join-implicit-pin"})
        return added


# ============================================================================ geometry-level checks
def _geometry_conflicts(points: list, segs: list, eps: float = 1e-6):
    """points: [(x, y, net, is_pin)], segs: [((ax, ay), (bx, by), net)].

    Returns (coincident point pairs of different nets, (point, segment) pairs with the point strictly inside a
    foreign segment - orthogonal or diagonal: xschem joins a wire end lying on any wire -, collinear overlapping
    orthogonal segment pairs of different nets). Unnamed items are ignored. (Collinear overlaps of diagonal segments
    always put an end of one on the other, or make two ends coincide, so the first two lists cover them.)
    """
    def key(x, y):
        return (round(x / eps), round(y / eps)) if eps > 0 else (x, y)

    by_pos: dict[tuple, list[int]] = {}
    for i, (x, y, net, _) in enumerate(points):
        if net:
            by_pos.setdefault(key(x, y), []).append(i)
    coinc = []
    for idxs in by_pos.values():
        for a in range(len(idxs)):
            for b in range(a + 1, len(idxs)):
                i, j = idxs[a], idxs[b]
                if points[i][2] != points[j][2]:
                    coinc.append((min(i, j), max(i, j)))
    horiz: dict[int, list[int]] = {}
    vert: dict[int, list[int]] = {}
    diag: list[int] = []
    for si, (a, b, net) in enumerate(segs):
        if not net or (abs(a[0] - b[0]) <= eps and abs(a[1] - b[1]) <= eps):
            continue
        if abs(a[1] - b[1]) <= eps:
            horiz.setdefault(round(a[1] / eps), []).append(si)
        elif abs(a[0] - b[0]) <= eps:
            vert.setdefault(round(a[0] / eps), []).append(si)
        else:
            diag.append(si)
    diag_boxes = [(si, min(segs[si][0][0], segs[si][1][0]) - eps, max(segs[si][0][0], segs[si][1][0]) + eps,
                   min(segs[si][0][1], segs[si][1][1]) - eps, max(segs[si][0][1], segs[si][1][1]) + eps)
                  for si in diag]
    on_wire = []
    for i, (x, y, net, _) in enumerate(points):
        if not net:
            continue
        for si in horiz.get(round(y / eps), []) + vert.get(round(x / eps), []):
            a, b, snet = segs[si]
            if snet != net and _on_open_axis_segment((x, y), a, b, eps):
                on_wire.append((i, si))
        for si, bx0, bx1, by0, by1 in diag_boxes:
            if bx0 <= x <= bx1 and by0 <= y <= by1:
                a, b, snet = segs[si]
                if snet != net and _on_open_segment((x, y), a, b, eps):
                    on_wire.append((i, si))
    overl = []
    for table, run in ((horiz, 0), (vert, 1)):
        for k in sorted(table):
            idxs = table[k]
            for a in range(len(idxs)):
                for b in range(a + 1, len(idxs)):
                    s1, s2 = segs[idxs[a]], segs[idxs[b]]
                    if s1[2] == s2[2]:
                        continue
                    lo = max(min(s1[0][run], s1[1][run]), min(s2[0][run], s2[1][run]))
                    hi = min(max(s1[0][run], s1[1][run]), max(s2[0][run], s2[1][run]))
                    if hi - lo > eps:
                        overl.append((idxs[a], idxs[b]))
    return sorted(set(coinc)), on_wire, overl


def _drawing_points(dr: Drawing) -> list:
    pts = []
    for name in sorted(dr.devices):
        d = dr.devices[name]
        for role in sorted(d.pins):
            p = d.pins[role]
            pts.append((p.x, p.y, p.net, True, f"{name}.{role}"))
    for i, w in enumerate(dr.wires):
        for k, (x, y) in enumerate(w.pts):
            pts.append((x, y, w.net, False, f"w{i}.{k}"))
    for j, (x, y, n) in enumerate(dr.junctions):
        pts.append((x, y, n, False, f"junction{j}"))
    for li, lab in enumerate(dr.labels):
        pts.append((lab.x, lab.y, lab.net, False, f"label{li}:{lab.text or lab.net}"))
    return pts


def _net_pieces(dr: Drawing, nets: Iterable[str] | None = None, eps: float = 1e-6) -> dict[str, list[dict]]:
    """Wired pieces of every (named) net, labels and junctions included.

    Items of one net (its pins, wires, junctions, labels) are joined when a point (pin, wire vertex, junction,
    label point) lies on a same-net wire segment or two points coincide; labels do NOT join pieces by name here.
    Returns net -> [{"pins": [(dev, role)], "labels": [index], "junctions": [index], "wires": [index]}], pieces in
    a deterministic order (by their first item)."""
    want = None if nets is None else set(nets)

    def ok(net):
        return bool(net) and (want is None or net in want)

    items: dict[str, list[tuple[tuple, Point]]] = {}
    segs: dict[str, list[tuple]] = {}          # (wire, a, b, x0, x1, y0, y1)
    for name in sorted(dr.devices):
        d = dr.devices[name]
        for role in sorted(d.pins):
            p = d.pins[role]
            if ok(p.net):
                items.setdefault(p.net, []).append((("pin", name, role), (p.x, p.y)))
    for i, w in enumerate(dr.wires):
        if not ok(w.net):
            continue
        for pt in w.pts:
            items.setdefault(w.net, []).append((("wire", i), (pt[0], pt[1])))
        for a, b in zip(w.pts, w.pts[1:]):
            segs.setdefault(w.net, []).append((i, a, b, min(a[0], b[0]) - eps, max(a[0], b[0]) + eps,
                                               min(a[1], b[1]) - eps, max(a[1], b[1]) + eps))
    for j, (x, y, n) in enumerate(dr.junctions):
        if ok(n):
            items.setdefault(n, []).append((("junction", j), (x, y)))
    for li, lab in enumerate(dr.labels):
        if ok(lab.net):
            items.setdefault(lab.net, []).append((("label", li), (lab.x, lab.y)))
    out: dict[str, list[dict]] = {}
    for net in sorted(items):
        parent: dict = {}

        def find(a):
            parent.setdefault(a, a)
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[max(ra, rb)] = min(ra, rb)

        net_segs = segs.get(net, [])
        by_pos: dict[tuple, tuple] = {}
        for key, pt in items[net]:
            find(key)
            pos = (round(pt[0], 6), round(pt[1], 6))
            if pos in by_pos:
                union(key, by_pos[pos])
            else:
                by_pos[pos] = key
            for wi, a, b, x0, x1, y0, y1 in net_segs:
                if (x0 <= pt[0] <= x1 and y0 <= pt[1] <= y1 and key != ("wire", wi)
                        and _on_segment(pt, a, b, eps)):
                    union(key, ("wire", wi))
        pieces: dict = {}
        order: list = []
        for key, _ in items[net]:
            r = find(key)
            if r not in pieces:
                pieces[r] = {"pins": [], "labels": [], "junctions": [], "wires": []}
                order.append(r)
            pc = pieces[r]
            if key[0] == "pin":
                pc["pins"].append((key[1], key[2]))
            elif key[0] == "label":
                pc["labels"].append(key[1])
            elif key[0] == "junction":
                pc["junctions"].append(key[1])
            elif key[1] not in pc["wires"]:
                pc["wires"].append(key[1])
        out[net] = [pieces[r] for r in order]
    return out


def _unjoined_pieces(pieces: list[dict]) -> list[dict]:
    """Pin-bearing pieces of one net that are joined to no other pin-bearing piece: with two or more such pieces, a
    piece is joined (by name) only if it and at least one other pin-bearing piece carry a label of the net."""
    pin_pieces = [pc for pc in pieces if pc["pins"]]
    if len(pin_pieces) < 2:
        return []
    labelled = [pc for pc in pin_pieces if pc["labels"]]
    return [pc for pc in pin_pieces if not (pc["labels"] and len(labelled) >= 2)]


def geometry_audit(dr: Drawing, ref: Drawing | None = None) -> list[dict]:
    """Electrical-geometry violations of a finished drawing: shorts (coincident points of different nets, a point on
    the interior of a foreign wire - orthogonal or diagonal -, collinear overlap of foreign wires), foreign pins on a
    wire, unwired pins, and (given `ref`) nets split into more wired pieces than the reference has.

    `unwired_pin`: a wired piece of a net that holds pins but is joined to the rest of its net neither by wire nor
    by name (a label of the net on it and on another piece). Given `ref`, only pieces made of pins the reference does
    not draw are checked (extra pins of our symbols, e.g. hidden controlled-source inputs whose net comes from
    `meta['implicit_pins']`); pieces with reference pins are covered by `split`. Without `ref`, only pins touching
    nothing of their net are checked."""
    pts = _drawing_points(dr)
    segs, seg_ids = [], []
    for i, w in enumerate(dr.wires):
        for k in range(len(w.pts) - 1):
            segs.append((w.pts[k], w.pts[k + 1], w.net))
            seg_ids.append(f"w{i}.{k}")
    coinc, on_wire, overl = _geometry_conflicts([p[:4] for p in pts], segs)
    out = []
    for i, j in coinc:
        out.append({"kind": "short", "id": f"{pts[i][4]}~{pts[j][4]}", "net": f"{pts[i][2]}|{pts[j][2]}",
                    "axes": [], "a": pts[i][4], "b": pts[j][4], "at": [(pts[i][0], pts[i][1])]})
    for i, si in on_wire:
        kind = "foreign_pin" if pts[i][3] else "short"
        out.append({"kind": kind, "id": f"{pts[i][4]}@{seg_ids[si]}", "net": f"{pts[i][2]}|{segs[si][2]}",
                    "axes": [], "a": pts[i][4], "b": seg_ids[si], "at": [(pts[i][0], pts[i][1])]})
    for si, sj in overl:
        out.append({"kind": "short", "id": f"{seg_ids[si]}={seg_ids[sj]}", "net": f"{segs[si][2]}|{segs[sj][2]}",
                    "axes": [], "a": seg_ids[si], "b": seg_ids[sj], "at": [segs[si][0], segs[si][1]]})
    if ref is not None:
        # compare wired pieces over the pins both drawings have (extra pins of our symbols are not pieces of the ref)
        both = Drawing(dr.name, unit=dr.unit, wires=dr.wires, junctions=dr.junctions, labels=dr.labels)
        for name, d in dr.devices.items():
            rd = ref.devices.get(name)
            keep = {r: p for r, p in d.pins.items() if rd is None or r in rd.pins}
            both.devices[name] = DDevice(d.name, d.kind, d.x, d.y, d.rot, d.mirror, keep, d.bbox)
        rc, oc = net_components(ref), net_components(both)
        for net in sorted(oc):
            if oc[net] > rc.get(net, oc[net]):
                out.append({"kind": "split", "id": net, "net": net, "axes": [], "a": rc.get(net), "b": oc[net],
                            "at": []})

    def drawn_in_ref(dev, role):
        rd = ref.devices.get(dev) if ref is not None else None
        return rd is not None and role in rd.pins

    for net, pieces in _net_pieces(dr).items():
        for pc in _unjoined_pieces(pieces):
            if ref is not None:
                if any(drawn_in_ref(d, r) for d, r in pc["pins"]):
                    continue
            elif pc["wires"] or pc["labels"] or pc["junctions"] or len(pc["pins"]) > 1:
                continue
            names = [f"{d}.{r}" for d, r in pc["pins"]]
            p0 = dr.devices[pc["pins"][0][0]].pins[pc["pins"][0][1]]
            out.append({"kind": "unwired_pin", "id": "+".join(names), "net": net, "axes": [], "a": names[0],
                        "b": net, "at": [(p0.x, p0.y)]})
    return out


# ============================================================================ doglegs (VB terminal escape, generalised)
def _collinear_overlap(p: Point, q: Point, c: Point, d: Point, eps: float) -> bool:
    """Two orthogonal segments on one line sharing a piece of positive length."""
    for run in (0, 1):
        perp = 1 - run
        if (abs(p[perp] - q[perp]) <= eps and abs(c[perp] - d[perp]) <= eps and abs(p[perp] - c[perp]) <= eps):
            lo = max(min(p[run], q[run]), min(c[run], d[run]))
            hi = min(max(p[run], q[run]), max(c[run], d[run]))
            if hi - lo > eps:
                return True
    return False


def apply_doglegs(dr: Drawing, *, clearance: float = 10.0, eps: float = 1e-6) -> list[dict]:
    """Insert a deterministic dogleg wherever a wire segment passes over a point of another net.

    Orthogonal runs over a foreign pin (VB `apply_terminal_escape_detours`): when the segment ends at a same-net
    terminal, shift the whole run by `clearance` away from that terminal's device (jogs at both ends; a free end - a
    dangling end or a corner whose other segment is perpendicular - is moved instead of jogged, unless that would
    take a same-net T, pin, junction or label off the neighbouring segment). Otherwise (no terminal, or the run hosts
    a same-net T) detour locally around the foreign pins, away from their device. Alternatives (+-1, +-2, +-3
    clearances) are tried in a fixed order.
    Diagonal segments over any foreign point (pin, wire vertex, junction, label; xschem joins a point lying on a
    diagonal wire too) get one kink vertex next to the first such point, on the side away from its device / wire,
    strictly inside the segment's box so both halves keep the segment's DX/DY signs ('diagonal-kink').
    An alternative is taken only if its new segments touch no foreign pin and no foreign wire, junction or label
    (perpendicular crossings of foreign wires are allowed). If none is clean the segment is left unchanged and the
    entry is logged with resolved=False. A wire whose doglegs would split its net into more wired pieces (safety
    net) is restored and its entries are logged with resolved=False, reverted='split'. Modifies `dr.wires` in place
    and returns the log.
    """
    if clearance <= 0:
        raise ValueError("clearance must be positive")
    pins = []
    for name in sorted(dr.devices):
        d = dr.devices[name]
        c = d.center()
        for role in sorted(d.pins):
            p = d.pins[role]
            if p.net:
                pins.append({"dev": name, "role": role, "net": p.net, "pt": (p.x, p.y), "centre": c})
    fixed_pts = [(p.x, p.y) for d in dr.devices.values() for p in d.pins.values()]
    fixed_pts += [(x, y) for x, y, _ in dr.junctions] + [(lab.x, lab.y) for lab in dr.labels]
    marks = [((x, y), n) for x, y, n in dr.junctions] + [((lab.x, lab.y), lab.net) for lab in dr.labels]
    mark_ids = [f"junction{j}" for j in range(len(dr.junctions))]
    mark_ids += [f"label{li}:{lab.text or lab.net}" for li, lab in enumerate(dr.labels)]
    log: list[dict] = []

    def same(p, q):
        return abs(p[0] - q[0]) <= eps and abs(p[1] - q[1]) <= eps

    def foreign_on(a, b, net):
        return [p for p in pins if p["net"] != net and _on_open_axis_segment(p["pt"], a, b, eps)]

    def diagonal_obstacles(a, b, net, wi):
        """Every named foreign point on the open interior of the diagonal a-b, ordered along it from a."""
        res = []
        for p in pins:
            if p["net"] != net and _on_open_segment(p["pt"], a, b, eps):
                res.append({"id": f"{p['dev']}.{p['role']}", "pt": p["pt"], "centre": p["centre"], "pin": True})
        for (m, n), mid in zip(marks, mark_ids):
            if n and n != net and _on_open_segment(m, a, b, eps):
                res.append({"id": mid, "pt": m, "centre": None, "pin": False})
        for wj, w2 in enumerate(dr.wires):
            if wj == wi or not w2.net or w2.net == net:
                continue
            for k, v in enumerate(w2.pts):
                if _on_open_segment(v, a, b, eps):
                    rest = [q for q in w2.pts if not same(q, v)]
                    c = (sum(q[0] for q in rest) / len(rest), sum(q[1] for q in rest) / len(rest)) if rest else None
                    res.append({"id": f"w{wj}.{k}", "pt": (v[0], v[1]), "centre": c, "pin": False})
        # along the segment from a; at one point, items with an owner (device / wire) first: they set the kink side
        res.sort(key=lambda o: (round(math.hypot(o["pt"][0] - a[0], o["pt"][1] - a[1]), 6), o["centre"] is None,
                                o["id"]))
        return res

    def clean(segs_, net, wi):
        for p, q in segs_:
            if same(p, q):
                continue
            if any(pn["net"] != net and _on_segment(pn["pt"], p, q, eps) for pn in pins):
                return False
            if any(n and n != net and _on_segment(m, p, q, eps) for m, n in marks):
                return False
            for wj, w2 in enumerate(dr.wires):
                if wj == wi or w2.net == net:
                    continue
                if any(_on_segment(v, p, q, eps) for v in w2.pts):
                    return False
                for c, d in zip(w2.pts, w2.pts[1:]):
                    if _on_segment(p, c, d, eps) or _on_segment(q, c, d, eps) or _collinear_overlap(p, q, c, d, eps):
                        return False
        return True

    _DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))

    def kink(a, b, obstacles, net, wi, hosts):
        """One vertex m next to the first obstacle so that a-m-b clears every obstacle and keeps every same-net point
        of the open diagonal (`hosts`: a T, pin, junction or label) on it; None if nothing is clean."""
        f, c = obstacles[0]["pt"], obstacles[0]["centre"]
        ab = (b[0] - a[0], b[1] - a[1])
        owner = _sign(_cross2(ab, (c[0] - a[0], c[1] - a[1]))) if c is not None else 0
        nab = math.hypot(*ab)

        def pref(idx):
            d = _DIRS[idx]
            cr = _cross2(ab, d) / (nab * math.hypot(*d))
            return (0 if owner and _sign(cr) == -owner else 1, -round(abs(cr), 6), idx)

        order = sorted(range(len(_DIRS)), key=pref)
        xlo, xhi = sorted((a[0], b[0]))
        ylo, yhi = sorted((a[1], b[1]))
        for mult in (1, 2, 3):
            for idx in order:
                d = _DIRS[idx]
                m = (_r(f[0] + d[0] * mult * clearance), _r(f[1] + d[1] * mult * clearance))
                if not (xlo + eps < m[0] < xhi - eps and ylo + eps < m[1] < yhi - eps):
                    continue                                # a half would lose a DX/DY sign
                segs_ = [(a, m), (m, b)]
                if any(_on_segment(o["pt"], p, q, eps) for o in obstacles for p, q in segs_):
                    continue
                if not all(any(_on_segment(h, p, q, eps) for p, q in segs_) for h in hosts):
                    continue
                if clean(segs_, net, wi):
                    return m, (_r(m[0] - f[0]), _r(m[1] - f[1]))
        return None

    for wi, w in enumerate(dr.wires):
        net = w.net
        pts = list(w.pts)
        orig = list(w.pts)
        first_entry = len(log)

        def other_points():
            res = []
            for wj, w2 in enumerate(dr.wires):
                if wj != wi and w2.net == net:
                    res.extend(w2.pts)
            res += [m for m, n in marks if n == net]
            res += [p["pt"] for p in pins if p["net"] == net]
            return res

        def movable(idx):
            """pts[idx] is a free point: nothing else is attached to it."""
            q = pts[idx]
            if any(same(q, f) for f in fixed_pts):
                return False
            if sum(1 for p in pts if same(p, q)) != 1:
                return False
            for wj, w2 in enumerate(dr.wires):
                if wj == wi:
                    continue
                if any(same(q, p) for p in w2.pts):
                    return False
                if any(_on_segment(q, c, d, eps) for c, d in zip(w2.pts, w2.pts[1:])):
                    return False
            return True

        def neighbour_ok(q, n, shift):
            """The neighbouring segment n-q stays orthogonal and unfolded when its free end q moves by shift."""
            if n is None:
                return True
            q2 = (q[0] + shift[0], q[1] + shift[1])
            if shift[0] and abs(q[1] - n[1]) <= eps:       # horizontal neighbour, shift along x
                return _sign(q[0] - n[0]) == _sign(q2[0] - n[0]) != 0
            if shift[1] and abs(q[0] - n[0]) <= eps:       # vertical neighbour, shift along y
                return _sign(q[1] - n[1]) == _sign(q2[1] - n[1]) != 0
            return False

        def keeps_attached(q, n, shift):
            """Moving the free end q of the neighbouring segment n-q by shift keeps every same-net point that lies on
            n-q (a T, pin, junction or label) on the new segment n-q2 (a shortened neighbour would drop it)."""
            if n is None:
                return True
            q2 = (q[0] + shift[0], q[1] + shift[1])
            for s in other_points() + list(pts):
                if same(s, n) or same(s, q):
                    continue
                if _on_segment(s, n, q, eps) and not _on_segment(s, n, q2, eps):
                    return False
            return True

        out = [pts[0]]
        i = 0
        while i < len(pts) - 1:
            a, b = out[-1], pts[i + 1]
            vertical = abs(a[0] - b[0]) <= eps
            horizontal = abs(a[1] - b[1]) <= eps
            if not (vertical or horizontal):
                obs = diagonal_obstacles(a, b, net, wi) if net else []
                if not obs:
                    out.append(b)
                    i += 1
                    continue
                entry = {"wire": wi, "net": net, "segment": i,
                         "foreign_pins": [o["id"] for o in obs if o["pin"]],
                         "foreign_points": [o["id"] for o in obs if not o["pin"]]}
                hosts = [q for q in other_points() + [p for k2, p in enumerate(pts) if k2 not in (i, i + 1)]
                         if _on_open_segment(q, a, b, eps)]
                got = kink(a, b, obs, net, wi, hosts)
                if got is None:
                    log.append(entry | {"rule": "diagonal-kink", "terminal": None, "offset": (0.0, 0.0),
                                        "resolved": False})
                    out.append(b)
                else:
                    m, off = got
                    out.extend([m, b])
                    log.append(entry | {"rule": "diagonal-kink", "terminal": None, "offset": off, "resolved": True})
                i += 1
                continue
            obstacles = foreign_on(a, b, net)
            if not obstacles:
                out.append(b)
                i += 1
                continue
            entry = {"wire": wi, "net": net, "segment": i,
                     "foreign_pins": [f"{p['dev']}.{p['role']}" for p in obstacles], "foreign_points": []}
            sax = 0 if vertical else 1                      # shift axis (perpendicular to the run)
            run = 1 - sax
            others = other_points() + [p for k2, p in enumerate(pts) if k2 not in (i, i + 1)]
            hosts = [q for q in others if _on_open_axis_segment(q, a, b, eps)]
            terms = sorted((p for p in pins if p["net"] == net and (same(p["pt"], a) or same(p["pt"], b))),
                           key=lambda p: (p["dev"], p["role"]))
            choice = None                                   # (kind, points, rule, shift, terminal)
            if terms and not hosts:
                anchor = terms[0]
                direction = -1 if anchor["pt"][sax] < anchor["centre"][sax] else 1
                at_b = same(anchor["pt"], b)
                rule = "terminal-shift"
                nb_a = out[-2] if len(out) > 1 else None      # neighbour of a (as drawn so far)
                nb_b = pts[i + 2] if i + 2 < len(pts) else None
                for mult in (1, -1, 2, -2, 3, -3):
                    off = direction * mult * clearance
                    shift = (off, 0.0) if sax == 0 else (0.0, off)
                    a2 = (_r(a[0] + shift[0]), _r(a[1] + shift[1]))
                    b2 = (_r(b[0] + shift[0]), _r(b[1] + shift[1]))
                    if at_b and movable(i) and neighbour_ok(a, nb_a, shift) and keeps_attached(a, nb_a, shift):
                        cand = ("move-a", [a2, b2, b])
                        check = ([(nb_a, a2)] if nb_a is not None else []) + [(a2, b2), (b2, b)]
                    elif (not at_b and movable(i + 1) and neighbour_ok(b, nb_b, shift)
                          and keeps_attached(b, nb_b, shift)):
                        cand = ("move-b", [a2, b2])
                        check = [(a, a2), (a2, b2)] + ([(b2, nb_b)] if nb_b is not None else [])
                    else:
                        cand = ("jog", [a2, b2, b])
                        check = [(a, a2), (a2, b2), (b2, b)]
                    if clean(check, net, wi):
                        choice = (*cand, "move-end" if cand[0] != "jog" else rule, shift,
                                  f"{anchor['dev']}.{anchor['role']}")
                        break
            else:
                rule = "bump"
                ob = obstacles[0]
                direction = 1 if ob["centre"][sax] <= a[sax] else -1
                lo = min(p["pt"][run] for p in obstacles)
                hi = max(p["pt"][run] for p in obstacles)
                s0, s1 = min(a[run], b[run]), max(a[run], b[run])
                blo, bhi = max(s0, lo - clearance), min(s1, hi + clearance)
                if not any(blo - eps <= q[run] <= bhi + eps for q in hosts):
                    for mult in (1, -1, 2, -2, 3, -3):
                        off = direction * mult * clearance
                        shift = (off, 0.0) if sax == 0 else (0.0, off)

                        def at(r):
                            return (a[0], r) if sax == 0 else (r, a[1])

                        p1, p2 = (at(blo), at(bhi)) if a[run] <= b[run] else (at(bhi), at(blo))
                        q1 = (_r(p1[0] + shift[0]), _r(p1[1] + shift[1]))
                        q2 = (_r(p2[0] + shift[0]), _r(p2[1] + shift[1]))
                        check = [(a, p1), (p1, q1), (q1, q2), (q2, p2), (p2, b)]
                        if clean(check, net, wi):
                            choice = ("bump", [p1, q1, q2, p2, b], "bump", shift, None)
                            break
            if choice is None:
                log.append(entry | {"rule": rule, "terminal": None, "offset": (0.0, 0.0), "resolved": False})
                out.append(b)
                i += 1
                continue
            kind, seq, rule_used, shift, term = choice
            if kind == "move-a":
                out[-1] = seq[0]
                pts[i] = seq[0]
                out.extend(seq[1:])
            elif kind == "move-b":
                out.extend(seq)
                pts[i + 1] = seq[-1]
            else:
                for q in seq:
                    if not same(q, out[-1]):
                        out.append(q)
            log.append(entry | {"rule": rule_used, "terminal": term, "offset": shift, "resolved": True})
            i += 1
        dedup = [out[0]]
        for q in out[1:]:
            if not same(q, dedup[-1]):
                dedup.append(q)
        new_pts = dedup if len(dedup) > 1 else [dedup[0], dedup[0]]
        if new_pts != orig and net:
            before = len(_net_pieces(dr, [net]).get(net, []))
            w.pts = new_pts
            if len(_net_pieces(dr, [net]).get(net, [])) > before:
                w.pts = orig                                # safety net: never split a net
                for e in log[first_entry:]:
                    if e["resolved"]:
                        e["resolved"] = False
                        e["reverted"] = "split"
        else:
            w.pts = new_pts
    return log


# ============================================================================ public API
def transfer(ref: Drawing, target_pins: dict[str, dict[str, tuple[float, float]]], *,
             orient: dict[str, tuple[int, bool]] | None = None, scale: float = 1.0, grid: float = 10.0,
             target_boxes: dict[str, tuple[float, float, float, float]] | None = None,
             symbols: dict[str, str] | None = None, pitch: float | None = None, repair: bool = True,
             orientations: Iterable[tuple[int, bool]] | None = None, clearance: float | None = None,
             tol: float | None = None, max_rounds: int = 8, implicit_labels: bool = True) -> TransferResult:
    """Redraw `ref` with our symbols, keeping every horizontal/vertical wire relation exact.

    target_pins[dev][role]: our symbol's pin offset in its local, unrotated frame. A device absent from
        `target_pins` keeps its reference pin geometry (listed in audit['kept_reference_symbols']).
    orient[dev] = (rot, mirror) for our symbol; default `choose_orientation` per device.
    scale: reference units -> our units. grid: our grid (0 disables snapping).
    target_boxes[dev]: our symbol's ink box in the local frame (default: pin box, degenerate sides padded by grid).
    symbols[dev]: our symbol name, copied into the output devices.
    pitch: device pitch for the order audit (default: median reference device extent, scaled).
    repair: shift equality components (grid steps, CP-SAT) to remove folds, shorts, overlaps and inversions.
    implicit_labels: pins our symbol draws but the reference hides (net from `ref.meta['implicit_pins']`) get a
        label of their net, and so does every other piece of that net without one (logged in
        audit['added_labels'] and drawing.meta['added_labels']); off, such pins are `unwired_pin` violations.
    Raises `ExactGeometryError` when the equalities are inconsistent; everything else is reported in the audit.
    """
    tr = _Transfer(ref, target_pins, orient, scale, grid, target_boxes, symbols, pitch, repair, orientations,
                   clearance, tol, max_rounds, implicit_labels)
    tr.setup()
    tr.solve()
    ev = tr.run_repair()
    drawing, doglegs = tr.build_output()
    violations = [v for v in ev["violations"] if v["kind"] in ("equality", "collapse", "fold", "diagonal", "detached")]
    violations += geometry_audit(drawing, ref)
    g = tr.grid
    offgrid = []
    if g > 0:
        def off(v):
            q = v / g
            return abs(q - round(q)) > 1e-6
        for d in drawing.devices.values():
            for p in d.pins.values():
                if off(p.x) or off(p.y):
                    offgrid.append(f"{d.name}.{p.role}")
    edges = tr.edges
    audit = {
        "method": "exact orthogonal equalities (VB) + component shift repair + foreign-terminal doglegs",
        "devices": len(tr.devs),
        "wires": len(ref.wires),
        "segments": len(tr.segs),
        "source_edges": sum(1 for e in edges if e["kind"] == "wire"),
        "horizontal_edges": sum(1 for e in edges if e["kind"] == "wire" and e["same_y"]),
        "vertical_edges": sum(1 for e in edges if e["kind"] == "wire" and e["same_x"]),
        "diagonal_edges": sum(1 for e in edges if e["kind"] == "wire" and not e["same_x"] and not e["same_y"]),
        "contacts": sum(1 for e in edges if e["kind"] == "contact"),
        "tees": len(tr.tees),
        "x_equations": len(tr.eqs[0]),
        "y_equations": len(tr.eqs[1]),
        "x_components": len(tr.comps[0]),
        "y_components": len(tr.comps[1]),
        "free_components": {"x": len(tr.comps[0]) - len(tr.anchored[0]),
                            "y": len(tr.comps[1]) - len(tr.anchored[1])},
        "scale": tr.scale,
        "grid": tr.grid,
        "pitch": tr.pitch,
        "repair": ev["repair"],
        "doglegs": len(doglegs),
        "unresolved_doglegs": sum(1 for d in doglegs if not d["resolved"]),
        "kept_reference_symbols": tr.audit_notes["kept_reference_symbols"],
        "extra_target_pins": tr.audit_notes["extra_target_pins"],
        "added_labels": tr.added_labels,
        "offgrid_pins": offgrid,
        "violations": violations,
        "overlaps": ev["overlaps"],
        "order_inversions": ev["order_inversions"],
        "misalignments": ev["misalignments"],
    }
    orient_out = {n: (d.rot, d.mirror) for n, d in tr.devs.items()}
    return TransferResult(drawing, audit, doglegs, orient_out)


def oracle_layout(ref: Drawing, target_pins: dict[str, dict[str, tuple[float, float]]], *,
                  orient: dict[str, tuple[int, bool]] | None = None, scale: float = 1.0, grid: float = 10.0,
                  fallback: bool = True, **kw) -> dict[str, Placement]:
    """Device placement (origin, rot, mirror) of `ref` redrawn with our symbols: the oracle-placement arm.

    Uses `transfer`; if the reference's equalities are inconsistent and `fallback` is set, every device is placed
    independently at its least-squares origin (snapped) with the chosen orientation.
    """
    try:
        return transfer(ref, target_pins, orient=orient, scale=scale, grid=grid, **kw).placements()
    except ExactGeometryError:
        if not fallback:
            raise
    tr = _Transfer(ref, target_pins, orient, scale, grid, kw.get("target_boxes"), kw.get("symbols"), None, False,
                   kw.get("orientations"), None, kw.get("tol"), 1)
    out = {}
    for name in sorted(ref.devices):
        tr._setup_device(ref.devices[name])
        d = tr.devs[name]
        rep = d.offsets[sorted(d.offsets)[0]] if d.offsets else (0.0, 0.0)
        ox = _r(_snap(d.pref[0] + rep[0], tr.grid) - rep[0])
        oy = _r(_snap(d.pref[1] + rep[1], tr.grid) - rep[1])
        out[name] = Placement((ox, oy), d.rot, d.mirror)
    return out


def suggest_scale(ref: Drawing, target_pins: dict[str, dict[str, tuple[float, float]]], *,
                  step: float = 0.25) -> float:
    """Reference -> our units scale that makes the reference symbols about as large as ours: the median, over devices
    with a target symbol and at least two pins, of (our pin-box long side / reference pin-box long side), rounded to a
    multiple of `step` (1.0 when nothing is comparable). Gallery MOS (drain-source 40) onto round-2 MOS (60) -> 1.5.
    Any scale keeps the equalities exact; a matching scale only means fewer components have to be shifted."""
    ratios = []
    for name in sorted(ref.devices):
        d = ref.devices[name]
        if name not in target_pins or len(d.pins) < 2:
            continue
        ours = [target_pins[name][r] for r in d.pins if r in target_pins[name]]
        if len(ours) < 2:
            continue
        rx = [p.x for p in d.pins.values()]
        ry = [p.y for p in d.pins.values()]
        ox = [p[0] for p in ours]
        oy = [p[1] for p in ours]
        rl = max(max(rx) - min(rx), max(ry) - min(ry))
        ol = max(max(ox) - min(ox), max(oy) - min(oy))
        if rl > _EPS and ol > _EPS:
            ratios.append(ol / rl)
    if not ratios:
        return 1.0
    ratios.sort()
    n = len(ratios)
    med = ratios[n // 2] if n % 2 else (ratios[n // 2 - 1] + ratios[n // 2]) / 2.0
    return max(step, round(med / step) * step) if step > 0 else med


def round2_targets(ref: Drawing) -> tuple[dict, dict, dict]:
    """(target_pins, target_boxes, symbols) for the round-2 symbol library (`symbols.LIB`).

    MOS: nmos4/pmos4 when the reference draws a bulk pin, else nmos3/pmos3; two-terminal parts use the vertical
    variant (orientation is chosen by `transfer`). Devices of other kinds are left out (they keep their reference
    geometry in `transfer`).
    """
    from .symbols import LIB

    pins, boxes, names = {}, {}, {}
    for name in sorted(ref.devices):
        d = ref.devices[name]
        k = d.kind
        if k in ("nmos", "pmos"):
            sym = LIB[f"{k}4" if "b" in d.pins else f"{k}3"]
        elif k in ("npn", "pnp", "vsrc", "isrc", "vcvs", "vccs", "cccs", "ccvs"):
            sym = LIB[k]
        elif k in ("res", "cap", "ind", "diode"):
            sym = LIB[f"{k}_v"]
        else:
            continue
        pins[name] = {r: (float(x), float(y)) for r, (x, y) in sym.pins.items()}
        boxes[name] = (0.0, 0.0, float(sym.w), float(sym.h))
        names[name] = sym.name
    return pins, boxes, names
