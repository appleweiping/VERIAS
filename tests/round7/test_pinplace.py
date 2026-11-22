"""Pinned placement (n2s.pinplace): a plan with "pin": true keeps the drawn arrangement exactly (rows / cols as hard
slots, shared cells split by the drawn centres, empty lines dropped, unplanned devices filled in next to their
neighbours, room made below oversized blocks), the drawn orientation (transistor gate side and upside-down,
two-terminal axis and direction with rail markers on the drawn side, switch direction, block mirror), the drawn port
sides (also of ports joined by name), and leaves everything else (routing, rails, labels, ports, exactness ladder) to
the engine. A pin over too little of the circuit is refused, a pinned layout no pitch can route falls back to the
soft placer seeded with it before the label rungs, and intent the engine cannot draw is reported. Plans without
"pin" are not affected by the new keys; plan ops on a pinned plan work in its drawn grid.

Fast and deterministic: no model calls; the engine only (one test stages through xschem when it is installed). The
inline circuits are our own; dev-pair tests (split dev only) are skipped when data/external is absent."""
from __future__ import annotations

import copy
import json
import shutil
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s import pinplace as PP  # noqa: E402
from n2s.drawing import orientation_descriptor  # noqa: E402
from n2s.engine7 import realize_plan  # noqa: E402
from n2s.pinplace import (  # noqa: E402
    PIN_KEYS,
    PIN_ONLY_KEYS,
    PIN_SCHEMA,
    SOFT_KEYS,
    pin_place,
    pin_slots,
    split_collisions,
)
from n2s.studio import tools as T  # noqa: E402
from n2s.studio.draft import plan_from_drawing, sanitize_plan, span_ranks  # noqa: E402
from n2s.studio.ops import adherence, apply_plan_ops  # noqa: E402

BENCH = ROOT / "data" / "external" / "r7_bench"
MANIFEST = ROOT / "data" / "r7_bench" / "manifest.json"

OTA = """* five-transistor OTA with a bias mirror, a clamp diode and a load cap (n2s pinplace test circuit)
.subckt dut VDD VSS VINP VINN VOUT IBIAS
M1 X VINP T VSS nmos W=2u L=0.5u
M2 VOUT VINN T VSS nmos W=2u L=0.5u
M3 X X VDD VDD pmos W=4u L=0.5u
M4 VOUT X VDD VDD pmos W=4u L=0.5u
M5 T IBIAS VSS VSS nmos W=2u L=1u
M6 IBIAS IBIAS VSS VSS nmos W=2u L=1u
D1 VOUT VDD dclamp
CL VOUT VSS 1p
.ends dut
.end
"""

RC = """* RC ladder driven by a source (n2s pinplace test circuit)
.subckt dut VIN VOUT VSS
V1 VS VSS 1
R0 VS VIN 50
R1 VIN A 1k
R2 A VOUT 1k
C1 A VSS 1p
C2 VOUT VSS 1p
.ends dut
.end
"""

GT = """* a load resistor drawn with ground on top (as ar-1713's RD1, RD2) (n2s pinplace test circuit)
.subckt dut IN OUT VDD VSS
M1 OUT IN VDD VDD pmos W=1u L=1u
R1 VSS OUT 1k
C1 OUT VSS 1p
.ends dut
.end
"""
GT_PLAN = {"pin": True, "rows": {"M1": 0, "R1": 1, "C1": 1}, "cols": {"M1": 0, "R1": 0, "C1": 1},
           "axis": {"R1": "V", "C1": "V"}, "first": {"R1": "p", "C1": "p"}}

MIX = """* a switch, a vcvs, a JFET and an inductor (n2s pinplace test circuit)
.subckt dut IN OUT CTL VSS VDD
S1 IN A CTL VSS sw
E1 B VSS A VSS 2
J1 VDD A OUT njf
L1 OUT VSS 1u
R1 B OUT 1k
.ends dut
.end
"""
MIX_PLAN = {"pin": True, "rows": {"S1": 0, "E1": 1, "J1": 0, "L1": 1, "R1": 1},
            "cols": {"S1": 0, "E1": 0, "J1": 1, "L1": 1, "R1": 2},
            "first": {"S1": "n", "L1": "n"}, "axis": {"L1": "H"}, "orient": {"J1": {"gate": "R"}}}


def _big_block_deck(n=30):
    """A block whose symbol (n pins named p0..) is taller than the largest ladder pitch."""
    pins = " ".join(f"p{i}" for i in range(n))
    return "\n".join(["* an oversized block (n2s pinplace test circuit)", f".subckt big {pins}", "R0 p0 p1 1k",
                      ".ends big", ".subckt dut IN OUT VDD VSS",
                      "X1 " + " ".join(["IN", "OUT"] + [f"n{i}" for i in range(2, n)]) + " big",
                      "R2 n2 VSS 1k", "M1 OUT IN VSS VSS nmos", "R3 OUT VDD 1k", ".ends dut", ".end"])


