"""Netlist and drawing I/O faults found on benchmark B3 (ALIGN, round 8): HSPICE backslash continuations were not
joined (`xI1<1> ... \\` read the backslash as the model), and pin or symbol names with XML characters (bus bits
o<1>) broke the draw.io stencil XML."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.netlist import parse_netlist  # noqa: E402
from n2s import drawio, symbols  # noqa: E402


def test_backslash_continuations_are_joined():
    c = parse_netlist(".subckt inv a y vdd vss\nM1 y a vss vss nmos\nM2 y a vdd vdd pmos\n.ends\n"
                      ".subckt top in out vdd vss \\\n   extra\n"
                      "xI1<1> in mid vdd vss \\\n inv\nxI2 mid out vdd vss inv\n.ends\n", "t")
    top = c.subckts["top"]
    assert top.ports == ["in", "out", "vdd", "vss", "extra"]
    x = {d.name: d for d in top.devices}
    assert x["xI1<1>"].model == "inv" and x["xI2"].model == "inv"


def test_stencil_names_with_xml_characters_round_trip():
    sym = symbols.Symbol("blk_bus<3:0>&x", 80, 60, {"o<1>": (0, 20), "b&c": (80, 40)}, [])
    style = symbols.stencil_style(sym)
    raw = style.split("stencil(")[1].split(")")[0]
    back = drawio._symbol_from_style({"shape": "stencil(" + raw + ")"}, 80, 60)
    assert set(back.pins) == {"o<1>", "b&c"}


def test_a_first_port_named_b_does_not_make_a_cell_behavioural():
    """B3 fault: `.subckt diff2sing_v1 B VDD ...` was taken for a definition with a B source (the header's port B
    matched the B-card pattern), so the cell was drawn as an opaque block and its devices were missing."""
    from n2s.io.xschem_hier import behavioural_cells
    deck = (".subckt diff2sing_v1 B VDD VSS in1 in2 o\nMP2 net3 B net1 VDD lvtpfet\n.ends diff2sing_v1\n"
            ".subckt biasgen bias vdd vss\nM1 bias bias vss vss nmos\n.ends\n"
            ".subckt beh in out\nB1 out 0 V=v(in)*2\n.ends\n"
            ".subckt top a \\\n  b\nX1 a b c d e f diff2sing_v1\n.ends\n")
    assert behavioural_cells(deck) == {"beh"}
