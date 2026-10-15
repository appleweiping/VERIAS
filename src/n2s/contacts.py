"""Contact audit of drawings from external routers (WP-F; I5 §5.4.8; plan §2.5 #20: metrics.py re-exports it).

contact_audit(sch, c=None, origin=None) -> {t_contact, pin_touch, overlap, pin_coincide, netless_wires, by_origin}.
Ported from r3/I5/fx_elk_diag.diagnose. Contacts are the geometric events that extract.py turns into connections, counted
only between DIFFERENT intended nets (each one is a short under the extraction semantics):

  t_contact     the end of a wire of net A lies on a segment of net B and the two segments are not collinear
                (counted once per wire end and touched wire);
  pin_touch     a pin of net A lies on a segment of net B (once per pin);
  overlap       collinear overlap (> 2 px) of a segment of net A and one of net B (once per segment pair). An
                end-on-segment event between collinear segments counts here, once, and never as a T-contact;
  pin_coincide  two pins of different nets at the same point.

Proper crossings (interiors cross, no end involved) are not contacts. Intended nets: a wire's `net` (case-folded);
a device pin's net from `c` (inst.dev, inst.pin_map) when given; a rail / label / port pin's `net` or label. Wires
without a net are skipped and counted in `netless_wires` (their intended net is unknown).
`origin` attributes events to a producer (e.g. the external router vs the adapter's rail stubs): a callable
origin(kind, obj) -> str with kind in {'wire', 'inst'} and obj the Wire or Inst; by default sch.meta['wire_origin']
(list of origin names per wire index) and sch.meta['inst_origin'] ({inst id: origin}) are used, else 'all'. An event
belongs to the first non-default origin of the objects involved.
"""
from __future__ import annotations

KEYS = ("t_contact", "pin_touch", "overlap", "pin_coincide", "by_origin")
TOL = 1.5          # = extract.TOL: a point within 1.5 px of a segment touches it
MIN_OVERLAP = 2.0  # px of collinear overlap that count as an overlap


def _norm(n):
    return (n or "").strip().lower()


def _on_segment(p, a, b, tol=TOL):
    (px, py), (ax, ay), (bx, by) = p, a, b
    if abs(ax - bx) <= tol:
        return abs(px - ax) <= tol and min(ay, by) - tol <= py <= max(ay, by) + tol
    if abs(ay - by) <= tol:
        return abs(py - ay) <= tol and min(ax, bx) - tol <= px <= max(ax, bx) + tol
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    qx, qy = ax + t * dx, ay + t * dy
    return (px - qx) ** 2 + (py - qy) ** 2 <= tol * tol


def _collinear(a1, b1, a2, b2, tol=TOL):
    """Both segments on one line (axis-aligned or oblique)."""
    dx, dy = b1[0] - a1[0], b1[1] - a1[1]
    n = (dx * dx + dy * dy) ** 0.5
    if n == 0:
        return False
    for p in (a2, b2):
        if abs((p[0] - a1[0]) * dy - (p[1] - a1[1]) * dx) / n > tol:
            return False
    return True


def _overlap_len(a1, b1, a2, b2):
    """Length of the common part of two collinear segments (projection on the first one's direction)."""
    dx, dy = b1[0] - a1[0], b1[1] - a1[1]
    n = (dx * dx + dy * dy) ** 0.5
    if n == 0:
        return 0.0
    ux, uy = dx / n, dy / n

    def t(p):
        return (p[0] - a1[0]) * ux + (p[1] - a1[1]) * uy
    lo2, hi2 = sorted((t(a2), t(b2)))
    return min(n, hi2) - max(0.0, lo2)


def _origin_fn(sch, origin):
    if callable(origin):
        return origin
    wo = list((sch.meta or {}).get("wire_origin") or [])
    io = dict((sch.meta or {}).get("inst_origin") or {})
    widx = {id(w): k for k, w in enumerate(sch.wires)}

    def fn(kind, obj):
        if kind == "wire":
            k = widx.get(id(obj))
            return wo[k] if k is not None and k < len(wo) else "all"
        return io.get(obj.id, "all")
    return fn


def contact_audit(sch, c=None, origin=None) -> dict:
    """Contact events between different intended nets in a drawn schematic (see the module docstring)."""
    org = _origin_fn(sch, origin)
    by = {d.name: d for d in c.devices} if c is not None else {}
    counts = {"t_contact": 0, "pin_touch": 0, "overlap": 0, "pin_coincide": 0}
    by_origin: dict = {}

    def add(kind, *origins):
        counts[kind] += 1
        o = next((x for x in origins if x and x != "all"), "all")
        by_origin.setdefault(o, {k: 0 for k in counts})[kind] += 1

    # pins with their intended nets
    pins = []          # (xy, net, origin)
    for inst in sch.insts.values():
        for role in inst.sym.pins:
            net = None
            if inst.role == "device":
                d = by.get(inst.dev)
                drole = (inst.pin_map or {}).get(role, role)
                if d is not None and drole in d.pins:
                    net = d.pins[drole]
            elif inst.role in ("gnd", "vdd", "vneg", "body", "netlabel", "port", "hport"):
                net = inst.net or inst.label
            if net:
                pins.append((inst.pin_xy(role), _norm(net), org("inst", inst)))
    wnet = [_norm(w.net) for w in sch.wires]
    worg = [org("wire", w) for w in sch.wires]
    segs = [(k, a, b) for k, w in enumerate(sch.wires) if wnet[k] for a, b in zip(w.pts, w.pts[1:])]
    netless = sum(1 for n in wnet if not n)

    # T-contacts: wire ends on non-collinear segments of another net
    for k, w in enumerate(sch.wires):
        if not wnet[k] or len(w.pts) < 2:
            continue
        for p, q in ((w.pts[0], w.pts[1]), (w.pts[-1], w.pts[-2])):      # end point and its own segment
            hit = set()
            for k2, a, b in segs:
                if k2 == k or k2 in hit or wnet[k2] == wnet[k]:
                    continue
                if _on_segment(p, a, b) and not _collinear(a, b, p, q):
                    hit.add(k2)
                    add("t_contact", worg[k], worg[k2])
    # pins on segments of another net
    for p, net, po in pins:
        for k2, a, b in segs:
            if wnet[k2] != net and _on_segment(p, a, b):
                add("pin_touch", po, worg[k2])
                break
    # collinear overlaps of different nets
    for i in range(len(segs)):
        k1, a1, b1 = segs[i]
        for j in range(i + 1, len(segs)):
            k2, a2, b2 = segs[j]
            if k1 == k2 or wnet[k1] == wnet[k2]:
                continue
            if _collinear(a1, b1, a2, b2) and _overlap_len(a1, b1, a2, b2) > MIN_OVERLAP:
                add("overlap", worg[k1], worg[k2])
    # coincident pins of different nets
    for i in range(len(pins)):
        for j in range(i + 1, len(pins)):
            (p1, n1, o1), (p2, n2, o2) = pins[i], pins[j]
            if n1 != n2 and abs(p1[0] - p2[0]) <= TOL and abs(p1[1] - p2[1]) <= TOL:
                add("pin_coincide", o1, o2)
    out = dict(counts)
    out["netless_wires"] = netless
    out["by_origin"] = by_origin
    return out


__all__ = ["KEYS", "contact_audit"]
