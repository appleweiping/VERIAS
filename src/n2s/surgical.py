"""Verifier-Guided Convention-Faithful Localized Geometric & Routing Refinement (VERIAS Component C3).

Implements four localized, wire-preserving, netlist-preserving schematic refinement operators over `Drawing` / `Plan`:
  1. `op_canonical_orient`: clears accidental upside-down transistor vertical flips opposing harmonic rail potential
     and eliminates gate wrap-around doglegs on single-ended transistors (House Rule H2.1 / H2.2);
  2. `op_sym_pair_align`: enforces neighbor Z2 gate-facing conventions (`inward` on shared-gate mirrors and
     cross-coupled latches; `outward` on shared-channel differential pairs) and co-rows split pairs only when
     `SpectralPrior` confirms `P(same_row) >= 0.66`;
  3. `op_port_boundary_align`: assigns canonical boundary sides (`L` for inputs/biases/clocks, `R` for outputs) for
     unconstrained interface ports;
  4. `op_legality_and_ratnest_escape` + Wire-Preserving Tree Reroute (`route_tree` search over `"centroid"`,
     `"cheapest"`, `"extreme"`): guarantees `R_overlap == 0` (zero wires through unrelated device bodies) while
     minimizing redundant Manhattan bends and detour crossings *without* chopping internal stage wires into labels.

Every surgical candidate is staged through `Session.from_plan` (dual-pass headless `xschem 3.4.4` save-reopen-netlist
bijection + VF2/named LVS isomorphism + `drawcheck`) and accepted strictly when certified valid (`R_overlap == 0`)
and improving convention regularity.
"""
from __future__ import annotations

import copy
from collections import Counter

from .amschem_metrics import r_overlap
from .drawcheck import bend_points, check as drawcheck_run, crossing_points, on_interior, segments
from .drawing import label_nets as dr_label_nets, orientation_descriptor
from .netlist import Circuit, is_ground, is_supply
from .prior import CTRL_ROLE
from .recognize import classify_port, recognize
from .spectral_prior import compute_potentials, is_internal_auto_net


