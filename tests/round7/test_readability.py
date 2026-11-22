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

s2 (C3): the two-terminal axis / first in the soft placer (section s2 below).

s3 (C2): the label policy after placement (n2s.labelpolicy, plan key label_policy; section s3 below).

s4 (C4): ports (n2s.portpolicy, plan key port_policy; n2s.portcheck measures the glyphs; section s4 below).

No model calls; the engine only, plus tests that stage through xschem when it is installed. The inline circuits are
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
    from n2s.pinplace import PIN_ONLY_KEYS
    # axis / first come either way (s2); label_pitch "keep" comes with pin (round 8, K2 fix)
    assert {k: v for k, v in p1.items() if k not in PIN_ONLY_KEYS + ("label_pitch",)} == p0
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


def _load_place(rev: str):
    """place.py as of git revision `rev` (our own history), as a module of the n2s package (skipped without git)."""
    src = subprocess.run(["git", "show", f"{rev}:src/n2s/place.py"], cwd=ROOT, capture_output=True, check=False)
    if src.returncode != 0:
        pytest.skip(f"git history with {rev} not available")
    m = types.ModuleType("n2s.place")
    m.__package__ = "n2s"
    m.__file__ = str(ROOT / "src" / "n2s" / "place.py")
    exec(compile(src.stdout.decode(), f"{rev}:place.py", "exec"), m.__dict__)  # noqa: S102 - our own committed source
    return m


def _load_s0_place():
    return _load_place(S0_REV)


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


# ============================================================================================== s2: C3 axis / first
# s2 (spec C3): the two-terminal axis and direction (plan keys axis / first, the pinned keys) in the soft path too:
#   * n2s.pinplace.two_terminal_pose is shared by pin_place and place._place_single: before placement a vertical part
#     with a direction joins the current-flow rows (not against the plan's own rows; the row count follows); after
#     placement a horizontal part with `first` gets its side (flipH) and is fixed, so realize's "p toward its
#     connections" heuristic keeps it;
#   * axis / first are model-facing keys (MODEL_PLAN_KEYS, once in PLAN_KEYS), plan_from_drawing emits them without
#     pin, sanitize validates them without pin and maps a net name in `first` to the pin role, the `axis` plan op,
#     decisions and the adherence readback.
S1_REV = "6c1a6018"          # readability step s1 (the engine before s2)

DIV = """* a PMOS pass device with a feedback divider and a load cap (n2s readability test circuit)
.subckt dut VDD VSS VIN VOUT
M1 VOUT G VDD VDD pmos W=10u L=0.5u
M2 G VIN FB VSS nmos W=2u L=0.5u
R1 VOUT FB 10k
R2 FB VSS 10k
C1 VOUT VSS 1p
.ends dut
.end
"""

SW = """* a sampling switch, a series resistor and a hold cap (n2s readability test circuit)
.subckt dut VIN VOUT CLK VSS
S1 VIN A CLK VSS sw
R1 A VOUT 1k
C1 VOUT VSS 1p
.ends dut
.end
"""


def test_axis_first_join_the_current_flow_rows_in_the_soft_placer():
    """R1 (VOUT - FB) has no current-flow level of its own: the engine draws it horizontal. axis V / first p puts it
    vertical with VOUT on top, between M1 (VOUT below it) and R2 (FB on top), as the official divider."""
    c = _circuit(DIV)
    st = recognize(c)
    base = place(c, st, plan={"rows": {"M1": 0}}, time_limit=5.0, seed=0)
    assert base.info["R1"].vertical is False and base.info["R1"].upper is None
    pl = place(c, st, plan={"rows": {"M1": 0}, "axis": {"R1": "V"}, "first": {"R1": "p"}}, time_limit=5.0, seed=0)
    inf = pl.info["R1"]
    assert inf.vertical is True and (inf.upper, inf.lower) == ("VOUT", "FB")
    assert pl.row["M1"] < pl.row["R1"] < pl.row["R2"]
    # the net names the same pin: first "VOUT" == first "p"
    pl2 = place(c, st, plan={"rows": {"M1": 0}, "axis": {"R1": "V"}, "first": {"R1": "VOUT"}}, time_limit=5.0, seed=0)
    assert _slots(pl2) == _slots(pl)
    r = realize_plan(c, {"rows": {"M1": 0}, "axis": {"R1": "V"}, "first": {"R1": "VOUT"}})
    assert r.exact and orientation_descriptor(r.drawing.devices["R1"]) == {"axis": "V", "first": "p"}
    # upside down on request: FB on top
    r2 = realize_plan(c, {"rows": {"M1": 0}, "axis": {"R1": "V"}, "first": {"R1": "n"}})
    assert r2.exact and orientation_descriptor(r2.drawing.devices["R1"]) == {"axis": "V", "first": "n"}


def test_plan_rows_win_over_the_current_flow_of_a_posed_part():
    """A posed vertical part joins the current-flow rows, except against the plan's own rows: R1 (VOUT on top) planned
    ABOVE M1, which drives VOUT (a feedback divider hung from an output bus at the top, as ag-1694's), is not pushed
    below M1 (M1's supply-row cost lifts it into R1's row); the plan the other way round, or no plan row for R1 (the
    first test), keeps the flow: R1 below M1."""
    c = _circuit(DIV)
    st = recognize(c)
    pose = {"axis": {"R1": "V"}, "first": {"R1": "p"}}
    pl = place(c, st, plan={"rows": {"R1": 0, "M1": 1}, **pose}, time_limit=5.0, seed=0)
    assert pl.info["R1"].upper == "VOUT" and pl.row["R1"] == 0 and pl.row["R1"] <= pl.row["M1"]
    pl2 = place(c, st, plan={"rows": {"M1": 0, "R1": 1}, **pose}, time_limit=5.0, seed=0)
    assert pl2.row["M1"] < pl2.row["R1"]
    r = realize_plan(c, {"rows": {"R1": 0, "M1": 1}, **pose})
    assert r.exact and orientation_descriptor(r.drawing.devices["R1"]) == {"axis": "V", "first": "p"}


def test_horizontal_first_is_fixed_and_kept_by_realize():
    """A horizontal part with `first` keeps its side: realize's heuristic (p toward its connections) does not undo it,
    either way round; a switch's `first` is the pin drawn on the left."""
    c = _circuit(SW)
    for f in ("p", "n"):
        r = realize_plan(c, {"cols": {"S1": 0, "R1": 1, "C1": 2}, "axis": {"R1": "H"}, "first": {"R1": f}})
        assert r.exact and r.placement.flipH["R1"] is (f == "n") and "R1" in r.placement.fixed
        assert orientation_descriptor(r.drawing.devices["R1"]) == {"axis": "H", "first": f}
    free = realize_plan(c, {"cols": {"S1": 0, "R1": 1, "C1": 2}, "axis": {"R1": "H"}})
    assert "R1" not in free.placement.fixed                     # no first: the engine's own side
    r = realize_plan(c, {"cols": {"S1": 0, "R1": 1, "C1": 2}, "first": {"S1": "n"}})
    s1 = r.drawing.devices["S1"]
    assert r.exact and r.placement.flipH["S1"] is True and s1.pins["n"].x < s1.pins["p"].x


