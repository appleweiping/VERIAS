# Round 6b v4 - development check of script finishing

Development data only (the 24 audit pairs of results/r6b/v3dev; dev + original test splits). Arm `plan_ex_p3f` =
the pinned plan_ex first plan drawn by the v3 engine (= `plan_ex_p3`) + up to two rounds of script finishing (the
model edits the engine's exact drawing in the editor drawing format; every revision built and verified by xschem).
Run: runs/r6b_v4dev/f (cache runs/r6b_v4dev/cache, mode replay_plan), 24/24 exact; 20 sessions revised, 4 accepted
the engine drawing; every revision exact.

`metrics_finish.jsonl` vs plan_ex_p3 (results/r6b/v3dev/metrics_v3_vs_v2_engine.jsonl), 24 pairs: DF .718 -> .720,
house warnings 2.21 -> 2.00, crossings 4.29 -> 3.04, bends 34.1 -> 27.2, area per device -13 %.

Blind pairwise audits (two judges per pair, X/Y swapped, official drawing shown, method names hidden):

| audit | official arrangement (finished / tie / other) | readability | acceptable (both judges) |
|---|---|---|---|
| finished vs unfinished, same plan (`pref_finish_vs_nofinish`) | 14 / 8 / 2 | 18 / 5 / 1 | 18 vs 12 |
| finished (one plan, no loop) vs direct_loop (`pref_finish_vs_direct_loop`) | 11 / 3 / 10 | 8 / 5 / 11 | 11 vs 9 |

For comparison, the unfinished v3 drawing vs direct_loop was 8 / 2 / 14 and 5 / 3 / 16 (results/r6b/v3dev).
Remaining complaints about the finished drawings (complex circuits): wires looping under the whole drawing,
stair-step cross-coupling, sparse or very wide layouts, ports left inside - the next check (`plan_ex_p3f3`) states
these as a designer checklist in the finishing prompt and allows three rounds.