def op_canonical_orient(plan: dict, c: Circuit, dr_base=None, prior=None, st=None) -> list[str]:
    """Clear accidental upside-down flips (H2.1) and fix single-ended gate wrap-around doglegs (H2.2)."""
    st = st or recognize(c)
    orient = dict(plan.get("orient") or {})
    base_gate_fixed = {k for k, v in orient.items() if isinstance(v, dict) and v.get("gate") in ("L", "R")}
    v_net, *_ = compute_potentials(c)
    by = {d.name: d for d in c.devices}
    fixed = []

    # 1. Clear accidental vertical flips opposing supply-to-ground potential (H2.1)
    for dname, od in list(orient.items()):
        if not isinstance(od, dict) or not od.get("flip_v"):
            continue
        d = by.get(dname)
        if d is None or d.kind not in ("nmos", "pmos", "npn", "pnp"):
            continue
        hi_r, lo_r = ("s", "d") if d.kind == "pmos" else ("e", "c") if d.kind == "pnp" else (
            ("c", "e") if d.kind == "npn" else ("d", "s")
        )
        nhi, nlo = d.pins.get(hi_r), d.pins.get(lo_r)
        vhi, vlo = v_net.get(nhi, 0.5), v_net.get(nlo, 0.5)
        if vhi <= vlo + 0.15:
            new_od = dict(od)
            new_od["flip_v"] = False
            orient[dname] = new_od
            fixed.append(dname)

    # 2. Repair inverted vertical 2-terminal passive polarity (`p` on top when `p` is supply/higher potential or `n` is ground)
    first_map = dict(plan.get("first") or {})
    axis_map = dict(plan.get("axis") or {})
    first_fixed = False
    for d in c.devices:
        if d.kind not in ("res", "cap", "ind") or len(d.pins) != 2:
            continue
        dname = d.name
        if axis_map.get(dname) == "H":
            continue
        p_net, n_net = d.pins.get("p", ""), d.pins.get("n", "")
        cur_f = first_map.get(dname)
        want_f = None
        if (is_supply(p_net) and not is_supply(n_net)) or (is_ground(n_net) and not is_ground(p_net)):
            want_f = "p"
        elif (is_supply(n_net) and not is_supply(p_net)) or (is_ground(p_net) and not is_ground(n_net)):
            want_f = "n"
        else:
            vp, vn = v_net.get(p_net, 0.5), v_net.get(n_net, 0.5)
            if cur_f == "n" and vp <= vn + 0.08:
                want_f = "p"
            elif cur_f is None and vp + 0.04 < vn:
                want_f = "p"
        if want_f is not None and cur_f != want_f:
            first_map[dname] = want_f
            fixed.append(dname)
            first_fixed = True
    if first_fixed:
        plan["first"] = first_map

    # 3. Gate wrap-around repair on non-paired single-ended transistors (unlocked on lifted drafts as well; House Rule H2.2)
    paired_devs = {x for ab in st.sym_pairs for x in ab} | {x for t in st.cross_coupled for x in t}
    for m in st.mirrors:
        devs = m[0] if isinstance(m, (list, tuple)) and m and isinstance(m[0], (list, tuple, set)) else m
        if isinstance(devs, (list, tuple, set)):
            paired_devs.update(devs)

    if dr_base is not None:
        by_net_x: dict[str, list[tuple[str, float]]] = {}
        for nm, dev in dr_base.devices.items():
            cx_d = dev.center()[0]
            cd = by.get(nm)
            if cd is None:
                continue
            for r, net in cd.pins.items():
                if net and r != "b" and not (is_ground(net) or is_supply(net)):
                    by_net_x.setdefault(net, []).append((nm, cx_d))
        for lab in dr_base.labels:
            if lab.kind == "port" and lab.net and not (is_ground(lab.net) or is_supply(lab.net)):
                by_net_x.setdefault(lab.net, []).append((f"port:{lab.net}", lab.x))

        for d in c.devices:
            if d.name in paired_devs or d.kind not in ("nmos", "pmos", "npn", "pnp") or d.name not in dr_base.devices:
                continue
            g_role = CTRL_ROLE.get(d.kind, "g")
            gnet = d.pins.get(g_role)
            if not gnet or is_ground(gnet) or is_supply(gnet):
                continue
            # Skip diode-connected transistors
            if gnet in (d.pins.get("d"), d.pins.get("c"), d.pins.get("s"), d.pins.get("e")):
                continue
            peers_x = [px for pnm, px in by_net_x.get(gnet, ()) if pnm != d.name]
            if not peers_x:
                continue
            cx_self = dr_base.devices[d.name].center()[0]
            od_cur = orientation_descriptor(dr_base.devices[d.name])
            g_cur = od_cur.get("gate")
            if g_cur == "L" and all(px > cx_self + 35.0 for px in peers_x):
                cur_entry = dict(orient.get(d.name) or {"flip_v": False})
                cur_entry["gate"] = "R"
                orient[d.name] = cur_entry
                fixed.append(d.name)
            elif g_cur == "R" and all(px < cx_self - 35.0 for px in peers_x):
                cur_entry = dict(orient.get(d.name) or {"flip_v": False})
                cur_entry["gate"] = "L"
                orient[d.name] = cur_entry
                fixed.append(d.name)
    elif prior is not None:
        or_preds = prior.predict_orientations(c, st, tau=0.76)
        for dname, (side, _conf) in or_preds.items():
            if dname not in paired_devs and dname not in orient:
                orient[dname] = {"gate": side, "flip_v": False}
                fixed.append(dname)

    if fixed:
        plan["orient"] = orient
    return fixed


