#!/usr/bin/env bash
# After the round-4 final run: R3b pool replay at seed 200 (frozen per-circuit plans, no API), then re-analysis.
set -uo pipefail
while pgrep -f r4_final.sh >/dev/null; do sleep 60; done
cd /root/autodl-tmp/n2s/repo
source /root/autodl-tmp/n2s/env_seeta.sh
export PYTHONPATH=$PWD/src:$PWD:$PWD/scripts
python scripts/r4_pool_dump.py --out /root/autodl-tmp/n2s/runs/r4_pools --arms anchor_v3_twinE,anchor_v3 --seeds 200 --workers 6
python scripts/r4_analyze_pools.py --run /root/autodl-tmp/n2s/runs/r4_pools --split all
echo AFTER_DONE
