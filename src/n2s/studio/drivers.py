"""Drivers of the studio (round 7): who calls the workbench tools, and how a version is selected.

All drivers use the same Workbench (n2s.studio.tools), the same prompts (n2s.studio.prompts), the same gate and the
same selection, so arms differ only in who decides:

  run_fixed(session, client, arm, budget)       the framework calls the model at fixed steps
      rules         the engine's defaults (empty plan)                                    no model
      prior         the learned prior's proposal                                         no model
      prior_bon[k]  k candidates from the proposal, best by the selection score            no model
                    (candidate 0 = the proposal; with a prior that predicts pairs, candidates 1.. are plans SAMPLED
                    from it (sample_plan: one relation class per pair and axis drawn by the prior's probabilities),
                    because CP-SAT solved to optimality ignores the seed; without one, seeds, and once a seed
                    repeats an earlier drawing, jittered relation weights; every candidate's seed, how it was made,
                    sha and duplicate status is recorded, and every run record has n_distinct, the number of distinct
                    drawings). k > budget.max_actions is refused (never capped silently).
      llm_plan      prior + one model call returning plan edits (as plan operations)
      llm_loop      llm_plan + up to 2 look -> fix rounds (picture + findings -> operations)
      random_edits  control: prior + the same number of random plan edits as llm_plan (n_edits)
      exemplar_copy candidate C alone (below) when its gate passes and it is deliverable, else the rules engine
                    (empty plan): the LLM-free share of the draft arms' C                          no model
      draft arms    (LLM_DESIGN.md section 6: draft -> realise -> look -> fix)
        draft_only       the model writes the whole .sch (the direct baseline's mechanics, n2s.baselines.llm_direct7,
                         plus the engineer's context: house rules, brief, the prior's decisions as hints, k exemplars),
                         repaired up to 2 times with the gate's feedback and the picture; candidate A = the last
                         deliverable draft version
        draft_plan_only  candidate B: the draft's layout intent (draft.plan_from_drawing of the best readable draft
                         version, sanitised) realised exactly by the engine (draw_plan, actor llm); then the mirror
                         post-pass B' (LLM_SPEC R2; mirror_candidate, no model call): B's plan with the gate side set
                         per pair of side-by-side same-kind transistors whose facing breaks the mirror rule
                         (arrangecheck.sym_neighbours on B's drawing), drawn as a child of B; B' replaces B when it is
                         deliverable (MIRROR_POLICY; the unmirrored B stays recorded as B_unmirrored and is
                         never selected, not even by the loop arms' final selection)
        llm_draft        A or B, whichever deliverable one the selection score prefers
        candidate C      (llm_draft, llm_draft_loop, draft_random_fix; LLM_SPEC R1; exemplar_candidate): when the
                         top dev exemplar (n2s.topo_sim.exemplars: the query's family and near duplicates excluded)
                         has sim >= 0.6 and the device match covers >= 0.5 of the circuit, the exemplar's official
                         drawing read as a pinned plan, re-keyed to this circuit (n2s.transfer), unmatched devices
                         filled in by pinned placement, drawn after A and B, without a model call. Both C policies
                         (C_POLICIES) are recorded in 'selection_c': prefer_c (C when it exists and is deliverable,
                         else the A / B choice) and learned (the selection score over A, B, C; the arms' own policy,
                         C_POLICY, since the r7-llm review: with the exemplar in the draft request, prefer_c lost to
                         llm_draft on the probe30 pilot drafts, DEV_LOG R1 (b)).
                         llm_draft still delivers the A / B choice; its derived arms llm_draft+C (prefer_c) and
                         llm_draft+C_learned (learned) deliver C's policies from the same run
        llm_draft_loop   llm_draft + C (the arm's C policy) + up to 2 look -> fix rounds as llm_loop on that choice,
                         then selection over every deliverable version (-copyprefer with C deliverable: over C's
                         lineage); its record carries the arms' versions and costs at their checkpoints ('derived':
                         draft_only, draft_plan_only, llm_draft, llm_draft+C, llm_draft+C_learned), identical to what
                         the standalone arms give for the same draft reply
        draft_random_fix control of llm_draft_loop's look -> fix: the same draft and A / B choice (the replay cache
                         gives the same draft reply), then RANDOM operations that can act on the same base (random_fix:
                         editor operations on a draft, no soft relations on a pinned plan) until n_edits are APPLIED
                         (the harness matches n_edits to the operations llm_draft_loop's look -> fix applied on the
                         pair, n_look_ops_applied), then the same final selection
        knobs (arm-name suffixes, e.g. llm_draft_loop-noprior-norules): -noprior (no learned prior at all: no hints,
        no prior term in any selection) -norules -nobrief -noex (no exemplars; default k=3) -norealise (no
        candidate B, no plan attached to the draft, look -> fix with editor operations only, so the engine never
        re-realises the draft) -nosel (no K4' guard: B if deliverable else A; the loop delivers its last kept
        version) -learnsel (the learned selection score and its open loop from the score's pick, as at 83eefe70)
        -openloop (K3' without acceptance: every look -> fix round is kept; the wiring section stays) -lpfirst
        (candidate B without the K2 fix: the draft's label nets roll back to wires where a label does not fit)
        -norepair (no repair round) -nocopy (no candidate C: the arms as before R1) -copyprefer (the loop arms
        choose by the prefer_c policy instead of the learned one) -nomirror (no B': candidate B as before R2)
        -nocheck (no arrangement checks in the draft repair or the look -> fix request: both as before R3; the
        selection score keeps its arrangement terms) -briefv1 (the version-1 analysis brief, n2s.studio.brief.brief,
        instead of the default version 2, n2s.studio.brief2: LLM_SPEC R5) -hintsv1 (the version-1 prior hints,
        draft_hints: every decision kind, up to HINT_LINES, under DRAFT_HINTS_V1, instead of the default
        confident_hints: relations with p >= HINT_MIN_CONF only) -exv1 (the version-1 exemplar section: k grids at
        any similarity under DRAFT_EXEMPLARS, instead of the default exemplar_section: similarity >= EX_MIN_SIM
        only, the top one transferred onto this circuit's devices); the record's 'config' says what each one
        changed.
        Arrangement checks (LLM_SPEC R3; n2s.studio.arrangecheck.findings, reference-free): a draft that reaches
        more than half of its wireable devices only through labels is sent back with that finding while a repair
        round is left (as LLM-direct, n2s.baselines.llm_direct7.run); each look -> fix request lists the version's
        findings (label-only devices, mirror pairs, conflicts with the hold-out prior's confident relations, strip)
        with operations that can act on it (look_arrangement), and records how many of its operations were applied
        (n_look_ops_applied: the count draft_random_fix matches with operations that can act on its base).
        -norealise keeps C (C is the engine drawing an exemplar, not a re-realisation of the draft). A draft plan
        that places fewer than B_MIN_COVERAGE of the circuit's devices gives no candidate B (draft.coverage says why).
      (oracle is evaluation-only and run by the harness, never here)
  run_agent_api(session, client, budget)        a model with native tool calling drives the tools itself
  run_agent_claude_code(deck, out, budget, profile)
                                                Claude Code (`claude -p`) drives the tools of the MCP server
                                                (n2s.studio.mcp_server) through n2s.model's ClaudeCodeClient

Model replies of the fixed driver are JSON objects parsed strictly: exact keys, known operations, arguments valid
against the operation schemas. An unusable reply gets one retry with the problems listed; a second failure falls
back to the proposal (no edits) and is recorded in the run record ("fallbacks").

Model-call budget (EXPERIMENT_PROTOCOL.md): at most MAX_MODEL_CALLS = 5 answered calls per pair (draft 1 + at most 2
repairs + at most 2 look -> fix rounds); a format retry counts against it (a look round's retry is only made while
calls are left, and a round is skipped when none is). Infrastructure failures (CLI timeout, usage limit, overload:
any provider error except a reply without the JSON object) are not the model's: the same request is retried with
backoff (INFRA_RETRIES, INFRA_BACKOFF_S; the replay cache never stores a failure), never answered with a repair or
format-retry message, and when every retry fails the record carries 'infra_error' (the harness re-runs such pairs
on --resume and analyze7 lists them apart, never as method failures). The fixed driver's requests name paths
relative to the job directory and no wall-clock figures (Workbench.stable_text), so no out-root, split or arm name
reaches the model and identical requests of different arms share the replay cache.

Selection (reference-free; every version's score is recorded in <out>/selection.jsonl):
  score = drawcheck penalty (-(10 errors + warnings + 0.1 info))
        + compactness term (-mean min(|robust z|, 4) of U and strip against the dev official-drawing distributions
          in studio/knowledge/learned_conventions.json, when present, after rescaling the version to the dev median
          device pitch: engine drawings and official drawings use different symbol scales, so absolute U / NN
          numbers are not comparable; see compactness_term)
        + prior log-likelihood (mean log p of the drawing's pairwise relations under the learned prior, when loaded)
        + labels (-min(max(z - 2, 0), 2): z = (nets drawn as labels - expected) / sd, over the circuit's nets other
          than supply and ground, expected from the dev official label rates by net class and fan-out in
          learned_conventions.json (a binomial expectation, sd floored at 1); judged on what the drawing shows, so
          the same for every version whatever made it - a model's draft, the engine on any rung, an editor edit.
          Calibration (600 dev exact official drawings): z p50 -0.02, p95 1.64, p99 2.71, so the margin 2 leaves
          official practice unpenalised. It replaces the engine-rung fallback term (which penalised only engine
          all-labels rungs and never a draft that labels every net); the rung is still recorded (rung_fallback).
          Without it an all-labels drawing, which the drawing checker does not flag, can outscore a wired one (dev
          ar-510: the realised draft at rung 5, z 3.84, beat the draft, z -0.16). Cap 2, not 4: on the 14 dev probe
          pairs with llm_direct's replies replayed as drafts, cap 4 chose B on ar-2393 (the draft labels 9 of 15
          nets, z 6.4; B, DF-X 0.29 against the draft's 0.59) and lost 0.021 mean DF-X over {A, B}; cap 2 chooses
          as the old rung term did (mean 0.583) and still rejects ar-510's all-labels B.
        + W_ARRANGEMENT x arrangement (LLM_SPEC R3; n2s.studio.arrangecheck, reference-free: -(breaking mirror pairs /
          ruled neighbour pairs + conflicts with the prior's relations of p >= 0.85 / such relations + 1 for a strip
          wider than the dev p90 of its size class), in [-3, 0]; W_ARRANGEMENT 4 from the dev calibration on the
          pilot candidate sets, DEV_LOG R3: dev-tuned, confirmed on val)
        + label_only (-LABEL_ONLY_PENALTY = -4 when more than half of the wireable devices reach the others only
          through labels: the must-fix of the draft repair, not a gate failure, so the engine's all-label rungs stay
          deliverable)
  Only deliverable versions are selectable; ties go to the earlier version.
"""
from __future__ import annotations

import copy
import json
import math
import random
import re
import sys
import tempfile
import time
from pathlib import Path

from ..model.base import Message, ModelRequest, ToolResult
from .prompts import (
    ARRANGEMENT_OPS,
    DRAFT_LABEL_ONLY,
    DRAFT_NO_SCH,
    DRAFT_REPAIR,
    DRAFT_SYSTEM,
    DRAFT_UNREADABLE,
    LOOK_ARRANGEMENT,
    LOOK_REQUEST,
    LOOK_WIRING,
    LOOK_WIRING_REJECTED,
    LOOK_WIRING_RULE,
    PLAN_REQUEST,
    RETRY,
    agent_task,
    draft_request,
    engineer_system,
)
from .tools import (
    REL_OPS,
    TEXT_CAP,
    Budget,
    ModuleUnavailable,
    Workbench,
    _mod,
    _spec_get,
    open_job,
    proposal_rationale,
    validate,
)

DRAFT_ARMS = ("draft_only", "draft_plan_only", "llm_draft", "llm_draft_loop")
# arms that deliver one fixed candidate (no selection score is applied): their record's config.selection, for the
# standalone run and for the arm derived from llm_draft_loop alike (scripts/r7/run_studio.DERIVED_CONFIG)
NO_SELECTION = {"draft_only": "none: candidate A (the last deliverable draft)",
                "draft_plan_only": "none: candidate B (the realised draft plan)"}
CONTROL_ARMS = ("draft_random_fix",)           # matched control of llm_draft_loop's look -> fix (random operations)
ARMS = ("rules", "prior", "prior_bon", "llm_plan", "llm_loop", "random_edits", "exemplar_copy") + DRAFT_ARMS + \
    CONTROL_ARMS
MODEL_ARMS = ("llm_plan", "llm_loop") + DRAFT_ARMS + CONTROL_ARMS
KNOBS = ("noprior", "norules", "nobrief", "brief2", "noex", "norealise", "nosel", "norepair", "nocopy", "copy",
         "copyprefer",
         "nomirror", "nocheck", "briefv1", "hintsv1", "exv1", "learnsel", "openloop", "lpfirst")
# Round 8 (component rule; DEV_LOG 2026-11-22 "every version of the method"): K4' and K3', redesigned from the
# dev_confirm90 versions (results/r8/versions_offline90.md).
#   K4' the readability guard: the fidelity candidate B' is delivered unless it reads worse than the draft A - more
#       crossings than A, or more than GUARD_BEND_RATIO * A + GUARD_BEND_SLACK bends (both counted on the saved files,
#       n2s.drawcheck). Offline on dev_confirm90: DF-X 0.691, crossings 0.39, bends 12.7, against the learned
#       score's 0.691 / 0.58 / 15.3. Constants fixed on dev before any val read. -nosel: B' always (no guard);
#       -learnsel: the learned selection score as at 83eefe70 (and its open loop from the score's pick).
#   K3' the verified look -> fix: the loop runs on B' (A when there is no deliverable B'), its request shows the
#       measured wiring (crossings with their nets and places, bends per net), and a round's version is kept only
#       when it is deliverable with no more crossings and no more bends than its base; otherwise it is undone and the
#       next round is told why. -openloop: every round kept, as before (the wiring section stays).
GUARD_BEND_RATIO = 1.5
GUARD_BEND_SLACK = 2
WIRING_LIST = 8                      # crossings and nets with bends listed in the look request (at most)
# the draft arms that CAN draw candidate C. Round 8 (component rule): C is not part of the method - under the learned
# policy it adds +0.000 on dev (results/r7/review_fixes.json r1b) and the exemplar section already gives the draft
# the official arrangement - so it is drawn only with the exploration knob -copy (-nocopy: the default, accepted)
C_ARMS = ("llm_draft", "llm_draft_loop", "draft_random_fix")
# how a draft arm chooses once candidate C exists (LLM_SPEC R1); both are recorded in every run (selection_c) and
# give the derived arms llm_draft+C (prefer_c) and llm_draft+C_learned (learned)
C_POLICIES = {"prefer_c": "candidate C when it exists and is deliverable, else the A / B choice (learned, or fixed "
                          "under -nosel); after look -> fix, the best-scored version of C's lineage when C is "
                          "deliverable",
              "learned": "the learned selection score over every deliverable candidate (A, B, C; after look -> fix, "
                         "every deliverable version)"}
