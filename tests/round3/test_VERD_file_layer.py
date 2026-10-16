"""WP-D (VER-D) -- the draw.io file layer: object writer, reader, extraction (ROUND3_PLAN.md §2.3, §3.2 WP-D; I7 §4.5-4.6,
I1 §4.8/§4.10, I2 §3.2-3.3/§4.4, I6 §4.13, I5 §5.4.8).

These tests drive the writer directly with `writer='object'` (profile r3) on drawings of the round-2 realizer whose
device records are filled here the way realize fills them in profile r3 (WP-G), so the file layer is tested on its own.
The joint acceptance tests (tests/round3/ACCEPTANCE.md row WP-D) additionally need WP-G (attributes and texts in
realize), WP-B (graph.verify, display) and WP-K/WP-E (evaluate / reverify).

Run (server): PYTHONPATH=src python -m pytest -q -p no:cacheprovider tests/round3/test_VERD_file_layer.py
"""
from __future__ import annotations

import base64
import random
import re
import urllib.parse
import xml.etree.ElementTree as ET
import zlib

import pytest

from n2s import drawio as D
from n2s.config import profile
from n2s.display import display_plan, legend_lines, render_text
from n2s.drawio import provenance, read_drawio, to_drawio
from n2s.extract import extract, extract_drawn, wire_nets
from n2s.graph import equivalent
from n2s.netlist import parse_netlist
from n2s.pipeline import generate
from n2s.schematic import Container, HPort, Inst, Schematic, Wire
from n2s.symbols import LIB, Symbol

DIVIDER = """* divider driving a sized device
V1 vin 0 DC 1.8
R1 vin vout 1k
R2 vout 0 2k
R3 vin d 5k
M1 d vout 0 0 nch W=1u L=0.18u m=2
.end"""

OTA = """* five-transistor OTA with named internal nets
V1 VDD 0 1.8
Vb vbn 0 0.6
M1 n1 vinp tail 0 nch W=1u L=0.18u
M2 VOUT vinn tail 0 nch W=1u L=0.18u
M3 n1 n1 VDD VDD pch W=2u L=0.18u
M4 VOUT n1 VDD VDD pch W=2u L=0.18u
M5 tail vbn 0 0 nch W=2u L=0.36u
.end"""

FSTAGE = "* F stage\nVsense vdd x 0\nR1 vdd out 10k\nC1 x 0 1p\nF1 out 0 Vsense 2\n.end"


# ----------------------------------------------------------------------------------------------------- helpers
def attrs_of(d) -> dict:
    """The device record realize writes in profile r3 (WP-G device_attrs; plan §2.3)."""
    a = {"n2s_name": d.name, "n2s_kind": d.kind}
    if d.model:
        a["n2s_model"] = str(d.model)
    for k, v in d.params.items():
        if k not in ("ctrl", "inst"):
            a[f"n2s_p_{k}"] = str(v)
    if d.params.get("ctrl"):
        a["n2s_ref_ctrl"] = d.params["ctrl"]
    if d.kind in ("nmos", "pmos"):
        a["n2s_bulk"] = d.pins["b"]
    return a


def r3ify(sch, c, directives=()):
    """Profile-r3 content on a round-2 drawing: device records, 'distinguish + legend' text, legend and directives
    cells below the drawing, provenance header."""
    plan = display_plan(c, "dl")
    for inst in sch.insts.values():
        if inst.role == "device":
            d = c.device(inst.dev)
            inst.label = "\n".join(render_text(d, c, "dl", plan))
            inst.attrs = attrs_of(d)
    x0, y0, x1, y1 = sch.bounds()
    y = int(y1) + 40
    for role, lines in (("legend", legend_lines(c, plan)), ("directives", list(directives))):
        if lines:
            w, h = 12 + 7 * max(len(s) for s in lines), 16 * len(lines) + 8
            sch.add(Inst(id=role, sym=Symbol(f"text_{role}", w, h, {}, []), x=int(x0), y=y, label="\n".join(lines),
                         role=role))
            y += h + 10
    sch.header = provenance(c)
    return sch


@pytest.fixture(scope="module")
def divider():
    c = parse_netlist(DIVIDER, "div")
    sch, _, _ = generate(c, time_limit=2.0, cfg=profile("r2"))
    assert equivalent(c, extract(read_drawio(to_drawio(sch, writer="r2")), naming="r2")[0], "strict")
    return c, sch


@pytest.fixture(scope="module")
def divider_r3(divider):
    c, sch0 = divider
    # The integrated graph verifier compares circuit cards, so the reference must contain the cards that this
    # fixture deliberately puts in the drawing's directives box.
    c2 = parse_netlist(DIVIDER.replace(".end", ".param rb=20k\n.tran 1n 100n\n.end"), "div")
    sch, _, _ = generate(c2, time_limit=2.0, cfg=profile("r2"))
    r3ify(sch, c2, directives=[".param rb=20k", ".tran 1n 100n"])
    return c2, sch, to_drawio(sch, writer="object")


def _root(xml):
    return ET.fromstring(xml)


def _idx(xml):
    return D.cell_index(_root(xml))


# ============================================================================================ A. writer selection
def test_writer_follows_the_configuration(divider, monkeypatch):
    from n2s.config import profile
    c, sch = divider
    r2 = to_drawio(sch, writer="r2")
    monkeypatch.delenv("N2S_PROFILE", raising=False)
    assert to_drawio(sch) == r2, "profile r2 must keep the round-2 writer"
    assert to_drawio(sch, cfg=profile("r2")) == r2
    assert "<object" not in r2 and "n2snet=" in r2
    obj = to_drawio(sch, cfg=profile("r3"))
    assert obj == to_drawio(sch, writer="object") and '<object id="0"' in obj
    monkeypatch.setenv("N2S_PROFILE", "r3")
    assert to_drawio(sch) == obj, "legacy unstamped drawings follow the environment"
    from copy import deepcopy
    stamped = deepcopy(sch)
    stamped.meta["writer"] = "object"
    monkeypatch.setenv("N2S_PROFILE", "r2")
    assert to_drawio(stamped) == obj, "an explicit saved writer overrides ambient defaults"
    with pytest.raises(ValueError):
        to_drawio(sch, writer="nope")


