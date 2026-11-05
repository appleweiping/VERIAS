"""Round 4 / E4: designer-search arms on the fixed ALIGN twelve (formal_v4 inputs, R3b unique budget).

An arm is `<intent>[+flag...]`:
  intent  rules | <dir>          rules = n2s.intent.rule_intent; <dir> = folder of validated intent records
                                 (<dir>/<cid>.json, e.g. written by scripts/r4_llm_intent.py)
  flags   coax                   coaxial band composition (off by default: no DEV benefit, kept as an ablation)
          dropport               labelled port nets lose their port terminal (round-3 behaviour)
          noctrl                 no control proposals (intent proposals + shared refill only)
          noprop                 no intent proposals (objective only; intent label seeding rides on them, so it goes too)
          nolabels               intent label nets not seeded
          jsel                   select by the R3b (K, S) key instead of the designer objective
          skills                 executable designer conventions applied to the intent (n2s.intent.apply_skills)
          e:<flag>               engine-component ablation (E3): a probe.m3.config FLAGS entry, e.g. e:nosym
          r5                     round 5 (ALIGN review): every round-5 drawing convention (rail buses, ...)
          railbus                round 5: rail pins of one row joined by one bus with one glyph
          seriescols             round 6 (ablation, off): a lone device stacked over its only same-kind series partner
          noporttap              round 6: output pins between stacked devices hung off a pin, not tapped mid-wire
          bodysource             round 6: every bulk tied to its own source drawn with the body-tied 3-terminal glyph
          xcinner                round 7: a cross-coupled pair of an axis group drawn nearest the axis (latch innermost)
          facelock               round 7: a facing current mirror is never flipped apart by a later flip move
          portaxis               round 7: port sides judged against the pins' own symmetry axis; bias gate bars keep their pin
          splitstack             round 7: a split transistor (two same-gate MOS in series, nothing else on the node) is one stack
          refmirror              round 7: a current-mirror reference drawn in its outputs' row, left of them, facing (objective)
          pairsizes              round 7: mirror pairs by canonical sizes (own-name size parameters), partners across kinds on drain nodes
          loadmirror             round 7: two stages joined by a load current mirror get no above/below relation (side by side)
          flowmiss               round 7: objective term - the upper device of a private series stack is drawn above the lower
          axispair               round 7: objective - axis_excess counts every pair off the main axis of its group
          outnotrail             round 7: a port named as an output is never inferred as a rail by topology
          railaware              round 7: the leaf placement sees the role map's rails (a topology supply like vps), not names only
          endsfree               round 7: objective - a two-terminal passive pair mirrored with swapped ends counts as mirrored
          r7                     round 7: every accepted round-7 flag (R7_FLAGS); 'no<flag>' leaves one out
          bodyfinal              round 7: every MOS whose bulk is its own source drawn with the body-tied glyph, applied to the
                                 chosen placement after selection (redrawn, kept only if it verifies as soundly)
          labelfree              round 7: intent proposals' leaves: the intent's label nets (clocks, phases) carry no wire length
          halves                 round 7: intent proposals' leaves: mirror pairs keep their halves (equal-cost re-solve, band blocks)
          bridgeaxis             round 7: intent proposals' leaves: an unpaired device on two mirror-image nets sits on the axis
                                 (the three: an intent proposal drawn by these conventions falls back to today's leaves when its
                                 drawing does not verify on the pitch ladder with the intent's label nets drawn as labels)
          railrun                round 7: a rail bus only over a run of rail pins with no other net's pin between them
          railtee                round 7: before the all-label fallback, the ladder with a local rail glyph per pin
          raillab                round 7: then (before the all-label fallback) rail pins as labels, signals wired
          railintent             round 7: railtee / raillab only for intent-compiled arrangements and their moves
          aspectglyph            round 7 (R5): objective - the aspect term judges the composition (transistors at their leads,
                                 so a gate flip moves nothing; one column / row: glyph extent without wires)
          chainrows              round 7 (R2 prerequisite): the leaves get at least as many rows as the longest chain of
                                 vertical devices, two-terminal loads included
          replicas               round 7 (R2): parallel replica cells (a VGA's gain steps) drawn side by side, one axis each,
                                 tail chain under its axis (n2s.mirror_pairs.replica_cells / apply_replicas)
          invcolumn              round 7 (R4): an inverter-like column (probe.m3.place.inverter_columns) drawn about the line
                                 through its input and middle node: its halves in one column, a feedback element left of it
                                 between the halves (middle-node end towards the column), a parallel load right of it, the
                                 input pin on that line
          biastee                round 7 (R4 c): a bias-tee resistor of such a column (probe.m3.place.bias_tees) vertical,
                                 its bias pin above (gates above / both sides) or below it, at the drawing's edge
          stagerow               round 7 (rf R2): same-kind mirror pairs whose drains are the same two nodes drawn in one row
          splitlabels            round 7 (rf R6): a gate net no channel drives, on two non-partner MOS of the two halves, by labels
          quad                   round 7 (rf R4): a commutating quad (Gilbert core) drawn as two local pairs side by side, nested axes
          chains                 round 7 (rf R5): a supply-to-node chain of passives through private nodes is one straight column
          gatenet                round 7 (rf R7): a gate's coupling / bias passives join its stage; inert devices form a bottom block
          scladder               round 7: a switch / capacitor network without amplifier proposed as a ladder template
                                 (needs the output port off the rails: outnotrail)
          glyphio               round 7: inverter / NAND / NOR glyphs are gates in the recognizer (inputs read, output
                                 drives); ports driven by a glyph are outputs, their pin beyond the net on the output side
          logicloop              round 7: gate-only circuits - a latch with delay chains drawn with the chains between its
                                 gates pointing back, the latch halves mirror images (feedback inputs inner), feeders on a
                                 spine, gate supply pins as named stubs (n2s.logic_template.layout_loops)
          converge               round 7: two input paths converging on one output stage - output stage in the centre,
                                 the second path mirrored (right to left), gate glyphs facing their load (needs glyphio)
          dsrail                 round 7 (generality): a routed rung that fails is redrawn with every MOS whose drain and source sit on one rail
                                 (dummy, MOS capacitor) tied to one rail glyph, before the next rung (a repair: verified drawings unchanged)
          sizetext               round 7 (generality): a w / l written as a plain number (sky130 micrometres) shown as written
          quietcards             round 7 (generality): type-only .model cards (PDK polarity cards) carried by their devices, no card box;
                                 legend lines without keys read '<model> (<kind>)'
          latchside             round 7 (latch-side, comparator rule D): a stage holding a cross-coupled pair and fed by
                                 another stage only through mirror copies of its diode loads is drawn right of that
                                 stage on its own axis (not above it by the flow rule); rows stay aligned by flow level;
                                 the drawing that keeps it (and the side-out stage) beside the driver in one band is
                                 selected whenever it is as sound as the best one (as replica cells)
          sidesplit              round 7 (latch-side): a side-out stage (C28: its own input pair, right of its drivers)
                                 is joined to its driving stage by name - the nets between them are split nets, each
                                 block's piece wired and named once
          sevstep                round 7 (latch-side): selection - when every verified candidate has severe text
                                 defects, severe counts within one device text of the pool minimum tie (steps of one
                                 device text above it), so the designer cost decides between them
          bandfix                round 7 (telescopic R2): compile_intent's 'stack' gives tiers only to blocks in a vertical
                                 relation (a left_of-only bias block stays in the main band, not the top band); 'merge'
                                 keeps the above / below relations of blocks outside the merged axis groups (bands)
          branchcols             round 7 (telescopic R2 b): a coaxial band block that the intent puts above (below) a main-band
                                 block (stacked halves of one core) and whose pairs are in series with that block's pairs
                                 has each branch column over its series partner's column (one column per branch)
          branchrows             round 7 (telescopic R2 b, stage 2; with branchcols): such a block right above (below) its
                                 series partners when those cells are free (one stack from the rail to the tail)
          biaschain              round 7 (bias R6): a bias diode chain (diode-connected MOS of one kind in series from a
                                 rail) is a complete block, never merged into an amplifier stage
          biasnames              round 7 (bias R7 / telescopic R5): an in-netlist bias voltage (a bias stage's diode node
                                 that only gates other stages' non-mirror devices, or a bias stage's current feeding a
                                 diode generator elsewhere) is drawn as two wired pieces joined by name, one label each;
                                 a generator joined only by such names is drawn below the core
          biascopy               round 7 (telescopic R5): a current-mirror copy of a bias block's diode reference whose
                                 drain feeds a diode-connected generator in the core joins the bias block (m17 beside m16)
          rungs                  round 7 (rungs): a rung - a device or series chain of two-terminal devices / MOS channels
                                 joining two mirror-image nodes (switched degeneration R - switch - R, an equalising
                                 switch, a tank inductor, a varactor pair, a capacitor-bank cell; n2s.mirror_pairs.
                                 bridge_rungs) - drawn horizontally across the symmetry axis, centred on it, one rung per
                                 row at the height of the nodes it joins (probe.m3.place.place_rungs; horizontal glyphs)
          blockside              round 7 (rungs): the transistor core of a gate-block-beside proposal (n2s.logic_template.
                                 block_beside) is mirrored when that puts more of the intent's left / right ports on
                                 their side (side_mirror_vote on the core); such a drawing is never mirrored at the end
          railprune              round 7 (generality follow-up): a rail glyph the router could not join to its pins (the
                                 tie glyph of a D = S / all-rail device, a per-pin glyph) is removed; the pins' piece is
                                 named by a label like every failed piece (no glyph left unattached or on a label of its own)
          floatrail              round 7 (generality follow-up): selection - a rail glyph attached to no device pin (no wire,
                                 pin or bus, or only a label of its own; n2s.metrics.floating_rail_glyphs) counts as a severe
                                 visual defect weighted above any text defect count, so a candidate with one loses to
                                 every verified one without it
Each job writes <out>/<cid>__<arm-tag>__s<seed>/{row.json, candidates.json, cand_<idx>.drawio, selected.drawio}; the
selected candidate is cand_<selected_idx>; selected.drawio (round 5) is the delivered drawing after the final left/right
mirror decision (before round 5 that mirror was not saved and deliverables were exported from cand_<selected_idx>).

Candidate files retain historical geometry/scores. selected_normalized.drawio is the selected candidate after any
authorized direction mirror; selected.drawio also includes an accepted, bounded body-final glyph/reroute transform.
The row binds these actual artifacts; process-local schematic objects never enter JSON.

usage: python scripts/r4_run_designer.py --out RUN --arms rules,rules+nocoax [--ids ...] [--seeds 0,100] [--workers 6]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))

FV4 = ROOT / "results/round3b_final/formal_v4"


def tag_of(arm: str) -> str:
    return re.sub(r"[^A-Za-z0-9_+.-]", "_", arm.replace("/", "_").replace("\\", "_"))[-60:]


# round 7: the conventions and fixes accepted by the round-7 gate (refine-logs/round7/REVIEW_4.md); arm 'rules+r5+r7'
R7_FLAGS = ("facelock", "portaxis", "refmirror", "pairsizes", "loadmirror", "flowmiss", "axispair", "labelfree",
            "halves", "outnotrail", "railtee", "railintent", "railaware", "chainrows", "replicas", "invcolumn",
            "biastee", "aspectglyph", "stagerow", "quad", "chains", "splitlabels", "gatenet", "scladder", "glyphio",
            "logicloop", "converge", "dsrail", "sizetext", "quietcards", "latchside", "sidesplit", "sevstep",
            "bodyfinal", "biaschain", "bandfix", "biasnames", "biascopy", "branchcols", "branchrows", "rungs",
            "blockside", "railprune", "floatrail")


def build_arm(item: dict, arm: str = "rules+r5+r7", seed: int = 0, *,
              infer_undeclared_terminal_stage=False, single_ended_gain_stage=False,
              preserve_complete_gain_stage=False, compensation_bridge=False,
              compensation_row_mode="legacy_median", direction_frame="legacy_anticipated",
              execution_config=None, reference_layout_mode="legacy", source_binding=None):
    """Build the shared production context/config/intent, without loading a source or budget.

    The caller owns the audited Circuit in item['circuit']; this helper never reparses it.
    Returns (ctx, cfg, intent, search_options). Legacy 'rules' remains available.
    """
    from n2s.intent import apply_skills, rule_intent, validate
    from n2s.search import arrangement_context
    from probe.m3.designer_search import validate_direction_context
    validate_direction_context(item["circuit"], direction_frame, execution_config)
    if reference_layout_mode not in ("legacy", "external_core_left"):
        raise ValueError("unknown reference_layout_mode")
    if reference_layout_mode != "legacy":
        from n2s.layout_contracts import ReferenceSourceBinding
        if (direction_frame != "resolved_actual" or not isinstance(source_binding, ReferenceSourceBinding)
                or arm.split("+", 1)[0] != "rules" or "r5" not in arm.split("+")):
            raise ValueError("reference layout requires bound source, R5 rules and resolved_actual R3")
    if compensation_row_mode not in ("legacy_median", "gain_drain_side"):
        raise ValueError("unknown compensation_row_mode")
    if compensation_row_mode != "legacy_median" and not compensation_bridge:
        raise ValueError("gain_drain_side requires explicit compensation_bridge")
    item = dict(item)
    cid = item["id"]
    src, *flags = arm.split("+")
    if "r7" in flags:
        flags += [f for f in R7_FLAGS if f not in flags and "no" + f not in flags]
    if preserve_complete_gain_stage:
        item["preserve_complete_gain_stage"] = True
        item["single_ended_gain_stage"] = bool(single_ended_gain_stage and src == "rules" and "r5" in flags)
    if "r5" in flags and "notoposupply" not in flags:   # review 2: supplies that no name declares (vps)
        from n2s.intent import topology_supplies
        item["declared_supply"] = topology_supplies(item["circuit"])
    if "outnotrail" in flags:               # round 7: an output port is never inferred as a rail
        item["out_not_rail"] = True
    if "chains" in flags:                   # round 7 (rf R5): supply-to-node passive chains as straight columns
        item["passive_chains"] = True
    if "gatenet" in flags:                  # round 7 (rf R7): gate networks with their stage, inert devices apart
        item["gate_nets"] = True
    if "glyphio" in flags:                  # round 7: gate glyphs read their inputs, drive their output
        item["glyph_io"] = True
    if "biaschain" in flags:                # round 7 (bias R6): bias diode chains are complete blocks
        item["bias_chains"] = True
    if "biascopy" in flags:                 # round 7 (telescopic R5): a bias mirror's copy feeding a core
        item["bias_copies"] = True          # diode generator joins the bias block
    eflags = [f[2:] for f in flags if f.startswith("e:")]
    if eflags:  # E3 engine-component ablation: arrangement_context's config plus one probe flag per component,
        from probe.m3.config import ProbeConfig, with_flags  # applied before the context is built
        from probe.m3.context import build_ctx
        ctx = build_ctx(item, with_flags(ProbeConfig(seed_block=seed, gate="verified", production=True,
                                                     llm_pairs="on"), eflags))
    else:
        ctx = arrangement_context(item, seed_block=seed)
    ctx._r7_glyphio = "glyphio" in flags    # round 7: glyph outputs drive (intent port roles)
    ctx._r7_logicloop = "logicloop" in flags   # round 7: latch-with-delay-chains logic diagram (template)
    ctx._r7_converge = "converge" in flags     # round 7: converging input paths (intent, compile, orient)
    ctx._r7_bandfix = "bandfix" in flags       # round 7 (telescopic R2): compile_intent's bands (stack, merge)
    ctx._r7_biasnames = "biasnames" in flags   # round 7 (bias R7): bias voltages joined by name (intent)
    if "r5" in flags:                      # round 5: mirror pairs the recognizer missed (n2s.mirror_pairs)
        from n2s.mirror_pairs import add_to_context
        ctx._r5_roles = rule_intent(ctx, "r5").port_roles
        ctx._r7_pairs = "pairsizes" in flags   # round 7: canonical sizes, cross-kind drain-node partners
        ctx._r7_loadmirror = "loadmirror" in flags   # round 7: load-mirror-linked stages not stacked
        ctx._r7_latchside = "latchside" in flags     # round 7 (latch-side): mirror-fed latch right, own axis
        ctx._r7_sidesplit = "sidesplit" in flags     # round 7 (latch-side): side-out stage joined by name
        add_to_context(ctx)
    if "chainrows" in flags:                # round 7 (R2 prerequisite): rows for the longest vertical chain
        from probe.m3.context import vertical_chain_rows
        ctx.R = vertical_chain_rows(ctx)
    if "replicas" in flags:                 # round 7 (R2): parallel replica cells side by side, one axis each
        from n2s.mirror_pairs import apply_replicas, replica_cells
        ctx._r7_replica_report = apply_replicas(ctx, replica_cells(ctx))
    tees = {}
    if "biastee" in flags:                  # round 7 (R4 c): bias-tee resistors vertical, bias pin at the edge
        from probe.m3.place import apply_bias_tees
        tees = apply_bias_tees(ctx)
    if "rungs" in flags:                    # round 7 (rungs): rungs across the halves, a row of their own each
        from n2s.mirror_pairs import apply_rungs, bridge_rungs
        ctx._r7_rung_report = apply_rungs(ctx, bridge_rungs(ctx))
    if src == "rules":
        it = rule_intent(ctx, "r5" if "r5" in flags else "r4",
                         infer_undeclared_terminal_stage=infer_undeclared_terminal_stage,
                         single_ended_gain_stage=single_ended_gain_stage)
        if reference_layout_mode != "legacy":
            from n2s.layout_contracts import capture_rule_reference_origins
            reference_origins = capture_rule_reference_origins(ctx, it)
        if "r5" in flags and "nounify" not in flags:   # review 2: one axis per differential signal path
            from n2s.mirror_pairs import unify_axis_groups
            unify_axis_groups(ctx, it.axis_groups)
    else:
        rec = json.loads((Path(src) / f"{cid}.json").read_text(encoding="utf-8"))
        if rec.get("status", "ok") != "ok" or "raw" not in rec:
            raise RuntimeError(f"intent record unusable: {rec.get('status')} {rec.get('error', '')}")
        it = validate(rec["raw"], ctx.c, source=rec.get("source", "llm"))
    if "bridgeaxis" in flags:               # round 7 (cmp-place E): bridges across the halves on the axis
        from n2s.mirror_pairs import axis_bridges
        ctx._r7_bridges = axis_bridges(ctx)
    if "skills" in flags:
        it = apply_skills(it, ctx.c)
    if "refmirror" in flags:                # round 7: current-mirror references (candidate convention)
        from n2s.intent import reference_mirrors
        it.references = reference_mirrors(ctx.c, set(ctx.rm.supply) | set(ctx.rm.ground))
    if "flowmiss" in flags:                 # round 7: private series stacks drawn top-down (objective)
        from n2s.intent import series_stacks
        it.stacks = series_stacks(ctx)
    if "axispair" in flags:                 # round 7: axis excess counted per pair (objective)
        it.axis_per_pair = True
    if "endsfree" in flags:                 # round 7: a passive pair mirrored with swapped ends is mirrored
        it.ends_free = True
    if "aspectglyph" in flags:              # round 7 (R5): aspect of the composition, not of flips / wires
        it.aspect_glyph = True
    for _, (where, bias) in sorted(tees.items()):   # round 7 (R4 c): the bias pin's intended side
        it.port_sides[bias] = where
    if "splitlabels" in flags:              # round 7 (rf R6): cross-half gate nets drawn by labels
        from n2s.intent import cross_half_gate_nets
        split = [n for n in cross_half_gate_nets(ctx) if n not in it.label_nets]
        if split:
            it.label_nets = sorted(set(it.label_nets) | set(split))
            it.repairs.append("r7: cross-half gate nets by labels: " + ", ".join(split))
    if "quad" in flags and "r5" in flags:   # round 7 (rf R4): commutating quads nested (after unify_axis_groups;
        from n2s.mirror_pairs import nest_quads   # after the split labels, whose partners are the recognizer's)
        nest_quads(ctx, it)
    # port_bar (2026-10-19, mentor): port terminals stay off gate bars; 'noportbar' reproduces the frozen r4_final run
    r5 = "r5" in flags                      # round 5 (ALIGN review): every round-5 drawing convention on
    # review 2: stacked differential stages share ONE symmetry axis (official drawings) -> coaxial on with r5
    cfg = replace(ctx.cfg, coaxial=("coax" in flags) or (r5 and "nocoax" not in flags),
                  label_port="drop" if "dropport" in flags else "keep",
                  port_bar="noportbar" not in flags, rail_bus=r5 or "railbus" in flags,
                  port_outward=r5 or "portout" in flags, inv_cols=r5 or "invcols" in flags,
                  glyphs=r5 or "glyphs" in flags, mirror_face=r5 or "mirrorface" in flags,
                  series_cols="seriescols" in flags,      # round 6: tried, not kept (gate: HSC -0.04 x2)
                  xc_inner="xcinner" in flags,            # round 7: candidate convention (gate pending)
                  face_lock="facelock" in flags,          # round 7: candidate convention (gate pending)
                  port_axis="portaxis" in flags,          # round 7: candidate convention (gate pending)
                  glyph_ports="glyphio" in flags,         # round 7: candidate convention (gate pending)
                  gate_flip="logicloop" in flags or "converge" in flags,   # round 7: candidate convention
                  split_stack="splitstack" in flags,      # round 7: candidate convention (gate pending)
                  rail_aware="railaware" in flags,        # round 7: candidate fix (gate pending)
                  label_free="labelfree" in flags,        # round 7 (cmp-place A): candidate convention
                  keep_halves="halves" in flags,          # round 7 (cmp-place B): candidate convention
                  bridge_axis="bridgeaxis" in flags,      # round 7 (cmp-place E): candidate convention
                  inv_column="invcolumn" in flags,        # round 7 (R4): candidate convention (gate pending)
                  bias_tee="biastee" in flags,            # round 7 (R4 c): candidate convention (gate pending)
                  stage_row="stagerow" in flags,          # round 7 (rf R2): candidate convention (gate pending)
                  quad="quad" in flags,                   # round 7 (rf R4): candidate convention (gate pending)
                  sc_ladder="scladder" in flags,          # round 7: ladder template (rule D b; gate pending)
                  ds_rail="dsrail" in flags,              # round 7 (generality): D = S rail tie as a rung repair
                  size_text="sizetext" in flags,          # round 7 (generality): plain-number w / l as written
                  quiet_cards="quietcards" in flags,      # round 7 (generality): no box for type-only cards
                  rungs="rungs" in flags,                 # round 7 (rungs): candidate convention (gate pending)
                  block_side="blockside" in flags,        # round 7 (rungs): candidate convention (gate pending)
                  port_tap=(r5 and "noporttap" not in flags) or "porttap" in flags,
                  body_source="bodysource" in flags,       # round 6: candidate convention (gate pending)
                  body_final="bodyfinal" in flags)         # round 7: body-tied glyph on the chosen placement
    # round 7 (rails-fallback): rail buses cut at other nets' pins; rail-drawing rungs before the all-label fallback
    cfg = replace(cfg, rail_runs="railrun" in flags, rail_tees="railtee" in flags,
                  rail_label_rungs="raillab" in flags, rail_intent="railintent" in flags)
    if "sevstep" in flags:                  # round 7 (latch-side): severe text counts in steps of one device text
        cfg = replace(cfg, severe_steps=True)
    if "sidesplit" in flags:                # round 7 (latch-side): a side-out stage joined to its driver by name
        cfg = replace(cfg, side_split=True)
    # round 7 (bias package): bias voltages drawn as two named pieces; stacked band branches over their partners
    cfg = replace(cfg, bias_names="biasnames" in flags, branch_cols="branchcols" in flags,
                  branch_rows="branchrows" in flags)
    if "railprune" in flags:                # round 7 (generality follow-up): unrouted rail glyphs removed
        cfg = replace(cfg, rail_prune=True)
    if "floatrail" in flags:                # round 7 (generality follow-up): a floating rail glyph makes a candidate lose
        cfg = replace(cfg, float_rail=True)

    options = {"control_proposals": "noctrl" not in flags, "intent_proposals": "noprop" not in flags,
               "intent_labels": "nolabels" not in flags,
               "selection": "j" if "jsel" in flags else "review_wired" if "review_wired" in flags else "designer",
               "conventions": "r5" if "r5" in flags else "r4"}
    if direction_frame == "resolved_actual":
        validate_direction_context(ctx.c, direction_frame, execution_config, cfg)
        options.update(direction_frame=direction_frame, execution_config=execution_config)
    if compensation_bridge:
        ctx._r7_compensation_bridge_enabled = True
        if compensation_row_mode != "legacy_median":
            if not cfg.production or cfg.gate != "verified":
                raise ValueError("gain_drain_side requires explicit canonical R3 production")
            ctx._r7_compensation_row_mode = compensation_row_mode
    if reference_layout_mode != "legacy":
        from n2s.layout_contracts import derive_reference_contract, reference_intent
        contract = derive_reference_contract(ctx, it, source_binding, reference_layout_mode,
                                             convention_origins=reference_origins)
        it, binding = reference_intent(contract, it, ctx)
        ctx.reference_contract, ctx.reference_intent_binding = contract, binding
        ctx.reference_search_intent = it
    return ctx, cfg, it, options


def write_reference_failure(exc, directory):
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=True)
    evidence = exc.evidence
    (directory / "attempts.json").write_text(json.dumps(evidence["attempts"], indent=2))
    (directory / "generation_failure.json").write_text(json.dumps(evidence, indent=2))
    for idx, texts in evidence["diagnostics"].items():
        for frame, text in texts.items():
            (directory / f"attempt_{idx}.{frame}.drawio").write_text(text)


def persist_selection(row: dict, directory: Path):
    """Save candidate, normalized snapshot and actual final objects; remove process-local fields.

    Candidate bytes/scores remain untouched. Returns the JSON-ready row and candidate records.
    """
    from n2s.drawio import to_drawio
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    pool = row.pop("_pool")
    if getattr(getattr(pool, "ctx", None), "reference_contract", None) is not None:
        (directory / "attempts.json").write_text(json.dumps(pool.attempts, indent=2))
        for idx, texts in pool.reference_diagnostics.items():
            for frame, text in texts.items():
                (directory / f"attempt_{idx}.{frame}.drawio").write_text(text)
    normalized = row.pop("_normalized_sch")
    selected = row.pop("_sch")
    if row.pop("_final_sch", selected) is not selected:
        raise ValueError("Process-local final schematic aliases disagree")
    resolved = row.get("direction_frame") == "resolved_actual"
    writer_kw = {"cfg": pool.execution_config} if resolved else {}
    normalized_text = to_drawio(normalized, **writer_kw)
    final_text = to_drawio(selected, **writer_kw)
    if resolved:
        if hashlib.sha256(normalized_text.encode()).hexdigest() != row["selection_artifact_sha256"]:
            raise ValueError("selected normalized bytes differ from the accepted scoring view")
        if hashlib.sha256(final_text.encode()).hexdigest() != row["final_artifact_sha256"]:
            raise ValueError("final saved bytes differ from final artifact scoring view")
        raw_selected = to_drawio(next(c for c in pool.cands if c.idx == row["selected_idx"]).ev.sch, **writer_kw)
        if hashlib.sha256(raw_selected.encode()).hexdigest() != row["raw_candidate_sha256"]:
            raise ValueError("raw selected candidate changed after accepted-view selection")
    (directory / "selected_normalized.drawio").write_text(normalized_text, encoding="utf-8")
    (directory / "selected.drawio").write_text(final_text, encoding="utf-8")
    from n2s.layout_contracts import required, observation_passes, ReferenceCandidateRejected
    if required(getattr(pool, "ctx", None)):
        from n2s.saved_layout_observer import observe_saved_reference
        persisted = (directory / "selected.drawio").read_text()
        observed = observe_saved_reference(pool.ctx.reference_contract, persisted)
        row["reference_layout_saved"] = observed
        (directory / "reference_layout_saved.json").write_text(json.dumps(observed, indent=2))
        if not observation_passes(pool.ctx.reference_contract, persisted, observed):
            raise ReferenceCandidateRejected("persisted_reference_failed", "persisted", pool.ctx.reference_contract.hash, observed)
    row["selected_artifact"] = {"file": "selected.drawio", "candidate_idx": row["selected_idx"],
                                "candidate_file": f"cand_{row['selected_idx']:03d}.drawio",
                                "direction_mirrored": row["dir_mirrored"],
                                "normalized_file": "selected_normalized.drawio",
                                "normalized_sha256": hashlib.sha256(normalized_text.encode()).hexdigest()}
    if resolved:
        row["selected_artifact"].update(direction_frame="resolved_actual",
                                        final_sha256=hashlib.sha256(final_text.encode()).hexdigest(),
                                        DCO_artifact_sha256=row["DCO_artifact_sha256"])
    cands = []
    for c in pool.cands:
        text = to_drawio(c.ev.sch, **writer_kw)
        (directory / f"cand_{c.idx:03d}.drawio").write_text(text, encoding="utf-8")
        m = {k: v for k, v in c.m.items() if isinstance(v, (int, float, str, bool, type(None), list, dict))}
        metrics = pool.metrics(c) if resolved else c.m
        dco = pool.dco(c) if metrics.get("verified") else None
        bridge = getattr(getattr(c.ev, "pl", None), "compensation_bridge_report", None)
        if bridge is not None and c.idx == row["selected_idx"]:
            row["compensation_bridge"] = bridge
            row["selected_placement"] = {
                "hash": c.ev.ph, "row": dict(c.ev.pl.row), "col": dict(c.ev.pl.col),
                "flipH": dict(c.ev.pl.flipH), "flipV": dict(c.ev.pl.flipV),
                "rung_dirs": dict(getattr(c.ev.pl, "rung_dirs", None) or {}),
                "geom": dict(c.ev.geom), "block_of": dict(c.ev.block_of)}
            if bridge.get("applied") and bridge.get("row_mode") == "gain_drain_side":
                from n2s.drawio import read_drawio
                from probe.m3.place import compensation_drain_side_actual
                actual = read_drawio((directory / "selected.drawio").read_text(), scene=True)
                row["compensation_drain_side_actual"] = compensation_drain_side_actual(actual, bridge)
        cands.append({"idx": c.idx, "source": c.source, "stage": c.stage, "parent": c.parent,
                      "labels": sorted(c.labels), "sha256": hashlib.sha256(text.encode()).hexdigest(),
                      "DCO": dco, **m, **({"compensation_bridge": bridge} if bridge is not None else {})})
        if resolved:
            view = pool.accepted_view(c)
            accepted_file = None
            if not view.error:
                accepted_file = f"cand_{c.idx:03d}.accepted.drawio"
                (directory / accepted_file).write_text(view.text, encoding="utf-8")
            cands[-1].update(direction_frame="resolved_actual", DCO_frame="selection_accepted",
                             DCO_artifact_sha256=view.sha256, accepted_metrics=view.metrics,
                             accepted_direction=view.decision, raw_sha256=view.raw_sha256,
                             accepted_file=accepted_file)
    if resolved:
        row["direction_resolution"] = dict(pool.direction_stats)
    for key, field in (("r7_replicas", "_r7_replica_report"), ("r7_rungs", "_r7_rung_report"),
                       ("undeclared_terminal_stage", "_r7_terminal_stage_report"),
                       ("single_ended_gain_stage", "_r7_gain_stage_report"),
                       ("complete_gain_stage", "_r7_complete_gain_stage_report")):
        if getattr(pool, "ctx", None) is not None and getattr(pool.ctx, field, None):
            row[key] = getattr(pool.ctx, field)
    keep = {k: v for k, v in row.items() if not k.startswith("_") and
            isinstance(v, (int, float, str, bool, type(None), list, dict))}
    (directory / "candidates.json").write_text(json.dumps(cands, indent=1, default=repr), encoding="utf-8")
    return keep, cands


def job(cid: str, arm: str, seed: int, out: str, inputs: str = "", direction_frame="legacy_anticipated",
        execution_config=None, reference_layout_mode="legacy") -> dict:
    from probe.m3.designer_search import run_designer_method
    from n2s.layout_contracts import NoReferenceAdmissibleCandidate
    from probe.m3.unique_search import UniqueBudget
    from run_align_deepseek import load_item
    t0 = time.perf_counter()
    d = Path(out) / f"{cid}__{tag_of(arm)}__s{seed}"
    d.mkdir(parents=True, exist_ok=True)
    try:
        source_path = Path(inputs or FV4 / "inputs") / (cid.removeprefix("al_") + ".sp")
        item = load_item(source_path)
        source_binding = None
        if reference_layout_mode != "legacy":
            from n2s.layout_contracts import bind_reference_source
            source_binding = bind_reference_source(item["circuit"], source_path.read_text(), str(source_path))
        ctx, cfg, it, options = build_arm(item, arm, seed, direction_frame=direction_frame,
                                        execution_config=execution_config, reference_layout_mode=reference_layout_mode,
                                        source_binding=source_binding)
        man = json.loads((FV4 / "manifest.json").read_text(encoding="utf-8"))
        row = run_designer_method(ctx, cfg, it, budget=UniqueBudget(**man["budget"]), tag=tag_of(arm), **options)
        if source_binding is not None and bind_reference_source(item["circuit"], source_path.read_text(), str(source_path)) != source_binding:
            raise ValueError("reference source bytes changed during search")
        keep, cands = persist_selection(row, d)
        keep.update(arm=arm, cid=cid, seed=seed, wall_job=round(time.perf_counter() - t0, 2), intent=json.loads(it.to_json()))
        if getattr(ctx, "_r7_replica_report", None):     # round 7 (R2): the replica cells found (record only)
            keep["r7_replicas"] = ctx._r7_replica_report
        if getattr(ctx, "_r7_rung_report", None):        # round 7 (rungs): the rungs found (record only)
            keep["r7_rungs"] = ctx._r7_rung_report
        (d / "candidates.json").write_text(json.dumps(cands, indent=1, default=repr), encoding="utf-8")
        (d / "row.json").write_text(json.dumps(keep, indent=1, default=repr), encoding="utf-8")
        return {"cid": cid, "arm": arm, "seed": seed, "ok": True, "n": len(cands), "selected": row.get("selected_idx"),
                "J": row.get("J"), "DCO": (row.get("DCO") or {}).get("DCO"), "wall": keep["wall_job"]}
    except NoReferenceAdmissibleCandidate as e:
        write_reference_failure(e, d)
        return {"cid":cid, "arm":arm, "seed":seed, "ok":False, "error":str(e),
                "generation_failure":"generation_failure.json"}
    except Exception as e:  # noqa: BLE001 - recorded, never hidden
        (d / "error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        return {"cid": cid, "arm": arm, "seed": seed, "ok": False, "error": f"{type(e).__name__}: {e}"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--arms", required=True)
    ap.add_argument("--ids", default="")
    ap.add_argument("--seeds", default="0,100")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--inputs", default="", help="alternative input decks (e.g. anonymized copies)")
    ap.add_argument("--direction-frame", choices=("legacy_anticipated", "resolved_actual"),
                    default="legacy_anticipated")
    ap.add_argument("--execution-profile", choices=("r2", "r3"), default=None)
    ap.add_argument("--reference-layout-mode", choices=("legacy", "external_core_left"), default="legacy")
    a = ap.parse_args()
    if a.direction_frame == "resolved_actual" and a.execution_profile != "r3":
        ap.error("resolved_actual requires explicit --execution-profile r3")
    from n2s.config import profile
    execution_config = profile(a.execution_profile) if a.execution_profile is not None else None
    man = json.loads((FV4 / "manifest.json").read_text(encoding="utf-8"))
    ids = [e["id"] for e in man["items"]]
    if a.ids:
        want = ["al_" + s.removeprefix("al_") for s in a.ids.split(",")]
        # with --inputs, circuits outside the fixed twelve are allowed (e.g. extra ALIGN-public examples)
        ids = want if a.inputs else [i for i in ids if i in set(want)]
    jobs = [(cid, arm, int(s)) for cid in ids for arm in a.arms.split(",") for s in a.seeds.split(",")]
    Path(a.out).mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(job, cid, arm, s, a.out, a.inputs, a.direction_frame, execution_config, a.reference_layout_mode)
                for cid, arm, s in jobs]
        for f in as_completed(futs):
            r = f.result()
            with open(Path(a.out) / "jobs.jsonl", "a", encoding="utf-8") as fh:
                fh.write(json.dumps(r) + "\n")
            print(json.dumps(r), flush=True)


if __name__ == "__main__":
    main()
