# Round 4 / understand: metrics and evaluation subsystem (full notes)

Scope: `src/n2s/metrics.py`, `src/n2s/evals.py`, `src/n2s/comprehension.py`, `src/n2s/stimuli.py`,
`src/n2s/wpi/designer_metrics.py` (+ API shim `src/n2s/designer_metrics.py`), `src/n2s/selection_quality.py`,
`scripts/run_evals.py`, `scripts/analyze_v2.py`, `scripts/analyze_v3.py`, `scripts/make_tasks.py`,
`scripts/prepare_reader_tasks.py`, `human_study/README.md`. Followed into the places that actually define the
selection metrics (`probe/m3/drawing.py`, `probe/m3/search.py`, `probe/m3/agent.py`, `src/n2s/display.py`,
`src/n2s/pipeline.py`, `src/n2s/binding.py`, `src/n2s/datasets.py`) and into the recorded results
(`results/RESULTS_v2.md`, `results/round3b_final/*`, `examples/all_outputs_round2/D3_lt/evals.jsonl`,
`refine-logs/round3/METHOD_V3.md`, `data/raw/align_gold/README.md`, `data/locked/nsx_v1/*`).
Read-only investigation; no existing file was modified. "Code does" vs "docs claim" is marked explicitly.

---------------------------------------------------------------------------------------------------------------------

## 0. One-paragraph verdict

The production (R3b) evaluation is **reference-free**: it ranks and reports drawings by J = X + Lw (crossings +
wire-replacing label symbols), secondary B/WL/area, and a text-geometry visibility check (G1-G6). None of these is
compared with a designer drawing. A full designer-agreement toolkit (Kendall tau-b order agreement, row/column ARI,
mirrored-pair F1, terminal-order agreement, label-decision F1, gold-structure conventions, content-free baselines)
exists in `src/n2s/wpi/designer_metrics.py` and was pre-registered as a primary outcome in METHOD_V3, but there is
**no recorded output of it anywhere in the repository**; the only reference-based numbers that exist are (i) round-2
`ref_agree` on 52 hobby-level LTspice drawings (ANCHOR 0.595 vs Rules-BoN 0.603 vs Weave 0.468; human = 1.0) and
(ii) round-3 probe tau numbers quoted in METHOD_V3 (computed by a *different* tau implementation,
`probe/m3/drawing.tau_designer`, on the server). The final ALIGN experiment has no reference drawings at all, so the
one outcome on which the LLM's semantic information was observed to matter (tau_x) was never measured in the final
comparison. In the R3b formal_v4 table, **11 of 24 LLM-vs-control pairs are byte-identical saved drawings and 13 of
24 have identical (J, X, Lw, B, WL, area)**; the near-identity of LLM-free and LLM-intent results is largely
structural (shared pool + LLM-blind objective + mirror-invariant metrics + floor effects), not evidence that the LLM's
semantics are worthless.

---------------------------------------------------------------------------------------------------------------------

## 1. Metric inventory with exact definitions

### 1.1 Geometric readability — `src/n2s/metrics.py::readability` (L121-171)

Computed on a `Schematic` (in production: the drawing re-read from the saved draw.io file).

| Field | Exact definition (code) |
|---|---|
| `crossings` (X) | Over all pairs of wire segments (`_segments`, L18-24) belonging to **different Wire objects** (`s1[0]==s2[0]` skipped, L127), count pairs that properly cross strictly inside both segments (`_proper_cross`, orientation test, L84-95), excluding crossings within 2 px of any junction dot (L131). Same-net crossings between two Wire objects of the same net ARE counted here; `crossing_breakdown` (L377-394) separates diffnet / same-net / rail crossings using `extract.wire_nets`. |
| `collinear_overlaps` | Different-net (by `Wire.net` string) H/H or V/V segments on the same line overlapping > 1 px (`_collinear_overlap`, L53-63). |
| `bends` (B) | `_geometric_bends` (L98-118): a point where exactly two segment ends meet non-collinearly and that is not within ±1 px of a pin or junction dot. Independent of how wires are split into objects. |
| `oblique_segments` | Segments neither H nor V (EPS = 1 px). |
| `wirelength` (WL) | Sum of Euclidean segment lengths, drawing units (px). `wirelength_per_dev` = WL / #devices. |
| `area_per_dev`, `aspect` | Bounding box of `sch.bounds()` (all instances, incl. labels) / #devices; width / height. |
| `symbol_overlaps` | Pairs of bodies (roles device/gnd/vdd/port) whose bboxes overlap > 2 px on both axes. |
| `wire_through_symbol` | Count of (body, segment) pairs where a segment enters the body bbox shrunk by 3 px. |
| `n_labels`, `n_dots` | Number of `netlabel` instances; number of junction dots. |

