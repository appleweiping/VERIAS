# I4 — Final design: from "fewer crossings" to measured reader effort (labels vs wires)

**Issue.** ANCHOR's final configuration (`agent_labels`) keeps one LLM decision: which nets are drawn as net labels.
That decision lowers crossings by adding label symbols. Nothing shows that readers find the result easier to
understand, and the 0.3 label penalty in the selection score has no basis.

**Status.** This file supersedes the earlier version of `I4_design.md`. It answers review B (verdict *needs_changes*,
8 must-fix items, 9 should-fix items). Every disputed fact was checked again on pw-server. New offline evidence is in
`/media/lenovo/data2/netlist2schematic/r3/I4/I4_fin2_*`. Earlier evidence (`I4_analysis*`, `I4_fin_*`) is reused and
cited by file. No LLM or VLM was called: every script replaces `n2s.llm._call` with a function that raises, and the
ledger files `_fin_ledger_should_stay_empty.jsonl` and `_fin2_ledger_should_stay_empty.jsonl` were never created.

**Dates.** Written 2026-10-14. Abstract due 2026-11-11, paper due 2026-11-18.

---------------------------------------------------------------------------------------------------------------------

## 0. Summary

1. **Contrasts.** The primary manipulation is a **same-placement toggle**:
   - C1 is ANCHOR's selected drawing.
   - C1w uses the same intent, seed, island cut and placement, but routes the LLM's label nets as wires.
   - ANCHOR vs Rules-BoN (C1 vs C2) is kept, but only as a secondary whole-pipeline result. It confounds three things:
     the label-induced placement (`place.py` L428 and L454-455), the seed set, and the selection.
   - Every estimate of the LLM's label effect, and every stimulus for it, comes from the **57/90** AG-test circuits
     whose selected drawing contains LLM label nets.
   - The other 33 circuits split as follows. In 22 the LLM proposed labels but the score picked the unlabelled
     default. In 11 the LLM proposed none.
   - 29 of those 33 drawings are identical to Rules-BoN. The other 4 differ only by seed. These 33 serve as the null
     and noise control.
   - On the 57 circuits: ΔX = −1.47 (33 fewer / 5 more, p = 5.7e-5) and ΔLw = +5.68.
2. **Withdrawn: "below about 8 label symbols the engine without the LLM wins".** That comparison had unequal pools.
   ANCHOR's pool has one label-free candidate in 68/90 circuits and none in 10/90; Rules-BoN always has 4.
   - It is replaced by comparisons at equal search opportunity. With equal 4-seed pools at a matched budget b ≤ 8,
     ΔX ranges from +0.15 to −0.44 and nothing is significant.
   - Exchange rates now come with bootstrap CIs:
     - the reviewer's same-seed pairing: 0.444 [0.327, 0.578] crossings saved per label symbol;
     - same placement (W→L): 0.444 [0.370, 0.515];
     - break-even λ*: AG-test 0.247 [0.135, 0.364], AG-dev 0.401 [0.245, 0.564], ALIGN 0.457 [0.245, 0.603].
   - **The published 0.3 lies inside all three CIs**, so the earlier phrase "0.3 lies between the break-evens" said
     nothing and is dropped.
3. **H3 (exchange rate w\*).** The reviewer proposed toggle stimuli for the factorial. They do not work: in the
   router-based toggles the traced net's geometry is not held fixed.
   - Wiring a second LLM net added a crossing on the traced net in 1 of 64 geometry-matched items.
   - Drawing the traced net's crossers as labels kept its geometry in only 5 of 113 items.
   - The factorial is therefore built by a **drawing-level editor** (`n2s.stimuli`), which edits one drawing and
     never re-places or re-routes it. The crossers of the traced net are cut and "bridged" with a label pair. Geometry
     feasibility: 32 straight-cut items (±12 px).
   - Ratio power with a Fieller CI: at MVP scale the CI is bounded in only 14–57% of simulated studies (β_X = 0.05–0.10
     per crossing). Even when bounded, it is about 2–3.5 crossings per hop wide.
   - So the **pre-registered fallback is the expected MVP outcome**: the published weight stays, and β_X and β_hop are
     reported with CIs. The task mix (net membership only in the MVP) and the fallback rule are fixed in advance.
4. **Positive control and gates.**
   - Positive control: the same item shown as an ELK layout of the same circuit. It uses the same symbols, renderer and
     scale, and has ≥ 3 (target ≥ 5) more crossings on the answer path. 55/60 M/L AG-test circuits have at least 5
     nets with ≥ 3 more crossings in ELK.
   - It must be detected (one-sided 95%) before any C1-vs-C1w or C1-vs-C3/C2 inference.
   - Manipulation check: known-answer items on the label convention.
   - Negative control: byte-identical null items.
5. **Statistics and claims fit the deadline.**
   - The MVP decision set is *better / worse / inconclusive*, plus *gate failed*. "Equivalent" is not reachable at
     MVP N; it would need N ≥ 48 and is a full-study outcome only.
   - The abstract (11-11) is written from E0/E1 alone and carries no comprehension claim.
   - Ethics filing: 10-14/15. Pre-registration posted 10-24, before recruitment. Stimulus hashes are added as a
     timestamped amendment at the renderer freeze (10-27), before any data.
6. **T6 (locate_error) is well-posed or absent.**
   - It is redefined as a discrepancy search between a given netlist (with fixed port bindings) and a drawing that
     contains one injected drawing error. The item is valid only if exactly one device location admits a single-pin
     edit that restores name-anchored, port-bound equivalence.
   - Measured on 160 mutations: names anchored, 160/160 unique and correct; names not anchored, 153/160 unique
     (7 have two locations).
   - T6 is not a primary outcome and is not in the MVP.
7. **`n2s.comprehension` answers are well-defined.**
   - Rails and independent sources are excluded from the transfer graph.
   - Candidate loops are found per control edge by reachability, which is polynomial. There is no cycle enumeration.
   - Loop *types* come only from annotation.
   - Ambiguous paths get a set of accepted answers.
   - New tests cover Miller compensation (Cc + Rz), load caps and CMFB. On these circuits the graph rule fires on
     compensation and CMFB loops (Miller: M4, M6; CMFB: M3, M4, M6, M9). Input feedback is correctly false.
8. **Selection score: decision (a).**
   - The default `score()` reproduces the published `0.3 × n_labels`. A guard test passes today.
   - The Lw basis and the weight are opt-in parameters with provenance (`configs/reader_cost.json`).
   - The old test that required the default to change is superseded and is not part of acceptance.
9. **Factual corrections** (should-fix):
   - Label stubs are routed (`realize.py` L236-237), so a labelled net does not lose its crossings *by construction*.
     Empirically, though, every one of the 1637 stubs is 10 px long and none of the 536 label-drawn LLM nets has a
     stub crossing.
   - Grok's judgments number 85, not 90.
   - Pool composition is confirmed: one label-free candidate in 68/90 circuits, none in 10/90, all four in 12/90.

---------------------------------------------------------------------------------------------------------------------

## 1. Problem statement

The paper says ANCHOR draws fewer crossings than the same engine without the LLM (Rules-BoN) and treats that as a
readability gain. The user's critique, point 4, makes four points:

- **Labels shift work to the reader.** Swapping wires for repeated net labels lowers crossings, but the reader must now
  find matching names and reconnect them mentally.
- **The independent read-back did not improve.** AG-test read-back F1 is 0.533 for ANCHOR vs 0.540 for Rules-BoN.
- **VLM preference does not separate the methods.**
- **The 0.3 label penalty is unjustified.**

The user asks for task-based evidence on identifying differential pairs, tracing feedback, following signal paths and
locating errors, measured as time and accuracy.

The design must do four things:

- **(i)** Measure what reading a net as labels costs compared with tracing it as a wire, using a contrast that isolates
  the label decision. Separately, it must test whether the LLM's choice of labels matters (point 3).
- **(ii)** Make the label weight an explicit, calibratable parameter without silently changing the published method.
- **(iii)** Give every task an answer that does not depend on the generator's own recognizer.
- **(iv)** State before any data, and within the deadline, what the paper may claim under each outcome.

---------------------------------------------------------------------------------------------------------------------

## 2. Reproduction

### 2.1 The user's numbers, and the split by LLM decision

Sources: `r3/I4/I4_analysis.out` and the reviewer's `I4_rev_verify.out`, which agree. The run is A3_test: 90 circuits,
all exact.

| | Rules-BoN | Rules-BoN+L | ANCHOR |
|---|---|---|---|
| crossings X | 5.62 | 5.60 | 4.73 |
| wire-replacing label symbols Lw | 0.54 | 1.58 | 4.14 |
| all label symbols `n_labels` | 0.62 | 1.66 | 5.30 |
| single name tags per circuit | 0.08 | 0.08 | 1.16 |

**ANCHOR − Rules-BoN, all 90 circuits.**

| Metric | Difference | Fewer / more | Wilcoxon p |
|---|---|---|---|
| X | −0.89 | 34 / 8 | 1.7e-4 |
| Lw | +3.60 | 0 / 51 | 4.6e-10 |

Per circuit, the two drawings compare as follows:

- 34 are identical in (X, Lw);
- 32 trade fewer crossings for more labels;
- 22 are dominated by Rules-BoN;
- 2 are dominated by ANCHOR;
- 30/90 drawio files are byte-identical.

**By tier.**

| Tier | X (ANCHOR / RBoN) | Lw (ANCHOR / RBoN) |
|---|---|---|
| L | 9.53 / 11.60 | 7.17 / 0.80 |
| M | 4.40 / 4.97 | 3.87 / 0.13 |
| S | 0.27 / 0.30 | 1.40 / 0.70 |

**Split by the LLM's label decision** (`I4_fin2_stats.out` part C; new):

| Class (AG-test) | n | Drawing identical to Rules-BoN | ΔX (fewer/more, p) | ΔLw |
|---|---|---|---|---|
| Selected drawing contains LLM label nets | **57** | 1 | **−1.47** (33/5, 5.7e-5) | +5.68 |
| LLM proposed labels; the score picked the unlabelled default (seed 0) | 22 | 18 | +0.18 (1/3) | 0 |
| LLM proposed no labels | 11 | 11 | 0 | 0 |

The other sets show the same split:

| Set | Has LLM labels / default picked / none | ΔX, ΔLw on the circuits with LLM labels |
|---|---|---|
| AG-dev | 57 / 27 / 6 | −2.12 (36/6, p = 8.1e-6), +4.95 |
| ALIGN | 15 / 13 / 5 | −4.60 (10/1, p = 0.0049), +10.07 |

**Correction to the review.** The review said the LLM label nets "were empty in the stored intent.json" in 33/90
circuits. That is not quite right. `intent.json` stores the **selected** candidate's intent. The LLM did propose labels
in 79/90 circuits (309 nets: 201 bias, 46 clock, 42 other, 11 in, 9 out; `I4_fin_tasks.out`). The 22 "default"
circuits are LLM proposals that the selection score rejected. In those circuits ANCHOR draws the unlabelled seed-0
default, while Rules-BoN picks the best of seeds 0–3, so the 4 differing drawings are a pool/seed effect.

**Exchange rates with 95% CIs** (`I4_fin2_stats.out` parts A and B; B = 10 000 circuit resamples, clustered by
circuit where pairs repeat).