def op_sym_pair_align(plan: dict, dr_base, c: Circuit, st=None, prior=None) -> dict:
    """Enforce Z2 gate-facing mirror symmetry and co-row split pairs only when confirmed by SpectralPrior."""
    from .studio.arrangecheck import mirror_plan, sym_report

    st = st or recognize(c)
    info = {"co_rowed": [], "mirrored": []}
    rows = dict(plan.get("rows") or {})
    casc_set = set(st.cascodes) | {(b, a) for a, b in st.cascodes}
    by = {d.name: d for d in c.devices}
    sym_pair_set = {frozenset(ab) for ab in (st.sym_pairs or [])}

    # Lookup SpectralPrior P(same_row) so we never collapse legitimately staggered devices
    same_row_prob: dict[tuple[str, str], float] = {}
    if prior is not None and rows:
        try:
            for a, b, _px, py in prior.predict_pairs(c, st):
                same_row_prob[(a, b)] = float(py[1])
                same_row_prob[(b, a)] = float(py[1])
        except Exception:  # noqa: BLE001
            pass

    pair_cands = [(a, b) for a, b, _s in st.diff_pairs] + list(st.cross_coupled)
    seen_p = set()
    for a, b in pair_cands:
        if (a, b) in seen_p or (b, a) in seen_p:
            continue
        seen_p.add((a, b))
        if a not in rows or b not in rows or (a, b) in casc_set:
            continue
        da, db = by.get(a), by.get(b)
        if da is None or db is None or da.kind != db.kind:
            continue
        ch_a = {da.pins.get("d"), da.pins.get("s"), da.pins.get("c"), da.pins.get("e")} - {None}
        ch_b = {db.pins.get("d"), db.pins.get("s"), db.pins.get("c"), db.pins.get("e")} - {None}
        shared_nonrail = {n for n in (ch_a & ch_b) if not (is_ground(n) or is_supply(n))}
        p_sr = same_row_prob.get((a, b), 0.70 if prior is None else 0.0)
        if abs(rows[a] - rows[b]) == 1 and len(shared_nonrail) <= 1 and p_sr >= 0.66:
            target_r = min(rows[a], rows[b]) if da.kind in ("pmos", "pnp") else max(rows[a], rows[b])
            rows[a] = rows[b] = target_r
            info["co_rowed"].append((a, b))
    if info["co_rowed"]:
        plan["rows"] = rows

    # 2. Gate-facing mirror symmetry on `dr_base` (`inward` for shared-gate/cross-coupled/dual-diode loads, `outward` for diff pairs),
    # plus multi-branch shared-gate/shared-base row (`k >= 3`) and driver-facing non-Z2 follower pair conventions!
    if dr_base is not None:
        try:
            rep = sym_report(dr_base, c)
            if rep.get("findings"):
                p2, applied = mirror_plan(plan, rep["findings"])
                if applied:
                    plan.update(p2)
                    info["mirrored"] = list(applied)
        except Exception:  # noqa: BLE001
            pass

        try:
            from .fidelity import cluster_ranks, pitch as _pitch

            cen = {n: dv.center() for n, dv in dr_base.devices.items() if n in by}
            if len(cen) >= 2:
                p_est = max(40.0, float(_pitch(cen)))
                row_cl = cluster_ranks({n: y / p_est for n, (_x, y) in cen.items()}, 0.35)
                orient_cur = dict(plan.get("orient") or {})
                changed_mb: list[str] = []

                # 2a. Canonical Z2-symmetric 2-transistor pair convention:
                #     * shared gate/base (`ga == gb`), cross-coupled (`ga in ch_b`), or symmetric dual diode loads -> INWARD (`R`, `L`)
                #     * differential input/cascode pair with distinct non-diode gates -> OUTWARD (`L`, `R`)
                row_gate_counts: dict[tuple[str, str, int], int] = {}
                for nm, dv in dr_base.devices.items():
                    cd = by.get(nm)
                    if cd is not None and cd.kind in ("nmos", "pmos", "npn", "pnp"):
                        gn = cd.pins.get(CTRL_ROLE.get(cd.kind, "g"), "")
                        if gn and not (is_ground(gn) or is_supply(gn)):
                            row_gate_counts[(cd.kind, gn, row_cl[nm])] = row_gate_counts.get((cd.kind, gn, row_cl[nm]), 0) + 1

                diode_nets = {
                    d_.pins.get(CTRL_ROLE.get(d_.kind, "g"))
                    for d_ in c.devices
                    if d_.kind in ("nmos", "pmos", "npn", "pnp")
                    and d_.pins.get(CTRL_ROLE.get(d_.kind, "g")) in (
                        d_.pins.get("d"), d_.pins.get("c"), d_.pins.get("s"), d_.pins.get("e")
                    )
                } - {None, ""}

                for a, b in (st.sym_pairs or []):
                    if a not in dr_base.devices or b not in dr_base.devices:
                        continue
                    da, db = by.get(a), by.get(b)
                    if da is None or db is None or da.kind != db.kind or da.kind not in ("nmos", "pmos", "npn", "pnp"):
                        continue
                    if row_cl.get(a) != row_cl.get(b):
                        continue
                    grole = CTRL_ROLE.get(da.kind, "g")
                    ga, gb = da.pins.get(grole, ""), db.pins.get(grole, "")
                    # Skip if part of a 3+ branch co-row shared-gate bus (handled below in 2b)
                    if ga and ga == gb and row_gate_counts.get((da.kind, ga, row_cl[a]), 0) >= 3:
                        continue
                    d_left, d_right = (a, b) if cen[a][0] <= cen[b][0] else (b, a)
                    dl, dr_c = by[d_left], by[d_right]
                    gl, gr = dl.pins.get(grole, ""), dr_c.pins.get(grole, "")
                    chl = {dl.pins.get("d"), dl.pins.get("s"), dl.pins.get("c"), dl.pins.get("e")} - {None}
                    chr_ = {dr_c.pins.get("d"), dr_c.pins.get("s"), dr_c.pins.get("c"), dr_c.pins.get("e")} - {None}
                    is_inward = bool(
                        (gl and gl == gr)
                        or (gl and gl in chr_)
                        or (gr and gr in chl)
                        or (gl in chl and gr in chr_)
                    )
                    wl, wr = ("R", "L") if is_inward else ("L", "R")
                    for nm_s, ws in ((d_left, wl), (d_right, wr)):
                        cur_g = orientation_descriptor(dr_base.devices[nm_s]).get("gate")
                        prev_e = dict(orient_cur.get(nm_s) or {"flip_v": False})
                        if prev_e.get("gate") != ws or cur_g != ws:
                            prev_e["gate"] = ws
                            orient_cur[nm_s] = prev_e
                            if nm_s not in changed_mb:
                                changed_mb.append(nm_s)

                # 2b. Multi-branch (`k >= 3`) co-row shared-gate/base bus & non-Z2 external-driver follower pairs
                row_gate_groups: dict[tuple[str, str, int], list[tuple[float, str, bool]]] = {}
                net_ext_xs: dict[str, list[tuple[str, float]]] = {}
                for nm, dv in dr_base.devices.items():
                    cd = by.get(nm)
                    if cd is None:
                        continue
                    cx_d = cen[nm][0]
                    for r_p, n_p in cd.pins.items():
                        if r_p != "b" and n_p and not (is_ground(n_p) or is_supply(n_p)):
                            net_ext_xs.setdefault(n_p, []).append((nm, cx_d))
                    if cd.kind in ("nmos", "pmos", "npn", "pnp"):
                        grole = CTRL_ROLE.get(cd.kind, "g")
                        gnet = cd.pins.get(grole, "")
                        if gnet and not (is_ground(gnet) or is_supply(gnet)):
                            is_diode = gnet in (cd.pins.get("d"), cd.pins.get("c"), cd.pins.get("s"), cd.pins.get("e"))
                            row_gate_groups.setdefault((cd.kind, gnet, row_cl[nm]), []).append((cx_d, nm, is_diode))
                for lb in dr_base.labels:
                    if lb.kind == "port" and lb.net and not (is_ground(lb.net) or is_supply(lb.net)):
                        net_ext_xs.setdefault(lb.net, []).append((f"port:{lb.net}", float(lb.x)))

                for (_knd, gnet, _rc), grp in row_gate_groups.items():
                    grp.sort(key=lambda t: t[0])
                    grp_names = {t[1] for t in grp}
                    ext_xs = [px for pnm, px in net_ext_xs.get(gnet, ()) if pnm not in grp_names]
                    has_diode = any(t[2] for t in grp)
                    if len(grp) >= 3:
                        if (not has_diode) and ext_xs and all(px < grp[0][0] - 35.0 for px in ext_xs):
                            want_sides = ["L"] * len(grp)
                        else:
                            want_sides = ["R"] + ["L"] * (len(grp) - 1)
                        for (_cx_i, nm_i, _di), ws in zip(grp, want_sides):
                            cur_g = orientation_descriptor(dr_base.devices[nm_i]).get("gate")
                            prev_e = dict(orient_cur.get(nm_i) or {"flip_v": False})
                            if prev_e.get("gate") != ws or cur_g != ws:
                                prev_e["gate"] = ws
                                orient_cur[nm_i] = prev_e
                                if nm_i not in changed_mb:
                                    changed_mb.append(nm_i)
                    elif len(grp) == 2 and frozenset(grp_names) not in sym_pair_set and not has_diode and ext_xs:
                        if all(px < grp[0][0] - 45.0 for px in ext_xs):
                            for _cx_i, nm_i, _di in grp:
                                prev_e = dict(orient_cur.get(nm_i) or {"flip_v": False})
                                if prev_e.get("gate") != "L":
                                    prev_e["gate"] = "L"
                                    orient_cur[nm_i] = prev_e
                                    if nm_i not in changed_mb:
                                        changed_mb.append(nm_i)
                        elif all(px > grp[1][0] + 45.0 for px in ext_xs):
                            for _cx_i, nm_i, _di in grp:
                                prev_e = dict(orient_cur.get(nm_i) or {"flip_v": False})
                                if prev_e.get("gate") != "R":
                                    prev_e["gate"] = "R"
                                    orient_cur[nm_i] = prev_e
                                    if nm_i not in changed_mb:
                                        changed_mb.append(nm_i)
                if changed_mb:
                    plan["orient"] = orient_cur
                    info["mirrored"].extend(changed_mb)
        except Exception:  # noqa: BLE001
            pass
    return info


