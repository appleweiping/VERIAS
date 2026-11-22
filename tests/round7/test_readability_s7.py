"""Engine readability step s7 (round 7, refine-logs/round7/READABILITY.md; spec READABILITY_SPEC.md C6): supply-like
rails.

  * n2s.railpolicy.detect names the declared ports of a deck that are supplies without a supply's name (an LDO's VIN,
    a battery Vbat): never a control pin, only upper transistor terminals, no passive to a named rail or another port,
    not an output name, no supply named as such on a non-bulk pin, at least 2 pins and some supply evidence;
  * plan key `rails` {supply, ground} | "auto" (the detector); default: none (the spec's default - the detector for a
    plan without rows / cols - failed the step's gate on the rules arm's area and stays behind DEFAULT_DETECT);
  * realize_plan draws inside netlist.rail_context; with rows the CP-SAT rail costs are off for these rails;
  * a rail of the context beside a rail of the same role named as such is drawn with rail-name labels, so the
    named one stays the one marker net that 3-terminal MOS bulks bind to;
  * plan_from_drawing fills the key from a drawing's markers on nets that are not rails by name; sanitize, the tool
    schema, plan_problems, the `rail` plan op and its readback;
  * the label policy's supply-like test is the detector (step s3's name list is gone).

No model calls; the engine only. Inline circuits are our own; dev pairs only."""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s import labelpolicy as LP  # noqa: E402
from n2s import railpolicy as RP  # noqa: E402
from n2s.drawing import DLabel  # noqa: E402
from n2s.engine7 import realize_plan  # noqa: E402
from n2s.netlist import is_supply, rail_context, rail_roles  # noqa: E402
from n2s.place import rail_place_costs  # noqa: E402
from n2s.realize import rail_label_nets  # noqa: E402
from n2s.studio import ops as O  # noqa: E402
from n2s.studio import tools as T  # noqa: E402
from n2s.studio.draft import plan_from_drawing, sanitize_plan  # noqa: E402

_spec = importlib.util.spec_from_file_location("_s5_tests_s7", Path(__file__).resolve().parent / "test_readability_s5.py")
S5 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S5)
_circuit, _dev_pair = S5._circuit, S5._dev_pair

# an LDO: VIN feeds the pass device and the error amplifier's PMOS loads; VIN is the supply, named as an input
LDO = """* LDO fixture (n2s readability test circuit)
.subckt ldo VIN VREF VOUT VSS
MP1 VOUT NG VIN VIN pmos
M3 NG NA VIN VIN pmos
M4 NA NA VIN VIN pmos
M1 NA VREF NT VSS nmos
M2 NG FB NT VSS nmos
M5 NT VB VSS VSS nmos
M6 VB VB VSS VSS nmos
I1 VIN VB 1u
R1 VOUT FB 10k
R2 FB VSS 10k
.ends ldo
.end
"""
# the same LDO with a VDD that only reaches the PMOS bulks (as AnalogGenie decks have it): VIN is still detected
LDO_BULK = LDO.replace(".subckt ldo VIN VREF VOUT VSS", ".subckt ldo VDD VIN VREF VOUT VSS") \
    .replace("NG VIN VIN pmos", "NG VIN VDD pmos").replace("NA VIN VIN pmos", "NA VIN VDD pmos")
