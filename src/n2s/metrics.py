"""Readability and analog-convention metrics on a geometric schematic.

All convention metrics are computed against structures recognized on the *input netlist*
(method-independent), and devices are matched by instance name.
"""
from __future__ import annotations

import itertools
import math

from .netlist import Circuit, is_ground, is_supply
from .recognize import Structures, classify_port, recognize, upper_lower
from .schematic import Schematic

EPS = 1.0


def _segments(sch: Schematic):
    out = []
    for k, w in enumerate(sch.wires):
        for a, b in zip(w.pts, w.pts[1:]):
            if a != b:
                out.append((k, w.net, a, b))
    return out


def _is_h(a, b):
    return abs(a[1] - b[1]) < EPS


def _is_v(a, b):
    return abs(a[0] - b[0]) < EPS


def _interior_cross(s1, s2):
    """Point where an H and a V segment cross strictly inside both, else None."""
    (_, _, a1, b1), (_, _, a2, b2) = s1, s2
    if _is_h(a1, b1) and _is_v(a2, b2):
        h, v = (a1, b1), (a2, b2)
    elif _is_v(a1, b1) and _is_h(a2, b2):
        h, v = (a2, b2), (a1, b1)
    else:
        return None
    y = h[0][1]
    x = v[0][0]
    hx0, hx1 = sorted((h[0][0], h[1][0]))
    vy0, vy1 = sorted((v[0][1], v[1][1]))
    if hx0 + EPS < x < hx1 - EPS and vy0 + EPS < y < vy1 - EPS:
        return (x, y)
    return None


def _collinear_overlap(s1, s2):
    (_, _, a1, b1), (_, _, a2, b2) = s1, s2
    if _is_h(a1, b1) and _is_h(a2, b2) and abs(a1[1] - a2[1]) < EPS:
        lo = max(min(a1[0], b1[0]), min(a2[0], b2[0]))
        hi = min(max(a1[0], b1[0]), max(a2[0], b2[0]))
        return hi - lo > EPS
    if _is_v(a1, b1) and _is_v(a2, b2) and abs(a1[0] - a2[0]) < EPS:
        lo = max(min(a1[1], b1[1]), min(a2[1], b2[1]))
        hi = min(max(a1[1], b1[1]), max(a2[1], b2[1]))
        return hi - lo > EPS
    return False


def _seg_hits_box(a, b, box):
    x0, y0, x1, y1 = box
    if _is_h(a, b):
        y = a[1]
        lo, hi = sorted((a[0], b[0]))
        return y0 < y < y1 and lo < x1 and hi > x0
    if _is_v(a, b):
        x = a[0]
        lo, hi = sorted((a[1], b[1]))
        return x0 < x < x1 and lo < y1 and hi > y0
    # oblique: sample
    for t in [i / 20 for i in range(21)]:
        px, py = a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])
        if x0 < px < x1 and y0 < py < y1:
            return True
    return False


def _proper_cross(s1, s2):
    """Point where two segments (any orientation) cross strictly inside both, else None."""
    (_, _, a, b), (_, _, c, d) = s1, s2
    def orient(p, q, r):
        v = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        return 0 if abs(v) < 1e-9 else (1 if v > 0 else -1)
    o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d), orient(c, d, a), orient(c, d, b)
    if o1 * o2 < 0 and o3 * o4 < 0:
        den = (a[0] - b[0]) * (c[1] - d[1]) - (a[1] - b[1]) * (c[0] - d[0])
        t = ((a[0] - c[0]) * (c[1] - d[1]) - (a[1] - c[1]) * (c[0] - d[0])) / den
        return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
    return None


