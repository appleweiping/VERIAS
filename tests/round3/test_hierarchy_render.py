"""Saved explicit hierarchy pages, including repeated parameterized instances."""
import xml.etree.ElementTree as ET

import pytest

from n2s.design_hierarchy import parse_design
from n2s.hierarchy_render import page_key, render_hierarchy, verify_hierarchy_drawio


SOURCE = """* Three levels, repeated local names and different parameter overrides
.subckt leaf vin vout vss rval=1k
R1 vin internal {rval}
R2 internal vout 2k
R3 vout vss 3k
.ends leaf
.subckt middle a b vss scale=2k
Xsame a b vss leaf rval={scale}
.ends middle
.subckt top vin out1 out2 vss
Xleft vin out1 vss middle scale=4k
Xright vin out2 vss middle scale=6k
.ends top
"""


@pytest.fixture(scope="module")
def bundle():
    return render_hierarchy(parse_design(SOURCE, "hierarchy", top="top"), time_limit=0.5)


def test_saved_hierarchy_composes_page_contracts_and_links(bundle, tmp_path):
    assert len(bundle.pages) == 5
    document = bundle.write(tmp_path)
    report = verify_hierarchy_drawio(bundle.design, document.read_text())
    assert report["verified"], {k: v.get("issue_details") for k, v in report["pages"].items()}
    assert report["composed_output_verified"]
    for key, page in bundle.pages.items():
        assert (tmp_path / (key + ".drawio")).exists()
        assert list(page.circuit.ports) == list(bundle.design.instances[page.instance_path].ordered_ports)
    left = bundle.pages[page_key(("Xleft", "Xsame"))]
    right = bundle.pages[page_key(("Xright", "Xsame"))]
    assert {d.name for d in left.circuit.devices} == {d.name for d in right.circuit.devices}
    assert next(d for d in left.circuit.devices if d.name == "R1").params != next(
        d for d in right.circuit.devices if d.name == "R1").params


def test_linking_repeated_instance_to_wrong_parameter_scope_fails(bundle):
    root = ET.fromstring(bundle.to_drawio())
    page = next(d for d in root.findall("diagram") if d.get("id") == "top")
    left = next(o for o in page.iter("object") if o.get("n2s_name") == "Xleft")
    left.set("link", "data:page/id," + page_key(("Xright",)))
    report = verify_hierarchy_drawio(bundle.design, ET.tostring(root, encoding="unicode"))
    assert not report["verified"]
    assert any(s.startswith("HierarchyLinkMismatch") for s in report["issues"])


def test_missing_child_page_and_electrical_edit_fail(bundle):
    root = ET.fromstring(bundle.to_drawio())
    root.remove(root.findall("diagram")[-1])
    assert not verify_hierarchy_drawio(bundle.design, ET.tostring(root, encoding="unicode"))["verified"]
    root = ET.fromstring(bundle.to_drawio())
    dev = next(o for o in root.iter("object") if o.get("n2s_name") == "R1")
    dev.set("n2s_p_value", "1Meg")
    assert not verify_hierarchy_drawio(bundle.design, ET.tostring(root, encoding="unicode"))["verified"]


def test_swapping_parameterized_page_contents_fails(bundle):
    root = ET.fromstring(bundle.to_drawio())
    by_id = {d.get("id"): d for d in root.findall("diagram")}
    left = by_id[page_key(("Xleft", "Xsame"))]
    right = by_id[page_key(("Xright", "Xsame"))]
    a, b = left.find("mxGraphModel"), right.find("mxGraphModel")
    left.remove(a)
    right.remove(b)
    left.append(b)
    right.append(a)
    assert not verify_hierarchy_drawio(bundle.design, ET.tostring(root, encoding="unicode"))["verified"]


def test_nested_port_order_change_fails(bundle):
    root = ET.fromstring(bundle.to_drawio())
    child = next(d for d in root.findall("diagram") if d.get("id") == page_key(("Xleft",)))
    child.set("n2s_ports", '["b", "a", "vss"]')
    report = verify_hierarchy_drawio(bundle.design, ET.tostring(root, encoding="unicode"))
    assert not report["verified"]
    assert any(s.startswith("HierarchyPortOrderMismatch") for s in report["issues"])


