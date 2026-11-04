"""Preserve actual typed-label anchors and text sides through the object codec and SVG."""
from __future__ import annotations

import json
from pathlib import Path
import xml.etree.ElementTree as ET

import pytest

from n2s.align_inputs import load_prepared, prepare_pair
from n2s.config import profile
from n2s.drawio import read_drawio, to_drawio
from n2s.pipeline import evaluate
from n2s.realize import _netlabel_symbol
from n2s.render import to_svg
from n2s.schematic import Inst, Schematic, Wire

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).parent / "fixtures"
CASE = "cdb_lfa_cascode_current_mirror_ota"


def label_drawing(flip_h=False, flip_v=False):
    sch = Schematic("labels")
    label = Inst("label", _netlabel_symbol("node"), 100, 200, flipH=flip_h, flipV=flip_v,
                 label="node", role="netlabel", net="node")
    sch.add(label)
    anchor = label.pin_xy("t")
    sch.wires = [Wire("node", [anchor, (anchor[0] + 100, anchor[1])])]
    return sch


@pytest.mark.parametrize("scene", [False, True])
@pytest.mark.parametrize("flip_h,flip_v", [(False, False), (True, False), (False, True), (True, True)])
def test_all_four_corners_keep_anchor_attachment_text_side_and_second_serialization(scene, flip_h, flip_v):
    original = label_drawing(flip_h, flip_v)
    xml = to_drawio(original, writer="object")
    sch = read_drawio(xml, name="labels", scene=scene)
    label = sch.insts["label"]
    assert label.pin_xy("t") == original.insts["label"].pin_xy("t")
    assert label.sym.pins["t"] == (0, label.sym.h)
    assert (label.flipH, label.flipV) == (flip_h, flip_v)
    assert sch.wires[0].pts == original.wires[0].pts
    rewritten = to_drawio(sch, writer="object")
    reread = read_drawio(rewritten, name="labels", scene=scene)
    assert reread.insts["label"].pin_xy("t") == label.pin_xy("t")
    assert reread.wires[0].pts == original.wires[0].pts
    assert to_drawio(reread, writer="object") == rewritten
    cell = ET.fromstring(rewritten).find(".//object[@id='label']/mxCell")
    assert f"points=[[{int(flip_h)},{int(not flip_v)},0]]" in cell.get("style")
    assert f"align={'right' if flip_h else 'left'};" in cell.get("style")
    assert f"verticalAlign={'top' if flip_v else 'bottom'};" in cell.get("style")
    text, = (t for t in ET.fromstring(to_svg(sch)).iter("{http://www.w3.org/2000/svg}text") if t.text == "node")
    px, py = label.pin_xy("t")
    assert text.get("text-anchor") == ("end" if flip_h else "start")
    assert float(text.get("x")) == px + (-3 if flip_h else 3)
    assert float(text.get("y")) == py + (12 if flip_v else -3)


@pytest.mark.parametrize("scene", [False, True])
def test_noncorner_attachment_is_preserved_without_guessing_a_corner(scene):
    root = ET.fromstring(to_drawio(label_drawing(), writer="object"))
    cell = root.find(".//object[@id='label']/mxCell")
    cell.set("style", cell.get("style").replace("points=[[0,1,0]]", "points=[[0.25,0.5,0]]"))
    cell.find("mxGeometry").set("width", "40")
    # No attached edge should override the independent custom label pin in this case.
    for parent in root.iter():
        for child in list(parent):
            if child.tag == "mxCell" and child.get("edge") == "1":
                parent.remove(child)
    sch = read_drawio(ET.tostring(root, encoding="unicode"), scene=scene)
    label = sch.insts["label"]
    assert label.sym.pins["t"] == (10, 5)
    assert label.pin_xy("t") == (110, 205)
    assert not label.flipH and not label.flipV
    rewritten = to_drawio(sch, writer="object")
    assert "points=[[0.25,0.5,0]]" in rewritten
    assert read_drawio(rewritten, scene=scene).insts["label"].pin_xy("t") == (110, 205)


@pytest.fixture(scope="module")
def actual_cascode(tmp_path_factory):
    # Exact run-01 saved presentation, which verifies before rewriting. jname55 at (790,430) exposed the bug.
    # Original: round5/run-01/cdb_lfa_cascode_current_mirror_ota/schematic.drawio, copied without regenerating layout.
    pair, = (p for p in json.loads((ROOT / "data/align_pairs/manifest.json").read_text())["pairs"] if p["id"] == CASE)
    meta = prepare_pair(ROOT / "data/align_pairs" / CASE, pair, tmp_path_factory.mktemp("cascode-source"))
    assert meta["input_status"] == "parsed", meta.get("blocked_reason")
    return load_prepared(meta), (FIXTURES / "cascode_presentation.drawio").read_text(encoding="utf-8")


@pytest.mark.parametrize("scene", [False, True])
@pytest.mark.parametrize("via_drawio", [False, True])
def test_actual_cascode_rewrite_remains_verified_and_keeps_right_label_svg_side(actual_cascode, scene, via_drawio):
    c, xml = actual_cascode
    sch = read_drawio(xml, scene=scene)
    label = sch.insts["jname55"]
    assert label.pin_xy("t") == (790, 430)
    assert label.flipH and not label.flipV
    result = evaluate(c, sch, via_drawio=via_drawio, cfg=profile("r3"))
    assert result["verified"] and result["visible_full"], result["issue_details"]
    second = read_drawio(to_drawio(sch, writer="object"), scene=scene)
    assert second.insts["jname55"].pin_xy("t") == (790, 430)
    assert evaluate(c, second, via_drawio=False, cfg=profile("r3"))["verified"]
    text, = (t for t in ET.fromstring(to_svg(sch)).iter("{http://www.w3.org/2000/svg}text") if t.text == "net17")
    assert text.get("text-anchor") == "end" and float(text.get("x")) == 787


@pytest.mark.parametrize("scene", [False, True])
@pytest.mark.parametrize("via_drawio", [False, True])
def test_actual_detached_label_is_still_rejected(actual_cascode, scene, via_drawio):
    c, xml = actual_cascode
    root = ET.fromstring(xml)
    geometry = root.find(".//object[@id='jname55']/mxCell/mxGeometry")
    geometry.set("x", "10000")
    geometry.set("y", "10000")
    sch = read_drawio(ET.tostring(root, encoding="unicode"), scene=scene)
    result = evaluate(c, sch, via_drawio=via_drawio, cfg=profile("r3"))
    assert not result["verified"]
    assert any(i["code"] == "FloatingLabel" and i["cell"] == "jname55" for i in result["issue_details"])


def test_original_round2_writer_bytes_are_unchanged():
    # Captured from the unchanged writer before this codec fix, with all four orientations.
    sch = Schematic("netlabel_r2_frozen")
    for k, (fh, fv) in enumerate([(False, False), (True, False), (False, True), (True, True)]):
        sch.add(Inst(f"label{k}", _netlabel_symbol("node"), 100 + k * 100, 200,
                     flipH=fh, flipV=fv, label="node", role="netlabel", net="node"))
    sch.wires = [Wire("node", [(100, 210), (200, 210)])]
    assert to_drawio(sch, writer="r2").encode("utf-8") == (FIXTURES / "netlabel_r2_frozen.drawio").read_bytes()