def test_round2_writer_ignores_round3_fields(divider):
    """realize (WP-G) fills Inst.attrs in every profile; the r2 writer must not see them."""
    c, sch = divider
    before = to_drawio(sch, writer="r2")
    keep = {i: dict(x.attrs) for i, x in sch.insts.items()}
    for inst in sch.insts.values():
        if inst.role == "device":
            inst.attrs = attrs_of(c.device(inst.dev))
    sch.header = provenance(c)
    try:
        assert to_drawio(sch, writer="r2") == before
    finally:
        for i, a in keep.items():
            sch.insts[i].attrs = a
        sch.header = {}


# ============================================================================================ B. object model
def test_object_cells_carry_the_record_and_the_provenance(divider_r3):
    c, sch, xml = divider_r3
    idx = _idx(xml)
    h0, c0 = idx["0"]
    assert h0.tag == "object" and h0.get("n2s_version") == "3" and h0.get("n2s_role") == "header"
    assert h0.get("n2s_circuit") == "div" and h0.get("n2s_ir") == "str"
    h, m = idx["dev_R2"]
    assert h.tag == "object" and h.get("n2s_role") == "device" and "n2s=device" in m.get("style")
    assert h.get("n2s_name") == "R2" and h.get("n2s_p_value") == "2k" and h.get("placeholders") == "1"
    assert D.label_of(h, m).split("\n") == ["R2", "2k"]
    hm, mm = idx["dev_M1"]
    assert hm.get("n2s_model") == "nch" and hm.get("n2s_p_w") == "1u" and hm.get("n2s_bulk") == "0"
    wires = [(h, m) for h, m in idx.values() if m.get("edge") == "1"]
    assert wires and all(h is m and re.fullmatch(r"w\d+", m.get("id")) and "n2s=wire;n2snet=" in m.get("style")
                         for h, m in wires), "wires stay bare edges (id w<k>) with the naming-only net in the style"
    legend = [h for h, m in idx.values() if h.get("n2s_role") == "legend"]
    assert legend and legend[0].get("n2s_line_1", "").startswith("nch (nmos):")
    dirs = [h for h, m in idx.values() if h.get("n2s_role") == "directives"]
    assert dirs and dirs[0].get("n2s_card_1") == ".param rb=20k" and dirs[0].get("n2s_card_2") == ".tran 1n 100n"
    for h, m in idx.values():
        if h.get("n2s_role") in ("netlabel", "port", "gnd", "vdd"):
            assert "html=0" in m.get("style"), "name cells are written html=0 (I2 §3.3)"


def test_object_file_reads_back_the_same_drawing(divider_r3):
    c, sch, xml = divider_r3
    s = read_drawio(xml, name="div")
    assert s.meta["mode"] == "n2s" and s.header["n2s_version"] == "3" and s.header["n2s_circuit"] == "div"
    assert set(s.insts) == set(sch.insts)
    for iid, a in sch.insts.items():
        b = s.insts[iid]
        assert (b.role, b.sym.name, b.lines()) == (a.role, a.sym.name, a.lines()), iid
        assert (float(b.x), float(b.y), b.flipH, b.flipV) == (float(a.x), float(a.y), a.flipH, a.flipV), iid
        assert {k: str(v) for k, v in a.attrs.items()} == {k: v for k, v in b.attrs.items() if k in a.attrs}, iid
    assert [w.net for w in s.wires] == [w.net for w in sch.wires]
    assert [[tuple(map(float, p)) for p in w.pts] for w in s.wires] == \
        [[tuple(map(float, p)) for p in w.pts] for w in sch.wires]
    assert set(s.dots) == set(sch.dots)
    assert not [i for i in s.meta["issues"] if i.severity == "error"], s.meta["issues"]
    assert "scene" in s.meta and any(t.role == "legend" for t in s.meta["scene"].texts)
    # write -> read -> write is a fixed point
    assert to_drawio(s, writer="object", page_name="div") == to_drawio(read_drawio(to_drawio(s, writer="object",
                                                                                             page_name="div")),
                                                                         writer="object", page_name="div")


def test_renetlist_keeps_names_models_values_and_cards(divider_r3):
    c, sch, xml = divider_r3
    ext, st = extract(read_drawio(xml, name="div"))
    assert ext.meta["naming"] == "r3" and st == {"dangling_ends": 0, "unattached_pins": 0}
    assert equivalent(c, ext, "strict")
    assert set(ext.nets()) == set(c.nets()), "every source net name comes back, case kept"
    sig = lambda d: (d.kind, d.model, {k: v for k, v in d.params.items() if k != "inst"})  # noqa: E731
    assert {d.name: sig(d) for d in c.devices} == {d.name: sig(d) for d in ext.devices}
    m1 = next(d for d in ext.devices if d.name == "M1")
    assert m1.kind_source == "drawing" and m1.params_raw == {"w": "1u", "l": "0.18u", "m": "2"}
    assert ext.params == {"rb": "20k"} and ext.directives == [".tran 1n 100n"]
    assert ext.meta["visible_text"]["R2"] == ["R2", "2k"] and ext.meta["cells"]["R2"] == "dev_R2"
    assert not [i for i in ext.meta["issues"] if i.severity == "error"], ext.meta["issues"]


