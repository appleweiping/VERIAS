#!/bin/bash
# Round 6b: the ONE test run (after the dev gates pass and the code is frozen at a tag). All arms, one code version,
# live model calls through the subscription, three runners (two model lanes, one CPU lane) sharing one replay cache.
#   source scripts/env_local.sh && TAG=r6b-final bash scripts/r6b_final.sh
set -eu
TAG=${TAG:?set TAG to the frozen git tag}
RUN=${RUN:-runs/r6b_final}
test -z "$(git status --porcelain -- src probe)" || { echo "uncommitted changes under src/probe: freeze first"; exit 1; }
test "$(git rev-parse HEAD)" = "$(git rev-parse "$TAG^{commit}")" || { echo "HEAD is not $TAG"; exit 1; }
MODEL_ARMS=plan_loop,plan_loop_planonly,plan_loop_noimg,plan_loop_norules,plan_loop_nobrief,plan_bo4,direct,direct_loop
CPU_ARMS=rules,rules_fix,review,elk,rules_x2
python scripts/r6_run_bench.py --run $RUN --split test --workers 2 --arms $MODEL_ARMS > $RUN.model1.log 2>&1 &
sleep 60
python scripts/r6_run_bench.py --run $RUN --split test --workers 2 --arms $MODEL_ARMS > $RUN.model2.log 2>&1 &
python scripts/r6_run_bench.py --run $RUN --split test --workers 2 --arms $CPU_ARMS > $RUN.cpu.log 2>&1 &
wait
echo R6B_FINAL_RUN_DONE
