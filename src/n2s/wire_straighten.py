"""Deterministic Orthogonal Wire Step Straightening, Collinear Port Alignment, and Implicit Bus Flattening (`C2`/`C3`).

Operates on `n2s.drawing.Drawing` (10 px grid) in `< 20 ms` per circuit using fast integer pre-filtering before
`drawcheck.check` verification:
  1. `unify_rail_buses_extended`: extends unobstructed top `power` (`VDD`/`VCC`) and bottom `ground` (`VSS`/`GND`)
     vertical drops to common horizontal rail bars even when individual device ground/supply stubs terminate at
     different heights;
  2. `flatten_bottom_sink_buses`: replaces multi-branch bottom diode-connected BJT/MOS U-loops (e.g. shared collector-base
     sink nets) with a clean bottom collector/source bus and 1-bend L-ties;
  3. `eliminate_step_jogs`: collapses redundant 10–50 px Z-jogs and T-steps (`H(y1)-V-H(y2)` and `V(x1)-H-V(x2)`) into
     single collinear horizontal/vertical trunks;
  4. `align_collinear_ports`: slides single-ended dogleg port stubs (`n2s_iopin`/`ipin`/`opin`) onto their target pin's
     exact `x` or `y` coordinate when unambiguous and bend-reducing.
"""
from __future__ import annotations

import copy
from collections import Counter

from .amschem_metrics import r_overlap
from .drawcheck import THROUGH_INSET, bend_points, check as dc_check, crossing_points, device_box, net_pieces, resolve_nets
from .drawing import DLabel, DWire, Drawing, net_components
from .netlist import Circuit, is_ground, is_supply

G = 10


def _q(v: float) -> int:
    return int(round(float(v) / G)) * G


def _pt_q(pt) -> tuple[int, int]:
    return (_q(pt[0]), _q(pt[1]))


def _is_clean_grid_net(dr: Drawing, net: str) -> bool:
    for d in dr.devices.values():
        for p in d.pins.values():
            if p.net == net and (abs(p.x - _q(p.x)) > 0.5 or abs(p.y - _q(p.y)) > 0.5):
                return False
    for lb in dr.labels:
        if lb.net == net and (abs(lb.x - _q(lb.x)) > 0.5 or abs(lb.y - _q(lb.y)) > 0.5):
            return False
    for w in dr.wires:
        if w.net == net:
            for x, y in w.pts:
                if abs(x - _q(x)) > 0.5 or abs(y - _q(y)) > 0.5:
                    return False
    return True


def _net_unit_edges(dr: Drawing, net: str) -> set[tuple[tuple[int, int], tuple[int, int]]]:
    edges: set[tuple[tuple[int, int], tuple[int, int]]] = set()
    for w in dr.wires:
        if w.net != net or len(w.pts) < 2:
            continue
        for a, b in zip(w.pts, w.pts[1:]):
            ax, ay = _pt_q(a)
            bx, by = _pt_q(b)
            if ax == bx and ay != by:
                lo, hi = (ay, by) if ay < by else (by, ay)
                for y in range(lo, hi, G):
                    edges.add(((ax, y), (ax, y + G)))
            elif ay == by and ax != bx:
                lo, hi = (ax, bx) if ax < bx else (bx, ax)
                for x in range(lo, hi, G):
                    edges.add(((x, ay), (x + G, ay)))
    return edges


def _protected_pts(dr: Drawing, net: str) -> set[tuple[int, int]]:
    pts: set[tuple[int, int]] = set()
    for d in dr.devices.values():
        for p in d.pins.values():
            if p.net == net:
                pts.add(_pt_q((p.x, p.y)))
    for lb in dr.labels:
        if lb.net == net:
            pts.add(_pt_q((lb.x, lb.y)))
    return pts


def _edges_to_dwires(
    dr: Drawing, net: str, raw_edges: set[tuple[tuple[int, int], tuple[int, int]]]
) -> tuple[list[DWire], list[tuple[float, float, str]]]:
    prot = _protected_pts(dr, net)
    edges = {
        (a, b) if a <= b else (b, a)
        for a, b in raw_edges
        if a != b and ((a[0] == b[0] and abs(a[1] - b[1]) == G) or (a[1] == b[1] and abs(a[0] - b[0]) == G))
    }
    changed = True
    while changed and edges:
        changed = False
        deg: Counter = Counter()
        for a, b in edges:
            deg[a] += 1
            deg[b] += 1
        kept = set()
        for a, b in edges:
            if (deg[a] == 1 and a not in prot) or (deg[b] == 1 and b not in prot):
                changed = True
            else:
                kept.add((a, b))
        edges = kept

    adj: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for a, b in edges:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)

    stop: set[tuple[int, int]] = set(prot)
    for node, nbs in adj.items():
        if len(nbs) != 2:
            stop.add(node)
        else:
            p0, p1 = nbs[0], nbs[1]
            if not ((p0[0] == node[0] == p1[0]) or (p0[1] == node[1] == p1[1])):
                stop.add(node)

    visited: set[tuple[tuple[int, int], tuple[int, int]]] = set()
    wires: list[DWire] = []
    for s in sorted(stop):
        if s not in adj:
            continue
        for nb in sorted(adj[s]):
            ek = (s, nb) if s <= nb else (nb, s)
            if ek in visited:
                continue
            visited.add(ek)
            prev, cur = s, nb
            while cur not in stop:
                nxt_list = [x for x in adj.get(cur, ()) if x != prev]
                if not nxt_list:
                    break
                nxt = nxt_list[0]
                ek2 = (cur, nxt) if cur <= nxt else (nxt, cur)
                if ek2 in visited:
                    break
                visited.add(ek2)
                prev, cur = cur, nxt
            wires.append(DWire(net, [(float(s[0]), float(s[1])), (float(cur[0]), float(cur[1]))]))

    pin_cnt: Counter = Counter()
    for d in dr.devices.values():
        for p in d.pins.values():
            if p.net == net:
                pin_cnt[_pt_q((p.x, p.y))] += 1
    juncs: list[tuple[float, float, str]] = []
    all_nodes = set(adj.keys()) | set(pin_cnt.keys())
    for pt in sorted(all_nodes):
        w_deg = len(adj.get(pt, ()))
        p_deg = pin_cnt[pt]
        if w_deg >= 3 or (w_deg >= 2 and p_deg >= 1) or (w_deg >= 1 and p_deg >= 2):
            juncs.append((float(pt[0]), float(pt[1]), net))
    return wires, juncs


PASSIVE_2T_KINDS = ("res", "cap", "ind", "diode", "vsrc", "isrc")


def find_self_penetrations_and_bad_entries(dr: Drawing) -> list[tuple[str, str, str]]:
    """Detect all geometric body penetrations (including own-net `wire_through_device`, thin 2-terminal passive/source
    centerline run-backs, and inward wrong-direction boundary pin entries)."""
    findings = dc_check(dr)
    bad: list[tuple[str, str, str]] = []
    for f in findings:
        if f.get("code") == "wire_through_device":
            wn = ""
            dnm = ""
            for obj in (f.get("objects") or ()):
                if obj.startswith("wire:"):
                    wi = int(obj.split(":")[1].split("/")[0])
                    if 0 <= wi < len(dr.wires):
                        wn = dr.wires[wi].net
                else:
                    dnm = obj
            bad.append((wn, dnm, f"wire_through_device:{f.get('severity')}"))

    u = float(dr.unit or 10.0)
    tol = 1.5
    segs = [
        (w.net, tuple(a), tuple(b))
        for w in dr.wires
        if w.net and len(w.pts) >= 2
        for a, b in zip(w.pts, w.pts[1:])
        if a != b
    ]
    for dv in dr.devices.values():
        bx0, by0, bx1, by1 = dv.bbox if dv.bbox else device_box(dv, u)
        # 1. Thin 2-terminal passive / source / diode pin-to-pin span run-back check
        if dv.kind in PASSIVE_2T_KINDS and len(dv.pins) == 2:
            p_list = list(dv.pins.values())
            p0, p1 = p_list[0], p_list[1]
            if abs(p0.y - p1.y) <= tol and abs(p0.x - p1.x) >= 20.0:
                lo_x, hi_x = min(p0.x, p1.x) + 2.0, max(p0.x, p1.x) - 2.0
                py = 0.5 * (p0.y + p1.y)
                for wnet, a, b in segs:
                    if abs(a[1] - py) <= 4.0 and abs(b[1] - py) <= 4.0:
                        if max(min(a[0], b[0]), lo_x) < min(max(a[0], b[0]), hi_x) - 0.5:
                            bad.append((wnet, dv.name, "passive_h_body_runback"))
                    elif abs(a[0] - b[0]) <= tol and lo_x < a[0] < hi_x:
                        if min(a[1], b[1]) <= py + 4.0 and max(a[1], b[1]) >= py - 4.0:
                            bad.append((wnet, dv.name, "passive_h_body_pierce"))
            elif abs(p0.x - p1.x) <= tol and abs(p0.y - p1.y) >= 20.0:
                lo_y, hi_y = min(p0.y, p1.y) + 2.0, max(p0.y, p1.y) - 2.0
                px = 0.5 * (p0.x + p1.x)
                for wnet, a, b in segs:
                    if abs(a[0] - px) <= 4.0 and abs(b[0] - px) <= 4.0:
                        if max(min(a[1], b[1]), lo_y) < min(max(a[1], b[1]), hi_y) - 0.5:
                            bad.append((wnet, dv.name, "passive_v_body_runback"))
                    elif abs(a[1] - b[1]) <= tol and lo_y < a[1] < hi_y:
                        if min(a[0], b[0]) <= px + 4.0 and max(a[0], b[0]) >= px - 4.0:
                            bad.append((wnet, dv.name, "passive_v_body_pierce"))

        # 2. Outward boundary-pin escape check (wire must exit outward, never step inward into device body)
        for role, p in dv.pins.items():
            if not p.net:
                continue
            for wnet, a, b in segs:
                if wnet != p.net:
                    continue
                # Endpoint at pin stepping inward
                for qp, qo in ((a, b), (b, a)):
                    if abs(qp[0] - p.x) <= tol and abs(qp[1] - p.y) <= tol:
                        wx, wy = qo[0] - p.x, qo[1] - p.y
                        if (bx1 - bx0) >= 18.0 and p.x <= bx0 + tol and wx > tol and (by0 - tol <= p.y <= by1 + tol):
                            bad.append((wnet, dv.name, f"inward_left_pin:{role}"))
                        elif (bx1 - bx0) >= 18.0 and p.x >= bx1 - tol and wx < -tol and (by0 - tol <= p.y <= by1 + tol):
                            bad.append((wnet, dv.name, f"inward_right_pin:{role}"))
                        elif (by1 - by0) >= 18.0 and p.y <= by0 + tol and wy > tol and (bx0 - tol <= p.x <= bx1 + tol):
                            bad.append((wnet, dv.name, f"inward_top_pin:{role}"))
                        elif (by1 - by0) >= 18.0 and p.y >= by1 - tol and wy < -tol and (bx0 - tol <= p.x <= bx1 + tol):
                            bad.append((wnet, dv.name, f"inward_bot_pin:{role}"))
                # Wire interior passing straight through boundary pin into body
                if abs(a[1] - b[1]) <= tol and abs(a[1] - p.y) <= tol and min(a[0], b[0]) + tol < p.x < max(a[0], b[0]) - tol:
                    if (bx1 - bx0) >= 18.0 and (p.x <= bx0 + tol or p.x >= bx1 - tol):
                        if max(a[0], b[0]) > bx0 + 2.0 and min(a[0], b[0]) < bx1 - 2.0:
                            bad.append((wnet, dv.name, f"pierce_h_pin:{role}"))
                if abs(a[0] - b[0]) <= tol and abs(a[0] - p.x) <= tol and min(a[1], b[1]) + tol < p.y < max(a[1], b[1]) - tol:
                    if (by1 - by0) >= 18.0 and (p.y <= by0 + tol or p.y >= by1 - tol):
                        if max(a[1], b[1]) > by0 + 2.0 and min(a[1], b[1]) < by1 - 2.0:
                            bad.append((wnet, dv.name, f"pierce_v_pin:{role}"))

    # 3. Dangling open wire endpoints (degree-1 wire vertices with neither pin nor label/port/rail marker)
    dr_res, _ = resolve_nets(dr, 1.0)
    attach_pts = [(p.x, p.y) for dv in dr_res.devices.values() for p in dv.pins.values()] + [
        (lb.x, lb.y) for lb in dr_res.labels
    ]
    for pnet, pcs in net_pieces(dr_res, 1.0).items():
        deg_p: Counter = Counter()
        for _i, pa, pb in pcs:
            qa = (round(pa[0], 1), round(pa[1], 1))
            qb = (round(pb[0], 1), round(pb[1], 1))
            if qa != qb:
                deg_p[qa] += 1
                deg_p[qb] += 1
        for pt, dval in deg_p.items():
            if dval == 1 and not any(abs(pt[0] - ax) <= 2.0 and abs(pt[1] - ay) <= 2.0 for ax, ay in attach_pts):
                bad.append((pnet, f"({pt[0]:.0f},{pt[1]:.0f})", "dangling_wire_stub"))
        for lb in dr_res.labels:
            if lb.kind == "port" and lb.net == pnet and not (is_ground(pnet) or is_supply(pnet)):
                lkey = (round(lb.x, 1), round(lb.y, 1))
                if deg_p.get(lkey, 0) >= 2:
                    bad.append((pnet, f"port:{lb.text or pnet}", "port_threaded_by_wire"))

    return sorted(set(bad))


def prune_dangling_wire_stubs(dr: Drawing) -> Drawing:
    """Iteratively prune degree-1 open wire overhangs (e.g. rail corner stubs) and stale degree-2 corner dots."""
    if not dr.wires or abs(float(dr.unit or 10.0) - 10.0) > 0.5:
        return dr

    cur = copy.deepcopy(dr)
    changed_any = False
    for rnet in sorted({w.net for w in cur.wires if w.net}):
        if not _is_clean_grid_net(cur, rnet):
            continue
        edges = _net_unit_edges(cur, rnet)
        if not edges:
            continue
        prot = _protected_pts(cur, rnet)
        deg: Counter = Counter()
        for a, b in edges:
            deg[a] += 1
            deg[b] += 1
        has_dangling = any(d == 1 and pt not in prot for pt, d in deg.items())
        # Also check if any recorded junction of `rnet` sits on a degree-2 L-corner without a pin
        pin_cnt: Counter = Counter()
        for dv in cur.devices.values():
            for p in dv.pins.values():
                if p.net == rnet:
                    pin_cnt[_pt_q((p.x, p.y))] += 1
        has_stale_junc = any(
            jn == rnet
            and not (
                deg[_pt_q((jx, jy))] >= 3
                or (deg[_pt_q((jx, jy))] >= 2 and pin_cnt[_pt_q((jx, jy))] >= 1)
                or (deg[_pt_q((jx, jy))] >= 1 and pin_cnt[_pt_q((jx, jy))] >= 2)
            )
            for jx, jy, jn in cur.junctions
        )
        if not (has_dangling or has_stale_junc):
            continue
        ws, js = _edges_to_dwires(cur, rnet, edges)
        cur.wires = [w for w in cur.wires if w.net != rnet] + ws
        cur.junctions = [j for j in cur.junctions if j[2] != rnet] + js
        changed_any = True

    return cur if changed_any else dr


def self_penetration_and_bad_entry_count(dr: Drawing) -> int:
    return len(find_self_penetrations_and_bad_entries(dr))


def _warn_count(findings: list[dict]) -> int:
    return sum(
        1
        for f in findings
        if f.get("code")
        in ("wire_through_device", "jog", "label_collision", "same_net_overlap", "wire_loop", "close_dots", "collinear_overlap")
    )


def _on_ortho_seg(pt: tuple[float, float], a: tuple[float, float], b: tuple[float, float], tol: float = 2.5) -> bool:
    px, py = pt
    x0, x1 = (a[0], b[0]) if a[0] <= b[0] else (b[0], a[0])
    y0, y1 = (a[1], b[1]) if a[1] <= b[1] else (b[1], a[1])
    if not (x0 - tol <= px <= x1 + tol and y0 - tol <= py <= y1 + tol):
        return False
    if abs(a[0] - b[0]) <= tol:
        return abs(px - 0.5 * (a[0] + b[0])) <= tol
    if abs(a[1] - b[1]) <= tol:
        return abs(py - 0.5 * (a[1] + b[1])) <= tol
    return False


def _net_piece_state(dr: Drawing) -> dict[str, tuple[int, int, int]]:
    """Per-net `(pin_components, unwired_labels, orphan_wired_labels)` topological invariant."""
    pin_comps = net_components(dr)
    pins_by_net: dict[str, list[tuple[float, float]]] = {}
    for dv in dr.devices.values():
        for p in dv.pins.values():
            if p.net:
                pins_by_net.setdefault(p.net, []).append((float(p.x), float(p.y)))
    segs_by_net: dict[str, list[tuple[tuple[float, float], tuple[float, float]]]] = {}
    for w in dr.wires:
        if w.net and len(w.pts) >= 2:
            for a, b in zip(w.pts, w.pts[1:]):
                segs_by_net.setdefault(w.net, []).append(((float(a[0]), float(a[1])), (float(b[0]), float(b[1]))))

    unwired: Counter = Counter()
    orphans: Counter = Counter()
    for lb in dr.labels:
        if not lb.net:
            continue
        lpt = (float(lb.x), float(lb.y))
        npins = pins_by_net.get(lb.net, ())
        nsegs = segs_by_net.get(lb.net, ())
        if any(abs(lpt[0] - px) <= 2.5 and abs(lpt[1] - py) <= 2.5 for px, py in npins):
            continue
        hit_segs = [idx_s for idx_s, (a, b) in enumerate(nsegs) if _on_ortho_seg(lpt, a, b)]
        if not hit_segs:
            unwired[lb.net] += 1
            continue
        if npins:
            visited = set(hit_segs)
            stack = list(hit_segs)
            reaches_pin = False
            while stack and not reaches_pin:
                si = stack.pop()
                sa, sb = nsegs[si]
                if any(_on_ortho_seg(pp, sa, sb) for pp in npins):
                    reaches_pin = True
                    break
                for sj, (ta, tb) in enumerate(nsegs):
                    if sj not in visited and (
                        _on_ortho_seg(sa, ta, tb)
                        or _on_ortho_seg(sb, ta, tb)
                        or _on_ortho_seg(ta, sa, sb)
                        or _on_ortho_seg(tb, sa, sb)
                    ):
                        visited.add(sj)
                        stack.append(sj)
            if not reaches_pin:
                orphans[lb.net] += 1

    all_nets = set(pin_comps.keys()) | set(unwired.keys()) | set(orphans.keys()) | {lb.net for lb in dr.labels if lb.net}
    return {n: (pin_comps.get(n, 0), unwired[n], orphans[n]) for n in all_nets}


