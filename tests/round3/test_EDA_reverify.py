"""WP-E (EDA): re-verification after edits, repairs, parameter-only ECO, CLI, and the minimal xschem edit round trip
(E4b-lite; ROUND3_DECISIONS amendment 8). The acceptance cases themselves live in test_I7_output_fidelity.py and
test_I7_identity_and_names.py; this file adds positive controls (a file that SHOULD verify does), the repair commands,
the contract on legacy (round-2, name-only) drawings, wrapped/compressed inputs and the .sch path.
Run (server): bash eda_t.sh -q tests/round3/test_EDA_reverify.py
"""
from __future__ import annotations

import base64
import os
import re
import shutil
import sys
import urllib.parse
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

pytest.importorskip("ortools")          # the drawings come from the rules pipeline (CP-SAT)

from n2s.config import profile  # noqa: E402
from n2s.drawio import read_drawio, to_drawio  # noqa: E402
from n2s.eco import NeedsRegeneration, update  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402
from n2s.pipeline import evaluate, generate  # noqa: E402
from n2s.reverify import DrawioDoc, adopt_visible, relabel, reverify  # noqa: E402

EXE = os.environ.get("N2S_XSCHEM") or shutil.which("xschem")

DIVIDER = """* divider driving a sized device
V1 vin 0 DC 1.8
R1 vin vout 1k
R2 vout 0 2k
R3 vin d 5k
M1 d vout 0 0 nch W=1u L=0.18u m=2
.end"""
OTA = """* 5T OTA (no attributes: AnalogGenie-like)
M1 out1 vinp tail 0 nmos
M2 vout vinn tail 0 nmos
M3 out1 out1 vdd vdd pmos
M4 vout out1 vdd vdd pmos
M5 tail vbn 0 0 nmos
.end"""


def _sch(c):
    cfg = profile("r3")
    sch, st, _ = generate(c, cfg=cfg, seed=0, time_limit=1)
    ev = evaluate(c, sch, st, cfg=cfg)
    assert ev["verified"], ev["issues"]
    return sch


def _codes(rep):
    return {i.code for i in rep.issues}


@pytest.fixture(scope="module")
def div():
    c = parse_netlist(DIVIDER, "div")
    return c, to_drawio(_sch(c))


@pytest.fixture(scope="module")
def eco_file(div):
    c, old = div
    c2 = parse_netlist(DIVIDER.replace("R2 vout 0 2k", "R2 vout 0 5k"), "div")
    new, rep = update(old, c2)
    return c, c2, old, new, rep


# ----------------------------------------------------------------------------------------------- verdicts
def test_unedited_attribute_free_drawing_verifies():
    """Positive control: the unedited model-only OTA passes the complete emitted-file contract."""
    c = parse_netlist(OTA, "ota")
    rep = reverify(to_drawio(_sch(c)), source=c)
    assert rep.verified, [(i.code, i.detail) for i in rep.issues]
    assert rep.lint["verify_path"] == "pipeline.evaluate:r3"
    assert not rep.diff.items


def test_name_only_drawing_of_a_valued_circuit_does_not_verify(div):
    """Contract (§2.4 A): values that the drawing does not show are not preserved; a round-2 name-only drawing of
    the divider is 'topology-exact' but never 'verified'."""
    c, _ = div
    legacy = profile("r2")
    sch, _, _ = generate(c, cfg=legacy, seed=0, time_limit=1)
    x = to_drawio(sch, cfg=legacy)
    rep = reverify(x, source=c)
    assert rep.verified is False and "AttrMismatch" in _codes(rep), [(i.code, i.detail) for i in rep.issues]
    assert rep.lint["policy"] == "topology"


