"""Public readback uses explicit source dialect on actual saved drawing tokens."""
from copy import deepcopy
from decimal import Decimal
import xml.etree.ElementTree as ET

import pytest

from n2s.config import profile
from n2s.design_hierarchy import parse_design
from n2s.drawio import to_drawio
from n2s.hierarchy_render import _page_circuit, page_key, render_hierarchy, verify_hierarchy_drawio
from n2s.net_annotations import annotate_net_names
from n2s.netlist import parse_netlist
from n2s.pipeline import generate
from n2s.reverify import reverify
from scripts.verify_align_ngspice import compare_pin_fidelity


RR = """.subckt leaf a b
R1 (a Alpha) resistor r=1k
r1 (a Beta) resistor r=2k
R2 (Alpha b) resistor r=3k
r2 (Beta b) resistor r=4k
.ends leaf
.subckt top a b
X1 (a b) leaf
.ends top
"""


def saved(source, *, dialect="spectre", registry=None):
    design = parse_design(source, "top", top="top", title=False,
                          dialect=dialect, ground_aliases=False, registry=registry)
    assert design.dialect == dialect
    bundle = render_hierarchy(design, time_limit=.1)
    for page in bundle.pages.values():
        placement = annotate_net_names(page.schematic)
        assert not placement["unplaced"], placement
    return bundle


def isolate(root, key="top"):
    outer = ET.Element("mxfile")
    outer.append(deepcopy(next(d for d in root.findall("diagram") if d.get("id") == key)))
    return ET.tostring(outer, encoding="unicode")


def device(root, name):
    return next(o for o in root.iter("object") if o.get("n2s_role") == "device" and o.get("n2s_name") == name)


def codes(report):
    return {issue.code for issue in report.issues}


@pytest.fixture(scope="module")
def rr():
    return saved(RR)


@pytest.mark.parametrize("ambient_profile", ["r2", "r3"])
@pytest.mark.parametrize("edit", ["correct", "swapped_visible_names", "exact_duplicate", "wrong_case_annotation"])
def test_actual_case_distinct_source_has_full_public_contract_under_both_profiles(rr, monkeypatch, ambient_profile, edit):
    monkeypatch.setenv("N2S_PROFILE", ambient_profile)
    root = ET.fromstring(rr.to_drawio())
    child = page_key(("X1",))
    if edit == "swapped_visible_names":
        for name in ("R1", "r1", "R2", "r2"):
            obj = device(root, name)
            obj.set("label", obj.get("label").replace(name, name.swapcase(), 1))
    elif edit == "exact_duplicate":
        obj = device(root, "r1")
        obj.set("label", obj.get("label").replace("r1", "R1", 1))
    elif edit == "wrong_case_annotation":
        obj = next(o for o in root.iter() if o.get("n2s_annot") == "net" and o.get("label") == "Alpha")
        obj.set("label", "ALPHA")
    local = _page_circuit(rr.design.view(("X1",)))
    assert local.dialect == "spectre"
    standalone = reverify(isolate(root, child), source=local, fmt="drawio")
    hierarchy = verify_hierarchy_drawio(rr.design, ET.tostring(root, encoding="unicode"), fidelity_checker=compare_pin_fidelity)
    if edit == "correct":
        assert standalone.verified, [(i.code, i.detail) for i in standalone.issues]
        assert hierarchy["verified"], hierarchy
        assert standalone.renetlist.dialect == "spectre"
        assert {d.name for d in standalone.renetlist.devices} == {"R1", "r1", "R2", "r2"}
        assert standalone.lint["net_annotations"] == {"n": 2, "checked": 2}
        assert not standalone.diff.items, standalone.diff.items
    else:
        assert not standalone.verified
        assert not hierarchy["verified"]
        if edit == "exact_duplicate":
            assert "DuplicateInstance" in codes(standalone)
        elif edit == "wrong_case_annotation":
            assert "NetAnnotationMismatch" in codes(standalone)
        else:
            assert "VisibleTextMismatch" in codes(standalone)


@pytest.fixture(scope="module")
def numeric():
    return saved(".subckt top a b\nR1 (a b) resistor r=1M\n.ends top\n")