| Estimate | Pairs / circuits | Crossings saved per added label symbol |
|---|---|---|
| Break-even λ\* = ΣΔX/ΣΔLw, AG-test | 90 | 0.247 [0.135, 0.364]; P(λ\*<0.3) = 0.82 |
| λ\*, AG-dev | 90 | 0.401 [0.245, 0.564]; P(<0.3) = 0.11 |
| λ\*, ALIGN (all 33 exact) | 33 | 0.457 [0.245, 0.603] |
| λ\*, ALIGN core | 21 | 0.459 [0.234, 0.610] |
| λ\* by tier, AG-test | 30 each | L 0.325 [0.149, 0.497]; M 0.152 [0.027, 0.295]; S 0.048 [0, 0.176] |
| Reviewer's same-seed pairing (logged plan0 vs Rules-BoN, same seed), AG-test | 171 / 57 | 0.444 [0.327, 0.578] (ΔX 2.49, ΔLw 5.60) |
| Same pairing, AG-dev | 171 / 57 | 0.491 [0.320, 0.689] |
| E@s → L@s, same seed (placement and drawing change) | 316 / 79 | 0.320 [0.229, 0.420] |
| W@s → L@s, **same placement** (drawing only) | 316 / 79 | 0.444 [0.370, 0.515] |

- The difference λ\*(dev) − λ\*(test) is +0.15 [−0.04, +0.35].
- **All of these are geometric rates.** They say how many crossings the drawing saves per label. They say nothing
  about what a label costs a reader.

**Read-back.**

| Reader | F1 ANCHOR / Rules-BoN | p | Note |
|---|---|---|---|
| gpt-6-astra | 0.533 / 0.540 | 0.85 | n = 60, tiers S–M only (`scripts/launch_v2_stage3.sh` L12); 28/60 pairs are byte-identical PNGs, so the effective paired n is 32 |
| opus | 0.390 / 0.368 | 0.18 | same circuits |

**Judges, ANCHOR vs Rules-BoN.**

| Judge | Judgments | Win / loss | Position-biased "ties" (A,A or B,B) | True ties |
|---|---|---|---|---|
| gpt-6-astra | 90 | 19 + 1 mixed / 10 | 31 | 29 |
| grok-4.6 | **85** (5 missing) | 10 / 9 (+1 mixed) | 33 | 32 |

### 2.2 Failing tests

Command:

```
ssh -n pw-server 'bash /media/lenovo/data2/netlist2schematic/r3/I4/I4_fin2_runtests.sh'
```

The runner uses `<env python> -m pytest -q`, with `PYTHONPATH=dev/src`, `N2S_REPO=dev`, and `N2S_LEDGER` pointing at a
file that must stay absent (it stayed absent). Log: `r3/I4/I4_fin2_tests.out`. Local copies are in
`E:\DAC_ANCHOR\Netlist2Schematic\tests\round3\`.

**Result: 13 files, 44 failed, 4 passed.** The 4 passes are guards and controls:

- the exact-read-back control;
- the wire-replacing-label control;
- `test_default_reproduces_published_scores`;
- `test_regenerating_a_logged_candidate_is_deterministic`.

Round-3 analysis files (unchanged; 11 fail):

| File | Observed failure |
|---|---|
| `test_I4_readback_scoring.py` | swapped vinp/vinn and swapped M1/M2 both score `vrt_exact=True`; `visual_roundtrip() got an unexpected keyword argument 'drawing'` |
| `test_I4_selection_score.py` | single tags cost 11.3 vs 10.4; no `label_weight` parameter. **The first test is superseded** (§4.7) |
| `test_I4_human_study_instrument.py` | 204 preference-only items; no condition pairing; `analyze_human_study.py` ignores `ms`. **Two assertions superseded** by the v2/v3 study tests |
| `test_I4_task_ground_truth.py` | `ModuleNotFoundError: n2s.comprehension` |

Contracts from the previous final-design pass (unchanged; 16 fail, 2 guards pass):

| File | Observed failure |
|---|---|
| `test_I4_selection_score_v2.py` | no `label_basis`; no `configs/reader_cost.json` (the default-reproduction guard passes) |
| `test_I4_task_ground_truth_v2.py` | module missing (5) |
| `test_I4_stimuli_toggle.py` | `realize_intent() got an unexpected keyword argument 'wire_label_nets'` (the determinism guard passes) |
| `test_I4_readback_v2.py` | `module 'n2s.evals' has no attribute 'score_readback'` (4) |
| `test_I4_study_design_v2.py` | no `human_study/comprehension_key.json` (4) |

**New contracts for review B** (written in this pass; all 17 fail for the intended reason):

| File | Tests | What it requires | Observed failure |
|---|---|---|---|
| `test_I4_task_ground_truth_v3.py` | 7 | Miller/Cc+Rz/CL and CMFB are not input feedback, but are graph candidate loops; rails and sources are not traversable; loop types only from annotation (`check_loop_annotation`); candidate loops are polynomial (30×30 mesh + 30 MOS < 5 s); answer sets for ambiguous paths; `fault_locations` / `t6_item_valid` | `ModuleNotFoundError: n2s.comprehension` |
| `test_I4_study_design_v3.py` | 5 | LLM-effect items only from circuits whose selected drawing has LLM labels; null items are byte-identical; positive-control block and gate; edit-based 2×2 calibration items (WW/WB/LW/LB, same `edited_from`, unchanged N1 geometry); pre-registered Fieller CI, fallback and task mix; question-first timing; can't-tell rule; `equivalence_min_n ≥ 48`; a small-N analysis never prints "equivalent" | no comprehension key |
| `test_I4_stimuli_factorial.py` | 3 | per-net router toggle `wire_label_nets=<set>` with identical placement hash and `net_styles`; `wire_label_nets=True` equals the full set; drawing editor `n2s.stimuli.label_net` / `bridge_crossings` change only the target net and stay exact | `TypeError ... 'wire_label_nets'`; `n2s.stimuli` missing |
| `test_I4_reselect_report.py` | 2 | lambda\* with a 95% CI; same-seed and same-placement rates; budget lines only at equal pools; regeneration refuses `N2S_CPSAT_WORKERS=4` ("solver environment") | `scripts/reselect_label_weight.py does not exist` |

### 2.3 New offline evidence in this pass

All files are in `/media/lenovo/data2/netlist2schematic/r3/I4/`.

| Script (runner) | Output | What it establishes |
|---|---|---|
| `I4_fin2_stats.py` (`I4_fin_run_py.sh`) | `I4_fin2_stats.out`, `I4_fin2_stats_ef.out`, `I4_fin2_t6.out` | A: λ\* CIs. B: same-seed and same-placement rates with CIs. C/D: decision classes and pool composition. E: stub crossings. F: positive-control feasibility. G: ground-truth semantics on Miller/CMFB. H: T6 uniqueness |
| `I4_fin2_stubcheck.py` | `I4_fin2_stubcheck.out` | Each label pin has one routed stub; all 1637 stubs are 10 px |
| `I4_fin2_factorial.py` (`I4_fin2_run_factorial.sh`, final solver env) | `I4_fin2_factorial.out`, `.jsonl` | Second-LLM-net toggle at one placement: no crossing contrast |
| `I4_fin2_factorial2.py` (`I4_fin2_run_factorial2.sh`) | `I4_fin2_factorial2.out`, `.jsonl` | Crossers-to-labels toggle: geometry not held; names visible when wired |
| `I4_fin2_bridge.py` | `I4_fin2_bridge.out` | Geometric feasibility of the drawing-level editor (label_net, bridge) |
| `I4_fin2_posctl.py` | `I4_fin2_posctl.out` | Same-engine high-crossing seed as a positive control (net level) |
| `I4_fin2_power.py` | `I4_fin2_power.out` | Ratio power with Fieller CI; positive-control power |
| `I4_f2_ledger.sh` | console | Per-call cost of past VLM calls, from the ledger |

The key new observations follow.

**Stubs** (`I4_fin2_stats_ef.out` E; `I4_fin2_stubcheck.out`)

- Selected C1 drawings: 57 drawings, total X = 352, 116 label nets, and 0 crossings involve a stub.
- All L@s drawings: 316 drawings, X = 2032, 536 label nets, 0 stub crossings.
- Every stub is exactly 10 px; there are 1637 of them.

**Toggle factorial, v1** (`I4_fin2_factorial.out`): second-LLM-net toggle.

- Of 330 ordered pairs, 248 do not have both nets drawn as labels in C1.
- 64 pairs keep N1's geometry and labels fixed. In those, wiring N2 changes the crossings on N1 by −1 (3), 0 (60) and
  +1 (1).

**Toggle factorial, v2** (`I4_fin2_factorial2.out`): crossers-to-labels toggle.

- 113 toggled nets: 40 have no crossers; 45 have crosser labels rolled back; 23 have N1 re-routed; 5 match.
- Of the 5 matched items, 3 lose one crossing and none lose two.
- N1 has a port/name tag when wired in 106 of the 113 and is unnamed in 7.

**Drawing-level editor feasibility** (`I4_fin2_bridge.out`), on C1w at ANCHOR's selected seeds:

- 116 toggled nets. Crossings on N1 when wired: 0 (42), 1 (37), 2 (23), 3 (9), ≥4 (5).
- `label_net` (N1's C1 label positions are free in C1w): 110/116.
- Straight-cut bridges, all crossings of N1 bridgeable:
  - at ±20 px cut: 13 items;
  - at ±12 px cut: 32 items over 23 circuits, with x of 1 (20), 2 (11), 3 (1);
  - at ≤ ±10 px cut: 0, because the label box hits N1 itself.
- The main blocker is a crosser segment too short around the crossing (bends nearby).
- Netlabel boxes are 30×10 px (322), 40×10 (81) or 50×10 (40).

**Positive control** (`I4_fin2_stats_ef.out` F; `I4_fin2_posctl.out`)

- Same engine, Rules-BoN 4-seed pool, X range ≥ 3 in 38/90 AG-test circuits and 43/90 AG-dev circuits. Mean range by
  tier: L 7.5, M 2.5, S 0.
- E@0 vs Rules-BoN's selected drawing: 24 circuits (M 8, L 16) are ≥ 3 crossings worse; 20 of them have a net with
  ≥ 3 more crossings, 51 nets in total.
- **ELK − Rules-BoN**: X +46.6 (68/90 circuits ≥ +3). Among the M/L circuits, 55/60 have ≥ 5 nets whose wire crosses
  ≥ 3 more wires in ELK.
- Weave gave no per-net match at all (0 nets in 60 circuits), consistent with its wires not carrying our net ids; it is
  not used as a positive control.
- D3_lt human LTspice drawings: X 0.35, the same as Rules-BoN (n = 52). They are not a "hard" anchor.

**T6 uniqueness** (`I4_fin2_t6.out`)

- 16 AG-test circuits with 6–25 devices; 160 single-pin moves that each change the circuit.
- Restoring single-pin edits searched over all pins × (the nets of the drawing ∪ the nets of the reference).

| Matching rule | Faults with a unique location | Correct location |
|---|---|---|
| Name-anchored, port-bound | **160/160** | 160/160 |
| Name-agnostic (ports anchored only) | 153/160 (7 have 2 locations) | — |

**Power** (`I4_fin2_power.out`): §4.10 and §4.9.

**VLM cost per call**, ledger list prices (`n2s/llm.py` PRICES L37-48):

| Call type | Cost per call |
|---|---|
| read-back, gpt-6-astra | $0.150 (5994 in / 2992 out tokens) |
| read-back, claude-opus-5-5 | $0.012 (1355 / 204) |
| judge, gpt | $0.046 |
| judge, grok | $0.051 |

---------------------------------------------------------------------------------------------------------------------

## 3. Root cause

1. **The selection score.**
   - `agent.py:score` L181-188 contains the term `+ 0.3 * ev["n_labels"]`, a literal with no parameter and no
     provenance.
   - `n_labels` counts every netlabel instance (`metrics.py:readability` L169), including single name tags.
   - The reader-cost metric reported in the paper, Lw (`pipeline.py:evaluate` L48-55), counts symbols on non-rail nets
     with 2 or more labels.
   - The other weights are equally a priori: 0.2 per bend, 0.001 per unit of wirelength, and
     `10*(1 − convention_score)`, where the convention score comes from the generator's own recognizer.
   - The break-even rates have wide CIs that all contain 0.3 (§2.1). So "ANCHOR is more readable than Rules-BoN" hinges
     on a constant that nobody measured, and the existing data cannot settle it.
2. **Crossings are mechanically reducible by labels.**
   - `metrics.readability` L126-135 counts crossings only between drawn segments.
   - `realize.py` L214-237 draws a label net as one label per pin. Each label gets a routed 10-px pin-to-label stub
     (L236-237). It is all-or-nothing, with rollback at L226-234.
   - The fallback at L249-275 turns unroutable pieces into labels.
   - Stubs *can* cross in principle. Measured: none do (0/536 nets). So a labelled net effectively stops contributing
     crossings.
3. **The label decision changes the placement.**
   - `place.py:place` L454-455 calls `island_split(c, label_nets)`. At L428, `cut = set(label_nets)` cuts the device
     graph at those nets, and L430-440 add auto-bridge labels on top.
   - ANCHOR vs Rules-BoN therefore differs in three ways:
     - placement;
     - seeds: ANCHOR's pool is 3 labelled seeds (0–2) plus the default seed 0, Rules-BoN's is seeds 0–3
       (`agent.py:run_agent` L291-307 vs `run_bench.py` L110-121);
     - selection.
   - At fixed seed, the label-induced placement *adds* +0.78 crossings when those nets are wired, and drawing them as
     labels removes 2.29 (`I4_fin_pools.out` [3]).
4. **Pool-size confounds in the offline comparisons.**
   - The round-3 "matched label budget" table and the high-weight end of the weight sweep compared ANCHOR's pool, which
     has at most one label-free candidate, against Rules-BoN's four seeds:
     - matched budget: b=0 +1.60, b=4 +1.02;
     - weight sweep: w=2 +0.66, w=∞ +1.63.
   - With equal 4-seed pools, the sweep stays at ΔX −0.80 to −0.89 for w ≤ 2 and reaches −0.13 (n.s.) at w = ∞
     (`I4_fin_pools.out` [2]).
5. **The read-back is a transcription task, scored without names.**
   - `evals.py:visual_roundtrip` L25-42 asks the reader to use the printed names (`READ_PROMPT` L18-22).
   - It is scored with `graph.equivalent` (graph.py L61-68), which ignores names, and with `connection_f1`
     (graph.py L163-177).
   - Swapped ports or swapped device identities therefore score as exact.
   - No drawing is passed in, so errors cannot be attributed to label nets or wire nets.
   - It ran only on tiers S–M and on ALIGN designs ≤ 40 devices (`launch_v2_stage3.sh` L12, L20).
6. **The judges are task-free and position-biased.**
   - `evals.py` L45-47 and L61-67 score (A,A) and (B,B) verdicts as 0.5, the same as a tie.
   - `analyze_v2.py` L244-252 counts them as ties.
7. **The human instrument cannot answer the question.**
   - `make_human_study.py` offers only A/B/same buttons (L53). It records `ms` at L72. The key at L126 holds only
     circuit/x/y/n_dev/set.
   - `analyze_human_study.py` L72 reads only `preferred`.
   - There are no tasks, no ground truth, no condition isolating labels, no positive control, no power analysis and no
     responses.
8. **No generator-independent ground truth.** `metrics.conventions` uses `n2s.recognize`, which also drives placement.
9. **Stimuli are not reproducible by default.**
   - The placement depends on the CP-SAT worker count (`place.py` L322; `I4_fin_det.out`). Under 4 workers, ag0511 gives
     X = 10 instead of the logged 6.
   - The final runs pinned `N2S_CPSAT_WORKERS=2 PYTHONHASHSEED=0 N2S_CPSAT_DET=1` (`launch_v2_stage1.sh` L8).
10. **No tool holds geometry fixed while changing one net's form.** The router re-routes nets and labels roll back
    (§2.3, factorial v1/v2). So "orthogonal" manipulations need a drawing-level editor.

---------------------------------------------------------------------------------------------------------------------

## 4. Design

### 4.1 Estimands and contrasts (must-fix 1; should-fix "C3 mandatory")

| Code | Drawing | Role |
|---|---|---|
| **C1** | ANCHOR's selected drawing | the method |
| **C1w** | same intent, seed, island cut, placement, pitch rung, renderer and solver env; the LLM's label nets routed as wires; auto-bridge labels unchanged; every toggled net that has a non-auto name gets a port/name tag | label form at fixed placement |
| **C3** | I3's headline no-LLM label control R3 (bias/clock names, within the method gate) at symbol budget B = Lw of C1, best of an equal 4-seed pool (I3 design, headline control and budget rule) | "is the LLM's *choice* of labels needed?" |
| **C2** | Rules-BoN's selected drawing | whole-pipeline product comparison |
| **E-edit cells** | one C1w drawing edited by `n2s.stimuli` (§4.4): WW, WB, LW, LB | calibration (H3) |
| **P-hard / P-easy** | ELK layout / C2 drawing of the same circuit, same renderer | positive control |

**Questions and contrasts**

- **Q-mech (primary): is reading the LLM-labelled nets as labels faster or slower than tracing the same nets as wires
  at fixed placement?**
  - Contrast: C1 vs C1w (H1 time, H2 accuracy).
  - Only the drawing form of the toggled nets differs, plus whatever re-routing of other nets the new wires force.
    That re-routing is recorded per item as path features.
- **Q-LLM (secondary, mandatory when available): do LLM-chosen labels read better than rule-chosen labels at matched
  label budget?**
  - Contrast: C1 vs C3 (H4).
  - This is the only human test of the user's point 3.
  - If I3's R3 net selector is not frozen by 10-24 (gate G-C3), the block falls back to C1 vs C2 and the paper makes no
    LLM-necessity claim from human data.
- **Q-pipe (secondary, descriptive): ANCHOR vs Rules-BoN as shipped.**
  - Contrast: C1 vs C2 (H5).
  - In the human study this gets a few items in block C (§4.9). In full it is reported in geometry (equal-pool numbers,
    §2.1) and in the VLM battery.
- **Calibration (H3): reader cost of a label hop relative to a crossing.** Estimated only from the E-edit cells (§4.10).

**Exclusion rule (pre-registered).**

- Every "LLM label effect" stimulus or estimate (H1–H4, E2, E4) uses only circuits whose **selected** ANCHOR drawing
  contains ≥ 1 LLM label net drawn as labels. That is 57/90 AG-test circuits; 52 of them give a valid C1/C1w pair
  (5 roll back; `I4_fin_pools.out` [4a]).
- The 33 other circuits are never pooled into an LLM-effect estimate. They supply:
  - null items: 29 drawings identical to Rules-BoN;
  - a seed-noise estimate: the 4 differing drawings.
- Tables report all-90 numbers only next to the 57/33 split.

**Why C1w is not "the best wired drawing".** The C1 placement was optimized with the label nets cut out. Drawn with
wires, it is worse than the unlabelled placement: E→W adds +0.78 crossings and +3.48 bends. So C1 vs C1w measures the
cost of the label *form* at fixed geometry. "Labels vs the best wired alternative" belongs to C1 vs C2. The paper must
say this.

### 4.2 Data model

**Per-net drawing style.** New function `metrics.net_styles(sch_eval) -> dict[net, NetStyle]`:

```python
NetStyle = {"style": "wire" | "label" | "tag" | "rail",          # label: >=2 netlabel symbols; tag: exactly 1
            "n_symbols": int, "label_xy": [(x, y)], "dispersion": float,   # mean pairwise label distance / diagonal
            "crossings": int, "stub_crossings": int, "bends": int, "wirelength": float, "named": bool}
