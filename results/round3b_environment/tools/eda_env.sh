# ANCHOR round-3 EDA toolchain environment (pw-server).  Usage:  source /media/lenovo/data2/netlist2schematic/tools/eda_env.sh [sky130A|ihp-sg13g2]
# Documented in refine-logs/round3/TOOLCHAIN.md.  Does not activate conda and does not touch the n2s env.
# Only the four tools (plus magic's ext2spice/ext2sim) are put on PATH through a shim directory, so the env's
# bundled bzip2/gettext/ncurses/tclsh binaries do not shadow system tools.
N2S_ROOT=/media/lenovo/data2/netlist2schematic
export N2S_EDA_ENV=$N2S_ROOT/envs/eda
export N2S_EDA_BIN=$N2S_ROOT/tools/eda_bin
case ":$PATH:" in *":$N2S_EDA_BIN:"*) ;; *) export PATH=$N2S_EDA_BIN:$PATH ;; esac

# tool paths (tests read N2S_XSCHEM; the others are for the WP-E/WP-V wrappers)
export N2S_XSCHEM=$N2S_EDA_ENV/bin/xschem       # conda litex-hub xschem 3.4.4_558_g6405ac4c (prints "XSCHEM V3.4.5")
export N2S_NETGEN=$N2S_EDA_ENV/bin/netgen       # litex-hub netgen 1.5.272_0_g178af5f
export N2S_NGSPICE=$N2S_EDA_ENV/bin/ngspice     # conda-forge ngspice 41 (hb224a76_0)
export N2S_MAGIC=$N2S_EDA_ENV/bin/magic         # litex-hub magic 8.3.465_0_g5477395
export N2S_LIBAVOID=$N2S_ROOT/tools/libavoid    # npm libavoid-js 0.5.0-beta.5 (node_modules/libavoid-js)
export XSCHEM_SHAREDIR=$N2S_EDA_ENV/share/xschem

# PDKs: one PDK_ROOT holds both (open_pdks layout: $PDK_ROOT/$PDK/libs.tech/...)
export PDK_ROOT=$N2S_ROOT/pdk
export XSCHEM_RC_SKY130A=$PDK_ROOT/sky130A/libs.tech/xschem/xschemrc
export XSCHEM_RC_SG13G2=$PDK_ROOT/ihp-sg13g2/libs.tech/xschem/xschemrc
export NETGEN_SETUP_SKY130A=$PDK_ROOT/sky130A/libs.tech/netgen/sky130A_setup.tcl
export NETGEN_SETUP_SG13G2=$PDK_ROOT/ihp-sg13g2/libs.tech/netgen/ihp-sg13g2_setup.tcl
export NGSPICE_LIB_SKY130A=$PDK_ROOT/sky130A/libs.tech/ngspice/sky130.lib.spice
export NGSPICE_MODELS_SG13G2=$PDK_ROOT/ihp-sg13g2/libs.tech/ngspice/models

# eda_pdk sky130A|ihp-sg13g2 : select the active PDK (sets PDK, XSCHEM_RC, NETGEN_SETUP)
eda_pdk() {
  case "$1" in
    sky130A|sky130) export PDK=sky130A; export XSCHEM_RC=$XSCHEM_RC_SKY130A; export NETGEN_SETUP=$NETGEN_SETUP_SKY130A ;;
    ihp-sg13g2|sg13g2) export PDK=ihp-sg13g2; export XSCHEM_RC=$XSCHEM_RC_SG13G2; export NETGEN_SETUP=$NETGEN_SETUP_SG13G2 ;;
    *) echo "eda_pdk: unknown PDK '$1' (sky130A | ihp-sg13g2)" >&2; return 1 ;;
  esac
}
eda_pdk "${1:-${PDK:-sky130A}}"

# Headless invocations (verified 2026-10-15; see TOOLCHAIN.md section 4).  Prefer the wrappers:
#   $N2S_EDA_TOOLS/xschem_netlist.sh [--lvs] [--rcfile RC|--norc] cell.sch out.spice    (exit 0/1/2/3)
#   $N2S_EDA_TOOLS/netgen_lvs.sh a.spice cellA b.spice cellB "$NETGEN_SETUP" report_prefix  (prints MATCH|...)
#   bash $N2S_EDA_TOOLS/eda_selftest.sh [--quick]                                           (21 checks)
# Raw xschem (the private XSCHEM_TMP_DIR is required for concurrent runs; PDK must match the rc file):
#   d=$(mktemp -d); env -u DISPLAY HOME=$d xschem -n -s -q -x -r --preinit "set XSCHEM_TMP_DIR $d" \
#       --rcfile "$XSCHEM_RC" --tcl 'set bespice_listen_port {}' -o <outdir> -N <cell>.spice <cell>.sch
#   LVS-mode netlist (.subckt/.ends + *.PININFO, symbols' lvs_format): add  --tcl 'set bespice_listen_port {}; set lvs_netlist 1'
# netgen (exit status is 0 for match and mismatch alike; parse "Final result" in report.txt or report.json):
#   netgen -batch lvs "a.spice cellA" "b.spice cellB" "$NETGEN_SETUP" report.txt -json
# ngspice:  ngspice -b deck.cir   (write absolute .lib paths: ngspice does not expand $PDK_ROOT in .lib/.include)
export N2S_EDA_TOOLS=$N2S_ROOT/tools