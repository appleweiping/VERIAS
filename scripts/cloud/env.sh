# Source in Bash. Optional overrides: N2S_REPO and N2S_CLOUD_PREFIX.
export N2S_REPO="${N2S_REPO:-$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)}"
export N2S_CLOUD_PREFIX="${N2S_CLOUD_PREFIX:-/workspace/n2s-cloud}"
if [ -z "${N2S_WEAVE_SYMBOLS:-}" ] && [ -f "$N2S_CLOUD_PREFIX/weave/cli/symbols.json" ]; then
  export N2S_WEAVE_SYMBOLS="$N2S_CLOUD_PREFIX/weave/cli/symbols.json"
fi
export N2S_DEV="$N2S_REPO" N2S_DATA="$N2S_REPO/data"
export PYTHONPATH="$N2S_REPO/src:$N2S_REPO:$N2S_REPO/scripts${PYTHONPATH:+:$PYTHONPATH}"
case ":$PATH:" in *":$N2S_REPO/.venv/bin:"*) ;; *) export PATH="$N2S_REPO/.venv/bin:$PATH" ;; esac
export N2S_PROFILE=r3 PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2
# Historical client flag; rules/mocked workflows, not this flag, avoid API calls.
export OPENAI_OFFLINE=1 MPLBACKEND=Agg
export MPLCONFIGDIR="$N2S_CLOUD_PREFIX/matplotlib"
export XDG_CACHE_HOME="$N2S_CLOUD_PREFIX/cache" UV_CACHE_DIR="$N2S_CLOUD_PREFIX/cache/uv"
export UV_PYTHON_INSTALL_DIR="$N2S_CLOUD_PREFIX/python"
export PYTHON="$N2S_REPO/.venv/bin/python"
