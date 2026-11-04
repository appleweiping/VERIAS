"""Realize, verify, measure and normalize one candidate.  Port target: `n2s/realize.py` (WP-G), `n2s/metrics.py`
(WP-K).  METHOD_V3 §2.6 (K, S, J, J', normalize), §3.1 M5/M6/M11/M14/M16, §4.1.

- Realization is the round-2 `realize` with the HPWL gate-side local search (`_optimize_flips`) disabled (r3 profile,
  METHOD_V3 §3.3) and rule L1 (PORT 2): labels only change routing; the placement is never recomputed for a label set
  and no name-based auto-bridge label is ever added.
- Gate: the drawing is serialized to draw.io, read back, extracted and compared with the source under the round-2
  `strict` equivalence (`graph.equivalent(c, ext, 'strict')`), inside the RoleMap rail context, up the pitch ladder
  (rungs 0-3) and the all-label fallbacks (rungs 4-5), exactly as round-2 `agent._realize_intent`. `strict` implies
  `nobulk` (METHOD_V3 §6.1 names `exact_nobulk` as the fallback gate; both are logged).
- Metrics are measured on the read-back drawing (the deliverable), outside the rail context, as round 2.
"""
from __future__ import annotations

import contextlib
import hashlib
import math

PITCH_LADDER = [(160, 140), (200, 170), (240, 200), (300, 240)]
PROVENANCE_FIELDS = ("requested_label_nets", "realization_label_nets", "singleton_named_nets",
                     "readback_emitted_label_counts", "realization_attempts",
                     "selected_realization_attempt", "fallback_kind")


@contextlib.contextmanager
def _patched(cfg):
    """No gate-side local search; optional 4-terminal MOS everywhere (M6 ablation)."""
    import n2s.realize as RZ
    orig_flips, orig_choose = RZ._optimize_flips, RZ.choose_symbol
    RZ._optimize_flips = lambda *a, **k: None
    if getattr(cfg, "bulk4", False):
        from n2s.symbols import LIB

        def choose4(dev, info, rails):
            sym, pm = orig_choose(dev, info, rails)
            if dev.kind in ("nmos", "pmos") and sym.name.endswith("3"):
                pm = dict(pm)
                pm["b"] = "b"
                return LIB[f"{dev.kind}4"], pm
            return sym, pm
        RZ.choose_symbol = choose4
    try:
        yield
    finally:
        RZ._optimize_flips, RZ.choose_symbol = orig_flips, orig_choose


def verify(ctx, sch, mode="strict"):
    from n2s.drawio import read_drawio, to_drawio
    from n2s.extract import extract
    from n2s.graph import equivalent
    text = to_drawio(sch)
    if mode == "verified":
        from n2s.config import profile
        from n2s.pipeline import evaluate
        ev = evaluate(ctx.c, sch, cfg=profile("r3"))
        sch.meta["production_verdict"] = ev
        return bool(ev["verified"]), text
    ext, _ = extract(read_drawio(text))
    return bool(equivalent(ctx.c, ext, mode)), text


