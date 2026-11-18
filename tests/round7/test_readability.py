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
    from n2s.pinplace import PIN_ONLY_KEYS
    assert {k: v for k, v in p1.items() if k not in PIN_ONLY_KEYS} == p0      # axis / first come either way (s2)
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
