"""House-rule checks on a SAVED xschem drawing (round 6): the executable side of the house rules.

`review(sch_path, c, facts, plan=None)` reads the .sch (n2s.xs.read) and returns
    {'findings': [{'rule', 'severity', 'where', 'msg'}], 'metrics': {...}, 'score': float}
Severities: 'error' (the drawing is ambiguous or unreadable: overlaps, wires through bodies, collinear overlapping
wires), 'warn' (a house rule is broken), 'info'. `score` is the house cost used to compare versions of one circuit
(lower is better): 10 per error + 2 per warning + crossings + 0.05 per bend + small area/label terms.

Rules (ids match knowledge/house_rules.md):
  R1 supply above / ground below: along every current branch devices nearer the supply are drawn higher
  R2 signal flow: input ports on the left/outer edge, outputs on the right/outer edge; no port terminal inside
  R3 symmetry: each matched pair at one height, mirrored, and pairs of one differential core share one axis
  R4 stacks: a cascode device sits directly above/below the device it cascodes (same column)
  R5 mirrors: devices of a current mirror at one height, gates joined
  R6 labels: clocks/biases may be labels; nets of the forward signal path are wires
  R7 legibility: no overlapping bodies/texts, no text on wires, no wire through a body, few crossings and bends
  R7.3 compactness (info): reasonable aspect ratio and no large empty bands (round 6 called it R8)
"""
from __future__ import annotations

import math
from collections import defaultdict
from pathlib import Path

from ..xs.read import read_sch, text_box, text_items

DEVICE_TYPES = ("nmos", "pmos", "npn", "pnp", "resistor", "capacitor", "inductor", "diode", "vsource", "isource",
                "vcvs", "vccs", "cccs", "ccvs", "primitive", "subcircuit")


def _seg_box_hit(a, b, box, pad=0.0):
    (x1, y1), (x2, y2) = a, b
    bx0, by0, bx1, by1 = box[0] + pad, box[1] + pad, box[2] - pad, box[3] - pad
    if bx0 >= bx1 or by0 >= by1:
        return False
    if abs(y1 - y2) < 1e-9:
        return by0 < y1 < by1 and max(min(x1, x2), bx0) < min(max(x1, x2), bx1)
    if abs(x1 - x2) < 1e-9:
        return bx0 < x1 < bx1 and max(min(y1, y2), by0) < min(max(y1, y2), by1)
    return False


NEAR_LABEL = 150.0      # R6.6: label pieces of one net on devices closer than this should be one wire
TEXT_CLEAR = 3.0        # units of white between device text and any line (1 unit half-stroke + 2 of white)


def _seg_box_dist(a, b, box) -> float:
    """Distance between segment a-b and an axis-aligned box (0 when they meet). Both are convex, so the minimum is
    reached at an end point of the segment or a corner of the box."""
    (x1, y1), (x2, y2) = a, b
    bx0, by0, bx1, by1 = box
    t0, t1, dx, dy = 0.0, 1.0, x2 - x1, y2 - y1             # Liang-Barsky clip: does the segment enter the box?
    for p_, q_ in ((-dx, x1 - bx0), (dx, bx1 - x1), (-dy, y1 - by0), (dy, by1 - y1)):
        if abs(p_) < 1e-12:
            if q_ < 0:
                break
        else:
            r_ = q_ / p_
            if p_ < 0:
                t0 = max(t0, r_)
            else:
                t1 = min(t1, r_)
    else:
        if t0 <= t1:
            return 0.0

    def pb(px, py):
        return math.hypot(max(bx0 - px, 0.0, px - bx1), max(by0 - py, 0.0, py - by1))

    def ps(px, py):
        L2 = dx * dx + dy * dy
        t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L2))
        return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))
    return min(pb(x1, y1), pb(x2, y2), ps(bx0, by0), ps(bx1, by0), ps(bx0, by1), ps(bx1, by1))


def _box_overlap(a, b, pad=0.0):
    return a[0] + pad < b[2] - pad and b[0] + pad < a[2] - pad and a[1] + pad < b[3] - pad and b[1] + pad < a[3] - pad


def _crossings(wires):
    hs = [w for w in wires if abs(w.y1 - w.y2) < 1e-9 and abs(w.x1 - w.x2) > 1e-9]
    vs = [w for w in wires if abs(w.x1 - w.x2) < 1e-9 and abs(w.y1 - w.y2) > 1e-9]
    out = []
    for h in hs:
        x0, x1 = sorted((h.x1, h.x2))
        for v in vs:
            y0, y1 = sorted((v.y1, v.y2))
            if x0 < v.x1 < x1 and y0 < h.y1 < y1:
                out.append((v.x1, h.y1))
    return out


def _collinear_overlaps(wires):
    out = []
    by_line = defaultdict(list)
    for w in wires:
        if abs(w.y1 - w.y2) < 1e-9:
            by_line[("h", w.y1)].append(tuple(sorted((w.x1, w.x2))))
        elif abs(w.x1 - w.x2) < 1e-9:
            by_line[("v", w.x1)].append(tuple(sorted((w.y1, w.y2))))
    for k, segs in by_line.items():
        segs.sort()
        for i in range(len(segs)):
            for j in range(i + 1, len(segs)):
                if segs[j][0] >= segs[i][1]:
                    break
                ov = min(segs[i][1], segs[j][1]) - segs[j][0]
                if ov > 1e-6:
                    out.append((k, segs[i], segs[j]))
    return out


def _bends(wires):
    """Corners: points where exactly one horizontal and one vertical wire end meet (L turns)."""
    ends = defaultdict(lambda: [0, 0])
    for w in wires:
        hor = abs(w.y1 - w.y2) < 1e-9
        for p in ((w.x1, w.y1), (w.x2, w.y2)):
            ends[p][0 if hor else 1] += 1
    return sum(1 for h, v in ends.values() if h == 1 and v == 1)