def draw(ctx, pl, labels=frozenset(), cfg=None):
    """(sch, rung, verified, drawio_text). rung 0-3 = pitch ladder, 4 = every signal net as labels, 5 = also rail pins
    as labels; cfg.rung0 (M14 ablation) stops after rung 0; cfg.rrr_iters sets the negotiated RRR iterations."""
    from n2s.netlist import is_ground, is_supply, rail_context
    from n2s.realize import realize
    from copy import deepcopy
    gate = getattr(cfg, "gate", "strict")
    requested = sorted(labels)
    attempts = []

    def record(sch, rung, pitch, rail_labels, passed_labels, ok):
        verdict = sch.meta.get("production_verdict", {})
        attempts.append({"attempt_index": len(attempts), "rung": rung, "pitch": list(pitch),
                         "rail_labels": bool(rail_labels), "verified": bool(ok),
                         "requested_label_nets": list(requested), "attempt_label_nets": sorted(passed_labels),
                         "realization_label_nets": sorted(set(sch.meta.get("label_nets", []))
                                                          - set(sch.meta.get("label_rollbacks", []))),
                         "singleton_named_nets": sorted(sch.meta.get("singleton_named_nets", [])),
                         "rejection_issues": deepcopy(verdict.get("issue_details", [])) if not ok else [],
                         "route_failed_nets": sorted(sch.meta.get("route_failed_nets", [])),
                         "route_stats": deepcopy(sch.meta.get("route_stats", {}))})

    def finish(sch, rung, ok, text, selected):
        # The exact verification text is already fixed. Diagnostics describe the
        # returned realization and never participate in routing or the gate.
        sch.meta.update(requested_label_nets=list(requested),
                        realization_label_nets=list(attempts[selected]["realization_label_nets"]),
                        realization_attempts=attempts, selected_realization_attempt=selected,
                        fallback_kind=("wire_routing" if rung < 4 else
                                       "all_signal_labels" if rung == 4 else
                                       "all_signal_and_rail_labels") if ok else "no_verified_rung")
        return sch, rung, ok, text

    route_kw = {"rrr_iters": int(getattr(cfg, "rrr_iters", 4))}
    if getattr(cfg, "tree_heuristic", "bbox") != "bbox":
        route_kw["tree_heuristic"] = cfg.tree_heuristic
    realize_kw = {}
    if getattr(cfg, "production", False):
        from n2s.config import profile
        ecfg = profile("r3").replace(containers="off")
        rep = {}
        if getattr(cfg, "label_port", "drop") != "drop":      # round 4: labelled port nets keep a port terminal
            rep["label_port"] = cfg.label_port
        if getattr(cfg, "port_bar", False):                   # round 4: port terminals stay off gate bars
            rep["port_bar"] = True
        if rep:
            ecfg = ecfg.replace(representation=rep)
        realize_kw["cfg"] = ecfg
    with rail_context(ctx.rm.supply, ctx.rm.ground), _patched(cfg):
        ladder = PITCH_LADDER[:1] if getattr(cfg, "rung0", False) else PITCH_LADDER
        sch = text = None
        for k, pitch in enumerate(ladder):
            sch = realize(ctx.c, pl, ctx.st, label_nets=set(labels), pitch=pitch, route_kw=route_kw, **realize_kw)
            if getattr(cfg, "production", False):
                sch.meta.update(writer="object", profile="r3")
            ok, text = verify(ctx, sch, gate)
            record(sch, k, pitch, False, labels, ok)
            if ok:
                return finish(sch, k, True, text, len(attempts) - 1)
        if getattr(cfg, "rung0", False):
            return finish(sch, 0, False, text, 0)
        all_nets = {n for n in ctx.c.nets() if not (is_ground(n) or is_supply(n))}
        last = (sch, text)
        for k, rl in enumerate((False, True)):
            sch2 = realize(ctx.c, pl, ctx.st, label_nets=all_nets, pitch=PITCH_LADDER[-1], rail_labels=rl,
                           route_kw=route_kw, **realize_kw)
            if getattr(cfg, "production", False):
                sch2.meta.update(writer="object", profile="r3")
            ok, text2 = verify(ctx, sch2, gate)
            record(sch2, len(PITCH_LADDER) + k, PITCH_LADDER[-1], rl, all_nets, ok)
            if ok:
                return finish(sch2, len(PITCH_LADDER) + k, True, text2, len(attempts) - 1)
        return finish(last[0], len(PITCH_LADDER) + 2, False, last[1], len(ladder) - 1)


def g_nr(ctx, sch) -> int:
    """Glyphs on non-supply rail nets (rails of the RoleMap that are not ground/supply by name, e.g. DC bias
    sources drawn as R2 rails) drawn with >= 2 glyphs."""
    from collections import Counter

    from n2s.netlist import is_ground_by_name, is_supply_by_name
    cnt = Counter(i.net for i in sch.insts.values() if i.role in ("vdd", "gnd") and i.net)
    return sum(k for n, k in cnt.items()
               if k >= 2 and n != "0" and not (is_ground_by_name(n) or is_supply_by_name(n)))


