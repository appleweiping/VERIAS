"""Integration gates for the public r3 pipeline, including positive certificates."""
from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from n2s.config import profile
from n2s.drawio import read_drawio, to_drawio
from n2s.netlist import parse_netlist
from n2s.pipeline import evaluate, generate
from n2s.schema import check_row

R3 = profile("r3")
DIVIDER = "* divider\nV1 vin 0 DC 1.8\nR1 vin vout 1k\nR2 vout 0 2k\n.end\n"
MOS = "* sized stage\n.model nch nmos level=1\nM1 out in 0 0 nch w=2u l=0.18u\nR1 vdd out 10k\n.end\n"


@pytest.fixture(scope="module", params=[DIVIDER, MOS])
def example(request):
    c = parse_netlist(request.param, "integration", profile="r3")
    sch, st, _ = generate(c, time_limit=1.0, cfg=R3)
    xml = to_drawio(sch)
    return c, sch, st, xml


def test_generated_deliverable_has_positive_full_certificate(example):
    c, sch, st, xml = example
    ev = evaluate(c, sch, st, cfg=R3)
    assert ev["verified"] is True, ev["issue_details"]
    assert ev["exact_full"] is True, ev
    assert ev["attr_preserved"] == ev["attr_total"] > 0
    assert ev["input_complete"] and not check_row(ev)
    # Exercise the actual saved deliverable separately from in-memory provenance.
    reread = evaluate(c, read_drawio(xml, scene=True), via_drawio=False, cfg=R3)
    assert reread["verified"] is True, reread["issue_details"]


def test_semantic_edit_keeps_topology_but_fails_certificate(example):
    c, _, _, xml = example
    root = ET.fromstring(xml)
    target = next(el for el in root.iter("object") if el.get("id") == "dev_R1")
    target.set("n2s_p_value", "1Meg")
    mutated = ET.tostring(root, encoding="unicode")
    ev = evaluate(c, read_drawio(mutated, scene=True), via_drawio=False, cfg=R3)
    assert ev["exact_topo"] is True
    assert ev["verified"] is False and ev["exact_attr"] is False


def test_swapped_interface_names_fail_certificate():
    c = parse_netlist(DIVIDER, "ports", profile="r3")
    sch, _, _ = generate(c, time_limit=1.0, cfg=R3)
    root = ET.fromstring(to_drawio(sch))
    swapped = 0
    for el in root.iter("object"):
        if el.get("n2s_role") in ("port", "netlabel") and el.get("label") in ("vin", "vout"):
            el.set("label", {"vin": "vout", "vout": "vin"}[el.get("label")])
            swapped += 1
    assert swapped >= 2
    ev = evaluate(c, read_drawio(ET.tostring(root, encoding="unicode"), scene=True), via_drawio=False, cfg=R3)
    assert not ev["verified"] and not ev["exact_bound"]


def test_incomplete_source_never_gets_certificate():
    c = parse_netlist(DIVIDER.replace(".end", "Z1 a b unsupported\n.end"), "incomplete", profile="r3", strict=False)
    assert not c.ledger.complete
    sch, _, _ = generate(c, time_limit=1.0, cfg=R3)
    ev = evaluate(c, sch, cfg=R3)
    assert ev["exact_topo"] and not ev["input_complete"] and not ev["verified"]
    assert "RejectedStatement" in ev["issues"]


def test_model_edit_fails_certificate():
    c = parse_netlist(MOS, "model_edit", profile="r3")
    sch, _, _ = generate(c, time_limit=1.0, cfg=R3)
    root = ET.fromstring(to_drawio(sch))
    dev = next(el for el in root.iter("object") if el.get("id") == "dev_M1")
    dev.set("n2s_model", "different_nch")
    ev = evaluate(c, read_drawio(ET.tostring(root, encoding="unicode"), scene=True), via_drawio=False, cfg=R3)
    assert ev["exact_topo"] and not ev["exact_attr"] and not ev["verified"]


def test_explicit_r3_config_survives_legacy_environment(monkeypatch):
    monkeypatch.setenv("N2S_PROFILE", "r2")
    c = parse_netlist(MOS, "explicit_config", profile="r3")
    sch, _, _ = generate(c, time_limit=1.0, cfg=R3)
    assert sch.meta["writer"] == "object"
    xml = to_drawio(sch)
    assert "<object " in xml and "&lt;br&gt;" in xml
    assert evaluate(c, sch)["verified"] is True
    assert evaluate(c, read_drawio(xml), via_drawio=False)["verified"] is True


def test_hierarchy_survives_file_roundtrip_and_checks_boundary_names():
    from test_I6_hierarchy_recognition import BIAS_AMP
    c = parse_netlist(BIAS_AMP, "hierarchy", profile="r3")
    sch, st, _ = generate(c, time_limit=1.0, cfg=R3)
    assert len(sch.containers) >= 2, sch.meta.get("containers_skipped")
    assert sch.hports
    ev = evaluate(c, sch, st, cfg=R3)
    assert ev["verified"] and ev["quotient_ok"], (ev["issue_details"], ev.get("quotient_issues"))
    reread = read_drawio(to_drawio(sch), scene=True)
    hport = next(iter(reread.hports.values()))
    hport.net = "wrong_boundary"
    changed = evaluate(c, reread, st, via_drawio=False, cfg=R3)
    assert changed["quotient_ok"] is False


def test_multiline_mos_labels_leave_external_bulk_ring_pins_reachable():
    from test_I2_port_binding import RING
    from n2s.datasets import load_spice_top

    c = load_spice_top(RING, "ring", profile="r3")
    sch, _, _ = generate(c, time_limit=1.0, seed=0, cfg=R3)
    # Exercise the delivered geometry: this fixture formerly lost two pin
    # stubs because label rasterization expanded left onto the pin column.
    reread = read_drawio(to_drawio(sch), scene=True)
    ev = evaluate(c, reread, via_drawio=False, cfg=R3)
    assert ev["verified"] and ev["exact_attr"], ev["issue_details"]
    assert "UnattachedPin" not in ev["issues"]
