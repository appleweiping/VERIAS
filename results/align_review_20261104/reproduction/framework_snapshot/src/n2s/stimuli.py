"""Drawing-level editor for orthogonal calibration stimuli (WP-L; I4 §4.4, §4.10).

  label_net(sch, c, net)                 delete the net's wire tree and junction dots; one net label per pin at the C1
                                         label position (stub along the pin's escape direction, the same placement rule
                                         as realize.py's label nets); nothing else moves
  bridge_crossings(sch, c, net, gap=12)  every wire crossing `net` is cut +-gap px around the crossing and closed by a
                                         same-name label pair at the two cut ends; `net` keeps its exact geometry and
                                         ends with 0 crossings
  net_crossings(sch, net)                proper crossings of one net's wires with other nets' wires (not at a dot)

The editor never re-places or re-routes. Every output is re-read from its draw.io text and must stay exact
(graph.equivalent(c, extract(read_drawio(to_drawio(out))), 'strict'); later the schema-3 'verified'), may not add a
symbol overlap or a wire through a symbol, and its new label boxes may not touch another net's wire or any symbol;
otherwise StimulusError is raised and the item is rejected (counted, never repaired by hand).
Edited wires keep their net in Wire.net; label stubs are tagged '<net>@<k>' (the router's label-stub key), so the
traced net's own wire tree is empty after label_net.
"""
from __future__ import annotations

import copy
import math

from .schematic import Inst, Schematic, Wire

G = 10                     # routing grid (route.G)
TOL = 1.5


class StimulusError(ValueError):
    """The requested edit is not geometrically feasible or does not keep the drawing exact: reject the item."""


# ----------------------------------------------------------------------------------------------------- helpers
def _base(n) -> str:
    n = n or ""
    for sep in ("#", "@", "!"):
        n = n.split(sep)[0]
    return n


def _same(a, b) -> bool:
    return _base(a).strip().lower() == _base(b).strip().lower()


def _segments(sch: Schematic):
    out = []
    for k, w in enumerate(sch.wires):
        for j, (a, b) in enumerate(zip(w.pts, w.pts[1:])):
            if a != b:
                out.append((k, j, w.net, a, b))
    return out


def _cross(a, b, c, d):
    """Point where segments ab and cd cross strictly inside both, else None (same rule as metrics._proper_cross)."""
    def orient(p, q, r):
        v = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        return 0 if abs(v) < 1e-9 else (1 if v > 0 else -1)
    o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d), orient(c, d, a), orient(c, d, b)
    if o1 * o2 < 0 and o3 * o4 < 0:
        den = (a[0] - b[0]) * (c[1] - d[1]) - (a[1] - b[1]) * (c[0] - d[0])
        t = ((a[0] - c[0]) * (c[1] - d[1]) - (a[1] - c[1]) * (c[0] - d[0])) / den
        return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
    return None


def _crossings(sch: Schematic, net: str):
    """[(point, crosser wire index, crosser segment index)] for proper crossings of `net` with other nets' wires."""
    segs = _segments(sch)
    dots = [(x, y) for (x, y, _) in sch.dots.values()]
    mine = [s for s in segs if _same(s[2], net)]
    others = [s for s in segs if not _same(s[2], net)]
    out = []
    for m in mine:
        for o in others:
            if o[0] == m[0]:
                continue
            p = _cross(m[3], m[4], o[3], o[4])
            if p is not None and not any(abs(p[0] - q[0]) < 2 and abs(p[1] - q[1]) < 2 for q in dots):
                out.append((p, o[0], o[1]))
    return out


def net_crossings(sch: Schematic, net: str) -> int:
    """Proper crossings of `net`'s wires (label stubs included) with other nets' wires, not at a junction dot."""
    return len(_crossings(sch, net))