# the arms' own policy (-copyprefer: prefer_c). Pre-registered before the live dev_confirm90 run (review r7-llm): the
# +0.034 of prefer_c was measured on no-context LLM-direct drafts; with context (the probe30 pilot drafts; since R5 (b)
# the transferred exemplar is in the draft request) prefer_c - llm_draft is -0.006 [-0.047, +0.040] 9/9/12 and learned
# - llm_draft +0.000 under the current score (DEV_LOG "r7-llm review fixes"); C is also the least readable candidate.
# Confirmed on val, not re-tuned.
C_POLICY = "learned"
C_DERIVED = {"prefer_c": "llm_draft+C", "learned": "llm_draft+C_learned"}   # derived arm per policy
MAX_MODEL_CALLS = 5                  # per pair: draft 1 + at most 2 repairs + at most 2 look -> fix rounds (protocol)
INFRA_RETRIES = 3                    # retries of a call that failed for infrastructure reasons (not the model's)
INFRA_BACKOFF_S = (30.0, 120.0, 300.0)
MODEL_ERRORS = ("no JSON object in the reply",)           # provider errors that are the model's doing
NO_RETRY_ERRORS = ("cache miss in read-only replay mode",)  # infrastructure, but a retry cannot help
B_MIN_COVERAGE = 0.5                 # candidate B needs a draft plan that places at least half the circuit's devices
# LLM_SPEC R2: candidate B is post-passed by the mirror rule (mirror_candidate); B' replaces B when deliverable
# (-nomirror: B as before). Offline on dev_confirm90 replacing and adding B' select equally (DEV_LOG R2 / R4).
MIRROR_POLICY = "replace"
HINT_LINES = 90                      # lines of prior hints in the draft request (at most)
# LLM_SPEC R5 (a): the default hints are the prior's pairwise relations with p >= HINT_MIN_CONF only (confident_hints;
# -hintsv1: draft_hints, every kind); their measured agreement with the official drawings of the dev hold-out
# families and their near duplicates is quoted in the hints header (prompts.HINT_PRECISION; DEV_LOG R5 part 4).
# Dev-tuned on the dev_confirm90 pairs; confirmed on val (EXPERIMENT_PROTOCOL, r7-llm review)
HINT_MIN_CONF = 0.85
DRAFT_EXEMPLARS = 3                  # k exemplars in the draft request (-noex: 0)
# LLM_SPEC R5 (b): the default exemplar section shows only exemplars of topology similarity >= EX_MIN_SIM (the R1 gate:
# copies below 0.6 lose) and the top one transferred onto the query's devices (exemplar_section; -exv1: as before).
# It inherits the gate's in-sample choice on dev90 (2-fold CV of the gate: +0.028 vs +0.034); confirmed on val
EX_MIN_SIM = 0.6
REPAIR_ROUNDS = 2                    # repair rounds after the draft (-norepair: 0)
DRAFT_MAX_TOKENS = 32000             # as the direct baseline
USAGE_KEYS = ("input_tokens", "output_tokens", "cache_read", "cache_write")
CONVENTIONS = Path(__file__).resolve().parent / "knowledge" / "learned_conventions.json"
# LLM_SPEC R3: the arrangement findings (n2s.studio.arrangecheck) in the selection score: 'label_only' is
# -LABEL_ONLY_PENALTY for a drawing that reaches more than half of its wireable devices only through labels (fixed:
# the must-fix), 'arrangement' the soft checks (arrangecheck.arrangement_term in [-3, 0]: breaking mirror pairs /
# ruled pairs + prior conflicts / confident prior relations + strip), weighted by the dev calibration on the pilot
# candidate sets (DEV_LOG R3, scripts/r7/analyze_r3.py: probe30 A / B' / C, w over 0 .. 32; at 4 no policy loses on
# average; at 8 the pilot A / B / C choice loses, and larger weights let the term, up to 3 w, outweigh drawcheck errors
# (10 each)). Dev-tuned and in-sample (r7-llm review): the pilot's +0.0098 is 5 W / 0 L (exact p 0.0625), and on the
# 60 dev90 pairs outside the calibration the A / B gain is +0.0020, Wilcoxon p 0.32 (not significant); confirmed on
# val with w = 4 pre-registered (EXPERIMENT_PROTOCOL), at a readability cost (picks: crossings +0.58, bends +4.5)
LABEL_ONLY_PENALTY = 4.0
# Round 8 (component rule): 0. The weight 4 was chosen on the 30 calibration pairs; on the 60 other dev_confirm90 pairs
# it gave +0.0020 [-0.0008, +0.0055] (Wilcoxon p 0.32) and leave-one-out picks 32, not 4 (DEV_LOG "r7-llm review
# fixes" (1, 10)): no stable gain, so the selection carries no arrangement term. The arrangement CHECKS (repair,
# look -> fix; -nocheck) are a separate component with their own live ablation.
W_ARRANGEMENT = 0.0
WEIGHTS = {"drawcheck": 1.0, "compactness": 1.0, "prior_ll": 1.0, "labels": 1.0, "arrangement": W_ARRANGEMENT,
           "label_only": 1.0}
RANDOM_FIX_TRIES = 3                 # draft_random_fix: apply_ops calls to reach the loop's count of applied ops
LABEL_Z_MARGIN = 2.0                 # label-excess z tolerated (dev official drawings: p95 1.64, p99 2.71)
LABEL_CAP = 2.0                      # the most the labels term takes (dev probe A/B check, module docstring)
LABEL_SD_FLOOR = 1.0
METRIC_KEYS = {"util": "util", "strip": "strip"}       # scale-normalised version metric -> conventions entry
PITCH_KEY = "nn_med_grid"                              # the dev distribution of the device pitch (median NN, grid)
PART_PITCH_GRID = 6.0                                  # n2s.fidelity.compactness's fixed part pitch (grid units)
Z_CAP = 4.0
LOOK_ROUNDS = 2
_sleep = time.sleep                  # backoff between infrastructure retries (tests replace it)


# ===================================================================================================== selection
_CONV_CACHE: dict = {}


def load_conventions(path=None) -> dict | None:
    p = Path(path) if path else CONVENTIONS
    if not p.exists():
        return None
    key = (str(p), p.stat().st_mtime)
    if key not in _CONV_CACHE:
        try:
            _CONV_CACHE[key] = json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            _CONV_CACHE[key] = None
    return _CONV_CACHE[key]


def _robust(entry) -> tuple | None:
    """(centre, scale) of a distribution entry: {p50|median|mean, p25/p75|q25/q75|iqr|std} or a list of values."""
    if isinstance(entry, list) and entry:
        s = sorted(float(x) for x in entry)
        q = lambda f: s[min(len(s) - 1, max(0, round(f * (len(s) - 1))))]
        return q(0.5), max((q(0.75) - q(0.25)) / 1.349, 1e-6)
    if not isinstance(entry, dict):
        return None
    med = next((entry[k] for k in ("p50", "median", "q50", "mean") if isinstance(entry.get(k), (int, float))), None)
    if med is None:
        return None
    lo = next((entry[k] for k in ("p25", "q25") if isinstance(entry.get(k), (int, float))), None)
    hi = next((entry[k] for k in ("p75", "q75") if isinstance(entry.get(k), (int, float))), None)
    if lo is not None and hi is not None and hi > lo:
        sc = (hi - lo) / 1.349
    elif isinstance(entry.get("iqr"), (int, float)) and entry["iqr"] > 0:
        sc = entry["iqr"] / 1.349
    elif isinstance(entry.get("std"), (int, float)) and entry["std"] > 0:
        sc = entry["std"]
    else:
        sc = abs(med) * 0.25 or 1.0
    return float(med), float(max(sc, 1e-6))


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def normalised_compactness(metrics: dict, conv: dict | None) -> dict | None:
    """The version's compactness after rescaling it to the dev median device pitch.

    n2s.fidelity.compactness measures U and the strip ratio with a FIXED part pitch (6 grid), and NN in grid units,
    so they depend on the symbol scale: engine drawings have a device pitch of ~14 grid, the dev official drawings
    ~6.6, and the raw numbers always sit at the far end of the dev distributions. Here the device-centre extent
    (dx, dy) is multiplied by k = (dev median NN) / (the version's NN median), i.e. the drawing is shrunk or grown
    until its own device pitch equals the typical official one, and U and the strip ratio are recomputed with the
    same fixed part pitch and padding as fidelity.compactness. What remains is scale-free: how densely the devices
    fill their box in units of their own spacing, and its aspect. NN itself equals the dev median after rescaling and
    is not scored. None without the metrics (n, dx, dy, pitch) or the dev pitch distribution."""
    m = metrics or {}
    dists = (conv or {}).get("distributions") or (conv or {}).get("compactness") or {}
    ref = _robust(dists.get(PITCH_KEY) or dists.get("pitch_grid"))
    n, dx, dy, part = m.get("n"), m.get("dx"), m.get("dy"), m.get("pitch")
    if ref is None or not all(_num(x) for x in (n, dx, dy, part)) or n < 1 or part <= 0:
        return None
    nn = m.get("nn_med")
    k = ref[0] / nn if n >= 2 and _num(nn) and nn > 0 else 1.0
    W = dx * k + 4.0 / 3.0 * part
    H = dy * k + 4.0 / 3.0 * part
    return {"scale": round(k, 4), "util": n * part * part / (W * H), "strip": max(W, H) / min(W, H),
            "nn_med": (nn * k) if _num(nn) else None}


def compactness_term(metrics: dict, conv: dict | None, detail: dict | None = None) -> float | None:
    """-mean(min(|z|, 4)) of the version's scale-normalised U and strip ratio (normalised_compactness) against the
    dev distributions; None without them. `detail` (a dict) receives the normalised values and their z."""
    if not conv:
        return None
    dists = conv.get("distributions") or conv.get("compactness") or {}
    nc = normalised_compactness(metrics, conv)
    if nc is None:
        return None
    zs = []
    for mk, ck in METRIC_KEYS.items():
        x = nc.get(mk)
        st = _robust(dists.get(ck, dists.get(mk)))
        if _num(x) and st is not None:
            z = min(abs(x - st[0]) / st[1], Z_CAP)
            zs.append(z)
            if detail is not None:
                detail[mk] = round(x, 4)
                detail["z_" + mk] = round(z, 3)
    if detail is not None:
        detail["scale"] = nc["scale"]
    return -sum(zs) / len(zs) if zs else None


def _prior_pred(session, prior):
    """The prior's pair predictions for the session's circuit (cached per prior on the session); None without a
    prior that predicts pairs."""
    if prior is None or not hasattr(prior, "predict_pairs"):
        return None
    cache = session.__dict__.setdefault("_studio_prior_pred", {})
    if id(prior) not in cache:
        cache[id(prior)] = prior.predict_pairs(session.circuit, session.st)
    return cache[id(prior)]


def prior_ll(session, idx: int, prior) -> float | None:
    """Mean log-likelihood of the drawing's pairwise relations (x and y class per candidate pair) under the prior."""
    if prior is None or not hasattr(prior, "predict_pairs"):
        return None
    from ..prior import reference_slots, rel_labels

    pred = _prior_pred(session, prior)
    if not pred:
        return None
    dr = session.drawing(idx)
    pos = reference_slots(dr, list(dr.devices))
    tot, n = 0.0, 0
    for a, b, px, py in pred:
        if a in pos and b in pos:
            xc, yc = rel_labels(pos[a], pos[b])
            tot += math.log(max(float(px[xc]), 1e-6)) + math.log(max(float(py[yc]), 1e-6))
            n += 1
    return tot / n if n else None


def label_term(session, idx: int, conv: dict | None, detail: dict | None = None) -> float | None:
    """-min(max(z - LABEL_Z_MARGIN, 0), LABEL_CAP): how far the drawing labels more nets than official drawings would
    (module docstring). z = (k - mu) / max(sd, LABEL_SD_FLOOR), k = nets of the circuit other than supply and ground
    (fan-out >= 2) that version idx's drawing joins by name (n2s.drawing.label_nets), mu / sd of the binomial with the
    dev official label rate of each net (by class and fan-out, else by class; >= 5 dev cases). None without the
    conventions or such nets. `detail` receives k, n, mu and z."""
    lab = (conv or {}).get("labels") or {}
    if not lab:
        return None
    from collections import Counter

    from ..drawing import label_nets
    from ..netlist import is_ground, is_supply
    from .brief import _fanout_bucket, net_class

    fan: Counter = Counter()
    for d in session.circuit.devices:
        for net in (getattr(d, "pins", None) or {}).values():
            fan[net] += 1
    drawn = label_nets(session.drawing(idx))
    mu = var = 0.0
    k = n = 0
    for net, f in fan.items():
        if is_ground(net) or is_supply(net) or f < 2:
            continue
        cls, fb = net_class(net), _fanout_bucket(f)
        r = (lab.get("by_class_fanout") or {}).get(f"{cls}|{fb}") or (lab.get("by_class") or {}).get(cls)
        if not isinstance(r, dict) or not _num(r.get("rate")) or (r.get("n") or 0) < 5:
            continue
        p = float(r["rate"])
        mu += p
        var += p * (1.0 - p)
        n += 1
        k += net in drawn
    if not n:
        return None
    z = (k - mu) / max(math.sqrt(var), LABEL_SD_FLOOR)
    if detail is not None:
        detail.update({"labelled": k, "nets": n, "expected": round(mu, 3), "z": round(z, 3)})
    excess = min(max(z - LABEL_Z_MARGIN, 0.0), LABEL_CAP)
    return -excess if excess > 0 else 0.0


def label_fallback(session, v) -> bool | None:
    """Whether version v (or, for an editor version, the engine version it was edited from) was drawn on the engine's
    all-labels fallback rungs; None when no engine drew it (an imported drawing, e.g. a model's draft)."""
    from ..engine7 import PITCH_LADDER

    seen = set()
    while v is not None and v.rung is None and v.source not in ("engine", "llm", "import", "baseline") \
            and v.parent is not None and v.parent not in seen:
        seen.add(v.parent)
        v = session.versions[v.parent]
    if v is None or v.rung is None:
        return None
    return v.rung >= len(PITCH_LADDER)


def arrangement_summary(session, idx: int, prior=None, conv: dict | None = None) -> dict:
    """The arrangement findings' summary of version idx (arrangecheck.findings: label-only share and must-fix, mirror
    findings / ruled pairs, prior conflicts / confident relations with the prior given, strip), what the selection
    terms 'arrangement' and 'label_only' read. Cached per version (a version's drawing never changes)."""
    from .arrangecheck import findings

    cache = session.__dict__.setdefault("_studio_arrangement", {})
    key = (idx, id(prior) if prior is not None and hasattr(prior, "predict_pairs") else None, id(conv))
    if key not in cache:
        cache[key] = findings(session.drawing(idx), session.circuit, st=session.st, conv=conv, mode="draft",
                              pred=_prior_pred(session, prior), rationale=False)["summary"]
    return cache[key]


