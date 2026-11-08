"""FE1 (WP-B part 1) -- display: "distinguish + legend", render/parse of device text (S == D), G1-G6 visibility.

The scenarios mirror the display halves of the WP-B acceptance tests: test_I1_contract_r3.py E (ALIGN 5T OTA:
multiplicity on every device, constant sizes visible once), test_I1_param_equivalence.py B (divider values visible),
test_I7_output_fidelity.py (values, model, W, L, m visible), test_I1_final_contract.py C (expression shown), E (Edit-Data
wrap benign, visible text must match stored data, benign HTML rewrite) and F (hidden styles and text moved next to
another symbol are not visible). The drawings here are hand-written draw.io files in the writer's style (the realize
side is WP-G); the server integration test at the end runs the round-2 rules pipeline when its solver is available.

Run: PYTHONPATH=src python -m pytest -q -p no:cacheprovider tests/round3/test_FE1_display.py
"""
from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

import pytest

ROOT = Path(__file__).resolve().parents[2]
if (ROOT / "src" / "n2s").exists():
    sys.path.insert(0, str(ROOT / "src"))

from n2s import display as V  # noqa: E402
from n2s import semantics as S  # noqa: E402
from n2s.netlist import Circuit, Device, parse_netlist  # noqa: E402

_SFX = [("meg", 1e6), ("mil", 25.4e-6), ("t", 1e12), ("g", 1e9), ("k", 1e3), ("m", 1e-3), ("u", 1e-6),
        ("n", 1e-9), ("p", 1e-12), ("f", 1e-15), ("a", 1e-18)]


def spice_num(s):                                   # the acceptance tests' reader of visible numbers
    s = str(s).strip().lower().strip("{}'\"")
    m = re.fullmatch(r"([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)([a-z]*)", s)
    if not m:
        return None
    x, sfx = float(m.group(1)), m.group(2)
    for k, f in _SFX:
        if sfx.startswith(k):
            return x * f
    return x


ALIGN_5T_OTA = """mn1 tail vbias vss vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=8
mn2 von vin tail vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=16
mn3 vop vip tail vss n w=270e-9 l=20e-9 nfin=4 nf=2 m=16
mp4 von vop vdd vdd p w=270e-9 l=20e-9 nfin=4 nf=2 m=4
mp5 vop vop vdd vdd p w=270e-9 l=20e-9 nfin=4 nf=2 m=4
"""
DIV = "* divider\nV1 vin 0 DC 1.8\nR1 vin vout 1k\nR2 vout 0 2k\n.end"
I7_DIV = "V1 vin 0 DC 1.8\nR1 vin vout 1k\nR2 vout 0 2k\nR3 vin d 5k\nM1 d vout 0 0 nch W=1u L=0.18u m=2\n.end"


# ============================================================================================ display rule
def test_distinguishing_attributes_on_the_device_constants_in_the_legend():
    c = parse_netlist(ALIGN_5T_OTA, "ota")
    texts = {d.name: "\n".join(V.render_text(d, c)) for d in c.devices}
    for d in c.devices:                                              # test_I1_contract_r3 E, first half
        toks = re.findall(r"(?i)\bm\s*=\s*([0-9.]+[a-z]*)", texts[d.name])
        assert any(spice_num(t) == spice_num(d.params["m"]) for t in toks), (d.name, texts[d.name])
    leg = "\n".join(V.legend_lines(c)).lower()
    for k, v in (("nfin", 4), ("nf", 2), ("w", 270e-9), ("l", 20e-9)):   # second half: constants visible once
        vals = [spice_num(x) for x in re.findall(rf"\b{k}\s*=\s*([0-9.e+-]+[a-z]*)", leg)]
        assert any(x is not None and abs(x - v) <= 1e-9 * v for x in vals), (k, leg)
        assert not any(re.search(rf"\b{k}\s*=", t) for t in texts.values()), (k, texts)
    assert V.legend(c) == {("nmos", "n"): {"w": S.canon_value("270n"), "l": S.canon_value("20n"),
                                           "nfin": S.canon_value("4"), "nf": S.canon_value("2")},
                           ("pmos", "p"): {"w": S.canon_value("270n"), "l": S.canon_value("20n"),
                                           "nfin": S.canon_value("4"), "nf": S.canon_value("2")}}
    assert V.legend_lines(c)[-1] == V.LEGEND_FOOTER
    # The strict parser marks bare n/p model polarity as heuristic. Rounds 3-6 showed the model token beside m on
    # every such device; round 6b states it once, as the legend line's header '<model> (<kind>): ...'.
    assert V.shown_keys(c)["mn1"] == ["m"]
    assert any(ln.startswith("n (nmos):") for ln in V.legend_lines(c))
    import n2s.display as DSP
    DSP.MODEL_ON_HEURISTIC = True
    try:
        assert V.shown_keys(c)["mn1"] == ["model", "m"]          # the round-6 rule (rule search context)
    finally:
        DSP.MODEL_ON_HEURISTIC = False


