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
from .drawcheck import THROUGH_INSET, bend_points, check as dc_check, crossing_points, device_box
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


def _warn_count(findings: list[dict]) -> int:
    return sum(
        1
        for f in findings
        if f.get("code") in ("label_collision", "same_net_overlap", "wire_loop", "close_dots", "collinear_overlap")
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
) -> tuple[bool, int, int, int]:
    findings = dc_check(cand)
    if any(f.get("gate") for f in findings):
        return False, 999, 999, 999
    if r_overlap(cand) > 0:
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
    """Fast O(1)-lookup obstacle tables for `snet` on the 10 px grid."""
    u = float(dr.unit or 10.0)
    ins = THROUGH_INSET * u - 0.25
    f_boxes: list[tuple[float, float, float, float]] = []
    f_pts: set[tuple[int, int]] = set()
    for dv in dr.devices.values():
        dev_nets = {p.net for p in dv.pins.values()}
        if snet not in dev_nets:
            bx0, by0, bx1, by1 = device_box(dv, u)
            if bx1 - bx0 > 2 * ins and by1 - by0 > 2 * ins:
                f_boxes.append((bx0 + ins, by0 + ins, bx1 - ins, by1 - ins))
        for p in dv.pins.values():
            if p.net != snet:
                f_pts.add(_pt_q((p.x, p.y)))
    for lb in dr.labels:
        if lb.net != snet:
            f_pts.add(_pt_q((lb.x, lb.y)))
    f_hedges: set[tuple[int, int]] = set()
    f_vedges: set[tuple[int, int]] = set()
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
    if not cur.devices or len(cur.devices) < 10 or len(cur.labels) < 2 or abs(float(cur.unit or 10.0) - 10.0) > 0.5:
        return cur

    orig_comps = _net_piece_state(cur)
    cur_cx = len(crossing_points(cur))
    cur_warns = _warn_count(dc_check(cur))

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
                for lo_x, hi_x in ((xs[0] - G, xs[-1] + G), (xs[0], xs[-1])):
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
                        c_try, orig_comps, cur_cx, cur_warns, allow_rail_merge={rnet}
                    )
                    if ok:
                        best_done = (c_try, n_cx, n_w)
                        break
                if best_done is not None:
                    cur, cur_cx, cur_warns = best_done[0], best_done[1], best_done[2]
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
        x_lo, x_hi = min(drop_xs) - G, max(drop_xs) + G
        for xx in range(x_lo, x_hi, G):
            e_new.add(((xx, y_bus), (xx + G, y_bus)))

        f_boxes, f_pts, f_hedges, f_vedges = _build_foreign_obstacles(cur, snet)
        if not _edges_fast_clear(e_new, f_boxes, f_pts, f_hedges, f_vedges):
            x_lo2, x_hi2 = min(drop_xs), max(drop_xs)
            e_new = {seg for seg in e_new if seg[0][1] != y_bus or seg[1][1] != y_bus}
            for xx in range(x_lo2, x_hi2, G):
                e_new.add(((xx, y_bus), (xx + G, y_bus)))
            if not _edges_fast_clear(e_new, f_boxes, f_pts, f_hedges, f_vedges):
                continue

        cand = copy.deepcopy(cur)
        ws, js = _edges_to_dwires(cand, snet, e_new)
        cand.wires = [w for w in cand.wires if w.net != snet] + ws
        cand.junctions = [j for j in cand.junctions if j[2] != snet] + js
        ok, n_cx, n_bd, n_w = _accept_edit(cand, orig_comps, cur_cx, cur_warns)
        if ok and n_bd < cur_bds:
            cur, cur_cx, cur_bds, cur_warns = cand, n_cx, n_bd, n_w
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
) -> tuple[Drawing, int, int, int] | None:
    if xa >= xb or y_from == y_to or abs(y_to - y_from) > 50:
        return None
    adj: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for u, v in edges:
        adj.setdefault(u, []).append(v)
        adj.setdefault(v, []).append(u)

    for x in range(xa + G, xb, G):
        pt = (x, y_from)
        if pt in prot or any(nb[0] == x for nb in adj.get(pt, ())):
            return None

    e_new = set(edges)
    for x in range(xa, xb, G):
        e_new.discard(((x, y_from), (x + G, y_from)))
    for x in range(xa, xb, G):
        e_new.add(((x, y_to), (x + G, y_to)))

    lo_y, hi_y = (y_from, y_to) if y_from < y_to else (y_to, y_from)
    for x_end in (xa, xb):
        has_other_at_from = (
            ((x_end, y_from) in prot)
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
                    (x_end, y_from) not in prot
                    and not has_opp_v
                    and not any(nb[1] == y_from and not (xa <= nb[0] <= xb) for nb in adj.get((x_end, y_from), ()))
                ):
                    e_new.remove(seg)
            else:
                e_new.add(seg)

    if not _edges_fast_clear(e_new - edges, *obs):
        return None

    cand = copy.deepcopy(cur)
    ws, js = _edges_to_dwires(cand, snet, e_new)
    cand.wires = [w for w in cand.wires if w.net != snet] + ws
    cand.junctions = [j for j in cand.junctions if j[2] != snet] + js
    ok, n_cx, n_bd, n_w = _accept_edit(cand, orig_comps, cur_cx, cur_warns)
    if ok and (n_bd < cur_bds or (n_bd == cur_bds and n_cx < cur_cx)):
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
    ws, js = _edges_to_dwires(cand, snet, e_new)
    cand.wires = [w for w in cand.wires if w.net != snet] + ws
    cand.junctions = [j for j in cand.junctions if j[2] != snet] + js
    ok, n_cx, n_bd, n_w = _accept_edit(cand, orig_comps, cur_cx, cur_warns)
    if ok and (n_bd < cur_bds or (n_bd == cur_bds and n_cx < cur_cx)):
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
    small_sheet = len(cur.devices) <= 9

    nets = sorted({w.net for w in cur.wires if w.net and not (is_ground(w.net) or is_supply(w.net))})
    for snet in nets:
        if not _is_clean_grid_net(cur, snet):
            continue
        obs = _build_foreign_obstacles(cur, snet)
        for _iter in range(6):
            if small_sheet and cur_bds <= min_bends_keep:
                break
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
                            cur, snet, edges, xa, xb, yf, yt, prot, obs, orig_comps, cur_cx, cur_bds, cur_warns
                        )
                        if res is not None:
                            cur, cur_cx, cur_bds, cur_warns = res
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
                            cur, snet, edges, ya, yb, xf, xt, prot, obs, orig_comps, cur_cx, cur_bds, cur_warns
                        )
                        if res is not None:
                            cur, cur_cx, cur_bds, cur_warns = res
                            improved = True
                            break
                    if improved:
                        break
                if improved:
                    break
            if not improved:
                break
    return cur