def _accept_edit(
    cand: Drawing,
    orig_comps: dict[str, tuple[int, int, int]],
    max_cx: int,
    max_warns: int,
    allow_rail_merge: set[str] | None = None,
    max_self_pen: int = 0,
) -> tuple[bool, int, int, int]:
    findings = dc_check(cand)
    if any(f.get("gate") for f in findings):
        return False, 999, 999, 999
    if r_overlap(cand) > 0:
        return False, 999, 999, 999
    if self_penetration_and_bad_entry_count(cand) > max_self_pen:
        return False, 999, 999, 999
    cx = len(crossing_points(cand))
    if cx > max_cx:
        return False, cx, 999, 999
    warns = _warn_count(findings)
    if warns > max_warns:
        return False, cx, 999, warns
    new_comps = _net_piece_state(cand)
    allow_rail_merge = allow_rail_merge or set()
    for n in set(orig_comps.keys()) | set(new_comps.keys()):
        c0, uw0, or0 = orig_comps.get(n, (0, 0, 0))
        c1, uw1, or1 = new_comps.get(n, (0, 0, 0))
        if n in allow_rail_merge:
            if c1 > c0 or uw1 > uw0 or or1 > or0:
                return False, cx, 999, warns
        else:
            if (c1, uw1, or1) != (c0, uw0, or0):
                return False, cx, 999, warns
    bds = len(bend_points(cand))
    return True, cx, bds, warns


def _build_foreign_obstacles(dr: Drawing, snet: str):
    """Fast O(1)-lookup obstacle tables for `snet` on the 10 px grid (including own-device bodies & outward pin escapes)."""
    u = float(dr.unit or 10.0)
    ins = THROUGH_INSET * u - 0.25
    f_boxes: list[tuple[float, float, float, float]] = []
    f_pts: set[tuple[int, int]] = set()
    f_hedges: set[tuple[int, int]] = set()
    f_vedges: set[tuple[int, int]] = set()

    for dv in dr.devices.values():
        bx0, by0, bx1, by1 = dv.bbox if dv.bbox else device_box(dv, u)
        has_interior_same_pin = any(
            p.net == snet and (bx0 + ins + 1.0 < p.x < bx1 - ins - 1.0) and (by0 + ins + 1.0 < p.y < by1 - ins - 1.0)
            for p in dv.pins.values()
        )
        if not has_interior_same_pin and bx1 - bx0 > 2 * ins and by1 - by0 > 2 * ins:
            f_boxes.append((bx0 + ins, by0 + ins, bx1 - ins, by1 - ins))

        # Block 2-terminal passive/source/diode pin-to-pin body unit edges even for own net
        if dv.kind in PASSIVE_2T_KINDS and len(dv.pins) == 2:
            p_list = list(dv.pins.values())
            pa, pb = _pt_q((p_list[0].x, p_list[0].y)), _pt_q((p_list[1].x, p_list[1].y))
            if pa[1] == pb[1] and abs(pa[0] - pb[0]) >= 2 * G:
                for xx in range(min(pa[0], pb[0]), max(pa[0], pb[0]), G):
                    f_hedges.add((xx, pa[1]))
            elif pa[0] == pb[0] and abs(pa[1] - pb[1]) >= 2 * G:
                for yy in range(min(pa[1], pb[1]), max(pa[1], pb[1]), G):
                    f_vedges.add((pa[0], yy))

        for p in dv.pins.values():
            px, py = _pt_q((p.x, p.y))
            if p.net != snet:
                f_pts.add((px, py))
            else:
                # Block inward first-step unit edge from boundary pins of `snet`
                if (bx1 - bx0) >= 18.0 and p.x <= bx0 + 1.5:
                    f_hedges.add((px, py))
                elif (bx1 - bx0) >= 18.0 and p.x >= bx1 - 1.5:
                    f_hedges.add((px - G, py))
                if (by1 - by0) >= 18.0 and p.y <= by0 + 1.5:
                    f_vedges.add((px, py))
                elif (by1 - by0) >= 18.0 and p.y >= by1 - 1.5:
                    f_vedges.add((px, py - G))

    for lb in dr.labels:
        if lb.net != snet:
            f_pts.add(_pt_q((lb.x, lb.y)))
    for w in dr.wires:
        if not w.net or w.net == snet or len(w.pts) < 2:
            continue
        for a, b in zip(w.pts, w.pts[1:]):
            ax, ay = _pt_q(a)
            bx, by = _pt_q(b)
            f_pts.add((ax, ay))
            f_pts.add((bx, by))
            if ay == by and ax != bx:
                lo, hi = (ax, bx) if ax < bx else (bx, ax)
                for xx in range(lo, hi, G):
                    f_hedges.add((xx, ay))
            elif ax == bx and ay != by:
                lo, hi = (ay, by) if ay < by else (by, ay)
                for yy in range(lo, hi, G):
                    f_vedges.add((ax, yy))
    return f_boxes, f_pts, f_hedges, f_vedges


def _edges_fast_clear(
    added_edges: set[tuple[tuple[int, int], tuple[int, int]]],
    f_boxes: list[tuple[float, float, float, float]],
    f_pts: set[tuple[int, int]],
    f_hedges: set[tuple[int, int]],
    f_vedges: set[tuple[int, int]],
) -> bool:
    for a, b in added_edges:
        if a in f_pts or b in f_pts:
            return False
        if a[1] == b[1]:
            x0, y = min(a[0], b[0]), a[1]
            if (x0, y) in f_hedges:
                return False
            for bx0, by0, bx1, by1 in f_boxes:
                if by0 < y < by1 and max(float(x0), bx0) < min(float(x0 + G), bx1):
                    return False
        else:
            x, y0 = a[0], min(a[1], b[1])
            if (x, y0) in f_vedges:
                return False
            for bx0, by0, bx1, by1 in f_boxes:
                if bx0 < x < bx1 and max(float(y0), by0) < min(float(y0 + G), by1):
                    return False
    return True


def unify_rail_buses_extended(dr: Drawing, c: Circuit | None = None) -> Drawing:
    """Extend unobstructed top `power` and bottom `ground` markers at varying heights onto single horizontal rail bars."""
    from .engine7 import unify_rail_buses

    cur = unify_rail_buses(dr, c)
    if not cur.devices or len(cur.devices) < 2 or len(cur.labels) < 2 or abs(float(cur.unit or 10.0) - 10.0) > 0.5:
        return cur

    orig_comps = _net_piece_state(cur)
    cur_cx = len(crossing_points(cur))
    cur_warns = _warn_count(dc_check(cur))
    cur_sp = self_penetration_and_bad_entry_count(cur)

    for kind_r in ("ground", "power"):
        by_net: dict[str, list[DLabel]] = {}
        for lb in cur.labels:
            if lb.kind == kind_r and lb.net and _is_clean_grid_net(cur, lb.net):
                by_net.setdefault(lb.net, []).append(lb)
        for rnet, labs in sorted(by_net.items()):
            if len(labs) < 2:
                continue
            dev_ys = [p.y for d in cur.devices.values() for p in d.pins.values()]
            if not dev_ys:
                continue
            min_dev_y, max_dev_y = min(dev_ys), max(dev_ys)

            y_ext = _q(max(lb.y for lb in labs)) if kind_r == "ground" else _q(min(lb.y for lb in labs))
            if kind_r == "ground" and y_ext < max_dev_y - 20:
                continue
            if kind_r == "power" and y_ext > min_dev_y + 20:
                continue

            f_boxes, f_pts, f_hedges, f_vedges = _build_foreign_obstacles(cur, rnet)

            for extra_pad in (0, G):
                y_bus = y_ext + extra_pad if kind_r == "ground" else y_ext - extra_pad
                edges_base = _net_unit_edges(cur, rnet)
                merged_labs: list[DLabel] = []
                stem_edges: set[tuple[tuple[int, int], tuple[int, int]]] = set()
                for lb in labs:
                    lx, ly = _pt_q((lb.x, lb.y))
                    lo_y, hi_y = (ly, y_bus) if ly <= y_bus else (y_bus, ly)
                    v_segs = {((lx, yy), (lx, yy + G)) for yy in range(lo_y, hi_y, G)}
                    if _edges_fast_clear(v_segs - edges_base, f_boxes, f_pts, f_hedges, f_vedges):
                        # Also disallow crossing any foreign horizontal wire on rail extensions
                        if not any((lx - G, yy) in f_hedges or (lx, yy) in f_hedges for yy in range(lo_y + G, hi_y, G)):
                            merged_labs.append(lb)
                            stem_edges |= v_segs

                if len(merged_labs) < 2:
                    continue
                xs = sorted({_q(lb.x) for lb in merged_labs})
                if len(xs) < 2 or xs[-1] - xs[0] < G:
                    continue

                drop_coords = {_pt_q((lb.x, lb.y)) for lb in merged_labs}
                best_done = None
                for lo_x, hi_x in ((xs[0], xs[-1]),):
                    bus_segs = {((xx, y_bus), (xx + G, y_bus)) for xx in range(lo_x, hi_x, G)}
                    if not _edges_fast_clear((bus_segs | stem_edges) - edges_base, f_boxes, f_pts, f_hedges, f_vedges):
                        continue
                    c_try = copy.deepcopy(cur)
                    c_try.labels = [
                        lb
                        for lb in c_try.labels
                        if not (lb.kind == kind_r and lb.net == rnet and _pt_q((lb.x, lb.y)) in drop_coords)
                    ]
                    mid_x = _q(0.5 * (xs[0] + xs[-1]))
                    cand_xs = [mid_x] + sorted(xs, key=lambda v: abs(v - mid_x))
                    chosen_x = mid_x
                    for cx_t in cand_xs:
                        if not any(
                            lb.net != rnet and abs(lb.y - y_bus) <= 22.0 and abs(lb.x - cx_t) <= 30.0
                            for lb in c_try.labels
                        ):
                            chosen_x = cx_t
                            break
                    c_try.labels.append(DLabel(rnet, float(chosen_x), float(y_bus), kind_r, merged_labs[0].text or rnet))
                    ws, js = _edges_to_dwires(c_try, rnet, edges_base | stem_edges | bus_segs)
                    c_try.wires = [w for w in c_try.wires if w.net != rnet] + ws
                    c_try.junctions = [j for j in c_try.junctions if j[2] != rnet] + js
                    ok, n_cx, _n_bd, n_w = _accept_edit(
                        c_try, orig_comps, cur_cx, cur_warns, allow_rail_merge={rnet}, max_self_pen=cur_sp
                    )
                    if ok:
                        best_done = (c_try, n_cx, n_w)
                        break
                if best_done is not None:
                    cur, cur_cx, cur_warns = best_done[0], best_done[1], best_done[2]
                    cur_sp = min(cur_sp, self_penetration_and_bad_entry_count(cur))
                    orig_comps = _net_piece_state(cur)
                    break
    return cur


def flatten_bottom_sink_buses(dr: Drawing, c: Circuit | None = None) -> Drawing:
    """Flatten multi-branch bottom diode-connected sink nets (e.g. Q1..Q4 collector+base common bus) to eliminate U-loops."""
    if not dr.devices or abs(float(dr.unit or 10.0) - 10.0) > 0.5:
        return dr

    cur = dr
    orig_comps = _net_piece_state(cur)
    cur_cx = len(crossing_points(cur))
    cur_bds = len(bend_points(cur))
    cur_warns = _warn_count(dc_check(cur))
    cur_sp = self_penetration_and_bad_entry_count(cur)

    all_pin_ys = [p.y for dv in cur.devices.values() for p in dv.pins.values()]
    if not all_pin_ys:
        return cur
    max_pin_y = max(all_pin_ys)

    by_net_devs: dict[str, list[tuple[str, str, int, int]]] = {}
    for nm, dv in cur.devices.items():
        for role, p in dv.pins.items():
            if p.net and not (is_ground(p.net) or is_supply(p.net)):
                by_net_devs.setdefault(p.net, []).append((nm, role, _q(p.x), _q(p.y)))

    for snet, plist in sorted(by_net_devs.items()):
        if not _is_clean_grid_net(cur, snet):
            continue
        if any(lb.net == snet for lb in cur.labels):
            continue
        dev_names = sorted({nm for nm, *_ in plist})
        if len(dev_names) < 3:
            continue
        if any(py < max_pin_y - 70 for _nm, _r, _px, py in plist):
            continue
        if not all(cur.devices[nm].kind in ("pnp", "npn", "nmos", "pmos") for nm in dev_names):
            continue

        y_bus = _q(max(py for _nm, _r, _px, py in plist)) + G
        e_new: set[tuple[tuple[int, int], tuple[int, int]]] = set()
        drop_xs: list[int] = []
        for nm in dev_names:
            dv = cur.devices[nm]
            s_pins = [(r, _q(p.x), _q(p.y)) for r, p in dv.pins.items() if p.net == snet]
            cx_d = dv.center()[0]
            for r, px, py in s_pins:
                if r in ("c", "e", "d", "s"):
                    for yy in range(py, y_bus, G):
                        e_new.add(((px, yy), (px, yy + G)))
                    drop_xs.append(px)
                else:
                    dx = -G if px < cx_d else G
                    x_out = px + dx
                    e_new.add(((min(px, x_out), py), (max(px, x_out), py)))
                    for yy in range(py, y_bus, G):
                        e_new.add(((x_out, yy), (x_out, yy + G)))
                    drop_xs.append(x_out)

        if len(drop_xs) < 2:
            continue
        x_lo, x_hi = min(drop_xs), max(drop_xs)
        for xx in range(x_lo, x_hi, G):
            e_new.add(((xx, y_bus), (xx + G, y_bus)))

        f_boxes, f_pts, f_hedges, f_vedges = _build_foreign_obstacles(cur, snet)
        if not _edges_fast_clear(e_new, f_boxes, f_pts, f_hedges, f_vedges):
            continue

        cand = copy.deepcopy(cur)
        ws, js = _edges_to_dwires(cand, snet, e_new)
        cand.wires = [w for w in cand.wires if w.net != snet] + ws
        cand.junctions = [j for j in cand.junctions if j[2] != snet] + js
        ok, n_cx, n_bd, n_w = _accept_edit(cand, orig_comps, cur_cx, cur_warns, max_self_pen=cur_sp)
        if ok and n_bd < cur_bds:
            cur, cur_cx, cur_bds, cur_warns = cand, n_cx, n_bd, n_w
            cur_sp = min(cur_sp, self_penetration_and_bad_entry_count(cur))
            orig_comps = _net_piece_state(cur)
    return cur


def _try_shift_h_run(
    cur: Drawing,
    snet: str,
    edges: set[tuple[tuple[int, int], tuple[int, int]]],
    xa: int,
    xb: int,
    y_from: int,
    y_to: int,
    prot: set[tuple[int, int]],
    obs: tuple,
    orig_comps: dict[str, int],
    cur_cx: int,
    cur_bds: int,
    cur_warns: int,
    cur_sp: int = 0,
    allow_t_merge: bool = False,
) -> tuple[Drawing, int, int, int] | None:
    if xa >= xb or y_from == y_to or abs(y_to - y_from) > 50:
        return None
    adj: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for u, v in edges:
        adj.setdefault(u, []).append(v)
        adj.setdefault(v, []).append(u)

    # Identify degree-1 movable perimeter `port` labels at `(xa, y_from)` or `(xb, y_from)` when `allow_t_merge`
    pin_pts = {_pt_q((p.x, p.y)) for dv in cur.devices.values() for p in dv.pins.values() if p.net == snet}
    movable_port_ends: dict[int, int] = {}
    if allow_t_merge:
        for idx_lb, lb in enumerate(cur.labels):
            if lb.kind == "port" and lb.net == snet and abs(lb.y) < 950.0:
                lpt = _pt_q((lb.x, lb.y))
                if lpt in ((xa, y_from), (xb, y_from)) and lpt not in pin_pts and len(adj.get(lpt, ())) == 1:
                    if not any(
                        k2 != idx_lb and abs(l2.y - y_to) <= 20.0 and abs(l2.x - lpt[0]) <= 50.0
                        for k2, l2 in enumerate(cur.labels)
                    ):
                        movable_port_ends[lpt[0]] = idx_lb

    prot_eff = prot - {(xp, y_from) for xp in movable_port_ends}

    for x in range(xa + G, xb, G):
        pt = (x, y_from)
        if pt in prot_eff:
            return None
        v_nbs = [nb for nb in adj.get(pt, ()) if nb[0] == x]
        if v_nbs:
            if not allow_t_merge:
                return None
            # Allow pure one-sided vertical T-stems (e.g. `M7.d` at `(100, 160)->(100, 170)`) to extend/retract cleanly
            if len(v_nbs) > 1:
                return None

    e_new = set(edges)
    for x in range(xa, xb, G):
        e_new.discard(((x, y_from), (x + G, y_from)))
    for x in range(xa, xb, G):
        e_new.add(((x, y_to), (x + G, y_to)))

    lo_y, hi_y = (y_from, y_to) if y_from < y_to else (y_to, y_from)
    # Adjust any interior vertical T-stems along `(xa + G .. xb - G)`
    for x in range(xa + G, xb, G):
        v_nbs = [nb for nb in adj.get((x, y_from), ()) if nb[0] == x]
        if len(v_nbs) == 1:
            for yy in range(lo_y, hi_y, G):
                seg_i = ((x, yy), (x, yy + G))
                if seg_i in e_new:
                    e_new.remove(seg_i)
                else:
                    e_new.add(seg_i)

    for x_end in (xa, xb):
        if x_end in movable_port_ends:
            continue
        has_other_at_from = (
            ((x_end, y_from) in prot_eff)
            or any(nb[1] == y_from and not (xa <= nb[0] <= xb) for nb in adj.get((x_end, y_from), ()))
            or any(nb[0] == x_end for nb in adj.get((x_end, y_from), ()))
        )
        if not has_other_at_from:
            continue
        for yy in range(lo_y, hi_y, G):
            seg = ((x_end, yy), (x_end, yy + G))
            if seg in e_new:
                has_opp_v = any(
                    nb[0] == x_end and (nb[1] < y_from if y_to > y_from else nb[1] > y_from)
                    for nb in adj.get((x_end, y_from), ())
                )
                if (
                    (x_end, y_from) not in prot_eff
                    and not has_opp_v
                    and not any(nb[1] == y_from and not (xa <= nb[0] <= xb) for nb in adj.get((x_end, y_from), ()))
                ):
                    e_new.remove(seg)
            else:
                e_new.add(seg)

    if not _edges_fast_clear(e_new - edges, *obs):
        return None

    cand = copy.deepcopy(cur)
    for xp, idx_lb in movable_port_ends.items():
        lb_old = cand.labels[idx_lb]
        cand.labels[idx_lb] = DLabel(lb_old.net, float(xp), float(y_to), lb_old.kind, lb_old.text, lb_old.direction)
    old_j_cnt = sum(1 for j in cur.junctions if j[2] == snet)
    ws, js = _edges_to_dwires(cand, snet, e_new)
    cand.wires = [w for w in cand.wires if w.net != snet] + ws
    cand.junctions = [j for j in cand.junctions if j[2] != snet] + js
    ok, n_cx, n_bd, n_w = _accept_edit(cand, orig_comps, cur_cx, cur_warns, max_self_pen=cur_sp)
    if ok and (
        n_w < cur_warns
        or n_bd < cur_bds
        or (n_bd == cur_bds and n_cx < cur_cx)
        or (allow_t_merge and n_bd <= cur_bds and n_cx <= cur_cx and len(js) < old_j_cnt)
    ):
        return cand, n_cx, n_bd, n_w
    return None


