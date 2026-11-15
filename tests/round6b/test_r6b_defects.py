"""Round-6b dev-audit defect fixes (scratchpad diagnosis workflow): ports on the outer contour, labelled port nets,
label pieces, text geometry (gap, mirrored boxes, cell text), compact rows, the pitch ladder, certificate false alarms
(unconnected declared pins, drawn grandchild cells) and checker v3.

Run: source scripts/env_local.sh && python -m pytest tests/round6b -q
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "data/r6_bench"
FIX = Path(__file__).parent / "fixtures"
HAS_XSCHEM = shutil.which("xschem") is not None


def _plan(eng, name):
    from n2s.engineer.plan import validate
    return validate(json.load(open(FIX / name)), eng.c, rails=eng.rails)


def test_label_boxes_mirror_with_flip():
    """The house writer draws a flipped instance's text from one symbol file (anchor computed unflipped): every device
    text box the engine reserves must be the mirror image of the unflipped one (round 6: one-line vertical passives
    reserved the right side while the text was drawn on the left)."""
    from n2s.realize import _label_box
    from n2s.schematic import Inst
    from n2s.symbols import LIB
    for name, sym in LIB.items():
        for label in ("R4", "M14\nnmos w=1u\nl=1u"):
            a = Inst(id="a", sym=sym, x=0, y=0, role="device", label=label)
            b = Inst(id="b", sym=sym, x=0, y=0, flipH=True, role="device", label=label)
            ba, bb = _label_box(a), _label_box(b)
            if ba is None:
                continue
            w = sym.w
            mirrored = (w - ba[2], ba[1], w - ba[0], ba[3])
            assert all(abs(p - q) < 1e-6 for p, q in zip(bb, mirrored)), (name, label, ba, bb)


def test_side_text_keeps_the_text_gap():
    from n2s.realize import TEXT_GAP, _label_box, round6_text_geometry
    from n2s.schematic import Inst
    from n2s.symbols import LIB
    i = Inst(id="m", sym=LIB["nmos3"], x=100, y=100, role="device", label="M1")
    assert _label_box(i)[0] == 100 + LIB["nmos3"].w + TEXT_GAP
    with round6_text_geometry():                 # the rule search selects under the round-6 geometry
        assert _label_box(i)[0] == 100 + LIB["nmos3"].w + 2
    assert _label_box(i)[0] == 100 + LIB["nmos3"].w + TEXT_GAP


@pytest.fixture(scope="module")
def dtail():
    from n2s.engineer.engine import Engine
    return Engine(BENCH / "ex_double_tail_sense_amplifier/input.sp")


def test_labelled_port_net_gets_labels_at_every_pin_and_a_wired_pin(dtail):
    """A clock drawn by labels: a label at every pin; round 6b v3 (blind audit: readers object to port pins that
    stand alone and reach the net only by name) - the port pin is WIRED to one of the pieces (v2: alone at the
    edge, 'label_ports_edge'; still drawn with label_port_edge=True)."""
    from dataclasses import replace
    d = dtail.draw_plan(_plan(dtail, "ex_double_tail_plan.json"))
    assert d.verified
    assert "CLK" not in d.sch.meta.get("label_ports_edge", [])
    assert "CLK" in d.sch.meta.get("label_ports_kept", []) + d.sch.meta.get("label_merged", []) or \
        any(i.role == "port" and (i.net or i.label) == "CLK" for i in d.sch.insts.values())
    old = dtail.cfg
    try:
        dtail.cfg = replace(old, label_port_edge=True, port_standalone=True)
        d2 = dtail.draw_plan(_plan(dtail, "ex_double_tail_plan.json"))
        assert "CLK" in d2.sch.meta.get("label_ports_edge", [])
    finally:
        dtail.cfg = old
    pins = sum(1 for dev in dtail.c.devices for n in dev.pins.values() if n == "CLK")
    labs = [i for i in d.sch.insts.values() if i.role == "netlabel" and (i.net or i.label) == "CLK"]
    assert 1 <= len(labs) <= pins          # v3: the piece wired to the port pin needs no label


def test_label_pieces_wire_neighbouring_pins():
    """i2n_039: the plan labels net7 and net6; pins on neighbouring slots are wired and labelled once per piece."""
    from n2s.engineer.engine import Engine
    eng = Engine(BENCH / "i2n_039/input.sp")
    plan = _plan(eng, "i2n_039_plan.json")
    d = eng._draw_variant(plan, True, False)
    m = d.sch.meta
    assert m.get("label_pieces") or m.get("label_merged")
    for net in ("net7", "net6"):
        pins = sum(1 for dev in eng.c.devices for n in dev.pins.values() if n == net)
        labs = sum(1 for i in d.sch.insts.values() if i.role == "netlabel" and (i.net or i.label) == net)
        assert labs < pins
    d0 = eng._draw_variant(plan, True, False, pieces=False)       # the per-pin form is still available
    assert sum(1 for i in d0.sch.insts.values() if i.role == "netlabel") > \
        sum(1 for i in d.sch.insts.values() if i.role == "netlabel")


def test_compact_rows_shrink_the_telescopic_stack():
    from n2s.engineer.engine import Engine
    eng = Engine(BENCH / "ex_telescopic_ota/input.sp")
    plan = _plan_from_rules(eng)
    a = eng._draw_variant(plan, True, True)
    b = eng._draw_variant(plan, True, True, rows=True)
    ha = max(i.y + i.sym.h for i in a.sch.insts.values() if i.role == "device")
    hb = max(i.y + i.sym.h for i in b.sch.insts.values() if i.role == "device")
    assert b.verified and hb <= ha and "compact_rows" in b.sch.meta


def test_unconnected_declared_pins_are_drawn_and_certified():
    """sc_cmfb declares vdd / vss but its devices use vdd! and 0: the engine draws them as standalone pins in the
    interface column, so the certificate sees every declared pin (round 6b before: RailMissing at every pitch, the
    drawing delivered uncertified at the widest pitch)."""
    from n2s.engineer.engine import Engine
    eng = Engine(BENCH / "cdb_lfa_telescopic_ota_fully_differential_sc_cmfb/input.sp")
    plan = _plan_from_rules(eng)
    d = eng._draw_variant(plan, True, False)
    assert {"vdd", "vss"} <= set(d.sch.meta.get("unconnected_ports", []))
    assert d.verified and d.rung == 0


def _plan_from_rules(eng):
    from n2s.engineer.plan import from_placement, validate
    d = eng.rules_draft()
    return validate(from_placement(d.pl, d.labels).to_dict(), eng.c, rails=eng.rails)


def test_cell_view_marks_drawn_grandchildren():
    from n2s.engineer.design import cell_views
    views = {cell: v for cell, _top, v in cell_views(BENCH / "cdb_wl_double_tail_sense_amplifier/input.sp")}
    top = views["double_tail_sense_amplifier"]
    assert all(getattr(sd, "drawn", False) for sd in top.subckts.values())


def test_checker_v3_sees_text_on_leads_under_the_round6_geometry():
    """The device-text clearance rule fires on the round-6 2-unit gap and not on the current geometry."""
    from n2s.engineer.engine import Engine
    from n2s.engineer.session import Session
    from n2s.realize import round6_text_geometry
    import tempfile
    eng = Engine(BENCH / "ex_telescopic_ota/input.sp")
    plan = _plan_from_rules(eng)
    with tempfile.TemporaryDirectory() as td:
        s = Session(BENCH / "ex_telescopic_ota/input.sp", Path(td) / "s", "telescopic", "test", engine=eng)
        with round6_text_geometry():
            d_old = eng._draw_variant(plan, True, False)
            rev_old = s.score_draft(d_old, plan)
        d_new = eng._draw_variant(plan, True, False)
        rev_new = s.score_draft(d_new, plan)
    kinds = lambda r: [f.get("kind") for f in r["findings"] if f["rule"] == "R7"]   # noqa: E731
    assert "device_text_clearance" in kinds(rev_old)
    assert "device_text_clearance" not in kinds(rev_new)


def test_rollback_feedback_separates_clocks_and_hides_advice_without_rules():
    from n2s.engineer.feedback import _fidelity_text
    t = _fidelity_text({"label_rollbacks": ["clk", "nb1"]})
    clk_part = [p for p in t.split("; ") if "clk" in p][0]
    nb_part = [p for p in t.split("; ") if "nb1" in p][0]
    assert "wires are preferred" not in clk_part and "not honoured" in clk_part
    assert "wires are preferred" in nb_part
    assert "wires are preferred" not in _fidelity_text({"label_rollbacks": ["nb1"]}, rules=False)


def test_brief_hints_pair_the_halves_of_an_sc_filter_not_its_switches():
    """dev M5: the recognizer called a phi1 and a phi2 switch sharing a node a 'differential pair' and the model
    mirrored the wrong devices; the brief now drops switch-only pairs and pairs devices by the circuit's mirror
    symmetry about its differential ports."""
    from n2s.engineer.analysis import port_pairs, port_symmetry, switch_devices
    from n2s.engineer.design import cell_views
    views = {cell: v for cell, _t, v in cell_views(BENCH / "ex_switched_capacitor_filter/input.sp")}
    c = views["switched_capacitor_filter"]
    pp = {frozenset(x) for x in port_pairs(c.nets())}
    assert {frozenset(("vinn", "vinp")), frozenset(("voutn", "voutp"))} <= pp
    pairs, _ = port_symmetry(c, {"vdd", "vss", "agnd"})
    assert {("m0", "m14"), ("m11", "m3"), ("m10", "m7"), ("m12", "m6"), ("c0", "c4")} <= set(pairs)
    sw = switch_devices(c)
    assert "m0" in sw and not any(set(p) == {"m0", "m3"} for p in pairs)
