"""Edited deliverables use the same full contract as generated candidates."""
from n2s.config import profile
from n2s.drawio import to_drawio
from n2s.eco import update
from n2s.netlist import parse_netlist
from n2s.pipeline import generate
from n2s.reverify import reverify


DECK = "* divider\nV1 vin 0 DC 1.8\nR1 vin vout 1k\nR2 vout 0 2k\n.end\n"


def drawing(source):
    sch, _, _ = generate(source, cfg=profile("r3"), time_limit=1)
    return to_drawio(sch)


def test_edited_file_verifier_accepts_complete_unchanged_file():
    source = parse_netlist(DECK, profile="r3")
    report = reverify(drawing(source), source=source)
    assert report.verified, report.issues
    assert report.lint["certificate"]["input_complete"]
    assert report.lint["verify_path"] == "pipeline.evaluate:r3"


def test_edited_file_verifier_rejects_incomplete_original_input():
    source = parse_netlist(DECK.replace(".end", "Z1 a b unsupported\n.end"), profile="r3", strict=False)
    report = reverify(drawing(source), source=source)
    assert not report.verified
    assert "RejectedStatement" in {i.code for i in report.issues}


def test_parameter_eco_passes_new_source_and_rejects_old_source():
    old = parse_netlist(DECK, profile="r3")
    new = parse_netlist(DECK.replace("R2 vout 0 2k", "R2 vout 0 5k"), profile="r3")
    edited, report = update(drawing(old), new)
    assert report.verified, report.issues
    assert reverify(edited, source=new).verified
    assert not reverify(edited, source=old).verified


def test_verifier_exception_cannot_fall_back_to_weaker_acceptance(monkeypatch):
    import n2s.pipeline
    source = parse_netlist(DECK, profile="r3")
    xml = drawing(source)
    def unavailable(*args, **kwargs):
        raise RuntimeError("verification unavailable")
    monkeypatch.setattr(n2s.pipeline, "evaluate", unavailable)
    report = reverify(xml, source=source)
    assert not report.verified
    assert "VerifyUndecided" in {i.code for i in report.issues}


def test_hidden_text_keeps_visibility_separate_from_semantic_certificate():
    import xml.etree.ElementTree as ET
    from n2s.drawio import read_drawio
    from n2s.pipeline import evaluate

    source = parse_netlist(DECK, profile="r3")
    root = ET.fromstring(drawing(source))
    target = next(el for el in root.iter("object") if el.get("id") == "dev_R1")
    cell = target.find("mxCell")
    cell.set("style", "textOpacity=0;" + cell.get("style", ""))
    xml = ET.tostring(root, encoding="unicode")
    generated = evaluate(source, read_drawio(xml, scene=True), via_drawio=False, cfg=profile("r3"))
    edited = reverify(xml, source=source)
    assert generated["verified"] is True and generated["visible_full"] is False
    assert edited.verified is True and edited.lint["certificate"]["visible_full"] is False
    assert "NotVisible" in {i.code for i in edited.issues}


def test_against_subcircuit_source_loads_selected_body_and_relative_includes(tmp_path):
    from n2s.reverify import _load_source
    (tmp_path / "devices.inc").write_text(".subckt divider vin vout\nR1 vin vout 1k\nR2 vout 0 2k\n.ends\n")
    source = tmp_path / "divider.sp"
    source.write_text('* source\n.include "devices.inc"\n.end\n')
    c = _load_source(source)
    assert len(c.devices) == 2 and c.ledger.complete
    assert [p.name for p in c.interface.ports] == ["vin", "vout"]


def test_native_verifier_requires_actual_port_declarations(monkeypatch):
    import copy
    from n2s.eda import xschem
    from n2s.netlist import Interface, parse_top
    from n2s.reverify import _reverify_sch
    source = parse_top(".subckt divider vin vout\nR1 vin vout 1k\nR2 vout 0 2k\n.ends\n", "divider", profile="r3")
    extracted = copy.deepcopy(source)
    extracted.ports = []
    extracted.interface = Interface()
    monkeypatch.setattr(xschem, "renetlist", lambda text: extracted)
    report = _reverify_sch("native fixture", source, False)
    assert not report.verified
    assert report.lint["interface"]["missing"] == ["vin", "vout"]
    assert "PortMissing" in {i.code for i in report.issues}


def test_native_verifier_rejects_reordered_positional_interface(monkeypatch):
    import copy
    from n2s.eda import xschem
    from n2s.netlist import parse_top
    from n2s.reverify import _reverify_sch
    source = parse_top(".subckt divider vin vout\nR1 vin vout 1k\nR2 vout 0 2k\n.ends\n", "divider", profile="r3")
    extracted = copy.deepcopy(source)
    extracted.interface.ports.reverse()
    extracted.ports.reverse()
    monkeypatch.setattr(xschem, "renetlist", lambda text: extracted)
    report = _reverify_sch("native fixture", source, False)
    assert not report.verified and "PortMisbound" in {i.code for i in report.issues}
