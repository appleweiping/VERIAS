# Round 4 plan (frozen 2026-10-18 before any round-4 method run)

Governing goal: `GOAL.md`. Evidence base: `understand/SYNTHESIS.md` (+ the nine reader notes), `survey/*`, `LOG.md`.
Every LLM call in this round uses `claude-opus-5-5`. A null result is an acceptable finding (ARIS); round-3 rule
"the LLM must give the best results" is retired for this round.

## 0. What the evidence already says (no new run)

1. R3b cannot reveal LLM value by construction: the PLAN_V3 fields equal the domain of the shared grammar the control
   samples (H1); J = X + Lw is blind to every field the LLM decides and has a floor at 0 on 3/12 circuits (H2); rails,
   stages and pairs come from rules the LLM may not correct, and its function/port-role answers are discarded (H3).
   11/24 formal pairs are byte-identical files.
2. No reference (designer) drawing was ever used for ALIGN. Nine of the twelve formal circuits have designer drawings
   in the pinned ALIGN-public git store. Visual comparison shows large, metric-invisible gaps (stage organization,
   whole-circuit axis, bias placement, labels for clocks/biases, abstraction), and J penalises designer labels.
3. On the only GT ever used (LTspice, round 2) every arm was near chance in pairwise order agreement (0.59) and LLM = rules.

## 1. Research questions

* RQ1 Metrics: do crossing/label/visibility metrics track designer fidelity? What does a designer-referenced metric
  (ALIGN-Ref) say about the current outputs, Weave and ELK, and what is the human-to-human ceiling?
* RQ2 Diagnosis: which of H1–H5 explain LLM-free ≈ LLM-intent? (decisive tests below)
* RQ3 Components: which pipeline components contribute to correctness, designer fidelity and J (ablations)?
* RQ4 Method: when the LLM is given designer decisions the rules cannot make, compiled into constraints and a
  reference-free designer objective, does designer fidelity improve over the same pipeline fed by rule intent, with
  100 % verified output? Do expert knowledge, a verifier-gated Reviewer and an experience memory add measurable gains?
* RQ5 Correctness: what is the residual error risk (independent native LVS on every output; mutation false-accept bound)?

## 2. Data and split (fixed now)

* Netlists: ALIGN-public/examples at `8d3cc2e` only. Fixed formal twelve (R3b manifest). Correctness/stability sweep:
  all 39 decks.
* ALIGN-Ref (designer drawings, pinned git blobs, `data/raw/align_reference_schematics`): two independent annotators
  + adjudicator per drawing; annotations are frozen (sha256 recorded) before any round-4 method output is scored.
  * DEV (inspected while designing; may guide generic method choices): telescopic_ota, high_speed_comparator,
    double_tail_sense_amplifier, switched_capacitor_filter.
  * TEST (not used for any design or tuning decision; scored once per frozen configuration): telescopic_ota_with_bias,
    current_mirror_ota, cascode_current_mirror_ota, five_transistor_ota, sc_dc_dc_converter (partial, switch level).
  * No reference: linear_equalizer, variable_gain_amplifier, ring_oscillator (reference-free metrics only).
  * Ceiling: second designer drawing of the current-mirror OTA family (Generalized_Testbenches `cm_ota.png`).
* Knowledge sources for the LLM must contain no ALIGN-Ref content: textbook/style conventions and non-ALIGN designer
  drawings only.

## 3. Metrics (primary first; definitions in `src/n2s/designer_fidelity.py`)

