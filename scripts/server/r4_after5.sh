#!/usr/bin/env bash
# Round-4 attribution of the framework gain (after the variance check): rule intent with R3b (K,S) selection instead
# of the designer cost (+jsel) and without intent-compiled proposals (+noprop); nine reference circuits, 3 seeds.
set -uo pipefail
N=/root/autodl-tmp/n2s
until grep -q AFTER4_DONE $N/logs/r4_after4.log 2>/dev/null; do sleep 60; done
source $N/env_seeta.sh
cd $N/dev2
export PYTHONPATH=$N/dev2/src:$N/dev2:$N/dev2/scripts
IDS=telescopic_ota,high_speed_comparator,double_tail_sense_amplifier,switched_capacitor_filter,telescopic_ota_with_bias,current_mirror_ota,cascode_current_mirror_ota,five_transistor_ota,sc_dc_dc_converter
python scripts/r4_run_designer.py --out $N/runs/r4_rulesabl --workers 6 --seeds 0,100,200 --ids $IDS --arms "rules+jsel,rules+noprop"
python scripts/r4_analyze_pools.py --run $N/runs/r4_rulesabl --split all
echo AFTER5_DONE