`problem_report` (L350-368) lists crossing net pairs and longest nets for the (round-2) critic.

### 1.2 Selection metrics actually used by the production search — `probe/m3/drawing.py::measure` (L108-140)

| Symbol | Definition |
|---|---|
| X | `readability(read_drawio(text))["crossings"]` on the emitted file. |
| Lw | Sum over nets of the number of net-label symbols, for nets with **>= 2** label symbols, excluding "0" and name-typed ground/supply rails (L119-122). Single name tags and rail flags not counted. Same definition in `pipeline.py` L82-85 / L189-192 (`label_wire_syms`). |
| J | X + Lw (L129). A label symbol costs exactly one crossing. Headline metric of R3b. |
| Jp, G_nr | J + glyphs on non-supply rail nets drawn with >= 2 glyphs (guard only). |
| hard | symbol_overlaps + wire_through_symbol (L128). |
| K | J + 5·hard if verified else +inf (L131). |
| S | K + 0.2·B + 0.001·WL + 1e-6·area if verified else +inf (L132). |
| KS | `(K, S, idx)` — lexicographic selection key (`probe/m3/search.py` L77-79); acceptance `better()` iff dK<0 or (dK==0 and dS<0) (L82-87). |

Selection with tie rule (`probe/m3/search.py::select`, L342-367): among verified candidates (optionally passed
through `selection_filter`), d* = argmin KS; if `cfg.tie != "none"`, the tie set T = candidates with K == K(d*) and
B <= B(d*) + `bend_cap` (=2, `probe/m3/config.py` L49); chosen = argmax `agree(centres, order_sem, mirrored)` (Kendall
tau-b between device x-centres and the semantic rank, `drawing.py` L261-265), then S, then idx. **This tie-break is
the only place the LLM's semantic order enters selection.** `order_sem` = LLM `sp.order` in the model arm, Z-src BFS
order in the control (`probe/m3/agent.py` L419-421).

### 1.3 Bounded visibility selection — `src/n2s/selection_quality.py::filter_candidates` (L12-38)

1. keep verified; keep those with minimum `hard`;
2. anchor = min KS among them;
3. allowed = candidates with J <= J_a + max(2, ceil(0.2·J_a)); Lw <= Lw_a + 2; area <= 2·area_a;
   WL <= 1.5·WL_a + 200; B <= 1.5·B_a + 4;
4. shortlist = min `visual_severe` (missing = +inf), then min K, then min `visual_warnings`;
5. returned shortlist then goes to `select` (KS + semantic tie rule).
Consequence: the visibility gate can select a *higher-J* drawing than the anchor (filter example J 27 -> 28,
`results/round3b_final/REVIEWED_RESULTS.md` L147-161).

### 1.4 Visibility G1-G6 — `src/n2s/display.py` (definitions L22-32, thresholds L59-67, check L681-748)

Per text line carrying an attribute:
- G1 not hidden (no noLabel, transparent font, opacity 0, CSS hidden, off page 1);
- G2 legible: font >= 6 px and WCAG contrast >= 3:1;
- G3 text box assessable: width = chars·0.6·font, height = lines·1.2·font, rotation 0/90/270 only;
- G4 owned: device text <= 40 px from own symbol and (nearest other body − own) >= 4 px;
- G5 collision: line box shrunk 1 px hits no wire, no other body, no other text line;
- G6 on page.
`visual_diagnostics` (L759-781): a line fails "severe" unless its only failure is a G4 margin in [0, 4) px
("warning"). `visible_full` = every attribute line passes G1-G6. These are text-legibility checks, not layout quality.

### 1.5 Convention metrics (legacy, "internal") — `src/n2s/metrics.py::conventions` (L189-316)

Structures `st` come from **`recognize(c)` — the generator's own recognizer** (L194); pin positions per original
net come either from the isomorphism (`ext`, `netmap`) or from symbol roles.
- `flow_down`: per device with `upper_lower(d)` (recognizer rule, NMOS d above s, PMOS s above d...), swapped if the
  "upper" is ground or the "lower" is supply; ok iff min-y of upper-net pins < min-y of lower-net pins − 1 px.
