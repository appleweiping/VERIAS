"""I1 (round 3, final design) -- the verification contract after the second design review.

Pins down the decisions of refine-logs/round3/I1_design.md that the earlier files (test_I1_param_equivalence.py,
test_I1_contract_r3.py) do not cover or cover with the old result keys. Every test asserts the CORRECT behaviour of the
final design and FAILS on the round-2 code, except the ones named GUARD (they pass today and must keep passing).

  A. reporting: `exact_strict`/`exact_nobulk` keep their round-2 (topology) meaning; the new `exact_full` is strict-bulk
     only and is None (N/A) when the input carries no attributes, relations or directives
  B. controlled-source relations are pseudo-net nodes, so the graph stays bipartite; references must resolve
  C. parametric expressions are kept next to their evaluated values; scoped .param values resolve per scope
  D. circuit-level cards (.param/.model/.temp/.ic/analyses) are carried in the file and compared
  E. stored data (draw.io object attributes) vs visible text; draw.io's Edit-Data wrapping is benign
  F. "visible" is geometric: hidden styles and text moved next to another symbol do not count as visible
  G. dialect is taken from the statement syntax (Spectre instance syntax without a `simulator` line)
  H. drawing-side semantic mutants are rejected; unnamed drawings never reach the full level
  I. LTspice: the reference IR agrees with Weave's independent .asc reader (GUARD); K/.function circuits are flagged
  K. parser defects the full contract cannot tolerate (X `params:`, behavioural E, BJT polarity, D/S areas)
  L. ged_sim / conn_f1 stay topology metrics; attribute agreement is a separate metric

Superseded assertions in the earlier files (read them with the final keys;
ACCEPTANCE.md S5 calls the schema-3 topology field exact_topo):
  test_I1_param_equivalence.py:189, :202 and test_I1_contract_r3.py:149 assert `not ev["exact_strict"]` for an
  attribute-only change -> under the final contract read `ev["exact_full"] is False`; topology remains separate.
  test_I1_contract_r3.py::test_result_levels_are_separate_and_na_without_attributes -> keys of test A2 below.

Run (server):
  cd /media/lenovo/data2/netlist2schematic/r3/I1/final && PYTHONPATH=/media/lenovo/data2/netlist2schematic/dev/src \
  /media/lenovo/data2/anaconda3/envs/n2s/bin/python -m pytest -q -p no:cacheprovider -rA test_I1_final_contract.py
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from n2s.agent import realize_intent
from n2s.drawio import read_drawio, to_drawio
from n2s.extract import extract
from n2s.graph import circuit_graph, connection_f1, equivalent, ged_similarity
from n2s.netlist import Device, parse_netlist
from n2s.pipeline import evaluate
from n2s.recognize import recognize

_SFX = [("meg", 1e6), ("mil", 25.4e-6), ("t", 1e12), ("g", 1e9), ("k", 1e3), ("m", 1e-3), ("u", 1e-6),
        ("n", 1e-9), ("p", 1e-12), ("f", 1e-15), ("a", 1e-18)]


def spice_num(s):
    s = str(s).strip().lower().strip("{}'\"")
    m = re.fullmatch(r"([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)([a-z]*)", s)
    if not m:
        return None
    x, sfx = float(m.group(1)), m.group(2)
    for k, f in _SFX:
        if sfx.startswith(k):
            return x * f
    return x


def draw(c):
    sch, ev = realize_intent(c, recognize(c), {})
    return sch, ev


# ------------------------------------------------------------------------------------------------ XML helpers
def cell_index(root):
    """{id: (holder, mxCell)} for bare mxCells and for <object>/<UserObject>-wrapped cells (draw.io's encoding)."""
    out = {}
    for el in root.iter():
        if el.tag in ("object", "UserObject"):
            inner = el.find("mxCell")
            if inner is not None:
                out[el.get("id")] = (el, inner)
        elif el.tag == "mxCell" and el.get("id") is not None:
            out[el.get("id")] = (el, el)
    return out


def visible_text(holder, cell):
    raw = holder.get("label") if holder is not cell else cell.get("value")
    raw = raw or ""
    if holder is not cell and holder.get("placeholders") == "1":
        raw = re.sub(r"%([A-Za-z0-9_]+)%", lambda m: holder.get(m.group(1), ""), raw)
    raw = re.sub(r"(?i)<br\s*/?>|</div>|<div[^>]*>", "\n", raw)
    return re.sub(r"<[^>]+>", "", raw).replace("&nbsp;", " ")


def set_text(holder, cell, text_html):
    if holder is not cell:
        holder.set("label", text_html)
        holder.attrib.pop("placeholders", None)
    else:
        cell.set("value", text_html)


def edit(xml, fn):
    root = ET.fromstring(xml)
    fn(root, cell_index(root))
    return ET.tostring(root, encoding="unicode")


def ev_of(c, xml):
    return evaluate(c, read_drawio(xml, name=c.name), via_drawio=False)


def geom(cell):
    g = cell.find("mxGeometry")
    return float(g.get("x", 0)), float(g.get("y", 0)), float(g.get("width", 0)), float(g.get("height", 0))


DIV = "* divider\nV1 vin 0 DC 1.8\nR1 vin vout 1k\nR2 vout 0 2k\n.end"


@pytest.fixture(scope="module")
def divider():
    c = parse_netlist(DIV, "div")
    sch, ev = draw(c)
    return c, sch, ev, to_drawio(sch)


# ============================================================================== A. reporting
def test_exact_topo_keeps_round2_topology_meaning(divider):
    """ACCEPTANCE.md S5: schema3 calls topology exact_topo; full fidelity stays separate."""
    c, sch, ev, xml = divider
    other = parse_netlist(DIV.replace("R2 vout 0 2k", "R2 vout 0 1Meg"), "div")
    ev2 = ev_of(other, xml)
    assert ev["verified"] and ev["exact_full"] is True
    assert ev2["exact_topo"] is True, "attribute edits must not redefine the topology check"
    assert "exact_full" in ev2, "missing the attribute-level verdict `exact_full`"
    assert ev2["exact_full"] is False, "the drawing of R2=2k is full-exact for R2=1Meg"


def test_exact_full_is_na_without_attributes():
    c = parse_netlist("M1 n1 vinp nt 0 nmos\nM2 vout vinn nt 0 nmos\nM3 n1 n1 vdd vdd pmos\n"
                      "M4 vout n1 vdd vdd pmos\nM5 nt vb 0 0 nmos\n", "ag_like")
    sch, ev = draw(c)
    need = {"exact_topo", "exact_full", "visible_full", "verify_level", "attr_total", "attr_preserved",
            "attr_visible", "ctx_total", "ref_total"}
    assert need <= set(ev), f"missing result keys {sorted(need - set(ev))}"
    assert ev["attr_total"] == 0 and ev["exact_full"] is None, "full level must be N/A (None), not 'passed'"
    assert ev["verify_level"] != "full"


def test_full_level_is_strict_bulk_only(divider):
    c, sch, ev, xml = divider
    assert "exact_full" in ev
    assert not [k for k in ev if k.startswith("exact_full") and "bulk" in k], "a bulk-dropping 'full' level exists"


# ============================================================================== B. relations
FDECK = "V1 a 0 1\nV2 b 0 1\nR1 a 0 1k\nR2 b 0 1k\nF1 out 0 V1 2\nR3 out 0 1k\n.end"


def test_ctrl_relation_is_a_pseudo_net_and_graph_stays_bipartite():
    g = circuit_graph(parse_netlist(FDECK, "f"), "full")
    assert all((u[0] == "D") != (v[0] == "D") for u, v in g.edges()), "device-device edge: graph not bipartite"
    shared = set(g[("D", "F1")]) & set(g[("D", "V1")])
    ctrl = [n for n in shared if str(g.nodes[n].get("label", "")).startswith("ctrl")]
    assert ctrl, f"no ctrl pseudo-net between F1 and its controlling source V1 (shared: {shared})"


@pytest.mark.parametrize("line", ["F1 out 0 Vmissing 2", "F1 out 0 R1 2"])
def test_ctrl_reference_must_resolve_to_a_voltage_source(line):
    with pytest.raises(ValueError):
        parse_netlist(f"V1 a 0 1\nR1 a 0 1k\n{line}\nR3 out 0 1k\n.end", "f")


def test_weave_adapter_never_fabricates_a_controlling_source():
    from n2s.baselines import weave
    from n2s.netlist import Circuit
    c = Circuit(name="f", devices=[Device("V1", "vsrc", {"p": "a", "n": "0"}, params={"value": "1"}),
                                    Device("R1", "res", {"p": "a", "n": "0"}, params={"value": "1k"}),
                                    Device("F1", "cccs", {"p": "out", "n": "0"}, params={"value": "2"}),
                                    Device("R3", "res", {"p": "out", "n": "0"}, params={"value": "1k"})])
    with pytest.raises(ValueError):
        weave.to_ltspice_netlist(c)


# ============================================================================== C. expressions
def test_parametric_expression_is_kept_and_its_definition_is_in_the_file():
    c = parse_netlist(".param rb=20k\nV1 a 0 1\nR1 a b {rb}\nR2 b 0 10k\n.end", "p")
    sch, ev = draw(c)
    idx = cell_index(ET.fromstring(to_drawio(sch)))
    texts = {i: visible_text(h, m) for i, (h, m) in idx.items()}
    assert "rb" in texts.get("dev_R1", "").lower(), f"R1 shows {texts.get('dev_R1')!r}, not its expression"
    assert any(re.search(r"\.param\s+rb\s*=\s*20k", t, re.I) for t in texts.values()), \
        "the .param definition the expression depends on is not visible in the file"


def test_scoped_param_flatten_keeps_expression_and_per_scope_value():
    text = (".subckt inv a y\n.param p1=1\nM1 y a 0 0 n w=1u l=1u nf=p1\n.ends\n"
            ".subckt big a y\n.param p1=2\nM1 y a 0 0 n w=1u l=1u nf=p1\n.ends\n"
            "X1 i o1 inv\nX2 i o2 big\n.end")
    c = parse_netlist(text, "scope", flatten=True)
    nf = {d.name: d.params.get("nf") for d in c.devices}
    vals = sorted(spice_num(v) or -1 for v in nf.values())
    assert vals == [1.0, 2.0], f"scoped .param not resolved per scope: {nf}"
    raw = {d.name: (getattr(d, "params_raw", {}) or {}).get("nf") for d in c.devices}
    assert all(str(v).strip("{}").lower() == "p1" for v in raw.values()), f"source expression lost: {raw}"


# ============================================================================== D. circuit-level cards
DECK = (".param rb=20k\n.model dmod d(is=1e-14 n=1.05)\n.temp 27\nV1 a 0 DC 1.8\nR1 a b {rb}\nD1 b 0 dmod\n"
        ".ic v(b)=0.5\n.tran 1n 100n\n.end")


def test_circuit_directives_are_carried_and_compared():
    c = parse_netlist(DECK, "deck")
    sch, ev = draw(c)
    allt = "\n".join(visible_text(h, m) for h, m in cell_index(ET.fromstring(to_drawio(sch))).values()).lower()
    for card in (".param rb=20k", ".model dmod d", ".temp 27", ".ic v(b)=0.5", ".tran 1n 100n"):
        assert card in re.sub(r"\s+", " ", allt), f"{card!r} is not in the file"
    assert ev.get("ctx_total", 0) >= 4 and ev.get("ctx_preserved") == ev.get("ctx_total"), ev.get("ctx_total")
    assert ev.get("tb_total", 0) >= 1 and ev.get("tb_preserved") == ev.get("tb_total")


def test_header_edit_is_detected():
    c = parse_netlist(DECK, "deck")
    sch, ev = draw(c)
    xml = to_drawio(sch)

    def bump(root, idx):
        hit = False
        for h, m in idx.values():
            if re.search(r"\.param\s+rb\s*=\s*20k", visible_text(h, m), re.I):
                for k, v in list(h.attrib.items()):
                    if "20k" in v:
                        h.set(k, v.replace("20k", "30k"))
                if m is not h and "20k" in (m.get("value") or ""):
                    m.set("value", m.get("value").replace("20k", "30k"))
                hit = True
        assert hit, "no directives box carrying .param rb=20k"
    ev2 = ev_of(c, edit(xml, bump))
    assert ev2.get("exact_full") is False, "a header (.param) edit is not detected"


# ============================================================================== E. stored data vs visible text
def test_edit_data_wrap_is_benign(divider):
    c, sch, ev, xml = divider

    def wrap(root, idx):
        rt = root.find(".//root")
        wrapped = 0
        for i, el in enumerate(list(rt)):
            if el.tag in ("object", "UserObject") and el.get("n2s_role") == "device":
                el.tag = "UserObject"
                el.set("note", "x")
                wrapped += 1
                continue
            if el.tag == "mxCell" and "n2s=device" in (el.get("style") or ""):
                obj = ET.Element("UserObject", {"label": el.get("value") or "", "id": el.get("id"), "note": "x"})
                del el.attrib["id"]
                el.attrib.pop("value", None)
                rt.remove(el)
                obj.append(el)
                rt.insert(i, obj)
                wrapped += 1
        assert wrapped == 3, "all three actual device holders must be rewritten"
    ev2 = ev_of(c, edit(xml, wrap))
    assert ev2.get("exact_full") is True, "draw.io's Edit-Data wrapping breaks the full verdict"


def test_stored_data_must_match_visible_text(divider):
    c, sch, ev, xml = divider

    def lie(root, idx):
        h, m = idx["dev_R2"]
        set_text(h, m, "R2<br>3k")                      # visible text says 3k, stored data still says 2k
    ev2 = ev_of(c, edit(xml, lie))
    assert ev2.get("exact_full") is False, "visible text 3k vs stored 2k is not reported"


def test_benign_label_html_rewrite(divider):
    c, sch, ev, xml = divider

    def rewrite(root, idx):
        for i, (h, m) in idx.items():
            if i.startswith("dev_"):
                lines = [ln for ln in visible_text(h, m).split("\n") if ln.strip()]
                set_text(h, m, "".join(f"<div>{ln.replace(' ', '&nbsp;')}</div>" for ln in lines))
    ev2 = ev_of(c, edit(xml, rewrite))
    assert ev2.get("exact_full") is True and ev2.get("visible_full") is True


# ============================================================================== F. geometric visibility
@pytest.mark.parametrize("hide", ["noLabel=1;", "fontColor=none;", "textOpacity=0;", "fontSize=1;", "VISIBLE0"])
def test_hidden_styles_do_not_count_as_visible(divider, hide):
    c, sch, ev, xml = divider

    def hid(root, idx):
        h, m = idx["dev_R2"]
        if hide == "VISIBLE0":
            m.set("visible", "0")
        else:
            m.set("style", hide + (m.get("style") or ""))
    ev2 = ev_of(c, edit(xml, hid))
    assert ev2.get("visible_full") is False, f"R2's value counts as visible with {hide}"
    assert ev2.get("attr_visible", 99) < ev2.get("attr_total", 0)


def test_text_moved_next_to_another_symbol_is_not_owned(divider):
    c, sch, ev, xml = divider

    def move(root, idx):
        (_, m1), (_, m2) = idx["dev_R1"], idx["dev_R2"]
        x1, y1, w1, h1 = geom(m1)
        x2, y2, w2, h2 = geom(m2)
        g = m1.find("mxGeometry")
        for p in g.findall("mxPoint"):
            if p.get("as") == "offset":
                g.remove(p)
        ET.SubElement(g, "mxPoint", {"x": str(x2 + w2 / 2 - x1 - w1 / 2), "y": str(y2 + h2 / 2 - y1 - h1 / 2),
                                     "as": "offset"})
    ev2 = ev_of(c, edit(xml, move))
    assert ev2.get("visible_full") is False, "R1's text sits on R2 and still counts as R1's visible value"


# ============================================================================== G. dialect from syntax
def test_spectre_instance_syntax_sets_dialect_without_simulator_line():
    s = parse_netlist("V1 (a 0) vsource dc=1\nR2 (a 0) resistor r=1M\n", "s")
    assert equivalent(s, parse_netlist("V1 a 0 1\nR2 a 0 1Meg", "p"), "strict")
    assert not equivalent(s, parse_netlist("V1 a 0 1\nR2 a 0 1M", "p"), "strict"), \
        "Spectre-syntax r=1M (1 Mohm) equals SPICE 1M (1 mohm)"


# ============================================================================== H. drawing-side mutants
def test_text_swap_between_same_kind_devices_is_rejected(divider):
    c, sch, ev, xml = divider

    def swap(root, idx):
        (h1, m1), (h2, m2) = idx["dev_R1"], idx["dev_R2"]
        if h1 is m1:
            v1, v2 = m1.get("value"), m2.get("value")
            m1.set("value", v2)
            m2.set("value", v1)
        else:
            a1 = {k: v for k, v in h1.attrib.items() if k != "id"}
            a2 = {k: v for k, v in h2.attrib.items() if k != "id"}
            for k in a1:
                h1.attrib.pop(k)
            for k in a2:
                h2.attrib.pop(k)
            h1.attrib.update(a2)
            h2.attrib.update(a1)
    ev2 = ev_of(c, edit(xml, swap))
    assert ev2.get("exact_full") is False, "R1/R2 texts (names and values) exchanged: divider ratio 1/3 -> 2/3"


def test_unnamed_drawing_never_reaches_full(divider):
    c, sch, ev, xml = divider

    def anon(root, idx):
        for i, (h, m) in idx.items():
            if i.startswith("dev_"):
                lines = visible_text(h, m).split("\n")
                set_text(h, m, "<br>".join(lines[1:]))     # keep values, drop the instance name
                h.attrib.pop("n2s_name", None)
    ev2 = ev_of(c, edit(xml, anon))
    assert "verify_level" in ev2, "no verify_level reported"
    assert ev2.get("exact_full") is not True and ev2["verify_level"] != "full", \
        "an unnamed drawing reached the full level (only the unbound diagnostic is allowed)"


# ============================================================================== I. LTspice scope
LET = {"res": "R", "cap": "C", "ind": "L", "diode": "D", "vsrc": "V", "isrc": "I", "nmos": "M", "pmos": "M",
       "npn": "Q", "pnp": "Q", "vcvs": "E", "vccs": "G", "cccs": "F", "ccvs": "H"}
VAL = {"nmos": "NMOS", "pmos": "PMOS", "npn": "NPN", "pnp": "PNP", "diode": "D", "cccs": "V1 1", "ccvs": "V1 1"}
WEAVE = Path("/media/lenovo/data2/netlist2schematic/tools/weave/cli/verify.js")


@pytest.mark.skipif(shutil.which("node") is None or not WEAVE.exists(), reason="node/Weave not available")
def test_GUARD_ltspice_reference_ir_matches_weave_reader():
    """Breaks the reader circularity for connectivity: Weave's own .asc reader must give the same pin partition."""
    from n2s import datasets as D
    js = f"const {{compare}}=require('{WEAVE}');const fs=require('fs');let e;" \
         "try{e=compare(fs.readFileSync(process.argv[2],'utf8'),fs.readFileSync(process.argv[3],'utf8'));}" \
         "catch(x){e=['EXCEPTION '+x.message];}console.log(JSON.stringify(e));"
    bad, skipped, n = [], [], 0
    with tempfile.TemporaryDirectory() as td:
        jsf = Path(td) / "cmp.js"
        jsf.write_text(js)
        for it in D.circuits_ltspice():
            c, sch = it["circuit"], it["ref_schematic"]
            inst = {i.dev: i for i in sch.insts.values() if i.role == "device"}
            lines = [f"* {c.name}"] + [f"{d.name} {' '.join(d.pins[r] for r in inst[d.name].sym.pins if r in d.pins)} "
                                       f"{VAL.get(d.kind, '1')}" for d in c.devices] + [".end"]
            net = Path(td) / "x.net"
            net.write_text("\n".join(lines))
            out = subprocess.run(["node", str(jsf), str(net), it["path"]], capture_output=True, text=True, timeout=60)
            errs = json.loads(out.stdout.strip().splitlines()[-1])
            if any(e.startswith("EXCEPTION") for e in errs):
                skipped.append((it["id"], errs[0][:80]))   # Weave's parser cannot read the line (kind from 1st letter)
                continue
            n += 1
            part = [e for e in errs if e.startswith(("missing net", "extra net"))]
            if part:
                bad.append((it["id"], part[:2]))
    assert not bad, f"reference IR and Weave's reader disagree on connectivity: {bad}"
    assert n >= 50 and len(skipped) <= 2, (n, skipped)


def test_ltspice_k_and_function_circuits_are_flagged():
    from n2s import datasets as D
    its = {it["id"]: it for it in D.circuits_ltspice()}
    for cid, need in (("lt_Example_of_mutually_coupled_inductors", "K"),
                      ("lt_Worst_Case_Scenario_Simulation_LTSpice", "func")):
        if cid not in its:
            continue                                       # excluded with a reason is acceptable
        assert need in set(its[cid].get("requires", ())), f"{cid} is not flagged as needing {need}"


# ============================================================================== K. parser defects
def test_x_params_keyword_is_not_a_pin():
    c = parse_netlist(".subckt opamp a b\nR1 a b {gain}\n.ends\nX1 a b opamp params: gain=100\n.end", "x")
    x = next(d for d in c.devices if d.name == "X1")
    assert x.model.lower() == "opamp" and len(x.pins) == 2 and spice_num(x.params.get("gain")) == 100, \
        (x.model, x.pins, x.params)


def test_behavioural_source_is_rejected_or_kept_never_dropped():
    try:
        c = parse_netlist("E1 out 0 VALUE={V(a)*2}\nR1 out 0 1k\n.end", "e")
    except ValueError:
        return
    assert any(d.name == "E1" for d in c.devices), "E1 with VALUE= was silently dropped"


def test_bjt_polarity_is_not_guessed_silently():
    d = parse_netlist("Q1 c b e 2N3906\n.end", "q").devices[0]
    assert d.kind == "pnp" or getattr(d, "kind_source", "") == "heuristic", (d.kind, getattr(d, "kind_source", None))


def test_drain_source_areas_on_one_net_compare_as_a_multiset():
    a = parse_netlist("M1 x g x 0 nch W=1u L=1u ad=1p as=2p\nV1 g 0 1\nR1 x 0 1k\n.end", "a")
    b = parse_netlist("M1 x g x 0 nch W=1u L=1u ad=2p as=1p\nV1 g 0 1\nR1 x 0 1k\n.end", "b")
    c = parse_netlist("M1 x g x 0 nch W=1u L=1u ad=1p as=1p\nV1 g 0 1\nR1 x 0 1k\n.end", "c")
    assert equivalent(a, b, "strict"), "D/S on one net: swapped areas are the same device"
    assert not equivalent(a, c, "strict"), "area multiset {1p,2p} vs {1p,1p} not compared"


# ============================================================================== L. secondary metrics
def test_secondary_metrics_stay_topological(divider):
    c, sch, ev, xml = divider
    other = parse_netlist(DIV.replace("R1 vin vout 1k", "R1 vin vout 7k"), "div")
    ext, _ = extract(read_drawio(xml))
    assert ged_similarity(other, ext, "strict") == 100.0 and connection_f1(other, ext, "strict") == 1.0  # GUARD part
    ev2 = ev_of(other, xml)
    assert "attr_precision" in ev2 and ev2["attr_precision"] < 1.0, "attribute agreement is not reported separately"