# an output pulled up to the deck's real (unnamed) supply port: IO_PIN (as in dev pair i2n-1232)
IO_PIN = """* open-collector output fixture (n2s readability test circuit)
.subckt dut +3.3 VSS COIL IO_PIN
R5 +3.3 IO_PIN 4.7k
R1 n2 VSS 22k
R4 n3 n1 150k
R3 IO_PIN n2 150k
C1 +3.3 VSS 47u
R2 COIL n2 1Meg
Q1 n3 n2 VSS npn
R6 +3.3 n3 4.7k
Q2 IO_PIN n1 VSS npn
.ends dut
.end
"""
# a power-good output pulled up to another supply port (as in dev pair i2n-936)
PWROK = """* power-good fixture (n2s readability test circuit)
.subckt dut +5VSB +3V_DUAL VSS PWROK
R2 n3 VSS 1k
Q2 PWROK n1 VSS npn
R3 n3 n5 1k
R6 +3V_DUAL PWROK 1k
R4 +5VSB n2 1k
Q1 n2 n5 VSS npn
R5 n2 n1 1k
R1 +5VSB n3 1k
.ends dut
.end
"""
# the outputs X / Y of a stage whose load is outside the deck (as in dev pair ar-3019)
XY = """* resistive-feedback stage fixture (n2s readability test circuit)
.subckt dut VSS Vin1 Vin2 Vb X Y
M3 X Vb n7 VSS nmos
M1 n7 n1 n5 VSS nmos
M2 n4 n2 n5 VSS nmos
M4 Y Vb n4 VSS nmos
I1 n5 VSS 1m
R3 X n1 1k
R4 Y n2 1k
R1 n3 n1 1k
C1 Vin1 n3 1p
R2 n6 n2 1k
C2 Vin2 n6 1p
.ends dut
.end
"""
LDO_ROWS = {"rows": {"MP1": 0, "M3": 0, "M4": 0, "M1": 1, "M2": 1, "M5": 2, "M6": 2, "I1": 0, "R1": 1, "R2": 2},
            "cols": {"M4": 0, "M1": 0, "M3": 1, "M2": 1, "M5": 1, "MP1": 2, "R1": 2, "R2": 2, "I1": 3, "M6": 3}}


def _markers(dr, net, kind="power"):
    return [lab for lab in dr.labels if lab.net == net and lab.kind == kind]


# ============================================================================================== the detector
def test_ldo_vin_is_supply_like():
    c = _circuit(LDO, "ldo")
    sup, rep = RP.detect(c)
    assert sup == ["VIN"] and rep["VIN"][0] and "p-type upper terminal" in rep["VIN"][1]
    assert rep["VREF"] == (False, "on a control pin (M1.g)")
    assert not rep["VOUT"][0]                                        # a lower terminal (MP1.d) and an out name
    assert RP.supply_like(c, "VIN") and RP.supply_like(c, "VOUT") is None
    c2 = _circuit(LDO_BULK, "ldo")                                   # VDD on bulks only: still VIN
    assert RP.detect(c2)[0] == ["VIN"]


def test_false_positives_of_the_diagnosis_are_negative():
    io = _circuit(IO_PIN)
    assert RP.detect(io)[0] == []
    assert RP.verdict(io, "IO_PIN") == (False, "a passive (R5) ties it to the port +3.3")
    pw = _circuit(PWROK)
    assert RP.detect(pw)[0] == [] and "ties it to the port +3V_DUAL" in RP.verdict(pw, "PWROK")[1]
    xy = _circuit(XY)
    assert RP.detect(xy)[0] == []
    for n in ("X", "Y"):                                             # one NMOS drain and one resistor: an output
        ok, why = RP.verdict(xy, n)
        assert not ok and why.startswith("no supply evidence")


def test_detector_conditions_one_by_one():
    c = _circuit(LDO, "ldo")
    assert RP.verdict(c, "NG") == (False, "not a declared port")
    # a supply named as such on a channel pin: the deck has its supply
    vdd = _circuit(LDO.replace("I1 VIN VB 1u", "I1 VDD VB 1u").replace("VIN VREF VOUT VSS", "VIN VREF VOUT VSS VDD"),
                   "ldo")
    assert RP.detect(vdd)[0] == [] and RP.verdict(vdd, "VIN")[1].startswith("the deck has a supply named")
    # a passive to a rail named as such
    cap = _circuit(LDO.replace("R2 FB VSS 10k", "R2 FB VSS 10k\nC9 VIN VSS 1u"), "ldo")
    assert RP.verdict(cap, "VIN") == (False, "a passive (C9) ties it to the rail VSS")
    # an output name, a one-pin net
    out = _circuit(LDO.replace("VIN", "VOUTP"), "ldo")
    assert RP.verdict(out, "VOUTP") == (False, "an output name")
    one = _circuit(""".subckt one VS VSS A
M1 A A VS VS pmos
M2 A A VSS VSS nmos
.ends one
.end
""", "one")
    assert RP.verdict(one, "VS")[1].startswith("one pin")
    # two pins with p-type evidence: a supply
    two = _circuit(one_deck := """.subckt two VS VSS A B
M1 A A VS VS pmos
M3 B A VS VS pmos
M2 A A VSS VSS nmos
M4 B B VSS VSS nmos
.ends two
.end
""", "two")
    assert one_deck and RP.detect(two)[0] == ["VS"]