- `pmos_above_nmos`: every PMOS/NMOS pair sharing the drain net: PMOS bbox centre above NMOS centre.
- `rail_orientation`: each supply-net pin at y <= device centre, each ground-net pin at y >= centre (bulk ignored).
- `symmetry`: over `st.sym_pairs` (recognizer output): same row (|dy| <= 5) AND "mirrored" where mirrored =
  `flipH differs` OR `ia.sym.name.endswith("_v")` OR `ia.sym.name in ("vsrc","isrc")` (L277).
- `axis_spread_px`: spread of pair midpoints (reported, not scored).
- `stack_aligned`: for every non-rail net that is the lower net of exactly one device and the upper net of exactly
  one other, the two pins share x within 1 px.
- `signal_flow`: for each (in, out) net pair as classified by `classify_port` (name regex / tokens), device-centroid x
  of the in-net devices <= that of the out-net devices.
- `convention_score` (L319-322) = mean of the non-None of the six; **returns 1.0 when none applies**.
In r3 `pipeline._evaluate_r3` (L195-202) it is computed over the verification orbit via
`binding.orbit_conventions` (L1501-1519) and reported as `convention_score` (min over orbit) /
`convention_score_internal`. It is **not** part of K/S (METHOD_V3 M13: "(K,S) objective, no convention term") and is
**not reported** in R3b formal_v4 (zero occurrences of "convention"/"tau"/"ref_agree" in `formal_v4/summary.json`,
`analysis_summary.json`, `comparison.csv`).

### 1.6 Reference agreement (legacy) — `src/n2s/metrics.py::reference_agreement` (L325-347)

Over device pairs present in both drawings: per axis, skip pairs level in the reference (|d| <= 5 px); count ok iff
generated difference has the same sign and |d| > 5 px (a level pair in the generated drawing is a disagreement);
`ref_agree` = mean of the two axes. Not chance-corrected (round-3 adds kappa). Used in round 2 on Circuits-LTSpice
(`scripts/run_bench.py` L190-191, `scripts/rescore.py` L65).

### 1.7 Designer-agreement metrics — `src/n2s/wpi/designer_metrics.py` (API shim `src/n2s/designer_metrics.py`)

Provenance rule (L18-21): imports no generator component; truth from reference drawing, gold structures, or device
kind + typed rails. Every function accepts `name_map` (generated -> reference names).
- `order_agreement` (L141-161): Kendall tau-b per axis on device **bbox centres** quantized to a 5 px grid
  (`_q`, L104-105); tau = mean of defined axes; `n_pairs_x/y`, `n_common`. `kendall_tau_b` (L112-138): None if the
  reference list has no untied pair; 0.0 if only the generated list is all tied.
- `own_slot_null` (L164-182): permute device names over the drawing's own slots (1000×); returns null mean
  (theory 0) and one-sided p.
- `ref_agree_kappa` (L206-230): legacy ref_agree, its own-slot chance level, kappa = (obs − chance)/(1 − chance).
- `grouping_ari` (L275-285): single-linkage 1-D clustering of centre x (columns) or y (rows) with gap > 5 px starting
  a new group (`_groups_1d`, L234-243); adjusted Rand index (L250-272) between generated and reference groupings.
- `pin_coords` (L68-85): {device: {device pin role: (x,y)}} via `Inst.pin_map`.
- `mirror_pairs_from_pins` (L320-334): same kind in {nmos,pmos,npn,pnp}, same pin-role set, not self-symmetric, and
  for every role |y_a−y_b| <= 5 and (x_a+x_b) constant within 10 px (reflection about one vertical axis,
  `_mirrored` L294-302); greedy matching by smallest mean |dx|.
- `position_pairs` (L337-346): same-kind 2-terminal devices on one row (reported separately).
- `pair_f1` / `mirror_pair_f1` (L353-381): P/R/F1 of unordered pairs vs gold (ALIGN `.const.json` symmetry pairs or
  designer-mirrored pairs found in the reference with the same function).
- `terminal_order_agreement` (L389-412): for every common device and every unordered pair of its terminals (MOS
  bulk excluded) that is not level in the reference, ok iff the generated vertical order matches (level = wrong).
- `label_decisions` / `label_f1` / `label_counts` (L422-446): nets drawn with >= 2 label symbols, non-rail; F1 vs the
  designer's label decisions (empty pred -> precision 1; empty gold -> recall 1).
- `conventions_gt` (L501-630): the six conventions re-implemented against gold ports/rails/structures
  (`flow_terminals` L479-498 uses only kind + rails; symmetry over gold pairs; signal_flow over gold in/out ports).
- `content_free_layouts` (L647-659): random grid, export-order grid, name-order grid, export-order row;
  `default_orientation_pins` (L662-684): every symbol unrotated at the reference position (terminal-order baseline).

