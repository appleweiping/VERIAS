# Source this in a Linux container with apt xschem/netgen-lvs/ngspice and pip requirements (round 6, cloud session).
# Mirrors scripts/server/env_seeta.sh: project paths, deterministic R3 settings, native tools.
_here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export N2S_REPO="$_here" N2S_ROOT="${N2S_ROOT:-$_here/.n2s_root}"
export PYTHONPATH="$_here/src:$_here:$_here/scripts${PYTHONPATH:+:$PYTHONPATH}"
export N2S_PROFILE=r3 PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=${N2S_CPSAT_WORKERS:-2}
export N2S_XSCHEM=${N2S_XSCHEM:-$(command -v xschem)}
export N2S_NETGEN=${N2S_NETGEN:-/usr/lib/netgen/bin/netgen}
export N2S_NGSPICE=${N2S_NGSPICE:-$(command -v ngspice)}
export N2S_NETGEN_LVS=${N2S_NETGEN_LVS:-$_here/scripts/server/netgen_lvs.sh}
export XSCHEM_SHAREDIR=${XSCHEM_SHAREDIR:-/usr/share/xschem}
export PYTHON=${PYTHON:-$(command -v python3)}
mkdir -p "$N2S_ROOT"
export N2S_ELKJS=${N2S_ELKJS:-/home/user/tools/node_modules/elkjs/lib/elk.bundled.js}
