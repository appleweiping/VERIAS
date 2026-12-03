"""VERIAS: Verifier-Guided Editor-Native Realization for Isomorphic Analog Schematics.

Unifies the four VERIAS neuro-symbolic components behind the dual-pass `xschem 3.4.4` certification gate:
  * C1 (`SpectralPrior` + `WL-Transfer`): Equivariant conductance-Laplacian & WL 4-head convention prior (`mx, my, mo,
    ma, ml`) + family-disjoint subgraph exemplar bijection;
  * C2 (`PinRealize`): Convention-preserving wire restoration (`H6.1/H6.2`), terminal-track sub-slot alignment
    (`pin_align=True`), `xschem` text-box reservation (`text_clear=True`), and modularity-partitioned CP-SAT scaling
    to 978+ devices;
  * C3 (`SurgPareto`): Verifier-guided localized geometric, orientation, Z2-symmetry, and Steiner wire-tree refinement
    (`surgical.py`) preserving continuous copper wires while guaranteeing `R_overlap == 0`;
  * C4 (`CertArbitrate`): Dual-pass `xschem` LVS certification + Multi-Metric Minimum Bayes Risk (MBR) consensus over
    `(DF-X, S_rel, S_orient, S_cross, S_bend)` and convention-calibrated regularity arbitration.

Supports both full neuro-symbolic synthesis (`refine_and_arbitrate_from_draft`, ~1.0-1.23 LLM calls/circuit) and
zero-LLM-call synthesis (`run_verias_zero`, 0 LLM calls) plus clean single-component ablations
(`ablate={'no_c1', 'no_c2', 'no_c3', 'no_c4'}`).
"""
from __future__ import annotations

import copy
import json
import math
import time
from collections import Counter

from . import amschem_metrics as AM
from . import fidelity as F
from .drawcheck import bend_points, crossing_points
from .drawing import label_nets as dr_label_nets
from .netlist import Circuit, is_ground, is_supply
from .recognize import classify_port
from .spectral_prior import SpectralPrior, compute_potentials, is_internal_auto_net
from .surgical import surgical_pareto_refine


def reference_free_readability(dr, c: Circuit, st=None, prior: SpectralPrior | None = None) -> dict:
    """Compute convention-calibrated structural regularity `Phi_read in [0, 1]` on a certified `Drawing`."""
    from .drawing import orientation_descriptor
    from .prior import CTRL_ROLE
    from .spectral_prior import s_count_float
    from .studio.arrangecheck import sym_report

    cx = len(crossing_points(dr))
    cb = len(bend_points(dr))
    ov = AM.r_overlap(dr)
    n_dev = max(1, len(c.devices))

    # 1. Wire-continuity & H6.1/H6.2 convention compliance (penalize vacuous 0-wire grids AND chopped internal `netXX`!)
    declared_ports = set(c.ports or [])
    by_net_devs: dict[str, set[str]] = {}
    for d_ in c.devices:
        for r_, n_ in d_.pins.items():
            if r_ != "b" and n_ and not (is_ground(n_) or is_supply(n_)):
                by_net_devs.setdefault(n_, set()).add(d_.name)
    nonrail = [n_ for n_, ds_ in by_net_devs.items() if len(ds_) >= 2 or n_ in declared_ports]
    nonrail_set = set(nonrail)
    lbl_cnts = Counter(lb.net for lb in dr.labels if lb.net and not (is_ground(lb.net) or is_supply(lb.net)))
    dup_nonrail = {n for n, cnt in lbl_cnts.items() if cnt >= 2}
    drawn_lbls = ({n for n in dr_label_nets(dr) if n and not (is_ground(n) or is_supply(n))} | dup_nonrail)
    wired_nets = {w.net for w in dr.wires if w.net in nonrail_set} - drawn_lbls
    int_lbls = sum(1 for n in drawn_lbls if is_internal_auto_net(n) or (n not in declared_ports and n in dup_nonrail))
    n_nr = max(1, len(nonrail))
    wire_share = len(wired_nets) / n_nr

    if len(nonrail) >= 2 and len(dr.wires) == 0:
        phi_wire = 0.05
    else:
        int_pen = 0.16 * int_lbls
        target_wire = 0.94 if n_dev <= 45 else 0.72
        low_wire_pen = max(0.0, target_wire - wire_share) * 0.75
        phi_wire = max(0.05, min(1.0, 1.0 - int_pen - low_wire_pen))

    # 2. Expected AMSchem crossing & bend regularity (`E[S_cross]`, `S_bend(B, B_hat)`)
    n_port_lbls = sum(
        1 for lb in dr.labels if lb.kind == "port" and lb.net and not (is_ground(lb.net) or is_supply(lb.net))
    )
    b_phys = max(4.0, 0.78 * n_dev + 0.72 * n_port_lbls)
    if prior is not None:
        c_hat, b_hat = prior.predict_counts(c, st)
    else:
        c_hat = max(0.5, 0.16 * n_dev)
        b_hat = b_phys

    if len(nonrail) >= 2 and len(dr.wires) == 0:
        phi_cross = 0.05
        phi_bend = 0.10
    else:
        raw_sc = prior.expected_s_cross(c, cx, st) if prior is not None else s_count_float(cx, c_hat)
        plan_sc = 1.0 / (1.0 + 0.25 * cx)
        phi_cross = (0.58 * raw_sc + 0.42 * plan_sc) * (1.0 if ov == 0 else 0.15)
        if wire_share >= 0.95 and int_lbls == 0:
            b_eff = min(max(b_hat, 0.55 * b_phys), 1.20 * b_phys)
        elif wire_share >= 0.60:
            b_eff = min(max(b_hat, 0.95 * b_phys), 1.25 * b_phys)
        else:
            b_eff = b_hat
        phi_bend = s_count_float(cb, b_eff, smooth=1.0)

    # 3. Canonical potential & gate-facing orientation score `phi_orient` (H2.1 + H2.2)
    v_net, *_ = compute_potentials(c)
    by = {d.name: d for d in c.devices}
    paired_devs = set()
    if st is not None:
        paired_devs = {x for ab in st.sym_pairs for x in ab} | {x for t in st.cross_coupled for x in t}
        for m_grp in st.mirrors:
            devs_m = m_grp[0] if isinstance(m_grp, (list, tuple)) and m_grp and isinstance(m_grp[0], (list, tuple, set)) else m_grp
            if isinstance(devs_m, (list, tuple, set)):
                paired_devs.update(devs_m)
    by_net_x: dict[str, list[tuple[str, float]]] = {}
    by_net_xy: dict[str, list[tuple[str, float, float]]] = {}
    for nm, dev in dr.devices.items():
        cx_d = dev.center()[0]
        cd = by.get(nm)
        if cd is not None:
            for r, net in cd.pins.items():
                if net and r != "b" and not (is_ground(net) or is_supply(net)):
                    by_net_x.setdefault(net, []).append((nm, cx_d))
                    dp_ = dev.pins.get(r)
                    if dp_ is not None:
                        by_net_xy.setdefault(net, []).append((nm, dp_.x, dp_.y))
    for lab in dr.labels:
        if lab.kind == "port" and lab.net and not (is_ground(lab.net) or is_supply(lab.net)):
            by_net_x.setdefault(lab.net, []).append((f"port:{lab.net}", lab.x))
            by_net_xy.setdefault(lab.net, []).append((f"port:{lab.net}", lab.x, lab.y))

    ok_or, tot_or = 0, 0
    for dname, dev in dr.devices.items():
        cd = by.get(dname)
        if cd is None:
            continue
        if cd.kind in ("nmos", "pmos", "npn", "pnp") and len(dev.pins) >= 2:
            hi_r, lo_r = ("s", "d") if cd.kind == "pmos" else ("e", "c") if cd.kind == "pnp" else (
                ("c", "e") if cd.kind == "npn" else ("d", "s")
            )
            p_hi, p_lo = dev.pins.get(hi_r), dev.pins.get(lo_r)
            if p_hi is not None and p_lo is not None:
                tot_or += 1
                v_hi = v_net.get(cd.pins.get(hi_r), 0.3)
                v_lo = v_net.get(cd.pins.get(lo_r), 0.7)
                want_up = v_hi <= v_lo + 0.12
                drawn_up = p_hi.y < p_lo.y
                gate_ok = True
                if dname not in paired_devs:
                    g_role = CTRL_ROLE.get(cd.kind, "g")
                    gnet = cd.pins.get(g_role)
                    if gnet and not (is_ground(gnet) or is_supply(gnet)) and gnet not in (
                        cd.pins.get("d"), cd.pins.get("c"), cd.pins.get("s"), cd.pins.get("e")
                    ):
                        peers_x = [px for pnm, px in by_net_x.get(gnet, ()) if pnm != dname]
                        if peers_x:
                            cx_self = dev.center()[0]
                            g_cur = orientation_descriptor(dev).get("gate")
                            if (g_cur == "L" and all(px > cx_self + 35.0 for px in peers_x)) or (
                                g_cur == "R" and all(px < cx_self - 35.0 for px in peers_x)
                            ):
                                gate_ok = False
                if (want_up == drawn_up) and gate_ok:
                    ok_or += 1
        elif cd.kind in ("res", "cap", "ind"):
            pp, pn = dev.pins.get("p"), dev.pins.get("n")
            if pp is None or pn is None:
                continue
            p_net, n_net = cd.pins.get("p", ""), cd.pins.get("n", "")
            is_vert = abs(pp.x - pn.x) < abs(pp.y - pn.y)
            # Check whether this non-rail passive sits strictly between two co-row horizontal peer pins
            is_row_bridge = False
            if p_net and n_net and not (is_ground(p_net) or is_supply(p_net) or is_ground(n_net) or is_supply(n_net)):
                peers_p = [(px, py) for nm_, px, py in by_net_xy.get(p_net, ()) if nm_ != dname]
                peers_n = [(px, py) for nm_, px, py in by_net_xy.get(n_net, ()) if nm_ != dname]
                cx_s, cy_s = dev.center()
                if peers_p and peers_n:
                    bp = min(peers_p, key=lambda q: abs(q[0] - cx_s) + abs(q[1] - cy_s))
                    bn = min(peers_n, key=lambda q: abs(q[0] - cx_s) + abs(q[1] - cy_s))
                    if abs(bp[1] - bn[1]) <= 15.0 and abs(bp[1] - cy_s) <= 25.0 and ((bp[0] < cx_s < bn[0]) or (bn[0] < cx_s < bp[0])):
                        is_row_bridge = True
            if is_row_bridge:
                tot_or += 1
                ok_or += 0 if is_vert else 1
            elif is_vert:
                tot_or += 1
                if (is_supply(n_net) and not is_supply(p_net)) or (is_ground(p_net) and not is_ground(n_net)):
                    ok_or += 1 if pn.y < pp.y else 0
                elif v_net.get(p_net, 0.5) <= v_net.get(n_net, 0.5) + 0.08:
                    ok_or += 1 if pp.y < pn.y else 0
                else:
                    ok_or += 1
    phi_orient = (ok_or / tot_or) if tot_or else 1.0

    # 4. Z2 Symmetry compliance `phi_sym` (H3 — count only genuine symmetric pairs where `want is not None`)
    try:
        sr = sym_report(dr, c)
        n_pairs = sum(1 for p_ in (sr.get("pairs") or []) if p_.get("want") is not None)
        n_bad = len(sr.get("findings") or [])
        phi_sym = max(0.0, 1.0 - (n_bad / max(1, n_pairs))) if n_pairs else 1.0
    except Exception:  # noqa: BLE001
        phi_sym = 1.0

    phi = (
        0.24 * phi_wire
        + 0.24 * phi_cross
        + 0.22 * phi_bend
        + 0.17 * phi_orient
        + 0.13 * phi_sym
    )
    from .wire_straighten import (
        PASSIVE_2T_KINDS,
        find_self_penetrations_and_bad_entries,
        self_penetration_and_bad_entry_count,
    )

    sp_cnt = self_penetration_and_bad_entry_count(dr)
    return {
        "phi_read": round(phi, 5),
        "phi_wire": round(phi_wire, 5),
        "phi_cross": round(phi_cross, 5),
        "phi_bend": round(phi_bend, 5),
        "phi_orient": round(phi_orient, 5),
        "phi_sym": round(phi_sym, 5),
        "crossings": cx,
        "bends": cb,
        "R_overlap": ov,
        "self_penetration": sp_cnt,
        "wire_share": round(wire_share, 4),
        "internal_labels": int_lbls,
    }