def _try_shift_v_run(
    cur: Drawing,
    snet: str,
    edges: set[tuple[tuple[int, int], tuple[int, int]]],
    ya: int,
    yb: int,
    x_from: int,
    x_to: int,
    prot: set[tuple[int, int]],
    obs: tuple,
    orig_comps: dict[str, tuple[int, int, int]],
    cur_cx: int,
    cur_bds: int,
    cur_warns: int,
    cur_sp: int = 0,
    allow_t_merge: bool = False,
) -> tuple[Drawing, int, int, int] | None:
    if ya >= yb or x_from == x_to or abs(x_to - x_from) > 50:
        return None
    adj: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for u, v in edges:
        adj.setdefault(u, []).append(v)
        adj.setdefault(v, []).append(u)

    for y in range(ya + G, yb, G):
        pt = (x_from, y)
        if pt in prot or any(nb[1] == y for nb in adj.get(pt, ())):
            return None

    e_new = set(edges)
    for y in range(ya, yb, G):
        e_new.discard(((x_from, y), (x_from, y + G)))
    for y in range(ya, yb, G):
        e_new.add(((x_to, y), (x_to, y + G)))

    lo_x, hi_x = (x_from, x_to) if x_from < x_to else (x_to, x_from)
    for y_end in (ya, yb):
        has_other_at_from = (
            ((x_from, y_end) in prot)
            or any(nb[0] == x_from and not (ya <= nb[1] <= yb) for nb in adj.get((x_from, y_end), ()))
            or any(nb[1] == y_end for nb in adj.get((x_from, y_end), ()))
        )
        if not has_other_at_from:
            continue
        for xx in range(lo_x, hi_x, G):
            seg = ((xx, y_end), (xx + G, y_end))
            if seg in e_new:
                has_opp_h = any(
                    nb[1] == y_end and (nb[0] < x_from if x_to > x_from else nb[0] > x_from)
                    for nb in adj.get((x_from, y_end), ())
                )
                if (
                    (x_from, y_end) not in prot
                    and not has_opp_h
                    and not any(nb[0] == x_from and not (ya <= nb[1] <= yb) for nb in adj.get((x_from, y_end), ()))
                ):
                    e_new.remove(seg)
            else:
                e_new.add(seg)

    if not _edges_fast_clear(e_new - edges, *obs):
        return None

    cand = copy.deepcopy(cur)
    old_j_cnt = sum(1 for j in cur.junctions if j[2] == snet)
    ws, js = _edges_to_dwires(cand, snet, e_new)
    cand.wires = [w for w in cand.wires if w.net != snet] + ws
    cand.junctions = [j for j in cand.junctions if j[2] != snet] + js
    ok, n_cx, n_bd, n_w = _accept_edit(cand, orig_comps, cur_cx, cur_warns, max_self_pen=cur_sp)
    if ok and (
        n_w < cur_warns
        or n_bd < cur_bds
        or (n_bd == cur_bds and n_cx < cur_cx)
        or (allow_t_merge and n_bd <= cur_bds and n_cx <= cur_cx and len(js) < old_j_cnt)
    ):
        return cand, n_cx, n_bd, n_w
    return None


def eliminate_step_jogs(dr: Drawing, c: Circuit | None = None, min_bends_keep: int = 0) -> Drawing:
    """Iteratively collapse redundant 10–50 px horizontal and vertical Z-jogs and T-steps across all signal nets."""
    if not dr.wires or abs(float(dr.unit or 10.0) - 10.0) > 0.5 or len(dr.devices) > 180:
        return dr

    cur = dr
    orig_comps = _net_piece_state(cur)
    cur_cx = len(crossing_points(cur))
    cur_bds = len(bend_points(cur))
    cur_warns = _warn_count(dc_check(cur))
    cur_sp = self_penetration_and_bad_entry_count(cur)
    small_sheet = len(cur.devices) <= 9

    nets = sorted({w.net for w in cur.wires if w.net and not (is_ground(w.net) or is_supply(w.net))})
    for snet in nets:
        if not _is_clean_grid_net(cur, snet):
            continue
        obs = _build_foreign_obstacles(cur, snet)
        for _iter in range(6):
            if small_sheet and cur_bds <= min_bends_keep and cur_warns == 0:
                break
            require_warn_drop = bool(small_sheet and cur_bds <= min_bends_keep and cur_warns > 0)
            edges = _net_unit_edges(cur, snet)
            if len(edges) < 3:
                break
            prot = _protected_pts(cur, snet)
            ws_tmp, _ = _edges_to_dwires(cur, snet, edges)
            h_runs: list[tuple[int, int, int]] = []
            v_runs: list[tuple[int, int, int]] = []
            for w in ws_tmp:
                (x0, y0), (x1, y1) = _pt_q(w.pts[0]), _pt_q(w.pts[-1])
                if y0 == y1 and x0 != x1:
                    h_runs.append((y0, min(x0, x1), max(x0, x1)))
                elif x0 == x1 and y0 != y1:
                    v_runs.append((x0, min(y0, y1), max(y0, y1)))

            improved = False
            for i in range(len(h_runs)):
                y1, xa1, xb1 = h_runs[i]
                for j in range(i + 1, len(h_runs)):
                    y2, xa2, xb2 = h_runs[j]
                    if not (G <= abs(y1 - y2) <= 50):
                        continue
                    lo_y, hi_y = (y1, y2) if y1 < y2 else (y2, y1)
                    touching_v = any(
                        vy0 <= lo_y and hi_y <= vy1 and (vx in (xa1, xb1) or vx in (xa2, xb2))
                        for vx, vy0, vy1 in v_runs
                    )
                    if not touching_v:
                        continue
                    for xa, xb, yf, yt in ((xa1, xb1, y1, y2), (xa2, xb2, y2, y1)):
                        res = _try_shift_h_run(
                            cur, snet, edges, xa, xb, yf, yt, prot, obs, orig_comps, cur_cx, cur_bds, cur_warns, cur_sp
                        )
                        if res is not None and (not require_warn_drop or res[3] < cur_warns):
                            cur, cur_cx, cur_bds, cur_warns = res
                            cur_sp = min(cur_sp, self_penetration_and_bad_entry_count(cur))
                            improved = True
                            break
                    if improved:
                        break
                if improved:
                    break
            if improved:
                continue

            for i in range(len(v_runs)):
                x1, ya1, yb1 = v_runs[i]
                for j in range(i + 1, len(v_runs)):
                    x2, ya2, yb2 = v_runs[j]
                    if not (G <= abs(x1 - x2) <= 50):
                        continue
                    lo_x, hi_x = (x1, x2) if x1 < x2 else (x2, x1)
                    touching_h = any(
                        hx0 <= lo_x and hi_x <= hx1 and (hy in (ya1, yb1) or hy in (ya2, yb2))
                        for hy, hx0, hx1 in h_runs
                    )
                    if not touching_h:
                        continue
                    for ya, yb, xf, xt in ((ya1, yb1, x1, x2), (ya2, yb2, x2, x1)):
                        res = _try_shift_v_run(
                            cur, snet, edges, ya, yb, xf, xt, prot, obs, orig_comps, cur_cx, cur_bds, cur_warns, cur_sp
                        )
                        if res is not None and (not require_warn_drop or res[3] < cur_warns):
                            cur, cur_cx, cur_bds, cur_warns = res
                            cur_sp = min(cur_sp, self_penetration_and_bad_entry_count(cur))
                            improved = True
                            break
                    if improved:
                        break
                if improved:
                    break
            if not improved:
                break
    return cur


def align_staggered_t_branches(dr: Drawing, c: Circuit | None = None) -> Drawing:
    """Flatten 10-40 px asymmetric staggered T-junction branches (including opposite branches meeting along a
    vertical/horizontal stem into a single collinear 4-way cross-junction) across all nets."""
    if not dr.wires or abs(float(dr.unit or 10.0) - 10.0) > 0.5 or len(dr.devices) > 180:
        return dr

    cur = dr
    orig_comps = _net_piece_state(cur)
    cur_cx = len(crossing_points(cur))
    cur_bds = len(bend_points(cur))
    cur_warns = _warn_count(dc_check(cur))
    cur_sp = self_penetration_and_bad_entry_count(cur)

    for _outer in range(3):
        any_outer = False
        for snet in sorted({w.net for w in cur.wires if w.net}):
            if not _is_clean_grid_net(cur, snet):
                continue
            for _pass in range(4):
                edges = _net_unit_edges(cur, snet)
                if len(edges) < 4:
                    break
                prot = _protected_pts(cur, snet)
                obs = _build_foreign_obstacles(cur, snet)

                improved = False
                # 1. Check horizontal runs attached to opposite sides of a vertical stem within 10..40 px
                h_by_y: dict[int, list[int]] = {}
                for a, b in edges:
                    if a[1] == b[1]:
                        h_by_y.setdefault(a[1], []).append(min(a[0], b[0]))
                h_runs: list[tuple[int, int, int]] = []
                for y, xs in sorted(h_by_y.items()):
                    xs_s = sorted(set(xs))
                    s = xs_s[0]
                    p = xs_s[0]
                    for x in xs_s[1:]:
                        if x == p + G:
                            p = x
                        else:
                            h_runs.append((s, p + G, y))
                            s = p = x
                    h_runs.append((s, p + G, y))

                for i_r, (xa, xb, ya) in enumerate(h_runs):
                    for j_r, (xc, xd, yc) in enumerate(h_runs):
                        if i_r == j_r or ya == yc or abs(ya - yc) > 40:
                            continue
                        if xb == xc or xa == xd:
                            x_stem = xb if xb == xc else xa
                            lo_y, hi_y = (ya, yc) if ya < yc else (yc, ya)
                            if all(((x_stem, yy), (x_stem, yy + G)) in edges for yy in range(lo_y, hi_y, G)):
                                res = _try_shift_h_run(
                                    cur, snet, edges, xa, xb, ya, yc, prot, obs, orig_comps, cur_cx, cur_bds, cur_warns, cur_sp, allow_t_merge=True
                                )
                                if res is None:
                                    res = _try_shift_h_run(
                                        cur, snet, edges, xc, xd, yc, ya, prot, obs, orig_comps, cur_cx, cur_bds, cur_warns, cur_sp, allow_t_merge=True
                                    )
                                if res is not None:
                                    cur, cur_cx, cur_bds, cur_warns = res
                                    cur_sp = min(cur_sp, self_penetration_and_bad_entry_count(cur))
                                    orig_comps = _net_piece_state(cur)
                                    improved = True
                                    any_outer = True
                                    break
                    if improved:
                        break

                if not improved:
                    # 2. Symmetrically check vertical runs attached to opposite sides of a horizontal trunk within 10..40 px
                    v_by_x: dict[int, list[int]] = {}
                    for a, b in edges:
                        if a[0] == b[0]:
                            v_by_x.setdefault(a[0], []).append(min(a[1], b[1]))
                    v_runs: list[tuple[int, int, int]] = []
                    for x, ys in sorted(v_by_x.items()):
                        ys_s = sorted(set(ys))
                        s = ys_s[0]
                        p = ys_s[0]
                        for y in ys_s[1:]:
                            if y == p + G:
                                p = y
                            else:
                                v_runs.append((s, p + G, x))
                                s = p = y
                        v_runs.append((s, p + G, x))
                    for i_r, (ya, yb, xa) in enumerate(v_runs):
                        for j_r, (yc, yd, xc) in enumerate(v_runs):
                            if i_r == j_r or xa == xc or abs(xa - xc) > 40:
                                continue
                            if yb == yc or ya == yd:
                                y_stem = yb if yb == yc else ya
                                lo_x, hi_x = (xa, xc) if xa < xc else (xc, xa)
                                if all(((xx, y_stem), (xx + G, y_stem)) in edges for xx in range(lo_x, hi_x, G)):
                                    res = _try_shift_v_run(
                                        cur, snet, edges, ya, yb, xa, xc, prot, obs, orig_comps, cur_cx, cur_bds, cur_warns, cur_sp, allow_t_merge=True
                                    )
                                    if res is None:
                                        res = _try_shift_v_run(
                                            cur, snet, edges, yc, yd, xc, xa, prot, obs, orig_comps, cur_cx, cur_bds, cur_warns, cur_sp, allow_t_merge=True
                                        )
                                    if res is not None:
                                        cur, cur_cx, cur_bds, cur_warns = res
                                        cur_sp = min(cur_sp, self_penetration_and_bad_entry_count(cur))
                                        orig_comps = _net_piece_state(cur)
                                        improved = True
                                        any_outer = True
                                        break
                        if improved:
                            break
                if not improved:
                    break
        if not any_outer:
            break
    return cur


def align_collinear_ports(dr: Drawing, c: Circuit | None = None, min_bends_keep: int = 0) -> Drawing:
    """Slide degree-1 boundary port glyphs (`n2s_iopin`/`ipin`/`opin`) with multi-bend Z-doglegs, 1-pin L-doglegs,
    outer-column vertical-hook ports, or explicit `jog` warnings onto collinear straight outward stubs."""
    if not dr.labels or abs(float(dr.unit or 10.0) - 10.0) > 0.5 or len(dr.devices) > 180:
        return dr

    cur = dr
    orig_comps = _net_piece_state(cur)
    cur_cx = len(crossing_points(cur))
    cur_bds = len(bend_points(cur))
    cur_warns = _warn_count(dc_check(cur))
    cur_sp = self_penetration_and_bad_entry_count(cur)
    dev_pin_xs = [p.x for dv in cur.devices.values() for p in dv.pins.values()]
    min_dev_x = min(dev_pin_xs, default=0.0)
    max_dev_x = max(dev_pin_xs, default=0.0)
    mid_dev_x = 0.5 * (min_dev_x + max_dev_x)

    for idx_l in range(len(cur.labels)):
        lb = cur.labels[idx_l]
        if lb.kind != "port" or not lb.net or is_ground(lb.net) or is_supply(lb.net):
            continue
        pnet = lb.net
        if not _is_clean_grid_net(cur, pnet):
            continue
        edges = _net_unit_edges(cur, pnet)
        if not edges:
            continue
        adj: dict[tuple[int, int], list[tuple[int, int]]] = {}
        for u, v in edges:
            adj.setdefault(u, []).append(v)
            adj.setdefault(v, []).append(u)

        p0 = _pt_q((lb.x, lb.y))
        if len(adj.get(p0, ())) != 1:
            continue
        other_prot = {
            _pt_q((p.x, p.y)) for dv in cur.devices.values() for p in dv.pins.values() if p.net == pnet
        } | {
            _pt_q((l2.x, l2.y)) for k2, l2 in enumerate(cur.labels) if k2 != idx_l and l2.net == pnet
        }
        chain_edges: list[tuple[tuple[int, int], tuple[int, int]]] = []
        prev, node = p0, adj[p0][0]
        chain_edges.append((p0, node) if p0 <= node else (node, p0))
        bends_in_chain = 0
        dx_prev, dy_prev = node[0] - p0[0], node[1] - p0[1]
        while node not in other_prot and len(adj.get(node, ())) == 2:
            nxt = adj[node][0] if adj[node][1] == prev else adj[node][1]
            dx_n, dy_n = nxt[0] - node[0], nxt[1] - node[1]
            if (dx_n, dy_n) != (dx_prev, dy_prev):
                bends_in_chain += 1
            chain_edges.append((node, nxt) if node <= nxt else (nxt, node))
            prev, node = node, nxt
            dx_prev, dy_prev = dx_n, dy_n

        if bends_in_chain == 0:
            continue
        ax, ay = node
        is_single_pin_port = len(other_prot) == 1
        is_outer_col_port = bool(
            (max_dev_x - min_dev_x >= 120.0)
            and (ax <= min_dev_x + 50.0 or ax >= max_dev_x - 50.0)
            and abs(p0[1] - ay) >= 30
        )
        has_jog_now = any(
            f.get("code") == "jog" and f"net {pnet} " in (f.get("message") or "")
            for f in dc_check(cur)
        )
        always_allow = bool(bends_in_chain >= 2 or is_single_pin_port or is_outer_col_port or has_jog_now)
        if not always_allow:
            if cur_bds <= min_bends_keep and cur_warns == 0:
                continue
            step_off = min(abs(p0[0] - ax), abs(p0[1] - ay))
            if len(cur.devices) < 10 or step_off > 20 or len(other_prot) > 1 or cur_bds <= max(min_bends_keep, 7):
                continue

        obs = _build_foreign_obstacles(cur, pnet)
        if abs(ax - mid_dev_x) >= 25.0:
            prefer_left = ax < mid_dev_x
        else:
            prefer_left = p0[0] <= ax
        dirs = [(-G, 0), (G, 0)] if prefer_left else [(G, 0), (-G, 0)]
        best = None
        for ux, uy in dirs:
            for k_len in (5, 6, 4, 3, 2):
                nx, ny = ax + ux * k_len, ay + uy * k_len
                if any(
                    (dv.bbox if dv.bbox else device_box(dv, 10.0))[0] - 8.0 <= nx <= (dv.bbox if dv.bbox else device_box(dv, 10.0))[2] + 8.0
                    and (dv.bbox if dv.bbox else device_box(dv, 10.0))[1] - 8.0 <= ny <= (dv.bbox if dv.bbox else device_box(dv, 10.0))[3] + 8.0
                    for dv in cur.devices.values()
                ):
                    continue
                if any(
                    k2 != idx_l and abs(l2.y - ny) <= 18.0 and abs(l2.x - nx) <= 35.0
                    for k2, l2 in enumerate(cur.labels)
                ):
                    continue
                new_stub = set()
                for step_i in range(k_len):
                    pa = (ax + ux * step_i, ay + uy * step_i)
                    pb = (ax + ux * (step_i + 1), ay + uy * (step_i + 1))
                    new_stub.add((pa, pb) if pa <= pb else (pb, pa))
                if not _edges_fast_clear(new_stub - edges, *obs):
                    continue
                e_try = (set(edges) - set(chain_edges)) | new_stub
                cand = copy.deepcopy(cur)
                cand.labels[idx_l] = DLabel(lb.net, float(nx), float(ny), lb.kind, lb.text)
                ws, js = _edges_to_dwires(cand, pnet, e_try)
                cand.wires = [w for w in cand.wires if w.net != pnet] + ws
                cand.junctions = [j for j in cand.junctions if j[2] != pnet] + js
                ok, n_cx, n_bd, n_w = _accept_edit(cand, orig_comps, cur_cx, cur_warns, max_self_pen=cur_sp)
                if ok and (n_cx < cur_cx or n_bd < cur_bds or n_w < cur_warns):
                    best = (cand, n_cx, n_bd, n_w)
                    break
            if best is not None:
                break
        if best is not None:
            cur, cur_cx, cur_bds, cur_warns = best
            cur_sp = min(cur_sp, self_penetration_and_bad_entry_count(cur))
            orig_comps = _net_piece_state(cur)
    return cur


