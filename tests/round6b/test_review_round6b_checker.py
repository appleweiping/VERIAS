"""Round-6b code review, group B (house checker and house writer): the confirmed findings and their fixes.

  1  net labels hung on a loop (on the tree, or on a T-stub) neither hide a wire beyond the rails nor shrink its detour
  9  metric 'labels' counts what the score charges; bulk-only ties are 'bulk_labels'
 10  the beyond-rails frame is the rail glyphs AND the device bodies; a pin on the frame is there
 11  one clock predicate (recognize.clock_like) for the engine's label pieces and the checker's R6 exemptions
 12  cell pin names are written rounded away from the line they clear; the checker tolerates the 0.1 resolution
 13  wired pieces of a saved file are named by labels / ports / rails, else by the net all device pins agree on
 14  the R7.3 empty region is the largest one of at least EMPTY_MIN (a larger thin band does not hide it)
 19  the cards code block clears the drawn bulk-default note under the legend
 21  pin names on a triangle's slanted edge (and a left/right pair on a box row) never run into each other
 25  R3: the single device of a core (tail) sits on its pair's axis; parallel copies may straddle it
 31  the module docstring states the v3 score

Run: source scripts/env_local.sh && python -m pytest tests/round6b/test_review_round6b_checker.py -q
"""
from __future__ import annotations

import dataclasses
import math
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "data/r6_bench"
FIX = Path(__file__).parent / "fixtures"
HEAD = "v {xschem version=3.4.4 file_version=1.2}\nG {}\n"
VDD = HEAD + "K {type=label}\nV {}\nS {}\nE {}\nL 4 -10 -20 10 -20 {}\nB 5 -2.5 -2.5 2.5 2.5 {name=p dir=inout}\n"
LAB = HEAD + "K {type=label}\nV {}\nS {}\nE {}\nB 5 -2.5 -2.5 2.5 2.5 {name=p dir=inout}\n"
RES = HEAD + ("K {type=resistor\nformat=\"@name @pinlist @value\"}\nV {}\nS {}\nE {}\nL 4 0 0 0 40 {}\n"
              "B 5 -2.5 -2.5 2.5 2.5 {name=p dir=inout}\nB 5 -2.5 37.5 2.5 42.5 {name=n dir=inout}\n")
NMOS = HEAD + ("K {type=nmos\nformat=\"@name @pinlist nmos\"}\nV {}\nS {}\nE {}\nL 4 20 0 20 60 {}\nL 4 0 30 14 30 {}\n"
               "B 5 17.5 -2.5 22.5 2.5 {name=d dir=inout}\nB 5 -2.5 27.5 2.5 32.5 {name=g dir=inout}\n"
               "B 5 17.5 57.5 22.5 62.5 {name=s dir=inout}\n")
SYMS = {"n2s_vdd.sym": VDD, "n2s_lab.sym": LAB, "res.sym": RES, "nmos.sym": NMOS}


def _sch(wires, insts=""):
    """A saved-file-like drawing: wires WITHOUT lab= (xschem saves them as {}), instances as given."""
    ws = "".join(f"N {x1} {y1} {x2} {y2} {{}}\n" for x1, y1, x2, y2 in wires)
    return HEAD + "K {}\nV {}\nS {}\nE {}\n" + ws + insts


def _deck(tmp_path, name, lines):
    p = tmp_path / f"{name}.sp"
    p.write_text(f".subckt {name} {lines[0]}\n" + "\n".join(lines[1:]) + f"\n.ends {name}\n.end\n", encoding="utf-8")
    return p


def _circuit(tmp_path, name, lines):
    from n2s.engineer.loader import load_deck
    return load_deck(_deck(tmp_path, name, lines))["circuit"]


def _routing(text, c=None, dev_i=None):
    from n2s.engineer.checks import _routing_findings
    from n2s.xs.read import parse_sch
    doc = parse_sch(text, symbols=SYMS)
    F, cost, m = _routing_findings(doc, doc.insts, c=c, dev_i=dev_i)
    return F, m, doc


def _kind(F, kind):
    return [f for f in F if f.get("kind") == kind]