def test_single_valued_kinds_show_their_value_bare():
    c = parse_netlist(DIV, "div")
    assert {d.name: V.render_text(d, c) for d in c.devices} == {"V1": ["V1", "1.8"], "R1": ["R1", "1k"],
                                                                 "R2": ["R2", "2k"]}
    assert V.legend_lines(c) == []


def test_model_w_l_m_visible_on_device_or_legend():
    c = parse_netlist(I7_DIV, "div")
    m1 = c.device("M1")
    shown = " ".join(V.render_text(m1, c)) + " " + " ".join(V.legend_lines(c))
    assert "nch" in shown and re.search(r"\b1u\b", shown) and re.search(r"\b180n\b", shown) and re.search(r"m=2", shown)


def test_model_is_on_the_device_when_the_kind_has_several_models():
    c = parse_netlist("M1 a b 0 0 nch_lvt W=1u L=1u\nM2 a c 0 0 nch_hvt W=1u L=1u\nM3 a d 0 0 nch_hvt W=1u L=1u", "x")
    assert V.render_text(c.device("M1"), c)[1].split()[0] == "nch_lvt"
    assert ("nmos", "nch_hvt") in V.legend(c) and ("nmos", "nch_lvt") in V.legend(c)


def test_expression_shown_as_written_and_layout_keys_hidden_with_count():
    c = parse_netlist("V1 a 0 1\nR1 a b {rb}\nM1 b g 0 0 nch w=1u l=1u ad=1p as=1p sa=2u\n", "p")
    assert V.render_text(c.device("R1"), c) == ["R1", "{rb}"]
    assert V.render_text(c.device("M1"), c, policy="all")[-1].endswith("(+3)")


def test_controlled_sources_and_lines_are_short():
    c = parse_netlist("V1 a 0 1\nR1 a 0 1k\nF1 o 0 V1 2\nR2 o 0 1k\nE1 y 0 o 0 10\n"
                      "M1 d g 0 0 nch w=1.23456u l=0.18u nf=4 m=12 mult=2 nfin=3", "f")
    assert V.render_text(c.device("F1"), c) == ["F1", "2·I(V1)"]
    assert V.render_text(c.device("E1"), c) == ["E1", "10"]
    lines = V.render_text(c.device("M1"), c, policy="all")
    assert all(len(ln) <= V.MAX_LINE_CHARS for ln in lines[1:] if " " in ln), lines


@pytest.mark.parametrize("text", [ALIGN_5T_OTA, DIV, I7_DIV, "V1 a 0 DC 0 AC 1 SIN(0 1 1k)\nR1 a 0 1k\nC1 a 0 1p ic=0.5",
                                  "V1 a 0 1\nR1 a 0 1k\nF1 o 0 V1 2\nR2 o 0 1k\nH1 p 0 V1 1Meg\nR3 p 0 1"])
@pytest.mark.parametrize("policy", ["dl", "all"])
def test_render_parse_round_trip(text, policy):
    c = parse_netlist(text, "rt")
    plan = V.display_plan(c, policy)
    for d in c.devices:
        lines = V.render_text(d, c, policy, plan)
        assert V.text_matches(d, lines, c, policy, plan)[0], (d.name, lines)
        got = V.parse_text(lines, d.kind)
        want = {k: v for k, v in S.canon_params(d).items() if k in plan.shown[d.name]}
        assert {k: v for k, v in got["params"].items()} == want, (d.name, lines)


# ============================================================================================ S == D
def test_visible_text_must_match_stored_data():
    c = parse_netlist(DIV, "div")
    r2 = c.device("R2")
    assert V.text_matches(r2, ["R2", "2k"], c)[0]
    assert V.text_matches(r2, ["R2", "2000"], c)[0]                    # benign re-spelling
    assert not V.text_matches(r2, ["R2", "3k"], c)[0]                  # hand-typed literal over stored 2k
    assert not V.text_matches(r2, ["R2 5k"], c)[0]                     # draw.io in-place edit 'R2&nbsp;5k'
    assert not V.text_matches(r2, ["R1", "2k"], c)[0]
    assert not V.text_matches(r2, ["R2"], c)[0]                        # value dropped


