#!/usr/bin/env bash
set -eu
BASE=/media/lenovo/data2/netlist2schematic/r3/codex_20261015
OUT="$BASE/model_mode_smoke/run"
PY=/media/lenovo/data2/anaconda3/envs/n2s/bin/python
cd "$BASE/model_mode_smoke/runtime"
mkdir -p "$OUT/inputs"
cp "$BASE/align_deepseek_v2/inputs/five_transistor_ota.sp" "$OUT/inputs/"
export N2S_CACHE="$OUT/llm_cache"
export N2S_LEDGER="$OUT/llm_ledger.jsonl"
"$PY" scripts/run_align_deepseek.py prepare --out "$OUT" --data "$OUT/inputs" --ids five_transistor_ota --model deepseek-flash --thinking enabled --reasoning-effort high --methods anchor_v3 --seeds 0
"$PY" scripts/run_align_deepseek.py preflight --out "$OUT" --data "$OUT/inputs"
"$PY" scripts/run_align_deepseek.py plans --out "$OUT" --data "$OUT/inputs"
"$PY" scripts/run_align_deepseek.py run --out "$OUT" --data "$OUT/inputs" --workers 1 --seeds 0