def score_version(session, v, prior=None, conventions=None, weights=None) -> dict:
    """The reference-free selection score of one version and its parts (None = term not available)."""
    from .arrangecheck import arrangement_term, label_only_term

    w = {**WEIGHTS, **(weights or {})}
    f = (v.checks or {}).get("findings") or {}
    conv = conventions if conventions is not None else load_conventions()
    cdet: dict = {}
    ldet: dict = {}
    parts = {"drawcheck": -(10.0 * f.get("errors", 0) + 1.0 * f.get("warnings", 0) + 0.1 * f.get("info", 0))
             if f else None,
             "compactness": compactness_term(v.metrics, conv, cdet),
             "prior_ll": None, "labels": None, "arrangement": None, "label_only": None}
    note = ""
    arr = None
    if v.deliverable:
        try:
            parts["labels"] = label_term(session, v.idx, conv, ldet)
        except Exception as e:  # noqa: BLE001 - a failing term is recorded, never a crash
            note = f"labels: {type(e).__name__}: {str(e)[:120]}"
        try:
            arr = arrangement_summary(session, v.idx, prior, conv)
            parts["arrangement"] = arrangement_term(arr)
            parts["label_only"] = label_only_term(arr, LABEL_ONLY_PENALTY)
        except Exception as e:  # noqa: BLE001 - a failing term is recorded, never a crash
            note = (note + "; " if note else "") + f"arrangement: {type(e).__name__}: {str(e)[:120]}"
    if v.deliverable and prior is not None:
        try:
            parts["prior_ll"] = prior_ll(session, v.idx, prior)
        except Exception as e:  # noqa: BLE001 - a failing term is recorded, never a crash
            note = (note + "; " if note else "") + f"prior_ll: {type(e).__name__}: {str(e)[:120]}"
    score = None
    if v.deliverable:
        score = round(sum(w[k] * p for k, p in parts.items() if p is not None), 6)
    rec = {"version": v.idx, "tag": v.tag, "deliverable": v.deliverable, "score": score,
           "parts": {k: (round(p, 6) if p is not None else None) for k, p in parts.items()}}
    if cdet:
        rec["compactness"] = cdet
    if ldet:
        rec["labels"] = ldet
    if arr is not None:
        rec["arrangement"] = arr
    rec["rung_fallback"] = label_fallback(session, v)          # recorded, not scored (the labels term judges it)
    if note:
        rec["note"] = note
    return rec


def score_versions(session, prior=None, conventions=None, weights=None) -> list[dict]:
    return [score_version(session, v, prior, conventions, weights) for v in session.versions]


def record_selection(session, scores: list, selected, how: str = "selection", weights=None) -> None:
    """Append every version's score and the chosen version to <out>/selection.jsonl."""
    with (Path(session.out) / "selection.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"time": round(time.time(), 3), "selected": selected, "how": how,
                             "weights": {**WEIGHTS, **(weights or {})}, "scores": scores}, default=str) + "\n")


def select_version(session, prior=None, conventions=None, weights=None, record: bool = True, exclude=()):
    """The deliverable version with the best selection score (ties: the earlier one); None if none is deliverable.
    Versions in `exclude` are scored and recorded but never selected (a draft arm's B_unmirrored: B' replaced it,
    so the loop arms choose from the same candidates as llm_draft). With record=True every version's score is
    appended to <out>/selection.jsonl."""
    scores = score_versions(session, prior, conventions, weights)
    excl = set(exclude or ())
    ok = [r for r in scores if r["deliverable"] and r["score"] is not None and r["version"] not in excl]
    best = max(ok, key=lambda r: (r["score"], -r["version"])) if ok else None
    if record:
        record_selection(session, scores, best["version"] if best else None, "selection", weights)
    return session.versions[best["version"]] if best else None


def saved_drawing(session, idx: int):
    """Version idx's drawing as its saved file reads back (the file the gate checked and a delivery hands over), or
    its drawing.json when the version has no saved file."""
    from ..io import xschem as XS

    v = session.versions[idx]
    if v.sch and Path(v.sch).exists():
        try:
            return XS.read_xschem(v.sch, extra_dirs=[Path(v.dir)])
        except Exception:  # noqa: BLE001 - a file our reader cannot read back is measured on its drawing.json
            pass
    return session.drawing(idx)


def readability(session, idx: int) -> dict:
    """How version idx's wiring reads (K3' / K4'): crossings of different nets and Manhattan bends on the saved file
    (n2s.drawcheck.crossing_points / bend_points, the counts AMSchem's S_cross / S_bend use), with the crossings'
    nets and places and the nets with most bends for the look request."""
    from collections import Counter

    from .. import drawcheck as DC

    dr = saved_drawing(session, idx)
    cps = DC.crossing_points(dr)
    bps = DC.bend_points(dr)
    nets = Counter(n for n, _p in bps)
    return {"version": idx, "crossings": len(cps), "bends": len(bps),
            "crossing_at": [{"nets": sorted([str(a), str(b)]), "at": [round(p[0]), round(p[1])]}
                            for a, b, p in cps[:WIRING_LIST]],
            "bends_by_net": dict(nets.most_common(WIRING_LIST))}


def reads_no_worse(r: dict, base: dict) -> bool:
    """K3' acceptance: no more crossings and no more bends than the base."""
    return r["crossings"] <= base["crossings"] and r["bends"] <= base["bends"]


def guard_admits(rb: dict, ra: dict) -> bool:
    """K4': the fidelity candidate (rb) is delivered over the draft A (ra) unless it reads worse: more crossings than A,
    or more than GUARD_BEND_RATIO * A + GUARD_BEND_SLACK bends."""
    return rb["crossings"] <= ra["crossings"] and rb["bends"] <= GUARD_BEND_RATIO * ra["bends"] + GUARD_BEND_SLACK


def wiring_text(r: dict, *, verify: bool, previous: str = "") -> str:
    """The look request's '# Wiring' section (K3'): the measured crossings and bends of the version under review, the
    acceptance rule when the loop verifies, and why the previous round's version was not kept."""
    cross = "; ".join(f"{' x '.join(c['nets'])} at ({c['at'][0]}, {c['at'][1]})" for c in r["crossing_at"])
    more = r["crossings"] - len(r["crossing_at"])
    bends = ", ".join(f"{n or '(unnamed)'} {k}" for n, k in r["bends_by_net"].items())
    rule = LOOK_WIRING_RULE.format(version=r["version"]) if verify else ""
    return LOOK_WIRING.format(
        crossings=r["crossings"], crossing_list=(f": {cross}" + (f"; and {more} more" if more > 0 else "")) if cross
        else "", bends=r["bends"], bend_list=f" (most: {bends})" if bends else "", rule=rule,
        previous=previous)


def lineage(session, root: int) -> set:
    """Version `root` and every version made from it (its look -> fix descendants, by the parent chain)."""
    out = {root}
    for v in session.versions:                     # a version is always made after its parent
        if v.parent is not None and v.parent in out:
            out.add(v.idx)
    return out


def policy_pick(scores: dict, policy: str, learned: bool = True) -> dict:
    """{winner, version} among the candidates {'A' | 'B' | 'C': score_version record} under a C policy
    (C_POLICIES). learned=False (-nosel): the A / B choice is fixed, B if deliverable else A, and 'learned' becomes
    the same fixed order C, B, A."""
    if policy not in C_POLICIES:
        raise ValueError(f"unknown C policy {policy!r}; policies: {', '.join(C_POLICIES)}")
    ok = {k: x for k, x in scores.items() if x and x["deliverable"] and x["score"] is not None}

    def best(keys):
        pool = [k for k in keys if k in ok]
        if not pool:
            return None
        if learned:
            return max(pool, key=lambda k: (ok[k]["score"], -ok[k]["version"]))
        return next(k for k in ("C", "B", "A") if k in pool)

    win = ("C" if "C" in ok else best(("A", "B"))) if policy == "prefer_c" else best(("A", "B", "C"))
    return {"winner": win, "version": ok[win]["version"] if win else None}


def select_policy(session, policy: str, C=None, prior=None, record: bool = True, exclude=()):
    """The final version of a loop arm under a C policy: 'prefer_c' with a deliverable candidate C, the best-scored
    deliverable version of C's lineage; otherwise (or 'learned') select_version over every version but `exclude`."""
    if policy not in C_POLICIES:
        raise ValueError(f"unknown C policy {policy!r}; policies: {', '.join(C_POLICIES)}")
    if policy == "learned" or C is None or not session.versions[C].deliverable:
        return select_version(session, prior=prior, record=record, exclude=exclude)
    pool = lineage(session, C) - set(exclude or ())
    scores = score_versions(session, prior)
    ok = [r for r in scores if r["deliverable"] and r["score"] is not None and r["version"] in pool]
    best = max(ok, key=lambda r: (r["score"], -r["version"]))
    if record:
        record_selection(session, scores, best["version"], f"selection_{policy}")
    return session.versions[best["version"]]


def derived_arms(name: str, knobs=()) -> tuple:
    """The arms a run of draft arm `name` also gives, derived from its checkpoints (run_studio writes their records):
    llm_draft_loop gives draft_only, draft_plan_only (not under -norealise) and llm_draft; every arm that draws
    candidate C (C_ARMS, not -nocopy) gives llm_draft+C and llm_draft+C_learned."""
    out = []
    if name == "llm_draft_loop":
        out += ["draft_only"] + ([] if "norealise" in knobs else ["draft_plan_only"]) + ["llm_draft"]
    if name in C_ARMS and name in ("llm_draft", "llm_draft_loop") and "copy" in knobs:
        out += list(C_DERIVED.values())
    return tuple(out)


# ===================================================================================================== model calls
def _usage_add(tot: dict, r) -> None:
    for k, v in (r.usage or {}).items():
        if isinstance(v, (int, float)):
            tot[k] = tot.get(k, 0) + v
    if r.cost_usd is not None:
        tot["cost_usd"] = round(tot.get("cost_usd", 0.0) + float(r.cost_usd), 6)


def _call_record(r, tag: str, attempt: int) -> dict:
    return {"tag": tag, "attempt": attempt, "ok": r.ok, "error": r.error, "usage": r.usage, "cost_usd": r.cost_usd,
            "latency_s": round(r.latency_s or 0.0, 3), "provider": r.provider, "model": r.model,
            "cached": r.cached, "text": (r.text or "")[:2000]}


def infra_error(r) -> str | None:
    """The provider error of a failed call that is not the model's doing (CLI timeout, usage limit, overload, a process
    that died, a replay-cache miss): r.error unless it is one of MODEL_ERRORS (a reply without the JSON object is the
    model's mistake and gets a repair / format retry); None for an answered call."""
    e = getattr(r, "error", None)
    if e is None or any(str(e).startswith(m) for m in MODEL_ERRORS):
        return None
    return str(e)


def n_answered(rec: dict) -> int:
    """Model calls of a run that were answered (infrastructure failures excluded): what MAX_MODEL_CALLS counts."""
    return sum(1 for c in rec.get("model_calls") or [] if not c.get("infra_error"))


def _complete(client, req: ModelRequest, rec: dict, tag: str, attempt: int = 0):
    """client.complete(req), with infrastructure failures (infra_error) retried with backoff: up to INFRA_RETRIES
    times, INFRA_BACKOFF_S apart (a cache-read miss is not retried). Every call, failed ones marked 'infra_error',
    goes into rec['model_calls'] and rec['usage']. When every attempt fails, rec['infra_error'] names the step and the
    provider's error, and the failed response is returned."""
    r, e = None, None
    for k in range(INFRA_RETRIES + 1):
        r = client.complete(req)
        cr = _call_record(r, tag, attempt)
        e = infra_error(r)
        if e is not None:
            cr.update({"infra_error": True, "infra_try": k})
        rec.setdefault("model_calls", []).append(cr)
        _usage_add(rec.setdefault("usage", {}), r)
        if e is None:
            return r
        rec.setdefault("infra_errors", []).append({"tag": tag, "try": k, "error": e[:300]})
        if k == INFRA_RETRIES or any(e.startswith(m) for m in NO_RETRY_ERRORS):
            break
        _sleep(INFRA_BACKOFF_S[min(k, len(INFRA_BACKOFF_S) - 1)])
    rec["infra_error"] = f"{tag}: {(e or '')[:300]}"
    return r


def ask_json(client, system: str, messages: list, check, tag: str, rec: dict, retries: int = 1) -> dict | None:
    """One JSON reply: `check(data) -> problems`; an unusable reply gets `retries` retries with its problems listed.
    Every call goes into rec['model_calls'] and rec['usage']; returns the data or None. A call that fails for
    infrastructure reasons is retried by _complete, never answered with a format retry; if it still fails, None
    (rec['infra_error'] says why)."""
    msgs = list(messages)
    for attempt in range(1 + retries):
        r = _complete(client, ModelRequest(system=system, messages=msgs, json_output=True, tag=tag,
                                           meta={"attempt": attempt}), rec, tag, attempt)
        if infra_error(r) is not None:
            return None
        if r.ok and isinstance(r.data, dict):
            errs = check(r.data)
        else:
            errs = [r.error or "no JSON object in the reply"]
        if not errs:
            return r.data
        rec["model_calls"][-1]["problems"] = errs[:20]
        msgs = msgs + [Message("assistant", r.text or ""),
                       Message("user", RETRY.format(errors="\n- ".join(str(e) for e in errs[:20])))]
    return None


def _reply_problems(wb: Workbench, data: dict, key: str, kinds, extra=("notes",)) -> list[str]:
    errs = [f"unknown key '{k}' (allowed: {', '.join([key, *extra])})" for k in data if k not in (key, *extra)]
    ops = data.get(key)
    if not isinstance(ops, list):
        return errs + [f"'{key}' must be a list of operations"]
    if "done" in extra and "done" in data and not isinstance(data["done"], bool):
        errs.append("'done' must be true or false")
    if "notes" in data and not isinstance(data["notes"], str):
        errs.append("'notes' must be a string")
    try:
        errs += wb.op_problems(ops, kinds) if ops else []
    except ModuleUnavailable as e:
        errs.append(str(e))
    return errs


def _ops_help(kinds) -> str:
    try:
        specs = getattr(_mod("ops"), "OPS", {}) or {}
    except ModuleUnavailable:
        return "(operation catalogue not available)"
    L = []
    for n in sorted(specs):
        sp = specs[n]
        if _spec_get(sp, "kind") in kinds:
            sch = _spec_get(sp, "schema") or {}
            props = (sch.get("properties") or {}) if isinstance(sch, dict) else {}
            params = list(_spec_get(sp, "params") or ()) or [p for p in props if p not in ("op", "reason")]
            L.append(f"  {n}({', '.join(params)}): {_spec_get(sp, 'help') or ''}".rstrip())
    return "\n".join(L) or "(no operations)"


def _house_rules(wb: Workbench, rec: dict) -> str:
    o = wb.call("house_rules")
    if o.is_error:
        rec.setdefault("notes", []).append(f"house rules not available: {o.text[:200]}")
        return ""
    return o.text


def rules_fields(rules: str) -> dict:
    """The house-rule text a request carried, as scripts/r7/run_direct.py records it for LLM-direct: sha256 (first 16
    hex digits; None without rules) and length, so records of different rule versions are never pooled unnoticed."""
    import hashlib
    return {"rules_sha": hashlib.sha256(rules.encode()).hexdigest()[:16] if rules else None,
            "rules_chars": len(rules)}


