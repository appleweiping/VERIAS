#!/usr/bin/env bash
# Final batch on code tag freeze-v1 (run from the dev dir on the server).
set -u
PY=/media/lenovo/data2/anaconda3/envs/n2s/bin/python
R=../runs
export N2S_CPSAT_WORKERS=2

# 0) wait for the A2 reruns of our methods
while pgrep -f "[o]ut ../runs/A2_" > /dev/null; do sleep 60; done

# 1) merge baseline artifacts/rows (baselines do not depend on our generator) into the A2 dirs
merge() {  # $1 = old run dir, $2 = new run dir
  for m in weave elk direct; do
    cp -n $1/artifacts/*__${m}__* $2/artifacts/ 2>/dev/null
    cp -n $1/artifacts/*__${m}.asc $2/artifacts/ 2>/dev/null
  done
  $PY - "$1" "$2" <<'EOF'
import json, sys
old, new = sys.argv[1], sys.argv[2]
rows = [json.loads(l) for l in open(f"{old}/results.jsonl")]
have = {(json.loads(l)["id"], json.loads(l)["method"]) for l in open(f"{new}/results.jsonl")}
with open(f"{new}/results.jsonl", "a") as f:
    for r in rows:
        if r["method"] in ("weave", "elk", "direct") and (r["id"], r["method"]) not in have and "error" not in r:
            f.write(json.dumps(r) + "\n")
EOF
}
merge $R/A_ag_main $R/A2_ag_main
merge $R/A_align $R/A2_align
$PY scripts/rescore.py --run $R/A2_ag_main --set ag_main --workers 12
$PY scripts/rescore.py --run $R/A2_align --set align_main --workers 12

# 2) independent evaluations on the final artifacts
E=$R/A2_ag_main
$PY scripts/run_evals.py --run $E --set ag_main --tiers "S(<=10),M(11-25)" --vrt-methods rules_bon,agent_vis,weave,elk --reader gpt-6-astra --workers 10 > ../logs/F_vrt_gpt.log 2>&1 &
$PY scripts/run_evals.py --run $E --set ag_main --tiers "S(<=10),M(11-25),L(26-45)" --pairs agent_vis:weave,agent_vis:elk,agent_vis:rules_bon --judges gpt-6-astra --workers 10 > ../logs/F_pref_gpt.log 2>&1 &

# 3) backbones / ablations / anonymized on freeze-v1
$PY scripts/run_bench.py --set ag_abl --methods agent_vis,direct --model gpt-6-astra --out $R/B2_backbones --workers 6 --png
$PY scripts/run_bench.py --set ag_abl --methods agent_vis,agent_plan,agent_nohint --model claude-haiku-4-5-20251001 --out $R/B2_backbones --workers 6 --png
$PY scripts/run_bench.py --set ag_abl --methods agent_novis,agent_plan --model deepseek-chat --out $R/B2_backbones --workers 6 --png
$PY scripts/run_bench.py --set ag_abl --methods agent_nohint,agent_novis --model claude-sonnet-5 --out $R/C2_abl_sonnet --workers 6 --png
for f in nosym norrr noflip noislands; do
  N2S_ABL=$f $PY scripts/run_bench.py --set ag_abl --methods rules --out $R/C2_abl_$f --workers 8
done
for f in norails noblocks; do
  N2S_ABL=$f $PY scripts/run_bench.py --set ag_abl --methods agent_vis --model claude-sonnet-5 --out $R/C2_abl_$f --workers 6
done
$PY scripts/run_bench.py --set anon --per-tier 15 --methods rules,rules_bon,agent_vis --model claude-sonnet-5 --out $R/E2_anon --workers 6 --png
wait
# second-vendor reader/judge (slower, flaky endpoints) last
$PY scripts/run_evals.py --run $E --set ag_main --tiers "S(<=10),M(11-25)" --vrt-methods rules_bon,agent_vis,weave,elk --reader claude-opus-5-5 --workers 8 > ../logs/F_vrt_opus.log 2>&1
$PY scripts/run_evals.py --run $E --set ag_main --tiers "S(<=10),M(11-25),L(26-45)" --pairs agent_vis:weave,agent_vis:elk,agent_vis:rules_bon --judges grok-4.6 --workers 4 > ../logs/F_pref_grok.log 2>&1
echo FINAL_DONE