```

**Additions to `pipeline.evaluate`** (dicts go to artifacts and manifests only; `run_bench` already drops dict values
from rows):

- `label_jumps` = Σ over label nets of (k − 1);
- `label_dispersion`;
- `placement_hash` = sha1 of the sorted (dev, row, col, flipH, flipV), the pitch rung and the solver env;
- `style_by_net` and `net_styles`.

**Stimulus manifest** (`human_study/stimuli/manifest.json`): one entry per (circuit, condition).

```json
{"circuit": "ag0805", "set": "ag_test", "condition": "agent_labels_wired",
 "intent_src": "runs/A3_test/artifacts/ag0805__agent_labels__claude-sonnet-5.intent.json", "intent_sha256": "...",
 "cand": {"src": "plan0", "seed": 1}, "selected_llm_label_nets": ["VB1", "VB2"], "toggled_nets": ["VB1", "VB2"],
 "edited_from": null, "edit_ops": [], "rung": 0, "placement_hash": "...", "drawio_sha256": "...", "png_sha256": "...",
 "png_scale": 1.5, "renderer": {"commit": "...", "mode": "deliverable"},
 "solver_env": {"N2S_CPSAT_WORKERS": 2, "N2S_CPSAT_DET": 1, "PYTHONHASHSEED": 0, "ortools": "9.15.6755"},
 "metrics": {"X": 12, "Lw": 0, "bends": 70, "label_jumps": 0}, "log_match": true}
```

**Task item** (`data/tasks/<set>.jsonl`, copied into the study key):

```json
{"item_id": "t_ag0805_T2_03", "circuit": "ag0805", "set": "ag_test",
 "block": "main_test|positive_control|calibration_dev|llm_choice|known_answer|practice",
 "task": "trace_connection|net_members|signal_path|trace_feedback|identify_diff_pair|locate_error",
 "question": {"pin": ["M12", "g"]}, "answer": [["M12", "g"], ["M7", "g"], ["M9", "d"]], "answer_source": "netlist",
 "accepted_answers": null, "selected_llm_label_nets": ["VB1", "VB2"], "touches": ["vb1"],
 "stratum": "toggled|untoggled|null|known_answer|factorial", "tier": "L", "drawings_identical": false,
 "answer_readable_from_name": false, "net_class": "bias",
 "conditions": {"agent_labels":       {"placement_hash": "...", "renderer": "...", "style": {"vb1": "label"},
                                       "path": {"label_hops": 2, "crossings": 0, "bends": 2, "length_px": 180,
                                                "label_distance": 0.41, "n_same_name": 3}},
                "agent_labels_wired": {"placement_hash": "...", "renderer": "...", "style": {"vb1": "wire"},
                                       "path": {"label_hops": 0, "crossings": 2, "bends": 5, "length_px": 860}}}}