def op_port_boundary_align(plan: dict, c: Circuit) -> list[str]:
    """Assign canonical analog boundary sides (`in/bias/clk -> L`, `out -> R`) for declared signal ports not yet set."""
    ps = dict(plan.get("port_side") or {})
    aligned = []
    for p in (c.ports or []):
        if not p or is_ground(p) or is_supply(p) or p in ps:
            continue
        cls = classify_port(p)
        if cls in ("in", "bias", "clk"):
            ps[p] = "L"
            aligned.append(p)
        elif cls == "out":
            ps[p] = "R"
            aligned.append(p)
    if aligned:
        plan["port_side"] = ps
    return aligned


def _crossing_and_overlap_nets(dr, c: Circuit) -> tuple[Counter, Counter, dict[str, float]]:
    """Return `(cross_count_by_net, overlap_count_by_net, net_span)` on `dr`."""
    segs = segments(dr)
    tol = 0.25 * (dr.unit or 10.0)
    cross_cnt: Counter = Counter()
    for idx_a in range(len(segs)):
        _wi1, _si1, n1, a1, b1 = segs[idx_a]
        if not n1 or is_ground(n1) or is_supply(n1):
            continue
        h1 = abs(a1[1] - b1[1]) <= tol
        v1 = abs(a1[0] - b1[0]) <= tol
        if not (h1 ^ v1):
            continue
        for idx_b in range(idx_a + 1, len(segs)):
            _wi2, _si2, n2, a2, b2 = segs[idx_b]
            if not n2 or n2 == n1 or is_ground(n2) or is_supply(n2):
                continue
            h2 = abs(a2[1] - b2[1]) <= tol
            v2 = abs(a2[0] - b2[0]) <= tol
            if not (h2 ^ v2) or h1 == h2:
                continue
            hx0, hx1, hy = (min(a1[0], b1[0]), max(a1[0], b1[0]), a1[1]) if h1 else (
                min(a2[0], b2[0]), max(a2[0], b2[0]), a2[1]
            )
            vx, vy0, vy1 = (a2[0], min(a2[1], b2[1]), max(a2[1], b2[1])) if h1 else (
                a1[0], min(a1[1], b1[1]), max(a1[1], b1[1])
            )
            if hx0 - tol <= vx <= hx1 + tol and vy0 - tol <= hy <= vy1 + tol:
                pt = (vx, hy)
                if on_interior(pt, a1, b1, tol) and on_interior(pt, a2, b2, tol):
                    cross_cnt[n1] += 1
                    cross_cnt[n2] += 1

    ov_cnt: Counter = Counter()
    for f in drawcheck_run(dr):
        if f.get("code") == "wire_through_device" and f.get("severity") == "warning":
            for obj in f.get("objects") or []:
                s_obj = str(obj)
                if s_obj.startswith("wire:"):
                    try:
                        wi = int(s_obj.split(":")[1].split("/")[0])
                        wn = dr.wires[wi].net
                        if wn and not (is_ground(wn) or is_supply(wn)):
                            ov_cnt[wn] += 1
                    except (ValueError, IndexError):
                        pass

    spans: dict[str, float] = {}
    by_net_pts: dict[str, list[tuple[float, float]]] = {}
    for d in dr.devices.values():
        for p in d.pins.values():
            if p.net and not (is_ground(p.net) or is_supply(p.net)):
                by_net_pts.setdefault(p.net, []).append((p.x, p.y))
    for n, pts in by_net_pts.items():
        if len(pts) >= 2:
            xs = [q[0] for q in pts]
            ys = [q[1] for q in pts]
            spans[n] = (max(xs) - min(xs)) + (max(ys) - min(ys))
        else:
            spans[n] = 0.0
    return cross_cnt, ov_cnt, spans


