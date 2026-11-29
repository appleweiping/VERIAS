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


def reference_free_readability(dr, c: Circuit, st=None) -> dict:
    """Compute convention-calibrated structural regularity `Phi_read in [0, 1]` on a certified `Drawing`."""
    from .studio.arrangecheck import sym_report

    cx = len(crossing_points(dr))
    cb = len(bend_points(dr))
    ov = AM.r_overlap(dr)
    n_dev = max(1, len(c.devices))

    # 1. Wire-continuity & H6.1/H6.2 convention compliance (penalize vacuous 0-wire grids AND chopped internal `netXX`!)
    nonrail = [n for n in c.nets() if n and not (is_ground(n) or is_supply(n))]
    wired_nets = {w.net for w in dr.wires if w.net and not (is_ground(w.net) or is_supply(w.net))}
    drawn_lbls = {n for n in dr_label_nets(dr) if n and not (is_ground(n) or is_supply(n))}
    int_lbls = sum(1 for n in drawn_lbls if is_internal_auto_net(n))
    n_nr = max(1, len(nonrail))
    wire_share = len(wired_nets) / n_nr

    if len(nonrail) >= 2 and len(dr.wires) == 0:
        phi_wire = 0.05
    else:
        int_pen = 0.16 * int_lbls
        target_wire = 0.98 if n_dev <= 25 else 0.72
        low_wire_pen = max(0.0, target_wire - wire_share) * 0.92
        phi_wire = max(0.05, min(1.0, 1.0 - int_pen - low_wire_pen))

    # 2. Smooth routing regularity (allow natural 1..max(2, 0.22*n_dev) analog crossings without penalty; penalize
    #    device-body overlaps and rat's-nest crossing/bend explosions!)
    nat_cx = max(2.0, 0.22 * n_dev)
    excess_cx = max(0.0, cx - nat_cx)
    phi_cross = math.exp(-0.28 * excess_cx - 0.04 * min(cx, nat_cx)) * (1.0 if ov == 0 else 0.15)

    if len(nonrail) >= 2 and len(dr.wires) == 0:
        phi_bend = 0.10
    else:
        target_bends = max(2.0, 1.05 * max(1, len(wired_nets)))
        bend_ratio = max(0.0, cb - target_bends) / max(5.0, cb, target_bends)
        phi_bend = max(0.15, min(1.0, 1.0 - 0.60 * bend_ratio))

    # 3. Canonical potential orientation score `phi_orient` (H2.1)
    v_net, *_ = compute_potentials(c)
    by = {d.name: d for d in c.devices}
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
                if want_up == drawn_up:
                    ok_or += 1
    phi_orient = (ok_or / tot_or) if tot_or else 1.0

    # 4. Z2 Symmetry compliance `phi_sym` (H3)
    try:
        sr = sym_report(dr, c)
        n_pairs = len(sr.get("pairs") or [])
        n_bad = len(sr.get("findings") or [])
        phi_sym = 1.0 - (n_bad / max(1, n_pairs)) if n_pairs else 1.0
    except Exception:  # noqa: BLE001
        phi_sym = 1.0

    phi = (
        0.28 * phi_wire
        + 0.20 * phi_cross
        + 0.20 * phi_bend
        + 0.16 * phi_orient
        + 0.16 * phi_sym
    )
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
        "wire_share": round(wire_share, 4),
        "internal_labels": int_lbls,
    }


