"""Net-name annotations: name every internal node of a drawing (round 4; user/mentor request, 2026-10-18).

Designers name the internal nodes of a schematic (REGEN, PRE_AMP, DIP, tail, ...); earlier ANCHOR drawings named only
devices, ports, rails and label nets, so an internal node drawn by wires had no visible name. `annotate_net_names`
adds the netlist name of every such node as a visible text next to one of its own wire segments.

Contract (why this cannot change what the drawing says electrically):
  * an annotation is a TEXT CELL (`Inst.role == 'annot'`, attrs `n2s_annot='net'`, `n2s_annot_net=<net>`); text cells
    have no pins, never name a net and never connect (schematic.TEXT_ROLES, binding.NONELECTRICAL_ROLES), so the
    certificate, re-netlisting, the native xschem export and designer-fidelity scoring read the same circuit;
  * only nets whose name is not visible yet are annotated: nets with a rail glyph, a port glyph, a net label or a
    hierarchy port are skipped (their name is already drawn);
  * placement never moves a device, pin, wire, junction or existing text. Candidate positions lie beside each wire
    segment of the net (horizontal: above / below at 1/2, 1/4, 3/4 of the segment; vertical: right / left), longest
    segments first, horizontal before vertical. A position is taken only if its text box (the verifier's G3 estimator:
    width = chars x 0.6 x font, height = 1.2 x font) keeps a 2 px gap to every symbol body, every device / port / rail
    text box, every other text cell, every junction dot and its own wire, keeps more than OTHER_NET_PX (7 px) from
    every wire of another net, and stays inside the drawing's bounds plus a margin. Nets without such a position are
    reported, never forced;
  * `reverify` checks every node name on the saved file (NetAnnotationMismatch / NetAnnotationDetached, errors): the
    wires within 6 px of the text must be one drawn net, and that net must be the named source net under the
    device-name-pinned correspondence;
  * the result is recorded in `sch.meta['net_annotations']` = {'placed': {net: cell id}, 'unplaced': [...],
    'skipped_named': n}.
Writers: draw.io writes the cell as an italic blue text (`drawio.to_drawio`), the SVG renderer likewise
(`render.to_svg`); readers type it back as 'annot'. Use `strip_net_annotations` to remove them again.
"""
from __future__ import annotations

from .schematic import RAIL_ROLES, TEXT_ROLES, Inst, Schematic
from .symbols import Symbol

FONT_PX = 10.0
CHAR_W = 0.6               # display.CHAR_W (G3 estimator)
LINE_H = 1.2               # display.LINE_H
GAP = 2.0                  # clearance to every obstacle (px)
MARGIN = 30.0              # allowed distance outside the drawing bounds (px)
COLOR = "#1F5FA8"          # node names: blue italic, distinct from black device text
OTHER_NET_PX = 7.0         # no wire of another net within this distance (reverify.NET_ANNOT_PX = 6 decides the net)
FRACS = (0.5, 0.25, 0.75)


def _text_size(s: str) -> tuple:
    return (len(s) * CHAR_W * FONT_PX + 2.0, LINE_H * FONT_PX)


def _inflate(b, d):
    return (b[0] - d, b[1] - d, b[2] + d, b[3] + d)