```

**Response** (one JSON file per participant, downloaded by the participant; nothing is uploaded):

```json
{"alias": "p07", "experience_years": 4, "tools": ["Virtuoso"], "uses_net_labels": "often", "screen": [1920, 1080],
 "list": 5, "answers": [{"item": "t_ag0805_T2_03", "condition": "agent_labels", "answer": [["M12","g"],["M7","g"]],
 "t_question_ms": 0, "t_image_ms": 2810, "t_submit_ms": 24093, "confidence": 4, "cant_tell": false,
 "zoom_events": 1, "pan_events": 0, "order": 17}]}
```

**`configs/reader_cost.json`**:

```json
{"default": "published",
 "published": {"label_basis": "n_labels", "label_weight": 0.3, "bend_weight": 0.2, "wl_weight": 0.001,
               "calibrated": false, "provenance": "a priori, round 2 (agent.py:score L181-188); not measured"},
 "calibrated_v1": null}
```

`calibrated_v1` is filled only by §4.10, and only when w\* is identified:

```json
{"label_basis": "trace", "beta": {}, "task_mix": {}, "study": "OSF id", "ci": {}, "medium": "static PNG", "calibrated": true}
```

### 4.3 Ground-truth layer `src/n2s/comprehension.py` (must-fix 7, must-fix 6)

**Imports.** Only `netlist.py`. A test enforces this. The module never uses `recognize` or `metrics`.

```python
Edge = NamedTuple("Edge", [("u", str), ("v", str), ("dev", str), ("kind", str)])   # kind in {"ctl", "pass"}

transfer_edges(c, model="free" | "sd" | "ds") -> list[Edge]
same_net(c, a: tuple[str, str], b: tuple[str, str]) -> bool        # (dev, pin); bulk pins excluded
net_members(c, net) -> set[tuple[str, str]]
reaches(c, src_net, targets) -> bool                               # BFS on transfer_edges
has_feedback(c, out_net, in_nets) -> bool                          # reaches(out_net, in_nets)
graph_loop_devices(c) -> set[str]                                  # candidate loops, polynomial (below)
signal_paths(c, src, dst, model="free", max_paths=50) -> PathAnswer   # .length, .paths, .unique
signal_path(c, src, dst) -> list[str]                              # unique free-model path, [] otherwise
accepted_answers(c, task, *args) -> set                            # every correct answer
is_correct(c, task, args, response) -> bool                        # response in accepted_answers
stable_answer(c, task, *args) -> answer | None                     # identical under free/sd/ds, else None
check_loop_annotation(c, annotation) -> list[dict]                 # each annotated loop + graph_consistent flag
feedback_items(c, annotation) -> list[item]                        # [] when annotation is None
fault_locations(ref, drawn) -> set[str]                            # T6 (below)
t6_item_valid(ref, drawn) -> bool                                  # len(fault_locations) == 1
```

**Transfer graph rules**

- **Rails** (ground and supply, by name and rail context) are **removed**: no edge enters or leaves a rail. This
  matters: in 4/71 AG-test output nets, reachability back to the input changes if rails are traversable
  (`I4_fin_tasks.out`).
- **Independent sources** (V, I) are not traversable. A differential source between vinp and vinn is a stimulus, not
  a path.
- **MOS**: g→d and g→s are control edges (`ctl`). d↔s is a pass edge (`pass`, both directions).
- **BJT**: b→c and b→e are `ctl`; c↔e is `pass`.
- **R, C, L, diode**: both directions.
- **VCVS/VCCS**: cp, cn → p, n.
- **CCCS/CCVS**: the controlling V source's nets → p, n.
- `model="sd"/"ds"` give a directed channel in the SPICE orientation and in the swapped orientation. They exist only so
  `stable_answer` can reject orientation-dependent answers.
  - With a directed s→d edge, 61/87 input→output shortest-path answers and 33/71 reachability answers change when every
    MOS has d/s swapped (`I4_fin_dirs.out`).
  - The free model changes in 0/87.

**Loops without enumeration**

- `graph_loop_devices(c)` returns every transistor whose control edge g→{d,s} (b→{c,e}) lies on a directed cycle:
  `reaches(d, {g})` or `reaches(s, {g})`.
- Diode-connected self-edges (g == d) are skipped.
- Cost: O(#devices × (V + E)). No `simple_cycles` and no `cycle_basis` (enforced by the v2 test).
- These are **candidate** loops only. The rule fires on compensation and CMFB loops and on mirror/diff-pair channel
  loops. Measured with the prototype in `I4_fin2_stats.out` G:

| Circuit | has_feedback(out → inputs) | Graph candidate loops |
|---|---|---|
| Miller open-loop (Cc + Rz, CL) | False | M4 (mirror), M6 (Miller) |
| Same, closed loop (R1/R2 to fb) | True | M2, M4, M6 |
| Fully differential OTA with resistive CMFB | False | M3, M4, M6, M9 |

- Therefore T4 items (trace_feedback) come **only from annotation** (`feedback_items(c, None) == []`).
- `check_loop_annotation` flags annotated loops that are not graph-reachable. Such a loop is an annotation error to be
  adjudicated, never an item.

**Signal paths**

- A shortest path by device count is not a designer's signal path.
- T3 items are used only when the path is unique under all three channel models **and** an annotator confirms it, or
  when the annotators supply an accepted set (`accepted_answers`).
- 28/87 AG-test input→output queries are ambiguous (`I4_fin_tasks.out`).

**T6 locate_error, redefined (must-fix 6)**

- The participant gets the **reference netlist**: device names, types and terminal→net with named ports and nets
  n1…nk, plus the port list with fixed bindings.
- The drawing contains **one injected drawing error**:
  - in C1, a label instance renamed to another net's name;
  - in C1w, the matching wire end re-attached to that net.
- Both are the same single pin move at netlist level, so the ground truth is identical across conditions.
- The participant clicks the faulty device or label.
- **Validity check.**
  - `fault_locations(ref, drawn)` is the set of devices for which some single-pin re-assignment (to any net of the
    drawing or of the reference) makes the drawing **name-anchored and port-bound equivalent** to the reference. It
    reuses I2's port-binding check, with MOS d/s symmetric.
  - The item is valid iff that set has exactly one element (and the drawing is not equivalent).
  - Measured: 160/160 single-pin faults are unique under name anchoring. Without device names, 7/160 have two
    locations. So the item **must** show device names, as all our drawings do.
- **Status:** T6 is a full-version task, secondary, and not in the MVP.

**Task types and answer sources**

| Code | Task | Answer | Source | MVP |
|---|---|---|---|---|
| T1 | trace_connection: "is pin A connected to pin B?" | yes/no, balanced | netlist | **primary** (block A) |
| T2 | net_members: "click every terminal on the highlighted pin's net" | pin set (exact and F1) | netlist | **primary** (blocks A, P, B) |
| T3 | signal_path: "next device after X on the path vin→vout" | device, accepted set | `stable_answer` + annotator | secondary, only if stable/annotated |
| T4 | trace_feedback | yes/no + closing device | annotation, checked by `check_loop_annotation` | full version |
| T5 | identify_diff_pair | 2 devices | annotation (2 annotators, κ) | full version (optional in block A if annotated by 10-24) |
| T6 | locate_error | device | injected drawing fault + `t6_item_valid` | full version |

**Annotation** (`data/annotations/{ag_dev,ag_test}.json`; protocol shared with I6/I8)

- Two analog designers annotate the netlists blind to all drawings and to the recognizer output. They are not
  participants.
- They record input pair(s), the main path, loops with type (global, local, compensation, CMFB, bias) and port roles.
- κ is reported per field and disagreements are adjudicated.
- Consistency is checked automatically: an annotated pair must share a channel net and have distinct gate nets, and
  annotated loops must be graph-consistent.

### 4.4 Stimuli: router toggle, drawing editor, positive control (`scripts/make_stimuli.py`)

**Router-level toggle** (`agent.py`):

```python
realize_intent(c, st, intent, time_limit=10.0, seed=0, wire_label_nets: bool | set[str] = False)
```

- In `_realize_intent`, `place()` still receives `plan["label_nets"]`, so the island cut is identical.
- The realized label set is `(set(plan["label_nets"]) | pl.auto_labels) - W`, where W = all intent label nets when the
  argument is `True`, or the given set.
- Toggled nets that have a non-auto name get a port/name tag (`port_nets ⊇ W ∩ named`), so names stay visible in both
  conditions. 106/113 toggled nets already have one; 7 would otherwise be unnamed (`I4_fin2_factorial2.out`).
- `ev` gains `placement_hash`, `style_by_net` and `net_styles`.

**Drawing-level editor (new `src/n2s/stimuli.py`)** — the only source of orthogonal calibration stimuli:

```python
label_net(sch, c, net) -> Schematic           # delete net's wires/dots; one label per pin at the C1 label position
                                              # (10-px stub, same as realize.py L236-237); nothing else moves
bridge_crossings(sch, c, net, gap=12) -> Schematic   # every wire crossing `net` is cut +-gap px around the crossing;
                                              # the two cut ends get a same-name label pair; `net` keeps its geometry
