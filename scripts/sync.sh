#!/usr/bin/env bash
# Fast dev sync: local working tree -> server dev dir (not a commit; commits go via `git push server main`).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REMOTE_DIR=/media/lenovo/data2/netlist2schematic/dev
SSH="ssh -F /c/Users/admin/.ssh/config"
cd "$ROOT"
tar czf - --exclude='__pycache__' --exclude='*.pdf' src scripts configs tests figures 2>/dev/null \
  | $SSH pw-server "mkdir -p $REMOTE_DIR && cd $REMOTE_DIR && tar xzf -"
echo "synced to pw-server:$REMOTE_DIR"
