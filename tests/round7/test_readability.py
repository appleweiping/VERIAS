"""Engine readability steps (round 7, refine-logs/round7/READABILITY.md; spec READABILITY_SPEC.md section 2): the
engine defaults and plan keys the gated steps add.

s1 (C3's sideways fix, then C1):
  * draft.plan_from_drawing gives no orient entry for a transistor drawn sideways (drain / collector pointing left or
    right), also without pin (it used to get flip_v true: drawn upside down); pin=True lists it in not_carried;
  * a plan with rows or cols is placed as ONE placement: its label nets are still drawn as labels but no longer cut
    the circuit into islands, and no island-bridge net is labelled automatically; plans with only relations and empty
    plans keep the round-2 island cut (and place exactly as before); plan["islands"] (bool) overrides the default;
  * the key is exposed: the model-facing draw_plan schema, sanitize_plan, the `islands` plan op, the decision list
    and the adherence readback (read from the placement record, Version.metrics["islands"]).

No model calls; the engine only, plus one test that stages through xschem when it is installed. The inline circuits are
our own; the comparison with the previous engine reads place.py from git history (skipped without it)."""
from __future__ import annotations

import copy
import subprocess
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.drawing import label_nets as drawn_label_nets  # noqa: E402
from n2s.drawing import orientation_descriptor  # noqa: E402
from n2s.engine7 import realize_plan  # noqa: E402
from n2s.place import place, plan_islands  # noqa: E402
from n2s.recognize import recognize  # noqa: E402
from n2s.studio import ops as O  # noqa: E402
from n2s.studio import tools as T  # noqa: E402
from n2s.studio.draft import plan_from_drawing, sanitize_plan, sideways  # noqa: E402

S0_REV = "7a62bd19"          # readability step s0 (the engine before s1)

OTA = """* five-transistor OTA with a bias mirror, a clamp diode and a load cap (n2s readability test circuit)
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

TWO_STAGES = """* two independent stages sharing only a bias net (n2s readability test circuit)
.subckt dut VDD VSS VBIAS INA INB OUTA OUTB
M1 OUTA INA SA VSS nmos
M2 SA VBIAS VSS VSS nmos
M3 OUTA OUTA VDD VDD pmos
M4 OUTB INB SB VSS nmos
M5 SB VBIAS VSS VSS nmos
M6 OUTB OUTB VDD VDD pmos
.ends dut
.end
"""

# an arrangement for the OTA (as plan_from_drawing reads one): T is a label net, which used to cut the OTA into the
# differential half {M1..M4, D1, CL} and the bias half {M5, M6}
OTA_ROWS = {"M3": 0, "M4": 0, "D1": 0, "M1": 1, "M2": 1, "CL": 1, "M5": 2, "M6": 2}
OTA_COLS = {"M3": 0, "M1": 0, "M5": 0, "M4": 1, "M2": 1, "M6": 1, "D1": 2, "CL": 2}
OTA_ARR = {"rows": OTA_ROWS, "cols": OTA_COLS, "label_nets": ["T"]}
TS_ARR = {"rows": {"M3": 0, "M6": 0, "M1": 1, "M4": 1, "M2": 2, "M5": 2},
          "cols": {"M3": 0, "M1": 0, "M2": 0, "M6": 1, "M4": 1, "M5": 1}}


def _circuit(deck, name="t"):
    from n2s.bench7 import load_design
    return load_design(deck, name, flatten=False)


def _slots(pl) -> dict:
    return {"row": dict(pl.row), "col": dict(pl.col), "flipH": dict(pl.flipH), "flipV": dict(pl.flipV),
            "n_rows": pl.n_rows, "n_cols": pl.n_cols, "auto": sorted(getattr(pl, "auto_labels", set())),
            "n_islands": getattr(pl, "n_islands", 1)}


# ============================================================================================== C3: sideways fix
def _turn(dev, *, dy: float = 0.0):
    """Turn a drawn transistor's channel horizontal: drain left, source right (dy: a small height difference)."""
    hi, lo = ("c", "e") if dev.kind in ("npn", "pnp") else ("d", "s")
    cx, cy = dev.center()
    dev.pins[hi].x, dev.pins[hi].y = cx - 30, cy + dy
    dev.pins[lo].x, dev.pins[lo].y = cx + 30, cy


