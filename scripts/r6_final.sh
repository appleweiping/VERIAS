#!/bin/bash
# Round 6 frozen evaluation (run from the repository root after `source scripts/env_local.sh`).
# Order: model-free arms first (engineering / search / baselines), then model arms, then ablations on the subset.
set -u
RUN=${RUN:-runs/r6_final}
W_CPU=${W_CPU:-3}
W_LLM=${W_LLM:-5}
SUB=${SUB:-$(cat refine-logs/round6/ablation_subset.txt)}
python3 scripts/r6_run_bench.py --run $RUN --arms rules,elk --split test --workers $W_CPU
python3 scripts/r6_run_bench.py --run $RUN --arms plan_loop --split test --workers $W_LLM
python3 scripts/r6_run_bench.py --run $RUN --arms plan,plan_loop_housesel,plan_loop_last --split test --workers $W_LLM
python3 scripts/r6_run_bench.py --run $RUN --arms review,direct_loop --split test --workers $W_LLM
python3 scripts/r6_run_bench.py --run $RUN --arms rules_fix,rules_x2 --split test --workers $W_CPU
python3 scripts/r6_run_bench.py --run $RUN --arms plan_loop_noimg,plan_loop_norules,plan_loop_nobrief,plan_loop_tcl,direct --ids $SUB --workers $W_LLM
echo R6_FINAL_DONE