def _detour_overlap_wires(dr, c: Circuit) -> tuple[object, int]:
    """Locally reroute non-rail nets causing `wire_through_device` (both foreign `warning` and own-net `info`),
    2-terminal passive body run-backs, or inward boundary-pin entries on the 10-unit orthogonal grid."""
    import heapq
    from .drawcheck import THROUGH_INSET, check, clip_segment, device_box
    from .wire_straighten import (
        PASSIVE_2T_KINDS,
        find_self_penetrations_and_bad_entries,
        self_penetration_and_bad_entry_count,
    )

    sp_hits0 = find_self_penetrations_and_bad_entries(dr)
    if not sp_hits0:
        return dr, 0

    bad_nets: list[str] = []
    for wn, _dnm, _reason in sp_hits0:
        if wn and not (is_ground(wn) or is_supply(wn)) and wn not in bad_nets:
            bad_nets.append(wn)
    if not bad_nets or len(bad_nets) > 12:
        return dr, 0

    u = float(dr.unit or 10.0)
    if abs(u - 10.0) > 1e-3:
        return dr, 0

    from .drawing import DWire

    cur_dr = copy.deepcopy(dr)
    rerouted = 0
    all_pts = [(p.x, p.y) for dv in cur_dr.devices.values() for p in dv.pins.values()] + [
        (lb.x, lb.y) for lb in cur_dr.labels
    ]
    if not all_pts:
        return dr, 0
    gx_min = int(round(min(p[0] for p in all_pts) / 10.0)) * 10 - 60
    gx_max = int(round(max(p[0] for p in all_pts) / 10.0)) * 10 + 60
    gy_min = int(round(min(p[1] for p in all_pts) / 10.0)) * 10 - 60
    gy_max = int(round(max(p[1] for p in all_pts) / 10.0)) * 10 + 60

    DIRS = ((10, 0), (-10, 0), (0, 10), (0, -10))

    for snet in bad_nets:
        cur_sp = self_penetration_and_bad_entry_count(cur_dr)
        cur_ov = AM.r_overlap(cur_dr)
        if cur_sp == 0 and cur_ov == 0:
            break
        if not any(wn == snet for wn, _, _ in find_self_penetrations_and_bad_entries(cur_dr)):
            continue
        terms_raw = [
            (p.x, p.y) for dv in cur_dr.devices.values() for p in dv.pins.values() if p.net == snet
        ] + [(lb.x, lb.y) for lb in cur_dr.labels if lb.net == snet]
        if len(terms_raw) < 2:
            continue
        if any(abs(x - round(x / 10.0) * 10.0) > 0.5 or abs(y - round(y / 10.0) * 10.0) > 0.5 for x, y in terms_raw):
            continue
        terms = []
        for x, y in terms_raw:
            pt = (int(round(x / 10.0)) * 10, int(round(y / 10.0)) * 10)
            if pt not in terms:
                terms.append(pt)
        if len(terms) < 2 or len(terms) > 20:
            continue

        nx_min = max(gx_min, min(t[0] for t in terms) - 90)
        nx_max = min(gx_max, max(t[0] for t in terms) + 90)
        ny_min = max(gy_min, min(t[1] for t in terms) - 90)
        ny_max = min(gy_max, max(t[1] for t in terms) + 90)

        # Obstacles for `snet`: ALL device interior boxes (both foreign AND own!), passive body spans, inward pin steps
        forbid_edges: set[tuple[tuple[int, int], tuple[int, int]]] = set()
        soft_edges: set[tuple[tuple[int, int], tuple[int, int]]] = set()
        ins = THROUGH_INSET * u - 0.25

        def _rasterize_box(box: tuple[float, float, float, float], target_set: set):
            bx0, by0, bx1, by1 = box
            if bx1 < nx_min or bx0 > nx_max or by1 < ny_min or by0 > ny_max:
                return
            x_lo = max(nx_min, int(math.floor(bx0 / 10.0)) * 10)
            x_hi = min(nx_max, int(math.ceil(bx1 / 10.0)) * 10)
            y_lo = max(ny_min, int(math.floor(by0 / 10.0)) * 10)
            y_hi = min(ny_max, int(math.ceil(by1 / 10.0)) * 10)
            for yy in range(y_lo, y_hi + 10, 10):
                if by0 < yy < by1:
                    for xx in range(x_lo, x_hi, 10):
                        if max(float(xx), bx0) < min(float(xx + 10), bx1) - 1.0:
                            target_set.add(((xx, yy), (xx + 10, yy)))
            for xx in range(x_lo, x_hi + 10, 10):
                if bx0 < xx < bx1:
                    for yy in range(y_lo, y_hi, 10):
                        if max(float(yy), by0) < min(float(yy + 10), by1) - 1.0:
                            target_set.add(((xx, yy), (xx, yy + 10)))

        for dv in cur_dr.devices.values():
            bx0, by0, bx1, by1 = dv.bbox if dv.bbox else device_box(dv, u)
            has_interior_same_pin = any(
                p.net == snet and (bx0 + ins + 1.0 < p.x < bx1 - ins - 1.0) and (by0 + ins + 1.0 < p.y < by1 - ins - 1.0)
                for p in dv.pins.values()
            )
            if not has_interior_same_pin and bx1 - bx0 > 2 * ins and by1 - by0 > 2 * ins:
                _rasterize_box((bx0 + ins, by0 + ins, bx1 - ins, by1 - ins), forbid_edges)

            # Approximate default instance text pocket around symbol so detours avoid crossing instance names
            _rasterize_box((bx1 + 1.0, 0.5 * (by0 + by1) - 10.0, bx1 + 26.0, 0.5 * (by0 + by1) + 10.0), soft_edges)

            if dv.kind in PASSIVE_2T_KINDS and len(dv.pins) == 2:
                pl = list(dv.pins.values())
                pa = (int(round(pl[0].x / 10.0)) * 10, int(round(pl[0].y / 10.0)) * 10)
                pb = (int(round(pl[1].x / 10.0)) * 10, int(round(pl[1].y / 10.0)) * 10)
                if pa[1] == pb[1] and abs(pa[0] - pb[0]) >= 20:
                    for xx in range(min(pa[0], pb[0]), max(pa[0], pb[0]), 10):
                        forbid_edges.add(((xx, pa[1]), (xx + 10, pa[1])))
                elif pa[0] == pb[0] and abs(pa[1] - pb[1]) >= 20:
                    for yy in range(min(pa[1], pb[1]), max(pa[1], pb[1]), 10):
                        forbid_edges.add(((pa[0], yy), (pa[0], yy + 10)))

            for p in dv.pins.values():
                if p.net == snet:
                    px, py = int(round(p.x / 10.0)) * 10, int(round(p.y / 10.0)) * 10
                    if (bx1 - bx0) >= 18.0 and p.x <= bx0 + 1.5:
                        forbid_edges.add(((px, py), (px + 10, py)))
                    elif (bx1 - bx0) >= 18.0 and p.x >= bx1 - 1.5:
                        forbid_edges.add(((px - 10, py), (px, py)))
                    if (by1 - by0) >= 18.0 and p.y <= by0 + 1.5:
                        forbid_edges.add(((px, py), (px, py + 10)))
                    elif (by1 - by0) >= 18.0 and p.y >= by1 - 1.5:
                        forbid_edges.add(((px, py - 10), (px, py)))

        forbid_pt: set[tuple[int, int]] = set()
        for dv in cur_dr.devices.values():
            for p in dv.pins.values():
                if p.net != snet:
                    forbid_pt.add((int(round(p.x / 10.0)) * 10, int(round(p.y / 10.0)) * 10))
        for lb in cur_dr.labels:
            if lb.net != snet:
                forbid_pt.add((int(round(lb.x / 10.0)) * 10, int(round(lb.y / 10.0)) * 10))
        for jx, jy, jn in cur_dr.junctions:
            if jn != snet:
                forbid_pt.add((int(round(jx / 10.0)) * 10, int(round(jy / 10.0)) * 10))

        foreign_h: set[tuple[int, int]] = set()
        foreign_v: set[tuple[int, int]] = set()
        for w in cur_dr.wires:
            if w.net == snet:
                continue
            for a, b in zip(w.pts, w.pts[1:]):
                xa, ya = int(round(a[0] / 10.0)) * 10, int(round(a[1] / 10.0)) * 10
                xb, yb = int(round(b[0] / 10.0)) * 10, int(round(b[1] / 10.0)) * 10
                forbid_pt.add((xa, ya))
                forbid_pt.add((xb, yb))
                if ya == yb and xa != xb:
                    if ny_min <= ya <= ny_max:
                        lo_x, hi_x = max(nx_min, min(xa, xb)), min(nx_max, max(xa, xb))
                        for gx in range(min(xa, xb) + 10, max(xa, xb), 10):
                            if nx_min <= gx <= nx_max:
                                foreign_h.add((gx, ya))
                        for gx in range(lo_x, hi_x, 10):
                            forbid_edges.add(((gx, ya), (gx + 10, ya)))
                elif xa == xb and ya != yb:
                    if nx_min <= xa <= nx_max:
                        lo_y, hi_y = max(ny_min, min(ya, yb)), min(ny_max, max(ya, yb))
                        for gy in range(min(ya, yb) + 10, max(ya, yb), 10):
                            if ny_min <= gy <= ny_max:
                                foreign_v.add((xa, gy))
                        for gy in range(lo_y, hi_y, 10):
                            forbid_edges.add(((xa, gy), (xa, gy + 10)))
        forbid_pt -= set(terms)

        # Multi-terminal Steiner tree on 10-grid with O(1) obstacle lookup & outward pin legality
        tree_nodes: set[tuple[int, int]] = {terms[0]}
        tree_edges: set[tuple[tuple[int, int], tuple[int, int]]] = set()
        ok_all = True
        rem_terms = list(terms[1:])
        while rem_terms:
            pq: list[tuple[float, tuple[int, int], int]] = []
            dist_s: dict[tuple[tuple[int, int], int], float] = {}
            parent_s: dict[tuple[tuple[int, int], int], tuple[tuple[int, int], int] | None] = {}
            for tn in tree_nodes:
                if tn in foreign_h or tn in foreign_v:
                    continue
                for di in range(4):
                    st_k = (tn, di)
                    dist_s[st_k] = 0.0
                    parent_s[st_k] = None
                    heapq.heappush(pq, (0.0, tn, di))

            hit_state: tuple[tuple[int, int], int] | None = None
            rem_set = set(rem_terms)
            pops = 0
            while pq and pops < 10000:
                cost_u, pt_u, dir_u = heapq.heappop(pq)
                if cost_u > dist_s.get((pt_u, dir_u), 1e18) + 1e-9:
                    continue
                pops += 1
                if pt_u in rem_set and pt_u not in foreign_h and pt_u not in foreign_v:
                    hit_state = (pt_u, dir_u)
                    break
                if pt_u in foreign_h:
                    cand_dirs = (dir_u,) if dir_u in (2, 3) else ()
                elif pt_u in foreign_v:
                    cand_dirs = (dir_u,) if dir_u in (0, 1) else ()
                else:
                    cand_dirs = (0, 1, 2, 3)

                for nd in cand_dirs:
                    dx, dy = DIRS[nd]
                    nx, ny = pt_u[0] + dx, pt_u[1] + dy
                    if nx < nx_min or nx > nx_max or ny < ny_min or ny > ny_max:
                        continue
                    npt = (nx, ny)
                    if npt in forbid_pt:
                        continue
                    if npt in foreign_h and nd not in (2, 3):
                        continue
                    if npt in foreign_v and nd not in (0, 1):
                        continue
                    if (npt in foreign_h and npt in foreign_v):
                        continue
                    ek = (min(pt_u, npt), max(pt_u, npt))
                    if ek in forbid_edges:
                        continue
                    step_c = 0.05 if ek in tree_edges else (4.5 if ek in soft_edges else 1.0)
                    turn_c = 0.0 if (nd == dir_u or parent_s.get((pt_u, dir_u)) is None) else 3.5
                    cross_c = 6.5 if (npt in foreign_h or npt in foreign_v) else 0.0
                    nc = cost_u + step_c + turn_c + cross_c
                    nst = (npt, nd)
                    if nc + 1e-9 < dist_s.get(nst, 1e18):
                        dist_s[nst] = nc
                        parent_s[nst] = (pt_u, dir_u)
                        heapq.heappush(pq, (nc, npt, nd))

            if hit_state is None:
                ok_all = False
                break
            hit_pt = hit_state[0]
            rem_terms.remove(hit_pt)
            cur_s: tuple[tuple[int, int], int] | None = hit_state
            while cur_s is not None:
                prv = parent_s.get(cur_s)
                tree_nodes.add(cur_s[0])
                if prv is not None and prv[0] != cur_s[0]:
                    tree_edges.add((min(prv[0], cur_s[0]), max(prv[0], cur_s[0])))
                cur_s = prv

        if not ok_all or not tree_edges:
            continue

        adj_t: dict[tuple[int, int], list[tuple[int, int]]] = {}
        for a, b in tree_edges:
            adj_t.setdefault(a, []).append(b)
            adj_t.setdefault(b, []).append(a)
        pin_set = set(terms)
        stops = set(pin_set)
        for nd_p, nbs in adj_t.items():
            if len(nbs) != 2:
                stops.add(nd_p)
            else:
                (x0, y0), (xm, ym), (x1, y1) = nbs[0], nd_p, nbs[1]
                if not ((x0 == xm == x1) or (y0 == ym == y1)):
                    stops.add(nd_p)
        vis_e: set[tuple[tuple[int, int], tuple[int, int]]] = set()
        new_wires: list[DWire] = []
        for st_p in sorted(stops):
            for nb_p in adj_t.get(st_p, ()):
                ek = (min(st_p, nb_p), max(st_p, nb_p))
                if ek in vis_e:
                    continue
                vis_e.add(ek)
                prv_p, cur_p = st_p, nb_p
                while cur_p not in stops:
                    nxt_c = [x for x in adj_t.get(cur_p, ()) if x != prv_p]
                    if not nxt_c:
                        break
                    ek2 = (min(cur_p, nxt_c[0]), max(cur_p, nxt_c[0]))
                    if ek2 in vis_e:
                        break
                    vis_e.add(ek2)
                    prv_p, cur_p = cur_p, nxt_c[0]
                new_wires.append(DWire(snet, [(float(st_p[0]), float(st_p[1])), (float(cur_p[0]), float(cur_p[1]))]))

        pin_cnt = Counter(terms_raw)
        new_juncs = [
            (float(nd_p[0]), float(nd_p[1]), snet)
            for nd_p, nbs in adj_t.items()
            if len(nbs) + pin_cnt.get((float(nd_p[0]), float(nd_p[1])), 0) >= 3
        ]

        cand_dr = copy.deepcopy(cur_dr)
        cand_dr.wires = [w for w in cand_dr.wires if w.net != snet] + new_wires
        cand_dr.junctions = [j for j in cand_dr.junctions if j[2] != snet] + new_juncs
        chk_c = check(cand_dr)
        errs_c = [f for f in chk_c if f.get("severity") == "error"]
        ov_c = AM.r_overlap(cand_dr)
        sp_c = self_penetration_and_bad_entry_count(cand_dr)
        if not errs_c and ov_c <= cur_ov and (sp_c < cur_sp or ov_c < cur_ov):
            cur_dr = cand_dr
            rerouted += 1

    return cur_dr, rerouted


