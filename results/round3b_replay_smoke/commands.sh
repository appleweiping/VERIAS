#!/usr/bin/env bash
set -euo pipefail

export RESULTS=/media/lenovo/data2/netlist2schematic/r3/codex_20261015b/experiment/formal_v4
N2S_REPLAY_ROOT=/media/lenovo/data2/netlist2schematic/r3/codex_20261015b/experiment/formal_v4_replay_smoke
N2S_REPLAY_PY=/media/lenovo/data2/anaconda3/envs/n2s/bin/python
test ! -e "$N2S_REPLAY_ROOT"
mkdir "$N2S_REPLAY_ROOT"
cd "$N2S_REPLAY_ROOT"
mkdir runtime replay
tar -xzf "$RESULTS/frozen_runtime.tar.gz" -C runtime
cp "$RESULTS/manifest.json" "$RESULTS/requests.json" replay/
cp -R "$RESULTS/inputs" replay/
cd runtime
export PYTHONHASHSEED=0 N2S_PROFILE=r3 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2
export PYTHONPATH=src:.
# Empty values prevent the frozen client's optional setdefault dotenv loader
# from repopulating usable credentials. No secret file is sourced by this shell.
unset DEEPSEEK_API_KEY OPENAI_API_KEY
export DEEPSEEK_API_KEY='' OPENAI_API_KEY=''
"$N2S_REPLAY_PY" scripts/run_align_final.py plans --out ../replay \
  --reuse-plans "$RESULTS/plans" --no-new-calls > ../plans.log 2>&1
"$N2S_REPLAY_PY" scripts/run_align_final.py job --out ../replay \
  --cid al_five_transistor_ota --method anchor_v3 --seed 0 \
  --group primary --target 24 > ../job.log 2>&1
printf '0\n' > ../exit_code.txt