def _overlap(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _seg_dist(p, q, r) -> float:
    """Distance between the axis-aligned segment p-q and the rectangle r (0 when they meet)."""
    dx = max(r[0] - max(p[0], q[0]), min(p[0], q[0]) - r[2], 0.0)
    dy = max(r[1] - max(p[1], q[1]), min(p[1], q[1]) - r[3], 0.0)
    return (dx * dx + dy * dy) ** 0.5


def named_nets(sch: Schematic) -> set:
    """Nets that get no node name: names already visible (rail, port and net-label glyphs, hierarchy ports) and rails
    (a wire ending on a rail glyph's pin, even an unnamed ground glyph; supply/ground names). Designers never write
    a node name on a rail."""
    from .netlist import is_ground_by_name_r3 as is_ground_by_name, is_supply_by_name
    out = set()
    rail_pts = set()
    for i in sch.insts.values():
        if i.role in RAIL_ROLES or i.role in ("port", "netlabel"):
            if i.net is not None:
                out.add(i.net)
            elif i.label:
                out.add(i.label)
        if i.role in RAIL_ROLES:
            rail_pts |= {(round(x), round(y)) for x, y in (i.pin_xy(r) for r in i.sym.pins)}
    for h in (getattr(sch, "hports", None) or {}).values():
        out.add(h.net)
    for w in sch.wires:
        ends = {(round(p[0]), round(p[1])) for p in (w.pts[0], w.pts[-1])} if w.pts else set()
        if ends & rail_pts or is_ground_by_name(str(w.net)) or is_supply_by_name(str(w.net)):
            out.add(w.net)
    return out


def _obstacles(sch: Schematic) -> list:
    from .realize import _label_box
    boxes = []
    for i in sch.insts.values():
        if i.role in ("helper", "dot"):
            continue
        boxes.append(i.bbox())
        lb = _label_box(i)
        if lb is not None:
            boxes.append(lb)
    for (x, y, _n) in sch.dots.values():
        boxes.append((x - 3, y - 3, x + 3, y + 3))
    return boxes


def _candidates(seg, w, h, fracs=FRACS):
    (x1, y1), (x2, y2) = seg
    if y1 == y2:                                       # horizontal: above, then below
        for f in fracs:
            cx = x1 + f * (x2 - x1)
            yield (cx - w / 2, y1 - GAP - 1 - h, cx + w / 2, y1 - GAP - 1)
            yield (cx - w / 2, y1 + GAP + 1, cx + w / 2, y1 + GAP + 1 + h)
    else:                                              # vertical: right, then left
        for f in fracs:
            cy = y1 + f * (y2 - y1)
            yield (x1 + GAP + 1, cy - h / 2, x1 + GAP + 1 + w, cy + h / 2)
            yield (x1 - GAP - 1 - w, cy - h / 2, x1 - GAP - 1, cy + h / 2)


def annotate_net_names(sch: Schematic, nets=None, *, position_fallback=None) -> dict:
    """Add one net-name text cell per internal wired net (see module docstring). `nets` restricts the candidates
    (default: every wired net whose name is not visible yet). Optional 'thirds' retries only failures after
    the complete legacy pass, testing actual saved boxes at 1/3 and 2/3. Returns sch.meta['net_annotations']."""
    if position_fallback not in (None, "thirds"):
        raise ValueError("unknown annotation position_fallback: " + str(position_fallback))
    strip_net_annotations(sch)
    shown = named_nets(sch)
    segs_by_net: dict = {}
    for w in sch.wires:
        pts = [tuple(p) for p in w.pts]
        for p, q in zip(pts, pts[1:]):
            if p != q:
                segs_by_net.setdefault(w.net, []).append((p, q))
    todo = [n for n in segs_by_net if n not in shown and (nets is None or n in nets)]
    blocked = [_inflate(b, GAP) for b in _obstacles(sch)]
    bx0, by0, bx1, by1 = sch.bounds()
    frame = (bx0 - MARGIN, by0 - MARGIN, bx1 + MARGIN, by1 + MARGIN)
    placed, unplaced = {}, []
    # nets with the fewest free positions first would be optimal; longest-wire-first is simpler and deterministic
    todo.sort(key=lambda n: (-max(abs(p[0] - q[0]) + abs(p[1] - q[1]) for p, q in segs_by_net[n]), str(n)))
    for k, net in enumerate(todo):
        text = str(net)
        w, h = _text_size(text)
        segs = sorted(segs_by_net[net], key=lambda s: (s[0][1] != s[1][1],
                                                       -(abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1]))))
        box = None
        for seg in segs:
            for cand in _candidates(seg, w, h):
                if not (frame[0] <= cand[0] and cand[2] <= frame[2] and frame[1] <= cand[1] and cand[3] <= frame[3]):
                    continue
                if any(_overlap(cand, b) for b in blocked):
                    continue
                if any(_seg_dist(p, q, cand) < GAP for p, q in segs_by_net[net]):      # beside, never on, its wire
                    continue
                if any(_seg_dist(p, q, cand) <= OTHER_NET_PX for n2, ss in segs_by_net.items() if n2 != net
                       for p, q in ss):                                              # unambiguous (reverify rule)
                    continue
                box = cand
                break
            if box is not None:
                break
        if box is None:
            unplaced.append(text)
            continue
        cid = f"netname_{k}"
        x, y = int(round(box[0])), int(round(box[1]))
        sym = Symbol("text_annot", int(round(w)), int(round(h)), {}, [])
        sch.add(Inst(id=cid, sym=sym, x=x, y=y, role="annot", label=text,
                     attrs={"n2s_annot": "net", "n2s_annot_net": text}))
        blocked.append(_inflate((x, y, x + sym.w, y + sym.h), GAP))
        placed[text] = cid
    rec = {"placed": placed, "unplaced": unplaced, "skipped_named": len([n for n in segs_by_net if n in shown])}
    if position_fallback == "thirds":
        fallback = {"requested": "thirds", "legacy_result": {
            "placed": dict(placed), "unplaced": list(unplaced), "skipped_named": rec["skipped_named"]},
            "attempted": [], "placed": {}, "still_unplaced": [], "attempts": []}
        for k, net in enumerate(todo):
            text = str(net)
            if text not in unplaced:
                continue
            fallback["attempted"].append(text)
            w, h = _text_size(text)
            sw, sh = int(round(w)), int(round(h))
            segs = sorted(segs_by_net[net], key=lambda s: (s[0][1] != s[1][1],
                           -(abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1]))))
            chosen = None
            for seg in segs:
                horizontal = seg[0][1] == seg[1][1]
                for j, cand in enumerate(_candidates(seg, w, h, fracs=(1 / 3, 2 / 3))):
                    x, y = int(round(cand[0])), int(round(cand[1]))
                    box = (x, y, x + sw, y + sh)
                    attempt = {"net": text, "segment": seg, "fraction": (1 / 3, 2 / 3)[j // 2],
                               "side": ("above", "below")[j % 2] if horizontal else ("right", "left")[j % 2],
                               "bbox": box, "accepted": False}
                    fallback["attempts"].append(attempt)
                    if not (frame[0] <= box[0] and box[2] <= frame[2] and
                            frame[1] <= box[1] and box[3] <= frame[3]):
                        attempt["rejection"] = "frame"
                    elif any(_overlap(box, b) for b in blocked):
                        attempt["rejection"] = "obstacle"
                    elif any(_seg_dist(p, q, box) < GAP for p, q in segs_by_net[net]):
                        attempt["rejection"] = "own_wire"
                    elif any(_seg_dist(p, q, box) <= OTHER_NET_PX for n2, ss in segs_by_net.items()
                             if n2 != net for p, q in ss):
                        attempt["rejection"] = "other_wire"
                    else:
                        attempt["accepted"] = True
                        chosen = attempt
                        break
                if chosen is not None:
                    break
            if chosen is None:
                fallback["still_unplaced"].append(text)
                continue
            cid = f"netname_{k}"
            suffix = 0
            while cid in sch.insts:
                suffix += 1
                cid = f"netname_{k}_fallback_{suffix}"
            x, y, _, _ = chosen["bbox"]
            sym = Symbol("text_annot", sw, sh, {}, [])
            sch.add(Inst(id=cid, sym=sym, x=x, y=y, role="annot", label=text,
                         attrs={"n2s_annot": "net", "n2s_annot_net": text}))
            blocked.append(_inflate(chosen["bbox"], GAP))
            placed[text] = cid
            fallback["placed"][text] = {**chosen, "cell_id": cid}
        rec["unplaced"] = fallback["still_unplaced"]
        rec["position_fallback"] = fallback
    sch.meta["net_annotations"] = rec
    return rec


def is_net_annotation(inst) -> bool:
    return inst.role == "annot" and (inst.attrs or {}).get("n2s_annot") == "net"


def strip_net_annotations(sch: Schematic) -> int:
    """Remove every net-name annotation (idempotence of annotate_net_names)."""
    ids = [k for k, i in sch.insts.items() if is_net_annotation(i)]
    for k in ids:
        del sch.insts[k]
    return len(ids)


assert "annot" in TEXT_ROLES
__all__ = ["annotate_net_names", "strip_net_annotations", "is_net_annotation", "named_nets", "FONT_PX", "COLOR"]
