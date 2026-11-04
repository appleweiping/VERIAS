"""Actual saved XML annotations must participate in the shared hierarchy gate."""
from copy import deepcopy
import hashlib
from pathlib import Path
import xml.etree.ElementTree as ET

import pytest

from n2s.design_hierarchy import parse_design
from n2s.hierarchy_render import page_key, render_hierarchy, verify_hierarchy_drawio
from n2s.net_annotations import annotate_net_names
from scripts.verify_align_ngspice import compare_pin_fidelity


ROOT = Path(__file__).resolve().parents[2]
SOURCE = """.global 0
.subckt leaf a b
R1 a internal 1k
R2 internal b 2k
R3 a GND 3k
R4 b 0 4k
.ends
.subckt top a b
X1 a parent leaf
Rtop parent b 3k
.ends
"""
CHILD = page_key(("X1",))


@pytest.fixture(scope="module", params=[False, True], ids=["spectre_origin_GND", "spice_ground_alias"])
def bundle(request):
    # The first case represents syntax-normalized Spectre with its original
    # no-ground-alias authority; the second retains parsed SPICE aliases.
    design = parse_design(SOURCE, "top", top="top", title=False,
                          dialect="spice", ground_aliases=request.param)
    result = render_hierarchy(design, time_limit=.1)
    for page in result.pages.values():
        placement = annotate_net_names(page.schematic)
        assert placement["placed"] and not placement["unplaced"], placement
    return result


def check(bundle, root=None):
    text = bundle.to_drawio() if root is None else ET.tostring(root, encoding="unicode")
    return verify_hierarchy_drawio(bundle.design, text, fidelity_checker=compare_pin_fidelity)


def note(root, page):
    diagram = next(d for d in root.findall("diagram") if d.get("id") == page)
    return diagram, next(c for c in diagram.iter() if c.get("n2s_annot") == "net")


def assert_failed(report, page, code=None):
    assert not report["verified"], report
    actual = report["pages"][page]
    assert not actual["verified"]
    # Geometry/name faults do not change actual physical source pin fidelity.
    assert actual["pin_fidelity"]["status"] == "passed", actual
    semantics = actual["annotation_semantics"]
    assert semantics["status"] == "failed", semantics
    if code:
        assert code in {i["code"] for i in semantics["issues"]}, semantics


def test_correct_actual_pages_check_every_annotation_with_local_ground_authority(bundle):
    report = check(bundle)
    assert report["verified"], report
    source = bundle.pages[CHILD].circuit
    if source.interface.aliases:
        assert source.interface.aliases == {"GND": "0"}
        assert "GND" not in source.nets()
    else:
        assert {"GND", "0"} <= set(source.nets())
    root = ET.fromstring(bundle.to_drawio())
    for diagram in root.findall("diagram"):
        observed = sum(c.get("n2s_annot") == "net" for c in diagram.iter())
        result = report["pages"][diagram.get("id")]["annotation_semantics"]
        assert result["status"] == "passed" and result["verified"]
        assert result["actual_count"] == result["counts"]["n"] == result["counts"]["checked"] == observed == 1


@pytest.mark.parametrize("page,label", [("top", "WRONGNODE"), (CHILD, "parent")])
def test_visible_wrong_name_fails_in_own_scope_despite_unchanged_metadata(bundle, page, label):
    root = ET.fromstring(bundle.to_drawio())
    _, annotation = note(root, page)
    original = annotation.get("n2s_annot_net")
    annotation.set("label", label)
    assert annotation.get("n2s_annot_net") == original != label
    assert_failed(check(bundle, root), page, "NetAnnotationMismatch")


@pytest.mark.parametrize("page", ["top", CHILD])
def test_actual_annotation_moved_beyond_every_wire_is_rejected(bundle, page):
    root = ET.fromstring(bundle.to_drawio())
    _, annotation = note(root, page)
    geometry = annotation.find("mxCell/mxGeometry")
    geometry.set("x", "100000")
    geometry.set("y", "100000")
    assert_failed(check(bundle, root), page, "NetAnnotationDetached")