def test_sideways_transistor_gets_no_orient_entry_with_or_without_pin():
    c = _circuit(OTA)
    dr = realize_plan(c, {}).drawing
    base = plan_from_drawing(dr, c)
    assert {"M3", "M4", "M1"} <= set(base["orient"])
    side = copy.deepcopy(dr)
    _turn(side.devices["M3"])                                   # a sideways PMOS (drain pointing left)
    _turn(side.devices["M1"], dy=4.0)                           # a sideways NMOS, channel not exactly level
    assert orientation_descriptor(side.devices["M3"])["drain"] == "Lf"
    assert sideways(side.devices["M3"], "pmos") and sideways(side.devices["M1"], "nmos")
    assert not sideways(dr.devices["M4"], "pmos")
    p0 = plan_from_drawing(side, c)
    assert "M3" not in p0["orient"] and "M1" not in p0["orient"]          # no flip_v (and no tie-break gate side)
    assert p0["orient"] == {k: v for k, v in base["orient"].items() if k not in ("M1", "M3")}
    # pin=True: the same orient, the parts reported in not_carried, and nothing else differs from pin=False
    p1 = plan_from_drawing(side, c, pin=True)
    assert p1["orient"] == p0["orient"]
    assert {(e["dev"], e["what"]) for e in p1["not_carried"]} == {("M1", "rotated transistor"),
                                                                  ("M3", "rotated transistor")}
    from n2s.pinplace import PIN_KEYS
    assert {k: v for k, v in p1.items() if k not in PIN_KEYS} == p0
    # the realised oracle-style plan draws M3 upright (PMOS source up), no longer upside down
    r = realize_plan(c, {k: v for k, v in p0.items() if k != "source"})
    assert r.exact and orientation_descriptor(r.drawing.devices["M3"])["drain"] == "D"


def test_upside_down_upright_transistor_still_gets_flip_v():
    """The fix concerns sideways transistors only: a PMOS drawn upright but upside down keeps flip_v true."""
    c = _circuit(OTA)
    r = realize_plan(c, {"orient": {"M4": {"gate": "L", "flip_v": True}}})
    assert r.exact and orientation_descriptor(r.drawing.devices["M4"])["drain"] == "U"
    assert plan_from_drawing(r.drawing, c)["orient"]["M4"] == {"gate": "L", "flip_v": True}


# ============================================================================================== C1: islands
def test_plan_islands_default_and_override():
    assert plan_islands(None) is True and plan_islands({}) is True
    assert plan_islands({"relations": [["M1", "left_of", "M2"]], "label_nets": ["T"]}) is True      # prior-style
    assert plan_islands({"rows": {"M1": 0}}) is False and plan_islands({"cols": {"M1": 0}}) is False
    assert plan_islands({"rows": {}, "cols": {}}) is True                 # empty slot dicts are no arrangement
    assert plan_islands({"rows": {"M1": 0}, "islands": True}) is True
    assert plan_islands({"islands": False}) is False
    assert plan_islands({"rows": {"M1": 0}, "islands": "yes"}) is False   # not a boolean: the default


def test_arrangement_plan_is_one_placement_and_label_nets_stay_labels():
    c = _circuit(OTA)
    r = realize_plan(c, OTA_ARR)
    assert r.exact and r.rung == 0
    assert r.placement.n_islands == 1 and r.placement.islands_cut is False and not r.placement.auto_labels
    assert r.info["islands"] == {"cut": False, "n": 1, "auto_labels": [], "pinned": False}
    assert "T" in drawn_label_nets(r.drawing)                    # still drawn with labels
    # islands: true restores the island cut (T cuts the bias half off), T still a label
    r2 = realize_plan(c, {**OTA_ARR, "islands": True})
    assert r2.exact and r2.placement.n_islands == 2 and r2.placement.islands_cut is True
    assert r2.info["islands"]["cut"] is True and "T" in drawn_label_nets(r2.drawing)
    # relations only (prior-style): the cut is kept by default; islands: false removes it
    rel = {"relations": [["M1", "left_of", "M2"]], "label_nets": ["T"]}
    assert realize_plan(c, rel).placement.n_islands == 2
    r3 = realize_plan(c, {**rel, "islands": False})
    assert r3.exact and r3.placement.n_islands == 1 and "T" in drawn_label_nets(r3.drawing)