def center_rail_markers_away_from_junctions(dr: Drawing, c: Circuit | None = None) -> Drawing:
    """When a single `power`/`ground` marker sits on a horizontal rail bar within <=25 px of a T-junction dot,
    slide it cleanly to the bar midpoint (away from solder dots and other labels) without altering bend count."""
    if not dr.labels or abs(float(dr.unit or 10.0) - 10.0) > 0.5:
        return dr

    cur = dr
    orig_comps = _net_piece_state(cur)
    cur_cx = len(crossing_points(cur))
    cur_bds = len(bend_points(cur))
    cur_warns = _warn_count(dc_check(cur))
    cur_sp = self_penetration_and_bad_entry_count(cur)

    for kind_r in ("power", "ground"):
        by_net: dict[str, list[int]] = {}
        for idx_l, lb in enumerate(cur.labels):
            if lb.kind == kind_r and lb.net and _is_clean_grid_net(cur, lb.net):
                by_net.setdefault(lb.net, []).append(idx_l)
        for rnet, idxs in sorted(by_net.items()):
            if len(idxs) != 1:
                continue
            idx_l = idxs[0]
            lb = cur.labels[idx_l]
            lx, ly = _pt_q((lb.x, lb.y))
            edges = _net_unit_edges(cur, rnet)
            if not edges:
                continue
            adj: dict[tuple[int, int], list[tuple[int, int]]] = {}
            for u, v in edges:
                adj.setdefault(u, []).append(v)
                adj.setdefault(v, []).append(u)
            nbs = adj.get((lx, ly), [])
            # Only slide if `(lx, ly)` sits purely along a horizontal span (no vertical branch or device pin at lx,ly)
            if len(nbs) != 2 or not (nbs[0][1] == ly == nbs[1][1]):
                continue
            if any(_pt_q((p.x, p.y)) == (lx, ly) for dv in cur.devices.values() for p in dv.pins.values() if p.net == rnet):
                continue
            # Walk full connected horizontal rail span `[x_lo .. x_hi]` at `y == ly`
            x_lo, x_hi = lx, lx
            while ((x_lo - G, ly), (x_lo, ly)) in edges:
                x_lo -= G
            while ((x_hi, ly), (x_hi + G, ly)) in edges:
                x_hi += G
            if x_hi - x_lo < 80:
                continue
            j_xs = [
                _q(jx)
                for jx, jy, jn in cur.junctions
                if abs(jy - ly) <= 2.0 and x_lo <= jx <= x_hi
            ]
            mid_x = _q(0.5 * (x_lo + x_hi))
            near_dot = any(abs(lx - jx) <= 25 for jx in j_xs)
            off_center = abs(lx - mid_x) >= 30
            if not (near_dot or off_center):
                continue
            cand_xs = sorted(
                range(x_lo + 2 * G, x_hi - G, G),
                key=lambda xx: abs(xx - mid_x),
            )
            chosen_x = None
            for xx in cand_xs:
                if any(abs(xx - jx) < 25 for jx in j_xs):
                    continue
                if any(
                    k2 != idx_l and abs(l2.y - ly) <= 22.0 and abs(l2.x - xx) <= 30.0
                    for k2, l2 in enumerate(cur.labels)
                ):
                    continue
                chosen_x = xx
                break
            if chosen_x is None or chosen_x == lx:
                continue
            cand = copy.deepcopy(cur)
            cand.labels[idx_l] = DLabel(lb.net, float(chosen_x), float(ly), lb.kind, lb.text)
            ws, js = _edges_to_dwires(cand, rnet, edges)
            cand.wires = [w for w in cand.wires if w.net != rnet] + ws
            cand.junctions = [j for j in cand.junctions if j[2] != rnet] + js
            ok, n_cx, n_bd, n_w = _accept_edit(cand, orig_comps, cur_cx, cur_warns, max_self_pen=cur_sp)
            if ok and n_bd == cur_bds:
                cur, cur_cx, cur_bds, cur_warns = cand, n_cx, n_bd, n_w
                orig_comps = _net_piece_state(cur)
    return cur


def straighten_single_pin_rail_stubs(dr: Drawing, c: Circuit | None = None) -> Drawing:
    """When a `ground` or `power` marker connects to a single device pin via an L-bend dogleg, snap it straight
    vertically (`(px, py + k*G)` for ground, `(px, py - k*G)` for power) with zero bends."""
    if not dr.labels or abs(float(dr.unit or 10.0) - 10.0) > 0.5 or len(dr.devices) > 180:
        return dr

    cur = dr
    orig_comps = _net_piece_state(cur)
    cur_cx = len(crossing_points(cur))
    cur_bds = len(bend_points(cur))
    cur_warns = _warn_count(dc_check(cur))
    cur_sp = self_penetration_and_bad_entry_count(cur)

    for idx_l in range(len(cur.labels)):
        lb = cur.labels[idx_l]
        if lb.kind not in ("ground", "power") or not lb.net:
            continue
        rnet = lb.net
        if not _is_clean_grid_net(cur, rnet):
            continue
        pin_pts = [_pt_q((p.x, p.y)) for dv in cur.devices.values() for p in dv.pins.values() if p.net == rnet]
        other_active_labs = [
            k2 for k2, l2 in enumerate(cur.labels) if k2 != idx_l and l2.net == rnet and l2.kind != "port"
        ]
        if len(pin_pts) != 1 or other_active_labs:
            continue
        px, py = pin_pts[0]
        lx, ly = _pt_q((lb.x, lb.y))
        if lx == px:
            continue
        obs = _build_foreign_obstacles(cur, rnet)
        uy = G if lb.kind == "ground" else -G
        for k_len in (1, 2, 3):
            ny = py + uy * k_len
            if any(
                (dv.bbox if dv.bbox else device_box(dv, 10.0))[0] - 4.0 <= px <= (dv.bbox if dv.bbox else device_box(dv, 10.0))[2] + 4.0
                and (dv.bbox if dv.bbox else device_box(dv, 10.0))[1] - 4.0 <= ny <= (dv.bbox if dv.bbox else device_box(dv, 10.0))[3] + 4.0
                for dv in cur.devices.values()
            ):
                continue
            new_stub = set()
            for step_i in range(k_len):
                pa = (px, py + uy * step_i)
                pb = (px, py + uy * (step_i + 1))
                new_stub.add((pa, pb) if pa <= pb else (pb, pa))
            if not _edges_fast_clear(new_stub, *obs):
                continue
            cand = copy.deepcopy(cur)
            cand.labels[idx_l] = DLabel(lb.net, float(px), float(ny), lb.kind, lb.text)
            ws, js = _edges_to_dwires(cand, rnet, new_stub)
            cand.wires = [w for w in cand.wires if w.net != rnet] + ws
            cand.junctions = [j for j in cand.junctions if j[2] != rnet] + js
            ok, n_cx, n_bd, n_w = _accept_edit(cand, orig_comps, cur_cx, cur_warns, max_self_pen=cur_sp)
            if ok and n_bd < cur_bds:
                cur, cur_cx, cur_bds, cur_warns = cand, n_cx, n_bd, n_w
                cur_sp = min(cur_sp, self_penetration_and_bad_entry_count(cur))
                orig_comps = _net_piece_state(cur)
                break
    return cur


def detach_inline_wire_ports(dr: Drawing, c: Circuit | None = None) -> Drawing:
    """When a `port` (`iopin`/`ipin`/`opin`) sits inline on a degree >= 2 wire vertex (threading the wire straight
    through the hollow port circle), move it onto a clean perpendicular T-stub."""
    if not dr.labels or abs(float(dr.unit or 10.0) - 10.0) > 0.5 or len(dr.devices) > 180:
        return dr

    cur = dr
    orig_comps = _net_piece_state(cur)
    cur_cx = len(crossing_points(cur))
    cur_warns = _warn_count(dc_check(cur))
    cur_sp = self_penetration_and_bad_entry_count(cur)
    if cur_sp == 0:
        return cur

    for idx_l in range(len(cur.labels)):
        lb = cur.labels[idx_l]
        if lb.kind != "port" or not lb.net or is_ground(lb.net) or is_supply(lb.net):
            continue
        pnet = lb.net
        if not _is_clean_grid_net(cur, pnet):
            continue
        edges = _net_unit_edges(cur, pnet)
        if not edges:
            continue
        adj: dict[tuple[int, int], list[tuple[int, int]]] = {}
        for u, v in edges:
            adj.setdefault(u, []).append(v)
            adj.setdefault(v, []).append(u)
        lx, ly = _pt_q((lb.x, lb.y))
        nbs = adj.get((lx, ly), [])
        if len(nbs) < 2:
            continue

        obs = _build_foreign_obstacles(cur, pnet)
        is_horiz_span = all(nb[1] == ly for nb in nbs)
        best = None
        if is_horiz_span:
            x_lo, x_hi = lx, lx
            while ((x_lo - G, ly), (x_lo, ly)) in edges:
                x_lo -= G
            while ((x_hi, ly), (x_hi + G, ly)) in edges:
                x_hi += G
            mid_x = _q(0.5 * (x_lo + x_hi))
            tap_xs = sorted({mid_x, lx, *range(x_lo + G, x_hi, G)}, key=lambda xx: abs(xx - mid_x))
            for x_tap in tap_xs:
                if not (x_lo <= x_tap <= x_hi):
                    continue
                for dy in (1, -1):
                    for k_len in (3, 4, 2):
                        y_p = ly + dy * k_len * G
                        for hx in (-G, G):
                            x_p = x_tap + hx
                            if any(
                                (dv.bbox if dv.bbox else device_box(dv, 10.0))[0] - 8.0 <= x_p <= (dv.bbox if dv.bbox else device_box(dv, 10.0))[2] + 8.0
                                and (dv.bbox if dv.bbox else device_box(dv, 10.0))[1] - 8.0 <= y_p <= (dv.bbox if dv.bbox else device_box(dv, 10.0))[3] + 8.0
                                for dv in cur.devices.values()
                            ):
                                continue
                            if any(
                                k2 != idx_l and abs(l2.y - y_p) <= 18.0 and abs(l2.x - x_p) <= 35.0
                                for k2, l2 in enumerate(cur.labels)
                            ):
                                continue
                            new_stub = set()
                            for si in range(k_len):
                                pa = (x_tap, ly + dy * si * G)
                                pb = (x_tap, ly + dy * (si + 1) * G)
                                new_stub.add((pa, pb) if pa <= pb else (pb, pa))
                            pa_h, pb_h = (x_tap, y_p), (x_p, y_p)
                            new_stub.add((pa_h, pb_h) if pa_h <= pb_h else (pb_h, pa_h))
                            if not _edges_fast_clear(new_stub - edges, *obs):
                                continue
                            cand = copy.deepcopy(cur)
                            cand.labels[idx_l] = DLabel(lb.net, float(x_p), float(y_p), lb.kind, lb.text)
                            ws, js = _edges_to_dwires(cand, pnet, set(edges) | new_stub)
                            cand.wires = [w for w in cand.wires if w.net != pnet] + ws
                            cand.junctions = [j for j in cand.junctions if j[2] != pnet] + js
                            n_sp = self_penetration_and_bad_entry_count(cand)
                            ok, n_cx, _n_bd, n_w = _accept_edit(cand, orig_comps, cur_cx, cur_warns, max_self_pen=cur_sp)
                            if ok and n_sp < cur_sp:
                                best = (cand, n_cx, n_w, n_sp)
                                break
                        if best is not None:
                            break
                    if best is not None:
                        break
                if best is not None:
                    break
        else:
            for dx in (-1, 1):
                for k_len in (4, 3, 2):
                    x_p, y_p = lx + dx * k_len * G, ly
                    if any(
                        (dv.bbox if dv.bbox else device_box(dv, 10.0))[0] - 8.0 <= x_p <= (dv.bbox if dv.bbox else device_box(dv, 10.0))[2] + 8.0
                        and (dv.bbox if dv.bbox else device_box(dv, 10.0))[1] - 8.0 <= y_p <= (dv.bbox if dv.bbox else device_box(dv, 10.0))[3] + 8.0
                        for dv in cur.devices.values()
                    ):
                        continue
                    new_stub = set()
                    for si in range(k_len):
                        pa = (lx + dx * si * G, ly)
                        pb = (lx + dx * (si + 1) * G, ly)
                        new_stub.add((pa, pb) if pa <= pb else (pb, pa))
                    if not _edges_fast_clear(new_stub - edges, *obs):
                        continue
                    cand = copy.deepcopy(cur)
                    cand.labels[idx_l] = DLabel(lb.net, float(x_p), float(y_p), lb.kind, lb.text)
                    ws, js = _edges_to_dwires(cand, pnet, set(edges) | new_stub)
                    cand.wires = [w for w in cand.wires if w.net != pnet] + ws
                    cand.junctions = [j for j in cand.junctions if j[2] != pnet] + js
                    n_sp = self_penetration_and_bad_entry_count(cand)
                    ok, n_cx, _n_bd, n_w = _accept_edit(cand, orig_comps, cur_cx, cur_warns, max_self_pen=cur_sp)
                    if ok and n_sp < cur_sp:
                        best = (cand, n_cx, n_w, n_sp)
                        break
                if best is not None:
                    break

        if best is not None:
            cur, cur_cx, cur_warns, cur_sp = best
            orig_comps = _net_piece_state(cur)
    return cur


