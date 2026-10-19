#!/usr/bin/env bash
# Round-4 E3 (engine-component ablations of the primary arm; PLAN.md amendment 2026-10-18), after r4_after2.sh.
# Frozen engine (dev2/src -> repo/src at 8da878f) with the runner's new e:<flag> option (dev2/scripts/r4_run_designer.py).
set -uo pipefail
N=/root/autodl-tmp/n2s
until grep -q AFTER2_DONE $N/logs/r4_after2.log 2>/dev/null; do sleep 60; done
source $N/env_seeta.sh
cd $N/dev2
export PYTHONPATH=$N/dev2/src:$N/dev2:$N/dev2/scripts
K=$N/repo/results/round4_llm/intents_k+skills
A=""; for f in m3_flat gate_side=none nosym noorder norailrow rrr0 nodir nodecorate; do A="$A,$K+e:$f"; done; A=${A#,}
IDS=telescopic_ota,high_speed_comparator,double_tail_sense_amplifier,switched_capacitor_filter,telescopic_ota_with_bias,current_mirror_ota,cascode_current_mirror_ota,five_transistor_ota,sc_dc_dc_converter
python scripts/r4_run_designer.py --out $N/runs/r4_e3 --workers 6 --seeds 0,100 --ids $IDS --arms "$A"
python scripts/r4_analyze_pools.py --run $N/runs/r4_e3 --split all
echo AFTER3_DONE
