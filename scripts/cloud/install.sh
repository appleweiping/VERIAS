#!/usr/bin/env bash
# Complete cloud setup; no sudo, repository edits, credentials or test campaign.
set -euo pipefail
TASK_SCRIPTS=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
source "$TASK_SCRIPTS/env.sh"
cd "$N2S_REPO"
command -v uv >/dev/null
command -v curl >/dev/null
command -v tar >/dev/null
test "$(uname -s)/$(uname -m)" = Linux/x86_64 || { echo 'The EDA lock requires Linux x86_64' >&2; exit 2; }
mkdir -p "$N2S_CLOUD_PREFIX/cache/uv" "$MPLCONFIGDIR"
uv python install 3.11.17
if [ ! -e .venv ]; then
  uv venv --python 3.11.17 .venv
fi
.venv/bin/python -c 'import sys; assert sys.version_info[:3] == (3, 11, 17), "Existing .venv is not Python 3.11.17; preserve it and resolve separately"'
# The maintained requirements file is the source; freeze only constrains resolution.
uv pip install --python "$PYTHON" -r requirements-review.txt -c "$TASK_SCRIPTS/python-constraints.txt"
uv pip check --python "$PYTHON"
bash "$TASK_SCRIPTS/install-eda.sh"
"$PYTHON" "$TASK_SCRIPTS/install-pdk-symbols.py" --prefix "$N2S_CLOUD_PREFIX/pdk"
bash "$TASK_SCRIPTS/verify-startup.sh"
printf 'Ready. Source %s/env.sh, then eda-env.sh and pdk-env.sh in each shell.\n' "$N2S_CLOUD_PREFIX"