### 1.8 VLM evaluations — `src/n2s/evals.py`

- **Visual round-trip (read-back)**: `visual_roundtrip` (L412-420) sends only the PNG with `READ_PROMPT` (L36-40,
  temperature 0, 8000 tokens). `parse_reading` (L72-116) lenient-parses and records rejected statements.
  `score_readback` (L310-373): `exact_iso` = name-agnostic isomorphism in mode `topo_nobulk`/`nobulk`;
  `match_devices` (L175-212): exact name (allowing a missing/added SPICE letter) -> unique tolerant match (edit
  distance 1 excluding digit-for-digit, or hierarchy prefix strip) -> Hungarian assignment on pin-net incidence for
  the rest (flagged "assigned" = not read); per reference net: `correct` iff some reader net has exactly the same
  multiset of (device, pin-class) incidences (MOS d/s merged, R/C/L terminals merged, bulk excluded); `name_ok` for
  named/visible/declared nets; `exact_named` = all nets correct and named, no unmatched or extra devices;
  `error_class` in {None, name_typo_only, port_binding, device_identity, net_membership, unreadable};
  `f1_named` (L376-409) incidence F1 with name-first net pairing then max-overlap assignment. `vrt_f1` = 1 if exact
  else min(f1_named, 0.999999); `vrt_ged` = GED similarity. `drawing_styles` (L255-282) adds per-net style
  (rail/label/tag/wire), crossings, label dispersion.