def test_actual_annotation_moved_to_foreign_net_is_rejected(bundle):
    root = ET.fromstring(bundle.to_drawio())
    _, annotation = note(root, CHILD)
    x, y = bundle.pages[CHILD].schematic.insts["dev_R1"].pin_xy("p")
    annotation.find("mxCell/mxGeometry").attrib.update(x=str(x - 4), y=str(y - 15), width="8", height="12")
    assert_failed(check(bundle, root), CHILD, "NetAnnotationMismatch")


@pytest.mark.parametrize("fault", ["empty", "whitespace", "missing_geometry", "invalid_geometry", "duplicate_identity"])
def test_no_actual_typed_annotation_can_disappear_from_checked_count(bundle, fault):
    root = ET.fromstring(bundle.to_drawio())
    diagram, annotation = note(root, CHILD)
    if fault in ("empty", "whitespace"):
        annotation.set("label", "" if fault == "empty" else " \t\n ")
    elif fault == "missing_geometry":
        cell = annotation.find("mxCell")
        cell.remove(cell.find("mxGeometry"))
    elif fault == "invalid_geometry":
        annotation.find("mxCell/mxGeometry").set("width", "0")
    else:
        diagram.find("mxGraphModel/root").append(deepcopy(annotation))
    report = check(bundle, root)
    assert_failed(report, CHILD)
    assert report["pages"][CHILD]["annotation_semantics"]["actual_count"] == (2 if fault == "duplicate_identity" else 1)


def test_unannotated_pages_and_non_electrical_navigation_keep_old_behavior(bundle):
    root = ET.fromstring(bundle.to_drawio())
    for diagram in root.findall("diagram"):
        cells = diagram.find("mxGraphModel/root")
        for cell in list(cells):
            if cell.get("n2s_annot") == "net":
                cells.remove(cell)
        navigation = ET.SubElement(cells, "mxCell", id="plain_navigation", value="WRONGNODE: return to parent", vertex="1", parent="1",
                                   style="text;html=1;")
        ET.SubElement(navigation, "mxGeometry", x="-500", y="-500", width="200", height="20", **{"as": "geometry"})
    report = check(bundle, root)
    assert report["verified"], report
    assert all(p["annotation_semantics"] == {"status": "not_applicable", "actual_count": 0}
               for p in report["pages"].values())


def test_exact_saved_charge_pump_wrongnode_is_rejected_by_shared_gate(tmp_path):
    from n2s.align_inputs import prepare_charge_pump_supplement, registry_for, source_parse_context
    fixture = ROOT / "tests/round7/fixtures/charge_pump_hierarchy.drawio"
    raw = fixture.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == "16242136f57dadc2f387490bf1491d2710a548a63683ce4c2ee098b0782b5e14"
    meta = prepare_charge_pump_supplement(ROOT / "data/align_pairs", tmp_path / "source")["pairs"][0]
    design = parse_design(Path(meta["normalized_path"]).read_text(), meta["id"], title=False,
                          registry=registry_for(meta), **source_parse_context(meta))
    positive = verify_hierarchy_drawio(design, raw.decode(), fidelity_checker=compare_pin_fidelity)
    assert positive["verified"], positive
    root = ET.fromstring(raw)
    top = next(d for d in root.findall("diagram") if d.get("id") == "top")
    annotation = next(c for c in top.iter() if c.get("n2s_annot") == "net" and c.get("label") == "VPULSED")
    assert annotation.get("n2s_annot_net") == "VPULSED"
    annotation.set("label", "WRONGNODE")
    report = verify_hierarchy_drawio(design, ET.tostring(root, encoding="unicode"), fidelity_checker=compare_pin_fidelity)
    assert_failed(report, "top", "NetAnnotationMismatch")


