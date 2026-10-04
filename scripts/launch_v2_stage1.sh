#!/usr/bin/env bash
# Round 2, stage 1 (code tag freeze-v2): development runs for the pre-registered configuration choice
# (refine-logs/SELECTION.md: AG dev S-L only), all configurations on ALIGN (exploratory), and every baseline and
# no-LLM control on every benchmark (they do not depend on the choice). Run from the dev dir.
set -u
PY=/media/lenovo/data2/anaconda3/envs/n2s/bin/python
R=../runs
export N2S_CPSAT_WORKERS=2 PYTHONHASHSEED=0 N2S_CPSAT_DET=1
CTRL=rules,rules_bon,rules_bonl
LLMCFG=agent_plan,agent_vis,agent_seeds,agent_roles,agent_labels
BASE=weave,elk,direct
M=claude-sonnet-5

$PY scripts/run_bench.py --set ag_main_sl --methods $CTRL,$LLMCFG,$BASE --model $M --out $R/A3_dev --workers 14 --png > ../logs/A3_dev.log 2>&1 &
$PY scripts/run_bench.py --set align_main --methods $CTRL,$LLMCFG,$BASE --model $M --out $R/A3_align --workers 8 --png > ../logs/A3_align.log 2>&1 &
$PY scripts/run_bench.py --set ag_main_xl --methods $CTRL,$BASE --model $M --out $R/A3_devxl --workers 6 --png > ../logs/A3_dev_xl.log 2>&1 &
$PY scripts/run_bench.py --set ag_test --methods $CTRL,$BASE --model $M --out $R/A3_test --workers 6 --png > ../logs/A3_test.log 2>&1 &
$PY scripts/run_bench.py --set ltspice --methods human,weave,elk,$CTRL --model $M --out $R/D3_lt --workers 3 --png > ../logs/D3_lt.log 2>&1 &
$PY scripts/run_bench.py --set anon --per-tier 15 --methods rules,rules_bon --model $M --out $R/E3_anon --workers 2 --png > ../logs/E3_anon.log 2>&1 &
$PY scripts/run_bench.py --set anon_test --methods rules,rules_bon --model $M --out $R/E3_anon_test --workers 1 --png > ../logs/E3_anon_test.log 2>&1 &
wait
echo STAGE1_DONE
