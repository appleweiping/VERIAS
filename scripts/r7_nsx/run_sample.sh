#!/bin/bash
# Round 7 generality test, one-shot run (refine-logs/round7/GENERALITY_PROTOCOL.md §2-4).
# usage: bash scripts/r7_nsx/run_sample.sh SAMPLE_MANIFEST NSX_DIR [WORKERS] [ARM]
#   SAMPLE_MANIFEST  written by scripts/r7_nsx/draw_r7.py (sample mode: the guard accepts only a manifest whose freeze
#                    tag exists at its commit); for a dry run on NSX-dev P0 cells pass a file with {"ids": [...]}
#   NSX_DIR          working directory of this run (the pinned PDK symbols are linked from /tmp/claude-0/r7/nsx/pdk)
# Every step logs to NSX_DIR/logs/<step>.log and its exit code to NSX_DIR/logs/STEPS; a failing step does not stop the
# run (a cell that fails a step is a failure of that cell, intention to treat).
MAN=$(readlink -f "$1"); NSX=$2; W=${3:-3}; ARM=${4:-rules+r5+r7}
REPO=$(cd "$(dirname "$0")/../.." && pwd)
cd "$REPO" || exit 1
# the solver environment of the ALIGN gates (source the session's env.sh first); refuse anything else
[ "$N2S_PROFILE" = r3 ] && [ "$PYTHONHASHSEED" = 0 ] && [ "$N2S_CPSAT_DET" = 1 ] && [ "$N2S_CPSAT_WORKERS" = 2 ] \
    && [ -x "$N2S_XSCHEM" ] && [ -x "$N2S_NETGEN" ] && [ -x "$N2S_NGSPICE" ] \
    && [ "$N2S_REPO" = "$REPO" ] || { echo "environment not set (source env.sh with N2S_REPO=$REPO)"; exit 2; }
mkdir -p "$NSX/logs"
NSX=$(readlink -f "$NSX")
[ -e "$NSX/pdk" ] || ln -s /tmp/claude-0/r7/nsx/pdk "$NSX/pdk"
export PDK_ROOT="$NSX/pdk"
if python3 -c "import json,sys; sys.exit(0 if 'sample' in json.load(open('$MAN')) else 1)"; then
    export N2S_R7_SAMPLE="$MAN"
    IDS=$(python3 -c "import json;print(','.join(c['id'] for c in json.load(open('$MAN'))['sample']))")
    LIST=data/locked/nsx_v1/candidates.json
else
    IDS=$(python3 -c "import json;print(','.join(json.load(open('$MAN'))['ids']))")
    LIST=data/locked/nsx_v1/nsx_dev_pool.json
fi
echo "ids: $IDS" > "$NSX/logs/STEPS"
git -C "$REPO" log --oneline -1 >> "$NSX/logs/STEPS"
step() {   # step NAME command...
    local name=$1; shift
    local t0=$(date +%s)
    "$@" > "$NSX/logs/$name.log" 2>&1
    local rc=$?
    echo "$name rc=$rc $(( $(date +%s) - t0 ))s" >> "$NSX/logs/STEPS"
}
step mirror   python -I scripts/r7_nsx/mirror_cells.py --ids "$IDS" --list "$LIST" --nsx "$NSX"
step netlist  python -I scripts/r7_nsx/netlist_cells.py --ids "$IDS" --nsx "$NSX"
step inputs   python scripts/r7_nsx/make_inputs.py --ids "$IDS" --nsx "$NSX"
step annotate python scripts/r7_nsx/annotate_from_sch.py --ids "$IDS" --nsx "$NSX" --check
step render   python -I scripts/r7_nsx/render_sch.py --ids "$IDS" --nsx "$NSX"
# cells whose input could not be built are failures of the run; the framework runs on every built input
BUILT=$(python3 -c "
import os
ids='$IDS'.split(',')
print(','.join(i for i in ids if os.path.exists('$NSX/inputs/'+i+'.sp')))")
echo "built: $BUILT" >> "$NSX/logs/STEPS"
# protocol §2: 1800 s per cell; each cell in its own runner (timeout kills its whole process group); a timeout
# (rc 124 / 137) or an exception (error.txt, no row.json) is a failure of that cell
TO=${N2S_R7_TIMEOUT:-1800}
echo "timeout per cell: $TO s" >> "$NSX/logs/STEPS"
run_one() {
    timeout -k 30 "$TO" python scripts/r4_run_designer.py --out "$NSX/run" --arms "$ARM" --seeds 0 --workers 1 \
        --inputs "$NSX/inputs" --ids "$1" > "$NSX/logs/run_$1.log" 2>&1
    echo "$1 rc=$?" >> "$NSX/logs/run_rc.txt"
}
export -f run_one; export NSX ARM TO
step run      bash -c 'echo "$0" | tr , "\n" | xargs -P "$1" -I{} bash -c "run_one {}"' "$BUILT" "$W"
step export   python scripts/r4_export_deliverables.py --run "$NSX/run" --arm-suffix "${ARM##*+}" --seed 0 \
                  --out "$NSX/del" --inputs "$NSX/inputs"
step ngspice  python scripts/r6_ngspice_check.py --deliverables "$NSX/del" --inputs "$NSX/inputs" --out "$NSX/ng" \
                  --mutations 12
step df       python scripts/r7_nsx/layout_fidelity.py --drawings "$NSX/del" --annotations "$NSX/annotations" \
                  --inputs "$NSX/inputs" --json "$NSX/df.json" --md "$NSX/df.md"
step craw     python scripts/r7_nsx/check_craw.py --ids "$BUILT" --nsx "$NSX" --drawings "$NSX/del"
step summary  python scripts/r7_nsx/summarize.py --ids "$IDS" --nsx "$NSX" --run "$NSX/run" --deliverables "$NSX/del" \
                  --ngspice "$NSX/ng" --df "$NSX/df.json" --md "$NSX/SUMMARY.md"
echo SAMPLE_RUN_DONE >> "$NSX/logs/STEPS"
