#!/usr/bin/env bash
# Round 2, stage 2: the configuration chosen by the pre-registered rule (refine-logs/SELECTION.md) on every
# remaining benchmark, component ablations, backbones, independent repeats and isolated runtime.
# Usage (from the dev dir):  FINAL=agent_roles bash scripts/launch_v2_stage2.sh
set -u
: "${FINAL:?set FINAL to the selected configuration}"
PY=/media/lenovo/data2/anaconda3/envs/n2s/bin/python
R=../runs
export N2S_CPSAT_WORKERS=2 PYTHONHASHSEED=0 N2S_CPSAT_DET=1
M=claude-sonnet-5
EXTRA=agent_labels                       # oracle label control (LLM's label nets on rules placement)
[ "$FINAL" = "agent_labels" ] && EXTRA=agent_roles

# 1) FINAL (+ label control) on XL, held-out AG, Circuits-LTSpice
$PY scripts/run_bench.py --set ag_main_xl --methods $FINAL,$EXTRA --model $M --out $R/A3_devxl --workers 8 --png > ../logs/S2_xl.log 2>&1 &
$PY scripts/run_bench.py --set ag_test --methods $FINAL,$EXTRA,agent_vis --model $M --out $R/A3_test --workers 8 --png > ../logs/S2_test.log 2>&1 &
$PY scripts/run_bench.py --set ltspice --methods $FINAL,agent_vis --model $M --out $R/D3_lt --workers 4 --png > ../logs/S2_lt.log 2>&1 &
# 2) anonymized: default label rule, and the declared-port arm in separate dirs
$PY scripts/run_bench.py --set anon --per-tier 15 --methods $FINAL --model $M --out $R/E3_anon --workers 3 --png > ../logs/S2_anon.log 2>&1 &
$PY scripts/run_bench.py --set anon_test --methods $FINAL --model $M --out $R/E3_anon_test --workers 3 --png > ../logs/S2_anon_test.log 2>&1 &
N2S_ABL=declports $PY scripts/run_bench.py --set anon --per-tier 15 --methods $FINAL --model $M --out $R/E3_anon_decl --workers 2 --png > ../logs/S2_anon_decl.log 2>&1 &
N2S_ABL=declports $PY scripts/run_bench.py --set anon_test --methods $FINAL --model $M --out $R/E3_anon_test_decl --workers 2 --png > ../logs/S2_anon_test_decl.log 2>&1 &
wait
# 3) component ablations on the 45-circuit subset (S-L, first 15 per tier of the dev set)
for f in nosym norrr noflip noislands; do
  N2S_ABL=$f $PY scripts/run_bench.py --set ag_abl --methods rules,$FINAL --model $M --out $R/C3_abl_$f --workers 8 > ../logs/C3_$f.log 2>&1 &
done
wait
for d in label_nets rails symmetry_pairs,axis_devices blocks,block_order,relations,rows,cols ports; do
  tag=$(echo $d | cut -d, -f1)
  N2S_DROP=$d $PY scripts/run_bench.py --set ag_abl --methods $FINAL --model $M --out $R/C3_drop_$tag --workers 8 > ../logs/C3_drop_$tag.log 2>&1 &
done
wait
# 4) backbones on the 45-circuit subset
$PY scripts/run_bench.py --set ag_abl --methods $FINAL,direct --model gpt-6-astra --out $R/B3_backbones --workers 6 --png > ../logs/B3_gpt.log 2>&1 &
$PY scripts/run_bench.py --set ag_abl --methods $FINAL --model claude-haiku-4-5-20251001 --out $R/B3_backbones --workers 6 --png > ../logs/B3_haiku.log 2>&1 &
$PY scripts/run_bench.py --set ag_abl --methods $FINAL --model deepseek-chat --out $R/B3_backbones --workers 6 --png > ../logs/B3_ds.log 2>&1 &
wait
# 5) independent repeats (disjoint seed/sample blocks) on ALIGN and the 45-circuit subset
for off in 1 2; do
  N2S_SEED_OFFSET=$off $PY scripts/run_bench.py --set align_main --methods rules_bon,$FINAL --model $M --out $R/R3_align_s$off --workers 6 > ../logs/R3_align_$off.log 2>&1 &
  N2S_SEED_OFFSET=$off $PY scripts/run_bench.py --set ag_abl --methods rules_bon,$FINAL --model $M --out $R/R3_abl_s$off --workers 6 > ../logs/R3_abl_$off.log 2>&1 &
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
echo STAGE2_DONE