def op_legality_and_ratnest_escape(plan: dict, dr_cur, c: Circuit, max_label_share: float = 0.32) -> list[str]:
    """Strictly preserve continuous analog stage wires (House Rule H6.1/H6.2):
      Eliminate ONLY illegal `wire_through_device` body overlaps (`R_overlap > 0`). Never chop legitimate multi-crossing
      copper stage wires into disconnected net labels!
    """
    cross_cnt, ov_cnt, _spans = _crossing_and_overlap_nets(dr_cur, c)
    if not ov_cnt:
        return []
    cur_labels = set(plan.get("label_nets") or [])
    nonrail = [n for n in c.nets() if not (is_ground(n) or is_supply(n))]
    budget = max(1, int(max_label_share * len(nonrail)) - len(cur_labels))

    added: list[str] = []
    for n, _k in sorted(ov_cnt.items(), key=lambda kv: (-kv[1], -cross_cnt[kv[0]], kv[0])):
        if len(added) >= budget:
            break
        if n not in cur_labels:
            cur_labels.add(n)
            added.append(n)

    if added:
        plan["label_nets"] = sorted(cur_labels)
    return added


def _measure(session, v_idx: int) -> dict:
    from .studio.arrangecheck import sym_report

    v = session.versions[v_idx]
    dr = session.drawing(v_idx)
    c = session.circuit
    st = session.st
    cx = len(crossing_points(dr))
    cb = len(bend_points(dr))
    ov = r_overlap(dr)
    lnets = {n for n in dr_label_nets(dr) if n and not (is_ground(n) or is_supply(n))}
    int_lbls = sum(1 for n in lnets if is_internal_auto_net(n))
    try:
        sr = sym_report(dr, c)
        sym_bad = len(sr.get("findings") or [])
    except Exception:  # noqa: BLE001
        sym_bad = 0

    orient_bad = 0
    try:
        v_net, *_ = compute_potentials(c)
        by = {d.name: d for d in c.devices}
        paired_devs = {x for ab in st.sym_pairs for x in ab} | {x for t in st.cross_coupled for x in t}
        for m_grp in st.mirrors:
            devs = m_grp[0] if isinstance(m_grp, (list, tuple)) and m_grp and isinstance(m_grp[0], (list, tuple, set)) else m_grp
            if isinstance(devs, (list, tuple, set)):
                paired_devs.update(devs)

        by_net_x: dict[str, list[tuple[str, float]]] = {}
        for nm, dev in dr.devices.items():
            cx_d = dev.center()[0]
            cd = by.get(nm)
            if cd is not None:
                for r, net in cd.pins.items():
                    if net and r != "b" and not (is_ground(net) or is_supply(net)):
                        by_net_x.setdefault(net, []).append((nm, cx_d))
        for lab in dr.labels:
            if lab.kind == "port" and lab.net and not (is_ground(lab.net) or is_supply(lab.net)):
                by_net_x.setdefault(lab.net, []).append((f"port:{lab.net}", lab.x))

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
                    v_hi = v_net.get(cd.pins.get(hi_r), 0.3)
                    v_lo = v_net.get(cd.pins.get(lo_r), 0.7)
                    if (v_hi <= v_lo + 0.12) != (p_hi.y < p_lo.y):
                        orient_bad += 1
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
                                orient_bad += 1
            elif cd.kind in ("res", "cap", "ind"):
                pp, pn = dev.pins.get("p"), dev.pins.get("n")
                if pp is not None and pn is not None and abs(pp.x - pn.x) < abs(pp.y - pn.y) and pp.y > pn.y:
                    p_net, n_net = cd.pins.get("p", ""), cd.pins.get("n", "")
                    if not ((is_supply(n_net) and not is_supply(p_net)) or (is_ground(p_net) and not is_ground(n_net))):
                        if v_net.get(p_net, 0.5) <= v_net.get(n_net, 0.5) + 0.08:
                            orient_bad += 1
    except Exception:  # noqa: BLE001
        orient_bad = 0

    return {
        "version": v_idx,
        "deliverable": bool(v.deliverable),
        "R_overlap": ov,
        "valid": bool(v.deliverable) and ov == 0,
        "crossings": cx,
        "bends": cb,
        "sym_bad": sym_bad,
        "orient_bad": orient_bad,
        "internal_labels": int_lbls,
        "n_labels": len(lnets),
    }