Designer fidelity (DF, reference-based, ALIGN-Ref circuits): Kendall tau-b of device centres per axis (raw and
reflection-invariant), row/column grouping ARI with scale-relative tolerance, designer mirror-pair F1 and common-axis
agreement, group contiguity/arrangement agreement, port-side agreement, label-net F1, abstraction agreement.
Primary scalar: DF = mean of {tau_x(reflection-invariant), tau_y, ARI_row, ARI_col, pair-recall, port-side, label-F1}
(amended 2026-10-18 before any method output was scored: pair-F1 -> pair-recall, because the reference self-check showed
incidental local mirror images of unrelated neighbours in designer drawings; F1 kept as a secondary term)
(amended 2026-10-18, DEV-motivated, before any TEST scoring: DF is evaluated on the drawing and on its global
left/right mirror image and the better orientation is reported, because tau_x was already reflection-invariant and the
polarity side of a symmetric differential drawing is a presentation choice; strict values are kept as secondary)
over defined terms. Always reported with content-free baselines (random grid, export order) and the ceiling.
Secondary: verified (saved-file certificate), native LVS, visible_full, X, Lw, J, bends, wirelength, area/aspect.

## 4. Experiments (bounded; each has a decision rule)

E1 (RQ1, no generation): score formal_v4 drawings (both arms, both seeds, rule default) and the round-2 Weave/ELK
   ALIGN drawings on ALIGN-Ref. Within regenerated candidate pools, rank correlation of J vs DF.
   Decision: if corr(J, DF) <= 0.2 on most circuits, J is retired as a primary selection objective.
E2 (RQ2): (a) random-valid-plan arm (3 seeds) vs DeepSeek plan vs control under the R3b interface, scored on DF and
   J; (b) per-circuit enumeration of the PLAN_V3-legal arrangement space vs the control's reach.
   Decision: random ≈ LLM ⇒ H1 confirmed (plan content unusable through this interface).
E3 (RQ3): component ablations on the twelve (strong control): hard pairs off, grammar off, moves off, label stage
   off, visibility filter off, tie-break/mirror off, CP-SAT leaf vs template placer, wire cleanup/annotation off.
   Decision: a component without effect on verified/DF/J (paired, all twelve) is deleted or redesigned.
E4 (RQ4): new pipeline arms on the twelve, 2 seeds: (i) R3b strong control; (ii) new compiler + rule intent;
   (iii) + LLM designer intent (Opus 5.5); (iv) + expert knowledge skill; (v) + verifier-gated Reviewer (≤3 rounds);
   (vi) Reviewer replaced by random legal edits (same attempts); (vii) + experience memory (leave-one-circuit-out).
   Anonymised-name variant of (ii)/(iii) for H4.
   Decision: an LLM mechanism is kept only if it improves DF on TEST over its matched non-LLM arm without any
   verification loss; otherwise it is reported as null and removed from the default configuration.
   (amended 2026-10-18, after the freeze at 52910b8 and before any TEST scoring, prompted by an internal review:
   the PRIMARY arm is fixed now as the frozen full configuration `LLM intent + skills` (intents_k+skills: knowledge
   text, skills S1-S3, designer-objective selection, intent proposals added to the control's, intent labels,
   coaxial off, label_port keep). The paper headlines this arm against rule intent; every other arm, including
   experience and the Reviewer, is secondary. The decision rule above decides only which mechanisms the paper calls
   helpful, never which arm is reported as the method. With n = 5 TEST circuits an exact Wilcoxon cannot reach
   p < 0.05; TEST is reported by per-circuit signs, inference by the nine-circuit ALL comparison.)
   (amended 2026-10-18, same time: E3 is run on the primary arm instead of the R3b control, because the R3b
   selection is retired; one engine component per arm via probe flags m3_flat, gate_side=none, nosym, noorder,
   norailrow, rrr0, nodir, nodecorate; nine reference circuits, seeds 0/100; same decision rule as below.)
E5 (RQ5): native xschem + Netgen LVS of every saved output of E4 (attributes taken from the drawing); mutation test
   of the certificate on a sample of outputs with Clopper–Pearson bounds; 39-deck correctness sweep.

## 5. Out of scope this round

New SPICE dialects, real-PDK/Virtuoso execution (no environment), large benchmarks, NSX/AnalogGenie campaigns,
fine-tuning, multi-vendor model comparisons.
