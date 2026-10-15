#!/bin/bash
# Launch the I5 E1 factorial (WP-F; I5 §5.5): pinned solver environment (regression gate R-5), at most 6 workers on
# the shared server, 900 s job timeout (ITT failure), resumable output, analysis afterwards.
# usage: launch_r3_factorial.sh <code_root> <out_dir> [set=ag_abl] [blocks=core,elk_ia] [workers=6] [repeats=1] [profile=r2]
set -u
CODE=${1:?code root}; OUT=${2:?output dir}; SET=${3:-ag_abl}; BLOCKS=${4:-core,elk_ia}; WORKERS=${5:-6}
REPEATS=${6:-1}; PROFILE=${7:-r2}
PY=/media/lenovo/data2/anaconda3/envs/n2s/bin/python
[ "$WORKERS" -le 6 ] || { echo "at most 6 workers on the shared server" >&2; exit 2; }
export PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2 PYTHONDONTWRITEBYTECODE=1
export N2S_PROFILE=$PROFILE
unset N2S_ABL N2S_DROP N2S_SEED_OFFSET N2S_LABEL_GATE
mkdir -p "$OUT"
J="$OUT/factorial_${SET}_${BLOCKS//,/_}_${PROFILE}.jsonl"
{
  echo "start $(date -Is) code=$CODE set=$SET blocks=$BLOCKS workers=$WORKERS repeats=$REPEATS profile=$PROFILE"
  uptime
  git -C "$CODE" rev-parse HEAD 2>/dev/null || echo "code tree without git"
  $PY -c "import ortools; print('ortools', ortools.__version__)"
} > "$J.env"
# never `python -I` / `-E`: they ignore PYTHONHASHSEED (string hashing would be randomized per run)
nohup $PY "$CODE/scripts/run_factorial.py" --set "$SET" --blocks "$BLOCKS" --out "$J" --workers "$WORKERS" \
  --repeats "$REPEATS" --timeout 900 > "$J.log" 2>&1 && \
  $PY "$CODE/scripts/analyze_factorial.py" "$J" >> "$J.log" 2>&1 &
echo "launched: $J (log $J.log)"