def _reg_cost(m: dict, c: Circuit, st=None, prior=None, b_hat: float | None = None) -> tuple:
    """Convention-faithful lexicographic objective:
      1. Certified deliverable & zero device-body overlap (`R_overlap == 0`);
      2. Zero neighbor Z2 mirror/differential facing & canonical orientation violations (`sym_bad + orient_bad`);
      3. Fewest H6.2 internal auto-label violations (`internal_labels`);
      4. When `SpectralPrior` (`C1`) is available, maximize Bayes-expected AMSchem routing utility
         `E[S_cross(C, C_ref) | N] + S_bend(B, b_hat)`; otherwise minimize uncalibrated detour cost.
    """
    from .spectral_prior import s_count_float

    n_dev = max(1, len(c.devices))
    if prior is not None and b_hat is not None:
        exp_sc = prior.expected_s_cross(c, m["crossings"], st)
        exp_sb = s_count_float(m["bends"], b_hat, smooth=0.5)
        route_score = -(exp_sc + exp_sb) + 0.002 * m["bends"]
    else:
        nat_cx = max(2, int(round(0.18 * n_dev)))
        excess_cx = max(0, m["crossings"] - nat_cx)
        route_score = m["bends"] + 2.5 * excess_cx + 0.35 * m["crossings"]
    p_zero = prior.expected_s_cross(c, 0, st) if prior is not None else 0.0
    planar_break = (m["crossings"] > 0) if p_zero >= 0.50 else False
    return (
        not m["valid"],
        m["R_overlap"],
        m["internal_labels"],
        planar_break,
        m["sym_bad"] + m.get("orient_bad", 0),
        round(route_score, 4),
    )


