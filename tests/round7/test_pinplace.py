"""Pinned placement (n2s.pinplace): a plan with "pin": true keeps the drawn arrangement exactly (rows / cols as hard
slots, shared cells split by the drawn centres, empty lines dropped, unplanned devices filled in next to their
neighbours), the drawn orientation (transistor gate side and upside-down, two-terminal axis and direction, block
mirror), and leaves everything else (routing, rails, labels, ports, exactness ladder) to the engine. Plans without
"pin" are not affected by the new keys.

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

from n2s.drawing import orientation_descriptor  # noqa: E402
from n2s.engine7 import realize_plan  # noqa: E402
from n2s.pinplace import PIN_KEYS, PIN_SCHEMA, pin_place, pin_slots, split_collisions  # noqa: E402
from n2s.studio import tools as T  # noqa: E402
from n2s.studio.draft import plan_from_drawing, sanitize_plan  # noqa: E402
from n2s.studio.ops import adherence  # noqa: E402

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
    assert splits == [{"cell": [0, 0], "devices": ["A", "B"], "axis": "col"}]
    # A and B get adjacent columns in drawn order; C (same column, drawn under B) follows B; D and E shift right
    assert col == {"A": 0, "B": 1, "C": 1, "D": 2, "E": 2} and row == {"A": 0, "B": 0, "C": 1, "D": 1, "E": 0}
    # centres differing more in y: the cell is split into rows instead
    row, col = {"A": 0, "B": 0, "C": 1}, {"A": 0, "B": 0, "C": 0}
    assert split_collisions(row, col, {"A": (0, 0.3), "B": (0.1, 0.0), "C": (0, 1)})[0]["axis"] == "row"
    assert (row, col) == ({"B": 0, "A": 1, "C": 2}, {"A": 0, "B": 0, "C": 0})
    # without centres: columns, name order; three in one cell; never a new shared cell
    row, col = {"Z": 0, "Y": 0, "X": 0, "W": 1}, {"Z": 2, "Y": 2, "X": 2, "W": 3}
    assert split_collisions(row, col) == [{"cell": [0, 2], "devices": ["X", "Y", "Z"], "axis": "col"}]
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
    assert r.info["pin_splits"] == [{"cell": [2, 0], "devices": ["M6", "M5"], "axis": "col"}]
    assert set(r.info["pin"]["filled"]) == {"CL"}
    pl = r.placement
    assert pl.col["M5"] == pl.col["M6"] + 1 and pl.row["M5"] == pl.row["M6"]
    assert len({(pl.row[d], pl.col[d]) for d in pl.row}) == len(c.devices)
    assert realize_plan(c, {}).info["pinned"] is False


# ============================================================================================== no change without pin
def test_pin_keys_change_nothing_without_pin():
    c = _circuit(OTA)
    plan = {k: v for k, v in OTA_PLAN.items() if k != "pin"}
    extra = {"axis": {"CL": "H"}, "first": {"CL": "n"}, "flip_h": {}, "xy": {"M1": [0, 0]}}
    a = realize_plan(c, plan).drawing.to_json(sort_keys=True)
    b = realize_plan(c, {**plan, **extra}).drawing.to_json(sort_keys=True)
    assert a == b
    # plan_from_drawing: pin=True adds the pin keys and changes nothing else
    dr = realize_plan(c, OTA_PLAN).drawing
    p0, p1 = plan_from_drawing(dr, c), plan_from_drawing(dr, c, pin=True)
    assert not set(p0) & set(PIN_KEYS) and {k: v for k, v in p1.items() if k not in PIN_KEYS} == p0
    assert p1["pin"] is True and set(p1["xy"]) == {d.name for d in c.devices}


# ============================================================================================== workbench plans
def _patched_tools(monkeypatch):
    """The proposed n2s.studio.tools change: PLAN_KEYS += PIN_KEYS; PLAN_SCHEMA properties += PIN_SCHEMA."""
    schema = copy.deepcopy(T.PLAN_SCHEMA)
    schema["properties"].update(PIN_SCHEMA)
    monkeypatch.setattr(T, "PLAN_KEYS", T.PLAN_KEYS + PIN_KEYS)
    monkeypatch.setattr(T, "PLAN_SCHEMA", schema)


def test_sanitize_keeps_valid_pin_keys_once_the_workbench_accepts_them(monkeypatch):
    c = _circuit(RC)
    s = types.SimpleNamespace(circuit=c)
    raw = {"pin": True, "rows": {"R1": 0}, "cols": {"R1": 0}, "source": "draft",
           "axis": {"R1": "H", "V1": "H", "C1": "V", "Q9": "V", "R2": "X"},
           "first": {"R1": "n", "C1": "a", "C2": "n"}, "flip_h": {"R1": "yes"},
           "xy": {"R1": [0, 1.5], "C1": [1, "2"], "M9": [0, 0]}}
    plan, dropped = sanitize_plan(s, raw)                      # today: the workbench drops the pin keys
    assert not set(plan) & set(PIN_KEYS) and set(PIN_KEYS) <= set(dropped)
    _patched_tools(monkeypatch)
    plan, dropped = sanitize_plan(s, raw)
    assert T.plan_problems(s, plan) == []
    assert plan == {"rows": {"R1": 0}, "cols": {"R1": 0}, "pin": True, "axis": {"R1": "H", "C1": "V"},
                    "first": {"R1": "n", "C2": "n"}, "flip_h": {}, "xy": {"R1": [0, 1.5]}}
    why = {(k, x["item"]): x["why"] for k, xs in dropped.items() for x in xs}
    assert why[("axis", "V1")] == "no horizontal vsrc symbol" and why[("axis", "Q9")] == "unknown device"
    assert "not a pin role" in why[("first", "C1")] and ("flip_h", "R1") in why and ("xy", "C1") in why


def test_reference_intent_round_trip_on_dev_pairs():
    """The official drawing's arrangement survives pinned realisation (rows / columns / orientation honoured as
    read back), and a mirrored block is read back as mirrored."""
    from n2s.bench7 import load_design
    for pid in ("ag-1077", "ar-510"):
        deck, ref = _dev(pid)
        c = load_design(deck, pid, flatten=False)
        plan = plan_from_drawing(ref, c, pin=True)
        r = realize_plan(c, plan)
        assert r.exact, pid
        split = {d for s_ in r.info["pin_splits"] for d in s_["devices"]}
        bad = [a for a in adherence(plan, r.drawing) if not a["honoured"] and a["decision"]["type"] in
               ("col", "orient") and a["decision"].get("dev") not in split]
        assert not bad, (pid, bad)
        od = {n: orientation_descriptor(d) for n, d in r.drawing.devices.items()}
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
    assert v.metrics["pin"]["splits"] == [] and v.metrics["pin"]["unsupported"] == []
    assert _slots(plan_from_drawing(s.drawing(v.idx), s.circuit)) == _slots(OTA_PLAN)
    w = s.from_plan({k: v_ for k, v_ in OTA_PLAN.items() if k != "pin"}, "free")
    assert "pin" not in w.metrics
