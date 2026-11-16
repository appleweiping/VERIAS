#!/usr/bin/env python3
"""Build data/r6_bench/: one folder per benchmark pair (generation input netlist + official reference drawing).

  source scripts/env_local.sh && python scripts/r6_bench_build.py [--ext /home/user/ext_data] [--out data/r6_bench]

Sources (read only, never modified):
  * ALIGN: data/align_pairs/ (39 pairs, ALIGN-public commit 8d3cc2e, BSD-3-Clause); per-pair decisions are in ALIGN below.
  * External: <ext>/CANDIDATES.json `recommended_subset` (68 pairs) + the 11 reviewed spare alternates (ALTERNATES):
    AnalogGenie (MIT; Book figures are book/IEEE figures, research use only), AMSbench topology task (no license
    stated), Image2Net validation golden set (Apache-2.0; converted SPICE from <ext>/image2net/converted_spice).

Per pair it writes input.sp (plain SPICE for scripts/run_align_deepseek.load_item and n2s.design_hierarchy.parse_design),
reference.png (+ reference_alt.png), meta.json; and manifest.json for the whole set. Conversion is faithful: every DUT
device keeps its instance name, terminal order, model name and parameter text, and the source hierarchy is kept; only
syntax is translated (Spectre -> SPICE), non-DUT material is removed, and SPICE-mandated renames are recorded in meta.
The output is deterministic (no timestamps; images re-encoded with fixed settings). Nothing under src/ is changed.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "src", ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

ALIGN_DIR = ROOT / "data" / "align_pairs"
MAX_PNG = 1_500_000
LICENSES = {
    "align": "BSD-3-Clause (ALIGN-public, commit 8d3cc2e)",
    "analoggenie": "MIT (AnalogGenie); Book figures are reproduced book/IEEE figures, research use only",
    "amsbench_topology": "none stated (AMSbench topology task; derived from AnalogGenie, MIT, figures research use only)",
    "image2net": "Apache-2.0 (Image2Net / ci2n_datasets validation set)",
}
ALTERNATES = ["ag_605", "ag_389", "ag_378", "ag_642", "ag_1049", "i2n_007", "i2n_039", "i2n_016", "i2n_025",
              "i2n_096", "ag_937"]
CAT_MAP = {"amplifier/OTA": "amplifier", "RF": "rf"}
CATEGORIES = {"current_mirror", "differential_pair", "amplifier", "comparator", "switched_capacitor",
              "power_management", "oscillator", "rf", "filter", "digital_logic_like", "hierarchical", "other"}

# ------------------------------------------------------------------------------------------------ ALIGN decisions
# mode 'subckt': the DUT is the named source subckt (everything else in the deck is removed).
# mode 'wrap'  : the DUT sits at the deck's top level; the kept top-level elements are wrapped in `.subckt top ports`.
#                `remove` lists the top-level testbench elements; every other top-level element is kept.
# The drawing review (names_match, abstractions, mismatches) comes from viewing each reference image next to the deck.
_HSC_NAMES = ("partial: ports clk/vin/vip/von/vop match; the drawing renumbers devices (drawing mn0/mn1 = input pair = "
              "netlist mn1/mn2, drawing mn2 = tail = netlist mn0) and names internal nets vx/vy/vxx/vyy (netlist "
              "vin_d/vip_d/vin_o/vip_o); nf annotations are the drawing's own")
ALIGN = {
    "ex_double_tail_sense_amplifier": dict(
        netlist="double_tail_sense_amplifier.sp", mode="subckt", top="double_tail_sense_amplifier",
        image=("double_tail_sense_amplifier.pdf", 1), category="comparator", family="align_dtsa",
        abstractions=["none"],
        names="partial: ports VIN/VIP/VON/VOP/DIN/DIP/VDD/VSS match; device labels drop the underscores "
              "(MTAILP1 = MTAIL_P_1, MRESN = MRESET_N, MINVPP = MINV_P_P); REGEN_SOURCE/PRE_AMP_SOURCE drawn as "
              "REGEN/PRE_AMP",
        mismatches=["the PMOS tail gates (MTAIL_P_1/2) are labelled 'clk' in the drawing; the netlist drives them "
                    "with CLK_B", "PDF page 2 holds only a detail fragment (MLOAD/MIN); page 1 is the reference"]),
    "ex_high_speed_comparator": dict(
        netlist="high_speed_comparator.sp", mode="subckt", top="high_speed_comparator",
        image=("high_speed_comparator.png",), category="comparator", family="align_hsc",
        abstractions=["inverter symbols (output buffers mp11/mn13, mp12/mn14)"], names=_HSC_NAMES,
        mismatches=["the drawing carries layout-constraint notes (MD: Net Matching / CC Matching)"]),
    "ex_high_speed_comparator_charge_flow": dict(
        netlist="high_speed_comparator_charge_flow.sp", mode="subckt", top="high_speed_comparator_charge_flow",
        image=("high_speed_comparator.png",), category="comparator", family="align_hsc",
        abstractions=["inverter symbols (output buffers mp11/mn13, mp12/mn14)"], names=_HSC_NAMES,
        mismatches=["netlist identical to ex_high_speed_comparator except the subckt name; same drawing file"]),
    "ex_switched_capacitor_filter": dict(
        netlist="switched_capacitor_filter.sp", mode="subckt", top="switched_capacitor_filter",
        image=("switched_capacitor_filter.PNG",), category="switched_capacitor", family="align_scf",
        abstractions=["opamp triangle (telescopic_ota instance xi0)", "switch symbols (MOS switches m0-m14)"],
        names="yes: switches M0-M14, capacitors C0-C9 and nets net60-net72, voutn/voutp match",
        mismatches=["phi1/phi2 (switch clocks) and the OTA biases vbiasn/vbiasp1/vbiasp2 are undriven internal nets "
                    "of the top cell (not ports) in the netlist; the drawing labels the clocks phi1/phi2"]),
    "ex_telescopic_ota": dict(
        netlist="telescopic_ota.sp", mode="subckt", top="telescopic_ota", image=("schematic.PNG",),
        category="amplifier", family="align_tel", abstractions=["none"],
        names="yes: M1-M10, Vbiasn/Vbiasp1/Vbiasp2, Vinp/Vinn, Voutp/Voutn, Id match (case only)",
        mismatches=["the drawing shows an ideal current source Id from VDD into node id; in the netlist id is a port "
                    "(no source)", "the subckt declares node 0 as a port (kept as written)"]),
    "ex_telescopic_ota_guard_ring": dict(
        netlist="telescopic_ota_guard_ring.sp", mode="subckt", top="telescopic_ota_guard_ring",
        image=("schematic.PNG",), category="amplifier", family="align_tel", abstractions=["none"],
        names="yes: M1-M10 and the bias/input/output names match (case only)",
        mismatches=["the drawing shows the Id current source; in this netlist id is an internal net (not a port) "
                    "with no current input", "nmos m3-m6 bulks connect to 0 while vss is a port (as written)"]),
    "cdb_tb_single_ended_ota_testbench_2s_ota": dict(
        netlist="2s_ota.sp", mode="subckt", top="DUT", image=("2s_ota.png",), category="amplifier",
        family="align_tb_2s", abstractions=["none"],
        names="partial: m0-m7, Vn/Vp/Vout/Ibias/Vdd/Vss match; compensation drawn as Cc/Rc (netlist c0/r0)",
        mismatches=[]),
    "cdb_tb_single_ended_ota_testbench_5t_ota": dict(
        netlist="5t_ota.sp", mode="subckt", top="DUT", image=("5t_ota.png",), category="amplifier",
        family="align_5t", abstractions=["none"], names="yes: m0-m5 and Vp/Vn/Vout/Ibias/Vdd/Vss match",
        mismatches=[]),
    "cdb_tb_single_ended_ota_testbench_cascode_ota": dict(
        netlist="cascode_ota.sp", mode="subckt", top="DUT", image=("cascode_ota.png",), category="amplifier",
        family="align_tb_cascode", abstractions=["none"],
        names="yes: m1-m10 and Vp/Vn/Vout/Vb2/Ibias/Vdd/Vss match", mismatches=[]),
    "cdb_tb_single_ended_ota_testbench_cm_ota": dict(
        netlist="cm_ota.sp", mode="subckt", top="DUT", image=("cm_ota.png",), category="amplifier",
        family="align_tb_cm", abstractions=["none"], names="yes: m0-m10 and port names match", mismatches=[]),
    "cdb_tb_single_ended_ota_testbench_lv_cas_ota": dict(
        netlist="lv_cas_ota.sp", mode="subckt", top="DUT", image=("lv_cas_ota.png",), category="amplifier",
        family="align_tb_lvcas", abstractions=["none"], names="yes: m1-m8 and port names match", mismatches=[]),
    "cdb_lfa_cascode_current_mirror_ota": dict(
        netlist="cascode_current_mirror_ota.sp", mode="wrap", top="cascode_current_mirror_ota",
        ports=["vinn", "vinp", "voutp", "net17", "vbiasn", "vbiasp"],
        remove=["i4", "c2", "v0", "i1", "i2", "v3", "v4"], image=("schematic.jpg",), category="amplifier",
        family="align_ccm_ota", abstractions=["none"],
        names="partial: M10-M27, M1nup/M1ndown/M1pup/M1pdown, vinn/vinp/voutp/vbiasn/vbiasnd/vbiasp match; "
              "net17 is labelled Id",
        mismatches=["hand-drawn scan; the drawing shows no bias current sources and no load capacitor (testbench "
                    "i1/i2/i4/c2 removed)"]),
    "cdb_lfa_comparator_clocked": dict(
        netlist="Netlist_comparator", mode="wrap", top="Comp", ports=["VDD", "GND", "CLK", "VINP", "VINN", "Q", "QB"],
        remove=[], image=("Schematic.PNG",), category="comparator", family="align_comp_clk",
        abstractions=["NOR gate symbols (NOR instances I0, I1)"],
        names="yes: M0-M12, I0/I1, OUT/OUTP and pins VDD/GND/CLK/VINP/VINN/Q/QB match", mismatches=[]),
    "cdb_lfa_comparator_not_clocked": dict(
        netlist="Netlist", mode="wrap", top="c_23Dec_2017_comparator_symbol",
        ports=["Vdd", "cgnd", "Vp", "Vn", "Vout"], remove=[], image=("Schematic.png",), category="comparator",
        family="align_comp_nclk", abstractions=["none"],
        names="partial: M0-M21, net names and Vp/Vn/Vout/cgnd match; the supply pin is drawn as cVdd (netlist Vdd); "
              "models drawn as nmos_rf/pmos_rf/pch",
        mismatches=[]),
    "cdb_lfa_current_mirror_ota": dict(
        netlist="current_mirror_ota.sp", mode="wrap", top="current_mirror_ota",
        ports=["vinn", "vinp", "voutp", "id"], remove=["i4", "c2", "v3", "v4", "v5"], image=("schematic.jpg",),
        category="amplifier", family="align_cm_ota", abstractions=["none"],
        names="yes: M10-M21, M18s/M20s, vinn/vinp/voutp/vbiasnd match",
        mismatches=["hand-drawn scan; no current source or load capacitor drawn (testbench i4/c2 removed)"]),
    "cdb_lfa_five_transistor_ota": dict(
        netlist="five_transistor_OTA.sp", mode="subckt", top="five_transistor_OTA", image=("schematic.PNG",),
        category="amplifier", family="align_5t", abstractions=["none"],
        names="no: the drawing labels devices M1-M6 and nodes 1-5; the netlist uses xp0/xp1/xn0-xn3 and *_ota nets",
        mismatches=["the drawing also shows the bias current source and the load capacitor, which exist only in the "
                    "testbench (i5, c1), not in the DUT subckt"]),
    "cdb_lfa_five_transistor_ota_stacked_single_ended": dict(
        netlist="2019_10_01_5t_OTA.sp", mode="wrap", top="c_2019_10_01_5t_OTA", ports=["net17", "net15", "vout", "vdd"],
        remove=["v2", "v1", "v0"], image=("schematic.PNG",), category="amplifier", family="align_5t_stacked",
        abstractions=["none"], names="yes: M0-M5 and M0s-M5s match (case only); nets are not labelled",
        mismatches=[]),
    "cdb_lfa_five_transistor_ota_v2": dict(
        netlist="2019_10_01_5t_OTA.sp", mode="wrap", top="c_2018_11_09_ASAP7_ota", ports=["net17", "net15", "vout", "vdd"],
        remove=["v2", "v1", "v0"], image=("schematic.PNG",), category="amplifier", family="align_5t",
        abstractions=["none"],
        names="no: drawing M1 (diode) = m5, M2 (tail) = m4, M3/M4 (inputs) = m0/m3, M5/M6 (loads) = m1/m2; nodes "
              "numbered 1-5",
        mismatches=["same drawing file as cdb_lfa_five_transistor_ota"]),
    "cdb_lfa_fully_differential_telescopic_ota": dict(
        netlist="Netlist", mode="subckt", top="DC_converter_2018_11_09_telescopic_ota_schematic",
        image=("Schematic.PNG",), category="amplifier", family="align_tel", abstractions=["none"],
        names="partial: Vinp/Vinn/Voutp/Voutn/Vbiasn/Vbiasp1 labels match; no device labels; the netlist calls the "
              "cascode bias vbiasp (drawing Vbiasp2)",
        mismatches=["the drawing's tail mirror (diode + tail sharing a gate) differs: netlist m4 gate is the port "
                    "vbiasnd and m5 is a separate diode on port D1",
                    "vbiasn/vbiasp/vbiasp1 are undriven internal nets of the subckt (not ports)",
                    "the netlist has load capacitors c2/c3 and no Id source; the drawing has the Id source and no "
                    "load capacitors"]),
    "cdb_lfa_non_overlapping_clock_generator": dict(
        netlist="Netlist", mode="wrap", top="NON_OVLP3", ports=["VDD", "GND", "CLK", "A", "B", "C", "D"], remove=[],
        image=("Schematic.PNG",), category="digital_logic_like", family="align_novlp",
        abstractions=["NOR gate symbols", "NAND gate symbols", "inverter symbols"],
        names="no: the drawing's pin and instance labels are not legible", mismatches=[]),
    "cdb_lfa_switched_capacitor_filter": dict(
        netlist="2019_06_19_SC_Filter_testbench.sp", mode="wrap", top="c_2018_11_09_SCFilter",
        ports=["vinp", "vinn", "voutp", "voutn", "phi1", "phi2", "agnd", "id", "vbiasn", "vbiasp1", "vbiasp2", "vdd",
               "vss"],
        remove=["i5", "xi3", "v0", "v11", "v7", "v6", "v5", "v2", "v1", "v3", "v4", "v10", "v8", "v9", "xi13"],
        image=("schematic.PNG",), category="switched_capacitor", family="align_scf",
        abstractions=["opamp triangle (telescopic_ota instance xi0)", "switch symbols (MOS switches)"],
        names="partial: relabelled copy of the examples/ drawing (C1/C2/C3/CA/CL, phi1/phi2); no switch or net names",
        mismatches=["the clock generator (xi3), the SC common-mode feedback (xi13) and all sources are testbench "
                    "parts not drawn; removed"]),
    "cdb_lfa_telescopic_ota_fully_differential": dict(
        netlist="2019_05_19_continuous_time_CMFB.sp", mode="subckt", top="telescopic_ota", image=("schematic.PNG",),
        category="amplifier", family="align_tel", abstractions=["none"],
        names="partial: same drawing as ex_telescopic_ota (M1-M10); the netlist uses m0-m9; bias names "
              "vbiasp1/vbiasp2 are swapped relative to the drawing (vbiasp2 = cascode here)",
        mismatches=["netlist m4 (tail) gate is the port vbiasnd (driven by the CT-CMFB in the testbench), m5 is a "
                    "diode on D1 alone; the drawing shows a mirror sharing one gate",
                    "the drawing shows the Id current source (testbench i5, removed with the testbench)"]),
    "cdb_lfa_telescopic_ota_fully_differential_sc_cmfb": dict(
        netlist="2019_04_10_fully_differential_telescopic_OTA_single_devices_testbench.sp", mode="subckt",
        top="DC_converter_2018_11_09_telescopic_ota_schematic", image=("schematic.PNG",), category="amplifier",
        family="align_tel", abstractions=["none"],
        names="partial: same drawing as ex_telescopic_ota (M1-M10); netlist m0-m9; bias and I/O names match",
        mismatches=["netlist m4 (tail) gate is the port vbiasnd (SC-CMFB output in the testbench) and m5 is a diode on "
                    "D1 alone; the drawing shows a mirror sharing one gate",
                    "ports vdd and vss are unused inside the subckt (it uses the global vdd! and 0), kept as written"]),
    "cdb_lfa_telescopic_ota_stacked_single_ended": dict(
        netlist="2019_10_07_telescopic_OTA_with_bias.sp", mode="subckt", top="telescopic_ota",
        image=("schematic.PNG",), category="amplifier", family="align_tel_stacked", abstractions=["none"],
        names="yes: M0-M17 with *s stack partners, Vbiasn/Vbiasp/vpgate/vout/Vinp/Vinn match",
        mismatches=["the drawing shows the bias current source and the output load capacitor, which are testbench "
                    "elements (i5, c1) outside the DUT subckt"]),
    "cdb_pm_charge_pump": dict(
        netlist="Netlist", mode="wrap", top="ChargePump", ports=["VDD", "GND", "PU", "PD", "VCTL"], remove=[],
        image=("Schematic.PNG",), category="power_management", family="align_cp",
        abstractions=["NAND gate symbol", "NOR gate symbol", "inverter symbols"],
        names="yes: M0-M19, C0-C5, I0/I1/I10/I11, VSTEPU/VSTEPD/PUB/PDB/VPULSEU/VPULSED and pins match",
        mismatches=[]),
    "cdb_pm_gate_driver_dldo": dict(
        netlist="Netlist.txt", mode="wrap", top="c_31Dec_2017_Driver_cap",
        ports=["Din", "Dout", "Vb", "ss", "ss_bar_sres_nmos", "ss_bar_sres_pmos", "sres_nmos", "sres_pmos",
               "lres_nmos", "lres_pmos", "Vdd", "gnd"], remove=[],
        image=("Schematic.PNG",), alt_image=("Circuit_diagram_gate_driver.PNG",), category="power_management",
        family="align_gate_drv", abstractions=["none"],
        names="no: the transistor-level drawing carries no labels",
        mismatches=["reference_alt (Circuit_diagram_gate_driver.PNG) is the conceptual paper figure: long-L MOS drawn "
                    "as resistors (RTUP/RTDN, 200K/50K), small switches drawn as switch symbols"]),
    "cdb_pm_sc_dc_dc_converter_3_1": dict(
        netlist="sc_dc_dc_conv_schematic.sp", mode="subckt", top="sc_dc_dc_converter", image=("schematic.png",),
        category="power_management", family="align_scdcdc",
        abstractions=["switch symbols (MOS switches)", "block diagram (battery/converter/load, clock generator)"],
        names="partial: Vin/Vout/Vss/phi1/phi2 match; capacitors drawn C1/C2 (netlist c0/c1); switches unnamed",
        mismatches=["the netlist drives the two NMOS switches with phi2_bar; the drawing labels all bottom switches "
                    "phi2"]),
    "cdb_rf_bandpass_filter": dict(
        netlist="BPF6_10G_2BITS.sp", mode="wrap", top="BPF6_10G_2BITS",
        ports=["inp", "inm", "outp", "outm", "vtune", "dig_bpf<3>", "dig_bpf<2>", "dig_bpf<1>", "dig_bpf<0>",
               "vddsw", "vdd_bpf0p5", "vss"], remove=[], image=("Schematic.jpg",), category="rf",
        family="align_rf_bpf",
        abstractions=["capacitor bank (xi5) drawn as two capacitors", "varactor symbols (moscap)",
                      "centre-tapped inductor"],
        names="no: conceptual figure without labels",
        mismatches=["simplified conceptual figure; the capacitor-bank decoder logic and bias resistors are not drawn"]),
    "cdb_rf_lna": dict(
        netlist="LNA_QM.sp", mode="wrap", top="LNA_QM",
        ports=["in", "voutp", "voutn", "outp", "outn", "vmain", "vaux", "sf_bias", "vdd", "vss"], remove=[],
        image=("Schematic.jpg",), category="rf", family="align_rf_lna", abstractions=["none"],
        names="no: conceptual figure (VIN, VOUT+/-, VBIAS only)",
        mismatches=["the drawing is a simplified conceptual core (two transistors, RL||L loads, bias RC); the netlist "
                    "adds source-follower buffers (xm10/xm12), resistor ladders, decoupling capacitors and the input "
                    "inductor"]),
    "cdb_rf_mixer": dict(
        netlist="mixer.sp", mode="wrap", top="Mixer",
        ports=["rfp", "lop", "lom", "outp", "outm", "mixer_tail_iin", "vdd", "vss"], remove=[],
        image=("Schematic.jpg",), category="rf", family="align_rf_mixer", abstractions=["none"],
        names="no: conceptual figure (VRF+/-, VLO+/-, VIF, VBIAS2)",
        mismatches=["the drawing is a conceptual double-balanced core; the netlist has the RF coupling capacitor only "
                    "on rfp (no rfm input), resistor-network subckts, dummy devices (xm29, xm43, xm44<1:8>, "
                    "xr1<1:4>, xr5<1:4>) and bias mirrors not drawn"]),
    "cdb_rf_oscillator": dict(
        netlist="ILO_10G_2BITS.sp", mode="wrap", top="ILO_10G_2BITS",
        ports=["inp", "inm", "outp", "outm", "vtune", "dig_vco<3>", "dig_vco<2>", "dig_vco<1>", "dig_vco<0>",
               "vddsw", "vdd_vco0p5", "vss"], remove=[], image=("Schematic.jpg",), category="oscillator",
        family="align_rf_ilo",
        abstractions=["capacitor bank drawn as two capacitors", "varactor symbols", "centre-tapped inductor"],
        names="partial: VOUT+/VOUT- only; conceptual figure",
        mismatches=["simplified conceptual figure; the VCO and the injection stages are separate subckts "
                    "(VCO_10G_2BITS, ILO_IN_V5_CROSS) and the capacitor-bank decoder is not drawn"]),
    "cdb_wl_adder": dict(
        netlist="adder.sp", mode="subckt", top="adder", image=("adder_schematic.png",), category="amplifier",
        family="align_wl_adder", abstractions=["none"],
        names="partial: vps/vgnd/vout match; the drawing's pins are vin_adder/vout_adder/vb_nfet_adder/vb_pfet_adder "
              "(netlist vin/vout/vbn/vbp); no device labels",
        mismatches=["the drawing has a load capacitor vout-vgnd that neither adder.sp nor Netlist.sp contains",
                    "Netlist.sp (the other non-testbench deck) describes the same circuit with nfet2x/pfet2x "
                    "sub-cells and parameters; adder.sp is used because its flat MOS list matches the drawing"]),
    "cdb_wl_double_tail_sense_amplifier": dict(
        netlist="double_tail_sense_amplifier.sp", mode="subckt", top="double_tail_sense_amplifier",
        image=("double_tail_sense_amplifier_schematic.png",), category="comparator", family="align_dtsa",
        abstractions=["none"], names="no: no legible labels",
        mismatches=["the drawing shows every transistor as a two-transistor series stack (24 symbols; netlist 12 "
                    "MOS)", "the netlist groups the cross-coupled latch in common_centroid_* sub-cells; the drawing "
                    "is flat"]),
    "cdb_wl_linear_equalizer_2_switches": dict(
        netlist="linear_equalizer_2_switches.sp", mode="subckt", top="linear_equalizer_2_switches",
        image=("linear_equalizer_2_switches.png",), category="amplifier", family="align_wl_le",
        abstractions=["none"], names="partial: pin labels vps/vout1/vout2/vin1/vin2/s0/s1/vmirror/vgnd; no device labels",
        mismatches=["each switch MN10/MN11 is drawn as two series transistors"]),
    "cdb_wl_linear_equalizer_4_switches": dict(
        netlist="linear_equalizer_4_switches.sp", mode="subckt", top="linear_equalizer_4_switches",
        image=("linear_equalizer_4_switches_schematic.png",), category="amplifier", family="align_wl_le4",
        abstractions=["none"], names="no: pin labels not legible",
        mismatches=["each switch MN10-MN13 is drawn as two series transistors"]),
    "cdb_wl_single_to_differential_converter": dict(
        netlist="single_to_differential_converter.sp", mode="subckt", top="single_to_differential_converter",
        image=("single_to_differential_converter_schematic.png",), category="amplifier", family="align_wl_s2d",
        abstractions=["none"], names="no: no legible labels", mismatches=[]),
    "cdb_wl_transimpedance_amplifier": dict(
        netlist="transimpedance_amplifier.sp", mode="subckt", top="transimpedance_amplifier",
        image=("transimpedance_amplifier.png",), category="amplifier", family="align_wl_tia",
        abstractions=["none"], names="no: no legible labels", mismatches=[]),
    "cdb_wl_variable_gain_amplifier": dict(
        netlist="variable_gain_amplifier.sp", mode="subckt", top="variable_gain_amplifier",
        image=("variable_gain_amplifier.png",), category="amplifier", family="align_wl_vga",
        abstractions=["each finger (nf) drawn as a separate parallel transistor"], names="no: no legible labels",
        mismatches=["the drawing expands nf=3/nf=8 devices into parallel transistor arrays (~110 symbols for 16 MOS)"]),
    "cdb_wl_variable_gain_amplifier_4_level": dict(
        netlist="variable_gain_amplifier_4_level.sp", mode="subckt", top="variable_gain_amplifier",
        image=("variable_gain_amplifier_4_level.png",), category="amplifier", family="align_wl_vga4",
        abstractions=["none"], names="no: no legible labels",
        mismatches=["the primary file is a Spectre testbench; only the variable_gain_amplifier subckt is kept"]),
}
DEV_ALIGN = [k for k in ALIGN if k.startswith("ex_")]

# drawing review of the external pairs (viewed next to their netlists); anything not listed takes the dataset default
EXT_DEFAULT_NAMES = {
    "analoggenie": "no: the Book figure uses the book's own labels (e.g. M1.. vs netlist M0..); reference_alt "
                   "(Cadence) carries the netlist names",
    "amsbench_topology": "yes: AMSbench re-labelled the netlist to the Book figure (devices and pins)",
    "image2net": "partial: device names are auto-generated (M1.., R1..); labelled nets keep the figure's names",
}
EXT_REVIEW: dict = {
    # names/abstractions/mismatches from viewing reference.png next to input.sp (2026-11-07); sources drawn in a
    # figure but absent from the netlist are AnalogGenie's convention (an ideal source becomes a port)
    "ag_843": dict(mismatches=["the figure's I_REF current source is the port IREF1"]),
    "ag_622": dict(names="no: Q1-Q3/R1-R2 in the figure vs Q0/Q2/Q3/R0/R1", mismatches=[
        "LTspice-style figure; the current sink I1 is the port IOUT1; BJT substrates are node 0 (figure: SUB pin)"]),
    "ag_672": dict(names="no: the figure labels the MOS devices Q1-Q4 (netlist M0-M3)",
                   mismatches=["the figure's input current source Iin is the port IIN1"]),
    "ag_933": dict(names="partial: M1-M4 in the figure vs M0-M3 in the netlist",
                   mismatches=["the two I_REF sources are the ports IREF1/IREF2"]),
    "ag_71": dict(mismatches=["the tail source I_SS is the port IB1"]),
    "ag_82": dict(mismatches=["the tail source I_SS is the port IB1; Vcont is the port pair VCONT1/VCONT2"]),
    "ag_142": dict(mismatches=["the gates of M3/M6 (unlabelled bias) are ports VB1/VB2"]),
    "ag_129": dict(mismatches=["the bias source I_B1 is the port IB1"]),
    "ag_653": dict(mismatches=["the figure's current sources I1/I2 are the ports IB1/IB2; the speaker load is R4"]),
    "ag_1008": dict(names="no: the book numbers M1-M28, the netlist M0-M27 in a different order"),
    "ag_749": dict(mismatches=["clock phases phi1/phi1a/phi2 are the ports VCONT1-VCONT3"]),
    "ag_1051": dict(abstractions=["brackets 'Pre-amplifier' / 'Dynamic latch' (annotation only)"]),
    "ag_1039": dict(abstractions=["shaded preamplifier/latch regions (annotation only)"],
                    mismatches=["the dashed input capacitors are drawn as open terminals; they are C0/C1 in the "
                                "netlist"]),
    "ag_388": dict(names="no: M1/M2/CH in the figure vs M3/M4/C0"),
    "ag_391": dict(names="partial: M1-M5/C1-C2 in the figure vs M0/M3/M5/M8/M9/C0/C1"),
    "ag_390": dict(mismatches=["the tail source I_SS is the port IB1; the figure greys out M2 ('Off')"]),
    "ag_393": dict(abstractions=["switch symbols S1-S5 (TRANSMISSION_GATE instances XI5-XI9)"],
                   mismatches=["the reference current source I_REF is the port IREF1"]),
    "ag_395": dict(abstractions=["switch symbols (TRANSMISSION_GATE instances XI8-XI11)"],
                   mismatches=["the tail source I_SS is the port IB1"]),
    "ag_736": dict(names="no: Q1/Q2/R in the figure vs M0/M1/R0"),
    "ag_381": dict(names="partial: Q1/Q2, R1-R3 labels exist in both but are assigned differently"),
    "ag_730": dict(names="no: Q1/Q2/Q7/Q10/Q11, R1-R5 in the figure vs Q0-Q4, R0-R4"),
    "ag_553": dict(mismatches=["I_REF is the port IB1; Up/Down are the ports VCONT1/VCONT2"]),
    "ag_821": dict(names="no: unlabelled MOS; inductors L and capacitors C"),
    "ag_1177": dict(abstractions=["varactor symbols Cvar (PMOS M2/M3 with drain=source=bulk in the netlist)"],
                    mismatches=["the bias source Ibias is the port IB1"]),
    "ag_406": dict(mismatches=["the three tail sources I_SS are the ports IB1-IB3"]),
    "ag_526": dict(mismatches=["the sources I1/I2 are the ports IB1/IB2"]),
    "ag_547": dict(abstractions=["charge-pump block 'CP' (the port VCONT1 in the netlist)",
                                 "MOS-varactor symbols"],
                   mismatches=["the CP block is replaced by the port VCONT1; the tail source is the port IB1"]),
    "ag_1135": dict(abstractions=["output buffer in a dotted box (annotation)"]),
    "ag_511": dict(abstractions=["output buffer triangles (not in the netlist)"],
                   mismatches=["the figure's output buffers are not in the netlist"]),
    "ag_590": dict(abstractions=["dashed Class A / Class B boxes (annotation)"]),
    "ag_476": dict(abstractions=["inductor model in a dashed box"],
                   mismatches=["the test source Vin is not in the netlist; part of the inductor-model resistors "
                               "are dropped"]),
    "ag_1099": dict(abstractions=["lumped quarter-wave networks in dashed boxes"]),
    "ag_1096": dict(mismatches=["the sources I_B/2 and I_A/2 are the ports IB1/IB2"]),
    "ag_651": dict(names="partial: R1/C1 in the figure vs R0/C0"),
    "ag_774": dict(mismatches=["the sources (n+1)I_B are the ports IB1/IB2"]),
    "ag_780": dict(same="yes, with source substitutions (see drawing_mismatches)",
                   mismatches=["the figure's ideal current sources (I2 x2, 2I1, 2I2) are resistors R2-R5 in the "
                               "netlist"]),
    "ag_602": dict(abstractions=["inverter symbol (INVERTER instance XI4)", "dashed flip-flop boxes FF1/FF2"]),
    "ag_1044": dict(abstractions=["inverter symbol (INVERTER instance XI0)"]),
    "ag_400": dict(abstractions=["switch symbols S1-S4 (TRANSMISSION_GATE instances)", "dashed Gm1/R/Gm2 boxes"],
                   mismatches=["the figure's current sources are the ports IB1-IB4"]),
    "ag_1052": dict(abstractions=["buffer triangles (INVERTER instances XI0/XI1)", "stage brackets (annotation)"]),
    "ag_666": dict(names="partial: R/D in the figure vs R0/D0"),
    "ag_603": dict(mismatches=["the figure's 0.4 mA sources are the ports IB1/IB2; the grey test source Vx is not "
                               "in the netlist; W/L annotations"]),
    "ag_605": dict(names="no: Q1/Q2/R1/R2 in the figure vs Q0/Q1/R0/R1",
                   mismatches=["I1 is the port IB1, I2 the port IOUT1; substrates are node 0 (figure: SUB pin)"]),
    "ag_389": dict(names="partial: M1/M2 match; both capacitors are labelled CH (netlist C0/C1)"),
    "ag_378": dict(mismatches=["the tail source I_SS is the port IB1"]),
    "ag_642": dict(names="partial: M1-M18 in the LTspice figure vs M0-M17 (small text)"),
    "ag_1049": dict(names="no: low-resolution paper scan, labels unreadable"),
    "ag_937": dict(category="power_management", names="partial: M1/M2 in the figure vs M1/M0"),
    "amsb_medium_832": dict(mismatches=["the input is drawn as a terminal pair (vi), no source"]),
    "i2n_057": dict(abstractions=["fully differential opamp triangle (OPAMP_FD black box)"]),
    "i2n_110": dict(abstractions=["opamp triangle (OPAMP_SE black box)"]),
    "i2n_090": dict(abstractions=["opamp triangle (OPAMP_SE black box)"]),
    "i2n_102": dict(abstractions=["opamp triangle (OPAMP_SE black box)"]),
    "i2n_009": dict(abstractions=["opamp triangle 'OPA' (OPAMP_SE black box)", "dashed start-up / BGR core boxes"]),
    "i2n_016": dict(abstractions=["opamp triangle (OPAMP_SE black box)"]),
    "i2n_025": dict(abstractions=["opamp triangle A1 (OPAMP_SE black box)"]),
    "i2n_096": dict(category="amplifier", abstractions=["opamp triangle (OPAMP_SE black box)"]),
    "i2n_120": dict(abstractions=["transconductor triangles +Gm1/+Gm2/-GmP (AMP1 black boxes)"]),
    "i2n_007": dict(abstractions=["dashed outline (annotation)"]),
    "i2n_039": dict(abstractions=["dashed bandgap core / start-up / error amplifier boxes (annotation)"]),
    "i2n_024": dict(abstractions=["bracketed bandgap core / bias / start-up sections (annotation)"]),
    "i2n_029": dict(abstractions=["bracketed start-up / bias / bandgap core sections (annotation)"]),
}


# ------------------------------------------------------------------------------------------------ helpers
def sha256(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rel(p: Path) -> str:
    p = Path(p).resolve()
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return str(p)


MOS_RE = re.compile(r"^(n|p|(nmos|pmos|nch|pch|nfet|pfet)\w*)$", re.I)
R_MODELS, C_MODELS, L_MODELS = {"resistor", "res"}, {"capacitor", "cap"}, {"inductor", "ind"}
PDK_PASSIVE = {"resistor": "res", "res": "res", "mimcap": "cap", "capacitor": "cap", "ind": "ind", "inductor": "ind"}
SPECTRE_ANALYSES = {"options", "tran", "ac", "dc", "info", "noise", "sp", "pss", "pac", "stb", "xf", "sweep",
                    "montecarlo", "pz"}


@dataclass
class Elem:
    name: str
    nodes: list
    master: str | None        # model / subckt / None (value or source)
    rest: list                # positional tokens after the master/nodes that are not k=v (values, DC 0, ...)
    kv: list                  # k=v tokens, verbatim
    syntax: str               # 'spice' | 'spectre'
    line: int
    scope: str | None = None


@dataclass
class Cell:
    name: str
    ports: list
    elems: list = field(default_factory=list)
    params: list = field(default_factory=list)   # verbatim .param lines inside the cell
    line: int = 0
    end_name: str | None = None


@dataclass
class Deck:
    cells: dict = field(default_factory=dict)    # name -> Cell (source order)
    top: list = field(default_factory=list)      # top-level elements
    globals_: list = field(default_factory=list)
    top_params: list = field(default_factory=list)
    dropped: list = field(default_factory=list)  # (line, kind, text) non-element material dropped by the reader
    n_comments: int = 0
    spectre: bool = False
    text: str = ""


def _logical_lines(text: str):
    """(first line number, text) with SPICE '+' and Spectre trailing '\\' continuations joined; CR removed."""
    out = []
    raw = text.replace("\r", "").split("\n")
    for i, ln in enumerate(raw, 1):
        s = ln.rstrip()
        if s.lstrip().startswith("+") and out:
            out[-1][1] += " " + s.lstrip()[1:].strip()
            continue
        if out and out[-1][1].endswith("\\"):
            out[-1][1] = out[-1][1][:-1].rstrip() + " " + s.strip()
            continue
        out.append([i, s])
    return [(i, s) for i, s in out]


def _split_spice_elem(name, toks, line, cells_lower):
    pos = [t for t in toks if "=" not in t]
    kv = [t for t in toks if "=" in t]
    L = name[0].upper()
    if L in "MNP" and len(pos) >= 5:
        return Elem(name, pos[:4], pos[4], pos[5:], kv, "spice", line)
    if L in "RCL":
        return Elem(name, pos[:2], None, pos[2:], kv, "spice", line)
    if L in "VI":
        return Elem(name, pos[:2], None, pos[2:], kv, "spice", line)
    if L in "EG":
        return Elem(name, pos[:4], None, pos[4:], kv, "spice", line)
    if L in "DQ":
        return Elem(name, pos[:-1], pos[-1], [], kv, "spice", line)
    if L == "X":
        return Elem(name, pos[:-1], pos[-1], [], kv, "spice", line)
    raise ValueError(f"line {line}: unsupported element {name!r}")


def read_deck(text: str) -> Deck:
    """Light reader for the source decks used here (HSPICE, Spectre, AnalogGenie, mixed). It only splits statements;
    the strict front end (n2s.netlist) is run on the written input.sp."""
    d = Deck()
    d.text = text
    d.spectre = bool(re.search(r"^\s*simulator\s+lang\s*=\s*spectre", text, re.M | re.I)) or bool(
        re.search(r"^[ \t]*(subckt|ends)\b", text, re.M)) or bool(
        re.search(r"^[ \t]*[A-Za-z]\S*[ \t]*\([^)\n]*\)[ \t]*\S+", text, re.M))
    stack = []
    lines = _logical_lines(text)
    # first pass: subckt names (for instance classification)
    for _, s in lines:
        m = re.match(r"^\s*\.?subckt\s+(\S+)", s, re.I)
        if m:
            d.cells[m.group(1)] = None
    names_lower = {k.lower() for k in d.cells}
    d.cells = {}
    for ln, s in lines:
        st = s.strip()
        if not st:
            continue
        if st.startswith("*") or st.startswith("//"):
            d.n_comments += 1
            continue
        low = st.lower()
        m = re.match(r"^\.?subckt\s+(\S+)\s*(.*)$", st, re.I)
        if m:
            ports = m.group(2).replace("(", " ").replace(")", " ").split()
            if any("=" in p for p in ports):
                raise ValueError(f"line {ln}: subckt parameters are not handled: {st}")
            c = Cell(m.group(1), ports, line=ln)
            d.cells[c.name] = c
            stack.append(c)
            continue
        m = re.match(r"^\.?ends\b\s*(\S*)", st, re.I)
        if m and (low.startswith(".ends") or low.split()[0] == "ends"):
            c = stack.pop()
            c.end_name = m.group(1) or None
            continue
        if low.startswith("simulator"):
            d.dropped.append((ln, "simulator", st))
            continue
        m = re.match(r"^\.?global\s+(.*)$", st, re.I)
        if m and (low.startswith(".global") or low.split()[0] == "global"):
            d.globals_.append((ln, m.group(1).split()))
            continue
        if low.startswith(".param") or low.split()[0] == "parameters":
            if stack:
                stack[-1].params.append((ln, st))
            else:
                d.top_params.append((ln, st))
            continue
        if st.startswith("."):
            d.dropped.append((ln, "directive", st))
            continue
        toks = st.split()
        if len(toks) >= 2 and toks[1].lower() in SPECTRE_ANALYSES and "(" not in st:
            d.dropped.append((ln, "spectre_analysis", st))
            continue
        if toks[0] in ("simulatorOptions",) or re.match(r"^\w+\s+(options|info)\b", st):
            d.dropped.append((ln, "spectre_analysis", st))
            continue
        m = re.match(r"^(\S+)\s*\(([^)]*)\)\s*(\S+)\s*(.*)$", st)
        if m:
            rest = m.group(4).split()
            e = Elem(m.group(1), m.group(2).split(), m.group(3), [t for t in rest if "=" not in t],
                     [t for t in rest if "=" in t], "spectre", ln)
        else:
            e = _split_spice_elem(toks[0], toks[1:], ln, names_lower)
        if stack:
            e.scope = stack[-1].name
            stack[-1].elems.append(e)
        else:
            d.top.append(e)
    if stack:
        raise ValueError(f"unclosed subckt {stack[-1].name}")
    return d


def classify(e: Elem, cells_lower: set) -> str:
    """mos | subckt | blackbox | res | cap | ind | diode | bjt | vsrc | isrc | vcvs | vccs | pdk_passive | rcl_model"""
    m = (e.master or "").lower()
    L = e.name[0].upper()
    if e.master and m in cells_lower:
        return "subckt"
    if e.syntax == "spice" and L in "RCL":
        if e.rest and len(e.rest) == 1 and re.fullmatch(r"[A-Za-z_]\w*", e.rest[0]):
            t = e.rest[0].lower()
            if (L == "R" and t in R_MODELS) or (L == "C" and t in C_MODELS) or (L == "L" and t in L_MODELS):
                return {"R": "res", "C": "cap", "L": "ind"}[L]
            if not any(k.split("=")[0].lower() in ("r", "c", "l", "value") for k in e.kv):
                return "rcl_param_ref" if not e.kv else "rcl_model"
        return {"R": "res", "C": "cap", "L": "ind"}[L]
    if e.syntax == "spice" and L == "V":
        return "vsrc"
    if e.syntax == "spice" and L == "I":
        return "isrc"
    if e.syntax == "spice" and L in "EG":
        return {"E": "vcvs", "G": "vccs"}[L]
    if MOS_RE.match(m) and len(e.nodes) == 4:
        return "mos"
    if e.syntax == "spice" and L == "M":
        return "mos"
    if m in ("npn", "pnp"):
        return "bjt"
    if m == "diode":
        return "diode"
    if m in ("vsource",):
        return "vsrc"
    if m in ("isource",):
        return "isrc"
    if m in ("vcvs",):
        return "vcvs"
    if m in PDK_PASSIVE or m.startswith(("moscap", "spiral")):
        kind = PDK_PASSIVE.get(m, "cap" if m.startswith("moscap") else "ind")
        if len(e.nodes) == 2 and m in ("resistor", "capacitor", "inductor", "res", "ind"):
            return kind
        if len(e.nodes) == 2:
            return "rcl_model"
        return "pdk_passive"
    return "blackbox" if (e.name[0] in "xXIi" or e.syntax == "spectre") else "unknown"


_LETTER = {"mos": "M", "subckt": "X", "blackbox": "X", "res": "R", "cap": "C", "ind": "L", "diode": "D", "bjt": "Q",
           "vsrc": "V", "isrc": "I", "vcvs": "E", "vccs": "G", "rcl_model": None, "rcl_param_ref": None}
_RCL_LETTER = {"resistor": "R", "res": "R", "capacitor": "C", "cap": "C", "mimcap": "C", "inductor": "L", "ind": "L"}


def spice_line(e: Elem, kind: str, notes: list, renames: dict, flags: dict) -> str:
    """Emit `e` as a plain SPICE statement; record every rename and every statement the strict parser cannot take."""
    name = e.name
    want = _LETTER.get(kind)
    if kind in ("rcl_model",):
        want = e.name[0].upper() if e.syntax == "spice" else _RCL_LETTER.get((e.master or "").lower())
    if kind == "rcl_param_ref":
        want = e.name[0].upper()
    if kind == "pdk_passive":
        want = None    # no plain-SPICE primitive keeps the extra terminal(s): kept as the X-called PDK instance
        if name[0].upper() != "X":
            name = "X" + name
    if want and name[0].upper() != want:
        name = want + name
    if name != e.name:
        renames[e.name if e.scope is None else f"{e.scope}/{e.name}"] = name
    toks = [name] + list(e.nodes)
    rest = list(e.rest)
    if kind == "rcl_param_ref":
        notes.append(f"{e.name}: bare parameter name {rest[0]!r} in the value position written as {{{rest[0]}}} "
                     f"(undefined parameter reference, value set by the testbench)")
        rest = ["{" + rest[0] + "}"]
    if e.master is not None:
        toks.append(e.master)
    toks += rest + list(e.kv)
    s = " ".join(toks)
    if kind == "pdk_passive":
        flags.setdefault("pdk_passive", []).append(s)
    if kind == "rcl_model":
        flags.setdefault("rcl_model", []).append(s)
    if kind == "blackbox":
        flags.setdefault("blackbox", []).append(s)
    return s


def expand(deck: Deck, cell_elems, cells_lower_map, prefix="", netmap=None, depth=0):
    """Flatten (independently of n2s) to count DUT leaf elements and build a topology graph. Net names are compared
    case-insensitively unless the deck is Spectre (SPICE is case-insensitive)."""
    out = []
    netmap = netmap or {}
    ci = not deck.spectre
    key = (lambda n: n.lower()) if ci else (lambda n: n)
    glob = {key(g) for g in GLOBALS_CTX} | {"0"}
    for e in cell_elems:
        k = classify(e, set(cells_lower_map))
        nodes = [netmap.get(key(n), (prefix + key(n)) if prefix and key(n) not in glob else key(n)) for n in e.nodes]
        if k == "subckt":
            c = cells_lower_map[e.master.lower()]
            sub = {key(p): n for p, n in zip(c.ports, nodes)}
            out += expand(deck, c.elems, cells_lower_map, prefix + e.name + "/", sub, depth + 1)
        else:
            out.append((prefix + e.name, k, e.master, nodes))
    return out


GLOBALS_CTX: set = set()


# ------------------------------------------------------------------------------------------------ topology hash
GND_RE = re.compile(r"^(0|gnd!?|vss!?|vss_\w*|agnd|dgnd|gnda|vee|gnd_\w*|vgnd|cgnd)$", re.I)
VDD_RE = re.compile(r"^(vdd!?|vcc|vdd_?\w*|avdd|dvdd|vpwr|vps)$", re.I)


def topo_hash(leaves):
    import networkx as nx
    g = nx.Graph()
    for i, (n, k, master, nodes) in enumerate(leaves):
        if k in ("vsrc", "isrc"):
            continue
        if k == "mos":
            ml = (master or "").lower()
            lab = "pmos" if (ml.startswith("p") or "pmos" in ml or "pch" in ml) else "nmos"
            roles = ["ds", "g", "ds", None]
        elif k == "bjt":
            lab, roles = master.lower(), ["c", "b", "e", None]
        elif k in ("res", "cap", "ind", "rcl_model", "rcl_param_ref"):
            lab, roles = {"res": "res", "cap": "cap", "ind": "ind"}.get(k, "rcl"), ["t", "t"]
        elif k == "pdk_passive":
            lab, roles = "pdk:" + (master or "").lower(), ["t", "t"] + [None] * 4
        elif k == "diode":
            lab, roles = "diode", ["a", "k"]
        else:
            lab, roles = "sub:" + (master or "").lower(), ["t"] * len(nodes)
        dn = f"D{i}"
        g.add_node(dn, lab=lab)
        for r, net in zip(roles, nodes):
            if r is None:
                continue
            cls = "gnd" if GND_RE.match(net.split("/")[-1]) else ("vdd" if VDD_RE.match(net.split("/")[-1]) else "n")
            nn = "N:" + (cls if cls != "n" else net)
            if nn not in g:
                g.add_node(nn, lab=cls)
            if g.has_edge(dn, nn):
                g[dn][nn]["lab"] = "+".join(sorted(g[dn][nn]["lab"].split("+") + [r]))
            else:
                g.add_edge(dn, nn, lab=r)
    g.remove_nodes_from([n for n in list(g.nodes) if g.degree(n) == 0 and n.startswith("N:")])
    if g.number_of_nodes() == 0:
        return None
    return nx.weisfeiler_lehman_graph_hash(g, node_attr="lab", edge_attr="lab", iterations=4)


# ------------------------------------------------------------------------------------------------ deck -> input.sp
def build_input(deck: Deck, *, mode: str, top: str, ports=None, remove=(), header: str, notes: list,
                deck_text: str = ""):
    """Return (text, info). mode 'subckt' keeps the named cell; mode 'wrap' wraps the kept top-level elements."""
    cells_lower = {k.lower(): c for k, c in deck.cells.items()}
    renames, flags = {}, {}
    removed = []
    if mode == "subckt":
        tc = cells_lower[top.lower()]
        top_elems = tc.elems
        top_ports = tc.ports
        top_params = tc.params
        for e in deck.top:
            removed.append(e.name)
        if deck.top:
            notes.append(f"removed top-level testbench elements: {' '.join(e.name for e in deck.top)}")
    else:
        keep = [e for e in deck.top if e.name not in set(remove)]
        missing = set(remove) - {e.name for e in deck.top}
        if missing:
            raise ValueError(f"remove list names unknown elements: {sorted(missing)}")
        removed = [e.name for e in deck.top if e.name in set(remove)]
        if removed:
            notes.append(f"removed top-level testbench elements: {' '.join(removed)}")
        top_elems, top_ports, top_params, tc = keep, list(ports), [], None
    # reachable definitions
    used, todo = [], list(top_elems)
    while todo:
        e = todo.pop()
        k = classify(e, set(cells_lower))
        if k == "subckt":
            c = cells_lower[e.master.lower()]
            if c.name not in used:
                used.append(c.name)
                todo += c.elems
    defs = [c for c in deck.cells.values() if c.name in used and c is not tc]
    unused = [c.name for c in deck.cells.values() if c.name not in used and c is not tc]
    if unused:
        notes.append(f"removed subckt definitions not used by the DUT: {' '.join(unused)}")
    # globals: keep those the DUT uses ('0' is global in SPICE anyway)
    all_nets = set(top_ports)
    for e in top_elems:
        all_nets.update(e.nodes)
    for c in defs:
        for e in c.elems:
            all_nets.update(e.nodes)
    gl_keep, gl_drop = [], []
    for _ln, names in deck.globals_:
        for n in names:
            (gl_keep if (n != "0" and n in all_nets) else gl_drop).append(n)
    if gl_drop:
        notes.append(f"global declaration(s) dropped: {' '.join(gl_drop)} ("
                     + ("node 0 is global in SPICE" if gl_drop == ["0"] else "not used by the DUT or node 0") + ")")
    GLOBALS_CTX.clear()
    GLOBALS_CTX.update(gl_keep)
    # top-level params: keep those referenced by the kept DUT text
    dut_text = " ".join(" ".join(e.kv + e.rest) for e in top_elems) + " " + " ".join(
        " ".join(e.kv + e.rest) for c in defs for e in c.elems)
    tp_keep = []
    for ln, s in deck.top_params:
        body = re.sub(r"^\S+\s*", "", s)
        pnames = re.findall(r"([A-Za-z_]\w*)\s*=", body)
        if any(re.search(rf"\b{re.escape(p)}\b", dut_text) for p in pnames):
            tp_keep.append(s if s.startswith(".") else ".param " + body)
        else:
            notes.append(f"removed testbench parameter statement (line {ln}): {s}")
    dropped_dirs = [(kind, s) for _ln, kind, s in deck.dropped if s.strip().lower() != ".end"]
    if dropped_dirs:
        short = sorted({re.split(r"[\s=]", s)[0].lower() if kind != "spectre_analysis" else "spectre:" + s.split()[1]
                        for kind, s in dropped_dirs})
        notes.append("removed non-DUT statements (analyses/options/includes/measurements/simulator): "
                     + ", ".join(short))
    if deck.n_comments:
        notes.append(f"dropped {deck.n_comments} comment line(s) (generator headers and commented-out lines)")
    if deck.spectre:
        what = []
        if re.search(r"^[ \t]*(subckt|ends)\b", deck_text, re.M):
            what.append("subckt/ends -> .subckt/.ends")
        if any(e.syntax == "spectre" for e in top_elems) or any(e.syntax == "spectre" for c in defs for e in c.elems):
            what.append("'name (nodes) master params' -> 'name nodes master params'")
        if what:
            notes.append("Spectre syntax translated: " + "; ".join(what))
    # emit
    out = [header]
    if gl_keep:
        out.append(".global " + " ".join(gl_keep))
    out += tp_keep
    cells_l = set(cells_lower)

    def emit_cell(name, ports_, params, elems, end_name=None):
        out.append(f".subckt {name} {' '.join(ports_)}".rstrip())
        for _ln, s in params:
            if s.lower().startswith("parameters"):
                out.append(".param " + s.split(None, 1)[1])
                notes.append(f"{name}: Spectre 'parameters' -> .param")
            else:
                out.append(s)
        for e in elems:
            out.append(spice_line(e, classify(e, cells_l), notes, renames, flags))
        if end_name and end_name != name:
            notes.append(f".ends {end_name} normalized to .ends {name}")
        out.append(f".ends {name}")
    for c in defs:
        emit_cell(c.name, c.ports, c.params, c.elems, c.end_name)
    emit_cell(top, top_ports, top_params, top_elems, tc.end_name if tc else None)
    out.append(".end")
    renames = {(k.split("/", 1)[1] if k.startswith(top + "/") else k): v for k, v in renames.items()}
    for scope, elems in [(top, top_elems)] + [(c.name, c.elems) for c in defs]:
        names = collections.Counter(renames.get(e.name if scope == top else f"{scope}/{e.name}", e.name).lower()
                                    for e in elems)
        dup = [n for n, k in names.items() if k > 1]
        if dup:
            raise ValueError(f"{scope}: duplicate instance names after renaming: {dup}")
    if renames:
        notes.append("instance renames required by SPICE element letters: "
                     + ", ".join(f"{a}->{b}" for a, b in renames.items()))
    # case collisions (Spectre is case-sensitive, SPICE is not)
    for scope, elems, prts in [(top, top_elems, top_ports)] + [(c.name, c.elems, c.ports) for c in defs]:
        seen = collections.defaultdict(set)
        for e in elems:
            for n in e.nodes:
                seen[n.lower()].add(n)
        for n in prts:
            seen[n.lower()].add(n)
        coll = {k: sorted(v) for k, v in seen.items() if len(v) > 1}
        if coll:
            if deck.spectre:
                raise ValueError(f"{scope}: nets differing only in case in a Spectre deck: {coll}")
            notes.append(f"{scope}: net names differing only in case are one net in SPICE (as in the HSPICE "
                         f"source): {coll}")
    leaves = expand(deck, top_elems, cells_lower)
    info = dict(renames=renames, flags=flags, removed=removed, defs=[c.name for c in defs], leaves=leaves,
                ports=top_ports, globals=gl_keep, nets_used=all_nets)
    # ports should be used, and nets that lost a removed driver should be ports
    used_top = {n for e in top_elems for n in e.nodes}
    info["unused_ports"] = [p for p in top_ports if p not in used_top]
    if mode == "wrap" and removed:
        touched = {n for e in deck.top if e.name in set(removed) for n in e.nodes}
        info["touched_not_port"] = sorted(n for n in touched & used_top
                                          if n not in top_ports and n != "0" and n not in gl_keep)
    return "\n".join(out) + "\n", info


# ------------------------------------------------------------------------------------------------ images
def write_png(src: Path, dst: Path, page: int | None = None, crop_page=False):
    from PIL import Image
    if src.suffix.lower() == ".pdf":
        with tempfile.TemporaryDirectory() as td:
            subprocess.run(["pdftoppm", "-r", "150", "-f", str(page or 1), "-l", str(page or 1), "-png", str(src),
                            f"{td}/p"], check=True, capture_output=True)
            f = sorted(Path(td).glob("p*.png"))[0]
            im = Image.open(f)
            im.load()
        if crop_page:   # trim the white page (and its frame line) to the drawing, 24 px margin
            g = im.convert("L")
            w, h = g.size
            inner = g.crop((10, 10, w - 10, h - 10)).point(lambda v: 255 if v < 200 else 0)
            bb = inner.getbbox()
            if bb:
                x0, y0, x1, y1 = bb
                im = im.crop((max(0, x0 + 10 - 24), max(0, y0 + 10 - 24), min(w, x1 + 10 + 24), min(h, y1 + 10 + 24)))
    else:
        im = Image.open(src)
        im.load()
    if im.mode in ("RGBA", "LA", "P", "PA"):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        im = bg.convert("RGB")
    elif im.mode not in ("RGB", "L"):
        im = im.convert("RGB")
    scale = 1.0
    orig = im.size
    while True:
        cur = im if scale == 1.0 else im.resize((max(1, round(orig[0] * scale)), max(1, round(orig[1] * scale))),
                                                Image.LANCZOS)
        buf = io.BytesIO()
        cur.save(buf, format="PNG", optimize=True)
        if buf.tell() <= MAX_PNG:
            break
        scale *= 0.85
    dst.write_bytes(buf.getvalue())
    return dict(width=cur.size[0], height=cur.size[1], scale=round(scale, 4), bytes=buf.tell(),
                source_size=list(orig))


# ------------------------------------------------------------------------------------------------ verification
def verify(path: Path, expected: int):
    from run_align_deepseek import load_item
    from n2s.design_hierarchy import parse_design
    from n2s.netlist import parse_top
    res = {}
    text = path.read_text()
    try:
        c = load_item(path)["circuit"]
        kinds = collections.Counter(d.kind for d in c.devices)
        res.update(parse_ok_flat=True, flat_device_count=len(c.devices), flat_kinds=dict(sorted(kinds.items())),
                   flat_ports=[p.name for p in c.interface.ports],
                   flat_port_roles={p.name: p.role for p in c.interface.ports},
                   count_matches_source=(len(c.devices) == expected))
    except Exception as e:  # noqa: BLE001 - recorded
        res.update(parse_ok_flat=False, flat_error=f"{type(e).__name__}: {str(e)[:1500]}")
        try:
            c = parse_top(text, path.stem, profile="r3", title=False, file=str(path), base_dir=path.parent,
                          allow_blackbox=True)
            res.update(parse_ok_flat_allow_blackbox=True, flat_device_count_allow_blackbox=len(c.devices))
        except Exception:  # noqa: BLE001
            res.update(parse_ok_flat_allow_blackbox=False)
    try:
        d = parse_design(text, "input")
        st = d.stats()
        res.update(parse_ok_hier=True, hier_stats=st, count_matches_source_hier=(st["flat_device_count"] == expected))
    except Exception as e:  # noqa: BLE001
        res.update(parse_ok_hier=False, hier_error=f"{type(e).__name__}: {str(e)[:1500]}")
    return res


# ------------------------------------------------------------------------------------------------ pairs
def complexity(n):
    return "simple" if n <= 8 else ("medium" if n <= 25 else "complex")


def count_tp(leaves):
    return sum(1 for _n, k, _m, _nodes in leaves if k in ("mos", "bjt", "res", "cap", "ind", "diode", "pdk_passive",
                                                         "rcl_model", "rcl_param_ref"))


HEADER = "* r6_bench generation input (provenance and conversion notes: meta.json)"


def align_pairs():
    man = json.loads((ALIGN_DIR / "manifest.json").read_text())
    by = {p["id"]: p for p in man["pairs"]}
    assert set(by) == set(ALIGN), sorted(set(by) ^ set(ALIGN))
    for pid, cfg in ALIGN.items():
        p = by[pid]
        d = ALIGN_DIR / pid
        src = d / cfg["netlist"]
        srcs = [dict(role="netlist", path=rel(src), sha256=sha256(src),
                     upstream=next(n["source"] for n in p["netlists"] if n["file"] == cfg["netlist"]))]
        for n in p["netlists"]:
            if n["file"] != cfg["netlist"]:
                f = d / n["file"]
                srcs.append(dict(role="other_netlist_not_used", path=rel(f), sha256=sha256(f), upstream=n["source"]))
        img = d / cfg["image"][0]
        srcs.append(dict(role="reference_image", path=rel(img), sha256=sha256(img),
                         upstream=next(i["source"] for i in p["images"] if i["file"] == cfg["image"][0])))
        alt = None
        if cfg.get("alt_image"):
            alt = d / cfg["alt_image"][0]
            srcs.append(dict(role="reference_alt_image", path=rel(alt), sha256=sha256(alt),
                             upstream=next(i["source"] for i in p["images"] if i["file"] == cfg["alt_image"][0])))
        yield dict(pair_id=pid, dataset="align", src=src, sources=srcs, image=img,
                   image_page=cfg["image"][1] if len(cfg["image"]) > 1 else None, alt_image=alt, cfg=cfg,
                   license=LICENSES["align"])


# round 6b: the fresh locked test set (split 'test2'): scripts/r6b_test2_select.py chose the pairs (TEST2_SELECTION
# 'final' when the drawing review has run, else 'selected'); the review of each reference next to its netlist
# (same circuit? names, abstractions, mismatches) is TEST2_REVIEW.json, written by the review/annotation workflow
TEST2_SELECTION = ROOT / "data" / "r6_bench" / "TEST2_SELECTION.json"
TEST2_REVIEW = ROOT / "data" / "r6_bench" / "TEST2_REVIEW.json"


# round 6b v3: a second fresh split 'test3' with the same mechanism (TEST3_SELECTION.json / TEST3_REVIEW.json)
FRESH = {"test2": (TEST2_SELECTION, TEST2_REVIEW),
         "test3": (ROOT / "data" / "r6_bench" / "TEST3_SELECTION.json", ROOT / "data" / "r6_bench" / "TEST3_REVIEW.json"),
         # round 6c: a third fresh split 'test4' (final test of the compaction revision)
         "test4": (ROOT / "data" / "r6_bench" / "TEST4_SELECTION.json", ROOT / "data" / "r6_bench" / "TEST4_REVIEW.json")}


def fresh_ids(split: str = "test2") -> list:
    sel = FRESH[split][0]
    if not sel.exists():
        return []
    s = json.loads(sel.read_text())
    return list(s.get("final") or [x["pair_id"] for x in s["selected"]])


def fresh_review(split: str = "test2") -> dict:
    rv = FRESH[split][1]
    return json.loads(rv.read_text()) if rv.exists() else {}


def test2_ids() -> list:
    return fresh_ids("test2")


def test2_review() -> dict:
    return fresh_review("test2")


def ext_pairs(ext: Path):
    cand = json.loads((ext / "CANDIDATES.json").read_text())
    byid = {c["pair_id"]: c for c in cand["candidates"]}
    rec = {r["pair_id"]: r for r in cand["recommended_subset"]}
    t2, t3, t4 = fresh_ids("test2"), fresh_ids("test3"), fresh_ids("test4")
    for pid in list(rec) + ALTERNATES + t2 + [x for x in t3 if x not in t2] + [x for x in t4 if x not in t2 + t3]:
        c = byid[pid]
        r = rec.get(pid)
        fresh = None if (pid in rec or pid in ALTERNATES) else ("test2" if pid in t2 else "test3" if pid in t3
                                                               else "test4" if pid in t4 else None)
        yield dict(pair_id=pid, dataset=c["dataset"], cand=c, rec=r, alternate=pid in ALTERNATES,
                   test2=fresh is not None, fresh=fresh, license=LICENSES[c["dataset"]])


def ext_deck(ext: Path, pr):
    """(Deck, mode, top, ports, sources, notes) of an external pair."""
    c = pr["cand"]
    ds = pr["dataset"]
    pid = pr["pair_id"]
    notes, srcs = [], []
    net = Path(c["netlist_path"])
    srcs.append(dict(role="netlist", path=str(net), sha256=sha256(net)))
    if ds == "analoggenie":
        i = pid.split("_")[1]
        agd = net.parent
        text = net.read_text(errors="replace")
        full = agd / f"{i}_full.cir"
        port_f = agd / f"Port{i}.txt"
        srcs.append(dict(role="ports", path=str(port_f), sha256=sha256(port_f)))
        ports = port_f.read_text(errors="replace").split()
        deck = read_deck(text)
        if full.exists():
            srcs.append(dict(role="subckt_definitions", path=str(full), sha256=sha256(full)))
            fd = read_deck(full.read_text(errors="replace"))
            top_sig = [(e.name, e.nodes, e.master) for e in deck.top]
            full_sig = [(e.name, e.nodes, e.master) for e in fd.top]
            if top_sig != full_sig:
                raise ValueError(f"{pid}: {i}.cir differs from the top of {i}_full.cir")
            deck.cells = fd.cells
            notes.append(f"subckt definitions ({', '.join(fd.cells)}) taken from {i}_full.cir; top-level body from "
                         f"{i}.cir (identical to the top of {i}_full.cir)")
        notes.append(f"top cell wrapped as .subckt {pid} with the ports of Port{i}.txt (ground VSS is a port, as in "
                     f"AnalogGenie)")
        return deck, pid, ports, srcs, notes
    if ds == "amsbench_topology":
        i = pid.split("_")[-1]
        agd = Path(c["alt_image_path"]).parent
        agn, port_f = agd / f"{i}.cir", agd / f"Port{i}.txt"
        srcs += [dict(role="ports_via_analoggenie", path=str(port_f), sha256=sha256(port_f)),
                 dict(role="analoggenie_netlist_for_port_map", path=str(agn), sha256=sha256(agn))]
        deck = read_deck(net.read_text(errors="replace"))
        g = read_deck(agn.read_text(errors="replace"))
        mp = {}
        assert len(deck.top) == len(g.top)
        for a, b in zip(deck.top, g.top):
            assert len(a.nodes) == len(b.nodes) and a.master.lower().rstrip("4") == b.master.lower().rstrip("4"), (a, b)
            for x, y in zip(b.nodes, a.nodes):
                assert mp.setdefault(x, y) == y
        assert len(set(mp.values())) == len(mp)
        ag_ports = port_f.read_text().split()
        ports = [mp[p] for p in ag_ports if p in mp]
        notes.append(f"top cell wrapped as .subckt {pid}; ports = AnalogGenie Port{i}.txt mapped to the AMSbench net "
                     f"names line by line ({', '.join(f'{p}->{mp[p]}' for p in ag_ports if p in mp)})")
        lost = [p for p in ag_ports if p not in mp]
        if lost:
            notes.append(f"AnalogGenie ports absent from the netlist (dropped): {lost}")
        return deck, pid, ports, srcs, notes
    if ds == "image2net":
        orig = Path(c["netlist_orig_path"])
        srcs.append(dict(role="original_golden_json", path=str(orig), sha256=sha256(orig)))
        deck = read_deck(net.read_text(errors="replace"))
        seen = []
        for e in deck.top:
            for n in e.nodes:
                if n != "0" and not re.fullmatch(r"net\d+", n) and n not in seen:
                    seen.append(n)
        notes.append(f"top cell wrapped as .subckt {pid}; ports = the labelled (non-auto, non-ground) nets in order "
                     f"of appearance; ground stays node 0")
        notes.append("source is the SPICE converted from the Image2Net golden JSON by ext_data/_scripts/"
                     "build_candidates.py (auto device names; MOS body = source when the golden has none)")
        return deck, pid, seen, srcs, notes
    raise ValueError(ds)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ext", default=os.environ.get("N2S_EXT_DATA", "/home/user/ext_data"))
    ap.add_argument("--out", default=str(ROOT / "data" / "r6_bench"))
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    ext, out = Path(a.ext), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    only = set(filter(None, a.only.split(",")))
    metas, hashes = [], {}
    cand = json.loads((ext / "CANDIDATES.json").read_text())
    fam_ext = {c["pair_id"]: c["family_id"] for c in cand["candidates"]}

    def finish(pid, dataset, deck, mode, top, ports, remove, notes, srcs, ref_src, ref_page, alt_src, extra):
        pd = out / pid
        if pd.exists():
            shutil.rmtree(pd)
        pd.mkdir(parents=True)
        text, info = build_input(deck, mode=mode, top=top, ports=ports, remove=remove, header=HEADER, notes=notes,
                                 deck_text=deck.text)
        (pd / "input.sp").write_text(text)
        leaves = info["leaves"]
        expected = len(leaves)
        v = verify(pd / "input.sp", expected)
        if v.get("parse_ok_flat"):   # device kinds seen by the strict parser vs this script's own classification
            fold = {"nmos": "mos", "pmos": "mos", "npn": "bjt", "pnp": "bjt"}
            got = collections.Counter(fold.get(k, k) for k, n in v["flat_kinds"].items() for _ in range(n))
            rcl = {"R": "res", "C": "cap", "L": "ind"}
            mine = collections.Counter(rcl[n.split("/")[-1][0].upper()] if k in ("rcl_param_ref", "rcl_model") else k
                                       for n, k, _m, _nd in leaves)
            v["kinds_match_source"] = got == mine
            if got != mine:
                v["kinds_mismatch"] = dict(parser=dict(got), source=dict(mine))
            mpol = collections.Counter("pmos" if ((m or "").lower().startswith("p") or "pmos" in (m or "").lower()
                                                 or "pch" in (m or "").lower()) else "nmos"
                                       for _n, k, m, _nd in leaves if k == "mos")
            v["mos_polarity_match_source"] = all(mpol[k] == v["flat_kinds"].get(k, 0) for k in ("nmos", "pmos"))
        imgs = {"reference": write_png(ref_src, pd / "reference.png", ref_page, crop_page=ref_page is not None)}
        if alt_src is not None:
            imgs["reference_alt"] = write_png(alt_src, pd / "reference_alt.png")
        flags = info["flags"]
        cells = info["defs"]
        bb_models = sorted({m for _n, k, m, _nd in leaves if k == "blackbox"})
        n_tp = count_tp(leaves)
        hashes[pid] = topo_hash(leaves)
        parser_block = []
        for s in flags.get("pdk_passive", []):
            parser_block.append(dict(statement=s, reason="X-called PDK passive with a body/centre-tap terminal; its "
                                     "model is neither a defined subckt nor in the PDK registry"))
        for s in flags.get("rcl_model", []):
            parser_block.append(dict(statement=s, reason="R/C with a model name that has no .model card and no "
                                     "value parameter"))
        meta = dict(
            pair_id=pid, dataset=dataset, license=extra.pop("license"), sources=srcs,
            input=dict(file="input.sp", sha256=sha256(pd / "input.sp"), top_cell=top, ports=info["ports"],
                       globals=info["globals"], unused_ports=info["unused_ports"]),
            images={k: dict(file=f"{k}.png", sha256=sha256(pd / f"{k}.png"), **vv) for k, vv in imgs.items()},
            n_devices_flat=expected,
            n_devices_flat_by_kind=dict(sorted(collections.Counter(k for _n, k, _m, _nd in leaves).items())),
            n_transistors_passives_flat=n_tp, complexity=complexity(n_tp),
            hierarchical=bool(cells) or bool(bb_models),
            cells=cells, blackbox_cells=bb_models,
            needs_blackbox=bool(bb_models), needs_parser_support=parser_block,
            renames=info["renames"], removed_elements=info["removed"],
            conversion_notes=notes, topo_hash=hashes[pid], **extra, **v)
        if info.get("touched_not_port"):
            meta["warning_nets_lost_driver_not_ports"] = info["touched_not_port"]
        (pd / "meta.json").write_text(json.dumps(meta, indent=1, sort_keys=False) + "\n")
        metas.append(meta)
        st = "OK " if v.get("parse_ok_flat") else "ERR"
        print(f"{st} {pid:55s} n={expected:3d} flat={v.get('flat_device_count')} hier={v.get('parse_ok_hier')} "
              f"bb={bb_models} blk={len(parser_block)}", flush=True)

    for pr in align_pairs():
        pid = pr["pair_id"]
        if only and pid not in only:
            continue
        cfg = pr["cfg"]
        deck = read_deck(pr["src"].read_text(errors="replace"))
        notes = []
        if cfg["mode"] == "wrap":
            notes.append(f"top-level DUT elements wrapped as .subckt {cfg['top']} (source design cell name, or the "
                         f"file stem when the header gives none; a leading digit gets the prefix c_) with ports "
                         f"{' '.join(cfg['ports'])}")
        extra = dict(license=pr["license"], category=cfg["category"], family_id=cfg["family"],
                     drawing_abstractions=cfg["abstractions"], names_match_drawing=cfg["names"].split(":")[0],
                     names_match_note=cfg["names"], drawing_mismatches=cfg["mismatches"],
                     reference_shows_same_circuit=_same_circuit(pid, cfg))
        finish(pid, "align", deck, cfg["mode"], cfg["top"], cfg.get("ports"), cfg.get("remove", ()), notes,
               pr["sources"], pr["image"], pr["image_page"], pr["alt_image"], extra)

    for pr in ext_pairs(ext):
        pid = pr["pair_id"]
        if only and pid not in only:
            continue
        c = pr["cand"]
        deck, top, ports, srcs, notes = ext_deck(ext, pr)
        ref = Path(c["image_path"])
        srcs.append(dict(role="reference_image", path=str(ref), sha256=sha256(ref)))
        alt = Path(c["alt_image_path"]) if c.get("alt_image_path") and Path(c["alt_image_path"]).exists() else None
        if alt is not None:
            srcs.append(dict(role="reference_alt_image", path=str(alt), sha256=sha256(alt)))
        cat = (pr["rec"] or {}).get("category") or c.get("category_final") or c["category"]
        rv = EXT_REVIEW.get(pid, {}) if not pr.get("fresh") else fresh_review(pr["fresh"]).get(pid, {})
        cat = CAT_MAP.get(rv.get("category", cat), rv.get("category", cat))
        names = rv.get("names", EXT_DEFAULT_NAMES[pr["dataset"]])
        extra = dict(license=pr["license"], category=cat, family_id=fam_ext[pid],
                     drawing_abstractions=rv.get("abstractions", ["none"]),
                     names_match_drawing=names.split(":")[0], names_match_note=names,
                     drawing_mismatches=rv.get("mismatches", []),
                     reference_shows_same_circuit=rv.get("same", "yes (CANDIDATES manual review: "
                                                          + ((c.get("manual_review") or {}).get("verdict") or "n/a")
                                                          + ")"),
                     candidates_review=c.get("manual_review"), candidates_tier=c.get("tier"),
                     source_ref=c.get("source_ref") or c.get("source_section"),
                     subset=pr.get("fresh") or ("recommended" if pr["rec"] else "alternate"))
        finish(pid, pr["dataset"], deck, "wrap", top, ports, (), notes, srcs, ref, None, alt, extra)

    if only:
        return
    assign_splits(metas, hashes)
    for m in metas:
        (out / m["pair_id"] / "meta.json").write_text(json.dumps(m, indent=1) + "\n")
    write_manifest(out, metas, ext)


_SAME = {
    "cdb_rf_lna": "partial: simplified conceptual figure of the same circuit",
    "cdb_rf_mixer": "partial: simplified conceptual figure of the same circuit",
    "cdb_rf_bandpass_filter": "partial: simplified conceptual figure of the same circuit",
    "cdb_rf_oscillator": "partial: simplified conceptual figure of the same circuit",
    "cdb_lfa_fully_differential_telescopic_ota": "partial: same OTA, but the tail-bias wiring differs",
    "cdb_lfa_telescopic_ota_fully_differential": "partial: same OTA, but the tail-bias wiring differs",
    "cdb_lfa_telescopic_ota_fully_differential_sc_cmfb": "partial: same OTA, but the tail-bias wiring differs",
    "ex_double_tail_sense_amplifier": "yes (one gate label differs)",
}


def _same_circuit(pid, cfg):
    if pid in _SAME:
        return _SAME[pid] + " (see drawing_mismatches)"
    if cfg["mismatches"] and not all(x.startswith(("same drawing", "netlist identical", "the primary file",
                                                    "the drawing carries", "hand-drawn scan"))
                                     for x in cfg["mismatches"]):
        return "yes, with drawing differences (see drawing_mismatches)"
    return "yes"


class _UF:
    def __init__(self):
        self.p = {}

    def f(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def u(self, a, b):
        ra, rb = self.f(a), self.f(b)
        if ra != rb:
            self.p[max(ra, rb)] = min(ra, rb)


SPLIT_LOG: list = []


def assign_splits(metas, hashes):
    """Families: ALIGN hand groups + CANDIDATES family_id + identical name-free topology hash across all pairs.
    dev = ALIGN ex_* and their families + the alternates whose family no recommended pair shares; test = the rest;
    a family with members in both moves to dev."""
    uf = _UF()
    by = {m["pair_id"]: m for m in metas}
    for m in metas:
        uf.u(m["pair_id"], "fam:" + m["family_id"])
        if hashes.get(m["pair_id"]):
            uf.u(m["pair_id"], "topo:" + hashes[m["pair_id"]])
    groups = collections.defaultdict(list)
    for m in metas:
        groups[uf.f(m["pair_id"])].append(m["pair_id"])
    for root, mem in groups.items():
        fams = sorted({by[p]["family_id"] for p in mem})
        if len(fams) > 1:
            SPLIT_LOG.append(f"families merged by identical topology hash: {fams} ({', '.join(sorted(mem))})")
        canon = fams[0]
        for p in mem:
            if by[p]["family_id"] != canon:
                by[p]["family_id_source"] = by[p]["family_id"]
            by[p]["family_id"] = canon
            by[p]["family_members"] = sorted(mem)
    rec_fams = {by[p]["family_id"] for p in by if by[p]["dataset"] != "align" and by[p].get("subset") == "recommended"}
    dev_fams = {by[p]["family_id"] for p in DEV_ALIGN}
    t2_groups = {}
    for root, mem in groups.items():
        for fs in ("test2", "test3", "test4"):
            if any(by[p].get("subset") == fs for p in mem) and any(by[p].get("subset") != fs for p in mem):
                t2_groups.update({p: [q for q in mem if by[q].get("subset") != fs]
                                  for p in mem if by[p].get("subset") == fs})
    for m in metas:
        pid = m["pair_id"]
        fs = m.get("subset")
        if fs in ("test2", "test3", "test4"):
            # round 6b: a fresh test pair whose family (or topology) meets any other pair is not fresh: dropped
            rv = fresh_review(fs)
            if pid in t2_groups:
                m["split"] = "dropped"
                SPLIT_LOG.append(f"{fs} {pid} dropped: its family meets {t2_groups[pid]}")
            elif (rv.get(pid) or {}).get("verdict") == "reject":
                m["split"] = "dropped"
                SPLIT_LOG.append(f"{fs} {pid} dropped by the drawing review: {rv[pid].get('reason')}")
            else:
                m["split"] = fs
            continue
        if m["dataset"] == "align":
            m["split"] = "dev" if m["family_id"] in dev_fams else "test"
        elif m.get("subset") == "alternate":
            if m["family_id"] in rec_fams:
                m["split"] = "dropped"
                SPLIT_LOG.append(f"alternate {pid} dropped: its family {m['family_id']} is shared with a recommended pair")
            else:
                m["split"] = "dev"
        else:
            m["split"] = "test"
    fam_split = collections.defaultdict(set)
    for m in metas:
        if m["split"] != "dropped":
            fam_split[m["family_id"]].add(m["split"])
    for f, s in fam_split.items():
        if s == {"dev", "test"}:
            mem = [m["pair_id"] for m in metas if m["family_id"] == f and m["split"] == "test"]
            SPLIT_LOG.append(f"family {f} had dev and test members; moved to dev: {mem}")
            for m in metas:
                if m["family_id"] == f and m["split"] == "test":
                    m["split"] = "dev"
                    m["split_note"] = "moved from test to dev: its family has a dev member"


def write_manifest(out: Path, metas, ext: Path):
    def cnt(key, sel=lambda m: True):
        return dict(sorted(collections.Counter(m[key] for m in metas if sel(m)).items()))
    kept = [m for m in metas if m["split"] != "dropped"]
    summary = dict(
        n_pairs=len(kept), n_dropped=len(metas) - len(kept),
        by_dataset=cnt("dataset", lambda m: m in kept), by_category=cnt("category", lambda m: m in kept),
        by_complexity=cnt("complexity", lambda m: m in kept), by_split=cnt("split"),
        by_split_dataset={s: cnt("dataset", lambda m, s=s: m["split"] == s) for s in ("dev", "test", "test2", "test3", "test4")},
        by_split_complexity={s: cnt("complexity", lambda m, s=s: m["split"] == s)
                             for s in ("dev", "test", "test2", "test3", "test4")},
        parse_ok_flat=sum(1 for m in kept if m.get("parse_ok_flat")),
        parse_ok_hier=sum(1 for m in kept if m.get("parse_ok_hier")),
        count_matches_source=sum(1 for m in kept if m.get("count_matches_source")),
        needs_blackbox=[m["pair_id"] for m in kept if m["needs_blackbox"]],
        needs_parser_support=[m["pair_id"] for m in kept if m["needs_parser_support"]],
        parse_failures={m["pair_id"]: m.get("flat_error", "")[:300] for m in kept if not m.get("parse_ok_flat")},
        hierarchical=[m["pair_id"] for m in kept if m["hierarchical"]],
        families=len({m["family_id"] for m in kept}),
        split_log=SPLIT_LOG)
    man = dict(schema=1, generator="scripts/r6_bench_build.py",
               sources=dict(align=dict(path="data/align_pairs", license=LICENSES["align"]),
                            external=dict(path=str(ext / "CANDIDATES.json"),
                                          sha256=sha256(ext / "CANDIDATES.json"),
                                          recommended_subset=68, alternates=ALTERNATES)),
               rules=dict(complexity="transistors+diodes+passives of the flattened DUT: simple <=8, medium 9-25, "
                                     "complex >25", split="by family; dev = ALIGN ex_* families + alternates whose "
                                                          "family no recommended pair shares; test = the rest; "
                                                          "test2 = the fresh locked set of TEST2_SELECTION.json "
                                                          "(families disjoint from every other pair)"),
               summary=summary, pairs=metas)
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    (out / "README.md").write_text(readme(summary, metas))
    print(json.dumps(summary, indent=1))


def _tab(d):
    return " | ".join(f"{k} {v}" for k, v in d.items())


def readme(summary, metas) -> str:
    blk = [m for m in metas if m["needs_parser_support"]]
    bb = [m for m in metas if m["needs_blackbox"]]
    lines = [
        "# r6_bench: netlist + official drawing pairs (round 6)",
        "",
        "Generated by `scripts/r6_bench_build.py` (deterministic; do not edit by hand). Rebuild with",
        "`source scripts/env_local.sh && python scripts/r6_bench_build.py [--ext /home/user/ext_data]`.",
        "",
        "## Layout",
        "",
        "One folder per pair, `data/r6_bench/<pair_id>/`:",
        "",
        "- `input.sp`: the generation input. Plain SPICE: the top cell is the last `.subckt` (the DUT, with its ports);",
        "  source sub-circuits are kept as `.subckt` definitions + `X` instances. It is read by",
        "  `scripts/run_align_deepseek.load_item` (flat) and `n2s.design_hierarchy.parse_design` (hierarchy).",
        "- `reference.png`: the official drawing (ALIGN: the design's drawing, PDF page 1 rendered at 150 dpi and",
        "  cropped; AnalogGenie/AMSbench: the Book figure; Image2Net: the dataset image).",
        "- `reference_alt.png` (when available): AnalogGenie/AMSbench: the Cadence redraw whose names match the netlist;",
        "  ALIGN cdb_pm_gate_driver_dldo: the conceptual circuit diagram.",
        "- `meta.json`: sources (path + sha256), conversion notes, renames, removed elements, category, complexity,",
        "  device counts, hierarchy, family, split, drawing review (abstractions, names, mismatches), parse results.",
        "",
        "`manifest.json` holds every meta record and the summary counts.",
        "",
        "## Sources and licenses",
        "",
        "| Dataset | Source | License |",
        "|---|---|---|",
        "| ALIGN (39) | `data/align_pairs/` (ALIGN-public commit 8d3cc2e: examples/ and CircuitsDatabase/) | BSD-3-Clause |",
        "| AnalogGenie | `ext_data/analoggenie/Dataset/<id>/` (`<id>.cir`, `<id>_full.cir`, `Port<id>.txt`, Book/Cadence "
        "images) | MIT; Book figures are book/IEEE figures, research use only |",
        "| AMSbench topology | `ext_data/amsbench_topology/Topology Task/imgs/` (AnalogGenie circuits re-labelled to the "
        "book figure) | none stated |",
        "| Image2Net | `ext_data/image2net/` (validation golden JSON, converted SPICE, images) | Apache-2.0 |",
        "",
        "External pairs: the 68 `recommended_subset` pairs of `ext_data/CANDIDATES.json` and the 11 reviewed spare",
        "alternates (" + ", ".join(ALTERNATES) + ").",
        "",
        "## Conversion rules (faithful conversion only)",
        "",
        "- Every DUT device keeps its instance name, terminal order, connectivity, model name and parameter text.",
        "- Hierarchy is kept as in the source; Spectre is translated (`subckt`/`ends` -> `.subckt`/`.ends`,",
        "  `name (nodes) master params` -> `name nodes master params`, `parameters` -> `.param`, `global` -> `.global`).",
        "- SPICE element letters force renames, recorded in `meta.renames`: a sub-circuit instance gets an `X` prefix",
        "  (Spectre/AnalogGenie `I0` -> `XI0`); an X-called transistor with a generic model (`xp1 ... pmos`) or a",
        "  Spectre `N1`/`P1` transistor gets an `M` prefix (`Mxp1`, `MN1`); a 2-terminal X-called resistor gets `R`",
        "  (`xr3 a b resistor` -> `Rxr3`).",
        "- Removed (non-DUT): testbench sources/stimuli/loads, analyses, options, includes, measurements, probes,",
        "  sub-circuits used only by the testbench, unused global/param statements, comments. A source or load stays",
        "  when the official drawing shows it and it sits at the DUT's level. When the DUT is a sub-circuit of a",
        "  testbench deck, only that sub-circuit (and what it instantiates) is kept.",
        "- When the DUT sits at the deck's top level it is wrapped as `.subckt <cell> <ports>`: ALIGN uses the source",
        "  design cell name (file stem when none; `c_` prefix before a leading digit) and the drawing's pins or the",
        "  nets that lost a removed testbench element; AnalogGenie uses `Port<id>.txt` (ground VSS is a port);",
        "  AMSbench maps the AnalogGenie port list onto its re-labelled nets; Image2Net uses its labelled nets.",
        "  Node 0 stays global ground and is never added as a port.",
        "- A bare undefined parameter in an R/C value position (`c0 a b c0`) is written as `{c0}`.",
        "- Nothing is invented: no black-box sub-circuit, no `.model` card, no parameter values.",
        "",
        "Checks per pair: the strict flat loader and `parse_design` both run on `input.sp`; the flattened device count",
        "and device kinds are compared with this script's own expansion of the source (`count_matches_source`,",
        "`kinds_match_source`). Every reference image was viewed next to its netlist; the findings are in",
        "`meta.drawing_mismatches`, `names_match_drawing` and `drawing_abstractions`.",
        "",
        "## Counts",
        "",
        f"- pairs: {summary['n_pairs']} (dropped alternates: {summary['n_dropped']})",
        f"- by dataset: {_tab(summary['by_dataset'])}",
        f"- by category: {_tab(summary['by_category'])}",
        f"- by complexity (transistors+diodes+passives, flattened; simple <= 8, medium 9-25, complex > 25): "
        f"{_tab(summary['by_complexity'])}",
        f"- by split: {_tab(summary['by_split'])}; dev by dataset: {_tab(summary['by_split_dataset']['dev'])}; "
        f"test by dataset: {_tab(summary['by_split_dataset']['test'])}",
        f"- parse OK (flat / hierarchical): {summary['parse_ok_flat']} / {summary['parse_ok_hier']}; device count "
        f"equal to the source: {summary['count_matches_source']}",
        "",
        "## Split",
        "",
        "By family, never by pair. Families: ALIGN same-circuit groups (hand-made), CANDIDATES `family_id` for external",
        "pairs, and identical name-free topology hashes across all pairs. dev = the six ALIGN `ex_*` pairs and every",
        "ALIGN pair of their families, plus the alternates whose family no recommended pair shares; test = all other",
        "pairs. A family with members in both splits moves to dev (`manifest.summary.split_log`).",
        "",
        "## Pairs the current parser cannot load",
        "",
        "Black-box opamp/Gm macros without a definition (`needs_blackbox`; input.sp keeps the `X` instance): "
        + ", ".join(m["pair_id"] for m in bb) + ".",
        "",
        "Statements the strict parser rejects (`needs_parser_support`; input.sp keeps the faithful form):",
        "",
    ]
    for m in blk:
        st = sorted({x["statement"] for x in m["needs_parser_support"]})
        lines.append(f"- {m['pair_id']}: {len(st)} statement(s), e.g. `{st[0]}`")
    gnd = [m["pair_id"] for m in metas if any(x.lower() == "gnd" for x in m["input"]["ports"])]
    lines += ["", "Known parser behaviour: in SPICE dialects the parser treats a net named `GND`/`gnd` as node 0, so "
              "the decks with such a net (" + ", ".join(gnd) + ") show it as 0 after parsing (the Spectre sources "
              "treat it as an ordinary net; no `0` net is used besides it, so connectivity is unchanged).", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