# the OTA as a designer draws it: loads on top, the pair below, the tail and the bias mirror at the bottom, the clamp
# diode and the load cap to the right of the output
OTA_PLAN = {"pin": True,
            "rows": {"M3": 0, "M4": 0, "D1": 0, "M1": 1, "M2": 1, "CL": 1, "M6": 2, "M5": 2},
            "cols": {"M6": 0, "M3": 1, "M1": 1, "M5": 2, "M4": 3, "M2": 3, "D1": 4, "CL": 4},
            "orient": {"M1": {"gate": "L", "flip_v": False}, "M2": {"gate": "R", "flip_v": False},
                       "M3": {"gate": "R", "flip_v": False}, "M4": {"gate": "L", "flip_v": False},
                       "M5": {"gate": "L", "flip_v": False}, "M6": {"gate": "R", "flip_v": False}},
            "axis": {"D1": "V", "CL": "V"}, "first": {"D1": "k", "CL": "p"}}


def _circuit(deck, name="t"):
    from n2s.bench7 import load_design
    return load_design(deck, name, flatten=False)


def _dev(pid):
    p = BENCH / pid / "input.sp"
    if not p.exists():
        pytest.skip(f"benchmark input {pid} not present (data/external is not in git)")
    split = {q["id"]: q["split"] for q in json.loads(MANIFEST.read_text())["pairs"]}
    assert split.get(pid) == "dev", f"{pid} is not a dev pair"      # never touch val/test here
    from n2s.drawing import Drawing
    return p.read_text(), Drawing.from_json((BENCH / pid / "reference.json").read_text())


def _slots(plan):
    return {k: plan[k] for k in ("rows", "cols")}


# ============================================================================================== slots
def test_split_collisions_along_the_wider_axis_and_others_follow_the_nearest_line():
    row = {"A": 0, "B": 0, "C": 1, "D": 1, "E": 0}
    col = {"A": 0, "B": 0, "C": 0, "D": 1, "E": 1}
    xy = {"A": (0.0, 0.0), "B": (0.3, 0.1), "C": (0.28, 1.0), "D": (1.0, 1.0), "E": (1.2, 0.0)}
    splits = split_collisions(row, col, xy)
    assert splits == [{"cell": [0, 0], "devices": ["A", "B"], "axis": "col", "joined": {"C": "B"}}]
    # A and B get adjacent columns in drawn order; C (same column, drawn under B) follows B; D and E shift right
    assert col == {"A": 0, "B": 1, "C": 1, "D": 2, "E": 2} and row == {"A": 0, "B": 0, "C": 1, "D": 1, "E": 0}
    # centres differing more in y: the cell is split into rows instead
    row, col = {"A": 0, "B": 0, "C": 1}, {"A": 0, "B": 0, "C": 0}
    assert split_collisions(row, col, {"A": (0, 0.3), "B": (0.1, 0.0), "C": (0, 1)})[0]["axis"] == "row"
    assert (row, col) == ({"B": 0, "A": 1, "C": 2}, {"A": 0, "B": 0, "C": 0})
    # without centres: columns, name order; three in one cell; never a new shared cell
    row, col = {"Z": 0, "Y": 0, "X": 0, "W": 1}, {"Z": 2, "Y": 2, "X": 2, "W": 3}
    assert split_collisions(row, col) == [{"cell": [0, 2], "devices": ["X", "Y", "Z"], "axis": "col", "joined": {}}]
    assert col == {"X": 2, "Y": 3, "Z": 4, "W": 5}
    assert len({(row[d], col[d]) for d in row}) == len(row)


def test_pin_slots_compact_fill_and_report():
    c = _circuit(OTA)
    rows = {"M3": 0, "M4": 0, "M1": 4, "M2": 4, "M5": 9, "M6": 9, "D1": 0, "M99": 1, "CL": "x"}
    cols = {"M3": 0, "M1": 0, "M5": 2, "M4": 6, "M2": 6, "M6": -3, "D1": 8}
    row, col, rep = pin_slots(c, rows, cols)
    # gaps dropped, order kept: rows 0 / 4 / 9 -> 0 / 1 / 2, cols -3 / 0 / 2 / 6 / 8 -> 0..4
    assert {d: row[d] for d in ("M3", "M1", "M5")} == {"M3": 0, "M1": 1, "M5": 2}
    # CL had no valid slot: next to its neighbours on VOUT (M2, M4, D1: median row 0, column of M4), that cell is
    # taken, so in a new column between M4 and D1
    assert set(rep["filled"]) == {"CL"} and (row["CL"], col["CL"]) == (0, 4)
    assert {d: col[d] for d in ("M6", "M3", "M5", "M4", "D1")} == {"M6": 0, "M3": 1, "M5": 2, "M4": 3, "D1": 5}
    assert len({(row[d], col[d]) for d in row}) == len(row) == 8
    assert {(i["key"], i["dev"]) for i in rep["ignored"]} == {("rows", "M99"), ("rows", "CL")}
    assert all(sorted(set(v.values())) == list(range(max(v.values()) + 1)) for v in (row, col))
    assert {i["why"] for i in rep["ignored"]} == {"unknown device", "not an integer"}