def _geometric_bends(segs, attach_pts=()):
    """Bends counted on the drawn geometry, independent of how wires are split into objects:
    a point where exactly two wire segments meet at an angle (not straight) and nothing else attaches.
    attach_pts: pin and junction-dot positions; two wires meeting at a pin form a T with the symbol lead, not a bend."""
    att = set()
    for x, y in attach_pts:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                att.add((round(x) + dx, round(y) + dy))
    ends = {}
    for k, _, a, b in segs:
        for p, q in ((a, b), (b, a)):
            key = (round(p[0], 1), round(p[1], 1))
            ends.setdefault(key, []).append((q[0] - p[0], q[1] - p[1]))
    n = 0
    for key, vs in ends.items():
        if len(vs) == 2:
            (ux, uy), (vx, vy) = vs
            if abs(ux * vy - uy * vx) > 1e-6 and (round(key[0]), round(key[1])) not in att:   # not collinear, not at a pin
                n += 1
    return n


def readability(sch: Schematic) -> dict:
    segs = _segments(sch)
    dots = [(x, y) for (x, y, _) in sch.dots.values()]
    crossings = 0
    ambiguous = 0
    for s1, s2 in itertools.combinations(segs, 2):
        if s1[0] == s2[0]:
            continue
        p = _proper_cross(s1, s2)
        if p is not None:
            if any(abs(p[0] - d[0]) < 2 and abs(p[1] - d[1]) < 2 for d in dots):
                continue
            crossings += 1
        elif _collinear_overlap(s1, s2) and s1[1] != s2[1]:
            ambiguous += 1
    attach = [inst.pin_xy(r) for inst in sch.insts.values() for r in inst.sym.pins] + dots
    bends = _geometric_bends(segs, attach)
    oblique = sum(1 for _, _, a, b in segs if not (_is_h(a, b) or _is_v(a, b)))
    wl = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for _, _, a, b in segs)
    bodies = [i for i in sch.insts.values() if i.role in ("device", "gnd", "vdd", "port")]
    sym_overlap = 0
    for i, j in itertools.combinations(bodies, 2):
        a, b = i.bbox(), j.bbox()
        if min(a[2], b[2]) - max(a[0], b[0]) > 2 and min(a[3], b[3]) - max(a[1], b[1]) > 2:
            sym_overlap += 1
    wire_through = 0
    for inst in bodies:
        x0, y0, x1, y1 = inst.bbox()
        box = (x0 + 3, y0 + 3, x1 - 3, y1 - 3)
        if box[2] <= box[0] or box[3] <= box[1]:
            continue
        for _, _, a, b in segs:
            if _seg_hits_box(a, b, box):
                wire_through += 1
    x0, y0, x1, y1 = sch.bounds()
    n_dev = max(1, sum(1 for i in sch.insts.values() if i.role == "device"))
    area = max(1.0, (x1 - x0) * (y1 - y0))
    return {
        "crossings": crossings,
        "collinear_overlaps": ambiguous,
        "bends": bends,
        "oblique_segments": oblique,
        "wirelength": wl,
        "wirelength_per_dev": wl / n_dev,
        "area_per_dev": area / n_dev,
        "aspect": (x1 - x0) / max(1.0, (y1 - y0)),
        "symbol_overlaps": sym_overlap,
        "wire_through_symbol": wire_through,
        "n_labels": sum(1 for i in sch.insts.values() if i.role == "netlabel"),
        "n_dots": len(sch.dots),
    }


def floating_rail_glyphs(sch: Schematic, c: Circuit | None = None) -> list:
    """Round 7 (generality follow-up, flag floatrail): ids of the rail glyphs (gnd / vdd / vneg / body) attached to no
    device pin: nothing touches the glyph's pin - no wire (an end or any point of it), no other cell's pin, no junction
    dot, so no bus either (bus runs are wires) - or what touches it reaches no device pin (a label of its own, another
    glyph). The geometric pieces are those of `extract` (pins on wires, wire ends on wires, coincident pins), without
    any join by name. Such a glyph is a visual defect: it reads as a connection that is not drawn (the D = S tie glyph
    the router could not reach, NSX-dev c_e93952bb6c34). Exempt: a glyph whose net no device of `c` touches - a
    declared rail pin the body never uses is drawn unconnected on purpose (realize._unused_pins). Works on the
    in-memory drawing and on a read-back file alike (the net from `n2s_net`, else the glyph's net / name)."""
    from .schematic import RAIL_ROLES
    return floating_glyphs(sch, c, RAIL_ROLES)