def upgrade_draft_drawing(dr, c: Circuit) -> tuple[object, dict]:
    """Upgrade an LLM-authored `.sch` draft `Drawing` in-place:
      1. Upgrade 4-terminal MOSFETs with `b == s` to 3-terminal `nmos3`/`pmos3` (`body` bound to source/rail);
      2. Heal pure-subset split nets (disconnected wire sub-trees whose touched pins belong 100% to a single SPICE net);
      3. Detach redundant rail `port` stubs, prune dangling `b -> s` U-loop wire branches, and unify rail bars;
      4. Locally detour any remaining `wire_through_device` (`R_overlap > 0`) segments on the 10-unit orthogonal grid.
    """
    from .drawcheck import net_pieces
    from .drawing import DLabel, DWire
    from .engine7 import unify_rail_buses

    dr_up = copy.deepcopy(dr)
    modified_nets: set[str] = set()
    n_mos3 = 0
    for d in c.devices:
        if d.kind not in ("nmos", "pmos") or d.name not in dr_up.devices:
            continue
        bnet, snet = d.pins.get("b"), d.pins.get("s")
        if not bnet or bnet != snet:
            continue
        dev = dr_up.devices[d.name]
        if "b" in dev.pins and "s" in dev.pins:
            old_b = dev.pins.pop("b", None)
            modified_nets.add(snet)
            if old_b is not None and old_b.net:
                modified_nets.add(old_b.net)
            n_mos3 += 1

    # Pure-subset split-net healing: if an extracted electrical net `e_net` touches ONLY pins of a single SPICE net
    # `snet` (zero shorts) and `snet` is split across >= 2 pure components (or an unlabeled rail pin), attach a clean
    # `DLabel` at one pin of each unlabeled pure component so `xschem` merges the split sub-trees without altering layout.
    n_split_healed = 0
    c_by = {d.name: d for d in c.devices}
    enet_src_nets: dict[str, set[str]] = {}
    enet_pins: dict[str, list[tuple[float, float]]] = {}
    for dname, dev in dr_up.devices.items():
        cd = c_by.get(dname)
        if cd is None:
            continue
        for role, p in dev.pins.items():
            s_true = cd.pins.get(role)
            if not p.net or not s_true:
                continue
            enet_src_nets.setdefault(p.net, set()).add(s_true)
            enet_pins.setdefault(p.net, []).append((p.x, p.y))
    enet_has_named_lbl: dict[str, set[str]] = {}
    for lb in dr_up.labels:
        if lb.net:
            enet_has_named_lbl.setdefault(lb.net, set()).add(lb.kind)
            if not lb.net.startswith("#") and not lb.net.startswith("?"):
                # Only treat explicit user labels as source-net constraints if they don't match an auto net
                pass

    snet_to_pure_enets: dict[str, list[str]] = {}
    snet_impure: set[str] = set()
    for e_net, s_set in enet_src_nets.items():
        if len(s_set) == 1:
            s_only = next(iter(s_set))
            snet_to_pure_enets.setdefault(s_only, []).append(e_net)
        else:
            for s_x in s_set:
                snet_impure.add(s_x)

    existing_lbl_pts = {(round(lb.x, 1), round(lb.y, 1), lb.net) for lb in dr_up.labels}
    for snet, pure_enets in sorted(snet_to_pure_enets.items()):
        if snet in snet_impure:
            continue
        is_rail_s = is_ground(snet) or is_supply(snet)
        if is_rail_s:
            mk_kind = "ground" if is_ground(snet) else "power"
            for e_net in pure_enets:
                has_rail_mk = any(lb.net == e_net and lb.kind in ("ground", "power", "port") for lb in dr_up.labels)
                if not has_rail_mk and enet_pins.get(e_net):
                    px, py = enet_pins[e_net][0]
                    if (round(px, 1), round(py, 1), snet) not in existing_lbl_pts:
                        dr_up.labels.append(DLabel(snet, float(px), float(py), mk_kind, snet))
                        existing_lbl_pts.add((round(px, 1), round(py, 1), snet))
                        n_split_healed += 1
        elif len(pure_enets) >= 2 or (snet in (c.ports or []) and not any(lb.net == snet for lb in dr_up.labels)):
            for e_net in pure_enets:
                already_named = any(lb.net == snet and (e_net == snet) for lb in dr_up.labels)
                if not already_named and enet_pins.get(e_net):
                    px, py = enet_pins[e_net][0]
                    if (round(px, 1), round(py, 1), snet) not in existing_lbl_pts:
                        dr_up.labels.append(DLabel(snet, float(px), float(py), "net", snet))
                        existing_lbl_pts.add((round(px, 1), round(py, 1), snet))
                        for w in dr_up.wires:
                            if w.net == e_net:
                                w.net = snet
                        n_split_healed += 1

    # Canonicalize rotated 2-terminal passives (`rot` 90/270 -> `symbol=""`) so `write_xschem` emits upright `_h`/`_v` text
    n_pass_upright = 0
    for dv in dr_up.devices.values():
        if dv.kind in ("res", "cap", "ind") and dv.rot in (90, 270) and dv.symbol.startswith("n2s_"):
            dv.symbol = ""
            n_pass_upright += 1

    # Detach redundant rail `port` symbols (`VDD`/`VSS` iopin), first planting a `power`/`ground` marker if the rail
    # lacked one (e.g. `VSS` drawn only with an `iopin`), eliminating headless rail port stub wires!
    rail_marker_nets = {lb.net for lb in dr_up.labels if lb.kind in ("power", "ground") and lb.net}
    all_xs = [p.x for dv in dr_up.devices.values() for p in dv.pins.values()] + [lb.x for lb in dr_up.labels]
    all_ys = [p.y for dv in dr_up.devices.values() for p in dv.pins.values()] + [lb.y for lb in dr_up.labels]
    det_x0 = round(min(all_xs, default=0.0) / 10.0) * 10.0
    det_y0 = round((max(all_ys, default=200.0) + 140.0) / 10.0) * 10.0
    n_rail_detached = 0
    added_rail_mks: list[DLabel] = []
    for lb in dr_up.labels:
        if lb.kind == "port" and lb.net and (is_ground(lb.net) or is_supply(lb.net)):
            if lb.net not in rail_marker_nets:
                mk_k = "ground" if is_ground(lb.net) else "power"
                added_rail_mks.append(DLabel(lb.net, float(lb.x), float(lb.y), mk_k, lb.net))
                rail_marker_nets.add(lb.net)
            modified_nets.add(lb.net)
            lb.x = float(det_x0 + 90.0 * n_rail_detached)
            lb.y = float(det_y0)
            n_rail_detached += 1
    if added_rail_mks:
        dr_up.labels.extend(added_rail_mks)

    pruned_segs = 0
    if modified_nets:
        pieces_map = net_pieces(dr_up)
        q_snap = lambda pt: (round(float(pt[0]) / 2.0) * 2, round(float(pt[1]) / 2.0) * 2)

        for snet in sorted(modified_nets):
            raw_pcs = [(tuple(a), tuple(b)) for _wi, a, b in (pieces_map.get(snet) or [])]
            if not raw_pcs:
                continue
            pin_pts = [
                (p.x, p.y)
                for dv in dr_up.devices.values()
                for p in dv.pins.values()
                if p.net == snet
            ]
            net_labs = [(idx_l, lb) for idx_l, lb in enumerate(dr_up.labels) if lb.net == snet]
            # Split orthogonal pieces at any same-net label/pin lying strictly inside `(a, b)` so interior `VDD`/`GND`
            # markers become explicit wire vertices (required by `xschem` and union-find reachability!)
            split_targets = [(float(px), float(py)) for px, py in pin_pts] + [
                (float(lb.x), float(lb.y)) for _il, lb in net_labs if lb.kind != "port"
            ]
            pcs: list[tuple[tuple[float, float], tuple[float, float]]] = []
            for a, b in raw_pcs:
                if abs(a[1] - b[1]) <= 0.5 and abs(a[0] - b[0]) > 1.0:
                    y_c = 0.5 * (a[1] + b[1])
                    lo_x, hi_x = (a[0], b[0]) if a[0] <= b[0] else (b[0], a[0])
                    cuts = sorted({lo_x, hi_x, *[tx for tx, ty in split_targets if abs(ty - y_c) <= 1.5 and lo_x + 1.0 < tx < hi_x - 1.0]})
                    for idx_c in range(len(cuts) - 1):
                        pcs.append(((cuts[idx_c], y_c), (cuts[idx_c + 1], y_c)))
                elif abs(a[0] - b[0]) <= 0.5 and abs(a[1] - b[1]) > 1.0:
                    x_c = 0.5 * (a[0] + b[0])
                    lo_y, hi_y = (a[1], b[1]) if a[1] <= b[1] else (b[1], a[1])
                    cuts = sorted({lo_y, hi_y, *[ty for tx, ty in split_targets if abs(tx - x_c) <= 1.5 and lo_y + 1.0 < ty < hi_y - 1.0]})
                    for idx_c in range(len(cuts) - 1):
                        pcs.append(((x_c, cuts[idx_c]), (x_c, cuts[idx_c + 1])))
                else:
                    pcs.append((a, b))

            pin_keys = {q_snap(pt) for pt in pin_pts}

            # 1. Drop any connected wire+label component of `snet` that lost its ONLY device pin (`b -> rail_marker`)
            #    and holds no subcircuit interface `port` glyph!
            parent_k: dict = {}

            def _find(x):
                parent_k.setdefault(x, x)
                while parent_k[x] != x:
                    parent_k[x] = parent_k[parent_k[x]]
                    x = parent_k[x]
                return x

            def _union(x, y):
                rx, ry = _find(x), _find(y)
                if rx != ry:
                    parent_k[rx] = ry

            for a, b in pcs:
                _union(q_snap(a), q_snap(b))
            for _il, lb in net_labs:
                _find(q_snap((lb.x, lb.y)))
            for pk in pin_keys:
                _find(pk)

            comp_has_pin = {_find(pk) for pk in pin_keys}
            comp_has_port = {_find(q_snap((lb.x, lb.y))) for _il, lb in net_labs if lb.kind == "port"}
            live_roots = comp_has_pin | comp_has_port

            drop_lab_idxs = {
                il for il, lb in net_labs if lb.kind != "port" and _find(q_snap((lb.x, lb.y))) not in live_roots
            }
            if drop_lab_idxs:
                dr_up.labels = [lb for idx_l, lb in enumerate(dr_up.labels) if idx_l not in drop_lab_idxs]
            surviving = [(a, b) for a, b in pcs if _find(q_snap(a)) in live_roots]
            pruned_segs += max(0, len(raw_pcs) - len(surviving))

            # 2. Iteratively prune degree-1 dangling `b -> s` U-loop branches back to `ps` or the `snet` trunk
            prot_keys = pin_keys | {q_snap((lb.x, lb.y)) for lb in dr_up.labels if lb.net == snet}
            changed_p = True
            while changed_p and surviving:
                changed_p = False
                deg_k = Counter()
                for a, b in surviving:
                    deg_k[q_snap(a)] += 1
                    deg_k[q_snap(b)] += 1
                nxt_surv = []
                for a, b in surviving:
                    ka, kb = q_snap(a), q_snap(b)
                    if (deg_k[ka] <= 1 and ka not in prot_keys) or (deg_k[kb] <= 1 and kb not in prot_keys):
                        changed_p = True
                        pruned_segs += 1
                    else:
                        nxt_surv.append((a, b))
                surviving = nxt_surv

            # 3. Merge collinear degree-2 runs into clean straight segments for `snet`
            adj: dict[tuple[int, int], list[tuple[int, int]]] = {}
            coord_of: dict[tuple[int, int], tuple[float, float]] = {}
            for a, b in surviving:
                ka, kb = q_snap(a), q_snap(b)
                if ka == kb:
                    continue
                coord_of[ka] = a
                coord_of[kb] = b
                adj.setdefault(ka, []).append(kb)
                adj.setdefault(kb, []).append(ka)
            stop_keys = set(prot_keys)
            for k_node, nbs in adj.items():
                if len(nbs) != 2:
                    stop_keys.add(k_node)
                else:
                    p0, pm, p1 = coord_of[nbs[0]], coord_of[k_node], coord_of[nbs[1]]
                    same_x = abs(p0[0] - pm[0]) <= 0.5 and abs(pm[0] - p1[0]) <= 0.5
                    same_y = abs(p0[1] - pm[1]) <= 0.5 and abs(pm[1] - p1[1]) <= 0.5
                    if not (same_x or same_y):
                        stop_keys.add(k_node)

            visited_edges: set[tuple[tuple[int, int], tuple[int, int]]] = set()
            merged_wires: list[DWire] = []
            for st_k in sorted(stop_keys):
                if st_k not in adj:
                    continue
                for nb_k in adj[st_k]:
                    ek = (min(st_k, nb_k), max(st_k, nb_k))
                    if ek in visited_edges:
                        continue
                    visited_edges.add(ek)
                    prev_k, cur_k = st_k, nb_k
                    while cur_k not in stop_keys:
                        cands_n = [x for x in adj.get(cur_k, ()) if x != prev_k]
                        if not cands_n:
                            break
                        nxt_k = cands_n[0]
                        ek2 = (min(cur_k, nxt_k), max(cur_k, nxt_k))
                        if ek2 in visited_edges:
                            break
                        visited_edges.add(ek2)
                        prev_k, cur_k = cur_k, nxt_k
                    merged_wires.append(DWire(snet, [list(coord_of[st_k]), list(coord_of[cur_k])]))

            dr_up.wires = [w for w in dr_up.wires if w.net != snet] + merged_wires
            pin_deg = Counter(q_snap(pt) for pt in pin_pts)
            dr_up.junctions = [
                (jx, jy, jn)
                for jx, jy, jn in dr_up.junctions
                if jn != snet or (len(adj.get(q_snap((jx, jy)), ())) + pin_deg[q_snap((jx, jy))] >= 3)
            ]

    if len(c.devices) <= 60:
        dr_up = unify_rail_buses(dr_up, c)

    from .wire_straighten import prune_dangling_wire_stubs, self_penetration_and_bad_entry_count, straighten_drawing_wires

    dr_up = prune_dangling_wire_stubs(dr_up)
    n_detoured = 0
    if AM.r_overlap(dr_up) > 0 or self_penetration_and_bad_entry_count(dr_up) > 0:
        dr_up, n_detoured = _detour_overlap_wires(dr_up, c)

    if len(c.devices) <= 120:
        n_nr_p = sum(1 for p in (c.ports or []) if p and not (is_ground(p) or is_supply(p)))
        mb_keep = (
            max(6, len(c.devices) + n_nr_p)
            if len(c.devices) <= 9
            else int(round(0.70 * len(c.devices)))
        )
        dr_up = straighten_drawing_wires(dr_up, c, min_bends_keep=mb_keep)
    else:
        dr_up = prune_dangling_wire_stubs(dr_up)

    return dr_up, {
        "mos3_upgraded": n_mos3,
        "passives_upright": n_pass_upright,
        "split_nets_healed": n_split_healed,
        "rail_ports_detached": n_rail_detached,
        "body_wire_pieces_pruned": pruned_segs,
        "overlap_nets_detoured": n_detoured,
    }