- **Pairwise preference**: `JUDGE_PROMPT` (L463-465: "experienced analog IC designer ... textbook or design review
  ... Ignore differences in symbol artwork"); `preference` (L491-500) asks both orders; score 1 / 0.5 / 0;
  `consistency` (L479-488): win / loss / tie / position_biased / mixed.
- **Task battery**: `ask_task` (L548-561), `TASK_PROMPT` (L511-515), `score_task` (L575-601): T1 yes/no, T2 exact set
  + F1 on visible pin classes, T3 exact ordered device list against accepted set, T5/T6 device name.

### 1.9 Comprehension ground truth — `src/n2s/comprehension.py`

Imports only `n2s.netlist` (L4-5). T1 `same_net` (L95-97), T2 `net_members` (L100-102), transfer graph
(`transfer_edges` L122-168: rails removed, MOS g->d/s control edges, d<->s pass edges, passives both ways,
independent sources/subckts opaque), T3 `signal_paths` (L228-260: all BFS shortest device paths, `unique`),
`stable_answer` (L396-409: same unique answer under free/sd/ds channel models), T4 loops only from annotation
(L413-438), T5 `pairs_from_annotation` (L285-314) + `diff_pair_consistent` (L270-282), T6 `fault_locations`
(L493-519: devices for which one single-pin reassignment restores the name-anchored, port-bound signature
`bound_signature` L466-490) and `t6_item_valid` iff exactly one location.

### 1.10 Stimuli editor — `src/n2s/stimuli.py`

`label_net` (L242-284) converts one net's wire tree into per-pin labels; `bridge_crossings` (L305-355) cuts every
wire crossing a net and closes it with a same-name label pair; every output must remain strictly equivalent after a
draw.io round trip and must not add overlaps (`_check` L137-155). `net_crossings` (L84-86), `edit_summary`
(L413-425). Purpose: factorial "wire vs label" stimuli for the battery (`scripts/make_stimuli.py`: conditions
agent_labels, agent_labels_wired, rules_bon, posctl_easy = stored Rules-BoN drawing, posctl_hard = stored ELK
drawing).

### 1.11 Task generation / runners / analysis scripts

- `scripts/make_tasks.py`: question pins restricted to visually identifiable terminals (`VISIBLE_PINS` L39-41: MOS
  gate only; BJT b/c/e; sources; diode a/k); T1 balanced yes/no (L73-97), T2 prefers fan-out >= 3 (L100-117), T3 only
  when `stable_answer` exists or annotated (L120-139), in/out nets from regexes `IN_RE`/`OUT_RE` (L42-43), T5 from
  annotation / ALIGN gold (L142-151), T6 random single-pin faults validated by `t6_item_valid` (L169-189);
  `attach_conditions` (L205-231) adds per-condition style, crossings, label hops, stratum (toggled/untoggled/null),
  positive-control block if `posctl_hard` crossings − `posctl_easy` crossings >= 3.
- `scripts/run_evals.py`: read-back + preference jobs (L82-128), battery jobs (L132-177), offline report (L217-253):
  circuit-cluster bootstrap accuracy CI; positive-control gate = one-sided exact McNemar posctl_easy > posctl_hard at
  alpha; contrasts only if gate detected; verdicts better / worse / inconclusive, never "equivalent"; `BIAS_NOTE`
  (L38) states VLM readers transcribe label-drawn nets better.
- `scripts/analyze_v2.py` (round 2): `ok()` = no error and `exact_nobulk` (L55-56, topology only); paired Wilcoxon
  with Hodges-Lehmann + bootstrap CI (L75-97), Holm (L100-110); tables T1-T11 incl. T4 read-back/preference
  (L210-252) and T7 LTspice human references with `ref_agree` (L306-326).
- `scripts/analyze_v3.py` (round 3, WP-I): cluster bootstrap (L55-75), sign-flip permutation (L78-98), Holm
  (L101-109), TOST (L112-120); `nsx-dev` ingest (L124-154); `gold` inventory (L157-185); `agreement` (L236-259) writes
  per (circuit, method) rows from `agreement_row` (L203-221: tau_x/y/tau, own-slot null mean and p, ARI rows/cols,
  terminal order + default-orientation baseline, MP F1 with gold = reference's own mirrored pairs, ref_agree +
  chance + kappa) plus `_content_free` rows (L224-233); `table` (L262-300).
- `scripts/prepare_reader_tasks.py`: 9 hand-written Chinese questions for 3 ALIGN circuits (5T OTA, ring oscillator,
  linear equalizer, L18-51), answers checked against source terminals (L75-79); writes `questions.md` and
  `answer_key.json` with `human_study_run: False` (L87). Outputs exist in `results/round3b_readability/reader_tasks*`
  — question sheets only, no answers from anybody.
- `human_study/README.md`: round-2 30-pair blinded preference instrument; **retired** 2026-10-14 by ROUND3_DECISIONS
  U2; no responses were ever collected. (README.md L666 still says "prepared but needs at least five raters" — stale.)

---------------------------------------------------------------------------------------------------------------------

## 2. What was actually run, and the numbers

### 2.1 Round 2 (`results/RESULTS_v2.md`, freeze-v2.1)

- T7 Circuits-LTSpice, human references (L398-417), n = 52 exact:

| method | X | B | Lw | ref_agree |
|---|---|---|---|---|
| Human | 0.35 | 4.8 | 0.71 | 1.000 |
| Weave | 0.10 | 6.2 | 3.40 | 0.468 |
| ELK | 3.56 | 24.2 | 0.00 | 0.500 |
| Rules-BoN | 0.35 | 15.1 | 0.00 | 0.603 |
| ANCHOR (agent_labels) | 0.23 | 14.0 | 0.87 | 0.595 |

  ANCHOR vs Rules-BoN ref_agree 6/3, p = 0.2 (no difference); the LLM pipeline is no closer to the designer than the
  no-LLM rules. ANCHOR has *fewer* crossings than the human drawings yet ~3x the bends.
- VLM preference human vs machine on LTspice (L324-331; raw votes in
  `examples/all_outputs_round2/D3_lt/evals.jsonl`): human > ANCHOR 88.5 % (gpt-6-astra; votes AB×43, BA×1,
  AA/BB×10) and 61.0 % (grok-4.6; AB×21, BA×10, AA/BB×19, p = 0.071). So by the only reference-anchored judgment
  available, machine drawings are clearly worse than human ones although X/J says otherwise.
- VLM preference ANCHOR vs Rules-BoN (no LLM): A3_test 55.3 % / 50.3 % with 60-65 ties of 85-90 (L308-317); ALIGN
  57.1 % / 52.6 % (L274-283). Judges disagree strongly elsewhere (ANCHOR > ELK: 97.8 % gpt vs 54.7 % grok).
- Read-back: exact name-agnostic read-back 0-35 %; F1 ANCHOR 0.533 vs Rules-BoN 0.540 (gpt, A3_test), 0.368 vs 0.442
  (ALIGN, n = 18) (L251-306). No read-back on LTspice (empty table L321-322).
- T5 anonymized (L359-396): `conv_signal_flow` falls from 0.92 (original names) to 0.55 (anonymized) for ANCHOR —
  the convention metric is driven by net-name regexes.

### 2.2 Round 3 probes (quoted in `refine-logs/round3/METHOD_V3.md` §1, L189-210; outputs on the server, not in repo)

- E1: under J every round-2 LLM row is worst (AG-dev J 8.77 vs Rules-BoN 6.89; ALIGN 10.61 vs 8.12; LTspice 1.10 vs
  0.35). E2: LLM label priors carry no information. E3: LLM geometric hints as CP-SAT terms hurt J.
- E8: realized drawings on LTspice (n = 46): tau_x Z-src 0.352, LLM 0.586, ZL 0.671; LLM − ZS tau_x +0.234
  [+0.061, +0.411], tau_y −0.208 [−0.317, −0.095], tau_mean +0.012 — **the LLM's order information is visible in
  tau_x, hidden by tau_mean, and matched by a level-ordered zero-LLM arrangement (ZL), which however costs X.**
- E14/E16: removing row alignment drops tau_y 0.497 -> 0.098; global rows give tau_y +0.29.
- These tau values come from `probe/m3/drawing.tau_designer` (L268-288: scipy Kendall tau-b on **unquantized**
  centres, needs >= 3 common devices), reported in probe rows only when `ctx.ref` exists (`probe/m3/search.py`
  L597-598, L623-624; `ctx.ref = item.get("ref_schematic")`, `probe/m3/context.py` L108). It is a second, different
  tau implementation from the pre-registered `designer_metrics.order_agreement` (5 px quantization, >= 2 devices).
- E21/E22: no probe computed MP; no `.const.json` gold on the server at the time.

### 2.3 R3b formal_v4 (final; `results/round3b_final/REVIEWED_RESULTS.md`)

- Reported metrics only: verified, visible_full, visual_severe/warnings, J, X, Lw, B, WL, area, wall/eval seconds
  (L53-84). Mean J strong control 4.958 vs DeepSeek 4.833 (4 wins / 19 ties / 1 loss).
- My recomputation from `results/round3b_final/formal_v4/raw_display_comparison.csv` (primary group, control =
  `anchor_v3_twinE`, model = `anchor_v3`):
  - **11/24 pairs: identical raw drawing sha256** (current_mirror_ota ×2, double_tail ×2, high_speed_comparator ×2,
    switched_capacitor_filter ×2, telescopic_ota_with_bias ×2, ring_oscillator s100).
  - **13/24 pairs: identical (J, X, Lw, B, WL, area)**; the extra two are five_transistor_ota s0/s100 where only
    `dir_mirrored` differs (control False, model True): the model's direction mirrored the drawing and **every metric
    is invariant under that mirror**.
  - 6/24 pairs are at the J = 0 floor in both arms (5T, telescopic, current-mirror OTA).
  - 4/24 model rows are truncated responses -> fixed fallback (filter, biased OTA), identical by construction to the
    control path in 3 of them.
  - selected model output descends from a model proposal in 8/24 (`selected_llm_descended`); model proposals are
    <= 3 of 24 unique outcomes per job; semantic tie-break changed the selection in 2 rows; all `pair_verdicts` empty.
- No tau, MP, ARI, convention or VLM measurement in formal_v4; ALIGN examples have no designer schematic.

### 2.4 Was `designer_metrics.py` ever used on human-drawn data?

- Tests: `tests/round3/test_DATA_designer_metrics.py` (synthetic fixtures; 20 tests) and
  `tests/round3/test_DATA_designer_gold.py` (LTspice reader/mirror tests skip-marked "only on pw-server").
- Callers: only `scripts/analyze_v3.py` (`agreement_row`, `content_free_rows`) and `pipeline._evaluate_r3` when a
  caller passes `gt=` (no script does). `metrics.py` L371-374 re-exports some functions but nothing calls them.
- Outputs: no `agreement*.jsonl`, `mp_gold.json`, `nsx_dev_report.json` anywhere in the repo or in
  `E:\DAC_ANCHOR\local_archive` / `scratch`; no `"tau"` numeric field in any results JSON/CSV.
- Conclusion: **implemented and unit-tested, never applied to human drawings in any recorded run.** All existing
  designer-tau numbers come from the probe's `tau_designer`, and the only executed human-reference metric in a
  results table is the round-2 legacy `ref_agree`.

---------------------------------------------------------------------------------------------------------------------

## 3. Ground-truth availability (relevant to "compare against a human/reference schematic")

| Source | What it is | Status / limitations |
|---|---|---|
| Circuits-LTSpice (`data/raw/circuits_ltspice`, 131 `.asc`) | Hobby/educational LTspice drawings (filters 14, oscillators 14, amplifiers 11, AC-DC 11, transformers 4, current mirrors 2, input stages 1, ...) | Netlist is *extracted from the drawing* (`datasets.circuits_ltspice` L273-335) so names, line order and port names leak designer intent to the generator. Round-2 reader rejected **every drawing that uses a mirrored symbol** (14, "unattached pins", `datasets.fix_asc_mirror` L243-253 docstring; `test_DATA_designer_gold.py` L177-186) — i.e. the symmetric ones were systematically excluded from the 52 used in T7. Mostly board-level, few transistor-level analog IC topologies. |
| ALIGN `.const.json` (`data/raw/align_gold`) | Designer *layout* constraints | 42 files; only 4 declare symmetry; **of 33 ALIGN benchmark designs only `high_speed_comparator` has gold pairs (7)**; layout symmetry is not schematic symmetry. No ALIGN schematic drawings. |
| NSX-v1 / NSX-dev (`data/locked/nsx_v1`) | Open-source designer xschem schematics (sky130, sg13g2): 274 candidates after stage 2, 49 authors, 61 projects; plus dev pool P0; 8 cross-author near-duplicate pairs set aside for a human-human ceiling | The right GT source for transistor-level analog IC schematics. Never used: `data/nsx` absent locally (mirror not uploaded), PROJECT_STATUS says do not expand to NSX. `analyze_v3 nsx-dev` / `datasets.nsx_reference` reference-acceptance rule implemented but no output. |

---------------------------------------------------------------------------------------------------------------------

## 4. Why LLM-free ≈ LLM-intent (evidence from the metric layer)

1. **Objective is LLM-blind.** Acceptance and selection are lexicographic (K, S) with K = J + 5·hard; nothing in K/S
   rewards grouping, stage order, signal direction, symmetry or bias placement — the only things the LLM proposes.
   The LLM can only win by finding a lower-J candidate, which a same-budget strong search also finds.
2. **Shared pool.** Both arms share the rule start, refill stream, moves, label stage, constraints and budget
   (24 unique outcomes); the LLM contributes <= 3 arrangement slots. Hence 11/24 byte-identical outputs.
3. **Metric invariances.** J, X, Lw, B, WL, area are invariant to horizontal mirroring (direction normalization,
   `probe/m3/drawing.py::needs_mirror` L151-156 / `mirror_schematic` L159) and nearly invariant to semantically
   different block orders with equal crossing counts. 5T OTA: model mirrored, metrics identical.
4. **Floor/ceiling effects.** 6/24 pairs at J = 0; small circuits (5-36 devices) leave little J headroom.
5. **The single LLM-sensitive selection path is narrow.** Semantic tie-break fires only inside K-ties with
   B <= B* + 2 and ranks by x-order agreement with the *proposer's own* order (circular for the model arm, not an
   external outcome); fired 2×.
