#!/usr/bin/env bash
# Round 2, stage 2b: blocks 3-6 of launch_v2_stage2.sh, started without waiting for the slowest XL circuit (ag0113).
set -u
: "${FINAL:?set FINAL}"
PY=/media/lenovo/data2/anaconda3/envs/n2s/bin/python
R=../runs
export N2S_CPSAT_WORKERS=2 PYTHONHASHSEED=0 N2S_CPSAT_DET=1
M=claude-sonnet-5
# 3) component ablations on the 45-circuit subset
for f in nosym norrr noflip noislands; do
  N2S_ABL=$f $PY scripts/run_bench.py --set ag_abl --methods rules,$FINAL --model $M --out $R/C3_abl_$f --workers 5 > ../logs/C3_$f.log 2>&1 &
done
for f in nocap nohint; do
  N2S_ABL=$f $PY scripts/run_bench.py --set ag_abl --methods $FINAL --model $M --out $R/C3_abl_$f --workers 4 > ../logs/C3_$f.log 2>&1 &
done
wait
# 4) backbones on the 45-circuit subset
$PY scripts/run_bench.py --set ag_abl --methods $FINAL,direct --model gpt-6-astra --out $R/B3_backbones --workers 6 --png > ../logs/B3_gpt.log 2>&1 &
$PY scripts/run_bench.py --set ag_abl --methods $FINAL --model claude-haiku-4-5-20251001 --out $R/B3_backbones_haiku --workers 6 --png > ../logs/B3_haiku.log 2>&1 &
$PY scripts/run_bench.py --set ag_abl --methods $FINAL --model deepseek-chat --out $R/B3_backbones_ds --workers 6 --png > ../logs/B3_ds.log 2>&1 &
# 5) independent repeats (disjoint seed/sample blocks) on ALIGN and the 45-circuit subset
for off in 1 2; do
  N2S_SEED_OFFSET=$off $PY scripts/run_bench.py --set align_main --methods rules_bon,$FINAL --model $M --out $R/R3_align_s$off --workers 4 > ../logs/R3_align_$off.log 2>&1 &
  N2S_SEED_OFFSET=$off $PY scripts/run_bench.py --set ag_abl --methods rules_bon,$FINAL --model $M --out $R/R3_abl_s$off --workers 4 > ../logs/R3_abl_$off.log 2>&1 &
done
wait
# 6) isolated runtime: one job at a time, no PNG, 10 circuits per tier S-L
$PY - <<'EOF' > ../runs/T3_ids.txt
import sys; sys.path.insert(0, "scripts"); sys.path.insert(0, "src")
from run_bench import load_set
from n2s.datasets import size_tier
cnt = {}
ids = []
for it in load_set("ag_main_sl", 30, 0):
    t = size_tier(len(it["circuit"].devices))
    if cnt.get(t, 0) < 10:
        cnt[t] = cnt.get(t, 0) + 1
        ids.append(it["id"])
print(",".join(ids))
EOF
$PY scripts/run_bench.py --set ag_main_sl --ids $(cat ../runs/T3_ids.txt) --methods weave,elk,rules,rules_bon,$FINAL --model $M --out $R/T3_time --workers 1 > ../logs/T3_time.log 2>&1
echo STAGE2B_DONE
