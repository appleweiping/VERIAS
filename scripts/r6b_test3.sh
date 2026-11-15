#!/bin/bash
# Round 6b v3: the ONE run on the fresh split test3 (scripts/r6b_test2_select.py --tag test3; test2 is validation
# data since its audit drove the v3 revision) under one frozen code version - the method v3, its component ablations
# (live: v3_noex, v3_nobrief, v3_norules, v3_noimg; derived later: v3_noloop, v3_house, v3_first), the external
# baselines (EEschematic, LLM editor scripting with / without the review loop, ELK) and the engine alone (rules).
# Run from a clean checkout of the frozen commit (code_version is stamped in every record).
#   bash scripts/r6b_test3.sh
set -u
cd "$(dirname "$0")/.."
source scripts/env_local.sh
R=${R:-runs/r6b_test3}
mkdir -p "$R"
git describe --always --dirty > "$R/code_commit.txt"
python scripts/r6_run_bench.py --run $R --split test3 --workers ${WM:-4} \
  --arms v3,v3_noimg,v3_noex,v3_nobrief,v3_norules > $R.model.log 2>&1 &
python scripts/r6_run_bench.py --run $R --split test3 --workers ${WE:-3} \
  --arms direct,direct_loop,eeschematic > $R.ext.log 2>&1 &
python scripts/r6_run_bench.py --run $R --split test3 --workers 1 --arms rules,elk > $R.cpu.log 2>&1 &
wait
echo R6B_TEST3_RUN_DONE >> $R.launch.log
