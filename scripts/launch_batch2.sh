#!/usr/bin/env bash
# Second batch of experiments (run on the server from the dev dir).
set -u
PY=/media/lenovo/data2/anaconda3/envs/n2s/bin/python
R=../runs
export N2S_CPSAT_WORKERS=2
chain1() {
  $PY scripts/run_bench.py --set ag_abl --methods agent_vis,direct --model gpt-6-astra --out $R/B_backbones --workers 6 --png
  $PY scripts/run_bench.py --set ag_abl --methods agent_vis,agent_plan,agent_nohint --model claude-haiku-4-5-20251001 --out $R/B_backbones --workers 6 --png
  $PY scripts/run_bench.py --set ag_abl --methods agent_novis,agent_plan --model deepseek-chat --out $R/B_backbones --workers 6 --png
}
chain2() {
  $PY scripts/run_bench.py --set ag_abl --methods agent_nohint,agent_novis --model claude-sonnet-5 --out $R/C_abl_sonnet --workers 6 --png
  for f in nosym norrr noflip noislands; do
    N2S_ABL=$f $PY scripts/run_bench.py --set ag_abl --methods rules --out $R/C_abl_$f --workers 8
  done
  for f in norails noblocks; do
    N2S_ABL=$f $PY scripts/run_bench.py --set ag_abl --methods agent_vis --model claude-sonnet-5 --out $R/C_abl_$f --workers 6
  done
}
chain3() {
  $PY scripts/run_bench.py --set ltspice --methods human,rules,rules_bon,weave,elk,agent_vis --model claude-sonnet-5 --out $R/D_lt --workers 6 --png
  $PY scripts/run_bench.py --set anon --per-tier 15 --methods rules,rules_bon,agent_vis --model claude-sonnet-5 --out $R/E_anon --workers 6 --png
  $PY scripts/run_bench.py --set ag_abl_sm --methods eeschematic --model claude-sonnet-5 --out $R/F_eesch --workers 4 --png
}
chain1 > ../logs/B_chain1.log 2>&1 &
chain2 > ../logs/B_chain2.log 2>&1 &
chain3 > ../logs/B_chain3.log 2>&1 &
wait
