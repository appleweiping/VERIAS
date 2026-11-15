#!/bin/bash
# Round 6b v2: from a finished v2 run to results - derived arms of the sampled method (consensus sample without the
# loop, best-house sample, first sample) -> re-verification (SHA-bound) -> evaluation (every version) -> re-scored
# metrics -> paired comparisons (DF, warnings, crossings) -> per-group report -> fidelity audit -> loop stats.
#   R=runs/r6b_test2 OUT=results/r6b/test2 SPLIT=test2 bash scripts/r6b_finalize_v2.sh  (after source scripts/env_local.sh)
#   v3 on test3: M=v3 R=runs/r6b_test3 OUT=results/r6b/test3 SPLIT=test3 bash scripts/r6b_finalize_v2.sh
set -eu
R=${R:-runs/r6b_test2}
OUT=${OUT:-results/r6b/test2}
SPLIT=${SPLIT:-test2}
M=${M:-v2}
ARMS=${ARMS:-$M,${M}_noloop,${M}_house,${M}_first,${M}_noex,${M}_nobrief,${M}_norules,${M}_noimg,rules,eeschematic,direct,direct_loop,elk}
[ "$M" = "v4" ] && ARMS=$ARMS,v4_nofinish
mkdir -p "$OUT"
DER=${M}_noloop,${M}_house,${M}_first
[ "$M" = "v4" ] && DER=$DER,v4_nofinish
python3 scripts/r6_reselect.py --run $R --from $M --arms $DER
python3 scripts/r6_reverify.py --run $R --workers ${W:-3} --out $R/reverify.jsonl
python3 scripts/r6_evaluate.py --run $R --versions --split $SPLIT --out $OUT/eval_$SPLIT.jsonl
python3 scripts/r6b_metrics.py --run $R --split $SPLIT --out $OUT/metrics_$SPLIT.jsonl --arms $ARMS
python3 scripts/r6b_compare.py --eval $OUT/metrics_$SPLIT.jsonl --out $OUT/compare_DF
python3 scripts/r6b_compare.py --eval $OUT/metrics_$SPLIT.jsonl --out $OUT/compare_warnings --metric warnings_common --tie 0.5
python3 scripts/r6b_compare.py --eval $OUT/metrics_$SPLIT.jsonl --out $OUT/compare_crossings --metric crossings --tie 0.5
python3 scripts/r6_report.py --eval $OUT/eval_$SPLIT.jsonl --out $OUT/report_$SPLIT --split $SPLIT
python3 scripts/r6_fidelity_audit.py --run $R --out $OUT/fidelity_audit.json || true
python3 scripts/r6_loop_stats.py --run $R --eval $OUT/eval_$SPLIT.jsonl --out $OUT/loop_stats || true
echo R6B_FINALIZE_V2_DONE