def test_typed_ir_from_the_provenance(divider_r3):
    """n2s_ir='canon' -> Canon values evaluated in the header scope (.param of the directives box)."""
    from n2s.semantics import Canon
    c, sch, xml = divider_r3
    root = _root(xml)
    idx = D.cell_index(root)
    idx["0"][0].set("n2s_ir", "canon")
    idx["0"][0].set("n2s_dialect", "ngspice")
    idx["dev_R2"][0].set("n2s_p_value", "{rb}")
    ext, _ = extract(read_drawio(ET.tostring(root, encoding="unicode")))
    r2 = next(d for d in ext.devices if d.name == "R2")
    assert isinstance(r2.params["value"], Canon) and r2.params["value"] == Canon("num", "20k", 20000)
    assert r2.params_raw["value"] == "{rb}" and r2.dialect == "ngspice" and ext.dialect == "ngspice"
    m1 = next(d for d in ext.devices if d.name == "M1")
    assert isinstance(m1.model, Canon) and m1.model.text == "nch"
    assert ext.params["rb"] == Canon("num", "20k", 20000)


# ============================================================================================ C. edits a designer makes
def test_edit_data_value_change_is_carried_and_the_cache_is_checked(divider_r3):
    c, sch, xml = divider_r3
    root = _root(xml)
    h, m = D.cell_index(root)["dev_R2"]
    h.set("n2s_p_value", "5k")
    h.set("n2s_v_value", "2k")
    ext, _ = extract(read_drawio(ET.tostring(root, encoding="unicode")))
    assert next(d for d in ext.devices if d.name == "R2").params["value"] == "5k"
    codes = {i.code: i for i in ext.meta["issues"]}
    assert "StaleValue" in codes and "R2" in codes["StaleValue"].ref
    h.set("n2s_v_value", "5000")
    ext, _ = extract(read_drawio(ET.tostring(root, encoding="unicode")))
    assert "StaleValue" not in {i.code for i in ext.meta["issues"]}, "a semantically equal cache is not stale"


def test_edit_data_changes_show_through_placeholders(divider_r3):
    """Device labels use draw.io placeholders where a shown token equals a stored field: an Edit-Data change of the
    name or the value is what the picture shows (S == D holds), so the change is caught against the source, not as
    stale text."""
    c, sch, xml = divider_r3
    root = _root(xml)
    h, m = D.cell_index(root)["dev_R2"]
    assert h.get("label") == "%n2s_name%<br>%n2s_p_value%" and h.get("placeholders") == "1"
    hm, _ = D.cell_index(root)["dev_M1"]
    assert hm.get("label").startswith("%n2s_name%")
    h.set("n2s_p_value", "5k")
    h.set("n2s_name", "R7")
    s = read_drawio(ET.tostring(root, encoding="unicode"))
    assert s.insts["dev_R2"].lines() == ["R7", "5k"] and s.insts["dev_R2"].dev == "R7"
    ext, _ = extract(s)
    r7 = next(d for d in ext.devices if d.name == "R7")
    assert r7.params["value"] == "5k" and not any(i.code == "HiddenVisibleMismatch" for i in ext.meta["issues"])


def test_unparseable_edit_data_value_is_reported_not_a_crash(divider_r3):
    c, sch, xml = divider_r3
    root = _root(xml)
    idx = D.cell_index(root)
    idx["0"][0].set("n2s_ir", "canon")
    idx["dev_R2"][0].set("n2s_p_value", "4k7")
    ext, _ = extract(read_drawio(ET.tostring(root, encoding="unicode")))
    assert any(i.code == "ParamUnparseable" and "R2" in (i.ref or "") for i in ext.meta["issues"])


def test_edit_data_wrap_and_html_rewrite_are_benign(divider_r3):
    """draw.io's Edit-Data wrapping (UserObject) and an in-place HTML rewrite (<div>, &nbsp;) change no line."""
    c, sch, xml = divider_r3
    root = _root(xml)
    rt = root.find(".//root")
    for i, el in enumerate(list(rt)):
        if el.tag == "object" and el.get("n2s_role") == "device":
            el.tag = "UserObject"
            lines = D.label_of(el, el.find("mxCell")).split("\n")
            el.set("label", "".join(f"<div>{ln.replace(' ', '&nbsp;')}</div>" for ln in lines))
    s = read_drawio(ET.tostring(root, encoding="unicode"))
    a = read_drawio(xml)
    assert {k: v.lines() for k, v in s.insts.items()} == {k: v.lines() for k, v in a.insts.items()}
    assert {k: v.attrs for k, v in s.insts.items()} == {k: v.attrs for k, v in a.insts.items()}


def test_nested_wrappers_are_read_with_the_outer_id(divider_r3):
    """An <object> wrapped again (what a round-2-era edit script does to a round-3 file): outer id, inner label and
    data."""
    c, sch, xml = divider_r3
    root = _root(xml)
    rt = root.find(".//root")
    for i, x in enumerate(list(rt)):
        if x.get("id") == "dev_R2":
            obj = ET.Element("object", {"id": "dev_R2", "label": "", "note": "designer property"})
            x.attrib.pop("id")
            rt.remove(x)
            obj.append(x)
            rt.insert(i, obj)
    s = read_drawio(ET.tostring(root, encoding="unicode"))
    r2 = s.insts["dev_R2"]
    assert r2.dev == "R2" and r2.lines() == ["R2", "2k"] and r2.attrs["n2s_p_value"] == "2k"


def test_hidden_name_disagreeing_with_visible_text_is_reported(divider_r3):
    c, sch, xml = divider_r3
    root = _root(xml)
    idx = D.cell_index(root)
    port = next(h for h, m in idx.values() if h.get("n2s_role") == "port")
    port.set("n2s_net", "somewhere_else")
    D.set_label(*idx["dev_R1"], "R1<br>1k")              # an in-place edit: literal text, placeholders dropped
    idx["dev_R1"][0].set("n2s_name", "R9")
    s = read_drawio(ET.tostring(root, encoding="unicode"))
    hv = [i for i in s.meta["issues"] if i.code == "HiddenVisibleMismatch"]
    assert {i.ref for i in hv} >= {"somewhere_else", "R9"}, hv
    ext, _ = extract(s)
    assert "R1" in {d.name for d in ext.devices}, "identity is the VISIBLE name; n2s_name is cross-checked only"


