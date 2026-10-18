#!/usr/bin/env bash
# One-time environment setup on the round-4 experiment server (AutoDL container, Ubuntu 22.04).
# Creates conda env "n2s" (Python 3.11) with the pinned requirements, plus the native EDA tools
# used by the independent checks (ngspice, netgen, xschem) when apt provides them.
set -euo pipefail
ROOT=/root/autodl-tmp/n2s
source /root/miniconda3/etc/profile.d/conda.sh
if ! conda env list | grep -q '^n2s '; then
  conda create -y -q -n n2s python=3.11
fi
conda activate n2s
pip install -q -r "$ROOT/repo/requirements.txt"
python -c "import ortools, networkx, numpy; print('ortools', ortools.__version__, 'networkx', networkx.__version__)"
mkdir -p "$ROOT"/{runs,logs,cache/llm}
if command -v apt-get >/dev/null; then
  (apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq ngspice netgen-lvs xschem >/dev/null 2>&1) \
    || echo "native EDA packages: apt install incomplete (checks needing them will be skipped)"
fi
for t in ngspice netgen xschem; do printf '%s: ' "$t"; command -v "$t" || echo missing; done
echo SETUP_DONE
