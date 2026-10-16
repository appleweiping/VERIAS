"""Conservative post-selection cleanup of a matched pair's common-source bus.

Only a <=10 px jog in two existing pin-to-T polylines is eligible. No device,
junction, name anchor, or external wire is moved. Connectivity comes from the
extractor's geometric union rules, never wire-net metadata. Callers still verify
the actual emitted file; this module does not certify its source or attributes.
"""
from __future__ import annotations

import copy
from collections import defaultdict

from .extract import UF, _geom_unions, _near, _on_segment, extract_drawn
from .names import canon
from .semantics import effective_params


def _geometry(sch):
    uf = UF()
    pins = [(("pin", i.id, role), i.pin_xy(role)) for i in sch.insts.values() for role in i.sym.pins]
    dots = [(("dot", key), (x, y)) for key, (x, y, _) in sch.dots.items()]
    dots += [(("hport", key), (p.x, p.y)) for key, p in sch.hports.items()]
    _geom_unions(uf, pins, dots, sch.wires, {"dangling_ends": 0, "unattached_pins": 0})
    keys = [key for key, _ in pins + dots] + [("w", k) for k in range(len(sch.wires))]
    parts = defaultdict(list)
    for key in keys:
        parts[uf.find(key)].append(key)
    signature = sorted(tuple(sorted(keys)) for keys in parts.values())
    return uf, pins, dots, signature


def _simplify(points):
    out = []
    for point in map(tuple, points):
        if out and point == out[-1]:
            continue
        out.append(point)
        while len(out) >= 3:
            a, b, c = out[-3:]
            if ((a[0] == b[0] == c[0] and min(a[1], c[1]) <= b[1] <= max(a[1], c[1]))
                    or (a[1] == b[1] == c[1] and min(a[0], c[0]) <= b[0] <= max(a[0], c[0]))):
                out.pop(-2)
            else:
                break
    return out


def _intersections(a, b, c, d):
    """Exact axis-aligned intersections; None denotes a collinear overlap."""
    ah, ch = a[1] == b[1], c[1] == d[1]
    if ah != ch:
        h, v = ((a, b), (c, d)) if ah else ((c, d), (a, b))
        p = (v[0][0], h[0][1])
        return [p] if _on_segment(p, *h) and _on_segment(p, *v) else []
    axis, fixed = (0, 1) if ah else (1, 0)
    if abs(a[fixed] - c[fixed]) > 1:
        return []
    lo = max(min(a[axis], b[axis]), min(c[axis], d[axis]))
    hi = min(max(a[axis], b[axis]), max(c[axis], d[axis]))
    if lo > hi + 1:
        return []
    if hi - lo > 1:
        return None
    return [(lo, a[1]) if ah else (a[0], lo)]


def _inside(a, b, box):
    x0, y0, x1, y1 = box
    if a[1] == b[1]:
        return y0 < a[1] < y1 and min(a[0], b[0]) < x1 and max(a[0], b[0]) > x0
    return x0 < a[0] < x1 and min(a[1], b[1]) < y1 and max(a[1], b[1]) > y0


def _path(wire, source, junction, max_jog):
    pts = _simplify(wire.pts)
    reverse = _near(pts[-1], source) and _near(pts[0], junction)
    if reverse:
        pts = list(reversed(pts))
    if not (_near(pts[0], source) and _near(pts[-1], junction)) or len(pts) not in (3, 4):
        return None
    if any(u[0] != v[0] and u[1] != v[1] for u, v in zip(pts, pts[1:])):
        return None
    if pts[1][0] != source[0] or pts[-2][1] != pts[1][1]:
        return None
    if len(pts) == 4 and pts[-2][0] != junction[0]:
        return None
    if abs(pts[1][1] - junction[1]) > max_jog:
        return None
    desired = _simplify([source, (source[0], junction[1]), junction])
    return list(reversed(desired)) if reverse else desired