def measure(ctx, sch, text, verified, rung, labels, cfg=None) -> dict:
    """Primary outcomes on the read-back drawing. K = J + 5 hard (inf if unverified); S = K + 0.2 B + 0.001 WL +
    1e-6 area (§2.6). hard = symbol body overlaps + wires through symbol bodies (round-2 collision counters; the
    production ownership/collision terms of I1 D5 replace them in WP-K)."""
    from collections import Counter

    from n2s.drawio import read_drawio
    from n2s.metrics import readability
    from n2s.netlist import is_ground_by_name, is_supply_by_name
    sr = read_drawio(text, name=ctx.c.name)
    rd = readability(sr)
    labs = Counter((i.label or "").strip().lower() for i in sr.insts.values() if i.role == "netlabel")
    wl_labs = {n: k for n, k in labs.items() if k >= 2 and n and n != "0"
               and not (is_ground_by_name(n) or is_supply_by_name(n))}
    Lw = sum(wl_labs.values())
    X = rd["crossings"]
    B = rd["bends"]
    WL = rd["wirelength"]
    x0, y0, x1, y1 = sr.bounds()
    area = max(1.0, (x1 - x0) * (y1 - y0))
    hard = rd["symbol_overlaps"] + rd["wire_through_symbol"]
    J = X + Lw
    gnr = g_nr(ctx, sch)
    K = (J + 5 * hard) if verified else math.inf
    S = (K + 0.2 * B + 0.001 * WL + 1e-6 * area) if verified else math.inf
    visual = sch.meta.get("production_verdict", {})
    out = {"X": X, "Lw": Lw, "J": J, "Jp": J + gnr, "G_nr": gnr, "B": B, "WL": round(WL, 1), "area": round(area),
            "hard": hard, "sym_overlap": rd["symbol_overlaps"], "wire_through": rd["wire_through_symbol"],
            "K": K, "S": S, "verified": bool(verified), "rung": rung, "n_labels": rd["n_labels"],
            "label_nets": sorted(labels), "label_rollbacks": sorted(sch.meta.get("label_rollbacks", [])),
            "visible_full": visual.get("visible_full"), "visual_severe": visual.get("visual_severe"),
            "visual_warnings": visual.get("visual_warnings"),
            "draw_hash": hashlib.sha256(text.encode()).hexdigest()[:16]}
    # Count actual emitted label instances, including singleton names and rails.
    # Literal text preserves case; this is not a physical-connectivity measure.
    counts = Counter((i.label or "").strip() for i in sr.insts.values() if i.role == "netlabel")
    out.update({key: sch.meta[key] for key in PROVENANCE_FIELDS if key in sch.meta})
    out["readback_emitted_label_counts"] = dict(sorted(counts.items()))
    out.setdefault("singleton_named_nets", sorted(sch.meta.get("singleton_named_nets", [])))
    return out


def centres(sch) -> dict:
    out = {}
    for i in sch.insts.values():
        if i.role == "device" and i.dev:
            out[i.dev] = (i.x + i.sym.w / 2.0, i.y + i.sym.h / 2.0)
    return out


def needs_mirror(cen, direction) -> bool:
    xin = [cen[d][0] for d in direction.seeds if d in cen]
    xout = [cen[d][0] for d in direction.sinks if d in cen]
    if not xin or not xout:
        return False
    return sum(xin) / len(xin) > sum(xout) / len(xout)


def mirror_schematic(sch):
    """Geometric horizontal reflection about a grid-aligned axis; symbols get flipH toggled (pins follow), text is
    not mirrored (draw.io keeps text upright; label alignment follows flipH)."""
    import copy

    from n2s.route import G
    s2 = copy.deepcopy(sch)
    xs = []
    for i in s2.insts.values():
        xs += [i.x, i.x + i.sym.w]
    for w in s2.wires:
        xs += [p[0] for p in w.pts]
    for (x, y, n) in s2.dots.values():
        xs.append(x)
    if not xs:
        return s2
    A = min(xs) + max(xs)
    A -= A % G
    for i in s2.insts.values():
        i.x = A - i.x - i.sym.w
        i.flipH = not i.flipH
    for w in s2.wires:
        w.pts = [(A - x, y) for x, y in w.pts]
    for k, (x, y, n) in list(s2.dots.items()):
        s2.dots[k] = (A - x, y, n)
    s2.meta = dict(s2.meta, normalized_mirror=True)
    return s2


