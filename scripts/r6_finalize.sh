#!/bin/bash
# Round 6: from finished runs to results (run from the repository root after `source scripts/env_local.sh`).
#   derived arms -> re-verification (final code, SHA-bound) -> evaluation (per version) -> audits / statistics ->
#   tables and macros for the paper -> review decks -> exported editable drawings.
set -eu
T=${T:-runs/r6_final}
D=${D:-runs/r6_dev_final}
OUT=${OUT:-results/r6}
mkdir -p "$OUT"
python3 scripts/r6_reselect.py --run $T --from plan_loop --arms plan,plan_loop_housesel,plan_loop_last
python3 scripts/r6_reselect.py --run $T --from rules_fix --arms rules_redraw
python3 scripts/r6_reselect.py --run $D --from plan_loop --arms plan,plan_loop_housesel,plan_loop_last
python3 scripts/r6_reverify.py --run $T --workers ${W:-3} --out $T/reverify.jsonl
python3 scripts/r6_reverify.py --run $D --workers ${W:-3} --out $D/reverify.jsonl
python3 scripts/r6_evaluate.py --run $T --versions --out $OUT/eval_test.jsonl --subset refine-logs/round6/ablation_subset.txt
python3 scripts/r6_evaluate.py --run $D --versions --out $OUT/eval_dev.jsonl
python3 scripts/r6_fidelity_audit.py --run $T --out $OUT/fidelity_audit.json
python3 scripts/r6_loop_stats.py --run $T --eval $OUT/eval_test.jsonl --out $OUT/loop_stats
python3 scripts/r6_audit_model_reads.py --out $OUT/model_read_audit.json
python3 scripts/r6_report.py --eval $OUT/eval_test.jsonl --out $OUT/report_test
python3 scripts/r6_report.py --eval $OUT/eval_dev.jsonl --out $OUT/report_dev --split dev
python3 scripts/r6_make_tables.py --eval $OUT/eval_test.jsonl --out paper/r6/tables --summary $OUT/summary.json \
  --fidelity $OUT/fidelity_audit.json
python3 scripts/r6_make_ppt.py --bench data/r6_bench --before $T:rules --after $T:plan_loop --eval $OUT/eval_test.jsonl \
  --summary $OUT/summary.json --audit $OUT/visual_audit.json --split test --out $OUT/review_deck_test.pptx \
  --title "Netlist to schematic - round 6 review deck (test split, 96 pairs)"
python3 scripts/r6_make_ppt.py --bench data/r6_bench --before $D:rules --after $D:plan_loop --eval $OUT/eval_dev.jsonl \
  --split dev --out $OUT/review_deck_dev.pptx --title "Netlist to schematic - round 6 review deck (development split, 22 pairs)"
python3 scripts/r6_export.py --run $T --run $D --arms rules,plan_loop,direct_loop --out $OUT/drawings
echo R6_FINALIZE_DONE