def test_axis_first_in_an_island_cut_and_unknown_or_wrong_entries_are_ignored():
    """A plan with relations only (island cut) applies axis / first inside each island; entries the soft placer
    cannot honour (a transistor, a horizontal source, a net not on the part) leave the engine default."""
    c = _circuit(DIV)
    st = recognize(c)
    rel = {"relations": [["M1", "left_of", "M2"]], "label_nets": ["FB"], "axis": {"R1": "V"}, "first": {"R1": "p"}}
    pl = place(c, st, plan=rel, time_limit=5.0, seed=0)
    assert pl.islands_cut and pl.info["R1"].vertical and pl.info["R1"].upper == "VOUT"
    plain = place(c, st, plan={"rows": {"M1": 0}}, time_limit=5.0, seed=0)
    junk = place(c, st, plan={"rows": {"M1": 0}, "axis": {"M1": "H", "ZZ": "V"}, "first": {"R1": "VDD", "C1": "q"}},
                 time_limit=5.0, seed=0)
    assert _slots(junk) == _slots(plain) and junk.fixed == plain.fixed


def _load_s1_place():
    return _load_place(S1_REV)


def test_plans_without_axis_or_first_place_as_step_s1():
    """Golden: the step-s1 placer (read from git) and this one agree on every plan without axis / first."""
    old = _load_s1_place()
    for deck, plan in ((OTA, {}), (OTA, OTA_ARR), (DIV, {"rows": {"M1": 0}}), (SW, {"cols": {"S1": 0, "R1": 1}}),
                       (TWO_STAGES, TS_ARR), (OTA, {"relations": [["M1", "left_of", "M2"]], "label_nets": ["T"]})):
        c = _circuit(deck)
        st = recognize(c)
        new_pl = place(c, st, plan=plan or None, time_limit=5.0, seed=0)
        old_pl = old.place(c, st, plan=plan or None, time_limit=5.0, seed=0)
        assert _slots(new_pl) == _slots(old_pl) and new_pl.fixed == old_pl.fixed, (deck[:40], plan)


def test_pinned_and_soft_placers_share_the_pose_helper():
    """pin_place's two-terminal handling is two_terminal_pose with every=True: the same infos and flips."""
    from n2s.pinplace import apply_pose, pin_place, two_terminal_pose
    from n2s.place import Placement, analyze_devices
    c = _circuit(DIV)
    plan = {"pin": True, "rows": {"M1": 0, "R1": 1, "C1": 1, "M2": 2, "R2": 3},
            "cols": {"M1": 0, "R1": 0, "C1": 1, "M2": 1, "R2": 0},
            "axis": {"R1": "V", "C1": "V"}, "first": {"R1": "VOUT", "C1": "n"}}
    pp = pin_place(c, None, plan)
    infos, _ = analyze_devices(c)
    post, uns, ign = two_terminal_pose(c, infos, plan["axis"], plan["first"], every=True)
    assert not uns and not ign
    pl = Placement(row={}, col={}, info=infos)
    apply_pose(pl, post)
    for d in ("R1", "R2", "C1"):
        assert (infos[d].vertical, infos[d].upper, infos[d].lower) == \
            (pp.info[d].vertical, pp.info[d].upper, pp.info[d].lower)
        assert pl.flipV.get(d) == pp.flipV.get(d)
    assert (infos["R1"].upper, infos["C1"].upper) == ("VOUT", "VSS")
    assert pp.flipV["C1"] is True                              # ground on top: its marker is drawn upside down
    # the soft path touches only the named parts
    infos2, _ = analyze_devices(c)
    post2, _, _ = two_terminal_pose(c, infos2, {"R1": "V"}, {})
    assert set(post2) == {"R1"}


def test_relaxed_pin_tries_axis_first_then_without():
    """When the pinned slots route at no pitch, the soft placer seeded with them keeps axis / first; if that cannot
    be drawn exactly either, it is tried without them (the pre-s2 relaxation)."""
    from n2s import pinplace as PP
    gt = """* a load resistor drawn with ground on top (n2s readability test circuit)
.subckt dut IN OUT VDD VSS
M1 OUT IN VDD VDD pmos W=1u L=1u
R1 VSS OUT 1k
C1 OUT VSS 1p
.ends dut
.end
"""
    plan = {"pin": True, "rows": {"M1": 0, "R1": 1, "C1": 1}, "cols": {"M1": 0, "R1": 0, "C1": 1},
            "axis": {"R1": "V", "C1": "V"}, "first": {"R1": "p", "C1": "p"}}
    c = _circuit(gt)
    mp = pytest.MonkeyPatch()
    try:
        mp.setattr(PP, "wrong_side_rail", lambda upper, lower: False)    # no upside-down marker: VSS on top fails
        r = realize_plan(c, plan)
    finally:
        mp.undo()
    assert r.exact and r.rung < 4 and r.info["pin_relaxed"]["two_terminal_pose"] is False


# ---------------------------------------------------------------------------------------------- plan exposure (s2)
def test_axis_first_are_model_keys_once_and_validated():
    from n2s.pinplace import PIN_KEYS
    assert {"axis", "first"} <= set(T.MODEL_PLAN_KEYS) and len(T.PLAN_KEYS) == len(set(T.PLAN_KEYS))
    assert set(T.PLAN_KEYS) == set(T.MODEL_PLAN_KEYS) | set(PIN_KEYS)
    sch = T.MODEL_PLAN_SCHEMA["properties"]
    assert sch["axis"]["additionalProperties"]["enum"] == ["V", "H"]
    assert sch["first"]["additionalProperties"] == {"type": "string"}          # a role or a net name
    draw = next(d for d in T.tool_defs() if d["name"] == "draw_plan")
    assert "axis" in draw["description"] and "first" in draw["description"] and len(draw["description"]) <= 900
    s = types.SimpleNamespace(circuit=_circuit(DIV))
    assert T.plan_problems(s, {"axis": {"R1": "V"}, "first": {"R1": "VOUT", "C1": "n"}}) == []
    errs = T.plan_problems(s, {"axis": {"M1": "V", "R1": "X"}, "first": {"M2": "p"}})
    assert errs == ["plan.axis.R1: 'X' is not one of ['V', 'H']"]                 # schema first
    errs = T.plan_problems(s, {"axis": {"M1": "V"}, "first": {"M2": "p", "R1": "VDD", "ZZ": "p"}})
    assert any("plan.axis: M1 is a pmos" in e for e in errs)
    assert any("plan.first: M2 is a nmos" in e for e in errs)
    assert any("plan.first:" in e and "'VDD' is not a pin role of R1" in e for e in errs)
    assert any("unknown device 'ZZ'" in e for e in errs)


def test_sanitize_validates_axis_first_without_pin_and_maps_nets_to_roles():
    s = types.SimpleNamespace(circuit=_circuit(DIV))
    raw = {"rows": {"M1": 0}, "axis": {"R1": "V", "C1": "H", "M1": "V", "R2": "sideways"},
           "first": {"R1": "VOUT", "R2": "vss", "C1": "n", "M2": "p", "Q9": "p"}}
    p, dropped = sanitize_plan(s, raw)
    assert "pin" not in p and T.plan_problems(s, p) == []
    assert p["axis"] == {"R1": "V", "C1": "H"}
    assert p["first"] == {"R1": "p", "R2": "n", "C1": "n"}                     # nets mapped to roles (case-folded)
    why = {(k, str(x["item"])): x["why"] for k, xs in dropped.items() for x in xs}
    assert ("axis", "M1") in why and ("axis", "R2") in why and ("first", "M2") in why and ("first", "Q9") in why
    # a net on both pins is no direction; a role name of another kind is not case-folded onto a net
    both = types.SimpleNamespace(circuit=_circuit(""".subckt dut A B
R1 A A 1k
C1 A B 1p
.ends dut
.end
"""))
    p, dropped = sanitize_plan(both, {"first": {"R1": "A", "C1": "a"}})
    assert p.get("first") == {} and {x["item"] for x in dropped["first"]} == {"R1", "C1"}
    assert "both pins" in dropped["first"][0]["why"] or "both pins" in dropped["first"][1]["why"]


