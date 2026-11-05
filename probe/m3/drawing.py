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

import time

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
        def choose4(dev, info, rails, *args, **kwargs):
            if dev.kind in ("nmos", "pmos"):
                # Use the realizer's shape/role logic for horizontal switches too.
                # Replace, rather than duplicate, its incoming bulk_rule keyword.
                kwargs = dict(kwargs, bulk_rule="bulk4", body_source=False)
            return orig_choose(dev, info, rails, *args, **kwargs)
        RZ.choose_symbol = choose4
    try:
        yield
    finally:
        RZ._optimize_flips, RZ.choose_symbol = orig_flips, orig_choose


def verify(ctx, sch, mode="strict", *, execution_config=None):
    from n2s.drawio import read_drawio, to_drawio
    from n2s.extract import extract
    from n2s.graph import equivalent
    text = to_drawio(sch) if execution_config is None else to_drawio(sch, cfg=execution_config)
    if mode == "verified":
        from n2s.config import profile
        from n2s.pipeline import evaluate
        ev = evaluate(ctx.c, sch, cfg=profile("r3") if execution_config is None else execution_config)
        sch.meta["production_verdict"] = ev
        return bool(ev["verified"]), text
    ext, _ = extract(read_drawio(text))
    return bool(equivalent(ctx.c, ext, mode)), text


RUNG_TEES = len(PITCH_LADDER) + 3                     # round 7: rungs 7-10, the ladder with local rail glyphs
RUNG_RAIL_LABELS = 2 * len(PITCH_LADDER) + 3           # round 7: rungs 11-14, rail pins as labels, signals wired


def _rail_rungs(ctx, pl, labels, cfg, gate, route_kw, realize_kw, had_bus, record=None):
    """Round 7 (rails-fallback, comparator rule C): a placement whose pitch ladder fails is not handed to the all-label
    drawing while its signal nets can still be wired with the rails drawn differently. cfg.rail_tees: the ladder again
    with a local rail glyph per pin instead of row buses (Repr.rail_tees; rungs 7-10; a pitch whose ladder drawing had
    no bus is skipped - it would be the same drawing). cfg.rail_label_rungs: then rail pins as labels, the requested
    label set unchanged (rungs 11-14). cfg.rail_intent: only for a placement of an intent-compiled arrangement or one of
    its moves / labels (pl.arr_source 'intent_*', set by search.Evaluator) - the designer-convention proposals rule C is
    about (the HSC's official-like 'intent_merge'); control proposals keep the all-label fallback. Returns (sch, rung,
    True, text) for the first verified drawing, else None (also when the flags are off: draw() is then unchanged). Runs
    inside draw()'s rail context."""
    from n2s.realize import realize
    if getattr(cfg, "rail_intent", False) and not str(getattr(pl, "arr_source", "") or "").startswith("intent_"):
        return None
    tees = getattr(cfg, "rail_tees", False) and "cfg" in realize_kw and \
        getattr(realize_kw["cfg"].representation, "rail_bus", False)
    for mode in (("tees",) if tees else ()) + (("labels",) if getattr(cfg, "rail_label_rungs", False) else ()):
        kw = dict(realize_kw)
        if mode == "tees":
            kw["cfg"] = realize_kw["cfg"].replace(representation={"rail_tees": True})
        for k, pitch in enumerate(PITCH_LADDER):
            if route_kw.get("deadline") is not None and time.perf_counter() > route_kw["deadline"]:
                return None
            if mode == "tees" and not (k < len(had_bus) and had_bus[k]):
                continue
            sch = realize(ctx.c, pl, ctx.st, label_nets=set(labels), pitch=pitch, rail_labels=mode == "labels",
                          route_kw=route_kw, **kw)
            if getattr(cfg, "production", False):
                sch.meta.update(writer="object", profile="r3")
            ok, text = verify(ctx, sch, gate)
            rung = (RUNG_TEES if mode == "tees" else RUNG_RAIL_LABELS) + k
            if record is not None:
                record(sch, rung, pitch, mode == "labels", labels, ok, "wire_routing", "rail_" + mode)
            if ok:
                return sch, rung, True, text
    return None