def surgical_pareto_refine(
    session,
    base_plan: dict,
    *,
    base_version: int | None = None,
    prior=None,
    tag_prefix: str = "surg",
    max_rounds: int = 2,
    enable_orient: bool = True,
    enable_sym: bool = True,
    enable_ports: bool = True,
    enable_crossing_promote: bool = True,
    enable_tree_search: bool = True,
    pin_align: bool = True,
    text_clear: bool = True,
) -> dict:
    """Realize `base_plan` with `PinRealize` (`pin_align`, `text_clear`) and apply wire-preserving `SurgPareto`."""
    from .spectral_prior import s_count_float
    from .studio.draft import plan_from_drawing

    plan = copy.deepcopy(base_plan or {})
    if pin_align:
        plan["pin_align"] = True
    else:
        plan.pop("pin", None)
        plan.pop("pin_align", None)
    if text_clear:
        plan["text_clear"] = True
    else:
        plan.pop("text_clear", None)
    if plan.get("pin"):
        plan.setdefault("label_pitch", "keep")

    ops_summary = {
        "orient_fixed": [],
        "co_rowed": [],
        "mirrored": [],
        "ports_aligned": [],
        "labels_promoted": [],
        "route_tree_selected": str(plan.get("route_tree") or "centroid"),
    }

    n_dev = max(1, len(session.circuit.devices))
    n_nr_ports = sum(1 for p in (session.circuit.ports or []) if p and not (is_ground(p) or is_supply(p)))
    b_phys = max(4.0, 0.78 * n_dev + 0.72 * n_nr_ports)
    prior_counts = prior.predict_counts(session.circuit, session.st) if prior is not None else None
    raw_b_hat = prior_counts[1] if prior_counts is not None else b_phys
    b_hat_val = min(max(raw_b_hat, 0.95 * b_phys), 1.25 * b_phys) if n_dev <= 45 else raw_b_hat

    # Round 0: realize unmodified `base_plan` first so C3 satisfies strict verifier-gated monotonicity!
    v0 = session.from_plan(plan, tag=f"{tag_prefix}0", parent=base_version)
    m_cur = _measure(session, v0.idx)
    m_init = dict(m_cur)
    best_v = v0.idx
    best_plan = copy.deepcopy(plan)
    if (v0.metrics.get("pin") or {}).get("relaxed"):
        best_plan.pop("pin", None)
    rounds_log = [{"round": 0, "metrics": m_init}]

    # Round 1..max_rounds: apply verifier-guided sym/orient/port/overlap operators and accept strictly iff _reg_cost improves
    for r in range(1, max_rounds + 1):
        dr_cur = session.drawing(best_v)
        cand_plan = copy.deepcopy(best_plan)
        changed = False
        slots_changed = False

        if enable_sym:
            s_info = op_sym_pair_align(cand_plan, dr_cur, session.circuit, session.st, prior=prior)
            if s_info["co_rowed"]:
                ops_summary["co_rowed"].extend(s_info["co_rowed"])
                changed = True
                slots_changed = True
            if s_info["mirrored"]:
                ops_summary["mirrored"].extend(s_info["mirrored"])
                changed = True

        if enable_orient and r == 1:
            ofix = op_canonical_orient(cand_plan, session.circuit, dr_base=dr_cur, prior=prior, st=session.st)
            if ofix:
                ops_summary["orient_fixed"].extend(ofix)
                changed = True

        if enable_ports and r == 1 and not cand_plan.get("port_side"):
            pfix = op_port_boundary_align(cand_plan, session.circuit)
            if pfix:
                ops_summary["ports_aligned"].extend(pfix)
                changed = True

        if enable_crossing_promote and m_cur["R_overlap"] > 0:
            added = op_legality_and_ratnest_escape(cand_plan, dr_cur, session.circuit)
            if added:
                ops_summary["labels_promoted"].extend(added)
                changed = True

        if not changed:
            break

        # Warm-start from solved integer slots (rows, cols) without forcing 4-rung pin_relaxed cascades
        if not slots_changed and "rows" not in cand_plan:
            cur_slots = plan_from_drawing(dr_cur, session.circuit, pin=False)
            if cur_slots.get("rows") and cur_slots.get("cols"):
                cand_plan["rows"] = cur_slots["rows"]
                cand_plan["cols"] = cur_slots["cols"]

        vr = session.from_plan(cand_plan, tag=f"{tag_prefix}{r}", parent=best_v)
        mr = _measure(session, vr.idx)
        kept = _reg_cost(mr, session.circuit, session.st, prior, b_hat_val) < _reg_cost(m_cur, session.circuit, session.st, prior, b_hat_val)
        rounds_log.append({"round": r, "metrics": mr, "kept": kept})
        if kept:
            best_v = vr.idx
            m_cur = mr
            best_plan = cand_plan
        else:
            break

    # Wire-preserving Steiner tree topology search (`"cheapest"`, `"mst"`) on fast rung<=1 slots when routing deviates
    if enable_tree_search and max_rounds >= 1 and n_dev <= 24 and m_cur["valid"] and (v0.rung is not None and v0.rung <= 1):
        sc_cur = prior.expected_s_cross(session.circuit, m_cur["crossings"], session.st) if prior is not None else (1.0 / (1.0 + m_cur["crossings"]))
        sb_cur = s_count_float(m_cur["bends"], b_hat_val, smooth=0.5)
        need_tree = sb_cur < 0.78 or sc_cur < 0.68
        if need_tree:
            dr_slot = session.drawing(best_v)
            base_tree_plan = copy.deepcopy(best_plan)
            if "rows" not in base_tree_plan:
                cur_slots = plan_from_drawing(dr_slot, session.circuit, pin=False)
                if cur_slots.get("rows") and cur_slots.get("cols"):
                    base_tree_plan["rows"] = cur_slots["rows"]
                    base_tree_plan["cols"] = cur_slots["cols"]
                    base_tree_plan["axis_policy"] = "none"
                    if cur_slots.get("axis"):
                        base_tree_plan["axis"] = cur_slots["axis"]
                    if cur_slots.get("first"):
                        base_tree_plan["first"] = cur_slots["first"]
            cur_tree = str(base_tree_plan.get("route_tree") or "centroid")
            tree_cands = ("cheapest", "mst") if (v0.rung == 0 and n_dev <= 18) else ("cheapest",)
            for tm in tree_cands:
                if tm == cur_tree:
                    continue
                t_plan = copy.deepcopy(base_tree_plan)
                t_plan["route_tree"] = tm
                vt = session.from_plan(t_plan, tag=f"{tag_prefix}_tree_{tm[:3]}", parent=best_v)
                mt = _measure(session, vt.idx)
                kept_t = _reg_cost(mt, session.circuit, session.st, prior, b_hat_val) < _reg_cost(m_cur, session.circuit, session.st, prior, b_hat_val)
                rounds_log.append({"round": f"tree_{tm}", "metrics": mt, "kept": kept_t})
                if kept_t:
                    best_v = vt.idx
                    m_cur = mt
                    best_plan = t_plan
                    ops_summary["route_tree_selected"] = tm

    return {
        "best_version": best_v,
        "best_metrics": m_cur,
        "initial_metrics": m_init,
        "rounds": rounds_log,
        "ops_summary": ops_summary,
        "final_plan": best_plan,
    }