SPECTRE_SOURCE = """.global 0
.subckt leaf a b
R1 (a internal) resistor r=1k
R2 (internal b) resistor r=2k
R3 (a GND) resistor r=3k
R4 (b 0) resistor r=4k
.ends leaf
.subckt top a b
X1 (a parent) leaf
Rtop (parent b) resistor r=3k
.ends top
"""


@pytest.fixture(scope="module", params=["spectre", "spice"])
def case_authority_bundle(request):
    dialect = request.param
    design = parse_design(SPECTRE_SOURCE if dialect == "spectre" else SOURCE,
                          "top", top="top", title=False,
                          dialect=dialect, ground_aliases=False)
    # Native Spectre instance syntax must reach the actual parsed Circuit.
    # A normalized SPICE source does not establish Spectre case authority.
    assert design.dialect == dialect
    result = render_hierarchy(design, time_limit=.1)
    for path in design.instances:
        assert design.view(path).circuit.dialect == dialect
        placement = annotate_net_names(result.pages[page_key(path)].schematic)
        assert placement["placed"] and not placement["unplaced"], placement
    return result


@pytest.mark.parametrize("page", ["top", CHILD])
def test_actual_case_only_label_change_respects_parsed_page_dialect(case_authority_bundle, page):
    bundle = case_authority_bundle
    positive = check(bundle)
    assert positive["verified"], positive
    root = ET.fromstring(bundle.to_drawio())
    _, annotation = note(root, page)
    original = annotation.get("label")
    assert original in ("parent", "internal")
    annotation.set("label", original.upper())
    assert annotation.get("n2s_annot_net") == original
    report = check(bundle, root)
    if bundle.design.dialect == "spectre":
        assert_failed(report, page, "NetAnnotationMismatch")
    else:
        assert report["verified"], report
        semantics = report["pages"][page]["annotation_semantics"]
        assert semantics["status"] == "passed"
        assert semantics["actual_count"] == semantics["counts"]["n"] == semantics["counts"]["checked"] == 1


def test_spectre_pinned_mapping_preserves_distinct_case_device_identities_in_actual_page():
    from n2s.hierarchy_render import extract_saved_hierarchy_pages
    from n2s.reverify import _pinned_net_mapping
    source = """.subckt leaf a b
R1 (a Alpha) resistor r=1k
r1 (a Beta) resistor r=2k
R2 (Alpha b) resistor r=3k
r2 (Beta b) resistor r=4k
.ends leaf
.subckt top a b
X1 (a b) leaf
.ends top
"""
    design = parse_design(source, "top", top="top", title=False,
                          dialect="spectre", ground_aliases=False)
    assert design.dialect == design.view(("X1",)).circuit.dialect == "spectre"
    bundle = render_hierarchy(design, time_limit=.1)
    text = bundle.to_drawio()
    actual, _ = extract_saved_hierarchy_pages(design, text)[("X1",)]
    assert {d.name for d in actual.devices} == {"R1", "r1", "R2", "r2"}
    local = design.view(("X1",)).circuit
    mapping = _pinned_net_mapping(local, actual)
    assert mapping == {"a": "a", "b": "b", "Alpha": "Alpha", "Beta": "Beta"}
    # Change the actual saved device identities on the two parallel branches.
    # Geometry/net spelling stays fixed, so name-pinned source correspondence
    # must change rather than silently folding R1/r1 into the same device.
    root = ET.fromstring(text)
    child = next(d for d in root.findall("diagram") if d.get("id") == CHILD)
    for obj in child.iter("object"):
        name = obj.get("n2s_name")
        if name in {"R1", "r1", "R2", "r2"}:
            obj.set("n2s_name", name.swapcase())
            obj.set("label", obj.get("label").replace(name, name.swapcase(), 1))
    swapped, _ = extract_saved_hierarchy_pages(design, ET.tostring(root, encoding="unicode"))[("X1",)]
    assert _pinned_net_mapping(local, swapped) == {"a": "a", "b": "b", "Alpha": "Beta", "Beta": "Alpha"}