def floating_port_glyphs(sch: Schematic, c: Circuit | None = None) -> list:
    """Round 7 (generality review, NSX sample): ids of the port glyphs attached to no device pin by drawn geometry - a
    port joined to its net only by name, the glyph left standing alone (c_a36c3164c9df: the CM port beside R10,
    whose lead carried its own 'CM' label). Same test and exemption as floating_rail_glyphs."""
    return floating_glyphs(sch, c, ("port",))


def floating_glyphs(sch: Schematic, c: Circuit | None, roles) -> list:
    """Ids of the glyphs of `roles` whose pins reach no device pin through drawn geometry (floating_rail_glyphs)."""
    from .extract import UF, _geom_unions
    uf = UF()
    pins = [(("pin", i.id, r), i.pin_xy(r)) for i in sch.insts.values() if not i.is_text for r in i.sym.pins]
    for k, _ in pins:
        uf.find(k)
    dots = [(("dot", d), (x, y)) for d, (x, y, _) in sch.dots.items()]
    _geom_unions(uf, pins, dots, sch.wires, {"dangling_ends": 0, "unattached_pins": 0})
    dev = {uf.find(k) for k, _ in pins if sch.insts[k[1]].role == "device"}
    used = None if c is None else {str(n).lower() for d in c.devices for n in d.pins.values()}
    out = []
    for inst in sch.insts.values():
        if inst.role not in roles or not inst.sym.pins:
            continue
        if any(uf.find(("pin", inst.id, r)) in dev for r in inst.sym.pins):
            continue
        net = (inst.attrs or {}).get("n2s_net") or inst.net or inst.label
        if used is not None and net is not None and str(net).lower() not in used:
            continue
        out.append(inst.id)
    return out


# ----------------------------------------------------------------------------- conventions
def _dev_insts(sch: Schematic):
    out = {}
    for i in sch.insts.values():
        if i.role == "device":
            key = (i.dev or i.label or "").split(":")[0]
            out[key] = i
    return out


def _center(inst):
    x0, y0, x1, y1 = inst.bbox()
    return ((x0 + x1) / 2, (y0 + y1) / 2)


