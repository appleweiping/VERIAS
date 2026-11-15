#!/bin/bash
# M8 (dev, live): the post-M7 house rules (conventions mined from the dev drawings, R4.3) - an in-sample regression
# check before the freeze: the method, its house-rules ablation and the four-sample control.
cd /home/user/Netlist2Schematic && source scripts/env_local.sh
python scripts/r6_run_bench.py --run runs/r6b_dev/m8 --split dev --workers 3 \
  --arms plan_loop,plan_loop_norules,plan_bo4 > runs/r6b_dev/m8_model.log 2>&1
echo M8_DONE >> runs/r6b_dev/m8_model.log