def _on_segment(p, a, b, tol=TOL):
    (px, py), (ax, ay), (bx, by) = p, a, b
    if abs(ax - bx) <= tol:
        return abs(px - ax) <= tol and min(ay, by) - tol <= py <= max(ay, by) + tol
    if abs(ay - by) <= tol:
        return abs(py - ay) <= tol and min(ax, bx) - tol <= px <= max(ax, bx) + tol
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return (px - ax - t * dx) ** 2 + (py - ay - t * dy) ** 2 <= tol * tol


def _box_hits_seg(box, a, b) -> bool:
    x0, y0, x1, y1 = box
    if abs(a[1] - b[1]) < 1e-6:
        lo, hi = sorted((a[0], b[0]))
        return y0 < a[1] < y1 and lo < x1 and hi > x0
    if abs(a[0] - b[0]) < 1e-6:
        lo, hi = sorted((a[1], b[1]))
        return x0 < a[0] < x1 and lo < y1 and hi > y0
    for t in [i / 20 for i in range(21)]:
        px, py = a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])
        if x0 < px < x1 and y0 < py < y1:
            return True
    return False


def _box_hits_box(a, b, margin=0.0) -> bool:
    return min(a[2], b[2]) - max(a[0], b[0]) > margin and min(a[3], b[3]) - max(a[1], b[1]) > margin


def _label_bbox(inst: Inst):
    return inst.bbox()


def _hygiene(sch: Schematic):
    """(symbol overlaps, wires through symbols) with the rules of metrics.readability."""
    from .metrics import readability
    r = readability(sch)
    return r["symbol_overlaps"], r["wire_through_symbol"]


def _exact(c, sch: Schematic) -> bool:
    from .drawio import read_drawio, to_drawio
    from .extract import extract
    from .graph import equivalent
    return equivalent(c, extract(read_drawio(to_drawio(sch)))[0], "strict")


def _check(c, before: Schematic, after: Schematic, new_labels, own_net=None):
    if not _exact(c, after):
        raise StimulusError("edited drawing is not exact (strict) any more")
    ob, wb = _hygiene(before)
    oa, wa = _hygiene(after)
    if oa > ob or wa > wb:
        raise StimulusError(f"edit adds symbol overlaps ({ob}->{oa}) or wires through symbols ({wb}->{wa})")
    bodies = [i for i in after.insts.values() if i.role in ("device", "gnd", "vdd", "port")]
    for lab in new_labels:
        box = _label_bbox(lab)
        for i in bodies:
            if _box_hits_box(box, i.bbox(), margin=0.5):
                raise StimulusError(f"label {lab.label} overlaps symbol {i.id}")
        for k, w in enumerate(after.wires):
            if _same(w.net, lab.label):
                continue
            for a, b in zip(w.pts, w.pts[1:]):
                if _box_hits_seg(box, a, b):
                    raise StimulusError(f"label {lab.label} box touches a wire of {w.net}")