def conventions(sch: Schematic, c: Circuit, st: Structures | None = None, ext=None, netmap=None) -> dict:
    """Convention satisfaction on the DRAWN geometry. When the drawing's extracted circuit `ext` and the
    isomorphism `netmap` (extracted net -> original net) are given, every drawn pin is resolved to the
    original net it carries, so the metrics are independent of how a method labels pins (e.g. MOS
    drain/source drawn swapped). Without a mapping (non-equivalent drawings) symbol roles are used."""
    st = st or recognize(c)
    di = _dev_insts(sch)
    res = {"name_coverage": sum(1 for d in c.devices if d.name in di) / max(1, len(c.devices))}
    # drawn pin positions per original net: pos[dev][orig_net] -> list of (x, y)
    pos = {}
    if ext is not None and netmap is not None:
        insts = sch.insts
        for e in ext.devices:
            inst = insts.get(e.params.get("inst"))
            if inst is None:
                continue
            for role, en in e.pins.items():
                if role in inst.sym.pins and en in netmap:
                    pos.setdefault(e.name, {}).setdefault(netmap[en], []).append(inst.pin_xy(role))
    else:
        for d in c.devices:
            inst = di.get(d.name)
            if inst is None:
                continue
            for role, net in d.pins.items():
                if role in inst.sym.pins:
                    pos.setdefault(d.name, {}).setdefault(net, []).append(inst.pin_xy(role))

    def y_of(dev, net):
        pts = pos.get(dev, {}).get(net)
        return min(p[1] for p in pts) if pts else None

    def x_of(dev, net):
        pts = pos.get(dev, {}).get(net)
        return pts[0][0] if pts else None

    # 1) current flows downward: supply-side terminal above ground-side terminal; without rails the
    #    netlist role order (NMOS drain above source, PMOS source above drain, ...) is used
    ok = tot = 0
    for d in c.devices:
        ul = upper_lower(d)
        if ul is None or d.name not in pos or ul[0] == ul[1]:
            continue
        up, lo = ul
        if is_ground(up) or is_supply(lo):
            up, lo = lo, up
        ya, yb = y_of(d.name, up), y_of(d.name, lo)
        if ya is None or yb is None:
            continue
        tot += 1
        ok += ya < yb - EPS
    res["flow_down"] = ok / tot if tot else None

    # 2) PMOS above NMOS in complementary branches (shared drain net)
    ok = tot = 0
    for p, n in itertools.product([d for d in c.devices if d.kind == "pmos"], [d for d in c.devices if d.kind == "nmos"]):
        if p.pins["d"] == n.pins["d"] and p.name in di and n.name in di:
            tot += 1
            ok += _center(di[p.name])[1] < _center(di[n.name])[1] - EPS
    res["pmos_above_nmos"] = ok / tot if tot else None

    # 3) rails: supply connections above / ground connections below the device centre (bulk ignored)
    ok = tot = 0
    for d in c.devices:
        inst = di.get(d.name)
        if inst is None or d.name not in pos:
            continue
        cy = _center(inst)[1]
        nets = {n for r, n in d.pins.items() if r != "b"}
        for net in nets:
            for (_, y) in pos[d.name].get(net, []):
                if is_supply(net):
                    tot += 1
                    ok += y <= cy + EPS
                elif is_ground(net):
                    tot += 1
                    ok += y >= cy - EPS
    res["rail_orientation"] = ok / tot if tot else None

    # 4) mirror symmetry of recognized pairs
    ok = tot = 0
    for a, b in st.sym_pairs:
        if a not in di or b not in di:
            continue
        tot += 1
        ia, ib = di[a], di[b]
        (xa, ya), (xb, yb) = _center(ia), _center(ib)
        same_row = abs(ya - yb) <= 5
        mirrored = (ia.flipH != ib.flipH) or ia.sym.name.endswith(("_v",)) or ia.sym.name in ("vsrc", "isrc")
        ok += bool(same_row and mirrored)
    res["symmetry"] = ok / tot if tot else None
    mids = [(_center(di[a])[0] + _center(di[b])[0]) / 2 for a, b in st.sym_pairs if a in di and b in di]
    res["axis_spread_px"] = (max(mids) - min(mids)) if len(mids) >= 2 else 0.0

    # 5) series stacks column-aligned: the two pins on a pure series net share x
    ok = tot = 0
    above, below = {}, {}
    for d in c.devices:
        ul = upper_lower(d)
        if ul is None:
            continue
        below.setdefault(ul[0], []).append(d)
        above.setdefault(ul[1], []).append(d)
    for net, tops in above.items():
        bots = below.get(net, [])
        if len(tops) == 1 and len(bots) == 1 and not (is_ground(net) or is_supply(net)):
            xt, xb = x_of(tops[0].name, net), x_of(bots[0].name, net)
            if xt is None or xb is None:
                continue
            tot += 1
            ok += abs(xt - xb) <= EPS
    res["stack_aligned"] = ok / tot if tot else None

    # 6) signal flow: inputs left of outputs (device-centroid of each port net)
    def net_x(net):
        xs = [_center(di[d.name])[0] for d in c.devices if net in d.pins.values() and d.name in di]
        return sum(xs) / len(xs) if xs else None
    ins = [n for n in c.nets() if classify_port(n) == "in"]
    outs = [n for n in c.nets() if classify_port(n) == "out"]
    ok = tot = 0
    for i, o in itertools.product(ins, outs):
        xi, xo = net_x(i), net_x(o)
        if xi is None or xo is None:
            continue
        tot += 1
        ok += xi <= xo + EPS
    res["signal_flow"] = ok / tot if tot else None
    return res


