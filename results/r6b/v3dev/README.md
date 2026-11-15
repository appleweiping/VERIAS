# Round 6b v3 - development check of the presentation revision (after the test2 blind audit)

Development data only (dev + original test = 118 pairs; the blind audits use 24 of them, `devjudge` ids in the
batch files). The first plans are the pinned plan_ex replies of runs/r6b_v2dev/e1 (replay_tag), so the two arms
differ only in the engine's presentation:

* `plan_ex_p2` - the v2 engine (standalone edge pins joined by labels, no loop-avoiding variants);
* `plan_ex_p3` - the v3 engine (ports wired to their nets, outer-band routing variants, house checks v4 steering
  the choice among the engine's variants).

`metrics_v3_vs_v2_engine.jsonl` (scripts/r6b_metrics.py, 118 pairs, all exact in both): DF .730 vs .729,
house warnings 3.61 -> 2.08, labels 1.87 -> 1.12, crossings 2.48 -> 2.91, bends 22.7 -> 24.1.

Blind pairwise audits (scripts/r6b_pref_batches.py + scripts/workflows/r6b_pref_audit.js, two Claude judges per
pair with X/Y swapped, the official drawing shown, method names hidden; summaries by scripts/r6b_pref_aggregate.py):

| audit | official arrangement (v3 / tie / other) | readability | acceptable (both judges) |
|---|---|---|---|
| v3 vs v2 engine (`pref_v3_vs_v2`) | 17 / 3 / 4 | 17 / 3 / 4 | 17 vs 8 |
| v3 (one plan, no loop) vs direct_loop (`pref_v3_vs_direct_loop`) | 8 / 2 / 14 | 5 / 3 / 16 | 8 vs 15 |

Decision: v3's presentation replaces v2's (clear win on the same plans, also on complex circuits 6-1-1). The
editor-scripting baseline is still preferred on medium circuits, which led to the v4 component (script finishing).
