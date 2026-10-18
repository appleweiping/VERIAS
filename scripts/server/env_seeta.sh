# Source this on the round-4 server: project Python env + restored native toolchain + deterministic R3 settings.
export N2S_ROOT=/root/autodl-tmp/n2s
export N2S_REPO=$N2S_ROOT/repo N2S_DEV=$N2S_ROOT/repo N2S_DATA=$N2S_ROOT/repo/data
export N2S_EDA_TOOLS=$N2S_ROOT/tools
export N2S_XSCHEM=$N2S_ROOT/tools/eda_bin/xschem N2S_NETGEN=$N2S_ROOT/tools/eda_bin/netgen
export N2S_NGSPICE=$N2S_ROOT/tools/eda_bin/ngspice N2S_NETGEN_LVS=$N2S_ROOT/tools/netgen_lvs.sh
export XSCHEM_SHAREDIR=$N2S_ROOT/envs/eda/share/xschem
export N2S_CACHE=$N2S_ROOT/cache/llm N2S_LEDGER=$N2S_ROOT/cache/llm_ledger.jsonl
export PYTHONPATH=$N2S_REPO/src:$N2S_REPO:$N2S_REPO/scripts
export N2S_PROFILE=r3 PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2
export PATH=$N2S_ROOT/tools/eda_bin:$PATH
source /root/miniconda3/etc/profile.d/conda.sh
conda activate n2s
export PYTHON=$(command -v python)
