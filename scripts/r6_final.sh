#!/bin/bash
# Round 6 evaluation on the test split, then the dev split (run from the repository root after
# `source scripts/env_local.sh`). Every step is resumable (finished or locked jobs are skipped).
#   lane A (model arms):  plan_loop -> review, direct_loop -> ablations on the stratified subset
#   lane B (CPU arms):    rules, elk -> rules_fix, rules_x2   (RF pairs: CPU arms run ALONE afterwards, their
#                         searches are bounded by wall-clock time)
#   then: derived arms (plan, plan_loop_housesel, plan_loop_last from plan_loop; rules_redraw from rules_fix),
#   re-verification of every delivered drawing with the final code, and the dev split (rules, elk, plan_loop).
set -u
RUN=${RUN:-runs/r6_final}
LOGS=${LOGS:-/tmp/claude-0/r6/logs}
mkdir -p "$LOGS"
SUB=$(cat refine-logs/round6/ablation_subset.txt)
SOLO=$(cat refine-logs/round6/solo_cpu_rerun.txt)
NONSOLO=$(python3 -c "import json,sys; s=set(sys.argv[1].strip().split(',')); print(','.join(p['pair_id'] for p in json.load(open('data/r6_bench/manifest.json'))['pairs'] if p['split']=='test' and p['pair_id'] not in s))" "$SOLO")
laneA() {
  python3 scripts/r6_run_bench.py --run $RUN --arms plan_loop --split test --workers 3
  python3 scripts/r6_run_bench.py --run $RUN --arms review,direct_loop --split test --workers 3
  python3 scripts/r6_run_bench.py --run $RUN --arms plan_loop_noimg,plan_loop_norules,plan_loop_nobrief,plan_loop_tcl,direct --ids "$SUB" --workers 3
}
laneB() {
  python3 scripts/r6_run_bench.py --run $RUN --arms rules,elk --ids "$NONSOLO" --workers 2
  python3 scripts/r6_run_bench.py --run $RUN --arms elk --ids "$SOLO" --workers 1
  python3 scripts/r6_run_bench.py --run $RUN --arms rules_fix,rules_x2 --ids "$NONSOLO" --workers 2
}
laneA > "$LOGS/laneA.log" 2>&1 &
A=$!
laneB > "$LOGS/laneB.log" 2>&1 &
B=$!
wait $A $B
python3 scripts/r6_run_bench.py --run $RUN --arms rules,rules_fix,rules_x2 --ids "$SOLO" --workers 1
python3 scripts/r6_reselect.py --run $RUN --from plan_loop --arms plan,plan_loop_housesel,plan_loop_last
python3 scripts/r6_reselect.py --run $RUN --from rules_fix --arms rules_redraw
python3 scripts/r6_reverify.py --run $RUN --workers 3
echo R6_TEST_DONE
python3 scripts/r6_run_bench.py --run runs/r6_dev_final --arms rules,elk,plan_loop --split dev --workers 4
python3 scripts/r6_reselect.py --run runs/r6_dev_final --from plan_loop --arms plan,plan_loop_housesel,plan_loop_last
python3 scripts/r6_reverify.py --run runs/r6_dev_final --workers 3
echo R6_DEV_DONE