6. **The outcome on which the LLM's information was observed (tau_x vs designer, METHOD_V3 E8) was not measured** in
   R3b because ALIGN has no designer drawings; tau_mean also hides the x/y trade.
7. Truncation (2 of 12 responses) and duplicate proposals (5T) produce identical-by-construction rows.

---------------------------------------------------------------------------------------------------------------------

## 5. Do the metrics capture designer-quality schematics?

Compared against a human/reference drawing: only `reference_agreement` (round 2, run), `designer_metrics` (round 3,
not run), probe `tau_designer` (round 3 probes, server only), and VLM human-vs-machine preference (round 2, run).
Everything in production is reference-free.

Unmeasured or only weakly proxied aspects of designer quality:

| Aspect | Current coverage | Gap |
|---|---|---|
| Functional grouping (input pair, load, tail, bias, output stage as visual blocks) | none in production; ARI rows/cols (not run) is a row/column proxy, not a block metric | no block-membership agreement vs designer, no block compactness/separation metric |
| Signal flow / reading order | `conventions.signal_flow` (name-regex in/out, device centroid x; 0.92 -> 0.55 when anonymized); tau_x (not run in R3b) | no path monotonicity along `comprehension.signal_paths`, no stage-order vs designer |
| Symmetry | internal `symmetry` over the generator's own `sym_pairs` (circular; `_v` symbol loophole L277); MP F1 (not run; gold only 1 ALIGN design) | no axis-centred placement of diff pair, no symmetry of wiring |
| Canonical topology appearance (5T OTA, mirror load on top, tail at bottom, cascode stacks, cross-coupled latch) | `pmos_above_nmos`, `stack_aligned`, `flow_down` partial | no template / canonical-figure match |
| Bias network placement (bias branch at left/side, bias nets as labels) | none; J penalizes bias labels like any label | no metric; Lw counts a vbias label exactly like a crossing |
| I/O placement (inputs on left edge, outputs on right edge, supply top, ground bottom) | `rail_orientation` (per device, near-trivially satisfied), `signal_flow` device-based | no port-position-at-boundary metric |
| Label semantics (which nets designers label) | `label_f1` implemented, never run | J treats every label symbol as a defect |
| Wiring style (bends, length) | B, WL secondary in S (0.2·B, 0.001·WL) | ANCHOR B 14.0 vs human 4.8 on LTspice — largest observed human gap is in a secondary term |
| Overall human judgment | VLM preference (round 2): human > ANCHOR 88.5 % / 61 % | not repeated in round 3; human study retired; judges inconsistent |