def convention_score(conv: dict) -> float:
    keys = ["flow_down", "pmos_above_nmos", "rail_orientation", "symmetry", "stack_aligned", "signal_flow"]
    vals = [conv[k] for k in keys if conv.get(k) is not None]
    return sum(vals) / len(vals) if vals else 1.0


def reference_agreement(sch: Schematic, ref: Schematic, tol: float = 5.0) -> dict:
    """Agreement of relative device arrangement with a human reference drawing: over all device
    pairs present in both, the fraction whose left/right (x) and above/below (y) order matches.
    Pairs that are level (|d| <= tol) in the reference are skipped for that axis. Independent of
    our convention rules; only the human drawing defines what is 'right'."""
    a = _dev_insts(sch)
    b = _dev_insts(ref)
    common = sorted(set(a) & set(b))
    out = {}
    for axis in (0, 1):
        ok = tot = 0
        for i, u in enumerate(common):
            for v in common[i + 1:]:
                dr = _center(b[u])[axis] - _center(b[v])[axis]
                if abs(dr) <= tol:
                    continue
                dg = _center(a[u])[axis] - _center(a[v])[axis]
                tot += 1
                ok += (dg > tol and dr > 0) or (dg < -tol and dr < 0)
        out["ref_agree_" + "xy"[axis]] = ok / tot if tot else None
    vals = [v for v in out.values() if v is not None]
    out["ref_agree"] = sum(vals) / len(vals) if vals else None
    return out


def problem_report(sch: Schematic, top: int = 6) -> dict:
    """Localized readability problems for the critic: which nets cross each other and which nets
    are longest (computed in code; VLMs are unreliable at counting crossings)."""
    segs = _segments(sch)
    dots = [(x, y) for (x, y, _) in sch.dots.values()]
    pairs = {}
    for s1, s2 in itertools.combinations(segs, 2):
        if s1[0] == s2[0] or not s1[1] or not s2[1] or s1[1] == s2[1]:
            continue
        p = _proper_cross(s1, s2)
        if p is not None and not any(abs(p[0] - d[0]) < 2 and abs(p[1] - d[1]) < 2 for d in dots):
            k = tuple(sorted((s1[1], s2[1])))
            pairs[k] = pairs.get(k, 0) + 1
    length = {}
    for _, net, a, b in segs:
        if net:
            length[net] = length.get(net, 0.0) + math.hypot(b[0] - a[0], b[1] - a[1])
    return {"crossing_net_pairs": [f"{a} x {b}: {n}" for (a, b), n in sorted(pairs.items(), key=lambda kv: -kv[1])[:top]],
            "longest_nets": [f"{n}: {int(L)} px" for n, L in sorted(length.items(), key=lambda kv: -kv[1])[:top]]}


# Designer-reference metrics are independent of the generator's recognizer.
from .designer_metrics import (grouping_ari, label_decisions, label_f1, mirror_pairs_from_pins,
                               order_agreement, pin_coords, ref_agree_kappa, terminal_order_agreement)
from .contacts import contact_audit


def crossing_breakdown(sch: Schematic) -> dict:
    """Resolve wire identities from visible geometry before classifying crossings."""
    from .extract import wire_nets
    resolved = wire_nets(sch)
    counts = dict(crossings_diffnet=0, crossings_same_net=0, crossings_rail=0,
                  netless_wires=sum(not w.net for w in sch.wires))
    dots = [(x, y) for x, y, _ in sch.dots.values()]
    for a, b in itertools.combinations(_segments(sch), 2):
        if a[0] == b[0]:
            continue
        p = _proper_cross(a, b)
        if p is None or any(abs(p[0] - x) < 2 and abs(p[1] - y) < 2 for x, y in dots):
            continue
        na, ra = resolved.get(a[0], (a[1], False))
        nb, rb = resolved.get(b[0], (b[1], False))
        counts["crossings_same_net" if na and na == nb else "crossings_diffnet"] += 1
        counts["crossings_rail"] += bool(ra or rb)
    return counts
