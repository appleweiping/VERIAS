#!/bin/bash
# Round 6: after the frozen chain (r6_final.sh) and the parallel CPU-arm runner have finished:
# 1) catch up every test job deleted after a by-cause fix (all arms; finished jobs are skipped);
# 2) re-run the CPU arms of the RF pairs ALONE (their searches hit the time limit under contention);
# 3) derive the selection-policy arms again from the final plan_loop versions;
# 4) the frozen dev-split run (rules, elk, plan_loop + derived arms) for the review deck.
set -u
RUN=${RUN:-runs/r6_final}
wait_for() { for p in "$@"; do while kill -0 "$p" 2>/dev/null; do sleep 30; done; done; }
wait_for ${WAIT_PIDS:-}
while pgrep -f "^python3 scripts/r6_run_bench.py --run $RUN " > /dev/null; do sleep 30; done
SOLO=$(cat refine-logs/round6/solo_cpu_rerun.txt)
NONSOLO=$(python3 -c "import json,sys; s=set(sys.argv[1].strip().split(',')); print(','.join(p['pair_id'] for p in json.load(open('data/r6_bench/manifest.json'))['pairs'] if p['split']=='test' and p['pair_id'] not in s))" "$SOLO")
python3 scripts/r6_run_bench.py --run $RUN --arms elk,plan_loop,review,direct_loop --split test --workers 3
python3 scripts/r6_run_bench.py --run $RUN --arms rules,rules_fix,rules_x2 --ids "$NONSOLO" --workers 3
SUB=$(cat refine-logs/round6/ablation_subset.txt)
python3 scripts/r6_run_bench.py --run $RUN --arms plan_loop_noimg,plan_loop_norules,plan_loop_nobrief,plan_loop_tcl,direct --ids $SUB --workers 3
python3 - "$RUN" "$SOLO" <<'PY'
import shutil, sys
from pathlib import Path
run, ids = Path(sys.argv[1]), sys.argv[2].strip().split(",")
for p in ids:
    for arm in ("rules", "rules_fix", "rules_x2"):
        d = run / p / arm
        if d.exists():
            shutil.rmtree(d)
print("solo re-run of", ids)
PY
python3 scripts/r6_run_bench.py --run $RUN --arms rules,rules_fix,rules_x2 --ids "$SOLO" --workers 1
python3 scripts/r6_reselect.py --run $RUN --from plan_loop --arms plan,plan_loop_housesel,plan_loop_last
echo R6_POST_TEST_DONE
python3 scripts/r6_run_bench.py --run runs/r6_dev_final --arms rules,elk,plan_loop --split dev --workers 4
python3 scripts/r6_reselect.py --run runs/r6_dev_final --from plan_loop --arms plan,plan_loop_housesel,plan_loop_last
echo R6_DEV_DONE