def test_fill_walk_ends_for_many_devices_aimed_at_one_cell():
    """A hub block planned with one neighbour, its 60 leaves left out: every leaf is aimed at the hub's cell and walks
    to a free one (exact fractions: the float walk of the first version never ended from the 54th leaf on)."""
    import time

    from n2s.bench7 import load_design
    n = 60
    deck = ["* hub", ".subckt hub " + " ".join(f"p{i}" for i in range(n)), ".ends hub",
            ".subckt dut " + " ".join(f"n{i}" for i in range(n)) + " VSS",
            "XH " + " ".join(f"n{i}" for i in range(n)) + " hub", "RX n0 VSS 1k"]
    deck += [f"RL{i:03d} n{i} VSS 1k" for i in range(n)] + [".ends dut", ".end"]
    c = load_design("\n".join(deck), "hub", flatten=False)
    t0 = time.time()
    row, col, rep = pin_slots(c, {"XH": 0, "RX": 0}, {"XH": 0, "RX": 1})
    assert time.time() - t0 < 5
    assert len({(row[d], col[d]) for d in row}) == len(row) == n + 2 and len(rep["filled"]) == n
    assert all(f["from"].endswith("new column") and "bound" not in f["from"] for f in rep["filled"].values())


# ============================================================================================== placement
def test_pin_place_takes_slots_and_orientations_as_given():
    c = _circuit(OTA)
    plan = copy.deepcopy(OTA_PLAN)
    plan["orient"]["M1"] = {"gate": "R", "flip_v": True}
    plan["axis"]["D1"] = "H"
    pl = pin_place(c, None, plan)
    assert pl.status == "pinned" and (pl.n_rows, pl.n_cols) == (3, 5)
    assert pl.row == plan["rows"] and pl.col == plan["cols"]
    assert {d: pl.flipH[d] for d in ("M1", "M2", "M3", "M4", "M5", "M6")} == \
        {"M1": True, "M2": True, "M3": True, "M4": False, "M5": False, "M6": True}
    assert pl.flipV["M1"] and not any(pl.flipV[d] for d in ("M2", "M3", "M4", "M5", "M6"))
    assert {"M1", "M2", "M3", "M4", "M5", "M6"} <= pl.fixed
    assert pl.info["M1"].upper == "T" and pl.info["M1"].lower == "X"            # upside down: source on top
    assert pl.info["D1"].vertical is False and pl.flipH["D1"] and "D1" in pl.fixed    # cathode drawn on the left
    assert pl.info["CL"].vertical and pl.info["CL"].upper == "VOUT"
    assert pl.auto_labels == set() and pl.pin_report["splits"] == [] and pl.pin_report["unsupported"] == []
    assert pl.pin_report["coverage"] == 1.0 and pl.pin_report["room"] == [] and pl.pin_report["ignored"] == []
    assert pl.pin_report["slots"] == {d: [plan["rows"][d], plan["cols"][d]] for d in plan["rows"]}
    # a horizontal source has no symbol: kept vertical and reported; flip_h is for blocks only
    rc = _circuit(RC)
    pl = pin_place(rc, None, {"pin": True, "axis": {"V1": "H"}, "flip_h": {"R1": True}})
    assert pl.info["V1"].vertical and {u["dev"] for u in pl.pin_report["unsupported"]} == {"V1", "R1"}


def test_realized_pinned_drawing_keeps_the_arrangement_and_orientation():
    c = _circuit(OTA)
    r = realize_plan(c, OTA_PLAN)
    assert r.exact and r.rung == 0 and r.info["pinned"] and r.info["pin_splits"] == []
    back = plan_from_drawing(r.drawing, c, pin=True)
    assert _slots(back) == _slots(OTA_PLAN)
    assert back["orient"] == OTA_PLAN["orient"]
    assert back["axis"] == OTA_PLAN["axis"] and back["first"] == OTA_PLAN["first"]
    adh = adherence(OTA_PLAN, r.drawing)
    assert all(a["honoured"] for a in adh if a["decision"]["type"] in ("row", "col", "orient")), \
        [a for a in adh if not a["honoured"]]