def test_plan_from_drawing_emits_axis_first_without_pin():
    c = _circuit(DIV)
    r = realize_plan(c, {"rows": {"M1": 0}, "axis": {"R1": "V"}, "first": {"R1": "n"}})
    p0 = plan_from_drawing(r.drawing, c)
    assert p0["axis"]["R1"] == "V" and p0["first"]["R1"] == "n" and set(p0["axis"]) == {"R1", "R2", "C1"}
    assert "pin" not in p0
    # the oracle-style plan read back draws the same two-terminal pose
    back = realize_plan(c, {k: v for k, v in p0.items() if k != "source"})
    assert back.exact
    for d in ("R1", "R2", "C1"):
        assert orientation_descriptor(back.drawing.devices[d]) == orientation_descriptor(r.drawing.devices[d])


def test_axis_op_round_trip_decisions_and_readback():
    c = _circuit(DIV)
    base = {"rows": {"M1": 0}}
    p, res = O.apply_plan_ops(base, [{"op": "axis", "dev": "R1", "axis": "v", "first": "vout"}], c)
    assert res[0]["status"] == "applied" and res[0]["decisions"] == ["axis:R1", "first:R1"]
    assert p["axis"] == {"R1": "V"} and p["first"] == {"R1": "p"} and "pin p" in res[0]["reason"]
    p2, res2 = O.apply_plan_ops(p, [{"op": "axis", "args": ["R1", None, "n"]}], c)
    assert res2[0]["status"] == "applied" and p2["first"] == {"R1": "n"} and p2["axis"] == {"R1": "V"}
    for bad, why in (({"dev": "M1", "axis": "V"}, "axis applies to two-terminal"),
                     ({"dev": "R1", "axis": "X"}, "axis must be V or H"),
                     ({"dev": "R1"}, "axis needs axis"),
                     ({"dev": "R1", "first": "VDD"}, "not a pin role of R1"),
                     ({"dev": "M2", "first": "p"}, "first applies to two-terminal parts and switches")):
        _, rr = O.apply_plan_ops(base, [{"op": "axis", **bad}], c)
        assert rr[0]["status"] == "refused" and why in rr[0]["reason"], (bad, rr[0]["reason"])
    _, rr = O.apply_plan_ops({**base, "pin": True}, [{"op": "axis", "dev": "R1", "axis": "V"}], c)
    assert rr[0]["status"] == "applied"                                 # pinned plans honour axis / first too
    assert "axis(dev, axis, first)" in O.ops_help()
    decs = {d["id"]: d for d in O.plan_decisions(p2)}
    assert decs["axis:R1"]["axis"] == "V" and decs["first:R1"]["first"] == "n"
    # readback on the drawing
    r = realize_plan(c, p2)
    adh = {a["id"]: a for a in O.adherence(p2, r.drawing)}
    assert adh["axis:R1"]["honoured"] and adh["first:R1"]["honoured"], adh
    wrong = {**p2, "axis": {"R1": "H"}, "first": {"R1": "VOUT"}}               # not what was drawn
    adh = {a["id"]: a for a in O.adherence(wrong, r.drawing)}
    assert not adh["axis:R1"]["honoured"] and not adh["first:R1"]["honoured"]
    assert "pin n drawn on top (wanted p)" in adh["first:R1"]["detail"]
    adh = {a["id"]: a for a in O.adherence({"first": {"S9": "p"}}, r.drawing)}
    assert not adh["first:S9"]["honoured"] and "not drawn" in adh["first:S9"]["detail"]


@pytest.mark.skipif(__import__("shutil").which("xschem") is None, reason="xschem not installed")
def test_session_draws_axis_first_through_xschem(tmp_path):
    from n2s.studio.session import Session
    s = Session(DIV, tmp_path / "s", "div", render=False)
    v = s.from_plan({"rows": {"M1": 0}, "axis": {"R1": "V", "C1": "V"}, "first": {"R1": "p", "C1": "n"}}, "pose")
    assert v.deliverable, v.checks
    adh = {a["id"]: a["honoured"] for a in O.annotate_adherence(s, v)}
    assert adh["axis:R1"] and adh["first:R1"] and adh["axis:C1"] and adh["first:C1"]


# ============================================================================================== s3: C2 label policy
# s3 (spec C2): long multi-pin nets of a plan without its own label list are labelled after placement
# (n2s.labelpolicy): non-rail, >= 2 devices, official label rate of class|fan-out >= 0.2 (n >= 5), slot span >= 4,
# not in wire_nets / port_side, not supply-like (VBAT, V+/V-, a VIN that powers a transistor). Plan key label_policy
# {rate, span} | "none": absent = on only without label_nets; given = in addition to label_nets; "none" = off.
from n2s import labelpolicy as LP  # noqa: E402

BIAS = """* a bias line feeding four branches (n2s readability test circuit)
.subckt dut VDD VSS OUT1 OUT2 OUT3 OUT4
M0 VB VB VSS VSS nmos W=2u L=1u
I0 VDD VB 10u
M1 OUT1 VB VSS VSS nmos W=2u L=1u
M2 OUT2 VB VSS VSS nmos W=2u L=1u
M3 OUT3 VB VSS VSS nmos W=2u L=1u
M4 OUT4 VB VSS VSS nmos W=2u L=1u
R1 VDD OUT1 10k
R2 VDD OUT2 10k
R3 VDD OUT3 10k
R4 VDD OUT4 10k
.ends dut
.end
"""

# a fixture with every exclusion: VB (bias, fan-out 6), VG (bias, gate line), CLK, VBAT and VIN feeding PMOS sources
# (supply-like ports: n2s.railpolicy, readability step s7), VINP on gates, V+ (resistors to the outputs: no supply since
# step s7, which replaced step s3's name list VBAT / V+ / V- / VIN) and an internal net N1; slots are given (no
# placer), so the label set is deterministic
POL = """* label-policy fixture (n2s readability test circuit)
.subckt dut VDD VSS VIN VINP VBAT V+ CLK OUTA OUTB
M1 OUTA VB VSS VSS nmos
M2 OUTB VB VSS VSS nmos
M3 N1 VB VSS VSS nmos
M4 VB VB VSS VSS nmos
M5 OUTA VG VIN VIN pmos
M6 OUTB VG VIN VIN pmos
M7 VG VG VIN VIN pmos
M8 N1 VINP VG VSS nmos
M9 N1 CLK VBAT VBAT pmos
M10 OUTA CLK VBAT VBAT pmos
M11 N2 N2 VIN VIN pmos
M12 N3 N2 VIN VIN pmos
M13 N3 N3 VIN VIN pmos
R1 V+ OUTA 1k
R2 V+ OUTB 1k
R3 V+ N1 1k
I1 VIN VB 1u
.ends dut
.end
"""
POL_DEVS = ["M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8", "M9", "M10", "M11", "M12", "M13", "R1", "R2", "R3", "I1"]


def _spread(c, cols=None):
    """A placement stand-in: row 0, every device 4 columns from the next (any two devices span >= 4)."""
    cols = cols or {d.name: 4 * i for i, d in enumerate(c.devices)}
    return types.SimpleNamespace(row={d: 0 for d in cols}, col=dict(cols))