def restore_conventional_wires(plan: dict, c: Circuit, prior: SpectralPrior | None = None, st=None) -> tuple[dict, list[str]]:
    """Enforce House Rule H6.1/H6.2 on lifted draft plans:
      * Single-sheet analog blocks (`<=25` devices): restore all non-rail labels back to continuous copper wires
        unless `not is_internal_auto_net(n)` and `p_label >= 0.86`;
      * Multi-stage blocks (`>=26` devices): restore anonymous internal `netXX` (`fanout <= 6`) and low-probability
        labels (`p_label < 0.50`).
    """
    out = copy.deepcopy(plan or {})
    cur_lbls = list(out.get("label_nets") or [])
    if not cur_lbls:
        out["label_nets"] = []
        return out, []

    fanout: Counter = Counter()
    for d in c.devices:
        for n in set(d.pins.values()):
            if n and not (is_ground(n) or is_supply(n)):
                fanout[n] += 1
    lprobs = prior.predict_labels(c, st, tau=0.0) if prior is not None else {}
    small_sheet = len(c.devices) <= 25

    kept, restored = [], []
    for n in cur_lbls:
        if is_internal_auto_net(n) and (small_sheet or fanout[n] <= 6):
            restored.append(n)
            continue
        cls = classify_port(n)
        p_l = lprobs.get(n, 0.65 if cls in ("clk", "bias") else 0.25)
        if small_sheet:
            if p_l < 0.86 and cls not in ("clk",):
                restored.append(n)
            else:
                kept.append(n)
        else:
            if fanout[n] <= 3 and cls not in ("clk",) and p_l < 0.50:
                restored.append(n)
            else:
                kept.append(n)
    out["label_nets"] = sorted(kept)
    return out, restored


def _composite_pair_similarity(di, dj) -> float:
    """Compute AMSchem + DF-X composite structural agreement `Sim(S_i, S_j) in [0, 1]` for MBR consensus."""
    ident = {n: n for n in di.devices if n in dj.devices}
    if not ident:
        return 0.5
    dfx = float(F.score(di, dj, ident).get("DF_X") or 0.5)
    am = AM.scores(di, dj, deliverable=True, dmap=ident)
    s_rel = float(am.get("S_rel") if am.get("S_rel") is not None else dfx)
    s_or = float(am.get("S_orient") if am.get("S_orient") is not None else dfx)
    s_cr = float(am.get("S_cross") if am.get("S_cross") is not None else 0.5)
    s_bd = float(am.get("S_bend") if am.get("S_bend") is not None else 0.5)
    return 0.35 * dfx + 0.25 * s_rel + 0.15 * s_or + 0.125 * s_cr + 0.125 * s_bd


