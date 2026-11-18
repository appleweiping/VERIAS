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

Stage 2 (readability step s6, spec C5 stage 2, mode "full"): 1-D constraint compaction on x, then y (twice),
each axis solved by CP-SAT as minimum wire length (compact_full; see its doc for the constraints).

Plan key `compact` (n2s.studio.tools MODEL_PLAN_SCHEMA):
  absent    DEFAULT
  "lines"   stage 1: remove the empty grid lines
  "full"    stage 2: constraint compaction (falls back to "lines" when its drawing fails the engine's checks)
  "off"     no compaction (the drawing as routed)
"""
from __future__ import annotations

import copy
import math

from .route import G

MODES = ("off", "lines", "full")
DEFAULT = "full"
SCHEMA = {"type": "string", "enum": list(MODES),
          "description": "compaction after routing: \"lines\" removes every grid row and column on which nothing "
                         "lies (no part, text, wire bend or wire along it), keeping one empty line per gap; \"full\" "
                         "then packs parts, wires and labels closer (minimum wire length; slot rows and columns stay "
                         "aligned, texts stay clear, the rows and columns read the same); \"off\" keeps the drawing "
                         "as routed"}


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


# ============================================================================ stage 2: constraint compaction ("full")
FULL = {
    "passes": 2,             # x, y, then x and y again (a y pass can free room for x)
    "clear": G,              # least gap kept between two things of different groups (never more than drawn)
    "dev_centre": 80,        # side-by-side device centres, and consecutive slot lines, at least this far apart (px)
    "dot_gap": 2 * G,        # junctions of one net at least this far apart
    "run_z": 3 * G,          # a run between two bends turning opposite ways (a Z): longer than drawcheck's jog
    "run_u": 2 * G,          # a run between two bends turning the same way (a U)
    "pad": 2.0,              # boxes (symbols, texts, glyphs) interact across this much of the other axis
    "keep_sides": True,      # ports, markers and lone net labels keep the side of the drawing they read as
    "w_span": 4,             # weight of the drawing's extent (grid steps) against wire length (grid steps)
    "time_limit": 5.0,       # CP-SAT deterministic time per solve
    # the device spacings engine7._compact_full tries in turn (dev_centre), until the drawing reads as the same rows
    # and columns: the read-back tolerance is 0.35 device pitch, so a slot column whose parts sit a gate width (40 px)
    # apart reads as one column only at a pitch above ~115 px
    "spacings": (80, 100, 120),
}


class _UF:
    def __init__(self):
        self.p: dict = {}

    def find(self, a):
        p = self.p
        p.setdefault(a, a)
        r = a
        while p[r] != r:
            r = p[r]
        while p[a] != r:
            p[a], a = r, p[a]
        return r

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            if rb < ra:
                ra, rb = rb, ra
            self.p[rb] = ra


def _dirs_by_net(sch) -> dict:
    """{((x, y), net): set of directions L/R/U/D in which segments of that net leave the point}, counting a segment
    that passes through the point (a T-joint onto its interior) both ways."""
    out: dict = {}
    segs = []
    for w in sch.wires:
        for a, b in zip(w.pts, w.pts[1:]):
            if a == b:
                continue
            segs.append((w.net, a, b))
            for p, q in ((a, b), (b, a)):
                d = ("R" if q[0] > p[0] else "L") if p[1] == q[1] else ("D" if q[1] > p[1] else "U")
                out.setdefault(((p[0], p[1]), w.net), set()).add(d)
    ends = {k[0] for k in out}
    for net, a, b in segs:
        for p in ends:
            if p == a or p == b or ((p, net) not in out):
                continue
            if a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0]):
                out[(p, net)] |= {"L", "R"}
            elif a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1]):
                out[(p, net)] |= {"U", "D"}
    return out


def _ceil_k(sep: float, gap: float) -> int:
    """Least shift difference (grid steps) that keeps a gap of `gap` px at least `sep` px (sep <= gap: <= 0)."""
    return math.ceil((sep - gap) / G - 1e-9)


def _axis_pass(sch, circuit, axis: int, slots: dict | None, P: dict, seed: int = 0) -> dict:
    """One 1-D compaction pass of `sch` in place along x (axis 0) or y (axis 1); returns its report.

    Frame: `a` is the compaction axis, `c` the other one. Rigid groups (union-find) move by whole grid steps d_g:
    an instance with its texts and pins, every wire vertex at a pin or on a segment across the axis (both ends of
    such a segment and every vertex on it), coincident vertices, the devices of one slot line (`slots` {device: slot
    index along this axis}), and any two things that overlap in 2-D. Constraints (d = 0, the drawing as it is, always
    satisfies them):
      * every two things of different groups that face each other along the axis (their c intervals meet; boxes
        padded by P["pad"]) keep their order with a gap >= min(drawn gap, P["clear"]) (generated between visible
        neighbours: a pair with a third thing between them that faces both is implied);
      * a wire run along the axis keeps its direction and >= min(drawn, P["run_z"] / ["run_u"] / ["clear"]) for a Z
        (two bends turning opposite ways, which would read as a jog when short), a U, otherwise;
      * junctions of one net facing each other (c apart less than P["dot_gap"]) keep >= min(drawn, P["dot_gap"]);
      * side-by-side devices and consecutive slot lines keep centres >= min(drawn, P["dev_centre"]) apart;
      * a port whose glyph and text lie beyond every device on one side stays beyond every device;
      * every port, ground / supply marker and lone net label that reads as a side of the drawing (side_readings,
        DF-X's port_side reading) keeps reading as that side (_side_bounds; P["keep_sides"]).
    Objective: minimum total wire length along the axis + P["w_span"] x the drawing's extent along it (grid steps),
    then, at that optimum, the least total movement (ties: nothing drifts)."""
    import numpy as np
    from ortools.sat.python import cp_model

    from .realize import device_text_boxes

    rep: dict = {"axis": "xy"[axis]}

    def fr(p):
        return (p[0], p[1]) if axis == 0 else (p[1], p[0])

    def fbox(b):
        return (b[0], b[2], b[1], b[3]) if axis == 0 else (b[1], b[3], b[0], b[2])

    uf = _UF()
    pts: dict = {}                                   # (x, y) -> nets
    for w in sch.wires:
        for x, y in w.pts:
            pts.setdefault((x, y), set()).add(w.net)
    for x, y, net in sch.dots.values():
        pts.setdefault((x, y), set()).add(net)
    perp, along = [], []
    for wi, w in enumerate(sch.wires):
        for k, (p, q) in enumerate(zip(w.pts, w.pts[1:])):
            fp, fq = fr(p), fr(q)
            if fp == fq:
                continue
            if fp[0] == fq[0]:                       # across the axis: rigid
                key = ("s", wi, k)
                uf.union(key, ("p", p[0], p[1]))
                uf.union(key, ("p", q[0], q[1]))
                perp.append((key, fp[0], min(fp[1], fq[1]), max(fp[1], fq[1]), w.net))
            elif fp[1] == fq[1]:
                along.append((p, q, w.net) if fp[0] < fq[0] else (q, p, w.net))
            else:
                rep["skipped"] = "a wire segment is not axis-parallel"
                return rep
    by_a: dict = {}
    for key, a, c0, c1, _n in perp:
        by_a.setdefault(a, []).append((c0, c1, key))
    for p in pts:                                    # a vertex on a segment across the axis moves with it
        fa, fc = fr(p)
        for c0, c1, key in by_a.get(fa, ()):
            if c0 < fc < c1:
                uf.union(key, ("p", p[0], p[1]))
    by = {d.name: d for d in (circuit.devices if circuit is not None else [])}
    dirs = _wire_dirs(sch)
    atoms = []                                       # [key, kind, a0, a1, c0, c1]
    dev_atoms = []
    port_atoms: dict = {}
    for iid, inst in sch.insts.items():
        key = ("i", iid)
        uf.find(key)
        for role in inst.sym.pins:
            px, py = inst.pin_xy(role)
            uf.union(key, ("p", px, py))
        kind0 = "dev" if inst.role == "device" else "glyph"
        boxes = [(kind0, inst.bbox())]
        if inst.role == "device":
            boxes += [("text", b) for b in device_text_boxes(inst, by.get(inst.dev))]
        else:
            boxes += [("text", b) for b in _label_boxes(inst, dirs)]
        for kd, b in boxes:
            a0, a1, c0, c1 = fbox(b)
            at = [key, kd, a0, a1, c0, c1]
            atoms.append(at)
            if kd == "dev":
                dev_atoms.append((iid, at))
            if inst.role == "port":
                port_atoms.setdefault(iid, []).append(at)
    for p in pts:
        fa, fc = fr(p)
        atoms.append([("p", p[0], p[1]), "pt", fa, fa, fc, fc])
    for key, a, c0, c1, _n in perp:
        atoms.append([key, "seg", a, a, c0, c1])
    if slots:                                        # the devices of one slot line move together
        lines: dict = {}
        for iid, inst in sch.insts.items():
            if inst.role == "device" and inst.dev in slots:
                lines.setdefault(slots[inst.dev], []).append(("i", iid))
        for ks in lines.values():
            for k2 in ks[1:]:
                uf.union(ks[0], k2)
    else:
        lines = {}

    def ordered(i, j):
        return i[3] <= j[2] and i[2] < j[3]

    # things that overlap in 2-D move together (they cannot keep an order along the axis)
    srt = sorted(atoms, key=lambda t: (t[2], t[3]))
    n_glue = 0
    for ii, ai in enumerate(srt):
        for jj in range(ii + 1, len(srt)):
            aj = srt[jj]
            if aj[2] > ai[3]:
                break
            if ordered(ai, aj) or ordered(aj, ai):
                continue
            if ai[4] <= aj[5] and aj[4] <= ai[5] and uf.find(ai[0]) != uf.find(aj[0]):
                uf.union(ai[0], aj[0])
                n_glue += 1
    gid: dict = {}
    for at in atoms:
        r = uf.find(at[0])
        if r not in gid:
            gid[r] = len(gid)
    ng = len(gid)
    if ng < 2:
        rep["skipped"] = "one rigid group"
        return rep

    def g(key):
        return gid[uf.find(key)]
    pad = float(P["pad"])
    n = len(atoms)
    A0 = np.array([t[2] for t in atoms], dtype=float)
    A1 = np.array([t[3] for t in atoms], dtype=float)
    padv = np.array([pad if t[1] in ("dev", "glyph", "text") else 0.0 for t in atoms])
    C0 = np.array([t[4] for t in atoms], dtype=float) - padv
    C1 = np.array([t[5] for t in atoms], dtype=float) + padv
    GR = np.array([g(t[0]) for t in atoms])
    cons: dict = {}

    def add(g1, g2, k):
        if g1 != g2 and k > cons.get((g1, g2), -10 ** 9):
            cons[(g1, g2)] = k

    clear = float(P["clear"])
    order = np.lexsort((np.arange(n), A1, A0))
    rank = np.empty(n, dtype=int)
    rank[order] = np.arange(n)
    for i in range(n):
        m = (A0 >= A1[i]) & (A0[i] < A1) & (C0 <= C1[i]) & (C1 >= C0[i]) & (GR != GR[i])
        idx = np.nonzero(m)[0]
        if not len(idx):
            continue
        idx = idx[np.argsort(rank[idx])]
        acc = []                                     # (a0, a1, c0, c1) of the accepted neighbours
        cov = []                                     # merged c intervals covered within atom i's
        lo, hi = C0[i], C1[i]
        covered = False
        amax = -math.inf
        for j in idx:
            a0j, a1j, c0j, c1j = A0[j], A1[j], C0[j], C1[j]
            if covered and a0j > amax:
                break
            implied = any(k1 <= a0j and k0 < a1j and kc0 <= c1j and kc1 >= c0j for k0, k1, kc0, kc1 in acc)
            if not implied:
                gap = a0j - A1[i]
                add(GR[i], GR[j], _ceil_k(min(gap, clear), gap))
            acc.append((a0j, a1j, c0j, c1j))
            amax = max(amax, a1j)
            if not covered:
                cov.append((max(lo, c0j), min(hi, c1j)))
                cov.sort()
                cur = lo
                for s0, s1 in cov:
                    if s0 > cur + 1e-9:
                        break
                    cur = max(cur, s1)
                covered = cur >= hi - 1e-9
    n_vis = len(cons)
    # wire runs along the axis: keep direction and a least length (no new jogs)
    dn = _dirs_by_net(sch)
    perp_dirs = ("U", "D") if axis == 0 else ("L", "R")
    wire_terms = []
    for p, q, net in along:
        gp, gq = g(("p", p[0], p[1])), g(("p", q[0], q[1]))
        wire_terms.append((gp, gq))
        if gp == gq:
            continue
        gap = fr(q)[0] - fr(p)[0]
        bends = []
        for v in (p, q):
            ds = dn.get(((v[0], v[1]), net), set())
            side = [d for d in ds if d in perp_dirs]
            bends.append(side[0] if len(ds) == 2 and len(side) == 1 else None)
        if bends[0] and bends[1]:
            req = P["run_z"] if bends[0] != bends[1] else P["run_u"]
        else:
            req = clear
        add(gp, gq, _ceil_k(min(gap, req), gap))
    # junctions of one net
    junc: dict = {}
    for (pt, net), ds in dn.items():
        if len(ds) >= 3:
            junc.setdefault(net, set()).add(pt)
    for x, y, net in sch.dots.values():
        junc.setdefault(net, set()).add((x, y))
    dg = float(P["dot_gap"])
    for net, js in junc.items():
        js = sorted(js, key=lambda v: fr(v))
        for u in range(len(js)):
            for v in range(u + 1, len(js)):
                fu, fv = fr(js[u]), fr(js[v])
                if fv[0] <= fu[0] or abs(fv[1] - fu[1]) >= dg:
                    continue
                gap = fv[0] - fu[0]
                add(g(("p", js[u][0], js[u][1])), g(("p", js[v][0], js[v][1])), _ceil_k(min(gap, dg), gap))
    # device centres side by side, and consecutive slot lines
    D = float(P["dev_centre"])

    def cen(at):
        return (at[2] + at[3]) / 2.0
    for u in range(len(dev_atoms)):
        for v in range(len(dev_atoms)):
            au, av = dev_atoms[u][1], dev_atoms[v][1]
            if u == v or not ordered(au, av) or not (au[4] <= av[5] and av[4] <= au[5]):
                continue
            gap = cen(av) - cen(au)
            add(g(au[0]), g(av[0]), _ceil_k(min(gap, D), gap))
    if lines:
        dev_at = {iid: at for iid, at in dev_atoms}
        keys = sorted(lines)
        for s0, s1 in zip(keys, keys[1:]):
            for ka in lines[s0]:
                for kb in lines[s1]:
                    aa, ab = dev_at.get(ka[1]), dev_at.get(kb[1])
                    if aa is None or ab is None:
                        continue
                    gap = cen(ab) - cen(aa)
                    if gap > 0:
                        add(g(ka), g(kb), _ceil_k(min(gap, D), gap))
    # ports beyond every device stay beyond every device
    if dev_atoms:
        dlo = min(at[2] for _i, at in dev_atoms)
        dhi = max(at[3] for _i, at in dev_atoms)
        for iid, ats in port_atoms.items():
            p0, p1 = min(t[2] for t in ats), max(t[3] for t in ats)
            gp = g(("i", iid))
            for _d, at in dev_atoms:
                if p1 <= dlo:
                    gap = at[2] - p1
                    add(gp, g(at[0]), _ceil_k(min(gap, clear), gap))
                elif p0 >= dhi:
                    gap = p0 - at[3]
                    add(g(at[0]), gp, _ceil_k(min(gap, clear), gap))
    # every marker, port and net label keeps the side of the drawing it reads as (side_readings: its point against
    # the normalised extent of the device centres, as fidelity reads port / marker sides). The other axis is fixed in
    # this pass, so the reading is a pair of linear bounds on the label's normalised coordinate along this axis.
    lin = []
    if P.get("keep_sides") and len(dev_atoms) >= 2:
        lin = _side_bounds(sch, axis, fr, dev_atoms, g, add)
    # ---- solve
    amin = [math.inf] * ng
    amax_ = [-math.inf] * ng
    for t, gg in zip(atoms, GR):
        amin[gg] = min(amin[gg], t[2])
        amax_[gg] = max(amax_[gg], t[3])
    lo_all, hi_all = min(amin), max(amax_)
    B = int(math.ceil((hi_all - lo_all) / G)) + 2
    mdl = cp_model.CpModel()
    d = [mdl.NewIntVar(-B, B, f"d{k}") for k in range(ng)]
    for (g1, g2), k in sorted(cons.items()):
        mdl.Add(d[g2] - d[g1] >= k)
    for terms, rhs in lin:
        mdl.Add(sum(cf * d[gg] for gg, cf in sorted(terms.items())) >= rhs)
    lo_k = [math.floor(v / G + 1e-9) for v in amin]
    hi_k = [math.ceil(v / G - 1e-9) for v in amax_]
    X0 = mdl.NewIntVar(min(lo_k) - B, max(lo_k) + B, "x0")
    X1 = mdl.NewIntVar(min(hi_k) - B, max(hi_k) + B, "x1")
    for k in range(ng):
        mdl.Add(X0 <= lo_k[k] + d[k])
        mdl.Add(X1 >= hi_k[k] + d[k])
    wire = sum(d[gq] - d[gp] for gp, gq in wire_terms if gp != gq)
    main = wire + int(P["w_span"]) * (X1 - X0)
    for k in range(ng):
        mdl.AddHint(d[k], 0)
    def solver():
        s = cp_model.CpSolver()
        s.parameters.num_search_workers = 1          # one worker: deterministic whatever N2S_CPSAT_WORKERS says
        s.parameters.random_seed = seed
        s.parameters.max_deterministic_time = float(P["time_limit"])
        s.parameters.max_time_in_seconds = 12 * float(P["time_limit"])
        return s
    mdl.Minimize(main)
    s1 = solver()
    st1 = s1.Solve(mdl)
    if st1 not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        rep["skipped"] = f"no solution ({s1.StatusName(st1)})"
        return rep
    best = int(round(s1.ObjectiveValue()))
    sol = [s1.Value(v) for v in d]
    st2_name = None
    # ties: the least total movement at that optimum
    mdl.Add(main <= best)
    t = [mdl.NewIntVar(0, B, f"t{k}") for k in range(ng)]
    for k in range(ng):
        mdl.Add(t[k] >= d[k])
        mdl.Add(t[k] >= -d[k])
    mdl.ClearHints()
    for k in range(ng):
        mdl.AddHint(d[k], sol[k])
    mdl.Minimize(sum(t))
    s2 = solver()
    st2 = s2.Solve(mdl)
    st2_name = s2.StatusName(st2)
    if st2 in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        sol = [s2.Value(v) for v in d]
    # ---- apply
    def sh(key):
        return G * sol[g(key)]
    for iid, inst in sch.insts.items():
        v = sh(("i", iid))
        if axis == 0:
            inst.x = _int(inst.x + v)
        else:
            inst.y = _int(inst.y + v)
    for w in sch.wires:
        new = []
        for x, y in w.pts:
            v = sh(("p", x, y))
            new.append((_int(x + v), y) if axis == 0 else (x, _int(y + v)))
        w.pts = new
    newd = {}
    for k2, (x, y, net) in sch.dots.items():
        v = sh(("p", x, y))
        newd[k2] = (_int(x + v), y, net) if axis == 0 else (x, _int(y + v), net)
    sch.dots = newd
    rep.update({"groups": ng, "atoms": n, "constraints": len(cons) + len(lin), "visible": n_vis, "glued": n_glue,
                "status": [s1.StatusName(st1), st2_name], "extent": [hi_all - lo_all,
                                                                      max(h + G * sol[k] for k, h in enumerate(amax_))
                                                                      - min(l_ + G * sol[k] for k, l_ in enumerate(amin))]})
    return rep


def _centres(sch) -> dict:
    return {iid: (i.x + i.sym.w / 2.0, i.y + i.sym.h / 2.0) for iid, i in sch.insts.items() if i.role == "device"}


def side_labels(sch) -> list:
    """The label instances whose side DF-X's port_side term reads (fidelity._Prep sides / sides_any): every port and
    ground / supply marker, and the net labels of nets that carry none of those."""
    marked = {i.net for i in sch.insts.values() if i.role in ("port", "gnd", "vdd")}
    return [iid for iid, i in sch.insts.items()
            if i.role in ("port", "gnd", "vdd") or (i.role == "netlabel" and i.net not in marked)]


def side_readings(sch) -> dict:
    """{label instance id: side} - the side of the drawing (L R T B, or I inside) every label of side_labels reads
    as: its connection point against the extent of the device centres normalised by it (n2s.fidelity._side /
    _extent, the reading behind DF-X's port_side term). Stage 2 keeps every reading that is a side (sides_kept)."""
    from .fidelity import _extent, _side, pitch
    cen = _centres(sch)
    if not cen:
        return {}
    ext = _extent(cen, pitch(cen, fallback=6.0 * G))
    return {iid: _side(*sch.insts[iid].pin_xy(next(iter(sch.insts[iid].sym.pins))), ext) for iid in side_labels(sch)}


def sides_kept(before: dict, after: dict) -> bool:
    """Every label that read as a side (L R T B) in `before` reads as the same side in `after` (side_readings). A label
    inside may come to read as a side: the port_side term only gains from a side added to a net."""
    return all(after.get(iid) == sd for iid, sd in before.items() if sd != "I")


def _side_bounds(sch, axis, fr, dev_atoms, g, add) -> list:
    """Linear constraints [({group: coefficient}, rhs)] that keep the side readings (side_readings; not "I") along
    this pass's axis (the other coordinate of every point is fixed in the pass). The devices with the least and the
    largest centre along the axis stay so (difference constraints through `add`), so the extent is theirs; a label
    reading the low / high side of this axis stays beyond the threshold by more than the other axis's candidate
    distance, a label reading a side of the other axis stays within the band that keeps that reading. Each bound keeps
    min(drawn slack, 1 px). Skipped when the extent is narrower than the pitch on either axis (fidelity then
    normalises by the pitch, which compaction changes)."""
    from .fidelity import SIDE_HI, SIDE_LO, _side, pitch
    cen = _centres(sch)
    p2 = pitch(cen, fallback=6.0 * G)
    xs, ys = [v[0] for v in cen.values()], [v[1] for v in cen.values()]
    X0, X1, Y0, Y1 = min(xs), max(xs), min(ys), max(ys)
    if X1 - X0 < p2 or Y1 - Y0 < p2:
        return []
    ca = {iid: fr(v)[0] for iid, v in cen.items()}
    imn = min(ca, key=lambda k: (ca[k], k))
    imx = max(ca, key=lambda k: (ca[k], k))
    gmn, gmx = g(("i", imn)), g(("i", imx))
    for iid, v in ca.items():
        add(gmn, g(("i", iid)), _ceil_k(0.0, v - ca[imn]))
        add(g(("i", iid)), gmx, _ceil_k(0.0, ca[imx] - v))
    A0, A1 = ca[imn], ca[imx]
    wa = A1 - A0
    C0, C1 = (Y0, Y1) if axis == 0 else (X0, X1)
    ext = (X0, Y0, X1 - X0, Y1 - Y0)
    lo_a, hi_a = ("L", "R") if axis == 0 else ("T", "B")
    S = 1000
    out = []
    for iid in side_labels(sch):
        inst = sch.insts[iid]
        pt = inst.pin_xy(next(iter(inst.sym.pins)))
        side = _side(pt[0], pt[1], ext)
        pa, pc = fr(pt)
        v = (pc - C0) / (C1 - C0)
        ec = (SIDE_LO - v) if v <= SIDE_LO else (v - SIDE_HI) if v >= SIDE_HI else None
        if side == "I" or (side not in (lo_a, hi_a) and ec is None):
            continue                     # inside: not a side of its net (a reading that adds a side loses nothing)
        if side == lo_a:
            bounds = [(-1, SIDE_LO - max(ec or 0.0, 0.0))]
        elif side == hi_a:
            bounds = [(1, SIDE_HI + max(ec or 0.0, 0.0))]
        else:
            bounds = [(1, SIDE_LO - ec), (-1, SIDE_HI + ec)]
        gl = g(("i", iid))
        for sign, th in bounds:
            slack = sign * ((pa - A0) - th * wa)            # px, >= 0 in the drawing as it is
            if slack < 0:
                continue                                    # a tie broken by the side letter: not modelled
            terms: dict = {}
            for gg, cf in ((gl, sign * S * G), (gmn, -sign * S * G * (1.0 - th)), (gmx, -sign * S * G * th)):
                terms[gg] = terms.get(gg, 0) + cf
            terms = {gg: int(round(cf)) for gg, cf in terms.items() if int(round(cf))}
            if terms:
                out.append((terms, math.ceil(S * (min(slack, 1.0) - slack) - 1e-9)))
    return out


def compact_full(sch, circuit=None, slots: tuple | None = None, params: dict | None = None, seed: int = 0):
    """(compacted copy of `sch`, report): stage 2 of the compaction (mode "full"), passes of 1-D constraint
    compaction along x then y (_axis_pass), each solved by CP-SAT as minimum wire length. `slots` = ({device: slot
    column}, {device: slot row}) of the placement (the devices of one slot column move together along x, of one slot
    row along y). No coordinate of two things that face each other changes order, so every pin stays on its wire,
    every crossing stays a crossing and no text comes closer to a wire than it was (beyond P["clear"]); the engine
    (engine7._compact_full) still checks the result and falls back to stage 1 when a check fails."""
    P = dict(FULL)
    P.update(params or {})
    out = copy.deepcopy(sch)
    cols, rows = (slots or (None, None))
    reps = []
    a0 = _area(sch)
    for _k in range(int(P["passes"])):
        for axis in (0, 1):
            r = _axis_pass(out, circuit, axis, cols if axis == 0 else rows, P, seed=seed)
            reps.append(r)
    rep = {"passes": reps, "area_before": a0, "area_after": _area(out)}
    return out, rep
