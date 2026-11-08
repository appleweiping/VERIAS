#!/bin/bash
# Round 6 frozen evaluation (run from the repository root after `source scripts/env_local.sh`). Every step is
# resumable (finished or locked jobs are skipped), so the script can be re-started at any time.
# Order: model-free arms first (engineering / search / baselines), then model arms, then ablations on the subset.
# WAIT_PIDS: runners started by hand that must finish before the next step that would compete with them.
set -u
RUN=${RUN:-runs/r6_final}
W_CPU=${W_CPU:-3}
W_LLM=${W_LLM:-4}
SUB=${SUB:-$(cat refine-logs/round6/ablation_subset.txt)}
wait_for() { for p in "$@"; do while kill -0 "$p" 2>/dev/null; do sleep 30; done; done; }
wait_for ${WAIT_CPU_PIDS:-}
python3 scripts/r6_run_bench.py --run $RUN --arms rules,elk --split test --workers $W_CPU
wait_for ${WAIT_LLM_PIDS:-}
python3 scripts/r6_run_bench.py --run $RUN --arms plan_loop --split test --workers $W_LLM
# plan / plan_loop_housesel / plan_loop_last: same loop, prompts and replay cache as plan_loop, only the delivered
# version differs -> derived exactly from plan_loop's kept versions (scripts/r6_reselect.py docstring)
python3 scripts/r6_reselect.py --run $RUN --from plan_loop --arms plan,plan_loop_housesel,plan_loop_last
python3 scripts/r6_run_bench.py --run $RUN --arms review,direct_loop --split test --workers $W_LLM
python3 scripts/r6_run_bench.py --run $RUN --arms rules_fix,rules_x2 --split test --workers $W_CPU
python3 scripts/r6_run_bench.py --run $RUN --arms plan_loop_noimg,plan_loop_norules,plan_loop_nobrief,plan_loop_tcl,direct --ids $SUB --workers $W_LLM
echo R6_FINAL_DONE