def cleanup_common_source_buses(c, sch, *, max_jog=10.0):
    """Return (copy, report); ambiguous, occupied, or already straight buses stay unchanged.

    Matching uses source type/model/bulk/effective parameters. Exactly two devices
    must share that source node. Both symbol source pins must be on the same row
    with their drain pins on the opposite side of the proposed bus. Wire IDs,
    endpoints, branch dots, and name anchors are retained.
    """
    out = copy.deepcopy(sch)
    report = {"changed": [], "skipped": [], "max_jog": max_jog,
              "policy": "same-row matched common-source pair, existing pin-to-T polylines, geometric connectivity preserved"}
    groups = defaultdict(list)
    for dev in c.devices:
        if dev.kind in ("nmos", "pmos") and "s" in dev.pins:
            groups[(dev.kind, dev.pins["s"])].append(dev)
    dialect = getattr(c, "dialect", None) or "spice"
    drawn = {canon(d.name, dialect): d for d in extract_drawn(out).devices if d.name}
    for (_, net), devices in sorted(groups.items()):
        if len(devices) != 2:
            continue
        a, b = sorted(devices, key=lambda d: d.name)
        if (a.model != b.model or a.pins.get("b") != b.pins.get("b")
                or effective_params(a) != effective_params(b)):
            continue
        pair = [drawn.get(canon(d.name, dialect)) for d in (a, b)]
        if any(d is None for d in pair):
            continue
        insts = [out.insts[d.cell] for d in pair]
        roles = []
        for inst in insts:
            roles.append({devrole: symrole for symrole in inst.sym.pins
                          for devrole in [inst.pin_map.get(symrole, symrole)]})
        if any("s" not in r or "d" not in r for r in roles):
            continue
        source = [tuple(i.pin_xy(r["s"])) for i, r in zip(insts, roles)]
        drains = [tuple(i.pin_xy(r["d"])) for i, r in zip(insts, roles)]
        if source[0][1] != source[1][1] or source[0][0] == source[1][0]:
            continue
        uf, pins, anchors, signature = _geometry(out)
        roots = [uf.find(("pin", i.id, r["s"])) for i, r in zip(insts, roles)]
        if roots[0] != roots[1]:
            continue                         # equal names/metadata never establish a physical bus
        ends = [{tuple(w.pts[-1] if _near(w.pts[0], s) else w.pts[0]): k
                 for k, w in enumerate(out.wires)
                 if _near(w.pts[0], s) or _near(w.pts[-1], s)} for s in source]
        proposals = sorted(set(ends[0]) & set(ends[1]))
        for junction in proposals:
            if not min(s[0] for s in source) < junction[0] < max(s[0] for s in source):
                continue
            if any((junction[1] - s[1]) * (s[1] - d[1]) <= 0 or abs(junction[1] - s[1]) < 20
                   for s, d in zip(source, drains)):
                continue
            indices = [e[junction] for e in ends]
            replacements = {k: _path(out.wires[k], s, junction, max_jog) for k, s in zip(indices, source)}
            if any(p is None for p in replacements.values()):
                continue
            if all(p == _simplify(out.wires[k].pts) for k, p in replacements.items()):
                continue
            # A real T must already be present. Source-to-source wires alone are
            # not enough; a third wire or a fixed pin must join this point.
            external = [(k, u, v) for k, w in enumerate(out.wires) if k not in indices
                        for u, v in zip(w.pts, w.pts[1:])]
            if not any(_on_segment(junction, u, v) for _, u, v in external):
                continue
            allowed = source + [junction]
            reason = None
            newsegs = [(u, v) for points in replacements.values() for u, v in zip(points, points[1:])]
            oldsegs = [(u, v) for k in indices for u, v in zip(out.wires[k].pts, out.wires[k].pts[1:])]
            for key, point in pins + anchors:
                if any(_near(point, p) for p in allowed):
                    continue
                if any(_on_segment(point, u, v) for u, v in oldsegs + newsegs):
                    reason = "additional_pin_dot_or_name_anchor"
                    break
            if reason is None:
                if any(p[0] != q[0] and p[1] != q[1] for _, p, q in external):
                    reason = "oblique_external_wire"
            if reason is None:
                for u, v in oldsegs + newsegs:
                    for _, p, q in external:
                        hits = _intersections(u, v, p, q)
                        if hits is None or any(not any(_near(h, x) for x in allowed) for h in hits):
                            reason = "external_wire_contact"
                            break
                    if reason:
                        break
            if reason is None:
                from .junctions import _text_box
                boxes = [i.bbox() for i in out.insts.values()]
                boxes += [box for i in out.insts.values() if (box := _text_box(i))]
                if any(_inside(u, v, box) for u, v in newsegs for box in boxes):
                    reason = "symbol_or_text_collision"
            candidate = copy.deepcopy(out)
            for k, points in replacements.items():
                candidate.wires[k].pts = points
            if reason is None and _geometry(candidate)[3] != signature:
                reason = "geometric_connectivity_changed"
            detail = {"devices": [a.name, b.name], "net": net, "junction": list(junction),
                      "source_pins": [list(p) for p in source], "wire_indices": indices}
            if reason:
                report["skipped"].append(dict(detail, reason=reason))
                continue
            detail["before"] = {str(k): out.wires[k].pts for k in indices}
            detail["after"] = {str(k): replacements[k] for k in indices}
            report["changed"].append(detail)
            out = candidate
            break
    report["n_changed"] = len(report["changed"])
    return out, report
