#!/usr/bin/env bash
# Usage: bash scripts/server/launch_align_deepseek.sh OUT DATA_DIR [WORKERS]
# Credentials are loaded by n2s.llm from the existing private ~/.n2s_env.
set -eu
cd "$(dirname "$0")/../.."
OUT=$1
DATA_DIR=$2
WORKERS=${3:-4}
PYTHON=${N2S_PYTHON:-/media/lenovo/data2/anaconda3/envs/n2s/bin/python}
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
export N2S_CACHE="$OUT/llm_cache"
export N2S_LEDGER="$OUT/llm_ledger.jsonl"
"$PYTHON" scripts/run_align_deepseek.py prepare --out "$OUT" --data "$DATA_DIR" --seeds 0
"$PYTHON" scripts/run_align_deepseek.py preflight --out "$OUT" --data "$DATA_DIR"
DEV4=five_transistor_ota,linear_equalizer,ring_oscillator,telescopic_ota_with_bias
"$PYTHON" scripts/run_align_deepseek.py plans --out "$OUT" --data "$DATA_DIR" --ids "$DEV4"
"$PYTHON" scripts/run_align_deepseek.py run --out "$OUT" --data "$DATA_DIR" --workers "$WORKERS" --ids "$DEV4" --seeds 0
# Fixed plans/budgets are retained after this first operational check; no outcome tuning.
"$PYTHON" scripts/run_align_deepseek.py plans --out "$OUT" --data "$DATA_DIR"
"$PYTHON" scripts/run_align_deepseek.py run --out "$OUT" --data "$DATA_DIR" --workers "$WORKERS" --seeds 0
"$PYTHON" scripts/run_align_deepseek.py run --out "$OUT" --data "$DATA_DIR" --workers "$WORKERS" --ids "$DEV4" --seeds 100
"$PYTHON" scripts/run_align_deepseek.py diagnostics --out "$OUT" --data "$DATA_DIR"
"$PYTHON" scripts/run_align_deepseek.py latency --out "$OUT" --data "$DATA_DIR"
"$PYTHON" scripts/run_align_deepseek.py report --out "$OUT"
