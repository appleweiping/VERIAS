"""Round 7 (generality): framework defects found by the NSX pipeline on the NSX-dev P0 cells (scripts/r7_nsx/README.md,
problems P1-P8), fixed generally:
  P1 PDK resistors / capacitors / inductors get `.model <m> r|c|l` cards from the converter (they were rejected at ingest)
  P2 a declared top-level port spelled as the SPICE ground alias (gnd, GND) keeps its name (it vanished as node 0)
  P3 IHP MOS drawn with the PDK symbol are netlisted in LVS mode under their drawn name (lvs_format wrote 'MM1')
  P4 Repr.ds_rail: a MOS with drain and source on one rail is tied to one rail glyph (flag dsrail)
  P5 scripts/r6_ngspice_check.py: gnd = node 0, sky130 simulation-only keys, a zero value mutated off zero
  P7 Repr.size_text: a w / l written as a plain number is shown as written (flag sizetext)
  P8 Repr.quiet_cards: type-only .model cards carried by their devices, no card box; legend lines without a bare colon
Run with N2S_PROFILE=r3 and PYTHONPATH=src:.:scripts (as the acceptance suite)."""
import os
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
for _p in (ROOT / "src", ROOT, ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

EXE = os.environ.get("N2S_XSCHEM") or shutil.which("xschem")

XSCHEM_TOP = """** sch_path: /x/ota.sch
**.subckt ota VDD minus out gnd
*.ipin minus
*.ipin VDD
*.ipin gnd
*.opin out
XM1 out minus gnd GND sky130_fd_pr__nfet_01v8 L=0.5 W=0.515 nf=1 mult=1 m=1
XM2 out out VDD VDD sky130_fd_pr__pfet_01v8 L=0.5 W=1 nf=1 mult=1 m=1
XR1 out net1 gnd sky130_fd_pr__res_xhigh_po_1p41 L=11.75 mult=1 m=1
XC1 net1 gnd sky130_fd_pr__cap_mim_m3_1 W=1 L=25 MF=20 m=20
**.ends
.end
"""


def _parse(text, **kw):
    from n2s.netlist import parse_top
    kw.setdefault("profile", "r3")
    kw.setdefault("title", False)
    return parse_top(text, "t", **kw)


# ------------------------------------------------------------------------------------------------- P1 ingest
def test_converter_writes_cards_for_pdk_passives():
    from n2s.datasets import load_spice_top
    from n2s.pdk import to_primitive_spice
    text = ("** sch_path: x\n**.subckt c a b\n"
            "XC2 net3 vout cap_cmim w=22.295e-6 l=22.295e-6 m=1\n"
            "XL1 a b sub inductor2 w=2u s=2u d=50u nr_r=2 m=1\n"
            "XR2 0 sub ptap1 r=0.09423 w=100e-6 l=100e-6\n"
            "XM1 vout a 0 0 sg13_lv_nmos w=1u l=1u ng=1 m=1\n**.ends\n.end\n")
    conv, rep = to_primitive_spice(text)
    assert rep["ok"] and rep["by_kind"] == {"cap": 1, "ind": 1, "res": 1, "nmos": 1}
    for card in (".model cap_cmim c", ".model inductor2 l", ".model ptap1 r", ".model sg13_lv_nmos nmos"):
        assert card in conv, conv
    c = load_spice_top(conv, "c")                          # the strict front end accepts every converted passive
    kinds = {d.name: (d.kind, str(getattr(d.model, "text", d.model))) for d in c.devices}
    assert kinds["C2"] == ("cap", "cap_cmim") and kinds["L1"] == ("ind", "inductor2") and kinds["R2"][0] == "res"
    assert dict(c.devices[[d.name for d in c.devices].index("L1")].params)["n2s_b"] == "sub"   # body kept as text


def test_sky130_cell_with_passives_ingests():
    from n2s.datasets import load_spice_top
    from n2s.pdk import to_primitive_spice
    conv, rep = to_primitive_spice(XSCHEM_TOP, "sky130A")
    c = load_spice_top(conv, "ota")
    assert sorted(d.kind for d in c.devices) == ["cap", "nmos", "pmos", "res"]


# ------------------------------------------------------------------------------------------------- P2 ground port
def test_declared_gnd_port_keeps_its_name_xschem_top():
    from n2s.datasets import load_spice_top
    from n2s.pdk import to_primitive_spice
    conv, _ = to_primitive_spice(XSCHEM_TOP, "sky130A")
    c = load_spice_top(conv, "ota")
    nets = set(c.nets())
    assert "gnd" in nets and "0" not in nets and "GND" not in nets          # gnd / GND are one node (ngspice)
    ports = {p.name: (p.direction, p.role) for p in c.interface.ports}
    assert ports["gnd"] == ("in", "ground")
    assert c.interface.rails["gnd"].kind == "ground" and c.interface.ground == "gnd"
    m1 = next(d for d in c.devices if d.name == "M1")
    assert m1.pins["s"] == "gnd" and m1.pins["b"] == "gnd"


def test_declared_gnd_port_keeps_its_name_subckt_top():
    c = _parse("* top\n*.iopin gnd\n*.ipin a\n.subckt top a vdd gnd\nM1 o a gnd gnd nmos\nM2 o a vdd vdd pmos\n"
               "R1 o 0 1k\n.ends top\n.end\n")
    assert c.ports == ["a", "vdd", "gnd"]
    assert {p.name: p.direction for p in c.interface.ports} == {"a": "in", "vdd": None, "gnd": "inout"}
    assert {d.name: d.pins.get("n", d.pins.get("s")) for d in c.devices} == {"M1": "gnd", "M2": "vdd", "R1": "gnd"}


def test_ground_alias_unchanged_without_a_declared_gnd_port():
    c = _parse("* top\n.subckt top a vdd 0\nM1 o a gnd 0 nmos\n.ends top\n.end\n")    # literal 0 port: as before
    assert c.ports == ["a", "vdd", "0"] and c.devices[0].pins == {"d": "o", "g": "a", "s": "0", "b": "0"}
    c = _parse("* top\n.subckt top a vdd\nM1 o a gnd gnd nmos\n.ends top\n.end\n")     # internal gnd: node 0
    assert c.devices[0].pins["s"] == "0"
    # a sub-cell port named gnd keeps the SPICE semantics (node 0 inside the cell), only the top cell's port is kept
    c = _parse("* top\n.subckt inv a o gnd\nM1 o a gnd gnd nmos\n.ends inv\n.subckt top a o vss\nX1 a o vss inv\n"
               ".ends top\n.end\n", top="top")
    assert "gnd" not in set(c.nets())


# ------------------------------------------------------------------------------------------------- P3 LVS names
def test_ihp_lvs_format_names_the_device_as_drawn():
    from n2s.eda import xschem as X
    from n2s.netlist import Circuit, Device
    sys.path.insert(0, str(ROOT / "tests" / "round3"))
    from test_EDA_xschem import _draw
    c = Circuit("inv", [Device(name="M1", kind="nmos", pins={"d": "out", "g": "in", "s": "vss", "b": "vss"},
                               model="sg13_lv_nmos", params={"w": "1u", "l": "0.13u", "ng": "1", "m": "1"}),
                        Device(name="M2", kind="pmos", pins={"d": "out", "g": "in", "s": "vdd", "b": "vdd"},
                               model="sky130_fd_pr__pfet_01v8", params={"l": "0.15", "w": "1", "nf": "1"})])
    sch, _ = _draw(c)
    text = X.write_sch(sch, c, pdk=None) if "pdk" in X.write_sch.__code__.co_varnames else X.write_sch(sch, c)
    ihp = next(ln for ln in text.splitlines() if "sg13g2_pr/" in ln)
    sky = next(ln for ln in text.splitlines() if "sky130_fd_pr/" in ln)
    assert "lvs_format=" in ihp and "@spiceprefix@name @pinlist @model" in ihp.split("lvs_format=")[1]
    # The inherited SKY130 template adds m=1 although this source has no m.
    # Retain only explicit keys; the native name/pins/model head is unchanged.
    fmt = sky.split('lvs_format="', 1)[1].split('"', 1)[0]
    assert "@spiceprefix@name @pinlist sky130_fd_pr__@model" in fmt
    assert "l=@L" in fmt and "w=@W" in fmt and "nf=@nf" in fmt
    assert not re.search(r"\bm=", fmt)
    # A complete multiplicity does not permit dropping other explicit keys.
    # Asymmetric terminal parameters stay on their source roles in both modes.
    c.devices[1].params.update(nf="2", m="3", ad="0.2", **{"as": "0.3", "pd": "1", "ps": "2"})
    full_sch, _ = _draw(c)
    full_text = X.write_sch(full_sch, c, pdk=None)
    full_sky = next(ln for ln in full_text.splitlines() if "sky130_fd_pr/" in ln)
    assert re.search(r"\bnf=2(?:\s|})", full_sky)
    assert re.search(r"\bm=3(?:\s|})", full_sky)
    assert re.search(r"\bmult=3(?:\s|})", full_sky)
    full_fmt = full_sky.split('lvs_format="', 1)[1].split('"', 1)[0]
    assert all(f"{key}=@{key}" in full_fmt for key in ("nf", "m", "ad", "as", "pd", "ps"))


# ------------------------------------------------------------------------------------------------- P4 D = S tie
DECAP = "* top\n.subckt top a o vdd vss\nM1 o a vss vss nmos\nM2 o a vdd vdd pmos\nM3 vdd a vdd vdd pmos\n.ends top\n.end\n"


def _drawn_rail_pieces(ds_rail: bool, pitch=(200, 170)):
    """DECAP realized as the engine's pitch ladder draws it at `pitch` (round 7, generality follow-up: the second rung;
    at the first one the gate net 'a' finds no room with or without the tie, so that drawing never verifies).
    Returns (M3's drawn pins, the drawing, the circuit, verified) - verified by the certificate on the saved file."""
    from n2s.config import profile
    from n2s.drawio import read_drawio, to_drawio
    from n2s.extract import extract_drawn
    from n2s.netlist import rail_context
    from n2s.pipeline import evaluate
    from n2s.place import place
    from n2s.realize import realize
    from n2s.recognize import recognize
    c = _parse(DECAP)
    st = recognize(c)
    with rail_context(("vdd",), ("vss",)):
        pl = place(c, st, time_limit=5.0, seed=0)
        cfg = profile("r3").replace(containers="off").replace(representation={
            "rail_bus": True, "lone_labels": True, "ds_rail": ds_rail})
        sch = realize(c, pl, st, cfg=cfg, pitch=pitch)
        ev = evaluate(c, read_drawio(to_drawio(sch, cfg=cfg), scene=True), cfg=profile("r3"))
    dc = extract_drawn(sch)
    m3 = next(d for d in dc.devices if (d.name or "").lower() == "m3")
    return m3.pins, sch, c, bool(ev["verified"])


def _glyphs_wired_to(sch, dev: str) -> list:
    """Rail glyphs on one geometric piece (wires, pins; no name joins) with a pin of device `dev`."""
    from n2s.extract import UF, _geom_unions
    uf = UF()
    pins = [(("pin", i.id, r), i.pin_xy(r)) for i in sch.insts.values() if not i.is_text for r in i.sym.pins]
    for k, _ in pins:
        uf.find(k)
    dots = [(("dot", d), (x, y)) for d, (x, y, _) in sch.dots.items()]
    _geom_unions(uf, pins, dots, sch.wires, {"dangling_ends": 0, "unattached_pins": 0})
    own = {uf.find(k) for k, _ in pins if k[1] == f"dev_{dev}"}
    return [i.id for i in sch.insts.values() if i.is_rail and uf.find(("pin", i.id, "t")) in own]


def test_ds_rail_ties_drain_and_source_to_one_glyph():
    from n2s.metrics import floating_rail_glyphs
    # GPT's generic rail first-escape clearance (A040) now also repairs the
    # original no-tie placement. Both representations must retain the real pins.
    pins, sch, c, ok = _drawn_rail_pieces(False)
    assert pins["d"] == pins["s"] == "vdd" and ok, pins
    pins, sch, c, ok = _drawn_rail_pieces(True)
    assert pins["d"] == pins["s"] == "vdd", pins             # the tie: both pins on the rail
    # round 7 (generality follow-up, review): the repaired drawing verifies, and the tie glyph is wired - to a pin of
    # the tied device - while no rail glyph of the drawing is left unattached (NSX-dev c_e93952bb6c34's tie glyph was)
    assert ok
    assert _glyphs_wired_to(sch, "M3")
    assert floating_rail_glyphs(sch, c) == []


def test_rail_escape_guard_reproduces_original_ds_failure_when_disabled(monkeypatch):
    import n2s.realize as R
    with monkeypatch.context() as old:
        old.setattr(R, "_rail_pin_escape_clear", lambda *args: True)
        pins, _, _, ok = _drawn_rail_pieces(False)
        assert pins["d"].startswith("_u") and pins["s"] == "vdd" and not ok
        pins, _, _, ok = _drawn_rail_pieces(True)
        assert pins["d"] == pins["s"] == "vdd" and ok
    pins, _, _, ok = _drawn_rail_pieces(False)
    assert pins["d"] == pins["s"] == "vdd" and ok


@pytest.mark.skipif(not EXE, reason="actual xschem is required")
@pytest.mark.parametrize("ds_rail", [False, True])
def test_ds_rail_current_saved_native_and_detached_drain_control(ds_rail, tmp_path):
    import copy
    from n2s.config import profile
    from n2s.drawio import read_drawio, to_drawio
    from n2s.eda.xschem import renetlist, write_bundle
    from n2s.extract import extract
    from n2s.pipeline import evaluate
    from n2s.reverify import reverify
    _, sch, c, ok = _drawn_rail_pieces(ds_rail)
    assert ok
    text = to_drawio(sch)
    saved = read_drawio(text)
    assert reverify(text, source=c).verified
    drawn, _ = extract(saved)
    bundle = write_bundle(saved, drawn, tmp_path / "native")
    native = renetlist(bundle.parent)
    expected = {d.name: d.pins for d in c.devices}
    assert {d.name: d.pins for d in native.devices} == expected
    (tmp_path / "saved.drawio").write_text(text)
    (tmp_path / "actual-native.sp").write_text(native.meta["xschem_netlist"])
    bad = copy.deepcopy(saved)
    pin = bad.insts["dev_M3"].pin_xy("d")
    bad.wires = [w for w in bad.wires if pin not in w.pts]
    assert not evaluate(c, bad, cfg=profile("r3"))["verified"]
    bad_drawn, _ = extract(bad)
    bad_bundle = write_bundle(bad, bad_drawn, tmp_path / "native-detached")
    bad_native = renetlist(bad_bundle.parent)
    assert next(d for d in bad_native.devices if d.name == "M3").pins["d"] != "vdd"
    (tmp_path / "detached.drawio").write_text(to_drawio(bad))
    (tmp_path / "actual-detached-native.sp").write_text(bad_native.meta["xschem_netlist"])


def test_ds_rail_flag_reaches_the_drawing_engine():
    from types import SimpleNamespace

    from n2s.config import Repr
    from probe.m3.config import ProbeConfig
    from probe.m3.drawing import has_ds_rail
    assert Repr().ds_rail is False and Repr().size_text is False and Repr().quiet_cards is False
    assert ProbeConfig().ds_rail is False
    c = _parse(DECAP)                                   # the repair is armed only where the case exists
    assert has_ds_rail(SimpleNamespace(c=c, rm=SimpleNamespace(supply={"vdd"}, ground={"vss"})))
    assert not has_ds_rail(SimpleNamespace(c=c, rm=SimpleNamespace(supply=set(), ground={"vss"})))
    src = (ROOT / "scripts" / "r4_run_designer.py").read_text(encoding="utf-8")
    for flag in ("dsrail", "sizetext", "quietcards"):
        assert f'"{flag}" in flags' in src


# ------------------------------------------------------------------------------------------------- P5 checker
def test_r6_checker_rules():
    import r6_ngspice_check as R6
    assert R6.norm_name("gnd", False, True) == "0" and R6.norm_name("GND", False, True) == "0"
    assert R6.norm_name("gnd", False) == "gnd" and R6.norm_name("gnd", True, True) == "gnd"
    assert {"ad", "as", "nrd", "mult"} <= R6.SKY130_LVS_DROPPED and R6.SKY130_MOS.match("sky130_fd_pr__nfet_01v8")


# ------------------------------------------------------------------------------------------------- P7 sizes
def test_sizes_written_as_plain_numbers_are_shown_as_written():
    from n2s import display as DSP
    c = _parse("* top\n.subckt top a o vss\nM1 o a vss vss sky130_fd_pr__nfet_01v8 w=0.515 l=0.75 nf=1\n"
               "M2 o o vss vss sky130_fd_pr__nfet_01v8 w=270e-9 l=20e-9 nf=2\nR1 o a 20000\n.ends top\n.end\n")
    d1, d2, r1 = c.devices
    plain = DSP.display_plan(c, "dl")
    shown = DSP.display_plan(c, "dl", size_text=True)
    assert "w=515m" in " ".join(DSP.render_text(d1, c, "dl", plain))
    t1 = " ".join(DSP.render_text(d1, c, "dl", shown))
    assert "w=0.515" in t1 and "l=0.75" in t1
    assert "w=270n" in " ".join(DSP.render_text(d2, c, "dl", shown))       # exponent form keeps SPICE units
    assert "20k" in " ".join(DSP.render_text(r1, c, "dl", shown))           # values (not w / l) keep SPICE units
    for d in (d1, d2, r1):                                                 # S == D: both spellings read the same
        assert DSP.text_matches(d, DSP.render_text(d, c, "dl", shown), c, "dl", plain)[0]


# ------------------------------------------------------------------------------------------------- P8 cards
def test_type_only_cards_and_colonless_legend():
    from n2s import display as DSP
    c = _parse("* top\n.model sg13_lv_nmos nmos\n.model cap_cmim c\n.model nfull nmos (vto=0.5)\n"
               ".subckt top a o vss\nM1 o a vss vss sg13_lv_nmos w=1u l=1u\nM2 a a vss vss sg13_lv_nmos w=2u l=2u\n"
               "C1 o vss cap_cmim w=1u l=1u\n.ends top\n.end\n")
    assert DSP.type_only_cards(c) == {"sg13_lv_nmos": "nmos", "cap_cmim": "c"}   # a card with parameters stays
    quiet = DSP.display_plan(c, "dl", bare_colon=False)
    lines = DSP.legend_lines(c, quiet)
    assert lines[0] == "sg13_lv_nmos (nmos)" and DSP.legend_lines(c)[0] == "sg13_lv_nmos (nmos):"
    assert DSP.parse_legend(lines) == DSP.parse_legend(DSP.legend_lines(c)) == {("nmos", "sg13_lv_nmos"): {}}


def test_carried_cards_round_trip_and_contradiction():
    from n2s.extract import _carried_cards
    models, issues = {}, []
    _carried_cards([("sg13_lv_nmos", "nmos", "nmos", "dev_M1"), ("sg13_lv_nmos", "nmos", "nmos", "dev_M2"),
                    ("cap_cmim", "c", "cap", "dev_C1")], models, issues)
    assert not issues and {k: v.type for k, v in models.items()} == {"sg13_lv_nmos": "nmos", "cap_cmim": "c"}
    models, issues = {}, []
    _carried_cards([("sg13_lv_nmos", "pmos", "nmos", "dev_M1")], models, issues)   # type contradicts the symbol
    assert not models and issues and issues[0].code == "VisibleTextMismatch"


def test_quiet_cards_drawing_is_certified():
    """End to end: a drawing with quiet cards has no card box, carries the cards on its devices, and the certificate
    (cards compared as C1 items) and the saved-file re-verification both pass."""
    from n2s.config import profile
    from n2s.drawio import read_drawio, to_drawio
    from n2s.netlist import rail_context
    from n2s.pipeline import evaluate
    from n2s.place import place
    from n2s.realize import realize
    from n2s.recognize import recognize
    c = _parse("* top\n.model sg13_lv_nmos nmos\n.model sg13_lv_pmos pmos\n.subckt top a o vdd vss\n"
               "M1 o a vss vss sg13_lv_nmos w=1u l=1u\nM2 o a vdd vdd sg13_lv_pmos w=2u l=1u\n.ends top\n.end\n")
    st = recognize(c)
    cfg = profile("r3").replace(containers="off").replace(representation={"rail_bus": True, "quiet_cards": True})
    with rail_context(("vdd",), ("vss",)):
        pl = place(c, st, time_limit=5.0, seed=0)
        sch = realize(c, pl, st, cfg=cfg)
    roles = {i.role for i in sch.insts.values()}
    assert "directives" not in roles and "legend" in roles
    assert {i.attrs.get("n2s_model_type") for i in sch.insts.values() if i.role == "device"} == {"nmos", "pmos"}
    ev = evaluate(c, read_drawio(to_drawio(sch, cfg=cfg), scene=True), cfg=profile("r3"))
    assert ev["verified"], ev.get("issues")
