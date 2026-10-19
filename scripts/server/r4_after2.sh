#!/usr/bin/env bash
# Round-4 post-processing, after r4_after.sh (seed-200 R3b replay + pool analysis) reports AFTER_DONE.
# Frozen scripts run from the repo checkout; the two new analysis scripts (r4_score_review, r4_make_tables) from dev/.
set -uo pipefail
N=/root/autodl-tmp/n2s
until grep -q AFTER_DONE $N/logs/r4_after.log 2>/dev/null; do sleep 60; done
cd $N/repo
source $N/env_seeta.sh
export PYTHONPATH=$PWD/src:$PWD:$PWD/scripts
F=$N/runs/r4_final
O=$N/results_r4
mkdir -p $O
python scripts/r4_reselect.py --run $N/runs/r4_pools --intent rules --tag rules --split all > $O/reselect_rules.log 2>&1
python scripts/r4_summarize.py --config $N/dev/r4_summary_config.json --out $O/summary > $O/summary.log 2>&1
python $N/dev/scripts/r4_score_review.py --run $F/review --split all --refs $PWD/data/raw/align_reference_schematics/annotations > $O/review.log 2>&1
python $N/dev/scripts/r4_make_tables.py --summary $O/summary.json --pools $N/runs/r4_pools --designer $F/designer \
  --review $F/review --lvs $F/lvs_designer/lvs.jsonl $F/lvs_review/lvs.jsonl --out $O/tables > $O/tables.log 2>&1
echo AFTER2_DONE
