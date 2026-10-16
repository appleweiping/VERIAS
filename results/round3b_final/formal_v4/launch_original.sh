#!/usr/bin/env bash
set -euo pipefail
BASE=/media/lenovo/data2/netlist2schematic/r3/codex_20261015b/experiment
PY=/media/lenovo/data2/anaconda3/envs/n2s/bin/python
cd "$BASE/formal_v4_runtime"
export PYTHONHASHSEED=0 N2S_PROFILE=r3 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2 PYTHONPATH=src:.
"$PY" scripts/run_align_final.py plans --out ../formal_v4
"$PY" scripts/run_align_final.py run --out ../formal_v4 --workers 3
"$PY" scripts/run_align_final.py latency --out ../formal_v4 --workers 3
"$PY" scripts/run_align_final.py report --out ../formal_v4
