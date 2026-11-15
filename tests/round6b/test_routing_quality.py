"""Round-6b routing quality (dev audit 'routing: crossings, detours, jogs, close junctions'): port terminals on the
anchor's lead level with a mirror-consistent anchor, junction spacing in the router, the rip-up-and-reroute trade-off
pick as a drawing variant, vertical passives hanging below their row's line, and the checker's routing findings
(named crossings / the expected latch X, jogs, junction spacing, crossings beside a node, wires beyond the rails,
detours) with the R6 / R3 false positives fixed. Every new engine behaviour has a Repr switch (default on).

Run: source scripts/env_local.sh && python -m pytest tests/round6b/test_routing_quality.py -q
"""
from __future__ import annotations

import dataclasses
import inspect
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FIX = Path(__file__).parent / "fixtures"
SWITCHES = ("port_anchor_mirror", "port_lead_level", "junction_gap", "rrr_variant", "passive_hang")

AG605 = {"devices": {"Q0": {"col": 2, "row": 0, "gate": "left"}, "Q1": {"col": 0, "row": 0, "gate": "right"},
                     "R0": {"col": 0, "row": 1}, "R1": {"col": 2, "row": 1}},
         "labels": [], "ports": {"IB1": "left", "IOUT1": "right"}, "port_dirs": {"IB1": "in", "IOUT1": "out"},
         "pairs": [["Q1", "Q0"], ["R0", "R1"]], "spacing": "normal"}
AG389 = {"devices": {"C0": {"col": 1, "row": 0, "orient": "v", "up": "VOUT1"},
                     "C1": {"col": 1, "row": 1, "orient": "v", "up": "VOUT2"},
                     "M1": {"col": 0, "row": 0, "symbol": "switch", "orient": "h", "left": "VIN1"},
                     "M2": {"col": 0, "row": 1, "symbol": "switch", "orient": "h", "left": "VIN2"}},
         "labels": ["VCLK1"], "ports": {"VIN1": "left", "VIN2": "left", "VOUT1": "right", "VOUT2": "right",
                                        "VCLK1": "left"},
         "port_dirs": {"VIN1": "in", "VIN2": "in", "VOUT1": "out", "VOUT2": "out", "VCLK1": "in"},
         "pairs": [["M1", "M2"], ["C0", "C1"]], "spacing": "normal"}


def _engine(pair, off=()):
    from n2s.engineer.engine import Engine
    eng = Engine(ROOT / f"data/r6_bench/{pair}/input.sp", pair)
    if off:
        eng.cfg = dataclasses.replace(eng.cfg, **{k: False for k in off})
    return eng


def _plan(eng, raw):
    from n2s.engineer.plan import validate
    return validate(raw, eng.c, rails=eng.rails)


def _review(eng, d, plan):
    """The house review of an engine draft as Session.score_draft computes it (presented copy, house objects)."""
    from n2s.engineer.analysis import brief
    from n2s.engineer.checks import review_doc
    from n2s.xs.house import house_doc, objects_to_sch
    from n2s.xs.read import parse_sch
    facts = brief(eng, eng.deck.read_text(encoding="utf-8"))["data"]
    sch, _ = eng.present(d)
    doc = house_doc(sch, eng.c, cell=eng.cid)
    sdoc = parse_sch(objects_to_sch(doc), symbols=doc.symbols)
    return review_doc(sdoc, eng.c, facts, plan, {"rung": d.rung})


def _kinds(rev, kind):
    return [f for f in rev["findings"] if f.get("kind") == kind]


# ------------------------------------------------------------------------------------------------ switches
def test_routing_switches_are_threaded_like_the_port_switches():
    """Every new behaviour has a Repr switch (default on) and a ProbeConfig field; the probe drawing copies a False
    switch into the Repr, and the engine lists it in both tuples (the plan variant and the rule search's round-6
    selection, which runs with every switch off)."""
    from n2s.config import Repr
    from probe.m3.config import ProbeConfig
    from probe.m3 import drawing
    from n2s.engineer import engine
    src_d, src_e = inspect.getsource(drawing.draw), inspect.getsource(engine.Engine)
    for k in SWITCHES:
        assert getattr(Repr(), k) is True and getattr(ProbeConfig(), k) is True
        assert f'"{k}"' in src_d
        assert src_e.count(f'"{k}"') >= 2, k