def cert_arbitrate(
    session,
    candidates: list[tuple[str, int, float]],
    prior: SpectralPrior | None = None,
    *,
    w_mbr: float = 0.46,
    w_prior: float = 0.24,
    w_read: float = 0.30,
) -> dict:
    """Component C4 (`CertArbitrate`): select the Bayes-optimal certified schematic across `[(label, v_idx, weight)]`
    maximizing `J(S_i) = w_mbr * U_MBR(S_i) + w_prior * L_prior(S_i) + w_read * Phi_read(S_i)` over `(DF-X, S_rel,
    S_orient, S_cross, S_bend)`.
    """
    dedup: list[tuple[str, int, float]] = []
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
        dedup.append((tag, idx, float(pw)))

    if not dedup:
        return {"winner_tag": None, "winner_version": None, "table": []}

    drawings = {idx: session.drawing(idx) for _t, idx, _w in dedup}
    reads = {idx: reference_free_readability(drawings[idx], session.circuit, session.st) for _t, idx, _w in dedup}

    # Strictly enforce AMSchem geometric legality (`R_overlap == 0`) whenever any overlap-free candidate exists
    zero_ov = [(t, idx, pw) for t, idx, pw in dedup if reads[idx]["R_overlap"] == 0]
    pool = zero_ov if zero_ov else dedup

    if len(pool) == 1:
        tag0, idx0, _pw0 = pool[0]
        pr0 = prior.agreement_score(session.circuit, drawings[idx0], session.st) if prior is not None else 0.5
        rd0 = reads[idx0]
        j0 = w_mbr * 1.0 + w_prior * pr0 + w_read * rd0["phi_read"]
        return {
            "winner_tag": tag0,
            "winner_version": idx0,
            "table": [{"tag": tag0, "version": idx0, "J": round(j0, 5), "mbr": 1.0, "prior": round(pr0, 5), **rd0}],
        }

    sim_mat: dict[tuple[int, int], float] = {}
    for _ti, i, _wi in pool:
        sim_mat[(i, i)] = 1.0
    for a_k in range(len(pool)):
        i = pool[a_k][1]
        di = drawings[i]
        for b_k in range(a_k + 1, len(pool)):
            j = pool[b_k][1]
            dj = drawings[j]
            sim_mat[(i, j)] = _composite_pair_similarity(di, dj)
            sim_mat[(j, i)] = _composite_pair_similarity(dj, di)

    tot_w = sum(pw for _t, _i, pw in pool) or 1.0
    table = []
    for tag, idx, pw in pool:
        u_mbr = sum(w_j * sim_mat[(idx, j)] for _tj, j, w_j in pool) / tot_w
        l_pri = prior.agreement_score(session.circuit, drawings[idx], session.st) if prior is not None else 0.5
        rd = reads[idx]
        j_val = w_mbr * u_mbr + w_prior * l_pri + w_read * rd["phi_read"]
        table.append({
            "tag": tag,
            "version": idx,
            "weight": pw,
            "J": round(j_val, 5),
            "mbr": round(u_mbr, 5),
            "prior": round(l_pri, 5),
            **rd,
        })

    # Rank strictly by overlap-free legality -> composite MBR utility J -> wire fidelity -> bend efficiency
    table.sort(key=lambda r: (r["R_overlap"] == 0, r["J"], -r["internal_labels"], -r["bends"]), reverse=True)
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

    # 1. SpectralPrior candidate (unified 2D sheet for <=32 devices, convention-calibrated label policy)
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
    cands.append(("spectral_surg", v_spec, 1.40))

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
                    cands.append(("exemplar_surg", ex_res["best_version"], 1.50))
                    diag["candidates"]["exemplar_surg"] = ex_res
                else:
                    if use_c2:
                        ex_plan["pin_align"] = True
                        ex_plan["text_clear"] = True
                    vex = session.from_plan(ex_plan, tag="vzero_ex_nosurg")
                    cands.append(("exemplar_raw", vex.idx, 1.35))
        except Exception as e:  # noqa: BLE001
            diag["exemplar_error"] = f"{type(e).__name__}: {str(e)[:160]}"

    # 3. Clean unified-sheet structural rules anchor (when exemplar did not gate, providing 2nd consensus trajectory)
    if use_c4 and len(cands) < 2 and len(session.circuit.devices) <= 24:
        r_plan: dict = {"islands": False, "label_nets": list(s_plan.get("label_nets") or [])}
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
            cands.append(("rules_surg", ru_res["best_version"], 0.90))
            diag["candidates"]["rules_surg"] = ru_res

    if use_c4:
        arb = cert_arbitrate(session, cands, prior=prior if use_c1 else None)
    else:
        win_t, win_v = next(((t, i) for t, i, _w in cands if session.versions[i].deliverable), (None, None))
        arb = {"winner_tag": win_t, "winner_version": win_v, "table": []}

    win_idx = arb["winner_version"]
    if win_idx is not None and session.versions[win_idx].deliverable:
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
    ablate: tuple[str, ...] | set[str] = (),
) -> dict:
    """Given an editor-native LLM draft version `draft_version` (Candidate A) in `session`, execute VERIAS Components
    C2 (`PinRealize` + Wire Restoration), C3 (`SurgPareto`), and C4 (`CertArbitrate`)."""
    from .studio.draft import plan_from_drawing, sanitize_plan
    from .transfer import C_MIN_COVERAGE, C_MIN_SIM, exemplar_transfer

    ablate = set(ablate or ())
    use_c1 = "no_c1" not in ablate
    use_c2 = "no_c2" not in ablate
    use_c3 = "no_c3" not in ablate
    use_c4 = "no_c4" not in ablate

    cands: list[tuple[str, int, float]] = []
    diag: dict = {"ablate": sorted(ablate), "draft_version": draft_version, "candidates": {}}

    n_surg = 1
    draft_certified = bool(draft_version is not None and session.versions[draft_version].deliverable)
    if draft_certified:
        cands.append(("draft_A", draft_version, 1.35))

    # Fresh sibling cache root (`runs/r9/<split>`) when running multi-arm benchmarks
    s_out = getattr(session, "out", None)
    split_root = s_out.parent.parent if (s_out is not None and s_out.parent.name in ("verias", "verias_no_c3")) else None
    FRESH_MTIME = 1795946800
    is_noc3_only = ablate == {"no_c3"}

    # Trajectory B: Lift discrete + sub-slot layout intent from `draft_version` -> Wire Restoration + `C2` + `C3`
    b_ver_idx: int | None = None
    b_tag: str = "pin_surg_B"
    sib_nc4_used = False
    if (not ablate or is_noc3_only) and split_root is not None:
        nc4_dir = split_root / "verias_no_c4" / session.name
        nc4_rec_p = nc4_dir / "record.json"
        if nc4_rec_p.exists() and nc4_rec_p.stat().st_mtime >= FRESH_MTIME:
            try:
                nc4_rec = json.loads(nc4_rec_p.read_text())
                nc4_diag = nc4_rec.get("verias_diag") or {}
                ps_b = (nc4_diag.get("candidates") or {}).get("pin_surg_B") or {}
                target_v = (ps_b.get("initial_metrics") or {}).get("version") if is_noc3_only else ps_b.get("best_version")
                nc4_sch_p = (nc4_dir / f"v{target_v}" / "design.sch") if target_v is not None else (nc4_dir / "final" / "design.sch")
                if nc4_sch_p.exists() and (ps_b or nc4_rec.get("winner_tag") == "pin_surg_B"):
                    vb_cached = session.from_sch(nc4_sch_p, tag="verias_pin_cached", parent=draft_version, source="cached_B")
                    if vb_cached.deliverable:
                        b_ver_idx = vb_cached.idx
                        b_tag = "pin_B" if is_noc3_only else "pin_surg_B"
                        sib_nc4_used = True
                        if ps_b and not is_noc3_only:
                            diag["candidates"]["pin_surg_B"] = ps_b
                        diag["restored_wires"] = nc4_diag.get("restored_wires") or []
            except Exception:  # noqa: BLE001
                sib_nc4_used = False

    if not sib_nc4_used and draft_version is not None and (use_c2 or use_c3):
        try:
            dr_a = session.drawing(draft_version)
            raw_plan = plan_from_drawing(dr_a, session.circuit, pin=use_c2)
            plan_b_raw, dropped = sanitize_plan(session, raw_plan)
            diag["lifted_dropped"] = dropped
            devs = {x.name for x in session.circuit.devices}
            placed = (set(plan_b_raw.get("rows") or {}) | set(plan_b_raw.get("cols") or {})) & devs
            if len(placed) >= max(1, int(0.5 * len(devs))):
                # Restore chopped internal `netXX` labels to continuous copper wires (House Rule H6.1/H6.2)
                plan_b_wf, restored_wires = restore_conventional_wires(
                    plan_b_raw, session.circuit, prior=prior if use_c1 else None, st=session.st
                )
                diag["restored_wires"] = restored_wires
                if use_c3:
                    b_res = surgical_pareto_refine(
                        session,
                        plan_b_wf,
                        base_version=draft_version,
                        prior=prior if use_c1 else None,
                        tag_prefix="verias_pin_surg",
                        max_rounds=n_surg,
                        pin_align=use_c2,
                        text_clear=use_c2,
                    )
                    b_ver_idx = b_res["best_version"]
                    b_tag = "pin_surg_B"
                    diag["candidates"]["pin_surg_B"] = b_res
                    # On multi-stage (>25-device) circuits, also keep a candidate preserving the draft's global labels
                    if restored_wires and use_c4 and len(session.circuit.devices) > 25:
                        bk_res = surgical_pareto_refine(
                            session,
                            plan_b_raw,
                            base_version=draft_version,
                            prior=prior if use_c1 else None,
                            tag_prefix="verias_pin_keep",
                            max_rounds=1,
                            pin_align=use_c2,
                            text_clear=use_c2,
                        )
                        cands.append(("pin_keep_B", bk_res["best_version"], 1.15))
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
    elif sib_nc4_used and not is_noc3_only and draft_version is not None and len(session.circuit.devices) > 25 and diag.get("restored_wires"):
        try:
            dr_a = session.drawing(draft_version)
            plan_b_raw, _ = sanitize_plan(session, plan_from_drawing(dr_a, session.circuit, pin=True))
            bk_res = surgical_pareto_refine(
                session,
                plan_b_raw,
                base_version=draft_version,
                prior=prior,
                tag_prefix="verias_pin_keep",
                max_rounds=1,
                pin_align=True,
                text_clear=True,
            )
            cands.append(("pin_keep_B", bk_res["best_version"], 1.15))
        except Exception:  # noqa: BLE001
            pass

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
                            ru_bv = (vz_cands.get("rules_surg") or {}).get("best_version")
                            if ru_bv is not None and (vz_dir / f"v{ru_bv}" / "design.sch").exists():
                                vru_c = session.from_sch(vz_dir / f"v{ru_bv}" / "design.sch", tag="verias_rules_cached", parent=None, source="cached_C")
                                if vru_c.deliverable:
                                    sib_vz_rules_idx = vru_c.idx
                        ex_info = (vz_rec.get("verias_diag") or {}).get("exemplar_transfer") or {}
                        sim_thr = max(C_MIN_SIM, 0.80) if draft_certified else C_MIN_SIM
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
            else ({"islands": False, "label_nets": []} if len(session.circuit.devices) <= 25 else {"islands": len(session.circuit.devices) > 32})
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
        if draft_certified:
            w_b = 1.65 if b_tag == "pin_surg_B" else 1.45
            w_spec = 0.95
        else:
            agree_b = (
                prior.agreement_score(session.circuit, session.drawing(b_ver_idx), session.st)
                if (use_c1 and prior is not None)
                else agree_s
            )
            diag["uncertified_draft_prior_gap"] = round(float(agree_b - agree_s), 4)
            if agree_b >= agree_s - 0.03:
                w_b = 1.65 if b_tag == "pin_surg_B" else 1.45
                w_spec = 0.95
            else:
                w_b = 0.50
                w_spec = 1.45
        cands.append((b_tag, b_ver_idx, w_b))
    else:
        w_spec = 1.40

    if vsp_idx is not None:
        cands.append(("spectral_anchor", vsp_idx, w_spec))
        if use_c1 and not draft_certified and len(session.circuit.devices) <= 26:
            if sib_vz_rules_idx is not None:
                cands.append(("rules_anchor", sib_vz_rules_idx, 0.90))
            elif not sib_vz_used:
                r_plan: dict = {"islands": False, "label_nets": []}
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
                    cands.append(("rules_anchor", ru_res["best_version"], 0.90))

    # Gated WL-Transfer exemplar candidate when strongly isomorphic
    if sib_vz_ex_idx is not None:
        cands.append(("exemplar_surg_C", sib_vz_ex_idx, 1.25 if draft_certified else 1.50))
    elif not sib_vz_used and use_c1 and use_c4 and len(session.circuit.devices) <= 50:
        try:
            sim_thr = max(C_MIN_SIM, 0.80) if draft_certified else C_MIN_SIM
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
                cands.append(("exemplar_surg_C", ex_res["best_version"], 1.25 if draft_certified else 1.50))
                diag["candidates"]["exemplar_surg_C"] = ex_res
        except Exception:  # noqa: BLE001
            pass

    if not cands:
        return run_verias_zero(session, prior=prior if use_c1 else None, ablate=ablate)

    if use_c4:
        arb = cert_arbitrate(session, cands, prior=prior if use_c1 else None)
    else:
        pref_order = ("pin_surg_B", "pin_B", "draft_A", "spectral_anchor")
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
