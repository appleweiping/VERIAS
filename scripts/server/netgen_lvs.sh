#!/bin/bash
# Batch netgen LVS with a one-word verdict (ANCHOR round 3; see refine-logs/round3/TOOLCHAIN.md).
# usage: netgen_lvs.sh <a.spice> <cellA> <b.spice> <cellB> <setup.tcl|$NETGEN_SETUP> <report_prefix>
# writes <report_prefix>.txt (netgen report), <report_prefix>.json (netgen -json), <report_prefix>.log (stdout)
# prints one of: MATCH | MATCH_PROPERTY_ERRORS | MISMATCH | PIN_MISMATCH | ERROR  (exit 0,1,1,1,2)
# netgen's own exit status is 0 for matching and non-matching circuits alike, so the verdict is parsed
# from the "Final result" block of the report.
set -u
N2S_ROOT=/media/lenovo/data2/netlist2schematic
NETGEN=${N2S_NETGEN:-$N2S_ROOT/envs/eda/bin/netgen}
[ $# -eq 6 ] || { echo "usage: netgen_lvs.sh a.spice cellA b.spice cellB setup.tcl report_prefix" >&2; exit 2; }
A=$1; CA=$2; B=$3; CB=$4; SETUP=$5; R=$6
mkdir -p "$(dirname "$R")"
rm -f "$R.txt" "$R.json"
env -u DISPLAY timeout "${NETGEN_TIMEOUT:-600}" "$NETGEN" -batch lvs "$A $CA" "$B $CB" "$SETUP" "$R.txt" -json > "$R.log" 2>&1
rc=$?
if [ $rc -ne 0 ] || [ ! -s "$R.txt" ]; then echo ERROR; exit 2; fi
FINAL=$(sed -n '/^Final result/,$p' "$R.txt")
# netgen < 1.5.2xx (e.g. Ubuntu's 1.5.133) has no "Final result" block: use the top cell's comparison, which is the
# last one in the report (from its last "Contents of circuit 1" header on)
[ -n "$FINAL" ] || FINAL=$(awk '/^Contents of circuit 1/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' "$R.txt")
# round 6: Netgen 1.5.133 matches the circuits but only marks renamed / missing pins in the pin tables
# ('**Mismatch**', '(no matching pin)'); any of them in the report is a pin mismatch
if echo "$FINAL" | grep -q 'failed pin matching' || grep -q -E '\*\*Mismatch\*\*|\(no matching pin\)' "$R.txt"; then
  echo PIN_MISMATCH; exit 1
elif echo "$FINAL" | grep -q -E 'do not match|Netlists do not match|Circuits do not match'; then echo MISMATCH; exit 1
elif echo "$FINAL" | grep -q -E 'Circuits match|Netlists match'; then
  if echo "$FINAL" | grep -q -E 'Property errors were found|property errors|Property error'; then echo MATCH_PROPERTY_ERRORS; exit 1; fi
  echo MATCH; exit 0
fi
echo ERROR; exit 2
