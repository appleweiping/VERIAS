#!/bin/bash
# Round 6b: from a finished dev run to results: derived arms -> re-verification (SHA-bound) -> evaluation (every
# version) -> re-scored metrics (current checker) -> paired attribution, per-group report, fidelity audit, loop stats.
#   R=runs/r6b_dev/m2 OUT=results/r6b/m2 bash scripts/r6b_finalize_dev.sh   (after `source scripts/env_local.sh`)
set -eu
R=${R:-runs/r6b_dev/m2}
OUT=${OUT:-results/r6b/m2}
SPLIT=${SPLIT:-dev}
mkdir -p "$OUT"
python3 scripts/r6_reselect.py --run $R --from plan_loop --arms plan,plan_loop_housesel,plan_loop_last
[ -d "$(ls -d $R/*/rules_fix 2>/dev/null | head -1)" ] && python3 scripts/r6_reselect.py --run $R --from rules_fix --arms rules_redraw
python3 scripts/r6_reverify.py --run $R --workers ${W:-3} --out $R/reverify.jsonl
python3 scripts/r6_evaluate.py --run $R --versions --out $OUT/eval_$SPLIT.jsonl
python3 scripts/r6b_metrics.py --run $R --split $SPLIT --out $OUT/metrics_$SPLIT.jsonl \
  --arms ${ARMS:-rules,rules_x2,rules_fix,rules_redraw,review,plan,plan_loop,plan_loop_ops,plan_loop_noimg,plan_loop_norules,plan_loop_nobrief,plan_loop_housesel,plan_loop_last,plan_bo4,plan_loop_ex,plan_bo4_ex,plan_loop_nolabelpol,plan_loop_plainimg,eeschematic,direct,direct_loop,elk}
python3 scripts/r6b_compare.py --eval $OUT/metrics_$SPLIT.jsonl --out $OUT/compare_DF
python3 scripts/r6b_compare.py --eval $OUT/metrics_$SPLIT.jsonl --out $OUT/compare_warnings --metric warnings_common --tie 0.5
python3 scripts/r6b_compare.py --eval $OUT/metrics_$SPLIT.jsonl --out $OUT/compare_crossings --metric crossings --tie 0.5
python3 scripts/r6_report.py --eval $OUT/eval_$SPLIT.jsonl --out $OUT/report_$SPLIT --split $SPLIT
python3 scripts/r6_fidelity_audit.py --run $R --out $OUT/fidelity_audit.json
python3 scripts/r6_loop_stats.py --run $R --eval $OUT/eval_$SPLIT.jsonl --out $OUT/loop_stats || true
echo R6B_FINALIZE_DONE
