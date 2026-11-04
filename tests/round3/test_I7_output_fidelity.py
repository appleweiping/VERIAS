"""I7 (round 3) -- what leaves ANCHOR must preserve the circuit and support continued EDA work:
re-netlisting with models/parameters, VISIBLE fidelity (the picture shows what the attributes say), re-verification
after a human edit (with reference integrity and explicit net-label marking), one native EDA target checked by its
OWN netlister (xschem), baseline fairness of the serializer, frozen prompt views. Every non-GUARD test asserts the
CORRECT behaviour and FAILS on the round-2 code (dev checkout = repo HEAD 6ca9248).

Interface names used here are the ones proposed in refine-logs/round3/I7_design.md:
  n2s.reverify.reverify(text, source=Circuit) -> Report(.verified: bool, .issues: list[Issue(code, ref, cell, detail)])
  n2s.eda.xschem.write_sch(sch, c) -> str ;  n2s.eda.xschem.renetlist(sch_text, exe=...) -> Circuit
  n2s.netlist.topology_view(c) -> str   (frozen round-2 prompt view, byte-identical to round-2 Circuit.to_spice())
Run on the server:
  PYTHONPATH=/media/lenovo/data2/netlist2schematic/dev/src \
  /media/lenovo/data2/anaconda3/envs/n2s/bin/python -m pytest -q test_I7_output_fidelity.py
"""
from __future__ import annotations

import base64
import html
import json
import os
import re
import shutil
import sys
import urllib.parse
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

import defusedxml.ElementTree as DET
import pytest

DEV = Path(os.environ.get("N2S_DEV", "/media/lenovo/data2/netlist2schematic/dev"))
for p in (DEV / "src", Path(__file__).resolve().parents[2] / "src"):
    if p.exists() and str(p) not in sys.path:
        sys.path.insert(0, str(p))

from n2s.agent import realize_intent  # noqa: E402
from n2s.drawio import read_drawio, to_drawio  # noqa: E402
from n2s.extract import extract  # noqa: E402
from n2s.graph import equivalent  # noqa: E402
from n2s.netlist import parse_netlist  # noqa: E402
from n2s.recognize import recognize  # noqa: E402

SRC = """* sized stage with a current-controlled source
.model nch nmos level=1
M1 out in 0 0 nch W=2u L=0.18u m=4
R1 vdd out 10k
Vsense vdd x 0
C1 x 0 1p
F1 out 0 Vsense 2
E1 y 0 out 0 10
.end"""

DIVIDER = """* divider driving a sized device
V1 vin 0 DC 1.8
R1 vin vout 1k
R2 vout 0 2k
R3 vin d 5k
M1 d vout 0 0 nch W=1u L=0.18u m=2
.end"""

FSTAGE = """* F stage
Vsense vdd x 0
R1 vdd out 10k
C1 x 0 1p
F1 out 0 Vsense 2
.end"""

# round-2 Circuit.to_spice() of SRC, captured on HEAD 6ca9248 -- the pre-registered prompt view must stay byte-identical
GOLDEN_TOPOLOGY_VIEW = """* src
M1 out in 0 0 NMOS
R1 vdd out 10k
Vsense vdd x 0
C1 x 0 1p
F1 out 0 2
E1 y 0 out 0 10
.end"""


# ----------------------------------------------------------------------------- helpers
def _sig(d):
    return (d.kind, d.model, {k: v for k, v in d.params.items() if k != "inst"})


def _draw_sch(c):
    sch, ev = realize_intent(c, recognize(c), {}, seed=0)
    assert ev["verified"] is True, "precondition: source pins, attributes and boundaries are preserved"
    return sch


def _draw(c):
    return to_drawio(_draw_sch(c))


def _elem(root, cid):
    return next(e for e in root.iter() if e.get("id") == cid)


def _visible_text(el):
    """Text draw.io displays for a cell: <object>/<UserObject> label with %placeholders% resolved, else mxCell value."""
    if el.tag in ("object", "UserObject"):
        txt = el.get("label", "") or ""
        if el.get("placeholders") == "1":
            txt = re.sub(r"%([A-Za-z0-9_]+)%", lambda m: el.get(m.group(1), ""), txt)
    else:
        txt = el.get("value", "") or ""
    txt = re.sub(r"<br\s*/?>", "\n", txt)
    txt = re.sub(r"<[^>]+>", "", txt)
    return html.unescape(txt).replace("\xa0", " ")


