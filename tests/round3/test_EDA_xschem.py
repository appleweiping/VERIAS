"""WP-E (EDA): xschem native target with its own netlister (I7 §4.7; ROUND3_DECISIONS amendments 4 and 8).

  * transform solver (8 placements), property quoting, sidecar, bundle layout          -- run anywhere
  * stock symbols per kind with the installed library's geometry and formats           -- server (xschem)
  * xschem's netlister reproduces names, models and parameters (all stock kinds, generated symbols, PDK symbols)
  * extractor differential test: draw.io extraction vs xschem netlist on identical geometry, 20 circuits
xschem tests skip only without the binary (N2S_XSCHEM, set by tools/eda_env.sh on pw-server).
Run (server): bash t.sh -q tests/round3/test_EDA_xschem.py
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from n2s.eda import xschem as X  # noqa: E402
from n2s.netlist import Circuit, Device, parse_netlist  # noqa: E402

EXE = os.environ.get("N2S_XSCHEM") or shutil.which("xschem")
needs_xschem = pytest.mark.skipif(not EXE, reason="xschem not installed on this host")

DIVIDER = """* divider driving a sized device
V1 vin 0 DC 1.8
R1 vin vout 1k
R2 vout 0 2k
R3 vin d 5k
M1 d vout 0 0 nch W=1u L=0.18u m=2
.end"""

ALLKINDS = """* every stock kind
V1 vdd 0 DC 1.8
I1 vdd b1 10u
R1 vdd a 1k
C1 a 0 1p m=2
L1 a c 10u
D1 c 0 dmod area=2
Q1 c b1 e1 q2n3904
Q2 e1 b1 vdd pnpmod
M1 dd g 0 0 nch W=1u L=0.18u
M2 dd g vdd vdd pch W=2u L=0.18u nf=2 m=3
E1 o1 0 a 0 10
G1 o2 0 a 0 1m
F1 o3 0 V1 2
H1 o4 0 V1 1k
R2 o1 o2 1k
R3 o3 o4 1k
R4 g dd 10k
.end"""


def _txt(v):
    return "" if v is None else str(getattr(v, "text", v))


def _sig(d):
    return (d.kind, _txt(d.model), {k: _txt(v) for k, v in d.params.items() if k != "inst"})


def _draw(c):
    from n2s.agent import realize_intent
    from n2s.recognize import recognize
    sch, ev = realize_intent(c, recognize(c), {}, seed=0)
    return sch, ev


# ----------------------------------------------------------------------------------------------- anywhere
@pytest.mark.parametrize("rot", range(4))
@pytest.mark.parametrize("flip", (0, 1))
def test_solve_transform_finds_each_of_the_eight_placements(rot, flip):
    pins = X.STOCK["nmos"]["pins"]
    absp = {r: (100 + X._xf(p, rot, flip)[0], 50 + X._xf(p, rot, flip)[1]) for r, p in pins.items()}
    got = X.solve_transform(pins, absp)
    assert got is not None and got[2:] == (100, 50)
    r2, f2 = got[:2]
    assert all(X._xf(p, r2, f2) == X._xf(p, rot, flip) for p in pins.values())


def test_solve_transform_rejects_foreign_geometry():
    assert X.solve_transform(X.STOCK["vcvs"]["pins"], {"p": (0, -30), "n": (0, 30), "cp": (-20, -10), "cn": (-20, 10)}) is None


def test_property_quoting():
    assert X._q("1k") == "1k"
    assert X._q("DC 1.8") == '"DC 1.8"'
    assert X._q("{a*2}") == "\\{a*2\\}"
    assert X._q('say "x"') == '"say \\"x\\""'
    assert X._q("") == '""'
    assert X._attr_name("value") == "n2s_p_value" and X._attr_name("w") == "w"


def test_writer_uses_stock_symbols_and_carries_values():
    """test_I7_output_fidelity.py::test_I7_xschem_schematic_carries_values_and_models, plus the symbol accounting."""
    c = parse_netlist(DIVIDER, "div")
    sch, ev = _draw(c)
    text = X.write_sch(sch, c)
    inst = {}
    for m in re.finditer(r"^C \{([^}]+)\} \S+ \S+ \S+ \S+ \{(.*?)\}\s*$", text, re.M | re.S):
        a = {x.group(1).lower(): (x.group(2) if x.group(2) is not None else x.group(3))
             for x in re.finditer(r'(\w+)=(?:"([^"]*)"|(\S+))', m.group(2))}
        if "name" in a:
            inst[a["name"]] = (m.group(1), a)
    assert inst["R2"][0] == "devices/res.sym" and inst["R2"][1]["value"] == "2k"
    m1 = inst["M1"][1]
    assert inst["M1"][0] == "devices/nmos4.sym" and (m1["model"], m1["w"], m1["l"], m1["m"]) == ("nch", "1u", "0.18u", "2")
    assert inst["V1"][1]["value"] == "DC 1.8"
    st = X.sch_stats(sch, c)
    assert st["devices"] == 5 and st["stock"] == 5 and st["generated"] == 0 and st["generated_share"] == 0.0
    side = X.read_sidecar(text)
    assert side["pins"]["M1"] == {"d": "d", "g": "vout", "s": "0", "b": "0"} and side["ir_name"] == "div"
    assert "vin" in side["labels"] and "0" in side["labels"]


def test_vcvs_gets_a_generated_symbol_and_is_reported():
    c = parse_netlist("* e\nV1 a 0 1\nR1 a b 1k\nE1 y 0 b 0 10\nR2 y 0 1k\n.end", "e")
    sch, _ = _draw(c)
    text = X.write_sch(sch, c)
    assert "C {n2s_vcvs.sym}" in text and "embed=true" in text and "\n[\nv {xschem" in text
    st = X.sch_stats(sch, c)
    assert st["generated"] == 1 and st["generated_list"] == ["n2s_vcvs.sym"] and 0 < st["generated_share"] < 1


def test_bundle_layout(tmp_path):
    c = parse_netlist("* e\nV1 a 0 1\nR1 a b 1k\nE1 y 0 b 0 10\nR2 y 0 1k\n.end", "e")
    sch, _ = _draw(c)
    p = X.write_bundle(sch, c, tmp_path / "b")
    names = sorted(x.name for x in (tmp_path / "b").iterdir())
    assert names == ["e.n2s.json", "e.sch", "n2s_vcvs.sym", "xschemrc"], names
    assert "embed=true" not in p.read_text() and "C {n2s_vcvs.sym}" in p.read_text()
    side = json.loads((tmp_path / "b" / "e.n2s.json").read_text())
    assert side["name_map"]["inst"]["E1"] == "E1" and side["symbols"]["generated"] == 1


# ----------------------------------------------------------------------------------------------- server: xschem
@needs_xschem
def test_conformance_of_the_installed_stock_library():
    rep = X.conformance(EXE)
    bad = {k: v for k, v in rep.items() if not (v["pins_ok"] and v["format_ok"])}
    assert not bad, bad
    assert {k for k, v in rep.items() if not v["geometry_matches_ours"]} == {"vcvs", "vccs"}


@needs_xschem
def test_netlister_reproduces_the_divider_attribute_exactly():
    """test_I7_output_fidelity.py::test_I7_xschem_netlister_reproduces_the_source_attribute_exactly."""
    from n2s.graph import equivalent
    c = parse_netlist(DIVIDER, "div")
    sch, _ = _draw(c)
    c2 = X.renetlist(X.write_sch(sch, c), exe=EXE)
    assert equivalent(c, c2, "strict")
    assert {d.name: _sig(d) for d in c.devices} == {d.name: _sig(d) for d in c2.devices}
    assert set(c2.nets()) == set(c.nets())                      # every source net name comes back
    assert c2.meta["renetlist"]["conflicts"] == []


@needs_xschem
def test_netlister_reproduces_every_stock_kind():
    from n2s.graph import equivalent
    c = parse_netlist(ALLKINDS, "allk")
    sch, ev = _draw(c)
    text = X.write_sch(sch, c)
    c2 = X.renetlist(text, exe=EXE)
    assert equivalent(c, c2, "strict"), c2.meta["xschem_netlist"]
    assert {d.name: _sig(d) for d in c.devices} == {d.name: _sig(d) for d in c2.devices}, c2.meta["xschem_netlist"]
    assert {d.name: d.pins for d in c.devices} == {d.name: d.pins for d in c2.devices}
    st = X.sch_stats(sch, c)
    assert st["generated_list"] == ["n2s_vcvs.sym", "n2s_vccs.sym"] or set(st["generated_list"]) == {"n2s_vcvs.sym", "n2s_vccs.sym"}


@needs_xschem
def test_bundle_directory_renetlists(tmp_path):
    c = parse_netlist("* e\nV1 a 0 1\nR1 a b 1k\nE1 y 0 b 0 10\nR2 y 0 1k\n.end", "e")
    sch, _ = _draw(c)
    X.write_bundle(sch, c, tmp_path / "b")
    c2 = X.renetlist(tmp_path / "b", exe=EXE)
    assert {d.name: _sig(d) for d in c.devices} == {d.name: _sig(d) for d in c2.devices}
    assert {d.name: d.pins for d in c.devices} == {d.name: d.pins for d in c2.devices}


@needs_xschem
def test_names_needing_a_map_come_back():
    """AnalogGenie-style instance names without their SPICE letter and illegal net characters."""
    c = parse_netlist("M0 (out in VSS VSS) nmos4\nI5 (out mid) TGATE\nR1 (mid VSS) resistor\n", "ag")
    c.devices[0].pins = {"d": "out", "g": "in[0]", "s": "VSS", "b": "VSS"}
    sch, _ = _draw(c)
    text = X.write_sch(sch, c)
    c2 = X.renetlist(text, exe=EXE)
    assert {d.name for d in c2.devices} == {"M0", "I5", "R1"}, c2.meta["xschem_netlist"]
    assert {d.name: d.pins for d in c.devices} == {d.name: d.pins for d in c2.devices}, c2.meta["xschem_netlist"]


@needs_xschem
def test_coupled_windings_keep_their_order_and_k():
    """K uses the stock k.sym; K-member inductors (oriented) use the generated n2s_ind_dot.sym, netlisted in pin order."""
    base = "V1 a 0 SIN(0 1 1k)\nL1 a 0 10u\nL2 b 0 10u\nR1 b 0 1k\n.end"
    c = parse_netlist(base, "trafo")
    sch, _ = _draw(c)
    for d in c.devices:
        if d.kind == "ind":
            d.oriented = True
    k = Device(name="K1", kind="coupling", pins={}, refs={"l": [("L1",), ("L2",)], "k": "0.99"})
    c.devices.append(k)
    text = X.write_sch(sch, c)
    assert text.count("C {n2s_ind_dot.sym}") == 2 and "C {devices/k.sym}" in text
    c2 = X.renetlist(text, exe=EXE)
    net = c2.meta["xschem_netlist"]
    lines = {ln.split()[0]: ln.split() for ln in net.splitlines() if ln and ln[0] in "LK"}
    assert lines["K1"][1:] == ["L1", "L2", "0.99"], net
    got = {d.name: d.pins for d in c2.devices if d.kind == "ind"}
    assert got == {"L1": {"p": "a", "n": "0"}, "L2": {"p": "b", "n": "0"}}, net      # winding order kept


@needs_xschem
@pytest.mark.parametrize("pdk,model,pmodel,keys", [
    ("sky130A", "sky130_fd_pr__nfet_01v8", "sky130_fd_pr__pfet_01v8", {"l": "0.15", "w": "1", "nf": "1"}),
    ("ihp-sg13g2", "sg13_lv_nmos", "sg13_lv_pmos", {"w": "1u", "l": "0.13u", "ng": "1"}),
])
def test_pdk_devices_use_pdk_symbols(pdk, model, pmodel, keys):
    """Amendment 4: sky130/sg13g2 devices map to the PDK's own symbols; xschem's netlister writes the PDK card."""
    c = Circuit("inv", [Device(name="XM1", kind="nmos", pins={"d": "out", "g": "in", "s": "vss", "b": "vss"},
                               model=model, params=dict(keys), letter="X", spiceprefix="X"),
                        Device(name="XM2", kind="pmos", pins={"d": "out", "g": "in", "s": "vdd", "b": "vdd"},
                               model=pmodel, params=dict(keys), letter="X", spiceprefix="X"),
                        Device(name="V1", kind="vsrc", pins={"p": "vdd", "n": "vss"}, params={"value": "1.8"})])
    sch, _ = _draw(c)
    text = X.write_sch(sch, c)
    lib = X.PDK_LIBS[pdk]["symdir"]
    assert text.count(f"C {{{lib}/") == 2, text
    st = X.sch_stats(sch, c)
    assert st["pdk"] == 2 and st["pdk_used"] == pdk
    net = X.renetlist(text, exe=EXE).meta["xschem_netlist"]
    rows = {ln.split()[0]: ln.split() for ln in net.splitlines() if ln.startswith(("XM", "V1"))}
    assert set(rows) >= {"XM1", "XM2"}, net
    assert rows["XM1"][1:6] == ["out", "in", "vss", "vss", model], net
    assert {t.split("=")[0].lower(): t.split("=")[1] for t in rows["XM1"][6:]} == keys, net


@needs_xschem
def test_extractor_differential_on_identical_geometry():
    """I7 §4.7: the same Schematic written as .drawio and .sch; our geometric extractor on the .drawio and xschem's
    netlister on the .sch agree on 20 circuits (handmade + AnalogGenie S/M, deterministic sample)."""
    from n2s import datasets as D
    from n2s.drawio import read_drawio, to_drawio
    from n2s.extract import extract
    from n2s.graph import equivalent
    items = D.handmade()
    if D.AG_PATH.exists():
        ag = [it for it in D.stratified(D.analoggenie(), 12, seed=0) if len(it["circuit"].devices) <= 25]
        items += ag
    items = items[:20]
    assert len(items) == 20
    bad = []
    for it in items:
        c = it["circuit"]
        sch, _ = _draw(c)
        a, _st = extract(read_drawio(to_drawio(sch)))
        b = X.renetlist(X.write_sch(sch, c), exe=EXE)
        if not equivalent(a, b, "strict"):
            bad.append(it["id"])
    assert not bad, f"draw.io extraction and xschem's netlist disagree on {bad}"


@needs_xschem
def test_renetlist_goes_through_the_toolchain_wrapper_when_installed():
    if X.find_wrapper() is None:
        pytest.skip("tools/xschem_netlist.sh not installed")
    c = parse_netlist(DIVIDER, "div")
    sch, _ = _draw(c)
    text = X.write_sch(sch, c)
    a = X.renetlist(text, exe=EXE).meta["xschem_netlist"]
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "div.sch"
        p.write_text(text)
        (Path(td) / "xschemrc").write_text(X._rc_text(None))
        b = X.run_xschem(p, EXE, use_wrapper=False)
    strip = lambda s: [ln for ln in s.splitlines() if not ln.startswith("** sch_path")]
    assert strip(a) == strip(b)                       # wrapper and direct invocation netlist identically


@needs_xschem
def test_netgen_l1_agrees_and_catches_edits():
    if X.find_wrapper("netgen_lvs.sh") is None:
        pytest.skip("tools/netgen_lvs.sh not installed")
    c = parse_netlist(DIVIDER, "div")
    sch, _ = _draw(c)
    text = X.write_sch(sch, c)
    ok = X.netgen_l1(text, DIVIDER, exe=EXE)
    assert ok["verdict"] == "MATCH", ok["report"][-800:]
    prop = X.netgen_l1(text.replace("name=R2 value=2k", "name=R2 value=5k"), DIVIDER, exe=EXE)
    assert prop["verdict"] in ("MATCH_PROPERTY_ERRORS", "MISMATCH"), prop["report"][-800:]
    lines = text.splitlines()
    wire = next(i for i, ln in enumerate(lines) if ln.startswith("N ") and "lab=d}" in ln)
    cut = "\n".join(lines[:wire] + lines[wire + 1:]) + "\n"
    topo = X.netgen_l1(cut, DIVIDER, exe=EXE)
    assert topo["verdict"] in ("MISMATCH", "PIN_MISMATCH"), topo["report"][-800:]