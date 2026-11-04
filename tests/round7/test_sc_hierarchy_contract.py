"""Opt-in hierarchy uses actual saved pages, physical roles and native cells."""
from copy import deepcopy
from pathlib import Path
import re
import shutil
from types import SimpleNamespace as NS
import xml.etree.ElementTree as ET

import pytest

from n2s.design_hierarchy import parse_design
from n2s.hierarchy_render import render_hierarchy, verify_hierarchy_drawio, page_key
from n2s.sc_template import formal_role_map, formal_cell_glyph
from n2s.symbols import cell_glyph
from scripts.verify_align_ngspice import compare_pin_fidelity


PORTS = ("vdd", "inp", "inn", "outp", "outn", "bias", "vss")
FUNCTION = {"kind": "ota", "in": ["inp", "inn"], "out": ["outp", "outn"],
            "top": ["vdd", "bias"], "bottom": ["vss"]}
SOURCE = ".subckt leaf a b rval=1k\nR1 a internal {rval}\nR2 internal b 2k\n.ends\n" \
         ".subckt top vin out1 out2\nXleft vin out1 leaf rval=3k\nXright vin out2 leaf rval=5k\n.ends\n"


def dev(roles, names=PORTS):
    return NS(name="Xamp", pins={role: f"net{i}" for i, role in enumerate(roles)}, pin_names=names)


def test_named_glyph_has_actual_formal_physical_pins_and_frozen_legacy_geometry():
    legacy = dev(tuple(f"p{i}" for i in range(len(PORTS))))
    named = dev(PORTS)
    old = cell_glyph("ota", FUNCTION, len(PORTS), PORTS)
    assert formal_cell_glyph(legacy, "ota", FUNCTION, PORTS) == old
    observed = formal_cell_glyph(named, "ota", FUNCTION, PORTS)
    assert tuple(observed.pins) == PORTS
    assert list(observed.pins.values()) == list(old.pins.values())
    assert observed.prims == old.prims
    assert formal_role_map(named, PORTS) == {p: p for p in PORTS}


@pytest.mark.parametrize("roles,names", [
    (PORTS[:-1], PORTS), (PORTS[::-1], PORTS),
    (("p0", *PORTS[1:]), PORTS), (PORTS, PORTS[::-1]),
    (PORTS, (*PORTS[:-1], PORTS[0])),
])
def test_formal_mapping_rejects_incomplete_mixed_reordered_or_ambiguous_roles(roles, names):
    d = dev(roles, names)
    assert formal_role_map(d, PORTS) is None
    with pytest.raises(ValueError, match="pin roles"):
        formal_cell_glyph(d, "ota", FUNCTION, PORTS)


def test_unknown_named_child_uses_complete_physical_subcircuit_box_without_blackbox_conversion():
    from n2s.netlist import Device
    from n2s.realize import choose_symbol
    from n2s.symbols import subckt_symbol
    names = ("a", "b", "en", "enb", "vdd", "gnd")
    d = Device("Xpass", "subckt", {p: f"net{i}" for i, p in enumerate(names)}, model="transmission",
               pin_names=names, kind_source="definition")
    symbol, mapping = choose_symbol(d, None, set())
    assert symbol.name == "sub_transmission_6"
    assert tuple(symbol.pins) == names
    assert mapping == {p: p for p in names}
    assert d.kind == "subckt" and not d.blackbox and not d.generic
    legacy = Device("Xpass", "subckt", {f"p{i}": f"net{i}" for i in range(6)}, model="transmission")
    old_symbol, old_mapping = choose_symbol(legacy, None, set())
    assert old_symbol == subckt_symbol("transmission", 6)
    assert old_mapping == {f"p{i}": f"p{i}" for i in range(6)}


@pytest.fixture(scope="module")
def bundle():
    return render_hierarchy(parse_design(SOURCE, "top", top="top"), time_limit=.1)


def strict(bundle, text=None):
    return verify_hierarchy_drawio(bundle.design, text or bundle.to_drawio(), fidelity_checker=compare_pin_fidelity)


def test_saved_repeated_scopes_have_strict_composed_named_leaf_attributes(bundle):
    r = strict(bundle)
    assert r["verified"], r
    assert r["pin_fidelity"]["devices_compared"] == 4
    assert r["pin_fidelity"]["pins_compared"] == 8


def test_missing_physical_parent_terminal_fails_despite_metadata_and_labels(bundle):
    root = ET.fromstring(bundle.to_drawio())
    top = next(d for d in root.findall("diagram") if d.get("id") == "top")
    term = next(o for o in top.iter("object") if o.get("n2s_role") == "port" and o.get("label") == "out2")
    top.find("mxGraphModel/root").remove(term)
    r = strict(bundle, ET.tostring(root, encoding="unicode"))
    assert not r["verified"]
    assert "HierarchyPhysicalBoundaryMismatch:top" in r["issues"]


def test_child_page_parameter_cannot_be_repaired_from_source_or_other_scope(bundle):
    root = ET.fromstring(bundle.to_drawio())
    child = next(d for d in root.findall("diagram") if d.get("id") == page_key(("Xleft",)))
    resistor = next(o for o in child.iter("object") if o.get("n2s_name") == "R1")
    resistor.set("n2s_p_value", "5k")
    r = strict(bundle, ET.tostring(root, encoding="unicode"))
    assert not r["verified"]
    assert r["pages"][child.get("id")]["pin_fidelity"]["attributes_status"] == "failed"