def test_horizontal_two_terminal_side_is_kept_against_the_engine_default():
    """R2's p pin (net A) would be turned towards its other connections on A (C1, R1 to its right) by realize's
    default; a pinned plan keeps the drawn side, and draws V1 with its negative pin on top as asked."""
    c = _circuit(RC)
    plan = {"pin": True, "rows": {"R2": 0, "C1": 0, "R1": 0, "R0": 0, "V1": 1, "C2": 1},
            "cols": {"R2": 0, "C1": 1, "R1": 2, "R0": 3, "V1": 3, "C2": 0},
            "axis": {"R2": "H", "R1": "H", "R0": "H", "C1": "V", "C2": "V", "V1": "V"},
            "first": {"R2": "p", "R1": "p", "R0": "n", "C1": "p", "C2": "n", "V1": "n"}}
    r = realize_plan(c, plan)
    assert r.exact
    od = {n: orientation_descriptor(d) for n, d in r.drawing.devices.items()}
    assert {n: (o["axis"], o["first"]) for n, o in od.items()} == \
        {n: (plan["axis"][n], plan["first"][n]) for n in plan["axis"]}
    assert _slots(plan_from_drawing(r.drawing, c)) == _slots(plan)
    free = realize_plan(c, {k: v for k, v in plan.items() if k not in ("pin", "first")})    # the engine's own sides
    assert free.drawing.to_json() != r.drawing.to_json()


def test_shared_cells_unplanned_devices_and_engine_info():
    c = _circuit(OTA)
    plan = copy.deepcopy(OTA_PLAN)
    plan["rows"]["M5"], plan["cols"]["M5"] = 2, 0              # M5 drawn just right of M6 (same cluster)
    plan["xy"] = {"M6": [0.0, 2.0], "M5": [0.3, 2.05], "M3": [0.05, 0.0], "M1": [0.1, 1.0]}
    del plan["rows"]["CL"], plan["cols"]["CL"]                 # a device the drawing lacks
    r = realize_plan(c, plan)
    assert r.exact and r.info["pinned"]
    assert r.info["pin_splits"] == [{"cell": [2, 0], "devices": ["M6", "M5"], "axis": "col", "joined": {}}]
    assert set(r.info["pin"]["filled"]) == {"CL"}
    pl = r.placement
    assert pl.col["M5"] == pl.col["M6"] + 1 and pl.row["M5"] == pl.row["M6"]
    assert len({(pl.row[d], pl.col[d]) for d in pl.row}) == len(c.devices)
    assert realize_plan(c, {}).info["pinned"] is False


def test_ground_on_top_part_gets_an_upside_down_marker():
    """R1 (deck 'R1 VSS OUT') drawn with VSS on top: its ground marker must be drawn upside down above it (realize
    does that only for Placement.flipV owners); without it the rail routes at no pitch."""
    c = _circuit(GT)
    r = realize_plan(c, GT_PLAN)
    assert r.exact and r.rung == 0 and r.info["pinned"] and "pin_relaxed" not in r.info
    assert r.placement.flipV["R1"] and not r.placement.flipV["C1"]
    top = r.drawing.devices["R1"].pins["p"]
    assert orientation_descriptor(r.drawing.devices["R1"]) == {"axis": "V", "first": "p"}
    assert any(lab.kind == "ground" and lab.x == top.x and lab.y < top.y for lab in r.drawing.labels)


def test_unroutable_pin_is_relaxed_to_the_soft_placer_before_the_label_rungs(monkeypatch):
    """The same plan with the rail-marker flip withheld (the first version's behaviour): no pitch routes the pinned
    slots, so the soft placer seeded with them draws it - exact at a pitch rung, reported - instead of the all-label
    rungs."""
    c = _circuit(GT)
    monkeypatch.setattr(PP, "wrong_side_rail", lambda upper, lower: False)
    r = realize_plan(c, GT_PLAN)
    assert r.exact and r.rung < 4 and r.info["pinned"] is False
    assert r.info["pin_relaxed"]["rung"] == r.rung and r.placement.status != "pinned"
    assert r.info["pin"]["coverage"] == 1.0                     # the pinned attempt's report is kept


def test_a_pin_over_too_few_devices_is_refused():
    c = _circuit(OTA)
    r = realize_plan(c, {"pin": True, "rows": {"M1": 0}, "cols": {"M1": 0}})
    assert r.info["pinned"] is False and r.info["pin_refused"]["coverage"] == 0.125
    assert r.drawing.to_json(sort_keys=True) == \
        realize_plan(c, {"rows": {"M1": 0}, "cols": {"M1": 0}}).drawing.to_json(sort_keys=True)
    half = {k: OTA_PLAN[k] if k not in ("rows", "cols") else {d: v for d, v in OTA_PLAN[k].items()
                                                              if d in ("M1", "M2", "M3", "M4")} for k in OTA_PLAN}
    assert realize_plan(c, half).info["pinned"] is True       # exactly PIN_MIN_COVERAGE: pinned


