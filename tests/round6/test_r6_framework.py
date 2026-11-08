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
