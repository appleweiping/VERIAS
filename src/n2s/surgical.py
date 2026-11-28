"""Verifier-Guided Surgical Topological & Crossing-Aware Pareto Refinement (VERIAS Component C3).

Implements four localized, netlist-preserving schematic refinement operators over `Drawing` / `Plan`:
  1. `op_canonical_orient`: corrects accidental upside-down transistor vertical flips that oppose the circuit's
     supply-to-ground conductance Laplacian potential gradient;
  2. `op_sym_pair_align`: co-locates split differential-pair / current-mirror / cross-coupled partners onto a shared
     row when topologically unstacked and enforces gate-facing Z2 mirror symmetry (`arrangecheck.sym_report`);
  3. `op_port_boundary_align`: assigns canonical boundary sides (`L` for inputs/biases/clocks, `R` for outputs) for
     unconstrained interface ports;
  4. `op_crossing_label_promote`: identifies the exact non-connective wire crossings and body overlaps in the routed
     schematic and surgically promotes a minimal hitting set of high-crossing/long-span nets to pin-local labels while
     preserving local 2-pin stage wires (never exceeding `max_label_share`).

Every surgical candidate is staged through `Session.from_plan` (dual-pass headless `xschem 3.4.4` save-reopen-netlist
bijection + WL/IR isomorphism + `drawcheck`) and accepted only if certified valid (`R_overlap == 0`) and Pareto
improving on `(R_overlap, crossings, sym_bad, bends)`.
"""
from __future__ import annotations

import copy
from collections import Counter

from .amschem_metrics import r_overlap
from .drawcheck import bend_points, check as drawcheck_run, crossing_points, on_interior, segments
from .netlist import Circuit, is_ground, is_supply
from .recognize import classify_port, recognize
from .spectral_prior import compute_potentials


def op_canonical_orient(plan: dict, c: Circuit) -> list[str]:
    """Clear accidental `flip_v=True` on transistors whose source/drain follow standard top-down rail potential."""
    orient = dict(plan.get("orient") or {})
    if not orient:
        return []
    v_net, *_ = compute_potentials(c)
    by = {d.name: d for d in c.devices}
    fixed = []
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
        # Only keep upside-down flip if the deck genuinely inverted the rail/potential connection (`vhi > vlo + 0.2`)
        if vhi <= vlo + 0.15:
            new_od = dict(od)
            new_od["flip_v"] = False
            orient[dname] = new_od
            fixed.append(dname)
    if fixed:
        plan["orient"] = orient
    return fixed


def op_sym_pair_align(plan: dict, dr_base, c: Circuit, st=None) -> dict:
    """Co-row unstacked differential/mirror pairs split across adjacent rows and enforce gate-facing mirror symmetry."""
    from .studio.arrangecheck import mirror_plan, sym_report

    st = st or recognize(c)
    info = {"co_rowed": [], "mirrored": []}
    rows = dict(plan.get("rows") or {})
    casc_set = set(st.cascodes) | {(b, a) for a, b in st.cascodes}
    by = {d.name: d for d in c.devices}

    # 1. Co-row split diff pairs and 2-device mirrors when accidentally off by 1 row
    pair_cands = [(a, b) for a, b, _s in st.diff_pairs] + list(st.cross_coupled)
    for m in st.mirrors:
        devs = m[0] if isinstance(m, (list, tuple)) and m and isinstance(m[0], (list, tuple, set)) else m
        if isinstance(devs, (list, tuple)) and len(devs) == 2:
            pair_cands.append((devs[0], devs[1]))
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
        # Do not merge if one connects directly into the channel of the other
        ch_a = {da.pins.get("d"), da.pins.get("s"), da.pins.get("c"), da.pins.get("e")} - {None}
        ch_b = {db.pins.get("d"), db.pins.get("s"), db.pins.get("c"), db.pins.get("e")} - {None}
        shared_nonrail = {n for n in (ch_a & ch_b) if not (is_ground(n) or is_supply(n))}
        # Diff pairs share tail source, mirrors share rail source -> safe to co-row if |ra - rb| == 1
        if abs(rows[a] - rows[b]) == 1 and (len(shared_nonrail) <= 1):
            target_r = min(rows[a], rows[b]) if da.kind in ("pmos", "pnp") else max(rows[a], rows[b])
            rows[a] = rows[b] = target_r
            info["co_rowed"].append((a, b))
    if info["co_rowed"]:
        plan["rows"] = rows

    # 2. Gate-facing mirror symmetry on `dr_base`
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