def test_label_policy_params_modes():
    assert LP.params(None) == (LP.DEFAULT, "default") and LP.params({}) == ({"rate": 0.2, "span": 4}, "default")
    assert LP.params({"relations": []})[1] == "default"
    assert LP.params({"label_nets": []}) == (None, "plan_labels")           # a plan's list (even empty) stays
    assert LP.params({"label_nets": ["X"]}) == (None, "plan_labels")
    assert LP.params({"label_policy": "none"}) == (None, "none")
    assert LP.params({"label_policy": "none", "label_nets": ["X"]}) == (None, "none")
    assert LP.params({"label_policy": {"rate": 0.5}}) == ({"rate": 0.5, "span": 4}, "explicit")
    assert LP.params({"label_policy": {"span": 2}, "label_nets": ["X"]}) == ({"rate": 0.2, "span": 2}, "explicit")
    assert LP.params({"label_policy": 3}) == (LP.DEFAULT, "default")          # malformed counts as absent


def test_label_policy_set_is_deterministic_and_excludes_rails_wires_ports_and_supplies():
    c = _circuit(POL)
    pl = _spread(c)
    conv = LP.conventions()
    nets, rep = LP.policy_labels(c, pl, {}, LP.DEFAULT, conv=conv)
    assert nets == {"VB", "VG", "CLK", "V+"} and rep["nets"] == ["CLK", "V+", "VB", "VG"]
    assert set(rep["excluded"]) == {"VBAT", "VIN"}
    assert all(w.startswith("supply-like port (p-type upper terminal") for w in rep["excluded"].values())
    assert not {"VDD", "VSS"} & nets                                          # rails never
    assert "N1" not in nets and "OUTA" not in nets                            # internal / out nets: low rates
    assert LP.policy_labels(c, pl, {}, LP.DEFAULT, conv=conv) == (nets, rep)  # deterministic
    # the plan's wire_nets / port_side keep a net wired; a net already labelled is not reported again
    nets2, rep2 = LP.policy_labels(c, pl, {"wire_nets": ["VB"], "port_side": {"CLK": "L"}}, LP.DEFAULT,
                                   labelled={"VG"}, conv=conv)
    assert nets2 == {"V+"} and rep2["excluded"]["VB"] == "in the plan's wire_nets"
    assert rep2["excluded"]["CLK"] == "the plan gives it a port side" and "VG" not in rep2["excluded"]
    # thresholds: span (rows + columns) and rate
    near = _spread(c, {d: i % 3 for i, d in enumerate(POL_DEVS)})
    assert LP.policy_labels(c, near, {}, LP.DEFAULT, conv=conv)[0] == set()    # every span <= 2
    assert LP.policy_labels(c, near, {}, {"rate": 0.2, "span": 2}, conv=conv)[0] == {"VB", "VG", "CLK", "V+"}
    assert LP.policy_labels(c, pl, {}, {"rate": 0.95, "span": 4}, conv=conv)[0] == set()


def test_label_policy_supply_like_is_the_rail_detector():
    c = _circuit(POL)
    assert LP.supply_like(c, "VBAT") and LP.supply_like(c, "VIN")            # PMOS sources: supply-like ports
    assert LP.supply_like(c, "V+") is None                                    # names alone no longer decide (s7)
    assert LP.supply_like(c, "Vbat2") is None and LP.supply_like(c, "V-") is None   # not ports of the deck
    assert LP.supply_like(c, "VINP") is None                                  # a VIN on a gate is a signal input
    amp = _circuit(OTA)
    assert LP.supply_like(amp, "VINP") is None and LP.supply_like(amp, "VOUT") is None
    # the fan-out counts pins without MOS bulks (as the conventions were fitted): VIN here has 6 sources + 6 bulks
    # and the current source I1 (since step s7's fixture change)
    assert len(LP.net_pins(c)["VIN"]) == 7


def test_label_policy_uses_the_conventions_class_of_the_brief():
    from n2s.studio import brief as B
    assert B.net_class is LP.net_class and B.is_clock("CLK") and B.CLOCK_RE.search("phi1")
    # the engine reads its own frozen copy of the knowledge file's label tables (review fix F5: label_rates.json),
    # not the knowledge file the brief reads
    assert LP.conventions() == LP.conventions(LP.RATES) and set(LP.conventions()) == {"meta", "labels"}
    rate, n, key = LP.label_rate("VB", 6, LP.conventions())
    assert key == "bias|6+" and n >= LP.MIN_N and rate >= 0.2
    assert LP.label_rate("N1", 3, LP.conventions())[0] < 0.2                  # internal nets


def test_engine_labels_long_nets_only_without_a_plan_label_list():
    c = _circuit(BIAS)
    r = realize_plan(c, {}, time_limit=2.0)
    assert r.exact and r.info["label_policy"]["mode"] == "default" and r.info["label_policy"]["nets"] == ["VB"]
    assert "VB" in drawn_label_nets(r.drawing) and r.info["label_policy"]["rolled_back"] == []
    for plan, mode in (({"label_nets": []}, "plan_labels"), ({"label_policy": "none"}, "none")):
        r2 = realize_plan(c, plan, time_limit=2.0)
        assert r2.exact and r2.info["label_policy"]["mode"] == mode and r2.info["label_policy"]["nets"] == []
        assert "VB" not in drawn_label_nets(r2.drawing)
    r3 = realize_plan(c, {"wire_nets": ["VB"]}, time_limit=2.0)               # wire_nets keep it a wire
    assert r3.info["label_policy"]["excluded"] == {"VB": "in the plan's wire_nets"}
    assert "VB" not in drawn_label_nets(r3.drawing)
    r4 = realize_plan(c, {"label_nets": ["OUT1"], "label_policy": {"span": 2}}, time_limit=2.0)   # explicit: adds
    assert r4.info["label_policy"]["mode"] == "explicit" and r4.info["label_policy"]["nets"] == ["VB"]
    assert {"VB", "OUT1"} <= set(r4.drawing.meta.get("label_nets") or []) | drawn_label_nets(r4.drawing)


def test_plans_with_a_label_list_draw_exactly_as_with_the_policy_off():
    # every plan read from a drawing (oracle, oracle_pin, drafts) carries label_nets: the policy must not touch it
    c = _circuit(OTA)
    for plan in (OTA_ARR, {**OTA_ARR, "pin": True}, {"relations": [["M1", "left_of", "M2"]], "label_nets": []}):
        a = realize_plan(c, copy.deepcopy(plan), time_limit=2.0)
        b = realize_plan(c, {**copy.deepcopy(plan), "label_policy": "none"}, time_limit=2.0)
        assert a.drawing.to_json() == b.drawing.to_json() and a.info["label_policy"]["nets"] == []


def test_dev_pair_vbat_is_never_labelled():
    import json
    pid = "i2n-1732"
    bench = ROOT / "data/external/r7_bench" / pid / "input.sp"
    if not bench.exists():
        pytest.skip("benchmark input not present (data/external is not in git)")
    split = {q["id"]: q["split"] for q in json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]}
    assert split[pid] == "dev"                                               # never val / test here
    c = _circuit(bench.read_text(), pid)
    nets, rep = LP.policy_labels(c, _spread(c), {}, LP.DEFAULT)                # Vbat far apart: still excluded
    assert "Vbat" not in nets and rep["excluded"]["Vbat"].startswith("supply-like port (")
    r = realize_plan(c, {}, time_limit=2.0)
    assert r.exact and "Vbat" not in r.info["label_policy"]["nets"]


