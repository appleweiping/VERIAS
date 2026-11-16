"""Round 6c: band compaction of a drawn schematic (exact by construction).

The blind audits of round 6b named one presentation fault above all others: our drawings are stretched - large empty
bands between rows and columns that the engine reserved for routing and that a designer closes by hand. This pass
closes them without touching connectivity: along one axis it finds the bands that no symbol, no device text, no
junction, no wire end or bend and no wire segment running along the band crosses (only wires crossing the band
perpendicularly pass through it), and shrinks each band to `gap` by shifting everything beyond it. Every shifted
object moves rigidly; a wire crossing a band only gets shorter, so every pin, wire end and junction keeps its
attachments and the netlist is unchanged. The result is still built, saved, re-opened, re-netlisted and checked like
every version (Workbench.compact), so a mistake here can never reach a delivered file.

    sch2, info = compact(sch, gap=40)           # both axes, y first; sch is not modified
"""
from __future__ import annotations

import copy

G = 10                       # drawing grid (px)
MARGIN = 5                   # kept around every symbol / text box when measuring a band


def _inst_box(inst):
    from .realize import _label_box
    x0, y0, x1, y1 = inst.bbox()
    lb = _label_box(inst)
    if lb:
        x0, y0, x1, y1 = min(x0, lb[0]), min(y0, lb[1]), max(x1, lb[2]), max(y1, lb[3])
    return x0 - MARGIN, y0 - MARGIN, x1 + MARGIN, y1 + MARGIN


def _passing(sch, k: int) -> set:
    """Wire points that only continue a straight wire across the band direction: interior points of a straight run
    and the meeting point of exactly two wire ends whose segments both run perpendicular to the band. They do not
    block a band; inside a shrunk band they are scaled with it, so the two pieces still meet."""
    from collections import defaultdict
    ends = defaultdict(list)
    out = set()
    for w in sch.wires:
        pts = [tuple(p) for p in w.pts]
        for i in range(1, len(pts) - 1):                    # interior vertex without a bend
            a, b, c = pts[i - 1], pts[i], pts[i + 1]
            if a[1 - k] == b[1 - k] == c[1 - k]:
                out.add(b)
        if len(pts) >= 2:
            ends[pts[0]].append((pts[0], pts[1]))
            ends[pts[-1]].append((pts[-1], pts[-2]))
    dots = {(d[0], d[1]) for d in sch.dots.values()}
    for p, segs in ends.items():
        if len(segs) == 2 and p not in dots and all(q[1 - k] == p[1 - k] for _p, q in segs):
            out.add(p)
    return out


def _blocked(sch, axis: str) -> list:
    """Merged intervals of the axis ('x' or 'y') that something occupies."""
    k = 0 if axis == "x" else 1
    passing = _passing(sch, k)
    iv = []
    for inst in sch.insts.values():
        b = _inst_box(inst)
        iv.append((b[k], b[k + 2]))
    for w in sch.wires:
        pts = [tuple(p) for p in w.pts]
        for p in pts:                                       # ends and bends (not straight pass-through points)
            if p not in passing:
                iv.append((p[k] - 1, p[k] + 1))
        for p, q in zip(pts, pts[1:]):                      # a segment running ALONG the band blocks it
            if p[k] == q[k]:
                iv.append((p[k] - 1, p[k] + 1))
    for d in sch.dots.values():
        iv.append((d[k] - 1, d[k] + 1))
    for c in sch.containers.values():
        lo, hi = (c.x, c.x + c.w) if k == 0 else (c.y, c.y + c.h)
        iv.append((lo, hi))
    iv.sort()
    merged = []
    for lo, hi in iv:
        if merged and lo <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    return merged


def _cuts(sch, axis: str, gap: int) -> list:
    """[(band start, band end, shrink)]: a free band is shrunk to `gap` (grid multiples)."""
    m = _blocked(sch, axis)
    cuts = []
    for a, b in zip(m, m[1:]):
        free = b[0] - a[1]
        s = int((free - gap) // G) * G
        if s > 0:
            cuts.append((a[1], b[0], s))
    return cuts


def _shift_fn(cuts):
    def f(v):
        d = 0.0
        for lo, hi, s in cuts:
            if v >= hi:
                d += s
            elif v > lo:                                    # inside a band: scaled with it
                d += s * (v - lo) / (hi - lo)
        return v - d
    return f


def _compact_axis(sch, axis: str, gap: int) -> int:
    cuts = _cuts(sch, axis, gap)
    if not cuts:
        return 0
    f = _shift_fn(cuts)
    k = 0 if axis == "x" else 1
    for inst in sch.insts.values():
        b = _inst_box(inst)
        d = round(f(b[k]) - b[k])                           # rigid: the whole box lies between two bands
        if k == 0:
            inst.x = int(inst.x + d)
        else:
            inst.y = int(inst.y + d)
    r = lambda v: round(f(v))                                # noqa: E731 - same input, same output: joints stay joined
    for w in sch.wires:
        w.pts = [((r(x), y) if k == 0 else (x, r(y))) for x, y in w.pts]
    for key, d in list(sch.dots.items()):
        sch.dots[key] = (r(d[0]), d[1], d[2]) if k == 0 else (d[0], r(d[1]), d[2])
    return sum(s for _lo, _hi, s in cuts)


def compact(sch, gap: int = 40, axes=("y", "x")):
    """A compacted copy of `sch` and {'removed_x', 'removed_y', 'area_before', 'area_after'}. Net-name annotations are
    re-placed afterwards (n2s.net_annotations) because their free spots change; a drawing with hierarchy containers
    is compacted with the containers as blocking objects."""
    from .net_annotations import annotate_net_names, strip_net_annotations
    out = copy.deepcopy(sch)
    had_annot = strip_net_annotations(out)
    x0, y0, x1, y1 = out.bounds()
    info = {"area_before": (x1 - x0) * (y1 - y0)}
    for ax in axes:
        info[f"removed_{ax}"] = _compact_axis(out, ax, gap)
    if had_annot:
        annotate_net_names(out)
    x0, y0, x1, y1 = out.bounds()
    info["area_after"] = (x1 - x0) * (y1 - y0)
    return out, info


__all__ = ["compact"]