def test_parameter_only_eco_patches_values_and_reverifies(eco_file):
    c, c2, old, new, rep = eco_file
    assert rep.verified, [(i.code, i.detail) for i in rep.issues]
    geo = lambda t: sorted((i.id, i.x, i.y, i.flipH, i.flipV) for i in read_drawio(t).insts.values())
    assert geo(new) == geo(old)
    assert reverify(new, source=c).verified is False
    r = reverify(new, source=c)
    assert any(i.code == "ParamChanged" and i.ref == "R2" for i in r.diff.items)
    labels = {cl.id: cl.lines() for cl in DrawioDoc(new).cells if cl.id and cl.id.startswith("dev_")}
    assert labels["dev_R2"] == ["R2", "5k"] and labels["dev_V1"] == ["V1", "DC", "1.8"] or labels["dev_V1"][0] == "V1"


def test_eco_refuses_structural_changes(div):
    c, old = div
    with pytest.raises(NeedsRegeneration, match="C9"):
        update(old, parse_netlist(DIVIDER.replace(".end", "C9 vout 0 1p\n.end"), "div"))
    with pytest.raises(NeedsRegeneration, match="connectivity|parameter-only"):
        update(old, parse_netlist(DIVIDER.replace("R3 vin d 5k", "R3 vout d 5k"), "div"))


def test_relabel_after_an_intended_edit_data_change(eco_file):
    c, c2, old, new, rep = eco_file
    doc = DrawioDoc(new)
    doc.by_id["dev_R2"].set_attr("n2s_p_value", "3k")          # Edit Data on R2 only (R3 is 5k as well)
    t = doc.to_text()
    c3 = parse_netlist(DIVIDER.replace("R2 vout 0 2k", "R2 vout 0 3k"), "div")
    r = reverify(t, source=c3)
    assert r.verified is False and "VisibleTextMismatch" in _codes(r)
    assert reverify(relabel(t), source=c3).verified


def test_adopt_visible_after_a_typed_label(eco_file):
    c, c2, old, new, rep = eco_file
    doc = DrawioDoc(new)
    doc.by_id["dev_R2"].set_label("R2<br>7k")
    t = doc.to_text()
    c7 = parse_netlist(DIVIDER.replace("R2 vout 0 2k", "R2 vout 0 7k"), "div")
    r = reverify(t, source=c7)
    assert r.verified is False and "VisibleTextMismatch" in _codes(r)
    t2, changes = adopt_visible(t, "dev_R2")
    assert changes == [("value", "5k", "7k")]
    assert reverify(t2, source=c7).verified


def test_deleted_wire_is_caught(eco_file):
    c, c2, old, new, rep = eco_file
    root = DrawioDoc(new)
    edges = [cl for cl in root.cells if cl.edge]
    r0 = root.pages[0].find("root")
    victim = next(e for e in edges if "n2snet=d;" in e.el.get("style", ""))
    r0.remove(victim.holder if victim.holder is not None else victim.el)
    r = reverify(root.to_text(), source=c2)
    assert r.verified is False and _codes(r) & {"UnattachedPin", "NoCorrespondence", "DanglingWireEnd"}


def test_free_text_near_a_wire_is_only_a_warning():
    c = parse_netlist(OTA, "ota")
    sch = _sch(c)
    w = sch.wires[0]
    (x, y) = w.pts[0]
    note = (f'<mxCell id="note1" value="tail" style="text;html=1;align=left;" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y - 20}" width="40" height="20" as="geometry"/></mxCell>')
    rep = reverify(to_drawio(sch).replace("</root>", note + "</root>"), source=c)
    assert rep.verified and "FreeTextNearWire" in _codes(rep)