# ------------------------------------------------------------------------------------------------ fix 1: ports
def test_port_anchor_is_mirror_consistent():
    from n2s.realize import _outer_pin
    from n2s.route import Terminal
    left = [Terminal("n", (10, 40), "U", None), Terminal("n", (10, 60), "D", None), Terminal("n", (12, 50), "L", None)]
    right = [Terminal("n", (90, 40), "U", None), Terminal("n", (90, 60), "D", None), Terminal("n", (88, 50), "R", None)]
    assert _outer_pin(left, "L").cell == (10, 40)
    assert _outer_pin(right, "R").cell == (90, 40)              # topmost on ties on both sides
    assert _outer_pin(right, "R", mirror=False).cell == (90, 60)   # round 6: the bottommost on the right


def test_lead_dy_takes_the_first_free_level_along_a_vertical_lead():
    from n2s.realize import _lead_dy
    from n2s.route import Terminal
    up = Terminal("n", (20, 30), "U", None)
    assert _lead_dy(up, 10, set()) == -10                        # one cell up the lead, straight run from x=11..20
    assert _lead_dy(up, 10, {(15, 29)}) == -20                   # that run is blocked: the next level
    assert _lead_dy(up, 10, {(20, 29)}) is None                  # the lead itself is cut
    down = Terminal("n", (20, 30), "D", None)
    assert _lead_dy(down, 30, {(25, 31)}) == 20                  # right side, run from x=20..29
    assert _lead_dy(Terminal("n", (20, 30), "L", None), 10, set()) is None   # horizontal escape: own height


def test_port_wires_tap_level_with_the_collector_lead():
    """ag_605: IB1 / IOUT1 enter at the collectors, which leave upward. Round 6 put the terminals at the collector
    pins' own height, so each port wire stepped up and back down (two jogs); on the lead level it is one run."""
    eng = _engine("ag_605")
    p = _plan(eng, AG605)
    d = eng._draw_variant(p, True, False)
    assert d.verified
    rev = _review(eng, d, p)
    assert not _kinds(rev, "jog"), [f["msg"] for f in _kinds(rev, "jog")]
    old = _engine("ag_605", off=("port_lead_level", "port_anchor_mirror"))
    d0 = old._draw_variant(p, True, False)
    rev0 = _review(old, d0, p)
    assert d0.verified and len(_kinds(rev0, "jog")) >= 2
    assert rev["metrics"]["bends"] < rev0["metrics"]["bends"] and rev["score"] < rev0["score"]


# ------------------------------------------------------------------------------------------------ fix 2: junctions
def test_join_gap_refuses_a_t_next_to_a_junction():
    from n2s.route import Router
    rt = Router((0, 0, 20, 20), set())
    tree = {(x, 5) for x in range(2, 11)} | {(6, y) for y in range(5, 11)}
    deg = {c: 2 for c in tree}
    deg[(6, 5)] = 3
    deg[(2, 5)] = deg[(10, 5)] = deg[(6, 10)] = 1
    assert rt._can_join("a", (8, 5), "U", tree, deg, {})        # no rule: any degree-2 cell
    rt.join_gap = 2
    assert not rt._can_join("a", (8, 5), "U", tree, deg, {})    # 2 cells from the junction at (6, 5)
    assert not rt._can_join("a", (7, 5), "U", tree, deg, {})
    assert rt._can_join("a", (9, 5), "U", tree, deg, {})        # 3 cells away


