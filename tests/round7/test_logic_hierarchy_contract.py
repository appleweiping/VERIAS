"""Named logic roles, whole-deck boundary authority and reserved native nets."""
from copy import deepcopy
from pathlib import Path
import re
import shutil

import pytest

from n2s.cell_symbols import gate_pins
from n2s.design_hierarchy import parse_design
from n2s.hierarchy_render import render_hierarchy, verify_hierarchy_drawio
from n2s.logic_template import detect, glyph_gates
from n2s.netlist import Device
from n2s.symbols import LIB
from scripts.verify_align_ngspice import compare_pin_fidelity


LOGIC = """.global 0
.subckt inv GND VDD VIN VOUT
M0 VOUT VIN GND GND nmos w=1u l=1u
M1 VOUT VIN VDD VDD pmos w=2u l=1u
.ends inv
XI1 GND VDD CLK A inv
XI2 GND VDD A B inv
XI3 GND VDD B A inv
"""


def design():
    return parse_design(LOGIC, "logic", title=False, ground_aliases=False)


def test_whole_deck_provenance_does_not_reclassify_explicit_zero_port_cells():
    d = design()
    assert d.root_whole_deck
    assert d.view().circuit.interface.source == "inferred"
    assert d.view().circuit.ports == []
    z = parse_design(".subckt z\nR1 a 0 1k\n.ends\n", "z", top="z", title=False)
    assert not z.root_whole_deck
    assert z.view().circuit.interface.source == "declared"
    assert z.view().circuit.ports == []


def test_formal_logic_consumers_retain_legacy_results_and_supply_pin_roles():
    c = design().view().circuit
    old = deepcopy(c)
    for device in old.devices:
        device.pins = {f"p{i}": n for i, n in enumerate(device.pins.values())}
    assert detect(c) == detect(old) is not None
    assert gate_pins(c)["XI1"] == (("VIN",), ("VOUT",), ("VDD", "GND"))
    mixed = deepcopy(c)
    mixed.devices.append(Device("Rextra", "res", {"p": "extra", "n": "GND"}, params={"value": "1k"}))
    assert glyph_gates(mixed) == detect(c)
    bad = deepcopy(c)
    bad.devices[0].pin_names = tuple(reversed(bad.devices[0].pin_names))
    assert detect(bad) is None
    assert "XI1" not in gate_pins(bad)


@pytest.fixture
def observed_bundle(tmp_path):
    d = design()
    b = render_hierarchy(d, time_limit=.1)
    sch = b.pages["top"].schematic
    # An observed engineering boundary is a physically drawn terminal, not a
    # source .subckt declaration. Preserve its original actual wire endpoint.
    term = next(i for i in sch.insts.values() if i.role == "netlabel" and (i.net or i.label) == "CLK")
    anchor = term.pin_xy("t")
    term.sym, term.role = LIB["port"], "port"
    term.flipH = term.flipV = False
    dx, dy = term.sym.pins["t"]
    term.x, term.y = anchor[0] - dx, anchor[1] - dy
    document = b.write(tmp_path / "pages")
    report = verify_hierarchy_drawio(d, document.read_text(), fidelity_checker=compare_pin_fidelity)
    assert report["verified"], report
    assert report["pages"]["top"]["source_interface"]["status"] == "not_declared"
    return b, document


def test_real_zero_port_cell_cannot_accept_an_observed_inferred_terminal(tmp_path):
    d = parse_design(".subckt z\nR1 a 0 1k\n.ends\n", "z", top="z", title=False)
    b = render_hierarchy(d, time_limit=.1)
    from n2s.schematic import Inst
    b.pages["top"].schematic.add(Inst("illicit_port", LIB["port"], -100, -100,
                                     role="port", label="a", net="a"))
    report = verify_hierarchy_drawio(d, b.to_drawio(), fidelity_checker=compare_pin_fidelity)
    assert not report["verified"]
    assert "HierarchyPhysicalBoundaryMismatch:top" in report["issues"]


