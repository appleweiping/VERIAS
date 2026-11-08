"""Round-6 framework tests: model layer, floor plan, xschem editor layer and its checks, selection.

Run: source scripts/env_local.sh && python -m pytest tests/round6 -q   (needs xschem + netgen for the editor tests)
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DECK = ROOT / "data/r6_bench/ex_telescopic_ota/input.sp"
HAS_XSCHEM = shutil.which("xschem") is not None


# ------------------------------------------------------------------------------------------- model layer
def test_extract_json_fenced_and_plain():
    from n2s.model import extract_json
    assert extract_json('text ```json\n{"a": 1}\n``` more') == {"a": 1}
    assert extract_json('prefix {"plan": {"x": [1, 2]}} suffix') == {"plan": {"x": [1, 2]}}
    assert extract_json("no json here") is None


def test_scripted_client_ledger_and_cache(tmp_path):
    from n2s.model import CachedClient, LedgerClient, Message, ModelRequest, ScriptedClient
    inner = ScriptedClient(replies=['{"ok": true}', '{"ok": false}'])
    c = LedgerClient(CachedClient(inner, tmp_path / "cache"), tmp_path / "ledger.jsonl", "test")
    req = ModelRequest(system="s", messages=[Message("user", "hello")], tag="t")
    r1 = c.complete(req)
    r2 = c.complete(req)                      # identical request: served from the cache, inner not called again
    assert r1.data == {"ok": True} and r2.data == {"ok": True} and r2.cached
    assert len(inner.calls) == 1
    assert len((tmp_path / "ledger.jsonl").read_text().splitlines()) == 2


def test_profiles_and_inline_specs():
    from n2s.model import get_client
    from n2s.model.providers import ClaudeCodeClient, OpenAICompatClient
    assert isinstance(get_client("claude-code-opus"), ClaudeCodeClient)
    c = get_client("openai_compat:deepseek-chat@https://api.deepseek.com/v1")
    assert isinstance(c, OpenAICompatClient) and c.model == "deepseek-chat"


# ------------------------------------------------------------------------------------------- floor plan
@pytest.fixture(scope="module")
def eng():
    from n2s.engineer.engine import Engine
    return Engine(DECK, "telescopic")


def test_plan_validate_repairs_and_completes(eng):
    from n2s.engineer.plan import validate
    raw = {"devices": {"m3": {"col": 1, "row": 3, "gate": "left"}, "m4": {"col": 1, "row": 3, "gate": "up"},
                       "zz9": {"col": 0, "row": 0}}, "labels": ["vdd", "nope"], "ports": {"vinp": "left"}}
    p = validate(raw, eng.c, rails=eng.rails)
    assert any("unknown device" in r for r in p.repairs)
    assert any("rail" in r for r in p.repairs)
    assert (p.devices["m3"]["col"], p.devices["m3"]["row"]) != (p.devices["m4"]["col"], p.devices["m4"]["row"])
    assert set(p.devices) == {d.name for d in eng.c.devices}      # every device placed


def test_plan_compiles_exactly(eng):
    from n2s.engineer.plan import from_placement, validate
    d = eng.rules_draft()
    p = validate(from_placement(d.pl, d.labels).to_dict(), eng.c, rails=eng.rails)
    d2 = eng.draw_plan(p)
    assert d2.verified and d2.fidelity["honoured"]
    for dev in eng.c.devices:
        a, b = d.sch.insts[f"dev_{dev.name}"], d2.sch.insts[f"dev_{dev.name}"]
        assert (a.x, a.y, a.flipH) == (b.x, b.y, b.flipH)


# ------------------------------------------------------------------------------------------- editor layer
@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_build_reopen_check_and_negative_edits(eng, tmp_path):
    from n2s.engineer.plan import from_placement, validate
    from n2s.engineer.session import Session
    s = Session(DECK, tmp_path / "s", "telescopic", "test", engine=eng)
    d = eng.rules_draft()
    v = s.from_draft(d, "rules", plan=validate(from_placement(d.pl, d.labels).to_dict(), eng.c, rails=eng.rails))
    assert v.electrical_ok and v.lvs["reopen"]["identical"]
    assert v.lvs["netgen"]["verdict"] == "MATCH"
    # a changed parameter and a moved device (wires left behind) must both be rejected
    v1 = s.from_tcl("n2s_setprop m3 nf 7\n", "param", base=v)
    assert not v1.electrical_ok and any("nf" in i for i in v1.lvs["name_bound"]["issues"])
    v2 = s.from_tcl("n2s_move m9 0 -40\n", "move", base=v)
    assert not v2.electrical_ok
    assert s.select("best").idx == v.idx
    s.close()


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_unwire_removes_the_named_wire_only(eng, tmp_path):
    from n2s.xs.house import house_doc
    from n2s.xs.editor import Editor
    from n2s.xs.read import read_sch
    d = eng.rules_draft()
    doc = house_doc(d.sch, eng.c, cell="tel")
    ed = Editor(tmp_path / "w", "tel")
    assert ed.build(doc)["ok"]
    before = [(w.x1, w.y1, w.x2, w.y2) for w in read_sch(ed.sch).wires]
    for target in (before[0], before[len(before) // 2], before[-1]):     # wire 0 is the xschem special case
        ed2 = Editor(tmp_path / f"w{before.index(target)}", "tel")
        ed2.write_symbols(doc.symbols)
        shutil.copy2(ed.sch, ed2.sch)
        r = ed2.apply("n2s_unwire {} {} {} {}\n".format(*[int(v) for v in target]), "unwire")
        assert r["ok"], r["error"]
        after = [(w.x1, w.y1, w.x2, w.y2) for w in read_sch(ed2.sch).wires]
        assert len(after) == len(before) - 1 and target not in after
        assert sorted(after) == sorted(x for x in before if x != target)


# ------------------------------------------------------------------------------------------- test-run regressions
def test_cell_text_leaves_every_pin_escape_free():
    """Found on the test split (non-overlapping clock generator): the two-line text of a cell instance, centred beside
    the symbol, covered the output pin's escape, so no cell output could be routed or labelled."""
    from n2s.engineer.cells import cell_symbol
    from n2s.realize import CELL_NAMES_SIDE, _label_box
    from n2s.schematic import Inst
    for cell, ports in (("NOR", ["GND", "VDD", "VIN1", "VIN2", "VOUT"]), ("INV1x", ["GND", "VDD", "VIN", "VOUT"]),
                        ("OTA", ["VDD", "GND", "INP", "INN", "OUT", "IBIAS"])):
        sym = cell_symbol(cell, ports)
        CELL_NAMES_SIDE.add(sym.name)
        for flip in (False, True):
            inst = Inst(id="dev_X1", sym=sym, x=200, y=200, flipH=flip, label=f"X1\n{cell}", role="device")
            x0, y0, x1, y1 = _label_box(inst)
            for role in sym.pins:
                px, py = sym.pin(role, inst.x, inst.y, flipH=flip)
                # escape segment: 30 px straight out of the box side the pin sits on
                if px <= inst.x:
                    seg = (px - 30, py, px, py)
                elif px >= inst.x + sym.w:
                    seg = (px, py, px + 30, py)
                elif py <= inst.y:
                    seg = (px, py - 30, px, py)
                else:
                    seg = (px, py, px, py + 30)
                hit = seg[0] <= x1 and seg[2] >= x0 and seg[1] <= y1 and seg[3] >= y0
                assert not hit, (cell, flip, role, (x0, y0, x1, y1), seg)


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_pdk_passive_model_is_drawn(tmp_path):
    """Found on the test split (charge pump): `C0 a b mimcap lt=5u wt=5u` lost its model in the xschem netlist."""
    from n2s.engineer.engine import Engine
    from n2s.engineer.plan import validate
    from n2s.engineer.session import Session
    deck = tmp_path / "pdkcap.sp"
    deck.write_text(".subckt pdkcap vin vout vdd\nM1 vout vin 0 0 nmos w=1u l=0.18u\nR1 vdd vout 10k\n"
                    "C0 vout 0 mimcap lt=5u wt=5u mf=1\n.ends pdkcap\n", encoding="utf-8")
    eng = Engine(deck, "pdkcap")
    p = validate({}, eng.c, rails=eng.rails)
    d = eng.draw_plan(p)
    assert d.verified
    s = Session(deck, tmp_path / "s", "pdkcap", "test", engine=eng)
    v = s.from_draft(d, "plan", plan=p)
    assert v.electrical_ok, v.lvs["name_bound"]["issues"]
    s.close()


