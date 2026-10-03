#!/usr/bin/env bash
# Independent evaluations on Run A artifacts (run from the dev dir on the server).
PY=/media/lenovo/data2/anaconda3/envs/n2s/bin/python
R=../runs/A_ag_main
$PY scripts/run_evals.py --run $R --set ag_main --tiers "S(<=10),M(11-25)" --vrt-methods rules_bon,agent_vis,weave,elk --reader gpt-6-astra --workers 10 > ../logs/evals_vrt_gpt.log 2>&1
$PY scripts/run_evals.py --run $R --set ag_main --tiers "S(<=10),M(11-25),L(26-45)" --pairs agent_vis:weave,agent_vis:elk,agent_vis:rules_bon --judges gpt-6-astra --workers 10 > ../logs/evals_pref_gpt.log 2>&1
$PY scripts/run_evals.py --run $R --set ag_main --tiers "S(<=10),M(11-25)" --vrt-methods rules_bon,agent_vis,weave,elk --reader claude-opus-5-5 --workers 8 > ../logs/evals_vrt_opus.log 2>&1
$PY scripts/run_evals.py --run $R --set ag_main --tiers "S(<=10),M(11-25),L(26-45)" --pairs agent_vis:weave,agent_vis:elk,agent_vis:rules_bon --judges grok-4.6 --workers 4 > ../logs/evals_pref_grok.log 2>&1