def test_params_modes(monkeypatch):
    c = _circuit(LDO, "ldo")
    none = {"supply": [], "ground": []}
    assert not RP.DEFAULT_DETECT
    for plan in ({}, {"relations": [["M1", "left_of", "M2"]]}, {"rows": {"M1": 0}}, {"rails": 3}, {"rails": "on"}):
        assert RP.params(c, plan)[:2] == (none, "off")
    for plan in ({"rails": "auto"}, {"rails": " AUTO "}, {"rows": {"M1": 0}, "rails": "auto"}):
        assert RP.params(c, plan)[:2] == ({"supply": ["VIN"], "ground": []}, "auto")
    assert RP.params(c, {"rails": "auto"})[2]["VIN"].startswith("supply-like:")
    monkeypatch.setattr(RP, "DEFAULT_DETECT", True)               # the spec's default, kept behind the switch
    assert RP.params(c, {})[:2] == ({"supply": ["VIN"], "ground": []}, "default")
    assert RP.params(c, {"relations": [["M1", "left_of", "M2"]]})[1] == "default"
    for plan in ({"rows": {"M1": 0}}, {"cols": {"M1": 0}}, {"pin": True}):
        assert RP.params(c, plan)[:2] == (none, "layout")
    monkeypatch.undo()
    assert RP.params(c, {"rails": {"supply": []}})[:2] == ({"supply": [], "ground": []}, "plan")
    assert RP.params(c, {"rows": {"M1": 0}, "rails": {"supply": ["vin"], "ground": ["NT", "VSS"]}})[:2] == \
        ({"supply": ["VIN"], "ground": ["NT"]}, "plan")              # case folded; VSS is a ground by name
    assert RP.lays_out({"rows": {"M1": 0}}) and not RP.lays_out({"relations": []})
    assert rail_place_costs({}) and rail_place_costs({"relations": []}) and not rail_place_costs({"rows": {"M1": 0}})


def test_clean_drops_and_reports():
    c = _circuit(LDO, "ldo")
    keep, dropped = RP.clean(c, {"supply": ["VIN", "VIN", "NOPE", "VSS"], "ground": ["VIN", "NT"], "x": 1})
    assert keep == {"supply": ["VIN"], "ground": ["NT"]}
    assert [(r, i) for r, i, _w in dropped] == [("x", 1), ("supply", "VIN"), ("supply", "NOPE"), ("supply", "VSS"),
                                                ("ground", "VIN")]
    assert RP.clean(c, ["VIN"])[0] is None


# ============================================================================================== the engine
def test_engine_draws_the_detected_supply_with_markers():
    c = _circuit(LDO, "ldo")
    r = realize_plan(c, {"rails": "auto"}, time_limit=2.0)
    assert r.exact and r.info["rails"]["mode"] == "auto" and r.info["rails"]["supply"] == ["VIN"]
    assert r.info["rails"]["detector"]["VIN"].startswith("supply-like:")
    assert len(_markers(r.drawing, "VIN")) >= 3                       # a supply marker at its pins
    assert any(lab.kind == "port" and lab.net == "VIN" for lab in r.drawing.labels)   # the interface keeps VIN
    # VIN is the deck's one supply: the PMOS bulks on VIN stay implied (3-terminal symbols)
    assert all("b" not in d.pins for n, d in r.drawing.devices.items() if n in ("MP1", "M3", "M4"))
    assert rail_roles() == (frozenset(), frozenset())                # the context is left behind
    off = realize_plan(c, {"rails": {}}, time_limit=2.0)
    assert off.exact and off.info["rails"] == {"mode": "plan", "supply": [], "ground": [], "detector": {}}
    assert not _markers(off.drawing, "VIN")
    dflt = realize_plan(c, {}, time_limit=2.0)                       # the default: no extra rail
    assert dflt.info["rails"]["mode"] == "off" and dflt.drawing.to_json() == off.drawing.to_json()


