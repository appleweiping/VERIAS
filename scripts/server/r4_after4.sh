#!/usr/bin/env bash
# Round-4 intent-sampling variance check (after E3): two extra LLM intents per circuit for the primary configuration
# (same prompt as intents_k, temperature 1.0, sample 1/2), each run through the primary arm (+skills), seeds 0/100/200.
# Purpose: is the LLM-vs-rule difference larger than the spread between independently sampled intents?
set -uo pipefail
N=/root/autodl-tmp/n2s
until grep -q AFTER3_DONE $N/logs/r4_after3.log 2>/dev/null; do sleep 60; done
source $N/env_seeta.sh
cd $N/dev2
export PYTHONPATH=$N/dev2/src:$N/dev2:$N/dev2/scripts
O=$N/runs/r4_var
mkdir -p $O
for s in 1 2; do
  python scripts/r4_llm_intent.py --out $O/intents_k_t1s$s --variant k --temperature 1.0 --sample $s
done
python scripts/r4_run_designer.py --out $O/designer --workers 6 --seeds 0,100,200 \
  --arms "$O/intents_k_t1s1+skills,$O/intents_k_t1s2+skills"
python scripts/r4_analyze_pools.py --run $O/designer --split all
echo AFTER4_DONE
