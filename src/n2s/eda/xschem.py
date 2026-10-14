"""xschem writer and re-netlister (WP-E; I7 §4.7; ROUND3_PLAN.md §2.3 "EDA bundle"; decision U1: xschem 3.4.4).

Bundle: <cell>.sch, generated .sym files where stock geometry/format does not fit (incl. n2s_ind_dot.sym for oriented
windings), <cell>.n2s.json sidecar (name map, source sha256), xschemrc with XSCHEM_LIBRARY_PATH = stock devices/ +
bundle. Stock symbols per device kind wherever they exist (generated-symbol share reported; amendment 4 of
ROUND3_DECISIONS.md); sky130/sg13g2 devices map to PDK symbols where the PDK provides them. Rotation/flip per instance
are solved by matching the 8 transformed stock pin offsets to our absolute pins. code_shown blocks carry cards, K lines
and testbench text. renetlist runs xschem's own netlister ('xschem -n -s -q -x --rcfile <bundle>/xschemrc -o <tmp>
<cell>.sch') and parses the result with dialect='ngspice', title=True, applying the sidecar name map.
The reference reader for designer drawings is eda/xschem_read.py (WP-I; plan §2.5 #19).

WP0 skeleton: signatures only.
"""
from __future__ import annotations

STOCK_SYMBOLS = ("res", "capa", "ind", "diode", "vsource", "isource", "vcvs", "vccs", "cccs", "ccvs", "nmos4",
                 "pmos4", "npn", "pnp", "lab_pin", "ipin", "opin", "iopin", "gnd", "vdd", "code_shown")


def write_sch(sch, c) -> str:
    """xschem .sch text of a realized schematic."""
    raise NotImplementedError("WP-E: eda.xschem.write_sch (I7 §4.7)")


def write_bundle(sch, c, out_dir):
    """Write the bundle (.sch, generated .sym, .n2s.json sidecar, xschemrc) into out_dir; returns the .sch path."""
    raise NotImplementedError("WP-E: eda.xschem.write_bundle (I7 §4.7)")


def renetlist(sch_text_or_dir, exe: str | None = None):
    """Circuit netlisted by xschem itself from a .sch text or bundle directory (independent netlister)."""
    raise NotImplementedError("WP-E: eda.xschem.renetlist (I7 §4.7)")


def conformance(exe: str | None = None) -> dict:
    """Per stock symbol: geometry and format conformance with our symbols (run once after install)."""
    raise NotImplementedError("WP-E: eda.xschem.conformance (I7 §4.7)")


def solve_transform(sym_pins: dict, abs_pins: dict) -> tuple | None:
    """(rotation, flip) that maps a stock symbol's pin offsets onto our absolute pins, or None."""
    raise NotImplementedError("WP-E: eda.xschem.solve_transform (I7 §4.7)")


__all__ = ["STOCK_SYMBOLS", "write_sch", "write_bundle", "renetlist", "conformance", "solve_transform"]