def draw(ctx, pl, labels=frozenset(), cfg=None):
    """(sch, rung, verified, drawio_text). rung 0-3 = pitch ladder, 4 = every signal net as labels, 5 = also rail pins
    as labels; cfg.rung0 (M14 ablation) stops after rung 0; cfg.rrr_iters sets the negotiated RRR iterations.
    Round 7 (rails-fallback, `_rail_rungs`, flags off by default): rungs 7-10 = the ladder with a local rail glyph per
    pin (no row buses), 11-14 = rail pins as labels with the signal nets wired; both tried before rung 4."""
    from n2s.netlist import is_ground_r3 as is_ground, is_supply, rail_context
    from n2s.realize import realize
    from copy import deepcopy
    gate = getattr(cfg, "gate", "strict")
    requested = sorted(labels)
    attempts = []

    def record(sch, rung, pitch, rail_labels, passed_labels, ok, kind="wire_routing", repair=None):
        verdict = sch.meta.get("production_verdict", {})
        attempts.append({"attempt_index": len(attempts), "rung": rung, "pitch": list(pitch),
                         "rail_labels": bool(rail_labels), "verified": bool(ok),
                         "fallback_kind": kind, "repair_kind": repair,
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
                        fallback_kind=attempts[selected]["fallback_kind"] if ok else "no_verified_rung")
        return sch, rung, ok, text

    route_kw = {"rrr_iters": int(getattr(cfg, "rrr_iters", 4))}
    if getattr(cfg, "tree_heuristic", "bbox") != "bbox":
        route_kw["tree_heuristic"] = cfg.tree_heuristic
    realize_kw = {}
    ds_kw = None
    if getattr(cfg, "production", False):
        from n2s.config import profile
        ecfg = profile("r3").replace(containers="off")
        rep = {}
        if getattr(cfg, "label_port", "drop") != "drop":      # round 4: labelled port nets keep a port terminal
            rep["label_port"] = cfg.label_port
        if getattr(cfg, "port_bar", False):                   # round 4: port terminals stay off gate bars
            rep["port_bar"] = True
        if getattr(cfg, "rail_bus", False):                   # round 5: one supply / ground bus per row
            rep["rail_bus"] = True
            rep["lone_labels"] = True                         # round 5: lone pins named (see Repr.lone_labels)
        if getattr(cfg, "port_outward", False):               # round 5: port terminals point away from the axis
            rep["port_outward"] = True
        if getattr(cfg, "port_tap", False):                   # round 6: stacked outputs tapped mid-wire
            rep["port_tap"] = True
        if getattr(cfg, "body_source", False):                # round 6: bulk on its own source -> body-tied glyph
            rep["body_source"] = True
        if getattr(cfg, "port_axis", False):                  # round 7: port sides by the pins' own symmetry axis
            rep["port_axis"] = True
        if getattr(cfg, "rail_runs", False):                  # round 7: a rail bus only over a run free of other pins
            rep["rail_runs"] = True
        if getattr(cfg, "glyph_ports", False):                # round 7 (glyphio): ports driven by a gate glyph
            rep["glyph_ports"] = True
        if getattr(cfg, "gate_flip", False):                  # round 7 (logicloop / converge): gate glyph flips
            rep["gate_flip"] = True
        for k in ("size_text", "quiet_cards"):                # round 7 (generality): see n2s.config.Repr
            if getattr(cfg, k, False):
                rep[k] = True
        if getattr(cfg, "rail_prune", False):                 # round 7 (generality follow-up): unrouted rail glyphs
            rep["rail_prune"] = True                          # removed (n2s.config.Repr.rail_prune)
        if getattr(cfg, "glyphs", False):                     # round 5: gate / amplifier / switch glyphs
            rep["cell_glyphs"] = True
            rep["switches"] = True
        if rep:
            ecfg = ecfg.replace(representation=rep)
        realize_kw["cfg"] = ecfg
        # round 7 (generality, flag dsrail): a routed rung that fails is realized once more with Repr.ds_rail (a MOS
        # whose drain and source sit on one rail tied to ONE rail glyph) before the next rung. A repair, not a
        # convention: every drawing that verifies without the tie stays as it was (the ALIGN mixer's dummies)
        if getattr(cfg, "ds_rail", False) and has_ds_rail(ctx):
            ds_kw = {**realize_kw, "cfg": ecfg.replace(representation={**rep, "ds_rail": True})}
    # round 7 (generality): the search's own time budget also bounds an attempt in progress. Past ctx._draw_deadline
    # (set by the designer search: start + its time budget), the remaining routed rungs are skipped and the
    # all-label fallback is drawn: one large drawing whose rungs all fail to route (a 42-transistor switch array: ten
    # full routings) cannot run the job past its budget. No ALIGN job reaches the budget (slowest about half of it).
    deadline = getattr(ctx, "_draw_deadline", None)
    if deadline is not None:                    # and a rung in progress stops its rip-up rounds (n2s.route.route_all)
        route_kw["deadline"] = deadline

    def late():
        return deadline is not None and time.perf_counter() > deadline
    with rail_context(ctx.rm.supply, ctx.rm.ground), _patched(cfg):
        ladder = PITCH_LADDER[:1] if getattr(cfg, "rung0", False) else PITCH_LADDER
        sch = text = None
        had_bus = []                                          # round 7: which ladder drawings had a rail bus
        for k, pitch in enumerate(ladder):
            if k > 0 and late():
                break
            sch = realize(ctx.c, pl, ctx.st, label_nets=set(labels), pitch=pitch, route_kw=route_kw, **realize_kw)
            if getattr(cfg, "production", False):
                sch.meta.update(writer="object", profile="r3")
            ok, text = verify(ctx, sch, gate)
            record(sch, k, pitch, False, labels, ok)
            last_normal = len(attempts) - 1
            if ok:
                return finish(sch, k, True, text, len(attempts) - 1)
            had_bus.append(bool(sch.meta.get("rail_buses")))
            if ds_kw is not None and not late():
                sch_t = realize(ctx.c, pl, ctx.st, label_nets=set(labels), pitch=pitch, route_kw=route_kw, **ds_kw)
                sch_t.meta.update(writer="object", profile="r3")
                ok, text_t = verify(ctx, sch_t, gate)
                record(sch_t, k, pitch, False, labels, ok, "wire_routing", "ds_rail")
                if ok:
                    return finish(sch_t, k, True, text_t, len(attempts) - 1)
        if getattr(cfg, "rung0", False):
            return finish(sch, 0, False, text, last_normal)
        skipped = late()
        found = None if skipped else _rail_rungs(ctx, pl, labels, cfg, gate, route_kw, realize_kw, had_bus, record)
        if found is not None:                                                     # round 7 (rails-fallback)
            return finish(*found, len(attempts) - 1)
        all_nets = {n for n in ctx.c.nets() if not (is_ground(n) or is_supply(n))}
        last = (sch, text)
        for k, rl in enumerate((False, True)):
            sch2 = realize(ctx.c, pl, ctx.st, label_nets=all_nets, pitch=PITCH_LADDER[-1], rail_labels=rl,
                           route_kw=route_kw, **realize_kw)
            if getattr(cfg, "production", False):
                sch2.meta.update(writer="object", profile="r3")
            if skipped:
                sch2.meta["deadline_skip"] = True                  # round 7: routed rungs skipped past the budget
            ok, text2 = verify(ctx, sch2, gate)
            record(sch2, len(PITCH_LADDER) + k, PITCH_LADDER[-1], rl, all_nets, ok,
                   "all_signal_and_rail_labels" if rl else "all_signal_labels")
            if ok:
                return finish(sch2, len(PITCH_LADDER) + k, True, text2, len(attempts) - 1)
        return finish(last[0], len(PITCH_LADDER) + 2, False, last[1], last_normal)


def has_ds_rail(ctx) -> bool:
    """Round 7 (generality): the circuit has a MOS whose drain and source sit on one rail net of the role map (a dummy
    'M9 0 0 0 sub', a MOS decoupling capacitor d = s = b = vdd), the case Repr.ds_rail ties to one rail glyph."""
    rails = set(ctx.rm.supply) | set(ctx.rm.ground)
    return any(d.kind in ("nmos", "pmos") and d.pins.get("d") == d.pins.get("s") and d.pins.get("d") in rails
               for d in ctx.c.devices)


def g_nr(ctx, sch) -> int:
    """Glyphs on non-supply rail nets (rails of the RoleMap that are not ground/supply by name, e.g. DC bias
    sources drawn as R2 rails) drawn with >= 2 glyphs."""
    from collections import Counter

    from n2s.netlist import is_ground_by_name_r3 as is_ground_by_name, is_supply_by_name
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
    from n2s.netlist import is_ground_by_name_r3 as is_ground_by_name, is_supply_by_name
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
    if getattr(cfg, "float_rail", False):
        # round 7 (generality follow-up, flag floatrail): rail glyphs of the read-back drawing attached to no device pin
        # (n2s.metrics.floating_rail_glyphs); the designer key counts them as severe visual defects
        from n2s.metrics import floating_rail_glyphs
        out["float_rails"] = len(floating_rail_glyphs(sr, ctx.c))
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


def normalize(ctx, sch, direction, cfg=None, force=None, *, execution_config=None):
    """M16: mirror the routed drawing horizontally iff the mean x of the direction's seed devices exceeds that of its
    sinks; re-verified on the emitted file. Production also rejects any per-line
    visibility regression in the saved drawing. Returns (sch, text or None, mirrored, ok)."""
    from n2s.netlist import rail_context
    production = getattr(cfg, "production", False)
    from n2s.layout_contracts import required, observation_passes, ReferenceCandidateRejected
    parent_reference = None
    if required(ctx):
        from n2s.saved_layout_observer import observe_saved_reference
        from n2s.drawio import to_drawio
        parent_text = to_drawio(sch, **({"cfg": execution_config} if execution_config else {}))
        parent_reference = observe_saved_reference(ctx.reference_contract, parent_text)
        if not observation_passes(ctx.reference_contract, parent_text, parent_reference):
            raise ReferenceCandidateRejected("invalid_transform_parent", "normalize", ctx.reference_contract.hash, parent_reference)
    need = bool(force) if force is not None else (direction is not None and needs_mirror(centres(sch), direction))
    if not need:   # force (round 5): the mirror decision is given (intent port sides), the gates below are unchanged
        if production:
            sch.meta["direction_normalization_report"] = {"requested": False, "applied": False,
                                                         "reason": "not_required"}
        return sch, None, False, True
    s2 = mirror_schematic(sch)
    with rail_context(ctx.rm.supply, ctx.rm.ground):
        if execution_config is None:
            ok, text = verify(ctx, s2, getattr(cfg, "gate", "strict"))
        else:
            ok, text = verify(ctx, s2, getattr(cfg, "gate", "strict"), execution_config=execution_config)
    report = {"requested": True, "applied": False, "electrical_verified": bool(ok)}
    if production:
        from n2s.display import check_lines, scene_from_drawio, visual_diagnostics
        from n2s.drawio import to_drawio
        before_text = to_drawio(sch) if execution_config is None else to_drawio(sch, cfg=execution_config)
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
    if required(ctx):
        proposed = observe_saved_reference(ctx.reference_contract, text)
        if not observation_passes(ctx.reference_contract, text, proposed):
            report.update(reason="reference_postcondition_failed", parent_reference=parent_reference,
                          proposed_reference=proposed)
            sch.meta["direction_normalization_report"] = report
            return sch, None, False, False
    if production:
        report.update(applied=True, reason="accepted")
        s2.meta["direction_normalization_report"] = report
    return s2, text, True, True


def resolve_direction(ctx, sch, direction, cfg, *, conventions="r4", source="",
                      side_vote=0, directional_glyphs=False, execution_config=None, normalizer=None):
    """The existing delivered-direction decision, shared by selection and export.

    The caller owns copying and serialization. Legacy calls intentionally retain
    the original normalization signature and mutation behavior.
    """
    def apply(direction, force=None):
        call = normalize if normalizer is None else normalizer
        if execution_config is None:
            return call(ctx, sch, direction, cfg, force=force)
        return call(ctx, sch, direction, cfg, force=force, execution_config=execution_config)

    if conventions == "r5":
        if source == "template_cell" or directional_glyphs:
            sch.meta["direction_normalization_report"] = {
                "requested": False, "applied": False,
                "reason": "cell_template" if source == "template_cell" else "directional_glyphs"}
        elif side_vote != 0:
            return apply(None, force=side_vote > 0)
        elif cfg.direction:
            return apply(direction)
    elif cfg.direction:
        return apply(direction)
    return sch, None, False, True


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