def test_named_bulk_supply_keeps_its_markers_and_the_detected_one_gets_labels():
    c = _circuit(LDO_BULK, "ldo")
    with rail_context({"VIN"}, ()):
        assert rail_label_nets(c) == {"VIN"} and is_supply("VIN")
    assert rail_label_nets(c) == set()
    r = realize_plan(c, {"rails": "auto"}, time_limit=2.0)
    assert r.exact and r.info["rails"]["supply"] == ["VIN"]
    assert not _markers(r.drawing, "VIN") and [lab for lab in r.drawing.labels if lab.net == "VIN" and
                                                 lab.kind == "net"]
    # the PMOS bulks (VDD) stay implied: VDD is still the drawing's one supply marker net
    assert all("b" not in d.pins for n, d in r.drawing.devices.items() if n in ("MP1", "M3", "M4"))


def test_plans_with_rows_keep_their_drawing_unless_they_name_rails():
    c = _circuit(LDO, "ldo")
    a = realize_plan(c, copy.deepcopy(LDO_ROWS), time_limit=2.0)
    b = realize_plan(c, {**copy.deepcopy(LDO_ROWS), "rails": {}}, time_limit=2.0)
    assert a.info["rails"]["mode"] == "off" and a.drawing.to_json() == b.drawing.to_json()
    r = realize_plan(c, {**copy.deepcopy(LDO_ROWS), "rails": {"supply": ["VIN"]}}, time_limit=2.0)
    assert r.exact and r.info["rails"]["mode"] == "plan" and _markers(r.drawing, "VIN")
    p = realize_plan(c, {**copy.deepcopy(LDO_ROWS), "rails": {"supply": ["VIN"]}, "pin": True}, time_limit=2.0)
    assert p.exact and p.info["pinned"] and _markers(p.drawing, "VIN")


def test_a_ground_rail_from_the_plan():
    c = _circuit(LDO, "ldo")
    r = realize_plan(c, {"rails": {"ground": ["NT"]}}, time_limit=2.0)
    # NT beside VSS (a ground named as such) is drawn with rail-name labels; the deck stays exact
    assert r.exact and r.info["rails"]["ground"] == ["NT"] and not _markers(r.drawing, "NT", "ground")


# ============================================================================================== plan exposure
def test_plan_from_drawing_reads_markers_on_non_rail_nets():
    c = _circuit(LDO, "ldo")
    dr = realize_plan(c, {"rails": "auto"}, time_limit=2.0).drawing
    plan = plan_from_drawing(dr, c)
    assert plan["rails"] == {"supply": ["VIN"], "ground": []}
    assert plan_from_drawing(dr, c, pin=True)["rails"] == plan["rails"]
    dr2 = realize_plan(c, {"rails": {}}, time_limit=2.0).drawing
    assert "rails" not in plan_from_drawing(dr2, c)
    dr2.labels.append(DLabel("NT", 0.0, 0.0, "ground", "NT"))
    dr2.labels.append(DLabel("NT", 0.0, 0.0, "power", "NT"))         # both kinds: a ground, as fidelity reads it
    assert plan_from_drawing(dr2, c)["rails"] == {"supply": [], "ground": ["NT"]}


