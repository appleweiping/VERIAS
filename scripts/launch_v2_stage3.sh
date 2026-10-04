#!/usr/bin/env bash
# Round 2, stage 3: independent readability with VLM readers/judges on the final drawings (held-out AG + ALIGN core),
# plus judge validation against human LTspice drawings. Run from the dev dir after stage 2.
set -u
PY=/media/lenovo/data2/anaconda3/envs/n2s/bin/python
R=../runs
F=${FINAL:-agent_labels}
M=claude-sonnet-5
CORE=$($PY -c "import json; print(','.join(json.load(open('../results_v2/align_core.json'))['core']))")

# held-out AG: visual round-trip (S-M, 60 circuits) and blind pairwise preference (S-L, 90 circuits), both orders
$PY scripts/run_evals.py --run $R/A3_test --set ag_test --tiers "S(<=10),M(11-25)" --vrt-methods $F,rules_bon,rules_bonl,weave,elk \
    --reader gpt-6-astra,claude-opus-5-5 --model $M --workers 8 > ../logs/V3_test_vrt.log 2>&1 &
$PY scripts/run_evals.py --run $R/A3_test --set ag_test --pairs $F:weave,$F:elk,$F:rules_bon,$F:rules_bonl \
    --judges gpt-6-astra,grok-4.6 --model $M --workers 6 > ../logs/V3_test_pref.log 2>&1 &
wait
# ALIGN core: preference on all 21 designs, round-trip on those with <= 40 devices
$PY scripts/run_evals.py --run $R/A3_align --set align_main --ids $CORE --pairs $F:weave,$F:elk,$F:rules_bon,$F:rules_bonl \
    --judges gpt-6-astra,grok-4.6 --model $M --workers 6 > ../logs/V3_align_pref.log 2>&1 &
$PY scripts/run_evals.py --run $R/A3_align --set align_main --ids $CORE --max-dev 40 --vrt-methods $F,rules_bon,rules_bonl,weave,elk \
    --reader gpt-6-astra,claude-opus-5-5 --model $M --workers 6 > ../logs/V3_align_vrt.log 2>&1 &
# judge validation: human drawings vs tools on Circuits-LTSpice (does each judge prefer the human drawing?)
$PY scripts/run_evals.py --run $R/D3_lt --set ltspice --pairs human:weave,human:elk,human:$F \
    --judges gpt-6-astra,grok-4.6 --model $M --workers 6 > ../logs/V3_lt_pref.log 2>&1 &
wait
echo STAGE3_DONE
