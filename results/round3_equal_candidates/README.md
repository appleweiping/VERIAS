# Equal actual candidate-count supplement

This is a **post-hoc, count-only sensitivity check** of the frozen ALIGN pilot,
not a replacement for its main matched-cap results. The fixed scope is DEV4 ×
seed blocks 0/100 × `anchor_v3` / `anchor_v3_twinE`: eight pairs, sixteen outputs.
All four saved DeepSeek plans are reused; this supplement made **zero API calls**.

## Result

All 16 actual saved drawings pass the full semantic certificate. `visible_full`
passes for 8/16: the oscillator and biased OTA retain their visibility findings.
The LLM arm has one lower-J result, six ties, and one higher-J result. Mean J is
2.000 versus 2.125 for twinE, a mean paired difference of −0.125. This small,
previously observed development sample does not establish a general LLM benefit.

| Circuit | Seed | Unique ANCHOR / twinE | Included N each | J ANCHOR / twinE |
|---|---:|---:|---:|---:|
| five_transistor_ota | 0 | 4 / 6 | 4 | 0 / 0 |
| five_transistor_ota | 100 | 4 / 6 | 4 | 0 / 0 |
| linear_equalizer | 0 | 19 / 20 | 19 | 2 / 1 |
| linear_equalizer | 100 | 19 / 20 | 19 | 2 / 2 |
| ring_oscillator | 0 | 17 / 21 | 17 | 2 / 2 |
| ring_oscillator | 100 | 17 / 21 | 17 | 2 / 2 |
| telescopic_ota_with_bias | 0 | 28 / 28 | 28 | 5 / 5 |
| telescopic_ota_with_bias | 100 | 25 / 25 | 25 | 3 / 5 |

Both arms are selected from **133 candidates in total**, after truncation. Before
truncation, ANCHOR has 133 distinct candidates and twinE has 147. No sample,
candidate, or failed certificate is dropped based on its result.

| Mean saved-output metric | ANCHOR | twinE |
|---|---:|---:|
| Crossings X | 2.000 | 2.125 |
| Replacement label symbols Lw | 0 | 0 |
| Bends | 28.625 | 27.125 |
| Wire length | 8008.75 | 7463.75 |
| Area | 1423950 | 1300675 |
| Full search seconds, excluding original API latency | 67.039 | 71.064 |

The time column is descriptive: neither wall time nor adaptive search history
is equalized by this experiment. Runtime varies with concurrent server load and
process imports. All selected drawings have Lw=0, so here J=X+Lw equals X.

## Exact procedure and checks

1. Extract the original `frozen_runtime.tar.gz` into a separate directory; verify
   every listed source hash. Use the original strict raw-input loader, plans,
   seeds, production configuration, and count-matched soft-pair control.
2. Run each complete arm with `run_method(..., keep_pool=True)`, using an
   independent context and evaluator. Keep every actual `Cand`, including its
   state, routed schematic, full evaluation, and parent index.
3. Deduplicate by `(placement_hash, sorted labels)` in first-occurrence order,
   including unsuccessful candidates. Set N to the smaller unique count, and
   take the first N unique candidates in each arm. No score is consulted for N.
4. Use the original `Pool.select` with each arm's original direction and semantic
   order, followed by the original `normalize`. Save the actual draw.io output
   and evaluate its parsed geometry, attributes, bindings, cards, and display.
5. Persist all intact candidates plus configuration, order, and direction in
   `*.candidates.pkl.gz`. Reload them and repeat the original selection without
   rerouting. This passes **16/16**, including exact selected index/tie metadata.
   Search-context solver caches are omitted because their OR-Tools objects are
   not serializable; no candidate or selection input is omitted.

Independent trace checks confirm first-occurrence truncation, equal N, and
selected-index membership for **16/16** arms. All **32** drawing/object checksums
match. The untruncated reruns reproduce all **16/16** available corresponding
primary rows for J/X/Lw/B/WL/area, evaluation counts by stage, placement hash,
labels, and final mirroring. See `SUMMARY.json` and the retained primary snapshot.

The frozen reader has a local input-text shadowing defect. Saved-file verification
therefore reads the actual bytes with `scene=False`, creates the scene directly
from those same bytes, and calls the complete public r3 evaluator with
`via_drawio=False`. This affects only the supplement's final saved-file check;
candidate generation, scores, selection, normalization, and engine files are
unchanged. The independent reader-only replay in `postfreeze_reader_replay.json`
confirms **16/16** saved certificates and geometry measurements are unchanged.

This uses the original, pre-soft-constraint-fix engine, hash
`b81aebde64119aa506464f5053c0d55aadb2004646d5fbe6bb380ec8e455521c`.
It must not be combined with results produced by a later engine. All DEV4 plans
request zero soft-pair edits, but the original production matching code is still
used. The full adaptive searches run before truncation: search histories, stage
mix, and parent candidates outside the prefix are not equalized. This comparison
isolates final selection-pool count only.

## Files and reproduction

`protocol.json` fixes all eight pairs and hashes before the supplemental searches.
`results.json` and `SUMMARY.json` contain raw and aggregate results. Each directory
under `pairs/` contains both actual drawings, full certificates and metrics, all
candidate traces, and all actual candidate objects. `provenance/` contains the
raw inputs, original plans, source manifest, source checksums, and frozen runtime.
The original main results remain unchanged.

From a checkout with the project's Python dependencies installed:

```bash
PYTHONHASHSEED=0 python scripts/compare_equal_candidates.py \
  --source-run results/round3_equal_candidates/provenance \
  --out /absolute/path/to/new_equal_candidate_run
```

The script uses exactly two worker processes and two CP-SAT workers, and refuses
changed engine/input/plan/protocol hashes. Add `--first-pair` to run only the fixed
five-transistor OTA at seed 0; rerun the same command without that flag to finish
the other seven pairs. Completed pairs are retained.

To recompute the summary and integrity/count checks without candidate generation:

```bash
python results/round3_equal_candidates/summarize.py \
  results/round3_equal_candidates \
  results/round3_equal_candidates/primary_comparison_snapshot.jsonl
```

The server execution directory is
`/media/lenovo/data2/netlist2schematic/r3/codex_20261015/equal_candidates_dev4_v2`.
The initial smoke directory without `_v2` is retained as failed serialization
evidence; the corrected script reran the same fixed first pair without changing
the sampling or selection rule.