def test_rails_key_in_the_model_schema_and_validated():
    assert "rails" in T.MODEL_PLAN_KEYS and T.PLAN_KEYS.count("rails") == 1
    assert T.MODEL_PLAN_SCHEMA["properties"]["rails"] is RP.SCHEMA
    draw = next(d for d in T.tool_defs() if d["name"] == "draw_plan")
    assert "rails" in draw["description"] and len(draw["description"]) <= 900
    s = types.SimpleNamespace(circuit=_circuit(LDO, "ldo"))
    assert T.plan_problems(s, {"rails": {"supply": ["VIN"], "ground": ["NT"]}}) == []
    assert T.plan_problems(s, {"rails": "auto"}) == []
    assert T.plan_problems(s, {"rails": "on"}) == ['plan.rails: \'on\' is not "auto" (or give {supply, ground})']
    assert T.plan_problems(s, {"rails": {"supply": ["VDD_X"]}})[0].startswith("plan.rails.supply: unknown net")
    assert T.plan_problems(s, {"rails": {"supply": ["VSS"]}}) == ["plan.rails.supply: 'VSS' is a ground rail by its "
                                                                  "name"]
    assert T.plan_problems(s, {"rails": {"supply": ["VIN"], "ground": ["VIN"]}}) == \
        ["plan.rails.ground: 'VIN' is also in plan.rails.supply"]
    assert "unknown key" in T.plan_problems(s, {"rails": {"vdd": ["VIN"]}})[0]


def test_sanitize_keeps_valid_rails_and_drops_the_rest():
    s = types.SimpleNamespace(circuit=_circuit(LDO, "ldo"))
    p, dropped = sanitize_plan(s, {"rails": {"supply": ["VIN"]}})
    assert p == {"rails": {"supply": ["VIN"], "ground": []}} and not dropped
    p, dropped = sanitize_plan(s, {"rails": {"supply": ["VIN", "NOPE"], "ground": ["VSS"]}})
    assert p == {"rails": {"supply": ["VIN"], "ground": []}}
    assert [d["item"] for d in dropped["rails"]] == ["NOPE", "VSS"]
    p, dropped = sanitize_plan(s, {"rails": "VIN"})
    assert p == {} and dropped["rails"][0]["item"] == "VIN"
    p, dropped = sanitize_plan(s, {"rails": " Auto"})
    assert p == {"rails": "auto"} and not dropped


def test_rail_op_seeds_the_detector_and_reads_back():
    c = _circuit(LDO, "ldo")
    p0, res0 = O.apply_plan_ops({}, [{"op": "rail", "net": "NT", "role": "ground"}], c)   # default: nothing seeded
    assert p0["rails"] == {"supply": [], "ground": ["NT"]} and res0[0]["decisions"] == ["rail:NT"]
    p, res = O.apply_plan_ops({"rails": "auto"}, [{"op": "rail", "net": "NT", "role": "ground"}], c)
    assert res[0]["status"] == "applied" and p["rails"] == {"supply": ["VIN"], "ground": ["NT"]}
    assert "detector" in res[0]["reason"] and set(res[0]["decisions"]) == {"rail:VIN", "rail:NT"}
    p2, res2 = O.apply_plan_ops(p, [{"op": "rail", "net": "VIN", "role": "none"}], c)
    assert res2[0]["status"] == "applied" and p2["rails"] == {"supply": [], "ground": ["NT"]}
    p3, res3 = O.apply_plan_ops(LDO_ROWS, [{"op": "rail", "args": ["VIN", "supply"]}], c)   # rows: nothing seeded
    assert p3["rails"] == {"supply": ["VIN"], "ground": []} and res3[0]["decisions"] == ["rail:VIN"]
    for bad in ({"op": "rail", "net": "VSS", "role": "supply"}, {"op": "rail", "net": "VIN", "role": "vdd"},
                {"op": "rail", "net": "NOPE", "role": "supply"}):
        assert O.apply_plan_ops({}, [bad], c)[1][0]["status"] == "refused"
    # a net the plan draws as a rail is no label / wire / port_side net
    assert O.apply_plan_ops(p3, [{"op": "label_net", "net": "VIN"}], c)[1][0]["status"] == "refused"
    assert O.apply_plan_ops(p3, [{"op": "port_side", "net": "VIN", "side": "T"}], c)[1][0]["status"] == "refused"
    decs = O.plan_decisions(p)
    assert {d["id"] for d in decs if d["type"] == "rail"} == {"rail:VIN", "rail:NT"}
    # readback: markers of the role, or rail-name labels
    r = realize_plan(c, p3, time_limit=2.0)
    adh = {a["id"]: a for a in O.adherence(p3, r.drawing)}
    assert adh["rail:VIN"]["honoured"] and adh["rail:VIN"]["detail"] == "drawn with supply markers"
    wired = realize_plan(c, LDO_ROWS, time_limit=2.0)
    assert not {a["id"]: a for a in O.adherence(p3, wired.drawing)}["rail:VIN"]["honoured"]
    rb = realize_plan(_circuit(LDO_BULK, "ldo"), {"rails": {"supply": ["VIN"]}}, time_limit=2.0)
    a_ = {a["id"]: a for a in O.adherence({"rails": {"supply": ["VIN"]}}, rb.drawing)}["rail:VIN"]
    assert a_["honoured"] and a_["detail"].startswith("drawn with rail-name labels")