# ------------------------------------------------------------------------------------------------ 1 / 10
# two resistors whose top pins (y=50) are joined by a U over the supply glyph (top at y=-20)
LOOP = [(100, 50, 100, -60), (100, -60, 200, -60), (200, -60, 200, 50)]
TWO_R = ("C {res.sym} 100 50 0 0 {name=R1}\nC {res.sym} 200 50 0 0 {name=R2}\n"
         "C {n2s_vdd.sym} 300 0 0 0 {name=l1 lab=VDD}\n")


def test_a_label_hung_on_a_loop_does_not_hide_it():
    F, m, _ = _routing(_sch(LOOP, TWO_R))
    assert len(_kind(F, "beyond_rails")) == 1
    assert [f["msg"] for f in _kind(F, "detour")][0].endswith("(a 220 detour)")
    # a node-name label ON the loop (wire interior) and one at the end of a 10-unit T-stub
    on = _sch(LOOP, TWO_R + "C {n2s_lab.sym} 150 -60 0 0 {name=n1 lab=e}\n")
    stub = _sch(LOOP + [(150, -60, 150, -70)], TWO_R + "C {n2s_lab.sym} 150 -70 0 0 {name=n1 lab=e}\n")
    for text in (on, stub):
        F, m, _ = _routing(text)
        assert [f["where"] for f in _kind(F, "beyond_rails")] == [["e"]]        # named by its label (finding 13)
        det = _kind(F, "detour")
        assert len(det) == 1 and det[0]["msg"].endswith("(a 220 detour)"), det    # the stub is no excess either
        assert m["detour_px"] == pytest.approx(220)


def test_a_label_ending_a_stub_from_a_device_pin_stays_a_terminal():
    # a net drawn in label pieces: R1.p -> 30 units -> label; the label is the far end the wire must reach
    F, m, _ = _routing(_sch([(100, 50, 100, 20)], TWO_R + "C {n2s_lab.sym} 100 20 0 0 {name=n1 lab=e}\n"))
    assert m.get("detour_px", 0) == pytest.approx(0)


def test_beyond_rails_frame_includes_the_device_bodies():
    # the only supply glyph sits at mid-height (an op-amp's vdd pin): R1 above it, R2 below it
    insts = ("C {res.sym} 100 100 0 0 {name=R1}\nC {res.sym} 300 400 0 0 {name=R2}\n"
             "C {n2s_vdd.sym} 500 300 0 0 {name=l1 lab=VDD}\n")
    # (a) a wire over the glyph but below R1's top: no loop around the drawing
    F, _, _ = _routing(_sch([(300, 400, 300, 200), (300, 200, 600, 200)], insts))
    assert not _kind(F, "beyond_rails")
    # (b) R1's own top lead rising one grid step and turning: its pin is ON the frame
    F, _, _ = _routing(_sch([(100, 100, 100, 90), (100, 90, 300, 90), (300, 90, 300, 400)], insts))
    assert not _kind(F, "beyond_rails")
    # (c) a wire above every device body and glyph, none of its pins up there: a loop
    F, _, _ = _routing(_sch([(100, 140, 60, 140), (60, 140, 60, 60), (60, 60, 300, 60), (300, 60, 300, 400)], insts))
    assert len(_kind(F, "beyond_rails")) == 1 and "above the drawing" in _kind(F, "beyond_rails")[0]["msg"]