def test_join_gap_never_costs_a_connection():
    """A corridor in which the last terminal can only join two cells from a junction: the rule is dropped for that
    net (rip and reroute) rather than leaving the terminal unconnected."""
    from n2s.route import Terminal, route_all
    free = {(x, 5) for x in range(2, 11)} | {(6, y) for y in range(5, 11)} | {(8, y) for y in range(5, 11)}
    blocked = {(x, y) for x in range(0, 13) for y in range(0, 13)} - free
    terms = {"a": [Terminal("a", (2, 5), "R", None), Terminal("a", (10, 5), "L", None),
                   Terminal("a", (6, 10), "U", None), Terminal("a", (8, 10), "U", None)]}
    for t in terms["a"]:
        blocked.discard(t.cell)
    r0 = route_all(terms, set(blocked), (0, 0, 12, 12), rrr_iters=0)
    r2 = route_all(terms, set(blocked), (0, 0, 12, 12), rrr_iters=0, join_gap=2)
    assert not r0.failed and not r2.failed
    assert r2.net_edges["a"] == r0.net_edges["a"]


def test_join_gap_spaces_junctions_when_there_is_room():
    from n2s.route import Terminal, route_all
    # the line (0,5)-(12,5) gets T's from below and above at x=5; a 4-way joint is forbidden, so without the rule the
    # last branch joins one cell beside the first junction
    terms = {"a": [Terminal("a", (0, 5), "R", None), Terminal("a", (12, 5), "L", None),
                   Terminal("a", (5, 10), "U", None), Terminal("a", (5, 0), "D", None)]}

    def close(res):
        js = sorted(res.joins["a"])
        return [(a, b) for i, a in enumerate(js) for b in js[i + 1:]
                if (a[0] == b[0] or a[1] == b[1]) and abs(a[0] - b[0]) + abs(a[1] - b[1]) <= 2]
    r0 = route_all(terms, set(), (-2, -2, 14, 14), rrr_iters=0)
    r = route_all(terms, set(), (-2, -2, 14, 14), rrr_iters=0, join_gap=2)
    assert not r.failed and not r0.failed
    assert close(r0) and not close(r), (sorted(r0.joins["a"]), sorted(r.joins["a"]))


# ------------------------------------------------------------------------------------------------ fix 4: trade-off
def test_tradeoff_pick_is_recorded_and_selectable():
    from n2s.route import Terminal, route_all
    terms = {"a": [Terminal("a", (3, 5), "R", None), Terminal("a", (7, 5), "L", None)],
             "b": [Terminal("b", (5, 0), "D", None), Terminal("b", (5, 10), "U", None)]}
    r = route_all(terms, set(), (-3, -3, 13, 13), rrr_iters=4)
    t = route_all(terms, set(), (-3, -3, 13, 13), rrr_iters=4, rrr_pick="tradeoff")
    for res in (r, t):
        assert {"best_round", "tradeoff_round", "picks_differ", "rrr_pick"} <= set(res.stats)
        assert not res.failed
    assert r.stats["rrr_pick"] == "fewest" and t.stats["rrr_pick"] == "tradeoff"
    assert r.stats["picks_differ"] and t.stats["picks_differ"]
    # rip-up finds a detour of b around a (no crossing, 6 more cells, 4 bends); one straight crossing (+20) is the
    # better trade-off: the fewest pick keeps the detour, the trade-off pick the crossing
    assert r.crossings == 0 and sum(len(e) for e in r.net_edges.values()) > 14
    assert t.crossings == 1 and sum(len(e) for e in t.net_edges.values()) == 14
    assert t.stats["final_crossings"] == 1 and r.stats["final_crossings"] == 0
    with pytest.raises(ValueError):
        route_all(terms, set(), (-3, -3, 13, 13), rrr_pick="best")