HIER_DECK = """.subckt INVERTER A Q VDD VSS
M0 Q A VDD VDD pmos4
M1 Q A VSS VSS nmos4
.ends INVERTER
.subckt hiertok VDD VSS VIN VOUT
XI0 VIN n1 VDD VSS INVERTER
XI1 n1 VOUT VDD VSS INVERTER
C0 VOUT VSS capacitor
.ends hiertok
"""


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_hierarchical_cells_keep_source_model_tokens(tmp_path):
    """Found on the test split (ag_393): cells of a hierarchical design are drawn from the hierarchy view, which lost
    the bare source tokens ('nmos4', 'capacitor'); Netgen against the original deck then mismatched."""
    from n2s.engineer.design import run_design
    deck = tmp_path / "hiertok.sp"
    deck.write_text(HIER_DECK, encoding="utf-8")
    r = run_design(deck, tmp_path / "out", "rules", log=lambda *a: None)
    assert r["electrical_ok"], r["cell_records"]
    for cell, cr in r["cell_records"].items():
        assert "Netgen MATCH vs original deck" in str(cr["lvs"]), (cell, cr["lvs"])
    net = (tmp_path / "out/cells/INVERTER/final/xschem_netlist.spice").read_text()
    assert "nmos4" in net and "pmos4" in net


