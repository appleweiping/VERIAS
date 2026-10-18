# Experiment history: LLM vs no-LLM in ANCHOR (rounds 1 → R3b)

Author: round-4 "understand" subagent (Opus 5.5), 2026-10-18. Read-only analysis; no code or result file was modified,
no API call or search was run. All numbers are copied from the cited files; derived numbers (sums, X+Lw, sign tests)
are marked "derived".

## 0. Sources read

| File | What it contains |
|---|---|
| `results/RESULTS.md`, `results/PAPER_STATS.txt` | Round 1 (agent_vis = plan + 2 visual critiques, Sonnet 5) tables 1–9, label analysis |
| `results/RESULTS_v2.md` (T1–T11) | Round 2 (FINAL = `agent_labels`), matched-budget controls, VLM, anonymized, ablations, backbones, repeats |
| `refine-logs/SELECTION.md`, `SELECTION_RESULT.txt` | Round-2 pre-registered choice of the final LLM configuration |
| `refine-logs/round3/METHOD_V3.md` (§1 E1–E24, §2.5–2.7, §3, §5, §9, §10) | Round-3 probe evidence and the LLM-role redesign |
| `refine-logs/round3/method_proposals/A.md`, `I3_design.md` | Probe evidence on LLM label priors / hints / τ |
| `refine-logs/ROUND3_DECISIONS.md` | U2 (no human study), U3 ("LLM must stay and give the best results") |
| `refine-logs/round3/M3_ITER0.md`, `M3_dev_log.md` | Probe engine + F5 gate; iteration 0 never completed ("running") |
| `results/round3_align_deepseek/{REVIEWED_RESULTS,REPORT,RUN,invalid_v1_notice}.md`, `comparison.csv`, `rule_default.csv`, `latency.csv` | Frozen R3 ALIGN/DeepSeek pilot (5 arms) |
| `results/round3_equal_candidates/README.md` | Post-hoc equal-candidate-count supplement |
| `results/round3_search_fix/README.md`, `round3_options_fix/README.md` + `filter_replay/comparison.csv` | Two post-freeze defect repairs and their replays |
| `results/round3_symmetry/README.md`, `round3_model_mode_smoke/README.md`, `PROJECT_STATUS.md` | Stale-plan replays, smoke, production-closure 3-case check |
| `results/round3b_final/{README,PREREGISTRATION,REVIEWED_RESULTS,PROTOCOL_REPAIRS}.md`, `formal_v4/paired_deltas.csv`, `formal_v4/plans/*.json`, `CONSUMPTION_AUDIT_v4.json`, `dev_comparison.csv`, `INTERRUPTED_v{2,3}.json` | Final R3b fair-budget comparison |
| `results/round3b_readability/README.md` + `reader_tasks/questions.md`, `results/round3b_mirror/README.md` | DEV4 readability diagnostics, mirror repair (no LLM comparison) |
| `data/raw/align_gold/README.md` | What "ground truth" ALIGN actually offers |
| Code: `probe/m3/{agent,unique_search,search,drawing,hierarchy}.py`, `src/n2s/{search,selection_quality,agent,metrics}.py`, `scripts/run_bench.py` | How the LLM output is actually consumed and scored |

## 1. Timeline: what job the LLM had in each round

