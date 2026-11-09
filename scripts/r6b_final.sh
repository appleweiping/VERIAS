#!/bin/bash
# Round 6b: the ONE test run (after the dev gates pass and the code is frozen at a tag). All arms, one code version,
# live model calls through the subscription, three runners (two model lanes, one CPU lane) sharing one replay cache.
#   source scripts/env_local.sh && TAG=r6b-final bash scripts/r6b_final.sh
set -eu
TAG=${TAG:?set TAG to the frozen git tag}
RUN=${RUN:-runs/r6b_final}
test -z "$(git status --porcelain -- src probe)" || { echo "uncommitted changes under src/probe: freeze first"; exit 1; }
test "$(git rev-parse HEAD)" = "$(git rev-parse "$TAG^{commit}")" || { echo "HEAD is not $TAG"; exit 1; }
# round 6b (dev M7): the method is plan_loop (its first version is the derived arm 'plan': Claude plans; plan_loop:
# Claude plans + checks and revises on the saved drawing); component ablations: no picture / plain picture / no house
# rules / no brief / exemplars added / four independent samples instead of the loop / no model (rules); EXTERNAL
# baselines: EEschematic (ISCAS 2026), LLM direct editor scripting with and without the check loop, ELK layered.
MODEL_ARMS=${MODEL_ARMS:-plan_loop,plan_loop_noimg,plan_loop_plainimg,plan_loop_norules,plan_loop_nobrief,plan_loop_ex,plan_bo4}
EXT_ARMS=${EXT_ARMS:-eeschematic,direct,direct_loop}
CPU_ARMS=${CPU_ARMS:-rules,elk}
python scripts/r6_run_bench.py --run $RUN --split test --workers 3 --arms $MODEL_ARMS > $RUN.model.log 2>&1 &
python scripts/r6_run_bench.py --run $RUN --split test --workers 2 --arms $EXT_ARMS > $RUN.ext.log 2>&1 &
python scripts/r6_run_bench.py --run $RUN --split test --workers 1 --arms $CPU_ARMS > $RUN.cpu.log 2>&1 &
wait
echo R6B_FINAL_RUN_DONE