def test_port_sides_of_ports_joined_by_name():
    """Label-net ports get their glyph on the requested side (a pinned plan). Since readability step s4 (spec C4d) the
    glyph takes the place of the label of the net's outermost pin toward that side, wired to it, in pinned and
    unpinned plans alike; only a rail is left in the top-left column."""
    from n2s.portcheck import port_report
    c = _circuit(OTA)
    plan = {**OTA_PLAN, "label_nets": ["VOUT", "IBIAS"], "port_side": {"VOUT": "R", "IBIAS": "B", "VINP": "L"}}
    r = realize_plan(c, plan)
    assert r.exact and r.rung == 0
    assert all(a["honoured"] for a in adherence(plan, r.drawing) if a["decision"]["type"] == "port_side")
    back = plan_from_drawing(r.drawing, c)["port_side"]
    assert {n: back[n] for n in plan["port_side"]} == plan["port_side"]
    assert set(r.info["ports"]["at_label"]) == {"VOUT", "IBIAS"} and not port_report(r.drawing)["floating_signal"]
    rf = realize_plan(c, {k: v for k, v in plan.items() if k != "pin"})
    free = rf.drawing
    assert rf.exact and set(rf.info["ports"]["at_label"]) == {"VOUT", "IBIAS"}
    assert all(a["honoured"] for a in adherence(plan, free) if a["decision"]["type"] == "port_side")
    rep = {p_["net"]: p_ for p_ in port_report(free)["ports"]}
    assert rep["VOUT"]["attached"] == rep["IBIAS"]["attached"] == "wire" and rep["VDD"]["attached"] == "name"
    col = {lab.net: lab.x for lab in free.labels if lab.kind == "port" and lab.net in ("VDD", "VSS")}
    assert len(set(col.values())) == 1 and col["VDD"] < free.bounds()[0] + 1    # rails: the top-left column


def test_room_is_made_below_a_block_taller_than_any_pitch():
    """A 30-pin block (symbol 320 high) planned with R2 right below it: without empty rows it covers R2 at every
    pitch and no rung is exact; pinned placement inserts rows under it (reported) and draws it at rung 0."""
    c = _circuit(_big_block_deck())
    plan = {"pin": True, "rows": {"X1": 0, "R2": 1, "M1": 0, "R3": 0}, "cols": {"X1": 0, "R2": 0, "M1": 1, "R3": 2}}
    r = realize_plan(c, plan)
    assert r.exact and r.rung == 0 and r.info["pinned"]
    assert r.info["pin"]["room"] == [{"dev": "X1", "rows": 2, "after": 0}]
    assert r.placement.row == {"X1": 0, "R2": 3, "M1": 0, "R3": 0} and r.placement.col == plan["cols"]
    x1, r2 = r.drawing.devices["X1"].bbox, r.drawing.devices["R2"].bbox
    assert r2[1] > x1[3]


def test_switch_jfet_and_horizontal_inductor_round_trip_and_what_cannot_be_drawn():
    c = _circuit(MIX)
    r = realize_plan(c, MIX_PLAN)
    assert r.exact and r.rung == 0 and r.info["pinned"] and r.info["pin"]["unsupported"] == []
    back = plan_from_drawing(r.drawing, c, pin=True)
    assert back["first"]["S1"] == "n" and back["first"]["L1"] == "n" and back["axis"]["L1"] == "H"
    assert back["orient"]["J1"] == {"gate": "R"} and "not_carried" not in back
    # a non-polar part whose drawing binds role p to the deck's n net (drawn reversed): 'first' follows the nets
    dr = copy.deepcopy(r.drawing)
    p_, n_ = dr.devices["L1"].pins["p"], dr.devices["L1"].pins["n"]
    p_.net, n_.net, p_.x, n_.x = n_.net, p_.net, n_.x, p_.x
    assert orientation_descriptor(dr.devices["L1"])["first"] == "p"
    assert plan_from_drawing(dr, c, pin=True)["first"]["L1"] == "n"
    # a transistor drawn rotated (channel horizontal) and a vertical switch: no orientation intent, reported
    dr = copy.deepcopy(r.drawing)
    j, (cx, cy) = dr.devices["J1"], dr.devices["J1"].center()
    j.pins["d"].x, j.pins["d"].y, j.pins["s"].x, j.pins["s"].y = cx - 30, cy, cx + 30, cy
    sw, (sx, sy) = dr.devices["S1"], dr.devices["S1"].center()
    sw.pins["p"].x, sw.pins["p"].y, sw.pins["n"].x, sw.pins["n"].y = sx, sy - 30, sx, sy + 30
    p2 = plan_from_drawing(dr, c, pin=True)
    assert "J1" not in p2["orient"] and "S1" not in p2["first"]
    assert {(e["dev"], e["what"]) for e in p2["not_carried"]} == {("J1", "rotated transistor"), ("S1", "axis V")}
    assert {(u["dev"], u["what"]) for u in pin_place(c, None, p2).pin_report["unsupported"]} == \
        {("J1", "rotated transistor"), ("S1", "axis V")}
    # an upside-down JFET is reported too
    dr = copy.deepcopy(r.drawing)
    j = dr.devices["J1"]
    j.pins["d"].y, j.pins["s"].y = j.pins["s"].y, j.pins["d"].y
    assert {(e["dev"], e["what"]) for e in plan_from_drawing(dr, c, pin=True)["not_carried"]} == \
        {("J1", "orient.flip_v")}