# ===================================================================================================== fixed driver
def _parse_arm(arm: str, k: int | None = None) -> tuple:
    """(arm name, k, knobs) of an arm string: 'prior_bon<k>' gives k; '-<knob>' suffixes give the draft arms'
    ablation knobs (KNOBS, returned in KNOBS order). Unknown knobs, knobs on other arms and knobs that contradict the
    arm raise ValueError."""
    base, *suf = str(arm).split("-")
    bad = [x for x in suf if x not in KNOBS]
    if bad:
        raise ValueError(f"unknown knob(s) {bad} in arm '{arm}'; knobs: {', '.join('-' + x for x in KNOBS)}")
    knobs = tuple(x for x in KNOBS if x in suf)
    m = re.fullmatch(r"prior_bon(\d+)?", base)
    if m:
        base, k = "prior_bon", int(m.group(1) or k or 4)
    if knobs and base not in DRAFT_ARMS + CONTROL_ARMS:
        raise ValueError(f"knobs apply to the draft arms ({', '.join(DRAFT_ARMS + CONTROL_ARMS)}) only, not to "
                         f"'{base}'")
    if base == "draft_plan_only" and "norealise" in knobs:
        raise ValueError("draft_plan_only-norealise has no candidate: draft_plan_only is the realised draft")
    if base == "draft_random_fix" and "norealise" in knobs:
        raise ValueError("draft_random_fix-norealise: the random control draws plan operations, which -norealise "
                         "excludes")
    if {"nocopy", "copy", "copyprefer"} & set(knobs) and base not in C_ARMS:
        raise ValueError(f"-copy / -nocopy / -copyprefer apply to the arms that draw candidate C ({', '.join(C_ARMS)}), "
                         f"not to '{base}'")
    if "nomirror" in knobs and (base == "draft_only" or "norealise" in knobs):
        raise ValueError(f"-nomirror leaves candidate B unmirrored; '{arm}' draws no candidate B")
    if "nocopy" in knobs and ({"copyprefer", "copy"} & set(knobs)):
        raise ValueError("-copyprefer chooses how candidate C is selected; -nocopy draws no candidate C")
    if "copyprefer" in knobs and "copy" not in knobs:
        raise ValueError("-copyprefer chooses how candidate C is selected: it needs -copy (round 8: no candidate C by "
                         "default)")
    if "nobrief" in knobs and {"briefv1", "brief2"} & set(knobs):
        raise ValueError("-briefv1 / -brief2 show a brief; -nobrief shows none")
    if "briefv1" in knobs and "brief2" in knobs:
        raise ValueError("-briefv1 and -brief2 are two versions of one brief: pick one")
    if "hintsv1" in knobs and "noprior" in knobs:
        raise ValueError("-hintsv1 shows the version-1 prior hints; -noprior shows none")
    if "exv1" in knobs and "noex" in knobs:
        raise ValueError("-exv1 shows the version-1 exemplars; -noex shows none")
    if "lpfirst" in knobs and (base == "draft_only" or "norealise" in knobs):
        raise ValueError(f"-lpfirst changes how candidate B draws the draft's label nets; '{arm}' draws no candidate B")
    if "learnsel" in knobs and ("nosel" in knobs or "openloop" in knobs):
        raise ValueError("-learnsel is the learned selection with its open loop; -nosel (no selection) and "
                         "-openloop (an open K3' loop) contradict it")
    if "learnsel" in knobs and base in ("draft_only", "draft_plan_only"):
        raise ValueError(f"-learnsel chooses between candidates; '{base}' delivers one fixed candidate")
    if "openloop" in knobs and base not in ("llm_draft_loop", "draft_random_fix"):
        raise ValueError(f"-openloop applies to the loop arms (llm_draft_loop, draft_random_fix), not to '{base}'")
    if "copyprefer" in knobs and base == "llm_draft":
        raise ValueError("llm_draft-copyprefer: llm_draft delivers the A / B choice whatever the C policy (both C "
                         "policies are its derived arms llm_draft+C and llm_draft+C_learned); -copyprefer applies "
                         "to the loop arms")
    if {"copy", "copyprefer"} & set(knobs) and "learnsel" not in knobs:
        raise ValueError("-copy / -copyprefer (candidate C, exploration) choose by the learned selection score: add "
                         "-learnsel")
    return base, k, knobs


def canonical_arm(arm: str, k: int | None = None) -> str:
    """The canonical spelling of an arm: prior_bon with its k, knobs in KNOBS order (e.g. 'llm_draft_loop-norules-
    noprior' -> 'llm_draft_loop-noprior-norules')."""
    name, k, knobs = _parse_arm(arm, k)
    return "-".join([f"prior_bon{k}" if name == "prior_bon" else name, *knobs])


RANDOM_PLAN_OPS = ("relate", "place", "orient", "label_net", "wire_net", "port_side", "mirror_pair", "stack")
RANDOM_EDIT_OPS = ("flip", "move", "swap", "align", "move_label")       # draft_random_fix on a drawing (R3)
PINNED_REFUSED = ("relate", "stack")                                   # soft plan ops a pinned plan refuses


def random_edit_ops(session, n: int, seed: int = 0, specs=None, *, kinds=("plan",),
                    pinned: bool = False) -> list[dict]:
    """n random operations with valid arguments (the matched controls of llm_plan and of llm_draft_loop's look ->
    fix), deterministic per (session name, seed). kinds: 'plan' (RANDOM_PLAN_OPS; pinned=True leaves out the soft
    relations a pinned plan refuses) and / or 'edit' (RANDOM_EDIT_OPS). Arguments are drawn from each operation's
    schema: device-, net- and port-named properties get names of this circuit, enums a member, integers a small slot
    index (a move's dx / dy: +-20 or +-40 units), booleans a coin."""
    from ..netlist import is_ground, is_supply

    specs = specs if specs is not None else (getattr(_mod("ops"), "OPS", {}) or {})
    rng = random.Random(f"{session.name}:{seed}")
    devs = sorted(d.name for d in session.circuit.devices)
    trans = sorted(d.name for d in session.circuit.devices if d.kind in ("nmos", "pmos", "npn", "pnp"))
    nets = sorted(x for x in session.circuit.nets() if not (is_ground(x) or is_supply(x)))
    ports = sorted(p for p in (session.circuit.ports or []) if p in nets) or nets
    names = (tuple(x for x in RANDOM_PLAN_OPS if not (pinned and x in PINNED_REFUSED)) if "plan" in kinds else ()) \
        + (RANDOM_EDIT_OPS if "edit" in kinds else ())
    pool = [x for x in names if x in specs and _spec_get(specs[x], "kind") in kinds]
    if not pool or len(devs) < 1:
        return []
    out, tries = [], 0
    while len(out) < n and tries < 60 * max(1, n):
        tries += 1
        name = rng.choice(pool)
        sch = _spec_get(specs[name], "schema") or {}
        props = sch.get("properties") or {} if isinstance(sch, dict) else {}
        req = list(sch.get("required") or props) if isinstance(sch, dict) else []
        # optional choices (an orient's gate side and flip) are drawn too, so the operation decides something
        req += [p for p, ps in props.items() if p not in req and p != "reason" and isinstance(ps, dict)
                and ("enum" in ps or ps.get("type") == "boolean")]
        args, used = {}, set()
        ok = True
        for p in req:
            if p == "op":
                continue
            ps = props.get(p, {})
            low = p.lower()
            if "enum" in ps:
                args[p] = rng.choice(ps["enum"])
            elif ps.get("type") == "boolean":
                args[p] = rng.random() < 0.5
            elif ps.get("type") == "integer" and low in ("dx", "dy"):
                args[p] = rng.choice((-40, -20, 20, 40))
            elif ps.get("type") == "integer":
                args[p] = rng.randint(0, 3)
            elif ps.get("type") == "array":
                pick = [d for d in devs if d not in used]
                if len(pick) < 2:
                    ok = False
                    break
                args[p] = rng.sample(pick, min(len(pick), rng.randint(2, 3)))
            elif low in ("net",) or low.endswith("net"):
                args[p] = rng.choice(ports if name == "port_side" else nets) if nets else None
            elif low in ("gate",):
                args[p] = rng.choice(["L", "R"])
            elif low in ("side",):
                args[p] = rng.choice(["L", "R", "T", "B"])
            elif low in ("rel", "relation", "how", "kind", "op_", "relop"):
                args[p] = rng.choice(REL_OPS)
            elif low in ("name", "group"):
                args[p] = f"g{rng.randint(1, 9)}"
            else:                                      # a device (a, b, dev, device, upper, lower, ...)
                pick = [d for d in (trans if name in ("orient", "mirror_pair", "flip") and trans else devs)
                        if d not in used]
                if not pick:
                    ok = False
                    break
                args[p] = rng.choice(pick)
                used.add(args[p])
            if args.get(p) is None:
                ok = False
                break
        if not ok:
            continue
        op = {"op": name, **args}
        check = {k: v for k, v in op.items() if k != "op" or "op" in props}
        if isinstance(sch, dict) and sch and validate(check, sch):
            continue
        if op not in out:
            out.append(op)
    return out