def test_draw_plan_offers_the_tradeoff_pick_as_a_variant():
    """ex_high_speed_comparator_charge_flow (dev plan pinned as a fixture): rip-up and reroute buys the latch's
    second crossing with a loop of vip_o over the supply symbols; the trade-off pick keeps the designers' X. The
    plan is drawn in both picks and the house checker prefers the X."""
    eng = _engine("ex_high_speed_comparator_charge_flow")
    p = _plan(eng, json.loads((FIX / "ex_hsc_cf_plan.json").read_text()))
    d = eng.draw_plan(p, scorer=lambda dd: _review(eng, dd, p))
    vs = d.info["variants"]
    assert {v["rrr_pick"] for v in vs} == {"fewest", "tradeoff"}
    # the house checker arbitrates (merged with the rows variant: in the compact-rows drawing the trade-off X lands
    # beside a junction and gains a jog, so the loop is not always the worse drawing); the delivered variant is the
    # best-ranked one, and the compact-columns trade-off drawing keeps the designers' X without the loop
    best = min(vs, key=lambda v: (not v["verified"], v["rung"] >= 100, v["fidelity_problems"], round(v["score"], 3),
                                  v["area"]))
    assert d.verified and (d.info["rrr_pick"], d.info["rows"]) == (best["rrr_pick"], best["rows"])
    dt = eng._draw_variant(p, True, True, rrr_pick="tradeoff")
    rev = _review(eng, dt, p)
    assert not _kinds(rev, "beyond_rails") and len(_kinds(rev, "crossing_expected")) == 2
    eng.cfg = dataclasses.replace(eng.cfg, rrr_variant=False)
    d0 = eng.draw_plan(p, scorer=lambda dd: _review(eng, dd, p))
    assert {v["rrr_pick"] for v in d0.info["variants"]} == {"fewest"}


# ------------------------------------------------------------------------------------------------ fix 5: hang
def test_vertical_cap_hangs_below_the_switch_line():
    """ag_389: the hold capacitor's upper pin was top-aligned in its row, 30 above the switch's channel line, so the
    output line climbed to the cap and dropped to the port. Now it hangs one cell below the line (a T), and the
    stacked translated halves raise no R3 axis warning."""
    eng = _engine("ag_389")
    p = _plan(eng, AG389)
    d = eng._draw_variant(p, True, False)
    assert d.verified
    m1, c0 = d.sch.insts["dev_M1"], d.sch.insts["dev_C0"]
    line_y = m1.pin_xy("d")[1]
    top = min(c0.pin_xy(r)[1] for r in c0.pin_map)
    assert top == line_y + 10
    rev = _review(eng, d, p)
    assert not [f for f in rev["findings"] if f["rule"] == "R3"], [f["msg"] for f in rev["findings"] if f["rule"] == "R3"]
    old = _engine("ag_389", off=("passive_hang",))
    d0 = old._draw_variant(p, True, False)
    c00 = d0.sch.insts["dev_C0"]
    assert min(c00.pin_xy(r)[1] for r in c00.pin_map) < line_y
    assert rev["metrics"]["bends"] < _review(old, d0, p)["metrics"]["bends"]


# ------------------------------------------------------------------------------------------------ fix 3: checker
_VDD = ("v {xschem version=3.4.4 file_version=1.2}\nG {}\nK {type=label}\nV {}\nS {}\nE {}\n"
        "L 4 -10 -20 10 -20 {}\nB 5 -2.5 -2.5 2.5 2.5 {name=p dir=inout}\n")


def _sch(wires, extra=""):
    head = "v {xschem version=3.4.4 file_version=1.2}\nG {}\nK {}\nV {}\nS {}\nE {}\n"
    return head + "".join(f"N {x1} {y1} {x2} {y2} {{lab={n}}}\n" for n, x1, y1, x2, y2 in wires) + extra