def test_rails_op_auto_and_none_and_the_record_readback():
    c = _circuit(LDO, "ldo")
    p, res = O.apply_plan_ops(LDO_ROWS, [{"op": "rails", "mode": "auto"}], c)
    assert res[0]["status"] == "applied" and p["rails"] == "auto" and res[0]["decisions"] == ["rails"]
    assert [d for d in O.plan_decisions(p) if d["type"] == "rails"] == [{"type": "rails", "value": "auto",
                                                                        "id": "rails"}]
    r = realize_plan(c, p, time_limit=2.0)
    rec = {k: r.info["rails"][k] for k in ("mode", "supply", "ground")}
    adh = {a["id"]: a for a in O.adherence(p, r.drawing, rails=rec)}
    assert adh["rails"]["honoured"] and adh["rails"]["detail"] == "the detector named ['VIN']"
    assert not {a["id"]: a for a in O.adherence(p, r.drawing)}["rails"]["honoured"]          # no record
    p2, res2 = O.apply_plan_ops(p, [{"op": "rails", "mode": "none"}], c)
    assert res2[0]["status"] == "applied" and p2["rails"] == {"supply": [], "ground": []}
    assert not [d for d in O.plan_decisions(p2) if d["type"] in ("rails", "rail")]
    assert O.apply_plan_ops(p, [{"op": "rails", "mode": "on"}], c)[1][0]["status"] == "refused"


# ============================================================================================== label policy
def test_label_policy_supply_test_is_the_detector():
    c = _circuit(LDO, "ldo")
    assert LP.supply_like(c, "VIN").startswith("supply-like port (")
    assert LP.supply_like(c, "VREF") is None
    assert LP.supply_like(_circuit(IO_PIN), "IO_PIN") is None
    # the policy never labels it, even far apart and outside realize_plan's rail context
    pl = types.SimpleNamespace(row={d.name: 0 for d in c.devices}, col={d.name: 4 * i for i, d in enumerate(c.devices)})
    nets, rep = LP.policy_labels(c, pl, {}, {"rate": 0.0, "span": 0})
    assert "VIN" not in nets and rep["excluded"]["VIN"].startswith("supply-like port")


# ============================================================================================== dev pairs
def test_dev_pairs_vbat_and_vin_detected():
    c, _ref = _dev_pair("i2n-1732")
    assert RP.detect(c)[0] == ["Vbat"]
    r = realize_plan(c, {"rails": "auto"}, time_limit=2.0)
    assert r.exact and r.info["rails"]["supply"] == ["Vbat"] and _markers(r.drawing, "Vbat")
    c2, ref2 = _dev_pair("i2n-1347")
    assert RP.detect(c2)[0] == ["VIN"]
    assert plan_from_drawing(ref2, c2)["rails"] == {"supply": ["VIN"], "ground": []}


def test_dev_pairs_negatives():
    for pid, net in (("i2n-1232", "IO_PIN"), ("i2n-936", "PWROK"), ("ar-3019", "X"), ("ar-3019", "Y")):
        c, _ref = _dev_pair(pid)
        assert net not in RP.detect(c)[0], (pid, net)
