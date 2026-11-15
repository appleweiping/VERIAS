# Frozen round-6b run on the original test split (runs/r6b_final, code r6b-final / 1d01510)

This split became DEVELOPMENT data after this run (refine-logs/round6b/HANDOFF.md section 4): the run diagnosed the
framework, the revised framework v2 was developed from it, and v2 is measured on the fresh locked split test2
(results/r6b/test2). Nothing here is a test result of v2.

Caveat - external baselines: on 2026-11-15 the subscription's 5-hour usage limit stopped every model call between
about 12:15 and 14:00 UTC. Jobs whose calls returned the limit message were moved to runs/_ratelimited/r6b_final/
(155 jobs). Our arms were re-run (complete: 96/96 for every arm except plan_loop_nobrief, whose cdb_rf_oscillator job
fails deterministically - a 38000-pixel one-row drawing crashed the renderer, fixed in v2). The external arms were NOT
re-run (32 direct, 34 direct_loop, 25 eeschematic jobs): in these files they count as missing, so their exact counts
(direct 60/96, direct_loop 61/96, eeschematic 10/96) understate them; compare on both-exact pairs only.

Files: eval_test.jsonl (r6_evaluate, every version), metrics_test.jsonl + .summary.json (r6b_metrics, checker v3),
compare_{DF,warnings,crossings}.md (paired, bootstrap CIs), report_test.md (by dataset / type / complexity),
fidelity_audit.json, loop_stats.md.