def _blocked_and_reserved(sch: Schematic, c, net: str, reserve_pins: bool = False):
    """Grid cells a new label (and its stub) must avoid: symbol bodies, text boxes, existing labels and every remaining
    wire; with reserve_pins also the exit cells of other nets' pins (realize.avoid(net); redundant in a fully routed
    drawing, where those cells already hold the pins' wires)."""
    from .realize import _block_box, _block_inst, _escape, _label_box
    from .route import DIRS
    blocked = set()
    for inst in sch.insts.values():
        _block_inst(inst, blocked)
        lb = _label_box(inst)
        if lb:
            _block_box(lb, blocked)
    for w in sch.wires:
        for a, b in zip(w.pts, w.pts[1:]):
            n = max(1, int(round(max(abs(b[0] - a[0]), abs(b[1] - a[1])) / G)))
            for s in range(n + 1):
                x = a[0] + (b[0] - a[0]) * s / n
                y = a[1] + (b[1] - a[1]) * s / n
                blocked.add((int(round(x)) // G, int(round(y)) // G))
    if not reserve_pins:
        return blocked
    by = {d.name: d for d in c.devices}
    for inst in sch.insts.values():
        if inst.role != "device" or inst.dev not in by:
            continue
        d = by[inst.dev]
        for srole, drole in inst.pin_map.items():
            if d.pins.get(drole) == net:
                continue
            p = inst.pin_xy(srole)
            ex, ey = DIRS[_escape(inst, srole)]
            cell = (int(p[0]) // G, int(p[1]) // G)
            for k in (1, 2):
                blocked.add((cell[0] + ex * k, cell[1] + ey * k))
    return blocked


# ----------------------------------------------------------------------------------------------------- label_net
def _device_positions(sch: Schematic):
    return {i.dev: (i.x, i.y, i.flipH, i.flipV) for i in sch.insts.values() if i.role == "device"}


def _strip_net(sch: Schematic, net: str) -> Schematic:
    """Copy of `sch` without `net`'s wires (tree and label stubs), its junction dots, its net labels and its port
    terminal (as in the C1 drawing, where a net drawn as labels gets no port symbol: the labels carry the name)."""
    out = copy.deepcopy(sch)
    removed = [w for w in out.wires if _same(w.net, net)]
    out.wires = [w for w in out.wires if not _same(w.net, net)]
    for did, (x, y, dn) in list(out.dots.items()):
        on_removed = any(_on_segment((x, y), a, b) for w in removed for a, b in zip(w.pts, w.pts[1:]))
        on_kept = any(_on_segment((x, y), a, b) for w in out.wires for a, b in zip(w.pts, w.pts[1:]))
        if (dn is not None and _same(dn, net)) or (on_removed and not on_kept):
            del out.dots[did]
    for iid in [i.id for i in out.insts.values() if i.role in ("netlabel", "port") and _same(i.label or i.net, net)]:
        del out.insts[iid]
    return out


def _label_net_like(sch: Schematic, out: Schematic, c, net: str, like: Schematic) -> Schematic:
    """label_net with the labels and stubs of `net` copied from the C1 drawing `like` (same placement required)."""
    if _device_positions(like) != _device_positions(sch):
        raise StimulusError("the reference drawing has a different placement")
    labs = [i for i in like.insts.values() if i.role == "netlabel" and _same(i.label, net)]
    if len(labs) < 2:
        raise StimulusError(f"net {net!r} is not drawn as labels in the reference drawing")
    new = []
    for k, i in enumerate(sorted(labs, key=lambda x: x.id)):
        lab = copy.deepcopy(i)
        lab.id = f"lnl{k}_{lab.id}"
        while lab.id in out.insts:
            lab.id += "_"
        out.add(lab)
        new.append(lab)
    for k, w in enumerate(x for x in like.wires if _same(x.net, net)):
        out.wires.append(Wire(net=f"{_base(w.net)}@{k}", pts=list(w.pts)))
    if net_crossings(out, net):
        raise StimulusError("a copied label stub crosses another wire")
    _check(c, sch, out, new)
    out.meta = dict(out.meta)
    out.meta.setdefault("edits", []).append({"op": "label_net", "net": net, "labels": [i.id for i in new],
                                            "positions": "like"})
    return out


def label_net(sch: Schematic, c, net: str, like: Schematic | None = None) -> Schematic:
    """`net`'s wire tree, junction dots and old name labels removed; one net label per device pin on the net. With
    `like` (the C1 drawing of the same placement) the labels and stubs are copied from it ("at the C1 label
    position"); otherwise they are placed as realize.py places label-net labels (stub along the pin's escape
    direction, text continuing the stub, positions free of symbols, text and other wires). Port symbols stay and
    connect by name. Raises StimulusError if a pin has no free label position, a copied stub would cross or touch
    another wire, or the result is not exact."""
    from .netlist import is_ground, is_supply
    from .realize import _cell, _escape, _place_label
    from .route import Terminal
    if is_ground(net) or is_supply(net):
        raise StimulusError("rails are drawn with rail symbols, not labels")
    out = _strip_net(sch, net)
    if like is not None:
        return _label_net_like(sch, out, c, net, like)
    blocked = _blocked_and_reserved(out, c, net)
    by = {d.name: d for d in c.devices}
    terms = []
    for inst in sorted(out.insts.values(), key=lambda i: i.id):
        if inst.role != "device" or inst.dev not in by:
            continue
        d = by[inst.dev]
        for srole, drole in inst.pin_map.items():
            if d.pins.get(drole) == net:
                p = inst.pin_xy(srole)
                terms.append((p, Terminal(net, _cell(p), _escape(inst, srole), ("pin", inst.id, srole))))
    if not terms:
        raise StimulusError(f"net {net!r} has no device pin in the drawing")
    new = []
    for k, (p, t) in enumerate(terms):
        lab = _place_label(out, t, net, blocked, blocked)
        if lab is None:
            raise StimulusError(f"no free label position for {t.owner[1]}.{t.owner[2]} on {net}")
        new.append(lab)
        b = tuple(lab.pin_xy("t"))
        a = (p[0], p[1])
        if a != b:
            pts = [a, b] if (a[0] == b[0] or a[1] == b[1]) else [a, (a[0], b[1]) if t.escape in "UD" else (b[0], a[1]), b]
            out.wires.append(Wire(net=f"{net}@{k}", pts=pts))
    _check(c, sch, out, new)
    out.meta = dict(out.meta)
    out.meta.setdefault("edits", []).append({"op": "label_net", "net": net, "labels": [i.id for i in new]})
    return out


# ----------------------------------------------------------------------------------------------------- bridges
def _label_variants(end, away):
    """Label boxes for a bridge end: the label pin sits on the cut end; the text lies over the crosser's own wire
    (direction `away` from the gap), above/below a horizontal wire or beside a vertical one."""
    ux, uy = away
    if abs(uy) < 1e-9:                          # horizontal crosser: text along the wire, above then below
        return [(ux < 0, False), (ux < 0, True)]
    return [(False, uy > 0), (True, uy > 0)]     # vertical crosser: text right then left of the wire, away from the gap


def _make_label(sch, net, end, flipH, flipV, k):
    from .realize import _netlabel_symbol
    sym = _netlabel_symbol(net)
    x0 = end[0] - sym.w if flipH else end[0]
    y0 = end[1] if flipV else end[1] - sym.h
    return Inst(id=f"brg{k}", sym=sym, x=x0, y=y0, flipH=flipH, flipV=flipV, role="netlabel", net=net, label=net)


def bridge_crossings(sch: Schematic, c, net: str, gap: int = 12) -> Schematic:
    """Every wire crossing `net` is cut +-gap px around the crossing (straight cuts inside one crosser segment; no
    junction dot, pin or wire end inside the cut) and the two cut ends get a same-name label pair; `net`'s own
    geometry is untouched and it ends with 0 crossings. Raises StimulusError when a crossing cannot be bridged or the
    result is not exact."""
    out = copy.deepcopy(sch)
    bodies = [i for i in out.insts.values() if i.role in ("device", "gnd", "vdd", "port")]
    new = []
    k = max([int(i.id[3:]) for i in out.insts.values() if i.id.startswith("brg") and i.id[3:].isdigit()] + [0])
    for _ in range(200):
        xs = _crossings(out, net)
        if not xs:
            break
        p, wi, sj = xs[0]
        w = out.wires[wi]
        cname = _base(w.net)
        if not cname:
            raise StimulusError("crossing wire carries no net name")
        a, b = w.pts[sj], w.pts[sj + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        ta = math.hypot(p[0] - a[0], p[1] - a[1])
        done = False
        for g in sorted({gap, 10, 8}, reverse=True):
            if ta < g + 1 or L - ta < g + 1:
                continue
            c1 = (p[0] - g * u[0], p[1] - g * u[1])
            c2 = (p[0] + g * u[0], p[1] + g * u[1])
            if not _cut_is_clean(out, wi, c1, c2, p):
                continue
            labs = _bridge_labels(out, cname, c1, c2, u, wi, bodies, k)
            if labs is None:
                continue
            k += 2
            pts1 = list(w.pts[:sj + 1]) + [c1]
            pts2 = [c2] + list(w.pts[sj + 1:])
            out.wires[wi] = Wire(net=w.net, pts=pts1, a=w.a, b=None)
            out.wires.append(Wire(net=w.net, pts=pts2, a=None, b=w.b))
            for lab in labs:
                out.add(lab)
                new.append(lab)
            done = True
            break
        if not done:
            raise StimulusError(f"crossing of {net} with {cname} at {p} cannot be bridged with a straight cut")
    if _crossings(out, net):
        raise StimulusError("crossings left after bridging")
    _check(c, sch, out, new)
    out.meta = dict(out.meta)
    out.meta.setdefault("edits", []).append({"op": "bridge_crossings", "net": net, "labels": [i.id for i in new]})
    return out


def _cut_is_clean(sch, wi, c1, c2, p) -> bool:
    """No junction dot, symbol pin, other wire end or other wire touches the removed piece c1-c2 (except the traced
    net crossing at p); the cut ends lie on no other wire."""
    def inside(q):
        return _on_segment(q, c1, c2) and not (abs(q[0] - p[0]) < 2 and abs(q[1] - p[1]) < 2)
    for (x, y, _) in sch.dots.values():
        if _on_segment((x, y), c1, c2):
            return False
    for inst in sch.insts.values():
        for r in inst.sym.pins:
            if inside(inst.pin_xy(r)):
                return False
    for k, w in enumerate(sch.wires):
        if k == wi:
            continue
        for q in (w.pts[0], w.pts[-1]):
            if inside(q):
                return False
        for a, b in zip(w.pts, w.pts[1:]):
            if _on_segment(c1, a, b) or _on_segment(c2, a, b):
                return False
    return True


def _bridge_labels(sch, cname, c1, c2, u, wi, bodies, k):
    texts = [i.bbox() for i in sch.insts.values() if i.role == "netlabel"]
    from .realize import _label_box
    texts += [b for b in (_label_box(i) for i in sch.insts.values()) if b]
    labs = []
    for n, (end, away) in enumerate(((c1, (-u[0], -u[1])), (c2, u))):
        ok = None
        for flipH, flipV in _label_variants(end, away):
            lab = _make_label(sch, cname, end, flipH, flipV, k + 1 + n)
            box = lab.bbox()
            if any(_box_hits_box(box, i.bbox(), margin=0.5) for i in bodies):
                continue
            if any(_box_hits_box(box, t, margin=0.5) for t in texts + [x.bbox() for x in labs]):
                continue
            hit = False
            for kk, w in enumerate(sch.wires):
                if _same(w.net, cname):
                    continue
                if any(_box_hits_seg(box, a, b) for a, b in zip(w.pts, w.pts[1:])):
                    hit = True
                    break
            if hit:
                continue
            ok = lab
            break
        if ok is None:
            return None
        labs.append(ok)
    return labs


def edit_summary(before: Schematic, after: Schematic, net: str) -> dict:
    """Geometry hashes used by the factorial cells: the traced net's wire geometry and its label positions."""
    import hashlib

    def h(x):
        return hashlib.sha1(repr(x).encode()).hexdigest()[:16]
    segs = sorted((tuple(a), tuple(b)) for w in after.wires if _same(w.net, net) and "@" not in (w.net or "")
                  for a, b in zip(w.pts, w.pts[1:]))
    labs = sorted((round(i.pin_xy("t")[0], 1), round(i.pin_xy("t")[1], 1)) for i in after.insts.values()
                  if i.role == "netlabel" and _same(i.label, net))
    pos = sorted((i.dev, i.x, i.y, i.flipH, i.flipV) for i in after.insts.values() if i.role == "device")
    return {"n1_path_hash": h(segs), "n1_label_hash": h(labs), "placement_hash": h(pos),
            "crossings": net_crossings(after, net), "label_hops": max(0, len(labs) - 1)}


__all__ = ["StimulusError", "label_net", "bridge_crossings", "net_crossings", "edit_summary"]
