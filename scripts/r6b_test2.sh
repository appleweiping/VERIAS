#!/bin/bash
# Round 6b v2: the ONE run on the fresh locked split test2 (48 pairs) under one frozen code version - the method v2,
# its component ablations (live: v2_noex, v2_nobrief, v2_norules, v2_noimg; derived later: v2_noloop, v2_house,
# v2_first), the external baselines (EEschematic, LLM editor scripting with / without the review loop, ELK) and the
# engine alone (rules). Run from a clean checkout of the frozen commit (code_version is stamped in every record).
#   TAG=r6b-v2-final bash scripts/r6b_test2.sh
set -u
cd "$(dirname "$0")/.."
source scripts/env_local.sh
R=${R:-runs/r6b_test2}
mkdir -p "$R"
git describe --always --dirty > "$R/code_commit.txt"
python scripts/r6_run_bench.py --run $R --split test2 --workers ${WM:-4} \
  --arms v2,v2_noimg,v2_noex,v2_nobrief,v2_norules > $R.model.log 2>&1 &
python scripts/r6_run_bench.py --run $R --split test2 --workers ${WE:-3} \
  --arms direct,direct_loop,eeschematic > $R.ext.log 2>&1 &
python scripts/r6_run_bench.py --run $R --split test2 --workers 1 --arms rules,elk > $R.cpu.log 2>&1 &
wait
echo R6B_TEST2_RUN_DONE >> $R.launch.log