def test_checker_names_routing_defects():
    from n2s.engineer.checks import review_doc
    from n2s.engineer.loader import load_deck
    from n2s.xs.read import parse_sch
    c = load_deck(ROOT / "data/r6_bench/ag_605/input.sp")["circuit"]
    wires = [("a", 0, 100, 100, 100), ("a", 100, 100, 100, 110), ("a", 100, 110, 200, 110),   # 10-unit jog
             ("b", 50, 0, 50, 200),                                                           # crosses a
             ("c", 300, 0, 300, 40), ("c", 300, 40, 300, 60), ("c", 300, 60, 300, 100),       # dots 20 apart
             ("c", 300, 40, 350, 40), ("c", 300, 60, 250, 60),
             ("d", 280, 50, 320, 50),                                                         # crosses c beside a dot
             ("e", 400, -150, 500, -150)]                                                     # above the supply
    sdoc = parse_sch(_sch(wires, "C {n2s_vdd.sym} 600 -80 0 0 {name=l1 lab=VDD}\n"), symbols={"n2s_vdd.sym": _VDD})
    rev = review_doc(sdoc, c, {}, None)
    k = {}
    for f in rev["findings"]:
        if f["rule"] == "R7" and f.get("kind"):
            k.setdefault(f["kind"], []).append(f)
    assert sorted(f["where"] for f in k["crossing"]) == [["a", "b"], ["c", "d"]]
    assert [f["where"] for f in k["jog"]] == [["a"]]
    assert [f["where"] for f in k["junction_spacing"]] == [["c"]]
    assert [f["where"] for f in k["crossing_at_junction"]] == [["c", "d"]]
    assert [f["where"] for f in k["beyond_rails"]] == [["e"]]
    assert all(f["severity"] == "info" for fs in k.values() for f in fs)       # the warning count keeps its meaning
    m = rev["metrics"]
    assert m["crossings"] == 2 and m["warnings"] == 0
    from n2s.engineer import checks as CK
    assert m["routing"]["cost"] == pytest.approx(2 * 1.0 + 0.5 + 1.0 + 1.0 + CK.RT_BEYOND)   # v4: beyond = 4
    sparse = 0.05 * m["area_per_device"] / 10000 + 0.3 * max(0.0, m["area_per_device"] / 10000 - 3) + \
        max(0.0, m["aspect"] - 2.5)
    assert rev["score"] == pytest.approx(m["routing"]["cost"] + 0.05 * m["bends"] + sparse, abs=0.02)


def test_checker_marks_the_cross_coupled_x_as_expected():
    from n2s.engineer.checks import review_doc
    from n2s.engineer.loader import load_deck
    from n2s.xs.read import parse_sch
    c = load_deck(ROOT / "data/r6_bench/ex_high_speed_comparator_charge_flow/input.sp")["circuit"]
    wires = [("vin_o", 0, 100, 200, 100), ("vip_o", 100, 0, 100, 200), ("vin_d", 300, 100, 500, 100),
             ("vip_o", 400, 0, 400, 50), ("vip_o", 400, 50, 400, 200)]
    rev = review_doc(parse_sch(_sch(wires)), c, {}, None)
    kinds = sorted(f["kind"] for f in rev["findings"] if f.get("kind", "").startswith("crossing"))
    assert kinds == ["crossing", "crossing_expected"]
    assert rev["metrics"]["routing"]["cost"] == pytest.approx(2.0)          # +1 each, as round 6


def test_r6_does_not_count_a_diode_connected_bias_line_as_forward_signal():
    """i2n_007: drawing the far-travelling bias line net9 (diode M3) as labels (house rule R6.2) raised an R6
    'forward signal net' warning, so selection and the model were steered away from the house rule."""
    from n2s.engineer.checks import review_doc
    from n2s.engineer.loader import load_deck
    from n2s.xs.read import parse_sch
    c = load_deck(ROOT / "data/r6_bench/i2n_007/input.sp")["circuit"]
    lab = ("v {xschem version=3.4.4 file_version=1.2}\nG {}\nK {type=label}\nV {}\nS {}\nE {}\n"
           "B 5 -2.5 -2.5 2.5 2.5 {name=p dir=inout}\n")
    extra = "".join(f"C {{n2s_lab.sym}} {x} 0 0 0 {{name=l{k} lab={n}}}\n"
                    for k, (n, x) in enumerate([("net9", 0), ("net9", 500), ("net17", 1000), ("net17", 1500)]))
    facts = {"drives_gates_of": {"M3": ["M4", "M5"], "M18": ["M3", "M4"], "R2": ["M1"]}}
    rev = review_doc(parse_sch(_sch([], extra), symbols={"n2s_lab.sym": lab}), c, facts, None)
    fwd = [f["where"] for f in rev["findings"] if f["rule"] == "R6" and "forward" in f["msg"]]
    assert fwd == [["net17"]]                                # the signal net still is flagged
