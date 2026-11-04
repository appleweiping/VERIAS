export N2S_REPO=/workspace/n2s-cloud/claude-freeze2-replay
source /workspace/Netlist2Schematic/scripts/cloud/env.sh
source /workspace/Netlist2Schematic/scripts/cloud/eda-env.sh
export PATH=/workspace/Netlist2Schematic/.venv/bin:$PATH
export PYTHON=/workspace/Netlist2Schematic/.venv/bin/python
export N2S_XSCHEM_BIN="$N2S_XSCHEM" XSCHEM_SHAREDIR_PARENT="$XSCHEM_SHAREDIR"
export PDK_ROOT=/workspace/n2s-cloud/nsx-toolchain/pdk
export N2S_R7_NSX=/workspace/n2s-cloud/continuation/nsx-freeze2-recovery-01
export N2S_R7_SAMPLE="$N2S_R7_NSX/SAMPLE.json"
export N2S_XSCHEM_LIBRARY="$XSCHEM_SHAREDIR/xschem_library"