def test_wire_net_attribute_is_naming_only(divider_r3):
    """n2s_net never connects: two wires of different nets that carry the same hidden name stay apart (NetNameSplit),
    and a hidden name on a labelled net that disagrees is a mismatch, not a rename."""
    c, sch, xml = divider_r3
    root = _root(xml)
    idx = D.cell_index(root)
    d_wires = [m for h, m in idx.values() if m.get("edge") == "1" and "n2snet=d;" in m.get("style")]
    assert d_wires
    for m in d_wires:
        m.set("style", m.get("style").replace("n2snet=d;", "n2snet=vout;"))
    w0 = next(m for h, m in idx.values() if m.get("edge") == "1" and "n2snet=vout;" in m.get("style"))
    rt = root.find(".//root")
    obj = ET.Element("object", {"id": w0.get("id"), "label": "", "n2s_net": "vout"})   # draw.io Edit Data on an edge
    w0.attrib.pop("id")
    i = list(rt).index(w0)
    rt.remove(w0)
    obj.append(w0)
    rt.insert(i, obj)
    ext, _ = extract(read_drawio(ET.tostring(root, encoding="unicode")))
    assert equivalent(c, ext, "strict"), "a hidden net name changed the connectivity"
    codes = {i.code for i in ext.meta["issues"]}
    assert "NetNameSplit" in codes or "HiddenVisibleMismatch" in codes, codes
    assert "vout" in ext.nets() and len([n for n in ext.nets() if n.lower() == "vout"]) == 1


def test_compressed_object_file_is_read(divider_r3):
    c, sch, xml = divider_r3
    inner = re.search(r'<diagram name="[^"]*">(.*)</diagram>', xml, re.S).group(1)
    co = zlib.compressobj(9, zlib.DEFLATED, -15)
    payload = base64.b64encode(co.compress(urllib.parse.quote(inner, safe="").encode()) + co.flush()).decode()
    s = read_drawio(xml.replace(inner, payload))
    assert s.header["n2s_version"] == "3" and set(s.insts) == set(sch.insts)
    ext, _ = extract(s)
    assert equivalent(c, ext, "strict") and set(ext.nets()) == set(c.nets())


def test_extra_page_with_electrical_cells_is_flagged(divider_r3):
    c, sch, xml = divider_r3
    inner = re.search(r'(<diagram name="[^"]*">.*</diagram>)', xml, re.S).group(1)
    s = read_drawio(xml.replace("</mxfile>", inner.replace('name="div"', 'name="copy"') + "</mxfile>"))
    assert s.meta["pages"] == 2
    assert any(i.code == "ExtraPageWithElectricalCells" for i in s.meta["issues"])
    assert set(s.insts) == set(sch.insts), "page 1 is the drawing"


def test_hidden_layer_and_visibility_chain_are_recorded(divider_r3):
    c, sch, xml = divider_r3
    root = _root(xml)
    rt = root.find(".//root")
    lay = ET.Element("mxCell", {"id": "L2", "parent": "0", "visible": "0", "value": "hidden layer"})
    rt.insert(2, lay)
    D.cell_index(root)["dev_R1"][1].set("parent", "L2")
    idx = D.cell_index(root)
    assert not D.effective_visibility("dev_R1", idx) and D.effective_visibility("dev_R2", idx)
    s = read_drawio(ET.tostring(root, encoding="unicode"))
    assert "dev_R1" in s.meta["hidden_cells"] and "dev_R1" in s.insts


def test_dtd_and_entities_are_refused():
    evil = ('<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaaaaaaaa">]><mxfile><diagram name="p"><mxGraphModel>'
            '<root><mxCell id="0"/><mxCell id="1" parent="0"/><mxCell id="t" value="&a;" style="text;" vertex="1" '
            'parent="1"><mxGeometry x="0" y="0" width="10" height="10" as="geometry"/></mxCell></root></mxGraphModel>'
            '</diagram></mxfile>')
    with pytest.raises(Exception) as e:
        read_drawio(evil)
    assert "Entit" in type(e.value).__name__ or "DTD" in type(e.value).__name__ or "forbidden" in str(e.value).lower()


def test_attribute_names_are_escaped_reversibly():
    for k in ("n2s_p_w", "n2s_p_x.y", "n2s_p_a$b", "n2s_p_v(1)", "n2s_p_ü"):
        nm = D.attr_name(k)
        assert re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]*", nm) and D.attr_key(nm) == k


# ============================================================================================ D. free text
def _text_cell(cid, text, x, y, style="text;html=1;align=left;"):
    return (f'<mxCell id="{cid}" value="{text}" style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y - 20}" width="80" height="20" as="geometry"/></mxCell>')


def test_free_text_is_an_annotation_in_object_files(divider_r3):
    c, sch, xml = divider_r3
    w = next(w for w in sch.wires if w.net == "vin")
    x, y = w.pts[0]
    s = read_drawio(xml.replace("</root>", _text_cell("note", "vout", x, y) + _text_cell("n2", "W=2u L=180n", x, y)
                                + "</root>"))
    assert "note" not in s.insts and "vout" in s.meta["annotations"] and "W=2u L=180n" in s.meta["annotations"]
    codes = [i.code for i in s.meta["issues"]]
    assert codes.count("UntypedText") == 2 and "FreeTextNearWire" in codes
    assert any(a["text"] == "vout" for a in s.meta["ambiguous_annotations"])
    ext, _ = extract(s)
    assert equivalent(c, ext, "strict") and "vin" in ext.nets()