def test_arrangement_plan_adds_no_automatic_bridge_labels():
    c = _circuit(TWO_STAGES)
    assert realize_plan(c, {}).placement.auto_labels == {"VBIAS"}           # the round-2 default for empty plans
    r = realize_plan(c, TS_ARR)
    assert r.exact and r.placement.n_islands == 1 and not r.placement.auto_labels
    assert "VBIAS" not in drawn_label_nets(r.drawing)
    assert realize_plan(c, {**TS_ARR, "islands": True}).placement.auto_labels == {"VBIAS"}
    assert not realize_plan(c, {"islands": False}).placement.auto_labels


def test_empty_and_relation_plans_place_exactly_as_before_golden():
    """Golden: plans without rows / cols place as the explicit round-2 island mode does, and the two-stage circuit's
    empty-plan placement is the recorded one."""
    for deck, plan in ((OTA, {}), (TWO_STAGES, {}), (OTA, {"relations": [["M1", "left_of", "M2"]],
                                                             "label_nets": ["T"]})):
        c = _circuit(deck)
        st = recognize(c)
        a = place(c, st, plan=plan or None, time_limit=5.0, seed=0)
        b = place(c, st, plan=plan or None, time_limit=5.0, seed=0, islands=True)
        assert _slots(a) == _slots(b)
        assert a.islands_cut is True
    c = _circuit(TWO_STAGES)
    pl = place(c, recognize(c), plan=None, time_limit=5.0, seed=0)
    assert pl.n_islands == 2 and pl.auto_labels == {"VBIAS"}
    assert {d: (pl.row[d], pl.col[d]) for d in pl.row} == GOLDEN_TWO_STAGES


GOLDEN_TWO_STAGES = {"M1": (1, 0), "M2": (2, 0), "M3": (0, 0), "M4": (1, 1), "M5": (2, 1), "M6": (0, 1)}


def _load_s0_place():
    src = subprocess.run(["git", "show", f"{S0_REV}:src/n2s/place.py"], cwd=ROOT, capture_output=True, check=False)
    if src.returncode != 0:
        pytest.skip(f"git history with {S0_REV} not available")
    m = types.ModuleType("n2s.place")
    m.__package__ = "n2s"
    m.__file__ = str(ROOT / "src" / "n2s" / "place.py")
    exec(compile(src.stdout.decode(), f"{S0_REV}:place.py", "exec"), m.__dict__)
    return m


def test_plans_without_rows_or_cols_place_as_step_s0():
    """The step-s0 placer (read from git) and this one agree on every plan without rows / cols, and on a plan with
    them once islands: true asks for the old mode (the s0 placer ignores the key)."""
    old = _load_s0_place()
    rel = {"relations": [["M1", "left_of", "M2"], ["M5", "same_col", "M6", 9]], "label_nets": ["T"]}
    for deck, plan in ((OTA, {}), (TWO_STAGES, {}), (OTA, rel), (OTA, {**OTA_ARR, "islands": True}),
                       (TWO_STAGES, {"wire_nets": ["VBIAS"]})):
        c = _circuit(deck)
        st = recognize(c)
        new_pl = place(c, st, plan=plan or None, time_limit=5.0, seed=0)
        old_pl = old.place(c, st, plan=plan or None, time_limit=5.0, seed=0)
        assert _slots(new_pl) == _slots(old_pl), (deck[:40], plan)