def test_malformed_and_unknown_entries_are_reported_never_raised():
    c = _circuit(OTA)
    plan = {**OTA_PLAN, "axis": ["CL"], "first": {"ZZ": "p"}, "orient": {"ZZ": {"gate": "L"}, "CL": {"gate": "L"}},
            "flip_h": {"QQ": True, "M1": True}, "xy": {"M1": [float("nan"), 0], "ZZ": [0, 0], "M2": "12"},
            "not_carried": [{"dev": "M1", "what": "x"}, {"dev": "NOPE", "what": "y"}, 5], "port_side": "R"}
    rep = pin_place(c, None, plan).pin_report
    assert {(i["key"], i["dev"]) for i in rep["ignored"]} == {
        ("xy", "M1"), ("xy", "ZZ"), ("xy", "M2"), ("orient", "ZZ"), ("axis", None), ("first", "ZZ"),
        ("flip_h", "QQ"), ("not_carried", "NOPE"), ("not_carried", None), ("port_side", None)}
    assert {(u["dev"], u["what"]) for u in rep["unsupported"]} == {("CL", "orient.gate"), ("M1", "flip_h"),
                                                                   ("M1", "x")}


def test_plan_ops_on_a_pinned_plan():
    """Soft relations, blocks and stacks cannot move a hard slot: refused with the way to do it (place); place drops
    the moved device's drawn centre; mirror_pair mirrors in place without a same_row relation."""
    c = _circuit(OTA)
    plan = {**OTA_PLAN, "xy": {"M5": [2.0, 2.0], "M6": [0.0, 2.0]}}
    ops = [{"op": "relate", "a": "M5", "rel": "above", "b": "M6"}, {"op": "stack", "upper": "M1", "lower": "M5"},
           {"op": "group", "name": "bias", "devices": ["M5", "M6"]}, {"op": "place", "dev": "M5", "row": 2, "col": 0},
           {"op": "mirror_pair", "a": "M3", "b": "M4"}]
    p, res = apply_plan_ops(plan, ops, c)
    assert [x["status"] for x in res] == ["refused", "refused", "refused", "applied", "applied"]
    assert all("pinned" in x["reason"] and "place" in x["reason"] for x in res[:3])
    assert (p["rows"]["M5"], p["cols"]["M5"]) == (2, 0) and "M5" not in p["xy"] and "M6" in p["xy"]
    assert [list(q) for q in p["pairs"]] == [["M3", "M4"]] and not p.get("relations")
    free, _ = apply_plan_ops({k: v for k, v in plan.items() if k != "pin"}, ops, c)
    assert free["relations"] and free["blocks"]                 # unpinned plans: unchanged behaviour


def test_span_ranks_split_chains_only():
    vals = {"P1": 0.0, "P2": 0.0, "P3": 0.02, "RB": 0.34, "CC": 0.67, "N1": 1.0, "N2": 1.0, "N3": 0.98}
    from n2s.fidelity import cluster_ranks
    assert set(cluster_ranks(vals, 0.35).values()) == {0}                   # single linkage: one chained row
    rk = span_ranks(vals, 0.35, 0.5)
    assert rk["P1"] == rk["P2"] == rk["P3"] < rk["N1"] == rk["N2"] == rk["N3"]          # PMOS row above NMOS row
    lines: dict = {}
    for k, r in rk.items():
        lines.setdefault(r, []).append(vals[k])
    assert all(max(v) - min(v) <= 0.5 for v in lines.values()) and sorted(set(rk.values())) == [0, 1]
    tight = {"A": 0.0, "B": 0.3, "C": 1.0, "D": 1.2, "E": 3.0}
    assert span_ranks(tight, 0.35, 0.5) == cluster_ranks(tight, 0.35)


