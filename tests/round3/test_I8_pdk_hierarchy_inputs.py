"""I8 -- inputs that a new-source test set (open-silicon xschem designs, ALIGN hierarchical cells) consists of:
PDK primitives instantiated as X-cards, quoted parameter expressions, ngspice .control blocks,
backslash continuations and hierarchy. Each test asserts the CORRECT behaviour and FAILS on HEAD 6ca9248.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

DEV = Path(os.environ.get("N2S_DEV", "/media/lenovo/data2/netlist2schematic/dev"))
for p in (DEV / "src", DEV / "scripts", Path(__file__).resolve().parents[2] / "src", Path(__file__).resolve().parents[2] / "scripts"):
    if p.exists() and str(p) not in sys.path:
        sys.path.insert(0, str(p))

from n2s import datasets as D  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402

# xschem + sky130 output format (devices are subcircuit calls 'XM..', parameters carry quoted expressions)
SKY130 = """** sch_path: /foss/designs/ota/ota5t.sch
.subckt ota5t vdd vss vinp vinn vout ibias
*.ipin vinp
*.ipin vinn
*.opin vout
XM1 net1 vinp tail vss sky130_fd_pr__nfet_01v8 L=0.5 W=4 nf=2 ad='int((nf+1)/2) * W/nf * 0.29' as='int((nf+2)/2) * W/nf * 0.29'
+ pd='2*int((nf+1)/2) * (W/nf + 0.29)' ps='2*int((nf+2)/2) * (W/nf + 0.29)' nrd='0.29 / W' nrs='0.29 / W'
+ sa=0 sb=0 sd=0 mult=1 m=1
XM2 vout vinn tail vss sky130_fd_pr__nfet_01v8 L=0.5 W=4 nf=2 mult=1 m=1
XM3 net1 net1 vdd vdd sky130_fd_pr__pfet_01v8 L=1 W=2 nf=1 mult=2 m=2
XM4 vout net1 vdd vdd sky130_fd_pr__pfet_01v8 L=1 W=2 nf=1 mult=2 m=2
XM5 tail ibias vss vss sky130_fd_pr__nfet_01v8 L=1 W=8 nf=4 mult=1 m=1
XM6 ibias ibias vss vss sky130_fd_pr__nfet_01v8 L=1 W=2 nf=1 mult=1 m=1
XR1 vout fb vss sky130_fd_pr__res_xhigh_po_0p35 L=3.5 mult=1 m=1
XC1 vout vss sky130_fd_pr__cap_mim_m3_1 W=10 L=10 MF=1 m=1
.ends
.end"""

IHP = """* IHP SG13G2 (xschem) inverter pair
XM1 out in vdd vdd sg13_lv_pmos w=2.0u l=0.13u ng=1 m=1
XM2 out in vss vss sg13_lv_nmos w=1.0u l=0.13u ng=1 m=1
.end"""

TB_WITH_CONTROL = """* xschem testbench with an ngspice control block
V1 vdd 0 1.8
R1 vdd out 1k
R2 out 0 1k
.control
let vmax = 1.8
dc V1 0 1.8 0.1
meas dc vout_max MAX v(out)
run
write tb.raw
.endc
.end"""

BACKSLASH_HIER = """// HSPICE/Spectre-export style hierarchy with backslash continuations (as in ALIGN's vco_dtype_12_hierarchical.sp)
.subckt inv a y vdd vss
M1 y a vdd vdd pmos
M2 y a vss vss nmos
.ends inv
.subckt top in out vdd vss
xI0 in mid vdd vss inv \\
        _ar0=1
xI1 mid out vdd vss inv
.ends top
"""


def _mos(c):
    return [d for d in c.devices if d.kind in ("nmos", "pmos")]


def test_sky130_xschem_transistors_are_recognized_as_mos():
    c = parse_netlist(SKY130, "ota5t").subckts["ota5t"]
    kinds = {d.name: d.kind for d in c.devices}
    assert kinds.get("XM1") == "nmos" and kinds.get("XM3") == "pmos", f"PDK X-card MOS parsed as {kinds}"
    assert kinds.get("XR1") == "res" and kinds.get("XC1") == "cap", f"PDK passives parsed as {kinds}"


def test_sky130_quoted_parameter_expressions_do_not_become_pins():
    c = parse_netlist(SKY130, "ota5t").subckts["ota5t"]
    m1 = next(d for d in c.devices if d.name == "XM1")
    nets = list(m1.pins.values())
    assert nets == ["net1", "vinp", "tail", "vss"], f"XM1 pins = {nets} (model {m1.model!r})"
    assert m1.model == "sky130_fd_pr__nfet_01v8"
    assert {"w", "l", "nf", "m"} <= set(m1.params), f"sizing/multiplicity lost: {sorted(m1.params)}"


def test_ihp_sg13g2_transistors_are_recognized_as_mos():
    c = parse_netlist(IHP, "inv")
    assert [d.kind for d in c.devices] == ["pmos", "nmos"], [(d.name, d.kind, d.model) for d in c.devices]


def test_control_block_commands_are_not_parsed_as_devices():
    c = parse_netlist(TB_WITH_CONTROL, "tb")
    names = [(d.name, d.kind) for d in c.devices]
    assert names == [("V1", "vsrc"), ("R1", "res"), ("R2", "res")], f"phantom devices from .control: {names}"


def test_backslash_continuation_and_hierarchy_are_resolved():
    c = D.load_spice_top(BACKSLASH_HIER, "top")
    unresolved = sorted({d.model for d in c.devices if d.kind == "subckt"})
    assert not unresolved, f"unresolved subcircuit instances: {unresolved}"
    assert len(_mos(c)) == 4


def test_flattening_keeps_a_structured_hierarchy():
    """A hierarchical framework needs the instance tree after flattening (which device belongs to which
    instance of which cell, and the instance port map); today only a name prefix 'xI1_M1' survives."""
    src = BACKSLASH_HIER.replace(" \\\n        _ar0=1", "")
    c = D.load_spice_top(src, "top")
    h = getattr(c, "hierarchy", None)
    assert h, "flattened circuit carries no hierarchy (instance -> cell, ports, devices)"
    # ACCEPTANCE K1: actual IR uses tuple paths and HInst records.
    assert set(h) >= {("xI0",), ("xI1",)} and h[("xI0",)].cell == "inv"
    assert all(d.path[:-1] in h and d.name == "/".join(d.path) for d in c.devices)


@pytest.mark.skipif(not D.ALIGN_DIR.exists(), reason="ALIGN data not present (run on the server)")
def test_align_hierarchical_designs_are_not_silently_dropped():
    """datasets.align() drops every design with an unresolved subckt (datasets.py:81). The four genuinely
    hierarchical ALIGN VCOs are dropped because of '\\' continuations, so no hierarchical input was evaluated."""
    ids = {it["id"] for it in D.align()}
    missing = sorted({"al_vco_dtype_12_hierarchical", "al_vco_dtype_12_hierarchical_res", "al_VCO_type2_65"} - ids)
    assert not missing, f"hierarchical ALIGN designs missing from the benchmark: {missing}"
