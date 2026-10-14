# I3 — Is the LLM needed for label selection? Final design (round 3, after the second review)

Date: 2026-10-14. Deadlines: DAC abstract 2026-11-11, full paper 2026-11-18. Method freeze: 2026-10-28 (I8 `v3-method-freeze`;
I6 proposes 11-01 for rule L1, see §14). Owner: I3. Status: final design. The second review returned `needs_changes` with
12 must-fix items; all 12 are addressed below (§1), each verified on the server first.

Server workspace: `/media/lenovo/data2/netlist2schematic/r3/I3/`. Scripts of this stage are prefixed `I3g_`; earlier
stages are `I3_` (analysis) and `I3f_` (first final design). `bash run.sh <script>` runs a script with the dev checkout
on `PYTHONPATH`. Nothing in `dev/`, `repo/` or `runs/` was modified. No LLM or VLM was called: every LLM label set
below is replayed from a saved `intent.json`.

All numbers in this document come from the round-2 engine (pre-freeze pilots). Every number that enters the paper is
regenerated after the method freeze (§9).

---------------------------------------------------------------------------------------------------------------------

## 0. Summary

1. **Question.** The final configuration `agent_labels` keeps one LLM decision, `label_nets`. The round-2 claim
   ("16% fewer crossings than a name-based label policy at equal budget") rests on a control with a different decision
   space (in/bias/clk names with fan-out ≥ 3), a different pool (labels on 2 of 4 seeds) and separate placements.
2. **Review verified.** All 12 must-fix items were re-checked on the server and confirmed (§3.3). Two were sharper than
   stated: 27% of the LLM's own label nets on AG-test are structurally signal, internal or feedback nodes, and ANCHOR's
   own benchmark mean moves by up to 0.91 crossings (18%) between its three round-2 seed blocks.
3. **Design.** One admissibility function with a structural convention subset (`labels.struct_roles`, `conv_s`: bias
   references, gate-only external lines, clock phases); one pool (ANCHOR's: S at seeds 0/1/2 + unlabelled default);
   one evaluator per circuit with placements shared by every selector, and three placement seed blocks; LLM-free
   budgets (`k_prompt`; compute cap ≤ 4 placements and ≤ E_cap = 77/15/8 evaluations, from the recorded planner
   latency); LLM-budgeted variants flagged and kept out of `NO_LLM`; decisions logged with drawn labels, rollbacks and
   structural violations.
4. **Pre-registration.** Primary family P = {topo_s, R3_s, cong_s, greedy_s_cap} lives inside conv_s and within
   ANCHOR's compute; its headline member C\* is chosen on post-freeze AG-dev S–L by the frozen published score.
   A-priori name rules: R_prompt (literal prompt text "bias, clock, port") and R3 ("bias lines, clocks"); R4 is post
   hoc. Margins from ANCHOR's own seed blocks: **δ_X = 0.269 crossings and δ_L = 0.213 label symbols per circuit**
   (pooled n = 180). Mean-based statistics only. Decision outcomes N / S / T / T′ / I on pooled AG S–L.
5. **Pilot result 1 — the backbone picks one of the prompt's two rules.** Sonnet's set equals R3's on 66/90 AG-test
   circuits; GPT-6-astra and DeepSeek pick exactly R_prompt's set on 34/45 AG-dev circuits each. The caption and the
   structure hints barely change Sonnet's choice (same set on 30/45 and 32/45; crossings not significantly different on
   common placements).
6. **Pilot result 2 — inside the convention space the LLM is the structural rule.** ANCHOR's set restricted to conv_s
   equals the structural rule `topo_s` on 80/90 AG-test circuits (14/14 on XL); d = +0.01 [−0.09, +0.11], equivalent at
   δ_X. On S/M the exhaustive oracle of conv_s beats the rule by only 0.07 crossings; pool-aware greedy reaches the
   oracle's drawing on 58/60.
7. **Pilot result 3 — ANCHOR's advantage is bought outside the convention.** ANCHOR has 0.37 [0.05, 0.68] fewer
   crossings than topo_s on AG-test (tier L +0.73; three-block AG-dev +0.42 [+0.06, +0.77]) with 1.9 more label
   symbols. Its drawings put a wire-replacing label on a channel-driven, feedback or signal-input net in 34/90
   circuits; the rule's do so in 2/90. All of the gap is the part of ANCHOR's label set outside conv_s.
8. **Pilot result 4 — crossings alone cannot rank label policies.** The literal prompt rule beats ANCHOR by 1.09
   crossings (V_s 65/90, +2.6 symbols); compute-capped unrestricted search beats it by 0.53 (V_s 52/79), the
   unrestricted LLM + search hybrid by 0.96 (V_s 59/79). The frozen score rewards cutting signal paths.
9. **Prediction for the post-freeze decision: outcome T** (the LLM wins crossings only by labelling more nets, mostly
   outside the convention), possibly I. With the pilot's paired SD (1.5 crossings per circuit for topo_s − ANCHOR), outcome N is reachable only if the true gap is ≤ 0.
10. **Tests.** `tests/round3/test_I3_contract_r3.py` (34 tests) replaces the three earlier I3 test files. On HEAD 31
    fail for missing interfaces and 3 GUARDs pass (rules_bonl legacy row unchanged, prompt cache 90/90, margin source).