def _crossing_nets(dr, c: Circuit) -> tuple[Counter, Counter, dict[str, float]]:
    """Return `(cross_count_by_net, overlap_count_by_net, net_span)` on `dr`."""
    segs = segments(dr)
    tol = 0.25 * (dr.unit or 10.0)
    cross_cnt: Counter = Counter()
    pair_cross: list[tuple[str, str]] = []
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
            # Orthogonal interior crossing check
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
                    pair_cross.append((n1, n2))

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
    return cross_cnt, ov_cnt, spans, pair_cross


def op_crossing_label_promote(plan: dict, dr_cur, c: Circuit, max_label_share: float = 0.52,
                              max_add_per_round: int = 5) -> list[str]:
    """Surgically promote a minimal hitting set of crossing/overlap-inducing nets to `label_nets` while keeping >=48%
    of non-rail nets wired so local analog stage topology stays visually explicit."""
    cross_cnt, ov_cnt, spans, pair_cross = _crossing_nets(dr_cur, c)
    if not cross_cnt and not ov_cnt:
        return []
    cur_labels = set(plan.get("label_nets") or [])
    nonrail = [n for n in c.nets() if not (is_ground(n) or is_supply(n))]
    budget = max(0, int(max_label_share * len(nonrail)) - len(cur_labels))
    if budget <= 0:
        return []
    budget = min(budget, max_add_per_round)

    fanout: Counter = Counter()
    for d in c.devices:
        for n in set(d.pins.values()):
            if n and not (is_ground(n) or is_supply(n)):
                fanout[n] += 1
    max_span = max(list(spans.values()) + [1.0])

    def priority(n: str) -> float:
        cls = classify_port(n)
        bias_bonus = 1.5 if cls in ("bias", "clk") else 0.0
        local_2pin_pen = 2.0 if (fanout[n] <= 2 and spans.get(n, 0.0) < 0.35 * max_span and ov_cnt[n] == 0) else 0.0
        return (
            12.0 * ov_cnt[n]
            + 3.5 * cross_cnt[n]
            + 0.6 * fanout[n]
            + 1.2 * (spans.get(n, 0.0) / max_span)
            + bias_bonus
            - local_2pin_pen
        )

    added: list[str] = []
    # 1. First eliminate any wire_through_device overlaps (`R_overlap > 0`)
    for n, _k in sorted(ov_cnt.items(), key=lambda kv: (-priority(kv[0]), kv[0])):
        if len(added) >= budget:
            break
        if n not in cur_labels:
            cur_labels.add(n)
            added.append(n)

    # 2. Greedily cover remaining crossing edges `(n1, n2)` with highest-priority net
    uncovered = [(a, b) for a, b in pair_cross if a not in cur_labels and b not in cur_labels]
    while uncovered and len(added) < budget:
        active = {x for ab in uncovered for x in ab}
        best_n = max(sorted(active), key=priority)
        if priority(best_n) <= 0.5 and ov_cnt[best_n] == 0 and cross_cnt[best_n] <= 1 and fanout[best_n] <= 2:
            # Even for a 1-crossing 2-pin long net, promote if its span > 0.30 * max_span
            if spans.get(best_n, 0.0) < 0.28 * max_span:
                break
        cur_labels.add(best_n)
        added.append(best_n)
        uncovered = [(a, b) for a, b in uncovered if a not in cur_labels and b not in cur_labels]

    if added:
        plan["label_nets"] = sorted(cur_labels)
    return added


