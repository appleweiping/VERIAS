# Where round 7 stopped (2026-11-18, paused by the user for usage limits)

Dev branch `claude/netlist2schematic-refactor-ibuvmv`. Nothing new was started after the pause. Jobs that were already
running were left to finish.

## Running at the pause
- **Readability workflow** (engine changes C1–C9, worktree `/home/user/n2s_read`, branch `r7-readability`).
  - Steps s1–s6 are accepted. s7 (supply-like rails) is in progress; s8, the review, the fixes and the final gate
    remain.
  - When it is done, merge it into the dev branch. Watch the conflicts in `tools.py` / `brief.py` and the house-rule
    text proposals.
- **Brief diagnosis workflow.** It asks why brief v2 is neutral. Its scratch output is in the session scratchpad,
  `brief_verdict/`.
  - Its verdict decides: drop the brief text, redesign it as brief v3, or keep it.
- **EEschematic dev_probe30 run** at 594528a4, `PYTHONHASHSEED=0`, from `/home/user/n2s_run`, into
  `runs/r7_594528a4`.
  - Each pair takes about 1 h and 45–150 calls. Every pair so far is a genuine failure (shorts).
  - Re-running it replays from `runs/r7/llm_cache`.

## Results so far
- **Brief check, live** (`results/r7/dev_probe30_brief_check.md`):

  | Brief | DF-X v2 |
  |---|---|
  | v2 | 0.691 |
  | v1 | 0.673 |
  | none | 0.689 |

  - The v2 − none difference is +0.003, not significant. So the brief is neutral and must be redesigned or removed.

## Next steps, in order
1. Merge the readability workflow.
2. Decide the brief from the diagnosis.
3. Decide C, B′, R4, the arrangement checks and W_ARRANGEMENT under the component rule. Re-measure them offline on
   the merged engine first, then record the decision in EXPERIMENT_PROTOCOL "Components of the method".
4. Pre-register EEschematic's test subset from its measured cost.
5. Run dev_confirm90 with all arms at one commit.
6. Val60 go/no-go (`data/r7_bench/VAL_SUBSETS.json`).
7. Freeze, then the test run (`test_llm` 573, `test_ablation` 150).
8. Tables, PPT (`scripts/r7/make_deck.py --root`), paper (`paper/r7/`), README.

**Cost note.** A full-loop draft call takes 2–19 min and 7k–59k output tokens. Size the concurrency and the plan to
the subscription's limits before the 90-pair and test runs.