def test_label_policy_key_in_the_model_schema_and_validated():
    assert "label_policy" in T.MODEL_PLAN_KEYS and T.PLAN_KEYS.count("label_policy") == 1
    assert T.MODEL_PLAN_SCHEMA["properties"]["label_policy"] is LP.SCHEMA
    draw = next(d for d in T.tool_defs() if d["name"] == "draw_plan")
    assert "label_policy" in draw["description"] and len(draw["description"]) <= 900
    assert "label_policy" in str(draw["inputSchema"])
    s = types.SimpleNamespace(circuit=_circuit(BIAS))
    assert T.plan_problems(s, {"label_policy": "none"}) == []
    assert T.plan_problems(s, {"label_policy": {"rate": 0.3, "span": 5}}) == []
    assert T.plan_problems(s, {"label_policy": "off"}) == ['plan.label_policy: \'off\' is not "none" (or give '
                                                          '{rate, span})']
    assert T.plan_problems(s, {"label_policy": {"rate": 2}}) == ["plan.label_policy.rate: must be <= 1"]
    assert T.plan_problems(s, {"label_policy": {"span": 1.5}})[0].startswith("plan.label_policy.span: expected")
    assert "unknown key 'pitch'" in T.plan_problems(s, {"label_policy": {"pitch": 3}})[0]


def test_sanitize_keeps_a_valid_label_policy_and_drops_the_rest():
    s = types.SimpleNamespace(circuit=_circuit(BIAS))
    p, dropped = sanitize_plan(s, {"label_policy": "None"})
    assert p == {"label_policy": "none"} and not dropped
    p, dropped = sanitize_plan(s, {"label_policy": {"rate": 0.4, "span": 3.0}})
    assert p == {"label_policy": {"rate": 0.4, "span": 3}} and not dropped
    p, dropped = sanitize_plan(s, {"label_policy": {"rate": 1.5, "span": 3, "pitch": 2}})
    assert p == {"label_policy": {"span": 3}}
    assert [d["item"] for d in dropped["label_policy"]] == [{"rate": 1.5}, {"pitch": 2}]
    p, dropped = sanitize_plan(s, {"label_policy": "off", "label_nets": ["VB"]})
    assert p == {"label_nets": ["VB"]} and dropped["label_policy"][0]["item"] == "off"
    assert T.plan_problems(s, sanitize_plan(s, {"label_policy": {"span": -1}})[0]) == []


def test_label_policy_op_label_net_keeps_the_policy_and_readback():
    c = _circuit(BIAS)
    p, res = O.apply_plan_ops({}, [{"op": "label_policy", "span": 2}], c)
    assert res[0]["status"] == "applied" and p == {"label_policy": {"rate": 0.2, "span": 2}}
    assert res[0]["decisions"] == ["label_policy"] and "label_policy(mode, rate, span)" in O.ops_help()
    p2, res2 = O.apply_plan_ops(p, [{"op": "label_policy", "mode": "none"}], c)
    assert p2["label_policy"] == "none" and res2[0]["status"] == "applied"
    for bad in ({"mode": "maybe"}, {"mode": "none", "rate": 0.3}, {"rate": 3}, {"span": -1}, {"span": True}):
        _, r_ = O.apply_plan_ops({}, [{"op": "label_policy", **bad}], c)
        assert r_[0]["status"] == "refused", bad
    _, pin = O.apply_plan_ops({"pin": True}, [{"op": "label_policy", "mode": "none"}], c)
    assert pin[0]["status"] == "applied"                                     # labels: not a placement setting
    # label_net on a plan without a label list writes the default policy into it (the policy's labels stay) ...
    p3, res3 = O.apply_plan_ops({}, [{"op": "label_net", "net": "OUT1"}], c)
    assert p3 == {"label_nets": ["OUT1"], "label_policy": {"rate": 0.2, "span": 4}}
    assert set(res3[0]["decisions"]) == {"label:OUT1", "label_policy"} and "stays on" in res3[0]["reason"]
    # ... a wire_net leaves the list absent (the policy stays on, the net stays a wire); plans with a list: unchanged
    p4, _ = O.apply_plan_ops({}, [{"op": "wire_net", "net": "VB"}], c)
    assert p4 == {"wire_nets": ["VB"]} and LP.params(p4)[1] == "default"
    p5, _ = O.apply_plan_ops({"label_nets": []}, [{"op": "label_net", "net": "OUT1"}], c)
    assert p5 == {"label_nets": ["OUT1"]}
    # decisions and readback from the label-policy record
    decs = O.plan_decisions(p)
    assert {"type": "label_policy", "value": {"rate": 0.2, "span": 2}, "id": "label_policy"} in decs
    assert not [d for d in O.plan_decisions({}) if d["type"] == "label_policy"]
    r = realize_plan(c, p, time_limit=2.0)
    adh = {a["id"]: a for a in O.adherence(p, r.drawing, r.info["islands"], r.info["label_policy"])}
    assert adh["label_policy"]["honoured"] and "VB" in adh["label_policy"]["detail"]
    adh = {a["id"]: a for a in O.adherence(p2, r.drawing, r.info["islands"], r.info["label_policy"])}
    assert not adh["label_policy"]["honoured"]                                # asked none, the record ran it
    adh = {a["id"]: a for a in O.adherence(p, r.drawing)}
    assert not adh["label_policy"]["honoured"] and "no label-policy record" in adh["label_policy"]["detail"]
    r2 = realize_plan(c, p2, time_limit=2.0)
    adh = {a["id"]: a for a in O.adherence(p2, r2.drawing, r2.info["islands"], r2.info["label_policy"])}
    assert adh["label_policy"]["honoured"] and adh["label_policy"]["detail"] == "policy off"


@pytest.mark.skipif(__import__("shutil").which("xschem") is None, reason="xschem not installed")
def test_session_records_the_label_policy_and_reads_it_back(tmp_path):
    from n2s.studio.session import Session
    s = Session(BIAS, tmp_path / "s", "bias", render=False, time_limit=2.0)
    v = s.from_plan({}, "rules")
    assert v.deliverable, v.checks
    assert v.metrics["label_policy"]["mode"] == "default" and v.metrics["label_policy"]["nets"] == ["VB"]
    v2 = s.from_plan({"label_policy": {"rate": 0.2, "span": 4}}, "explicit")
    assert v2.deliverable, v2.checks
    adh = O.annotate_adherence(s, v2)
    assert {a["id"]: a["honoured"] for a in adh}["label_policy"] is True
    assert O.placement_record(s, v2, "label_policy") == v2.metrics["label_policy"]


# ============================================================================================== s4 (C4): ports
from n2s import portpolicy as PP  # noqa: E402
from n2s.drawing import DDevice, DLabel, DPin, Drawing, DWire  # noqa: E402
from n2s.portcheck import port_report  # noqa: E402

S3_REV = "7202f370"          # readability step s3 (the engine before s4)

ROW = """* six branches in a row, a bias input on the last one (n2s readability test circuit)
.subckt dut VDD VSS VB OUT
M1 A A VDD VDD pmos
M2 B A VDD VDD pmos
M3 C A VDD VDD pmos
M4 D A VDD VDD pmos
M5 E A VDD VDD pmos
M6 OUT VB VSS VSS nmos
R1 A VSS 10k
R2 B VSS 10k
R3 C VSS 10k
R4 D VSS 10k
R5 E OUT 10k
.ends dut
.end
"""
ROW_ARR = {"rows": {"M1": 0, "M2": 0, "M3": 0, "M4": 0, "M5": 0, "M6": 1, "R1": 1, "R2": 1, "R3": 1, "R4": 1, "R5": 1},
           "cols": {"M1": 0, "M2": 1, "M3": 2, "M4": 3, "M5": 4, "M6": 5, "R1": 0, "R2": 1, "R3": 2, "R4": 3, "R5": 4}}


