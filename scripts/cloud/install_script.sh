#!/usr/bin/env bash
# Copy this complete text into the cloud environment's install_script draft.
# The selected repository must already be checked out by the platform.
set -euo pipefail
TASK_REPO=${N2S_REPO:-/workspace/Netlist2Schematic}
bash "$TASK_REPO/scripts/cloud/install.sh"
