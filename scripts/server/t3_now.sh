cd /media/lenovo/data2/netlist2schematic/dev
PY=/media/lenovo/data2/anaconda3/envs/n2s/bin/python
export N2S_CPSAT_WORKERS=2 PYTHONHASHSEED=0 N2S_CPSAT_DET=1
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
echo "T3 started $(date); other run_bench procs: $(pgrep -f 'scripts/[r]un_bench' | wc -l)" > ../logs/T3_note.log
$PY scripts/run_bench.py --set ag_main_sl --ids $(cat ../runs/T3_ids.txt) --methods weave,elk,rules,rules_bon,agent_labels --model claude-sonnet-5 --out ../runs/T3_time --workers 1 > ../logs/T3_time.log 2>&1
echo "T3 done $(date)" >> ../logs/T3_note.log