def jitter_plan(plan: dict, key: str, spread: float = 0.5, drop: float = 0.25) -> dict:
    """A perturbed copy of a plan, for best-of-k search when seeds do not diversify the engine's result: every
    weighted relation's weight is multiplied by a factor in [1 - spread, 1 + spread] (rounded, at least 1), and each
    relation among the lowest-weight third is dropped with probability `drop`. Deterministic per `key`."""
    rng = random.Random(key)
    p = copy.deepcopy(plan or {})
    rels = p.get("relations") or []
    wt = lambda r: r[3] if len(r) > 3 and _num(r[3]) else None
    ws = sorted(float(wt(r)) for r in rels if wt(r) is not None)
    cut = ws[(len(ws) - 1) // 3] if ws else None
    out = []
    for r in rels:
        w = wt(r)
        if w is not None and cut is not None and w <= cut and rng.random() < drop:
            continue
        if w is not None:
            r = [r[0], r[1], r[2], max(1, int(round(float(w) * rng.uniform(1 - spread, 1 + spread))))]
        out.append(list(r))
    if rels:
        p["relations"] = out
    return p


def sample_plan(plan: dict, prior, session, key: str, floor: float = 0.2) -> dict | None:
    """A candidate plan sampled from the learned prior (the diversifying generator of prior_bon): the proposal's
    other decisions (orientation, label nets, port sides) kept, its relations replaced by one draw per predicted pair
    and axis - the class (left_of / same_col / right_of, above / same_row / below) drawn with the prior's
    probabilities, left out when the drawn class has p < floor, weight 6 log-odds (at least 1) as the proposal's.
    Deterministic per key; None without a prior that predicts pairs."""
    if prior is None or not callable(getattr(prior, "predict_pairs", None)):
        return None
    pred = prior.predict_pairs(session.circuit, session.st)
    if not pred:
        return None
    rng = random.Random(key)
    rels = []
    for a, b, px, py in pred:
        for probs, ops in ((px, ("left_of", "same_col", "right_of")), (py, ("above", "same_row", "below"))):
            ps = [max(0.0, float(x)) for x in probs]
            tot = sum(ps)
            if tot <= 0:
                continue
            u, k, acc = rng.random() * tot, 0, ps[0]
            while u > acc and k < len(ps) - 1:
                k += 1
                acc += ps[k]
            pk = ps[k] / tot
            if pk < floor:
                continue
            rels.append([a, ops[k], b, int(min(40, max(1, round(6.0 * math.log(pk / max(1e-6, 1.0 - pk))))))])
    out = copy.deepcopy(plan or {})
    out["relations"] = rels
    return out


def _new_record(session, arm: str, driver: str, budget: Budget) -> dict:
    return {"name": session.name, "arm": arm, "driver": driver, "budget": budget.to_dict(), "model_calls": [],
            "usage": {}, "fallbacks": [], "notes": [], "edits": [], "rounds": []}


def spent(rec: dict, t0: float | None = None, wb: Workbench | None = None) -> dict:
    """What a run has spent so far: model calls (cache replays included, counted in 'cached'), their tokens, latency
    and notional cost, and (when given) the wall time since t0 and the workbench's drawing actions / tool calls."""
    out = {"calls": 0, "cached": 0, **{k: 0 for k in USAGE_KEYS}, "latency_s": 0.0, "cost_usd": 0.0}
    for c in rec.get("model_calls") or []:
        out["calls"] += 1
        out["cached"] += 1 if c.get("cached") else 0
        u = c.get("usage") or {}
        for k in USAGE_KEYS:
            out[k] += int(u.get(k) or 0)
        out["latency_s"] += float(c.get("latency_s") or 0.0)
        out["cost_usd"] += float(c.get("cost_usd") or 0.0)
    out["answered"] = n_answered(rec)
    out["infra_failed"] = out["calls"] - out["answered"]
    out["latency_s"] = round(out["latency_s"], 3)
    out["cost_usd"] = round(out["cost_usd"], 6)
    if t0 is not None:
        out["wall_s"] = round(time.time() - t0, 2)
    if wb is not None:
        out["actions"], out["tool_calls"] = wb.actions, wb.calls
    return out


def step_costs(rec: dict) -> dict:
    """Model cost per step (the call tag before ':' - draft, repair1, plan_edits, look1, ...), in call order."""
    steps: dict = {}
    for c in rec.get("model_calls") or []:
        st = str(c.get("tag") or "call").split(":")[0] or "call"
        steps.setdefault(st, []).append(c)
    return {st: spent({"model_calls": cs}) for st, cs in steps.items()}


def _finish(wb: Workbench, rec: dict, t0: float, select: bool = True) -> dict:
    """Deliver and record. select=True: a session nobody finalized is finalized by the selection score; False: the
    arm has made its own choice (delivered or nothing deliverable for it), and nothing else is delivered."""
    s = wb.s
    if wb.finalized is None and select:
        actor = wb.actor
        wb.actor = "selection"
        o = wb.call("finalize", {})
        wb.actor = actor
        if o.is_error:
            rec["error"] = o.text
    elif wb.finalized is None:
        rec["notes"].append("nothing deliverable for this arm: no version delivered")
    fv = wb.finalized
    rec["selected"] = fv.idx if fv is not None else None
    rec["sha"] = fv.sha if fv is not None else None
    rec["deliverable"] = fv is not None
    rec["scores"] = score_versions(s, prior=wb.loaded_prior())
    rec["versions"] = [{k: v.summary().get(k) for k in ("idx", "tag", "parent", "source", "sha", "deliverable",
                                                        "rung", "t_stage")} for v in s.versions]
    rec["budget_used"] = {"actions": wb.actions, "calls": wb.calls}
    rec["n_versions"] = len(s.versions)
    rec["n_distinct"] = len({v.sha for v in s.versions if v.sha})          # distinct drawings (by sha)
    rec["n_distinct_deliverable"] = len({v.sha for v in s.versions if v.sha and v.deliverable})
    rec["n_model_calls"] = len(rec["model_calls"])
    rec["n_answered"] = n_answered(rec)
    rec["n_retries"] = sum(1 for c in rec["model_calls"] if c.get("attempt") and not c.get("infra_error"))
    rec["n_candidates"] = len(s.versions)
    if rec["n_answered"] > MAX_MODEL_CALLS:
        rec["notes"].append(f"model-call cap exceeded: {rec['n_answered']} answered calls > {MAX_MODEL_CALLS}")
    rec["steps"] = step_costs(rec)
    rec["spent"] = spent(rec, t0, wb)
    rec["wall_s"] = round(time.time() - t0, 2)
    (Path(s.out) / "run.json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    return rec


def run_fixed(session, client, arm: str, budget: Budget | None = None, *, prior=None, seed: int = 0,
              k: int | None = None, n_edits: int | None = None, rounds: int = LOOK_ROUNDS,
              exemplars: int | None = None, repair: int | None = None, log=None) -> dict:
    """The framework drives the tools at fixed steps (see the module docstring). Returns the run record (also
    written to <out>/run.json). `exemplars`: k exemplars in the request (default 0 for llm_plan / llm_loop, 3 for the
    draft arms; both show the version-2 exemplar section, exemplar_section); `repair`: repair rounds of the draft
    (default 2); `rounds`: look -> fix rounds of the loop arms."""
    t0 = time.time()
    name, k, knobs = _parse_arm(arm, k)
    if name == "oracle":
        raise ValueError("the oracle arm is evaluation-only: the harness realises the reference's plan")
    if name not in ARMS:
        raise ValueError(f"unknown arm '{arm}'; arms: {', '.join(ARMS)}")
    if name in MODEL_ARMS and client is None:
        raise ValueError(f"arm '{arm}' needs a model client")
    budget = budget or Budget()
    if name == "prior_bon" and k > budget.max_actions:
        raise ValueError(f"prior_bon{k} needs {k} drawing actions; the budget has {budget.max_actions} (give "
                         f"Budget(max_actions >= {k}); the arm is never capped silently)")
    wb = Workbench(session, budget, prior=prior, actor="rules" if name == "rules" else "prior")
    wb.stable_text = True                  # job-relative paths, no wall-clock figures: no out-root / arm name in a
    #                                        request, and identical requests of different arms share the cache
    rec = _new_record(session, arm, "fixed", budget)
    rec["config"] = {"arm": name, "knobs": list(knobs), "max_model_calls": MAX_MODEL_CALLS}
    say = log or (lambda *_: None)

    if name in DRAFT_ARMS + CONTROL_ARMS:
        return run_draft(wb, client, rec, name, knobs, t0, rounds=rounds, exemplars=exemplars, repair=repair,
                         n_edits=n_edits, seed=seed, say=say)
    if name == "exemplar_copy":
        return run_exemplar_copy(wb, rec, t0, seed)
    if name == "rules":
        wb.call("draw_plan", {"plan": {}, "tag": "rules", "seed": seed})
        return _finish(wb, rec, t0)

    o = wb.call("propose")
    if o.is_error:
        rec["fallbacks"].append({"step": "propose", "error": o.text[:400], "used": "empty plan (engine rules)"})
        plan = {}
    else:
        plan = o.data.get("plan") or {}
    if name == "prior_bon":
        seen: dict = {}
        repeats = 0
        rec["candidates"] = []
        pr = wb.loaded_prior()
        sampler = pr is not None and callable(getattr(pr, "predict_pairs", None)) and bool(plan)
        rec["config"].update({"k": k, "diversify": "prior_sample" if sampler else "seed_then_jitter"})
        for s_ in range(k):
            pl, how, jit, drop = plan, "proposal", 0, 0.0
            if s_ and sampler:                    # candidates 1..: plans sampled from the prior
                sp = sample_plan(plan, pr, session, f"{session.name}:{seed}:{s_}")
                if sp is not None:
                    pl, how = sp, "prior_sample"
            elif repeats:                         # no sampler: the seed alone repeated a drawing, jitter from now on,
                jit = s_                          # dropping more low-weight relations after every further repeat
                drop = min(0.75, 0.25 * repeats)
                pl, how = jitter_plan(plan, f"{session.name}:{seed}:{s_}", drop=drop), "jitter"
            elif s_:
                how = "seed"
            tag = f"prior_s{seed + s_}" + (f"_j{jit}" if jit else "") + ("_p" if how == "prior_sample" else "")
            o = wb.call("draw_plan", {"plan": pl, "tag": tag, "seed": seed + s_})
            v = session.versions[o.version] if o.version is not None else None
            sha = v.sha if v is not None and v.sha else None
            c = {"seed": seed + s_, "how": how, "jitter": jit, "drop": drop, "version": o.version, "sha": sha,
                 "duplicate_of": seen.get(sha) if sha else None, "error": o.text[:200] if o.is_error else None}
            rec["candidates"].append(c)
            if sha in seen:
                if not repeats:
                    rec["notes"].append(f"seed {seed + s_} repeated v{seen[sha]}'s drawing: the remaining candidates "
                                        "use jittered relation weights")
                repeats += 1
            elif sha:
                seen[sha] = o.version
        return _finish(wb, rec, t0)
    ov = wb.call("draw_plan", {"plan": plan, "tag": "prior", "seed": seed})
    if ov.is_error:
        rec["error"] = f"the proposal could not be drawn: {ov.text[:400]}"
        return _finish(wb, rec, t0)
    base = ov.version
    if name == "prior":
        return _finish(wb, rec, t0)

    if name == "random_edits":
        if n_edits is None:
            n_edits = 3
            rec["notes"].append("n_edits not given (the matched llm_plan count); default 3")
        try:
            ops = random_edit_ops(session, n_edits, seed)
        except ModuleUnavailable as e:
            ops = []
            rec["fallbacks"].append({"step": "random_edits", "error": str(e), "used": "proposal"})
        rec["edits"] = ops
        rec["n_edits"] = len(ops)
        if ops:
            wb.actor = "random"
            wb.call("apply_ops", {"base": base, "ops": ops})
        return _finish(wb, rec, t0)

    # ---------------------------------------------------------------- llm_plan / llm_loop
    rules = _house_rules(wb, rec)
    rec["config"].update(rules_fields(rules))
    system = engineer_system(budget, rules=rules)
    show_brief = bool({"brief2", "briefv1"} & set(knobs))   # round 8: as the draft arms (no brief by default)
    if "briefv1" in knobs:
        wb.brief_version = 1
    brief_section = ""
    if show_brief:
        b = wb.call("brief")
        brief_section = "# Analysis brief\n" + (b.text if not b.is_error else
                                                f"(brief not available: {b.text[:200]})") + "\n\n"
    rationale = proposal_rationale(wb.proposal)
    ex_text = ""
    # the exemplars the method's draft request shows (version 2: similarity >= EX_MIN_SIM, the top one transferred
    # onto the query's devices; run_draft), so the no-draft ablation (llm_loop+ex3) differs from the method by the
    # draft only (merge review finding 6: it showed the version-1 exemplars); versions recorded as run_draft does
    rec["config"].update({"exemplars_k": int(exemplars or 0), "look_rounds": rounds if name == "llm_loop" else 0,
                          "brief": show_brief, "brief_version": wb.brief_version if show_brief else None,
                          "exemplars_version": 2 if exemplars else None,
                          "ex_min_sim": EX_MIN_SIM if exemplars else None})
    if exemplars:
        e = wb.call("exemplars", {"k": int(exemplars), "min_sim": EX_MIN_SIM})
        if e.is_error:
            rec["notes"].append(f"exemplars not available: {e.text[:200]}")
        else:
            rec["exemplars"] = _exemplar_info(session, e.data)
            sec, rec["config"]["exemplar_transfer"] = exemplar_section(session, (e.data or {}).get("exemplars") or [])
            ex_text = "\n" + sec + "\n" if sec else ""
            if not sec:
                rec["notes"].append(f"no close exemplar (topology similarity >= {EX_MIN_SIM}): no exemplar section")
    user = PLAN_REQUEST.format(
        name=session.name, deck=session.deck_text.strip(), brief_section=brief_section, base=base,
        plan=json.dumps(plan, indent=1),
        rationale=("Rationale and confidences of the proposal's decisions:\n" + rationale + "\n"
                   if rationale else "") + ex_text,
        drawn=wb.version_text(session.versions[base], plan=False), ops=_ops_help(("plan",)))
    data = ask_json(client, system, [Message("user", user)],
                    lambda d: _reply_problems(wb, d, "edits", ("plan",)), f"plan_edits:{session.name}", rec)
    cur = base
    if data is None:
        rec["fallbacks"].append({"step": "plan_edits", "error": _no_reply(rec, "plan_edits"), "used": "proposal"})
        rec["edits"], rec["n_edits"] = [], 0            # the matched random control then makes 0 edits
        say(f"[{session.name}] plan edits unusable: proposal kept")
    else:
        rec["edits"] = data["edits"]
        rec["n_edits"] = len(data["edits"])
        rec["plan_notes"] = data.get("notes", "")
        if data["edits"]:
            wb.actor = "llm"
            o = wb.call("apply_ops", {"base": base, "ops": data["edits"]})
            if o.version is not None and not o.is_error:
                cur = o.version
            else:
                rec["notes"].append(f"plan edits not applied: {o.text[:300]}")
    if name == "llm_loop":
        _look_fix(wb, client, system, rec, cur, rounds, budget)
    return _finish(wb, rec, t0)


def _no_reply(rec: dict, step: str) -> str:
    """Why a step got no usable reply: the infrastructure failure of that step, or the model's unusable replies."""
    ie = str(rec.get("infra_error") or "")
    return f"infrastructure failure: {ie}" if ie.startswith(step) else "no usable reply after the format retries"


def look_arrangement(wb: Workbench, idx: int, kinds=("plan", "edit")) -> dict:
    """The arrangement checks of version idx for the look -> fix request (LLM_SPEC R3; n2s.studio.arrangecheck):
    {mode, findings, summary, text}. mode (arrangecheck.plan_mode) says what operations of `kinds` can act on the
    version, and the suggested operations follow it: on a pinned plan orient and place (soft relations are refused
    there), on an engine plan orient and relate, on a drawing plan operations cannot redraw (a draft) the editor's
    flip and move. text = the request's '# Arrangement checks' section ('' without findings)."""
    from .arrangecheck import findings, findings_text, plan_mode

    s = wb.s
    mode, grid = plan_mode(s, idx, kinds)
    r = findings(s.drawing(idx), s.circuit, st=s.st, conv=load_conventions(), mode=mode, grid=grid,
                 pred=_prior_pred(s, wb.loaded_prior()))
    text = LOOK_ARRANGEMENT.format(findings=findings_text(r["findings"]), ops=ARRANGEMENT_OPS[mode]) \
        if r["findings"] else ""
    return {"mode": mode, "findings": r["findings"], "summary": r["summary"], "text": text}


def _look_fix(wb: Workbench, client, system: str, rec: dict, cur: int, rounds: int, budget: Budget,
              kinds=("plan", "edit"), check: bool = True, wiring: bool = False, verify: bool = False) -> int:
    """Up to `rounds` look -> fix rounds from version `cur` (llm_loop, llm_draft_loop): show the version (picture
    and findings) with its arrangement checks (look_arrangement; check=False: none, the request as before R3), ask
    for operations of `kinds` (ask_json: strict, one format retry while the per-pair cap MAX_MODEL_CALLS leaves a
    call for it, else stop with a fallback recorded), apply them as one new version, continue from it; "done" or an
    empty list ends the review after the ops. A round is skipped when the cap is reached. Each round records the
    arrangement findings it showed and how many of its operations were applied (n_applied; rec['n_look_ops_applied']
    sums them: the count draft_random_fix matches). Returns the last version made (or `cur`).

    K3' (round 8): `wiring` adds the measured wiring of the version under review (readability, wiring_text) to the
    request; `verify` keeps a round's version only when it is deliverable and reads no worse (reads_no_worse: no more
    crossings, no more bends) than the version it was made from. A version not kept is recorded (round 'kept' False,
    rec['loop_rejected']), the review goes on from the same version, and the next request says why. With `verify` the
    return value is the last version kept."""
    s = wb.s
    kinds = tuple(kinds)
    rec.setdefault("n_look_ops_applied", 0)
    rec.setdefault("loop_rejected", [])
    previous = ""
    cur_read = None
    for r in range(1, rounds + 1):
        if wb.actions >= budget.max_actions:
            rec["notes"].append(f"look-fix round {r} skipped: drawing budget spent")
            break
        left = MAX_MODEL_CALLS - n_answered(rec)
        if left <= 0:
            rec["notes"].append(f"look-fix round {r} skipped: the per-pair model-call cap ({MAX_MODEL_CALLS}) is "
                                "reached")
            break
        sh = wb.call("show", {"version": cur})
        arr = None
        if check:
            try:
                arr = look_arrangement(wb, cur, kinds)
            except Exception as e:  # noqa: BLE001 - the checks are an aid: a failure is recorded, the round goes on
                rec["notes"].append(f"look-fix round {r}: arrangement checks failed: {type(e).__name__}: "
                                    f"{str(e)[:200]}")
        wtext = ""
        if wiring or verify:
            try:
                cur_read = readability(s, cur)
                if wiring:
                    wtext = wiring_text(cur_read, verify=verify, previous=previous)
            except Exception as e:  # noqa: BLE001 - recorded; without a measurement nothing can be verified
                cur_read = None
                rec["notes"].append(f"look-fix round {r}: wiring not measured: {type(e).__name__}: {str(e)[:200]}")
        parts = [("text", LOOK_REQUEST.format(round=r, rounds=rounds, version=cur, shown=sh.text[:TEXT_CAP],
                                              arrangement=wtext + (arr["text"] if arr else ""),
                                              ops=_ops_help(kinds)))]
        parts += [("image", p) for p in sh.images]
        fix = ask_json(client, system, [Message("user", parts=parts)],
                       lambda d: _reply_problems(wb, d, "ops", kinds, extra=("done", "notes")),
                       f"look{r}:{s.name}", rec, retries=min(1, left - 1))
        if fix is None:
            rec["fallbacks"].append({"step": f"look{r}", "error": _no_reply(rec, f"look{r}"), "used": f"v{cur}"})
            break
        rnd = {"round": r, "base": cur, "ops": fix.get("ops"), "done": fix.get("done", False),
               "notes": fix.get("notes", ""), "version": None, "n_applied": 0}
        if arr is not None:
            rnd["arrangement"] = {"mode": arr["mode"], "summary": arr["summary"],
                                  "findings": [{k: f[k] for k in ("id", "code", "severity", "devices", "ops")}
                                               for f in arr["findings"]]}
        rec["rounds"].append(rnd)
        if fix.get("ops"):                     # the last fix comes with done = true: apply it, then stop
            wb.actor = "llm"
            o = wb.call("apply_ops", {"base": cur, "ops": fix["ops"]})
            rnd["n_applied"] = sum(1 for x in (o.data or {}).get("results") or [] if x.get("status") == "applied")
            rec["n_look_ops_applied"] += rnd["n_applied"]
            if o.version is not None and not o.is_error:
                rnd["version"] = o.version
                keep, why = True, ""
                if verify and o.version != cur:
                    keep, why, after = _verify_round(s, o.version, cur_read)
                    rnd["readability"] = {"before": _read_counts(cur_read), "after": _read_counts(after)}
                    rnd["kept"] = keep
                if keep:
                    cur = o.version
                    previous = ""
                else:
                    rnd["rejected"] = why
                    rec["loop_rejected"].append(o.version)
                    previous = LOOK_WIRING_REJECTED.format(round=r, new=o.version, why=why, version=cur)
            else:
                rnd["error"] = o.text[:300]
                rec["notes"].append(f"look-fix round {r}: no new version: {o.text[:300]}")
        if fix.get("done") or not fix.get("ops"):
            break
    return cur


def _last_deliverable(s, last, base):
    """`last` when it is deliverable, else its nearest deliverable ancestor up to `base` (an open loop's last version
    may fail the gate), else None."""
    i = last
    while i is not None:
        if s.versions[i].deliverable:
            return i
        if i == base:
            return None
        i = s.versions[i].parent
    return None


def _read_counts(r) -> dict | None:
    return {"crossings": r["crossings"], "bends": r["bends"]} if r else None


def _verify_round(s, new: int, base_read) -> tuple:
    """K3' acceptance of version `new` against the measured base: (keep, why not, the new version's readability)."""
    v = s.versions[new]
    if not v.deliverable:
        return False, "which is not deliverable (the gate failed)", None
    if base_read is None:
        return False, "and the version it was made from could not be measured", None
    try:
        after = readability(s, new)
    except Exception as e:  # noqa: BLE001 - not measurable: not kept
        return False, f"whose wiring could not be measured ({type(e).__name__})", None
    if reads_no_worse(after, base_read):
        return True, "", after
    parts = []
    if after["crossings"] > base_read["crossings"]:
        parts.append(f"crossings {base_read['crossings']} -> {after['crossings']}")
    if after["bends"] > base_read["bends"]:
        parts.append(f"bends {base_read['bends']} -> {after['bends']}")
    return False, "which reads worse (" + ", ".join(parts) + ")", after


# ===================================================================================================== draft arms
def draft_hints(proposal, max_lines: int = HINT_LINES, counts: dict | None = None) -> str:
    """The learned prior's decisions as hints for the draft, one line each with its confidence and evidence: every
    decision that is not a pairwise relation first (orientation, label nets, port sides: few, and the only hints of
    their kind), most confident first within each kind, then the relations by confidence until `max_lines` lines;
    the omitted ones are counted per kind in the last line. `counts` (a dict) receives {kind: {"shown", "total"}}.
    The proposal's own listing when it has no decision list. Text only: the draft never sees a picture of it."""
    if not isinstance(proposal, dict):
        return ""
    D = [d for d in proposal.get("decisions") or [] if isinstance(d, dict)]
    if not D:
        return proposal_rationale(proposal)
    order = {"orient": 0, "label": 1, "port_side": 2}
    conf = lambda d: float(d.get("confidence") or 0.0)
    rest = sorted((d for d in D if d.get("kind") != "relation"), key=lambda d: (order.get(d.get("kind"), 9), -conf(d)))
    rels = sorted((d for d in D if d.get("kind") == "relation"), key=lambda d: -conf(d))
    shown = (rest + rels)[:max_lines]
    L = []
    for d in shown:
        a = [str(x) for x in d.get("args") or []]
        kind = d.get("kind")
        if kind == "relation" and len(a) == 3:
            what = f"{a[0]} {a[1]} {a[2]}"
        elif kind == "orient" and len(a) >= 2:
            what = f"{a[0]} gate on the {a[1]} side" + (", drawn upside down" if a[2:] == ["True"] else "")
        elif kind == "label" and a:
            what = f"net {a[0]} drawn by name labels (not one wire tree)"
        elif kind == "port_side" and len(a) == 2:
            what = f"port {a[0]} on side {a[1]}"
        else:
            what = f"{kind} {' '.join(a)}"
        why = str(d.get("rationale") or "").strip()
        L.append(f"- {what} (confidence {conf(d):.2f})" + (f": {why}" if why else ""))
    tot: dict = {}
    for d in D:
        tot[str(d.get("kind"))] = tot.get(str(d.get("kind")), 0) + 1
    got: dict = {}
    for d in shown:
        got[str(d.get("kind"))] = got.get(str(d.get("kind")), 0) + 1
    if counts is not None:
        counts.update({kd: {"shown": got.get(kd, 0), "total": n} for kd, n in sorted(tot.items())})
    miss = {kd: n - got.get(kd, 0) for kd, n in tot.items() if n > got.get(kd, 0)}
    if miss:
        low = min((conf(d) for d in shown if d.get("kind") == "relation"), default=None)
        L.append("- ... not listed: " + ", ".join(f"{n} {kd}" for kd, n in sorted(miss.items()))
                 + (f" (confidence at most {low:.2f})" if low is not None and set(miss) == {"relation"} else ""))
    return "\n".join(L)


def confident_hints(proposal, min_conf: float = HINT_MIN_CONF, max_lines: int = HINT_LINES,
                    counts: dict | None = None) -> str:
    """The default hints of the draft (LLM_SPEC R5 (a)): the prior's pairwise relations with confidence >= min_conf,
    most confident first, at most max_lines, one line each with its confidence and evidence; no orientation, label or
    port-side decisions (the prior's are worse than Claude's own). `counts` receives {kind: {"shown", "total"}} for
    every kind of the proposal (only relations are ever shown). Empty when nothing is confident enough."""
    if not isinstance(proposal, dict):
        return ""
    D = [d for d in proposal.get("decisions") or [] if isinstance(d, dict)]
    conf = lambda d: float(d.get("confidence") or 0.0)
    rels = sorted((d for d in D if d.get("kind") == "relation" and conf(d) >= min_conf and
                   len(d.get("args") or []) == 3), key=lambda d: -conf(d))
    shown = rels[:max_lines]
    L = []
    for d in shown:
        a = [str(x) for x in d["args"]]
        why = str(d.get("rationale") or "").strip()
        L.append(f"- {a[0]} {a[1]} {a[2]} (confidence {conf(d):.2f})" + (f": {why}" if why else ""))
    if len(rels) > len(shown):
        L.append(f"- ... not listed: {len(rels) - len(shown)} more relations at confidence {min_conf:.2f} or more")
    if counts is not None:
        tot: dict = {}
        for d in D:
            tot[str(d.get("kind"))] = tot.get(str(d.get("kind")), 0) + 1
        counts.update({kd: {"shown": len(shown) if kd == "relation" else 0, "total": n} for kd, n in
                       sorted(tot.items())})
    return "\n".join(L)


def exemplar_section(session, exs: list) -> tuple[str, dict | None]:
    """The default exemplar section of the draft request (LLM_SPEC R5 (b)) from the exemplars tool's results (already
    at similarity >= EX_MIN_SIM): the top exemplar transferred onto the query's device names (n2s.transfer.
    transferred_grid: every device, its row, column and orientation in the exemplar's official drawing, the
    unmatched devices, port sides and label nets on the query's nets) under prompts.DRAFT_TRANSFER when the match
    covers C_MIN_COVERAGE of the circuit; the others (and the top one when its match is too thin) as the exemplars
    tool lists them, under DRAFT_OTHER_EXEMPLARS. ("", None) without exemplars. Returns (text, transfer record)."""
    from ..transfer import transferred_grid
    from .prompts import DRAFT_OTHER_EXEMPLARS, DRAFT_TRANSFER

    if not exs:
        return "", None
    parts, rest, info = [], list(exs), None
    try:
        t = transferred_grid(session, exs[0])
        info = {k: t[k] for k in ("exemplar", "sim", "coverage", "matched", "n_q")}
        info["shown"] = bool(t["text"])
        if t["text"]:
            parts.append(DRAFT_TRANSFER.format(grid=t["text"]))
            rest = rest[1:]
    except Exception as err:  # noqa: BLE001 - the exemplar's own grid is still shown
        info = {"exemplar": exs[0].get("id"), "shown": False, "error": f"{type(err).__name__}: {str(err)[:200]}"}
    if rest:
        parts.append(DRAFT_OTHER_EXEMPLARS.format(exemplars="\n\n".join(str(x.get("text") or "") for x in rest)))
    return "\n\n".join(parts), info


def _exemplar_info(session, data) -> list:
    """id, similarity and family of each exemplar shown, and whether it shares the query's family (never, by
    n2s.topo_sim.exemplars' exclusion; recorded so every run can be audited)."""
    try:
        from ..topo_sim import _family_of
    except Exception:  # noqa: BLE001 - the audit field is optional
        _family_of = lambda _pid: None
    fam = _family_of(getattr(session, "name", None))
    out = []
    for e in (data or {}).get("exemplars") or []:
        if isinstance(e, dict) and e.get("id"):
            ef = _family_of(e["id"])
            out.append({"id": e["id"], "sim": e.get("sim"), "split": e.get("split"), "family": ef,
                        "same_family": bool(fam and ef and fam == ef)})
    return out


def _draft_feedback(v) -> dict:
    """The gate's feedback on a draft version, as the direct baseline gives it (n2s.baselines.llm_direct7.run)."""
    c = v.checks or {}
    return {"named_ok": c.get("named_ok"), "isomorphic": c.get("iso"),
            "differences": c.get("diffs") or c.get("error"), "findings": c.get("findings")}


def _adherence_summary(adh) -> dict | None:
    """{decision type: {honoured, total}} of an ops.adherence readback (None without one)."""
    if adh is None:
        return None
    out: dict = {}
    for a in adh:
        t = str((a.get("decision") or {}).get("type") or "?")
        e = out.setdefault(t, {"honoured": 0, "total": 0})
        e["total"] += 1
        e["honoured"] += 1 if a.get("honoured") else 0
    return out


def exemplar_candidate(wb: Workbench, rec: dict, tag: str = "exemplarC", *, min_sim: float | None = None,
                       min_coverage: float | None = None, tiebreak: bool = True):
    """Candidate C (LLM_SPEC R1; n2s.transfer): the top dev exemplar's official arrangement re-keyed to this circuit,
    drawn by the engine (pinned) when the gate passes (sim >= C_MIN_SIM and match coverage >= C_MIN_COVERAGE). No
    model call: a driver-level step like import_sch (actor 'exemplar', provenance tool draw_plan with 'from' naming
    the exemplar; it spends no drawing action of the budget). Records rec['exemplar_c'] (exemplar id, sim, coverage,
    gate, why not, the device map, the plan's dropped items, the version and its pin report). Returns the version
    index, or None (gate failed, no plan, or the engine failed: recorded). min_sim / min_coverage / tiebreak=False
    (the matcher without its coherence step) are for offline measurement only (scripts/r7/exemplar_c_offline.py)."""
    from ..transfer import C_MIN_COVERAGE, C_MIN_SIM, exemplar_transfer
    from .draft import sanitize_plan

    s = wb.s
    t0 = time.time()
    gate = {"min_sim": C_MIN_SIM if min_sim is None else float(min_sim),
            "min_coverage": C_MIN_COVERAGE if min_coverage is None else float(min_coverage)}
    ent = rec["exemplar_c"] = {"gate": gate, "gated": False, "version": None, "deliverable": False}
    try:
        t = exemplar_transfer(s, min_sim=gate["min_sim"], min_coverage=gate["min_coverage"], tiebreak=tiebreak)
    except Exception as e:  # noqa: BLE001 - no transfer: no candidate C, recorded
        ent["error"] = f"{type(e).__name__}: {str(e)[:300]}"
        rec["notes"].append(f"candidate C not made: {ent['error']}")
        return None
    ex, m = t.get("exemplar") or {}, t.get("match") or {}
    ent.update({"gated": t["gated"], "why": t["why"], "exemplar_id": ex.get("id"), "sim": ex.get("sim"),
                "coverage": m.get("coverage"), "exemplar": ex, "match": m, "dmap": t.get("dmap")})
    if not t["gated"]:
        ent["t_s"] = round(time.time() - t0, 2)
        return None
    plan, dropped = sanitize_plan(s, t["plan"])
    ent["plan_dropped"] = dropped
    actor, wb.actor = wb.actor, "exemplar"
    try:
        v = wb.draw_plan(plan, tag, src=f"exemplar {ex.get('id')} (sim {ex.get('sim')}, coverage {m.get('coverage')})")
    except Exception as e:  # noqa: BLE001 - the engine could not draw it: no candidate C, recorded
        ent["error"] = f"{type(e).__name__}: {str(e)[:300]}"
        rec["notes"].append(f"candidate C not drawn: {ent['error']}")
        return None
    finally:
        wb.actor = actor
    ent.update({"version": v.idx, "deliverable": v.deliverable, "rung": v.rung,
                "pin": {k: x for k, x in (v.metrics.get("pin") or {}).items() if k != "slots"},
                "t_s": round(time.time() - t0, 2)})
    return v.idx


def mirror_candidate(wb: Workbench, rec: dict, base: int, plan: dict, tag: str = "draftBm"):
    """B' (LLM_SPEC R2; n2s.studio.arrangecheck): candidate B's pinned plan with the gate side set per pair of
    side-by-side same-kind transistors whose drawn facing breaks the mirror rule (sym_report on B's read-back drawing),
    drawn by the engine as a child of B. No model call: a driver-level step like candidate C (actor 'framework',
    provenance tool draw_plan with `from` naming the post-pass; it spends no drawing action of the budget). Records
    rec['draft']['mirror'] (findings, conflicts not flipped, the gate sides set, the version). Returns the version
    index, or None (no finding to apply, or the engine failed: recorded)."""
    from .arrangecheck import mirror_plan, sym_report

    s = wb.s
    ent = rec["draft"]["mirror"] = {"base": base, "version": None, "deliverable": False}
    try:
        rep = sym_report(s.drawing(base), s.circuit)
    except Exception as e:  # noqa: BLE001 - no check: no B', recorded
        ent["error"] = f"{type(e).__name__}: {str(e)[:300]}"
        rec["notes"].append(f"B' not made: {ent['error']}")
        return None
    keep = ("a", "b", "kind", "row", "relation", "gates", "drawn", "want", "flip")
    ent.update({"pairs": len(rep["pairs"]), "findings": [{k: f[k] for k in keep} for f in rep["findings"]],
                "conflicts": [{**{k: f[k] for k in keep[:-1]}, "clash": f["clash"]} for f in rep["conflicts"]]})
    p2, applied = mirror_plan(plan, rep["findings"])
    ent["applied"] = applied
    if not applied:
        return None
    actor, wb.actor = wb.actor, "framework"
    try:
        v = wb.draw_plan(p2, tag, parent=base, src=f"v{base} + mirror post-pass (arrangecheck.sym_neighbours: "
                                                   f"{len(applied)} gate sides)")
    except Exception as e:  # noqa: BLE001 - the engine could not draw it: no B', recorded
        ent["error"] = f"{type(e).__name__}: {str(e)[:300]}"
        rec["notes"].append(f"B' not drawn: {ent['error']}")
        return None
    finally:
        wb.actor = actor
    ent.update({"version": v.idx, "deliverable": bool(v.deliverable), "rung": v.rung})
    return v.idx


def run_exemplar_copy(wb: Workbench, rec: dict, t0: float, seed: int = 0) -> dict:
    """The LLM-free arm exemplar_copy: candidate C when the gate passes and it is deliverable, else the rules engine
    (an empty plan, as run_fixed's rules arm). Separates C's gain from Claude's in the draft arms (LLM_SPEC R1)."""
    from ..transfer import C_MIN_COVERAGE, C_MIN_SIM

    s = wb.s
    rec["config"].update({"c_gate": {"min_sim": C_MIN_SIM, "min_coverage": C_MIN_COVERAGE},
                          "fallback": "rules (empty plan)"})
    C = exemplar_candidate(wb, rec)
    final, how = None, None
    if C is not None and s.versions[C].deliverable:
        final, how = C, "C"
    else:
        wb.actor = "rules"
        o = wb.call("draw_plan", {"plan": {}, "tag": "rules", "seed": seed})
        if o.version is not None and s.versions[o.version].deliverable:
            final, how = o.version, "rules"
        elif o.is_error:
            rec["notes"].append(f"rules fallback not drawn: {o.text[:300]}")
    rec["delivered_from"] = how
    if final is not None:
        wb.actor = "selection"
        o = wb.call("finalize", {"version": final})
        if o.is_error:
            rec["error"] = o.text
    return _finish(wb, rec, t0, select=False)


def random_fix(wb: Workbench, rec: dict, base: int, n: int, seed: int = 0, verify: bool = False) -> int:
    """draft_random_fix's operations (the matched control of llm_draft_loop's look -> fix): random operations that
    can act on version `base` (arrangecheck.plan_mode: a draft takes editor operations only, a pinned plan no soft
    relations), applied until `n` of them are APPLIED - the count the loop applied (n_look_ops_applied) - or
    RANDOM_FIX_TRIES apply_ops calls are spent; each call continues from the newest version, as look -> fix rounds do.
    Records edits (every operation tried, with its status), n_edits (the target) and n_edits_applied. Returns the
    number applied. With `verify` (K3', the loop's acceptance) a call's version is kept only when it is deliverable
    and reads no worse than the version it was made from; the next call continues from the last version kept
    (rec['random_fix']['last'])."""
    from .arrangecheck import plan_mode

    s = wb.s
    mode, _grid = plan_mode(s, base, ("plan", "edit"))
    kinds = ("edit",) if mode == "draft" else ("plan", "edit")
    rec.update({"edits": [], "n_edits": n, "n_edits_applied": 0, "random_fix": {"mode": mode, "kinds": list(kinds),
                                                                                  "calls": 0, "verify": verify,
                                                                                  "rejected": []}})
    cur, done = base, 0
    rec["random_fix"]["last"] = cur
    for t in range(RANDOM_FIX_TRIES if n > 0 else 0):
        try:
            ops = random_edit_ops(s, n - done, seed + 1000 * t, kinds=kinds, pinned=mode == "pinned")
        except ModuleUnavailable as e:
            rec["fallbacks"].append({"step": "random_fix", "error": str(e), "used": f"v{cur}"})
            break
        if not ops:
            break
        wb.actor = "random"
        o = wb.call("apply_ops", {"base": cur, "ops": ops})
        rec["random_fix"]["calls"] += 1
        res = (o.data or {}).get("results") or []
        st = {json.dumps(x.get("op"), sort_keys=True, default=str): x.get("status") for x in res}
        rec["edits"] += [{**op, "status": st.get(json.dumps(op, sort_keys=True, default=str))} for op in ops]
        done += sum(1 for x in res if x.get("status") == "applied")
        if o.version is not None and not o.is_error:
            keep = True
            if verify and o.version != cur:
                try:
                    keep, why, _after = _verify_round(s, o.version, readability(s, cur))
                except Exception as e:  # noqa: BLE001 - the base not measurable: not kept
                    keep, why = False, f"not measured ({type(e).__name__})"
                if not keep:
                    rec["random_fix"]["rejected"].append({"version": o.version, "why": why})
            if keep:
                cur = o.version
                rec["random_fix"]["last"] = cur
        elif o.is_error:
            rec["notes"].append(f"random operations: no new version: {o.text[:300]}")
        if done >= n:
            break
    rec["n_edits_applied"] = done
    if done < n:
        rec["notes"].append(f"random operations: {done} of the matched {n} applied after "
                            f"{rec['random_fix']['calls']} apply_ops calls")
    return done


def run_draft(wb: Workbench, client, rec: dict, name: str, knobs=(), t0: float | None = None, *,
              rounds: int = LOOK_ROUNDS, exemplars: int | None = None, repair: int | None = None,
              n_edits: int | None = None, seed: int = 0, say=None) -> dict:
    """The draft arms and their random control (module docstring; LLM_DESIGN.md section 6) on a fresh Workbench.
    Use run_fixed."""
    from ..baselines.llm_direct7 import (
        XSCHEM_FORMAT,
        _extract_sch,
        instance_attributes,
        label_only_finding,
        symbol_table,
    )
    from .draft import plan_from_drawing, sanitize_plan

    t0 = time.time() if t0 is None else t0
    s, budget = wb.s, wb.budget
    say = say or (lambda *_: None)
    k_ex = 0 if "noex" in knobs else int(DRAFT_EXEMPLARS if exemplars is None else exemplars)
    n_rep = 0 if "norepair" in knobs else int(REPAIR_ROUNDS if repair is None else repair)
    realise = name != "draft_only" and "norealise" not in knobs
    learned = "learnsel" in knobs            # the learned selection score (as at 83eefe70); default: K4' guard
    guard = not learned and "nosel" not in knobs
    verify = not learned and "openloop" not in knobs      # K3' acceptance of look -> fix rounds
    loop = name in ("llm_draft_loop", "draft_random_fix")
    check = "nocheck" not in knobs           # LLM_SPEC R3: arrangement checks in the repair and the look -> fix
    # round 8 (results/r7/brief_verdict/): no analysis brief in the draft request by default (v2 - none +0.003 n.s.,
    # its statements followed without it in 88.9% of cases); -brief2 / -briefv1 show version 2 / 1 as exploration
    # arms; -nobrief (no brief) is the default and stays accepted
    show_brief = bool({"brief2", "briefv1"} & set(knobs))
    if "briefv1" in knobs:               # LLM_SPEC R5: the version-1 brief (n2s.studio.brief.brief) instead of brief2
        wb.brief_version = 1
    if "noprior" in knobs:               # no learned prior anywhere in this arm: no hints, no prior term in selection
        wb._prior = None
        wb.prior_note = "-noprior: the learned prior is not used in this arm"
    cfg = rec.setdefault("config", {"arm": name, "knobs": list(knobs)})
    cfg.update({"prior_hints": "noprior" not in knobs, "house_rules": "norules" not in knobs,
                "brief": show_brief, "brief_version": wb.brief_version if show_brief else None,
                "exemplars_k": k_ex, "repair_rounds": n_rep, "realise": realise,
                "plan_attached": realise,
                "look_kinds": (["plan", "edit"] if realise else ["edit"]) if name == "llm_draft_loop" else [],
                "selection": NO_SELECTION.get(name) or (
                    "learned" if learned else
                    (f"guard: B unless it has more crossings than A or more than {GUARD_BEND_RATIO} A + "
                     f"{GUARD_BEND_SLACK} bends; the loop works on B and its last kept version faces the guard")
                    if guard else "fixed: B if deliverable else A; the loop delivers its last kept version"),
                "look_rounds": rounds if name == "llm_draft_loop" else 0,
                "look_verify": verify if loop else None,
                "look_wiring": (not learned) if name == "llm_draft_loop" else None,
                "prior_in_selection": wb.loaded_prior() is not None and learned and name not in NO_SELECTION,
                "b_min_coverage": B_MIN_COVERAGE,
                "mirror": MIRROR_POLICY if realise and "nomirror" not in knobs else None,
                "arrangement_checks": check})
    copy_c = name in C_ARMS and "copy" in knobs
    policy = "prefer_c" if "copyprefer" in knobs else C_POLICY
    cfg.update({"exemplar_copy": copy_c, "c_policy": policy if copy_c else None})
    if copy_c:
        from ..transfer import C_MIN_COVERAGE, C_MIN_SIM
        cfg["c_gate"] = {"min_sim": C_MIN_SIM, "min_coverage": C_MIN_COVERAGE}

    # ---------------------------------------------------------------- the engineer's context
    wb.actor = "framework"
    rules = "" if "norules" in knobs else _house_rules(wb, rec)
    cfg.update(rules_fields(rules))
    brief_text = hints = ex_text = ""
    ex_info: list = []
    if cfg["brief"]:
        b = wb.call("brief")
        if b.is_error:
            rec["notes"].append(f"brief not available: {b.text[:200]}")
        else:
            brief_text = b.text
    hints_v = 1 if "hintsv1" in knobs else 2
    if cfg["prior_hints"]:
        o = wb.call("propose")
        if o.is_error:
            rec["fallbacks"].append({"step": "propose", "error": o.text[:400], "used": "no prior hints"})
        else:
            counts: dict = {}
            hints = (draft_hints if hints_v == 1 else confident_hints)(wb.proposal, counts=counts)
            cfg["hints_shown"] = counts
        cfg["hints_version"] = hints_v
    ex_v = 1 if "exv1" in knobs else 2
    if k_ex:
        cfg.update({"exemplars_version": ex_v, "ex_min_sim": None if ex_v == 1 else EX_MIN_SIM})
        e = wb.call("exemplars", {"k": k_ex} if ex_v == 1 else {"k": k_ex, "min_sim": EX_MIN_SIM})
        if e.is_error:
            rec["notes"].append(f"exemplars not available: {e.text[:200]}")
        else:
            ex_info = _exemplar_info(s, e.data)
            if any(x["same_family"] for x in ex_info):
                rec["notes"].append("EXEMPLAR FAMILY EXCLUSION VIOLATED: an exemplar shares the query's family")
            if ex_v == 1:
                ex_text = e.text
            else:
                ex_text, cfg["exemplar_transfer"] = exemplar_section(s, (e.data or {}).get("exemplars") or [])
                if not ex_text:
                    rec["notes"].append(f"no close exemplar (topology similarity >= {EX_MIN_SIM}): no exemplar "
                                        "section")
    user, sections = draft_request(s.deck_text, symbol_table(s.circuit), instance_attributes(s.circuit),
                                   XSCHEM_FORMAT, rules=rules, brief=brief_text, hints=hints, exemplars=ex_text,
                                   hints_version=hints_v, exemplars_version=ex_v)
    cfg.update({"prompt_sections": sections, "prompt_chars": len(user), "system_chars": len(DRAFT_SYSTEM)})
    (Path(s.out) / "draft_request.txt").write_text(f"{DRAFT_SYSTEM}\n\n===== user =====\n\n{user}", encoding="utf-8")
    d = rec["draft"] = {"rounds": [], "versions": [], "exemplars": ex_info}

    # ---------------------------------------------------------------- draft + repair (as llm_direct7.run)
    wb.actor = "llm"
    ddir = Path(s.out) / "drafts"
    ddir.mkdir(parents=True, exist_ok=True)
    msgs = [Message("user", user)]
    prev = None
    for k in range(n_rep + 1):
        step = "draft" if k == 0 else f"repair{k}"
        tag = f"{step}:{s.name}"
        r = _complete(client, ModelRequest(system=DRAFT_SYSTEM, messages=msgs, json_output=True, tag=tag,
                                           max_tokens=DRAFT_MAX_TOKENS, meta={"step": step, "arm": rec["arm"]}),
                      rec, tag, 0)
        if infra_error(r) is not None:           # not the model's mistake: no repair round is spent on it
            d["rounds"].append({"round": k, "step": step, "ok": False, "error": r.error, "infra_error": True,
                                "version": None})
            rec["notes"].append(f"{step}: infrastructure failure after {INFRA_RETRIES} retries ({r.error}); the "
                                "draft stops")
            break
        sch = _extract_sch(r)
        notes = r.data.get("notes") if isinstance(r.data, dict) and isinstance(r.data.get("notes"), str) else None
        ent = {"round": k, "step": step, "ok": r.ok, "error": r.error, "sch_chars": len(sch or ""),
               "notes": notes, "version": None, "cached": bool(r.cached)}
        d["rounds"].append(ent)
        if not sch:
            msgs = msgs + [Message("assistant", r.text or ""), Message("user", DRAFT_NO_SCH)]
            continue
        path = ddir / f"draft{k}.sch"
        path.write_text(sch, encoding="utf-8")
        try:
            v = wb.import_sch(path, tag=f"draft{k}", parent=prev, source="llm")
        except Exception as e:  # noqa: BLE001 - an unreadable file is the model's to fix
            err = f"{type(e).__name__}: {str(e)[:300]}"
            ent["unreadable"] = err
            msgs = msgs + [Message("assistant", r.text or ""), Message("user", DRAFT_UNREADABLE.format(error=err))]
            continue
        prev = ent["version"] = v.idx
        ent.update({"deliverable": v.deliverable, "named_ok": (v.checks or {}).get("named_ok"),
                    "iso": (v.checks or {}).get("iso"), "n_diffs": len((v.checks or {}).get("diffs") or [])})
        d["versions"].append(v.idx)
        # LLM_SPEC R3, as LLM-direct (llm_direct7.run): a label-only file (more than half of the wireable devices
        # reached only through labels) is sent back while a repair round is left, deliverable or not
        lo = label_only_finding(s, v) if check and k < n_rep else None
        if lo is not None:
            ent["label_only"] = True
        if (v.deliverable and lo is None) or k == n_rep:
            break
        imgs = [Path(v.png).read_bytes()] if v.png and Path(v.png).exists() else []
        if v.deliverable:
            msgs = msgs + [Message("assistant", r.text or ""),
                           Message("user", DRAFT_LABEL_ONLY.format(feedback=lo), images=imgs)]
            continue
        fb = _draft_feedback(v)
        if lo is not None:
            fb["arrangement"] = [lo]
        msgs = msgs + [Message("assistant", r.text or ""),          # a new list: each request keeps its own turns
                       Message("user", DRAFT_REPAIR.format(feedback=json.dumps(fb, default=str)[:4000]),
                               images=imgs)]
    drafts = d["versions"]
    A = next((i for i in reversed(drafts) if s.versions[i].deliverable), None)
    src = A if A is not None else next((i for i in reversed(drafts)
                                        if (Path(s.versions[i].dir) / "drawing.json").exists()), None)
    d.update({"A": A, "plan_source": src})

    def checkpoint(idx):
        v = s.versions[idx] if idx is not None else None
        return {"version": idx, "sha": v.sha if v is not None else None,
                "deliverable": bool(v is not None and v.deliverable),
                "last": len(s.versions) - 1 if s.versions else None, "n_candidates": len(s.versions),
                "spent": spent(rec, t0, wb), **({"infra_error": rec["infra_error"]} if rec.get("infra_error") else {})}

    cps = {"draft_only": checkpoint(A)}

    # ---------------------------------------------------------------- the draft's layout intent -> candidate B
    plan = None
    if src is not None:
        try:
            raw = plan_from_drawing(s.drawing(src), s.circuit, pin=True)   # the draft's slots kept (pinplace)
            if "lpfirst" in knobs:            # K2 fix off: the draft's label nets may roll back to wires
                raw.pop("label_pitch", None)
            plan, d["plan_dropped"] = sanitize_plan(s, raw)
        except Exception as e:  # noqa: BLE001 - no intent: no candidate B, recorded
            rec["notes"].append(f"draft plan not extracted from v{src}: {type(e).__name__}: {str(e)[:200]}")
            plan = None
        if plan is not None:
            devs = {x.name for x in s.circuit.devices}
            placed = (set(plan.get("rows") or {}) | set(plan.get("cols") or {})) & devs
            frac = len(placed) / len(devs) if devs else 0.0
            d["coverage"] = {"placed": len(placed), "devices": len(devs), "fraction": round(frac, 4)}
            if frac < B_MIN_COVERAGE:
                why = (f"the draft plan of v{src} places {len(placed)} of the circuit's {len(devs)} devices "
                       f"(coverage {frac:.2f} < {B_MIN_COVERAGE}): too little layout intent for a candidate B")
                rec["notes"].append(why)
                d["plan_rejected"] = {"why": why, "plan": plan}
                plan = None
    if plan is not None:
        d["plan"] = plan
        d["plan_attached_to"] = []
        if realise:                           # plan ops on the draft re-realise its intent, not an empty plan
            v = s.versions[src]
            v.plan = copy.deepcopy(plan)
            wb._record(v, "import_sch", base=v.parent, plan_attached="the draft's layout intent "
                                                                      "(draft.plan_from_drawing, sanitised)")
            d["plan_attached_to"] = [src]
    B = None
    if realise and plan is not None:
        # the plan attached to v[src] (pin keys included: they are not in the model-facing draw_plan schema)
        o = wb.call("draw_plan", {"from": f"v{src}", "tag": "draftB", "parent": src})
        if o.is_error or o.version is None:
            rec["notes"].append(f"candidate B not drawn: {o.text[:300]}")
        else:
            B = o.version
            d["B_pin"] = {k: v for k, v in (s.versions[B].metrics.get("pin") or {}).items() if k != "slots"}
            d["plan_pinned"] = plan.get("pin") is True
            try:                               # how much of the draft's intent the engine kept (read back)
                d["B_adherence"] = _adherence_summary(_mod("ops").annotate_adherence(s, s.versions[B]))
            except Exception as e:  # noqa: BLE001 - the readback is a diagnostic, never a crash
                d["B_adherence"] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
    elif realise:
        rec["notes"].append("candidate B not drawn: the draft gave no readable drawing with enough layout intent")
    if B is not None and cfg["mirror"]:        # B' (LLM_SPEC R2): replaces B when it is deliverable
        Bm = mirror_candidate(wb, rec, B, plan)
        if Bm is not None and s.versions[Bm].deliverable:
            d["B_unmirrored"], B = B, Bm
    d["B"] = B

    # ---------------------------------------------------------------- A or B
    prior = wb.loaded_prior()
    scores = {key: score_version(s, s.versions[i], prior=prior) for key, i in (("A", A), ("B", B)) if i is not None}
    ok = {key: x for key, x in scores.items() if x["deliverable"] and x["score"] is not None}
    reads = {}
    if not learned:                           # K4': measured on the saved files
        for key in ok:
            try:
                reads[key] = readability(s, ok[key]["version"])
            except Exception as e:  # noqa: BLE001 - recorded; an unmeasured candidate is not preferred by the guard
                rec["notes"].append(f"readability of {key} not measured: {type(e).__name__}: {str(e)[:200]}")
    if learned:
        win = max(ok, key=lambda key: (ok[key]["score"], -ok[key]["version"])) if ok else None
    elif guard and "A" in ok and "B" in ok:
        win = "B" if "A" in reads and "B" in reads and guard_admits(reads["B"], reads["A"]) else "A"
        if "A" not in reads and "B" in reads:
            win = "B"
    else:
        win = "B" if "B" in ok else ("A" if "A" in ok else None)
    chosen = ok[win]["version"] if win else None
    rec["selection"] = {"how": "learned" if learned else ("guard" if guard else "fixed"), "candidates": scores,
                        "winner": win, "version": chosen,
                        **({"readability": {k: _read_counts(r) for k, r in reads.items()}} if reads else {})}
    if scores:
        record_selection(s, list(scores.values()), chosen,
                         how="draft_AB" + ("" if learned else ("_guard" if guard else "_fixed")))
    b_ok = B is not None and s.versions[B].deliverable
    if realise:
        cps["draft_plan_only"] = checkpoint(B if b_ok else None)
    cps["llm_draft"] = checkpoint(chosen)

    # ---------------------------------------------------------------- candidate C (LLM_SPEC R1; no model call)
    C = None
    pick = chosen                              # the arm's own choice once C is in (without C: the A / B choice)
    if copy_c:
        wb.actor = "framework"
        C = exemplar_candidate(wb, rec)
        d["C"] = C
        sc = dict(scores)
        if C is not None:
            sc["C"] = score_version(s, s.versions[C], prior=prior)
        picks = {p: policy_pick(sc, p, learned) for p in C_POLICIES}
        rec["selection_c"] = {"policy": policy, "how": "learned" if learned else "fixed", "candidates": sc,
                              "picks": picks, "C": C,
                              "C_deliverable": bool(C is not None and s.versions[C].deliverable)}
        record_selection(s, list(sc.values()), picks[policy]["version"],
                         how=f"draft_ABC_{policy}" + ("" if learned else "_fixed"))
        pick = picks[policy]["version"]
        for p, dname in C_DERIVED.items():
            cps[dname] = checkpoint(picks[p]["version"])

    # ---------------------------------------------------------------- deliver (+ look -> fix, or its random control)
    if loop:
        if learned:                            # as at 83eefe70: the loop works on the selection's pick
            base = pick if pick is not None else (B if B is not None else (drafts[-1] if drafts else None))
        else:                                  # K3': the loop works on the fidelity candidate B' (else on A)
            base = B if b_ok else (pick if pick is not None else (drafts[-1] if drafts else None))
        rec["loop_base"] = base
        last = base
        if base is None:
            rec["notes"].append("no look-fix: the draft gave no readable drawing")
        elif name == "llm_draft_loop":
            wb.actor = "llm"
            last = _look_fix(wb, client, engineer_system(budget, rules=rules or None), rec, base, rounds, budget,
                             kinds=cfg["look_kinds"], check=check, wiring=not learned, verify=verify)
            rec["n_look_ops"] = sum(len(x.get("ops") or []) for x in rec["rounds"])
        else:                                  # draft_random_fix: as many APPLIED random operations as the loop's
            if n_edits is None:
                n_edits = 0
                rec["notes"].append("n_edits not given (the matched llm_draft_loop count): 0 random operations")
            random_fix(wb, rec, base, int(n_edits), seed, verify=verify)
            last = rec.get("random_fix", {}).get("last", base)
        # a version the arm's policy replaced (B_unmirrored: B' took its place) is never a final candidate, so the
        # loop arms choose from the candidates llm_draft has plus their look -> fix versions (review r7-llm)
        replaced = [d["B_unmirrored"]] if d.get("B_unmirrored") is not None else []
        if learned:
            fv = select_policy(s, policy, C, prior=prior, record=True, exclude=replaced) if copy_c else \
                select_version(s, prior=prior, record=True, exclude=replaced)
            final = fv.idx if fv is not None else None
            how = ("learned" + (f", C policy {policy}" if copy_c else ""))
        else:
            final = _last_deliverable(s, last, base)
            how = "the loop's last kept version" if verify else "the loop's last deliverable version"
            if guard and final is not None and base == B and A is not None and s.versions[A].deliverable \
                    and final != A:
                try:
                    rl, ra = readability(s, final), readability(s, A)
                    admitted = guard_admits(rl, ra)
                    rec["final_guard"] = {"version": final, "A": A, "read": _read_counts(rl), "read_A":
                                          _read_counts(ra), "admitted": admitted}
                except Exception as e:  # noqa: BLE001 - not measurable: the loop's version stays
                    admitted = True
                    rec["notes"].append(f"final guard not measured: {type(e).__name__}: {str(e)[:200]}")
                if not admitted:
                    final = A
                how += "; guard against A" + ("" if admitted else ": A (B's lineage reads worse)")
        rec["final_selection"] = {"how": how, "version": final, "excluded": replaced}
    else:
        final = {"draft_only": A, "draft_plan_only": B if b_ok else None, "llm_draft": chosen}[name]
    if final is not None:
        wb.actor = "selection"
        o = wb.call("finalize", {"version": final})
        if o.is_error:
            rec["error"] = o.text
    suffix = "".join("-" + x for x in knobs)
    if name == "llm_draft_loop":
        cps["llm_draft_loop"] = checkpoint(final)
        rec["derived"] = {a: {"arm": a + suffix, **cp} for a, cp in cps.items()}
    elif name == "llm_draft" and copy_c:      # the A / B arm itself, plus C under both policies from the same run
        rec["derived"] = {a: {"arm": a + suffix, **cps[a]} for a in C_DERIVED.values()}
    say(f"[{s.name}] {rec['arm']}: A={A} B={B} C={C} chosen={chosen} pick={pick} final={final}")
    out = _finish(wb, rec, t0, select=False)
    if name == "llm_draft" and copy_c:        # llm_draft's own candidates are A and B; C belongs to llm_draft+C
        out["n_candidates"] = cps["llm_draft"]["n_candidates"]
        (Path(s.out) / "run.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    return out


# ===================================================================================================== API agent
def _view(msgs: list) -> list:
    """The conversation as sent: only the latest tool result keeps its pictures (older ones keep the text, which
    names the picture's path), so the context does not grow by one image per version."""
    from dataclasses import replace

    last = max((i for i, m in enumerate(msgs) if m.tool_results), default=-1)
    return [m if i == last or not m.tool_results else
            replace(m, tool_results=[replace(tr, images=[]) for tr in m.tool_results]) for i, m in enumerate(msgs)]


def run_agent_api(session, client, budget: Budget | None = None, *, prior=None, max_turns: int | None = None,
                  task: str | None = None, log=None) -> dict:
    """Native tool-calling loop: the model calls the workbench tools until it finalizes (or stops, or runs out of
    turns); a session it leaves unfinalized is finalized by the selection score (recorded)."""
    t0 = time.time()
    budget = budget or Budget()
    wb = Workbench(session, budget, prior=prior, actor="llm")
    rec = _new_record(session, "agent_api", "agent_api", budget)
    rules = ""
    try:
        rules = str(_mod("brief").house_rules())
    except Exception as e:  # noqa: BLE001
        rec["notes"].append(f"house rules not available: {type(e).__name__}")
    system = engineer_system(budget, rules=rules)
    msgs = [Message("user", task or agent_task(session.name, session.deck_text))]
    tools = wb.specs()
    turns = max_turns or (budget.max_calls + 2)
    turn = 0
    for turn in range(1, turns + 1):
        r = client.complete(ModelRequest(system=system, messages=_view(msgs), tools=tools, json_output=False,
                                         tag=f"agent{turn}:{session.name}"))
        rec["model_calls"].append(_call_record(r, f"agent{turn}", 0))
        _usage_add(rec["usage"], r)
        if not r.ok:
            rec["error"] = f"model call failed: {r.error}"
            break
        msgs.append(Message("assistant", r.text or "", tool_calls=list(r.tool_calls)))
        if not r.tool_calls:
            break
        results = []
        for tc in r.tool_calls:
            o = wb.call(tc.name, tc.input if isinstance(tc.input, dict) else {})
            text = o.text if len(o.text) <= TEXT_CAP else o.text[:TEXT_CAP] + "\n...[truncated]"
            results.append(ToolResult(tc.id, text, list(o.images), o.is_error))
        msgs.append(Message("user", "", tool_results=results))
        if wb.finalized is not None:
            break
    rec["turns"] = turn
    rec["finalized_by"] = "agent" if wb.finalized is not None else "driver"
    return _finish(wb, rec, t0)


# ===================================================================================================== Claude Code
def mcp_config(deck, out, budget: Budget | None = None, python: str | None = None, name: str | None = None) -> dict:
    """The MCP configuration of one job: server 'n2s' = n2s.studio.mcp_server over the deck and the job directory."""
    budget = budget or Budget()
    src = Path(__file__).resolve().parents[2]
    args = ["-m", "n2s.studio.mcp_server", "--deck", str(Path(deck).resolve()), "--out", str(Path(out).resolve()),
            "--budget", str(budget.max_actions), "--max-calls", str(budget.max_calls)]
    if name:
        args += ["--name", name]
    env = {"PYTHONPATH": str(src)}
    import os

    for key in ("N2S_XSCHEM", "N2S_NETGEN", "XSCHEM_SHAREDIR", "N2S_CPSAT_WORKERS", "N2S_CPSAT_DET",
                "PYTHONHASHSEED"):
        if os.environ.get(key):
            env[key] = os.environ[key]
    return {"mcpServers": {"n2s": {"type": "stdio", "command": python or sys.executable, "args": args, "env": env}}}


def _claude_code_client(profile: str | None, client=None):
    from ..model.providers import ClaudeCodeClient

    if client is None:
        from ..model.client import client_for_profile, resolve_profile

        client = client_for_profile(resolve_profile(profile or "claude-code-agent"))
    inner = client
    while not isinstance(inner, ClaudeCodeClient) and hasattr(inner, "inner"):
        inner = inner.inner
    if not isinstance(inner, ClaudeCodeClient):
        raise TypeError(f"profile {profile!r} is not a Claude Code profile (provider {getattr(inner, 'provider', '?')})")
    return inner


def claude_code_command(deck, out, budget: Budget | None = None, profile: str | None = "claude-code-agent", *,
                        client=None, max_turns: int | None = None, mcp_config_path=None) -> dict:
    """What run_agent_claude_code runs, without running it: {cmd, mcp_config, system, prompt, allowed_tools}."""
    budget = budget or Budget()
    cc = _claude_code_client(profile, client)
    out = Path(out).resolve()
    cfg = mcp_config(deck, out, budget)
    allowed = ["mcp__n2s__*", f"Read({out}/**)"]
    notes = []
    try:
        rules = str(_mod("brief").house_rules())
    except Exception as e:  # noqa: BLE001 - the agent can still read them with the house_rules tool
        rules = ""
        notes.append(f"house rules not in the system prompt: {type(e).__name__}: {str(e)[:160]}")
    system = engineer_system(budget, rules=rules)
    deck_text = Path(deck).read_text(encoding="utf-8", errors="replace")
    name = Path(deck).parent.name if Path(deck).name == "input.sp" else Path(deck).stem
    prompt = agent_task(name, deck_text, mcp=True)
    turns = max_turns or (budget.max_calls + 5)
    cmd = cc.build_command(system, max_turns=turns, mcp_config_path=mcp_config_path or (out / "mcp_config.json"),
                           strict_mcp_config=True, allowed_tools=allowed, tools=["Read"])
    return {"cmd": cmd, "mcp_config": cfg, "system": system, "prompt": prompt, "allowed_tools": allowed,
            "max_turns": turns, "client": cc, "notes": notes}


def run_agent_claude_code(deck, out, budget: Budget | None = None, profile: str | None = "claude-code-agent", *,
                          client=None, max_turns: int | None = None, timeout: float | None = None,
                          dry_run: bool = False) -> dict:
    """Claude Code (subscription) draws the job through the MCP server: one headless `claude -p` run whose tools
    are the n2s workbench tools (and reading the job's pictures). The job directory is the record; a job the agent
    leaves unfinalized is finalized by the selection score (recorded). dry_run returns the command only."""
    t0 = time.time()
    budget = budget or Budget()
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    spec = claude_code_command(deck, out, budget, profile, client=client, max_turns=max_turns)
    (out / "mcp_config.json").write_text(json.dumps(spec["mcp_config"], indent=1), encoding="utf-8")
    if dry_run:
        return {k: v for k, v in spec.items() if k != "client"}
    cc = spec["client"]
    with tempfile.TemporaryDirectory(prefix="n2s_cc_") as cwd:       # no project CLAUDE.md in the agent's context
        r = cc.run_agent(spec["prompt"], spec["system"], out / "mcp_config.json", spec["allowed_tools"], cwd=cwd,
                         max_turns=spec["max_turns"], timeout=timeout or max(900, 60 * spec["max_turns"]),
                         tools=["Read"])
    rec = {"name": out.name, "arm": "agent_claude_code", "driver": "claude_code", "budget": budget.to_dict(),
           "ok": r.ok, "error": r.error, "usage": r.usage, "cost_usd": r.cost_usd, "result": (r.text or "")[:2000],
           "model_calls": [_call_record(r, "claude_code", 0)], "fallbacks": [], "notes": list(spec["notes"])}
    try:
        s = open_job(out)
    except Exception as e:  # noqa: BLE001
        rec["error"] = f"{rec.get('error') or ''}; job not readable: {type(e).__name__}: {e}".strip("; ")
        (out / "agent_run.json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
        return rec
    wb = Workbench(s, budget, actor="llm", resume=True)
    rec["finalized_by"] = "agent" if wb.finalized is not None else "driver"
    out_rec = _finish(wb, rec, t0)
    (out / "agent_run.json").write_text(json.dumps(out_rec, indent=1, default=str), encoding="utf-8")
    return out_rec


__all__ = [
    "ARMS",
    "C_ARMS",
    "C_DERIVED",
    "C_POLICIES",
    "C_POLICY",
    "DRAFT_ARMS",
    "KNOBS",
    "MODEL_ARMS",
    "ask_json",
    "canonical_arm",
    "claude_code_command",
    "compactness_term",
    "derived_arms",
    "confident_hints",
    "draft_hints",
    "exemplar_section",
    "exemplar_candidate",
    "infra_error",
    "jitter_plan",
    "label_term",
    "lineage",
    "load_conventions",
    "mcp_config",
    "n_answered",
    "normalised_compactness",
    "policy_pick",
    "prior_ll",
    "random_edit_ops",
    "record_selection",
    "run_agent_api",
    "run_agent_claude_code",
    "run_draft",
    "run_exemplar_copy",
    "run_fixed",
    "sample_plan",
    "score_version",
    "score_versions",
    "select_policy",
    "select_version",
    "spent",
    "step_costs",
]