@pytest.mark.parametrize("edit", ["correct", "wrong_cache", "wrong_visible", "changed_actual_value"])
def test_spectre_existing_M_m_numeric_meaning_survives_readback(numeric, edit):
    root = ET.fromstring(numeric.to_drawio())
    obj = device(root, "R1")
    assert obj.get("n2s_p_r") == "1M" and Decimal(obj.get("n2s_v_r")) == Decimal("1e6")
    if edit == "wrong_cache":
        obj.set("n2s_v_r", "1m")
    elif edit == "wrong_visible":
        obj.set("label", obj.get("label").replace("1Meg", "1m"))
    elif edit == "changed_actual_value":
        obj.set("n2s_p_r", "1m")
        obj.set("n2s_v_r", "1e-3")
        obj.set("label", obj.get("label").replace("1Meg", "1m"))
    report = reverify(isolate(root), source=_page_circuit(numeric.design.view()), fmt="drawio")
    if edit == "correct":
        assert report.verified, [(i.code, i.detail) for i in report.issues]
        assert not report.diff.items, report.diff.items
    else:
        assert not report.verified
        if edit == "wrong_cache":
            assert "StaleValue" in codes(report)
        elif edit == "wrong_visible":
            assert "VisibleTextMismatch" in codes(report)


def model_registry(name):
    # Explicit test terminal-schema authority only; no numerical model claim.
    return ("nmos", ("d", "g", "s", "b"), 0) if name in ("Mod", "mod") else None


@pytest.fixture(scope="module")
def models():
    return saved(".subckt top a b g\nM1 (a g 0 0) Mod w=1u l=1u\n"
                 "M2 (b g 0 0) mod w=1u l=1u\n.ends top\n", registry=model_registry)


@pytest.mark.parametrize("change_model", [False, True])
def test_actual_case_distinct_models_keep_typed_diff_dialect(models, change_model):
    root = ET.fromstring(models.to_drawio())
    first, second = device(root, "M1"), device(root, "M2")
    assert (first.get("n2s_model"), second.get("n2s_model")) == ("Mod", "mod")
    if change_model:
        first.set("n2s_model", "mod")
        first.set("label", first.get("label").replace("Mod", "mod"))
    report = reverify(isolate(root), source=_page_circuit(models.design.view()), fmt="drawio")
    if change_model:
        assert not report.verified
        assert any(i.code == "ModelChanged" and i.ref == "M1" for i in report.diff.items), report.diff.items
    else:
        assert report.verified, [(i.code, i.detail) for i in report.issues]
        assert not report.diff.items, report.diff.items
        assert {str(d.model) for d in report.renetlist.devices} == {"Mod", "mod"}


@pytest.fixture(scope="module")
def references():
    return saved(".subckt top a b\nV1 (a 0) vsource dc=1\nv1 (b 0) vsource dc=2\n"
                 "F1 (a 0) cccs ctrl=V1 gain=2\nR1 (b 0) resistor r=1k\n.ends top\n")


@pytest.mark.parametrize("target", ["V1", "v1"])
def test_actual_current_control_reference_keeps_case_distinct_target(references, target):
    root = ET.fromstring(references.to_drawio())
    obj = device(root, "F1")
    assert obj.get("n2s_ref_ctrl") == "V1"
    if target != "V1":
        obj.set("n2s_ref_ctrl", target)
        obj.set("label", obj.get("label").replace("I(V1)", f"I({target})"))
    report = reverify(isolate(root), source=_page_circuit(references.design.view()), fmt="drawio")
    if target == "V1":
        assert report.verified, [(i.code, i.detail) for i in report.issues]
        assert not report.diff.items, report.diff.items
    else:
        assert not report.verified


@pytest.fixture(scope="module")
def spice():
    return saved(".subckt top a b\nR1 a b 1k\nR2 b 0 2k\n.ends top\n", dialect="spice")


@pytest.mark.parametrize("edit", ["case_equivalent", "case_duplicate"])
def test_default_spice_visible_identity_still_folds_case(spice, edit):
    root = ET.fromstring(spice.to_drawio())
    obj = device(root, "R1" if edit == "case_equivalent" else "R2")
    original = obj.get("n2s_name")
    obj.set("label", obj.get("label").replace(original, "r1", 1))
    report = reverify(isolate(root), source=_page_circuit(spice.design.view()), fmt="drawio")
    if edit == "case_equivalent":
        assert report.verified, [(i.code, i.detail) for i in report.issues]
    else:
        assert not report.verified and "DuplicateInstance" in codes(report)


def test_frozen_r2_valued_name_only_drawing_keeps_existing_failure(monkeypatch):
    monkeypatch.setenv("N2S_PROFILE", "r2")
    circuit = parse_netlist("* legacy divider\nR1 a b 1k\nR2 b 0 2k\n", "legacy", profile="r2")
    cfg = profile("r2")
    scene, _, _ = generate(circuit, cfg=cfg, seed=0, time_limit=.1)
    text = to_drawio(scene, cfg=cfg)
    report = reverify(text, source=circuit, fmt="drawio")
    assert not report.verified and "AttrMismatch" in codes(report)
    assert report.lint["policy"] == "topology"