def test_foreign_files_type_text_by_the_published_rule():
    """No n2s marking: a single-token text whose anchor touches a wire end is a net label (I2 §3.2), counted in
    typed_by_rule; a note elsewhere is an annotation."""
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>',
             '<mxCell id="r1" value="R1" style="shape=mxgraph.electrical.resistors.resistor_1;" vertex="1" parent="1">'
             '<mxGeometry x="100" y="100" width="60" height="20" as="geometry"/></mxCell>',
             '<mxCell id="e1" edge="1" parent="1" style="endArrow=none;"><mxGeometry relative="1" as="geometry">'
             '<mxPoint x="160" y="110" as="sourcePoint"/><mxPoint x="220" y="110" as="targetPoint"/></mxGeometry></mxCell>',
             '<mxCell id="t1" value="out" style="text;" vertex="1" parent="1"><mxGeometry x="220" y="90" width="30" '
             'height="20" as="geometry"/></mxCell>',
             '<mxCell id="t2" value="gain stage" style="text;" vertex="1" parent="1"><mxGeometry x="300" y="300" '
             'width="60" height="20" as="geometry"/></mxCell>']
    xml = '<mxfile><diagram name="p"><mxGraphModel><root>' + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>"
    s = read_drawio(xml)
    assert s.meta["mode"] == "foreign" and s.meta["typed_by_rule"] == 1
    assert s.insts["t1"].role == "netlabel" and "t2" not in s.insts and "gain stage" in s.meta["annotations"]
    leg = read_drawio(xml, mode="legacy")
    assert leg.insts["t2"].role == "netlabel", "legacy mode keeps the round-2 heuristic (on request only)"


# ============================================================================================ E. containers
def _container_sch():
    c = parse_netlist(DIVIDER, "div")
    sch, _, _ = generate(c, time_limit=2.0, cfg=profile("r2"))
    r3ify(sch, c)
    devs = [i for i in sch.insts.values() if i.role == "device" and i.dev in ("R1", "R2")]
    xs = [v for i in devs for v in (i.x, i.x + i.sym.w)]
    ys = [v for i in devs for v in (i.y, i.y + i.sym.h)]
    cont = Container(id="blk_1", label="bias stage", role="bias", block="b1", x=min(xs) - 20, y=min(ys) - 40,
                     w=max(xs) - min(xs) + 40, h=max(ys) - min(ys) + 60, members=[i.id for i in devs])
    sch.containers[cont.id] = cont
    sch.hports["hp1"] = HPort(id="hp1", container=cont.id, net="vout", x=cont.x, y=cont.y + 10)
    return c, sch


def test_containers_are_written_parent_relative_and_read_back_absolute():
    c, sch = _container_sch()
    xml = to_drawio(sch, writer="object")
    idx = _idx(xml)
    h, m = idx["blk_1"]
    assert "container=1" in m.get("style") and "collapsible=0" in m.get("style") and m.get("collapsed") is None
    assert h.get("n2s_role") == "container" and h.get("n2s_block") == "b1" and h.get("n2s_block_role") == "bias"
    ct = sch.containers["blk_1"]
    for iid in ct.members:
        hm, mm = idx[iid]
        g = mm.find("mxGeometry")
        assert mm.get("parent") == "blk_1"
        assert (float(g.get("x")), float(g.get("y"))) == (sch.insts[iid].x - ct.x, sch.insts[iid].y - ct.y)
    hp_h, hp_m = idx["hp1"]
    assert hp_m.get("parent") == "blk_1" and hp_h.get("n2s_net") == "vout" and "n2s=hport" in hp_m.get("style")
    s = read_drawio(xml)
    rc = s.containers["blk_1"]
    assert (rc.x, rc.y, rc.w, rc.h, rc.label, rc.role, rc.block) == (ct.x, ct.y, ct.w, ct.h, "bias stage", "bias", "b1")
    assert sorted(rc.members) == sorted(ct.members)
    assert (s.hports["hp1"].container, s.hports["hp1"].net, s.hports["hp1"].x, s.hports["hp1"].y) == \
        ("blk_1", "vout", ct.x, ct.y + 10)
    for iid in ct.members:
        assert (s.insts[iid].x, s.insts[iid].y) == (sch.insts[iid].x, sch.insts[iid].y)
    ext, _ = extract(s)
    assert equivalent(c, ext, "strict")


def test_edges_inside_a_container_are_parent_relative():
    c, sch = _container_sch()
    ct = sch.containers["blk_1"]
    inner = [k for k, w in enumerate(sch.wires) if all(ct.x <= x <= ct.x + ct.w and ct.y <= y <= ct.y + ct.h
                                                      for x, y in w.pts)]
    xml = to_drawio(sch, writer="object")
    idx = _idx(xml)
    for k in inner:
        assert idx[f"w{k}"][1].get("parent") == "blk_1"
    s = read_drawio(xml)
    assert [[tuple(map(float, p)) for p in w.pts] for w in s.wires] == \
        [[tuple(map(float, p)) for p in w.pts] for w in sch.wires]


def test_edge_ending_on_a_container_is_rejected_and_collapse_is_recorded():
    c, sch = _container_sch()
    root = _root(to_drawio(sch, writer="object"))
    idx = D.cell_index(root)
    idx["blk_1"][1].set("collapsed", "1")
    s = read_drawio(ET.tostring(root, encoding="unicode"))
    assert s.containers["blk_1"].collapsed and s.meta["collapsed"] == ["blk_1"]
    edge = next(m for h, m in idx.values() if m.get("edge") == "1")
    edge.set("target", "blk_1")
    with pytest.raises(ValueError, match="container"):
        read_drawio(ET.tostring(root, encoding="unicode"))


