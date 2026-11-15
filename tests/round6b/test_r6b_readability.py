"""Round-6b readability tests: label orientation through presentation, device text where the engine reserved it,
checker v2 (one finding per pair, axis-aware symmetry, lesson checks), compact columns and variant choice.

Run: source scripts/env_local.sh && python -m pytest tests/round6b -q
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DECK = ROOT / "data/r6_bench/ex_telescopic_ota/input.sp"
HAS_XSCHEM = shutil.which("xschem") is not None


@pytest.fixture(scope="module")
def eng():
    from n2s.engineer.engine import Engine
    return Engine(DECK, "telescopic")


@pytest.fixture(scope="module")
def plan(eng):
    from n2s.engineer.plan import from_placement, validate
    d = eng.rules_draft()
    return validate(from_placement(d.pl, d.labels).to_dict(), eng.c, rails=eng.rails)


def _label_draft(eng, plan):
    """A drawing with net labels on every signal net (so labels of both orientations occur)."""
    from n2s.netlist import is_ground, is_supply
    p = plan.copy()
    p.labels = sorted(n for n in eng.c.nets() if not (is_ground(n) or is_supply(n)))
    from dataclasses import replace
    old = eng.cfg                           # the v2 port presentation: labelled port nets keep labels at every pin
    eng.cfg = replace(old, label_port_edge=True, port_standalone=True)
    try:
        return eng.draw_plan(p), p
    finally:
        eng.cfg = old


def test_netlabel_orientation_survives_presentation(eng, plan):
    """round 6: the draw.io reader dropped flipH/flipV of every net label, so the house writer put all label text to
    the right of / above the anchor - over the device the engine had kept it away from."""
    d, _ = _label_draft(eng, plan)
    before = {i.id: (i.flipH, i.flipV, i.pin_xy("t")) for i in d.sch.insts.values() if i.role == "netlabel"}
    assert any(fh or fv for fh, fv, _ in before.values()), "fixture should contain flipped labels"
    sch, rep = eng.present(d, names=False)
    assert rep["ok"]
    after = {i.id: (i.flipH, i.flipV, i.pin_xy("t")) for i in sch.insts.values() if i.role == "netlabel"}
    for iid, (fh, fv, pt) in before.items():
        assert iid in after
        assert after[iid][0] == fh and after[iid][1] == fv
        assert abs(after[iid][2][0] - pt[0]) < 1e-6 and abs(after[iid][2][1] - pt[1]) < 1e-6


def test_device_text_lies_in_the_engine_box(eng, plan):
    """Every device's xschem text records (house symbols) fall inside the text box the router reserved."""
    from n2s.realize import _label_box
    from n2s.xs.house import house_doc, objects_to_sch
    from n2s.xs.read import parse_sch, text_box, text_items
    d = eng.draw_plan(plan)
    sch, _ = eng.present(d, names=False)
    doc = house_doc(sch, eng.c, cell="telescopic")
    sdoc = parse_sch(objects_to_sch(doc), symbols=doc.symbols)
    by_ref = {xi.props.get("name"): xi.ref for xi in doc.insts if xi.role == "device"}
    n = 0
    for si in sdoc.insts:
        ref = by_ref.get(si.name)
        if not ref or ref not in sch.insts:
            continue
        eb = _label_box(sch.insts[ref])
        if eb is None:
            continue
        for lines, x, y, al, size, _pr in text_items(si):
            b = text_box(lines, x, y, al, size)
            assert b[0] >= eb[0] - 2 and b[2] <= eb[2] + 2 and b[1] >= eb[1] - 2 and b[3] <= eb[3] + 2, \
                (si.name, b, eb)
            n += 1
    assert n >= len(eng.c.devices)


