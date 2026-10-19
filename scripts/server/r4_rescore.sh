#!/usr/bin/env bash
# Round 4: recompute every reference-based score after the human audit of ALIGN-Ref (scripts/r4_apply_audit.py).
# Only scoring re-runs: the search outputs (candidate pools, selections) are the frozen ones; nothing is regenerated.
# Run from the repository checkout on the server: bash scripts/server/r4_rescore.sh
set -uo pipefail
N=/root/autodl-tmp/n2s
source $N/env_seeta.sh
export PYTHONPATH=$PWD/src:$PWD:$PWD/scripts
R=$N/runs
O=$N/results_r4
L=$PWD/results/round4_llm
python scripts/r4_analyze_pools.py --run $R/r4_final/designer --split all > $O/rescore_designer.log 2>&1 &
python scripts/r4_analyze_pools.py --run $R/r4_final/anon --split all --rename $L/anon_inputs > $O/rescore_anon.log 2>&1 &
python scripts/r4_analyze_pools.py --run $R/r4_pools --split all > $O/rescore_pools.log 2>&1 &
python scripts/r4_analyze_pools.py --run $R/r4_e3 --split all > $O/rescore_e3.log 2>&1 &
python scripts/r4_analyze_pools.py --run $R/r4_var/designer --split all > $O/rescore_var.log 2>&1 &
python scripts/r4_analyze_pools.py --run $R/r4_rulesabl --split all > $O/rescore_rulesabl.log 2>&1 &
wait
python scripts/r4_reselect.py --run $R/r4_pools --intent rules --tag rules --split all > $O/reselect_rules.log 2>&1
python scripts/r4_summarize.py --config scripts/server/r4_summary_config.json --out $O/summary > $O/summary.log 2>&1
python scripts/r4_summarize.py --config scripts/server/r4_e3_config.json --out $O/e3_summary > $O/e3.log 2>&1
python scripts/r4_summarize.py --config scripts/server/r4_var_config.json --out $O/var_summary > $O/var.log 2>&1
python scripts/r4_summarize.py --config scripts/server/r4_rulesabl_config.json --out $O/rulesabl_summary \
  > $O/rulesabl.log 2>&1
python scripts/r4_robustness.py --config scripts/server/r4_summary_config.json --out $O/robustness \
  --versus "Rule intent,R3b control (J),LLM intent" > $O/robustness.log 2>&1
python scripts/r4_score_review.py --run $R/r4_final/review --split all > $O/review.log 2>&1
python scripts/r4_score_existing.py --split all --out $O/existing_all > $O/existing.log 2>&1
python scripts/r4_make_tables.py --summary $O/summary.json --pools $R/r4_pools --designer $R/r4_final/designer \
  --review $R/r4_final/review --lvs $R/r4_final/lvs_designer2/lvs.jsonl $R/r4_final/lvs_review2/lvs.jsonl \
  --out $O/tables > $O/tables.log 2>&1
echo RESCORE_DONE