def center_horizontal_span_ports(dr: Drawing, c: Circuit | None = None) -> Drawing:
    """When a `port` (`iopin`) taps an interior horizontal shared-gate/bias span (`x_hi - x_lo >= 120`) far off-center
    (`|ax - mid_x| >= 40`, cramped against one transistor), slide its T-tap cleanly to the span midpoint `mid_x`."""
    if not dr.devices or not dr.labels or abs(float(dr.unit or 10.0) - 10.0) > 0.5 or len(dr.devices) > 180:
        return dr

    dev_boxes = [dv.bbox if dv.bbox else device_box(dv, 10.0) for dv in dr.devices.values()]
    dev_xmin = min(b[0] for b in dev_boxes)
    dev_xmax = max(b[2] for b in dev_boxes)

    cur = dr
    orig_comps = _net_piece_state(cur)
    cur_cx = len(crossing_points(cur))
    cur_bds = len(bend_points(cur))
    cur_warns = _warn_count(dc_check(cur))
    cur_sp = self_penetration_and_bad_entry_count(cur)

    for idx_l in range(len(cur.labels)):
        lb = cur.labels[idx_l]
        if lb.kind != "port" or not lb.net or is_ground(lb.net) or is_supply(lb.net):
            continue
        if not (dev_xmin + 15.0 < lb.x < dev_xmax - 15.0):
            continue
        pnet = lb.net
        if not _is_clean_grid_net(cur, pnet):
            continue
        edges = _net_unit_edges(cur, pnet)
        if not edges:
            continue
        adj: dict[tuple[int, int], list[tuple[int, int]]] = {}
        for u, v in edges:
            adj.setdefault(u, []).append(v)
            adj.setdefault(v, []).append(u)
        p0 = _pt_q((lb.x, lb.y))
        if len(adj.get(p0, ())) != 1:
            continue
        other_prot = {
            _pt_q((p.x, p.y)) for dv in cur.devices.values() for p in dv.pins.values() if p.net == pnet
        } | {
            _pt_q((l2.x, l2.y)) for k2, l2 in enumerate(cur.labels) if k2 != idx_l and l2.net == pnet
        }
        chain_edges: list[tuple[tuple[int, int], tuple[int, int]]] = []
        prev, node = p0, adj[p0][0]
        chain_edges.append((p0, node) if p0 <= node else (node, p0))
        while node not in other_prot and len(adj.get(node, ())) == 2:
            nxt = adj[node][0] if adj[node][1] == prev else adj[node][1]
            chain_edges.append((node, nxt) if node <= nxt else (nxt, node))
            prev, node = node, nxt

        base_edges = set(edges) - set(chain_edges)
        if not base_edges:
            continue
        ax, ay = node
        # Check if `node` sits along a pure horizontal span `[x_lo .. x_hi]` at `y == ay`
        x_lo, x_hi = ax, ax
        while ((x_lo - G, ay), (x_lo, ay)) in base_edges:
            x_lo -= G
        while ((x_hi, ay), (x_hi + G, ay)) in base_edges:
            x_hi += G
        if x_hi - x_lo < 120:
            continue
        mid_x = _q(0.5 * (x_lo + x_hi))
        if ax == mid_x and p0[0] != ax:
            continue

        obs = _build_foreign_obstacles(cur, pnet)
        best = None
        for dy in (1, -1):
            for k_len in (3, 4):
                y_p = ay + dy * k_len * G
                x_p = mid_x - G
                if any(
                    (dv.bbox if dv.bbox else device_box(dv, 10.0))[0] - 12.0 <= x_p <= (dv.bbox if dv.bbox else device_box(dv, 10.0))[2] + 12.0
                    and (dv.bbox if dv.bbox else device_box(dv, 10.0))[1] - 8.0 <= y_p <= (dv.bbox if dv.bbox else device_box(dv, 10.0))[3] + 8.0
                    for dv in cur.devices.values()
                ):
                    continue
                if any(
                    k2 != idx_l and abs(l2.y - y_p) <= 18.0 and abs(l2.x - x_p) <= 45.0
                    for k2, l2 in enumerate(cur.labels)
                ):
                    continue
                new_stub = set()
                for si in range(k_len):
                    pa = (mid_x, ay + dy * si * G)
                    pb = (mid_x, ay + dy * (si + 1) * G)
                    new_stub.add((pa, pb) if pa <= pb else (pb, pa))
                new_stub.add(((x_p, y_p), (mid_x, y_p)))
                if not _edges_fast_clear(new_stub - base_edges, *obs):
                    continue
                cand = copy.deepcopy(cur)
                cand.labels[idx_l] = DLabel(lb.net, float(x_p), float(y_p), lb.kind, lb.text)
                ws, js = _edges_to_dwires(cand, pnet, base_edges | new_stub)
                cand.wires = [w for w in cand.wires if w.net != pnet] + ws
                cand.junctions = [j for j in cand.junctions if j[2] != pnet] + js
                ok, n_cx, n_bd, n_w = _accept_edit(cand, orig_comps, cur_cx, cur_warns, max_self_pen=cur_sp)
                if ok and n_bd <= cur_bds + 1:
                    best = (cand, n_cx, n_bd, n_w)
                    break
            if best is not None:
                break
        if best is not None:
            cur, cur_cx, cur_bds, cur_warns = best
            cur_sp = min(cur_sp, self_penetration_and_bad_entry_count(cur))
            orig_comps = _net_piece_state(cur)
    return cur


def merge_facing_control_rail_ties(dr: Drawing, c: Circuit | None = None) -> Drawing:
    """When two adjacent transistors on the same row have inward-facing gates/bases `(p1, p2)` at the same `y0`
    tied to a common horizontal rail/sink bar `y_bus` via two separate vertical stems, merge them into a single
    horizontal control bridge `(x1, y0)-(x2, y0)` with one centered vertical stem `(mid_x, y0)-(mid_x, y_bus)`."""
    if not dr.devices or len(dr.devices) < 2 or abs(float(dr.unit or 10.0) - 10.0) > 0.5:
        return dr

    cur = dr
    orig_comps = _net_piece_state(cur)
    cur_cx = len(crossing_points(cur))
    cur_warns = _warn_count(dc_check(cur))
    cur_sp = self_penetration_and_bad_entry_count(cur)

    # Group inward-facing control pins by `(net, y0)`
    ctrl_pins: list[tuple[str, int, int, int, str]] = []
    for dname, dv in cur.devices.items():
        if dv.kind not in ("nmos", "pmos", "npn", "pnp", "njfet", "pjfet") or dv.rot != 0:
            continue
        c_role = "g" if "g" in dv.pins else ("b" if "b" in dv.pins and dv.kind in ("npn", "pnp") else None)
        if not c_role:
            continue
        cp = dv.pins[c_role]
        if not cp.net or not _is_clean_grid_net(cur, cp.net):
            continue
        bx0, _by0, bx1, _by1 = dv.bbox if dv.bbox else device_box(dv, 10.0)
        mid_bx = 0.5 * (bx0 + bx1)
        # +1 if control pin sits on right edge (facing right), -1 if on left edge (facing left)
        face_dir = 1 if cp.x >= mid_bx else -1
        px, py = _pt_q((cp.x, cp.y))
        ctrl_pins.append((cp.net, py, px, face_dir, dname))

    by_ny: dict[tuple[str, int], list[tuple[int, int, str]]] = {}
    for snet, py, px, fdir, dname in ctrl_pins:
        by_ny.setdefault((snet, py), []).append((px, fdir, dname))

    for (snet, y0), items in sorted(by_ny.items()):
        items.sort(key=lambda t: t[0])
        for idx_i in range(len(items) - 1):
            x1, f1, _d1 = items[idx_i]
            x2, f2, _d2 = items[idx_i + 1]
            if not (f1 == 1 and f2 == -1 and 2 * G <= x2 - x1 <= 16 * G):
                continue
            edges_n = _net_unit_edges(cur, snet)
            if not edges_n:
                continue
            # Check if `(x1, y0)` and `(x2, y0)` currently drop two vertical stems to a common horizontal bus `y_bus`
            found_y_bus: int | None = None
            for dy_sign in (1, -1):
                for step_k in range(2, 14):
                    yb = y0 + dy_sign * step_k * G
                    lo_y, hi_y = (y0, yb) if y0 < yb else (yb, y0)
                    stem1 = {((x1, yy), (x1, yy + G)) for yy in range(lo_y, hi_y, G)}
                    stem2 = {((x2, yy), (x2, yy + G)) for yy in range(lo_y, hi_y, G)}
                    bus_between = {((xx, yb), (xx + G, yb)) for xx in range(x1, x2, G)}
                    if stem1.issubset(edges_n) and stem2.issubset(edges_n) and bus_between.issubset(edges_n):
                        found_y_bus = yb
                        break
                if found_y_bus is not None:
                    break
            if found_y_bus is None:
                continue

            lo_y, hi_y = (y0, found_y_bus) if y0 < found_y_bus else (found_y_bus, y0)
            stem1 = {((x1, yy), (x1, yy + G)) for yy in range(lo_y, hi_y, G)}
            stem2 = {((x2, yy), (x2, yy + G)) for yy in range(lo_y, hi_y, G)}
            # Ensure no other device pin or label sits strictly in the interior of `stem1` or `stem2`
            pin_lbl_pts = {
                _pt_q((p.x, p.y)) for dv in cur.devices.values() for p in dv.pins.values() if p.net == snet
            } | {_pt_q((lb.x, lb.y)) for lb in cur.labels if lb.net == snet}
            if any((x1, yy) in pin_lbl_pts or (x2, yy) in pin_lbl_pts for yy in range(lo_y + G, hi_y, G)):
                continue

            mid_x = _q(0.5 * (x1 + x2))
            horiz_tie = {((xx, y0), (xx + G, y0)) for xx in range(x1, x2, G)}
            mid_stem = {((mid_x, yy), (mid_x, yy + G)) for yy in range(lo_y, hi_y, G)}
            new_edges = (edges_n - stem1 - stem2) | horiz_tie | mid_stem
            obs = _build_foreign_obstacles(cur, snet)
            if not _edges_fast_clear((horiz_tie | mid_stem) - edges_n, *obs):
                continue

            cand = copy.deepcopy(cur)
            ws, js = _edges_to_dwires(cand, snet, new_edges)
            cand.wires = [w for w in cand.wires if w.net != snet] + ws
            cand.junctions = [j for j in cand.junctions if j[2] != snet] + js
            ok, n_cx, _n_bd, n_w = _accept_edit(cand, orig_comps, cur_cx, cur_warns, max_self_pen=cur_sp)
            if ok:
                cur, cur_cx, cur_warns = cand, n_cx, n_w
                cur_sp = min(cur_sp, self_penetration_and_bad_entry_count(cur))
                orig_comps = _net_piece_state(cur)
    return cur


def align_stacked_follower_columns(dr: Drawing, c: Circuit | None = None) -> Drawing:
    """When a multi-output current-mirror follower MOSFET (`rot == 0`, 3-terminal) sits on a supply/ground rail,
    connects its drain directly to a single sub-tier transistor whose channel `x_sub` is `10..60 px` away, and
    was flipped opposite to that sub-tier transistor (while the mirror gate driver sits on the sub-tier's gate side),
    snap the follower onto `x_sub` with matching `mirror` so the vertical branch forms a straight aligned column."""
    import heapq

    if not dr.devices or len(dr.devices) < 4 or abs(float(dr.unit or 10.0) - 10.0) > 0.5:
        return dr

    cur = dr

    def _prune_dead_ends_for_net(dr_in: Drawing, snet: str, edges: set[tuple[tuple[int, int], tuple[int, int]]]):
        req_pts = {
            _pt_q((p.x, p.y))
            for dv in dr_in.devices.values()
            for role, p in dv.pins.items()
            if p.net == snet and not (dv.kind in ("nmos", "pmos") and role == "b" and "b" not in dv.pins)
        } | {
            _pt_q((lb.x, lb.y))
            for lb in dr_in.labels
            if lb.net == snet and abs(lb.y) < 950.0
        }
        cur_e = set(edges)
        changed = True
        while changed:
            changed = False
            deg: dict[tuple[int, int], list[tuple[tuple[int, int], tuple[int, int]]]] = {}
            for e in cur_e:
                deg.setdefault(e[0], []).append(e)
                deg.setdefault(e[1], []).append(e)
            for pt, inc in list(deg.items()):
                if len(inc) == 1 and pt not in req_pts and inc[0] in cur_e:
                    cur_e.remove(inc[0])
                    changed = True
        return cur_e, req_pts

    def _route_pin_to_tree(
        dr_in: Drawing,
        snet: str,
        start_pt: tuple[int, int],
        target_pts: set[tuple[int, int]],
        base_edges: set[tuple[tuple[int, int], tuple[int, int]]],
    ) -> set[tuple[tuple[int, int], tuple[int, int]]] | None:
        if start_pt in target_pts:
            return set()
        f_boxes, f_pts, f_hedges, f_vedges = _build_foreign_obstacles(dr_in, snet)
        all_xs = [pt[0] for pt in target_pts | {start_pt}]
        all_ys = [pt[1] for pt in target_pts | {start_pt}]
        min_x, max_x = min(all_xs) - 6 * G, max(all_xs) + 6 * G
        min_y, max_y = min(all_ys) - 6 * G, max(all_ys) + 6 * G

        # Dijkstra with bend penalty (`cost = G + 25 * bend + 60 * foreign_cross`)
        pq: list[tuple[int, tuple[int, int], tuple[int, int]]] = [(0, start_pt, (0, 0))]
        best_cost: dict[tuple[tuple[int, int], tuple[int, int]], int] = {(start_pt, (0, 0)): 0}
        parent: dict[tuple[tuple[int, int], tuple[int, int]], tuple[tuple[int, int], tuple[int, int]] | None] = {
            (start_pt, (0, 0)): None
        }
        goal_state: tuple[tuple[int, int], tuple[int, int]] | None = None
        while pq:
            cost, pt, prev_d = heapq.heappop(pq)
            if cost > best_cost.get((pt, prev_d), 10**9):
                continue
            if pt in target_pts:
                goal_state = (pt, prev_d)
                break
            for dx, dy in ((-G, 0), (G, 0), (0, -G), (0, G)):
                nxt = (pt[0] + dx, pt[1] + dy)
                if not (min_x <= nxt[0] <= max_x and min_y <= nxt[1] <= max_y):
                    continue
                edge = (pt, nxt) if pt <= nxt else (nxt, pt)
                if edge not in base_edges:
                    if not _edges_fast_clear({edge}, f_boxes, f_pts, f_hedges, f_vedges):
                        continue
                # Penalize foreign orthogonal crossing strongly so clean 0-crossing paths always win
                cross_pen = 0
                if dy == 0:
                    # Horizontal step `(min_x, y)` crosses vertical foreign wire at `x_mid`? (grid vertices checked via f_pts; interior not possible on unit grid)
                    pass
                bend_pen = 25 if (prev_d != (0, 0) and prev_d != (dx, dy)) else 0
                step_c = 2 if edge in base_edges else (G + bend_pen + cross_pen)
                nc = cost + step_c
                st_nxt = (nxt, (dx, dy))
                if nc < best_cost.get(st_nxt, 10**9):
                    best_cost[st_nxt] = nc
                    parent[st_nxt] = (pt, prev_d)
                    heapq.heappush(pq, (nc, nxt, (dx, dy)))

        if goal_state is None:
            return None
        path_edges: set[tuple[tuple[int, int], tuple[int, int]]] = set()
        st_c: tuple[tuple[int, int], tuple[int, int]] | None = goal_state
        while st_c is not None:
            prv = parent.get(st_c)
            if prv is not None:
                pa, pb = prv[0], st_c[0]
                path_edges.add((pa, pb) if pa <= pb else (pb, pa))
            st_c = prv
        return path_edges

    for dname in sorted(cur.devices.keys()):
        dv = cur.devices[dname]
        if dv.kind not in ("nmos", "pmos") or dv.rot != 0 or "b" in dv.pins:
            continue
        if not ("s" in dv.pins and "d" in dv.pins and "g" in dv.pins):
            continue
        sp, dp, gp = dv.pins["s"], dv.pins["d"], dv.pins["g"]
        if not (sp.net and dp.net and gp.net):
            continue
        if not (_is_clean_grid_net(cur, sp.net) and _is_clean_grid_net(cur, dp.net) and _is_clean_grid_net(cur, gp.net)):
            continue
        x_ch = _q(dp.x)
        # Find adjacent-tier transistor connected to `dp.net` on its channel (`d`/`s`/`c`/`e`)
        sub_cands = []
        for oname, odv in cur.devices.items():
            if oname == dname or odv.rot != 0 or odv.kind not in ("nmos", "pmos", "npn", "pnp"):
                continue
            for r_o in ("d", "c", "s", "e"):
                if r_o in odv.pins and odv.pins[r_o].net == dp.net:
                    ox_ch = _q(odv.pins[r_o].x)
                    if abs(x_ch - ox_ch) <= 6 * G and abs(odv.y - dv.y) >= 60.0:
                        sub_cands.append((abs(x_ch - ox_ch), odv, ox_ch))
        if len(sub_cands) != 1:
            continue
        _dist, dv_sub, x_sub = sub_cands[0]
        if bool(dv.mirror) == bool(dv_sub.mirror):
            continue

        # Check multi-branch shared gate (`>= 2` same-row gates on `gp.net`) with non-gate driver on `dv_sub`'s gate side
        same_row_gates = [
            odv for odv in cur.devices.values()
            if odv.kind == dv.kind and abs(odv.y - dv.y) <= 10.0 and "g" in odv.pins and odv.pins["g"].net == gp.net
        ]
        if len(same_row_gates) < 2:
            continue
        drv_xs = [
            p.x for oname, odv in cur.devices.items()
            for r_o, p in odv.pins.items()
            if p.net == gp.net and not (odv.kind == dv.kind and abs(odv.y - dv.y) <= 10.0 and r_o == "g")
        ]
        if not drv_xs:
            continue
        want_mirror = bool(dv_sub.mirror)
        # `want_mirror == False` means gate faces left -> require driver to be to the left of `x_sub` (and vice versa)
        if not want_mirror and not (min(drv_xs) < x_sub - G):
            continue
        if want_mirror and not (max(drv_xs) > x_sub + G):
            continue

        # Build candidate with `dv` snapped onto `x_sub` and `mirror = want_mirror`
        cand = copy.deepcopy(cur)
        cdv = cand.devices[dname]
        y_top = _q(cdv.y)
        if not want_mirror:
            new_bx0, new_bx1 = x_sub - 40, x_sub
            new_dv_x = float(new_bx0)
            new_gx = float(new_bx0)
        else:
            new_bx0, new_bx1 = x_sub, x_sub + 40
            new_dv_x = float(new_bx1)
            new_gx = float(new_bx1)
        new_bbox = [float(new_bx0), float(y_top), float(new_bx1), float(y_top + 60)]
        # Verify disjointness from all other device boxes with >= 20 px clearance
        if any(
            oname != dname
            and new_bbox[0] - 19.0 < (odv.bbox if odv.bbox else device_box(odv, 10.0))[2]
            and (odv.bbox if odv.bbox else device_box(odv, 10.0))[0] < new_bbox[2] + 19.0
            and new_bbox[1] - 19.0 < (odv.bbox if odv.bbox else device_box(odv, 10.0))[3]
            and (odv.bbox if odv.bbox else device_box(odv, 10.0))[1] < new_bbox[3] + 19.0
            for oname, odv in cand.devices.items()
        ):
            continue

        cdv.x = new_dv_x
        cdv.mirror = want_mirror
        cdv.bbox = new_bbox
        cdv.pins["s"].x = float(x_sub)
        cdv.pins["d"].x = float(x_sub)
        cdv.pins["g"].x = float(new_gx)

        orig_comps = _net_piece_state(cur)
        cur_cx = len(crossing_points(cur))
        cur_bds = len(bend_points(cur))
        cur_warns = _warn_count(dc_check(cur))
        cur_sp = self_penetration_and_bad_entry_count(cur)

        ok_all = True
        for role_r in ("s", "d", "g"):
            rnet = cdv.pins[role_r].net
            p_new = _pt_q((cdv.pins[role_r].x, cdv.pins[role_r].y))
            old_edges = _net_unit_edges(cand, rnet)
            pruned_e, req_pts = _prune_dead_ends_for_net(cand, rnet, old_edges)
            tree_pts = {pt for e in pruned_e for pt in e} | (req_pts - {p_new})
            tree_pts.discard(p_new)
            if not tree_pts:
                continue
            add_e = _route_pin_to_tree(cand, rnet, p_new, tree_pts, pruned_e)
            if add_e is None:
                ok_all = False
                break
            final_e, _ = _prune_dead_ends_for_net(cand, rnet, pruned_e | add_e)
            ws, js = _edges_to_dwires(cand, rnet, final_e)
            cand.wires = [w for w in cand.wires if w.net != rnet] + ws
            cand.junctions = [j for j in cand.junctions if j[2] != rnet] + js

        if not ok_all:
            continue
        cand = prune_dangling_wire_stubs(cand)
        ok_edit, _ncx, n_bd, _nw = _accept_edit(cand, orig_comps, cur_cx, cur_warns, max_self_pen=cur_sp)
        if ok_edit and n_bd <= cur_bds + 1:
            cur = cand
    return cur


