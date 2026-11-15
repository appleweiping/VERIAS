#!/bin/bash
# M7: the components toward reproducing the official drawing (fully differential polarity, designer label
# convention, rail and brief fixes from the dev diagnosis, structure-aware exemplars, findings marked on the picture),
# their ablations, and the EXTERNAL baselines (EEschematic, LLM direct drawing with and without the loop, ELK) on the
# dev split, live (subscription), one committed code version. Three lanes share one cache: the loop ablations that
# keep the first-plan request (nolabelpol, plainimg, noimg) reuse plan_loop's first plan.
cd /home/user/Netlist2Schematic && source scripts/env_local.sh
python scripts/r6_run_bench.py --run runs/r6b_dev/m7 --split dev --workers 3 \
  --arms plan_loop,plan_loop_ex,plan_bo4_ex,plan_loop_nolabelpol,plan_loop_plainimg,plan_loop_noimg,plan_loop_nobrief,plan_loop_norules \
  > runs/r6b_dev/m7_model.log 2>&1 &
python scripts/r6_run_bench.py --run runs/r6b_dev/m7 --split dev --workers 2 \
  --arms eeschematic,direct,direct_loop > runs/r6b_dev/m7_ext.log 2>&1 &
python scripts/r6_run_bench.py --run runs/r6b_dev/m7 --split dev --workers 1 \
  --arms rules,elk > runs/r6b_dev/m7_cpu.log 2>&1 &
wait
echo M7_DONE >> runs/r6b_dev/m7_model.log