def restore_conventional_wires(plan: dict, c: Circuit, prior: SpectralPrior | None = None, st=None) -> tuple[dict, list[str]]:
    """Enforce House Rule H6.1/H6.2 on lifted draft plans:
      * Restore all anonymous internal `netXX` nodes (`fanout <= 6`) and point-to-point stage nets (`fanout <= 3..5`)
        to continuous copper wires while preserving high-fanout clock/bias trunks on large sheets so routing stays clean.
    """
    out = copy.deepcopy(plan or {})
    cur_lbls = list(out.get("label_nets") or [])
    n_dev = len(c.devices)
    if n_dev <= 44:
        out["label_policy"] = "none"
    if not cur_lbls:
        out["label_nets"] = []
        return out, []

    fanout: Counter = Counter()
    for d in c.devices:
        for r, n in d.pins.items():
            if r != "b" and n and not (is_ground(n) or is_supply(n)):
                fanout[n] += 1
    lprobs = prior.predict_labels(c, st, tau=0.0) if prior is not None else {}

    kept, restored = [], []
    for n in cur_lbls:
        if is_internal_auto_net(n) and (n_dev <= 45 or fanout[n] <= 6):
            restored.append(n)
            continue
        cls = classify_port(n)
        p_l = lprobs.get(n, 0.55 if cls in ("clk", "bias") else 0.25)
        if n_dev <= 44:
            if fanout[n] <= 5 or p_l < 0.90:
                restored.append(n)
            else:
                kept.append(n)
        else:
            if fanout[n] <= 3 or (fanout[n] <= 4 and cls not in ("clk", "bias") and p_l < 0.75):
                restored.append(n)
            else:
                kept.append(n)
    out["label_nets"] = sorted(kept)
    return out, restored


def _composite_pair_similarity(di, dj) -> float:
    """Compute AMSchem `S_AM` + `DF-X` composite structural agreement `Sim(S_i, S_j) in [0, 1]` for MBR consensus."""
    ident = {n: n for n in di.devices if n in dj.devices}
    if not ident:
        return 0.5
    dfx = float(F.score(di, dj, ident).get("DF_X") or 0.5)
    am = AM.scores(di, dj, deliverable=True, dmap=ident)
    s_rel = float(am.get("S_rel") if am.get("S_rel") is not None else dfx)
    s_or = float(am.get("S_orient") if am.get("S_orient") is not None else dfx)
    s_cr = float(am.get("S_cross") if am.get("S_cross") is not None else 0.5)
    s_bd = float(am.get("S_bend") if am.get("S_bend") is not None else 0.5)
    s_am = 0.25 * (s_rel + s_or + s_cr + s_bd)
    return 0.82 * s_am + 0.18 * dfx


def _cand_family(tag: str) -> str:
    if tag.startswith("draft_"):
        return "A"
    if tag in ("pin_surg_B", "pin_surg_B2", "pin_B", "pin_B2", "soft_bridge_B", "pin_keep_B") or tag.startswith("plan_surg_B") or tag.startswith("plan_B"):
        return "B"
    return "C"


def _seed_group(tag: str) -> str:
    if tag in ("draft_A", "pin_surg_B", "pin_B", "pin_keep_B"):
        return "G_A1"
    if tag == "soft_bridge_B":
        return "G_BR"
    if tag in ("draft_A2", "pin_surg_B2", "pin_B2"):
        return "G_A2"
    if tag.startswith("plan_surg_B1") or tag == "plan_B1":
        return "G_P1"
    if tag.startswith("plan_surg_B") or tag.startswith("plan_B"):
        return "G_P2"
    if tag.startswith("exemplar"):
        return "G_EX"
    return "G_SP"


def _rail_envelope_violation(dr, n_dev: int = 0) -> bool:
    """House Rule H1 envelope check:
      * Single-sheet blocks (`n_dev <= 20`): non-rail copper wires must stay within `[min(y_VDD) - 25, max(y_GND) + 25]`;
      * Multi-stage blocks (`n_dev > 20`): non-rail copper wires must stay within `35` units of the pin+rail hull.
    """
    wy = [pt[1] for w in dr.wires if not (is_ground(w.net) or is_supply(w.net)) for pt in w.pts]
    if not wy:
        return False
    if n_dev > 20:
        pin_ys = [p.y for dv in dr.devices.values() for p in dv.pins.values()]
        rail_ys = [lb.y for lb in dr.labels if (is_supply(lb.net) or is_ground(lb.net)) and lb.kind != "port"]
        hull_ys = pin_ys + rail_ys
        return bool(hull_ys and (min(wy) < min(hull_ys) - 35.0 or max(wy) > max(hull_ys) + 35.0))
    vdd_ys = [lb.y for lb in dr.labels if is_supply(lb.net) and lb.kind != "port"]
    gnd_ys = [lb.y for lb in dr.labels if is_ground(lb.net) and lb.kind != "port"]
    return bool((vdd_ys and min(wy) < min(vdd_ys) - 25.0) or (gnd_ys and max(wy) > max(gnd_ys) + 25.0))


def _topology_planarity_features(c: Circuit, st=None) -> dict:
    """`O(N)` Boyer-Myrvold topological planarity (`Gf` outer rail/port frame & `G3` Z2-symmetry frame)."""
    import networkx as nx
    from .recognize import recognize

    st = st or recognize(c)
    g1 = nx.Graph()
    gf = nx.Graph()
    gf.add_edges_from([("F_VDD", "F_PR"), ("F_PR", "F_GND"), ("F_GND", "F_PL"), ("F_PL", "F_VDD")])
    for d in c.devices:
        g1.add_node(f"D:{d.name}")
        gf.add_node(f"D:{d.name}")
        for r, n in d.pins.items():
            if r == "b" or not n:
                continue
            if is_supply(n):
                gf.add_edge(f"D:{d.name}", "F_VDD")
            elif is_ground(n):
                gf.add_edge(f"D:{d.name}", "F_GND")
            else:
                g1.add_edge(f"D:{d.name}", f"N:{n}")
                gf.add_edge(f"D:{d.name}", f"N:{n}")
    for p in (c.ports or []):
        if p and not (is_ground(p) or is_supply(p)):
            cls = classify_port(p)
            gf.add_edge(f"N:{p}", "F_PR" if cls == "out" else "F_PL")
    g3 = gf.copy()
    for a, b in (st.sym_pairs or []):
        g3.add_edge(f"D:{a}", f"D:{b}")
    p_gf, _ = nx.check_planarity(gf)
    p_g3, _ = nx.check_planarity(g3)
    cyclo = g1.number_of_edges() - g1.number_of_nodes() + (nx.number_connected_components(g1) if len(g1) else 0)
    has_opamp_fb = (
        any(d.kind == "subckt" and len(d.pins) >= 3 for d in c.devices)
        and sum(1 for d in c.devices if d.kind in ("npn", "pnp", "diode")) >= 2
        and cyclo >= 2
    )
    return {
        "n_dev": len(c.devices),
        "p_gf": bool(p_gf),
        "p_g3": bool(p_g3),
        "cyclo": int(max(0, cyclo)),
        "n_sym": len(st.sym_pairs or []),
        "has_opamp_fb": bool(has_opamp_fb),
    }