def _visibility_regressions(before, after):
    """Per-line failures added by a direction transform; warning -> severe also rejects.

    G4 ownership distances are measurements of one failure, not different failure
    types. Keep the affected object in other reasons (e.g. G5 text collisions).
    """
    import re

    def reason_key(reason):
        if reason.startswith("G4:"):
            return re.sub(r"-?\d+(?:\.\d+)?", "#", reason)
        return reason

    previous = {(d["cell"], d["line"]): d for d in before["visual_details"]}
    ranks = {None: 0, "warning": 1, "severe": 2}
    changes = []
    for detail in after["visual_details"]:
        old = previous.get((detail["cell"], detail["line"]), {})
        old_reasons = {reason_key(r) for r in old.get("reasons", [])}
        added = [r for r in detail["reasons"] if reason_key(r) not in old_reasons]
        upgraded = ranks[detail["severity"]] > ranks[old.get("severity")]
        if added or upgraded:
            changes.append({"cell": detail["cell"], "line": detail["line"], "text": detail["text"],
                            "added_reasons": added, "severity_before": old.get("severity", "clear"),
                            "severity_after": detail["severity"], "severity_increased": upgraded})
    return changes


def normalize(ctx, sch, direction, cfg=None):
    """M16: mirror the routed drawing horizontally iff the mean x of the direction's seed devices exceeds that of its
    sinks; re-verified on the emitted file. Production also rejects any per-line
    visibility regression in the saved drawing. Returns (sch, text or None, mirrored, ok)."""
    from n2s.netlist import rail_context
    production = getattr(cfg, "production", False)
    if direction is None or not needs_mirror(centres(sch), direction):
        if production:
            sch.meta["direction_normalization_report"] = {"requested": False, "applied": False,
                                                         "reason": "not_required"}
        return sch, None, False, True
    s2 = mirror_schematic(sch)
    with rail_context(ctx.rm.supply, ctx.rm.ground):
        ok, text = verify(ctx, s2, getattr(cfg, "gate", "strict"))
    report = {"requested": True, "applied": False, "electrical_verified": bool(ok)}
    if production:
        from n2s.display import check_lines, scene_from_drawio, visual_diagnostics
        from n2s.drawio import to_drawio
        before_text = to_drawio(sch)
        before = visual_diagnostics(check_lines(scene_from_drawio(before_text)))
        after = visual_diagnostics(check_lines(scene_from_drawio(text)))
        regressions = _visibility_regressions(before, after)
        report.update(before=before, after=after, regressions=regressions,
                      before_sha256=hashlib.sha256(before_text.encode()).hexdigest(),
                      after_sha256=hashlib.sha256(text.encode()).hexdigest())
        if not ok or regressions:
            report["reason"] = "electrical_verification_failed" if not ok else "visibility_regression"
            sch.meta["direction_normalization_report"] = report
            return sch, None, False, False
    if not ok:
        return sch, None, False, False
    if production:
        report.update(applied=True, reason="accepted")
        s2.meta["direction_normalization_report"] = report
    return s2, text, True, True


def kendall_b(a, b):
    from scipy.stats import kendalltau
    if len(a) < 2 or len(set(a)) < 2 or len(set(b)) < 2:
        return 0.0
    t = kendalltau(a, b, variant="b").statistic
    return 0.0 if (t is None or math.isnan(t)) else float(t)


def agree(cen, order_sem, mirrored=False) -> float:
    """Kendall tau-b between device x-centres in the normalized drawing and the semantic rank."""
    common = sorted(d for d in order_sem if d in cen)
    xs = [(-cen[d][0] if mirrored else cen[d][0]) for d in common]
    return kendall_b(xs, [order_sem[d] for d in common])


def tau_designer(sch, ref):
    """(tau_x, tau_y, tau) against a designer drawing (devices by name); None where undefined (< 3 common devices or
    a constant reference axis). Own-slot chance is 0."""
    from scipy.stats import kendalltau
    g, r = centres(sch), centres(ref)
    common = sorted(set(g) & set(r))
    out = []
    for ax in (0, 1):
        rv = [r[k][ax] for k in common]
        gv = [g[k][ax] for k in common]
        if len(common) < 3 or len(set(rv)) < 2:
            out.append(None)
            continue
        if len(set(gv)) < 2:
            out.append(0.0)
            continue
        t = kendalltau(gv, rv, variant="b").statistic
        out.append(0.0 if (t is None or math.isnan(t)) else float(t))
    tx, ty = out
    tm = (tx + ty) / 2.0 if (tx is not None and ty is not None) else None
    return tx, ty, tm


__all__ = ["PITCH_LADDER", "verify", "draw", "measure", "g_nr", "centres", "needs_mirror", "mirror_schematic",
           "normalize", "agree", "tau_designer", "kendall_b"]