def test_decode_label():
    assert V.decode_label("R2<br>2k") == ["R2", "2k"]
    assert V.decode_label("<div>R2</div><div>2k</div>") == ["R2", "2k"]
    assert V.decode_label("R2&nbsp;5k") == ["R2 5k"]
    assert V.decode_label("a\nb", html=False) == ["a", "b"]
    assert V.decode_label("<b>M1</b><br/>m=2&amp;") == ["M1", "m=2&"]


# ============================================================================================ G1-G6 on a drawing
def _drawing(c, wrap=False, legend_xy=(20, 300)):
    """A draw.io file in the writer's style: device cells labelled with render_text, a legend cell, wires."""
    plan = V.display_plan(c)
    geo = {"V1": (100, 100, 40, 60, "labelPosition=right;align=left;verticalLabelPosition=middle;verticalAlign=middle;"),
           "R1": (200, 40, 60, 20, "labelPosition=center;align=center;verticalLabelPosition=top;verticalAlign=bottom;"),
           "R2": (330, 120, 20, 60, "labelPosition=right;align=left;verticalLabelPosition=middle;verticalAlign=middle;")}
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    for d in c.devices:
        x, y, w, h, ls = geo[d.name]
        label = "<br>".join(escape(t) for t in V.render_text(d, c, plan=plan))
        style = f"shape=stencil(x);html=1;n2s=device;{ls}spacing=2;"
        g = f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/>'
        if wrap:
            cells.append(f'<UserObject label="{escape(label, {chr(34): "&quot;"})}" id="dev_{d.name}" n2s_name="{d.name}">'
                         f'<mxCell style="{style}" vertex="1" parent="1">{g}</mxCell></UserObject>')
        else:
            cells.append(f'<mxCell id="dev_{d.name}" value="{escape(label, {chr(34): "&quot;"})}" style="{style}" '
                         f'vertex="1" parent="1">{g}</mxCell>')
    leg = V.legend_lines(c, plan)
    if leg:
        cells.append(f'<mxCell id="legend" value="{escape("<br>".join(leg))}" style="text;html=1;n2s=legend;align=left;'
                     f'verticalAlign=top;" vertex="1" parent="1"><mxGeometry x="{legend_xy[0]}" y="{legend_xy[1]}" '
                     f'width="300" height="40" as="geometry"/></mxCell>')
    wires = [((120, 100), (120, 50), (200, 50)), ((260, 50), (340, 50), (340, 120)), ((340, 180), (340, 230)),
             ((120, 160), (120, 230))]
    for k, pts in enumerate(wires):
        mids = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in pts[1:-1])
        cells.append(f'<mxCell id="w{k}" value="" style="endArrow=none;n2s=wire;" edge="1" parent="1">'
                     f'<mxGeometry relative="1" as="geometry"><mxPoint x="{pts[0][0]}" y="{pts[0][1]}" as="sourcePoint"/>'
                     f'<mxPoint x="{pts[-1][0]}" y="{pts[-1][1]}" as="targetPoint"/><Array as="points">{mids}</Array>'
                     f'</mxGeometry></mxCell>')
    return ('<mxfile host="n2s"><diagram name="d"><mxGraphModel page="0"><root>' + "".join(cells) +
            "</root></mxGraphModel></diagram></mxfile>")


def _idx(root):
    out = {}
    for el in root.iter():
        if el.tag in ("object", "UserObject"):
            inner = el.find("mxCell")
            if inner is not None:
                out[el.get("id")] = (el, inner)
        elif el.tag == "mxCell" and el.get("id") is not None:
            out[el.get("id")] = (el, el)
    return out


def _edit(xml, fn):
    root = ET.fromstring(xml)
    fn(root, _idx(root))
    return ET.tostring(root, encoding="unicode")


@pytest.fixture(scope="module")
def divider():
    c = parse_netlist(DIV, "div")
    return c, _drawing(c)


def test_clean_drawing_is_visible(divider):
    c, xml = divider
    rep = V.visibility_report(c, V.scene_from_drawio(xml))
    assert rep["attr_total"] == 3 and rep["attr_visible"] == 3 and rep["visible_ok"], rep["issues"]
    assert rep["text_collisions"] == 0 and rep["own_violations"] == 0 and rep["hidden_text"] == 0