# ------------------------------------------------------------------------------------------------ 13
def test_a_wired_piece_is_named_by_the_net_its_pins_agree_on(tmp_path):
    from n2s.xs.read import parse_sch
    c = _circuit(tmp_path, "nm", ["a b g vss", "M1 a g b vss nmos", "R1 b vss 1k", "R2 a vss 1k"])
    # M1 drawn with its channel reversed (symbol pin d carries the device's source net b) and wired to R1.p (b),
    # with a 10-unit jog so the piece is named in a finding
    insts = "C {nmos.sym} 0 0 0 0 {name=M1}\nC {res.sym} 100 -40 0 0 {name=R1}\n"
    wires = [(20, 0, 20, -20), (20, -20, 60, -20), (60, -20, 60, -30), (60, -30, 100, -30), (100, -30, 100, -40)]
    doc = parse_sch(_sch(wires, insts), symbols=SYMS)
    dev_i = {i.name.lower(): i for i in doc.insts}
    F, _, _ = _routing(_sch(wires, insts), c=c, dev_i=dev_i)
    assert [f["where"] for f in _kind(F, "jog")] == [["b"]]           # round 6b named it after M1's IR drain 'a'
    # only M1's reversed drain on the piece (d or s: ambiguous) and a net label at its end: the label names it
    wires = wires[:4]
    lab = "C {nmos.sym} 0 0 0 0 {name=M1}\nC {n2s_lab.sym} 100 -30 0 0 {name=n1 lab=b}\n"
    doc = parse_sch(_sch(wires, lab), symbols=SYMS)
    F, _, _ = _routing(_sch(wires, lab), c=c, dev_i={"m1": doc.insts[0]})
    assert [f["where"] for f in _kind(F, "jog")] == [["b"]]


# ------------------------------------------------------------------------------------------------ 14
def test_largest_empty_finds_a_qualifying_quadrant_beside_a_larger_thin_band():
    from n2s.engineer.checks import EMPTY_MIN, _largest_empty
    boxes = [(x, y, x + 40, y + 60) for x in range(0, 1560, 80) for y in range(0, 1060, 100)
             if not (600 <= y < 800) and not (x >= 1120 and y < 400)]
    band = _largest_empty(boxes)
    assert band[3] < EMPTY_MIN[1]                                        # the larger band is too thin
    er = _largest_empty(boxes, min_wh=EMPTY_MIN)
    assert er is not None and er[2] >= EMPTY_MIN[0] and er[3] >= EMPTY_MIN[1] and er[0] >= 1080 and er[1] < 400
    assert _largest_empty(boxes, min_wh=(5000, 5000)) is None


# ------------------------------------------------------------------------------------------------ 9
def test_labels_metric_counts_charged_labels_and_bulk_ties_apart(tmp_path):
    from n2s.engineer.checks import findings_text, review_doc
    from n2s.engineer.engine import Engine
    from n2s.engineer.plan import validate
    from n2s.xs.house import house_doc, objects_to_sch
    from n2s.xs.read import parse_sch
    deck = _deck(tmp_path, "bo", ["VDD VSS A B", "R1 VDD A resistor", "R2 VDD B resistor", "M1 A B VSS nb nmos4",
                                  "M2 B A VSS nb nmos4"])
    eng = Engine(deck, "bo")
    plan = validate({"devices": {"R1": {"col": 0, "row": 0}, "R2": {"col": 2, "row": 0},
                                 "M1": {"col": 0, "row": 1, "gate": "left"},
                                 "M2": {"col": 2, "row": 1, "gate": "right"}}, "pairs": [["M1", "M2"]]},
                    eng.c, rails=eng.rails, source="saved")
    d = eng._draw_variant(plan, True, False)
    doc = house_doc(d.sch, eng.c, cell="t")
    rev = review_doc(parse_sch(objects_to_sch(doc), symbols=doc.symbols), eng.c, {"supply": ["VDD"], "ground": ["VSS"]})
    m = rev["metrics"]
    assert "nb" in m["label_nets"] and m["bulk_labels"] == 2 and m["labels"] == 0
    assert "0 net labels (+2 bulk ties)" in findings_text(rev)


# ------------------------------------------------------------------------------------------------ 11
AG389 = {"devices": {"C0": {"col": 1, "row": 0, "orient": "v", "up": "VOUT1"},
                     "C1": {"col": 1, "row": 1, "orient": "v", "up": "VOUT2"},
                     "M1": {"col": 0, "row": 0, "symbol": "switch", "orient": "h", "left": "VIN1"},
                     "M2": {"col": 0, "row": 1, "symbol": "switch", "orient": "h", "left": "VIN2"}},
         "labels": ["VCLK1"], "ports": {"VIN1": "left", "VIN2": "left", "VOUT1": "right", "VOUT2": "right",
                                        "VCLK1": "left"},
         "port_dirs": {"VIN1": "in", "VIN2": "in", "VOUT1": "out", "VOUT2": "out", "VCLK1": "in"},
         "pairs": [["M1", "M2"], ["C0", "C1"]], "spacing": "normal"}