def test_hport_is_a_junction_not_a_name_union():
    """Two wires meeting at an hport connect; an hport name never merges nets by name (level 1 is name-free there)."""
    sch = Schematic(name="h")
    r = LIB["res_h"]
    sch.add(Inst(id="dev_R1", sym=r, x=0, y=0, label="R1", role="device", dev="R1"))
    sch.add(Inst(id="dev_R2", sym=r, x=200, y=0, label="R2", role="device", dev="R2"))
    sch.add(Inst(id="dev_R3", sym=r, x=200, y=100, label="R3", role="device", dev="R3"))
    sch.containers["blk"] = Container(id="blk", x=100, y=-50, w=200, h=200, members=["dev_R2", "dev_R3"])
    sch.hports["hpa"] = HPort(id="hpa", container="blk", net="a", x=100, y=10)
    sch.hports["hpb"] = HPort(id="hpb", container="blk", net="a", x=100, y=110)
    sch.wires += [Wire("a", [(60, 10), (100, 10)]), Wire("a", [(100, 10), (200, 10)]),
                  Wire("b", [(100, 110), (200, 110)])]
    dc = extract_drawn(read_drawio(to_drawio(sch, writer="object")))
    r1, r2, r3 = (next(d for d in dc.devices if d.name == n) for n in ("R1", "R2", "R3"))
    assert r1.pins["n"] == r2.pins["p"], "the hport joins the two wire pieces"
    assert r3.pins["p"] != r1.pins["n"], "the same hport name does not merge another net"


# ============================================================================================ F. extraction rules
def _rails_sch(textless_vdd=True, two_low=False, alias=None):
    sch = Schematic(name="m")
    sch.add(Inst(id="dev_M1", sym=LIB["nmos3"], x=100, y=100, label="M1", role="device", dev="M1"))
    sch.add(Inst(id="dev_M2", sym=LIB["pmos3"], x=100, y=0, label="M2", role="device", dev="M2"))
    g = sch.add(Inst(id="g1", sym=LIB["gnd"], x=130, y=200, role="gnd", label=""))
    v = sch.add(Inst(id="v1", sym=LIB["vdd"], x=130, y=-40, role="vdd", label="" if textless_vdd else "VDD"))
    sch.wires.append(Wire("0", [sch.insts["dev_M1"].pin_xy("s"), g.pin_xy("t")]))
    sch.wires.append(Wire("vdd", [sch.insts["dev_M2"].pin_xy("s"), v.pin_xy("t")]))
    sch.wires.append(Wire("o", [sch.insts["dev_M1"].pin_xy("d"), sch.insts["dev_M2"].pin_xy("d")]))
    if two_low:
        sch.add(Inst(id="g2", sym=LIB["gnd"], x=300, y=200, role="gnd", label="VSS"))
    if alias:
        sch.add(Inst(id="alias1", sym=Symbol("text_alias", 100, 20, {}, []), x=0, y=300, role="alias", label=alias))
    sch.header = {"n2s_version": "3"}
    return sch


def test_textless_glyphs_and_the_implied_bulk_rule():
    dc = extract_drawn(_rails_sch(textless_vdd=True))
    m1, m2 = (next(d for d in dc.devices if d.name == n) for n in ("M1", "M2"))
    assert m1.pins["s"] == "0" and m1.pins["b"] == "0" and m1.implied_bulk, "text-less ground = node 0 (railspec)"
    assert "b" not in m2.pins, "a text-less supply glyph names nothing: the PMOS bulk stays unresolved"
    assert any(i.code == "ImpliedBulkUnresolved" and i.ref == "M2" for i in dc.issues)
    assert dc.nets[m2.pins["s"]].textless_supply and dc.nets[m2.pins["s"]].id == "vdd", "named from n2s_net only"
    dc = extract_drawn(_rails_sch(textless_vdd=False))
    assert next(d for d in dc.devices if d.name == "M2").pins["b"] == "vdd", "the source (n2s_net) spelling of VDD"
    dc = extract_drawn(_rails_sch(textless_vdd=True, alias="supply = AVDD"))
    assert next(d for d in dc.devices if d.name == "M2").pins["b"] == "AVDD", "alias cell names the text-less glyph"
    dc = extract_drawn(_rails_sch(textless_vdd=False, two_low=True))
    assert "b" not in next(d for d in dc.devices if d.name == "M1").pins, "two low rails: ambiguous, never guessed"


def test_textless_ground_with_a_hidden_global_ground_needs_the_alias_cell():
    sch = _rails_sch(textless_vdd=False)
    sch.insts["g1"].attrs = {"n2s_net": "VSS"}
    dc = extract_drawn(sch)
    assert any(i.code == "HiddenVisibleMismatch" and i.cell == "g1" for i in dc.issues), "a text-less glyph is node 0"
    sch = _rails_sch(textless_vdd=False, alias="ground = VSS")
    sch.insts["g1"].attrs = {"n2s_net": "VSS"}
    dc = extract_drawn(sch)
    assert not any(i.cell == "g1" for i in dc.issues)
    assert next(d for d in dc.devices if d.name == "M1").pins["s"] == "VSS"


def test_subcircuit_box_keeps_its_cell_name():
    from n2s.symbols import subckt_symbol
    sch = Schematic(name="x")
    sym = subckt_symbol("ota", 3)
    sch.add(Inst(id="dev_X1", sym=sym, x=0, y=0, label="X1", role="device", dev="X1"))
    for k, (role, (px, py)) in enumerate(sym.pins.items()):
        lab = Symbol("netlabel", 20, 10, {"t": (0, 10)}, [])
        sch.add(Inst(id=f"l{k}", sym=lab, x=px, y=py - 10, role="netlabel", label=f"n{k}", net=f"n{k}"))
    ext, _ = extract(sch, naming="r3")
    assert [(d.name, d.kind, d.model) for d in ext.devices] == [("X1", "subckt", "ota")]
    assert ext.devices[0].pins == {"p0": "n0", "p1": "n1", "p2": "n2"}


def test_round2_extractor_still_invents_what_round2_invented():
    c, st = extract(_rails_sch(textless_vdd=True), naming="r2")
    m2 = next(d for d in c.devices if d.name == "M2")
    assert m2.pins["b"] == "vdd" and m2.pins["s"] == "vdd"


