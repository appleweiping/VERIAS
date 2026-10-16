#!/usr/bin/env bash
set -euo pipefail
cd "${1:-.}"
export PYTHONPATH="$PWD/src:$PWD" N2S_REPO="$PWD" N2S_DEV="$PWD"
export N2S_PROFILE=r3 PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2 OPENAI_OFFLINE=1
export N2S_ROOT="${N2S_ROOT:-/media/lenovo/data2/netlist2schematic}"
export N2S_XSCHEM="${N2S_XSCHEM:-$N2S_ROOT/tools/eda_bin/xschem}"
PYTHON="${PYTHON:-python}"
OUT="${2:-work/acceptance}"
mkdir -p "$OUT"
"$PYTHON" -m pytest -q \
  tests/round3/test_FE*.py \
  tests/round3/test_VERG_engine.py tests/round3/test_VERC_binding.py \
  tests/round3/test_VERC_port_binding_r3.py tests/round3/test_VERD_file_layer.py \
  tests/round3/test_ENG*.py tests/round3/test_M3*.py tests/round3/test_integrated*.py \
  tests/round3/test_EDA_reverify.py tests/round3/test_EDA_spice_roundtrip.py \
  tests/round3/test_EDA_xschem.py tests/round3/test_WP0_skeleton.py \
  --junitxml="$OUT/acceptance.xml" 2>&1 | tee "$OUT/acceptance.log"