def align_collinear_ports(dr: Drawing, c: Circuit | None = None, min_bends_keep: int = 0) -> Drawing:
    """Slide degree-1 boundary port glyphs (`n2s_iopin`/`ipin`/`opin`) with multi-bend Z-doglegs (or tiny <=20px steps
    on >=10-device sheets) onto collinear straight stubs while preserving aligned boundary port columns."""
    if not dr.labels or abs(float(dr.unit or 10.0) - 10.0) > 0.5 or len(dr.devices) > 180:
        return dr

    cur = dr
    orig_comps = _net_piece_state(cur)
    cur_cx = len(crossing_points(cur))
    cur_bds = len(bend_points(cur))
    cur_warns = _warn_count(dc_check(cur))

    for idx_l in range(len(cur.labels)):
        if cur_bds <= min_bends_keep:
            break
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

        # Collapse multi-bend Z-doglegs (`bends >= 2`), or 1-bend tiny step jogs (`<= 20px`) on >=10-device sheets
        if bends_in_chain == 0:
            continue
        if bends_in_chain == 1:
            step_off = min(abs(p0[0] - node[0]), abs(p0[1] - node[1]))
            if len(cur.devices) < 10 or step_off > 20 or len(other_prot) > 1 or cur_bds <= max(min_bends_keep, 7):
                continue
        obs = _build_foreign_obstacles(cur, pnet)
        ax, ay = node
        prefer_left = p0[0] <= ax
        dirs = [(-G, 0), (G, 0), (0, G), (0, -G)] if prefer_left else [(G, 0), (-G, 0), (0, G), (0, -G)]
        best = None
        for ux, uy in dirs:
            for k_len in (2, 3, 4, 1, 5):
                nx, ny = ax + ux * k_len, ay + uy * k_len
                if any(
                    dv.bbox[0] - 8.0 <= nx <= dv.bbox[2] + 8.0 and dv.bbox[1] - 8.0 <= ny <= dv.bbox[3] + 8.0
                    for dv in cur.devices.values()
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
                ok, n_cx, n_bd, n_w = _accept_edit(cand, orig_comps, cur_cx, cur_warns)
                if ok and n_bd < cur_bds:
                    best = (cand, n_cx, n_bd, n_w)
                    break
            if best is not None:
                break
        if best is not None:
            cur, cur_cx, cur_bds, cur_warns = best
            orig_comps = _net_piece_state(cur)
    return cur


def straighten_drawing_wires(dr: Drawing, c: Circuit | None = None, min_bends_keep: int = 0) -> Drawing:
    """Fast deterministic `C2` wire/rail/port geometric cleanup pipeline (`< 20 ms`)."""
    cur = unify_rail_buses_extended(dr, c)
    cur = flatten_bottom_sink_buses(cur, c)
    cur = eliminate_step_jogs(cur, c, min_bends_keep=min_bends_keep)
    cur = align_collinear_ports(cur, c, min_bends_keep=min_bends_keep)
    cur = eliminate_step_jogs(cur, c, min_bends_keep=min_bends_keep)
    return cur
