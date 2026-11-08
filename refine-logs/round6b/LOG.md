# Round 6b log (dev-only readability, open defects, one framework)

Request (2026-11-08, user): fix complex-drawing readability and the known defects on the DEV split first; PPT and
paper wait until framework and experiments are complete; no subscription-vs-API comparison; make the no-API and the
API paths one framework. Plan: `/root/.claude/plans/nifty-popping-globe.md` (copied into HANDOFF when written).

Protocol: engine-only stages re-draw the round-6 dev model replies (replay cache `runs/r6_dev_final/model_cache`,
read-only, no model call) with `runs/r6b_dev/run_stage.sh STAGE ARMS`; every stage and the baseline are re-scored by
the CURRENT checker (`scripts/r6b_metrics.py`) and compared with `scripts/r6b_gate.py`. Test split untouched.

## 2026-11-08
- Checker v2 (`checks.review_doc`): R7 text findings once per (owner, other) pair with kinds and boxes; R3 accepts a
  horizontal mirror axis (SC-filter halves); L1 (port on a gate bar), L3 (all-label fallback, from the version's
  engine rung), L4 (series stack split over columns) checked; metrics area/device, fill, port-edge misses, R7 kinds.
  Score: sparseness term 0.3 per 10k units^2/device above 30k (round 6: 1e-6 tie-breaker only).
- Baseline re-scored (results/r6b/base_dev.jsonl): plan DF .729 W 7.73 R7 5.0; plan_loop .732 W 5.91 R7 3.55;
  rules .593 W 9.09 R7 5.27. Median area/device: plan 56k, plan_loop 63k, rules 33k.
- Cause 1 (all engine arms): the draw.io reader rebuilt net labels without flipH/flipV, so every saved label ran
  right/up from its anchor, over the device the engine had kept it away from (ag_1049: 36/36 labels unflipped).
  Fixed in `drawio.read_drawio` (orientation from the text alignment; anchor unchanged). Test fails before / passes.
- Cause 2: house device text at a fixed 4-line anchor (`_text_anchor(sym, 4)`), lines > 3 merged, label font larger
  than the engine's reserved box. Now `house.engine_text_anchor`: text records at the engine's `_label_box` (real
  line count, n2s_label_dy), one record per line at the engine line pitch; net labels at 12 units.
- Stage s1_text (plan arm, both fixes): R7 5.0 -> 0.09, warnings 7.73 -> 2.82, DF/exactness/crossings unchanged
  (geometry identical). Comparators W 6.0 -> 1.4; SC filters 22 -> 9.7; complex 23.5 -> 9.0.
- Environment slip caught: a stage launched without `scripts/env_local.sh` had Netgen UNAVAILABLE (fails closed);
  r6_run_bench.py now refuses to start without N2S_NETGEN / PYTHONHASHSEED=0.
- Compact columns (`realize._compact_columns`, Repr.compact): columns spaced by their own body+text extents plus a
  wire channel, empty plan columns become channels, gaps palindromic across mirrored pairs. Alone (s2): area -16%
  but ex_high_speed_comparator lost its clk labels (rollback, +4 crossings, DF .976 -> .833) and i2n_039 +4 crossings.
- Variant choice (`Engine.draw_plan(scorer=...)`, `Session.score_draft`): uniform and compact variants of the same
  slots, kept = certified, no fallback, fewest fidelity problems (rollbacks ...), then lowest house score from an
  in-memory house review (`xs.read.parse_sch(symbols=...)`, `checks.review_doc`). s3 vs s1: DF equal, warnings equal,
  crossings 1.5 -> 1.45, median area/device 56k -> 46.6k (-17%). All 22 exact.
- Regression check: tests/round3 + round4 give the identical 136 failing/erroring tests before and after (pre-existing,
  environmental); tests/round6 + round6b 33 passed.