def _wrap_and_compress(text):
    """Object-wrap every device cell (attributes on the wrapper, as WP-D writes them) and compress the diagram."""
    doc = DrawioDoc(text)
    import xml.etree.ElementTree as ET
    r = doc.pages[0].find("root")
    for cl in list(doc.cells):
        if cl.id and cl.id.startswith("dev_") and cl.holder is None:
            attrs = {k: v for k, v in cl.el.attrib.items() if k.startswith("n2s")}
            obj = ET.Element("object", {"id": cl.id, "label": cl.el.get("value", ""), **attrs})
            inner = ET.SubElement(obj, "mxCell", {k: v for k, v in cl.el.attrib.items()
                                                 if k not in ("id", "value") and not k.startswith("n2s")})
            for sub in list(cl.el):
                inner.append(sub)
            idx = list(r).index(cl.el)
            r.remove(cl.el)
            r.insert(idx, obj)
    model = ET.tostring(doc.pages[0], encoding="unicode")
    co = zlib.compressobj(9, zlib.DEFLATED, -15)
    payload = base64.b64encode(co.compress(urllib.parse.quote(model, safe="").encode()) + co.flush()).decode()
    return f'<mxfile host="n2s"><diagram name="p1">{payload}</diagram></mxfile>'


def test_wrapped_and_compressed_files_are_read(eco_file):
    c, c2, old, new, rep = eco_file
    t = _wrap_and_compress(new)
    assert "<object" not in t and "mxCell" not in t
    r = reverify(t, source=c2)
    assert r.verified, [(i.code, i.detail) for i in r.issues]
    assert reverify(t, source=c).verified is False


def test_edit_data_on_a_wrapped_cell_with_placeholders(div):
    """The I7 Edit-Data scenario on the WP-D cell format (emulated here: <object> wrapper, label following the stored
    value through a placeholder): the label stays consistent, the value differs from the source -> AttrMismatch."""
    import json
    import xml.etree.ElementTree as ET
    c, old = div
    with_attrs, rep0 = update(old, c)                    # same circuit: adds the stored layer and 'dl' labels
    assert rep0.verified
    doc = DrawioDoc(with_attrs)
    r = doc.pages[0].find("root")
    cl = doc.by_id["dev_R2"]
    attrs = {k: v for k, v in cl.attrs.items() if k.startswith("n2s")}
    obj = ET.Element("object", {"id": "dev_R2", "label": "%n2s_name%<br>%n2s_p_value%", "placeholders": "1", **attrs})
    inner = ET.SubElement(obj, "mxCell", {k: v for k, v in cl.el.attrib.items() if k not in ("id", "value") and not k.startswith("n2s")})
    for sub in list(cl.el):
        inner.append(sub)
    old_cell = cl.holder if cl.holder is not None else cl.el
    idx = list(r).index(old_cell)
    r.remove(old_cell)
    r.insert(idx, obj)
    obj.set("n2s_p_value", "5k")                          # Edit Data
    rep = reverify(ET.tostring(doc.root, encoding="unicode"), source=c)
    blob = json.dumps([i.__dict__ for i in rep.issues], default=str)
    assert rep.verified is False and "R2" in blob and "5k" in blob and "VisibleTextMismatch" not in _codes(rep), blob


def test_directives_box_is_compared_with_the_source_cards(eco_file):
    c, c2, old, new, rep = eco_file
    box = ('<object id="dirs" n2s_role="directives" label=".param rr=1k"><mxCell style="text;html=0;" vertex="1" '
           'parent="1"><mxGeometry x="0" y="400" width="120" height="20" as="geometry"/></mxCell></object>')
    r = reverify(new.replace("</root>", box + "</root>"), source=c2)
    assert r.verified is False and "CardMismatch" in _codes(r)
    empty = box.replace('label=".param rr=1k"', 'label=""')
    assert reverify(new.replace("</root>", empty + "</root>"), source=c2).verified


def test_extra_page_with_electrical_cells_is_an_error(eco_file):
    c, c2, old, new, rep = eco_file
    page2 = ('<diagram name="p2"><mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
             '<mxCell id="q1" value="Q1" style="shape=mxgraph.electrical.transistors.npn_transistor_1;" vertex="1" '
             'parent="1"><mxGeometry x="0" y="0" width="60" height="100" as="geometry"/></mxCell></root>'
             '</mxGraphModel></diagram>')
    r = reverify(new.replace("</mxfile>", page2 + "</mxfile>"), source=c2)
    assert r.verified is False and "ExtraPageWithElectricalCells" in _codes(r)


