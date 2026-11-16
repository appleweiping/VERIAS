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

## Checklist finishing (`plan_ex_p3f3`, the v4 setting) - runs/r6b_v4dev/f3

The finishing prompt states the designer checklist (no wire loops around the drawing, straight cross-coupled and
bus nets, compact, ports at the edge where the signal enters, no text collisions, mirrored halves) and allows up to
three rounds. 24/24 exact; 19 sessions revised (15 of them twice or more), 5 accepted the engine drawing.
`metrics_checklist.jsonl`: DF .721, warnings 1.54 (plain finishing 2.00, engine 2.21), crossings 3.21, bends 27.8,
area per device -20 % vs the engine drawing.

| audit | official (checklist / tie / other) | readability | acceptable (both judges) |
|---|---|---|---|
| checklist vs plain finishing (`pref_checklist_vs_finish`) | 12 / 5 / 7 | 12 / 7 / 5 | 16 vs 13 |
| checklist (one plan, no loop) vs direct_loop (`pref_checklist_vs_direct_loop`) | 8 / 5 / 11 | 9 / 5 / 10 | 11 vs 10 |

Decision: v4 = v3 + checklist finishing (up to three rounds); frozen at d46757d (local tag r6b-v4-final) and run
once on test3. On these 24 development pairs one finished plan is level with the scripted baseline within judge
noise (the two finishing variants vs direct_loop: 11-3-10 / 8-5-11 and 8-5-11 / 9-5-10), while the engine drawing
alone was clearly behind (8-2-14 / 5-3-16); v4 adds four plan samples, consensus and the review loop before
finishing. Complex circuits remain the weak spot for readability (1-1-6 here).