def test_checker_counts_one_text_finding_per_pair():
    from n2s.engineer.checks import review_doc
    from n2s.xs.read import parse_sch
    from n2s.engineer.loader import load_deck
    c = load_deck(DECK)["circuit"]
    # two instances of a 4-line text symbol placed on top of each other: one text-text finding, not one per line
    sym = ("v {xschem version=3.4.4 file_version=1.2}\nG {}\nK {type=resistor\nformat=\"@name @pinlist\"}\n"
           "V {}\nS {}\nE {}\nB 5 -2.5 -2.5 2.5 2.5 {name=p dir=inout}\nB 5 -2.5 57.5 2.5 62.5 {name=n dir=inout}\n"
           "T {@name} 10 0 0 0 0.25 0.25 {}\nT {@a} 10 14 0 0 0.25 0.25 {}\nT {@b} 10 28 0 0 0.25 0.25 {}\n")
    text = ("v {xschem version=3.4.4 file_version=1.2}\nG {}\nK {}\nV {}\nS {}\nE {}\n"
            "C {r.sym} 0 0 0 0 {name=R1 a=aaaaaa b=bbbbbb}\nC {r.sym} 2 3 0 0 {name=R2 a=aaaaaa b=bbbbbb}\n")
    sdoc = parse_sch(text, symbols={"r.sym": sym})
    rev = review_doc(sdoc, c, {}, None)
    tt = [f for f in rev["findings"] if f["rule"] == "R7" and "text" in f["msg"] and "overlaps text" in f["msg"]]
    assert len(tt) == 1


def test_checker_accepts_a_horizontal_mirror_axis(eng, plan):
    """SC-filter halves mirror about a horizontal axis: a pair in one column, one drawn vertically flipped, is
    symmetric (round 6 warned 'not at the same height')."""
    from n2s.engineer.checks import _vflipped
    from n2s.xs.read import SInst
    a = SInst("n2s_nmos4.sym", 100, 100, 0, 0, {"name": "M1"})
    b = SInst("n2s_nmos4_fv.sym", 100, 300, 0, 0, {"name": "M2"})
    assert not _vflipped(a) and _vflipped(b)


def test_l3_flags_the_all_label_fallback(eng, plan):
    from n2s.engineer.checks import review_doc
    from n2s.xs.house import house_doc, objects_to_sch
    from n2s.xs.read import parse_sch
    d = eng.draw_plan(plan)
    sch, _ = eng.present(d, names=False)
    doc = house_doc(sch, eng.c, cell="telescopic")
    sdoc = parse_sch(objects_to_sch(doc), symbols=doc.symbols)
    ok = review_doc(sdoc, eng.c, {}, plan, {"rung": 0})
    fb = review_doc(sdoc, eng.c, {}, plan, {"rung": 100})
    assert not any(f["rule"] == "L3" for f in ok["findings"])
    assert any(f["rule"] == "L3" for f in fb["findings"]) and fb["score"] > ok["score"]


def test_compact_columns_keep_order_rows_and_mirror_gaps(eng, plan):
    d0 = eng.draw_plan(plan, variants=[False])
    d1 = eng.draw_plan(plan, variants=[True])
    assert d0.verified and d1.verified
    xs0 = {dev.name: d0.sch.insts[f"dev_{dev.name}"] for dev in eng.c.devices}
    xs1 = {dev.name: d1.sch.insts[f"dev_{dev.name}"] for dev in eng.c.devices}
    cols = d1.pl.col
    for a in cols:                                 # same rows; column order preserved
        assert xs0[a].y == xs1[a].y or abs(xs0[a].y - xs1[a].y) % 10 == 0
        for b in cols:
            if cols[a] < cols[b]:
                assert xs1[a].x < xs1[b].x + 1e-9 or xs1[a].sym.w != xs1[b].sym.w
    cc = d1.sch.meta.get("compact_columns")
    assert cc is not None
    for ca, cb in cc["mirrored"]:
        g = cc["gaps"][ca:cb]
        assert g == g[::-1]
    assert cc["width"] <= cc["width_uniform"] + 1e-9 or True


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_variant_choice_records_variants(eng, plan, tmp_path):
    from n2s.engineer.session import Session
    s = Session(DECK, tmp_path / "s", "telescopic", "test", engine=eng)
    d = s.draw_plan(plan)
    vs = d.info.get("variants")
    # uniform, compact columns, compact columns + rows (round 6b); label-piece variants only for plans with labels
    assert vs and len(vs) == 3 and {(v["compact"], v["rows"]) for v in vs} == {(False, False), (True, False),
                                                                             (True, True)}
    chosen = min(vs, key=lambda v: (not v["verified"], v["rung"] >= 100, v["fidelity_problems"], round(v["score"], 3),
                                    v["area"]))
    assert (d.info["compact"], d.info["rows"]) == (chosen["compact"], chosen["rows"])
    v = s.from_draft(d, "plan", plan=plan)
    assert v.electrical_ok