def test_label_conflict_and_net_name_conflict():
    sch = _rails_sch(textless_vdd=False)
    m1 = sch.insts["dev_M1"]
    p = m1.pin_xy("d")
    sch.add(Inst(id="lab1", sym=Symbol("netlabel", 30, 10, {"t": (0, 10)}, []), x=p[0], y=p[1] - 10, role="netlabel",
                 label="out1", net="out1"))
    sch.add(Inst(id="lab2", sym=Symbol("netlabel", 30, 10, {"t": (0, 10)}, []), x=p[0], y=p[1] - 10, role="netlabel",
                 label="OUT2", net="OUT2"))
    sch.wires[2].net = "o"
    sch.wires.append(Wire("p", [p, (p[0] + 1, p[1])]))
    dc = extract_drawn(sch)
    codes = [i.code for i in dc.issues]
    assert "LabelConflict" in codes and "NetNameConflict" in codes
    assert dc.stats.get("label_conflicts") == 1


def test_case_is_kept_and_folded_per_dialect():
    sch = _rails_sch(textless_vdd=False)
    sch.insts["v1"].label = "Vdd"
    sch.wires[1].net = ""
    dc = extract_drawn(sch)
    assert next(d for d in dc.devices if d.name == "M2").pins["s"] == "Vdd", "visible spelling kept (no lower-casing)"
    sch.wires[1].net = "VDD"
    dc = extract_drawn(sch)
    assert next(d for d in dc.devices if d.name == "M2").pins["s"] == "VDD", "same name: the source spelling"
    assert not any(i.code == "HiddenVisibleMismatch" for i in dc.issues)
    sch.header = {"n2s_version": "3", "n2s_dialect": "spectre"}
    dc = extract_drawn(sch)
    assert next(d for d in dc.devices if d.name == "M2").pins["s"] == "Vdd"
    assert any(i.code == "HiddenVisibleMismatch" for i in dc.issues), "Spectre names are case-sensitive"


def test_duplicate_instance_and_kind_symbol_mismatch():
    sch = _rails_sch(textless_vdd=False)
    sch.insts["dev_M2"].label = "M1"
    sch.insts["dev_M2"].attrs = {"n2s_kind": "nmos", "n2s_name": "M1"}
    dc = extract_drawn(sch)
    codes = [i.code for i in dc.issues]
    assert "DuplicateInstance" in codes and "KindSymbolMismatch" in codes
    ext, _ = extract(sch, naming="r3")
    assert len(ext.devices) == 2 and len({d.name for d in ext.devices}) == 2


def test_wire_nets_maps_every_wire_to_its_net(divider_r3):
    c, sch, xml = divider_r3
    s = read_drawio(xml)
    wn = wire_nets(s)
    assert set(wn) == set(range(len(s.wires)))
    for k, w in enumerate(s.wires):
        assert wn[k][0] == w.net, (k, w.net, wn[k])
        assert wn[k][1] == (w.net in ("0",)), (k, w.net, wn[k])


# ============================================================================================ G. spatial index
def _brute_r2(sch):
    """The round-2 extractor verbatim (extract.py at HEAD before WP-D), for the equivalence check of the index."""
    from n2s.extract import SYM_KIND, UF, _near, _on_segment
    from n2s.netlist import PIN_ROLES, Circuit, Device, is_ground_by_name, is_supply_by_name
    uf = UF()
    pins = []
    rail_keys = {"gnd": [], "vdd": []}
    for inst in sch.insts.values():
        if inst.role in ("gnd", "vdd"):
            rail_keys[inst.role].append(("pin", inst.id, "t"))
        for role in inst.sym.pins:
            pins.append((("pin", inst.id, role), inst.pin_xy(role)))
            uf.find(("pin", inst.id, role))
        if inst.role in ("netlabel", "port") and inst.label:
            uf.union(("pin", inst.id, "t"), ("net", inst.label.strip().lower()))
        elif inst.role == "gnd":
            lab = (inst.label or "").strip().lower()
            uf.union(("pin", inst.id, "t"), ("net", lab) if lab else ("rail", "gnd:"))
        elif inst.role == "vdd":
            uf.union(("pin", inst.id, "t"), ("net", (inst.label or "VDD").strip().lower()))
    dots = [(("dot", did), (x, y)) for did, (x, y, _) in sch.dots.items()]
    segs = []
    stats = {"dangling_ends": 0, "unattached_pins": 0}
    for k, w in enumerate(sch.wires):
        wk = ("w", k)
        uf.find(wk)
        for a, b in zip(w.pts, w.pts[1:]):
            segs.append((wk, a, b))
    for key, p in pins + dots:
        for wk, a, b in segs:
            if _on_segment(p, a, b):
                uf.union(key, wk)
    ends = []
    for k, w in enumerate(sch.wires):
        ends.append((("w", k), w.pts[0]))
        ends.append((("w", k), w.pts[-1]))
    for wk, p in ends:
        touched = False
        for wk2, a, b in segs:
            if wk2 != wk and _on_segment(p, a, b):
                uf.union(wk, wk2)
                touched = True
        if not touched and not any(_near(p, q) for _, q in pins + dots):
            stats["dangling_ends"] += 1
    for i in range(len(pins)):
        for j in range(i + 1, len(pins)):
            if _near(pins[i][1], pins[j][1]):
                uf.union(pins[i][0], pins[j][0])
    gnd_roots, vdd_roots = set(), set()
    for key in list(uf.p):
        if key == ("rail", "gnd:") or (key[0] == "net" and is_ground_by_name(key[1])):
            gnd_roots.add(uf.find(key))
        elif key[0] == "net" and is_supply_by_name(key[1]):
            vdd_roots.add(uf.find(key))
    gnd_roots |= {uf.find(k) for k in rail_keys["gnd"]}
    vdd_roots |= {uf.find(k) for k in rail_keys["vdd"]} - gnd_roots
    gnd_roots = sorted(gnd_roots, key=str)
    vdd_roots = sorted(vdd_roots, key=str)
    names, counter = {}, [0]

    def comp_name(root):
        if root in names:
            return names[root]
        members = [m for m in uf.p if uf.find(m) == root]
        labs = sorted({m[1] for m in members if m[0] == "net"})
        unnamed_gnd = any(m == ("rail", "gnd:") for m in members)
        if unnamed_gnd and not labs:
            nm = "0"
        elif labs:
            nm = labs[0]
            if len(labs) > 1:
                stats["label_conflicts"] = stats.get("label_conflicts", 0) + 1
        else:
            taken = {m[1] for m in uf.p if m[0] == "net"} | set(names.values())
            while True:
                counter[0] += 1
                nm = f"_u{counter[0]}"
                if nm not in taken:
                    break
        names[root] = nm
        return nm
    devices = []
    for inst in sch.insts.values():
        if inst.role != "device":
            continue
        sname = inst.sym.name
        kind = SYM_KIND.get(sname)
        if kind is None:
            continue
        devname, model = (inst.label or inst.dev or inst.id), ""
        pins_d = {}
        for role in inst.sym.pins:
            root = uf.find(("pin", inst.id, role))
            members = [m for m in uf.p if uf.find(m) == root]
            if len(members) <= 1:
                stats["unattached_pins"] += 1
            pins_d[role] = comp_name(root)
        if kind in ("nmos", "pmos") and "b" not in pins_d:
            roots = gnd_roots if kind == "nmos" else vdd_roots
            pins_d["b"] = comp_name(roots[0]) if roots else ("0" if kind == "nmos" else "VDD")
        if kind in PIN_ROLES:
            order = PIN_ROLES[kind]
            if not all(r in pins_d for r in order):
                continue
            pins_d = {r: pins_d[r] for r in order}
        devices.append(Device(name=devname, kind=kind, pins=pins_d, model=model, params={"inst": inst.id}))
    return Circuit(name="extracted", devices=devices), stats