def _set_shown_text(el, text):
    """What a designer's in-place label edit writes (draw.io stores HTML, e.g. 'R2&nbsp;5k')."""
    el.set("label" if el.tag in ("object", "UserObject") else "value", text)


def _reverify(text, c):
    try:
        from n2s.reverify import reverify
    except ImportError as e:
        pytest.fail(f"n2s.reverify is missing (proposed I7 interface): {e}")
    return reverify(text, source=c)


def _issues_blob(rep):
    return json.dumps([getattr(i, "__dict__", i) for i in getattr(rep, "issues", [])], default=str)


def _wire_midpoints(sch):
    mid = {}
    for w in sch.wires:
        for a, b in zip(w.pts, w.pts[1:]):
            if (a[0] == b[0] and abs(a[1] - b[1]) >= 20) or (a[1] == b[1] and abs(a[0] - b[0]) >= 20):
                mid.setdefault(w.net, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
    return mid


def _text_cell(cid, text, p, style="text;html=1;align=left;"):
    px, py = p
    return (f'<mxCell id="{cid}" value="{text}" style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{px}" y="{py - 20}" width="80" height="20" as="geometry"/></mxCell>')


# ----------------------------------------------------------------------------- 1. re-netlisting (self-consistency)
def test_I7_spice_writer_roundtrip_preserves_models_and_parameters():
    """Circuit.to_spice() is what export_outputs*.py ship as '<id>.sp'."""
    c = parse_netlist(SRC, "src")
    c2 = parse_netlist(c.to_spice(), "rt")
    a = {d.name: _sig(d) for d in c.devices}
    b = {d.name: _sig(d) for d in c2.devices}
    diff = {n: (a[n], b.get(n)) for n in a if a[n] != b.get(n)}
    assert not diff, f"to_spice() is lossy:\n{c.to_spice()}\n-> {diff}"


def test_I7_drawio_file_renetlists_with_models_and_values():
    """Self-consistency only (our writer, our reader) -- reported as such, never as independent evidence."""
    c = parse_netlist(DIVIDER, "div")
    ext, _ = extract(read_drawio(_draw(c)))
    a = {d.name: _sig(d) for d in c.devices}
    b = {d.name: _sig(d) for d in ext.devices}
    diff = {n: (a[n], b.get(n)) for n in a if a[n] != b.get(n)}
    assert not diff, f"re-netlisting the emitted .drawio loses device data: {diff}"


# ----------------------------------------------------------------------------- 2. visible fidelity
def test_I7_drawio_shows_values_models_and_sizes():
    """The user's divider complaint: the picture shows only V1/R1/R2. Deliverable mode must render the semantic
    attributes (value; model, W, L, m) as text derived from the attributes."""
    root = DET.fromstring(_draw(parse_netlist(DIVIDER, "div")))
    shown = {cid: _visible_text(_elem(root, cid)) for cid in ("dev_V1", "dev_R1", "dev_R2", "dev_M1")}
    # I1's "distinguish + legend" rule (I1_design 4.6): a multi-instance kind may show model-constant keys once in a
    # legend cell (n2s_role="legend"); I1's exact display may write 0.18u as 180n.
    legend = " ".join(_visible_text(e) for e in root.iter() if e.get("n2s_role") == "legend")
    bad = []
    if "1.8" not in shown["dev_V1"]:
        bad.append("V1 value")
    if not re.search(r"\b1k\b", shown["dev_R1"]):
        bad.append("R1 value")
    if not re.search(r"\b2k\b", shown["dev_R2"]):
        bad.append("R2 value")
    m = shown["dev_M1"] + " " + legend
    if not ("nch" in m and re.search(r"\b1u\b", m) and re.search(r"0\.18u|\b180n\b", m)
            and re.search(r"m\s*=\s*2|×\s*2", m)):
        bad.append("M1 model/W/L/m")
    assert not bad, f"semantic attributes not visible {bad}: {shown}"


def test_I7_stale_visible_text_is_flagged():
    """A label typed by hand that no longer matches the attributes (the attributes say 5k, the picture says 2k)."""
    c = parse_netlist(DIVIDER, "div")
    root = DET.fromstring(_draw(c))
    el = _elem(root, "dev_R2")
    if el.tag not in ("object", "UserObject"):
        pytest.fail("device cells carry no attributes (bare mxCell): nothing for the label to be stale against")
    attr = next((k for k, v in el.attrib.items() if k.startswith("n2s") and v == "2k"), None)
    assert attr, f"no attribute holds R2's value: {el.attrib}"
    _set_shown_text(el, "R2<br>2k")
    el.set(attr, "5k")
    rep = _reverify(ET.tostring(root, encoding="unicode"), c)
    blob = _issues_blob(rep)
    assert rep.verified is False and "R2" in blob and re.search(r"visible|label|shown", blob, re.I), blob[:400]


# ----------------------------------------------------------------------------- 3. re-verification after edits
def test_I7_value_typed_into_the_label_is_caught():
    """The designer double-clicks R2 and types '5k' (draw.io writes HTML: 'R2&nbsp;5k')."""
    c = parse_netlist(DIVIDER, "div")
    root = DET.fromstring(_draw(c))
    _set_shown_text(_elem(root, "dev_R2"), "R2&nbsp;5k")
    rep = _reverify(ET.tostring(root, encoding="unicode"), c)
    assert rep.verified is False and "R2" in _issues_blob(rep), _issues_blob(rep)[:400]


def test_I7_value_changed_in_edit_data_is_caught():
    """The designer changes R2's value in draw.io's Edit Data dialog (the label follows via placeholders)."""
    c = parse_netlist(DIVIDER, "div")
    root = DET.fromstring(_draw(c))
    el = _elem(root, "dev_R2")
    if el.tag not in ("object", "UserObject"):
        pytest.fail("device cells carry no Edit-Data attributes (bare mxCell)")
    attr = next((k for k, v in el.attrib.items() if k.startswith("n2s") and v == "2k"), None)
    assert attr, f"no attribute holds R2's value: {el.attrib}"
    el.set(attr, "5k")
    rep = _reverify(ET.tostring(root, encoding="unicode"), c)
    blob = _issues_blob(rep)
    assert rep.verified is False and "R2" in blob and "5k" in blob, blob[:400]


def test_I7_device_added_in_the_editor_is_named_by_reverification():
    """A part dropped from draw.io's own electrical library: the report must name the cell, not just count it."""
    c = parse_netlist(DIVIDER, "div")
    root = DET.fromstring(_draw(c))
    parent = next(e for e in root.iter() if e.tag == "root")
    cell = ET.SubElement(parent, "mxCell", {"id": "user_q9", "value": "Q9", "vertex": "1", "parent": "1",
                                            "style": "shape=mxgraph.electrical.transistors.npn_transistor_1;"})
    ET.SubElement(cell, "mxGeometry", {"x": "0", "y": "0", "width": "60", "height": "100", "as": "geometry"})
    rep = _reverify(ET.tostring(root, encoding="unicode"), c)
    assert rep.verified is False and "user_q9" in _issues_blob(rep), _issues_blob(rep)[:400]


def test_I7_renamed_control_source_leaves_a_dangling_reference():
    """F1 senses the current of Vsense. Renaming Vsense in the drawing must not re-verify (round 2: still exact)."""
    c = parse_netlist(FSTAGE, "f")
    root = DET.fromstring(_draw(c))
    el = _elem(root, "dev_Vsense")
    if el.tag in ("object", "UserObject"):
        for k, v in list(el.attrib.items()):
            if v == "Vsense":
                el.set(k, "Vx")
        # Rename the visible source as a user would; changing only hidden
        # metadata is a stale-text mutation (covered separately above).
        _set_shown_text(el, _visible_text(el).replace("Vsense", "Vx"))
    else:
        el.set("value", "Vx")
    rep = _reverify(ET.tostring(root, encoding="unicode"), c)
    blob = _issues_blob(rep)
    assert rep.verified is False and "F1" in blob and "Vsense" in blob, blob[:400]


def test_I7_explicit_label_conflict_is_a_hard_error():
    """An explicitly marked net label 'vout' attached to the vin wire merges two named nets."""
    c = parse_netlist(DIVIDER, "div")
    sch = _draw_sch(c)
    px, py = _wire_midpoints(sch)["vin"]
    lab = (f'<mxCell id="user_lab" value="vout" style="text;html=1;n2s=netlabel;points=[[0,1,0]];" vertex="1" '
           f'parent="1"><mxGeometry x="{px}" y="{py - 12}" width="40" height="12" as="geometry"/></mxCell>')
    rep = _reverify(to_drawio(sch).replace("</root>", lab + "</root>"), c)
    blob = _issues_blob(rep)
    assert rep.verified is False and "vout" in blob and re.search(r"conflict|merge", blob, re.I), blob[:400]


# ----------------------------------------------------------------------------- 4. reader robustness
def test_I7_free_text_annotation_is_not_connectivity():
    """A documentation note ('Gain stage') near a wire is not a net label (round 2: renames vin to 'gain stage')."""
    c = parse_netlist(DIVIDER, "div")
    sch = _draw_sch(c)
    mid = _wire_midpoints(sch)
    x = to_drawio(sch)
    e1, _ = extract(read_drawio(x.replace("</root>", _text_cell("a1", "Gain stage", mid["vin"]) + "</root>")))
    assert "vin" in e1.nets() and "gain stage" not in {n.lower() for n in e1.nets()}, sorted(e1.nets())
    x2 = x.replace("</root>", _text_cell("a1", "see note 1", mid["vin"]) + _text_cell("a2", "see note 1", mid["vout"]) + "</root>")
    e2, _ = extract(read_drawio(x2))
    assert equivalent(c, e2, "strict"), f"two identical notes shorted vin and vout: {sorted(e2.nets())}"


def test_I7_compressed_drawio_file_is_read():
    """draw.io can save the diagram compressed (base64 + raw deflate + URL encoding)."""
    c = parse_netlist(DIVIDER, "div")
    x = _draw(c)
    inner = re.search(r'<diagram name="[^"]*">(.*)</diagram>', x, re.S).group(1)
    co = zlib.compressobj(9, zlib.DEFLATED, -15)
    payload = base64.b64encode(co.compress(urllib.parse.quote(inner, safe="").encode()) + co.flush()).decode()
    ext, _ = extract(read_drawio(x.replace(inner, payload)))
    assert equivalent(c, ext, "strict")


# ----------------------------------------------------------------------------- 5. native target with its own netlister
def _attrs(s):
    return {m.group(1).lower(): (m.group(2) if m.group(2) is not None else m.group(3))
            for m in re.finditer(r'(\w+)=(?:"([^"]*)"|(\S+))', s)}


def test_I7_xschem_schematic_carries_values_and_models():
    from n2s.eda.xschem import write_sch            # proposed interface; missing today
    c = parse_netlist(DIVIDER, "div")
    text = write_sch(_draw_sch(c), c)
    inst = {}
    for m in re.finditer(r"^C \{([^}]+)\} \S+ \S+ \S+ \S+ \{(.*?)\}\s*$", text, re.M | re.S):
        a = _attrs(m.group(2))
        if "name" in a:
            inst[a["name"]] = (m.group(1), a)
    assert inst.get("R2", ("", {}))[1].get("value") == "2k", inst.get("R2")
    m1 = inst.get("M1", ("", {}))[1]
    assert m1.get("model") == "nch" and m1.get("w") == "1u" and m1.get("l") == "0.18u" and m1.get("m") == "2", m1


def test_I7_xschem_netlister_reproduces_the_source_attribute_exactly():
    exe = os.environ.get("N2S_XSCHEM") or shutil.which("xschem")
    if not exe:
        pytest.skip("xschem not installed on this host (installation pending the user's approval)")
    from n2s.eda.xschem import renetlist, write_sch
    # Native renetlisting returns the typed R3 IR; compare the same public
    # profile, not legacy string/empty-model storage against Canon/None.
    c = parse_netlist(DIVIDER, "div", profile="r3")
    c2 = renetlist(write_sch(_draw_sch(c), c), exe=exe)
    assert equivalent(c, c2, "strict")
    assert {d.name: _sig(d) for d in c.devices} == {d.name: _sig(d) for d in c2.devices}


@pytest.mark.skip(reason="full fix only: the MVP has ONE native target (xschem); LTspice .asc output is deferred -- see I7_design.md 4.8")
def test_I7_native_ltspice_output_roundtrips_with_values():
    from n2s.eda.ltspice import read_asc, write_asc
    c = parse_netlist(DIVIDER, "div")
    sch, _ = realize_intent(c, recognize(c), {}, seed=0)
    c2 = read_asc(write_asc(sch, c), name="div")
    assert equivalent(c, c2, "strict")
    assert {d.name: _sig(d) for d in c.devices} == {d.name: _sig(d) for d in c2.devices}


@pytest.mark.skip(reason="full fix only (incremental ECO is a stated limitation of the MVP) -- see I7_design.md")
def test_I7_incremental_update_keeps_unchanged_devices_in_place():
    from n2s.eco import update
    c = parse_netlist(DIVIDER, "div")
    old = _draw(c)
    c2 = parse_netlist(DIVIDER.replace(".end", "C9 vout 0 1p\n.end"), "div")
    new_text, report = update(old, c2)
    o = {i.dev: (i.x, i.y, i.flipH, i.flipV) for i in read_drawio(old).insts.values() if i.role == "device"}
    n = {i.dev: (i.x, i.y, i.flipH, i.flipV) for i in read_drawio(new_text).insts.values() if i.role == "device"}
    kept = sum(o[k] == n.get(k) for k in o)
    assert kept == len(o) and "C9" in n, f"unchanged devices moved: {kept}/{len(o)}; report={report}"


# ----------------------------------------------------------------------------- 6. fairness and pre-registration
def test_I7_weave_adapter_keeps_distinct_ground_nets():
    """al_switched_capacitor_filter (agnd, vss) and al_telescopic_ota_guard_ring (0, vss) are shorted for Weave."""
    from n2s.baselines.weave import to_ltspice_netlist
    c = parse_netlist("* two grounds\nV1 a agnd 1\nR1 a vss 1k\nR2 agnd vss 1k\n.end", "g")
    net = to_ltspice_netlist(c)
    r2 = next(l.split() for l in net.splitlines() if l.split() and l.split()[0] == "R2")
    assert r2[1] != r2[2], f"agnd and vss merged into one net for Weave:\n{net}"


def test_I7_prompt_view_is_frozen_byte_identical():
    """agent.py / llm_direct.py / eeschematic.py prompts must keep the round-2 text when to_spice() becomes lossless."""
    from n2s.netlist import topology_view            # proposed interface; missing today
    c = parse_netlist(SRC, "src")
    assert topology_view(c) == GOLDEN_TOPOLOGY_VIEW
    from n2s.agent import planner_messages
    from n2s.baselines import llm_direct
    # Historical replay uses the explicit frozen R2 parser. Current typed
    # prompts preserve device values and control-source identity.
    c = parse_netlist(SRC, "src", profile="r2")
    assert GOLDEN_TOPOLOGY_VIEW in llm_direct.messages(c)[0]["content"]
    msgs = planner_messages(c, recognize(c))
    blob = json.dumps(msgs)
    assert json.dumps(GOLDEN_TOPOLOGY_VIEW)[1:-1] in blob


def test_I7_current_prompt_keeps_model_size_and_control_source():
    from n2s.agent import planner_messages
    from n2s.baselines import llm_direct
    c = parse_netlist(SRC, "src", profile="r3")
    for messages in (llm_direct.messages(c), planner_messages(c, recognize(c))):
        blob = "\n".join(m["content"] for m in messages)
        assert "F1 out 0 Vsense 2" in blob
        assert re.search(r"M1 out in 0 0 nch .*w=2u.*l=0.18u.*m=4", blob)