def test_edit_data_wrap_is_benign():
    c = parse_netlist(DIV, "div")
    rep = V.visibility_report(c, V.scene_from_drawio(_drawing(c, wrap=True)))
    assert rep["visible_ok"], rep["issues"]


def test_benign_label_html_rewrite(divider):
    c, xml = divider

    def rewrite(root, idx):
        for i, (h, m) in idx.items():
            if i.startswith("dev_"):
                lines = V.decode_label(m.get("value"))
                m.set("value", "".join(f"<div>{ln.replace(' ', '&nbsp;')}</div>" for ln in lines))
    rep = V.visibility_report(c, V.scene_from_drawio(_edit(xml, rewrite)))
    assert rep["visible_ok"], rep["issues"]


def test_stored_data_must_match_visible_text(divider):
    c, xml = divider
    rep = V.visibility_report(c, V.scene_from_drawio(_edit(xml, lambda r, i: i["dev_R2"][1].set("value", "R2<br>3k"))))
    assert not rep["sd_ok"] and not rep["visible_ok"]
    assert any(i.code == "VisibleTextMismatch" and i.ref == "R2" for i in rep["issues"])


@pytest.mark.parametrize("hide", ["noLabel=1;", "fontColor=none;", "textOpacity=0;", "fontSize=1;", "VISIBLE0",
                                  "fontColor=#fefefe;", "rotation=45;"])
def test_hidden_styles_do_not_count_as_visible(divider, hide):
    c, xml = divider

    def hid(root, idx):
        h, m = idx["dev_R2"]
        if hide == "VISIBLE0":
            m.set("visible", "0")
        else:
            m.set("style", hide + (m.get("style") or "") + ("fontSize=12;" if hide == "fontSize=1;" else ""))
    rep = V.visibility_report(c, V.scene_from_drawio(_edit(xml, hid)))
    assert not rep["visible_ok"] and rep["attr_visible"] < rep["attr_total"], (hide, rep["issues"])


def test_hidden_ancestor_layer_hides_the_text(divider):
    c, xml = divider

    def layer(root, idx):
        rt = root.find(".//root")
        lay = ET.SubElement(rt, "mxCell", {"id": "L2", "parent": "0", "visible": "0"})
        del lay
        idx["dev_R2"][1].set("parent", "L2")
    rep = V.visibility_report(c, V.scene_from_drawio(_edit(xml, layer)))
    assert not rep["visible_ok"]


def test_text_moved_next_to_another_symbol_is_not_owned(divider):
    c, xml = divider

    def move(root, idx):
        m1, m2 = idx["dev_R1"][1], idx["dev_R2"][1]
        g1, g2 = m1.find("mxGeometry"), m2.find("mxGeometry")
        x1, y1, w1, h1 = (float(g1.get(k)) for k in ("x", "y", "width", "height"))
        x2, y2, w2, h2 = (float(g2.get(k)) for k in ("x", "y", "width", "height"))
        ET.SubElement(g1, "mxPoint", {"x": str(x2 + w2 / 2 - x1 - w1 / 2), "y": str(y2 + h2 / 2 - y1 - h1 / 2),
                                      "as": "offset"})
    rep = V.visibility_report(c, V.scene_from_drawio(_edit(xml, move)))
    assert not rep["visible_ok"] and rep["own_violations"] >= 1


def test_text_on_a_wire_collides(divider):
    c, xml = divider

    def onwire(root, idx):
        g = idx["dev_V1"][1].find("mxGeometry")
        ET.SubElement(g, "mxPoint", {"x": "-30", "y": "-50", "as": "offset"})    # onto the wire x=120, y 50..100
    rep = V.visibility_report(c, V.scene_from_drawio(_edit(xml, onwire)))
    assert rep["text_collisions"] >= 1 and not rep["visible_ok"]


