#!/usr/bin/env bash
# Round 4, 2026-10-19: after r4_portbar.sh, paper tables and the node-name check on the re-run drawings.
#   bash scripts/server/r4_portbar_after.sh > /root/autodl-tmp/n2s/logs/r4_portbar_after.log 2>&1
# The Reviewer was not re-run (it needs new LLM calls), so its table rows and LVS come from the frozen run.
set -uo pipefail
N=/root/autodl-tmp/n2s
until grep -q PORTBAR_DONE $N/logs/r4_portbar.log 2>/dev/null; do sleep 60; done
source $N/env_seeta.sh
cd $N/repo
export PYTHONPATH=$PWD/src:$PWD:$PWD/scripts
O=$N/results_r4_portbar
R=$N/runs
python scripts/r4_make_tables.py --summary $O/summary.json --pools $R/r4_pools --designer $R/r4_portbar/designer \
  --review $R/r4_final/review --lvs $R/r4_portbar/lvs_designer/lvs.jsonl $R/r4_final/lvs_review2/lvs.jsonl \
  --out $O/tables > $O/tables.log 2>&1
python scripts/server/r4_test_node_names.py $O/node_names $R/r4_portbar/designer > $O/node_names.log 2>&1
tail -3 $O/node_names.log
echo FOLLOWUP_DONE