def test_bus_instance_and_named_symbol_pins_survive_xml_and_html():
    source = ".subckt leaf in<1> out<1>\nR1 in<1> out<1> 1k\n.ends\n.subckt top a b\nX<1> a b leaf\n.ends\n"
    design = parse_design(source, "top")
    bundle = render_hierarchy(design, time_limit=0.5)
    report = verify_hierarchy_drawio(design, bundle.to_drawio())
    assert report["verified"], (report["issues"], {k: v["issue_details"] for k, v in report["pages"].items()})


def test_hspice_without_overrides_keeps_saved_navigation_and_na_visibility():
    source = ".subckt leaf a b\nR1 a b 1k\n.ends\n.subckt middle a b\nXstage a b leaf\n.ends\n.subckt top a b\nXleft a b middle\nXright a b middle\n.ends\n"
    design = parse_design(source, "top", dialect="hspice")
    bundle = render_hierarchy(design, time_limit=0.5)
    report = verify_hierarchy_drawio(design, bundle.to_drawio())
    assert report["verified"] and report["composed_output_verified"], report
    assert report["visibility_na_pages"] == 3
    assert report["visible_full"] is True


def test_explicit_override_equal_to_default_remains_a_visible_local_binding():
    source = ".subckt leaf a b rval=1k\nR1 a b {rval}\n.ends\n.subckt top a b\nXsame a b leaf rval=1k\n.ends\n"
    design = parse_design(source, "top", top="top")
    bundle = render_hierarchy(design, time_limit=0.5)
    report = verify_hierarchy_drawio(design, bundle.to_drawio())
    assert report["verified"] and report["composed_output_verified"], report
    assert design.definitions['leaf'].defaults['rval'] == '1k'
    parent = bundle.pages['top'].schematic
    from decimal import Decimal
    assert Decimal(parent.insts['dev_Xsame'].attrs['n2s_p_rval']) == 1000


def test_macro_signal_path_is_physical_and_a_cut_cannot_hide_behind_net_names():
    from copy import deepcopy
    from n2s.wire_cleanup import _geometry
    source = ".subckt leaf a b\nR1 a b 1k\n.ends\n.subckt top vin vout\nXfirst vin middle leaf\nXlast middle vout leaf\n.ends\n"
    design = parse_design(source, 'top', top='top')
    bundle = render_hierarchy(design, time_limit=0.5)
    assert verify_hierarchy_drawio(design, bundle.to_drawio())['verified']
    sch = bundle.pages['top'].schematic
    assert sch.meta['hierarchy_routing_report']['local_stub_count'] == 0
    uf = _geometry(sch)[0]
    assert uf.find(('pin', 'dev_Xfirst', 'b')) == uf.find(('pin', 'dev_Xlast', 'a'))
    bad = deepcopy(bundle)
    ws = bad.pages['top'].schematic.wires
    cut = next(i for i, w in enumerate(ws) if w.a == ('pin', 'dev_Xfirst', 'b'))
    del ws[cut]
    assert not verify_hierarchy_drawio(design, bad.to_drawio())['verified']


def test_foreign_signal_crossing_dot_changes_actual_macro_connectivity():
    from copy import deepcopy
    source = ".subckt leaf a b\nR1 a b 1k\n.ends\n.subckt top vin vout\nXfirst vin middle leaf\nXlast middle vout leaf\n.ends\n"
    bundle = render_hierarchy(parse_design(source, 'top'), time_limit=0.5)
    sch = bundle.pages['top'].schematic
    crossing = None
    for a in sch.wires:
        for b in sch.wires:
            p, q = a.pts
            r, s = b.pts
            if a.net != b.net and p[1] == q[1] and r[0] == s[0]:
                if min(p[0], q[0]) < r[0] < max(p[0], q[0]) and min(r[1], s[1]) < p[1] < max(r[1], s[1]):
                    crossing = (r[0], p[1], a.net)
                    break
    assert crossing
    assert verify_hierarchy_drawio(bundle.design, bundle.to_drawio())['verified']
    bad = deepcopy(bundle)
    bad.pages['top'].schematic.dots['foreign_short'] = crossing
    assert not verify_hierarchy_drawio(bundle.design, bad.to_drawio())['verified']