# ============================================================================================== plan exposure
def test_islands_key_in_the_model_schema_and_validated():
    assert "islands" in T.MODEL_PLAN_KEYS and "islands" in T.PLAN_KEYS
    assert T.MODEL_PLAN_SCHEMA["properties"]["islands"]["type"] == "boolean"
    draw = next(d for d in T.tool_defs() if d["name"] == "draw_plan")
    assert "islands" in draw["description"] and len(draw["description"]) <= 900
    assert T.validate({"islands": False}, T.PLAN_SCHEMA, "plan") == []
    assert T.validate({"islands": "no"}, T.PLAN_SCHEMA, "plan") == ["plan.islands: expected boolean, got str"]


def test_sanitize_keeps_a_boolean_islands_and_drops_anything_else():
    s = types.SimpleNamespace(circuit=_circuit(OTA))
    p, dropped = sanitize_plan(s, {**OTA_ARR, "islands": True, "source": "drawing"})
    assert p["islands"] is True and "islands" not in dropped
    p, dropped = sanitize_plan(s, {**OTA_ARR, "islands": "false"})
    assert "islands" not in p and dropped["islands"][0]["item"] == "false"
    assert "not a boolean" in dropped["islands"][0]["why"] and p["rows"] == OTA_ROWS


def test_islands_op_decision_and_readback():
    c = _circuit(OTA)
    p, res = O.apply_plan_ops(OTA_ARR, [{"op": "islands", "value": True}], c)
    assert res[0]["status"] == "applied" and res[0]["decisions"] == ["islands"] and p["islands"] is True
    p2, res2 = O.apply_plan_ops(p, [{"op": "islands", "args": ["false"]}], c)
    assert res2[0]["status"] == "applied" and p2["islands"] is False and "superseded" not in res2[0]
    _, bad = O.apply_plan_ops(OTA_ARR, [{"op": "islands", "value": "maybe"}], c)
    assert bad[0]["status"] == "refused" and "value must be true or false" in bad[0]["reason"]
    _, pinned = O.apply_plan_ops({**OTA_ARR, "pin": True}, [{"op": "islands", "value": True}], c)
    assert pinned[0]["status"] == "refused" and "pinned" in pinned[0]["reason"]
    assert "islands(value)" in O.ops_help()
    # decisions: only a boolean islands is a decision
    assert {"type": "islands", "value": False, "id": "islands"} in O.plan_decisions(p2)
    assert not [d for d in O.plan_decisions(OTA_ARR) if d["type"] == "islands"]
    # readback: from the placement record (the drawing does not show the placement mode)
    r = realize_plan(c, p2)
    adh = {a["id"]: a for a in O.adherence(p2, r.drawing, r.info["islands"])}
    assert adh["islands"]["honoured"] and "one placement" in adh["islands"]["detail"]
    adh = {a["id"]: a for a in O.adherence({**p2, "islands": True}, r.drawing, r.info["islands"])}
    assert not adh["islands"]["honoured"]
    adh = {a["id"]: a for a in O.adherence(p2, r.drawing)}
    assert not adh["islands"]["honoured"] and "no placement record" in adh["islands"]["detail"]
    r4 = realize_plan(c, {**OTA_ARR, "islands": True})
    adh = {a["id"]: a for a in O.adherence({**OTA_ARR, "islands": True}, r4.drawing, r4.info["islands"])}
    assert adh["islands"]["honoured"] and "2 island(s)" in adh["islands"]["detail"]


@pytest.mark.skipif(__import__("shutil").which("xschem") is None, reason="xschem not installed")
def test_session_records_the_placement_and_reads_islands_back(tmp_path):
    from n2s.studio.session import Session
    s = Session(OTA, tmp_path / "s", "ota", render=False)
    v = s.from_plan({**OTA_ARR, "islands": False}, "arr")
    assert v.deliverable, v.checks
    assert v.metrics["islands"]["cut"] is False and v.metrics["islands"]["n"] == 1
    adh = O.annotate_adherence(s, v)
    assert {a["id"]: a["honoured"] for a in adh}["islands"] is True
    assert O.placement_record(s, v) == v.metrics["islands"]