def extract_interior_ports_to_perimeter(dr: Drawing, c: Circuit | None = None) -> Drawing:
    """When an off-axis signal `port` (`P1` in a symmetric latch/comparator) is trapped inside the interior
    device envelope `[dev_xmin + 20, dev_xmax - 20]` while its net already reaches an outer-column wire vertex
    `(cx_edge, cy_edge)` near the left or right perimeter, relocate the port cleanly onto a straight horizontal
    ray to the outer perimeter track (`x_perim`)."""
    if not dr.devices or len(dr.devices) < 4 or not dr.labels or abs(float(dr.unit or 10.0) - 10.0) > 0.5:
        return dr

    dev_boxes = [dv.bbox if dv.bbox else device_box(dv, 10.0) for dv in dr.devices.values()]
    dev_xmin = min(b[0] for b in dev_boxes)
    dev_xmax = max(b[2] for b in dev_boxes)
    if dev_xmax - dev_xmin < 120.0:
        return dr
    mid_dev_x = 0.5 * (dev_xmin + dev_xmax)

    cur = dr
    orig_comps = _net_piece_state(cur)
    cur_cx = len(crossing_points(cur))
    cur_bds = len(bend_points(cur))
    cur_warns = _warn_count(dc_check(cur))
    cur_sp = self_penetration_and_bad_entry_count(cur)

    # Identify outer left/right port column tracks if present
    left_port_xs = sorted({
        _q(lb.x) for lb in cur.labels
        if lb.kind == "port" and abs(lb.y) < 950.0 and lb.x <= dev_xmin + G
    })
    right_port_xs = sorted({
        _q(lb.x) for lb in cur.labels
        if lb.kind == "port" and abs(lb.y) < 950.0 and lb.x >= dev_xmax - G
    }, reverse=True)

    for idx_l, lb in enumerate(list(cur.labels)):
        if lb.kind != "port" or not lb.net or abs(lb.y) > 950.0:
            continue
        if is_ground(lb.net) or is_supply(lb.net) or not _is_clean_grid_net(cur, lb.net):
            continue
        # Only act on ports strictly inside the device span AND off the vertical symmetry axis
        if not (dev_xmin + 25.0 < lb.x < dev_xmax - 25.0):
            continue
        if abs(lb.x - mid_dev_x) <= 35.0:
            continue
        pnet = lb.net
        if sum(1 for l2 in cur.labels if l2.net == pnet and abs(l2.y) < 950.0) != 1:
            continue

        old_edges = _net_unit_edges(cur, pnet)
        if not old_edges:
            continue
        req_pins = {
            _pt_q((p.x, p.y))
            for dv in cur.devices.values()
            for role, p in dv.pins.items()
            if p.net == pnet and not (dv.kind in ("nmos", "pmos") and role == "b" and "b" not in dv.pins)
        }
        if len(req_pins) < 2:
            continue

        # Prune the existing port stub back to the core pin-to-pin Steiner tree
        pruned_e = set(old_edges)
        changed = True
        while changed:
            changed = False
            deg: dict[tuple[int, int], list[tuple[tuple[int, int], tuple[int, int]]]] = {}
            for e in pruned_e:
                deg.setdefault(e[0], []).append(e)
                deg.setdefault(e[1], []).append(e)
            for pt, inc in list(deg.items()):
                if len(inc) == 1 and pt not in req_pins and inc[0] in pruned_e:
                    pruned_e.remove(inc[0])
                    changed = True
        if not pruned_e:
            continue

        tree_pts = {pt for e in pruned_e for pt in e}
        prefer_left = lb.x < mid_dev_x
        sides = [("L", -1), ("R", 1)] if prefer_left else [("R", 1), ("L", -1)]
        obs = _build_foreign_obstacles(cur, pnet)
        best_cand = None

        for side_code, dx_s in sides:
            if side_code == "L":
                edge_pts = sorted([pt for pt in tree_pts if pt[0] <= dev_xmin + 60.0], key=lambda t: (t[0], t[1]))
                cand_x_targets = left_port_xs + [_q(dev_xmin) - 5 * G, _q(dev_xmin) - 3 * G]
            else:
                edge_pts = sorted([pt for pt in tree_pts if pt[0] >= dev_xmax - 60.0], key=lambda t: (-t[0], t[1]))
                cand_x_targets = right_port_xs + [_q(dev_xmax) + 5 * G, _q(dev_xmax) + 3 * G]

            for ax, ay in edge_pts:
                for x_t in cand_x_targets:
                    if side_code == "L" and x_t >= ax - G:
                        continue
                    if side_code == "R" and x_t <= ax + G:
                        continue
                    if any(
                        k2 != idx_l and abs(l2.y - ay) <= 22.0 and abs(l2.x - x_t) <= 55.0
                        for k2, l2 in enumerate(cur.labels)
                    ):
                        continue
                    lo_x, hi_x = (x_t, ax) if x_t < ax else (ax, x_t)
                    ray_edges = {((xx, ay), (xx + G, ay)) for xx in range(lo_x, hi_x, G)}
                    if not _edges_fast_clear(ray_edges - pruned_e, *obs):
                        continue
                    cand = copy.deepcopy(cur)
                    cand.labels[idx_l] = DLabel(lb.net, float(x_t), float(ay), lb.kind, lb.text, lb.direction)
                    ws, js = _edges_to_dwires(cand, pnet, pruned_e | ray_edges)
                    cand.wires = [w for w in cand.wires if w.net != pnet] + ws
                    cand.junctions = [j for j in cand.junctions if j[2] != pnet] + js
                    ok, n_cx, n_bd, n_w = _accept_edit(cand, orig_comps, cur_cx, cur_warns, max_self_pen=cur_sp)
                    if ok and n_bd <= cur_bds:
                        best_cand = (cand, n_cx, n_bd, n_w)
                        break
                if best_cand is not None:
                    break
            if best_cand is not None:
                break

        if best_cand is not None:
            cur, cur_cx, cur_bds, cur_warns = best_cand
            cur_sp = min(cur_sp, self_penetration_and_bad_entry_count(cur))
            orig_comps = _net_piece_state(cur)
    return cur


