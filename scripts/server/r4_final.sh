#!/usr/bin/env bash
# Round-4 final evaluation on the frozen commit; run from the repository checkout on the experiment server:
#   OUT=/root/autodl-tmp/n2s/runs/r4_final bash scripts/server/r4_final.sh
# Phases: (A) designer-search arms, seeds 0/100/200; (A2) experience library from (A)'s DEV and no-reference circuits,
# experience intents, experience arm; (B) Reviewer vs matched controls; (C) H4 anonymized names; (D) analysis on all
# ALIGN-Ref circuits (TEST scored here for the first time); (E) independent native LVS of every selected drawing.
# Workers are capped for the container's 16-CPU quota (2 CP-SAT threads per job) so the R3b wall-clock admission
# boundary never binds.
set -euo pipefail
source /root/autodl-tmp/n2s/env_seeta.sh
export PYTHONPATH=$PWD/src:$PWD:$PWD/scripts
OUT=${OUT:-/root/autodl-tmp/n2s/runs/r4_final}
W=${WORKERS:-6}
S=${SEEDS:-0,100,200}
L=$PWD/results/round4_llm
K=$L/intents_k; N=$L/intents_nok; A=$L/intents_k_anon; X=$OUT/intents_kexp
mkdir -p "$OUT"
git rev-parse HEAD > "$OUT/COMMIT"
git status --porcelain > "$OUT/DIRTY"

# (A) rule intent, LLM intent with/without skills and knowledge, component ablations of the full method
python scripts/r4_run_designer.py --out "$OUT/designer" --workers "$W" --seeds "$S" --arms \
"rules,$K,$K+skills,$N+skills,$K+skills+coax,$K+skills+noprop,$K+skills+nolabels,$K+skills+noctrl,$K+skills+jsel"
python scripts/r4_analyze_pools.py --run "$OUT/designer" --split dev
# (A2) experience: executed intents of DEV + no-reference circuits (never TEST), retrieved by topology signature
python scripts/r4_build_experience.py --run "$OUT/designer" --arm "intents_k+skills" --out "$OUT/experience_lib.json"
python scripts/r4_llm_intent.py --out "$X" --variant k --experience "$OUT/experience_lib.json"
python scripts/r4_run_designer.py --out "$OUT/designer" --workers "$W" --seeds "$S" --arms "$X+skills"
# (B) Reviewer vs random legal edits vs more search (same snapshot, same number of new unique candidates)
python scripts/r4_run_review.py --out "$OUT/review" --intents "$K" --knowledge --skills --workers 4 --seeds "$S"
# (C) H4: names removed (rails kept), rule intent vs LLM intent
python scripts/r4_run_designer.py --out "$OUT/anon" --workers "$W" --seeds "$S" --inputs "$L/anon_inputs" \
  --arms "rules,$A+skills"
# (D) analysis on all ALIGN-Ref circuits
python scripts/r4_analyze_pools.py --run "$OUT/designer" --split all
python scripts/r4_analyze_pools.py --run "$OUT/anon" --split all --rename "$L/anon_inputs"
python scripts/r4_analyze_pools.py --run /root/autodl-tmp/n2s/runs/r4_pools --split all
# (E) independent native LVS of every selected drawing
python scripts/r4_lvs_selected.py --run "$OUT/designer" --out "$OUT/lvs_designer" --workers "$W"
python scripts/r4_native_lvs.py --out "$OUT/lvs_review" --glob "$OUT/review/*/*.drawio"
echo FINAL_DONE
