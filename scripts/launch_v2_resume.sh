#!/usr/bin/env bash
# Resume round-2 runs after the server crash (2026-10-05 00:26). Every runner skips finished rows/keys.
set -u
PY=/media/lenovo/data2/anaconda3/envs/n2s/bin/python
R=../runs
export N2S_CPSAT_WORKERS=2 PYTHONHASHSEED=0 N2S_CPSAT_DET=1
F=agent_labels
M=claude-sonnet-5
echo "resume started $(date)"
# the slowest XL circuit (ag0113) for the final configuration and its roles variant
$PY scripts/run_bench.py --set ag_main_xl --methods $F,agent_roles --model $M --out $R/A3_devxl_final --workers 2 --png > ../logs/S2_xl_resume.log 2>&1 &
# remaining independent repeats
for off in 1 2; do
  N2S_SEED_OFFSET=$off $PY scripts/run_bench.py --set align_main --methods rules_bon,$F --model $M --out $R/R3_align_s$off --workers 2 > ../logs/R3_align_${off}_resume.log 2>&1 &
  N2S_SEED_OFFSET=$off $PY scripts/run_bench.py --set ag_abl --methods rules_bon,$F --model $M --out $R/R3_abl_s$off --workers 4 > ../logs/R3_abl_${off}_resume.log 2>&1 &
done
# VLM evaluations (API-bound), resumed
FINAL=$F bash scripts/launch_v2_stage3.sh >> ../logs/stage3.log 2>&1 &
wait
# isolated runtime last, when the machine is quiet: one job at a time, no PNG
$PY - <<'EOF' > ../runs/T3_ids.txt
import sys; sys.path.insert(0, "scripts"); sys.path.insert(0, "src")
from run_bench import load_set
from n2s.datasets import size_tier
cnt, ids = {}, []
for it in load_set("ag_main_sl", 30, 0):
    t = size_tier(len(it["circuit"].devices))
    if cnt.get(t, 0) < 10:
        cnt[t] = cnt.get(t, 0) + 1
        ids.append(it["id"])
print(",".join(ids))
EOF
$PY scripts/run_bench.py --set ag_main_sl --ids $(cat ../runs/T3_ids.txt) --methods weave,elk,rules,rules_bon,$F --model $M --out $R/T3_time --workers 1 > ../logs/T3_time.log 2>&1
echo "RESUME_DONE $(date)"