def test_clock_like_is_one_predicate(tmp_path):
    from n2s.recognize import classify_port, clock_like
    c = _circuit(tmp_path, "ck", ["a b c VCLK1 en vss", "M1 a VCLK1 b vss nmos", "M2 b VCLK1 c vss nmos",
                                  "M3 a en c vss nmos", "R1 en vss 1k"])
    assert classify_port("VCLK1") == "other" and clock_like("clk_a")
    assert not clock_like("VCLK1", c)                                   # not by name, no switches given
    assert clock_like("VCLK1", c, None, {"M1", "M2"})                   # drives the gates of switches only
    assert not clock_like("VCLK1", c, None, {"M1"})                     # M2 is not drawn as a switch
    assert not clock_like("en", c, None, {"M1", "M2", "M3"})            # also on R1
    assert clock_like("en", c, {"en": "clk"}, ())                       # a declared clock class
    assert clock_like("VCLK1", c, None, {"M1", "M2"}, on=["M1"]) and not clock_like("VCLK1", c, None, {"M2"}, on=["M1"])


def test_checker_and_engine_agree_on_a_switch_clock():
    """ag_389: VCLK1 drives two switch gates only; the engine labels every pin (R6.1) and the checker no longer calls
    that a needless label."""
    from n2s.engineer.analysis import brief
    from n2s.engineer.checks import review_doc
    from n2s.engineer.engine import Engine
    from n2s.engineer.plan import validate
    from n2s.xs.house import house_doc, objects_to_sch
    from n2s.xs.read import parse_sch
    eng = Engine(BENCH / "ag_389/input.sp", "ag_389")
    plan = validate(AG389, eng.c, rails=eng.rails)
    d = eng._draw_variant(plan, True, False)
    assert d.verified
    # a label per separate piece; round 6b v3: a piece wired to the port pin needs none
    assert sum(i.role == "netlabel" and i.net == "VCLK1" for i in d.sch.insts.values()) >= 1
    facts = brief(eng, eng.deck.read_text(encoding="utf-8"))["data"]
    sch, _ = eng.present(d)
    doc = house_doc(sch, eng.c, cell=eng.cid)
    rev = review_doc(parse_sch(objects_to_sch(doc), symbols=doc.symbols), eng.c, facts, plan, {"rung": d.rung})
    assert not [f for f in rev["findings"] if f.get("kind") in ("needless_label", "label_island")]


# ------------------------------------------------------------------------------------------------ 12 / 21
def _sym_doc(sym):
    """The cell symbol as HouseWriter.subckt writes its graphics and pin names, placed once at the origin."""
    from n2s.xs.house import _pin_name_lines, _prim_lines
    from n2s.xs.read import parse_sch
    text = HEAD + "K {type=subcircuit\nformat=\"@name @pinlist @symname\"}\nV {}\nS {}\nE {}\n" + \
        "\n".join(_prim_lines(sym.prims) + _pin_name_lines(sym, list(sym.pins))) + "\n"
    return parse_sch(HEAD + "K {}\nV {}\nS {}\nE {}\nC {cell.sym} 0 0 0 0 {name=x1}\n", symbols={"cell.sym": text})


def _cell_syms():
    from n2s.engineer.cells import cell_symbol
    from n2s.engineer.design import cell_views
    out = {}
    for pair in ("cdb_lfa_switched_capacitor_filter", "cdb_wl_double_tail_sense_amplifier"):
        for cell, top, v in cell_views(BENCH / pair / "input.sp"):
            if not top:
                ports = [p.name for p in (v.interface.ports if getattr(v, "interface", None) else [])] or list(v.ports)
                out[cell] = cell_symbol(cell, ports, v)
    return out


