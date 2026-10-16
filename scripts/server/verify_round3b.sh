#!/usr/bin/env bash
set -euo pipefail
cd "${1:-.}"
export PYTHONPATH="$PWD/src:$PWD" N2S_REPO="$PWD" N2S_DEV="$PWD"
export N2S_PROFILE=r3 PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2 OPENAI_OFFLINE=1
export N2S_ROOT="${N2S_ROOT:-/media/lenovo/data2/netlist2schematic}"
export N2S_XSCHEM="${N2S_XSCHEM:-$N2S_ROOT/tools/eda_bin/xschem}"
PYTHON="${PYTHON:-python}"
OUT="${2:-work/round3b_acceptance}"
mkdir -p "$OUT"
"$PYTHON" -m pytest -q \
  tests/round3/test_FE*.py \
  tests/round3/test_VERG_engine.py tests/round3/test_VERC_binding.py \
  tests/round3/test_VERC_port_binding_r3.py tests/round3/test_VERD_file_layer.py \
  tests/round3/test_ENG*.py tests/round3/test_M3*.py tests/round3/test_integrated*.py \
  tests/round3/test_EDA_reverify.py tests/round3/test_EDA_spice_roundtrip.py \
  tests/round3/test_EDA_xschem.py tests/round3/test_WP0_skeleton.py \
  tests/round3/test_explicit_hierarchy.py tests/round3/test_hierarchy_render.py \
  tests/round3/test_virtuoso_backend.py tests/round3/test_junction_presentation.py \
  tests/round3/test_kept_options.py tests/round3/test_llm_mode_provenance.py \
  tests/round3/test_matched_symmetry.py tests/round3/test_search_constraint_dedup.py \
  tests/round3/test_wire_cleanup.py tests/round3/test_readability_geometry.py \
  tests/round3/test_text_refinement_contract.py \
  tests/round3/test_unique_budget.py tests/round3/test_virtuoso_geometry.py \
  --junitxml="$OUT/acceptance.xml" 2>&1 | tee "$OUT/acceptance.log"