# ============================================================================================== no change without pin
def test_pin_only_keys_change_nothing_without_pin():
    """The pin-only keys (flip_h, xy, not_carried) change nothing without pin; axis / first are soft keys since
    readability step s2 (tests/round7/test_readability.py) and do change an unpinned drawing."""
    c = _circuit(OTA)
    plan = {k: v for k, v in OTA_PLAN.items() if k not in ("pin", "axis", "first")}
    extra = {"flip_h": {}, "xy": {"M1": [0, 0]}, "not_carried": [{"dev": "M1", "what": "x", "why": "y"}]}
    a = realize_plan(c, plan).drawing.to_json(sort_keys=True)
    b = realize_plan(c, {**plan, **extra}).drawing.to_json(sort_keys=True)
    assert a == b
    pose = realize_plan(c, {**plan, "axis": {"CL": "H"}, "first": {"CL": "n"}}).drawing
    assert pose.to_json(sort_keys=True) != a
    assert orientation_descriptor(pose.devices["CL"]) == {"axis": "H", "first": "n"}
    # plan_from_drawing: pin=True adds the pin-only keys and label_pitch "keep" (round 8, K2 fix: the draft's label
    # nets stay labels) and changes nothing else (axis / first come either way)
    dr = realize_plan(c, OTA_PLAN).drawing
    p0, p1 = plan_from_drawing(dr, c), plan_from_drawing(dr, c, pin=True)
    assert p1["label_pitch"] == "keep" and "label_pitch" not in p0
    assert not set(p0) & set(PIN_ONLY_KEYS) and \
        {k: v for k, v in p1.items() if k not in PIN_ONLY_KEYS + ("label_pitch",)} == p0
    assert p0["axis"] == p1["axis"] and p0["first"] == p1["first"] and set(p0["axis"]) == {"D1", "CL"}
    assert p1["pin"] is True and set(p1["xy"]) == {d.name for d in c.devices}


# ============================================================================================== workbench plans
def test_workbench_accepts_pin_keys_but_the_model_schema_does_not():
    """n2s.studio.tools: PLAN_KEYS / PLAN_SCHEMA (what sanitize keeps and plan_problems validates) carry the pin keys;
    draw_plan's model-facing `plan` schema does not (the driver draws candidate B with draw_plan {"from": "v<k>"},
    the plan attached to the draft version)."""
    assert set(PIN_KEYS) <= set(T.PLAN_KEYS) and set(PIN_SCHEMA) <= set(T.PLAN_SCHEMA["properties"])
    assert set(PIN_KEYS) & set(T.MODEL_PLAN_KEYS) == set(SOFT_KEYS) == {"axis", "first"}     # step s2: soft keys too
    assert not set(PIN_ONLY_KEYS) & set(T.MODEL_PLAN_KEYS) and len(set(T.PLAN_KEYS)) == len(T.PLAN_KEYS)
    assert set(T.MODEL_PLAN_SCHEMA["properties"]) == set(T.MODEL_PLAN_KEYS)


def test_sanitize_keeps_valid_pin_keys():
    c = _circuit(RC)
    s = types.SimpleNamespace(circuit=c)
    raw = {"pin": True, "rows": {"R1": 0}, "cols": {"R1": 0}, "source": "draft",
           "axis": {"R1": "H", "V1": "H", "C1": "V", "Q9": "V", "R2": "X"},
           "first": {"R1": "n", "C1": "a", "C2": "n"}, "flip_h": {"R1": "yes", "C1": True},
           "xy": {"R1": [0, 1.5], "C1": [1, "2"], "M9": [0, 0], "R0": [float("inf"), 0]},
           "not_carried": [{"dev": "R2", "what": "axis V", "why": "x"}, {"dev": "Q9", "what": "y"}, "z"]}
    plan, dropped = sanitize_plan(s, raw)
    assert T.plan_problems(s, plan) == []
    assert plan == {"rows": {"R1": 0}, "cols": {"R1": 0}, "pin": True, "axis": {"R1": "H", "C1": "V"},
                    "first": {"R1": "n", "C2": "n"}, "flip_h": {}, "xy": {"R1": [0, 1.5]},
                    "not_carried": [{"dev": "R2", "what": "axis V", "why": "x"}]}
    why = {(k, str(x["item"])): x["why"] for k, xs in dropped.items() for x in xs}
    assert why[("axis", "V1")] == "no horizontal vsrc symbol" and why[("axis", "Q9")] == "unknown device"
    assert "not a pin role" in why[("first", "C1")] and ("flip_h", "R1") in why and ("xy", "C1") in why
    assert "blocks only" in why[("flip_h", "C1")] and "finite" in why[("xy", "R0")]
    assert len(dropped["not_carried"]) == 2
    draw = next(x for x in T.TOOL_DOCS if x[0] == "draw_plan")[2]["properties"]["plan"]["properties"]
    assert set(draw) & set(PIN_KEYS) == set(SOFT_KEYS)         # the model's draw_plan schema: no pin-only keys