def test_netgen_mismatch_against_the_original_deck_is_not_overruled(tmp_path):
    """The normalized export shares the parser's view of the deck (a dropped token passes it): diagnosis only."""
    from n2s.engineer.loader import load_deck
    from n2s.xs.verify import netgen_check
    deck = tmp_path / "inv.sp"
    deck.write_text(".subckt inv a q vdd vss\nM0 q a vdd vdd pmos4\nM1 q a vss vss nmos4\n.ends inv\n")
    c = load_deck(deck)["circuit"]
    drawn = ".subckt inv a q vdd vss\nM0 q a vdd vdd pmos\nM1 q a vss vss nmos\n.ends\n"
    r = netgen_check(drawn, c, deck, tmp_path, cell="inv")
    if r["verdict"] in ("UNAVAILABLE", "SKIPPED"):
        pytest.skip("netgen not available")
    assert r["verdict"] != "MATCH" and r["reference"] == "original deck"


def test_name_bound_check_compares_dropped_model_tokens(tmp_path):
    """Black-box designs have no Netgen verdict: the name-bound check itself must see 'nmos4' written as 'nmos'."""
    from n2s.eda.xschem import parse_xschem_netlist
    from n2s.engineer.loader import _keep_bare_models, load_deck
    from n2s.xs.verify import compare
    deck = tmp_path / "tok.sp"
    deck.write_text(".subckt tok a q vdd vss\nM0 q a vdd vdd pmos4\nM1 q a vss vss nmos4\nC0 q vss capacitor\n"
                    ".ends tok\n")
    c = load_deck(deck)["circuit"]
    good = ".subckt tok a q vdd vss\nM0 q a vdd vdd pmos4\nM1 q a vss vss nmos4\nC0 q vss capacitor\n.ends\n"
    for text, ok in ((good, True), (good.replace("nmos4", "nmos"), False), (good.replace(" capacitor", ""), False)):
        cx = parse_xschem_netlist(text, None)
        _keep_bare_models(cx, text)
        assert compare(c, cx)["ok"] is ok, compare(c, cx)["issues"]


def test_drawn_tokens_are_read_by_the_emitted_names(tmp_path):
    """Found on the test split (RF decks): xschem writes 'Mxm44<1>' as 'Mxm44_1_' and a flattened 'xi29/Rxr3' as
    'R.xi29.Rxr3'; reading the drawn tokens by the source name falsely reported every token as missing."""
    from n2s.eda.xschem import parse_xschem_netlist
    from n2s.engineer.loader import load_deck
    from n2s.xs.verify import _attach_drawn_tokens, compare
    deck = tmp_path / "emit.sp"
    deck.write_text(".subckt rr a b\nRxr3 a b resistor l=6e-6 w=1e-6\n.ends rr\n"
                    ".subckt emit vdd vss in\nMxm44<1> vss in vss vss nmos lr=240e-9\nxi29 vdd in rr\n.ends emit\n")
    c = load_deck(deck)["circuit"]
    names = {d.name for d in c.devices}
    assert {"Mxm44<1>", "xi29/Rxr3"} <= names, names
    drawn = ".subckt emit vdd vss in\nMxm44_1_ vss in vss vss nmos lr=240e-9\n" \
            "R.xi29.Rxr3 vdd in resistor l=6e-6 w=1e-6\n.ends\n"
    from n2s.eda import names as N
    side = {"name_map": N.build_map(c, "xschem").__dict__}
    for text, ok in ((drawn, True), (drawn.replace(" resistor", ""), False)):
        cx = parse_xschem_netlist(text, side)
        _attach_drawn_tokens(cx, text, c, side)
        r = compare(c, cx)
        assert r["ok"] is ok and r.get("tokens_unchecked", 0) == 0, r