def _dev(name, pins, box):
    return DDevice(name=name, kind="res", x=box[0], y=box[1], pins={r: DPin(r, x, y, n) for r, (x, y, n) in pins.items()},
                   bbox=box)


def test_port_report_floating_glyphs_tails_and_classes():
    """n2s.portcheck: a glyph on a pin (tail 0), at the end of an L-shaped tail (its length and bends, in the
    drawing's pitch), on nothing, wired only to a net label (both floating), a rail's name-joined pin and a port of a
    net drawn nowhere."""
    d = Drawing(name="t")
    d.devices["R1"] = _dev("R1", {"p": (100, 100, "A"), "n": (100, 160, "B")}, (90.0, 100.0, 110.0, 160.0))
    d.devices["R2"] = _dev("R2", {"p": (300, 100, "B"), "n": (300, 160, "VSS")}, (290.0, 100.0, 310.0, 160.0))
    d.wires += [DWire("B", [(100, 160), (100, 200), (300, 200), (300, 100)]),     # B joins R1.n and R2.p
                DWire("A", [(100, 100), (100, 60), (40, 60)]),                    # A's tail: 100 px, one bend
                DWire("C", [(400, 60), (420, 60)])]                               # C: a glyph wired to a label only
    d.labels += [DLabel("A", 40, 60, "port", "A"), DLabel("B", 300, 100, "port", "B"),
                 DLabel("C", 400, 60, "port", "C"), DLabel("C", 420, 60, "net", "C"),
                 DLabel("A", 500, 500, "port", "A"), DLabel("VSS", -30, 10, "port", "VSS"),
                 DLabel("VDD", -30, 40, "port", "VDD")]
    r = port_report(d)
    rows = [(x["net"], x["attached"], x["tail"], x["bends"]) for x in r["ports"]]
    assert rows[:3] == [("A", "wire", 100.0, 1), ("B", "pin", 0.0, 0), ("C", "name", None, None)]
    assert r["pitch"] == 200.0 and r["max_tail_pitch"] == 0.5 and r["tails_over_cap"] == []
    assert r["floating_signal"] == ["A"] and r["floating_rail"] == ["VSS"]          # the second A glyph floats
    assert r["floating_undrawn"] == ["C", "VDD"] and r["n_signal"] == 4 and r["n_rail"] == 2
    assert port_report(d, cap=0.4)["tails_over_cap"] == ["A"]


def test_a_bottom_side_port_no_longer_blocks_its_own_exit():
    """The glyph of a port hanging below its net covers, in its coarse box, the cell above its connection point - the
    one cell its wire must take - so every bottom-side port used to float; _commit_port keeps that cell open."""
    from n2s.realize import LIB, Inst, _cell, _commit_port
    inst = Inst(id="port_X", sym=LIB["port"], x=90, y=495, role="port", net="X", label="X")   # connection (100, 500)
    for esc, opened in (("U", True), (None, False)):
        blocked = set()
        _commit_port(types.SimpleNamespace(add=lambda i: None), inst, blocked, esc)
        cx, cy = _cell(inst.pin_xy("t"))
        assert (cx, cy) not in blocked and ((cx, cy - 1) not in blocked) is opened
    c = _circuit(OTA)
    r = realize_plan(c, {**OTA_ARR, "port_side": {"VOUT": "B", "IBIAS": "B", "VINP": "B"}}, time_limit=2.0)
    rep = port_report(r.drawing)
    assert r.exact and not r.info["route_failed"] and not rep["floating_signal"]
    assert {x["net"]: x["attached"] for x in rep["ports"]}["VOUT"] == "wire"


def test_tail_cap_draws_a_far_side_at_the_pin_and_reports_it():
    """VB's only device sits 5 columns from the left: a left port needs a 5.6-pitch tail. The default cap (3 pitches)
    draws it at the pin and records the side unmet; port_policy "none" draws the side whatever the tail."""
    c = _circuit(ROW)
    plan = {**ROW_ARR, "port_side": {"VB": "L"}}
    r = realize_plan(c, plan, time_limit=2.0)
    vb = next(x for x in port_report(r.drawing)["ports"] if x["net"] == "VB")
    assert r.exact and vb["attached"] == "wire" and vb["tail_pitch"] <= PP.DEFAULT_TAIL
    assert [(u["net"], u["side"], u["why"]) for u in r.info["ports"]["unmet"]] == [("VB", "L", "tail")]
    assert r.info["ports"]["unmet"][0]["tail_pitch"] > 3
    adh = {a["id"]: a for a in O.adherence(plan, r.drawing)}
    assert not adh["port_side:VB"]["honoured"]
    rn = realize_plan(c, {**plan, "port_policy": "none"}, time_limit=2.0)
    vbn = next(x for x in port_report(rn.drawing)["ports"] if x["net"] == "VB")
    assert rn.exact and rn.info["ports"]["unmet"] == [] and vbn["tail_pitch"] > 3
    assert {a["id"]: a["honoured"] for a in O.adherence(plan, rn.drawing)}["port_side:VB"]
    rt = realize_plan(c, {**plan, "port_policy": {"tail": 8}}, time_limit=2.0)      # a looser cap: drawn on the side
    assert rt.info["ports"]["unmet"] == [] and rt.info["ports"]["tail"] == 8.0


def test_pull_draws_the_port_device_toward_its_side():
    """C4a: CP-SAT pulls the device of a port_side net nearest to the requested side toward it (per slot beyond
    `free`); 0 turns it off; plans without port_side never see the term."""
    c = _circuit(ROW)
    st = recognize(c)
    base = {"port_side": {"VB": "L"}, "relations": [["M1", "left_of", "M2"]]}
    off = place(c, st, plan={**base, "port_policy": {"pull": 0}}, time_limit=2.0)
    on = place(c, st, plan={**base, "port_policy": {"pull": 20, "free": 0}}, time_limit=2.0)
    assert off.col["M6"] == off.n_cols - 1 and on.col["M6"] == 0
    right = place(c, st, plan={**base, "port_side": {"VB": "R"}, "port_policy": {"pull": 20, "free": 0}},
                  time_limit=2.0)
    assert right.col["M6"] == right.n_cols - 1
    none = place(c, st, plan={**base, "port_policy": "none"}, time_limit=2.0)
    assert _slots(none) == _slots(off)


def test_plans_place_as_step_s3_while_the_pull_is_off():
    """Golden: the step-s3 placer (read from git) and this one agree on every plan without port_side, and - the pull
    being off by default - on plans with port_side too, unless a plan asks for a pull."""
    old = _load_place(S3_REV)
    for deck, plan, new_extra in ((OTA, {}, {}), (OTA, OTA_ARR, {}), (TWO_STAGES, TS_ARR, {}), (ROW, ROW_ARR, {}),
                                  (OTA, {"relations": [["M1", "left_of", "M2"]], "label_nets": ["T"]}, {}),
                                  (ROW, {**ROW_ARR, "port_side": {"VB": "L"}}, {}),
                                  (OTA, {**OTA_ARR, "port_side": {"VOUT": "R", "IBIAS": "B"}}, {}),
                                  (ROW, {"port_side": {"VB": "L"}}, {"port_policy": {"tail": 2}})):
        c = _circuit(deck)
        st = recognize(c)
        new_pl = place(c, st, plan={**plan, **new_extra} or None, time_limit=5.0, seed=0)
        old_pl = old.place(c, st, plan=plan or None, time_limit=5.0, seed=0)
        assert _slots(new_pl) == _slots(old_pl), (deck[:40], plan)