@pytest.fixture
def native(observed_bundle, tmp_path):
    if not shutil.which("xschem"):
        pytest.skip("actual xschem unavailable")
    from n2s.eda.hierarchy_xschem import write_hierarchy_bundle
    b, document = observed_bundle
    top, _ = write_hierarchy_bundle(b, tmp_path / "native", saved_document=document,
                                     fidelity_checker=compare_pin_fidelity)
    return b, document, top


def check(native, drawing=True):
    from n2s.eda.hierarchy_xschem import verify_native_hierarchy
    b, document, top = native
    return verify_native_hierarchy(top, b.design, fidelity_checker=compare_pin_fidelity,
                                    boundary_drawing=document if drawing else None)[2]


def test_actual_native_inferred_root_needs_same_call_drawing_and_keeps_GND(native):
    report = check(native)
    assert report["verified"], report
    assert report["source_interface"]["status"] == "not_declared"
    assert report["inferred_native_boundary"]["expected"] == ["CLK"]
    assert report["inferred_native_boundary"]["status"] == "passed"
    assert report["pin_fidelity"]["devices_compared"] == 6
    assert any("__n2s_node_gnd" in row["actual_header_before"] and "GND" in row["actual_header_after"]
               for row in report["name_restoration"])
    assert not check(native, drawing=False)["verified"]


@pytest.mark.parametrize("net", ["A", "unknown_net"])
def test_extra_native_port_fails_even_if_it_names_an_existing_source_net(native, net):
    top = native[2]
    with top.open("a") as f:
        f.write(f"C {{devices/iopin.sym}} -800 -800 0 0 {{name=extra_boundary lab={net} sim_pinnumber=2}}\n")
    report = check(native)
    assert not report["verified"]
    assert report["inferred_native_boundary"]["status"] == "failed"


def test_removed_native_root_port_is_not_repaired_from_drawing_or_source(native):
    top = native[2]
    text, count = re.subn(r"^C \{devices/iopin.sym\}[^\n]*lab=CLK [^\n]*\n", "", top.read_text(), flags=re.M)
    assert count == 1
    top.write_text(text)
    report = check(native)
    assert not report["verified"]
    assert report["inferred_native_boundary"]["actual"] == []


def test_plain_saved_label_does_not_supply_missing_typed_root_boundary(native):
    import xml.etree.ElementTree as ET
    _, document, _ = native
    root = ET.fromstring(document.read_text())
    top = next(d for d in root.findall("diagram") if d.get("id") == "top")
    port = next(o for o in top.iter("object") if o.get("n2s_role") == "port")
    port.set("n2s_role", "netlabel")
    cell = port.find("mxCell")
    cell.set("style", cell.get("style").replace("n2s=port;", "n2s=netlabel;"))
    document.write_text(ET.tostring(root, encoding="unicode"))
    report = check(native)
    assert not report["verified"]
    assert report["inferred_native_boundary"]["expected"] == []


def test_actual_hierarchy_keeps_connected_nonzero_GND_and_node0_distinct(tmp_path):
    if not shutil.which("xschem"):
        pytest.skip("actual xschem unavailable")
    from n2s.eda.hierarchy_xschem import write_hierarchy_bundle, verify_native_hierarchy
    text = ".subckt leaf a GND zero\nR1 a GND 1k\nR2 a zero 2k\n.ends\n" \
           ".subckt top a GND\nX1 a GND 0 leaf\n.ends\n"
    d = parse_design(text, "top", top="top", title=False, ground_aliases=False)
    b = render_hierarchy(d, time_limit=.1)
    document = b.write(tmp_path / "pages")
    top, _ = write_hierarchy_bundle(b, tmp_path / "native", saved_document=document,
                                     fidelity_checker=compare_pin_fidelity)
    actual, native_text, report = verify_native_hierarchy(top, d, fidelity_checker=compare_pin_fidelity)
    assert report["verified"], report
    by_name = {dev.name: dev for dev in actual.devices}
    assert by_name["X1/R1"].pins["n"] == "GND"
    assert by_name["X1/R2"].pins["n"] == "0"
    assert "__n2s_node_gnd" in native_text