def test_xschem_auto_net_names_do_not_mislead_netgen(tmp_path):
    """Found on the test split (ag_406, ELK arm): unlabelled nets named net1..net6 by xschem collided with source
    names of other nets in a symmetric ring; Netgen reported a mismatch for an exact drawing."""
    from n2s.engineer.loader import load_deck
    from n2s.xs.verify import netgen_check
    deck = tmp_path / "ring.sp"
    deck.write_text(".subckt ring VDD VSS IB1 IB2 IB3\nR5 VDD net16 resistor\nR4 VDD net15 resistor\n"
                    "R3 VDD net9 resistor\nR2 VDD net11 resistor\nR1 VDD net8 resistor\nR0 VDD net6 resistor\n"
                    "M5 net15 net9 IB3 VSS nmos4\nM4 net16 net11 IB3 VSS nmos4\nM3 net11 net6 IB2 VSS nmos4\n"
                    "M2 net9 net8 IB2 VSS nmos4\nM1 net8 net15 IB1 VSS nmos4\nM0 net6 net16 IB1 VSS nmos4\n.ends ring\n")
    drawn = (".subckt ring VDD VSS IB1 IB2 IB3\nR5 VDD net6 resistor\nR4 VDD net5 resistor\nR3 VDD net4 resistor\n"
             "R2 VDD net3 resistor\nR1 VDD net2 resistor\nR0 VDD net1 resistor\nM5 net5 net4 IB3 VSS nmos4\n"
             "M4 net6 net3 IB3 VSS nmos4\nM3 net3 net1 IB2 VSS nmos4\nM2 net4 net2 IB2 VSS nmos4\n"
             "M1 net2 net5 IB1 VSS nmos4\nM0 net1 net6 IB1 VSS nmos4\n.ends\n")
    r = netgen_check(drawn, load_deck(deck)["circuit"], deck, tmp_path, cell="ring")
    if r["verdict"] in ("UNAVAILABLE", "SKIPPED"):
        pytest.skip("netgen not available")
    assert r["verdict"] == "MATCH", r


def test_mos_text_leaves_every_pin_escape_free():
    """Found on the test split (SC DC-DC converter): the text of a 4-terminal switch glyph covered its bulk pin
    (the 4-terminal label shift applied to nmos4/pmos4 only), so no switch bulk could reach its rail."""
    from n2s.realize import _label_box
    from n2s.schematic import Inst
    from n2s.symbols import LIB
    for name in ("nmos3", "pmos3", "nmos4", "pmos4", "nmos_sw3", "pmos_sw3", "nmos_sw4", "pmos_sw4"):
        sym = LIB[name]
        for flip in (False, True):
            inst = Inst(id="dev_M1", sym=sym, x=200, y=200, flipH=flip, label="M1\nw=1u l=1u\nnf=2", role="device")
            x0, y0, x1, y1 = _label_box(inst)
            for role in sym.pins:
                px, py = sym.pin(role, inst.x, inst.y, flipH=flip)
                if py <= inst.y:                              # drain / source corners leave vertically
                    seg = (px, py - 30, px, py)
                elif py >= inst.y + sym.h:
                    seg = (px, py, px, py + 30)
                elif px <= inst.x:
                    seg = (px - 30, py, px, py)
                else:
                    seg = (px, py, px + 30, py)
                hit = seg[0] <= x1 and seg[2] >= x0 and seg[1] <= y1 and seg[3] >= y0
                assert not hit, (name, flip, role, (x0, y0, x1, y1), seg)


def test_device_tied_to_one_rail_at_both_ends_is_drawn(tmp_path):
    """Found on the test split (RF mixer, LNA, oscillator: dummies tied to vdd at both ends): the stub glyph for the
    second terminal faced away from its pin, the wire could not wrap around it and no rung certified."""
    from n2s.engineer.engine import Engine
    from n2s.engineer.plan import validate
    deck = tmp_path / "rail2.sp"
    deck.write_text(".subckt rail2 vdd vss in out\nM1 out in vss vss nmos w=1u l=1u\nR1 vdd out 1k\n"
                    "Mdum vdd in vdd vdd pmos w=1u l=1u\nRdum vdd vdd resistor l=6e-6 w=1e-6\n.ends rail2\n")
    eng = Engine(deck, "rail2")
    d = eng.draw_plan(validate({}, eng.c, rails=eng.rails))
    assert d.verified and d.rung < 100, (d.verified, d.rung)


def test_bus_indexed_device_names_survive_the_engine_certificate(tmp_path):
    """Found on the test split (RF mixer: Mxm44<1> .. Mxm44<8>): the device name entered the HTML label through a
    placeholder, '<1>' read back as a tag, the names no longer bound and no candidate could be certified."""
    from n2s.drawio import read_drawio, to_drawio
    from n2s.engineer.engine import Engine
    from n2s.engineer.plan import validate
    from n2s.extract import extract
    deck = tmp_path / "br.sp"
    deck.write_text(".subckt br vdd vss in out\nMa<1> out in vss vss nmos w=1u l=1u\n"
                    "Ma<2> out in vss vss nmos w=1u l=1u\nR1 vdd out 1k\n.ends br\n")
    eng = Engine(deck, "br")
    d = eng.draw_plan(validate({}, eng.c, rails=eng.rails))
    assert d.verified and d.rung == 0, (d.verified, d.rung)
    ext, _ = extract(read_drawio(to_drawio(d.sch)))
    assert {"Ma<1>", "Ma<2>"} <= {x.name for x in ext.devices}