def test_cell_pin_names_keep_three_units_after_rounding():
    from n2s.engineer.checks import TEXT_CLEAR, TEXT_TOL, _seg_box_dist
    from n2s.xs.read import text_box, text_items
    syms = _cell_syms()
    for cell in ("telescopic_ota", "common_centroid_np"):
        doc = _sym_doc(syms[cell])
        inst = doc.insts[0]
        segs = [(inst.t((x1, y1)), inst.t((x2, y2))) for x1, y1, x2, y2, _ in inst.sd.lines]
        names = [(ls, x, y, al, sz) for ls, x, y, al, sz, _ in text_items(inst)]
        assert names
        for ls, x, y, al, sz in names:
            d = min(_seg_box_dist(a, b, text_box(ls, x, y, al, sz)) for a, b in segs)
            assert d >= TEXT_CLEAR - 1e-6, (cell, ls, d)                # 2.98 before the review (voutn, vgnd)
    assert TEXT_CLEAR - TEXT_TOL == pytest.approx(2.95)                 # the checker tolerates the 0.1 resolution


def test_names_on_a_crowded_triangle_edge_do_not_run_together():
    from n2s.engineer.cells import cell_symbol
    from n2s.xs.house import _name_w, _pin_name_lines

    def boxes(sym):
        out = []
        for ln in _pin_name_lines(sym, list(sym.pins)):
            t, x, y, al, s = re.match(r"T \{(.*)\} (\S+) (\S+) 0 (\d) (\S+)", ln).groups()
            x, y, s, w = float(x), float(y), float(s), _name_w(t, float(s))
            out.append((t, (x - w if al == "1" else x, y, x if al == "1" else x + w, y + 1.2 * s * 48)))
        return out

    def meet(a, b):
        return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
    amp = cell_symbol("ota_x", ["inp", "inn", "out", "VBIASN1", "VBIASN2", "vbiasn_a", "vbiasn_b", "vdd", "vss"])
    box = cell_symbol("sr_latch", ["set_in", "reset_in", "q_out", "qb_out", "vdd", "vss"])
    assert amp.shape == "amp" and box.shape == "box"
    for sym, same_row in ((amp, False), (box, True)):       # box cell: the left and right names of one row
        bs = boxes(sym)
        assert len(bs) >= 4
        clash = [(a[0], b[0]) for k, a in enumerate(bs) for b in bs[k + 1:] if meet(a[1], b[1])
                 and (not same_row or a[1][1] == b[1][1])]
        assert not clash, (sym.name, clash)
        assert all(b[0] >= 10 for _t, b in bs)                         # inside the body's left side
    sizes = {ln.split("}")[0][3:]: float(ln.split()[-3]) for ln in _pin_name_lines(amp, list(amp.pins))}
    assert min(sizes.values()) >= 0.14 and sizes.get("vss", 0.2) == 0.2


# ------------------------------------------------------------------------------------------------ 19
def test_cards_clear_the_bulk_default_note(tmp_path):
    from n2s.engineer.engine import Engine
    from n2s.xs.house import house_doc
    deck = _deck(tmp_path, "sw_amp", [
        "vin vout clk vdd vss agnd", ".param wn=1u",
        ".param longparameter_name_for_the_bias_current_of_the_amplifier_core=1.234567e-6",
        "M1 vout vin agnd vss nmos w=wn l=1u", "M2 vout clk vdd vdd pmos w=2u l=1u",
        "M3 vin clk agnd vss nmos w=1u l=1u", "C1 vout agnd 1p", "M4 x1 vin vss vss nmos w=1u l=1u",
        "R1 x1 vdd 10k"])
    eng = Engine(deck, "sw_amp")
    sch, _ = eng.present(eng.rules_draft())
    alias = [i for i in sch.insts.values() if i.role == "alias" and "bulk =" in (i.label or "")]
    assert alias, "the deck draws a bulk-default declaration"
    doc = house_doc(sch, eng.c)
    notes = [xi for xi in doc.insts if xi.role == "note" and xi.ref == alias[0].id]
    code = [xi for xi in doc.insts if xi.role == "code"]
    assert notes and code
    a = alias[0]
    for xi in code:                                       # under the note, or beside the whole text stack
        assert xi.y >= a.y + a.sym.h or xi.x >= a.x + a.sym.w, (xi.x, xi.y, a.x, a.y, a.sym.w, a.sym.h)


