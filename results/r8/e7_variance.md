# E7: run-to-run variance at r8-freeze (EXPERIMENT_PROTOCOL "E5 backbones and E7 run-to-run variance")

Pairs: test_e7_50 (the first 50 pairs of test_ablation in sha256(id) order; 25 simple, 20 medium, 5 complex).
Runs: the main test run (runs/r8_freeze) and two repeats with fresh caches, so every call is live
(runs/r8_e7_rep1, runs/r8_e7_rep2). Model: Claude Opus 5.5. All 300 runs are deliverable; no infrastructure failure.

| arm | run means (main, rep1, rep2) | per-pair SD of DF-X: mean / median / max | SD of the run mean |
|---|---|---|---|
| ours (llm_draft) | 0.752 / 0.723 / 0.737 | 0.050 / 0.040 / 0.296 | 0.012 |
| LLM-direct | 0.695 / 0.725 / 0.715 | 0.062 / 0.042 / 0.296 | 0.013 |

**Ours − LLM-direct.**

| run | difference | Wilcoxon p |
|---|---|---|
| main | +0.057 | 0.007 |
| rep1 | −0.002 | 0.96 |
| rep2 | +0.022 | 0.17 |
| average of the three runs per pair | +0.026 [+0.006, +0.047], 30 W / 17 L | 0.033 |

**Reading.**
- One draft varies by about 0.05 DF-X per pair, and so does LLM-direct. On 50 pairs a single run can reverse the sign
  of a 0.03 difference.
- The three-run average (+0.026) agrees with the pre-registered 573-pair estimate (+0.030 [+0.020, +0.040]).
- The run-mean SD of 0.012 at 50 pairs scales to about 0.004 at 573 pairs, well inside that interval.
- The main run's +0.057 on these 50 pairs was a high draw.