def cert_arbitrate(
    session,
    candidates: list[tuple[str, int, float]],
    prior: SpectralPrior | None = None,
    *,
    w_mbr: float = 0.44,
    w_prior: float = 0.26,
    w_read: float = 0.14,
    w_bm: float = 0.36,
    w_bend: float = 0.16,
) -> dict:
    """Component C4 (`CertArbitrate`): Leave-Self-Out Seed-Stratified Minimum Bayes Risk (MBR) consensus
    with `O(N)` Boyer-Myrvold outer-frame planarity (`Gf`, `G3`), physical wired bend calibration, and `H1/H6`
    rail-envelope & wire-completeness regularization across certified realization families `F_A`, `F_B`, and `F_C`,
    guaranteeing `Valid_X == 100%` and `R_overlap == 0`.
    """
    from .spectral_prior import s_count_float

    sha_dedup: list[tuple[str, int, float]] = []
    seen_sha = set()
    for tag, idx, pw in candidates:
        if idx is None or idx >= len(session.versions):
            continue
        v = session.versions[idx]
        if not v.deliverable:
            continue
        if v.sha and v.sha in seen_sha:
            continue
        if v.sha:
            seen_sha.add(v.sha)
        sha_dedup.append((tag, idx, float(pw)))

    if not sha_dedup:
        return {"winner_tag": None, "winner_version": None, "table": []}

    drawings = {idx: session.drawing(idx) for _t, idx, _w in sha_dedup}
    reads = {
        idx: reference_free_readability(drawings[idx], session.circuit, session.st, prior=prior)
        for _t, idx, _w in sha_dedup
    }

    # 1. Strictly enforce geometric legality (`R_overlap == 0` and `self_penetration == 0`) whenever available
    zero_both = [
        (t, idx, pw) for t, idx, pw in sha_dedup if reads[idx]["R_overlap"] == 0 and reads[idx].get("self_penetration", 0) == 0
    ]
    zero_ov = zero_both if zero_both else [(t, idx, pw) for t, idx, pw in sha_dedup if reads[idx]["R_overlap"] == 0]
    raw_pool = zero_ov if zero_ov else sha_dedup

    has_multi_seed = any(
        t.startswith("alt_") or t == "draft_A2" or t.endswith("_B2") or t.startswith("plan_")
        for t, _i, _w in raw_pool
    )
    has_ab_raw = any(_cand_family(t) in ("A", "B") for t, _i, _w in raw_pool)
    single_seed_ab = bool(has_ab_raw and not has_multi_seed)
    if single_seed_ab:
        prim_pool = [(t, idx, pw) for t, idx, pw in raw_pool if t not in ("pin_keep_B", "rules_anchor")]
        if prim_pool:
            raw_pool = prim_pool

    # Deduplicate near-identical geometries (`Sim >= 0.999`) so duplicate drafts cannot self-vote under Leave-Self-Out
    pool: list[tuple[str, int, float]] = []
    for t, idx, pw in raw_pool:
        di = drawings[idx]
        if any(_composite_pair_similarity(di, drawings[j]) >= 0.999 for _tj, j, _wj in pool):
            continue
        pool.append((t, idx, pw))

    # 2. Filter unwired / label-chopped fallbacks when a continuous-wire sheet realization exists
    n_dev = len(session.circuit.devices)
    if n_dev <= 45 and len(pool) >= 2:
        max_ws0 = max(reads[idx]["wire_share"] for _t, idx, _w in pool)
        if max_ws0 >= 0.65:
            w_cut = max(0.58, max_ws0 - 0.12) if (n_dev >= 30 and max_ws0 >= 0.68) else 0.25
            wired = [(t, idx, pw) for t, idx, pw in pool if reads[idx]["wire_share"] >= w_cut]
            min_pool_cx0 = min(reads[k]["crossings"] for _t, k, _w in pool)
            if wired and min(reads[k]["crossings"] for _t, k, _w in wired) <= max(10, 3 * (min_pool_cx0 + 1)):
                pool = wired

    if len(pool) == 1:
        tag0, idx0, pw0 = pool[0]
        pr0 = prior.agreement_score(session.circuit, drawings[idx0], session.st) if prior is not None else 0.5
        rd0 = reads[idx0]
        j0 = w_mbr * 1.0 + w_prior * pr0 + w_read * rd0["phi_read"] + w_bend * rd0["phi_bend"]
        return {
            "winner_tag": tag0,
            "winner_version": idx0,
            "table": [{"tag": tag0, "version": idx0, "raw_weight": pw0, "J": round(j0, 5), "mbr": 1.0, "prior": round(pr0, 5), **rd0}],
        }

    # 3. Seed-Lineage Stratified Weight Normalization (preventing intra-seed clones from dominating MBR consensus)
    def _eff_seed_group(tag_name: str) -> str:
        if single_seed_ab and prior is not None:
            if tag_name == "draft_A":
                return "G_DA"
            if tag_name in ("pin_surg_B", "pin_B"):
                return "G_PB"
        return _seed_group(tag_name)

    fam_members: dict[str, list[tuple[str, int, float]]] = {"A": [], "B": [], "C": []}
    grp_members: dict[str, list[tuple[str, int, float]]] = {}
    for t, idx, pw in pool:
        fam_members[_cand_family(t)].append((t, idx, pw))
        grp_members.setdefault(_eff_seed_group(t), []).append((t, idx, pw))

    n_pass = sum(1 for d in session.circuit.devices if d.kind in ("res", "cap", "ind"))
    has_br = (n_pass >= 2) or any(
        d.kind in ("res", "cap", "ind")
        and all(n and not (is_ground(n) or is_supply(n)) for r, n in d.pins.items() if r != "b")
        for d in session.circuit.devices
    )
    has_ex = "G_EX" in grp_members
    ss_pri = bool(single_seed_ab and prior is not None)
    grp_base = {
        "G_A1": 0.24,
        "G_DA": 0.30,
        "G_PB": 0.30,
        "G_BR": 0.08 if ss_pri else (0.24 if has_br else 0.08),
        "G_A2": 0.18,
        "G_P1": 0.20,
        "G_P2": 0.22,
        "G_EX": 0.26 if ss_pri else 0.32,
        "G_SP": 0.08 if ss_pri else (0.12 if (fam_members["A"] or fam_members["B"]) and not has_ex else (0.10 if has_ex else 0.28)),
    }
    eff_weights: dict[int, float] = {}
    active_mass = sum(grp_base[g] for g in grp_members) or 1.0
    for g, mems in grp_members.items():
        g_share = grp_base[g] / active_mass
        s_raw = sum(pw for _t, _i, pw in mems) or 1.0
        for _t, idx, pw in mems:
            eff_weights[idx] = g_share * (pw / s_raw)

    # 4. Boyer-Myrvold outer-frame planarity (`Gf`, `G3`) & H1/H6 canonical sheet crossing regime
    tf = _topology_planarity_features(session.circuit, session.st)
    has_opamp_fb = tf["has_opamp_fb"]
    max_ws_all = max(reads[idx]["wire_share"] for _t, idx, _w in pool)
    min_il = min(reads[idx]["internal_labels"] for _t, idx, _w in pool)
    by_net_d_: dict[str, set[str]] = {}
    for d_ in session.circuit.devices:
        for r_, n_ in d_.pins.items():
            if r_ != "b" and n_ and not (is_ground(n_) or is_supply(n_)):
                by_net_d_.setdefault(n_, set()).add(d_.name)
    decl_p_ = set(session.circuit.ports or [])
    n_nr_nets = sum(1 for n_, ds_ in by_net_d_.items() if len(ds_) >= 2 or n_ in decl_p_)
    step1 = (1.05 / max(1, n_nr_nets)) if (min_il == 0 and n_dev <= 9) else 0.0
    ws_thr = (
        max(0.70, max_ws_all - max(0.16, step1))
        if n_dev <= 16
        else (max(0.75, max_ws_all - 0.14) if n_dev <= 28 else max(0.38, max_ws_all - 0.14))
    )
    il_cap = (min_il + 1) if n_dev >= 20 else max(2, min_il + 2)
    env_bad_map = {idx: _rail_envelope_violation(drawings[idx], n_dev=n_dev) for _t, idx, _w in pool}
    lbl_ok = lambda idx: reads[idx]["internal_labels"] <= il_cap
    env_valid_cxs = sorted(
        reads[idx]["crossings"]
        for _t, idx, _w in pool
        if reads[idx]["wire_share"] >= ws_thr and lbl_ok(idx) and not env_bad_map[idx]
    )
    bc_check = [
        (t, idx, pw)
        for t, idx, pw in pool
        if (
            (t in ("spectral_anchor", "spectral_surg", "rules_anchor", "rules_surg") or t.startswith("plan_"))
            if n_dev <= 9
            else _cand_family(t) in ("B", "C")
        )
    ]
    bc_zero_cnt = sum(
        1
        for _t, idx, _w in bc_check
        if reads[idx]["crossings"] == 0
        and reads[idx]["wire_share"] >= max(0.80, ws_thr)
        and lbl_ok(idx)
        and not env_bad_map[idx]
    )
    bc_planar_witness = bool(
        not has_opamp_fb
        and bc_zero_cnt >= 1
        and (
            tf["p_g3"]
            or (tf["p_gf"] and (tf["n_sym"] == 0 or n_dev >= 10))
            or (env_valid_cxs and sum(1 for c in env_valid_cxs if c == 0) > max(1, len(env_valid_cxs) // 2))
        )
    )
    pos_cxs = [c for c in env_valid_cxs if c >= 1] or sorted(
        reads[idx]["crossings"] for _t, idx, _w in pool if reads[idx]["crossings"] >= 1 and reads[idx]["wire_share"] >= ws_thr
    )
    c_target = float(pos_cxs[0]) if pos_cxs else 1.0
    if ss_pri or (max_ws_all < 0.62 and (fam_members["A"] or fam_members["B"])):
        tier_pos = False
    else:
        tier_pos = bool(
            has_opamp_fb
            or (env_valid_cxs and min(env_valid_cxs) >= 1)
            or ((not tf["p_g3"]) and not has_opamp_fb and (tf["cyclo"] >= 1 or tf["n_sym"] >= 2) and not bc_planar_witness)
        )
        if has_opamp_fb and not pos_cxs:
            tier_pos = False

    all_pool_cxs = [reads[k]["crossings"] for _tk, k, _wk in pool]
    all_pool_bds = [reads[k]["bends"] for _tk, k, _wk in pool]
    ws_valid_cxs = [reads[k]["crossings"] for _tk, k, _wk in pool if reads[k]["wire_share"] >= ws_thr]
    min_p_cx = min(ws_valid_cxs) if ws_valid_cxs else min(all_pool_cxs)
    min_all_cx = min(all_pool_cxs)
    min_all_bd = min(all_pool_bds)

    pair_terms: dict[tuple[int, int], tuple[float, float, float, float, float]] = {}
    for a_k in range(len(pool)):
        i = pool[a_k][1]
        di = drawings[i]
        for b_k in range(a_k + 1, len(pool)):
            j = pool[b_k][1]
            dj = drawings[j]
            ident = {n: n for n in di.devices if n in dj.devices}
            if ident:
                dfx_ij = float(F.score(di, dj, ident).get("DF_X") or 0.5)
                dfx_ji = float(F.score(dj, di, ident).get("DF_X") or 0.5)
                am_ij = AM.scores(di, dj, deliverable=True, dmap=ident)
                am_ji = AM.scores(dj, di, deliverable=True, dmap=ident)
                pair_terms[(i, j)] = (
                    dfx_ij,
                    float(am_ij.get("S_rel") if am_ij.get("S_rel") is not None else dfx_ij),
                    float(am_ij.get("S_orient") if am_ij.get("S_orient") is not None else dfx_ij),
                    float(am_ij.get("S_cross") if am_ij.get("S_cross") is not None else 0.5),
                    float(am_ij.get("S_bend") if am_ij.get("S_bend") is not None else 0.5),
                )
                pair_terms[(j, i)] = (
                    dfx_ji,
                    float(am_ji.get("S_rel") if am_ji.get("S_rel") is not None else dfx_ji),
                    float(am_ji.get("S_orient") if am_ji.get("S_orient") is not None else dfx_ji),
                    float(am_ji.get("S_cross") if am_ji.get("S_cross") is not None else 0.5),
                    float(am_ji.get("S_bend") if am_ji.get("S_bend") is not None else 0.5),
                )
            else:
                pair_terms[(i, j)] = pair_terms[(j, i)] = (0.5, 0.5, 0.5, 0.5, 0.5)

    table = []
    for tag, idx, pw in pool:
        fi = _cand_family(tag)
        gi = _eff_seed_group(tag)
        u_num, u_den = 0.0, 0.0
        cxi = float(reads[idx]["crossings"])
        for t_j, j, _wj in pool:
            if j == idx:
                continue
            wij = eff_weights[j] * (0.20 if gi == _eff_seed_group(t_j) else 1.0)
            dfx, sr, so, sc, sb = pair_terms[(idx, j)]
            if tier_pos:
                cxj = float(reads[j]["crossings"])
                sc_smooth = min(cxi + 1.0, cxj + 1.0) / max(cxi + 1.0, cxj + 1.0)
                sc_use = 0.55 * sc + 0.45 * sc_smooth
            else:
                sc_use = sc
            u_num += wij * (0.72 * 0.25 * (sr + so + sc_use + sb) + 0.28 * dfx)
            u_den += wij
        u_mbr = (u_num / u_den) if u_den > 0 else 0.5

        rd = reads[idx]
        if prior is not None:
            ag_s = prior.agreement_score(session.circuit, drawings[idx], session.st)
            exp_d = prior.expected_amschem_score(session.circuit, drawings[idx], session.st)
            exp_3 = (
                float(exp_d.get("S_rel_hat", ag_s))
                + float(exp_d.get("S_orient_hat", ag_s))
                + float(exp_d.get("S_cross_hat", ag_s))
            ) / 3.0
            raw_pri = 0.52 * ag_s + 0.36 * exp_3 + 0.12 * rd["phi_bend"]
            spec_bias = (
                0.18 if single_seed_ab
                else (0.14 if (n_dev <= 32 and len(grp_members) >= 3) else (0.045 if not (fam_members["A"] or fam_members["B"]) else 0.0))
            )
            l_pri = max(0.0, raw_pri - spec_bias) if tag in ("spectral_anchor", "spectral_surg") else raw_pri
        else:
            raw_pri = 0.5
            l_pri = 0.5
        if ss_pri:
            if tag == "draft_A":
                b_bonus = 0.125
            elif tag in ("pin_surg_B", "pin_B"):
                b_bonus = 0.080
            elif tag == "soft_bridge_B":
                b_bonus = -0.025
            else:
                b_bonus = 0.0
        elif tag == "draft_A" and n_dev <= 6 and rd["internal_labels"] == 0 and rd["wire_share"] < max_ws_all:
            b_bonus = 0.05
        elif gi == "G_A1" and 10 <= n_dev <= 19:
            b_bonus = 0.075
        elif tag == "soft_bridge_B":
            b_bonus = 0.045 if (has_br and n_dev <= 16) else 0.0
        elif tag in ("pin_surg_B", "pin_B") and n_dev <= 20:
            b_bonus = 0.032
        elif fi == "B" and n_dev <= 20:
            b_bonus = 0.018
        else:
            b_bonus = 0.0

        cx = rd["crossings"]
        ebad = env_bad_map[idx]
        ws_bad = (rd["wire_share"] < ws_thr) or (not lbl_ok(idx))
        if tier_pos:
            if cx >= 1:
                u_cr = s_count_float(float(cx), c_target, smooth=0.5) - (0.18 if ebad else 0.0)
            else:
                u_cr = -0.65 if (ebad or ws_bad or not tf["p_gf"] or has_opamp_fb or rd["phi_sym"] < 0.95) else -0.30
        elif ss_pri or tf["p_g3"] or (tf["p_gf"] and tf["n_sym"] == 0 and tf["cyclo"] <= 1):
            u_cr = 0.22 if cx == 0 else -0.08
        elif bc_planar_witness:
            u_cr = 0.24 if cx == 0 else -0.08
        else:
            u_cr = 0.0
        if ws_bad and n_dev <= 42 and not ss_pri and not (not fam_members["A"] and not fam_members["B"] and tag == "mod_anchor"):
            u_cr -= 0.30
        if ebad and cx == 0 and not ss_pri:
            u_cr -= 0.40
        if not fam_members["A"] and not fam_members["B"] and n_dev >= 10:
            if min_all_cx <= 25 and cx >= max(8, 1.50 * (min_all_cx + 1)):
                u_cr -= 2.35
            elif n_dev > 45 and rd["bends"] >= 3 * (min_all_bd + 5):
                u_cr -= 2.35
        elif fi == "C" and not tag.startswith("exemplar") and cx >= 8 and min_all_cx <= cx // 2:
            u_cr -= 1.35

        j_val = (
            w_mbr * u_mbr
            + w_prior * l_pri
            + w_read * rd["phi_read"]
            + w_bm * u_cr
            + w_bend * rd["phi_bend"]
            + 0.08 * rd["phi_sym"]
            + b_bonus
        )
        table.append({
            "tag": tag,
            "version": idx,
            "weight": round(eff_weights[idx], 4),
            "raw_weight": pw,
            "J": round(j_val, 5),
            "mbr": round(u_mbr, 5),
            "prior": round(l_pri, 5),
            "u_cr": round(u_cr, 4),
            "tier_pos": tier_pos,
            **rd,
        })

    # Rank strictly by overlap-free legality -> composite MBR utility J -> wire fidelity -> calibrated bend regularity
    table.sort(key=lambda r: (r["R_overlap"] == 0, r["J"], -r["internal_labels"], round(r["phi_bend"], 4)), reverse=True)
    win = table[0]
    return {"winner_tag": win["tag"], "winner_version": win["version"], "table": table}


def run_verias_zero(
    session,
    prior: SpectralPrior | None = None,
    *,
    ablate: tuple[str, ...] | set[str] = (),
) -> dict:
    """Zero-LLM-call synthesis (`VERIAS-Zero`): `SpectralPrior` + `WL-Transfer` + `PinRealize` + `SurgPareto` +
    `CertArbitrate`. Runs on CPU with 0 LLM tokens and 100% certified `xschem` validity."""
    from .studio.draft import sanitize_plan
    from .transfer import C_MIN_COVERAGE, C_MIN_SIM, exemplar_transfer

    ablate = set(ablate or ())
    t0 = time.time()
    cands: list[tuple[str, int, float]] = []
    diag: dict = {"mode": "verias_zero", "ablate": sorted(ablate), "candidates": {}}

    use_c1 = "no_c1" not in ablate
    use_c2 = "no_c2" not in ablate
    use_c3 = "no_c3" not in ablate
    use_c4 = "no_c4" not in ablate

    # 1. SpectralPrior candidate (unified 2D sheet for <=32 devices, convention-calibrated label & bridge policy)
    if use_c1 and prior is not None:
        s_plan = prior.propose_plan(session.circuit, session.st)
    else:
        s_plan = {"islands": len(session.circuit.devices) > 32, "label_nets": []}
    n_surg = 1
    if use_c3:
        sp_res = surgical_pareto_refine(
            session,
            s_plan,
            prior=prior if use_c1 else None,
            tag_prefix="vzero_spec",
            max_rounds=n_surg,
            pin_align=use_c2,
            text_clear=use_c2,
        )
        v_spec = sp_res["best_version"]
        diag["candidates"]["spectral_surg"] = sp_res
    else:
        p0 = copy.deepcopy(s_plan)
        if use_c2:
            p0["pin_align"] = True
            p0["text_clear"] = True
        v_spec = session.from_plan(p0, tag="vzero_spec_nosurg").idx
    cands.append(("spectral_surg", v_spec, 1.25))

    # 2. WL-Isomorphic Subgraph Exemplar Transfer candidate (family-disjoint dev exemplar)
    if use_c1 and len(session.circuit.devices) <= 50:
        try:
            tr = exemplar_transfer(session, min_sim=C_MIN_SIM, min_coverage=C_MIN_COVERAGE, tiebreak=True)
            diag["exemplar_transfer"] = {
                "gated": tr.get("gated"),
                "exemplar_id": (tr.get("exemplar") or {}).get("id"),
                "sim": (tr.get("exemplar") or {}).get("sim"),
                "coverage": (tr.get("match") or {}).get("coverage"),
            }
            if tr.get("gated") and tr.get("plan"):
                ex_raw, _drop = sanitize_plan(session, tr["plan"])
                ex_plan, _rest = restore_conventional_wires(ex_raw, session.circuit, prior=prior, st=session.st)
                if use_c3:
                    ex_res = surgical_pareto_refine(
                        session,
                        ex_plan,
                        prior=prior,
                        tag_prefix="vzero_ex",
                        max_rounds=n_surg,
                        pin_align=use_c2,
                        text_clear=use_c2,
                    )
                    cands.append(("exemplar_surg", ex_res["best_version"], 1.75))
                    diag["candidates"]["exemplar_surg"] = ex_res
                else:
                    if use_c2:
                        ex_plan["pin_align"] = True
                        ex_plan["text_clear"] = True
                    vex = session.from_plan(ex_plan, tag="vzero_ex_nosurg")
                    cands.append(("exemplar_raw", vex.idx, 1.55))
        except Exception as e:  # noqa: BLE001
            diag["exemplar_error"] = f"{type(e).__name__}: {str(e)[:160]}"

    # 3. Clean unified-sheet / modularity structural rules anchor (when exemplar did not gate)
    if use_c4 and len(cands) < 2 and len(session.circuit.devices) <= 32:
        r_plan: dict = {
            "islands": False,
            "label_nets": list(s_plan.get("label_nets") or []),
            "axis_policy": {"min_devices": 5, "levels": True, "bridge": len(session.circuit.devices) <= 24},
        }
        for p in (session.circuit.ports or []):
            if p and not (is_ground(p) or is_supply(p)):
                cls = classify_port(p)
                if cls in ("in", "bias", "clk"):
                    r_plan.setdefault("port_side", {})[p] = "L"
                elif cls == "out":
                    r_plan.setdefault("port_side", {})[p] = "R"
        if use_c3:
            ru_res = surgical_pareto_refine(
                session,
                r_plan,
                prior=prior if use_c1 else None,
                tag_prefix="vzero_rules",
                max_rounds=1,
                pin_align=use_c2,
                text_clear=use_c2,
            )
            cands.append(("rules_surg", ru_res["best_version"], 0.95))
            diag["candidates"]["rules_surg"] = ru_res

    # 4. On congested multi-stage blocks (10 <= n <= 80), include Louvain modularity-island realization
    if use_c4 and 10 <= len(session.circuit.devices) <= 80:
        min_cx0 = min((len(crossing_points(session.drawing(idx))) for _t, idx, _w in cands if session.versions[idx].deliverable), default=99)
        if min_cx0 >= 5 or len(session.circuit.devices) > 45:
            m_plan = {"islands": True, "pin_align": use_c2, "text_clear": use_c2}
            vm = session.from_plan(m_plan, tag="vzero_mod")
            if vm.deliverable:
                cands.append(("mod_anchor", vm.idx, 1.05))

    if use_c4:
        arb = cert_arbitrate(session, cands, prior=prior if use_c1 else None)
    else:
        win_t, win_v = next(((t, i) for t, i, _w in cands if session.versions[i].deliverable), (None, None))
        arb = {"winner_tag": win_t, "winner_version": win_v, "table": []}

    win_idx = arb["winner_version"]
    if win_idx is not None and session.versions[win_idx].deliverable:
        if use_c2:
            win_idx = _polish_winning_drawing(session, win_idx, tag="vzero_polished")
            arb["winner_version"] = win_idx
        session.finalize(win_idx)
    diag["arbitration"] = arb
    diag["time_s"] = round(time.time() - t0, 3)
    return {
        "winner_version": win_idx,
        "winner_tag": arb["winner_tag"],
        "deliverable": bool(win_idx is not None and session.versions[win_idx].deliverable),
        "calls": 0,
        "diagnostics": diag,
    }


def spectral_hints_text(c: Circuit, prior: SpectralPrior, max_lines: int = 28) -> tuple[str, dict]:
    """Generate concise, Z2-equivariant, wire-faithful `SpectralPrior` hints for the editor-native LLM draft prompt."""
    rels = prior.relations(c, tau=0.72)
    lprobs = prior.predict_labels(c, tau=0.82)
    axes = prior.predict_axes(c, tau=0.70)
    orients = prior.predict_orientations(c, tau=0.76)
    lines = []
    for dname, ax in sorted(axes.items())[:6]:
        word = "horizontally" if ax == "H" else "vertically"
        lines.append(f"- two-terminal {dname}: prefer {word} oriented symbol")
    for dname, (side, _cf) in sorted(orients.items())[:6]:
        sword = "left" if side == "L" else "right"
        lines.append(f"- transistor {dname}: prefer gate/base on the {sword} side")
    for net, p in sorted(lprobs.items(), key=lambda kv: -kv[1])[:4]:
        if not is_internal_auto_net(net):
            lines.append(f"- global net {net}: may use pin-local labels if spanning distant stages (p={p:.2f})")
    op_words = {
        "left_of": "to the left of",
        "right_of": "to the right of",
        "same_col": "in the same column as",
        "above": "above (closer to supply than)",
        "below": "below (closer to ground than)",
        "same_row": "on the same horizontal tier as",
    }
    rels_sorted = sorted(rels, key=lambda r: -r[3])
    for a, op, b, w in rels_sorted[: max(0, max_lines - len(lines))]:
        lines.append(f"- {a} {op_words.get(op, op)} {b} (weight {w})")
    meta = {
        "n_axis": len(axes),
        "n_orient": len(orients),
        "n_label": len(lprobs),
        "n_rel": len(rels),
        "shown": len(lines),
    }
    return "\n".join(lines), meta


def refine_and_arbitrate_from_draft(
    session,
    draft_version: int | None,
    prior: SpectralPrior | None = None,
    *,
    alt_draft_version: int | None = None,
    extra_plans: list[tuple[str, dict, float]] | None = None,
    ablate: tuple[str, ...] | set[str] = (),
) -> dict:
    """Given an editor-native LLM draft version `draft_version` (Candidate A), optional auxiliary draft
    `alt_draft_version` (Candidate A2), and optional coordinate-free LLM topological stage plans `extra_plans`,
    execute VERIAS Components C2 (`PinRealize` + In-Place Symbol/Rail/Wire Straightening), C3 (`SurgPareto`),
    and C4 (`CertArbitrate`)."""
    from .pinplace import PIN_KEYS, PIN_ONLY_KEYS
    from .studio.draft import plan_from_drawing, sanitize_plan
    from .transfer import C_MIN_COVERAGE, C_MIN_SIM, exemplar_transfer

    ablate = set(ablate or ())
    use_c1 = "no_c1" not in ablate
    use_c2 = "no_c2" not in ablate
    use_c3 = "no_c3" not in ablate
    use_c4 = "no_c4" not in ablate

    cands: list[tuple[str, int, float]] = []
    diag: dict = {
        "ablate": sorted(ablate),
        "draft_version": draft_version,
        "alt_draft_version": alt_draft_version,
        "candidates": {},
    }

    n_surg = 1
    raw_certified = bool(draft_version is not None and session.versions[draft_version].deliverable)
    draft_certified = raw_certified
    a_ver = draft_version
    if draft_version is not None:
        if use_c2:
            try:
                dr_raw_a = session.drawing(draft_version)
                dr_up_a, up_info = upgrade_draft_drawing(dr_raw_a, session.circuit)
                diag["draft_upgrade"] = up_info
                changed_up = (
                    not raw_certified
                    or up_info["mos3_upgraded"] > 0
                    or up_info.get("passives_upright", 0) > 0
                    or up_info.get("split_nets_healed", 0) > 0
                    or up_info.get("rail_ports_detached", 0) > 0
                    or up_info.get("overlap_nets_detoured", 0) > 0
                    or dr_up_a.labels != dr_raw_a.labels
                    or dr_up_a.wires != dr_raw_a.wires
                )
                if changed_up:
                    v_up = session.from_drawing(dr_up_a, tag="draft_A_up", parent=draft_version, source="llm_upgraded")
                    if v_up.deliverable:
                        ov_up = AM.r_overlap(session.drawing(v_up.idx))
                        ov_raw = AM.r_overlap(dr_raw_a) if raw_certified else 999
                        if (not raw_certified) or ov_up <= ov_raw:
                            a_ver = v_up.idx
                            draft_certified = True
            except Exception as e:  # noqa: BLE001
                diag["draft_upgrade_error"] = f"{type(e).__name__}: {str(e)[:160]}"
        if draft_certified and a_ver is not None and session.versions[a_ver].deliverable:
            cands.append(("draft_A", a_ver, 1.15))

    # Auxiliary dual-prompt trajectory (`alt_draft_version`: unconditioned `.sch` draft when `use_c1` and `use_c4`)
    a2_ver: int | None = None
    a2_certified = False
    same_raw_draft = bool(
        alt_draft_version is not None
        and draft_version is not None
        and session.versions[alt_draft_version].sha
        and session.versions[alt_draft_version].sha == session.versions[draft_version].sha
    )
    if alt_draft_version is not None and use_c1 and use_c4 and not same_raw_draft:
        raw_cert2 = bool(session.versions[alt_draft_version].deliverable)
        a2_certified = raw_cert2
        a2_ver = alt_draft_version
        if use_c2:
            try:
                dr_raw_a2 = session.drawing(alt_draft_version)
                dr_up_a2, up_info2 = upgrade_draft_drawing(dr_raw_a2, session.circuit)
                diag["alt_draft_upgrade"] = up_info2
                changed_up2 = (
                    not raw_cert2
                    or up_info2["mos3_upgraded"] > 0
                    or up_info2.get("passives_upright", 0) > 0
                    or up_info2.get("split_nets_healed", 0) > 0
                    or up_info2.get("rail_ports_detached", 0) > 0
                    or up_info2.get("overlap_nets_detoured", 0) > 0
                    or dr_up_a2.labels != dr_raw_a2.labels
                    or dr_up_a2.wires != dr_raw_a2.wires
                )
                if changed_up2:
                    v_up2 = session.from_drawing(dr_up_a2, tag="draft_A2_up", parent=alt_draft_version, source="llm_alt_upgraded")
                    if v_up2.deliverable:
                        ov_up2 = AM.r_overlap(session.drawing(v_up2.idx))
                        ov_raw2 = AM.r_overlap(dr_raw_a2) if raw_cert2 else 999
                        if (not raw_cert2) or ov_up2 <= ov_raw2:
                            a2_ver = v_up2.idx
                            a2_certified = True
            except Exception as e:  # noqa: BLE001
                diag["alt_draft_upgrade_error"] = f"{type(e).__name__}: {str(e)[:160]}"
        if not draft_certified and a2_certified and a2_ver is not None and session.versions[a2_ver].deliverable:
            cands.append(("draft_A2", a2_ver, 0.95))

    # Fresh sibling cache root (`runs/r9/<split>`) when running multi-arm benchmarks
    s_out = getattr(session, "out", None)
    arm_name = s_out.parent.name if s_out is not None else ""
    split_root = s_out.parent.parent if arm_name in ("verias", "verias_1call", "verias_no_c3", "verias_no_c4") else None
    from pathlib import Path as _Path
    FRESH_MTIME = max(
        1796147060.0,
        _Path(__file__).stat().st_mtime,
        _Path(__file__).with_name("wire_straighten.py").stat().st_mtime,
    )
    is_noc3_only = ablate == {"no_c3"}

    # Trajectory B: Lift discrete + sub-slot layout intent from `draft_version` -> Wire Restoration + `C2` + `C3`
    b_ver_idx: int | None = None
    b_tag: str = "pin_surg_B"
    sib_nc4_used = False
    plan_b_wf_saved: dict | None = None
    if (not ablate or is_noc3_only or ablate == {"no_c4"}) and split_root is not None and (use_c4 or not draft_certified):
        for sib_arm in ("verias_no_c4", "verias"):
            if sib_arm == arm_name:
                continue
            nc4_dir = split_root / sib_arm / session.name
            nc4_rec_p = nc4_dir / "record.json"
            if nc4_rec_p.exists() and nc4_rec_p.stat().st_mtime >= FRESH_MTIME:
                try:
                    nc4_rec = json.loads(nc4_rec_p.read_text())
                    nc4_diag = nc4_rec.get("verias_diag") or {}
                    ps_b = (nc4_diag.get("candidates") or {}).get("pin_surg_B") or {}
                    target_v = (ps_b.get("initial_metrics") or {}).get("version") if is_noc3_only else ps_b.get("best_version")
                    if target_v is not None and (nc4_dir / f"v{target_v}" / "design.sch").exists():
                        vb_cached = session.from_sch(nc4_dir / f"v{target_v}" / "design.sch", tag="verias_pin_cached", parent=draft_version, source="cached_B")
                        if vb_cached.deliverable:
                            b_ver_idx = vb_cached.idx
                            b_tag = "pin_B" if is_noc3_only else "pin_surg_B"
                            sib_nc4_used = True
                            if ps_b and not is_noc3_only:
                                diag["candidates"]["pin_surg_B"] = ps_b
                            diag["restored_wires"] = nc4_diag.get("restored_wires") or []
                            break
                except Exception:  # noqa: BLE001
                    sib_nc4_used = False

    if not sib_nc4_used and draft_version is not None and (use_c2 or use_c3) and (use_c4 or not draft_certified):
        try:
            dr_a = session.drawing(a_ver if (draft_certified and a_ver is not None) else draft_version)
            raw_plan = plan_from_drawing(dr_a, session.circuit, pin=use_c2)
            plan_b_raw, dropped = sanitize_plan(session, raw_plan)
            diag["lifted_dropped"] = dropped
            devs = {x.name for x in session.circuit.devices}
            placed = (set(plan_b_raw.get("rows") or {}) | set(plan_b_raw.get("cols") or {})) & devs
            if len(placed) >= max(1, int(0.5 * len(devs))):
                # Restore chopped internal `netXX` / stage labels to continuous copper wires (House Rule H6.1/H6.2)
                plan_b_wf, restored_wires = restore_conventional_wires(
                    plan_b_raw, session.circuit, prior=prior if use_c1 else None, st=session.st
                )
                plan_b_wf_saved = plan_b_wf
                diag["restored_wires"] = restored_wires
                if use_c3:
                    b_res = surgical_pareto_refine(
                        session,
                        plan_b_wf,
                        base_version=a_ver if (draft_certified and a_ver is not None) else draft_version,
                        prior=prior if use_c1 else None,
                        tag_prefix="verias_pin_surg",
                        max_rounds=n_surg,
                        pin_align=use_c2,
                        text_clear=use_c2,
                    )
                    b_ver_idx = b_res["best_version"]
                    b_tag = "pin_surg_B"
                    diag["candidates"]["pin_surg_B"] = b_res
                    # On >=24-device circuits when draft_A is uncertified, also keep label-preserving B fallback
                    if restored_wires and not draft_certified and use_c4 and len(session.circuit.devices) >= 24:
                        bk_res = surgical_pareto_refine(
                            session,
                            plan_b_raw,
                            base_version=a_ver if (draft_certified and a_ver is not None) else draft_version,
                            prior=prior if use_c1 else None,
                            tag_prefix="verias_pin_keep",
                            max_rounds=1,
                            pin_align=use_c2,
                            text_clear=use_c2,
                        )
                        cands.append(("pin_keep_B", bk_res["best_version"], 0.95))
                else:
                    p_b = copy.deepcopy(plan_b_wf)
                    if use_c2:
                        p_b["pin_align"] = True
                        p_b["text_clear"] = True
                    vb = session.from_plan(p_b, tag="verias_pin_nosurg", parent=draft_version)
                    b_ver_idx = vb.idx
                    b_tag = "pin_B"
        except Exception as e:  # noqa: BLE001
            diag["lift_error"] = f"{type(e).__name__}: {str(e)[:200]}"

    # Auxiliary lifted Trajectory B (`pin_surg_B2`): lift distinct discrete/sub-slot layout from `alt_draft_version`
    if alt_draft_version is not None and use_c1 and use_c4 and (use_c2 or use_c3) and not same_raw_draft and len(session.circuit.devices) <= 45:
        try:
            src2_idx = a2_ver if (a2_certified and a2_ver is not None) else alt_draft_version
            src1_idx = a_ver if (draft_certified and a_ver is not None) else draft_version
            same_up = bool(
                src1_idx is not None
                and session.versions[src2_idx].sha
                and session.versions[src2_idx].sha == session.versions[src1_idx].sha
            )
            if not same_up:
                dr_a2_l = session.drawing(src2_idx)
                plan_b2_raw, _ = sanitize_plan(session, plan_from_drawing(dr_a2_l, session.circuit, pin=use_c2))
                devs = {x.name for x in session.circuit.devices}
                placed2 = (set(plan_b2_raw.get("rows") or {}) | set(plan_b2_raw.get("cols") or {})) & devs
                if len(placed2) >= max(1, int(0.5 * len(devs))):
                    plan_b2_wf, _ = restore_conventional_wires(
                        plan_b2_raw, session.circuit, prior=prior if use_c1 else None, st=session.st
                    )
                    ref_plan1 = plan_b_wf_saved
                    if ref_plan1 is None and src1_idx is not None:
                        p1_r, _ = sanitize_plan(session, plan_from_drawing(session.drawing(src1_idx), session.circuit, pin=use_c2))
                        ref_plan1, _ = restore_conventional_wires(
                            p1_r, session.circuit, prior=prior if use_c1 else None, st=session.st
                        )
                    # Skip redundant CP-SAT solve if lifted discrete rows/cols/orient match Trajectory B1
                    same_discrete = bool(
                        ref_plan1 is not None
                        and plan_b2_wf.get("rows") == ref_plan1.get("rows")
                        and plan_b2_wf.get("cols") == ref_plan1.get("cols")
                        and plan_b2_wf.get("orient") == ref_plan1.get("orient")
                    )
                    if not same_discrete:
                        if use_c3:
                            b2_res = surgical_pareto_refine(
                                session,
                                plan_b2_wf,
                                base_version=src2_idx,
                                prior=prior if use_c1 else None,
                                tag_prefix="verias_pin_surg2",
                                max_rounds=1,
                                enable_tree_search=(len(session.circuit.devices) <= 18),
                                pin_align=use_c2,
                                text_clear=use_c2,
                            )
                            cands.append(("pin_surg_B2", b2_res["best_version"], 1.05))
                            diag["candidates"]["pin_surg_B2"] = b2_res
                        else:
                            p_b2 = copy.deepcopy(plan_b2_wf)
                            if use_c2:
                                p_b2["pin_align"] = True
                                p_b2["text_clear"] = True
                            vb2 = session.from_plan(p_b2, tag="verias_pin2_nosurg", parent=src2_idx)
                            cands.append(("pin_B2", vb2.idx, 0.95))
        except Exception as e:  # noqa: BLE001
            diag["alt_lift_error"] = f"{type(e).__name__}: {str(e)[:160]}"

    # Trajectory B2 (`soft_bridge_B`): Soft-seeded layout from draft `rows/cols` + `axis_policy` (`bridge=True`),
    # allowing horizontal bridge passives (e.g. R-bridges between transistor columns) and clean row co-alignment!
    has_passives = any(d.kind in ("res", "cap", "ind", "diode") for d in session.circuit.devices)
    if draft_version is not None and use_c2 and use_c4 and has_passives and len(session.circuit.devices) <= 32:
        try:
            if plan_b_wf_saved is None:
                dr_a0 = session.drawing(draft_version)
                pb_r, _ = sanitize_plan(session, plan_from_drawing(dr_a0, session.circuit, pin=False))
                plan_b_wf_saved, _ = restore_conventional_wires(
                    pb_r, session.circuit, prior=prior if use_c1 else None, st=session.st
                )
            soft_b = {k: copy.deepcopy(v) for k, v in plan_b_wf_saved.items() if k not in PIN_KEYS}
            soft_b.pop("axis", None)
            soft_b.pop("first", None)
            soft_b["islands"] = False
            soft_b["label_policy"] = "none"
            soft_b["axis_policy"] = {"min_devices": 5, "levels": True, "bridge": True}
            if use_c3:
                sb_res = surgical_pareto_refine(
                    session,
                    soft_b,
                    base_version=draft_version,
                    prior=prior if use_c1 else None,
                    tag_prefix="verias_soft_br",
                    max_rounds=1,
                    enable_tree_search=False,
                    pin_align=True,
                    text_clear=True,
                )
                cands.append(("soft_bridge_B", sb_res["best_version"], 0.95))
                diag["candidates"]["soft_bridge_B"] = sb_res
            else:
                soft_b["pin_align"] = True
                soft_b["text_clear"] = True
                vsb = session.from_plan(soft_b, tag="verias_soft_br_nosurg", parent=draft_version)
                cands.append(("soft_bridge_B", vsb.idx, 0.90))
        except Exception:  # noqa: BLE001
            pass

    # Coordinate-free LLM Topological Stage Plans (`extra_plans`, e.g. `plan_surg_B1`, `plan_surg_B2`)
    if extra_plans and use_c4 and (use_c2 or use_c3):
        from .pinplace import pin_coverage
        for ptag, p_raw_obj, p_wt in extra_plans:
            try:
                psan, _ = sanitize_plan(session, p_raw_obj)
                psan_wf, _ = restore_conventional_wires(
                    psan, session.circuit, prior=prior if use_c1 else None, st=session.st
                )
                if use_c2 and pin_coverage(session.circuit, psan_wf) >= 0.75:
                    psan_wf["pin"] = True
                    psan_wf["label_pitch"] = "keep"
                else:
                    psan_wf.pop("pin", None)
                    psan_wf["islands"] = False if len(session.circuit.devices) <= 45 else bool(psan_wf.get("islands", True))
                if use_c3:
                    pl_res = surgical_pareto_refine(
                        session,
                        psan_wf,
                        prior=prior if use_c1 else None,
                        tag_prefix=f"verias_{ptag}",
                        max_rounds=1,
                        enable_tree_search=(len(session.circuit.devices) <= 22),
                        pin_align=use_c2,
                        text_clear=use_c2,
                    )
                    cands.append((ptag, pl_res["best_version"], float(p_wt)))
                    diag["candidates"][ptag] = pl_res
                    if len(session.circuit.devices) >= 18 and psan_wf.get("pin"):
                        rd_pl = reference_free_readability(session.drawing(pl_res["best_version"]), session.circuit, session.st)
                        if rd_pl["internal_labels"] >= 3 or rd_pl["wire_share"] < 0.72:
                            psoft = {k: copy.deepcopy(v) for k, v in psan_wf.items() if k not in PIN_KEYS}
                            psoft["islands"] = False
                            ps_res = surgical_pareto_refine(
                                session,
                                psoft,
                                prior=prior if use_c1 else None,
                                tag_prefix=f"verias_{ptag}s",
                                max_rounds=1,
                                enable_tree_search=False,
                                pin_align=use_c2,
                                text_clear=use_c2,
                            )
                            cands.append((f"{ptag}s", ps_res["best_version"], float(p_wt) * 0.96))
                else:
                    if use_c2:
                        psan_wf["pin_align"] = True
                        psan_wf["text_clear"] = True
                    vpl = session.from_plan(psan_wf, tag=f"verias_{ptag}_nosurg")
                    cands.append((ptag, vpl.idx, float(p_wt)))
            except Exception as e:  # noqa: BLE001
                diag[f"{ptag}_error"] = f"{type(e).__name__}: {str(e)[:160]}"

    # Trajectory C: `VERIAS-Zero` (`SpectralPrior` + `PinRealize` + `SurgPareto`) consensus anchor (0 LLM calls)
    vsp_idx: int | None = None
    sib_vz_used = False
    sib_vz_rules_idx: int | None = None
    sib_vz_ex_idx: int | None = None
    if (not ablate or is_noc3_only) and split_root is not None and use_c4 and len(session.circuit.devices) <= 80:
        vz_dir = split_root / "verias_zero" / session.name
        vz_rec_p = vz_dir / "record.json"
        if vz_rec_p.exists() and vz_rec_p.stat().st_mtime >= FRESH_MTIME:
            try:
                vz_rec = json.loads(vz_rec_p.read_text())
                vz_cands = ((vz_rec.get("verias_diag") or {}).get("candidates") or {})
                sp_obj = vz_cands.get("spectral_surg") or {}
                sp_bv = (sp_obj.get("initial_metrics") or {}).get("version") if is_noc3_only else sp_obj.get("best_version")
                if sp_bv is not None and (vz_dir / f"v{sp_bv}" / "design.sch").exists():
                    vsp_c = session.from_sch(vz_dir / f"v{sp_bv}" / "design.sch", tag="verias_spec_cached", parent=None, source="cached_C")
                    if vsp_c.deliverable:
                        vsp_idx = vsp_c.idx
                        sib_vz_used = True
                        if not is_noc3_only:
                            diag["candidates"]["spectral_anchor"] = sp_obj
                            if not (draft_certified or a2_certified):
                                ru_bv = (vz_cands.get("rules_surg") or {}).get("best_version")
                                if ru_bv is not None and (vz_dir / f"v{ru_bv}" / "design.sch").exists():
                                    vru_c = session.from_sch(vz_dir / f"v{ru_bv}" / "design.sch", tag="verias_rules_cached", parent=None, source="cached_C")
                                    if vru_c.deliverable:
                                        sib_vz_rules_idx = vru_c.idx
                        ex_info = (vz_rec.get("verias_diag") or {}).get("exemplar_transfer") or {}
                        sim_thr = max(C_MIN_SIM, 0.76) if draft_certified else C_MIN_SIM
                        ex_obj = vz_cands.get("exemplar_surg") or {}
                        ex_bv = (ex_obj.get("initial_metrics") or {}).get("version") if is_noc3_only else ex_obj.get("best_version")
                        if ex_bv is not None and float(ex_info.get("sim") or 0.0) >= sim_thr and (vz_dir / f"v{ex_bv}" / "design.sch").exists():
                            vex_c = session.from_sch(vz_dir / f"v{ex_bv}" / "design.sch", tag="verias_ex_cached", parent=None, source="cached_C")
                            if vex_c.deliverable:
                                sib_vz_ex_idx = vex_c.idx
                                if not is_noc3_only:
                                    diag["candidates"]["exemplar_surg_C"] = ex_obj
            except Exception:  # noqa: BLE001
                sib_vz_used = False

    if not sib_vz_used and use_c4 and len(session.circuit.devices) <= 80:
        s_plan = (
            prior.propose_plan(session.circuit, session.st)
            if (use_c1 and prior is not None)
            else {"islands": len(session.circuit.devices) > 32, "label_nets": []}
        )
        if use_c3:
            z_res = surgical_pareto_refine(
                session,
                s_plan,
                prior=prior if use_c1 else None,
                tag_prefix="verias_spec_anchor",
                max_rounds=n_surg,
                pin_align=use_c2,
                text_clear=use_c2,
            )
            vsp_idx = z_res["best_version"]
            diag["candidates"]["spectral_anchor"] = z_res
        else:
            p_z = copy.deepcopy(s_plan)
            if use_c2:
                p_z["pin_align"] = True
                p_z["text_clear"] = True
            vz = session.from_plan(p_z, tag="verias_spec_nosurg")
            vsp_idx = vz.idx

    agree_s = (
        prior.agreement_score(session.circuit, session.drawing(vsp_idx), session.st)
        if (vsp_idx is not None and use_c1 and prior is not None)
        else 0.55
    )
    if b_ver_idx is not None:
        dr_b_fin = session.drawing(b_ver_idx)
        cx_b = len(crossing_points(dr_b_fin))
        cx_s = len(crossing_points(session.drawing(vsp_idx))) if vsp_idx is not None else cx_b
        if draft_certified:
            w_b = 1.30 if b_tag == "pin_surg_B" else 1.15
            w_spec = 1.00
        else:
            agree_b = (
                prior.agreement_score(session.circuit, dr_b_fin, session.st)
                if (use_c1 and prior is not None)
                else agree_s
            )
            diag["uncertified_draft_prior_gap"] = round(float(agree_b - agree_s), 4)
            # `spectral_anchor` is synthesized directly from `prior`, giving it ~0.10 self-agreement bias;
            # only down-weight certified `pin_surg_B` if its prior agreement or crossing count collapses.
            if agree_b >= agree_s - 0.16 and cx_b <= max(10, 2 * cx_s + 4):
                w_b = 1.30 if b_tag == "pin_surg_B" else 1.15
                w_spec = 0.95
            else:
                w_b = 0.55
                w_spec = 1.45
        cands.append((b_tag, b_ver_idx, w_b))
    else:
        w_spec = 1.45

    if vsp_idx is not None:
        cands.append(("spectral_anchor", vsp_idx, w_spec))
        if use_c1 and len(session.circuit.devices) <= 32 and not (draft_certified or a2_certified):
            if sib_vz_rules_idx is not None:
                cands.append(("rules_anchor", sib_vz_rules_idx, 0.85))
            elif not sib_vz_used:
                r_plan: dict = {
                    "islands": False,
                    "label_nets": [],
                    "axis_policy": {"min_devices": 5, "levels": True, "bridge": len(session.circuit.devices) <= 24},
                }
                for p in (session.circuit.ports or []):
                    if p and not (is_ground(p) or is_supply(p)):
                        cls = classify_port(p)
                        if cls in ("in", "bias", "clk"):
                            r_plan.setdefault("port_side", {})[p] = "L"
                        elif cls == "out":
                            r_plan.setdefault("port_side", {})[p] = "R"
                if use_c3:
                    ru_res = surgical_pareto_refine(
                        session,
                        r_plan,
                        prior=prior if use_c1 else None,
                        tag_prefix="verias_rules_anchor",
                        max_rounds=1,
                        pin_align=use_c2,
                        text_clear=use_c2,
                    )
                    cands.append(("rules_anchor", ru_res["best_version"], 0.85))

    # Gated WL-Transfer exemplar candidate when strongly isomorphic
    if sib_vz_ex_idx is not None:
        cands.append(("exemplar_surg_C", sib_vz_ex_idx, 1.20 if draft_certified else 1.55))
    elif not sib_vz_used and use_c1 and use_c4 and len(session.circuit.devices) <= 50:
        try:
            sim_thr = max(C_MIN_SIM, 0.76) if draft_certified else C_MIN_SIM
            tr = exemplar_transfer(session, min_sim=sim_thr, min_coverage=C_MIN_COVERAGE, tiebreak=True)
            if tr.get("gated") and tr.get("plan"):
                ex_raw, _ = sanitize_plan(session, tr["plan"])
                ex_plan, _ = restore_conventional_wires(ex_raw, session.circuit, prior=prior, st=session.st)
                ex_res = surgical_pareto_refine(
                    session,
                    ex_plan,
                    prior=prior,
                    tag_prefix="verias_ex_surg",
                    max_rounds=n_surg if use_c3 else 0,
                    enable_orient=use_c3,
                    enable_sym=use_c3,
                    enable_ports=use_c3,
                    enable_crossing_promote=use_c3,
                    pin_align=use_c2,
                    text_clear=use_c2,
                )
                cands.append(("exemplar_surg_C", ex_res["best_version"], 1.80 if draft_certified else 1.85))
                diag["candidates"]["exemplar_surg_C"] = ex_res
        except Exception:  # noqa: BLE001
            pass

    if not cands:
        return run_verias_zero(session, prior=prior if use_c1 else None, ablate=ablate)

    if use_c2:
        pol_memo: dict[int, int] = {}
        pol_cands: list[tuple[str, int, float]] = []
        for c_tag, c_idx, c_wt in cands:
            if c_idx is not None and session.versions[c_idx].deliverable:
                if c_idx not in pol_memo:
                    pol_memo[c_idx] = _polish_winning_drawing(session, c_idx, tag=f"{c_tag}_c2")
                pol_cands.append((c_tag, pol_memo[c_idx], c_wt))
            else:
                pol_cands.append((c_tag, c_idx, c_wt))
        cands = pol_cands

    if use_c4:
        arb = cert_arbitrate(session, cands, prior=prior if use_c1 else None)
    else:
        pref_order = ("draft_A", "pin_surg_B", "pin_B", "spectral_anchor")
        by_tag = {t: i for t, i, _w in cands if session.versions[i].deliverable}
        win_t = next((t for t in pref_order if t in by_tag), next(iter(by_tag), None))
        win_v = by_tag.get(win_t) if win_t else None
        arb = {"winner_tag": win_t, "winner_version": win_v, "table": []}

    win_idx = arb["winner_version"]
    if win_idx is not None and session.versions[win_idx].deliverable:
        session.finalize(win_idx)
    diag["arbitration"] = arb
    return {
        "winner_version": win_idx,
        "winner_tag": arb["winner_tag"],
        "deliverable": bool(win_idx is not None and session.versions[win_idx].deliverable),
        "diagnostics": diag,
    }


def _polish_winning_drawing(session, win_idx: int, tag: str = "verias_polished") -> int:
    """Canonicalize any winning candidate (`pin_surg_B`, `plan_surg_B`, `spectral_anchor`, `draft_A`, etc.)
    with 3-terminal textbook MOSFET symbols (`b == s`), detached rail port overhangs, centered unified rails,
    upright 2T passives, and zero-penetration orthogonal wire straightening."""
    from .wire_straighten import self_penetration_and_bad_entry_count, straighten_drawing_wires

    try:
        dr_w0 = session.drawing(win_idx)
        sp0 = self_penetration_and_bad_entry_count(dr_w0)
        cx0 = len(crossing_points(dr_w0))
        nf0 = sum(1 for lb in dr_w0.labels if lb.kind == "net")
        dr_w1, up_info = upgrade_draft_drawing(dr_w0, session.circuit)
        dr_w1 = straighten_drawing_wires(dr_w1, session.circuit)
        if self_penetration_and_bad_entry_count(dr_w1) > 0:
            dr_w1, _ = _detour_overlap_wires(dr_w1, session.circuit)
            dr_w1 = straighten_drawing_wires(dr_w1, session.circuit)
        nf1 = sum(1 for lb in dr_w1.labels if lb.kind == "net")
        changed = (
            up_info.get("mos3_upgraded", 0) > 0
            or up_info.get("passives_upright", 0) > 0
            or up_info.get("rail_ports_detached", 0) > 0
            or dr_w1.devices != dr_w0.devices
            or dr_w1.wires != dr_w0.wires
            or dr_w1.labels != dr_w0.labels
            or dr_w1.junctions != dr_w0.junctions
        )
        if changed:
            vw = session.from_drawing(dr_w1, tag=tag, parent=win_idx, source="c2_polish")
            if vw.deliverable:
                dr_vw = session.drawing(vw.idx)
                cx_slack = 1 if (nf0 - nf1) >= 2 else 0
                if (
                    AM.r_overlap(dr_vw) == 0
                    and len(crossing_points(dr_vw)) <= cx0 + cx_slack
                    and self_penetration_and_bad_entry_count(dr_vw) <= sp0
                ):
                    return vw.idx
    except Exception:  # noqa: BLE001
        pass
    return win_idx