def test_legend_must_be_drawn_and_correct():
    c = parse_netlist(ALIGN_5T_OTA, "ota")
    plan = V.display_plan(c)
    leg_cell = V.TextCell("legend", "legend", lines=V.legend_lines(c, plan), style="text;html=1;align=left;",
                          geom=(0, 400, 300, 60))
    devs = [V.TextCell(f"dev_{d.name}", "device", d.name, V.render_text(d, c, plan=plan),
                       style="labelPosition=right;align=left;", geom=(100 * i, 0, 40, 60), body=True)
            for i, d in enumerate(c.devices)]
    bodies = {t.id: (t.geom[0], t.geom[1], t.geom[0] + t.geom[2], t.geom[1] + t.geom[3]) for t in devs}
    ok = V.visibility_report(c, V.Scene(texts=devs + [leg_cell], bodies=bodies))
    assert ok["visible_ok"] and ok["attr_visible"] == ok["attr_total"] == 30, ok["issues"]
    no_leg = V.visibility_report(c, V.Scene(texts=devs, bodies=bodies))
    assert not no_leg["visible_ok"] and no_leg["attr_visible"] == 5             # m on each device (round 6b: the
    #                                                                             model is the legend line's header)
    wrong = V.TextCell("legend", "legend", lines=[ln.replace("nfin=4", "nfin=8") for ln in leg_cell.lines],
                       style="text;html=1;align=left;", geom=(0, 400, 300, 60))
    bad = V.visibility_report(c, V.Scene(texts=devs + [wrong], bodies=bodies))
    assert not bad["sd_ok"]


def test_text_box_follows_drawio_label_rules():
    cell = V.TextCell("a", lines=["R1", "1k"], geom=(100, 100, 60, 20))
    st = {"labelPosition": "center", "verticalLabelPosition": "top", "align": "center", "verticalAlign": "bottom",
          "fontSize": "10"}
    x0, y0, x1, y1 = V.text_box(cell, st)
    assert y1 <= 100 and abs((x0 + x1) / 2 - 130) < 1e-9 and abs((y1 - y0) - 24) < 1e-9
    st2 = {"labelPosition": "right", "align": "left", "fontSize": "10"}
    b = V.text_box(cell, st2)
    assert b[0] == 162 and abs(b[2] - b[0] - 12) < 1e-9                    # spacing 2 to the right of x + w
    assert V.text_box(cell, {"rotation": "30"}) is None
    v = V.text_box(cell, {"horizontal": "0", "fontSize": "10"})
    assert abs((v[2] - v[0]) - 24) < 1e-9 and abs((v[3] - v[1]) - 12) < 1e-9   # swapped box


def test_contrast():
    assert V.contrast_ratio((0, 0, 0), (255, 255, 255)) == pytest.approx(21.0)
    assert V.contrast_ratio((255, 255, 255), (255, 255, 255)) == pytest.approx(1.0)
    assert V.parse_color("#FFF") == (255, 255, 255) and V.parse_color("none") is None


# ============================================================================================ integration (server)
def test_round2_drawing_shows_no_values_and_patched_labels_verify_visibly(monkeypatch):
    """Real geometry from the round-2 rules pipeline: the round-2 labels (names only) fail S==D under 'dl'; labels
    replaced by render_text (what WP-G will emit) pass G1-G6 with the estimator on the real layout."""
    pytest.importorskip("ortools")
    from n2s.agent import realize_intent
    from n2s.drawio import to_drawio
    from n2s.recognize import recognize
    # This legacy agent entrypoint has no cfg argument; isolate its named r2 baseline.
    monkeypatch.setenv("N2S_PROFILE", "r2")
    for text, name in ((DIV, "div"), (I7_DIV, "div2")):
        c = parse_netlist(text, name)
        sch, ev = realize_intent(c, recognize(c), {})
        xml = to_drawio(sch)
        rep = V.visibility_report(c, V.scene_from_drawio(xml))
        assert rep["attr_visible"] == 0 and not rep["sd_ok"]
        plan = V.display_plan(c)

        def patch(root, idx):
            for i, (h, m) in idx.items():
                if i.startswith("dev_"):
                    m.set("value", "<br>".join(V.render_text(c.device(i[4:]), c, plan=plan)))
        scene = V.scene_from_drawio(_edit(xml, patch))
        leg = V.legend_lines(c, plan)
        if leg:
            x0 = min(b[0] for b in scene.bodies.values())
            y1 = max(b[3] for b in scene.bodies.values())
            scene.texts.append(V.TextCell("legend", "legend", lines=leg, style="text;html=1;align=left;",
                                          geom=(x0, y1 + 40, 300, 40)))
        rep = V.visibility_report(c, scene)
        assert rep["sd_ok"], rep["issues"]
        assert rep["attr_visible"] == rep["attr_total"], (name, [i.detail for i in rep["issues"]])