# ----------------------------------------------------------------------------------------------- CLI
def test_cli_exit_codes_and_renetlist(eco_file, tmp_path):
    from n2s import cli
    from n2s.eda.spice_out import read_spice
    c, c2, old, new, rep = eco_file
    f = tmp_path / "e.drawio"
    f.write_text(new, encoding="utf-8")
    src5 = tmp_path / "src5.sp"
    src5.write_text(DIVIDER.replace("R2 vout 0 2k", "R2 vout 0 5k"), encoding="utf-8")
    src2 = tmp_path / "src2.sp"
    src2.write_text(DIVIDER, encoding="utf-8")
    assert cli.main(["reverify", str(f), "--against", str(src5), "--json", str(tmp_path / "r.json")]) == 0
    assert '"verified": true' in (tmp_path / "r.json").read_text()
    assert cli.main(["reverify", str(f), "--against", str(src2)]) == 1
    bad = tmp_path / "bad.drawio"
    bad.write_text("<mxfile><diagram>not base64 !</diagram></mxfile>", encoding="utf-8")
    assert cli.main(["reverify", str(bad), "--against", str(src2)]) == 2
    out = tmp_path / "new.sp"
    assert cli.main(["renetlist", str(f), "-o", str(out), "--against", str(src2)]) == 0
    back = read_spice(out.read_text(), "div")
    assert {d.name: d.params.get("value") for d in back.devices if d.kind == "res"} == {"R1": "1k", "R2": "5k", "R3": "5k"}
    doc = DrawioDoc(new)
    doc.by_id["dev_R2"].set_label("R2<br>9k")
    f.write_text(doc.to_text(), encoding="utf-8")
    assert cli.main(["renetlist", str(f), "-o", str(out)]) == 1          # refuses VisibleTextMismatch
    assert cli.main(["adopt-visible", str(f), "dev_R2"]) == 0
    assert cli.main(["relabel", str(f)]) == 0
    src9 = tmp_path / "src9.sp"
    src9.write_text(DIVIDER.replace("R2 vout 0 2k", "R2 vout 0 9k"), encoding="utf-8")
    assert cli.main(["reverify", str(f), "--against", str(src9)]) == 0


# ----------------------------------------------------------------------------------------------- xschem (E4b-lite)
@pytest.mark.skipif(not EXE, reason="xschem not installed on this host")
def test_xschem_edit_round_trip(tmp_path):
    """E4b-lite: an xschem property edit (R2 value 2k -> 5k) and a deleted wire, as xschem would save them, are
    re-verified on the .sch with xschem's own netlister."""
    from n2s.eda.xschem import write_sch
    c = parse_netlist(DIVIDER, "div")
    sch = _sch(c)
    text = write_sch(sch, c)
    assert reverify(text, source=c).verified
    edited = text.replace("name=R2 value=2k", "name=R2 value=5k")
    assert edited != text
    c5 = parse_netlist(DIVIDER.replace("R2 vout 0 2k", "R2 vout 0 5k"), "div")
    r = reverify(edited, source=c)
    assert r.verified is False and "AttrMismatch" in _codes(r) and any(i.ref == "R2" for i in r.diff.items)
    assert reverify(edited, source=c5).verified
    lines = text.splitlines()
    wire = next(i for i, ln in enumerate(lines) if ln.startswith("N ") and "lab=d}" in ln)
    cut = "\n".join(lines[:wire] + lines[wire + 1:]) + "\n"
    r2 = reverify(cut, source=c)
    assert r2.verified is False, [(i.code, i.detail) for i in r2.issues]
    p = tmp_path / "div.sch"
    p.write_text(edited, encoding="utf-8")
    from n2s import cli
    deck = tmp_path / "div5.sp"
    deck.write_text(DIVIDER.replace("R2 vout 0 2k", "R2 vout 0 5k"), encoding="utf-8")
    assert cli.main(["reverify", str(p), "--against", str(deck)]) == 0
