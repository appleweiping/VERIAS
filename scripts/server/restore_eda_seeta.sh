#!/usr/bin/env bash
# Restore the pinned native EDA toolchain (xschem 3.4.4-558, Netgen 1.5.272, ngspice 41, Magic) on the round-4
# server from results/round3b_environment, rewriting the archived prefix to this host's install root.
set -euo pipefail
ROOT=${N2S_ROOT:-/root/autodl-tmp/n2s}
REPO=$ROOT/repo
ENV=$REPO/results/round3b_environment
OLD=/media/lenovo/data2/netlist2schematic
source /root/miniconda3/etc/profile.d/conda.sh
if [ ! -x "$ROOT/envs/eda/bin/xschem" ]; then
  conda create -y -q -p "$ROOT/envs/eda" --file "$ENV/tools/eda_explicit.txt"
fi
mkdir -p "$ROOT/tools/eda_bin"
for f in eda_env.sh xschem_netlist.sh netgen_lvs.sh; do
  sed "s#$OLD#$ROOT#g" "$ENV/tools/$f" > "$ROOT/tools/$f"
  chmod +x "$ROOT/tools/$f"
done
for t in xschem netgen ngspice magic ext2spice ext2sim; do
  [ -e "$ROOT/envs/eda/bin/$t" ] && ln -sfn "../../envs/eda/bin/$t" "$ROOT/tools/eda_bin/$t"
done
"$ROOT/tools/eda_bin/xschem" --version 2>&1 | head -1 || true
echo 'exit' | "$ROOT/tools/eda_bin/netgen" -batch 2>&1 | head -2 || true
"$ROOT/tools/eda_bin/ngspice" --version 2>&1 | grep -m1 ngspice || true
echo RESTORE_DONE
