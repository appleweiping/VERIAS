# Reviewed ALIGN / DeepSeek pilot results

**This document and ANALYSIS.json qualify the frozen automatic REPORT.md.** The automatic report overstates soft-pair field consumption: a pre-deduplication defect discarded the only requested soft-edit plan before placement. Its runtime mean also conditions on verified rows; runtime below includes every executed row. Keep the original automatic report as execution evidence, not as the final interpretation.

The fixed primary set contains 12 ALIGN examples at seed block 0. Four predefined development examples also use seed block 100. All five arms use the same 8 arrangement / 12 move / 8 label caps, two seeds per arrangement, gate and selection rules. Actual evaluations and unique candidates differ; these are equal-cap, not strictly equal-actual-count, primary comparisons. The controls use a fixed topology-based proposal mixture or a named single generator, not an exhaustive search of every valid LLM DSL arrangement.

All examples are development-exposed ALIGN data. The eight acceptance examples are not claimed to be unseen. Repeated search seeds reuse the same per-circuit model response and do not measure model sampling variability.

## Frozen primary result (seed block 0)

Quality means use only the 11 jointly verified circuits. The failed twelfth circuit remains in the planned denominator; its metrics do not become a valid success. Time and evaluation means include all 12 executed circuits. W is geometric wirelength, not runtime.

| Arm | Verified / 12 | Full visible / 12 | Mean X | Mean Lw | Mean J=X+Lw | Mean bends | Mean W | Mean area | Mean seconds, all 12 | Mean evals, all 12 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| anchor_v3 | 11/12 | 4/12 | 2.818 | 0.364 | 3.182 | 31.273 | 7166.364 | 1154200.000 | 217.740 | 19.500 |
| anchor_v3_twinE | 11/12 | 5/12 | 2.545 | 0.364 | 2.909 | 30.545 | 7042.727 | 1055536.364 | 213.127 | 22.000 |
| c_proxy | 11/12 | 5/12 | 2.545 | 0.000 | 2.545 | 31.364 | 7692.727 | 1249572.727 | 214.208 | 22.583 |
| c_beam | 11/12 | 5/12 | 2.455 | 0.364 | 2.818 | 31.727 | 7423.636 | 1140945.455 | 208.939 | 21.083 |
| c_level | 11/12 | 5/12 | 2.636 | 0.364 | 3.000 | 31.000 | 7062.727 | 1094872.727 | 237.116 | 22.500 |

| Circuit | DeepSeek J | Strong no-LLM twin J | DeepSeek eval / unique | Twin eval / unique |
|---|---:|---:|---:|---:|
| al_five_transistor_ota | 0 | 0 | 5 / 4 | 10 / 6 |
| al_telescopic_ota | 0 | 0 | 14 / 13 | 19 / 15 |
| al_current_mirror_ota | 0 | 0 | 18 / 18 | 20 / 20 |
| al_cascode_current_mirror_ota | 3 | 4 | 22 / 22 | 23 / 23 |
| al_double_tail_sense_amplifier | 4 | 4 | 20 / 19 | 24 / 23 |
| al_high_speed_comparator | 7 | 4 | 20 / 20 | 20 / 20 |
| al_linear_equalizer | 2 | 1 | 21 / 19 | 22 / 20 |
| al_variable_gain_amplifier | 10 | 10 | 24 / 24 | 26 / 26 |
| al_switched_capacitor_filter | failed | failed | 28 / 28 | 28 / 27 |
| al_telescopic_ota_with_bias | 5 | 5 | 28 / 28 | 28 / 28 |
| al_ring_oscillator | 2 | 2 | 18 / 17 | 22 / 21 |
| al_sc_dc_dc_converter | 2 | 2 | 16 / 16 | 22 / 21 |

Against the fixed strong twin on the 11 jointly verified cases: DeepSeek win/tie/loss = 1/8/2, mean ΔJ = +0.273 (negative favors DeepSeek). The pilot does not establish a consistent DeepSeek advantage. It also does not support a general claim that LLMs cannot help: the frozen implementation contains a demonstrated candidate-filter defect.

## Complete verification and defect separation

All five SC-filter searches in the frozen primary experiment rejected every candidate with CardMismatch for preserved OPTION context. The selected outputs retained correct port/topology binding. This was a context-comparison defect, not evidence of an LLM or circuit-size routing limit. Original failures, roughly 31–35 minutes per arm, remain unchanged. A separate repair replay overlays only extract.py and semantics.py, first rechecks the original five saved outputs, then reruns the same five arms, seed and plans. See ../round3_options_fix/filter_replay. Do not merge those outputs into the frozen primary mean.

Verified does not imply every visible label is readable: visible_full is a separate contract result. Neither is a professional comprehension score. No human-reader or VLM preference claim is made.

## Four predefined development repeats

| Circuit | DeepSeek J s0 / s100 | Twin J s0 / s100 |
|---|---:|---:|
| al_five_transistor_ota | 0 / 0 | 0 / 0 |
| al_linear_equalizer | 2 / 2 | 1 / 2 |
| al_ring_oscillator | 2 / 2 | 2 / 1 |
| al_telescopic_ota_with_bias | 5 / 3 | 5 / 5 |

A separate count-only supplement retains actual pools and selects from each chronological prefix at N=min(unique counts) using the original semantic tie-break, direction normalization and verification. On DEV4×2 seeds: 133 unique candidates per arm, 16/16 verified, 8/16 fully visible; DeepSeek mean J=2.000 vs twin=2.125, win/tie/loss=1/6/1 across eight pairs. This post-freeze supplementary analysis does not replace the primary experiment. See ../round3_equal_candidates.

