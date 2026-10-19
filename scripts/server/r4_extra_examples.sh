#!/usr/bin/env bash
# Round 4, 2026-10-19: extra ALIGN-public examples for the TEST-examples deck (simple circuits, netlist + drawing).
# Recommended configuration: designer-aware search with rule intent and port glyphs off gate bars, seed 0, the same
# budget as every round-4 arm; no LLM call. Then the production display copy with node names, re-verification and the
# independent xschem + Netgen check of each drawing. These circuits have no designer reference (no DF).
#   bash scripts/server/r4_extra_examples.sh > /root/autodl-tmp/n2s/logs/r4_extra.log 2>&1
set -uo pipefail
N=/root/autodl-tmp/n2s
source $N/env_seeta.sh
cd $N/repo
export PYTHONPATH=$PWD/src:$PWD:$PWD/scripts
IN=$PWD/results/round4_extra/inputs
OUT=$N/runs/r4_extra
IDS=$(ls $IN | sed 's/\.sp$//' | paste -sd, -)
mkdir -p $OUT
git rev-parse HEAD > $OUT/COMMIT
python scripts/r4_run_designer.py --out $OUT/designer --workers 6 --seeds 0 --inputs $IN --ids "$IDS" --arms rules
python scripts/r4_export_deliverables.py --run $OUT/designer --arm-suffix rules --seed 0 --inputs $IN \
  --out $N/results_r4_extra/deliverables_rules_s0
python scripts/r4_check_gate_bars.py $N/results_r4_extra/deliverables_rules_s0 --glob '*.drawio'
echo EXTRA_DONE
