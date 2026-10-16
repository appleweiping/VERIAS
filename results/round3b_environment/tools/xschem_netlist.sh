#!/bin/bash
# Headless, concurrency-safe xschem netlister (ANCHOR round 3; see refine-logs/round3/TOOLCHAIN.md).
# usage: xschem_netlist.sh [--lvs] [--rcfile <xschemrc>|--norc] <cell.sch> <out.spice>
#   --lvs     LVS-mode netlist (set lvs_netlist 1): real .subckt/.ends + *.PININFO, symbols' lvs_format
#   --rcfile  defaults to $XSCHEM_RC when set (source tools/eda_env.sh [sky130A|ihp-sg13g2] first)
#   --norc    no rc file at all (-i): stock devices from $XSCHEM_SHAREDIR only
# Exit status: 0 only when xschem exited 0, the netlist exists and is non-empty, and no symbol is "IS MISSING"
# (exit 3). With a PDK rcfile, PDK and PDK_ROOT are derived from its path for the xschem process.
# Why the extra flags: parallel xschem 3.4.4_558 runs collide in create_tmpdir() under /tmp and then
# segfault or write no netlist (5/24 ok in a 24-way test); a private XSCHEM_TMP_DIR fixes it (24/24).
# The sky130 xschemrc also opens a TCP listener (bespice, port 2022); it is disabled here.
set -u
N2S_ROOT=/media/lenovo/data2/netlist2schematic
XSCHEM=${N2S_XSCHEM:-$N2S_ROOT/envs/eda/bin/xschem}
LVS=0; RC=${XSCHEM_RC:-}; NORC=0
while [ $# -gt 2 ]; do
  case "$1" in
    --lvs) LVS=1; shift ;;
    --rcfile) RC=$2; shift 2 ;;
    --norc) NORC=1; shift ;;
    *) echo "xschem_netlist.sh: unknown option $1" >&2; exit 2 ;;
  esac
done
[ $# -eq 2 ] || { echo "usage: xschem_netlist.sh [--lvs] [--rcfile RC|--norc] <cell.sch> <out.spice>" >&2; exit 2; }
SCH=$(readlink -f "$1"); OUT=$(readlink -f "$2")
[ -f "$SCH" ] || { echo "xschem_netlist.sh: no such schematic $SCH" >&2; exit 2; }
OUTDIR=$(dirname "$OUT"); OUTNAME=$(basename "$OUT")
mkdir -p "$OUTDIR"
TMPD=$(mktemp -d "${TMPDIR:-/tmp}/n2s_xschem.XXXXXX")
trap 'rm -rf "$TMPD"' EXIT
TCL="set bespice_listen_port {}"
[ $LVS = 1 ] && TCL="$TCL; set lvs_netlist 1"
RCARGS=()
if [ $NORC = 1 ]; then RCARGS=(-i); elif [ -n "$RC" ]; then
  RC=$(readlink -f "$RC")
  RCARGS=(--rcfile "$RC")
  # PDK xschemrc files read $env(PDK_ROOT) and $env(PDK); a PDK rc with a different $PDK silently
  # netlists every PDK device as "IS MISSING". Derive both from the rc path <PDK_ROOT>/<PDK>/libs.tech/xschem/xschemrc.
  case "$RC" in
    */libs.tech/xschem/xschemrc)
      PDKDIR=$(dirname "$(dirname "$(dirname "$RC")")")
      export PDK=$(basename "$PDKDIR") PDK_ROOT=$(dirname "$PDKDIR") ;;
  esac
fi
rm -f "$OUT"   # never mistake a stale netlist for a fresh one
# HOME=$TMPD: xschem's USER_CONF_DIR is ~/.xschem; without isolation every run rewrites the shared
# ~/.xschem/recent_files and a later edit of ~/.xschem/xschemrc would change -i/--norc-less runs.
env -u DISPLAY HOME="$TMPD" timeout "${XSCHEM_TIMEOUT:-120}" "$XSCHEM" -n -s -q -x -r \
  --preinit "set XSCHEM_TMP_DIR $TMPD" "${RCARGS[@]}" --tcl "$TCL" \
  -o "$OUTDIR" -N "$OUTNAME" "$SCH"
rc=$?
if [ $rc -ne 0 ] || [ ! -s "$OUT" ]; then
  echo "xschem_netlist.sh: FAILED (xschem rc=$rc, netlist $( [ -s "$OUT" ] && echo present || echo missing))" >&2
  [ $rc -ne 0 ] && exit $rc || exit 1
fi
# xschem exits 0 when a symbol cannot be resolved and writes "*  <inst> -  <sym>  IS MISSING !!!!" instead
if grep -q 'IS MISSING !!!!' "$OUT"; then
  echo "xschem_netlist.sh: FAILED (unresolved symbols: $(grep -c 'IS MISSING !!!!' "$OUT"); check rcfile/PDK/XSCHEM_LIBRARY_PATH)" >&2
  exit 3
fi
exit 0