## Plan proposal and actual consumption audit

All 12 plans validated, each proposing three arrangements. Acceptance is not evidence of solver consumption. Candidate trace files retain stage/source, parent, placement hash, soft-pair fingerprint, requested edits, selected flag and gate result.

| Circuit | Raw arrangements | Unique LLM-source evaluated candidates | Selected ancestry contains LLM | Duplicate refills | Candidates carrying soft edits |
|---|---:|---:|---|---:|---:|
| al_five_transistor_ota | 3 | 0 | False | 4 | 0 |
| al_telescopic_ota | 3 | 0 | False | 4 | 0 |
| al_current_mirror_ota | 3 | 1 | False | 5 | 0 |
| al_cascode_current_mirror_ota | 3 | 1 | False | 5 | 0 |
| al_double_tail_sense_amplifier | 3 | 1 | False | 4 | 0 |
| al_high_speed_comparator | 3 | 0 | False | 3 | 0 |
| al_linear_equalizer | 3 | 2 | False | 4 | 0 |
| al_variable_gain_amplifier | 3 | 3 | True | 4 | 0 |
| al_switched_capacitor_filter | 3 | 6 | False | 0 | 0 |
| al_telescopic_ota_with_bias | 3 | 2 | False | 5 | 0 |
| al_ring_oscillator | 3 | 1 | False | 4 | 0 |
| al_sc_dc_dc_converter | 3 | 0 | False | 4 | 0 |

Blocks/stages, order, top/bottom bands, mirror and validated satellites map into arrangement placement. signal_in/out may affect final orientation, and primary order may break ties. function, block.function and port_roles remain diagnostic text. A non-LLM selected ancestry therefore does not prove absence of all model influence.

Only high_speed_comparator requested valid soft edits (two drops). The frozen arrangement-key pre-filter discarded the edited duplicate before placement: zero LLM candidates and zero effective edit-bearing candidates in that arm. In an independent frozen-runtime-plus-search.py repair replay, two edited LLM placements enter the solver and the final DeepSeek drawing descends from llm0; J changes 7→4, while twin remains 4. Both are verified and fully visible. This confirms a mechanism defect and its repair, not a new held-out win. See ../round3_search_fix/comparator_smoke.

## Rules, latency allowance, model identity and cost

The one-shot default-rule diagnostic has 7/12 verified and 3/12 fully visible outputs. It uses one generation and is not an equal-search-budget control. See rule_default.csv.

The predefined latency-derived allowance uses original API service latency / median baseline evaluation time, floored and capped at 64 extra moves. It is an approximate extra-compute sensitivity check, not a guarantee of equal elapsed time.

| Circuit | Seed | Extra moves | Twin J baseline | Twin J with allowance | Verified |
|---|---:|---:|---:|---:|---|
| al_five_transistor_ota | 0 | 9 | 0 | 0 | True |
| al_five_transistor_ota | 100 | 9 | 0 | 0 | True |
| al_linear_equalizer | 0 | 2 | 1 | 1 | True |
| al_linear_equalizer | 100 | 2 | 2 | 2 | True |
| al_ring_oscillator | 0 | 1 | 2 | 2 | True |
| al_ring_oscillator | 100 | 1 | 1 | 1 | True |

The common request alias was deepseek-chat on the official DeepSeek endpoint. Ten exact-prompt cache responses lack a saved provider model version and response ID; these cannot be recovered from the historical cache/ledger. Two fresh responses explicitly returned deepseek-flash. Do not label all twelve as one known provider version.

Corrected v2 used two fresh calls (2,591 input + 898 output tokens) and ten exact-prompt cache reuses. Including the invalidated input-parser v1 run, the frozen-pilot work recorded 14 successful live responses (17,402 input + 5,373 output tokens; HTTP attempts/retries were not fully logged). Repeated seeds and all controls/replays made zero new calls. A later, separate one-case explicit-mode smoke adds one successful response, and the final current-source production closure adds two more; these do not change the frozen pilot table. See MODEL_AUDIT.md for the task-wide totals and mode limitations. Cached usage is historical usage, not newly billed tokens.

The two confirmed Flash calls have a current public price envelope of USD 0.000547–0.001855, spanning prompt-cache/off-peak through cache-miss/peak rates. This is not a billed invoice; old responses have unknown provider versions, so no invented all-task dollar total is given. Source: https://api-docs.deepseek.com/quick_start/pricing/ . The frozen automatic report separately retains its legacy configured-rate estimate, not a current price claim.

The original pilot did not explicitly lock thinking mode. See [MODEL_AUDIT.md](MODEL_AUDIT.md) for model discovery, cache isolation, mode evidence, the new explicit-mode CLI, and the separate one-case smoke.

## Reproduction and files

Use RUN.md with the archived frozen_runtime.tar.gz, exact inputs, manifest and plans. Current main contains later reader/search/context repairs and must not masquerade as the frozen engine. runtime_environment.json records actual package versions; requirements_source.txt is preserved alongside the archived runtime source map. comparison.csv contains every case/seed/method row; ANALYSIS.json and candidate_count_audit.json retain detailed trace/count audit.

The postfreeze_reader_replay.json rechecks saved primary/default/latency artifacts with only the reader patch; the independent final combined contract replay is separately versioned. The short-lived align_deepseek_v2_part acceleration attempt was stopped before merging when the main launcher entered its phase; its duplicate diagnostic work is excluded from every outcome and API count.