def test_reference_intent_round_trip_on_dev_pairs():
    """The official drawing's arrangement survives pinned realisation: the drawn grid reads back as the pinned slots
    (every device pair in the same row / column order), the plan's rows / columns / orientation are honoured as read
    back except on the lines a split of a shared cell touched, and a mirrored block is read back as mirrored. ar-1713
    (load resistors drawn with ground on top) is drawn at rung 0."""
    from itertools import combinations

    from n2s.bench7 import load_design
    from n2s.fidelity import cluster_ranks, pitch

    def sgn(x):
        return (x > 0) - (x < 0)

    for pid in ("ag-1077", "ar-510", "ar-1713"):
        deck, ref = _dev(pid)
        c = load_design(deck, pid, flatten=False)
        plan = plan_from_drawing(ref, c, pin=True)
        r = realize_plan(c, plan)
        lp = r.info["label_pitch"]          # round 8: label_pitch "keep" may take a wider rung for the label nets
        assert r.exact and r.info["pinned"] and lp["rung_first"] == 0 and (r.rung == 0 or lp["wider"]), \
            (pid, r.rung, r.info.get("route_failed"), lp)
        pl, dr = r.placement, r.drawing
        cen = {n: d.center() for n, d in dr.devices.items()}
        p = pitch(cen)
        rk = {"row": cluster_ranks({n: y for n, (x, y) in cen.items()}, 0.35 * p),
              "col": cluster_ranks({n: x for n, (x, y) in cen.items()}, 0.35 * p)}
        bad = [(a, b, ax) for a, b in combinations(sorted(cen), 2) for ax, sl in (("row", pl.row), ("col", pl.col))
               if sgn(rk[ax][a] - rk[ax][b]) != sgn(sl[a] - sl[b])]
        assert not bad, (pid, bad[:6])
        touched = set()                                      # devices on a line a split moved
        for s_ in r.info["pin_splits"]:
            touched |= set(s_["devices"]) | set(s_["joined"])
        bad = [a for a in adherence(plan, dr) if not a["honoured"] and a["decision"]["type"] in
               ("row", "col", "orient") and a["decision"].get("dev") not in touched]
        assert not bad, (pid, bad)
        od = {n: orientation_descriptor(d) for n, d in dr.devices.items()}
        assert all(od[n]["axis"] == ax and od[n]["first"] == plan["first"][n] for n, ax in plan["axis"].items())
    deck, ref = _dev("ar-510")
    c = load_design(deck, "ar-510", flatten=False)
    plan = plan_from_drawing(ref, c, pin=True)
    assert plan["flip_h"] == {"X1": False}
    r = realize_plan(c, {**plan, "flip_h": {"X1": True}})
    assert r.exact and plan_from_drawing(r.drawing, c, pin=True)["flip_h"] == {"X1": True}


@pytest.mark.skipif(shutil.which("xschem") is None, reason="xschem not installed")
def test_pinned_version_through_the_session_gate(tmp_path):
    from n2s.studio.session import Session
    s = Session(OTA, tmp_path / "ota", "ota", render=False)
    v = s.from_plan(OTA_PLAN, "pinned")
    assert v.deliverable and v.rung == 0, v.checks
    assert v.metrics["pin"]["pinned"] is True and v.metrics["pin"]["splits"] == []
    assert v.metrics["pin"]["unsupported"] == [] and "relaxed" not in v.metrics["pin"]
    assert _slots(plan_from_drawing(s.drawing(v.idx), s.circuit)) == _slots(OTA_PLAN)
    w = s.from_plan({k: v_ for k, v_ in OTA_PLAN.items() if k != "pin"}, "free")
    assert "pin" not in w.metrics
    # plan ops start from the drawn grid: a split shared cell (M5 drawn just right of M6) reads as two columns
    from n2s.studio.ops import plan_base
    shared = {**OTA_PLAN, "rows": {**OTA_PLAN["rows"], "M5": 2}, "cols": {**OTA_PLAN["cols"], "M5": 0},
              "xy": {"M6": [0.0, 2.0], "M5": [0.3, 2.0]}}
    x = s.from_plan(shared, "pinned-split")
    pb = plan_base(s, x.idx)
    assert (pb["plan"]["cols"]["M6"], pb["plan"]["cols"]["M5"]) == (0, 1) and "xy" not in pb["plan"]
    assert "drawn grid" in pb["note"] and x.metrics["pin"]["slots"]["M5"] == [2, 1]
    refused = s.from_plan({"pin": True}, "refused")
    assert refused.metrics["pin"]["pinned"] is False and refused.metrics["pin"]["refused"]["coverage"] == 0.0
