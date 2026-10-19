# Round 4 research log (ARIS executor: Claude Opus 5.5)

Goal: `refine-logs/round4/GOAL.md`. Entries are dated facts; interpretations are marked as such.

## 2026-10-18 — environment

* The old experiment server `lenovo@8.133.245.52:33123` rejects every local key (`Permission denied (publickey)`,
  five retries, all local keys). At the user's instruction it is replaced by an AutoDL container
  (`root@connect.westb.seetacloud.com:22098`, alias `n2s-seeta`; 128 cores, 503 GB RAM, RTX 4090 D, Ubuntu 22.04).
  The user installed the local public key on it. Git remote `seeta` = `n2s-seeta:/root/autodl-tmp/n2s/repo`
  (`receive.denyCurrentBranch=updateInstead`). The old `server` remote is kept but unreachable.
* Server setup: `scripts/server/setup_seeta.sh` (conda env `n2s`, Python 3.11, pinned `requirements.txt`),
  `scripts/server/restore_eda_seeta.sh` (pinned toolchain from `results/round3b_environment`: xschem 3.4.5,
  Netgen 1.5.272, ngspice 41), `scripts/server/env_seeta.sh` (environment to source).
* Baseline reproduction at `ec2fb0d` on the new server: the R3b acceptance selection gives 981 passed, 16 failed,
  9 skipped, 1 xpassed with Ubuntu's xschem 2.8.1; all 16 failures were native-xschem tests (`Unknown option:
  preinit`). With the restored pinned toolchain the three native files give 43 passed, 2 failed; the two remaining
  failures need the sky130/IHP PDK xschem symbol libraries, which are not installed (same documented limitation).
* LLM access: `claude-opus-5-5` answers through the configured OpenAI-compatible endpoint (`OPENAI_BASE_URL`);
  this round uses it for every model call.

## 2026-10-18 — ground-truth inventory (first pass)

* ALIGN-public/examples ships four distinct designer schematics (two further files are byte-identical copies):
  `telescopic_ota/schematic.PNG` (= `telescopic_ota_guard_ring`), `high_speed_comparator/high_speed_comparator.png`
  (= `_charge_flow`), `switched_capacitor_filter/switched_capacitor_filter.PNG`,
  `double_tail_sense_amplifier/double_tail_sense_amplifier.pdf` (page 1). All four circuits are in the fixed
  twelve-circuit R3b sample. Instance names match the netlist for the OTA, filter and (modulo underscores) the
  sense amplifier; the comparator drawing uses different names and draws the output inverters as gate symbols.
* Observation (formal_v4 strong-control outputs, seed 0, all "verified + fully visible"): the telescopic OTA is
  close to the designer drawing; the double-tail sense amplifier is split into two side-by-side islands with long
  cross wires instead of the designer's latch-over-preamp stack on one mirror axis; the switched-capacitor filter
  is flattened into scattered transistors instead of an op-amp symbol, switch glyphs and top/bottom differential
  symmetry. J = X + Lw and the G1–G6 visibility gates do not register these differences.

## 2026-10-18 — ALIGN-Ref and designer fidelity

* Nine of the twelve formal circuits have designer drawings in the pinned ALIGN-public git store (four in
  `examples/`, five in `CircuitsDatabase/`). Each was digitized by two independent annotators and an adjudicator
  (`data/raw/align_reference_schematics`, frozen by sha256 in `FREEZE.json`). Inter-annotator agreement: left/right
  and up/down order 1.0 and name mapping 1.0 for all drawings except the conceptual SC DC-DC diagram (0.97/0.93).
  The CircuitsDatabase SC-filter drawing is a relabelled copy (no independent ceiling); the Generalized_Testbenches
  `cm_ota` drawing is an independent second drawing of the current-mirror OTA family (ceiling, scored at the end).
* Split fixed in PLAN.md: DEV = telescopic_ota, high_speed_comparator, double_tail_sense_amplifier,
  switched_capacitor_filter; TEST = telescopic_ota_with_bias, current_mirror_ota, cascode_current_mirror_ota,
  five_transistor_ota, sc_dc_dc_converter. TEST references are not scored until the final configuration is frozen.
* `src/n2s/designer_fidelity.py`: DF = mean of tau_x (reflection-invariant), tau_y, row/column ARI (pitch-relative
  clusters), designer mirror-pair recall, port side (relative to the devices the net connects), label-net F1;
  evaluated on the better of the drawing and its global mirror (strict values kept). Two amendments, both before any
  TEST scoring and recorded in PLAN.md: pair F1 -> pair recall; mirror-invariant DF.

## 2026-10-18 — E1/E2 (no new method): what the old pipeline and its LLM do on ALIGN-Ref DEV

* Existing outputs, DEV, seed 0, DF: round-2 LLM labels 0.579, round-2 rules 0.533, R3b DeepSeek 0.515, R3b strong
  control 0.511, R3b rule default 0.481, round-2 VLM-critic loop 0.456, LLM-direct 0.325, ELK 0.100, Weave -0.028.
  Every pipeline is near 0.5 against a 1.0 reference; LLM arms equal rule arms; R3b's J gains did not raise DF.
* Replayed R3b pools (132 jobs, 2,892 candidates; `scripts/r4_pool_dump.py`): selected J/B/WL/area reproduce
  formal_v4 except where the 16-CPU container quota oversubscribed by 48 workers forced the 900 s wall-clock boundary
  (SC filter, VGA, CTLE); those 33 jobs were rerun at 6 workers and reproduce (e.g. SC filter J = 28). The wall-clock
  admission boundary makes R3b results load-dependent; noted as a reproducibility caveat.
* H1 confirmed: three random valid PLAN_V3 records do as well as the DeepSeek plan on DEV DF
  (sense amp 0.396 vs 0.304; comparator equal or better; telescopic 0.71-0.81 vs 0.81).
* H2 confirmed: within pools Kendall tau(J, DF) is between -0.45 and +0.19 (near 0 on the sense amp), while the best
  candidate in each pool is clearly more designer-like than the J-selected one (0.304 -> 0.478, 0.494 -> 0.685,
  0.794 -> 0.877). Reselecting the same pools by the reference-free designer objective with rule intent
  (`scripts/r4_reselect.py`) tracks DF better (tau -0.2 to -0.4) and mostly raises DF (comparator 0.565 -> 0.71-0.76,
  sense amp 0.304 -> 0.39-0.40), neutral on telescopic, no help on the SC filter (oracle <= 0.47: the designer's form
  -- op-amp block, top/bottom symmetry, switch glyphs -- is outside the engine's representable space).

## 2026-10-18 — E4 first pass (designer search, DEV)

* `probe/m3/designer_search.py`: intent-compiled proposals added to the control's, intent label nets free, coaxial
  band placement (`ProbeConfig.coaxial`), designer-objective selection; same unique budget as R3b.
* DEV DF (s0/s100): R3b control 0.510 mean; designer + rule intent 0.566; designer + Opus 5.5 intent with knowledge
  0.615; without knowledge 0.589. Sense amp: rules 0.448/0.425 vs LLM 0.624/0.601 (latch stacked above preamp, the
  designer's form). Telescopic: LLM 0.723 vs rules 0.808 because the LLM labelled the pair gate-bar biases and put
  both inputs on one side, contradicting its own knowledge text. All 72 selected drawings verified, 71/72 visible.
* Executable skills (`n2s.intent.apply_skills`: pair gate bar is not a label net; opposite sides for the two halves
  of a differential pair; clocks as labels) replace prose-only knowledge for these conventions; ablation running.
* Reviewer smoke (comparator, 1 job): 3 Opus calls, 8 verified edits; designer cost 9.45 -> 8.90, but matched random
  legal edits reached 6.10. One job is not evidence; the matched full comparison is pending.

## 2026-10-18 — E5 independent native check

* `scripts/r4_native_lvs.py`: drawing -> its own stored attributes -> xschem .sch -> xschem netlister -> Netgen vs the
  ORIGINAL ALIGN deck. It found a real interface defect invisible to the project certificate: a port net drawn by
  name labels (designer style for clocks) lost its port glyph in `realize`, so xschem did not export it as a subckt
  pin (Netgen: "match uniquely with port errors", clk missing). Fix: `Repr.label_port='keep'` (one pin of a labelled
  port net takes the port terminal, the others labels; default 'drop' keeps R3b). With the fix the comparator and
  sense-amp drawings MATCH the original decks uniquely.
## 2026-10-18 — configuration frozen; final run; E5 on the R3b deliverables

* Frozen at commit 52910b8 (final evaluation `scripts/server/r4_final.sh`, seeds 0/100/200, <= 6 jobs on the
  16-CPU quota). DEV-based decisions before the freeze: designer-objective selection (J-selection ablation 0.593 vs
  0.690 on matched DEV jobs), additive intent proposals and intent labels kept; coaxial composition switched off by
  default (never helped on DEV: 0.588 with vs 0.602 without) and kept as an ablation; skills S1-S3 with S2 rewritten
  to put every signal port on the side of its half of the differential path (two-colouring of matched pairs over
  private series/drive connections, cross-coupled gates excluded) and an opposite-input fallback when no consistent
  halves exist. The fallback was prompted by method-side output on two TEST circuits (single-ended folded OTAs); no
  TEST reference was consulted. The superseded ablation run (r4_designer2, old skills) was stopped at 121/168.
* E1 over all nine references (seed 0): every exact pipeline 0.50-0.56 DF (R3b DeepSeek 0.545, control 0.542,
  round-2 rules 0.550, round-2 LLM variants 0.53-0.56), LLM-direct 0.423, ELK 0.070, Weave 0.020, content-free
  random 0.045 (position terms); an independent second designer drawing of the current-mirror OTA family scores 0.698.
* E5 on all 48 R3b primary deliverables (xschem netlister + Netgen vs the original decks, plus a new name-bound
  comparison of xschem's netlist with the source that allows MOS drain/source exchange and skips unresolved
  parameter expressions): (a) an exporter bug -- an unnamed draw.io ground glyph was written as xschem label '_',
  cutting pins off ground (telescopic OTA) -- fixed in `n2s.eda.xschem` with a regression test; (b) the lost-port
  defect in the deliverables themselves: output ports drawn by labels are not pins of the drawn cell (SC filter,
  telescopic OTA with bias); the internal certificate accepted these files; (c) Netgen-only verdicts without a
  connectivity error (CTLE against its hierarchical deck, VGA's four identical gain cells, SC DC-DC parameter
  expressions), resolved by the name-bound comparison.
## 2026-10-18 — internal review of the draft and verification of its claims

* An Opus 5.5 reviewer (file paths only) reviewed `paper/r4`; a 6-agent workflow then checked each claim against the
  code, the logs and the server outputs. Confirmed (paper text being corrected; numbers are facts):
  * ALIGN-Ref annotators and adjudicators were Claude Opus 5.5 agents (two workflow runs, 22 annotator + 11
    adjudicator agents, files written 14:41-15:31, freeze 16:05), not humans; same prompt, netlist and circuit
    notes per drawing; no annotator read the other's file. Agreement was computed by the adjudicator agent with
    drawing-specific tolerances. Pixel re-measurement is recorded for 7 drawings. Must be disclosed; human spot
    check pending.
  * Chance level under random slots: tau_y and both ARIs ~0 (means -0.002, 0.002, -0.006), but |tau_x| is not
    (0.11-0.33 per circuit, mean 0.19); DF_pos chance 0.045 (0.03-0.08).
  * Ceiling (Generalized_Testbenches cm_ota vs ALIGN current-mirror OTA): 10/12 devices, label F1 undefined (6
    terms), DF 0.698 with port_side 0.00 because port names (vn/vp/vout/ibias vs vinn/vinp/voutp/id) were not mapped;
    with the connectivity-derived port map port_side 0.75 and DF 0.82. On this circuit R2 rules 0.67, R3b 0.62.
    The CDB SC-filter "ceiling" is a relabelled copy (scores 1.00) and is not a ceiling.
  * The LLM intent cannot change rails, stages or hard pairs: in the 324 frozen LLM-intent rows intent rails differ
    from the recognizer's in 108 (all rows of 4 circuits) and never reach generation; of 1818 intent pairs 1188 are
    recognizer pairs, 0 were added, 630 act only in the designer cost; the compiler drops 822/1269 relations; the
    selected drawing descends from an intent-compiled arrangement in 120/324 rows. H3 remains open.
  * R3b deliverables (E5): name-bound 40/48 pass; the 8 failures are interface-only: SC filter 4/4 (voutp/voutn,
    outputs), telescopic OTA with bias 2/4 (vout), VGA 2/4 (twinE, inputs vin1/vin2); Netgen vs the original deck:
    MATCH 30, PIN_MISMATCH 6, MISMATCH 8 (CTLE 4, VGA 4), MATCH_PROPERTY_ERRORS 4 (DC-DC). The certificate accepted
    the 8 because it requires each port name on the right net (port glyph or label), not a port glyph.
  * Diagnosis numbers (DEV, 40 pools): tau(J,DF) -0.52..+0.23 (circuit means +0.03, -0.15, -0.13, -0.46);
    tau(DC,DF) -0.43..+0.21 (means -0.20, -0.20, -0.11, -0.29): DC does not correlate better on average; DC
    reselection raises selected DF 0.517 -> 0.557 (oracle 0.640), on the comparator and sense amp only. Random plans
    vs DeepSeek vs control (DEV, 2 seeds): 0.521 / 0.514 / 0.510.
  * Intent validator: drops/logs unknown names, bad roles/sides, mis-kinded or reused pairs, double grouping,
    rail conflicts; does NOT check relation consistency (cycles kept), drops rail label nets silently, accepts any
    net in port_sides; a malformed container fails the whole record.
* Primary arm declared and E3 re-scoped (PLAN.md amendment, before TEST scoring).

## 2026-10-18 — node names in every drawing; reverify fixes

* User/mentor request: internal nodes must be named in the drawings (before: devices, ports, rails, label nets only;
  the production display copy named only >=3-pin nodes at junctions; round-4 outputs had no display copy).
  `src/n2s/net_annotations.py` adds the netlist name of every internal wired net as a non-electrical text cell
  beside its own wire (blue italic). `junctions.write_presentation` now applies it after the junction labels and
  checks it with `reverify`.
* Test on 36 real selected drawings (12 circuits x {rule intent, LLM intent + skills, R3b control}, seed 0): 304 of
  305 internal nets named (1 without a clear position, reported), every file still verified and fully visible, no
  new issue, designer-fidelity inputs identical; a node name changed to another net fails (NetAnnotationMismatch),
  a node name moved away fails (NetAnnotationDetached).
* Found while testing: `reverify` gave a false VisibleTextMismatch on 30 of the 36 files (and on the frozen R3b
  deliverables) because `stored_device` dropped `n2s_kind_source`, so its display plan hid the model token that the
  generator shows on heuristic-kind devices; fixed. The search certificate (`pipeline.evaluate`) was not affected.
  Also fixed: typed text cells reported as UntypedText by `binding._view_from_schematic`.

## 2026-10-18 — final evaluation results (frozen run r4_final, commit 52910b8; analysis results/round4_final/)

* All phases finished (`FINAL_DONE`), 0 failed jobs: designer arms 360 jobs, Reviewer 36 jobs (108 Opus calls,
  652k input / 41k output tokens), names removed 72 jobs; R3b replay extended to seed 200 (24 jobs, 0 failures).
* DF over the nine references (seeds 0/100/200 averaged per circuit; `results/round4_final/summary.md`):
  R3b control 0.544 (DEV 0.502, TEST 0.577), R3b DeepSeek 0.546; rule intent 0.614 (DEV 0.567, TEST 0.652);
  LLM intent 0.605; LLM intent + skills (primary arm) 0.575 (DEV 0.572, TEST 0.578); LLM + skills without knowledge
  0.621; + experience 0.586. Rule intent vs R3b control: +0.070 [0.031, 0.111], 7/1/1, Wilcoxon p = 0.023.
  Primary arm vs rule intent: -0.039 [-0.104, +0.032], 3/0/6, p = 0.25 (pre-registered decision: the LLM mechanism
  is not kept as "helpful"; reported as null). All selected drawings certified; 359/360 designer-arm selections fully
  visible (one J-selection ablation job not).
* Component ablations of the primary arm (delta to it): - skills +0.029, - knowledge +0.046, - intent proposals
  -0.010, - intent labels -0.008, - control proposals +0.012, J selection -0.015, + coaxial +0.007, + experience
  +0.011; none significant.
* Names removed (H4): rule intent 0.558 (-0.057 vs named, p = 0.055); LLM + skills 0.613; LLM - rules under
  anonymization +0.056 [-0.004, +0.119], 5/1/3, p = 0.15.
* Reviewer (36 jobs, mean 5.4 new verified candidates): DF base 0.575, review 0.573, random edits 0.569, more search
  0.573; review - random +0.004 (2 wins / 2 losses), review - more 0.000; designer cost (12 circuits) base 12.67,
  review 12.08, random 12.37, more 12.38: the Reviewer optimizes the proxy, not DF.
* Diagnosis replay on all nine references (seeds 0/100): J-selected 0.543 (control) / 0.545 (DeepSeek) / 0.561
  (random plans), pool oracle 0.66, designer-cost reselection 0.589 (5 better, 4 equal, 0 worse); tau(J,DF) per pool
  -0.67..+0.08 (median -0.24), tau(DC,DF) -0.51..-0.08 (median -0.29).
* Metric robustness (`scripts/r4_robustness.py`, `results/round4_final/robustness.md`): rule intent > R3b under all
  12 alternative definitions (+0.045..+0.091, >= 5 circuits better); decomposition: rule intent - R3b +0.091 on the
  three terms the designer cost acts on, +0.053 on the four position terms; LLM + skills vs rule intent +0.042 on the
  cost-targeted terms but -0.054 on position terms.
* Independent check of round-4 outputs: 360 designer-arm selections + 144 Reviewer variants, name-bound 504/504,
  Netgen MATCH 378/504; the rest are CTLE (hierarchical deck), VGA (identical cells), DC-DC (parameter expressions).
* Ceiling rescored with the connectivity port map: 0.823 (port_side 0.75); same circuit: rule intent 0.781,
  LLM + skills 0.623, R3b 0.619.
* Follow-ups queued (post-freeze, bounded): E3 engine-component ablations (`runs/r4_e3`), intent-sampling variance
  (`runs/r4_var`, two extra temperature-1 intents per circuit), rule-intent attribution (`runs/r4_rulesabl`: rules with
  J selection; rules without intent proposals).
* Tests of the post-freeze code (node names, reverify fixes): curated R3b acceptance selection
  (`scripts/server/verify_round3b.sh`) 997 passed, 2 failed (the two sky130/IHP PDK-symbol tests: PDK xschem libraries
  not installed, same as the frozen baseline on this server), 7 skipped, 1 xpassed; full `tests/` 1423 passed with the
  same 146 legacy failures/errors as the frozen code (no new failure).
* ALIGN-Ref overlays for a human audit: `scripts/r4_annotation_overlays.py` -> `data/raw/align_reference_schematics/
  overlays/*.png` (device centres/boxes/names, gate-side ticks, port anchors, mirror pairs).
* E3 engine ablations finished (144 jobs, 0 failures); analysis pending.
* Node names, correction: the ground net of an unnamed ground glyph ('0') was named like an internal node in 3 of
  the 36 test drawings; `named_nets` now treats any net touching a rail glyph pin or with a supply/ground name as a
  rail (regression test added). Re-run: 304 of 305 internal nets named, 36/36 still verified and visible.
* Round-4 deliverables (`scripts/r4_export_deliverables.py`, rule-intent arm, seed 0, all twelve circuits, through
  the production display copy): 12/12 presentation verified and fully visible, 12/12 reverified from the saved bytes
  (node-name check included), 12/12 independently name-bound; Netgen MATCH 9 (CTLE, VGA, DC-DC as before); 53
  node-name texts + 48 junction name labels; one net (netm11s, telescopic OTA with bias) without a clear position.
  Files: `results/round4_final/deliverables_rules_s0/`.
* E3 engine-component ablations of the primary arm (nine reference circuits, seeds 0/100; `results/round4_final/
  e3_summary.md`, config `scripts/server/r4_e3_config.json`), delta DF to the primary arm on the same seeds:
  gate_side=none -0.121 (0/0/9, p = 0.004; visible 0.83), nosym -0.101 (1/0/8, p = 0.012), norailrow -0.048 (2/2/5,
  p = 0.11), noorder +0.013 (2/4/3; J 9.7 vs 8.4, visible 0.89), rrr0 +0.018 (3/5/1; J 9.8, visible 0.94), nodecorate
  +0.010 (1/8/0), nodir 0.000 and m3_flat 0.000 (every selection identical: DF is mirror-invariant; `cfg.flat` is
  read only by the earlier `search.run_method`, not by the designer search). Selected drawings of the m3_flat/nodir
  reruns equal the frozen primary-arm selections in all 18 jobs (same index and J; file hashes differ only by the
  embedded input-deck path), so the search reproduces run to run. Summary J of designer arms averages all twelve
  circuits, of E3 the nine reference circuits.
* Intent-sampling variance (`runs/r4_var`, `results/round4_final/var_summary.md`, config
  `scripts/server/r4_var_config.json`): two extra Opus 5.5 intents per circuit for the primary configuration (same
  prompt hash as intents_k, temperature 1, samples 1/2; 24 calls, 0 failures), run through the primary arm with
  seeds 0/100/200 (72 jobs, 0 failures): DF 0.602 and 0.573 vs the frozen T=0 sample 0.575 and rule intent 0.614
  (deltas to rule intent -0.012 3/1/5, -0.041 1/1/7). The LLM-vs-rule null holds for every sample; the spread between
  samples (~0.03) is as large as the differences between LLM configurations.
* Rule-intent attribution (`runs/r4_rulesabl`, nine reference circuits, seeds 0/100/200, 54 jobs, 0 failures;
  `results/round4_final/rulesabl_summary.md`): rule intent 0.614; with J selection 0.575 (-0.039, 1/3/5, p = 0.062);
  without intent proposals 0.597 (-0.017, 2/5/2, p = 0.88); R3b 0.544. Most of the +0.070 comes from designer-cost
  selection (consistent with DC reselection of the R3b pools, 0.589); intent proposals add ~0.02 (n.s.).
* Post-freeze bounded follow-ups complete (AFTER3/4/5_DONE); no server job running.

## 2026-10-18 — final adversarial audit of the paper and fixes

* Three Opus 5.5 auditors (numbers vs results, claims vs evidence, method vs code). Confirmed and fixed in the paper:
  the headline rule-intent comparison is a planned SECONDARY arm (primary LLM arm only +0.032 over R3b, 4/3/2,
  p = 0.38; on TEST +0.001); p-values are unadjusted; the rule-intent gain over R3b is concentrated on the three
  DF terms the designer cost shares (+0.091, 7/1/1) and inconsistent on position terms (+0.053, 4/2/3, p = 0.47);
  LLM - rules is lower on position terms in 7/9 circuits and higher on cost-shared terms only on average (3 higher,
  4 lower); dropping skills/knowledge raises DF with bootstrap CIs excluding 0 (Wilcoxon p = 0.13/0.11); H4 rests on
  one LLM sample and its advantage is all on cost-shared terms (+0.135, 6/2/1) vs position +0.002; Table I DeepSeek
  0.54 (not 0.55); tau(J,DF) up to +0.26 over all 90 pools; the experience block shows DEV DF to the model; S2,
  control-proposal, DC-term, Reviewer-count, validator and independent-check descriptions aligned with the code;
  annotators = the same model as the method's LLM, agreement computed by the adjudicator agent; generated (not
  reference) TEST outputs prompted the S2 fallback. Paper still 6 pages + references.
* Code: `r4_native_lvs.name_bound` now also flags instances in xschem's netlist that the source lacks (docstring no
  longer claims passive-value comparison); re-check of all 504 round-4 drawings with it: 504/504 name-bound, Netgen
  unchanged (MATCH 378) (`results/round4_final/lvs/`). `r4_pool_dump.py --workers` default 6. Figure panels and
  `scripts/r4_figures.py` now name internal nodes. Server launchers committed under `scripts/server/`.

## 2026-10-18 — human audit of ALIGN-Ref; rescoring

* The user audited the overlays against the original drawings and reported four annotation errors and one overlay
  display bug; each was re-checked against the image before applying (`scripts/r4_apply_audit.py`, `human_audit`
  records in the files, FREEZE.json re-frozen with the old hashes under `history`):
  cascode_current_mirror_ota port `id` anchor [420,1088] -> [404,1143] (handwritten circle vs pin wire end); local
  mirror pair m14/m16 added (vertical axis x=650); ceiling_switched_capacitor_filter_cdb pairs m4/m5, m8/m9 added
  (as in the examples copy); five_transistor_ota `von` drawn_as pin_stub -> none (wire corner, no pin end). Overlay
  script now composites transparent drawings on white (DC-DC text was hidden). Confirmed as correct by the audit:
  double_tail_sense_amplifier CLK_B vs drawn "clk" note; sc_dc_dc_converter m3/m7 chain-vs-star note.
* Rescoring only (`scripts/server/r4_rescore.sh`; frozen search outputs, no regeneration). Pre-audit numbers kept in
  `results/round4_final/pre_audit/`. Nine-circuit means moved by <= 0.006 (mainly the 5T OTA, where von no longer
  counts as a pin-stub port). New headline: rule intent 0.614 vs R3b control 0.550, +0.064 [0.023, 0.109], 6/2/1,
  p = 0.047 (was +0.070, 7/1/1, p = 0.023); TEST 0.652 vs 0.588 (3 better, 2 tied). Primary LLM arm 0.580 vs rules
  -0.034 (3/1/5, p = 0.31), vs R3b +0.03 (p = 0.46). LLM no-knowledge 0.627 (+0.013, p = 0.55). Variance samples
  0.580/0.602/0.577. Attribution: J selection 0.581, no intent proposals 0.597. H4: rule intent names removed 0.564
  (-0.050, p = 0.11); LLM - rules under anonymization +0.049 [-0.010, +0.114], 4/2/3, p = 0.22 (cost-shared terms
  +0.116, position +0.002). Robustness: rules - R3b +0.037..+0.096 over the 12 definitions (>= 4 circuits better);
  cost-shared terms +0.072 (6/2/1), position terms +0.053 (4/2/3, p = 0.47). Diagnosis: J-sel 0.549, DC-reselect
  0.595 (5/4/0), oracle 0.656; random plans 0.567 vs DeepSeek 0.551. E3: gate-side -0.128, pair symmetry -0.106,
  rail rows -0.048. Reviewer DF 0.580/0.577/0.573/0.577 (base/review/random/more). Ceiling unchanged (0.823).
* Paper `paper/r4` updated to these numbers, audit disclosed (eval, limitations, abstract); 6 pages + references.

## 2026-10-19 — server backup and shutdown; slide decks

* Server data archived locally (`E:\DAC_ANCHOR\local_archive\round4_server_runs_2026-10-19.tar.gz`, 128 MB, sha256
  76adba71…8669; see HANDOFF §8); the user then shut the server down. `seeta` is unreachable; pushes go to `origin` only.
* `results/round4_final/designer_jobs.csv` added: copy of the server's `runs/r4_final/designer/analysis/jobs.csv`
  (360 rows, one per designer job: arm, circuit, seed, selected DF, pool statistics); the slide generators read it.
* TEST deck (`scripts/r4_make_slides.py`, 9 slides) and full talk (`scripts/r4_make_talk.py`, 37 slides, notes in
  English then Chinese) built into `E:\DAC_ANCHOR\slides\`. Independent Opus 5.5 review of the talk against the result
  files and the paper: 2 high, 12 medium, several low findings; all applied (HANDOFF §8 lists them). Facts re-derived
  for the deck: primary arm vs R3b +0.030, Wilcoxon p = 0.46 (same statistics as `scripts/r4_summarize.py`); DTSA
  seed 0: rule intent 0.44, LLM + knowledge + skills 0.59, R3b 0.30; DC-DC: rule intent and R3b 0.30, LLM intent arms
  0.42 (seeds averaged); telescopic-with-bias display copy 28 of 29 internal nodes named (netm11s unplaced); E3
  reference J on the nine circuits 8.4 (the no-op nodir/flat reruns reproduce the primary selections).
* Talk condensed to 25 slides at the user's request (structure in HANDOFF §8). No number changed; merged slides reuse
  the reviewed text and the same data sources. Checks: `validate.py` passes, every slide rendered and inspected, no
  stale cross-references in the notes. A second multi-agent review was started and stopped at the user's request for
  speed (no findings had been returned); the 37-slide build is kept beside it.
* Later the same day the user preferred the 37-slide talk; the generator and deck were restored to it.

## 2026-10-19 — gate bars drawn straight (mentor request); all search arms re-run

* Request (user screenshot, telescopic_ota_with_bias): the circled gate connection between m15 and m12 must be one
  straight horizontal wire. Cause: input port d1 was placed on that row between the facing gates (realize.add_port
  anchors at the leftmost pin that exits left; _place_port tries the pin's own row first), so the router detoured m15's
  gate wire. Frozen run: the pattern is common - with the refined detector 13-15 of 36 selected drawings per main arm
  and 5 of 12 deliverables (11 bars: telescopic OTA x3, cascode OTA x4, CTLE x2, DTSA CLK_B, telescopic w/ bias d1).
* Fix `Repr.port_bar` (realize._bar_corridors), on in the round-4 runners; off reproduces the frozen run. New server
  `n2s-seeta2` (same 16-CPU quota, same pinned ortools 9.15.6755 / xschem 3.4.5 / Netgen 1.5.272): phase 0 REPRO_OK.
* Re-run `runs/r4_portbar` (designer 10 arms x 36, anon 2 x 36, rulesabl 2 x 27, var 2 x 36, E3 6 x 18; Reviewer and
  R3b not re-run): 0 of 8640 candidate drawings with a port on a gate bar. Telescopic OTA with bias, rule intent s0:
  same selected candidate (13) and placement, the m15-m12 bar is straight and d1 joins it from above with a stub.
* Numbers (nine references, seeds averaged): rule intent 0.626 (DEV 0.575, TEST 0.666) vs R3b 0.550, +0.076
  [0.030, 0.128], 7/2/0, p = 0.016 (TEST 3/2/0); robustness +0.051..+0.107 over 12 definitions (>= 5 circuits better),
  cost-shared terms +0.107 (6/3/0), position terms +0.053 (4/2/3, p = 0.47). Primary arm 0.588 (vs rule -0.038, 3/1/5,
  p = 0.31; vs R3b +0.038, 4/3/2, p = 0.25); LLM intent 0.617; no knowledge 0.627; experience 0.592; samples
  0.588/0.601/0.582. Attribution: J selection 0.588, no intent proposals 0.609. H4: rules 0.570 (vs named -0.055,
  p = 0.031), LLM 0.617, LLM - rules +0.047 [-0.021, 0.115], 5/2/2, p = 0.22 (cost-shared +0.097, position +0.008).
  Ablations within the primary arm: - skills +0.029, - knowledge +0.039 (Wilcoxon p 0.13, 0.16). E3: gate side
  -0.136 (9/9 worse, p = 0.004), pair symmetry -0.117 (8/9, p = 0.012), rail rows -0.048; row order / rip-up J 8.5 ->
  9.8 / 10.1 (nine circuits), fully visible 89% / 94%. Current-mirror OTA rule intent s0: different candidate, DF 0.85
  (was 0.78). LVS 504/504 name-bound, Netgen MATCH 378; node names 304/305 on 36 drawings, 0 regressions.

## 2026-10-19 — extra simple ALIGN-public examples (mentor request)

* 17 small decks from ALIGN-public examples (1-32 devices; `results/round4_extra/inputs/`, provenance in
  `inputs_manifest.json`), designer-aware search with rule intent, seed 0, standard budget, port_bar on; no LLM call.
  All 17 jobs finished; 0 ports on gate bars.
* Deliverables (`results/round4_extra/deliverables_rules_s0/MANIFEST.json`): 14 certified + re-verified + name-bound
  (Netgen MATCH 11, MISMATCH on hierarchical single_to_differential_converter and adder, MATCH_PROPERTY_ERRORS on
  telescopic_ota_guard_ring); powertrain_thermo certified + re-verified, Netgen PIN_MISMATCH only because the xschem
  export renames `on_d[7]` to `on_d_7_` (devices and nets equal); fixed_height and VCO_type2_65 selected drawings not
  certified (no deliverable). Node names on the 15 shown: 0-6 per drawing.
* TEST-examples deck now 26 slides (9 earlier + divider + 15 examples + table).