net_crossings(sch, net) -> int
```

- Every output is re-read and must pass `equivalent(c, extract(read_drawio(...)), "strict")`.
- It must also have 0 symbol overlaps, 0 wire-through-symbol and no label box intersecting a wire. Otherwise the item
  is rejected.
- Feasibility on C1w at the selected seeds (`I4_fin2_bridge.out`):
  - `label_net` positions free: 110/116;
  - straight-cut bridges: 13 (±20 px) to 32 (±12 px) of the 74 nets with ≥ 1 crossing.
- Planned extensions: L-shaped cuts, label placement on either side, and all four seeds (525 toggled nets).
- **Gate G-cal**: if the implemented editor yields ≥ 24 valid items (AG-dev or AG-test seeds not used in block A) by
  10-24, block B is in the MVP. Otherwise block B is full-version only.

**`make_stimuli.py`** (promotes `r3/I4/I4_fin_regen.py`)

1. Read the saved intent and candidate log.
2. Re-select with the published score; this reproduces 90/90.
3. Re-realize C1 in the pinned solver environment and require identical metrics and drawio hash vs the stored artifact
   (`log_match`). Otherwise reject. The script **refuses to run** unless `N2S_CPSAT_WORKERS=2 N2S_CPSAT_DET=1
   PYTHONHASHSEED=0`.
4. Realize C1w.
5. Realize C3 from I3's R3 net selector (equal 4-seed pool, budget B).
6. Build the E-edit cells with `n2s.stimuli`.
7. Build the positive control:
   - P-hard = the stored ELK drawing of the same circuit (`baselines/elk.py` uses the same symbol library, `LIB` and
     `choose_symbol`, and the same emitter);
   - P-easy = C2.
   - Keep only items whose answer path crosses ≥ 5 more wires in P-hard (minimum 3).
   - Circuits come from AG-dev, disjoint from block A. At circuit level, AG-dev ELK drawings have +48.1 crossings over
     Rules-BoN, and 64/90 circuits are ≥ +3. The net-level counts above were measured on AG-test; `make_stimuli.py`
     reports the AG-dev item count before the freeze.
8. Render every PNG once, at the same px per grid unit.

**Validity of a C1/C1w pair**: both drawings exact, the same pitch rung, every selected LLM label net drawn as labels
in C1 and as a wire in C1w, and no fallback labels on toggled nets. Rejected pairs are counted and reported.

**Freeze.** Stimuli are generated **once**, after the renderer/style freeze (I1/I2/I7 deliverable mode, 10-27). Their
hashes go into the OSF amendment, and they are never regenerated during the study.

### 4.5 Read-back and judge measurement

**`evals.score_readback(c, rc, drawing=None) -> dict`**

1. **Device matching.**
   - Exact name, case-insensitive.
   - Then tolerant matching: same kind, and edit distance ≤ 1 or a hierarchy-prefix strip (`xi0_mn0`→`mn0`), with a
     unique best match.
   - Then Hungarian assignment on pin-net incidence for the rest.
   - Counts `name_typos` and `unmatched`.
2. **Per-net membership.** The original net's multiset of (device, pin class) incidences, with MOS d/s merged as `ds`,
   must appear as one reader net. This gives `correct`.
3. **Port binding.** Uses I2's fixed-port table and comparison. Each named net must carry its name on the reader net
   with that membership. This gives `name_ok`.
4. **Error class.**
   - none or `name_typo_only`;
   - `port_binding`: memberships right, names wrong;
   - `device_identity`: memberships wrong but the name-agnostic isomorphism holds;
   - `net_membership`: anything else.
5. **Drawing styles.** With `drawing`, each net record carries `style`, `n_symbols`, `crossings` and `dispersion`.
6. **Legacy columns.** `exact_iso` (the old `vrt_exact`) and the old F1 are kept so round-2 numbers stay comparable.

**Other changes**

- `visual_roundtrip(..., drawing=None)` calls `score_readback`.
- `scripts/rescore_readback.py` replays the cache offline (the cache-key replay of `I4_analysis.py` part C) and
  **dedupes byte-identical PNGs**: one record with a multiplicity, counted once in paired statistics. It reports the
  effective n.
- **Judges.** `evals.preference` returns `consistent` ∈ {win, loss, tie, position_biased, mixed}. `analyze_v2.py`
  (L244-252) prints these as separate columns and lists the missing judgments (grok 85/90).
- **Per-net VLM logistic model.** Presented as descriptive only (should-fix): style is endogenous, because only named
  nets can become labels. The main VLM evidence is the within-net McNemar test:
  - gpt 0.622 vs 0.400, discordant 12/2, p = 0.013;
  - opus 0.356 vs 0.044, discordant 14/0, p = 1.2e-4;
  - control nets (wire in both drawings): p = 1.

### 4.6 Reader-model metrics

- `metrics.net_styles` (§4.2).
- `metrics.trace_features(sch_eval, net, a, b) -> {label_hops, crossings, bends, length_px, label_distance,
  n_same_name, stub_crossings}`:
  - on a wired net: the tree path between the two pins;
  - on a label net: hops between the two pins' labels, plus the stubs.
- Every table that reports X also reports Lw, `label_jumps` and X + λ·Lw for λ ∈ {0.25, 0.5, 1}. This includes the
  Weave/ELK headline (consistent with I3).
- `trace_cost(drawing, task_mix, beta)` = the expected trace cost over a task distribution (§4.10).

### 4.7 Selection score — decision (a) (must-fix 8)

```python
def score(ev, label_weight=None, label_basis=None, cfg=None) -> float
```

- With no arguments it reads `configs/reader_cost.json["published"]` (basis `n_labels`, weight 0.3) and reproduces
  every stored `sel_score`. This is guarded by `test_I4_selection_score_v2.py::test_default_reproduces_published_scores`,
  which **passes today** on more than 500 A3_test rows.
- `label_basis` takes three values:
  - `"n_labels"`: the published basis;
  - `"lw"`: wire-replacing symbols only;
  - `"trace"`: §4.10, which needs a calibrated config.
- The non-default bases are used only for offline sweeps (`reselect_label_weight.py`), and by a new method version
  `agent_labels@cal`. That version is created only if w\* is identified (§4.10), is run end-to-end on every set, and is
  reported as a separate row.
- Changing the default would change 195/1080 AG-test candidate scores and the published selection: at w = 0.3, the Lw
  basis gives X 4.77 / Lw 4.22 instead of 4.73 / 4.14.
- So the published configuration stays the frozen result. Test status:
  - `test_I4_selection_score.py::test_single_name_tags_are_not_charged_as_wire_replacing_labels` is **superseded**,
    removed from acceptance, and replaced by the explicit opt-in test
    `test_lw_basis_is_opt_in_and_ignores_single_tags`;
  - `test_label_exchange_rate_is_an_explicit_calibratable_parameter` stays valid.

### 4.8 VLM task battery (proxy only)

- **`evals.ask_task(png, item, model) -> {answer, confidence, raw}`.** JSON answer; same items, ground truth and scale
  as the humans.
- **Command:** `run_evals.py --tasks data/tasks/ag_test.jsonl --conditions agent_labels,agent_labels_wired,rules_bon,r3_matched,posctl`.
- **Scope** (decision D5):
  - 57 circuits × 4 items (T1/T2) × 4 conditions × 2 readers = 1824 calls;
  - positive control: 20 circuits × 2 items × 2 × 2 = 160;
  - L-tier read-back: 30 circuits × 3 same-engine methods × 2 readers = 180;
  - ALIGN ≤ 45 devices: about 20.
  - About **2.2k calls**.
- **Cost at ledger list prices:**
  - gpt task call ≈ $0.08 (≈ 6k in / 1.2k out); opus ≈ $0.012; read-back $0.150 / $0.012;
  - total ≈ **$110**; budget cap $150.
- Readers: gpt-6-astra and claude-opus-5-5, temperature 0.
- **Known bias, stated next to every number:** VLMs transcribe label-drawn nets better (McNemar above). The battery is
  proxy evidence and never comprehension evidence. It is also gated by its own positive control.

### 4.9 Designer comprehension study (must-fix 1, 3, 4, 5)

**New files**

- `scripts/make_comprehension_study.py` → `human_study/comprehension.html` + `comprehension_key.json`
- `scripts/analyze_comprehension_study.py` (Python preparation + R `lme4`/`lmerTest` script)
- `human_study/PREREG_I4.md`

**Page**

- Self-contained and offline; the participant downloads a JSON file.
- Consent; experience questions (years, tools, habitual use of net labels).
- A practice block (3 trials) that explains the label convention.
- **Per trial:**
  - the **question is shown first**, as text plus the highlighted target if any;
  - "Show drawing" reveals a preloaded image;
  - RT runs from **image onset** (`performance.now`) to submit;
  - the image is at a fixed scale, the same px per grid unit in all conditions, with identical zoom/pan controls;
    zoom and pan events are logged;
  - answer widgets: yes/no; clickable pins/devices (hit boxes from the drawio geometry); an ordered list;
  - "can't tell";
  - confidence 1–5.
- Medium: a static image in a browser, with no net highlighting. Any w\* applies to this medium (§4.10, should-fix).

**Blocks (MVP; about 55 timed trials, about 35–40 minutes)**

| Block | Circuits | Conditions (lists) | Items per participant | Tasks | Purpose |
|---|---|---|---|---|---|
| Practice + **manipulation check** | hand-made | — | 3 + 3 known-answer (2 pins joined only by same-name labels, 1 by a short wire) | T1 | label convention understood; attention/exclusion |
| **P: positive control** | AG-dev (ELK available), disjoint from A | P-easy vs P-hard (2) | 8 (4 + 4) | T2 | gate G-pc |
| **A: main** | AG-test, the 52 valid C1/C1w circuits; tiers L 50%, M 50%, S 0% | C1 vs C1w (2) | 24 (12 + 12) | T1 14, T2 10 | H1, H2 |
| **B: calibration** (only if G-cal) | AG-dev / unused AG-test seeds | WW, WB, LW, LB (4) | 16 (4 per cell) | T2 | H3 (exploratory in MVP) |
| **C: LLM choice and pipeline** | AG-test circuits not in A, plus 2 null items from byte-identical drawings | C1, C3, C2 (3) | 9 (3 + 3 + 3) | T1/T2 | H4 (C1 vs C3), H5 (C1 vs C2), descriptive |

**Assignment.** Latin squares over circuits within each block: a participant sees each circuit once, and all items of a
circuit share its condition. The block order is counterbalanced, and trial order is random within a block.

**Item selection** (seeded script, pre-registered)

- Block A T1 "yes" items: two pins of a toggled net, so C1 needs a label match.
- Block A T1 "no" items: a toggled-net pin and a pin of a net adjacent in the drawing.
- Block A T2 items: toggled bias/clock nets.
- Stratification by tier and by crossings-when-wired (0 vs ≥ 2).
- Every item records `answer_readable_from_name` and the label-search features (`label_distance`, `n_same_name`,
  `net_class`: on the signal path vs bias/clock).
- The share of realistic task instances that touch a toggled net is reported, so effects can be re-weighted:
  - T1 6.0%, T2 10.9%, T3 11.5%;
  - T3 touches label nets only at its endpoints (`I4_fin_tasks.out`).
- The task mix is fixed in the pre-registration and never tuned after data.

**Pre-registration (OSF, timestamped)**

- **Hypotheses**
  - Gate G-pc: P-hard is slower (log RT) or less accurate than P-easy, one-sided α = 0.05.
  - H1: log RT, C1 vs C1w (two-sided).
  - H2: accuracy, C1 vs C1w.
  - H3: β_X and β_hop from block B (exploratory in the MVP).
  - H4: C1 vs C3.
  - H5: C1 vs C2 (secondary, CIs only).
- **SESOI:** ±10% time and ±8 pp accuracy (decision D7).
- **Exclusions**
  - Participants who fail ≥ 2 of the 3 known-answer items, or both label-convention items.
  - Trials with RT < 2 s.
  - RT above the per-task 97.5th percentile of the **pilot** is winsorized.
- **"Can't tell"** counts as incorrect for accuracy and is censored at the cap for time-to-correct. It is excluded from
  the all-answered-trials RT model, and its rate is reported per condition.
- **Primary time model** on **all answered trials**, not only correct ones:
  `log(rt) ~ cond * task + (1 + cond | participant) + (1 + cond | item)` [+ `(1 | circuit)` when a circuit has 2
  items]. A correct-only model is a sensitivity analysis.
- **Accuracy:** `glmer(correct ~ cond * task + (1 + cond | participant) + (1 + cond | item), binomial)`.
- **Joint outcomes:** balanced integration score per participant × condition, and time-to-correct (mixed Cox model or a
  rank-based alternative).
- **Label-search covariates** (secondary model): `label_distance`, `n_same_name`, `net_class`,
  `answer_readable_from_name`.
- **Simplification order** for singular or non-converging fits:
  1. drop the correlations;
  2. drop the participant slope;
  3. drop the item slope.
  The by-item slope model is reported whenever it converges.
- **Multiplicity:** Holm across H1/H2. Effects with 95% CIs by task and by tier.

**Decision rules**

- **G-pc first.** If the positive control is not detected, H1, H2, H4 and H5 are reported descriptively as "battery
  insensitive". No superiority, inferiority or equivalence statement is made.
- **MVP (N < 48)** has three outcomes:
  - *Better*: the time CI is below 0, and accuracy is not below −8 pp.
  - *Worse*: the time CI is above 0, or the accuracy CI is below 0.
  - *Inconclusive*: anything else.
  - **There is no "equivalent" outcome in the MVP.** At the planned N = 16–24 with K = 12 items per condition, TOST
    power is 0.13–0.44 even with no item heterogeneity, 0.04–0.28 at item-slope SD 0.1, and ≈ 0 at 0.2
    (`I4_fin_power.out`). The analysis script never prints "equivalent" below `equivalence_min_n` (enforced by the v3
    test).
- **Full study:** N is chosen from the pilot variance components to give ≥ 0.8 TOST power (≥ 48 under the round-3
  assumptions). That adds the *Equivalent* branch: the TOST 90% CI is within ±log 1.10 and accuracy within ±8 pp.

**Power** (re-estimated from the pilot before the main study)

- **H1** (`I4_fin_power.out`, analytic LMM with by-item slopes, 15% time effect, K = 12 per condition):

| N | Power |
|---|---|
| 16 | 0.55–0.76 |
| 24 | 0.65–0.90 |
| 32 | 0.71–0.96 |

  The range depends on the item-slope SD (0.2 to 0).

- **G-pc** (`I4_fin2_power.out` (2), one-sided α = 0.05):

| Effect θ (log RT) | N = 8–24, K = 8–12 |
|---|---|
| 0.30 | 0.76–0.98 (N=12, K=8: 0.88; N=16, K=12: 0.98) |
| 0.15 | 0.39–0.62 |

  - The ELK contrast (≥ 5 extra crossings on the answer path, plus longer and more bent wires) is chosen so that
    θ ≥ 0.3 is plausible.
  - The crossing-only, same-engine seed contrast (≈ 3 crossings) would be θ ≈ 0.15–0.3 and too weak to serve as a gate.
  - It is kept only as a graded secondary check in the full version.

### 4.10 Reader-cost calibration (must-fix 3)

**(i) Design: an orthogonal 2×2 at one drawing.** For a traced net N1 with x_i ≥ 1 crossings in C1w, all four cells
are edits of the same C1w drawing (`edited_from` identical):

| Cell | N1 | N1's crossers | Crossings on N1 | Label hops on N1 | Off-path label clutter |
|---|---|---|---|---|---|
| WW | wire | wired | x_i | 0 | 0 |
| WB | wire (same geometry) | bridged | 0 | 0 | bridge pairs |
| LW | labels (`label_net`) | wired | 0 | k−1 (T2) | 0 |
| LB | labels | bridged | 0 | k−1 | bridge pairs |

The model is:

```
log RT = μ + u_p + v_i + (β_hop + b_i) H + (β_X + c_i) X + δ_bridge Br + ε
```

- With the cell means: β_X·x_i = (WW − WB) + (LB − LW), β_hop = LB − WB, and δ_bridge = LB − LW.
- **The crossing manipulation leaves N1's own path (length, bends) unchanged.** That is exactly what the router-based
  toggles could not do (§2.3).
- All of H, X and Br are assigned by design within an item. None is a post-treatment observation.
- Bends and length do not vary within an item, so they are absorbed by v_i.

**(ii) Inference.** w\* = β_hop / β_X, in crossings per label hop.

- Fieller 95% interval, computed from the two-way cluster-robust (participant × item) covariance, with t on
  min(P, I) − 1 df.
- Checked by a percentile bootstrap that resamples participants and items.
- **Task mix (pre-registered).** MVP: net membership only, `task_mix = {"net_members": 1.0}`. Full version:
  {T1: 0.5, T2: 0.5}, with w\* = Σπ_T β_hop,T / Σπ_T β_X,T and per-task estimates also reported.
- **Fallback (pre-registered).** w\* is "not identified" if any of the following holds:
  - the β_X CI includes 0;
  - the Fieller set is unbounded;
  - the Fieller interval is wider than the decision-relevant range [0.1, 1.0].
  In that case the published configuration stays, β_X and β_hop are reported with CIs, and the paper states that the
  exchange rate is unresolved at this N.

**(iii) Power for the ratio** (`I4_fin2_power.out` (1); 1000 simulations; x_i drawn from the measured bridge-feasible
distribution 1: 62.5%, 2: 34.4%, 3: 3.1%; variance components participant .30, item .40, residual .45, slopes
.10/.05 log-s).

| β_X per crossing | P × I | P(Fieller bounded) | Median width (crossings/hop) |
|---|---|---|---|
| 0.05 | 16×16 / 24×24 / 48×32 | 0.14–0.16 / 0.20–0.22 / 0.38–0.41 | 2.6–3.7 |
| 0.10 | 16×16 / 24×24 / 48×32 | 0.32–0.35 / 0.57 / 0.87–0.88 | 1.5–3.5 |
| 0.15 | 16×16 / 24×24 / 48×32 | 0.57–0.60 / 0.84–0.87 / 0.99–1.00 | 0.9–2.9 |

Coverage of the bounded intervals is 0.89–0.95, except 0.74–0.81 when w = 2 at small N.

**Consequence.**

- At MVP scale (P = 16–24, at most 16 calibration items) the ratio is bounded in at most about half of studies, and
  even then it is 2–3 crossings per hop wide. That width spans every decision-relevant value: the λ\* CIs, 0.3, and 1.
- **The MVP therefore pre-registers H3 as exploratory and expects the fallback.**
- The full version needs about 48 × 32 and β_X ≥ 0.10 to bound w\* reliably. It is still wide (≈ 1.5) unless
  β_X ≥ 0.15.
- The pre-registered decision quantity for the full version is therefore not a point weight. It is a **one-sided
  test**: whether the w\* interval lies entirely above the largest break-even (0.46: labels cost more than they save
  on every set) or entirely below the smallest (0.25).

**(iv) From per-hop costs to the selection score** (full version, only if identified)

- The calibrated basis `"trace"` replaces the crossing, bend and label terms with the expected trace cost:

  ```
  ETC = mean over t in D of (β_X x_t + β_B b_t + β_L l_t + β_hop h_t) / β_X
  ```

  - ETC is in crossing units.
  - D is the pre-registered task distribution, computed per candidate with `trace_features`.
  - β_B and β_L come from the full-version items, which vary path length and bends across items. They are reported
    as associations, not as manipulated effects.
- Loop: fit on dev items → freeze into `configs/reader_cost.json["calibrated_v1"]` → re-select the held-out pools from
  the logs (`reselect_label_weight.py`) → regenerate in the pinned environment → report `agent_labels@cal` as a
  separate row.
- **Medium caveat.** Any w\* is for static images without net highlighting. Editors with highlighting (Virtuoso,
  KiCad) make label search cheaper. draw.io, ANCHOR's own output, has no highlighting.

### 4.11 File-by-file changes and interfaces

| File | Change |
|---|---|
| `src/n2s/comprehension.py` (new) | §4.3 interface; imports only `netlist` |
| `src/n2s/stimuli.py` (new) | `label_net`, `bridge_crossings`, `net_crossings`; every output exact-checked |
| `src/n2s/agent.py` | `score(ev, label_weight=None, label_basis=None, cfg=None)` reading `configs/reader_cost.json`; `realize_intent(..., wire_label_nets: bool or set = False)`; name tags for toggled named nets; `placement_hash`, `style_by_net`, `net_styles` in `ev`; `CAND_KEYS` += `label_wire_syms`, `label_jumps` |
| `src/n2s/pipeline.py` | `evaluate`: `label_jumps`, `label_dispersion`, `style_by_net`, `net_styles` (dicts not written to rows) |
| `src/n2s/metrics.py` | `net_styles`, `trace_features`, `trace_cost` |
| `src/n2s/evals.py` | `score_readback`; `visual_roundtrip(..., drawing=None)`; `ask_task`; `preference` returns `consistent` |
| `configs/reader_cost.json` (new) | §4.2 |
| `scripts/make_stimuli.py` (new) | from `r3/I4/I4_fin_regen.py` + `I4_fin2_bridge.py`; pinned solver env (refuses otherwise); C1/C1w/C3/C2/E-edit/positive control; manifest with `log_match` |
| `scripts/make_tasks.py` (new) | items, accepted answers, per-condition path features, seeded stratified sampling, `answer_readable_from_name` |
| `scripts/make_comprehension_study.py` (new) | page + key (§4.9); shared with I8 |
| `scripts/analyze_comprehension_study.py` (new) | data preparation, R export, gates, decision rules (no equivalence below `equivalence_min_n`), Fieller/bootstrap for H3 |
| `scripts/rescore_readback.py` (new) | offline name-anchored rescoring of cached read-backs, with dedupe |
| `scripts/reselect_label_weight.py` (new) | λ\* with bootstrap CIs; same-seed and same-placement rates; equal-pool sweeps and budgets; Pareto; decomposition; `--regen` refuses a different solver env |
| `scripts/run_evals.py` | `--tasks/--conditions` mode; read-back tiers include L; `--max-dev 45` |
| `scripts/analyze_v2.py` | judge consistency columns; Lw, `label_jumps`, X+λLw columns; the 57/33 split |
| `scripts/analyze_human_study.py` | deprecated (preference-only); kept for the old instrument |
| `scripts/launch_v3_i4.sh` (new) | VLM battery and rescoring runs; never edits old launchers |
| `data/annotations/{ag_dev,ag_test}.json` (new) | §4.3 |
| `human_study/README.md`, `human_study/PREREG_I4.md` (new) | protocol, gates, power, decision rules |
| `paper/sections/abstract.tex`, `results.tex`, `experiments.tex`, `conclusion.tex` | §8 wording |
| `tests/round3/test_I4_*.py` | 13 files. Acceptance = all of them minus the superseded assertions: `test_I4_selection_score.py::test_single_name_tags...`, and in `test_I4_human_study_instrument.py` the "all five task types" and "paired with rules_bon" assertions |

---------------------------------------------------------------------------------------------------------------------

## 5. Minimum viable version for the deadline

**What ships for the paper by 11-18**

1. **E0, offline** (mostly done). Effort: 1 day to promote into `reselect_label_weight.py` and the tables.
   - λ\* with CIs, and the published-weight sweep on equal pools;
   - same-seed and same-placement rates with CIs;
   - the E→W→L decomposition;
   - the 57/33 split, per-tier tables and judge consistency columns;
   - the effective n of the read-back.
2. **`score()` parameters, config and v2 tests**, with the default frozen. 0.5 day.
3. **E1:** `score_readback` + `rescore_readback.py` on the cached read-backs (offline, deduped). 1.5 days. The L-tier
   read-back extension is budgeted (D5).
4. **`comprehension.py`**: T1, T2, accepted answers, candidate loops, annotation check, `fault_locations`, plus the
   v2/v3 tests. 1.5 days.
5. **Router toggle with name tags, `make_stimuli.py` (C1, C1w, C2, C3 if G-C3, positive control), `make_tasks.py`,
   page and analysis script** tested on synthetic data. 4.5 days.
6. **Drawing editor prototype `n2s.stimuli`** + gate G-cal (≥ 24 valid items by 10-24). 1 day. If the gate fails,
   block B is cut and H3 is full-version only.
7. **VLM battery** (T1/T2; C1, C1w, C2, C3, positive control; 2 readers; ≈ 2.2k calls, ≈ $110), if approved. 1 day.
8. **Study.**
   - Pilot: N = 3–4 colleagues who are not annotators. Excluded from the confirmatory analysis.
   - Main: N ≥ 16, target 24; blocks P, A, C (+ B if G-cal).
   - Reported **as a pilot with CIs** if N < 20, and in every case without an equivalence claim.

**Cut from the MVP**: T4, T6, T5 (unless annotated by 10-24), the calibrated method version, the equivalence branch,
NSX stimuli (I8), and the same-engine seed positive control.

**Schedule and gates** (today is 10-14)

| Date | Step | Gate |
|---|---|---|
| **10-14/15** | **File the ethics/IRB exemption request**; create the OSF project; E0 promotion; `score()` + config | G1: request filed by 10-15 |
| 10-15 → 10-23 | `comprehension.py`, toggle, `stimuli.py` prototype, `make_stimuli`/`make_tasks`, page, analysis on synthetic data; rescoring (E1) | v2/v3 tests green; **G-cal**, **G-C3** decided 10-23 |
| **10-24** | **Post the OSF pre-registration**: hypotheses, gates, models, decision rules, item-selection algorithm + seed, N range 16–32 and stopping rule, exclusions. **Recruitment starts only after this.** | G3: pre-registration before recruitment |
| **10-27** | **Renderer/style freeze** (I1/I2/I7 deliverable mode) → generate stimuli once → append the hashes to OSF as a timestamped amendment before any data | G2: freeze; G1': ethics determination received |
| 10-28 → 10-29 | Pilot N = 3–4 → re-estimate variance components and RT caps → set N within 16–32 by the pre-registered rule | — |
| 10-30 → 11-12 | Main collection; stop at N = 24 or on 11-12 | G4: N ≥ 16, else a descriptive pilot only |
| **11-08 → 11-11** | **Abstract from E0/E1 only** (§8.1 wording; no comprehension claim) | — |
| 11-13 → 11-15 | Analysis exactly as pre-registered | — |
| 11-18 | Paper | — |

**If a gate fails**

- **G1'** (no ethics determination by about 10-28): no human data before the deadline. The paper ships E0, E1 and the
  (budgeted) VLM battery. The pre-registered protocol appears as future work, with no comprehension claim.
- **G2** (renderer freeze slips): either run on the current renderer and disclose it, or wait (D3).
- **G-C3** (no I3 selector by 10-23): block C becomes C1 vs C2 only, and no human LLM-necessity claim is made.

---------------------------------------------------------------------------------------------------------------------

## 6. Baseline fairness under the new rules

- **C1 vs C1w** share the engine, intent, seed, island cut, placement (identical `placement_hash`), pitch rung,
  renderer, scale, solver environment and name visibility. Only the drawing form of the toggled nets differs. The
  re-routing of other nets is recorded per item.
- **E-edit cells** share one drawing, byte-for-byte outside the edited elements.
- **C1 vs C3** is ANCHOR vs I3's a-priori no-LLM control (R3) at symbol budget B = Lw(C1). The pools have equal size:
  4 seeds each.
- **C1 vs C2** is whole-pipeline. The pool asymmetry is always shown next to it:
  - ANCHOR: 3 labelled seeds + the default seed 0; Rules-BoN: seeds 0–3.
  - Label-free candidates in ANCHOR's pool: 1 in 68/90 circuits, 0 in 10/90, 4 in 12/90.
  - The equal-pool numbers are shown with it (§2.1; `I4_fin_pools.out`):
    - L4 vs E4: ΔX −0.84 (35/13, p = 0.0012);
    - U8 vs EW8 (same 8 placements): ΔX −1.01 (32/0, p = 6.7e-7), Lw 3.37 vs 0.54.
- **No comparison may pit a pool of one size against a pool of another.** The unequal-pool matched-budget table and the
  high-weight sweep (w ≥ 1.5) are withdrawn. Equal-pool replacements:

| Budget b | n | ΔX (L4 − E4) | p |
|---|---|---|---|
| 0 | 27 | +0.15 | — |
| 2 | 37 | −0.19 | 0.59 |
| 4 | 55 | −0.44 | 0.13 |
| 8 | 78 | −0.35 | 0.097 |
| 12 | 88 | −0.80 | 0.002 |

- **LLM-effect estimates use only the 57 circuits with LLM labels in the selected drawing.** The 33 others are null and
  noise controls.
- **Weave and ELK** are not part of the label question. Their headline rows get Lw, `label_jumps` and X+λLw columns.
  ELK appears in the human study only as the positive control and is never compared on comprehension.
- **VLM and human readers** get the same items, ground truth, rendering and conditions.
- **Every re-selection and regeneration** runs in the final runs' solver environment and must match the logs
  (`log_match`). The determinism guard test passes.

---------------------------------------------------------------------------------------------------------------------

## 7. Experiments, metrics and statistics

**E0 — offline trade-off analysis (done; to be promoted)**

- λ\* per set and per tier with circuit-bootstrap CIs.
- Same-seed and same-placement exchange rates with cluster-bootstrap CIs.
- X+λLw for λ ∈ {0.1, 0.25, 0.5, 1}: paired Wilcoxon with Holm correction, plus a mean difference with a bootstrap CI.
- The published-weight sweep on **equal** pools (L4/E4, U8/EW8).
- The equal-pool matched budget and the oracle Pareto frontier.
- The E→W→L decomposition (both solver replicates).
- The 57/33 split, per-tier tables, judge consistency columns and effective n.
- Unit: the circuit (paired); byte-identical drawings flagged.

**E1 — name-anchored read-back** (offline rescoring + a budgeted L-tier extension)

- Metrics:
  - `exact_iso`, `exact_named`, counts per error class;
  - per-net accuracy by style;
  - name-anchored pin F1.
- Statistics: the deduped within-net McNemar test (label vs wire) leads. The per-net logistic model is descriptive
  (style is endogenous).
- Interpretation: VLM transcription only.

**E2 — VLM task battery** (proxy; gated by its own positive control)

- T1/T2 on the 57 held-out circuits; conditions C1, C1w, C2, C3, plus P-easy/P-hard.
- Accuracy by logistic GLMM, or by a cluster bootstrap over circuits and items.
- The known label bias is stated next to every number.

**E3 — designer study** (§4.9)

- Order: gate G-pc → H1/H2 (block A) → H4/H5 (block C), all with CIs. MVP decisions are better / worse / inconclusive.
- Outcomes:
  - log RT (all answered trials);
  - accuracy;
  - BIS and time-to-correct;
  - confidence;
  - can't-tell rate.

**E4 — reader-cost calibration** (§4.10)

- MVP: block B exploratory (if G-cal). β_X, β_hop and δ_bridge with CIs. The expected outcome is "not identified".
- Full version: P ≈ 48, I ≈ 32. One-sided Fieller tests against 0.25 and 0.46. The calibration loop runs only if
  identified.

**E5 — proxy validity**

- Item-level correlation of VLM and human accuracy on the same items.
- Sign agreement of the C1-vs-C1w and C1-vs-C3 effects.
- The judges' consistent verdicts vs the human C1-vs-C2 difference.

**E6 — robustness**

- Null items (expect 0).
- Effects by task, tier and experience (≥ 5 years vs fewer).
- Bias/clock vs signal-path toggled nets.
- Label dispersion terciles.
- `answer_readable_from_name` strata.
- Correct-only RT sensitivity.
- Both solver replicates for E0.

---------------------------------------------------------------------------------------------------------------------

## 8. Claims

### 8.1 What the paper can say now (no human data; abstract wording for 11-11)

- **The trade-off.** "On held-out circuits, the LLM's label choices lower mean crossings from 5.62 to 4.73 relative to
  the same engine without the LLM (Rules-BoN), at the cost of 3.6 more wire-replacing label symbols per circuit
  (0.54 → 4.14)."
  - "The effect comes only from the 57/90 circuits whose selected drawing contains LLM labels: −1.47 crossings for
    +5.68 symbols. The other 33 drawings are unchanged except for seed noise in 4."
  - "This is a trade-off, not a dominance. ANCHOR is preferable only if one label symbol costs a reader less than
    λ\* = 0.25 [0.14, 0.36] crossings (AG-dev 0.40 [0.25, 0.56]; ALIGN 0.46 [0.25, 0.60])."
- **The mechanism.** "At fixed placement, drawing the LLM's nets as labels saves 0.44 [0.37, 0.52] crossings per label
  symbol. The placement induced by the label choice is worse when those nets are wired (+0.8 crossings)."
- **The VLM proxies.** "VLM read-back and VLM preference do not separate ANCHOR from the same engine without the LLM.
  About half of the judges' 'ties' are position-inconsistent verdicts (31/60 and 33/65)."
- **The VLM bias.** "VLM readers transcribe label-drawn nets better than the same nets drawn as wires. VLM proxies
  therefore favour labels and cannot validate the trade for designers."
- **Abstract.** No readability, comprehension or "rated as neutral" statement. The VLM preference results are described
  as "not separating the two".

### 8.2 After the study (pre-written per outcome)

- **Gate failed**: "The comprehension battery did not detect a much harder layout (ELK) at N = …. We therefore draw no
  conclusion about labels vs wires."
- **Better** (block A): "On N designers × K items, reading the LLM-labelled nets as labels instead of the same nets as
  wires at the same placement reduced net-tracing time by x% [CI] (accuracy Δ y pp [CI])."
  - Add: "Against a rule-based label policy at the same label budget, the difference was … [CI]" (H4).
  - Add: "Against the engine without LLM labels, … [CI]" (H5, descriptive).
- **Worse**: "Labels cost designers x% [CI] more time on the affected nets." Then report the H3 estimates. If w\* is
  identified (full version), the re-selection at w\* is a separate method version.
- **Inconclusive** (the most likely MVP outcome): "Our pilot study (N = …) could not distinguish label-drawn from
  wire-drawn nets: the 95% CI of the time ratio is [a, b], which includes both a 10% benefit and a 10% cost. We make no
  comprehension claim."
- **Calibration (MVP)**: "Per-crossing and per-hop costs were β_X = … [CI] and β_hop = … [CI]. The exchange rate is not
  identified at this N, so the published weight is retained."
- **Equivalent**: only in a full study at N ≥ `equivalence_min_n`.

In every case the abstract and the conclusion say "a geometric improvement", plus at most "a measured human effect on
net-tracing tasks (or its absence)".

### 8.3 What the paper must not say

- That the LLM's labels improve readability, comprehension or understanding, unless the *Better* branch occurs after a
  passed gate, and then only for the tasks, population and medium tested.
- That the LLM's *choice* of labels is needed. That claim requires H4 (C1 vs C3) to come out *Better*.
- "VLM judges rate the trade as neutral" (abstract.tex L12-13; results.tex L71-74, L118-119).
- "At equal budget" without saying it means equal candidate count, not an equal label budget.
- "Below about 8 label symbols the engine without the LLM draws fewer crossings", or "with a selection weight ≥ 1.5
  the advantage reverses". Both are pool-size artifacts and are withdrawn.
- "The published 0.3 lies between the break-even rates", as evidence for 0.3. All the CIs contain 0.3.
- "Label nets contribute no crossings by construction." Stubs are routed; the absence of stub crossings is empirical
  (0/536).
- "Exact read-back" or "verified readability" based on the name-agnostic check. Use `exact_named` and the error
  classes.
- "Calibrated" or "reader-optimal" weights, unless §4.10 identifies w\*, and never beyond the tested population, task
  mix and static-image medium.
- "Equivalent" or "no difference" for any non-significant result.
- Any comprehension statement about Weave or ELK.

---------------------------------------------------------------------------------------------------------------------

## 9. Risks

| Risk | Mitigation |
|---|---|
| Ethics determination or recruitment too slow (16–24 designers in about 2 weeks) | Filing 10-14/15; gates G1', G4; fallback to a descriptive pilot or the protocol only; the abstract does not depend on the study |
| The most likely outcome is inconclusive | Pre-written branch; no equivalence branch in the MVP |
| The positive control fails because the battery is insensitive, not because crossings are cheap | Use a large contrast (ELK, ≥ 5 extra crossings + longer paths); power 0.88–0.98 at θ = 0.3; if it fails, no inference at all |
| The drawing editor yields too few valid bridge items | Gate G-cal; L-shaped cuts, both sides, all 4 seeds; otherwise H3 is full-version only |
| w\* not identified even in the full study | Pre-registered fallback; a one-sided decision test instead of a point estimate; the published config stays |
| The task mix decides the answer | Pre-registered stratified sampling; report the share of realistic tasks that touch toggled nets (6–12%) and re-weight; T1 and T2 both primary |
| Answer-revealing names favour labels | Name tags on wired toggled nets; `answer_readable_from_name` as covariate/stratum |
| C1w is a label-optimized placement drawn with wires | Stated; C1 vs C2 and C1 vs C3 reported; E→W→L decomposition |
| C3 not ready (I3 freeze is 10-28) | G-C3 on 10-23: I3 delivers only R3's net selector; I4 realizes C3 itself; else C1 vs C2 and no human LLM-necessity claim |
| Stimuli change with the I1/I2/I7 renderer | One generation after the 10-27 freeze; manifest hashes; OSF amendment before data |
| Solver-environment dependence of drawings | Pinned environment; the script refuses otherwise; `log_match`; determinism guard |
| Forking paths | Published config frozen; calibration on dev items only; sweeps reported as sweeps |
| VLM proxy bias toward labels | Proxy-only status; McNemar leads; E5 correlation; its own positive-control gate |
| Annotation reliability (T3–T5) | Two blind annotators, κ, adjudication; T1/T2 (computed from the netlist) are primary |
| Convenience sample, own lab, familiarity with ANCHOR's style | Recruit outside the authors' group where possible; report affiliation strata; state as a limitation |
| Flat, single-sheet circuits ≤ 45 devices; static images | Stated limitation; hierarchy and NSX stimuli (I6/I8) in the full study; medium caveat on w\* |

---------------------------------------------------------------------------------------------------------------------

## 10. Effort

| Work package | Days |
|---|---|
| E0 promotion: `reselect_label_weight.py` (CIs, equal pools, env guard), tables | 1.0 |
| `score()` parameters, config, tests | 0.5 |
| `score_readback`, `rescore_readback.py`, judge columns | 1.5 |
| `comprehension.py` + v2/v3 tests | 1.5 |
| Router toggle (set-valued, name tags, `net_styles`, `placement_hash`) | 1.0 |
| `make_stimuli.py` (C1/C1w/C2/C3/positive control, manifest, `log_match`) | 1.0 |
| `make_tasks.py` + `trace_features` | 1.5 |
| Study page + key | 1.5 |
| `analyze_comprehension_study.py` + R script + synthetic-data tests (gates, decisions) | 1.0 |
| `n2s.stimuli` drawing-editor prototype + G-cal | 1.0 |
| Pre-registration, ethics packet, pilot logistics (author time) | 1.0 |
| VLM battery mode + run + analysis | 1.0 |
| Analysis + paper text | 1.5 |
| **MVP total** | **15.0** (≈ 10.5 engineering + 4.5 study/paper; data collection is calendar time) |
| Full version: editor hardening and block B at 48×32; T4/T6/T5 with annotations; calibration loop + `agent_labels@cal` re-run; equivalence-powered study; NSX/hierarchical stimuli | +6 |
| **Full total** | **about 21** |

---------------------------------------------------------------------------------------------------------------------

## 11. Dependencies on other issues

| Issue | How I4 depends on it |
|---|---|
| **I1** | Printed device parameters change label positions, routes, X and Lw, and so every stimulus. Stimuli are generated only after the style freeze (10-27). |
| **I2** | `score_readback` and T6 `fault_locations` reuse I2's fixed port-binding check. Port tags change drawings (freeze). |
| **I3** | Supplies the R3 net selector and budget rule for C3 by 10-23 (gate G-C3), the equal-pool tooling, and consistent wording on "equal budget". I4 realizes C3 itself. |
| **I5** | The E→W→L decomposition is an attribution result (placement vs drawing). The solver-environment finding affects I5's variance estimates. |
| **I6** | Functional annotation (input pair, loops with type, stages) for T3–T5; hierarchy for full-version stimuli. |
| **I7** | The deliverable-mode renderer is the stimulus renderer (freeze 10-27). |
| **I8** | Shares the study instrument, annotator protocol, non-circular ground truth, NSX stimuli for the full study, and the power analysis. I4 owns the instrument and the task ground truth. |

---------------------------------------------------------------------------------------------------------------------

## 12. Decisions that need the user

- **D1 — A human study before the deadline at all?**
  - Yes: needs the ethics/IRB exemption request filed **10-14/15**, 16–24 analog designers between 10-30 and 11-12,
    and compensation.
  - No: the paper ships E0, E1 and E2 plus the protocol, with no comprehension claim.
- **D2 — Composition of block C.** Recommended: C1 vs C3 (+ C2 descriptively), conditional on I3 delivering R3's
  selector by 10-23. The alternative is C1 vs C2 only, which makes no human test of point 3.
- **D3 — Renderer for the stimuli.** Recommended: wait for the 10-27 I1/I2/I7 freeze. The alternative is to run on the
  current renderer and disclose it.
- **D4 — Selection score.** Confirm decision (a): the published `0.3 × n_labels` stays the frozen default. A calibrated
  version is a separate method, only if w\* is identified.
- **D5 — Live VLM budget.** About 2.2k calls (≈ $110 at ledger list prices, cap $150) for the task battery, the L-tier
  read-back and the ALIGN ≤ 45 read-back.
- **D6 — Statistics tooling.** R lme4/lmerTest export (recommended), or install statsmodels/pymer4 into the n2s env.
- **D7 — SESOI.** Confirm ±10% time and ±8 pp accuracy.
- **D8 — Recruitment, compensation and annotators.** Two designers who are not participants are needed for T3/T5
  (and T4 later).
- **D9 — Positive control.** ELK layout (recommended: large, same renderer), or the same-engine high-crossing seed
  (cleaner, but too weak as a gate).
- **D10 — Calibration block in the MVP.** Include block B if the editor passes G-cal, as exploratory; or defer H3 to the
  full version entirely.
- **D11 — Paper wording.** Adopt the §8 framing now: drop "rated as neutral"; qualify "equal budget"; withdraw the
  pool-confounded statements.

---------------------------------------------------------------------------------------------------------------------

## 13. Response to review B

| # | Must-fix | Verified? | Where | What changed |
|---|---|---|---|---|
| 1 | The stimulus contrast is confounded; use a within-placement toggle; C1 vs C2 secondary; exclude circuits without an LLM label decision | Confirmed: place.py L428, L454-455; seeds; 4/33 differ from seed noise. **Corrected detail**: the LLM proposed labels in 79/90; 22 proposals were rejected by the score, 11 had none | §4.1, §4.4, §6; `test_I4_stimuli_toggle.py`, `test_I4_study_design_v3.py` | C1 vs C1w primary (52 valid pairs); C1 vs C2 secondary/descriptive; C1 vs C3 added; LLM-effect items and estimates only from the 57 circuits with LLM labels in the selected drawing; the 33 others are null/noise controls; split table in §2.1 |
| 2 | Withdraw the matched-budget claim; equal opportunity; CIs for λ\* | Confirmed: pools {1: 68, 0: 10, 4: 12} | §2.1, §6, §8.3; `test_I4_reselect_report.py` | Withdrawn, along with the w ≥ 1.5 sweep reversal (same artifact). Equal-pool budgets: n.s. at b ≤ 8. Same-seed 0.444 [0.327, 0.578]; same-placement 0.444 [0.370, 0.515]; λ\* 0.247 [0.135, 0.364] / 0.401 [0.245, 0.564] / 0.457 [0.245, 0.603], all containing 0.3 |
| 3 | H3 not identifiable or powered; factorial; ratio power; Fieller; fallback; task mix | The suggested toggle factorial was **tested and does not work** (1/64 and 5/113 matched items) | §4.10, §4.4; `test_I4_stimuli_factorial.py`, `test_I4_study_design_v3.py` | Edit-based 2×2 (WW/WB/LW/LB) on one drawing with N1's geometry fixed; feasibility 32 items; ratio power simulated (bounded 14–57% at MVP scale, width 2–3); Fieller + bootstrap; the fallback is pre-registered and expected; task mix {net_members: 1.0} (MVP); a one-sided decision test for the full study |
| 4 | Positive control and manipulation check | — | §4.9, §4.4 | ELK positive control (same renderer, ≥ 3, target ≥ 5, extra crossings on the answer path; 55/60 M/L AG-test circuits have ≥ 5 nets with ≥ 3 extra crossings) with gate G-pc before any inference; power 0.88–0.98 at θ = 0.3; label-convention known-answer items as the manipulation check; byte-identical null items |
| 5 | Timeline and claims vs the deadline; TOST not attainable | Agreed | §5, §4.9, §8 | Ethics filing 10-14/15; OSF 10-24 before recruitment; hash amendment at the 10-27 freeze; abstract from E0/E1 only; no equivalence branch in the MVP (`equivalence_min_n` ≥ 48, enforced by test); VLM calls costed (≈ $110) |
| 6 | T6 ill-posed | Confirmed | §4.3 | Discrepancy search against the given netlist with fixed port bindings; uniqueness via `fault_locations` (single-pin edits, name-anchored and port-bound; I2's checker); 160/160 unique when named, 153/160 when not; T6 is not primary and not in the MVP |
| 7 | `comprehension` well-definedness | Confirmed | §4.3; `test_I4_task_ground_truth_v3.py` | Rails and sources removed; candidate loops per control edge (polynomial); loop types only from annotation; answer sets; tests with Miller Cc+Rz, CL, CMFB and closed loop (prototype outputs in `I4_fin2_stats.out` G) |
| 8 | Frozen config vs the score test | Confirmed | §4.7 | Decision (a): the default stays published (guard passes); Lw basis opt-in and tested explicitly; the conflicting test is superseded and out of acceptance |

**Should-fix**

| Item | Where | Resolution |
|---|---|---|
| Stubs | §3.2, §2.3 | Stubs are routed, all 10 px; 0/536 crossed; wording corrected |
| Grok n = 85 | §2.1 | Denominators reported |
| Pool facts at w = ∞ | §6 | 68/90 one label-free, 10/90 none, 12/90 all four |
| Solver-environment determinism | §4.4 | Pinned; scripts refuse otherwise; `log_match`; determinism test passes |
| Answer-revealing names | §4.4, §4.9 | Name tags on wired toggled nets (106/113 already named); `answer_readable_from_name` covariate/stratum |
| L-tier stratification | §4.9 | Block A: L 50% / M 50% / S 0%, pre-registered |
| Correct-only RT bias | §4.9 | Primary model on all answered trials; BIS and time-to-correct; can't-tell rule; simplification path |
| Label-search covariates; question-first timing | §4.9 | Distance, count, net class; question first, RT from image onset; zoom/pan logged |
| C3 mandatory | §4.1, §4.9 | Block C includes C1 vs C3 (G-C3 fallback stated) |
| Reading medium | §4.10 (iv), §8.3 | Static PNG without highlighting; w\* is medium-specific |
| Per-net VLM model descriptive | §4.5, §7 E1 | McNemar leads |