| Round | LLM job (code) | Selection objective | Control(s) |
|---|---|---|---|
| R1 (early Oct) | Full "intent" (rails, ports, label nets, blocks, rows/cols, symmetry pairs, axis devices) + 2 visual-critique rounds (`agent_vis`, 3 calls) | published `score` (`src/n2s/agent.py:181-188`): X + 0.2B + 0.001WL + 10(1−conv) + 5·hard + **0.3·n_labels** + area term | Rules (1 cand.), Rules-BoN (4 seeds) |
| R2 (frozen `freeze-v2`) | Five configurations; FINAL = `agent_labels`: **only `label_nets`** from the LLM, rule placement, 3 plan seeds + rules default (`scripts/run_bench.py:128-148`, `src/n2s/agent.py:261-338`) | same published score (label = 0.3 crossing; convention term scored against the project's own recognizer) | Rules, Rules-BoN, Rules-BoN+L (half the pool uses name heuristic labels: fan-out ≥ 3 and name class in/bias/clk, `run_bench.py:84-92`) |
| R3 probes (10-13/14) | Re-analysis of cached R2 answers; method proposals A/B/C | J = X + Lw | ZS (source/port BFS order), random, topo_s, greedy label searches |
| R3 pilot (10-15, frozen) | `PLAN_V3`: group precomputed I6 stages into blocks, primary + ≤2 alternative arrangements (order, top/bottom band, mirror, satellite), signal in/out, soft-pair verdicts (`probe/m3/agent.py:29-42`). Function words / port roles diagnostic only | lexicographic (K, S), K = J + 5·hard, S = K + 0.2B + 0.001WL + 1e-6·area (`probe/m3/drawing.py:108-140`), semantic tie-break | Z-twinE, C_proxy, C_beam, C_level (8 arr / 12 move / 8 label caps) |
| R3b (10-16, `formal_v4`) | Same PLAN_V3 with corrected L/R attachment contract; DeepSeek-flash, thinking high, 16384 tokens | (K, S) + pre-registered bounded-visibility filter (`src/n2s/selection_quality.py:12-38`) | one independent "strong no-model control" with identical refill grammar; 24 unique routed outcomes per arm |

## 2. Master table of every LLM-vs-control comparison found

Notation: X crossings, Lw wire-replacing label symbols, J = X + Lw, B bends, W/T/L = LLM wins/ties/losses
(lower is better for X/J/B). "derived" = computed here from the table values.

### 2.1 Round 1 (`results/RESULTS.md`, `PAPER_STATS.txt`; LLM = Sonnet 5 `agent_vis`)

| # | Setting | N | Metric | LLM | Control | Result |
|---|---|---|---|---|---|---|
| 1.1 | AG all tiers, paired exact | 107 | X | 10.98 | Rules-BoN 11.15 | 40/27, p=0.36 (n.s.) |
| 1.2 | same | 107 | B | 59.66 | 62.01 | 53/27, p=0.027 |
| 1.3 | same | 107 | area/dev | 33,612 | 28,806 | LLM worse 27/57, p=6.5e-6 |
| 1.4 | same | 107 | X + labels | — | — | LLM worse by +3.47 (better/worse 11/66, p=3.2e-9) (PAPER_STATS:113) |
| 1.5 | same, subset where LLM labels ≤ BoN | 56 | X | 12.55 | 11.73 | LLM worse 9/19, p=0.13 (PAPER_STATS:114) |
| 1.6 | ALIGN | 33 | X | 3.2 | Rules-BoN 6.4 | 12/2, p=0.0057 |
| 1.7 | ALIGN | 33 | X + labels | — | — | LLM worse by +2.58 (3/13, p=0.030) (PAPER_STATS:121) |
| 1.8 | LTspice (human refs) | 52 | X / ref-agree | 0.19 / 0.593 | 0.40 / 0.597 | 7/1 p=0.11 / 18/17 p=0.88 |
| 1.9 | Ablations (AG S/M/L) | 45 | X | full 6.09 | −critic 6.36, −visual 6.24, **−structure hints 5.38**, **−rail roles 5.53**, −blocks 6.07; Rules-BoN 6.49 | removing LLM hints *improves* X (nohint −0.71, p=0.08) |
| 1.10 | Anonymized nets | 45 | X | 8.29 | Rules-BoN 6.22 | **LLM worse** 3/21, p=0.00029 |
| 1.11 | VLM read-back F1 | 60 | F1 | 0.439 / 0.610 | 0.437 / 0.604 | claude p=0.96, gpt p=0.72 |
| 1.12 | VLM pairwise pref. vs Rules-BoN | 90 | win rate | 49.7% (gpt, 26/26 decisive), 53.6% (grok, 19/11) | — | no preference |
| 1.13 | Round-0 of agent_vis: plan vs rules default (A.md:84) | 90 / 90 | sel score | — | — | rules default beat LLM plan on 56/90 AG-dev, 63/90 AG-test |

### 2.2 Round 2 (`results/RESULTS_v2.md`; FINAL = `agent_labels`, Sonnet 5)

Selection (SELECTION_RESULT.txt, AG-dev S–L n=90, own published score): agent_labels 22.48, agent_roles 23.79,
agent_vis 23.98, agent_seeds 25.36, agent_plan 25.54 (Rules-BoN 23.88 per T2). The rule picks the configuration that
most cheaply converts crossings into 0.3-weighted labels.

T2 (paired, Holm). X+Lw is derived from the table's X and Lw columns:

| # | Set | N | ANCHOR X / Lw / X+Lw | Rules-BoN X / Lw / X+Lw | Rules-BoN+L X / Lw / X+Lw | X test (ANCHOR vs BoN) | X+Lw verdict (derived) |
|---|---|---|---|---|---|---|---|
| 2.1 | AG-dev S–L | 90 | 5.19 / 3.58 / **8.77** | 6.44 / 0.44 / **6.89** | 6.23 / 2.10 / 8.33 | 37/8, p_holm=0.0011 | LLM worse by 1.88 |
| 2.2 | AG-dev XL | 17 | 35.65 / 9.82 / 45.47 | 45.47 / 0.18 / 45.65 | 44.24 / 3.12 / 47.35 | 11/4, p_holm=0.068 | tie |
| 2.3 | ALIGN core | 21 | 5.33 / 11.00 / **16.33** | 8.52 / 4.05 / **12.57** | 7.38 / 6.38 / 13.76 | 9/1, p_holm=0.078; vs BoN+L all p_holm=1 | LLM worse by 3.76 |
| 2.4 | AG held-out | 90 | 4.73 / 4.14 / **8.88** | 5.62 / 0.54 / **6.17** | 5.60 / 1.58 / 7.18 | 34/8, p_holm=0.0013 | LLM worse by 2.71 |
| 2.5 | LTspice | 52 | 0.23 / 0.87 / 1.10 | 0.35 / 0.00 / 0.35 | 0.35 / 0.00 / 0.35 | 5/1, p_holm=0.49 | LLM worse by 0.75 (human 1.06) |

Other R2 rows:

| # | Setting | N | Metric | LLM | Control | Result |
|---|---|---|---|---|---|---|
| 2.6 | Other LLM variants vs BoN, ALIGN core | 21 | X | plan 5.81, critique 4.76, full intent 5.05, roles 4.86 | 8.52 | X lower, but Lw 14.6–15.8 vs 4.05 → X+Lw 19.5–20.8 vs 12.57 (derived) |
| 2.7 | T4 VLM read-back ALIGN | 18 | conn. F1 | 0.274 (claude) / 0.368 (gpt) | BoN 0.259 / **0.442** | p=0.3 / p=0.064 (BoN better) |
| 2.8 | T4 VLM read-back AG-test | 60 | conn. F1 | 0.390 / 0.533 | 0.368 / 0.540 | p=0.18 / p=0.85 |
| 2.9 | T4 pairwise, ALIGN, vs rules_bon | 21 / 19 | win rate | gpt 57.1% (6/12/3, p=0.51); grok 52.6% (4/12/3, p=1) | — | n.s. |
| 2.10 | T4 pairwise, ALIGN, vs rules_bonl | 21 / 20 | win rate | gpt 59.5% (7/11/3, p=0.34); grok 55.0% (3/16/1) | — | n.s. |
| 2.11 | T4 pairwise, AG-test, vs rules_bon | 90 / 85 | win rate | gpt 55.3% (20/60/10, p=0.099); grok 50.3% (10/65/10) | — | n.s.; 2/3 ties |
| 2.12 | T4 pairwise, AG-test, vs rules_bonl | 90 / 85 | win rate | gpt 53.6% (18/61/11); grok 50.6% (9/67/9) | — | n.s. |
| 2.13 | T4 pairwise LTspice: human vs agent_labels | 52 / 50 | human win rate | — | — | human preferred 88.5% (gpt, 41/10/1), 61.0% (grok) |
| 2.14 | T5 anonymized AG-dev, default label rule | 45 | X | 7.84 | Rules-BoN 7.60 | **LLM worse** 0/7, p_holm=0.031 (LLM labels dropped: generated names; selected "plan0" on 45/45) |
| 2.15 | T5 anonymized AG-dev, declared-port labels | 45 | X / X+Lw | 6.33 / 8.46 (derived) | 7.60 / 7.60 | X 14/4 p_holm=0.031; X+Lw LLM worse |
| 2.16 | T5 anonymized AG-test, default / declared | 45 | X (X+Lw) | 6.67 / 6.16 (8.05) | 6.80 (6.80) | default 2/3 n.s.; declared X 14/4 p_holm=0.031, X+Lw worse |
| 2.17 | T7 LTspice reference agreement | 52 | ref_agree (pairwise order vs human, chance 0.5) | 0.595 | BoN 0.603 | 6/3, p=0.2 (no gain) |
| 2.18 | T8 ablations of LLM inputs | 45 | ΔX vs full | −caption (nocap) +0.67 (1/7, p=0.031); −hints +0.38 (p=0.38) | — | caption (a textual description = name/function leak) is the only input with a measurable effect |
| 2.19 | T9 backbones | 45 | X / Lw | Sonnet 5.09/3.71; GPT-6 4.89/6.73; Haiku 5.49/3.71; DeepSeek 4.82/6.58 | — | backbone-insensitive X; "LLM intent selected" only 64–71% (rules default wins the rest) |
| 2.20 | T10 repeats (3 seed blocks) | 45 / 21 | ΔX vs BoN | −1.67, −0.71, −1.76 / −3.19, −4.24, −4.62 | — | X only; Lw not shown (same label trade) |

### 2.3 Round-3 probes on the round-2 engine (METHOD_V3 §1, A.md, I3_design.md)

| # | Fact | N | Result |
|---|---|---|---|
| 3.1 | E1: under J every R2 LLM row is the worst engine row | AG-dev 90, AG-test 90, ALIGN 33, LT 52 | agent_labels J 8.77 vs BoN 6.89; 8.88 vs 6.17; 10.61 vs 8.12; 1.10 vs 0.35 (human 1.06) |
| 3.2 | E2: LLM label nets carry no information | AG-dev | single LLM labels lower J on 10.2% of LLM nets vs 11.4% of other nets; LLM set as-is costs +3.63 [+2.53,+4.75] J |
| 3.3 | I3: LLM label set = a prompt rule | AG-test 90; AG-dev 45 | Sonnet = R3 rule on 66/90; GPT-6/DeepSeek = literal prompt rule on 34/45; inside convention space LLM = zero-LLM `topo_s` on 80/90 (same drawing 83/90); ANCHOR's 0.37 X gain is bought with +1.9 label symbols on signal/feedback nets |
| 3.4 | I3: zero-LLM capped greedy vs ANCHOR at equal Lw | AG-test | greedy better by −0.53 [−1.00, −0.07] X |
| 3.5 | E3: LLM geometric hints as soft CP-SAT terms | AG M/L | pairs +2.13 J; sketch +2.33 J; soft plan X +13.0 (harmful) |
| 3.6 | E4: LLM-added pairs | AG-dev M | 5.2 per circuit vs recognizer 2.47 (the damage source) |
| 3.7 | E8 / A.md: designer agreement τ on LTspice human drawings | 54 / 46 | LLM I/O sides vs no hint τ +0.115 [+0.057,+0.177] (26/6); realized τ_x LLM 0.586 vs ZS 0.352 but vs level-order rule ZL 0.671 (LLM−ZL −0.085, n.s.); τ_mean LLM−ZS +0.012 n.s. |
| 3.8 | E9: LLM arrangement as pool diversity | AG M/L 25, 1 seed | min(ZS,LLM)−ZS −1.36; vs a random 2nd candidate −0.79 [−1.81, +0.00] |
| 3.9 | E10: one LLM arrangement vs ZS | AG M/L | X +0.88 n.s., B +4.6 [+0.68,+8.72] (worse) |
| 3.10 | Critic (R1/R2) | — | +0.77 X, 22% of rounds accepted (removed) |

Pre-registered odds written before the R3 runs (METHOD_V3 §0.8, §10.1): P(LLM passes the J route) ≈ 15–25%,
expected effect 0 to −0.4 J; "a null result is the more likely outcome". The planned C-set decision runs (AG-fresh-C,
NSX-dev-C, τ/MP panels) were never executed: `M3_ITER0.md` §4 stops at "(running; see below)".

### 2.4 R3 ALIGN/DeepSeek pilot (`results/round3_align_deepseek`, frozen engine b81aebde…; `deepseek-chat` alias)

| # | Setting | N | Metric | LLM | Control | Result |
|---|---|---|---|---|---|---|
| 4.1 | Primary, seed 0, jointly verified | 11 | mean J | **3.182 (worst of 5 arms)** | twinE 2.909; C_proxy 2.545; C_beam 2.818; C_level 3.000 | vs twinE 1/8/2 (ΔJ +0.273); vs proxy 0/7/4 (+0.545); vs beam 1/8/2; vs level 1/8/2 |
| 4.2 | Same | 11 | mean B | 31.27 | 30.55 / 31.36 / 31.73 / 31.00 | ≈ |
| 4.3 | 12th circuit (SC filter) | 1 | verified | fail (all arms) | fail | verifier OPTION-card defect, not LLM |
| 4.4 | DEV4 repeat seed 100 | 4 | J | 0, 2, 2, 3 | twinE 0, 2, 1, 5 | 1/2/1 |
| 4.5 | Equal-candidate supplement (post hoc) | 8 pairs | mean J | 2.000 | twinE 2.125 | 1/6/1; B 28.6 vs 27.1, WL 8009 vs 7464 (LLM worse) |
| 4.6 | Comparator, search-fix replay | 1 | J | 7 → 4 | twin 4 | tie after repair |
| 4.7 | SC filter, options-fix replay | 1 | J | 21 | twinE 21, proxy 20, beam 26, level 26 | tie with twin; proxy best |
| 4.8 | Latency-allowance control (extra 1–9 moves) | 3×2 | ΔJ (LLM − extra control) | 0, 0, +1, 0, 0, +1 | — | LLM never better |
| 4.9 | Rule default (one generation) | 12 | verified | 7/12 | — | search, not LLM, provides verification/J gains |
| 4.10 | Consumption | 12 | LLM-source unique evaluated / selected LLM ancestry | 0 on 4/12 circuits; ≤ 1 on 9/12; LLM ancestry selected **1/12** (VGA) | — | 3–5 duplicate refills per circuit |
| 4.11 | Symmetry replay (stale plans) | 2 | J | telescopic 0, comparator 5 | twin 0, 5 | ties |
| 4.12 | Production closure (current source, fresh flash plans) | 3 | J | 5T 0, telescopic 0, comparator 5 | 0, 0, 5 | ties; comparator selects llm0 vs twin beam |
| 4.13 | Explicit thinking-mode smoke | 1 | J | 5T 0 (selected zsrc) | — | no LLM geometry survives dedup |

### 2.5 R3b final (`results/round3b_final/formal_v4`, commit 825cbc2, deepseek-flash thinking/high/16384)

| # | Setting | N | Metric | LLM | Strong control | Result |
|---|---|---|---|---|---|---|
| 5.1 | Dev capacity diagnostic, DEV4 s0 (`dev_comparison.csv`) | 4 | J | 0, 2, 1, 3 | 0, 1, 2, 3 | 1/2/1 (biased OTA plan invalid) |
| 5.2 | **Primary, 12 circuits × 2 layout seeds, N=24 unique each** | 24 pairs (12 circuits, 10 valid responses) | mean J | **4.833** | **4.958** | **4/19/1**, ΔJ −0.125 (−2.5%); sign test 4 vs 1 two-sided p = 0.375 (derived) |
| 5.3 | Same | 24 | X / Lw | 2.667 / 2.167 | 2.750 / 2.208 | −0.083 / −0.042 |
| 5.4 | Same | 24 | B (raw / display) | 34.79 / 34.42 | 33.13 / 32.50 | **LLM worse +1.67 / +1.92** |
| 5.5 | Same | 24 | WL / area | 7,892 / 1.160 M | 8,208 / 1.213 M | LLM −315 / −52k |
| 5.6 | Same | 24 | search wall (excl. API) | 94.04 s | 94.42 s | equal; API adds 779 s / 12 = 65 s per circuit (derived) |
| 5.7 | DEV4 subset / acceptance-8 subset | 8 / 16 pairs | W/T/L | 1/6/1 | — | 3/13/0 |
| 5.8 | Latency supplement (control N=48) | 6 jobs | J | 5T 0/0, linear 1/2, ring 1/2 | extra control 0/0, 1/0, 0/1 | 3 of 4 completed: extra no-model search ≤ LLM; 2 strictly better (5T jobs exhausted at 44) |
| 5.9 | Rule default (N=1) | 12 | mean J s0 (derived) | — | rule 8.17; strong s0 5.00; LLM s0 4.75 | search −3.17 J; LLM additional −0.25 at s0 |
| 5.10 | Consumption audit | 24 rows | — | 23 valid proposals → 92 model attempts → 54 unique, 30 geometry duplicates, 8 input duplicates; 8/24 selected lineages from model; direction model-derived 14/24; tie-break changed drawing 2/24; **pair_verdicts empty in all plans (no soft candidates were offered)** | control: 0 model use | all 4 wins are on model-lineage rows; the 1 loss (linear s100) roots in `common2` |

Readability / mirror / text-refinement directories (`round3b_readability`, `round3b_mirror`,
`round3b_text_refinement`) contain **no** LLM-vs-control comparison: they are rendering-defect repairs on control
outputs; `reader_tasks/` contains 9 questions for a mentor but **no participant data**.

## 3. Stated interpretations (paraphrased from the files)

- R1/R2 paper framing: ANCHOR lowers crossings vs Rules-BoN and prior tools; the LLM "decides which nets become labels"
  (CLAUDE.md idea line; `SELECTION.md` FINAL = agent_labels).
- METHOD_V3 E1: "Under J, every round-2 LLM row is the worst engine row … the round-2 LLM design is wrong under U3";
  E2: "the LLM never picks labels"; the LLM is redesigned as a semantic arrangement proposer ("the LLM proposes, the
  verified search disposes"); odds of an LLM win stated as 15–25%.
- ROUND3_DECISIONS U3 (user): the LLM must stay and must give the best results; the architect's fallback E1
  (method = zero-LLM search, report a null LLM result) was the recommended option if the LLM failed.
- R3 pilot REVIEWED_RESULTS: no consistent DeepSeek advantage; "does not support a general claim that LLMs cannot
  help" because of the candidate-filter defect.
- Equal-candidate and search-fix READMEs: "does not establish a general LLM benefit"; "the repaired LLM arm ties the
  control".
- R3b REVIEWED_RESULTS: "small improvement in the declared geometric score, with mixed secondary costs … a limited,
  case-dependent benefit"; latency supplement "shows that extra deterministic search can recover or exceed some model
  gains"; no comprehension or generalization claim. PROJECT_STATUS repeats "modest, case-dependent geometric benefit".

My reading: every *controlled* comparison since round 1 is a null or a label-for-crossing trade. The only positive
LLM signals are (i) R1/R2 crossing reductions that reverse under X+Lw, (ii) τ_x gains on LTspice that a zero-LLM
level-order rule matches or beats, and (iii) the R3b 4/19/1, which is within noise, offset by +1.7 bends, and partly
recovered by a 2× control budget.

## 4. The fixed 12-circuit ALIGN sample (ALIGN-public commit 8d3cc2e)

DEV4 = five_transistor_ota, linear_equalizer, ring_oscillator, telescopic_ota_with_bias (fixed before outcomes);
the other eight are "acceptance" cases — all development-exposed (ALIGN was used in R1/R2/R3 probes).
Device counts and I6 stage counts are read from the frozen R3b prompts (`formal_v4/plans/*.json`).

| Circuit | Devices | I6 stages | Soft-pair candidates offered | R3b plan status (proposals) |
|---|---:|---:|---|---|
| five_transistor_ota | 5 | 1 | none | ok (1) |
| sc_dc_dc_converter | 9 | 2 (+1 bridge cap) | none | ok (1; one unknown stage repaired) |
| telescopic_ota | 10 | 2 | none | ok (2) |
| ring_oscillator | 10 | 2 (inverters split 3 + 2) | none | ok (2) |
| current_mirror_ota | 12 | 3 | none | ok (3) |
| double_tail_sense_amplifier | 14 | 2 | none | ok (3) |
| high_speed_comparator | 15 | 2 | none | ok (2) |
| linear_equalizer | 18 | 3 (S1 = 13 devices) | none | ok (3) |
| variable_gain_amplifier | 19 | 6 | none | ok (3) |
| cascode_current_mirror_ota | 20 | 3 | none | ok (3) |
| switched_capacitor_filter | 32 | 5 (+8 bridge caps) | none | **invalid (finish_reason=length)** |
| telescopic_ota_with_bias | 36 | 4 | none | **invalid (finish_reason=length)** |

### 4.1 R3 pilot, per circuit, seed 0 (`round3_align_deepseek/comparison.csv`), J (X+Lw)

| Circuit | ANCHOR (LLM) | twinE | C_proxy | C_beam | C_level | LLM selected source |
|---|---:|---:|---:|---:|---:|---|
| five_transistor_ota | 0 | 0 | 0 | 0 | 0 | zsrc |
| telescopic_ota | 0 | 0 | 0 | 0 | 0 | zsrc |
| current_mirror_ota | 0 | 0 | 0 | 0 | 0 | zsrc |
| cascode_current_mirror_ota | 3 | 4 | 3 | 3 | 3 | res2 |
| double_tail_sense_amplifier | 4 | 4 | 4 | 4 | 4 | res1 |
| high_speed_comparator | 7 | 4 | 4 | 4 | 4 | zsrc (LLM soft edits lost; fixed replay 4) |
| linear_equalizer | 2 | 1 | 1 | 2 | 1 | res0 |
| variable_gain_amplifier | 10 (X6 Lw4) | 10 | 10 (X10 Lw0) | 10 | 10 | **llm2** (only LLM ancestry) |
| switched_capacitor_filter | fail (33) | fail | fail | fail | fail | options defect; replay 21/21/20/26/26 |
| telescopic_ota_with_bias | 5 | 5 | 3 | 5 | 5 | res0 |
| ring_oscillator | 2 | 2 | 1 | 1 | 2 | zsrc |
| sc_dc_dc_converter | 2 | 2 | 2 | 2 | 4 | zsrc |
| Seed 100 (DEV4): 5T / linear / ring / twb | 0 / 2 / 2 / 3 | 0 / 2 / 1 / 5 | 0 / 1 / 1 / 3 | 0 / 2 / 1 / 5 | 0 / 1 / 2 / 3 | |

Rule-default one-shot J/X (`rule_default.csv`): 7/12 verified; X: 5T 0, cmota 0, cascode 7, comparator 8, ring 9,
dc-dc 8, VGA 13; double-tail, linear, telescopic, biased OTA, filter unverified.

### 4.2 R3b final, per circuit (`formal_v4/paired_deltas.csv`, `REVIEWED_RESULTS.md`)

| Circuit | Rule J (s0, N=1) | Strong J s0/s100 | LLM J s0/s100 | LLM B − strong B (s0/s100) | LLM-descended selection | Outcome |
|---|---:|---:|---:|---|---|---|
| five_transistor_ota | 0 | 0/0 | 0/0 | 0/0 | no (all proposals duplicate) | floor tie ×2 |
| telescopic_ota | 0 | 0/0 | 0/0 | −1/−1 | no | floor tie ×2 |
| current_mirror_ota | 0 | 0/0 | 0/0 | 0/0 | no | floor tie ×2 |
| cascode_current_mirror_ota | 5 | 4/3 | 3/3 | −2/−3 | yes/yes (llm2) | win, tie |
| double_tail_sense_amplifier | 7 | 4/4 | 4/4 | 0/0 | no | tie ×2 |
| high_speed_comparator | 7 | 5/5 | 5/5 | 0/0 | no | tie ×2 |
| linear_equalizer | 4 | 1/0 | 1/2 | +6/−4 (WL +2480, area +73% at s0) | yes (llm0)/no | tie, **loss** |
| variable_gain_amplifier | 12 | 11/11 | 10/9 | **+25/+21** | yes/yes (llm0/llm1) | win, win |
| switched_capacitor_filter | 43 | 28/28 | 28/28 | 0/0 | invalid plan → fallback = control | identical ×2 (Lw = 20 / 15) |
| telescopic_ota_with_bias | 11 | 3/4 | 3/4 | 0/0 | invalid plan → fallback | identical ×2 |
| ring_oscillator | 3 | 2/2 | 1/2 | +1/0 | yes (llm1)/no | win, tie |
| sc_dc_dc_converter | 6 | 2/2 | 2/2 | −1/−1 | yes/yes (llm0) | tie ×2 |

Derived decomposition of the 24 pairs: 6 pairs at the J=0 floor in both arms (and in the one-shot rule); 4 pairs
where the LLM plan was invalid so the LLM arm is the control by construction (identical J, B, WL, area);
14 "live" pairs → 4/9/1, mean ΔJ −0.21. Wins are on cascode (s0), VGA (both), ring (s0); all use LLM ancestry.

## 5. How the LLM is actually consumed (code facts)

1. **Slots replace, not add.** `probe/m3/unique_search.py:212-223`: both arms place ZS at two seeds; the control then
   uses `[prox0, part0, prox1]`; the LLM arm uses `slots['slots'] or control_proposals` — i.e., up to 3 LLM
   arrangements × 2 seeds **replace** the proxy/partition proposals. Everything after that (lines 224-262) is the
   *same* deterministic `common_grammar` (rng seeded only by ctx, `:129`), `common_pairsets`, moves on the best
   candidates by KS, and crossing-ordered labels. So at most 6 of 24 unique outcomes can be LLM-sourced, and the LLM
   competes against the proxy ranker it displaced.
2. **Selection is purely geometric.** `probe/m3/search.py:342-367` (`select`): min (K, S) among verified,
   pre-filtered by `selection_quality.filter_candidates` (J/Lw/area/WL/B bounds relative to the K/S anchor, then
   fewest severe visual defects, then K, warnings). Semantics enter only through the tie-break `agree` (Kendall τ
   of x-centres vs the LLM block rank, `drawing.py:261-265`) among equal-K candidates within +2 bends. In R3b it
   changed the selected drawing in 2/24 LLM rows.
3. **Direction** (`agent.py:361-372`) only drives post-selection horizontal mirroring (`drawing.py:216-250`), which
   is X/B-invariant by construction; it cannot change J.
4. **Ignored fields.** `function` (`agent.py:215`), block `function` words, and `port_roles` (`:373`) are logged and
   never drawn or scored (METHOD_V3 §2.5 table; I6 role words title containers in both arms).
5. **Pair verdicts**: only on soft candidates (`agent.py:374-387`). After the matched-branch symmetry repair
   (`results/round3_symmetry`), every R3b prompt listed "Soft pair candidates: (none)", so this channel was vacuous.
6. **Decision space is tiny.** Stages come from the zero-LLM I6 `refine_blocks` (`hierarchy.py:62-64`, T_MIN=2,
   K_MAX=16). The LLM may only *union* stages (`validate_plan` splits unions > 16, never splits a stage), order
   blocks, put them in top/bottom bands, mirror them, and attach ≤2-device satellites. With 1–3 stages on 9/12
   circuits, there are only a handful of distinct arrangements; device placement *inside* a stage (where the
   designer conventions of a 5T OTA, cascode stack, ring order live) is the zero-LLM CP-SAT leaf.
7. **R2 label channel** (`run_bench.py:128-148`, `agent.py:280-307`): LLM label nets (validated to non-generated
   names) realized at 3 seeds + rules default; the published score charges a label 0.3 vs a crossing 1.0
   (`agent.py:187-188`), so label-heavy candidates win selection while raising X+Lw.
8. **Production = probe code.** `src/n2s/search.py:117-162` imports `probe.m3.{config,context,agent,search,
   unique_search,drawing,roles}`; the "production" search is the probe engine.

## 6. Diagnosis: why the LLM adds little

### (1) Metric ceiling / saturation
- 3/12 ALIGN circuits are J=0 for every arm and even for the one-shot rule (R3 pilot 3/11, R3b 6/24 pairs).
  Most remaining circuits sit at J ∈ {1..5}; integer J makes ties the default (19/24 in R3b; 8/11 in the R3 pilot).
- J only counts crossings and multi-symbol labels. Designer-relevant differences (block placement relative to signal
  flow, bias at the side, stacked cascodes, symmetric axes, compactness) are invisible unless they change an integer
  crossing count; B/WL/area enter only as tie-orderers (S) or loose filter bounds.
- J is already at or below the human level: LTspice humans J = 1.06 (X 0.35 + Lw 0.71) vs Rules-BoN 0.35; humans use
  ~3× fewer bends (4.8 vs 14–15). A J-optimizer cannot be pushed "toward designers" on J; it is already past them on J
  and far from them on B and arrangement agreement.
- Before R3, the crossings-only headline was gamed by labels (rows 1.4, 1.7, 2.1–2.5).

### (2) LLM given the wrong job
- R2: picking label nets is a geometric decision (a label pays only where that net's wire crosses more than it has
  pins) that a text-only model cannot see; empirically the LLM reproduced the prompt's own rule (66/90) or the
  zero-LLM structural rule (80/90) — zero added information (rows 3.2–3.4).
- R3/R3b: the LLM is asked for *semantic* structure but credited only through *crossing count*; its proposals must
  beat a crossing-proxy ranker at the crossing game. The text-only model has no geometric advantage there, while
  `prox_ranked` scores straight-line MST crossings directly.
- The action space is coarse and mostly pre-decided: precomputed stages that the LLM cannot split (ring oscillator's
  inverters are pre-split 3+2; linear equalizer's 13-device stage), no within-stage order, no orientation, no labels.
  On 5T the plan has one stage and nothing to decide; the LLM still spent 7,491 output tokens.
- Thinking/high-effort JSON generation truncated on the two largest circuits (16384 tokens) — exactly the cases with
  the most arrangement freedom.

### (3) Consumption bottlenecks (demonstrated defects and dead channels)
- R3 pilot: soft-edited proposals dropped by an arrangement-key pre-filter (comparator J 7→4 after repair); 0 unique
  LLM candidates on 4/12 circuits; LLM ancestry in the final drawing on 1/12.
- R3b: 41% of model attempts are duplicates (30 geometry + 8 input of 92); pair_verdicts vacuous (no soft
  candidates); function/port-role fields unused; direction cannot affect J; tie-break fired 2/24; v3 trial silently
  remapped top/bottom attachments to R (interrupted); 2/12 plans truncated → identical-to-control rows.
- R2: `validate_intent` drops labels on generated names, so on anonymized nets the LLM channel is empty (T5 default
  arm: LLM worse, "selected plan0" = rules placement).

### (4) Control too strong / same search space
- By design (METHOD_V3 §5.1, "a test enforces equal field domains") every field the LLM can set is producible by the
  shared zero-LLM grammar; both arms share ZS, the refill grammar sequence, moves and labels. With ≤3 stages the
  24-outcome budget nearly enumerates the space, so the LLM's arrangements are frequently already in the pool
  (duplicates) or reached by the grammar anyway.
- The zero-LLM search is where the gains are: rule → strong search −3.17 J at s0 (R3b), C_proxy was the best arm in
  the R3 pilot, and doubling the control budget matched/beat the LLM on 3/4 completed latency cases.
- Because the LLM *displaces* proxy proposals, a LLM loss is possible even when its ideas are fine (linear s100: the
  control's winner descended from `proxy0`, which the LLM arm never placed).

### (5) LLM output never checked against designers
- ALIGN supplies no schematics; `data/raw/align_gold` has `.const.json` layout constraints, and only 1 of 33 benchmark
  designs (high_speed_comparator, 7 symmetry pairs) carries pair gold. τ and MP were pre-registered (METHOD_V3 §4.1)
  but **never computed** in any ALIGN pilot; NSX designer drawings were never unsealed.
- The LLM's semantic outputs (function, block functions, port roles, signal in/out) are never scored against any
  truth, although ALIGN example names and AnalogGenie captions would give free labels for function/port role.
- The only human-reference evidence (LTspice, 52) shows near-chance pairwise order agreement for every method
  (0.47–0.60, chance 0.5) and no LLM gain (0.595 vs 0.603); VLM judges prefer the human drawing 88.5%.
- No human study was run (U2); reader-task questions exist without answers.

## 7. Do current metrics capture designer-quality schematics?

No, on the evidence available:
- `verified` is an electrical-preservation contract (strong and valuable) — not a quality metric.
- `visible_full` is a binary text-clearance check; the filter case passes it with 20 wire-replacing label symbols.
- J rewards the minimum crossing/label count; humans are not J-minimizers (human J 1.06 > BoN 0.35 on LTspice; human
  bends 4.8 vs ~14). VGA "win" costs +21–25 bends; linear equalizer LLM s0 ties J at +73% area.
- Designer agreement exists only as `reference_agreement` (pairwise order; LTspice only) and the planned τ/MP; none
  appears in the R3/R3b ALIGN tables.
- The R1/R2 `convention_score` scored drawings against the project's own recognizer (circular; removed in R3).
- VLM read-back/preference rows (R1/R2) show method differences vs Weave/ELK but not LLM vs no-LLM.

## 8. Bugs / design smells observed (evidence-backed)

1. Round-2 selection score priced a label at 0.3 crossings → the pre-registered "best" LLM configuration was the most
   label-heavy, and every R2 headline crossing win reverses under X+Lw.
2. R2 Rules-BoN+L used a name heuristic (fan-out ≥ 3 & name class) — a weak label control; the strong control
   (greedy/topo_s) later beat the LLM.
3. R3 pilot arrangement-key pre-filter discarded soft edits (fixed post-freeze).
4. Verifier mishandled preserved `.OPTION` cards (all five SC-filter arms failed; fixed post-freeze).
5. R3b v2 direction mirror put R/C text on wires; v3 prompt omitted L/R semantics and silently mapped top/bottom→R.
6. Pair-verdict channel and soft-pair matched controls are dead after protected-branch symmetry (no soft candidates).
7. One response reused across layout seeds: effective model sample size is 12 (10 valid), not 24.
8. Thinking-mode JSON with 7.5k–14k output tokens per plan; 2/12 truncated; ~65 s API per circuit for −2.5% J.
9. LLM slots displace the proxy ranker rather than add to it — the experiment measures "LLM vs proxy at 3 slots",
   not "search + LLM vs search".
10. Production path imports `probe/m3`, so "probe vs production" separation in docs is nominal.
11. ALIGN data are development-exposed and public (contamination); net/device names (vin, vip, vbias, tail) remain
    visible even with the opaque cell name; R1/R2 anonymization removed the LLM's effect or reversed it.

## 9. Implications for round 4 (for the planner, not decisions)

- Expect any LLM channel that is credited only through J on small ALIGN cells to tie: fix the evaluation first.
- A designer-facing outcome is required: reference drawings (LTspice human .asc; NSX/xschem example schematics;
  published textbook/paper figures for the ALIGN circuit families) with order/τ, mirrored-pair, block-region and
  signal-flow agreement, plus bends/compactness — and these must not be in the optimizer's objective.
- Give the LLM a job with real degrees of freedom that geometry search cannot cheaply reproduce: functional
  partition including *splitting* I6 stages, within-block device order (ring order, stack order, diff-pair centre),
  port/side placement and naming, label policy judged by readers rather than J, and critique of rendered drawings
  against designer conventions with verified repairs.
- Use *additive* designs (LLM proposals on top of the full control budget) and report the control at 2× budget.
- Validate the LLM's semantic fields directly (function class, port role, signal path) against netlist-derived or
  name-derived truth before asking whether they help drawings.