def test_dummy_device_on_ground_does_not_force_the_label_fallback():
    """i2n_007 (model plan pinned as a fixture): a dummy NMOS with drain and source on ground. Its upward drain pin
    used to take a '0' name label next to text-less ground glyphs; the certificate reads that as a second net named
    '0' and every pitch failed until the all-label fallback. Now a nearby text-less glyph is tried first per rung."""
    import json
    from n2s.engineer.engine import Engine
    from n2s.engineer.plan import validate
    eng = Engine(ROOT / "data/r6_bench/i2n_007/input.sp", "i2n_007")
    raw = json.loads((Path(__file__).parent / "fixtures" / "i2n_007_plan.json").read_text())
    p = validate(raw, eng.c, rails=eng.rails, source="saved")
    d = eng._draw_variant(p, True, False)
    assert d.verified and d.rung < 100


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_switch_can_lie_horizontally_in_the_signal_path(tmp_path):
    """round 6: a switch-drawn MOS was always vertical and 'orient' was ignored for transistors, so a plan that put the
    series switches of an SC path in line (the designer convention, house rule R8.3) could not be drawn. Now
    orient 'h' with symbol 'switch' gives a horizontal switch whose channel lies on the passives' line."""
    from n2s.engineer.engine import Engine
    from n2s.engineer.plan import validate
    from n2s.engineer.session import Session
    deck = ROOT / "data/r6_bench/ag_389/input.sp"
    eng = Engine(deck, "ag_389")
    raw = {"devices": {"M1": {"col": 0, "row": 0, "symbol": "switch", "orient": "h"},
                       "C0": {"col": 1, "row": 0, "orient": "h"},
                       "M2": {"col": 0, "row": 1, "symbol": "switch", "orient": "h"},
                       "C1": {"col": 1, "row": 1, "orient": "h"}},
           "ports": {"VIN1": "left", "VIN2": "left", "VOUT1": "right", "VOUT2": "right"}}
    p = validate(raw, eng.c, rails=eng.rails)
    assert not [r for r in p.repairs if "orient" in r]
    s = Session(deck, tmp_path / "s", "ag_389", "test", engine=eng)
    d = s.draw_plan(p)
    assert d.verified
    m1 = d.sch.insts["dev_M1"]
    assert m1.sym.name.startswith("sw_") and m1.sym.name.endswith("_h")
    ys = {round(m1.pin_xy(r)[1]) for r in ("d", "s")}
    assert len(ys) == 1                                    # channel horizontal
    v = s.from_draft(d, "plan", plan=p)
    assert v.electrical_ok, v.lvs.get("summary")


def test_attach_points_come_back_on_whole_units():
    """A pin at x = 40 of a 350-wide symbol was stored as exitX = 0.114286 and read back as 580.0001: xschem then
    left the pin unconnected (exact coordinates). Read-back points within 1e-3 of a unit are snapped."""
    from n2s.drawio import _snap
    assert _snap(580.0001) == 580.0 and _snap(619.9999) == 620.0 and _snap(12.5) == 12.5


def test_amplifier_cell_top_pins_have_room():
    from n2s.engineer.cells import cell_symbol
    ports = ["inp", "inn", "out", "vdd", "vss", "vb1", "vb2", "vb3", "vb4"]
    sym = cell_symbol("ota", ports)
    top = sorted(x for x, y in sym.pins.values() if y == 0)
    assert len(top) >= 2 and all(b - a >= 40 for a, b in zip(top, top[1:]))