# ------------------------------------------------------------------------------------------------ 25
OTA5 = ["VDD VSS VINP VINN VOUT VB", "M3 n1 n1 VDD VDD pmos4", "M4 VOUT n1 VDD VDD pmos4", "M1 n1 VINP t VSS nmos4",
        "M2 VOUT VINN t VSS nmos4", "M5 t VB VSS VSS nmos4"]
OTA5_COMMON = {"ports": {"VINP": "left", "VINN": "right", "VOUT": "right", "VB": "left"},
               "pairs": [["M1", "M2"], ["M3", "M4"]]}


def _plan_review(eng, plan):
    from n2s.engineer.analysis import brief
    from n2s.engineer.checks import review_doc
    from n2s.xs.house import house_doc, objects_to_sch
    from n2s.xs.read import parse_sch
    d = eng._draw_variant(plan, True, False)
    assert d.verified
    facts = brief(eng, eng.deck.read_text(encoding="utf-8"))["data"]
    sch, _ = eng.present(d)
    doc = house_doc(sch, eng.c, cell=eng.cid)
    return review_doc(parse_sch(objects_to_sch(doc), symbols=doc.symbols), eng.c, facts, plan, {"rung": d.rung})


def test_r3_tail_on_the_pair_axis(tmp_path):
    from n2s.engineer.engine import Engine
    from n2s.engineer.plan import validate
    eng = Engine(_deck(tmp_path, "ota5", OTA5), "ota5")
    adj = {"devices": {"M3": {"col": 0, "row": 0, "gate": "right"}, "M4": {"col": 1, "row": 0, "gate": "left"},
                       "M1": {"col": 0, "row": 1, "gate": "left"}, "M2": {"col": 1, "row": 1, "gate": "right"},
                       "M5": {"col": 0, "row": 2, "gate": "left"}}, **OTA5_COMMON}
    ctr = {"devices": {"M3": {"col": 0, "row": 0, "gate": "right"}, "M4": {"col": 2, "row": 0, "gate": "left"},
                       "M1": {"col": 0, "row": 1, "gate": "left"}, "M2": {"col": 2, "row": 1, "gate": "right"},
                       "M5": {"col": 1, "row": 2, "gate": "left"}}, **OTA5_COMMON}
    rev = _plan_review(eng, validate(adj, eng.c, rails=eng.rails))
    off = [f for f in rev["findings"] if f.get("kind") == "off_axis"]
    assert len(off) == 1 and off[0]["rule"] == "R3" and off[0]["severity"] == "warn" and "m5" in off[0]["where"]
    rev = _plan_review(eng, validate(ctr, eng.c, rails=eng.rails))
    assert not [f for f in rev["findings"] if f.get("kind") == "off_axis"]


def test_r3_parallel_tails_may_straddle_the_axis():
    """ex_double_tail_sense_amplifier: MTAIL_1 / MTAIL_2 are both on the recognizer's axis list; the house exemplar
    draws them as a mirrored pair about the input pair's axis - no off-axis finding."""
    import json
    from n2s.engineer.engine import Engine
    from n2s.engineer.plan import validate
    eng = Engine(BENCH / "ex_double_tail_sense_amplifier/input.sp")
    plan = validate(json.loads((FIX / "ex_double_tail_plan.json").read_text(encoding="utf-8")), eng.c, rails=eng.rails)
    rev = _plan_review(eng, plan)
    assert not [f for f in rev["findings"] if f.get("kind") == "off_axis"]


# ------------------------------------------------------------------------------------------------ 31
def test_checker_docstring_states_the_v3_score():
    import n2s.engineer.checks as CK
    doc = CK.__doc__
    for name in ("RT_CROSS", "RT_JOG", "RT_JGAP", "RT_XNODE", "RT_BEYOND", "RT_DETOUR", "RT_TAP", "ASPECT_MAX",
                 "bulk_labels"):
        assert name in doc and (name == "bulk_labels" or hasattr(CK, name))
    assert "R7.3 compactness (info)" not in doc and "are warnings" in doc
    assert CK.CHECKER_VERSION == "v4"