---------------------------------------------------------------------------------------------------------------------

## 6. Weaknesses, bugs and design smells

1. `convention_score` returns **1.0 when no convention applies** (`metrics.py` L322) — small circuits score perfect.
2. Internal conventions are **circular**: `recognize`, `upper_lower`, `classify_port` are generator components;
   `classify_port` depends on env profile r2/r3 (`recognize.py` L249-255), so the metric changes with
   `N2S_PROFILE`.
3. `symmetry` counts any pair whose first symbol name ends in `_v`, or any vsrc/isrc pair, as mirrored
   (`metrics.py` L277) without checking the partner.
4. Two tau implementations (probe `tau_designer`: unquantized, scipy, >= 3 devices; WP-I `order_agreement`:
   5 px quantized, >= 2 devices) — the quoted tau numbers are not from the pre-registered metric.
5. tau, ARI and ref_agree use **bbox centres**: symbols of different heights aligned by pins/terminals (as designers
   do) produce different centre y; the reference (Weave symbols, 0.625 scale) and generated (n2s symbols) bbox
   conventions differ. Pin-anchored positions would be more faithful.
6. tau = mean(tau_x, tau_y) hides opposite-sign axis effects (E8: +0.234 / −0.208 -> +0.012).
7. LTspice reference set: board-level hobby circuits; 14 mirrored-symbol drawings excluded in round 2; netlist
   extracted from the reference leaks names/order (the "export order" content-free baseline may correlate with the
   reference layout).
