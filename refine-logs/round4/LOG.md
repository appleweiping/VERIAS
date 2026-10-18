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