# Test results of the revised framework (v2) on the fresh locked split test2 (48 pairs)

One run (runs/r6b_test2) of every method under one frozen code version (commit be248da, local tag r6b-v2-final,
code_version t10d5a770ec1d): our method `v2` (brief + house rules + 2 retrieved designer exemplars; 4 independent
floor plans; consensus selection; review loop on the saved drawing), its live ablations (v2_noimg, v2_noex,
v2_nobrief, v2_norules), its derived ablations (v2_noloop = the consensus sample, v2_house = the best house score
among the samples, v2_first = the first sample; scripts/r6_reselect.py), the external baselines (EEschematic, LLM
editor scripting `direct` and with the check-and-fix loop `direct_loop`, ELK layered drawing) and the engine alone
(`rules`). The split and the protocol: data/r6_bench/TEST2_*.json and refine-logs/round6b/HANDOFF.md section 4.

Run notes: the subscription's 5-hour usage limit stopped the run at 18:32 UTC; the runner moved the 14 jobs whose
calls returned the limit message to runs/r6b_test2/_ratelimited/ and stopped; all were re-run after the reset. Two
restarted runners took one job (ag_867 / v2_noex) at the same moment; it was re-run alone (the raced directory is
runs/r6b_test2/_race/) and the runner's lock is atomic since.

Files: summary.json (every number of the paper tables; scripts/r6b_make_tables.py), eval_test2.jsonl (every version),
metrics_test2.jsonl + .summary.json (checker v3), compare_{DF,warnings,crossings}.md (paired, bootstrap CIs),
report_test2.md (by dataset / type / complexity), fidelity_audit.json, loop_stats.md, pref/ (blind pairwise audit).