@pytest.fixture
def native(bundle, tmp_path):
    if not shutil.which("xschem"):
        pytest.skip("actual xschem unavailable")
    from n2s.eda.hierarchy_xschem import write_hierarchy_bundle
    document = bundle.write(tmp_path / "pages")
    top, _ = write_hierarchy_bundle(bundle, tmp_path / "native", saved_document=document,
                                     fidelity_checker=compare_pin_fidelity)
    return top, document


def native_check(bundle, top):
    from n2s.eda.hierarchy_xschem import verify_native_hierarchy
    return verify_native_hierarchy(top, bundle.design, fidelity_checker=compare_pin_fidelity)[2]


def test_actual_native_repeated_scopes_pass_without_incidence_name_repair(bundle, native):
    report = native_check(bundle, native[0])
    assert report["verified"], report
    assert report["pin_fidelity"]["devices_compared"] == 4
    assert all("no incidence" in row["policy"] for row in report["name_restoration"])


def test_export_ignores_poisoned_cached_page_source_circuit(bundle, native, tmp_path):
    from n2s.eda.hierarchy_xschem import write_hierarchy_bundle
    poisoned = deepcopy(bundle)
    poisoned.pages[page_key(("Xleft",))].circuit.devices[0].params_raw["value"] = "999Meg"
    poisoned.pages[page_key(("Xleft",))].circuit.devices[0].pins["p"] = "invented_source_pin"
    top, report = write_hierarchy_bundle(poisoned, tmp_path / "poison-test", saved_document=native[1],
                                          fidelity_checker=compare_pin_fidelity)
    assert report["circuit_authority"] == "actual_saved_page_extraction"
    assert native_check(bundle, top)["verified"]


def test_actual_native_child_parameter_mutation_is_not_healed_by_sidecar(bundle, native):
    child = native[0].parent / (page_key(("Xleft",)) + ".sch")
    text = child.read_text()
    changed, n = re.subn(r"(name=R1 value=)[^\s}]+", r"\g<1>999000", text, count=1)
    assert n == 1, text
    child.write_text(changed)
    assert not native_check(bundle, native[0])["verified"]


def test_native_child_file_is_required_even_with_an_archived_sidecar(bundle, native):
    child = native[0].parent / (page_key(("Xleft",)) + ".sch")
    child.unlink()
    try:
        report = native_check(bundle, native[0])
    except (ValueError, RuntimeError, OSError):
        return
    assert not report["verified"]


def test_implicit_bulk_is_disclosed_from_actual_saved_binding_and_wrong_metadata_fails():
    from scripts.run_sc_hierarchy_review import add_bulk_disclosure
    d = parse_design(".subckt top d g vss\nM1 d g vss vss nmos w=1u l=1u\n.ends\n", "top", top="top")
    b = render_hierarchy(d, time_limit=.1)
    sch = b.pages["top"].schematic
    assert "b" not in sch.insts["dev_M1"].sym.pins
    rows = add_bulk_disclosure(sch)
    assert rows == [{"device": "M1", "glyph": "nmos3", "bulk": "vss", "source": "vss",
                     "authority": "actual_saved_glyph_and_bulk_declaration"}]
    assert "M1: B = vss" in sch.insts["saved_bulk_disclosure"].label
    assert strict(b)["verified"]
    bad = deepcopy(b)
    bad.pages["top"].schematic.insts["dev_M1"].attrs["n2s_bulk"] = "wrong_bulk"
    assert not strict(bad)["verified"]


def test_native_primitive_cards_cannot_replace_physical_child_instances(bundle, native):
    child = native[0].parent / (page_key(("Xleft",)) + ".sch")
    original = child.read_text()
    text, count = re.subn(r"^C \{devices/res.sym\}[^\n]*\n", "", original, flags=re.M)
    assert count == 2
    text += 'C {devices/code_shown.sym} 0 0 0 0 {name=pasted only_toplevel=false value="R1 a internal 3k\nR2 internal b 2k"}\n'
    child.write_text(text)
    # The stale saved sidecar still claims the original real resistors. Actual
    # netlisted values/connectivity agree, but the physical hierarchy is gone.
    with pytest.raises(ValueError, match="NativeElementBodyInCode"):
        native_check(bundle, native[0])


def test_native_context_cards_stay_legal_but_physical_missing_elements_fail():
    from n2s.eda.hierarchy_xschem import _audit_native_page
    from n2s.netlist import parse_top
    c = parse_top("R1 a b 1k\n", "top", title=False, profile="r3")
    text = 'C {devices/res.sym} 0 0 0 0 {name=R1 value=1k}\n' \
           'C {devices/code_shown.sym} 0 100 0 0 {name=context value=".model dn d\n.param p=1\n+ q=2\n.temp 25"}\n'
    assert _audit_native_page(text, c)["count"] == 1
    with pytest.raises(ValueError, match="NativePhysicalElementMismatch"):
        _audit_native_page(text.splitlines(keepends=True)[0], parse_top("R2 a b 1k\n", "top", title=False, profile="r3"))