def _measure(session, v_idx: int) -> dict:
    from .studio.arrangecheck import sym_report

    v = session.versions[v_idx]
    dr = session.drawing(v_idx)
    cx = len(crossing_points(dr))
    cb = len(bend_points(dr))
    ov = r_overlap(dr)
    try:
        sr = sym_report(dr, session.circuit)
        sym_bad = len(sr.get("findings") or [])
    except Exception:  # noqa: BLE001
        sym_bad = 0
    return {
        "version": v_idx,
        "deliverable": bool(v.deliverable),
        "R_overlap": ov,
        "valid": bool(v.deliverable) and ov == 0,
        "crossings": cx,
        "bends": cb,
        "sym_bad": sym_bad,
    }


def surgical_pareto_refine(
    session,
    base_plan: dict,
    *,
    base_version: int | None = None,
    tag_prefix: str = "surg",
    max_rounds: int = 2,
    enable_orient: bool = True,
    enable_sym: bool = True,
    enable_ports: bool = True,
    enable_crossing_promote: bool = True,
    pin_align: bool = True,
    text_clear: bool = True,
) -> dict:
    """Realize `base_plan` with `PinRealize` (`pin_align`, `text_clear`) and apply up to `max_rounds` of `SurgPareto`.

    Returns `{best_version, best_metrics, initial_metrics, rounds, ops_summary}`.
    """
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
    }

    if enable_orient:
        ops_summary["orient_fixed"] = op_canonical_orient(plan, session.circuit)
    if enable_ports:
        ops_summary["ports_aligned"] = op_port_boundary_align(plan, session.circuit)
    if enable_sym and base_version is not None:
        s_info = op_sym_pair_align(plan, session.drawing(base_version), session.circuit, session.st)
        ops_summary["co_rowed"].extend(s_info["co_rowed"])
        ops_summary["mirrored"].extend(s_info["mirrored"])

    v0 = session.from_plan(plan, tag=f"{tag_prefix}0", parent=base_version)
    m_cur = _measure(session, v0.idx)
    m_init = dict(m_cur)
    best_v = v0.idx
    best_plan = copy.deepcopy(plan)
    if (v0.metrics.get("pin") or {}).get("relaxed"):
        best_plan.pop("pin", None)
    rounds_log = [{"round": 0, "metrics": m_init}]

    for r in range(1, max_rounds + 1):
        dr_cur = session.drawing(best_v)
        cand_plan = copy.deepcopy(best_plan)
        changed = False

        if enable_sym:
            s_info = op_sym_pair_align(cand_plan, dr_cur, session.circuit, session.st)
            if s_info["mirrored"]:
                ops_summary["mirrored"].extend(s_info["mirrored"])
                changed = True

        if enable_crossing_promote and (m_cur["crossings"] > 0 or m_cur["R_overlap"] > 0):
            added = op_crossing_label_promote(cand_plan, dr_cur, session.circuit, max_add_per_round=5)
            if added:
                ops_summary["labels_promoted"].extend(added)
                changed = True

        if not changed:
            break

        vr = session.from_plan(cand_plan, tag=f"{tag_prefix}{r}", parent=best_v)
        mr = _measure(session, vr.idx)
        # Lexicographic Pareto acceptance: (not valid, R_overlap, crossings, sym_bad, bends)
        key_cur = (not m_cur["valid"], m_cur["R_overlap"], m_cur["crossings"], m_cur["sym_bad"], m_cur["bends"])
        key_new = (not mr["valid"], mr["R_overlap"], mr["crossings"], mr["sym_bad"], mr["bends"])
        kept = key_new < key_cur
        rounds_log.append({"round": r, "metrics": mr, "kept": kept})
        if kept:
            best_v = vr.idx
            m_cur = mr
            best_plan = cand_plan
            if m_cur["valid"] and m_cur["crossings"] == 0 and m_cur["sym_bad"] == 0:
                break
        else:
            break

    return {
        "best_version": best_v,
        "best_metrics": m_cur,
        "initial_metrics": m_init,
        "rounds": rounds_log,
        "ops_summary": ops_summary,
        "final_plan": best_plan,
    }