def _random_sch(seed):
    rng = random.Random(seed)
    sch = Schematic(name=f"r{seed}")
    kinds = ["res_h", "res_v", "cap_v", "nmos3", "pmos3", "nmos4", "vsrc"]
    for i in range(rng.randint(4, 12)):
        s = LIB[rng.choice(kinds)]
        sch.add(Inst(id=f"d{i}", sym=s, x=rng.randrange(0, 400, 10), y=rng.randrange(0, 400, 10),
                     flipH=rng.random() < 0.3, label=f"X{i}", role="device", dev=f"X{i}"))
    for i in range(rng.randint(0, 3)):
        sch.add(Inst(id=f"g{i}", sym=LIB["gnd"], x=rng.randrange(0, 400, 10), y=rng.randrange(0, 400, 10), role="gnd",
                     label=rng.choice(["", "", "vss"])))
    for i in range(rng.randint(0, 2)):
        sch.add(Inst(id=f"v{i}", sym=LIB["vdd"], x=rng.randrange(0, 400, 10), y=rng.randrange(0, 400, 10), role="vdd",
                     label=rng.choice(["", "vdd", "avdd"])))
    pts = [i.pin_xy(r) for i in sch.insts.values() for r in i.sym.pins]
    for k in range(rng.randint(0, 4)):                   # labels and ports on pins (names collide on purpose)
        px, py = rng.choice(pts)
        role = rng.choice(["netlabel", "port"])
        sym = Symbol("netlabel", 30, 10, {"t": (0, 10)}, []) if role == "netlabel" else LIB["port"]
        lx, ly = (px, py - 10) if role == "netlabel" else (px - 10, py - 5)
        nm = rng.choice(["a", "b", "VDD", "out"])
        sch.add(Inst(id=f"l{k}", sym=sym, x=lx, y=ly, role=role, label=nm, net=nm))
    for k in range(rng.randint(3, 25)):
        a = rng.choice(pts) if rng.random() < 0.7 else (rng.randrange(0, 400, 10), rng.randrange(0, 400, 10))
        b = rng.choice(pts) if rng.random() < 0.7 else (rng.randrange(0, 400, 10), rng.randrange(0, 400, 10))
        mid = (a[0], b[1]) if rng.random() < 0.5 else (b[0], a[1])
        sch.wires.append(Wire(net="", pts=[a, mid, b] if rng.random() < 0.8 else [a, b]))
    for k in range(rng.randint(0, 4)):
        p = rng.choice(pts)
        sch.dots[f"dot{k}"] = (p[0], p[1], None)
    return sch


@pytest.mark.parametrize("seed", range(40))
def test_spatial_index_reproduces_the_round2_extractor_exactly(seed):
    sch = _random_sch(seed)
    a, sa = extract(sch, naming="r2")
    b, sb = _brute_r2(sch)
    assert sa == sb and list(sa) == list(sb)
    assert [(d.name, d.kind, d.pins, d.model, d.params) for d in a.devices] == \
        [(d.name, d.kind, d.pins, d.model, d.params) for d in b.devices]


# ============================================================================================ H. misc
def test_provenance_record():
    c = parse_netlist(DIVIDER, "div")
    h = provenance(c, source_text=DIVIDER)
    assert h["n2s_version"] == "3" and h["n2s_circuit"] == "div" and h["n2s_ir"] == "str"
    assert len(h["n2s_source_sha256"]) == 64 and h["n2s_dialect"] == "spice"


def test_reexports_for_the_container_checks():
    from n2s import containers
    assert D.view_check is containers.view_check and D.quotient_check is containers.quotient_check


def test_fstage_ctrl_reference_round_trips():
    c = parse_netlist(FSTAGE, "f")
    sch, _, _ = generate(c, time_limit=2.0)
    r3ify(sch, c)
    s = read_drawio(to_drawio(sch, writer="object"))
    ext, _ = extract(s)
    f1 = next(d for d in ext.devices if d.name == "F1")
    assert f1.params.get("ctrl") == "Vsense" and f1.refs == {"ctrl": "Vsense"} and f1.params["value"] == "2"
    assert equivalent(c, ext, "strict")