def test_a_labelled_port_net_gets_its_glyph_in_place_of_a_label():
    """C4d: a port net drawn with labels gets its port glyph wired at its outermost pin toward the requested side (a
    tail out to the side) or the side its class suggests - not a name-joined pin in the corner column."""
    c = _circuit(OTA)
    for plan, side in (({**OTA_ARR, "label_nets": ["T", "VOUT"], "port_side": {"VOUT": "R"}}, "R"),
                       ({**OTA_ARR, "label_nets": ["T", "VOUT"]}, "R"),                # class out: right
                       ({**OTA_ARR, "label_nets": ["T", "VINP"], "port_side": {"VINP": "L"}}, "L")):
        r = realize_plan(c, plan, time_limit=2.0)
        net = [n for n in plan["label_nets"] if n != "T"][0]
        assert r.exact and r.info["ports"]["at_label"] == [net]
        if len([d for d in c.devices if net in d.pins.values()]) > 1:     # VINP has one pin: the glyph is its label
            assert net in drawn_label_nets(r.drawing)
        g = next(x for x in port_report(r.drawing)["ports"] if x["net"] == net)
        assert g["attached"] == "wire" and g["tail_pitch"] <= PP.DEFAULT_TAIL
        assert O.port_side_of(r.drawing, g["x"], g["y"]) == side and net not in r.info["ports"]["by_name"]


def test_a_side_tail_that_does_not_route_is_redrawn_at_the_label_stub():
    """realize(side_tail_off=...) puts a labelled port net's glyph at a label stub instead of on a tail out to its
    side; engine7 redraws a pitch that way when such a tail could not be routed (dev pair ag-1060, oracle: Q_bar's
    right-side tail did not route, and without the retry no pitch was exact - the all-label rung)."""
    import json
    from n2s.realize import realize
    c = _circuit(OTA)
    st = recognize(c)
    plan = {**OTA_ARR, "label_nets": ["T", "VOUT"], "port_side": {"VOUT": "R"}}
    pl = place(c, st, plan=plan, time_limit=2.0)
    pn = {"VINP", "VINN", "VOUT", "IBIAS"}
    tail = realize(c, pl, st, label_nets={"T", "VOUT"}, port_nets=pn, port_tail=3.0)
    stub = realize(c, pl, st, label_nets={"T", "VOUT"}, port_nets=pn, port_tail=3.0, side_tail_off={"VOUT"})
    g = {s_: next(i for i in x.insts.values() if i.id == "port_VOUT") for s_, x in (("tail", tail), ("stub", stub))}
    assert g["tail"].x > g["stub"].x and stub.meta["side_tail_off"] == ["VOUT"]
    assert stub.meta["ports_at_label"] == ["VOUT"] and tail.meta["port_tail_dropped"] == []
    pid = "ag-1060"
    d = ROOT / "data/external/r7_bench" / pid
    if not (d / "input.sp").exists():
        pytest.skip("benchmark input not present (data/external is not in git)")
    split = {q["id"]: q["split"] for q in json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]}
    assert split[pid] == "dev"                                                # never val / test here
    cd = _circuit((d / "input.sp").read_text(), pid)
    r = realize_plan(cd, plan_from_drawing(Drawing.from_json((d / "reference.json").read_text()), cd), time_limit=5.0)
    assert r.exact and r.rung == 0 and "Q_bar" in r.info["ports"]["at_label"]
    assert r.info["ports"]["side_tail_off"] == ["Q_bar"] and port_report(r.drawing)["floating_signal"] == []


def test_a_route_tail_longer_than_the_cap_is_cut_back():
    """The tail a router draws can exceed the straight distance the cap was checked on (a detour): _tail_path finds
    the run from the glyph to the first branch or pin, and _rip_edges / _unrip_edges take it out of the router's
    occupancy and put it back exactly."""
    from n2s.realize import _rip_edges, _tail_path, _unrip_edges
    from n2s.route import Router
    edges = {((0, 0), (1, 0)), ((1, 0), (2, 0)), ((2, 0), (2, 1)), ((2, 1), (2, 2)), ((2, 1), (3, 1))}
    assert _tail_path(edges, (0, 0), set()) == [(0, 0), (1, 0), (2, 0), (2, 1)]          # stops at the branch
    assert _tail_path(edges, (0, 0), {(1, 0)}) == [(0, 0), (1, 0)]                        # or at a terminal
    assert _tail_path(edges, (2, 1), set()) is None                                       # not an end
    rt = Router((0, 0, 5, 5), set())
    path = [(0, 0), (1, 0), (2, 0), (2, 1)]
    rt.commit("N", path, set(), {}, set())
    before = (dict(rt.hedge), dict(rt.vedge), {k: set(v) for k, v in rt.cells.items()}, dict(rt.node))
    tail = {(min(a, b), max(a, b)) for a, b in zip(path[:3], path[1:3])}
    undo = _rip_edges(rt, "N", tail, keep=(2, 0))
    assert rt.hedge == {} and (2, 0) in rt.cells and (0, 0) not in rt.cells and rt.node.get((2, 0)) == "N"
    _unrip_edges(rt, undo)
    assert (dict(rt.hedge), dict(rt.vedge), {k: set(v) for k, v in rt.cells.items()}, dict(rt.node)) == before


def test_name_joined_column_moves_in_and_out_of_the_way():
    """C4e: the column of name-joined pins sits 3 grid steps left of the drawing (8 before step s4) and moves out as
    far as needed when its glyphs or texts would touch something - here the text of a net label at the left edge."""
    from n2s.engine7 import COLUMN_GAP, ensure_ports
    assert COLUMN_GAP == 3

    def drawing(with_label):
        d = Drawing(name="t")
        d.devices["R1"] = _dev("R1", {"p": (100, 100, "A"), "n": (100, 160, "B")}, (90.0, 100.0, 110.0, 160.0))
        d.wires.append(DWire("A", [(100, 100), (100, 60)]))
        if with_label:            # a net label whose wire leaves to the right: its text runs left from x 60
            d.wires.append(DWire("A", [(60, 60), (100, 60)]))
            d.labels.append(DLabel("A", 60, 60, "net", "A_LONG_NAME"))
        return d
    d = drawing(False)
    assert ensure_ports(d, ["VSS", "VDD"]) == ["VSS", "VDD"]
    x0 = min(x for x, _ in [(90.0, 0), (100, 0)])
    pins = [lab for lab in d.labels if lab.kind == "port"]
    assert {lab.x for lab in pins} == {x0 - 3 * 10} and [lab.net for lab in pins] == ["VSS", "VDD"]
    d2 = drawing(True)
    ensure_ports(d2, ["VSS", "VDD"])
    xs = {lab.x for lab in d2.labels if lab.kind == "port"}
    assert len(xs) == 1 and xs.pop() <= 60 - 4 - (7 * len("A_LONG_NAME") + 4) - 1      # clear of the label's text


