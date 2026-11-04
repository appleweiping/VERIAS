# Source after env.sh. No full PDK or foundry models are configured here.
export N2S_CLOUD_PREFIX="${N2S_CLOUD_PREFIX:-/workspace/n2s-cloud}"
export N2S_ROOT="$N2S_CLOUD_PREFIX"
export N2S_EDA_ENV="$N2S_CLOUD_PREFIX/eda"
export N2S_EDA_TOOLS="$N2S_CLOUD_PREFIX/tools"
export N2S_EDA_BIN="$N2S_CLOUD_PREFIX/tools/eda_bin"
export N2S_XSCHEM="$N2S_EDA_ENV/bin/xschem"
export N2S_NGSPICE="$N2S_EDA_ENV/bin/ngspice"
export N2S_NETGEN="$N2S_EDA_ENV/bin/netgen"
export N2S_NETGEN_LVS="$N2S_EDA_TOOLS/netgen_lvs.sh"
export XSCHEM_SHAREDIR="$N2S_EDA_ENV/share/xschem"
case ":$PATH:" in *":$N2S_EDA_BIN:"*) ;; *) export PATH="$N2S_EDA_BIN:$PATH" ;; esac
