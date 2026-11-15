"""House-rule checks on a SAVED xschem drawing (round 6): the executable side of the house rules.

`review(sch_path, c, facts, plan=None)` reads the .sch (n2s.xs.read) and returns
    {'findings': [{'rule', 'severity', 'where', 'msg'}], 'metrics': {...}, 'score': float}
Severities: 'error' (the drawing is ambiguous or unreadable: overlaps, wires through bodies, collinear overlapping
wires), 'warn' (a house rule is broken), 'info'. `score` is the house cost used to compare versions of one circuit
(lower is better; checker v3 - CHECKER_VERSION - scores are not comparable with v2 ones):
    10 per error + 2 per warning
    + routing cost (_routing_findings, info findings with a `cost`): RT_CROSS per crossing, RT_JOG per jog, RT_JGAP
      per close junction pair, RT_XNODE per crossing beside a node, RT_BEYOND per wire piece beyond the rails,
      RT_DETOUR per unit of excess wire, RT_TAP per asymmetric port tap of a mirrored pair
    + 0.05 per bend + 0.3 per net label (labels of bulk-only nets excluded: metric 'bulk_labels')
    + 0.05 per 10k units^2 of area per device + 0.3 per 10k above 30k + (aspect - ASPECT_MAX) above ASPECT_MAX.

Rules (ids match knowledge/house_rules.md):
  R1 supply above / ground below: along every current branch devices nearer the supply are drawn higher
  R2 signal flow: input ports on the left/outer edge, outputs on the right/outer edge; no port terminal inside
  R3 symmetry: each matched pair at one height, mirrored, and pairs of one differential core share one axis; the
     single device of a core (tail, common-mode device) on that axis
  R4 stacks: a cascode device sits directly above/below the device it cascodes (same column)
  R5 mirrors: devices of a current mirror at one height, gates joined
  R6 labels: clocks/biases may be labels; nets of the forward signal path are wires
  R7 legibility: no overlapping bodies/texts, no text on wires, no wire through a body, few crossings and bends
  R7.3 compactness: an aspect ratio above ASPECT_MAX and a large empty region are warnings (the aspect also costs
     continuously); a sparse drawing is info (round 6 called it R8)
  L1 / L3 / L4 lessons: no port terminal on a gate bar, no all-label fallback, series stacks kept vertical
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


ASPECT_MAX = 2.5        # house rule R8.5
EMPTY_MIN = (320.0, 280.0)   # R7.3: an empty region at least two slot pitches in both directions ...
EMPTY_FRAC = 0.10            # ... and at least this share of the sheet
NEAR_LABEL = 150.0      # R6.6: label pieces of one net on devices closer than this should be one wire
TEXT_CLEAR = 3.0        # units of white between device text and any line (1 unit half-stroke + 2 of white)
TEXT_TOL = 0.05         # ... less the 0.1 write resolution of text positions (round-6b review: 2.98 is 3)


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


def _largest_empty(boxes, cell=20.0, margin=10.0, min_wh=(0.0, 0.0)):
    """(x, y, w, h) of the largest axis-aligned empty rectangle among the boxes that is at least `min_wh` wide and
    high (occupancy grid at `cell`, each box grown by `margin`; histogram method, which visits every maximal empty
    rectangle, so the size test inside the search finds a qualifying quadrant that a larger thin band would hide -
    round-6b review); None when none qualifies."""
    X0, Y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    X1, Y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
    nx, ny = int((X1 - X0) // cell) + 1, int((Y1 - Y0) // cell) + 1
    if nx * ny > 400000:                    # a pathological extent: skip
        return None
    occ = [bytearray(nx) for _ in range(ny)]
    for b in boxes:
        cx0, cx1 = max(0, int((b[0] - margin - X0) // cell)), min(nx - 1, int((b[2] + margin - X0) // cell))
        cy0, cy1 = max(0, int((b[1] - margin - Y0) // cell)), min(ny - 1, int((b[3] + margin - Y0) // cell))
        for cy in range(cy0, cy1 + 1):
            occ[cy][cx0:cx1 + 1] = b"\x01" * (cx1 - cx0 + 1)
    h = [0] * nx
    best = (0, None)
    for y in range(ny):
        row = occ[y]
        for x in range(nx):
            h[x] = 0 if row[x] else h[x] + 1
        st = []
        for x in range(nx + 1):
            cur = h[x] if x < nx else 0
            start = x
            while st and st[-1][1] >= cur:
                s0, hh = st.pop()
                if hh * cell >= min_wh[1] and (x - s0) * cell >= min_wh[0] and hh * (x - s0) > best[0]:
                    best = (hh * (x - s0), (s0, y - hh + 1, x - 1, y))
                start = s0
            st.append((start, cur))
    if best[1] is None:
        return None
    s0, ys, xe, ye = best[1]
    return (X0 + s0 * cell, Y0 + ys * cell, (xe - s0 + 1) * cell, (ye - ys + 1) * cell)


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


CHECKER_VERSION = "v4"          # round 6b v3: beyond-rails weight 4; earlier: v2 = R7 once per (owner, other) pair, axis-aware R3, L1/L3/L4 checked;
                                # v3 = R2 outer contour (blocked / bay / mixed / parked), device-text clearance,
                                #      R6 label islands / needless labels, R6 forward nets driven by any channel pin,
                                #      R7.3 extent of everything visible, empty region, aspect > 2.5 (warn + cost),
                                #      R7 routing findings (_routing_findings: named crossings / expected latch X,
                                #      jogs, junction spacing, crossings beside a node, wires beyond the rails,
                                #      detour cost, port tap symmetry), R6 diode-connected bias lines are not
                                #      forward nets, R3 stacked halves may be mirrored OR translated
                                #      bulk audit (_bulk_findings): bulk wire on the gate row, bulk-only net as a
                                #      wire, rail glyph on the wrong side, two ground styles, ground above supply,
                                #      repeated model token, bulk pins on one rail (info); bulk-only labels cost 0
                                #      round-6b review (kept 'v3'; rescore a baseline with this code before
                                #      comparing): beyond_rails counts only device / port pins out there and frames
                                #      the rails by the glyphs AND the device bodies (a pin on the frame is there);
                                #      hung net labels are no detour terminals; wired pieces are named by labels /
                                #      ports / rails, else the net all device pins agree on (MOS d/s either way);
                                #      text clearance tolerates the 0.1 write resolution (TEXT_TOL); the empty region
                                #      is the largest one of at least EMPTY_MIN; one clock predicate with the engine
                                #      (recognize.clock_like: nets driving switch gates only); 'labels' = charged
                                #      labels, 'bulk_labels' = bulk-only ties; R3 off_axis (tail off its pair's axis)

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


SWITCH_SYMS = ("nmos_sw3", "nmos_sw4", "pmos_sw3", "pmos_sw4", "sw_n3_h", "sw_n4_h", "sw_p3_h", "sw_p4_h")


def _switch_sym(i) -> bool:
    """Is this transistor drawn with a switch glyph (house symbol n2s_<switch>[_fv][__t<k>].sym; extract.SYM_KIND)?"""
    stem = Path(i.sym).stem
    stem = stem[4:] if stem.startswith("n2s_") else stem
    return any(stem == s or stem.startswith((s + "_fv", s + "__")) for s in SWITCH_SYMS)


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
      floating (warn) - round 6b v4: a pin glyph touching no wire whose net has labels (joined only by name).
    Round 6b v4 (blind audit on test2): 'blocked' and 'mixed' are information for a port wired to its pin.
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
        if not wired:
            # round 6b v4 (blind audit: readers object to "floating" port pins joined only by a name label): a port
            # that stands alone and reaches its net only through labels is a warning wherever it stands
            out.append(("floating", net, "warn", f"port {net} stands alone and reaches its net only through a name "
                        "label: wire it to its pin (on a straight run to the edge, else beside the pin)"))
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
            # round 6b v4: a port WIRED to its pin is drawn the way readers prefer even when another net's wire passes
            # between it and the edge (information only; v3 warned and pushed ports to stand alone at the edge)
            out.append(("blocked", net, "info", f"port {net} terminal is not on the outer contour: "
                        f"{', '.join(sorted(set(hits))[:4])} between it and the {side} edge; it is wired to its pin "
                        "(an edge position on a straight run reads best when one is free)"))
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
            out.append(("mixed", net, "info", f"port net {net} is drawn by a port terminal wired to one pin and by "
                        f"{lab_n[net]} net label(s) at other pins"))
    return out


# round 6b (checker v3, house rule R7.2): routing findings and their score weights. Crossings keep +1 each (the round-6
# term, now one named finding per crossing); the cross-coupled X of R3.4 is kind 'crossing_expected' at the same +1.
# round 6b v3 (blind audit: readers object to nets looped around the drawing far more than to a crossing): a wire
# piece beyond the rails costs 4 (v2: 1)
RT_CROSS, RT_JOG, RT_JGAP, RT_XNODE, RT_BEYOND, RT_DETOUR, RT_TAP = 1.0, 0.5, 1.0, 1.0, 4.0, 0.002, 0.5
RT_JOG_MAX = 30.0         # a segment this short between two corners is a jog (U / Z bump)
RT_JGAP_MAX = 20.0        # two junctions of one net this close on one straight wire read as one blob
RT_XNODE_MAX = 20.0       # a crossing this close to a junction dot of either wire reads as a connection
RT_XBEND_MAX = 10.0       # ... or this close to a bend of either wire
RT_DETOUR_REPORT = 60.0   # a wire this much longer than its pins need is reported by name (all excess is costed)
RT_TAP_TOL = 5.0          # port terminals of a mirrored pair's nets at different heights (more than this)


def _routing_findings(doc, insts, X=None, c=None, dev_i=None, facts=None, plan=None):
    """Round 6b routing quality of a saved drawing (dev audit: crossings without names, U/Z bumps on port wires, two
    junction dots one cell apart, crossings beside a dot, loops over the supply symbols, detours, asymmetric output
    taps). Returns (findings, score_delta, metrics). Every finding is rule R7, severity 'info' (the warning count
    keeps its meaning), with a `kind` and the `cost` it adds to the house score:
      crossing / crossing_expected  one per crossing, naming both nets (+1 each, as round 6); expected = the two nets
                                    are the drains (= gates) of a cross-coupled pair (house rule R3.4, the latch X)
      jog                    a straight run of <= 30 between two corners (+0.5)
      junction_spacing       two junctions of one net <= 20 apart on one straight wire (+1)
      crossing_at_junction   a crossing within 20 of a junction (10 of a bend) of either wire, along that wire (+1)
      beyond_rails           a wire entirely above the highest supply glyph / below the lowest ground glyph while no
                             pin of its net is out there (+1 per net piece)
      detour                 per wired piece: wire length minus the rectilinear MST of its pins (0.002 per unit;
                             reported by name above 60)
      tap_asymmetry          the two nets on one role of a matched pair drawn mirrored (d/s/c/e) are both ports and
                             their terminals stand at different heights (+0.5)"""
    from itertools import combinations
    X = _crossings(doc.wires) if X is None else X
    F = []
    stat = defaultdict(float)

    def add(kind, cost, where, msg, **extra):
        F.append({"rule": "R7", "severity": "info", "where": sorted(set(where)) if where else [], "msg": msg,
                  "kind": kind, "cost": round(cost, 3), **extra})
        stat[kind] += 1
        stat["cost"] += cost
    segs = [((w.x1, w.y1), (w.x2, w.y2), w) for w in doc.wires if (w.x1, w.y1) != (w.x2, w.y2)]
    comp = _wire_components(doc)
    # ---- net name of each wired piece (round-6b review: saved files carry no wire labels, and a switch drawn with
    # its channel reversed put the ground rail's name on net62): the wire's own label (in-memory house objects), else
    # a net label / port / rail glyph on it, else the one net all its device pins agree on - a MOS d or s pin may
    # carry either channel net (the engine reverses a channel by its pin map) - else the most frequent net of its
    # unambiguous pins
    net_of = {}
    for a, b, w in segs:
        lab = (getattr(w, "props", None) or {}).get("lab")
        if lab:
            net_of.setdefault(comp(a), str(lab))
    wired = {comp(a) for a, _b, _w in segs}
    named = defaultdict(set)
    for i in insts:
        lab = i.props.get("lab")
        if lab and (Path(i.sym).stem.startswith(LABEL_SYMS + RAIL_SYMS) or i.type in ("ipin", "opin", "iopin")):
            for pt in i.pins().values():
                if comp(pt) in wired:
                    named[comp(pt)].add(str(lab))
    devs = {d.name.lower(): d for d in (c.devices if c is not None else [])}
    cand = defaultdict(list)
    for n, i in (dev_i or {}).items():
        d = devs.get(n)
        for r, pt in i.pins().items():
            if d is not None and d.pins.get(r):
                both = d.kind in ("nmos", "pmos") and r in ("d", "s")
                cand[comp(pt)].append({d.pins.get("d"), d.pins.get("s")} - {None} if both else {d.pins[r]})
    for k in set(named) | set(cand):
        if k in net_of:
            continue
        if named.get(k):
            net_of[k] = min(named[k])
            continue
        sets = cand[k]
        common = set.intersection(*sets)
        if len(common) == 1:
            net_of[k] = next(iter(common))
            continue
        fixed = defaultdict(int)
        for s_ in sets:
            if len(s_) == 1:
                fixed[next(iter(s_))] += 1
        pool = fixed or {n_: 0 for n_ in (common or set.union(*sets))}
        net_of[k] = min(pool, key=lambda n_: (-pool[n_], n_))

    def name(p):
        return net_of.get(comp(p), "?")
    # ---- lines, end points, corners, junctions
    ends = defaultdict(lambda: [0, 0])
    Hl, Vl = defaultdict(list), defaultdict(list)          # y -> [(x0, x1)], x -> [(y0, y1)]
    for a, b, w in segs:
        hor = abs(a[1] - b[1]) < 1e-9
        if not hor and abs(a[0] - b[0]) > 1e-9:
            continue
        for p in (a, b):
            ends[p][0 if hor else 1] += 1
        if hor:
            Hl[a[1]].append((min(a[0], b[0]), max(a[0], b[0])))
        else:
            Vl[a[0]].append((min(a[1], b[1]), max(a[1], b[1])))

    def through(p):
        return sum(1 for x0, x1 in Hl.get(p[1], ()) if x0 < p[0] < x1) + \
            sum(1 for y0, y1 in Vl.get(p[0], ()) if y0 < p[1] < y1)

    def on_wire(p):
        return any(x0 <= p[0] <= x1 for x0, x1 in Hl.get(p[1], ())) or \
            any(y0 <= p[1] <= y1 for y0, y1 in Vl.get(p[0], ()))
    pins = [(i, p) for i in insts if i.type != "annotation" for p in i.pins().values()]
    pinpts = {p for _, p in pins}
    thr = {p: through(p) for p in ends}
    corners = {p for p, e in ends.items() if e == [1, 1] and not thr[p] and p not in pinpts}
    juncs = {p for p, e in ends.items() if e[0] + e[1] + 2 * thr[p] >= 3}
    # ---- crossings, named
    xc = set()
    for d in (c.devices if c is not None else []):
        if d.kind not in ("nmos", "pmos", "npn", "pnp"):
            continue
        dr, gr = ("d", "g") if d.kind in ("nmos", "pmos") else ("c", "b")
        for e in (c.devices if c is not None else []):
            if e is d or e.kind != d.kind:
                continue
            if d.pins.get(gr) == e.pins.get(dr) and e.pins.get(gr) == d.pins.get(dr) and d.pins.get(dr) != e.pins.get(dr):
                xc.add(frozenset((d.pins.get(dr), e.pins.get(dr))))
    hs = [(a, b) for a, b, _ in segs if abs(a[1] - b[1]) < 1e-9]
    vs = [(a, b) for a, b, _ in segs if abs(a[0] - b[0]) < 1e-9]
    nodes = corners | juncs
    nodes_h, nodes_v = defaultdict(list), defaultdict(list)
    for p in nodes:
        nodes_h[p[1]].append(p)
        nodes_v[p[0]].append(p)
    for (x, y) in X:
        h = next((s for s in hs if abs(s[0][1] - y) < 1e-9 and min(s[0][0], s[1][0]) < x < max(s[0][0], s[1][0])), None)
        v = next((s for s in vs if abs(s[0][0] - x) < 1e-9 and min(s[0][1], s[1][1]) < y < max(s[0][1], s[1][1])), None)
        hn, vn = (name(h[0]) if h else "?"), (name(v[0]) if v else "?")
        exp = frozenset((hn, vn)) in xc
        add("crossing_expected" if exp else "crossing", RT_CROSS, [hn, vn],
            f"{hn} crosses {vn} at ({x:g},{y:g})" + (" (the cross-coupled X of R3.4, expected)" if exp else ""),
            at=[x, y])
        near = []

        def close(p, dd):
            return 0 < dd <= (RT_XNODE_MAX if p in juncs else RT_XBEND_MAX)
        if h:
            near += [(p, hn) for p in nodes_h.get(y, ()) if close(p, abs(p[0] - x)) and comp(p) == comp(h[0])]
        if v:
            near += [(p, vn) for p in nodes_v.get(x, ()) if close(p, abs(p[1] - y)) and comp(p) == comp(v[0])]
        if near:
            p, n = min(near, key=lambda t: abs(t[0][0] - x) + abs(t[0][1] - y))
            what = "junction" if p in juncs else "bend"
            add("crossing_at_junction", RT_XNODE, [hn, vn], f"the crossing of {hn} and {vn} at ({x:g},{y:g}) is "
                f"{abs(p[0] - x) + abs(p[1] - y):g} from a {what} of {n} at ({p[0]:g},{p[1]:g}): it reads as a "
                "connection; cross farther from the node", at=[x, y])
    # ---- jogs: maximal straight runs (touching collinear pieces merged) of <= RT_JOG_MAX between two corners
    for axis, lines in (("h", Hl), ("v", Vl)):
        for k, iv in lines.items():
            run = None
            for lo, hi in sorted(iv) + [(None, None)]:
                if run is not None and (lo is None or lo > run[1] + 1e-9):
                    p, q = ((run[0], k), (run[1], k)) if axis == "h" else ((k, run[0]), (k, run[1]))
                    if run[1] - run[0] <= RT_JOG_MAX and p in corners and q in corners:
                        add("jog", RT_JOG, [name(p)], f"{name(p)} has a {run[1] - run[0]:g}-unit jog between the bends at "
                            f"({p[0]:g},{p[1]:g}) and ({q[0]:g},{q[1]:g}): straighten it (a terminal or tap level with "
                            "the lead it joins)", at=[p[0], p[1], q[0], q[1]])
                    run = None
                if lo is None:
                    break
                run = [lo, hi] if run is None else [run[0], max(run[1], hi)]
    # ---- junction spacing
    for p, q in combinations(sorted(juncs), 2):
        if comp(p) != comp(q) or not (abs(p[0] - q[0]) < 1e-9 or abs(p[1] - q[1]) < 1e-9):
            continue
        dd = abs(p[0] - q[0]) + abs(p[1] - q[1])
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if 0 < dd <= RT_JGAP_MAX and on_wire(mid):
            add("junction_spacing", RT_JGAP, [name(p)], f"two junctions of {name(p)} only {dd:g} apart at "
                f"({p[0]:g},{p[1]:g}) and ({q[0]:g},{q[1]:g}): they read as one blob; join the branch farther away",
                at=[p[0], p[1], q[0], q[1]])
    # ---- pins per wired piece; wires beyond the rails; detours
    cpins = defaultdict(list)
    for i, p in pins:
        if on_wire(p):
            cpins[comp(p)].append((i, p))
    clen = defaultdict(float)
    cseg = defaultdict(list)
    for a, b, _w in segs:
        clen[comp(a)] += abs(a[0] - b[0]) + abs(a[1] - b[1])
        cseg[comp(a)].append((a, b))
    stems = [(Path(i.sym).stem, i) for i in insts]
    tops = [i.bbox()[1] for st, i in stems if st.startswith("n2s_vdd")]
    bots = [i.bbox()[3] for st, i in stems if st.startswith(("n2s_gnd", "n2s_vneg"))]
    # round-6b review: the frame is the supply / ground glyphs AND the device bodies (an SC filter's only supply glyph
    # is the op-amp's vdd pin at mid-height: every wire over the amplifier was 'above the supply symbols'); a pin ON
    # the frame is there (the top device's own lead rising one grid step is no loop)
    dv = [i.bbox() for i in insts if i.type in DEVICE_TYPES]
    ytop = min(tops + [b[1] for b in dv]) if tops else None
    ybot = max(bots + [b[3] for b in dv]) if bots else None
    for k, ss in cseg.items():
        # only device pins and port terminals keep a net 'out there': a net label hung on the loop (node-name tags,
        # labels posted on the routed tree) or a rail glyph does not (round-6b review: they hid 5 of 44 loops)
        ys = [p[1] for i_, p in cpins.get(k, []) if i_.type in DEVICE_TYPES or
              (i_.type in ("ipin", "opin", "iopin") and not Path(i_.sym).stem.startswith(RAIL_SYMS))]
        side = None
        if ytop is not None and any(max(a[1], b[1]) < ytop - 1e-9 for a, b in ss) and \
                not any(y <= ytop + 1e-9 for y in ys):
            side = "above the drawing (supply symbols and device bodies)"
        elif ybot is not None and any(min(a[1], b[1]) > ybot + 1e-9 for a, b in ss) and \
                not any(y >= ybot - 1e-9 for y in ys):
            side = "below the drawing (ground symbols and device bodies)"
        if side:
            n = name(ss[0][0])
            add("beyond_rails", RT_BEYOND, [n], f"{n} runs {side} although none of its pins is there: keep wires "
                "between the rails (label a far-travelling bias net, R6.2, or face the gates the other way)")
    # detour terminals: a net label HUNG on the tree (on a wire, a bend or a junction, or at the end of a stub that
    # T-joins the tree) is no terminal, and its stub is no excess; a label ending a stub from a device pin (a net
    # drawn in label pieces) stays a terminal (round-6b review: hung labels hid a 450-unit detour)
    seg_at = defaultdict(list)
    for a, b, _w in segs:
        seg_at[a].append(b)
        seg_at[b].append(a)
    hang = defaultdict(float)
    term = {}
    for k, lst in cpins.items():
        keep = []
        for i_, p in lst:
            if Path(i_.sym).stem.startswith(LABEL_SYMS):
                e = ends.get(p, (0, 0))
                deg = e[0] + e[1] + 2 * through(p)
                if deg >= 2:
                    continue
                q = seg_at[p][0] if len(seg_at.get(p, ())) == 1 else None
                if deg == 1 and q is not None and q in juncs and q not in pinpts:
                    hang[k] += abs(p[0] - q[0]) + abs(p[1] - q[1])
                    continue
            keep.append((i_, p))
        term[k] = keep
    excess_total = 0.0
    for k, ss in cseg.items():
        pts = sorted({p for _, p in term.get(k, [])})
        if len(pts) < 2:
            continue
        inside, rest, mst = {pts[0]}, set(pts[1:]), 0.0         # Prim, rectilinear
        dist = {p: abs(p[0] - pts[0][0]) + abs(p[1] - pts[0][1]) for p in rest}
        while rest:
            q = min(rest, key=lambda p: dist[p])
            mst += dist.pop(q)
            rest.discard(q)
            for p in rest:
                dist[p] = min(dist[p], abs(p[0] - q[0]) + abs(p[1] - q[1]))
        wl_k = clen[k] - hang[k]
        ex = wl_k - mst
        if ex > 1e-6:
            excess_total += ex
            if ex > RT_DETOUR_REPORT:
                n = name(ss[0][0])
                F.append({"rule": "R7", "severity": "info", "where": [n], "kind": "detour",
                          "cost": round(RT_DETOUR * ex, 3), "msg": f"{n}: {wl_k:g} units of wire where its "
                          f"{len(pts)} pins need about {mst:g} (a {ex:g} detour)"})
                stat["detour"] += 1
    stat["detour_px"] = excess_total
    stat["cost"] += RT_DETOUR * excess_total
    # ---- tap symmetry of mirror nets (port terminals of a matched pair's nets)
    hints = (facts or {}).get("hints") or {}
    pairs = {tuple(sorted(x.lower() for x in p[:2])) for p in hints.get("symmetric_pairs", []) +
             [x[:2] for x in hints.get("differential_pairs", [])]}
    if plan is not None:
        pairs |= {tuple(sorted(x.lower() for x in p)) for p in getattr(plan, "pairs", [])}
    port_y = {}
    for i in insts:
        if i.type in ("ipin", "opin", "iopin") and i.props.get("lab") and \
                not Path(i.sym).stem.startswith(RAIL_SYMS):
            port_y.setdefault(str(i.props["lab"]), next(iter(i.pins().values()), (i.x, i.y))[1])
    seen = set()
    for a, b in sorted(pairs):
        ia, ib, da, db = (dev_i or {}).get(a), (dev_i or {}).get(b), devs.get(a), devs.get(b)
        if ia is None or ib is None or da is None or db is None:
            continue
        ba, bb = ia.bbox(), ib.bbox()
        if abs((ba[1] + ba[3]) - (bb[1] + bb[3])) > 2:          # not mirrored about a vertical axis
            continue
        for r in ("d", "s", "c", "e"):
            na, nb = da.pins.get(r), db.pins.get(r)
            if not na or not nb or na == nb or na not in port_y or nb not in port_y or (na, nb) in seen:
                continue
            seen.add((na, nb))
            if abs(port_y[na] - port_y[nb]) > RT_TAP_TOL:
                add("tap_asymmetry", RT_TAP, [na, nb], f"mirror nets {na} and {nb} ({a}/{b}.{r}) have their port "
                    f"terminals at different heights (y={port_y[na]:g} vs {port_y[nb]:g}): tap mirrored pins at one "
                    "level")
    m = {k: (round(v, 3) if isinstance(v, float) and k in ("cost", "detour_px") else int(v)) for k, v in stat.items()}
    return F, stat["cost"], m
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
            if d < TEXT_CLEAR - TEXT_TOL:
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
                    if d < TEXT_CLEAR - TEXT_TOL:
                        near = (d, "the symbol lines of " + (i.name or "?"), [a[0], a[1], b[0], b[1]])
                        break
                if near is not None:
                    break
        if near is not None:
            seen_tw[nm] = len(F)
            add("R7", "warn", [nm], f"text '{tx[:30]}' of {nm} touches {near[1]} ({near[0]:.1f} units; keep "
                f"{TEXT_CLEAR:g})", kind="device_text_clearance", boxes=[_r(bx)], wires=[near[2]])
    X = _crossings(doc.wires)
    RF, r_cost, r_metrics = _routing_findings(doc, insts, X, c=c, dev_i=dev_i, facts=facts, plan=plan)   # round 6b
    F.extend(RF)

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
            haxes.append(((ca[1] + cb[1]) / 2, a, b, abs(cb[1] - ca[1])))
        else:
            add("R3", "warn", [a, b], f"matched pair {a}/{b} neither at the same height nor in the same column "
                f"(dx={cb[0] - ca[0]:g}, dy={cb[1] - ca[1]:g})")
    nets_of = {d.name.lower(): set(d.pins.values()) - rails for d in c.devices}
    for group, coord in ((axes, "x"), (haxes, "y")):
        # pairs that share nets belong to one core: their axes should coincide
        for k in range(len(group)):
            for m in range(k + 1, len(group)):
                xa, a1, a2 = group[k][:3]
                xb, b1, b2 = group[m][:3]
                linked = (nets_of.get(a1, set()) | nets_of.get(a2, set())) & (nets_of.get(b1, set()) | nets_of.get(b2, set()))
                # round 6b (dev audit ag_389): stacked halves may also be TRANSLATED copies (same vertical offset in
                # every pair, devices of different heights in a row): consistent unless neither axes nor offsets agree
                if linked and coord == "y" and abs(group[k][3] - group[m][3]) <= 5:
                    continue
                if linked and abs(xa - xb) > 5:
                    add("R3", "warn", [a1, a2, b1, b2], f"pairs {a1}/{a2} and {b1}/{b2} share nets but their symmetry "
                        f"axes differ ({coord}={xa:g} vs {xb:g}): one differential core should have one axis")
    # round-6b review (R3.2): a single device of a core (the tail / common-mode device the recognizer puts on the
    # symmetry axis) sits on its pair's axis; parallel copies with identical nets (MTAIL_1 / MTAIL_2) form one group
    # whose mean is on the axis (a mirrored pair about it is fine). The pair: a vertical axis whose two devices share a
    # channel net of the group; a core drawn about a horizontal axis is skipped.
    def chan_nets(n):
        d = devnames.get(n)
        if d is None:
            return set()
        rs = {"nmos": ("d", "s"), "pmos": ("d", "s"), "npn": ("c", "e"), "pnp": ("c", "e")}.get(d.kind, tuple(d.pins))
        return {d.pins[r] for r in rs if d.pins.get(r)} - rails
    groups = defaultdict(list)
    for dn in hints.get("on_symmetry_axis", []):
        n = str(dn).lower()
        if n in dev_i:
            groups[tuple(sorted(nets_of.get(n, set())))].append(n)
    for _key, grp in sorted(groups.items()):
        cn = set().union(*(chan_nets(n) for n in grp))
        core = [(x, a, b) for x, a, b in axes if cn & nets_of.get(a, set()) & nets_of.get(b, set())]
        if not core or any(cn & nets_of.get(a, set()) & nets_of.get(b, set()) for _y, a, b, _d in haxes):
            continue
        gx = sum(chan_or_center(n) for n in grp) / len(grp)
        x, a, b = min(core, key=lambda t: abs(gx - t[0]))
        if abs(gx - x) > 5:
            what = f"single device {grp[0]} of the core of {a}/{b} sits" if len(grp) == 1 else \
                f"parallel devices {'/'.join(grp)} of the core of {a}/{b} sit (mean x)"
            add("R3", "warn", grp + [a, b], f"{what} {abs(gx - x):g} off the pair's axis (R3.2: the tail or "
                "common-mode device stands on the centre column, the halves either side of it)", kind="off_axis")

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
    # round 6b (dev audit i2n_007): a net with a diode-connected device on it (MOS d = g, BJT c = b) is a mirror /
    # bias line (R6.2: its far connections may be labels), not a forward signal net; R6.6 still flags labels on it
    # at neighbouring pins
    fwd_nets -= {d.pins.get("d") for d in c.devices if d.kind in ("nmos", "pmos") and d.pins.get("d") == d.pins.get("g")}
    fwd_nets -= {d.pins.get("c") for d in c.devices if d.kind in ("npn", "pnp") and d.pins.get("c") == d.pins.get("b")}
    # round 6b (review): ONE clock predicate for the engine and the checker (recognize.clock_like): a clock by its
    # port class or name, or a net that only drives the gates of devices drawn as switches (VCLK1, ph1, en ...)
    from n2s.recognize import clock_like
    switches = {devnames[n].name for n, i in dev_i.items() if _switch_sym(i)}
    clocks = {n for n in lab_pts if clock_like(n, c, roles, switches)}
    clkish = {n for n, r in roles.items() if r in ("clk", "bias")} | clocks
    for n, k in lab_nets.items():
        if n in fwd_nets and n not in clkish:
            add("R6", "warn", [n], f"forward signal net {n} is drawn with {k} name label(s); draw it as a wire")
    # round 6b (dev audit: label islands, labels on adjacent pins): R6.5 a device connected ONLY by labels (no wire to
    # another device or a port) is an island; R6.6 two label pieces of one net on the same device or on devices
    # less than NEAR_LABEL apart should be one short wire. Clocks are exempt (R6.1: a label at every pin).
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
    # round 6b (checker v3, dev audit: footers, parked pins and texts cost nothing): the extent of EVERYTHING visible
    vis = [(w.x1 if w.x1 < w.x2 else w.x2, min(w.y1, w.y2), max(w.x1, w.x2), max(w.y1, w.y2)) for w in doc.wires]
    for i in insts:
        try:
            b = i.bbox()
            if b and b[2] >= b[0]:
                vis.append(b)
        except Exception:  # noqa: BLE001 - an instance without geometry
            pass
        for lines, x, y, al, size, pr in text_items(i):
            vis.append(text_box(lines, x, y, al, size))
    allx = [v for b in vis for v in (b[0], b[2])]
    ally = [v for b in vis for v in (b[1], b[3])]
    W = (max(allx) - min(allx)) if allx else 0
    H = (max(ally) - min(ally)) if ally else 0
    aspect = (max(W, H) / max(1.0, min(W, H))) if W and H else 1.0
    # compactness is house rule R7.3 (the house rules' R8 is blocks and abstraction; round 6 reported it as 'R8');
    # v3: the aspect above about 2.5:1 (R8.5) is a warning and costs, and the largest empty region is reported
    if aspect > ASPECT_MAX:
        add("R7", "warn", [], f"(R7.3/R8.5) drawing aspect ratio {aspect:.1f}:1 is elongated (keep it below about "
            f"{ASPECT_MAX:g}:1: stack blocks instead of stringing them along one row)", kind="aspect")
    er = _largest_empty(vis, min_wh=EMPTY_MIN) if vis else None
    if er and er[2] >= EMPTY_MIN[0] and er[3] >= EMPTY_MIN[1] and er[2] * er[3] >= EMPTY_FRAC * max(1.0, W * H):
        add("R7", "warn", [], f"(R7.3) large empty region {er[2]:.0f}x{er[3]:.0f} at ({er[0]:.0f},{er[1]:.0f}), "
            f"{100 * er[2] * er[3] / max(1.0, W * H):.0f}% of the sheet: move a block into it or close the gap",
            kind="empty_region", at=[float(er[0]), float(er[1]), float(er[0] + er[2]), float(er[1] + er[3])])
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
    floating_ports = sorted({net for kind, net, sev, _ in port_issues if kind == "floating"})
    fill = sum((b[2] - b[0]) * (b[3] - b[1]) for b in body.values()) / max(1.0, W * H)
    # round 6b (review): 'labels' counts what the score charges; the labels of bulk-only nets (named at each bulk
    # pin, free) are 'bulk_labels'; 'label_nets' keeps every net connected by labels (diagnostics)
    bo = _bulk_only(c)
    n_labels = sum(k for n, k in lab_nets.items() if n not in bo)
    metrics = {"n_devices": len(body), "errors": n_err, "warnings": n_warn, "crossings": len(X), "bends": bends,
               "wirelength": round(wl), "width": round(W), "height": round(H), "aspect": round(aspect, 2),
               "labels": n_labels, "bulk_labels": sum(k for n, k in lab_nets.items() if n in bo),
               "label_nets": sorted(lab_nets), "wires": len(doc.wires),
               "area_per_device": round(area_per_dev), "fill": round(fill, 4), "port_edge_miss": sorted(edge_miss),
               "floating_ports": floating_ports,
               "r7_kinds": dict(sorted(r7k.items())), "checker": CHECKER_VERSION, "routing": r_metrics,
               "by_rule": {r: sum(f["rule"] == r and f["severity"] != "info" for f in F)
                           for r in ("R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "L1", "L3", "L4")}}
    # round 6b: sparseness costs (R8): 0.3 per 10k units^2 per device above 30k (a dense hand drawing is ~20-30k);
    # round 6 had only a 1e-6 tie-breaker, so a drawing twice as sparse scored the same
    # v3: r_cost = +1 per crossing (as round 6) + the routing findings (_routing_findings); labels of bulk-only nets
    # (the engine names them at each bulk pin) cost nothing; a small continuous area term below 30k as well (exact ties
    # at small sizes are broken by area), and the aspect above 2.5:1
    score = 10 * n_err + 2 * n_warn + r_cost + 0.05 * bends + 0.3 * n_labels + \
        0.05 * area_per_dev / 10000 + 0.3 * max(0.0, area_per_dev / 10000 - 3) + max(0.0, aspect - ASPECT_MAX)
    metrics["score"] = round(score, 3)
    _locate(F, body, port_i, W * H)
    return {"findings": F, "metrics": metrics, "score": round(score, 3)}


def _locate(F, body, port_i, sheet_area):
    """Round 6b (the picture marks the findings): a finding without coordinates gets the box of the objects it names -
    device bodies, port terminals - unless they span most of the sheet; net-only findings stay unlocated."""
    ports = defaultdict(list)
    for p in port_i:
        x0, y0, x1, y1 = p.bbox()
        ports[p.props.get("lab")].append((x0, y0, x1, y1))
    for f in F:
        if f.get("at") is not None:
            continue
        boxes = []
        for w in f.get("where") or []:
            if w in body:
                boxes.append(body[w])
            boxes += ports.get(w, [])
        if not boxes:
            continue
        x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
        x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
        if (x1 - x0) * (y1 - y0) > 0.5 * max(1.0, sheet_area):
            continue
        f["at"] = [float(x0), float(y0), float(x1), float(y1)]


def ordered_findings(rep: dict, limit: int = 40) -> list:
    """[(id, finding)] in the order the feedback lists them (errors, warnings, infos; by rule): F1, F2, ... - the ids
    the text and the marked picture share (n2s.xs.tiles.picture_set)."""
    F = sorted((rep or {}).get("findings") or [],
               key=lambda f: ({"error": 0, "warn": 1, "info": 2}[f["severity"]], f["rule"]))
    return [(f"F{i + 1}", f) for i, f in enumerate(F[:limit])]


def findings_text(rep: dict, limit: int = 40) -> str:
    F = sorted(rep["findings"], key=lambda f: ({"error": 0, "warn": 1, "info": 2}[f["severity"]], f["rule"]))
    m = rep["metrics"]
    bl = f" (+{m['bulk_labels']} bulk ties)" if m.get("bulk_labels") else ""
    L = [f"house-rule score {rep['score']} (lower is better): {m['errors']} errors, {m['warnings']} warnings, "
         f"{m['crossings']} crossings, {m['bends']} bends, {m['labels']} net labels{bl}, "
         f"size {m['width']}x{m['height']}"]
    for i, f in enumerate(F[:limit]):              # round 6b: ids shared with the marks on the picture
        L.append(f"- F{i + 1} [{f['severity']}] {f['rule']}: {f['msg']}")
    if len(F) > limit:
        L.append(f"- ... {len(F) - limit} more")
    return "\n".join(L)


__all__ = ["review", "review_doc", "findings_text", "ordered_findings", "CHECKER_VERSION"]