def test_port_policy_params_and_sanitize():
    assert PP.params({}) == (PP.DEFAULT, "default") and PP.DEFAULT == {"tail": 3.0, "pull": 0, "free": 2}
    assert PP.params({"port_policy": "None"}) == ({"tail": None, "pull": 0, "free": 0}, "none")
    assert PP.params({"port_policy": {"tail": 4, "pull": 0}}) == ({"tail": 4.0, "pull": 0, "free": 2}, "explicit")
    assert PP.params({"port_policy": {"tail": -1, "pull": 2.5, "free": True}})[0] == PP.DEFAULT
    assert PP.sanitize("NONE") == ("none", []) and PP.sanitize("off")[0] is None and PP.sanitize(3)[0] is None
    keep, probs = PP.sanitize({"tail": 2.5, "pull": 30, "free": 1.0, "x": 1})
    assert keep == {"tail": 2.5, "free": 1} and len(probs) == 2
    s = types.SimpleNamespace(circuit=_circuit(OTA))
    p, dropped = sanitize_plan(s, {"port_policy": {"tail": 0, "pull": 3}})
    assert p == {"port_policy": {"pull": 3}} and "positive number" in dropped["port_policy"][0]["why"]
    p, dropped = sanitize_plan(s, {"port_policy": "off", "port_side": {"VOUT": "R"}})
    assert p == {"port_side": {"VOUT": "R"}} and dropped["port_policy"][0]["item"] == "off"
    assert sanitize_plan(s, {"port_policy": "None"})[0] == {"port_policy": "none"}


def test_port_policy_key_in_the_model_schema_and_validated():
    assert "port_policy" in T.MODEL_PLAN_KEYS and T.PLAN_KEYS.count("port_policy") == 1
    assert T.MODEL_PLAN_SCHEMA["properties"]["port_policy"] is PP.SCHEMA
    draw = next(d for d in T.tool_defs() if d["name"] == "draw_plan")
    assert "port_policy" in draw["description"] and len(draw["description"]) <= 900
    s = types.SimpleNamespace(circuit=_circuit(OTA))
    assert T.plan_problems(s, {"port_policy": "none"}) == []
    assert T.plan_problems(s, {"port_policy": {"tail": 2.5, "pull": 0, "free": 4}}) == []
    assert T.plan_problems(s, {"port_policy": "off"}) == ['plan.port_policy: \'off\' is not "none" (or give '
                                                         '{tail, pull, free})']
    assert T.plan_problems(s, {"port_policy": {"pull": 21}}) == ["plan.port_policy.pull: must be <= 20"]
    assert T.plan_problems(s, {"port_policy": {"tail": 0}}) == ["plan.port_policy.tail: must be > 0"]
    assert "unknown key 'cap'" in T.plan_problems(s, {"port_policy": {"cap": 3}})[0]


def test_port_policy_op_decisions_and_readback():
    c = _circuit(ROW)
    p, res = O.apply_plan_ops(dict(ROW_ARR), [{"op": "port_policy", "tail": 8}], c)
    assert res[0]["status"] == "applied" and p["port_policy"] == {"tail": 8.0, "pull": 0, "free": 2}
    assert res[0]["decisions"] == ["port_policy"] and "port_policy(mode, tail, pull, free)" in O.ops_help()
    p2, res2 = O.apply_plan_ops(p, [{"op": "port_policy", "mode": "none"}], c)
    assert p2["port_policy"] == "none" and res2[0]["status"] == "applied"
    for bad in ({"mode": "maybe"}, {"mode": "none", "tail": 2}, {"tail": 0}, {"pull": -1}, {"free": 1.5}):
        _, r_ = O.apply_plan_ops({}, [{"op": "port_policy", **bad}], c)
        assert r_[0]["status"] == "refused", bad
    _, pin = O.apply_plan_ops({"pin": True}, [{"op": "port_policy", "tail": 2}], c)
    assert pin[0]["status"] == "applied" and "pinned plan" in pin[0]["reason"]
    decs = O.plan_decisions(p)
    assert {"type": "port_policy", "value": {"tail": 8.0, "pull": 0, "free": 2}, "id": "port_policy"} in decs
    assert not [d for d in O.plan_decisions({}) if d["type"] == "port_policy"]
    plan = {**p, "port_side": {"VB": "L"}}
    r = realize_plan(c, plan, time_limit=2.0)
    adh = {a["id"]: a for a in O.adherence(plan, r.drawing, ports=r.info["ports"])}
    assert adh["port_policy"]["honoured"] and "longest port tail" in adh["port_policy"]["detail"]
    adh = {a["id"]: a for a in O.adherence({**plan, "port_policy": "none"}, r.drawing, ports=r.info["ports"])}
    assert not adh["port_policy"]["honoured"]                               # asked none, the record used a cap
    adh = {a["id"]: a for a in O.adherence(plan, r.drawing)}
    assert not adh["port_policy"]["honoured"] and "no port record" in adh["port_policy"]["detail"]
    tight = {**plan, "port_policy": {"tail": 8.0, "pull": 0, "free": 2}}
    rec = dict(r.info["ports"])
    adh = {a["id"]: a for a in O.adherence({**tight, "port_policy": {"tail": 0.1, "pull": 0, "free": 2}}, r.drawing,
                                           ports={**rec, "tail": 0.1})}
    assert not adh["port_policy"]["honoured"] and "tails above the cap" in adh["port_policy"]["detail"]


def test_dev_probe_pairs_wire_every_signal_port_within_the_cap():
    """The probe's worst port cases before step s4 (ag-2456: two tails above 5 pitches and four floating glyphs in
    both oracle arms; i2n-1347 rules: VOUT labelled, its pin in the corner column) - dev pairs only."""
    import json
    from n2s.studio.draft import plan_from_drawing as pfd
    split = {q["id"]: q["split"] for q in json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]}
    for pid, how in (("ag-2456", "oracle"), ("ag-2456", "pin"), ("i2n-1347", "rules")):
        d = ROOT / "data/external/r7_bench" / pid
        if not (d / "input.sp").exists():
            pytest.skip("benchmark input not present (data/external is not in git)")
        assert split[pid] == "dev"                                            # never val / test here
        c = _circuit((d / "input.sp").read_text(), pid)
        plan = {} if how == "rules" else pfd(Drawing.from_json((d / "reference.json").read_text()), c,
                                             pin=how == "pin")
        r = realize_plan(c, plan, time_limit=5.0)
        rep = port_report(r.drawing)
        assert r.exact and rep["floating_signal"] == [] and rep["tails_over_cap"] == [], (pid, how, rep)


@pytest.mark.skipif(__import__("shutil").which("xschem") is None, reason="xschem not installed")
def test_session_records_the_port_policy_and_reads_it_back(tmp_path):
    from n2s.studio.session import Session
    s = Session(ROW, tmp_path / "s", "row", render=False, time_limit=2.0)
    plan = {**ROW_ARR, "port_side": {"VB": "L"}, "port_policy": {"tail": 3}}
    v = s.from_plan(plan, "capped")
    assert v.deliverable, v.checks
    assert v.metrics["ports"]["mode"] == "explicit" and v.metrics["ports"]["unmet"][0]["net"] == "VB"
    adh = {a["id"]: a["honoured"] for a in O.annotate_adherence(s, v)}
    assert adh["port_policy"] is True and adh["port_side:VB"] is False
    assert O.placement_record(s, v, "ports") == v.metrics["ports"]
    v2 = s.from_plan({**plan, "port_policy": "none"}, "uncapped")
    assert v2.deliverable, v2.checks
    adh2 = {a["id"]: a["honoured"] for a in O.annotate_adherence(s, v2)}
    assert adh2["port_policy"] is True and adh2["port_side:VB"] is True