11. **MVV and schedule.** Code 10-15 → 10-19, hooks 10-20 → 10-23, freeze 10-28 (I6's rule L1 may move it to 11-01),
    C\* fixed 10-30, decision 11-03, paper 11-04 → 11-09. Compute after the freeze ≈ 66 worker-hours on a
    round-2-like engine or ≈ 24 under L1. The pre-freeze pass (this stage's pilots, ≈ 25 worker-hours) is done.
12. **Paper.** Withdraw the 16% claim (abstract L12-13, intro L40-42, results L66-69), the anonymized "recovers roles"
    claim (results L76-79), the caption claim (L79-81) and the backbone-independence reading (L83-85). Every headline
    table carries C\* next to ANCHOR. "LLM" leaves the title unless the outcome is S.
13. **Effort:** 8.0 person-days. **Depends on** I1, I2, I4, I5, I6, I8 (and I7 for the frozen prompt view).

---------------------------------------------------------------------------------------------------------------------

## 1. Changes from the second review

### 1.1 Must-fix items

| # | Must-fix (short) | Verified? | Resolution | Where |
|---|---|---|---|---|
| 1 | Statistics overstate equivalence (signed-rank TOST on ties; tests a pseudo-median) | **Confirmed** (§3.3): R4 +0.23 [−0.01, +0.48]; R3 +0.23 [+0.00, +0.46]; greedy_conv +0.40 [+0.06, +0.74], TOST(0.5) p = 0.28 | All inference on the mean: paired-t and bootstrap 95% CIs; superiority (two-sided t, Holm per family) and NI/TOST (one-sided t) side by side; zero/better/worse and identical-drawing counts. "Equivalent within ±0.5" and "restricted search is equivalent to the rule and to the LLM" are withdrawn | §5, §7.5, §11.1 |
| 2 | Margin 0.5 set after the data | **Confirmed** | δ_X = √2·σ_seed/√n from ANCHOR's own three round-2 seed blocks (σ_X = 2.548, σ_L = 2.017; 45 AG-dev circuits; no control, no AG-test data): **δ_X = 0.269, δ_L = 0.213** for pooled n = 180. Guarded by test C3. ANCHOR's own block means differ by up to 0.91 crossings (18%) | §5.1, §7.3 |
| 3 | 'Convention space' and signal-label metric are name-based and wrong | **Confirmed and sharpened**: 22/49 of R4's 'other' labels and 84/309 of the LLM's label nets are on structurally violating nets; drawings with a violating label: ANCHOR 39/90, R3 29/90, R4 30/90 (requested + auto); with drawn wire-replacing labels (new pilot): ANCHOR 34/90, R3 27/90, R_prompt 65/90, structural family 2/90 | `labels.struct_roles`: sig_in, bias_ref, gate_ext, fb, chan, isolated (+ clk_named), from pin incidences and the signal-flow graph; `conv_s` restricts the primary family; V_s (drawn wire-replacing labels on violating nets) replaces the name count everywhere | §5.2, §6.3 |
| 4 | R4 is not the prompt's instruction; add R_prompt a priori | **Confirmed** (agent.py L41, L59) | R_prompt = {bias, clk, in, out} names (literal L59) is pre-registered with R3 (L41) as the a-priori name rules (Family N). R4 is post hoc everywhere | §5.3, §6.3, §7.1 |
| 5 | Search mismatch now runs the other way; LLM-derived budgets | **Confirmed** (17.2 vs 3.9 evaluations; \|L\| = 0 on 11/90) | Compute-capped greedy (≤ 4 placements, ≤ E_cap = 77/15/8 evaluations for S/M/L, pool included; E_cap from the recorded planner latency) is the headline matched-search row, in the MVV, in conv_s and (exploratory) unrestricted. LLM-free budget `k_prompt`; `k_llm`/`sym_llm` variants are `LLM_BUDGETED`, outside `NO_LLM`. Pilot: capped greedy in conv_s +0.83 [+0.41, +1.25] vs ANCHOR (worse than labelling every line); capped greedy in the method space −0.53 [−1.00, −0.07] but with violating labels in 52/79 drawings | §5.3, §5.5, §6.6 |
| 6 | Convention-space controls still weak; add pool-aware greedy or beam and the oracle | **Confirmed** (seed-0 greedy ∅ on 16/60 M/L) | In the MVV and already piloted: pool-aware greedy, width-3 beam, exhaustive pool oracle on S/M (\|conv_s\| ≤ 7), all inside conv_s. Pool-aware greedy is the strongest search (−0.03 [−0.26, +0.19] vs the LLM's conv_s projection; +0.32 vs ANCHOR); the oracle beats the plain structural rule by only 0.07 on S/M — the convention space is saturated | §5.3, §5.4 |
| 7 | "Lowest mean score" would select unrestricted greedy | **Confirmed** (mean score: greedy 19.29 vs ANCHOR 21.57) | Selection per family; primary Family P lives in conv_s (no signal-path labels possible) and within ANCHOR's compute; C\* chosen on AG-dev by the frozen published score (I4 decision (a), weight not tuned here) | §7.1 |
| 8 | Anonymized numbers stale and confounded by the caption | **Confirmed** | Withdrawn: "LLM labels help vs no labels (11/1, p = 0.003)". Now: decl 6.16 vs none 6.67, d = +0.51 [−0.07, +1.09]; L tier 12.53 vs 12.60; topo_gate2 +0.02 [−0.53, +0.57]. Every E3_anon* run had the caption, so no name-free conclusion is drawn; the name-free regime moves to I8's C-anon (no caption) | §5.8, §8 E6, §11 |
| 9 | Zero-cost evidence: other backbones and no caption | **Confirmed** (saved intents exist) | Replayed through common evaluators: Haiku, GPT-6-astra, DeepSeek, Sonnet without caption and without hints, plus three seed blocks, on the 45-circuit AG-dev subset (group abl) and AG-dev S–L/XL (first-final replay). GPT-6-astra and DeepSeek pick R_prompt's set on 34/45, Haiku R3's on 37/45; without caption Sonnet keeps its set on 30/45 (+0.58 [−0.07, +1.22], n.s.) | §5.7 |
| 10 | ALIGN contradicts claim 1 | **Confirmed** (R2 +1.33 [−0.80, +3.47]) | Every "LLM needed / not needed" statement is scoped to named AG netlists; ALIGN is reported as inconclusive and as the setting where the LLM's reading of flattened names mattered | §5.8, §7.6, §11 |
| 11 | Acceptance tests inconsistent with the design | **Confirmed** | `rules_bonl` stays the unchanged legacy row (GUARD A16); old test files retired; new `test_I3_contract_r3.py` (34 tests: 31 fail on HEAD for missing interfaces, 3 GUARDs pass) asserts the new `labels_*` methods, structural roles, LLM-free budgets, caps, pool-aware search and the oracle | §3.2 |
| 12 | Sequencing with I1/I2 | **Confirmed** | Final I3 runs start at the method freeze (I8: 10-28; +3 days if I6's L1 lands 11-01); all numbers here are labelled pre-freeze pilots; compute ≈ 66 worker-hours (round-2-like engine, 3 seed blocks) or ≈ 24 under L1; the pre-freeze pass is done | §8, §9 |

### 1.2 Should-fix items

| Should-fix | Resolution |
|---|---|
| Report the label set actually drawn, not the requested S (rollbacks at realize.py L226-234; island auto-labels) | The evaluator records `drawn_labels`, `drawn_wire` (nets with ≥ 2 label symbols), `rollbacks` and `auto` for every candidate (`I3g_pilot.Ev`). Violation counts use the drawn wire-replacing labels. `decision.json` carries them (test A9). Pilot: §5.3 |
| Placement cache exact only for label-only intents | The cache key is the full placement input: `(partition(S), seed)` for label-only intents on the round-2 engine; `(seed)` under I6 rule L1; `(plan_hash, rails, partition, seed)` for any intent that carries rows/cols/blocks/rails (hybrid with geometric hints). realize_intent L194-198 re-runs `recognize` under declared rails, so `rails` is part of the key (§6.4) |
| 2–3 seed blocks for AG-test S–L in the MVV | In the MVV: placement seed blocks {0, 1000, 2000} for ANCHOR's saved label set and for every no-LLM selector (no new LLM call). Pilot on the 45-circuit AG-dev subset with the saved LLM re-samples of R3_abl_s1/s2: §5.7. LLM re-sampling on AG-test (180 new calls) is a user decision (§15) |
| The outcome is circular (crossings are in the searched score) | Two offline outcomes that no selector optimizes, computed from the drawn labels and the netlist: `lookups_io` (label-pair lookups on the shortest input→output signal path) and `fb_broken` (a feedback loop drawn through labels). `I3g_roles.reader_path_metrics`; in every table (§5, §7.2). VLM read-back F1 stays with I4 when calls are allowed |
| Report the score gaming openly | Kept as a finding (§5.6): unrestricted greedy labels a net on 21/30 S-tier circuits, while crossings change on only 2 of the 30; e.g. ag2348 (3 devices): VOUT1 drawn with 4 label symbols removes 9 bends at 0 crossings, score 2.511 → 1.359 (`I3g_misc2.out`). The weights 0.2/bend and 0.3/label reward that trade |
| Report identical drawings and means | Every table reports the mean, the 95% CI of the mean, zero/better/worse counts, identical label set and identical drawing (same X and score). Hodges–Lehmann and pseudo-medians are no longer reported |
| `classify_port` classes are noisy | Noted and bounded: names now refine only gate-only lines (§6.3). Facts: `'in'` matches any substring "in" (recognize.py L74); `'phi'` is already a clock pattern (L68), so the v2 alias list of the analysis stage drops `phi*`. On AG-test, 51 in-named nets are channel-driven or feedback nodes (`VIN1` on 46 circuits: input resistors, common-gate and supply-type inputs; `IIN1` on 4) (`I3g_misc2.out`) |
| Drop "label-net selection is the one intent decision that changes drawing quality" | Dropped. No I3 evidence supports it. Round 2 only shows that the other intent parts did not help on top of labels (results.tex L69-71) |
| Run the hybrid (LLM then local search) in the unrestricted space too | Done: `llm_ls_all` in group B (§5.5), next to the convention-space hybrid `llm_ls_s` |

---------------------------------------------------------------------------------------------------------------------

## 2. Problem statement

The final round-2 configuration `agent_labels` keeps one LLM decision: the list `label_nets` (run_bench.py L143). The
paper claims that this decision "removes 16% more crossings than a name-based label policy at equal budget"
(abstract.tex L12-13; intro.tex L40-42; results.tex L66-69). The only no-LLM control, `rules_bonl`, differs from the
LLM in its decision space, its candidate pool and its placements. The user asks for strong controls with a matched
decision space and matched search opportunities: topology- and congestion-based selection, greedy selection by
crossing reduction, and local search under the same label budget.

The second review adds four requirements:
- the statistics must test the mean that the tables report;
- the equivalence margin must come from a source independent of the disputed effect;
- the "convention space" and the signal-label count must be structural, not name-based;
- the controls must be a priori, compute-matched, budgeted without LLM information and strong inside the convention
  space.

This design must make every label selector, with or without an LLM:
- (i) choose from one admissible set, with a structural convention subset;
- (ii) be realized through one pool shape;
- (iii) be evaluated on common placements;
- (iv) be matched in label symbols and in compute, with LLM-free budget rules;
- (v) be judged by a pre-registered, mean-based decision on crossings, label symbols and structural violations;
- (vi) stay valid when I1/I2/I6/I7/I8 change the engine.

---------------------------------------------------------------------------------------------------------------------

## 3. Reproduction

### 3.1 Analysis stage (superseded)

| File | Tests | Observed on HEAD |
|---|---|---|
| `tests/round3/test_I3_label_controls.py` | 7 | All fail. "the LLM may label ['clk','ntail','vbias','vcomp','vinn','vinp','vout'], which the no-LLM control (heuristic_labels -> []) can never select"; "agent_labels requests [((),0),(('vbias',),0),(('vbias',),1),(('vbias',),2)], rules_bonl requests [((),0),((),1),(('vbias',),2),(('vbias',),3)]"; `ValueError('labels_topo')` (also labels_greedy, labels_ls) |
| `tests/round3/test_I3_saved_runs.py` | 4 | All fail (`r3/I3/I3_pytest.out`). "on 75/90 held-out circuits ANCHOR labels nets outside the control's decision space"; "labeled candidates ANCHOR vs Rules-BoN+L differ on 81/90 circuits" |
| `tests/round3/test_I3_final_contract.py` (first final design) | 24 | 23 fail, 1 passes (`r3/I3/I3f_pytest.out`). Asserts the name-based 'conv' space and LLM-derived budgets that this review rejects |

Tests 2–4 of the analysis file assert that `rules_bonl` changes. The design keeps `rules_bonl` unchanged as the legacy
row of the published Table II (review must-fix 11), so these tests can never pass and are retired. The fair controls
are new `labels_*` methods.

### 3.2 This contract: `tests/round3/test_I3_contract_r3.py` (new)

Local copy and `r3/I3/test_I3_contract_r3.py`. Run: `bash r3/I3/I3g_pytest.sh` (published solver environment
`N2S_CPSAT_WORKERS=2 PYTHONHASHSEED=0 N2S_CPSAT_DET=1`, no LLM call).

Observed on HEAD: **31 failed, 3 passed in 19.56 s** (`r3/I3/I3g_pytest.out`):
- 16 × `ImportError: cannot import name 'search' from 'n2s'`
- 13 × `ImportError: cannot import name 'labels' from 'n2s'`
- 1 × `ModuleNotFoundError: No module named 'analyze_v3_labels'`
- 1 × `AssertionError: labels_rule must be a no-LLM method` (NO_LLM = ('rules', 'rules_bon', 'rules_bonl', 'weave', 'human', 'elk'))
- PASSED (GUARDs, must stay green): `test_A16_GUARD_rules_bonl_is_the_unchanged_legacy_row`,
  `test_C1_GUARD_planner_prompt_still_hits_the_saved_response_cache` (90/90),
  `test_C3_GUARD_margin_source_seed_blocks_are_reproducible` (σ_seed = 2.548 on 45 circuits).

| Group | Test | Asserts (passes once the design is implemented) |
|---|---|---|
| A unit | A1, A2, A3 ×2 | `label_space` gates `g_name` (round-2 rule, agent.py L140-142) and `g_free` (I8 A(c)); `validate_intent` admits exactly `label_space` |
| | A4 | `struct_roles` on a two-stage op-amp: vinp/vinn sig_in, vbias/clk gate_ext, ntail/vcomp/vout/n1 chan (n1 = diode node on the signal path), n2 fb (Miller loop); with and without names. Bias generator: nref/nb bias_ref; resistive feedback node inp fb |
| | A4b | name-free roles are invariant under renaming every net |
| | A5 | `mode="conv_s"` = {vbias, clk}; the name-based space of the first design admitted ntail and vcomp; `violations()` |
| | A6 | R1, R_prompt, R2, R3, R4, R5, topo_s match their definitions; R_prompt/R3/topo_s flagged a priori, R4 post hoc |
| | A7 | `pool_select`: (S,0),(S,1),(S,2),(∅,0) in that order; labelled-first tie-break; symbol budget never removes the default |
| | A8 | `agent_labels` and `labels_rule` with the same set request identical realizations |
| | A9 ×9, A9b | every label method writes `decision.json` with budget rule, LLM-budgeted flag, cost, drawn labels, rollbacks and structural violations; an LLM label on ntail/vout is reported as a violation |
| | A10 | registry: `labels_*` in NO_LLM; `labels_greedy_kL`, `labels_ls_kL` in LLM_BUDGETED and not in NO_LLM; `rules_bonl` stays |
| | A11 | mean-based statistics, 95% CIs, Holm, `seed_block_margin(2.55, 180) = 0.269`, break-even w |
| | A12 | compute-capped search never exceeds 4 placements and E evaluations, pool included |
| | A13 | budget rules: `k_prompt` = \|R_prompt\| (LLM-free); `k_llm` requires L and flags the selector LLM-budgeted |
| | A14 | pool-aware greedy finds a label that helps only at pool seed 2; seed-0 greedy does not |
| | A15 | the oracle is at least as good as greedy, pool-aware greedy and beam in its space |
| | A16 GUARD | `rules_bonl` requests ((),0),((),1),(('vbias',),2),(('vbias',),3) — the published legacy row |
| B engine | B1 ×2 | `CandidateEvaluator(S, seed)` == `agent.realize_intent` (crossings, score, byte-identical draw.io) |
| | B2 | auto-labels recomputed per S and recorded as drawn; one shared placement |
| | B3 | conv_s searches (greedy, greedy_pa, beam, oracle, capped greedy) stay in conv_s, within the cap, zero LLM calls |
| C saved runs | C1 GUARD | planner prompt still hits the response cache (90/90) |
| | C2 | the suite replays the saved A3_test agent_labels drawings (12 smallest; 90 with `N2S_SLOW=1`) |
| | C3 GUARD | the margin's source data (three round-2 seed blocks) reproduce σ_seed = 2.548 |

### 3.3 Review claims re-checked on the server

All re-checks are read-only (scripts and outputs in `r3/I3/`). "Confirmed" means my number equals the reviewer's up to
bootstrap resampling.

| Review claim | My check | Result |
|---|---|---|
| The analysis-stage TOST p-values come from ties: 74/90 (R2) and 76/90 (R4) zero differences | b/w/0 = 7/9/74 (R2), 4/10/76 (R4) (`I3g_stats_old.out`) | Confirmed |
| R4: d = +0.23, 95% CI [+0.01, +0.49]; paired-t TOST(0.5) p = 0.017 | t-CI [−0.01, +0.48], boot [+0.00, +0.49]; TOST(0.5) p = 0.017 (`I3_rev_check.out`) | Confirmed |
| R3: +0.23 [+0.02, +0.48]; LLM beats R3 (Wilcoxon p = 0.038, 3/11) | t-CI [+0.00, +0.46], boot [+0.02, +0.48]; paired t p = 0.048 (Holm in the family 0.14) | Confirmed |
| greedy_conv: +0.40 [+0.07, +0.76], TOST(0.5) p = 0.28 — not equivalent; in L +1.23 | t-CI [+0.06, +0.74], boot [+0.07, +0.74]; L: +1.23 [+0.31, +2.16] | Confirmed |
| Margin 0.5 = 56% of 0.89 and 68% of 0.74 | arithmetic | Confirmed |
| 'other' contains channel-driven nodes: 14/49 of R4's 'other' labels on AG-test, 66/101 on ALIGN | Structural roles (`I3g_roles_check.out`): AG-test 'other' labels of R4 = 20 gate_ext, 7 chan, 7 bias_ref, 15 sig_in. The reviewer's 14 = my 7 chan + 7 diode-connected reference lines (which the structural definition admits as bias lines); in addition 15 are differential-pair inputs. Violating: **22/49**. ALIGN: 61 chan + 2 fb + 4 sig_in = **67/101** violating (11 bias_ref) | Confirmed, sharper |
| The LLM also labels VCONT1-6, VLATCH1/2, LOGICQ1 | LLM label nets on AG-test by structural role: 179 gate_ext, 46 bias_ref, **50 chan, 17 fb, 17 sig_in** → 84/309 (27%) on violating nets | Confirmed |
| "R4 never labels a signal net" and "ANCHOR 12/90, R4 0/90, greedy 68/90" are naming artefacts | Drawings with ≥ 1 label on a structurally violating net (requested S if selected + island auto-labels): ANCHOR 39/90, R3 29/90, R4 30/90, R2 45/90, greedy 74/90, greedy_conv 23/90, Rules-BoN+L 14/90 (`I3g_roles_check.out`) | Confirmed |
| R4 is not the prompt's instruction: L59 "externally named nets (bias, clock, port)", L41 "bias lines, clocks" | agent.py L41 and L59 read | Confirmed; R_prompt = {bias, clk, in, out} added (a priori), R4 post hoc |
| R4 = LLM set on 66/90 | `I3_rev_check.out` | Confirmed |
| Greedy uses 17.2 evaluations and 5.1 placements vs ANCHOR 3.9 / 3.6; its winner is the seed-0 candidate in 40/60 M/L | `I3_greedy_diag.out`: greedy selected ('lab', 0) on 40/60 | Confirmed |
| greedy_k / ls_k / llm_ls_conv take their budget from \|L\|; \|L\| = 0 on 11/90 | `I3_rev_check.out` | Confirmed; LLM-budgeted variants are now flagged and kept out of NO_LLM |
| Seed-0 greedy returns ∅ on 16/60 M/L in the convention space | `I3_greedy_diag.out`: greedy_conv empty on 16/60 | Confirmed |
| "Lowest mean selection score" would pick unrestricted greedy | Mean score on AG-test: greedy 19.29, ls_k 19.41, greedy_k 19.44, E_pool 20.07, ANCHOR 21.57, R3 21.70 (`I3g_misc.out`) | Confirmed |
| Anonymized: decl 6.16 vs none 6.67, d = +0.51 [−0.07, +1.04]; L tier 12.53 vs 12.60; topo_gate2 +0.02 [−0.53, +0.56], TOST(0.5) p = 0.043 | t-CI [−0.07, +1.09], boot [−0.07, +1.04]; L 12.53 vs 12.60; topo_gate2 t-CI [−0.53, +0.57] | Confirmed |
| E3_anon* contain only abl '' and declports, so the caption was present | E3_anon, E3_anon_test: ('', 45) per method; *_decl: ('declports', 45) (`I3g_misc.out`) | Confirmed |
| Saved intents exist for 3 backbones and for no-caption (45 each) | B3_backbones (gpt-6-astra), B3_backbones_haiku, B3_backbones_ds, C3_abl_nocap; also C3_abl_nohint (`I3g_runs.py` output) | Confirmed; all replayed (§5.7) |
| ALIGN: R2 +1.33 [−0.33, +3.44]; R4 uses 7.06 labels vs 3.44 | t-CI [−0.80, +3.47], boot [−0.33, +3.44]; R4 Lw 7.00 vs 4.83 | Confirmed |
| Analysis tests 2–4 assert rules_bonl changes | test_I3_label_controls.py L117-154 | Confirmed; retired, GUARD A16 added |
| I1/I2 must freeze first; about 30 worker-hours per pass | I8 freeze 10-28; I6 proposes 11-01 for L1; my estimate ≈ 66 worker-hours on the round-2-like engine (3 seed blocks), ≈ 24 under L1 (§8) | Confirmed, re-estimated |

---------------------------------------------------------------------------------------------------------------------

## 4. Root cause (verified on HEAD; line numbers of `src/n2s/*.py`, `scripts/run_bench.py`)

1. **Two eligibility functions.**
   - `run_bench.py:heuristic_labels` (L84-92): `classify_port ∈ {in, bias, clk}` and pin fan-out ≥ 3 (L90-91, bulk pins
     counted).
   - `agent.py:validate_intent` (L140-142): any non-rail net with `classify_port(n) is not None`.
   - The prompt names the convention: L41 "nets that fan out widely (bias lines, clocks) may be drawn with net labels";
     L59 `label_nets`: "externally named nets (bias, clock, port)". The LLM labels 96.6% of bias-named and 100% of
     clock-named nets but 10.5% of inputs and 8.6% of outputs (`I3_label_space.out`).
2. **Two pool shapes.** `rules_bonl` labels only at `sd >= (2+rounds)//2` (L118), i.e. seeds {2,3}; `agent_labels`
   realizes L at {0,1,2} plus the default at 0 (L147; agent.py L291-307). With an empty heuristic set (77/218
   circuits) the control is Rules-BoN.
3. **The label set changes placement and port drawing.** place.py L454-455 cuts every label net before `island_split`
   (L408-441), which also auto-labels named in/bias/clk bridges (L430-440); labels change the partition in 55% of
   circuits. realize gives a labelled single-pin net no port terminal.
4. **The selection score has no role term.** `agent.score` (L181-188) charges `0.3·n_labels` and nothing for labelling
   a signal or internal node, so every crossings-driven search is rewarded for cutting signal paths.
5. **No common placements, and large seed noise.** Each method ran in its own process. ANCHOR's own benchmark mean on
   45 AG-dev circuits moves by up to 0.91 crossings (18%) between its three round-2 seed blocks (§5.1); paired
   method differences in round 2 contain this noise.
6. **The analysis-stage "TOST" tested a pseudo-median.** `I3_summary.py:tost` (L37-42) shifts a Wilcoxon signed-rank
   test; with 74–76/90 zero differences it does not test the mean the tables report, and its 0.5 margin was chosen
   after the data.
7. **The "convention space" was name-based.** The first design's `conv` = bias/clk/other names. `classify_port`
   'other' and even 'bias' contain channel-driven nodes (neta, VCONT1-6, LOGICQ1, source nodes named VB1, tails named
   IB1; §5.2), so "R4 never labels a signal net" was an artefact of naming.
8. **Budgets and the headline rule leaked LLM information.** `greedy_k`, `ls_k`, `llm_ls_conv` took |L| from the LLM's
   output (|L| = 0 on 11/90 AG-test circuits), and the first design's symbol budget B was ANCHOR's own Lw. R4 was
   fitted to the LLM's outputs (R4 = L on 66/90 AG-test circuits).
9. **The LLM side is one configuration.** Stripped prompt view (netlist.py L89-106: no W/L/m), a prompt that names
   bias/clock nets, one sample at T = 0, no visual feedback; other backbones decide differently (§5.7).

---------------------------------------------------------------------------------------------------------------------

## 5. Evidence (pre-freeze pilots on the round-2 engine; no LLM calls)

Common setup of every pilot: one evaluator per circuit (exact replica of `agent._realize_intent` +
`pipeline.evaluate`; placements cached by (partition, seed); auto-labels recomputed per S), ANCHOR's pool for every
selector (S at seeds {0,1,2} + ∅ at 0, `agent.score`, labelled-first tie-break), solver environment
`N2S_CPSAT_WORKERS=2, PYTHONHASHSEED=0, N2S_CPSAT_DET=1`. Notation: d = X(selector) − X(reference). Estimation: mean
with paired-t 95% CI and percentile-bootstrap 95% CI; p = two-sided paired t, Holm-adjusted within each table; NI and
TOST at δ_X = 0.269 (§7.3) use one-sided t at 5%. b/w/0 = circuits where the selector is better/worse/equal. V_s =
selected drawings with ≥ 1 wire-replacing label on a structurally violating net (§6.3).

### 5.1 ANCHOR's own seed-block variability (the margin source; zero cost)

Round 2 ran `agent_labels` and `rules_bon` in three seed blocks on the 45-circuit AG-dev backbone subset (A3_dev;
R3_abl_s1, R3_abl_s2 with `seed_offset` 1 and 2) and on 33 ALIGN designs (`I3g_seedblocks.out`,
`I3g_seedblocks2.out`). Each block runs in its own process with disjoint placement seeds and, for ANCHOR, a new
planner sample id (T = 0).

| Run (as run, separate processes) | Block means X | Max \|Δ\| of block means | Per-circuit seed SD σ | δ = √2σ/√180 |
|---|---|---|---|---|
| ANCHOR, AG-dev 45 | 5.09, 5.87, 4.96 | 0.91 (18%) | X 2.548; Lw 2.017; bends 3.880 | **X 0.269; Lw 0.213** |
| Rules-BoN, AG-dev 45 | 6.76, 6.58, 6.71 | 0.18 (3%) | X 1.510 | 0.159 |
| ANCHOR, ALIGN 33 | 3.45, 2.97, 3.03 | 0.48 (16%) | X 1.82 | — |
| Rules-BoN, ALIGN 33 | 5.55, 5.76, 6.03 | 0.48 (8%) | X 1.13 | — |

- ANCHOR's LLM label set was identical in all three blocks on 31/45 AG-dev circuits only (22/33 ALIGN): at T = 0 a new
  sample id changes the label decision on about a third of the circuits.
- Consequence for round 2: single-run, separate-process method differences of 0.7–0.9 crossings on 45–90 circuits are
  of the size of ANCHOR's re-run noise. Common placements (F3) remove that noise from paired comparisons within a
  block; across blocks, every selector's own mean still moves by up to 0.6 crossings (§5.7: on a common evaluator
  ANCHOR's per-circuit seed SD is 2.41, R3's 1.95, topo_s's 1.69).

### 5.2 Structural roles: what the LLM and the rules label (review must-fix 3)

Role census, AG-test (90 circuits, names used for gate-only lines; `I3g_roles_check.out`): 633 chan, 207 bias_ref,
184 gate_ext, 140 fb, 37 sig_in, 24 isolated. Name class × structural role (selected cells):

| Name class | sig_in | gate_ext | bias_ref | fb | chan |
|---|---|---|---|---|---|
| bias (206) | 0 | 115 | 45 | 17 | 29 |
| clk (46) | 0 | 46 | 0 | 0 | 0 |
| in (73) | 22 | 0 | 0 | 3 | 48 |
| out (93) | 0 | 0 | 2 | 9 | 82 |
| other (49 nets) | 15 | 20 | 7 | 0 | 7 |
| auto-named (None) | 0 | 3 | 153 | 111 | 467 |

- 46 bias-named nets (22%) are channel-driven or feedback nodes (e.g. the source node VB1 of ag0018, the tail IB1 of
  ag2295); 51 in-named nets are channel-driven (VIN1 on 46 circuits). Names are not a convention space.
- **What the LLM labels:** of its 309 label nets on AG-test, 179 are gate_ext and 46 bias_ref lines, but **84 (27%) are
  structurally violating** (50 chan, 17 fb, 17 sig_in). ALIGN: 12/62.
- **R4's 'other' labels:** 22/49 violating on AG-test (7 chan, 15 diff-pair inputs; 7 more are diode-connected
  reference lines, which the structural definition admits); 67/101 on ALIGN (61 chan, 2 fb, 4 sig_in).
- **Selected drawings with ≥ 1 label on a violating net** (requested set if the labelled candidate won, plus island
  auto-labels; first pilots): ANCHOR 39/90, R3 29/90, R4 30/90, R2 45/90, H 26/90, Rules-BoN+L 14/90, greedy 74/90,
  greedy_k 69/90, name-conv greedy 23/90, name-conv congestion 14/90, LLM + LS (name-conv) 37/90. The name-based counts
  of the analysis stage (ANCHOR 12, R4 0, greedy 68) are withdrawn.
- With the drawn labels of the new pilot (wire-replacing labels only, rollbacks removed) the counts are lower, because
  single-pin name tags are not cuts and some requested labels are rolled back (§5.3).

### 5.3 AG-test S–L: every selector against ANCHOR on common placements (group A, n = 90)

Source: `I3g_A.jsonl` (+ `I3g_A_rev.jsonl`, deduplicated by circuit), tables `I3g_doc_tables.out`. Replica: the `llm`
row (ANCHOR's saved label set through ANCHOR's pool) reproduces the saved A3_test agent_labels drawing (crossings and
selection score) on 88/90 circuits; ag1978 (5 vs 7) and ag0511 (7 vs 6), both M tier, differ under a load average of
up to 124 on 40 cores (`I3g_replica.out`; the first pilot had 90/90). Pairs inside this run are exact, because every
selector of a circuit shares its placements. Spaces: mean |E| (g_name) 5.19, |conv_s| 2.61 (empty on 17/90), |L| 3.43,
|L ∩ conv_s| 2.50, |R_prompt| 4.64. L ⊆ conv_s on 43/90; L = topo_s on 38/90. The LLM's 309 label nets: 179 gate_ext,
46 bias_ref, 50 chan, 17 fb, 17 sig_in.

ANCHOR (`llm`): X 4.72, Lw 4.26, **V_s 34/90**, lookups_io 0.07, fb_broken 10/49, 3.58 placements, 3.9 evaluations.
Holm is applied within each family of §7.1 (P, N, B, H; X = other rows).

| Selector (family) | X | d [95% CI] | b/w/0 | p (Holm) | NI p (0.269) | Lw | dLw [95% CI] | V_s | lookups / fb | same set / drawing | plc / evals |
|---|---|---|---|---|---|---|---|---|---|---|---|
| topo_s (P) | 5.09 | +0.37 [+0.05, +0.68] | 8/23/59 | 0.024 (0.046) | 0.73 | 2.36 | −1.90 [−2.75, −1.05] | 2 | 0.00 / 0 | 38 / 45 | 3.39 / 3.8 |
| R3_s (P) | 5.09 | +0.37 [+0.05, +0.68] | 8/22/60 | 0.023 (0.046) | 0.73 | 2.19 | −2.07 [−2.86, −1.27] | 2 | 0.00 / 0 | 40 / 48 | 3.36 / 3.8 |
| cong_s (P) | 5.57 | +0.84 [+0.47, +1.22] | 4/34/52 | 2.4e-05 (9.7e-05) | 1.0 | 1.49 | −2.77 [−3.63, −1.90] | 2 | 0.00 / 0 | 12 / 31 | 3.16 / 3.4 |
| greedy_s_cap (P) | 5.56 | +0.83 [+0.41, +1.25] | 5/27/58 | 1.6e-04 (4.9e-04) | 1.0 | 1.51 | −2.74 [−3.63, −1.86] | 2 | 0.00 / 0 | 12 / 30 | 3.39 / 6.0 |
| R_prompt (N) | 3.63 | **−1.09 [−1.62, −0.55]** | 32/4/54 | 1.1e-04 (2.2e-04) | 1.2e-06 | 6.87 | +2.61 [+1.65, +3.58] | **65** | 0.56 / 16 | 9 / 26 | 3.78 / 4.0 |
| R3 (N) | 4.96 | +0.23 [+0.00, +0.46] | 3/11/76 | 0.048 (0.048) | 0.38 | 3.48 | −0.78 [−1.48, −0.07] | 27 | 0.00 / 11 | 66 / 71 | 3.56 / 3.9 |
| greedy_s (B) | 5.44 | +0.72 [+0.33, +1.11] | 5/29/56 | 4.1e-04 (1.2e-03) | 0.99 | 1.86 | −2.40 [−3.24, −1.56] | 2 | 0.00 / 0 | 12 / 30 | 3.60 / 7.8 |
| greedy_s_pa (B) | 5.04 | +0.32 [−0.01, +0.65] | 10/22/58 | 0.055 (0.055) | 0.63 | 1.88 | −2.38 [−3.24, −1.52] | 2 | 0.00 / 0 | 13 / 31 | 4.76 / 15.9 |
| beam3_s (B) | 5.39 | +0.67 [+0.29, +1.05] | 6/29/55 | 7.8e-04 (1.6e-03) | 0.98 | 2.01 | −2.24 [−3.08, −1.41] | 2 | 0.00 / 0 | 12 / 30 | 3.64 / 10.1 |
| llm_ls_s (H) | 5.17 | +0.44 [+0.13, +0.76] | 7/25/58 | 0.0061 | 0.87 | 2.17 | −2.09 [−2.92, −1.26] | 2 | 0.00 / 0 | 16 / 31 | 3.73 / 9.4 |
| llm_s (X) | 5.08 | +0.36 [+0.04, +0.67] | 7/21/62 | 0.026 | 0.71 | 2.26 | −2.00 [−2.80, −1.20] | 2 | 0.00 / 0 | 43 / 49 | 3.37 / 3.8 |
| greedy_s_kp (X) | 5.44 | +0.72 [+0.33, +1.11] | 5/29/56 | 4.1e-04 | 0.99 | 1.86 | −2.40 [−3.24, −1.56] | 2 | 0.00 / 0 | 12 / 30 | 3.60 / 7.8 |
| greedy_s_kL (X, LLM-budgeted) | 5.44 | +0.72 [+0.33, +1.11] | 5/29/56 | 4.1e-04 | 0.99 | 1.81 | −2.44 [−3.27, −1.61] | 2 | 0.00 / 0 | 13 / 31 | 3.59 / 7.8 |
| none (X) | 6.03 | +1.31 [+0.84, +1.78] | 4/39/47 | 2.9e-07 | 1.0 | 0.54 | −3.71 [−4.65, −2.77] | 2 | 0.00 / 0 | 11 / 29 | 3.00 / 3.0 |

Per tier (d vs ANCHOR, mean [95% CI] (better/worse); ANCHOR X: S 0.27, M 4.37, L 9.53):

| Selector | S (n = 30) | M (n = 30) | L (n = 30) |
|---|---|---|---|
| topo_s | +0.07 [−0.03, +0.16] (0/2) | +0.30 [−0.09, +0.69] (2/6) | +0.73 [−0.15, +1.62] (6/15) |
| R3_s | +0.07 [−0.03, +0.16] (0/2) | +0.27 [−0.04, +0.58] (2/6) | +0.77 [−0.14, +1.67] (6/14) |
| cong_s | +0.07 [−0.03, +0.16] (0/2) | +0.40 [−0.07, +0.87] (3/10) | +2.07 [+1.16, +2.98] (1/22) |
| greedy_s_cap | +0.07 [−0.03, +0.16] (0/2) | +0.37 [−0.13, +0.86] (3/6) | +2.07 [+1.00, +3.13] (2/19) |
| R_prompt | −0.17 [−0.39, +0.05] (3/0) | −1.60 [−2.44, −0.76] (16/1) | −1.50 [−2.86, −0.14] (13/3) |
| R3 | +0.03 [−0.03, +0.10] (0/1) | +0.17 [−0.09, +0.43] (1/3) | +0.50 [−0.16, +1.16] (2/7) |
| greedy_s_pa | +0.07 [−0.03, +0.16] (0/2) | +0.20 [−0.25, +0.65] (4/6) | +0.70 [−0.20, +1.60] (6/14) |
| beam3_s | +0.07 [−0.03, +0.16] (0/2) | +0.30 [−0.09, +0.69] (3/6) | +1.63 [+0.61, +2.65] (3/21) |
| llm_s | +0.07 [−0.03, +0.16] (0/2) | +0.20 [−0.08, +0.48] (2/5) | +0.80 [−0.10, +1.70] (5/14) |
| none | +0.07 [−0.03, +0.16] (0/2) | +0.93 [+0.28, +1.59] (3/14) | +2.93 [+1.89, +3.98] (1/23) |

Reading:
- **The best a-priori structural rule is 0.37 crossings per circuit behind ANCHOR** (topo_s, R3_s; 95% CI [+0.05,
  +0.68]; L tier +0.73), with 1.9–2.1 fewer label symbols and no structural violation of its own (2/90, the same two as in the
  unlabelled drawing: island auto-labels or the all-labels fallback), against ANCHOR's 34/90 drawings with a wire-replacing label on a channel-driven, feedback or
  signal-input net. Non-inferiority at δ_X = 0.269 is not shown (p = 0.73).
- **The literal prompt rule beats ANCHOR on crossings.** R_prompt (bias, clock and port names) has 1.09 fewer
  crossings [−1.62, −0.55], at 2.61 more label symbols and with violating labels in 65/90 drawings, and the best mean
  selection score of all selectors (19.93 vs ANCHOR 21.56). R3 (bias, clock) is 0.23 behind [+0.00, +0.46]. ANCHOR
  sits between its prompt's two rules.
- **Search inside conv_s does not beat the rule.** Pool-aware greedy is the strongest search (+0.32, at 4.8
  placements and 15.9 evaluations); seed-0 greedy, beam and the compute-capped greedy are worse than labelling every
  line (+0.67 to +0.84; in L the cap of 8 evaluations starves the capped greedy, +2.07). The LLM + search hybrid
  (+0.44) ends worse than its own start llm_s (+0.36), because inside conv_s the score trades crossings for fewer
  labels at 0.3.
- **Reader-path outcomes** (optimized by nobody): no selector in conv_s puts a label on the input→output path
  (lookups_io 0.00) or on a feedback loop (fb_broken 0); ANCHOR breaks a feedback loop with labels in 10/49 circuits
  that have one, R3 in 11/49, R_prompt in 16/49 (with 0.56 lookups on the signal path).
- **Requested ≠ drawn.** A requested label was rolled back (drawn as a wire, realize.py L226-234) in the selected
  drawing of ANCHOR on 21/90 circuits, R_prompt 23, R3 19, topo_s 23; island auto-labels appeared in 3/90 ANCHOR
  drawings. V_s therefore uses drawn labels.

### 5.4 Matched space and the oracle: where ANCHOR's advantage comes from

Reference `llm_s` = ANCHOR's label set restricted to conv_s (X 5.08, Lw 2.26, V_s 2/90):

| Selector (family) | X | d [95% CI] | b/w/0 | NI p (0.269) | Lw | dLw [95% CI] | same set / drawing | plc / evals |
|---|---|---|---|---|---|---|---|---|
| topo_s (P) | 5.09 | +0.01 [−0.09, +0.11] | 2/3/85 | 4.3e-07 | 2.36 | +0.10 [−0.14, +0.34] | 80 / 83 | 3.39 / 3.8 |
| R3_s (P) | 5.09 | +0.01 [−0.04, +0.06] | 1/1/88 | 3.4e-17 | 2.19 | −0.07 [−0.16, +0.03] | 77 / 83 | 3.36 / 3.8 |
| cong_s (P) | 5.57 | +0.49 [+0.19, +0.79] | 5/22/63 | 0.92 | 1.49 | −0.77 [−1.14, −0.39] | 20 / 44 | 3.16 / 3.4 |
| greedy_s_cap (P) | 5.56 | +0.48 [+0.13, +0.82] | 5/14/71 | 0.88 | 1.51 | −0.74 [−1.17, −0.32] | 21 / 45 | 3.39 / 6.0 |
| greedy_s (B) | 5.44 | +0.37 [+0.04, +0.70] | 5/14/71 | 0.72 | 1.86 | −0.40 [−0.70, −0.10] | 22 / 46 | 3.60 / 7.8 |
| greedy_s_pa (B) | 5.04 | −0.03 [−0.26, +0.19] | 8/8/74 | 0.0046 | 1.88 | −0.38 [−0.71, −0.05] | 24 / 48 | 4.76 / 15.9 |
| beam3_s (B) | 5.39 | +0.31 [+0.00, +0.62] | 6/13/71 | 0.61 | 2.01 | −0.24 [−0.51, +0.02] | 22 / 46 | 3.64 / 10.1 |
| llm_ls_s (H) | 5.17 | +0.09 [−0.08, +0.26] | 6/8/76 | 0.02 | 2.17 | −0.09 [−0.35, +0.18] | 33 / 52 | 3.73 / 9.4 |
| none | 6.03 | +0.96 [+0.52, +1.39] | 4/30/56 | 1.0 | 0.54 | −1.71 [−2.25, −1.17] | 19 / 42 | 3.00 / 3.0 |

Per tier, topo_s − llm_s: S 0.00, M +0.10 [−0.05, +0.25], L −0.07 [−0.32, +0.19].

Gap to the exhaustive pool oracle of conv_s (S/M circuits with |conv_s| ≤ 7, n = 60; oracle X 2.43, Lw 1.42 at 4.6
placements and 13.3 evaluations): ANCHOR −0.12 [−0.34, +0.11] with +1.38 [+0.38, +2.39] label symbols and V_s 17/60;
`llm_s` +0.02 [−0.11, +0.15]; topo_s +0.07 [−0.07, +0.20]; R3_s +0.05; pool-aware greedy +0.02 [−0.02, +0.05] (same
drawing on 58/60); greedy and beam +0.07; capped greedy +0.10; congestion +0.12 [+0.02, +0.21].

Reading:
- **Inside the convention space the LLM's choice is the structural rule.** ANCHOR projected onto conv_s selects
  exactly topo_s's set on 80/90 circuits and the same drawing on 83/90; the two are equivalent at δ_X (NI p = 4e-7;
  95% CI [−0.09, +0.11]).
- **The whole 0.36–0.37 advantage of ANCHOR over the structural rule comes from its labels outside conv_s** (ANCHOR −
  llm_s = −0.36): labels on channel-driven, feedback and signal-input nets, at about two extra label symbols per
  circuit.
- **The convention space is nearly saturated.** On S/M the exhaustive oracle beats the rule by 0.07 crossings and the
  LLM projection by 0.02; pool-aware greedy reaches the oracle's drawing on 58/60.

### 5.5 Unrestricted space: compute-capped search and the LLM + search hybrid (group B, exploratory)

Group B ran with ANCHOR and R3 as pairing references; it was stopped at 79/90 circuits (S 30, M 30, L 19 of 30) to
relieve the server (load average 143, swap full). ANCHOR on these 79: X 3.67, Lw 3.66, V_s 29/79.

| Selector | X | d [95% CI] | b/w/0 | Lw | dLw [95% CI] | V_s | lookups / fb | plc / evals |
|---|---|---|---|---|---|---|---|---|
| R3 (N) | 3.78 | +0.11 [−0.08, +0.31] | 3/7/69 | 2.86 | −0.80 [−1.53, −0.07] | 22 | 0.00 / 10 | 3.49 / 3.8 |
| greedy_all_cap (compute-capped, unrestricted) | 3.14 | −0.53 [−1.00, −0.07] | 29/12/38 | 3.63 | −0.03 [−0.99, +0.94] | **52** | 0.27 / 8 | 3.75 / 9.1 |
| llm_ls_all (LLM + local search, unrestricted) | 2.71 | −0.96 [−1.42, −0.50] | 31/4/44 | 5.27 | +1.61 [+1.08, +2.13] | **59** | 0.32 / 14 | 4.99 / 14.7 |

Per tier, greedy_all_cap: S −0.13, M −1.43 [−2.18, −0.68], L +0.26 [−1.22, +1.74]; llm_ls_all: S −0.13, M −1.83
[−2.70, −0.97], L −0.89 [−2.13, +0.34].

Reading: within ANCHOR's compute envelope a no-LLM search in the method space has 0.53 fewer crossings than ANCHOR at
the same label count (the matched-search row the review asked for), and giving the LLM's set to local search removes
another 0.4 — but both only by labelling channel-driven, feedback and signal-input nets (V_s 52/79 and 59/79, label
lookups on the signal path). This is the score-gaming regime of §5.6, not a readability result.

### 5.6 Crossings alone cannot rank label policies (score gaming)

- Every selector that beats ANCHOR on crossings does it by cutting signal paths: R_prompt (V_s 65/90), the
  unrestricted compute-capped greedy and the unrestricted hybrid (§5.5), the first pilot's unrestricted greedy (−1.22
  [−1.79, −0.65], violating labels in 74/90 drawings, Lw +1.84).
- The frozen score rewards it: the lowest mean selection score on AG-test belongs to unrestricted greedy (19.29) and to
  R_prompt (19.93), not to ANCHOR (21.56) or the structural rule (21.90).
- Unrestricted greedy labels a net on 21/30 S-tier circuits although crossings change on only 2 of them; ag2348 (3
  devices): VOUT1 drawn with 4 label symbols removes 9 bends at 0 crossings, score 2.511 → 1.359 (`I3g_misc2.out`).

### 5.7 AG-dev: backbones, caption, hints, seed blocks and XL

**Backbone subset** (45 AG-dev circuits; group abl, n = 45; common evaluator; reference Sonnet block 0):

Sonnet (block 0): X 4.98, Lw 3.67, V_s 10/45.

| Condition / selector | X | d [95% CI] | b/w/0 | Lw | dLw [95% CI] | V_s | = Sonnet set / drawing | = R3 set | = R_prompt set |
|---|---|---|---|---|---|---|---|---|---|
| Haiku 4.5 | 5.47 | +0.49 [−0.12, +1.10] | 0/5/40 | 3.80 | +0.13 [−0.65, +0.92] | 10 | 33 / 36 | 37 | 1 |
| GPT-6-astra | 4.49 | −0.49 [−0.83, −0.15] | 17/3/25 | 6.73 | +3.07 [+1.80, +4.33] | 30 | 3 / 15 | 1 | **34** |
| DeepSeek-Chat | 4.53 | −0.44 [−0.80, −0.08] | 17/4/24 | 6.58 | +2.91 [+1.61, +4.21] | 29 | 5 / 15 | 2 | **34** |
| Sonnet, no caption (C3_abl_nocap) | 5.56 | +0.58 [−0.07, +1.22] | 1/7/37 | 3.71 | +0.04 [−0.56, +0.65] | 11 | 30 / 34 | 32 | 1 |
| Sonnet, no hints (C3_abl_nohint) | 5.27 | +0.29 [−0.31, +0.89] | 4/3/38 | 3.56 | −0.11 [−0.74, +0.51] | 11 | 32 / 35 | 34 | 2 |
| Sonnet ∩ conv_s | 5.42 | +0.44 [−0.23, +1.12] | 3/7/35 | 2.67 | −1.00 [−1.65, −0.35] | 1 | 26 / 30 | – | – |
| R_prompt | 4.31 | −0.67 [−1.27, −0.06] | 16/4/25 | 7.29 | +3.62 [+1.78, +5.46] | 30 | 3 / 13 | – | – |
| R3 | 5.47 | +0.49 [−0.12, +1.10] | 0/5/40 | 3.56 | −0.11 [−0.72, +0.50] | 9 | 29 / 35 | – | – |
| topo_s | 5.33 | +0.36 [−0.30, +1.01] | 5/8/32 | 3.22 | −0.44 [−1.20, +0.31] | 1 | 22 / 26 | – | – |
| none | 6.80 | +1.82 [+0.72, +2.92] | 2/22/21 | 0.31 | −3.36 [−4.57, −2.14] | 1 | 3 / 15 | – | – |

Sonnet itself equals R3's set on 29/45 and R_prompt's on 3/45.

Seed blocks on common evaluators (placement seeds 0.., 1000.., 2000..; Sonnet's blocks 1 and 2 use the saved LLM
re-samples of R3_abl_s1/s2, n = 44 because ag2459's block-1 intent file is empty):

| Selector | Block 0 | Block 1 | Block 2 | Per-circuit seed SD |
|---|---|---|---|---|
| Sonnet (ANCHOR) | 5.09 | 5.70 | 5.16 | 2.41 |
| R3 | 5.47 | 5.87 | 5.42 | 1.95 |
| topo_s | 5.33 | 5.87 | 5.62 | 1.69 |
| none | 6.80 | 6.80 | 7.18 | 1.64 |

d(R3 − ANCHOR) per block +0.50, +0.30, +0.39 (block SD 0.10; three-block mean +0.39 [−0.02, +0.81]); d(topo_s −
ANCHOR) +0.36, +0.30, +0.59 (block SD 0.16; three-block mean +0.42 [+0.06, +0.77]).

Reading:
- **The backbone picks the rule.** Sonnet and Haiku behave like R3; GPT-6-astra and DeepSeek label ≈ 5.5 nets and pick
  exactly R_prompt's set on 34/45 circuits each. Their lower crossings come with three more label symbols and violating
  labels in 29–30/45 drawings — the R_prompt trade, not better semantics.
- **The description and the hints barely matter for the label decision**: without the caption Sonnet keeps its set on
  30/45 circuits (and matches R3 more often, 32 vs 29); crossings +0.58 [−0.07, +1.22], not significant on common
  placements; without hints +0.29 [−0.31, +0.89]. The paper's "removing the description costs 0.7 crossings (p = 0.03)"
  (results.tex L79-81) came from separate processes and is within ANCHOR's seed-block noise.
- **Seed blocks:** the label effect is stable in sign across placement blocks (block SD 0.10–0.16), while every
  selector's own mean moves by up to 0.6 crossings between blocks; ANCHOR's per-circuit seed SD on a common evaluator
  (2.41) matches its as-run value (2.55), so the variability is placement and LLM re-sampling, not process noise.

**AG-dev S–L and XL replays of the first final design** (`I3f_replay_*.jsonl`, separate run; statistics in
`I3g_stats_old.out`): AG-dev S–L (n = 90): R3 +0.26 [−0.06, +0.58], R2 −0.12 [−0.61, +0.37], R4 +0.12, Rules-BoN+L
+0.99 [+0.39, +1.59]; L tier R3 +0.63 [−0.33, +1.60]. AG-dev XL (n = 16 of 17): R3 +5.19 [+0.26, +10.11] (ratio of
totals 1.14), Rules-BoN+L +7.12.

**XL matched space** (group X, n = 14): 14 of 17 circuits (stopped with group B). ANCHOR X 34.79, Lw 9.07, V_s 5/14. The structural rule topo_s
selects exactly ANCHOR's conv_s projection on 14/14 circuits (d = 0). Against ANCHOR: topo_s +3.21 [−2.52, +8.94]
(ratio of totals 1.09), R3 +5.00 [−0.53, +10.53] (1.14), R3_s +4.57, congestion +3.29, capped greedy +3.71 at 5.9
fewer label symbols, R_prompt −6.36 [−11.68, −1.04] (ratio 0.82) at +10.4 label symbols and V_s 13/14, no labels
+7.86 [+0.47, +15.24]. As on AG-test, ANCHOR's XL advantage over the structural rule is the part of its label set that
lies outside the convention space; n = 14 gives no decision.

### 5.8 ALIGN core and anonymized (descriptive; earlier pilots, mean-based 95% CIs in `I3g_stats_old.out`)

- **ALIGN core S–L** (n = 18; used during development). ANCHOR X 3.00, Lw 4.83, structural violations ≈ 8/18. R2 +1.33
  [−0.80, +3.47]; Rules-BoN+L +1.39 [−0.74, +3.51]; R4 −0.83 [−2.60, +0.93] at Lw 7.00 (flattened auto-names such as
  xI0_n1, m18stack in the 'other' class; 67/101 of R4's 'other' labels violating); unrestricted greedy −1.89
  [−3.34, −0.44] at Lw 9.00. **Inconclusive**; the setting where the LLM's reading of flattened names mattered
  (it skips auto-names that classify_port admits).
- **AG-test anonymized** (n = 45, all tiers; caption kept in every E3_anon* run): reference = the LLM's labels on nets it
  declared as ports (X 6.16, Lw 1.89). No labels: +0.51 [−0.07, +1.09] (3/16 better/worse; M +1.33 [+0.34, +2.33],
  L +0.07 [−1.43, +1.57]); gate-line rule topo_gate2 +0.02 [−0.53, +0.57]; greedy over gate-only nets +0.02 [−0.50,
  +0.54]; unrestricted greedy −5.42 at Lw 15.04. The arms did not share a decision space, and the caption was present,
  so no name-free conclusion is drawn (E6 replaces this with I8's C-anon).

### 5.9 Cost (loaded server; single-job measurement is E7)

- Group A (16 selectors, one seed block, 90 circuits): 10.3 worker-hours (sum of per-circuit wall) at load 42–124 on 40
  cores; median placement 28–42 s (M/L), median evaluation 1.6 s (M) and 4.3 s (L).
- Per selector (requests incl. the pool; placements / evaluations): ANCHOR 3.58 / 3.9 (+ 1 planner call, recorded
  Sonnet latency 8.8 / 17.3 / 21.0 s in S/M/L); topo_s 3.39 / 3.8; capped greedy 3.39 / 6.0; greedy 3.60 / 7.8; beam
  3.64 / 10.1; pool-aware greedy 4.76 / 15.9; conv_s oracle (S/M) 4.58 / 13.3; hybrid 3.73 / 9.4.
- The rules cost what ANCHOR's pool costs minus the planner call; under I6 rule L1 every label set shares the three seed
  placements, so search costs evaluations only.

---------------------------------------------------------------------------------------------------------------------

## 6. Full design

### 6.1 Fairness contract (every label selector, with or without an LLM)

- **F1 — one admissible set.** `labels.label_space(c, gate, mode)` is the only eligibility function. `validate_intent`
  and every control call it. The gate is the method gate frozen at `v3-method-freeze` (`g_free` = I8 A(c) if the user
  adopts I8 decision 4, else `g_name`). `mode="conv_s"` is the structural convention subset (§6.3).
- **F2 — one pool.** `search.pool_select` with `ANCHOR_POOL = PoolShape(lab_seeds=(0,1,2), unl_seeds=(0,))`, the frozen
  `agent.score` (I4 decision (a): 0.3·n_labels) and a labelled-first stable tie-break.
- **F3 — common placements.** All selectors of a circuit run in one process on one `CandidateEvaluator`, placements
  keyed by the full placement input (§6.4), auto-labels recomputed per S, solver environment pinned. Placement seed
  blocks {0, 1000, 2000} are shared by all selectors.
- **F4 — budgets without LLM information.** A no-LLM selector may use only budgets computed without the LLM:
  - net budget `k_prompt` = |R_prompt(c)|, or a fixed k;
  - compute budget = ANCHOR's envelope from published constants (§6.6), not from ANCHOR's output on that circuit.

  Variants whose budget comes from the LLM's output (|L|, Lw of ANCHOR's drawing) are registered as `LLM_BUDGETED`,
  kept out of `NO_LLM` and reported only as matched-budget comparisons.
- **F5 — same verification.** Every candidate passes the frozen exactness gate, including I2's fixed-port-binding check.
  A candidate that fails scores 1e9 and is never selected. Exactness is reported per selector.
- **F6 — search opportunities in both directions.**
  - Compute-capped search (≤ 4 placements, ≤ E_cap(tier) evaluations including the pool) is the headline
    matched-search row.
  - Uncapped searches (pool-aware greedy, beam, oracle) report their extra cost and are bounds.
  - The LLM side gets LLM + local search hybrids (convention and unrestricted space) at zero new calls.
- **F7 — a-priori controls and a structural space.** The primary family lives in `conv_s` (structural). The a-priori
  name rules are R_prompt (literal L59) and R3 (L41 examples). R4 and label-space v2 are post hoc. Unrestricted search
  is exploratory, because it cuts signal paths (§5.6).
- **F8 — no hidden channel.** Selectors see only the netlist (LLM selectors also the caption under C-desc). Search uses
  the frozen `agent.score` only; no evaluation-only metric (VLM, reader-path outcomes, violations) enters any selection.
- **F9 — drawn, not requested.** Every metric and violation count is computed on the labels present in the selected
  drawing (requested labels minus rollbacks, plus island auto-labels on the round-2 engine).

### 6.2 Data model

```python
# n2s/labels.py
GATES = ("g_name", "g_free")             # g_name = round-2 validate_intent rule (agent.py L140-142); g_free = I8 A(c)
MODES = ("all", "conv_s", "conv_name")   # conv_s = structural convention subset; conv_name = first-design names (legacy)
ROLES = ("sig_in", "bias_ref", "gate_ext", "fb", "chan", "isolated", "clk_named")
CONV_S = ("bias_ref", "gate_ext", "clk_named")     # lines that may be drawn as labels
VIOL_S = ("sig_in", "fb", "chan", "isolated")      # a label there cuts a signal path

@dataclass(frozen=True)
class RuleSpec:
    name: str                 # R1, R2, R3, R4, R5, R_prompt, topo_s
    classes: tuple            # name classes (empty for topo_s)
    a_priori: bool            # False for R4 (fitted to LLM outputs)
    source: str               # e.g. "agent.py L59 literal" / "run_bench.py L84-92 legacy"

@dataclass
class LabelDecision:
    nets: list[str]                   # chosen S (subset of label_space(c, gate, mode))
    selector: str; gate: str; mode: str
    budget_rule: str                  # none | k_prompt | k_fixed | k_llm | sym_llm | cap
    llm_budgeted: bool                # True iff the budget uses the LLM's output
    n_evals: int; n_placements: int   # requests incl. cache hits and the final pool
    llm_calls: int; llm_latency_s: float
    wall_s: float
    drawn_labels: list[str]; drawn_wire: list[str]; rollbacks: list[str]; auto: list[str]
    struct_violations: list[str]      # drawn_wire nets with role in VIOL_S
    raw_llm_nets: list[str] | None
    trace: list                       # (S, seed, score, X, Lw) per search step

# n2s/search.py
@dataclass(frozen=True)
class PoolShape: lab_seeds: tuple = (0, 1, 2); unl_seeds: tuple = (0,)
ANCHOR_POOL = PoolShape()

@dataclass
class CandEval:
    score: float; ev: dict; sch: "Schematic"; pkey: tuple
    drawn_labels: list; drawn_wire: list; rollbacks: list; auto: list

@dataclass(frozen=True)
class ComputeBudget:
    max_placements: int | None = None   # including the final pool
    max_evals: int | None = None        # including the final pool
E_CAP = {"S": 77, "M": 15, "L": 8, "XL": 8}   # 4 + floor(Sonnet latency / median evaluation time), §6.6
```

### 6.3 `n2s/labels.py` (new)

**`struct_roles(c, st=None, use_names=True) -> dict[net, role]`** (review must-fix 3). Built from device-pin
incidences; MOS bulk and rails excluded.
- Pins of a net are *gate* pins (MOS g, BJT b, controlled-source sense pins), *independent-source* pins (V/I sources),
  the drain of a diode-connected device whose gate is this net (part of the reference), or *driving* pins (every other
  channel pin, passive pins, controlled-source outputs).
- Signal-flow graph G (rails removed): transistor gate → drain and gate → source; sense pins → output pins; passive
  two-terminals in both directions.
- `sig_in`: gate-only line that drives a recognized differential pair (`recognize.diff_pairs`). With names: also an
  'in'-named gate-only line, and not a bias/clock-named line (VREF/VCM reference inputs of a pair are reference
  lines). Names refine gate-only lines only; they never make a driven node admissible.
- `bias_ref`: gate line of a diode-connected transistor that is not reachable in G from any `sig_in` (a mirror or bias
  reference, e.g. a diode fed by a current source or a resistor). A diode node on the signal path (the active-load
  mirror node of an OTA) is not a reference.
- `gate_ext`: gate-only line (only gate and independent-source pins) that is not `sig_in`: external bias, clock or
  single-ended input.
- `fb`: driven net with a gate pin inside a strongly connected component of G without gate→source edges that contains a
  gate→drain edge (feedback, Miller and latch nodes; follower + resistor loops are excluded).
- `chan`: every other driven net (signal, internal and output nodes).
- `isolated`: no gate pin and no driver.
- `clk_named` (names only): a driven net whose name is a clock and that drives a gate (an internally generated clock
  phase).
- Prototype: `r3/I3/I3g_roles.py`; unit check `I3g_roles_unit.py`; corpus check `I3g_roles_check.out`.
- Known limitation without names: with no recognized differential pair, a single-ended stage has no `sig_in`, so its
  diode-connected load reads as `bias_ref` (ISLANDS without names: o1). Reported in E9 as the agreement of name-free
  with named roles.

**`label_space(c, gate=None, mode="all", rails=()) -> list[str]`.**
- `gate=None` reads `current_gate()` (env `N2S_LABEL_GATE`; default `g_name` until the freeze).
- `g_name`: non-rail and `classify_port(n) is not None` (round-2 rule). `g_free`: non-rail, ≥ 2 pin incidences, bulk
  excluded (I8 §4.5).
- `mode="conv_s"`: additionally role ∈ CONV_S. `mode="conv_name"`: the first design's name space (bias/clk/other),
  kept only to replay the first pilot.
- Sorted, deterministic.

**`violations(nets, roles) -> list[str]`**: nets whose role is in VIOL_S.

**`rule_nets(c, rule, gate=None)` and `RULES`.** All rules use any fan-out and are intersected with `label_space(c, gate)`.

| Rule | Definition | Status | Source |
|---|---|---|---|
| R_prompt | names ∈ {bias, clk, in, out} | **a priori** (literal prompt text) | agent.py L59 "externally named nets (bias, clock, port)" |
| R3 | names ∈ {bias, clk} | a priori (the prompt's examples) | agent.py L41 "(bias lines, clocks)" |
| topo_s | all of `conv_s` | a priori, structural, name-free with `use_names=False` | this design |
| R2 | names ∈ {in, bias, clk} | round-2 rule without its threshold | run_bench.py L91 |
| R4 | names ∈ {bias, clk, other} | **post hoc** (R4 = L on 66/90 AG-test) | analysis stage |
| R5 | whole space | reference | — |
| R1 | round-2 `heuristic_labels` | legacy | run_bench.py L84-92 |

**`make_selector(name, gate=None, mode="conv_s", budget_rule="none", compute=None, start=None, L=None)`** returns a
selector with `.name`, `.uses_llm`, `.llm_budgeted`, `.net_budget(c)`. `budget_rule="k_llm"` or `"sym_llm"` require
`L` and set `llm_budgeted=True`; `"k_prompt"` uses |R_prompt(c)|.

**`reader_path_metrics(c, drawn_labels, roles)`**: `lookups_io` = label-pair lookups on the shortest path in G from a
signal input to an out-named net (entering a labelled net costs one lookup); `fb_broken` = a net of role `fb` is drawn
with labels.

### 6.4 `n2s/search.py` (new; promotes `r3/I3/I3g_pilot.py`)

- **`CandidateEvaluator(c, st=None, time_limit=10.0)`**, called as `(S, seed) -> CandEval`.
  - `pkey(S, seed)`: the placement key, computed without placing. Round-2 engine: `(partition(S), seed)` from
    `island_split` (exact, because `place()` reads the label set only through `island_split`, place.py L454-455).
    Under I6 rule L1: `(seed,)`, since labels no longer reach placement. For intents with geometric hints or rails:
    `(plan_hash, rails, partition, seed)`.
  - Auto-labels are recomputed per S (`island_split(c, S)`); the cached `Placement.auto_labels` is never read (test B2).
  - One code path: `agent._realize_intent` (L205-227) is split into `agent.place_for(c, st, plan, seed)` and
    `agent.realize_checked(c, pl, st, lnets, port_nets, port_cls)` (the PITCH_LADDER loop and the label fallbacks).
    `agent.realize_intent` and the evaluator call both (test B1).
  - Records `drawn_labels`, `drawn_wire`, `rollbacks` (`sch.meta["label_rollbacks"]`) and `auto` per candidate.
  - Counters: placements, evaluations, `t_place`, `t_eval`.
- **`pool_select(ev, S, shape=ANCHOR_POOL, sym_budget=None)`**: candidates [(S, s) for s in lab_seeds] + [(∅, s) for s
  in unl_seeds]; first minimum of `score` wins (run_agent's stable sort, agent.py L308). A symbol budget removes
  labelled candidates above it, never the default.
- **`pool_value(ev, T, shape)`** = min(min_s score(T, s), score(∅, 0)): what the pool would select for T.
- **`run_selector(c, ev, sel, L=None) -> (LabelDecision, best, cands)`**, **`run_suite(c, selectors)`**: one evaluator per
  circuit; request accounting per selector (cache hits count, as in the pilot's `E.req`).
- **`saved_label_set(run_dir, item_id, model, suffix="")`**: reads `intent.json` (returns None for a missing or empty
  file; R3_abl_s1 ag2459 is 0 bytes).

### 6.5 Search algorithms (all inside a space Ω = `label_space(c, gate, mode)`; the result always goes through `pool_select`)

```
greedy (seed 0):          S=∅; best=score(∅,0); repeat: T=argmin_{n∈Ω\S} score(S∪{n},0) (ties: name);
                          accept if score(T,0) < best − 1e−9 and |T| ≤ budget, else stop
greedy_pa (pool-aware):   as greedy with pool_value(·) instead of score(·,0)     # fixes seed-0 myopia (test A14)
beam (width 3, seed 0):   layer={∅}; repeat: expand every T in layer by one net; keep the 3 best; stop when the best
                          of a layer does not beat the best seen
oracle:                   argmin_{T ⊆ Ω} pool_value(T), ties → smaller |T|; only when |Ω| ≤ 7 (≤ 128 subsets)
greedy_cap:               greedy with a fixed a-priori candidate order (pins desc, name), skipping candidates that
                          would open a third seed-0 partition, stopping when evals + 1 + 2 (pool reserve) > E_cap;
                          guarantees ≤ 4 placements and ≤ E_cap evaluations including the final pool (test A12)
local_search:             best-improvement over add / drop / swap neighbours within Ω and the budget, ≤ 3 passes
                          (unrestricted hybrid: ≤ 2 passes, ≤ 60 evaluations)
cong:                     S = {n ∈ Ω : n takes part in ≥ 1 proper crossing of the unlabelled seed-0 drawing}
GreedyDX (full version):  maximize ΔX per added label symbol at seed 0, stop at ΔX ≤ 0 (the user's "greedy by
                          crossing reduction" with symbol cost; front over symbol budgets B ∈ {0,1,2,4,6,8,12,∞})
```

LLM selectors (zero new calls in replays):
- `llm`: the frozen planner with `keep=("label_nets",)`. Replays are offline: `llm.chat` with `N2S_LLM_OFFLINE=1` raises
  `CacheMiss` instead of calling the API, and the raw cached text is re-validated under the frozen gate.
- `llm_s` = L ∩ conv_s: the LLM projected onto the convention space. This is a lower bound on what an LLM told to stay in
  the space would choose; the real thing needs new calls (§15).
- `llm_ls_s` (local search from L ∩ conv_s inside conv_s) and `llm_ls_all` (from L inside the method space): hybrids,
  LLM-budgeted (|S| ≤ max(|L|, 1)).
- `llm_k` (full version): k = 4 samples at T = 0.7 (agent.py L294), best set by seed-0 score, then the pool.

### 6.6 Budgets (review must-fix 5)

- **Net budget, LLM-free:** `k_prompt` = |R_prompt(c)|; fixed k ∈ {1, 2, 4} for the front.
- **Compute cap, LLM-free (headline matched-search row):** ANCHOR uses ≤ 4 placements (3 labelled seeds + default;
  mean 3.2/3.6/3.9 in S/M/L), 4 evaluations and one planner call. The cap converts the recorded planner latency into
  evaluations with published constants:
  - E_cap(tier) = 4 + ⌊ℓ_Sonnet(tier) / t̃_eval(tier)⌋, with ℓ = A3_test median planner latency (S 8.8 s, M 17.3 s,
    L 21.0 s; `I3f_cost.out`) and t̃_eval = median realize + verify + score time of the pilot (S 0.12 s, M 1.56 s,
    L 4.28 s; `I3g_teval.out`): E_cap = **S 77, M 15, L 8**.
  - P_cap = 4 placements, pool included.
  - Post-freeze, t̃_eval is re-measured one job at a time (like T3_time) and the formula is re-applied; the formula,
    not the number, is pre-registered.
  - Under I6 rule L1 every label set shares the 3 seed placements, so P_cap is met by construction and only E_cap
    binds.
- **LLM-budgeted (matched-budget comparisons only, `LLM_BUDGETED`):** `k_llm` = |L|; `sym_llm` = Lw of ANCHOR's
  selected drawing. Never in `NO_LLM`, never a headline.
- **XL pruning:** candidates = the 12 nets of Ω with the most crossing participations in the unlabelled seed-0 drawing,
  ≤ 40 evaluations (unpruned forward greedy can need (k+1)·|E| ≈ 3010 evaluations on al_test_vga).

### 6.7 Replay validity

- The planner prompt must keep its bytes: frozen `topology_view` (I7), frozen legacy hints `recognize_legacy` (I6). GUARD
  C1 checks the full planner messages of AG-test against the response cache (90/90 today); E0 repeats it for AG-dev
  90, XL 17 and the three backbones (`I3f_probe2.out`: 90/90, 17/17, DeepSeek 45/45).
- Offline replay mode (§6.5). Fallback if C1 fails after the merges: a re-run of ≈ 275 Sonnet planner calls (AG-dev
  S–L 90, XL 17, AG-test 90, ALIGN 33, anonymized 45) plus 135 for the backbones; needs the user's approval.

### 6.8 Coupling with I2, I4, I6

- **I2:** the exactness gate includes the fixed-port-binding check (F5). Label-heavy drawings are exactly what I2's
  label-swap attack targets; every selector is re-verified, and "exact_bound candidates / requested" is reported.
- **I4:** `agent.score` stays the published 0.3·n_labels (decision (a)). If I4 identifies a reader-calibrated w*, the
  stored pools are re-selected with it (no new placements) as a separate, labelled analysis. No weight is tuned here.
- **I6:** rule L1 (labels routing-only, no islands) is supported through `pkey`; I3 agrees with L1 (it removes the
  partition confound of root cause 3 and makes search cost evaluations only). The pool shape stays ANCHOR_POOL for
  every configuration (I6 D7).

### 6.9 Logging

Every label method writes `<id>__<method>__<model|method>.decision.json` (the `LabelDecision` fields plus `pool` = (kind,
seed, score, X, Lw, exact) and `selected`) and `.cands.json`. `labels_suite` writes one JSONL line per circuit with all
selectors (as `I3g_pilot.py`), including roles, `conv_s`, `R_prompt`, and per selector `S`, `sel`, metrics, drawn
labels, rollbacks, `evals_req`, `placements_req`.

### 6.10 File-by-file changes

| File | Change |
|---|---|
| `src/n2s/labels.py` (new) | §6.2-6.3: gates, modes, `struct_roles`, `label_space`, `violations`, `RULES`, `rule_nets`, `make_selector`, `reader_path_metrics` (from `I3g_roles.py`) |
| `src/n2s/search.py` (new) | §6.4-6.6: `CandidateEvaluator` (+ `pkey`), `CandEval`, `PoolShape`, `ComputeBudget`, `E_CAP`, `pool_select`, `pool_value`, greedy / greedy_pa / beam / oracle / greedy_cap / local_search / cong / GreedyDX, `run_selector`, `run_suite`, `saved_label_set` (from `I3g_pilot.py`, `I3_pilot.py`) |
| `src/n2s/agent.py` | `validate_intent` L140-142 → `labels.label_space(c, current_gate())`. Split `_realize_intent` L205-227 into `place_for` + `realize_checked`. `run_agent` label-only path (keep == ("label_nets",)) builds `search.CandidateEvaluator` and calls `search.pool_select(ev, L, ANCHOR_POOL)` (the default (∅, 0) exactly as L306-307). Log raw vs validated `label_nets`, placements, evaluations, drawn labels. Prompt text L36-61 **unchanged** |
| `src/n2s/llm.py` | `N2S_LLM_OFFLINE=1`: raise `CacheMiss` on a miss (L76-88) |
| `src/n2s/recognize.py` | No I3 change (I6 owns it). `labels.struct_roles` reads `diff_pairs` from the frozen recognizer |
| `src/n2s/place.py` | No I3 change (I6 owns `island_split` / L1). I3 relies on "labels reach placement only via `island_split`" (round-2) or not at all (L1), guarded by B1 |
| `scripts/run_bench.py` | New methods: `labels_rule` (`N2S_LABEL_RULE` ∈ R_prompt, R3, R2, R4, R5, R1; default R_prompt), `labels_topo`, `labels_cong`, `labels_greedy`, `labels_greedy_pa`, `labels_beam`, `labels_greedy_cap`, `labels_oracle`, `labels_ls`, `labels_suite`; LLM-budgeted `labels_greedy_kL`, `labels_ls_kL`; hybrid `agent_labels_ls`. Env `N2S_LABEL_MODE` (all / conv_s), `N2S_LABEL_BUDGET` (none / k_prompt / cap). `NO_LLM` (L81) extended; new `LLM_BUDGETED`. Every label method writes `decision.json`. `heuristic_labels` and `rules_bonl` unchanged (legacy rows) |
| `scripts/run_label_suite.py` (new) | Resumable per-circuit suite runner (sets, tiers, workers, seed blocks) |
| `scripts/analyze_v3_labels.py` (new) | `paired_mean_ci`, `boot_mean_ci`, `noninferiority_p`, `tost_mean_p`, `holm`, `seed_block_margin`, `ratio_of_totals_ci`, `break_even_w`; tables per set/tier/backbone/seed block; decision of §7.4 (from `I3g_stats.py`) |
| `tests/round3/test_I3_contract_r3.py` (new, written) | §3.2 |
| `tests/round3/test_I3_label_controls.py`, `test_I3_saved_runs.py`, `test_I3_final_contract.py` | Retired in the implementation PR (deleted or `skip("superseded by test_I3_contract_r3")`) |
| `results/RESULTS_v3.md` | Label-selection section: E1 audit, E2 tables (per tier, backbone, seed block), E4 fronts, E5 sweep, E7 cost, the decision |
| `paper/main.tex` (title L27), `sections/abstract.tex` (L6-8, L12-13), `intro.tex` (L32-34, L40-42), `method.tex`, `setup.tex` (L21-23, L32-33), `results.tex` (L45-88), `conclusion.tex` | Rewritten by outcome (§11) |

### 6.11 Interfaces (summary)

```python
labels.label_space(c, gate=None, mode="all", rails=()) -> list[str]
labels.struct_roles(c, st=None, use_names=True) -> dict[str, str]; labels.violations(nets, roles) -> list[str]
labels.rule_nets(c, rule, gate=None) -> list[str]; labels.RULES[rule].a_priori -> bool
labels.make_selector(name, gate=None, mode="conv_s", budget_rule="none", compute=None, start=None, L=None)
labels.reader_path_metrics(c, drawn_labels, roles=None) -> {"lookups_io", "fb_broken", "has_fb"}
search.CandidateEvaluator(c, st=None, time_limit=10.0)(S, seed) -> CandEval; .pkey(S, seed) -> tuple
search.pool_select(ev, S, shape=ANCHOR_POOL, sym_budget=None) -> (Cand, list[Cand]); search.pool_value(ev, T, shape)
search.ComputeBudget(max_placements, max_evals); search.E_CAP
search.run_selector(c, ev, sel, L=None) -> (LabelDecision, Cand, list[Cand]); search.run_suite(c, selectors) -> dict
agent.place_for(c, st, plan, time_limit, seed) -> (Placement, parts, auto)
agent.realize_checked(c, pl, st, lnets, port_nets, port_cls) -> (Schematic, ladder)
analyze_v3_labels.paired_mean_ci(d, alpha=0.05); noninferiority_p(d, delta); tost_mean_p(d, delta); holm(ps)
analyze_v3_labels.seed_block_margin(sigma_seed, n) -> float; break_even_w(dX, dLw); ratio_of_totals_ci(x, y)
run_bench.NO_LLM, run_bench.LLM_BUDGETED
```

---------------------------------------------------------------------------------------------------------------------

## 7. Pre-registration (fixed by this document on 2026-10-14; copied into I8's OSF pre-registration)

### 7.1 Comparison families and the headline control

**Reference.** ANCHOR = the frozen `agent_labels` with Claude Sonnet 5 (T = 0, one sample), replayed offline from the
response cache, gate as frozen.

**Family P — primary: structural convention space, within ANCHOR's compute envelope.**
- Members: `topo_s` (every line of conv_s), `R3_s` (= R3 ∩ conv_s), `cong_s` (congestion rule in conv_s),
  `greedy_s_cap` (compute-capped greedy in conv_s).
- **Headline control C\*** = the member with the lowest mean frozen `agent.score` of its selected drawing on the
  post-freeze AG-dev S–L run (ties: fewer evaluations, then the order listed). C\* is fixed before any post-freeze
  AG-test, ALIGN, anonymized or NSX run.
- Why the score may select here: inside conv_s no member can lower the score by labelling a signal path, and the label
  weight is I4's published 0.3, not tuned by I3 (review must-fix 7).
- C\* goes to I4 as condition C3 and to I8 as "the strongest I3 control" (H2/H3).

**Family N — a-priori name rules in the method space (Holm over 2):** `R_prompt` (literal agent.py L59: bias, clock,
port names) and `R3` (L41 examples: bias, clock). They answer "is the LLM more than its own prompt?".

**Family B — bounds with more search than ANCHOR (conv_s; descriptive, Holm within the family):** `greedy_s` (seed 0),
`greedy_s_pa` (pool-aware), `beam3_s`, `oracle_s` (S/M, |conv_s| ≤ 7), the GreedyDX front over symbol budgets.

**Family H — LLM + search hybrids (zero new calls; LLM-budgeted):** `llm_ls_s`, `llm_ls_all`.

**Exploratory (no claims, labelled in every table):** unrestricted search (`greedy`, `greedy_all_cap`, `cross_pool`),
R4 (post hoc), R2, label-space v2, LLM-budgeted variants (`greedy_s_kL`, `greedy_k`, `ls_k`), R1 and Rules-BoN+L
(legacy pool).

**Comparisons.**
- Primary: ANCHOR vs C\* on pooled AG S–L (AG-dev 90 + AG-test 90), each circuit's difference averaged over its three
  placement seed blocks.
- Matched-space sensitivity: `llm_s` (= L ∩ conv_s) vs C\*. It separates "the LLM chooses better lines" from "the LLM
  also labels signal and internal nodes".

### 7.2 Metrics

- **Primary:** X, crossings of the selected drawing.
- **Co-primary constraints:** Lw (wire-replacing label symbols, `label_wire_syms`) and V_s (selected drawing has ≥ 1
  wire-replacing label on a net whose structural role is in VIOL_S; per-circuit indicator, reported as a count and a
  rate).
- **Secondary:** bends; `lookups_io` and `fb_broken` (offline reader-path outcomes, optimized by no selector);
  exactness (exact_strict and I2 exact_bound must be 100% for every selector); port visibility; cost (placements,
  evaluations, LLM calls, recorded LLM latency, single-job wall time).
- **Joint:** X + w·Lw for w ∈ {0, 0.25, 0.3, 0.5, 1, 2} (sweep); X + w\*·Lw if I4 identifies w\*; break-even
  w_be = mean(dX) / mean(−dLw) with a bootstrap 95% CI.

### 7.3 Margins (review must-fix 2: an independent source)

- **Source:** ANCHOR's own re-run variability. Round 2 ran `agent_labels` in three seed blocks (A3_dev; R3_abl_s1 and
  R3_abl_s2 with `seed_offset` 1 and 2: disjoint placement seeds and planner sample ids) on the 45-circuit AG-dev
  backbone subset. Per-circuit seed SD of crossings σ_X = **2.548**, of label symbols σ_L = **2.017**
  (`I3g_seedblocks2.out`; guarded by test C3). No control, no comparison and no AG-test data enter it.
- **Rule:** δ = √2·σ/√n, the SD of the difference between two independent re-runs of ANCHOR's benchmark mean over n
  circuits. A no-LLM selector whose benchmark mean lies within this distance of ANCHOR's cannot be told apart from
  re-running ANCHOR with other seeds.
- **Values for the primary analysis (pooled AG S–L, n = 180): δ_X = 0.269 crossings/circuit, δ_L = 0.213 label
  symbols/circuit.** Per 90-circuit set (sensitivity only): 0.380 and 0.301.
- **Replaces** the analysis stage's ±0.5 (chosen after the data; 56–68% of the disputed gap) and the first final
  design's 0.25 (one third of the disputed effect). That 0.25 and 0.269 are close is a coincidence of two sources; the
  pre-registered rule is the seed-block one.
- **Context:** ANCHOR's own as-run benchmark mean on these 45 circuits was 5.09, 5.87 and 4.96 in the three blocks
  (range 0.91 crossings, 18%); its LLM label set was identical in all three blocks on 31/45 circuits only.
- **Power:** on common placements the paired sd(d) per circuit is 1.50 for topo_s − ANCHOR and 1.10 for R3 − ANCHOR
  (AG-test), so SE ≈ 0.11 and 0.08 at n = 180 (averaging three seed blocks per circuit can only lower it). Non-inferiority
  at δ_X = 0.269 has power 0.8 only if the true mean d ≤ 0 (topo_s) or ≤ 0.065 (R3). At the pilot's +0.23–0.42 it will
  not be shown; the decision table (§7.4) handles that case explicitly.

### 7.4 Decision rule for "is the LLM needed?"

d = X(C\*) − X(ANCHOR), e = Lw(C\*) − Lw(ANCHOR), d_s = X(C\*) − X(llm_s); per circuit averaged over the 3 seed blocks;
pooled AG S–L. Superiority uses the two-sided 95% CI; non-inferiority uses the one-sided 5% test (upper bound of the
90% CI). Outcomes are checked in this order; the first that holds applies.

| Outcome | Condition | Meaning |
|---|---|---|
| **N** — LLM not needed | upper 90% bound of d < δ_X **and** upper 90% bound of e < δ_L | the zero-LLM control is non-inferior on crossings without more label symbols, and it never labels a signal or internal node (by construction); ANCHOR's V_s is reported |
| **S** — LLM superior | lower 95% bound of d > 0 **and** lower 95% bound of d_s > 0 **and** lower 90% bound of e > −δ_L | the LLM removes crossings the control cannot, also inside the convention space, at about the same label count |
| **T** — trade-off | lower 95% bound of d > 0, but S fails: the LLM uses materially more label symbols (e's bound) or loses its advantage in the matched space (d_s) | the LLM's crossings are bought with label symbols or with labels on signal/internal nodes; report w_be and V_s |
| **T′** — converse trade | upper 95% bound of d < 0 but N fails on Lw | the control has fewer crossings at more label symbols |
| **I** — inconclusive | none of the above | report the CIs; no claim either way |

Prediction from the pilots (AG-test S–L, round-2 engine): ANCHOR beats C\* by roughly 0.1–0.3 crossings with more
label symbols and more structural violations (§5) → **T** or **I**.

Secondary decision, the default configuration (§11.4): outcome N → C\* becomes the default (zero LLM calls). Outcomes
S, T, T′, I → the LLM stays the default and C\* is reported next to it in every headline table (both run anyway).

### 7.5 Statistics

- Unit: the circuit. Paired differences on common placements; each circuit's difference is the mean over its three
  placement seed blocks; the block-to-block SD of the mean difference is reported.
- Estimates: mean difference with paired-t 95% CI and percentile-bootstrap 95% CI (10,000 resamples, seed 0); if the
  two disagree in sign pattern, the bootstrap governs. Ratio of totals with a bootstrap CI for XL and ALIGN.
- Tests: superiority by two-sided paired t; NI and TOST by one-sided paired t at the margins of §7.3. Holm within each
  family (§7.1) and set; the primary comparison is unadjusted. Superiority and equivalence are reported side by side.
- Not used for inference: signed-rank tests, Hodges–Lehmann, pseudo-medians (degenerate on zero-inflated integer
  differences: 74–76/90 zeros for R2/R4).
- Always reported: zero/better/worse counts, identical label set, identical drawing.
- Strata: every table per tier S/M/L (equal weights); XL, ALIGN, anonymized and backbones descriptive (CI only).

### 7.6 Sets and their roles

| Set | n | Exposure | Role |
|---|---|---|---|
| AG-dev S–L (`ag_main_sl`) | 90 | round-2 development; I3 replays | selection of C\* (Family P) and half of the pooled primary |
| AG-test S–L (`ag_test`) | 90 | held out in round 2; inspected by the I3 pilots | half of the pooled primary; exposure stated |
| **Pooled AG S–L** | **180** | — | **primary decision** |
| AG-dev XL (`ag_main_xl`) | 17 | development | descriptive; ratio of totals; capped and pruned search |
| AG backbone subset (`ag_abl`) | 45 | development | descriptive: label decision per backbone, without caption, without hints, per seed block |
| ALIGN core | 21 (S–L 18) | development | descriptive; inconclusive by design (n, flattened auto-names) |
| AG anonymized, I8 C-anon (no caption, g_free) | 45 | — | name-free regime; `topo_s` with `use_names=False` is the control; descriptive |
| NSX C-raw / C-anon (I8) | ≈ 48 + 8 H | locked after the freeze | replication; CI only (n too small for NI at 0.269) |

Scope: statements of the "LLM needed / not needed" type apply to **named AG netlists** only.

### 7.7 Hindsight controls

- Fixed now, before any post-freeze run: R_prompt, R3, topo_s, the structural role definition (`I3g_roles.py` as of
  2026-10-14), Family P and the C\* rule, δ_X and δ_L, the E_cap formula, the decision table.
- Admitted: the structural roles were written after the review's AG-test and ALIGN counts. They use only pin
  incidences and the frozen recognizer, never the LLM's choices, and are unit-tested on synthetic circuits (A4, A4b).
- R4 and label-space v2 are post hoc. No selector, margin or role rule changes after the post-freeze runs start; any
  deviation is reported as a deviation.

---------------------------------------------------------------------------------------------------------------------

## 8. Experiments

**E0 — Guards before any final run.**
- `test_I3_contract_r3.py` all green on the frozen code (A16, C1, C3 green today).
- Replay check: the suite's `llm` row = a fresh `agent_labels` run (offline cache) on 12 circuits; if the engine is
  unchanged for AG (I1 X8 and no L1), = the saved A3_test drawings 90/90 (first pilot 90/90; this stage's run 88/90 under load average up to 124).
- C1 cache-hit counts for every replayed set (AG-dev 90, XL 17, AG-test 90, three backbones 45 each, nocap/nohint 45).

**E1 — Decision-space audit (computed now; refreshed post-freeze).**
- Per set, tier and backbone: |space|, |conv_s|, |R_prompt|, |R3|, |L|, |L ∩ conv_s|; structural role mix of L and of
  every rule; pin counts; L ⊆ R3, L = R3, L = R_prompt, L = topo_s; selected-drawing identity.
- Leads the paper's label section ("what the LLM actually decides").

**E2 — Matched-pool comparison (primary).**
- Sets §7.6; families §7.1; metrics §7.2; statistics §7.5; decision §7.4.
- Order: AG-dev S–L (3 seed blocks) → freeze C\* → AG-test S–L (3 seed blocks) → pooled decision → XL, ALIGN.
- E2b, zero-cost LLM variants: Sonnet, Haiku, GPT-6-astra, DeepSeek, Sonnet without caption (`C3_abl_nocap`) and
  without hints (`C3_abl_nohint`) replayed on the 45-circuit AG-dev subset next to R_prompt, R3, topo_s and none.
  Tests whether "the LLM's choice" depends on the model and on the description (review must-fix 9).

**E3 — Search effort in both directions.**
- Compute-capped `greedy_s_cap` (headline matched-search row) vs ANCHOR; uncapped `greedy_s`, `greedy_s_pa`, `beam3_s`
  with their cost; `oracle_s` on S/M as the space optimum (gap of ANCHOR, `llm_s` and every member to the oracle).
- Hybrids `llm_ls_s` and `llm_ls_all` vs the same searches started without the LLM.
- Unrestricted `greedy_all_cap` as the exploratory compute-matched row (it cuts signal paths).

**E4 — X–Lw fronts.** GreedyDX in conv_s over B ∈ {0, 1, 2, 4, 6, 8, 12, ∞} traces the no-LLM front; ANCHOR, `llm_s`,
R_prompt, R3, topo_s and each backbone are points. Report the fraction of LLM points on or below the front.

**E5 — Label-weight sweep.** Re-select every stored pool with w ∈ {0, 0.25, 0.3, 0.5, 1, 2} (re-selection only, no
placement) and with I4's w\* if identified. Saved-pool pilot: the ANCHOR − Rules-BoN+L gap moves from −0.87 (w = 0.3)
to +0.27 (w = 2) on AG-test (`I3_weight.out`).

**E6 — Name-free regime (with I8 C-anon).** I8 runs ANCHOR on C-anon (no caption, `g_free`); I3 runs topo_s with
`use_names=False`, cong_s, greedy_s_cap and none on the same circuits. Signal-label evaluation uses the true names
through the rename map. The round-2 `declports` arm (caption kept) is reported only as continuity.

**E7 — Cost.** Per selector and tier: placements, evaluations, LLM calls and recorded latency, wall time measured one
job at a time on an idle slot with the pinned solver environment (like T3_time), on 30 AG-dev circuits.

**E8 — Seed blocks.** Three placement seed blocks (0, 1000, 2000) for every selector in E2 (no new LLM call; ANCHOR's
label set from block 0). Report d per block and the block-to-block SD. Optional with live calls: LLM re-samples for
blocks 1 and 2 on AG-test (180 calls), as R3_abl_s1/s2 did on AG-dev.

**E9 — Validity of the structural roles.** Agreement of name-free roles with named roles on AG-test; confusion with the
name classes (§5.2); a designer spot-check of 40 labelled nets (VCONT, VLATCH, VREF inputs, tails named IB/VB) with
I6's gold annotators if they have time, else stated as a limitation.

**E10 — Readers (owned by I4/I8).** C\* is I4's condition C3 in the VLM battery and the "strongest I3 control" of I8's
H2/H3. If the user picks I8's contrast (B), the human study runs ANCHOR vs C\*.

**E11 — Offline reader-path outcomes.** `lookups_io` and `fb_broken` for every selector in E2 (§7.2).

**Compute (post-freeze, 2 CP-SAT threads per worker).** Measured pilot cost on the loaded server: group A (16 selectors,
one seed block, 90 AG-test circuits) took 10.3 worker-hours (sum of per-circuit wall time) at load average 42–124 on 40
cores.

| Run | Round-2-like engine (worker-hours) | Under I6 rule L1 (worker-hours) |
|---|---|---|
| AG-dev S–L, E2 families, 3 seed blocks | ≈ 22 | ≈ 7 |
| AG-test S–L, same | ≈ 22 | ≈ 7 |
| AG-dev XL (rules, capped and pruned search, 1 block) | ≈ 8 | ≈ 3 |
| E2b backbone / nocap / nohint replays (45, 1 block) | ≈ 3 | ≈ 1 |
| ALIGN core (rules, capped search, 1 block) | ≈ 3 | ≈ 1 |
| E4 fronts (AG-test S–L, conv_s) | ≈ 4 | ≈ 2 |
| E7 single-job cost (30 circuits) | ≈ 4 | ≈ 3 |
| **Total** | **≈ 66** | **≈ 24** |

On 8 workers this is about 9 wall hours (round-2-like engine) or 3 (L1) on a quiet server, 2–3× more under the load
seen during this work (load average 58–124 on 40 cores). Both configurations (ANCHOR and C\*) in the other issues'
headline runs are budgeted by those issues (I5, I8) and share the placements.

---------------------------------------------------------------------------------------------------------------------

## 9. Minimum viable version (fits 11-11 / 11-18)

The MVV contains every must-fix item of the review: structural roles, R_prompt, the compute-capped row, LLM-free
budgets, pool-aware greedy, beam and the S/M oracle in conv_s, the backbone/caption/hint replays, mean-based
statistics, the seed-block margin, three placement seed blocks and the rewritten tests. The first pass of all of these
already ran this week on the round-2 engine (§5); the MVV re-runs them once on the frozen engine.

| Dates | Work | Output |
|---|---|---|
| 10-15 → 10-19 (3 d) | `labels.py` (gates, `struct_roles`, modes, rules, `violations`, reader-path metrics), `search.py` (evaluator with `pkey`, drawn labels, pool, greedy / greedy_pa / beam / oracle / greedy_cap / LS / cong), agent refactor (`place_for` / `realize_checked`, `validate_intent` → `label_space`, label-only path through `search`), `llm.py` offline mode, run_bench methods + `decision.json` + `NO_LLM`/`LLM_BUDGETED`, `analyze_v3_labels.py` | `test_I3_contract_r3.py` green on the round-2 engine (34 tests; C2 12/12) |
| 10-20 → 10-23 (1 d) | Hooks: I8 gate flag (`g_free`), I2 `exact_bound` in the exactness gate, I4 score config, I6 L1 `pkey`; XL pruning; E_cap re-measured one job at a time | merged before the freeze |
| **10-28** | `v3-method-freeze` (I8). E0 guards on the frozen code. If I6's rule L1 is only merged on 11-01 (I6 MVP), every date below moves by 3 days | — |
| 10-28 → 10-30 (compute) | E2 on AG-dev S–L, 3 placement seed blocks; **C\* fixed on 10-30** and added to I8's pre-registration | C\* |
| 10-30 → 11-02 (compute) | E2 on AG-test S–L (3 blocks), E2b replays, XL and ALIGN (capped), E3 hybrids and oracle, E4 conv_s front on AG-test, E5 sweep, E11; E7 single-job cost in a quiet window | RESULTS_v3 label section |
| **11-03** | Decision per §7.4 on pooled AG S–L (11-06 if the freeze is 11-01); default configuration per §11.4 | outcome branch |
| 11-04 → 11-09 (1.5 d) | Paper: title, abstract, intro, setup, results, conclusion per the outcome branch (§11.3) | abstract text 11-09 |
| 11-11 → 11-18 (0.5 d) | E6 with I8's C-anon runs; NSX replication if I8 delivers; final tables, limitations | full paper |

**Deferred to the full version** (after 11-18, or before it only if compute and approvals allow):
- E4 fronts beyond conv_s and on XL; GreedyDX on ALIGN XL;
- E8 LLM re-samples for seed blocks 1 and 2 on AG-test (180 live calls);
- an LLM prompted to choose only within conv_s (90 calls), the real matched-space LLM instead of the projection `llm_s`;
- k-sample LLM (360 calls) and the full-netlist prompt re-test (90 calls);
- E9 designer spot-check of the structural roles;
- label-space v2;
- the reader study (I4) and NSX at a size powered for non-inferiority (I8).

---------------------------------------------------------------------------------------------------------------------

## 10. Baseline fairness under the new rules (checklist for setup.tex)

1. Same admissible set (F1) for the LLM and every control; gate stated per table; the structural convention subset is
   the primary family's space.
2. Same pool shape and score (F2). Legacy rows (Rules-BoN+L as run) are labelled "legacy pool".
3. Common placements within a circuit (F3), three placement seed blocks. Cross-process comparisons (Weave/ELK tables)
   are flagged as non-paired.
4. No LLM information in any no-LLM budget (F4); LLM-budgeted variants are labelled.
5. Same verification (F5), including I2's fixed binding; exactness per selector.
6. Compute matched (F6): the capped search is the headline matched-search row; uncapped search reports its cost; LLM +
   search hybrids give the LLM the same search.
7. A-priori controls (F7): R_prompt, R3, topo_s and the structural family are fixed before any post-freeze run; R4 and
   v2 are post hoc.
8. Drawn labels, not requested labels (F9); violations are structural.
9. Solver environment pinned; cost measured one job at a time; wall times under load are not used for cost claims.
10. The LLM configuration is stated in full: stripped prompt view, prompt naming bias/clock/port nets, T = 0, one
    sample, the backbone, caption present or absent.

---------------------------------------------------------------------------------------------------------------------

## 11. Claims after the fix

### 11.1 Claims that must be withdrawn now

| Where | Claim | Why |
|---|---|---|
| abstract.tex L12-13 | "The LLM's label choices remove 16% more crossings than a name-based label policy at equal budget" | The 16% is created by the control's fan-out ≥ 3 filter and pool shape (§4). Under one space, pool and placements, the LLM's own prompt rules bracket it: R_prompt has fewer crossings than the LLM, R3 slightly more (§5.3) |
| intro.tex L40-42 | "the LLM's choice of label nets lowers crossings … against no-LLM controls including a name-based label policy" | same |
| results.tex L66-69 | "Letting the LLM choose the label nets lowers crossings … beyond both controls … 5.60 to 4.73" | compared with the legacy pool, in separate processes |
| results.tex L76-79 | "the LLM recovers useful roles from structure and the description" | anonymized runs kept the caption; the arms had different decision spaces; d vs no labels +0.51 [−0.07, +1.09]; a gate-line rule is within +0.02 [−0.53, +0.57] |
| results.tex L79-81 | "removing the description from the prompt costs 0.7 crossings (p = 0.03)" | on common placements the no-caption label set equals the captioned one on 30/45 circuits and the difference is +0.58 [−0.07, +1.22], not significant (§5.7); the 0.7 from separate processes is within ANCHOR's own seed-block noise (§5.1) |
| results.tex L83-85 | backbones "stay within 0.4 of Sonnet 5 (n.s.)" as evidence that the backbone does not matter | the backbones make different label decisions: GPT-6-astra and DeepSeek execute R_prompt, Sonnet and Haiku execute R3 (§5.7) |
| main.tex L27 | "LLM Semantic Intent" in the title | the intent is reduced to label selection, and the label selection is one of two prompt-text rules |
| analysis stage (never in the paper) | "equivalent within ±0.5"; "restricted search is equivalent to the rule and to the LLM"; "the LLM adds nothing that search can exploit"; "R4 never labels a signal net"; "signal labels: ANCHOR 12/90, R4 0/90, greedy 68/90" | statistics on pseudo-medians; post-hoc margin; name-based counts (§3.3, §5.2) |
| first final design | "R3 is the pre-registered headline control"; "δ_X = 0.25 from round-2 effects"; "the convention space = bias/clk/other names" | replaced by Family P / C\*, the seed-block margin and the structural space |
| any | "label-net selection is the one intent decision that changes drawing quality" | no I3 evidence |

### 11.2 Claims that hold now (pre-freeze pilots; each is re-measured on the frozen engine before it enters the paper)

1. **What the LLM decides.** On named AG netlists Sonnet's label set equals the prompt's example rule R3 ("bias lines,
   clocks", agent.py L41) on 66/90 AG-test circuits (29/45 of the AG-dev subset; Haiku 37/45), while GPT-6-astra and
   DeepSeek execute the literal prompt rule R_prompt ("bias, clock, port", L59) on 34/45 each. The label decision
   is a choice between the two rules written in the prompt, and the backbone makes that choice.
2. **Inside the structural convention space the LLM adds nothing measurable.** Restricted to bias references, gate-only
   external lines and clock phases, ANCHOR's set equals the structural rule's set on 80/90 AG-test circuits and its
   drawing on 83/90; d = +0.01 [−0.09, +0.11] crossings, equivalent at the pre-registered margin (NI p = 4e-7). On S/M
   the exhaustive oracle of that space beats the rule by only 0.07 crossings.
3. **ANCHOR's remaining advantage is bought outside the convention.** ANCHOR has 0.37 [0.05, 0.68] fewer crossings than
   the best a-priori structural rule on AG-test (+0.42 [+0.06, +0.77] averaged over three placement seed blocks on 44 AG-dev
   circuits), concentrated in tier L, at about two more label symbols per circuit; its drawings carry a wire-replacing
   label on a channel-driven, feedback or signal-input net in 34/90 circuits, the rule's in 2/90.
4. **Crossings alone cannot rank label policies.** The literal prompt rule has 1.09 fewer crossings than ANCHOR at 2.6
   more label symbols, with violating labels in 65/90 drawings; compute-capped unrestricted search and the unrestricted
   LLM + search hybrid also beat ANCHOR only by cutting signal paths (§5.5). Any label claim is reported as X, Lw and
   V_s together, with the w-sweep.
5. **Re-run variability is as large as the effects in question.** ANCHOR's own benchmark mean on 45 AG-dev circuits
   varies by up to 0.91 crossings (18%) across seed blocks (per-circuit SD 2.5); only paired, common-placement
   comparisons over several seed blocks can resolve differences of a few tenths of a crossing.
6. **Description and hints** barely change the label decision (on common placements, Sonnet without the caption keeps its label set on 30/45 AG-dev circuits, crossings +0.58 [−0.07, +1.22]; without structure hints 32/45, +0.29 [−0.31, +0.89]; neither is significant).
7. **The engine claims are unaffected:** exact output under I1/I2's contract and the crossing reductions against Weave
   and ELK; the zero-LLM configuration C\* is reported next to ANCHOR in every headline table.

All seven are scoped to named AG netlists, this prompt and these backbones; ALIGN and anonymized inputs are
inconclusive (§5.8).

### 11.3 Claims by outcome of the post-freeze decision (§7.4)

| Outcome | Allowed wording | Default configuration |
|---|---|---|
| **N** | "On 180 named AG circuits a zero-LLM structural rule is non-inferior to LLM label selection (margin 0.27 crossings/circuit, from ANCHOR's own seed-block variability) without more label symbols and without labels on signal nodes; the LLM is an optional front end." | C\* (zero LLM calls) |
| **S** | "LLM label selection removes X̄ crossings per circuit beyond the best a-priori structural rule (CI …), also within the convention space and at the same label count; the gain is concentrated in tier L/XL." Measured difference only. | LLM |
| **T** (pilot prediction) | "The LLM's crossing advantage over a zero-LLM structural rule (X̄ [CI]) comes from drawing ≈ 2 more nets per circuit as labels, most of them outside the bias/clock convention (V_s …); within the convention the two choose the same nets. Whether that trade helps readers is open (I4)." Plus the identity statistics. | LLM (frozen method), C\* in every table; the abstract claims no LLM benefit |
| **T′** | "A zero-LLM rule has fewer crossings at more label symbols." | LLM, C\* in every table |
| **I** | CIs and identity statistics only. | LLM, C\* in every table |

Scope statement (every branch): one prompt that names the convention, the stripped netlist view without models or sizes,
one sample at T = 0, no visual feedback, the stated backbone; named AG netlists. A re-test with I1's full netlist view
or an LLM told to stay in the convention space needs new calls and the user's approval.

### 11.4 Title and abstract (decided on 11-03 with the outcome; coordinate with I5)

- **N / T / T′ / I:** the method's contribution is not "LLM-guided labelling". Title e.g. "ANCHOR: Verified,
  Convention-Aware Analog Schematic Generation from SPICE Netlists". The abstract reports the label finding as an
  analysis ("what an LLM contributes when drawing schematics": the prompt's convention, executed differently by
  different backbones).
- **S:** keep a narrowed "LLM-assisted net labeling" with the measured difference and the backbone caveat.

### 11.5 Claims that must not be made in any branch

- That the LLM's labels improve comprehension or readability (no reader evidence; I4).
- That the LLM "recovers roles from structure" or helps on name-free netlists (caption present, unmatched spaces; E6).
- That the label decision is backbone-independent, or description-dependent beyond what §5.7 shows.
- Equivalence from signed-rank tests, Hodges–Lehmann intervals, pseudo-medians or a ±0.5 margin.
- Any comparison of label policies on crossings alone, or any "signal-label" count based on net names.
- That search or the oracle "cannot be beaten" outside the convention space, or any statement about ALIGN, XL or
  anonymized inputs beyond descriptive CIs.
- Generalization to PDK or industrial naming (I8's NSX decides).

---------------------------------------------------------------------------------------------------------------------

## 12. Risks

| Risk | Effect | Mitigation |
|---|---|---|
| The expected outcome is T or I | "LLM-guided labelling" is not a contribution; title and abstract change (interacts with I5) | Pre-written branches (§11.3–11.4); both configurations run anyway, so no regeneration |
| The structural roles are the authors' definition; designers may label VCONT, VLATCH or VREF lines | "convention space" disputed | Definition from pin incidences only, fixed now, unit-tested; name-based spaces reported next to it; E9 spot-check; the violation count is an outcome, never a selection input |
| Name-free roles misread single-ended diode loads as bias references (no `sig_in` without a pair) | anonymized results biased toward labelling those nodes | E9 agreement of name-free vs named roles; anonymized results descriptive |
| The seed-block margin depends on n and includes LLM re-sampling noise | reviewer may call it lenient or strict | Rule stated (§7.3); per-set values reported; σ from ANCHOR only, guarded by C3; power stated |
| I6 rule L1 changes the engine | every pilot number moves; the ANCHOR − rule gap may change sign | One coordinated post-freeze run; `pkey` supports both engines; I3 agrees with L1 |
| Freeze slips (10-28 vs I6's 11-01) | compute window shrinks to 11-01 → 11-06 | Priority order: AG-dev (C\*) → AG-test → XL/ALIGN → fronts; L1 cuts compute about 3× |
| Prompt bytes change in the I6/I7 merges | every replay is stale | GUARD C1; offline mode raises instead of calling; fallback of ≈ 275 calls needs approval |
| Server load (load average 42–143 on 40 cores during this work; swap full) | wall caps break determinism; slow runs | One evaluator per circuit keeps pairs exact; cost measured one job at a time; replica rate reported |
| Underpowered NI (power 0.8 needs a true gap ≤ 0 for topo_s, ≤ 0.065 for R3) | outcome I or T rather than N | Stated up front; decision table has T and I; pooled n = 180 |
| Label-heavy drawings fail I2's binding check more often | selection shifts after I2 | Same exactness gate for every selector; exact_bound rates per selector |
| The capped search is starved on L (E_cap = 8) | the matched-search row looks weak by construction | Uncapped searches and the oracle reported as bounds; the cap formula is ANCHOR's own cost |
| Backbone and nocap/nohint replays use round-2 saved responses | not re-runnable after a prompt change | Descriptive section; replayed only while C1-type checks hold for those keys |

---------------------------------------------------------------------------------------------------------------------

## 13. Effort estimate

| Item | Person-days |
|---|---|
| `labels.py` incl. `struct_roles` and reader-path metrics (from `I3g_roles.py`) | 1.0 |
| `search.py` (from `I3g_pilot.py`), agent refactor, `llm.py` offline mode | 1.5 |
| run_bench methods, `decision.json`, caps, XL pruning, `run_label_suite.py` | 1.0 |
| `analyze_v3_labels.py` (statistics, decision table, fronts, sweep, cost) | 1.0 |
| Integration with the I2/I4/I6/I8 freezes; E0 guards | 0.5 |
| Post-freeze runs: babysitting, replica checks, single-job cost | 1.0 |
| RESULTS_v3 label section and paper rewrite (title, abstract, intro, setup, results, conclusion) | 1.5 |
| Buffer | 0.5 |
| **Total** | **8.0 person-days**, plus ≈ 66 worker-hours of compute on a round-2-like engine (≈ 24 under L1) for the post-freeze pass; the pre-freeze pass (this week's pilots, ≈ 25 worker-hours) is done |

---------------------------------------------------------------------------------------------------------------------

## 14. Dependencies

| Issue | What I3 needs / gives |
|---|---|
| **I1** | IR and output contract; parameter text changes geometry, so X and Lw move. AG renders unchanged under I1 X8, so the AG replays stay valid; ALIGN/LTspice label-control runs repeat under I1's `dl` view |
| **I2** | Fixed-port-binding check inside the exactness gate (F5); label-heavy drawings re-verified. Port tags may change drawings; final runs after the freeze |
| **I4** | Frozen published score (decision (a)); w\* if identified (E5, joint metric); C\* is condition C3 of the VLM battery; the human-study contrast (D2) |
| **I5** | The label factor of the attribution grid uses C\* and R_prompt at matched budget. The novelty claim must not rest on LLM label selection unless outcome S |
| **I6** | Rule L1 (labels routing-only) and the pool shape (D6, D7): I3 agrees with L1; `pkey` supports both engines. Frozen legacy hints keep the prompt bytes. The conflict-resolved recognizer feeds `struct_roles` (diff pairs) |
| **I7** | Frozen `topology_view` (prompt bytes); renderer freeze affects X and Lw |
| **I8** | Label gate `g_free` (decision 4); method freeze 10-28; C-anon/C-raw one-shot runs include C\*, topo_s and none; NSX replication; the OSF pre-registration carries §7 |

---------------------------------------------------------------------------------------------------------------------

## 15. Decisions that need the user

1. **Controls and family.** Accept Family P (structural convention space, compute-matched) as primary, with C\* chosen
   on post-freeze AG-dev S–L by the frozen score; R_prompt (literal prompt) and R3 as the a-priori name rules; R4 post
   hoc; unrestricted search exploratory (§7.1).
2. **Margins.** Accept δ_X = 0.269 crossings and δ_L = 0.213 label symbols per circuit (pooled n = 180), from ANCHOR's
   own seed blocks (§7.3), knowing that NI is unlikely to be shown and that the pilots predict T or I.
3. **Structural roles.** Accept `struct_roles` (§6.3) as the definition of the convention space and of a violation,
   including its one name-based exception (named clock phases) and its known name-free limitation.
4. **Default configuration.** C\* becomes the default only under outcome N (recommended), or make C\* the default
   regardless (a zero-LLM method with the LLM as an option).
5. **Title and abstract direction** by 11-03: drop "LLM" from the contribution (N, T, T′, I) or keep a narrowed LLM claim
   (S). Coordinate with I5.
6. **Engine rules shared with I6 and I8:** rule L1 (I3 recommends adopting it) and the freeze date (10-28 vs 11-01);
   label gate `g_free` vs `g_name` (with I8 decision 4).
7. **Live LLM budget** (none needed if C1 holds and the options are declined): (a) fallback re-run of ≈ 275 planner
   calls if prompt bytes change; (b) optional: LLM re-samples for seed blocks on AG-test (180 calls), an LLM prompted to
   stay in conv_s (90), k-sample LLM (360), full-netlist prompt (90).
8. **Backbones and caption paragraph** (results.tex L76-88): report the replays of §5.7 as findings, or drop the
   paragraph.
9. **Compute slot:** ≈ 66 worker-hours (≈ 24 under L1) after the freeze on pw-server, shared with I5/I7/I8, plus a quiet
   window for single-job cost measurement.

---------------------------------------------------------------------------------------------------------------------

## Appendix A. Server artefacts (`/media/lenovo/data2/netlist2schematic/r3/I3/`)

| File | Content |
|---|---|
| `I3g_roles.py` | Structural roles, convention space, violations, reader-path metrics (prototype of `labels.struct_roles`) |
| `I3g_roles_unit.py`, `I3g_roles_check.py` → `I3g_roles_check.out` | Unit check on synthetic circuits; role census of AG-test and ALIGN; structural recount of every earlier pilot selector |
| `I3g_pilot.py`, `launch_g.sh`, `launch_g_rev.sh` → `I3g_{A,B,abl,X}.jsonl` and `I3g_{A,abl}_rev.jsonl` (second process from the other end; deduplicated by circuit) (+ `.log`) | This stage's matched-pool pilot: group A (AG-test S–L 90/90: conv_s family, R_prompt, R3, bounds, hybrid), group B (unrestricted capped search and hybrid; 79/90), group abl (AG-dev subset 45/45: backbones, nocap, nohint, 3 seed blocks), group X (AG-dev XL matched space; 14/17). B and X were stopped early to relieve the server |
| `I3g_doc_tables.py` → `I3g_doc_tables.out` | The tables of §5.3–§5.7 (Holm within the families of §7.1) |
| `I3g_replica.py` → `I3g_replica.out` | Replay of ANCHOR vs saved A3_test drawings (88/90) and vs the first pilot |
| `I3g_misc2.py` → `I3g_misc2.out` | ag2348 score-gaming example; in-named channel-driven nets |
| `I3g_stats.py` → `I3g_stats.out` | Mean-based statistics of the I3g pilots (95% CIs, Holm, NI/TOST at δ_X, V_s, reader-path outcomes, seed blocks) |
| `I3g_stats_old.py` → `I3g_stats_old.out` | Same statistics for the earlier pilots (first main/conv pilots, ALIGN, anonymized, AG-dev S–L/XL replays) |
| `I3g_seedblocks.py`, `I3g_seedblocks2.py` → `.out` | ANCHOR and Rules-BoN seed-block variability from round-2 runs (margin source) |
| `I3g_teval.py` → `I3g_teval.out` | Median evaluation and placement times per tier (E_cap) |
| `I3g_misc.py` → `I3g_misc.out` | Run composition of E3_anon*, C3_abl_*; mean selection scores per selector |
| `I3g_runs.py` | Inventory of seed-block, no-caption and backbone runs |
| `test_I3_contract_r3.py`, `I3g_pytest.sh` → `I3g_pytest.out` | This contract on HEAD: 31 failed, 3 passed |
| `I3f_*` | First final design: mean-based re-analysis, AG-dev S–L/XL and backbone replays (`I3f_replay*.jsonl`, `I3f_bb.out`), cost (`I3f_cost.out`), prompt-hash validity (`I3f_probe2.out`), B2 premise |
| `I3_*` | Analysis stage: label-space audit, first pilots (`I3_pilot_*.jsonl`), weight sweep, nondeterminism |
| `I3_rev_*`, `I3_review_*` | Reviewers' re-checks (reproduced in §3.3) |