def _wire_components(doc):
    """Union-find over wire segments (shared end points, T junctions) and the instance pins lying on them; returns a
    function point -> component id (a point on no wire is its own component)."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    segs = [((w.x1, w.y1), (w.x2, w.y2)) for w in doc.wires]
    pts = {p for s_ in segs for p in s_}
    for i in doc.insts:
        pts |= set(i.pins().values())
    for k, (a, b) in enumerate(segs):
        union(("w", k), a)
        union(("w", k), b)
        for p in pts:
            if p != a and p != b and _on_seg(p, a, b):
                union(("w", k), p)
    return lambda p: find(p)


def _on_seg(p, a, b):
    (px, py), (ax, ay), (bx, by) = p, a, b
    if abs(ax - bx) < 1e-9:
        return abs(px - ax) < 1e-9 and min(ay, by) <= py <= max(ay, by)
    if abs(ay - by) < 1e-9:
        return abs(py - ay) < 1e-9 and min(ax, bx) <= px <= max(ax, bx)
    return False


CHECKER_VERSION = "v3"          # round 6b: v2 = R7 once per (owner, other) pair, axis-aware R3, L1/L3/L4 checked;
                                # v3 = R2 outer contour (blocked / bay / mixed / parked), device-text clearance,
                                #      R6 label islands / needless labels, R6 forward nets driven by any channel pin;
                                #      bulk audit (_bulk_findings): bulk wire on the gate row, bulk-only net as a
                                #      wire, rail glyph on the wrong side, two ground styles, ground above supply,
                                #      repeated model token, bulk pins on one rail (info); bulk-only labels cost 0

def _bulk_only(c) -> set:
    """Bulk-only nets of the source (every pin a MOS bulk; realize.bulk_only_nets): the engine names them at each bulk
    pin (round 6b), so their labels are no R6 label cost and no needless label."""
    from n2s.realize import bulk_only_nets
    return bulk_only_nets(c)


LABEL_SYMS = ("n2s_lab",)
RAIL_SYMS = ("n2s_vdd", "n2s_gnd", "n2s_vneg")


def _owner_kind(i) -> str:
    """What a text belongs to: 'device' | 'label' | 'port' | 'rail' | 'note' | 'other'."""
    stem = Path(i.sym).stem
    if i.type in DEVICE_TYPES:
        return "device"
    if i.type in ("ipin", "opin", "iopin"):
        return "port"
    if stem.startswith(RAIL_SYMS):
        return "rail"
    if stem.startswith(LABEL_SYMS):
        return "label"
    if i.type == "annotation":
        return "note"
    return "other"


def _r(b):
    return [round(v, 1) for v in b]


def _horizontal(i) -> bool:
    """A transistor drawn with its channel horizontal (round-6b horizontal switch): d and s at one height."""
    p = i.pins()
    return "d" in p and "s" in p and abs(p["d"][1] - p["s"][1]) < 1e-6


def _vflipped(i) -> bool:
    """Is this device drawn as the vertically mirrored variant (house symbol '<sym>_fv.sym') or rotated by 180?"""
    stem = Path(i.sym).stem
    return stem.endswith("_fv") or "_fv_" in stem or i.rot == 2


PORT_HB, PORT_BAY, PORT_INSET = 12, 300, 120


def _port_contour(doc, insts, port_i, rails) -> list:
    """Round 6b (dev audit: 14 of 22 drawings had ports inside): R2 'port on the outer contour', one definition for
    the finding, the metric and the model's feedback. For every port pin glyph (rail glyphs excluded), outward = the
    side the glyph stands on relative to its pin:
      blocked (warn) - a device body or text, a rail glyph, a net label or a wire of ANOTHER net lies between the
                       glyph and the drawing's edge on that side, at the pin's height (+-12);
      bay (warn/info) - nothing blocks, but the glyph is more than 120 inset and device bodies lie further out above
                       AND below within 300 (warn: the port stands in a bay of the contour) or on one side (info);
      mixed (warn)   - the glyph is wired to a pin while its net also has net labels (port on one device, label on
                       its twin): one representation per net - labels at every pin and the pin at the edge;
      parked (info)  - a pin glyph touching no wire whose net has no label (an unconnected subckt pin).
    Returns [(kind, net, severity, message)]. Replaces the round-6b body-on-both-sides test and the exemption of
    gate-only bias/clock ports, which hid every audited case."""
    devs = [i for i in insts if i.type in DEVICE_TYPES]
    others = [i for i in insts if Path(i.sym).stem.startswith(RAIL_SYMS + LABEL_SYMS)]
    obj = []
    for i in devs + others:
        nm = ("device " if i in devs else "label " if Path(i.sym).stem.startswith(LABEL_SYMS) else "rail ") + \
            (i.name if i in devs else str(i.props.get("lab", "")))
        obj.append((nm, i.bbox(), i in devs))
        for lines, x, y, al, size, pr in text_items(i):
            obj.append(("text of " + nm, text_box(lines, x, y, al, size), False))
    W_ = doc.wires
    xs = [v for _, b, _ in obj for v in (b[0], b[2])] + [v for w in W_ for v in (w.x1, w.x2)]
    if not xs:
        return []
    X0, X1 = min(xs), max(xs)
    comp = _wire_components(doc)
    lab_n = defaultdict(int)
    for i in others:
        if Path(i.sym).stem.startswith(LABEL_SYMS):
            lab_n[str(i.props.get("lab", ""))] += 1
    out = []
    for p in port_i:
        net = str(p.props["lab"])
        if net in rails:
            continue
        pin = next(iter(p.pins().values()), (p.x, p.y))
        wired = any(_on_seg(pin, (w.x1, w.y1), (w.x2, w.y2)) for w in W_)
        if not wired and not lab_n.get(net):
            out.append(("parked", net, "info", f"port {net} touches no wire and its net has no label "
                        f"(an unconnected pin) at ({pin[0]:g},{pin[1]:g})"))
            continue
        own = comp(pin) if wired else None
        gb = p.bbox()
        allb = [gb] + [text_box(l, x, y, al, sz) for l, x, y, al, sz, _ in text_items(p)]
        bx0, bx1 = min(b[0] for b in allb), max(b[2] for b in allb)
        outward = "L" if pin[0] > (gb[0] + gb[2]) / 2 else "R"
        lo, hi = (X0 - 1, bx0 - 0.5) if outward == "L" else (bx1 + 0.5, X1 + 1)
        py = pin[1]
        hits = [nm for nm, b, _ in obj if b[2] >= lo and b[0] <= hi and b[1] <= py + PORT_HB and b[3] >= py - PORT_HB]
        for w in W_:
            if own is not None and comp((w.x1, w.y1)) == own:
                continue
            if abs(w.x1 - w.x2) < 1e-9 and lo < w.x1 < hi and min(w.y1, w.y2) <= py + PORT_HB and \
                    max(w.y1, w.y2) >= py - PORT_HB:
                hits.append(f"a wire at x={w.x1:g}")
            elif abs(w.y1 - w.y2) < 1e-9 and abs(w.y1 - py) <= PORT_HB and max(w.x1, w.x2) > lo and \
                    min(w.x1, w.x2) < hi:
                hits.append(f"a wire at y={w.y1:g}")
        side = "left" if outward == "L" else "right"
        if hits:
            out.append(("blocked", net, "warn", f"port {net} terminal is not on the outer contour: "
                        f"{', '.join(sorted(set(hits))[:4])} between it and the {side} edge; ports belong on the "
                        "outer edge (inputs left, outputs right) - or label the net and let its pin stand at the edge"))
        else:
            inset = (bx0 - X0) if outward == "L" else (X1 - bx1)
            further = [b for nm, b, isdev in obj if isdev and
                       ((outward == "L" and b[2] < bx0) or (outward == "R" and b[0] > bx1))]
            up = [b for b in further if b[3] <= py + PORT_HB and b[3] >= py - PORT_BAY]
            dn = [b for b in further if b[1] >= py - PORT_HB and b[1] <= py + PORT_BAY]
            if inset > PORT_INSET and (up or dn):
                out.append(("bay", net, "warn" if (up and dn) else "info",
                            f"port {net} sits {inset:g} inside the {side} edge in a bay of the contour (devices "
                            f"further out {'above and below' if up and dn else 'on one side'})"))
        if wired and lab_n.get(net):
            out.append(("mixed", net, "warn", f"port net {net} is drawn by a port terminal wired to one pin AND by "
                        f"{lab_n[net]} net label(s) at other pins: draw a label at every pin and the port at the edge"))
    return out


BULK_STUB = 20.0        # a bulk wire may leave its pin along the gate row this far, then it turns
GND_ABOVE_VDD = (30.0, 120.0)   # R1.4: a ground glyph pin within 30 in x and up to 120 above a supply glyph pin


def _bulk_findings(doc, insts, c, facts, rails) -> list:
    """Round 6b (bulk audit): bulk and rail clutter on the saved drawing, as (rule, severity, where, msg, kind):
      R7 bulk_on_gate_row     a wire leaving a drawn bulk pin runs more than BULK_STUB along its gate row, away from
                              the gate: it continues the gate line through the transistor (house rule R7.4)
      R6 bulk_only_wire       a net whose every pin is a MOS bulk is drawn as a wire, not named at its pins (R7.4)
      R1 rail_glyph_side      a rail glyph serving one device pin stands on the wrong side of it: ground above /
                              supply below the pin (R1.5)
      R7 ground_styles        unnamed node-0 grounds beside ground glyphs of another net (R7.5); info when the source
                              itself uses node 0 on a drawn pin
      R1 ground_above_supply  a ground glyph directly above a supply glyph in one column: back-to-back rails between
                              rows, a ground-terminated device over a supply-terminated one (R1.4)
      R7 model_repeated       a polarity's only model written on >= 3 devices while the legend states it (R7.5)
      R7 bulk_pins_drawn      (info) >= 3 MOS of one polarity drawn with a bulk pin although every bulk of that
                              polarity is one rail"""
    from n2s.railspec import implicit_pin
    from n2s.realize import bulk_only_nets
    out = []
    mos = [i for i in insts if i.type in ("nmos", "pmos")]
    # ---- bulk wire along the gate row
    hseg = defaultdict(list)
    for w in doc.wires:
        if abs(w.y1 - w.y2) < 1e-9 and abs(w.x1 - w.x2) > 1e-9:
            hseg[w.y1].append(tuple(sorted((w.x1, w.x2))))
    for i in mos:
        p = i.pins()
        if "b" not in p or "g" not in p or abs(p["b"][1] - p["g"][1]) > 1e-6 or _horizontal(i):
            continue
        d = 1 if p["b"][0] > p["g"][0] else -1
        cur, grown = p["b"][0], True
        while grown:
            grown = False
            for a, b in hseg.get(p["b"][1], ()):
                if (d > 0 and abs(a - cur) < 1e-6 and b > cur) or (d < 0 and abs(b - cur) < 1e-6 and a < cur):
                    cur, grown = (b if d > 0 else a), True
        run = abs(cur - p["b"][0])
        if run > BULK_STUB:
            out.append(("R7", "warn", [i.name], f"the bulk wire of {i.name} runs {run:g} along its gate line (the gate "
                        "line seems to continue through the transistor); leave the bulk pin by a short stub and turn",
                        "bulk_on_gate_row"))
    # ---- bulk-only nets drawn as wires (a net drawn by rail glyphs is a rail, whatever the facts call it)
    glyphs = []
    for i in insts:
        stem = Path(i.sym).stem
        if stem.startswith(RAIL_SYMS):
            pt = next(iter(i.pins().values()), (i.x, i.y))
            glyphs.append(("vdd" if stem.startswith("n2s_vdd") else "gnd", str(i.props.get("lab", "")), pt, i.name))
    drawn_rails = {lab for _, lab, _, _ in glyphs}
    labs = {str(i.props.get("lab")) for i in insts if Path(i.sym).stem.startswith(LABEL_SYMS)}
    for n in sorted(bulk_only_nets(c) - labs - drawn_rails):
        out.append(("R6", "warn", [n], f"net {n} only ties bulks but is drawn as a wire between the devices; name it "
                    "at each bulk pin", "bulk_only_wire"))
    # ---- rail glyphs: wrong side, two ground styles, ground above supply
    if glyphs:
        comp = _wire_components(doc)
        served = defaultdict(list)
        for i in insts:
            if i.type in DEVICE_TYPES:
                for pt in i.pins().values():
                    served[comp(pt)].append((pt, i.name))
        for kind, lab, (x, y), nm in glyphs:
            pins_ = served.get(comp((x, y)), [])
            if len(pins_) == 1:
                (px, py), dn = pins_[0]
                if (kind == "gnd" and py > y + 1e-6) or (kind == "vdd" and py < y - 1e-6):
                    out.append(("R1", "warn", [dn], f"the {lab or 'ground'} glyph at ({x:g},{y:g}) stands "
                                f"{'above' if kind == 'gnd' else 'below'} the pin of {dn} it serves ({px:g},{py:g}); "
                                f"{'ground' if kind == 'gnd' else 'a supply'} belongs on the "
                                f"{'lower' if kind == 'gnd' else 'upper'} side", "rail_glyph_side"))
        gn = defaultdict(int)
        for kind, lab, _, _ in glyphs:
            if kind == "gnd":
                gn[lab] += 1
        if "0" in gn and len(gn) >= 2:
            real0 = any(n == "0" and not implicit_pin(d, r, getattr(c, "interface", None))
                        for d in c.devices for r, n in d.pins.items())
            out.append(("R7", "info" if real0 else "warn", ["0"], f"{gn['0']} unnamed ground glyph(s) (node 0) beside "
                        f"named grounds {sorted(k for k in gn if k != '0')}: two ground styles", "ground_styles"))
        dx_max, dy_max = GND_ABOVE_VDD
        for k1, l1, (x1, y1), n1 in glyphs:
            if k1 != "gnd":
                continue
            for k2, l2, (x2, y2), n2 in glyphs:
                if k2 == "vdd" and abs(x1 - x2) <= dx_max and 0 < y2 - y1 <= dy_max:
                    out.append(("R1", "warn", [], f"ground {l1 or '0'} at ({x1:g},{y1:g}) stands directly above supply "
                                f"{l2} at ({x2:g},{y2:g}): a ground-terminated device sits over a supply-terminated "
                                "one in this column; give the supply-side device its own column or a higher row",
                                "ground_above_supply"))
    # ---- the model name repeated on devices / bulk pins drawn although every bulk is one rail
    models = defaultdict(set)
    for d in c.devices:
        models[d.kind].add(str(getattr(d.model, "text", d.model) or ""))
    rep = defaultdict(list)
    for i in insts:
        m = str(i.props.get("model", "") or "")
        if i.type in ("nmos", "pmos", "npn", "pnp") and m and models.get(i.type) == {m} and any(
                k.startswith("n2s_t") and str(v).split()[:1] == [m] for k, v in i.props.items()):
            rep[m].append(i.name)
    for m, names in sorted(rep.items()):
        if len(names) >= 3:
            out.append(("R7", "warn", names[:6], f"the model name {m} is written on {len(names)} devices although it "
                        "is the only model of its kind (the legend states it once)", "model_repeated"))
    for k in ("nmos", "pmos"):
        bulks = {d.pins.get("b") for d in c.devices if d.kind == k}
        drawn = [i.name for i in mos if i.type == k and "b" in i.pins()]
        if len(drawn) >= 3 and len(bulks) == 1 and next(iter(bulks)) in drawn_rails | set(rails):
            out.append(("R7", "info", drawn[:6], f"{len(drawn)} {k} are drawn with a bulk pin to "
                        f"{next(iter(bulks))}, the bulk of every {k}", "bulk_pins_drawn"))
    return out


def review(sch_path, c, facts: dict, plan=None, engine_info=None) -> dict:
    return review_doc(read_sch(sch_path), c, facts, plan, engine_info)


def review_doc(doc, c, facts: dict, plan=None, engine_info=None) -> dict:
    """House review of a parsed drawing (n2s.xs.read.SDoc): the saved file (via `review`) or an in-memory candidate.
    `engine_info` (the engine's record of how the version was drawn, e.g. {'rung': ...}) enables the L3 check."""
    from .evaluate import drawn_names
    devnames = {d.name.lower(): d for d in c.devices}
    insts = doc.insts
    spelled = drawn_names(c)                            # 'M.xi11.Mxm0' / 'Mxm44_1_' as written -> IR names
    dev_i = {spelled.get(i.name.lower(), i.name.lower()): i for i in insts
             if spelled.get(i.name.lower(), i.name.lower()) in devnames and i.type in DEVICE_TYPES}
    F = []

    def add(rule, sev, where, msg, **extra):
        F.append({"rule": rule, "severity": sev, "where": sorted(set(where)) if where else [], "msg": msg, **extra})

    # ---------------------------------------------------------------- geometry basics
    body = {}
    for n, i in dev_i.items():
        x0, y0, x1, y1 = i.bbox()
        body[n] = (x0, y0, x1, y1)
    centers = {n: ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for n, b in body.items()}
    # R7: overlapping bodies
    names = sorted(body)
    for a in range(len(names)):
        for b in range(a + 1, len(names)):
            if _box_overlap(body[names[a]], body[names[b]], pad=3):
                add("R7", "error", [names[a], names[b]], f"device symbols {names[a]} and {names[b]} overlap")
    # R7: wire through a device body (a wire crossing the body interior, not ending on the device's pin)
    for w in doc.wires:
        for n, bx in body.items():
            if _seg_box_hit((w.x1, w.y1), (w.x2, w.y2), bx, pad=4):
                add("R7", "error", [n], f"a wire ({w.x1:g},{w.y1:g})-({w.x2:g},{w.y2:g}) runs through the body of {n}")
    # R7: collinear overlapping wires (ambiguous connectivity)
    for k, s1, s2 in _collinear_overlaps(doc.wires):
        add("R7", "error", [], f"two wires overlap on the same line ({k[0]} at {k[1]:g}: {s1} and {s2})")
    # R7: texts -- one finding per (text owner, other object), however many text records the owner has (round 6b:
    # a 4-line device text used to count up to 4 times against one neighbour)
    texts = []
    for i in insts:
        kind = _owner_kind(i)
        for lines, x, y, al, size, pr in text_items(i):
            texts.append((i.name, kind, text_box(lines, x, y, al, size), " ".join(l for l in lines if l.strip())))
    seen_tt, seen_tw, seen_ts = set(), {}, set()
    for k in range(len(texts)):
        for m in range(k + 1, len(texts)):
            (na, ka, ba, ta), (nb, kb, bb, tb) = texts[k], texts[m]
            key = tuple(sorted((na, nb)))
            if na != nb and key not in seen_tt and _box_overlap(ba, bb, pad=1):
                seen_tt.add(key)
                add("R7", "warn", [na, nb], f"text '{ta[:30]}' of {na} overlaps text '{tb[:30]}' of {nb}",
                    kind=f"{ka}_text_on_{kb}_text", boxes=[_r(ba), _r(bb)])
    for nm, kind, bx, tx in texts:
        hits = [w for w in doc.wires if _seg_box_hit((w.x1, w.y1), (w.x2, w.y2), bx, pad=1.5)]
        if hits and nm not in seen_tw:
            seen_tw[nm] = len(F)
            add("R7", "warn", [nm], f"text '{tx[:30]}' of {nm} lies on {len(hits)} wire(s)",
                kind=f"{kind}_text_on_wire", boxes=[_r(bx)],
                wires=[[w.x1, w.y1, w.x2, w.y2] for w in hits[:4]])
        for n, b in body.items():
            if n != nm.lower() and (nm, n) not in seen_ts and _box_overlap(bx, b, pad=2):
                seen_ts.add((nm, n))
                add("R7", "warn", [nm, n], f"text '{tx[:30]}' of {nm} overlaps the symbol of {n}",
                    kind=f"{kind}_text_on_symbol", boxes=[_r(bx), _r(b)])
    # round 6b (checker v3; dev audit: parameter text touching the drain/source lead, names against a wire jog, cell
    # pin names printed on their stubs): device text keeps TEXT_CLEAR units of white from every wire and from the
    # lines of every symbol, its own included (the test above shrinks the box and skips the owner's symbol)
    seg_cache = {}
    for nm, kind, bx, tx in texts:
        if kind != "device" or nm in seen_tw:
            continue
        near = None
        for w in doc.wires:
            d = _seg_box_dist((w.x1, w.y1), (w.x2, w.y2), bx)
            if d < TEXT_CLEAR:
                near = (d, "a wire", [w.x1, w.y1, w.x2, w.y2])
                break
        if near is None:
            for i in insts:
                if not i.sd or not _box_overlap(i.bbox(), (bx[0] - TEXT_CLEAR, bx[1] - TEXT_CLEAR, bx[2] + TEXT_CLEAR,
                                                            bx[3] + TEXT_CLEAR)):
                    continue
                if id(i) not in seg_cache:
                    segs = [(i.t((x1, y1)), i.t((x2, y2))) for x1, y1, x2, y2, _ in i.sd.lines]
                    for pts, _ in i.sd.polys:
                        segs += [(i.t(a), i.t(b)) for a, b in zip(pts, pts[1:] + pts[:1])]
                    seg_cache[id(i)] = segs
                for a, b in seg_cache[id(i)]:
                    d = _seg_box_dist(a, b, bx)
                    if d < TEXT_CLEAR:
                        near = (d, "the symbol lines of " + (i.name or "?"), [a[0], a[1], b[0], b[1]])
                        break
                if near is not None:
                    break
        if near is not None:
            seen_tw[nm] = len(F)
            add("R7", "warn", [nm], f"text '{tx[:30]}' of {nm} touches {near[1]} ({near[0]:.1f} units; keep "
                f"{TEXT_CLEAR:g})", kind="device_text_clearance", boxes=[_r(bx)], wires=[near[2]])
    X = _crossings(doc.wires)
    if X:
        add("R7", "info", [], f"{len(X)} wire crossing(s) at " + ", ".join(f"({x:g},{y:g})" for x, y in X[:6]))

    # ---------------------------------------------------------------- R1 current branches top -> bottom
    bad_r1 = set()
    kinds_by = {d.name.lower(): d for d in c.devices}

    def physical(br):
        """A real current branch enters each transistor at the terminal nearer the supply: NMOS drain -> source, PMOS
        source -> drain, NPN collector -> emitter, PNP emitter -> collector (round-6b review: paths that go down one
        half, through a shared node and up the other half are not branches and raised false R1 warnings)."""
        nets = br.get("nets") or []
        for k, dn in enumerate(br["devices"]):
            d = kinds_by.get(dn.lower())
            if d is None or k + 1 >= len(nets):
                continue
            want = {"nmos": ("d", "s"), "pmos": ("s", "d"), "npn": ("c", "e"), "pnp": ("e", "c")}.get(d.kind)
            if want and (d.pins.get(want[0]) != nets[k] or d.pins.get(want[1]) != nets[k + 1]):
                if d.pins.get("d") != d.pins.get("s"):
                    return False
        return True
    for br in facts.get("current_branches", [])[:40]:
        if not physical(br):
            continue
        ys = [centers[d.lower()][1] for d in br["devices"] if d.lower() in centers]
        for a, b in zip(ys, ys[1:]):
            if b < a - 1:
                bad_r1.add(tuple(br["devices"]))
                break
    for br in sorted(bad_r1)[:6]:
        add("R1", "warn", list(br), "current branch not drawn top (supply) to bottom (ground): " + " -> ".join(br))

    # ---------------------------------------------------------------- R2 ports on the outer edge, flow L -> R
    # port terminals (rail glyphs that are also subckt pins - n2s_vdd_pin.sym ... - are rails, drawn at each pin)
    port_i = [i for i in insts if i.type in ("ipin", "opin", "iopin") and i.props.get("lab")
              and not Path(i.sym).stem.startswith(RAIL_SYMS)]
    rails = set(facts.get("supply", [])) | set(facts.get("ground", []))
    port_issues = _port_contour(doc, insts, port_i, rails) if body else []
    for kind, net, sev, msg in port_issues:
        add("R2", sev, [net], msg, kind=kind)
    roles = (facts.get("hints") or {}).get("port_roles_by_name", {})
    pdir = dict(roles)
    if plan is not None:
        pdir.update({k: {"in": "in", "out": "out"}.get(v, v) for k, v in getattr(plan, "port_dirs", {}).items()})
    pin = {p.props["lab"]: p.x for p in port_i}
    ins = [pin[n] for n, r in pdir.items() if r == "in" and n in pin]
    outs = [pin[n] for n, r in pdir.items() if r == "out" and n in pin]
    if ins and outs and len(ins) == 1 and len(outs) == 1 and ins[0] > outs[0]:
        add("R2", "warn", [], "the input port is right of the output port: signal should flow left to right")

    # ---------------------------------------------------------------- R3 symmetry
    pairs = []
    hints = facts.get("hints") or {}
    for p in hints.get("symmetric_pairs", []) + [x[:2] for x in hints.get("differential_pairs", [])] + \
            hints.get("cross_coupled", []):
        pairs.append(tuple(sorted(x.lower() for x in p[:2])))
    if plan is not None:
        # round 6b: a pairing the plan states supersedes a recognizer hint that pairs one of its devices differently
        # (house rule L5: hints are guesses; SC filters: switch pairs sharing a node are not differential pairs)
        planned = [tuple(sorted(x.lower() for x in p)) for p in plan.pairs]
        partner = {}
        for a, b in planned:
            partner.setdefault(a, set()).add(b)
            partner.setdefault(b, set()).add(a)
        pairs = [p for p in pairs if not ((p[0] in partner and p[1] not in partner[p[0]]) or
                                          (p[1] in partner and p[0] not in partner[p[1]]))]
        pairs += planned
    pairs = sorted(set(p for p in pairs if p[0] in dev_i and p[1] in dev_i and p[0] != p[1]))
    def chan_or_center(n):
        """x of a transistor's channel line (drain/source or collector/emitter pins; the same for both gate sides),
        the body centre for anything else"""
        i = dev_i[n]
        if i.type in ("nmos", "pmos", "npn", "pnp") and not _horizontal(i):
            pins = i.pins()
            for r in ("d", "s", "c", "e"):
                if r in pins:
                    return pins[r][0]
        return centers[n][0]
    axes, haxes = [], []
    for a, b in pairs:
        ia, ib = dev_i[a], dev_i[b]
        ca, cb = (chan_or_center(a), centers[a][1]), (chan_or_center(b), centers[b][1])
        trans = ia.type in ("nmos", "pmos", "npn", "pnp")
        if abs(ca[1] - cb[1]) <= 1:                     # mirrored about a vertical axis
            if ia.flip == ib.flip and trans:
                add("R3", "warn", [a, b], f"matched pair {a}/{b} not drawn as mirror images (both face the same way)")
            axes.append(((ca[0] + cb[0]) / 2, a, b))
        elif abs(ca[0] - cb[0]) <= 1:                   # mirrored about a horizontal axis (round 6b: SC filter halves)
            # alignment only: the engine turns a transistor upside down by its terminal order ('up'), not by a
            # mirrored symbol, so the drawing does not show which way it faces (round-6b review: every stacked pair
            # was flagged)
            haxes.append(((ca[1] + cb[1]) / 2, a, b))
        else:
            add("R3", "warn", [a, b], f"matched pair {a}/{b} neither at the same height nor in the same column "
                f"(dx={cb[0] - ca[0]:g}, dy={cb[1] - ca[1]:g})")
    nets_of = {d.name.lower(): set(d.pins.values()) - rails for d in c.devices}
    for group, coord in ((axes, "x"), (haxes, "y")):
        # pairs that share nets belong to one core: their axes should coincide
        for k in range(len(group)):
            for m in range(k + 1, len(group)):
                xa, a1, a2 = group[k]
                xb, b1, b2 = group[m]
                linked = (nets_of.get(a1, set()) | nets_of.get(a2, set())) & (nets_of.get(b1, set()) | nets_of.get(b2, set()))
                if linked and abs(xa - xb) > 5:
                    add("R3", "warn", [a1, a2, b1, b2], f"pairs {a1}/{a2} and {b1}/{b2} share nets but their symmetry "
                        f"axes differ ({coord}={xa:g} vs {xb:g}): one differential core should have one axis")

    # ---------------------------------------------------------------- R4 cascode stacks
    def chan_x(n):
        pins = dev_i[n].pins()
        for r in ("d", "s", "c", "e", "p", "n"):
            if r in pins:
                return pins[r][0]
        return centers[n][0]
    for lo, up in hints.get("cascodes(lower,upper)", []):
        lo, up = lo.lower(), up.lower()
        if lo in body and up in body:
            dx = abs(chan_x(lo) - chan_x(up))
            if dx > 25:
                add("R4", "warn", [lo, up], f"cascode {up} is not drawn directly above/below {lo} (dx={dx:g})")
    # ---------------------------------------------------------------- R5 mirrors
    for m in hints.get("current_mirrors", []):
        ds = [d.lower() for d in m["devices"] if d.lower() in centers]
        ys = {round(centers[d][1]) for d in ds}
        if len(ds) >= 2 and len(ys) > 1:
            add("R5", "warn", ds, f"current mirror {', '.join(ds)} not at one height")
    for r_, s_, w_, m_, k_ in _bulk_findings(doc, insts, c, facts, rails): add(r_, s_, w_, m_, kind=k_)  # 6b bulks
    # ---------------------------------------------------------------- R6 labels on the forward path
    comp = _wire_components(doc)
    lab_pts = defaultdict(list)
    for i in insts:
        if i.type == "label" and i.props.get("lab") and i.sym.startswith("n2s_lab"):
            pt = next(iter(i.pins().values()), (i.x, i.y))
            lab_pts[i.props["lab"]].append(comp(pt))
    # a net is CONNECTED BY LABELS when its labels sit on two or more separate wire components; labels that all hang
    # on one wired component only name the node (junction / node-name tags) and are not counted
    lab_nets = {n: len(cs) for n, cs in lab_pts.items() if len(set(cs)) >= 2}
    drive = facts.get("drives_gates_of", {})
    fwd_nets = set()
    by = {d.name: d for d in c.devices}
    for a, tgts in drive.items():
        d = by.get(a)
        if d is None:
            continue
        gate_r = ("g", "b") if d.kind in ("nmos", "pmos", "npn", "pnp") else ()
        for r, n in d.pins.items():         # round 6b: every channel pin (passives, cells), not only d / c
            if r in gate_r or r in ("s", "e", "bulk"):
                continue
            if n and n not in rails and any(by[t].pins.get("g") == n or by[t].pins.get("b") == n for t in tgts if t in by):
                fwd_nets.add(n)
    clkish = {n for n, r in roles.items() if r in ("clk", "bias")}
    for n, k in lab_nets.items():
        if n in fwd_nets and n not in clkish:
            add("R6", "warn", [n], f"forward signal net {n} is drawn with {k} name label(s); draw it as a wire")
    # round 6b (dev audit: label islands, labels on adjacent pins): R6.5 a device connected ONLY by labels (no wire to
    # another device or a port) is an island; R6.6 two label pieces of one net on the same device or on devices
    # less than NEAR_LABEL apart should be one short wire. Clocks are exempt (R6.1: a label at every pin).
    from n2s.recognize import classify_port
    members = defaultdict(lambda: {"dev": set(), "lab": set(), "port": False})
    for i in insts:
        stem = Path(i.sym).stem
        for pt in i.pins().values():
            m = members[comp(pt)]
            if i.type in DEVICE_TYPES:
                m["dev"].add(i.name)
            elif i.type == "label" and stem.startswith(LABEL_SYMS):
                m["lab"].add(str(i.props.get("lab")))
            elif i.type in ("ipin", "opin", "iopin") and not stem.startswith(RAIL_SYMS):
                m["port"] = True
    clocks = {n for n in lab_pts if roles.get(n) == "clk" or classify_port(n) == "clk"}
    for i in insts:
        if i.type not in DEVICE_TYPES:
            continue
        cs = {comp(pt) for pt in i.pins().values()}
        labs = set().union(*(members[x]["lab"] for x in cs)) - clocks
        if labs and not any(members[x]["dev"] - {i.name} for x in cs) and not any(members[x]["port"] for x in cs):
            add("R6", "warn", [i.name], f"{i.name} is an island: connected only by name labels "
                f"({', '.join(sorted(labs)[:3])}); wire it to its neighbours", kind="label_island")
    pieces = defaultdict(list)
    for x, m in members.items():
        for n in m["lab"]:
            pieces[n].append(m["dev"])
    boxes = {i.name: i.bbox() for i in insts if i.type in DEVICE_TYPES}

    def gap(a, b):
        return max(0.0, max(a[0], b[0]) - min(a[2], b[2])) + max(0.0, max(a[1], b[1]) - min(a[3], b[3]))
    for n, ps in sorted(pieces.items()):
        if n in clocks or n in rails or len(ps) < 2 or n in _bulk_only(c):     # (bulk ties are named at each pin)
            continue
        hit = None
        for a in range(len(ps)):
            for b in range(a + 1, len(ps)):
                same = ps[a] & ps[b]
                g = 0.0 if same else min((gap(boxes[x], boxes[y]) for x in ps[a] for y in ps[b]
                                          if x in boxes and y in boxes), default=1e9)
                if g <= NEAR_LABEL:
                    hit = (sorted(ps[a] | ps[b])[:4], g)
                    break
            if hit:
                break
        if hit:
            add("R6", "warn", [n], f"net {n} has labels on neighbouring pins ({', '.join(hit[0])}, {hit[1]:g} apart): "
                "draw a short wire there and keep a label only for the far connection", kind="needless_label")

    # ---------------------------------------------------------------- L1 port terminal on a gate bar
    gate_comp = defaultdict(set)
    for n, i in dev_i.items():
        for r, pt in i.pins().items():
            if r in ("g", "b") and i.type in ("nmos", "pmos", "npn", "pnp"):
                gate_comp[comp(pt)].add(n)
    for p in port_i:
        pt = next(iter(p.pins().values()), (p.x, p.y))
        for w in doc.wires:
            a, b = (w.x1, w.y1), (w.x2, w.y2)
            if abs(w.y1 - w.y2) < 1e-9 and pt != a and pt != b and _on_seg(pt, a, b) and \
                    len(gate_comp.get(comp(pt), ())) >= 2:
                add("L1", "warn", [p.props["lab"]], f"port {p.props['lab']} terminal sits on the gate bar joining "
                    f"{', '.join(sorted(gate_comp[comp(pt)])[:4])}; attach it at the end of the bar")
                break
    # ---------------------------------------------------------------- L3 all-label fallback
    ei = engine_info or {}
    rung = ei.get("rung")
    fb = ei.get("fallback")
    if fb is None:                                  # plan path encodes the all-label fallback as rung >= 100
        fb = isinstance(rung, (int, float)) and rung >= 100
    if fb:
        nets_ = ", ".join(ei.get("route_failed") or [])
        add("L3", "warn", [], "the engine could not route this arrangement and fell back to drawing every signal net "
            "as labels" + (f" (the router could not complete: {nets_})" if nets_ else "") + "; give the plan more "
            "room where those nets run (an empty column or row), move their devices closer, or label those nets")
    # ---------------------------------------------------------------- L4 series stacks kept vertical
    ch_deg = defaultdict(int)
    for d in c.devices:
        for r in {"nmos": ("d", "s"), "pmos": ("d", "s"), "npn": ("c", "e"), "pnp": ("c", "e")}.get(d.kind, ()):
            if r in d.pins:
                ch_deg[d.pins[r]] += 1
    kind_of = {d.name.lower(): d.kind for d in c.devices}
    cas = {tuple(sorted((lo.lower(), up.lower()))) for lo, up in hints.get("cascodes(lower,upper)", [])}
    seen_l4 = set()
    for br in facts.get("current_branches", [])[:40]:
        devs, nets = [d.lower() for d in br["devices"]], br["nets"]
        for k in range(len(devs) - 1):
            a, b, mid = devs[k], devs[k + 1], nets[k + 1] if k + 1 < len(nets) else None
            key = tuple(sorted((a, b)))
            if key in seen_l4 or key in cas or a not in body or b not in body or mid is None:
                continue
            if kind_of.get(a) not in ("nmos", "pmos", "npn", "pnp") or kind_of.get(b) not in ("nmos", "pmos", "npn", "pnp"):
                continue
            if _horizontal(dev_i[a]) or _horizontal(dev_i[b]):
                continue
            if ch_deg.get(mid, 0) != 2 or mid in rails:
                continue
            dx = abs(chan_x(a) - chan_x(b))
            if dx > 25:
                seen_l4.add(key)
                add("L4", "warn", [a, b], f"series stack {a}-{b} (net {mid}) is split over two columns (dx={dx:g}); "
                    "keep the stack vertical")

    # ---------------------------------------------------------------- R8 compactness and metrics
    allx, ally = [], []
    for w in doc.wires:
        allx += [w.x1, w.x2]
        ally += [w.y1, w.y2]
    for b in body.values():
        allx += [b[0], b[2]]
        ally += [b[1], b[3]]
    W = (max(allx) - min(allx)) if allx else 0
    H = (max(ally) - min(ally)) if ally else 0
    aspect = (max(W, H) / max(1.0, min(W, H))) if W and H else 1.0
    # compactness is house rule R7.3 (the house rules' R8 is blocks and abstraction; round 6 reported it as 'R8')
    if aspect > 3.2:
        add("R7", "info", [], f"(R7.3/R8.5) drawing aspect ratio {aspect:.1f}:1 is unusually elongated")
    area_per_dev = (W * H) / max(1, len(body))
    if area_per_dev > 60000:
        add("R7", "info", [], f"(R7.3) sparse drawing: {area_per_dev / 1000:.0f}k units^2 per device")
    wl = sum(abs(w.x2 - w.x1) + abs(w.y2 - w.y1) for w in doc.wires)
    bends = _bends(doc.wires)
    n_err = sum(f["severity"] == "error" for f in F)
    n_warn = sum(f["severity"] == "warn" for f in F)
    r7k = defaultdict(int)
    for f in F:
        if f["rule"] == "R7" and f["severity"] == "warn":
            r7k[f.get("kind", "other")] += 1
    # round 6b: one definition of 'port on the outer contour' for the finding and the metric, for every port
    edge_miss = sorted({net for kind, net, sev, _ in port_issues if kind in ("blocked", "bay") and sev == "warn"})
    fill = sum((b[2] - b[0]) * (b[3] - b[1]) for b in body.values()) / max(1.0, W * H)
    metrics = {"n_devices": len(body), "errors": n_err, "warnings": n_warn, "crossings": len(X), "bends": bends,
               "wirelength": round(wl), "width": round(W), "height": round(H), "aspect": round(aspect, 2),
               "labels": sum(lab_nets.values()), "label_nets": sorted(lab_nets), "wires": len(doc.wires),
               "area_per_device": round(area_per_dev), "fill": round(fill, 4), "port_edge_miss": sorted(edge_miss),
               "r7_kinds": dict(sorted(r7k.items())), "checker": CHECKER_VERSION,
               "by_rule": {r: sum(f["rule"] == r and f["severity"] != "info" for f in F)
                           for r in ("R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "L1", "L3", "L4")}}
    # round 6b: sparseness costs (R8): 0.3 per 10k units^2 per device above 30k (a dense hand drawing is ~20-30k);
    # round 6 had only a 1e-6 tie-breaker, so a drawing twice as sparse scored the same
    score = 10 * n_err + 2 * n_warn + len(X) + 0.05 * bends + \
        0.3 * sum(k for n, k in lab_nets.items() if n not in _bulk_only(c)) + \
        0.3 * max(0.0, area_per_dev / 10000 - 3)
    metrics["score"] = round(score, 3)
    return {"findings": F, "metrics": metrics, "score": round(score, 3)}


def findings_text(rep: dict, limit: int = 40) -> str:
    F = sorted(rep["findings"], key=lambda f: ({"error": 0, "warn": 1, "info": 2}[f["severity"]], f["rule"]))
    m = rep["metrics"]
    L = [f"house-rule score {rep['score']} (lower is better): {m['errors']} errors, {m['warnings']} warnings, "
         f"{m['crossings']} crossings, {m['bends']} bends, {m['labels']} net labels, size {m['width']}x{m['height']}"]
    for f in F[:limit]:
        L.append(f"- [{f['severity']}] {f['rule']}: {f['msg']}")
    if len(F) > limit:
        L.append(f"- ... {len(F) - limit} more")
    return "\n".join(L)


__all__ = ["review", "review_doc", "findings_text", "CHECKER_VERSION"]