def _dijkstra_connect_sets(
    dr_in: Drawing,
    snet: str,
    src_pts: set[tuple[int, int]],
    dst_pts: set[tuple[int, int]],
    base_edges: set[tuple[tuple[int, int], tuple[int, int]]],
    tight_box: bool = False,
) -> set[tuple[tuple[int, int], tuple[int, int]]] | None:
    """Shortest obstacle-avoiding orthogonal path on the 10 px grid from `src_pts` to `dst_pts`."""
    import heapq

    if src_pts & dst_pts:
        return set()
    f_boxes, f_pts, f_hedges, f_vedges = _build_foreign_obstacles(dr_in, snet)
    # Keep newly routed wires clear of power/ground symbol bars + text labels and 2-terminal passive bodies
    for lb_o in dr_in.labels:
        if abs(lb_o.y) >= 950.0:
            continue
        if lb_o.kind == "ground":
            f_boxes.append((lb_o.x - 22.0, lb_o.y - 2.0, lb_o.x + 22.0, lb_o.y + 42.0))
        elif lb_o.kind == "power":
            f_boxes.append((lb_o.x - 22.0, lb_o.y - 38.0, lb_o.x + 22.0, lb_o.y + 2.0))
    for dv_o in dr_in.devices.values():
        if dv_o.kind == "subckt":
            sb0, sb1, sb2, sb3 = dv_o.bbox if dv_o.bbox else device_box(dv_o, 10.0)
            f_boxes.append((sb0 + 6.0, sb1 - 6.0, sb2 - 6.0, sb3 + 6.0))
        elif dv_o.kind in PASSIVE_2T_KINDS and len(dv_o.pins) == 2:
            pl_o = list(dv_o.pins.values())
            pa_o, pb_o = _pt_q((pl_o[0].x, pl_o[0].y)), _pt_q((pl_o[1].x, pl_o[1].y))
            if pa_o[0] == pb_o[0] and abs(pa_o[1] - pb_o[1]) >= 2 * G:
                f_boxes.append((pa_o[0] - 14.0, min(pa_o[1], pb_o[1]) + 4.0, pa_o[0] + 14.0, max(pa_o[1], pb_o[1]) - 4.0))
            elif pa_o[1] == pb_o[1] and abs(pa_o[0] - pb_o[0]) >= 2 * G:
                f_boxes.append((min(pa_o[0], pb_o[0]) + 4.0, pa_o[1] - 14.0, max(pa_o[0], pb_o[0]) - 4.0, pa_o[1] + 14.0))
    # Also forbid threading through same-net `port` glyph points except as terminal endpoints if needed
    port_pts = {_pt_q((lb.x, lb.y)) for lb in dr_in.labels if lb.kind == "port" and abs(lb.y) < 950.0}
    if tight_box:
        t_pts = src_pts | dst_pts
        min_x, max_x = min(p[0] for p in t_pts) - 4 * G, max(p[0] for p in t_pts) + 4 * G
        min_y, max_y = min(p[1] for p in t_pts) - 4 * G, max(p[1] for p in t_pts) + 4 * G
    else:
        all_dev_boxes = [dv.bbox if dv.bbox else device_box(dv, 10.0) for dv in dr_in.devices.values()]
        all_xs = [pt[0] for pt in src_pts | dst_pts] + [_q(b[0]) for b in all_dev_boxes] + [_q(b[2]) for b in all_dev_boxes]
        all_ys = [pt[1] for pt in src_pts | dst_pts] + [_q(b[1]) for b in all_dev_boxes] + [_q(b[3]) for b in all_dev_boxes]
        for w in dr_in.wires:
            for wx, wy in w.pts:
                if abs(wy) < 950.0:
                    all_xs.append(_q(wx))
                    all_ys.append(_q(wy))
        min_x, max_x = min(all_xs) - 7 * G, max(all_xs) + 7 * G
        min_y, max_y = min(all_ys) - 6 * G, max(all_ys) + 6 * G

    blk_h = set(f_hedges)
    blk_v = set(f_vedges)
    for bx0, by0, bx1, by1 in f_boxes:
        ylo = max(min_y - G, int(by0 // G) * G)
        yhi = min(max_y + G, int(by1 // G + 1) * G)
        xlo = max(min_x - G, int(bx0 // G) * G)
        xhi = min(max_x + G, int(bx1 // G + 1) * G)
        for yy in range(ylo, yhi + G, G):
            if by0 < yy < by1:
                for xx in range(xlo - G, xhi + G, G):
                    if max(float(xx), bx0) < min(float(xx + G), bx1):
                        blk_h.add((xx, yy))
        for xx in range(xlo, xhi + G, G):
            if bx0 < xx < bx1:
                for yy in range(ylo - G, yhi + G, G):
                    if max(float(yy), by0) < min(float(yy + G), by1):
                        blk_v.add((xx, yy))

    pq: list[tuple[int, tuple[int, int], tuple[int, int]]] = []
    best_cost: dict[tuple[tuple[int, int], tuple[int, int]], int] = {}
    parent: dict[tuple[tuple[int, int], tuple[int, int]], tuple[tuple[int, int], tuple[int, int]] | None] = {}
    for sp in sorted(src_pts):
        if sp in port_pts and len(src_pts) > 1:
            continue
        st0 = (sp, (0, 0))
        best_cost[st0] = 0
        parent[st0] = None
        heapq.heappush(pq, (0, sp, (0, 0)))

    goal_state: tuple[tuple[int, int], tuple[int, int]] | None = None
    while pq:
        cost, pt, prev_d = heapq.heappop(pq)
        if cost > best_cost.get((pt, prev_d), 10**9):
            continue
        if pt in dst_pts:
            if pt in port_pts and len(dst_pts) > 1:
                continue
            goal_state = (pt, prev_d)
            break
        for dx, dy in ((-G, 0), (G, 0), (0, -G), (0, G)):
            nxt = (pt[0] + dx, pt[1] + dy)
            if not (min_x <= nxt[0] <= max_x and min_y <= nxt[1] <= max_y):
                continue
            if nxt in port_pts and nxt not in dst_pts:
                continue
            edge = (pt, nxt) if pt <= nxt else (nxt, pt)
            if edge not in base_edges:
                if pt in f_pts or nxt in f_pts:
                    continue
                if dy == 0 and (min(pt[0], nxt[0]), pt[1]) in blk_h:
                    continue
                if dx == 0 and (pt[0], min(pt[1], nxt[1])) in blk_v:
                    continue
            # Strongly penalize crossing foreign interior segments so outer 0/1-crossing corridors win
            cross_pen = 0
            if edge not in base_edges:
                if dy == 0 and ((nxt[0], nxt[1] - G) in f_vedges and (nxt[0], nxt[1]) in f_vedges):
                    cross_pen = 480
                elif dx == 0 and ((nxt[0] - G, nxt[1]) in f_hedges and (nxt[0], nxt[1]) in f_hedges):
                    cross_pen = 480
            bend_pen = 28 if (prev_d != (0, 0) and prev_d != (dx, dy)) else 0
            step_c = 2 if edge in base_edges else (G + bend_pen + cross_pen)
            nc = cost + step_c
            st_nxt = (nxt, (dx, dy))
            if nc < best_cost.get(st_nxt, 10**9):
                best_cost[st_nxt] = nc
                parent[st_nxt] = (pt, prev_d)
                heapq.heappush(pq, (nc, nxt, (dx, dy)))

    if goal_state is None:
        return None
    path_edges: set[tuple[tuple[int, int], tuple[int, int]]] = set()
    st_c: tuple[tuple[int, int], tuple[int, int]] | None = goal_state
    while st_c is not None:
        prv = parent.get(st_c)
        if prv is not None:
            pa, pb = prv[0], st_c[0]
            path_edges.add((pa, pb) if pa <= pb else (pb, pa))
        st_c = prv
    return path_edges


def flip_inverted_2t_passives(dr: Drawing, c: Circuit | None = None) -> Drawing:
    """When a symmetric 2-terminal passive (`res`, `cap`, `ind`) is placed upside-down/backwards relative to its two
    connected nets (forcing one pin's wire to wrap around the passive body with extra crossings or >= 2 extra bends),
    swap its `p`/`n` terminal orientation (`180°`) and reroute both nets cleanly."""
    if not dr.devices or len(dr.devices) < 3 or abs(float(dr.unit or 10.0) - 10.0) > 0.5:
        return dr

    cur = dr
    for dname in sorted(cur.devices.keys()):
        dv = cur.devices[dname]
        if dv.kind not in ("res", "cap", "ind") or set(dv.pins.keys()) != {"p", "n"}:
            continue
        pp, np_pin = dv.pins["p"], dv.pins["n"]
        if not (pp.net and np_pin.net) or pp.net == np_pin.net:
            continue
        if not (_is_clean_grid_net(cur, pp.net) and _is_clean_grid_net(cur, np_pin.net)):
            continue
        other_p = [
            (p.x, p.y) for onm, odv in cur.devices.items() for p in odv.pins.values()
            if not (onm == dname) and p.net == pp.net
        ]
        other_n = [
            (p.x, p.y) for onm, odv in cur.devices.items() for p in odv.pins.values()
            if not (onm == dname) and p.net == np_pin.net
        ]
        if not other_p or not other_n:
            continue
        if abs(pp.x - np_pin.x) <= 1.0:
            mean_py = sum(pt[1] for pt in other_p) / len(other_p)
            mean_ny = sum(pt[1] for pt in other_n) / len(other_n)
            if (pp.y - np_pin.y) * (mean_py - mean_ny) >= -15.0:
                continue
        elif abs(pp.y - np_pin.y) <= 1.0:
            mean_px = sum(pt[0] for pt in other_p) / len(other_p)
            mean_nx = sum(pt[0] for pt in other_n) / len(other_n)
            if (pp.x - np_pin.x) * (mean_px - mean_nx) >= -15.0:
                continue
        else:
            continue

        orig_comps = _net_piece_state(cur)
        cur_cx = len(crossing_points(cur))
        cur_bds = len(bend_points(cur))
        cur_warns = _warn_count(dc_check(cur))
        cur_sp = self_penetration_and_bad_entry_count(cur)

        cand = copy.deepcopy(cur)
        cdv = cand.devices[dname]
        old_px, old_py = cdv.pins["p"].x, cdv.pins["p"].y
        cdv.pins["p"].x, cdv.pins["p"].y = cdv.pins["n"].x, cdv.pins["n"].y
        cdv.pins["n"].x, cdv.pins["n"].y = old_px, old_py
        cdv.rot = (int(cdv.rot) + 180) % 360
        cdv.symbol = ""

        # Clear all wires of both swapped nets and rebuild clean Steiner trees from `req_pts` so old U-troughs vanish
        swapped_nets = list(dict.fromkeys([cdv.pins["p"].net, cdv.pins["n"].net]))
        cand.wires = [w for w in cand.wires if w.net not in swapped_nets]
        cand.junctions = [j for j in cand.junctions if j[2] not in swapped_nets]

        ok_r = True
        for rnet in swapped_nets:
            req_pts = {
                _pt_q((p.x, p.y))
                for odv in cand.devices.values()
                for r_o, p in odv.pins.items()
                if p.net == rnet and not (odv.kind in ("nmos", "pmos") and r_o == "b" and "b" not in odv.pins)
            } | {
                _pt_q((lb.x, lb.y)) for lb in cand.labels if lb.net == rnet and abs(lb.y) < 950.0
            }
            if len(req_pts) < 2:
                continue
            pts_list = sorted(req_pts)
            tree_e: set[tuple[tuple[int, int], tuple[int, int]]] = set()
            connected: set[tuple[int, int]] = {pts_list[0]}
            rem: set[tuple[int, int]] = set(pts_list[1:])
            while rem:
                add_e = _dijkstra_connect_sets(cand, rnet, rem, connected, tree_e)
                if add_e is None:
                    ok_r = False
                    break
                tree_e |= add_e
                newly = {pt for e in add_e for pt in e}
                connected |= newly | (rem & newly)
                # Expand connected across all reachable vertices in `tree_e`
                adj_t: dict[tuple[int, int], list[tuple[int, int]]] = {}
                for u, v in tree_e:
                    adj_t.setdefault(u, []).append(v)
                    adj_t.setdefault(v, []).append(u)
                stk = list(connected)
                while stk:
                    cn = stk.pop()
                    for nb in adj_t.get(cn, ()):
                        if nb not in connected:
                            connected.add(nb)
                            stk.append(nb)
                rem -= connected
            if not ok_r:
                break
            ws, js = _edges_to_dwires(cand, rnet, tree_e)
            cand.wires = [w for w in cand.wires if w.net != rnet] + ws
            cand.junctions = [j for j in cand.junctions if j[2] != rnet] + js

        if not ok_r:
            continue
        cand = prune_dangling_wire_stubs(cand)
        ok_edit, n_cx, n_bd, _nw = _accept_edit(cand, orig_comps, cur_cx, cur_warns, max_self_pen=cur_sp)
        if ok_edit and (n_cx < cur_cx or (n_cx == cur_cx and n_bd <= cur_bds - 2)):
            cur = cand
    return cur


def bridge_fragmented_port_nets(dr: Drawing, c: Circuit | None = None) -> Drawing:
    """When an external signal port net (`kind == 'port'`, e.g. `Vout` in an LDO/regulator) on a compact/medium
    circuit (`<= 32` devices) was fragmented into disconnected `n2s_lab_pin` (`kind == 'net'`) stubs while internal
    nets are wired continuously, connect its sub-trees into one clean orthogonal wire bus and drop the `net` flags."""
    if not dr.devices or len(dr.devices) > 32 or not dr.labels or abs(float(dr.unit or 10.0) - 10.0) > 0.5:
        return dr

    port_nets = {
        lb.net for lb in dr.labels
        if lb.kind == "port" and lb.net and not (is_ground(lb.net) or is_supply(lb.net))
    }
    net_flag_by_net: dict[str, list[DLabel]] = {}
    for lb in dr.labels:
        if lb.kind == "net" and lb.net:
            net_flag_by_net.setdefault(lb.net, []).append(lb)
    if not net_flag_by_net:
        return dr
    # Only bridge when non-port internal nets use <= 1 net label (wire-routed style schematic)
    internal_flag_nets = [n for n in net_flag_by_net if n not in port_nets]
    if len(internal_flag_nets) > 1:
        return dr

    cur = dr
    for pnet in sorted(port_nets & set(net_flag_by_net.keys())):
        if not _is_clean_grid_net(cur, pnet):
            continue
        orig_comps = _net_piece_state(cur)
        cur_cx = len(crossing_points(cur))
        cur_warns = _warn_count(dc_check(cur))
        cur_sp = self_penetration_and_bad_entry_count(cur)

        cand = copy.deepcopy(cur)
        # Drop `kind == "net"` flags on `pnet`, keeping the external `kind == "port"` terminal(s)
        cand.labels = [lb for lb in cand.labels if not (lb.net == pnet and lb.kind == "net")]
        req_pts = {
            _pt_q((p.x, p.y))
            for odv in cand.devices.values()
            for r_o, p in odv.pins.items()
            if p.net == pnet and not (odv.kind in ("nmos", "pmos") and r_o == "b" and "b" not in odv.pins)
        } | {
            _pt_q((lb.x, lb.y)) for lb in cand.labels if lb.net == pnet and abs(lb.y) < 950.0
        }
        if len(req_pts) < 2:
            continue

        edges_p = _net_unit_edges(cand, pnet)
        # Prune dangling stubs left over where `kind == "net"` flags were removed
        ch_p = True
        while ch_p:
            ch_p = False
            deg: dict[tuple[int, int], list[tuple[tuple[int, int], tuple[int, int]]]] = {}
            for e in edges_p:
                deg.setdefault(e[0], []).append(e)
                deg.setdefault(e[1], []).append(e)
            for pt, inc in list(deg.items()):
                if len(inc) == 1 and pt not in req_pts and inc[0] in edges_p:
                    edges_p.remove(inc[0])
                    ch_p = True

        # If a perimeter `port` stub sits within <= 25 px of the outermost device pin, extend it 20 px outward
        # so an incoming vertical riser can meet the horizontal bar cleanly before the terminal port glyph
        all_px = [p.x for odv in cand.devices.values() for p in odv.pins.values()]
        min_px, max_px = (min(all_px), max(all_px)) if all_px else (0.0, 0.0)
        obs_p = _build_foreign_obstacles(cand, pnet)
        for idx_lb, lb_p in enumerate(cand.labels):
            if lb_p.kind != "port" or lb_p.net != pnet or abs(lb_p.y) >= 950.0:
                continue
            pt_l = _pt_q((lb_p.x, lb_p.y))
            inc_l = [e for e in edges_p if pt_l in e]
            if len(inc_l) != 1:
                continue
            nb_l = inc_l[0][0] if inc_l[0][1] == pt_l else inc_l[0][1]
            if nb_l[1] != pt_l[1]:
                continue
            dir_x = 1 if pt_l[0] > nb_l[0] else -1
            if (dir_x == 1 and max_px - 5.0 <= pt_l[0] <= max_px + 25.0) or (
                dir_x == -1 and min_px - 25.0 <= pt_l[0] <= min_px + 5.0
            ):
                ext_e = set()
                for si in range(2):
                    pa_e = (pt_l[0] + dir_x * si * G, pt_l[1])
                    pb_e = (pt_l[0] + dir_x * (si + 1) * G, pt_l[1])
                    ext_e.add((pa_e, pb_e) if pa_e <= pb_e else (pb_e, pa_e))
                if _edges_fast_clear(ext_e - edges_p, *obs_p):
                    new_pt_l = (pt_l[0] + dir_x * 2 * G, pt_l[1])
                    cand.labels[idx_lb] = DLabel(lb_p.net, float(new_pt_l[0]), float(new_pt_l[1]), lb_p.kind, lb_p.text, lb_p.direction)
                    req_pts.discard(pt_l)
                    req_pts.add(new_pt_l)
                    edges_p |= ext_e

        # Iteratively merge connected components of `(req_pts, edges_p)` until a single Steiner tree remains
        ok_bridge = True
        for _step in range(12):
            adj: dict[tuple[int, int], list[tuple[int, int]]] = {pt: [] for pt in req_pts}
            for u, v in edges_p:
                adj.setdefault(u, []).append(v)
                adj.setdefault(v, []).append(u)
            comps: list[set[tuple[int, int]]] = []
            seen: set[tuple[int, int]] = set()
            for seed in sorted(adj.keys()):
                if seed in seen:
                    continue
                comp: set[tuple[int, int]] = set()
                stack = [seed]
                seen.add(seed)
                while stack:
                    curr_n = stack.pop()
                    comp.add(curr_n)
                    for nb in adj.get(curr_n, ()):
                        if nb not in seen:
                            seen.add(nb)
                            stack.append(nb)
                if comp & req_pts:
                    comps.append(comp)
            if len(comps) <= 1:
                break
            # Connect smallest/nearest component to the union of all other components (only local <= 80 px gaps)
            comps.sort(key=lambda s: (len(s), min(pt[0] for pt in s)))
            src_c = comps[0]
            dst_c = set().union(*comps[1:])
            min_gap = min(abs(pa[0] - pb[0]) + abs(pa[1] - pb[1]) for pa in src_c for pb in dst_c)
            if min_gap > 80:
                ok_bridge = False
                break
            add_e = _dijkstra_connect_sets(cand, pnet, src_c, dst_c, edges_p, tight_box=True)
            if add_e is None:
                ok_bridge = False
                break
            edges_p |= add_e

        if not ok_bridge:
            continue
        ws, js = _edges_to_dwires(cand, pnet, edges_p)
        cand.wires = [w for w in cand.wires if w.net != pnet] + ws
        cand.junctions = [j for j in cand.junctions if j[2] != pnet] + js
        cand = prune_dangling_wire_stubs(cand)
        cur_bds = len(bend_points(cur))
        ok_edit, n_cx, n_bd, _nw = _accept_edit(
            cand, orig_comps, cur_cx, cur_warns, allow_rail_merge={pnet}, max_self_pen=cur_sp
        )
        if ok_edit and n_cx == cur_cx and n_bd <= cur_bds:
            cur = cand
    return cur


def slide_2t_passives_to_remove_doglegs(dr: Drawing, c: Circuit | None = None, min_bends_keep: int = 0) -> Drawing:
    """Slide 2-terminal passives (`res`, `cap`, `ind`) transversely along a connected rail/trunk or longitudinally
    along a collinear vertical/horizontal branch when doing so eliminates >= 2 wire bends without changing crossings."""
    if not dr.devices or len(dr.devices) < 3 or abs(float(dr.unit or 10.0) - 10.0) > 0.5:
        return dr

    cur = dr
    for dname in sorted(cur.devices.keys()):
        dv = cur.devices[dname]
        if dv.kind not in ("res", "cap", "ind") or set(dv.pins.keys()) != {"p", "n"}:
            continue
        pp, np_pin = dv.pins["p"], dv.pins["n"]
        if not (pp.net and np_pin.net) or pp.net == np_pin.net:
            continue
        if not (_is_clean_grid_net(cur, pp.net) and _is_clean_grid_net(cur, np_pin.net)):
            continue
        is_vert = abs(pp.x - np_pin.x) <= 1.0
        is_horiz = abs(pp.y - np_pin.y) <= 1.0
        if not (is_vert or is_horiz):
            continue

        # Fast pre-check: at least one non-rail <=4-pin incident net must currently have >= 1 wire bend
        def _net_bends(n_chk: str) -> int:
            adj_b: dict[tuple[int, int], list[tuple[int, int]]] = {}
            for u_b, v_b in _net_unit_edges(cur, n_chk):
                adj_b.setdefault(u_b, []).append(v_b)
                adj_b.setdefault(v_b, []).append(u_b)
            return sum(
                1 for p_b, nb_b in adj_b.items()
                if len(nb_b) == 2 and nb_b[0][0] != nb_b[1][0] and nb_b[0][1] != nb_b[1][1]
            )

        cand_shifts_set: set[tuple[int, int]] = set()
        for rk_c, pin_c in (("p", pp), ("n", np_pin)):
            rn_c = pin_c.net
            if is_ground(rn_c) or is_supply(rn_c) or _net_bends(rn_c) < 1:
                continue
            other_pts_c = [
                _pt_q((p_o.x, p_o.y))
                for onm_c, odv_c in cur.devices.items()
                for p_o in odv_c.pins.values()
                if onm_c != dname and p_o.net == rn_c
            ] + [
                _pt_q((lb_c.x, lb_c.y)) for lb_c in cur.labels if lb_c.net == rn_c and abs(lb_c.y) < 950.0
            ]
            if not (1 <= len(other_pts_c) <= 4):
                continue
            px_c, py_c = _pt_q((pin_c.x, pin_c.y))
            for ox_c, oy_c in other_pts_c:
                for pad_g in (0, -G, G):
                    dx_t = (ox_c + pad_g) - px_c
                    dy_t = (oy_c + pad_g) - py_c
                    if G <= abs(dx_t) <= 5 * G and dx_t % G == 0:
                        cand_shifts_set.add((dx_t, 0))
                    if G <= abs(dy_t) <= 5 * G and dy_t % G == 0:
                        cand_shifts_set.add((0, dy_t))

        if not cand_shifts_set:
            continue

        orig_comps = _net_piece_state(cur)
        cur_cx = len(crossing_points(cur))
        cur_bds = len(bend_points(cur))
        if cur_bds - 2 < min_bends_keep:
            continue
        cur_warns = _warn_count(dc_check(cur))
        cur_sp = self_penetration_and_bad_entry_count(cur)

        bx0, by0, bx1, by1 = dv.bbox if dv.bbox else device_box(dv, 10.0)
        other_boxes = [
            (odv.bbox if odv.bbox else device_box(odv, 10.0))
            for onm, odv in cur.devices.items()
            if onm != dname
        ]

        shifts = sorted(cand_shifts_set, key=lambda t: (abs(t[0]) + abs(t[1]), t[0], t[1]))

        best_choice: tuple[tuple[int, int, int], Drawing] | None = None
        for dx, dy in shifts:
            nbx0, nby0, nbx1, nby1 = bx0 + dx, by0 + dy, bx1 + dx, by1 + dy
            # Maintain >= 18 px body-to-body clearance from all other devices
            if any(
                nbx0 - 18.0 < obx1 and obx0 < nbx1 + 18.0 and nby0 - 18.0 < oby1 and oby0 < nby1 + 18.0
                for obx0, oby0, obx1, oby1 in other_boxes
            ):
                continue

            cand = copy.deepcopy(cur)
            cdv = cand.devices[dname]
            cdv.x += float(dx)
            cdv.y += float(dy)
            for rk in ("p", "n"):
                cdv.pins[rk].x += float(dx)
                cdv.pins[rk].y += float(dy)
            if cdv.bbox:
                cdv.bbox = (cdv.bbox[0] + dx, cdv.bbox[1] + dy, cdv.bbox[2] + dx, cdv.bbox[3] + dy)

            # Check passive body doesn't sit on top of any foreign net's wire
            f_touch = False
            inc_nets = {cdv.pins["p"].net, cdv.pins["n"].net}
            for w_o in cand.wires:
                if w_o.net and w_o.net not in inc_nets:
                    for wa, wb in zip(w_o.pts, w_o.pts[1:]):
                        if (
                            min(wa[0], wb[0]) < nbx1 + 6.0
                            and max(wa[0], wb[0]) > nbx0 - 6.0
                            and min(wa[1], wb[1]) < nby1 + 6.0
                            and max(wa[1], wb[1]) > nby0 - 6.0
                        ):
                            f_touch = True
                            break
                if f_touch:
                    break
            if f_touch:
                continue

            ok_s = True
            for rk in ("p", "n"):
                rnet = cdv.pins[rk].net
                req_pts = {
                    _pt_q((p.x, p.y))
                    for odv in cand.devices.values()
                    for r_o, p in odv.pins.items()
                    if p.net == rnet and not (odv.kind in ("nmos", "pmos") and r_o == "b" and "b" not in odv.pins)
                } | {
                    _pt_q((lb.x, lb.y)) for lb in cand.labels if lb.net == rnet and abs(lb.y) < 950.0
                }
                if len(req_pts) < 2:
                    continue
                if len(req_pts) <= 4 and not (is_ground(rnet) or is_supply(rnet)):
                    cand.wires = [w for w in cand.wires if w.net != rnet]
                    cand.junctions = [j for j in cand.junctions if j[2] != rnet]
                    pts_list = sorted(req_pts)
                    tree_e: set[tuple[tuple[int, int], tuple[int, int]]] = set()
                    connected: set[tuple[int, int]] = {pts_list[0]}
                    rem: set[tuple[int, int]] = set(pts_list[1:])
                    while rem:
                        add_e = _dijkstra_connect_sets(cand, rnet, rem, connected, tree_e, tight_box=True)
                        if add_e is None:
                            ok_s = False
                            break
                        tree_e |= add_e
                        adj_t: dict[tuple[int, int], list[tuple[int, int]]] = {}
                        for u, v in tree_e:
                            adj_t.setdefault(u, []).append(v)
                            adj_t.setdefault(v, []).append(u)
                        stk = list(connected | {pt for e in add_e for pt in e})
                        while stk:
                            cn = stk.pop()
                            connected.add(cn)
                            for nb in adj_t.get(cn, ()):
                                if nb not in connected:
                                    connected.add(nb)
                                    stk.append(nb)
                        rem -= connected
                    if not ok_s:
                        break
                    ws, js = _edges_to_dwires(cand, rnet, tree_e)
                    cand.wires = [w for w in cand.wires if w.net != rnet] + ws
                    cand.junctions = [j for j in cand.junctions if j[2] != rnet] + js
                else:
                    edges_r = _net_unit_edges(cand, rnet)
                    ch_r = True
                    while ch_r:
                        ch_r = False
                        deg_r: dict[tuple[int, int], list[tuple[tuple[int, int], tuple[int, int]]]] = {}
                        for e in edges_r:
                            deg_r.setdefault(e[0], []).append(e)
                            deg_r.setdefault(e[1], []).append(e)
                        for pt_d, inc_d in list(deg_r.items()):
                            if len(inc_d) == 1 and pt_d not in req_pts and inc_d[0] in edges_r:
                                edges_r.remove(inc_d[0])
                                ch_r = True
                    new_pt = _pt_q((cdv.pins[rk].x, cdv.pins[rk].y))
                    existing_pts = {pt for e in edges_r for pt in e} | (req_pts - {new_pt})
                    if new_pt not in existing_pts and existing_pts:
                        add_e = _dijkstra_connect_sets(cand, rnet, {new_pt}, existing_pts, edges_r, tight_box=True)
                        if add_e is None:
                            ok_s = False
                            break
                        edges_r |= add_e
                    ws, js = _edges_to_dwires(cand, rnet, edges_r)
                    cand.wires = [w for w in cand.wires if w.net != rnet] + ws
                    cand.junctions = [j for j in cand.junctions if j[2] != rnet] + js
            if not ok_s:
                continue
            cand = prune_dangling_wire_stubs(cand)
            ok_edit, n_cx, n_bd, _nw = _accept_edit(cand, orig_comps, cur_cx, cur_warns, max_self_pen=cur_sp)
            if ok_edit and n_cx == cur_cx and n_bd <= cur_bds - 2 and n_bd >= min_bends_keep:
                # Prefer landing at a clean T-junction (-G interior offset) over a pin-corner when bend count ties
                rank = (n_cx, n_bd, abs(dx) + abs(dy))
                if best_choice is None or rank < best_choice[0]:
                    best_choice = (rank, cand)

        if best_choice is not None:
            cur = best_choice[1]
    return cur


def orient_horizontal_bridge_passives(dr: Drawing, c: Circuit | None = None) -> Drawing:
    """When a vertical 2-terminal passive (`res`, `cap`, `ind`) bridges two signal nets whose other connected pins
    lie predominantly horizontally apart (`|dx| >= 120` and `|dy| <= 55`, e.g., op-amp feedback resistor `Rf` above
    `Xopamp`), rotate it into a horizontal `60 px` bridge passive when doing so eliminates >= 2 wire bends without
    increasing crossings."""
    if not dr.devices or len(dr.devices) < 3 or abs(float(dr.unit or 10.0) - 10.0) > 0.5:
        return dr

    cur = dr
    for dname in sorted(cur.devices.keys()):
        dv = cur.devices[dname]
        if dv.kind not in ("res", "cap", "ind") or set(dv.pins.keys()) != {"p", "n"}:
            continue
        pp, np_pin = dv.pins["p"], dv.pins["n"]
        if not (pp.net and np_pin.net) or pp.net == np_pin.net:
            continue
        if is_ground(pp.net) or is_supply(pp.net) or is_ground(np_pin.net) or is_supply(np_pin.net):
            continue
        if not (_is_clean_grid_net(cur, pp.net) and _is_clean_grid_net(cur, np_pin.net)):
            continue
        # Currently vertical passive (`60 px` tall)
        if abs(pp.x - np_pin.x) > 1.0 or abs(abs(pp.y - np_pin.y) - 60.0) > 2.0:
            continue

        other_p = [
            (p.x, p.y) for onm, odv in cur.devices.items() for p in odv.pins.values()
            if onm != dname and p.net == pp.net
        ]
        other_n = [
            (p.x, p.y) for onm, odv in cur.devices.items() for p in odv.pins.values()
            if onm != dname and p.net == np_pin.net
        ]
        if not other_p or not other_n or len(other_p) > 4 or len(other_n) > 4:
            continue
        mean_px = sum(pt[0] for pt in other_p) / len(other_p)
        mean_py = sum(pt[1] for pt in other_p) / len(other_p)
        mean_nx = sum(pt[0] for pt in other_n) / len(other_n)
        mean_ny = sum(pt[1] for pt in other_n) / len(other_n)
        if abs(mean_px - mean_nx) < 120.0 or abs(mean_py - mean_ny) > 55.0:
            continue

        orig_comps = _net_piece_state(cur)
        cur_cx = len(crossing_points(cur))
        cur_bds = len(bend_points(cur))
        cur_warns = _warn_count(dc_check(cur))
        cur_sp = self_penetration_and_bad_entry_count(cur)

        mid_x = _q(0.5 * (mean_px + mean_nx))
        base_y = _q(0.5 * (pp.y + np_pin.y))
        other_boxes = [
            (odv.bbox if odv.bbox else device_box(odv, 10.0))
            for onm, odv in cur.devices.items()
            if onm != dname
        ]
        p_is_left = mean_px <= mean_nx

        best_h: tuple[tuple[int, int, int], Drawing] | None = None
        for xc in (mid_x, _q(pp.x), mid_x - 2 * G, mid_x + 2 * G):
            for yc in (base_y, base_y + G, base_y + 2 * G, base_y - G):
                xl, xr = xc - 3 * G, xc + 3 * G
                nbx0, nby0, nbx1, nby1 = float(xl), float(yc - G), float(xr), float(yc + G)
                if any(
                    nbx0 - 16.0 < obx1 and obx0 < nbx1 + 16.0 and nby0 - 16.0 < oby1 and oby0 < nby1 + 16.0
                    for obx0, oby0, obx1, oby1 in other_boxes
                ):
                    continue
                cand = copy.deepcopy(cur)
                cdv = cand.devices[dname]
                cdv.x, cdv.y = float(xl), float(yc - G)
                cdv.rot = 0
                cdv.mirror = False
                cdv.symbol = ""
                cdv.bbox = (nbx0, nby0, nbx1, nby1)
                if p_is_left:
                    cdv.pins["p"].x, cdv.pins["p"].y = float(xl), float(yc)
                    cdv.pins["n"].x, cdv.pins["n"].y = float(xr), float(yc)
                else:
                    cdv.pins["p"].x, cdv.pins["p"].y = float(xr), float(yc)
                    cdv.pins["n"].x, cdv.pins["n"].y = float(xl), float(yc)
                    cdv.rot = 180

                inc_nets = list(dict.fromkeys([cdv.pins["p"].net, cdv.pins["n"].net]))
                f_touch = False
                for w_o in cand.wires:
                    if w_o.net and w_o.net not in inc_nets:
                        for wa, wb in zip(w_o.pts, w_o.pts[1:]):
                            if (
                                min(wa[0], wb[0]) < nbx1 + 6.0
                                and max(wa[0], wb[0]) > nbx0 - 6.0
                                and min(wa[1], wb[1]) < nby1 + 6.0
                                and max(wa[1], wb[1]) > nby0 - 6.0
                            ):
                                f_touch = True
                                break
                    if f_touch:
                        break
                if f_touch:
                    continue

                cand.wires = [w for w in cand.wires if w.net not in inc_nets]
                cand.junctions = [j for j in cand.junctions if j[2] not in inc_nets]
                ok_h = True
                for rnet in inc_nets:
                    req_pts = {
                        _pt_q((p.x, p.y))
                        for odv in cand.devices.values()
                        for r_o, p in odv.pins.items()
                        if p.net == rnet and not (odv.kind in ("nmos", "pmos") and r_o == "b" and "b" not in odv.pins)
                    } | {
                        _pt_q((lb.x, lb.y)) for lb in cand.labels if lb.net == rnet and abs(lb.y) < 950.0
                    }
                    if len(req_pts) < 2:
                        continue
                    pts_list = sorted(req_pts)
                    tree_e: set[tuple[tuple[int, int], tuple[int, int]]] = set()
                    connected: set[tuple[int, int]] = {pts_list[0]}
                    rem: set[tuple[int, int]] = set(pts_list[1:])
                    while rem:
                        add_e = _dijkstra_connect_sets(cand, rnet, rem, connected, tree_e, tight_box=True)
                        if add_e is None:
                            ok_h = False
                            break
                        tree_e |= add_e
                        adj_t: dict[tuple[int, int], list[tuple[int, int]]] = {}
                        for u, v in tree_e:
                            adj_t.setdefault(u, []).append(v)
                            adj_t.setdefault(v, []).append(u)
                        stk = list(connected | {pt for e in add_e for pt in e})
                        while stk:
                            cn = stk.pop()
                            connected.add(cn)
                            for nb in adj_t.get(cn, ()):
                                if nb not in connected:
                                    connected.add(nb)
                                    stk.append(nb)
                        rem -= connected
                    if not ok_h:
                        break
                    ws, js = _edges_to_dwires(cand, rnet, tree_e)
                    cand.wires = [w for w in cand.wires if w.net != rnet] + ws
                    cand.junctions = [j for j in cand.junctions if j[2] != rnet] + js
                if not ok_h:
                    continue
                cand = prune_dangling_wire_stubs(cand)
                ok_edit, n_cx, n_bd, _nw = _accept_edit(cand, orig_comps, cur_cx, cur_warns, max_self_pen=cur_sp)
                if ok_edit and n_cx == cur_cx and n_bd <= cur_bds - 2:
                    rk_h = (n_cx, n_bd, abs(xc - mid_x) + abs(yc - base_y))
                    if best_h is None or rk_h < best_h[0]:
                        best_h = (rk_h, cand)
        if best_h is not None:
            cur = best_h[1]
    return cur


def ensure_outward_horizontal_port_stubs(dr: Drawing, c: Circuit | None = None) -> Drawing:
    """When a degree-1 boundary `port` (`n2s_iopin`) on the outer left/right perimeter hooks inward horizontally,
    flip it outward, or pull a vertical feeder stem 10 px inward when doing so adds zero wire bends."""
    if not dr.labels or not dr.devices or abs(float(dr.unit or 10.0) - 10.0) > 0.5:
        return dr

    cur = dr
    all_px = [p.x for dv in cur.devices.values() for p in dv.pins.values()]
    all_py = [p.y for dv in cur.devices.values() for p in dv.pins.values()]
    if not all_px or not all_py:
        return dr
    min_px, max_px = min(all_px), max(all_px)
    min_py, max_py = min(all_py), max(all_py)
    mid_px = 0.5 * (min_px + max_px)

    for idx_l in range(len(cur.labels)):
        lb = cur.labels[idx_l]
        if lb.kind != "port" or not lb.net or is_ground(lb.net) or is_supply(lb.net) or abs(lb.y) >= 950.0:
            continue
        pnet = lb.net
        if not _is_clean_grid_net(cur, pnet):
            continue
        edges = _net_unit_edges(cur, pnet)
        if not edges:
            continue
        pt = _pt_q((lb.x, lb.y))
        if any(_pt_q((p.x, p.y)) == pt for dv in cur.devices.values() for p in dv.pins.values() if p.net == pnet):
            continue
        inc = [e for e in edges if pt in e]
        if len(inc) != 1:
            continue
        nb = inc[0][0] if inc[0][1] == pt else inc[0][1]
        dir_x = 1 if pt[0] >= mid_px else -1

        if nb[1] == pt[1]:
            if not (pt[0] <= min_px + 5.0 or pt[0] >= max_px - 5.0) or (nb[0] - pt[0]) * dir_x <= 0:
                continue
            orig_comps = _net_piece_state(cur)
            cur_cx = len(crossing_points(cur))
            cur_bds = len(bend_points(cur))
            cur_warns = _warn_count(dc_check(cur))
            cur_sp = self_penetration_and_bad_entry_count(cur)
            obs = _build_foreign_obstacles(cur, pnet)
            new_pt_h = (nb[0] + dir_x * G, pt[1])
            new_seg_h = (nb, new_pt_h) if nb <= new_pt_h else (new_pt_h, nb)
            e_flip = (edges - {inc[0]}) | {new_seg_h}
            if _edges_fast_clear({new_seg_h} - edges, *obs):
                cand = copy.deepcopy(cur)
                cand.labels[idx_l] = DLabel(lb.net, float(new_pt_h[0]), float(new_pt_h[1]), lb.kind, lb.text, lb.direction)
                ws, js = _edges_to_dwires(cand, pnet, e_flip)
                cand.wires = [w for w in cand.wires if w.net != pnet] + ws
                cand.junctions = [j for j in cand.junctions if j[2] != pnet] + js
                ok_e, n_cx, n_bd, _nw = _accept_edit(cand, orig_comps, cur_cx, cur_warns, max_self_pen=cur_sp)
                if ok_e and n_cx == cur_cx and n_bd <= cur_bds:
                    cur = cand
            continue

        # Pull vertical stem 10 px inward ONLY when bend count does not increase (`n_bd <= cur_bds`)
        if not (pt[0] <= min_px + 5.0 or pt[0] >= max_px - 5.0):
            continue
        if not (min_py + 5.0 <= pt[1] <= max_py - 5.0):
            continue
        orig_comps = _net_piece_state(cur)
        cur_cx = len(crossing_points(cur))
        cur_bds = len(bend_points(cur))
        cur_warns = _warn_count(dc_check(cur))
        cur_sp = self_penetration_and_bad_entry_count(cur)
        obs = _build_foreign_obstacles(cur, pnet)

        adj: dict[tuple[int, int], list[tuple[int, int]]] = {}
        for u, v in edges:
            adj.setdefault(u, []).append(v)
            adj.setdefault(v, []).append(u)
        y_cur = pt[1]
        step_y = nb[1] - pt[1]
        while len(adj.get((pt[0], y_cur + step_y), ())) == 2 and all(
            q[0] == pt[0] for q in adj[(pt[0], y_cur + step_y)] if q != (pt[0], y_cur)
        ):
            y_cur += step_y
        y_base = y_cur + step_y
        x_in = pt[0] - dir_x * G
        lo_y, hi_y = (pt[1], y_base) if pt[1] < y_base else (y_base, pt[1])
        old_v = {((pt[0], yy), (pt[0], yy + G)) for yy in range(lo_y, hi_y, G)}
        base_h = ((min(x_in, pt[0]), y_base), (max(x_in, pt[0]), y_base))
        if old_v <= edges and base_h in edges and len(adj.get((pt[0], y_base), ())) == 2:
            new_v = {((x_in, yy), (x_in, yy + G)) for yy in range(lo_y, hi_y, G)}
            top_h = ((min(x_in, pt[0]), pt[1]), (max(x_in, pt[0]), pt[1]))
            e_try = (edges - old_v - {base_h}) | new_v | {top_h}
            if _edges_fast_clear(e_try - edges, *obs):
                cand = copy.deepcopy(cur)
                ws, js = _edges_to_dwires(cand, pnet, e_try)
                cand.wires = [w for w in cand.wires if w.net != pnet] + ws
                cand.junctions = [j for j in cand.junctions if j[2] != pnet] + js
                ok_e, n_cx, n_bd, _nw = _accept_edit(cand, orig_comps, cur_cx, cur_warns, max_self_pen=cur_sp)
                if ok_e and n_cx == cur_cx and n_bd <= cur_bds:
                    cur = cand
    return cur


def bridge_short_net_flag_pairs(dr: Drawing, c: Circuit | None = None) -> Drawing:
    r"""When an internal auto-net (`net\d+`, `kind == 'net'`) connects ONLY 2 close device pins (`Manhattan <= 120 px`,
    such as same-transistor diode-connected `g`--`s`/`d` pins in `SISO-04`) via disconnected `n2s_lab_pin` stubs,
    replace the `net\d+` flags with a clean zero-crossing local wire tie."""
    import re as _re

    if not dr.devices or len(dr.devices) > 32 or not dr.labels or abs(float(dr.unit or 10.0) - 10.0) > 0.5:
        return dr

    cur = dr
    flag_nets = sorted({
        lb.net for lb in cur.labels
        if lb.kind == "net" and lb.net and _re.match(r"^net\d+$", lb.net, flags=_re.IGNORECASE)
    })
    for fnet in flag_nets:
        if any(lb.net == fnet and lb.kind != "net" for lb in cur.labels):
            continue
        if not _is_clean_grid_net(cur, fnet):
            continue
        pin_pts = [
            _pt_q((p.x, p.y))
            for odv in cur.devices.values()
            for r_o, p in odv.pins.items()
            if p.net == fnet and not (odv.kind in ("nmos", "pmos") and r_o == "b" and "b" not in odv.pins)
        ]
        if len(pin_pts) != 2:
            continue
        p_a, p_b = pin_pts[0], pin_pts[1]
        if abs(p_a[0] - p_b[0]) + abs(p_a[1] - p_b[1]) > 120:
            continue

        orig_comps = _net_piece_state(cur)
        cur_cx = len(crossing_points(cur))
        cur_bds = len(bend_points(cur))
        cur_warns = _warn_count(dc_check(cur))
        cur_sp = self_penetration_and_bad_entry_count(cur)

        cand = copy.deepcopy(cur)
        cand.labels = [lb for lb in cand.labels if not (lb.net == fnet and lb.kind == "net")]
        cand.wires = [w for w in cand.wires if w.net != fnet]
        cand.junctions = [j for j in cand.junctions if j[2] != fnet]
        add_e = _dijkstra_connect_sets(cand, fnet, {p_a}, {p_b}, set(), tight_box=True)
        if add_e is None:
            continue
        ws, js = _edges_to_dwires(cand, fnet, add_e)
        cand.wires.extend(ws)
        cand.junctions.extend(js)
        cand = prune_dangling_wire_stubs(cand)
        ok_e, n_cx, n_bd, _nw = _accept_edit(
            cand, orig_comps, cur_cx, cur_warns, allow_rail_merge={fnet}, max_self_pen=cur_sp
        )
        if ok_e and n_cx <= cur_cx and n_bd <= cur_bds + 3:
            cur = cand
    return cur


def straighten_drawing_wires(dr: Drawing, c: Circuit | None = None, min_bends_keep: int = 0) -> Drawing:
    """Fast deterministic `C2` wire/rail/port geometric cleanup pipeline (`< 20 ms`)."""
    cur = prune_dangling_wire_stubs(dr)
    cur = align_stacked_follower_columns(cur, c)
    cur = flip_inverted_2t_passives(cur, c)
    cur = orient_horizontal_bridge_passives(cur, c)
    cur = straighten_single_pin_rail_stubs(cur, c)
    cur = unify_rail_buses_extended(cur, c)
    cur = flatten_bottom_sink_buses(cur, c)
    cur = merge_facing_control_rail_ties(cur, c)
    cur = bridge_short_net_flag_pairs(cur, c)
    cur = bridge_fragmented_port_nets(cur, c)
    cur = slide_2t_passives_to_remove_doglegs(cur, c, min_bends_keep=min_bends_keep)
    cur = align_staggered_t_branches(cur, c)
    cur = eliminate_step_jogs(cur, c, min_bends_keep=min_bends_keep)
    cur = extract_interior_ports_to_perimeter(cur, c)
    cur = align_collinear_ports(cur, c, min_bends_keep=min_bends_keep)
    cur = detach_inline_wire_ports(cur, c)
    cur = align_staggered_t_branches(cur, c)
    cur = eliminate_step_jogs(cur, c, min_bends_keep=min_bends_keep)
    cur = ensure_outward_horizontal_port_stubs(cur, c)
    cur = center_horizontal_span_ports(cur, c)
    cur = unify_rail_buses_extended(cur, c)
    cur = merge_facing_control_rail_ties(cur, c)
    cur = center_rail_markers_away_from_junctions(cur, c)
    cur = prune_dangling_wire_stubs(cur)
    return cur