8. `J` treats every label symbol as a defect and is counted per symbol (a 6-pin label net costs 6), creating the
   label-heavy filter result (Lw = 20) and penalizing designer-style bias/clock labels.
9. All production metrics are invariant to the mirror/direction decisions the LLM makes.
10. `selection_quality.filter_candidates` can raise J above the K/S anchor; the reported "J" of a selected drawing is
    therefore not the search optimum (documented, but a confound when comparing J).
11. Round-2 `analyze_v2.ok()` uses `exact_nobulk` (anonymous topology) — round-2 "exact" is not the r3 contract
    (README L26-27 acknowledges this).
12. VLM evidence: judge disagreement (gpt vs grok), high position bias for grok (19/52 AA/BB on human vs ANCHOR),
    read-back biased toward label-drawn nets (stated in `run_evals.BIAS_NOTE`).
13. Task battery (make_tasks / run_evals / stimuli) is fully implemented with a positive-control gate, but no battery
    results exist (no `data/tasks/*.jsonl`, no battery output); `prepare_reader_tasks` produced unanswered sheets.
14. Doc inconsistency: README L666 ("human study prepared, needs >= 5 raters") vs `human_study/README.md`
    (retired, never run).
15. `pipeline._evaluate_r3` supports `gt=` gold conventions (L203-208), but no runner supplies `gt`.

---------------------------------------------------------------------------------------------------------------------

## 7. Implications / suggested next steps for round 4 (for the planner; not executed)

- Make a **reference-based panel** the primary quality outcome: NSX-dev (xschem, transistor-level, sky130/sg13g2)
  with the existing reference-acceptance rule; report tau_x and tau_y separately, pin-anchored rather than
  bbox-centred; MP F1 with designer-mirrored pairs; label F1; terminal order; plus content-free and
  human-human-ceiling (`ceiling_pool`) baselines.
- Add metrics for the unmeasured aspects: block-membership agreement (ARI over designer groups / I6 stages), signal
  path monotonicity along `comprehension.signal_paths`, port-at-boundary placement, bias-branch separation, canonical
  sub-figure checks (diff pair centred on axis, load above, tail below), and a direction-sensitive score (so mirrors
  are not free).
- Re-run the LLM-vs-control comparison with an outcome the LLM can affect and the search does not optimize (e.g.,
  tau_x on NSX-dev), otherwise ties are expected by construction.
- Fix `convention_score` empty -> 1.0, the `_v` symmetry loophole, and unify the two tau implementations.
