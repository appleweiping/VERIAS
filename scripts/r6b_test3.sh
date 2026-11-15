#!/bin/bash
# Round 6b v4: the ONE run on the fresh split test3 (scripts/r6b_test2_select.py --tag test3; test2 is validation
# data since its audit drove the v3 revision) under one frozen code version - the method v4 (v3 + script finishing),
# its component ablations (live: v4_noex, v4_nobrief, v4_norules, v4_noimg; derived later: v4_nofinish, v4_noloop,
# v4_house, v4_first), the external baselines (EEschematic, LLM editor scripting with / without the review loop, ELK)
# and the engine alone (rules). Run from a clean checkout of the frozen commit (code_version is stamped in every
# record). After a usage-limit stop (STOPPED_USAGE_LIMIT in the run; the stopped jobs are in _ratelimited/): wait for
# the reset, remove the marker and start the script again - finished jobs are skipped.
#   bash scripts/r6b_test3.sh
set -u
cd "$(dirname "$0")/.."
source scripts/env_local.sh
R=${R:-runs/r6b_test3}
mkdir -p "$R"
git describe --always --dirty > "$R/code_commit.txt"
python scripts/r6_run_bench.py --run $R --split test3 --workers ${WM:-4} \
  --arms ${ARMS_MODEL:-v4,v4_noimg,v4_noex,v4_nobrief,v4_norules} >> $R.model.log 2>&1 &
python scripts/r6_run_bench.py --run $R --split test3 --workers ${WE:-3} \
  --arms direct,direct_loop,eeschematic >> $R.ext.log 2>&1 &
python scripts/r6_run_bench.py --run $R --split test3 --workers 1 --arms rules,elk >> $R.cpu.log 2>&1 &
wait
echo R6B_TEST3_RUN_DONE >> $R.launch.log
