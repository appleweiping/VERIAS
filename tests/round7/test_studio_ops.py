"""Studio operations (round 7): plan ops honoured by the engine (or reported unhonoured), edit ops as headless xschem
editor scripts through the session gate (a connectivity break is refused with its blame, never delivered), the
plan-adherence readback, and the empty-plan regression of the engine support in place.py / realize.py.

No model calls. Real dev pairs come from data/r7_bench/manifest.json (split dev only); those tests are skipped when the
benchmark inputs (data/external, not in git) are absent. The inline OTA is our own test circuit."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.drawing import DDevice, DLabel, DPin, Drawing, DWire, orientation_descriptor  # noqa: E402
from n2s.studio import ops as O  # noqa: E402
from n2s.studio import tcl_lib as T  # noqa: E402

BENCH = ROOT / "data" / "external" / "r7_bench"
MANIFEST = ROOT / "data" / "r7_bench" / "manifest.json"
DEV_PAIRS = ("amsnet-224", "ag-1024", "amsnet-422")
BASE_REV = "93d840e1"            # last commit before the round-7 ops engine support (place.py / realize.py)
from n2s.drawcheck import ERRORS as GATE  # noqa: E402

CONN = {"split_net", "merged_net", "missing_device", "extra_device", "pin_mismatch", "port_missing",
        "port_net_mismatch", "extra_port", "rail_mismatch", "net_name_mismatch"}

OTA = """* five-transistor OTA with a bias mirror, a clamp diode and a load cap (n2s studio-ops test circuit)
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

TWO_STAGES = """* two independent stages sharing only a bias net (n2s studio-ops test circuit)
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

BJT = """* common-emitter stage with emitter degeneration (n2s studio-ops test circuit)
.subckt dut VCC GND VIN VOUT
Q1 VOUT VIN E npn
RC VCC VOUT 10k
RE E GND 1k
.ends dut
.end
"""

needs_xschem = pytest.mark.skipif(shutil.which("xschem") is None, reason="xschem not installed")


def _circuit(deck, name="t"):
    from n2s.bench7 import load_design
    return load_design(deck, name, flatten=False)


def _dev_deck(pid):
    p = BENCH / pid / "input.sp"
    if not p.exists():
        pytest.skip(f"benchmark input {pid} not present (data/external is not in git)")
    split = {q["id"]: q["split"] for q in json.loads(MANIFEST.read_text())["pairs"]}
    assert split.get(pid) == "dev", f"{pid} is not a dev pair"     # never touch val/test here
    return p.read_text()


@pytest.fixture(scope="module")
def ota(tmp_path_factory):
    from n2s.studio.session import Session
    s = Session(OTA, tmp_path_factory.mktemp("ota"), "ota", render=False)
    v0 = s.from_plan({}, "rules")
    assert v0.deliverable, v0.checks
    return s


# ============================================================================================ registry
def test_registry_covers_the_spec():
    plan = {"relate", "place", "group", "order_groups", "mirror_pair", "stack", "orient", "label_net", "wire_net",
            "port_side", "islands", "axis", "axis_policy", "label_policy", "port_policy", "compact", "text_clear", "rail",
            "rails", "route_tree", "label_pitch"}
    edit = {"move", "flip", "swap", "align", "nudge_wire", "move_label", "tcl"}
    assert set(O.PLAN_OPS) == plan and set(O.EDIT_OPS) == edit
    for name, spec in O.OPS.items():
        assert spec.name == name and spec.kind in ("plan", "edit") and spec.help
        assert spec.schema["type"] == "object" and set(spec.schema["required"]) <= set(spec.schema["properties"])
        assert set(spec.params) <= set(spec.schema["properties"])
        assert f"{name}(" in O.ops_help()
    # positional args map onto the schema order
    assert O.normalize({"op": "relate", "args": ["M1", "left_of", "M2"]}) == \
        ("relate", {"a": "M1", "rel": "left_of", "b": "M2"})
    with pytest.raises(ValueError):
        O.normalize({"op": "teleport"})
    with pytest.raises(ValueError):
        O.normalize({"op": "move", "dev": "M1", "dx": 10})            # dy missing


def test_tcl_quote():
    assert T.tcl_quote("M1") == "{M1}"
    assert T.tcl_quote("a b {c}") == "{a b {c}}"
    q = T.tcl_quote("x}{y")                                          # unbalanced: quoted word, braces escaped
    assert q.startswith('"') and "\\}" in q and "\\{" in q
    assert T.tcl_quote("p$[q]") == "{p$[q]}"                         # braces stop substitution
    assert {"n2s_place", "n2s_replace_wires"} <= set(T.USER_PROCS)
    assert "proc n2s_place " in T.TCL and "proc n2s_replace_wires " in T.TCL
    script = T.edit_script("/a/in.sch", "/a/out.sch", "n2s_move {M1} 10 0")
    assert "xschem load {/a/in.sch}" in script and "xschem saveas {/a/out.sch}" in script
    assert script.count("{") == script.count("}")


# ============================================================================================ adherence readback
def _mos(name, x, y, gate="L", drain="U", kind="nmos"):
    gx = x - 20 if gate == "L" else x + 20
    dy, sy = (y - 30, y + 30) if drain == "U" else (y + 30, y - 30)
    return DDevice(name, kind, x, y, pins={"d": DPin("d", x, dy, "nd"), "g": DPin("g", gx, y, "ng"),
                                           "s": DPin("s", x, sy, "ns")}, bbox=(x - 20, y - 30, x + 20, y + 30))


def _synthetic():
    dr = Drawing("syn")
    for d in (_mos("A", 0, 0), _mos("B", 100, 0, gate="R"), _mos("C", 30, 100, drain="D"),
              _mos("P", 300, 0, kind="pmos", drain="D")):
        dr.devices[d.name] = d
    dr.labels.append(DLabel("in", -80, 0, "port", "in", "in"))
    dr.labels.append(DLabel("out", 400, 50, "port", "out", "out"))
    # net "lab": two pins joined only by labels; net "w": one wire
    dr.devices["A"].pins["s"].net = "lab"
    dr.devices["C"].pins["d"].net = "lab"
    dr.labels += [DLabel("lab", 0, 40, "net", "lab"), DLabel("lab", 30, 120, "net", "lab")]
    dr.wires += [DWire("lab", [(0, 30), (0, 40)]), DWire("lab", [(30, 130), (30, 120)])]
    dr.devices["B"].pins["s"].net = "w"
    dr.devices["P"].pins["d"].net = "w"                              # PMOS drawn drain down: d at (300, 30)
    dr.wires.append(DWire("w", [(100, 30), (100, 40), (300, 40), (300, 30)]))
    return dr


def test_adherence_relations_with_pitch_tie():
    dr = _synthetic()                       # pitch = median nearest-neighbour distance = 100 -> tie 35
    plan = {"relations": [["A", "left_of", "B"], ["B", "left_of", "A"], ["A", "same_row", "B"],
                          ["A", "same_col", "C"], ["A", "above", "C"], ["C", "below", "A", 7], ["A", "right_of", "Z"]]}
    got = {a["id"]: a["honoured"] for a in O.adherence(plan, dr)}
    assert got == {"relation:A:left_of:B": True, "relation:B:left_of:A": False, "relation:A:same_row:B": True,
                   "relation:A:same_col:C": True, "relation:A:above:C": True, "relation:C:below:A": True,
                   "relation:A:right_of:Z": False}
    dr.devices["C"] = _mos("C", 40, 100, drain="D")                  # 0.40 pitch apart: no longer one column
    assert not {a["id"]: a["honoured"] for a in O.adherence(plan, dr)}["relation:A:same_col:C"]


def test_adherence_orient_labels_ports_rows_blocks_pairs():
    dr = _synthetic()
    plan = {"orient": {"A": {"gate": "L", "flip_v": False}, "B": {"gate": "L"}, "C": {"flip_v": True},
                       "P": {"flip_v": False}},
            "label_nets": ["lab", "w"], "wire_nets": ["w"],
            "port_side": {"in": "L", "out": "B"},
            "rows": {"A": 0, "C": 1}, "cols": {"A": 1, "B": 0},
            "blocks": [{"name": "ab", "devices": ["A", "B"]}, {"name": "c", "devices": ["C"]}],
            "block_order": ["c", "ab"], "pairs": [["A", "B"], ["A", "C"]]}
    got = {a["id"]: a["honoured"] for a in O.adherence(plan, dr)}
    assert got["orient:A:gate"] and got["orient:A:flip_v"] and not got["orient:B:gate"]
    assert got["orient:C:flip_v"] and got["orient:P:flip_v"]          # NMOS drain down = flipped; PMOS drain down
    assert got["label:lab"] and not got["label:w"] and got["wire:w"]
    assert got["port_side:in"] and not got["port_side:out"]           # out sits right of the devices
    assert O.port_side_of(dr, 400, 50) == "R" and O.port_side_of(dr, 150, -90) == "T"
    assert got["row:A"] and got["row:C"] and not got["col:A"] and not got["col:B"]
    assert got["block:ab"] and got["block:c"] and not got["block_order:c<ab"]
    assert got["pair:A:B"] and not got["pair:A:C"]
    assert all(set(a) == {"decision", "id", "honoured", "detail"} for a in O.adherence(plan, dr))


# ============================================================================================ engine support
def _realize(deck, plan):
    from n2s.engine7 import realize_plan
    return realize_plan(_circuit(deck), plan, time_limit=5.0, seed=0)


def _load_old(modname, monkeypatch):
    src = subprocess.run(["git", "show", f"{BASE_REV}:src/n2s/{modname}.py"], cwd=ROOT, capture_output=True)
    if src.returncode != 0:
        pytest.skip(f"git history with {BASE_REV} not available")
    m = types.ModuleType(f"n2s.{modname}")
    m.__package__ = "n2s"
    m.__file__ = str(ROOT / "src" / "n2s" / f"{modname}.py")
    monkeypatch.setitem(sys.modules, m.__name__, m)
    exec(compile(src.stdout.decode(), f"{BASE_REV}:{modname}.py", "exec"), m.__dict__)
    return m


LEGACY_PLAN = {"relations": [["M1", "left_of", "M2"], ["M5", "same_col", "M6", 9]], "label_nets": ["T"],
               "rows": {"CL": 2}}
# readability step s1 (C1): a plan with rows / cols is one placement by default (its label nets no longer cut it into
# islands). The round-2 island cut that the old engine applied to LEGACY_PLAN is asked for with islands: true (the old
# engine ignores the key); a legacy plan without rows / cols keeps the cut by default.
LEGACY_ISLANDS = {**LEGACY_PLAN, "islands": True}
LEGACY_NO_SLOTS = {k: v for k, v in LEGACY_PLAN.items() if k != "rows"}


def test_engine_regression_old_vs_new(monkeypatch):
    """Plans without the round-7 keys (empty or legacy) realise exactly as before the engine support (a legacy plan
    with rows in the island mode the old engine used for it, see LEGACY_ISLANDS)."""
    import n2s.place
    import n2s.realize
    cases = [(OTA, {}), (BJT, {}), (TWO_STAGES, {}), (OTA, LEGACY_ISLANDS), (OTA, LEGACY_NO_SLOTS)]
    if (BENCH / DEV_PAIRS[0] / "input.sp").exists():
        cases.append((_dev_deck(DEV_PAIRS[0]), {}))
    new = [_realize(d, p).drawing.to_json(sort_keys=True) for d, p in cases]
    _load_old("place", monkeypatch)
    old_realize = _load_old("realize", monkeypatch)
    _r = old_realize.realize
    # readability step s4: engine7 passes the port tail cap (n2s.portpolicy); the old realize had no cap, so it ignores
    # the argument. None of these plans asks for a port side or labels a port net, so their drawings stay the same
    old_realize.realize = lambda *a, port_tail=None, text_clear=False, **k: _r(*a, **k)
    # readability step s5: realize reserves the round-2 label boxes unless the plan asks for text_clear, and engine7
    # then compacts the verified drawing (n2s.compact, default "lines") with the text model of the new realize; the
    # old module gets those helpers, so both engines compact the same routed drawing the same way
    old_realize.device_text_boxes = n2s.realize.device_text_boxes
    old_realize.device_pitch = n2s.realize.device_pitch
    old = [_realize(d, p).drawing.to_json(sort_keys=True) for d, p in cases]
    monkeypatch.setitem(sys.modules, "n2s.place", n2s.place)
    monkeypatch.setitem(sys.modules, "n2s.realize", n2s.realize)
    assert new == old


def test_engine_empty_new_keys_change_nothing():
    a = _realize(OTA, {}).drawing.to_json(sort_keys=True)
    b = _realize(OTA, {"orient": {}, "port_side": {}, "pairs": [], "wire_nets": []}).drawing.to_json(sort_keys=True)
    assert a == b


def test_engine_honours_orient_port_side_pairs():
    from n2s.portcheck import port_report
    plan = {"orient": {"M1": {"gate": "R", "flip_v": True}, "M6": {"gate": "L"}, "D1": {"flip_v": False}},
            "port_side": {"VOUT": "L", "IBIAS": "T"}, "pairs": [["M5", "M6"]]}
    r = _realize(OTA, plan)
    assert r.exact
    dr = r.drawing
    assert orientation_descriptor(dr.devices["M1"]) == {"gate": "R", "drain": "D"}
    assert orientation_descriptor(dr.devices["M6"])["gate"] == "L"
    assert orientation_descriptor(dr.devices["M5"])["gate"] == "R"      # its mirror partner takes the other side
    assert orientation_descriptor(dr.devices["D1"]) == {"axis": "V", "first": "a"}
    adh = {a["id"]: a["honoured"] for a in O.adherence(plan, dr)}
    # readability step s4 (n2s.portpolicy): IBIAS's gate sits in the bottom row of this small OTA, so a top-side port
    # needs a tail longer than 3 pitches; the engine draws it within the cap, reports the side unmet, and every port
    # glyph is wired to its net
    assert all(v for k, v in adh.items() if k != "port_side:IBIAS"), adh
    assert [(u["net"], u["side"]) for u in r.info["ports"]["unmet"]] == [("IBIAS", "T")]
    rep = port_report(dr)
    assert not rep["floating_signal"] and rep["max_tail_pitch"] <= 3.0 + 1e-9
    # without the cap ("none") the top side is drawn whatever the tail; VOUT's route to the left then fails and its
    # glyph is re-hung off its routed tree (wired, on the side its tree reaches) instead of floating on the left
    rn = _realize(OTA, {**plan, "port_policy": "none"})
    adh_n = {a["id"]: a["honoured"] for a in O.adherence(plan, rn.drawing)}
    assert rn.exact and adh_n["port_side:IBIAS"] and rn.info["ports"]["unmet"] == []
    assert all(v for k, v in adh_n.items() if k != "port_side:VOUT"), adh_n
    assert rn.info["ports"]["rehung"] == ["VOUT"] and not port_report(rn.drawing)["floating_signal"]
    # a BJT drawn upside down (collector below the emitter)
    rb = _realize(BJT, {"orient": {"Q1": {"flip_v": True, "gate": "R"}}})
    assert rb.exact and orientation_descriptor(rb.drawing.devices["Q1"]) == {"gate": "R", "drain": "D"}


def test_engine_wire_nets_are_never_auto_labelled():
    from n2s.place import island_split
    c = _circuit(TWO_STAGES)
    _, auto = island_split(c)
    assert auto == {"VBIAS"}                      # a bias bridge between islands becomes a label by default ...
    _, auto2 = island_split(c, no_auto={"VBIAS"})
    assert not auto2                              # ... unless the plan wants it wired
    assert "VBIAS" in _realize(TWO_STAGES, {}).placement.auto_labels
    for plan in ({"wire_nets": ["VBIAS"]}, {"port_side": {"VBIAS": "L"}}):
        assert "VBIAS" not in _realize(TWO_STAGES, plan).placement.auto_labels


# ============================================================================================ plan ops
def _check_plan_results(s, v0, v, res):
    """Every applied plan op is honoured or reported as not honoured; returns {op name: decisions before/after}."""
    from n2s.studio.ops import adherence
    before = {a["id"]: a["honoured"] for a in adherence(v.plan, s.drawing(v0.idx))}
    out = {}
    for r in res:
        assert r["status"] == "applied", r
        assert isinstance(r["honoured"], bool) and r["decisions"]
        engine = {d["id"] for d in r["decisions"] if not d["honoured"] and "superseded_by" not in d}
        if engine:
            assert "did not honour" in r["reason"]
            assert engine <= {u["id"] for u in v.metrics["plan_unhonoured"]}
        out[json.dumps(r["op"], sort_keys=True)] = {d["id"]: (before.get(d["id"]), d["honoured"])
                                                    for d in r["decisions"]}
    assert (Path(v.dir) / "adherence.json").exists()
    return out


@needs_xschem
def test_plan_ops_change_the_drawing_as_requested(ota):
    s = ota
    v0 = s.versions[0]
    n0 = len(s.versions)
    ops_a = [{"op": "relate", "a": "M6", "rel": "right_of", "b": "M5", "reason": "bias source after the sink"},
             {"op": "orient", "dev": "M1", "gate": "R", "flip_v": True},
             {"op": "orient", "dev": "D1", "flip_v": False},
             {"op": "label_net", "net": "X"},
             {"op": "port_side", "net": "VOUT", "side": "L"},
             {"op": "port_side", "net": "IBIAS", "side": "T"}]
    v, res = O.apply_ops(s, 0, ops_a)
    assert v.idx == n0 and v.parent == 0 and v.source == "engine" and v.deliverable
    assert v.plan["orient"]["M1"] == {"gate": "R", "flip_v": True} and v.plan["label_nets"] == ["X"]
    got = _check_plan_results(s, v0, v, res)
    for r in res:                         # each of these is a real change: false on v0, honoured now
        for did, (b, a) in got[json.dumps(r["op"], sort_keys=True)].items():
            assert b is False and a is True, (did, b, a)
    assert v.metrics["plan_adherence"]["honoured"] == v.metrics["plan_adherence"]["decisions"]

    ops_b = [{"op": "mirror_pair", "a": "M5", "b": "M6"}, {"op": "stack", "upper": "D1", "lower": "M2"},
             {"op": "group", "name": "bias", "devices": ["M5", "M6"]},
             {"op": "group", "name": "core", "devices": ["M1", "M2", "M3", "M4"]},
             {"op": "order_groups", "names": ["bias", "core"]}, {"op": "place", "dev": "CL", "row": 0, "col": 3},
             {"op": "port_side", "net": "VINP", "side": "B"}, {"op": "orient", "dev": "M4", "flip_v": True}]
    v2, res2 = O.apply_ops(s, v.idx, ops_b)
    assert v2.parent == v.idx and v2.deliverable
    got2 = _check_plan_results(s, v0, v2, res2)
    after = {d: a for g in got2.values() for d, (_, a) in g.items()}
    assert after["pair:M5:M6"] and after["orient:M4:flip_v"] and after["port_side:VINP"]
    # the base plan's decisions are kept (ops edit a copy of the base version's plan)
    assert v2.plan["orient"]["M1"] == {"gate": "R", "flip_v": True} and "X" in v2.plan["label_nets"]

    v3, res3 = O.apply_ops(s, v.idx, [{"op": "wire_net", "net": "X"}])
    assert res3[0]["status"] == "applied" and res3[0]["honoured"]
    assert "X" not in v3.plan["label_nets"] and v3.plan["wire_nets"] == ["X"]


@needs_xschem
def test_plan_ops_refused_with_reasons(ota):
    s = ota
    n0 = len(s.versions)
    bad = [{"op": "relate", "a": "M1", "rel": "near", "b": "M2"},
           {"op": "relate", "a": "M1", "rel": "left_of", "b": "M99"},
           {"op": "orient", "dev": "CL", "gate": "L"},
           {"op": "orient", "dev": "CL", "flip_v": True},
           {"op": "orient", "dev": "M1"},
           {"op": "label_net", "net": "VDD"},
           {"op": "label_net", "net": "nowhere"},
           {"op": "port_side", "net": "T", "side": "L"},
           {"op": "port_side", "net": "VOUT", "side": "middle"},
           {"op": "order_groups", "names": ["a", "b"]},
           {"op": "mirror_pair", "a": "M1", "b": "CL"},
           {"op": "place", "dev": "M1", "row": -1, "col": 0},
           {"op": "teleport", "dev": "M1"},
           {"op": "move", "dev": "M1", "dx": 15, "dy": 0},
           {"op": "move", "dev": "M99", "dx": 10, "dy": 0}]
    v, res = O.apply_ops(s, 0, bad)
    assert [r["status"] for r in res] == ["refused"] * len(bad)
    assert all(r["reason"] for r in res)
    assert "unknown device 'M99'" in res[1]["reason"] and "rail" in res[5]["reason"]
    assert "not a port" in res[7]["reason"] and "grid" in res[13]["reason"]
    assert v.idx == 0 and len(s.versions) == n0                 # nothing applied: no new version


def test_superseded_decisions_in_one_call():
    """A decision a later op of the same call replaces (or removes) is reported superseded by that op, never as
    honoured and never as the engine's failure (pure plan level: apply_plan_ops)."""
    c = _circuit(OTA)
    ops = [{"op": "orient", "dev": "M1", "gate": "L"}, {"op": "orient", "dev": "M1", "gate": "R"},
           {"op": "place", "dev": "CL", "row": 0, "col": 0}, {"op": "place", "dev": "CL", "row": 2, "col": 1},
           {"op": "orient", "dev": "M6", "gate": "L"}, {"op": "orient", "dev": "M5", "gate": "L"},
           {"op": "mirror_pair", "a": "M5", "b": "M6"},                 # drops M6's gate (same side as M5's)
           {"op": "label_net", "net": "X"}, {"op": "wire_net", "net": "X"}, {"op": "label_net", "net": "X"}]
    plan, res = O.apply_plan_ops({}, ops, c)
    assert [r["status"] for r in res] == ["applied"] * len(ops)
    sup = {i: r.get("superseded") for i, r in enumerate(res)}
    assert sup[0] == [{"id": "orient:M1:gate", "by": 1}] and sup[1] is None
    assert sup[2] == [{"id": "row:CL", "by": 3}, {"id": "col:CL", "by": 3}] and sup[3] is None
    assert sup[4] == [{"id": "orient:M6:gate", "by": 6}] and sup[5] is None and sup[6] is None
    assert sup[7] is None and sup[8] == [{"id": "wire:X", "by": 9}] and sup[9] is None   # re-made later: in the plan
    assert plan["orient"]["M1"] == {"gate": "R"} and "M6" not in plan["orient"] and plan["rows"]["CL"] == 2
    assert O.decision_value_key({"type": "orient", "dev": "M1", "gate": "L"}) != \
        O.decision_value_key({"type": "orient", "dev": "M1", "gate": "R"})


@needs_xschem
def test_superseded_ops_reported_by_apply_ops(ota):
    s = ota
    ops = [{"op": "orient", "dev": "M1", "gate": "L"}, {"op": "orient", "dev": "M1", "gate": "R"},
           {"op": "port_side", "net": "VOUT", "side": "T"}, {"op": "port_side", "net": "VOUT", "side": "L"},
           {"op": "orient", "dev": "M5", "gate": "L"}, {"op": "orient", "dev": "M6", "gate": "L"},
           {"op": "mirror_pair", "a": "M5", "b": "M6"}]
    v, res = O.apply_ops(s, 0, ops)
    assert v.deliverable and [r["status"] for r in res] == ["applied"] * len(ops)
    for i, by in ((0, 1), (2, 3), (5, 6)):
        r = res[i]
        assert r["honoured"] is False and r["superseded_by"] == [by], r
        assert f"superseded in this call by op #{by}" in r["reason"] and "did not honour" not in r["reason"]
        assert all(d["superseded_by"] == by and not d["honoured"] for d in r["decisions"])
    for i in (1, 3):                                               # the replacing decisions are read back
        assert res[i]["honoured"] and "superseded_by" not in res[i], res[i]
    assert "wanted R" in res[1]["decisions"][0]["detail"] and "wanted L" in res[3]["decisions"][0]["detail"]
    assert "orient:M6:gate" not in {u["id"] for u in v.metrics["plan_unhonoured"]}       # not in the drawn plan
    assert "M6" not in (v.plan.get("orient") or {})


@needs_xschem
def test_plan_ops_on_an_edit_base_and_on_a_draft(ota):
    """Plan ops redraw the plan the base's edits came from: the edits that cannot carry over are named in every
    result, orientation edits carry over as orient decisions; a drawing the engine did not make is refused."""
    s = ota
    d0 = s.drawing(0)
    g0 = orientation_descriptor(d0.devices["M6"])["gate"]
    v1, res = O.apply_ops(s, 0, [{"op": "flip", "dev": "M6"}])
    assert res[0]["status"] == "applied" and v1.deliverable
    v1b, res = O.apply_ops(s, v1.idx, [{"op": "move", "dev": "CL", "dx": 20, "dy": 0}])
    assert res[0]["status"] == "applied" and v1b.deliverable and v1b.parent == v1.idx
    g1 = orientation_descriptor(s.drawing(v1b.idx).devices["M6"])["gate"]
    assert g1 != g0
    v2, res = O.apply_ops(s, v1b.idx, [{"op": "relate", "a": "M5", "rel": "right_of", "b": "M6"}])
    r = res[0]
    assert r["status"] == "applied" and v2.source == "engine" and v2.parent == v1b.idx and v2.deliverable
    assert "editor version of v0" in r["reason"] and "flip(dev=M6)" in r["reason"] and "move(dev=CL" in r["reason"]
    assert "carried into the plan as orient decisions: orient(dev=M6, gate=" + g1 + ")" in r["reason"]
    assert v2.metrics["redraw_of"] == 0 and len(v2.metrics["dropped_edits"]) == 2
    assert v2.metrics["carried_edits"] == [{"op": "orient", "dev": "M6", "gate": g1}]
    assert v2.plan["orient"]["M6"] == {"gate": g1} and v2.plan["relations"][-1] == ["M5", "right_of", "M6"]
    assert orientation_descriptor(s.drawing(v2.idx).devices["M6"])["gate"] == g1      # the flip survived the redraw
    # a drawing the engine did not make (a draft, an import): refused, nothing drawn
    vd = s.from_drawing(s.drawing(0), "draft", parent=None, source="llm")
    n = len(s.versions)
    v, res = O.apply_ops(s, vd.idx, [{"op": "relate", "a": "M5", "rel": "right_of", "b": "M6"}])
    assert res[0]["status"] == "refused" and "not drawn by the engine" in res[0]["reason"]
    assert v.idx == vd.idx and len(s.versions) == n
    vi = s.from_sch(s.versions[0].sch, "import", parent=0, source="llm")       # an import placed under v0
    v, res = O.apply_ops(s, vi.idx, [{"op": "orient", "dev": "M1", "gate": "R"}])
    assert res[0]["status"] == "refused" and "apply plan ops to v0" in res[0]["reason"]


@needs_xschem
def test_names_resolve_display_and_case():
    deck = "* pdk-style cards\n.subckt dut VDD VSS IN OUT\nXM1 OUT IN VSS VSS sky130_fd_pr__nfet_01v8 l=0.15 w=1\n" \
           "R1 VDD OUT 1k\n.ends dut\n.end\n"
    nm = O.Names(_circuit(deck))
    assert nm.dev("M1") == "XM1" and nm.dev("xm1") == "XM1" and nm.net("out") == "OUT"
    with pytest.raises(ValueError):
        nm.dev("M2")


# ============================================================================================ edit ops
def _centre(s, v, dev):
    return s.drawing(v.idx).devices[dev].center()


def _mid_y(dr, d):
    ys = [p.y for p in dr.devices[d].pins.values()]
    return (min(ys) + max(ys)) / 2


@needs_xschem
def test_edit_ops_on_the_ota(ota):
    s = ota
    d0 = s.drawing(0)
    m1 = d0.devices["M1"].center()
    v, res = O.apply_ops(s, 0, [{"op": "move", "dev": "M1", "dx": -20, "dy": 0}])
    assert res[0]["status"] == "applied" and v.source == "tcl" and v.parent == 0 and v.deliverable, (res, v.checks)
    assert res[0]["mode"] in ("stretch", "reroute") and res[0]["tcl"]
    c = _centre(s, v, "M1")
    assert (round(c[0] - m1[0]), round(c[1] - m1[1])) == (-20, 0)
    assert v.plan == s.versions[0].plan and v.ops == [{"op": "move", "dev": "M1", "dx": -20, "dy": 0}]
    # the source net names survive the editor (xschem renames unlabelled nets to #netN on save)
    assert {"X", "T"} <= s.drawing(v.idx).nets()

    # align: M1 moved down by 20, then aligned back onto M2's row
    vm, res = O.apply_ops(s, 0, [{"op": "move", "dev": "M1", "dx": 0, "dy": 20}])
    assert res[0]["status"] == "applied" and vm.deliverable
    assert _mid_y(s.drawing(vm.idx), "M1") == _mid_y(d0, "M1") + 20
    v, res = O.apply_ops(s, vm.idx, [{"op": "align", "devs": ["M2", "M1"], "axis": "row"}])
    assert res[0]["status"] == "applied" and v.deliverable and v.parent == vm.idx, res
    dr = s.drawing(v.idx)
    assert _mid_y(dr, "M1") == _mid_y(dr, "M2") == _mid_y(d0, "M2")
    # aligning what is aligned changes nothing: refused, no version
    n = len(s.versions)
    v, res = O.apply_ops(s, 0, [{"op": "align", "devs": ["M1", "M2"], "axis": "row"}])
    assert res[0]["status"] == "refused" and "already aligned" in res[0]["reason"] and len(s.versions) == n

    port = next(lab for lab in d0.labels if lab.kind == "port" and lab.net == "VINP")
    v, res = O.apply_ops(s, 0, [{"op": "move_label", "net": "VINP", "dx": -20, "dy": 10}])
    assert res[0]["status"] == "applied" and v.deliverable
    p2 = next(lab for lab in s.drawing(v.idx).labels if lab.kind == "port" and lab.net == "VINP")
    assert (p2.x - port.x, p2.y - port.y) == (-20, 10)

    # nudge: the first horizontal signal segment that can move; a move into another net is refused with blame
    segs = [w for w in d0.wires if not O._is_rail(w.net) and w.pts[0][1] == w.pts[-1][1]
            and abs(w.pts[0][0] - w.pts[-1][0]) >= 40]
    moved = False
    for seg in segs[:4]:
        y, xm = seg.pts[0][1], (seg.pts[0][0] + seg.pts[-1][0]) / 2
        v, res = O.apply_ops(s, 0, [{"op": "nudge_wire", "net": seg.net, "at": [xm, y], "dx": 0, "dy": 20}])
        if res[0]["status"] == "applied":
            assert v.deliverable, v.checks
            assert any(w.net == seg.net and w.pts[0][1] == w.pts[-1][1] == y + 20 for w in s.drawing(v.idx).wires)
            moved = True
            break
        assert res[0]["status"] == "failed" and {b["kind"] for b in res[0]["blame"]} & (CONN | set(GATE)), res
    assert moved

    v, res = O.apply_ops(s, 0, [{"op": "tcl", "script": "foreach d {M5 M6} { n2s_move $d 0 20 }"}])
    assert res[0]["status"] == "applied" and v.deliverable
    assert round(_centre(s, v, "M5")[1] - d0.devices["M5"].center()[1]) == 20


@needs_xschem
def test_flip_and_swap_reroute_on_the_ota(ota):
    """flip and swap try the rip-up / re-route plan first: the part is mirrored or exchanged, labels and markers
    that hang only on it move with it, the other attached wires are routed again, and the gate passes."""
    s = ota
    d0 = s.drawing(0)
    for dev in ("M6", "M1"):
        g0 = orientation_descriptor(d0.devices[dev])["gate"]
        v, res = O.apply_ops(s, 0, [{"op": "flip", "dev": dev}])
        r = res[0]
        assert r["status"] == "applied" and v.deliverable, r
        assert r["modes"][0]["mode"] == "reroute" and r["mode"] in ("reroute", "stretch")
        dd = s.drawing(v.idx).devices[dev]
        assert orientation_descriptor(dd)["gate"] != g0
        assert dd.pins["d"].x == d0.devices[dev].pins["d"].x            # mirrored about its channel axis
        if r["mode"] == "reroute":
            assert "n2s_place" in r["tcl"] and "n2s_replace_wires" in r["tcl"]
    # M1's gate port (VINP, a port on M1's gate only) follows the flip to the other side
    v, res = O.apply_ops(s, 0, [{"op": "flip", "dev": "M1"}])
    if res[0]["mode"] == "reroute":
        p0 = next(lab for lab in d0.labels if lab.kind == "port" and lab.net == "VINP")
        p1 = next(lab for lab in s.drawing(v.idx).labels if lab.kind == "port" and lab.net == "VINP")
        ax = d0.devices["M1"].pins["d"].x
        assert (p1.x, p1.y) == (2 * ax - p0.x, p0.y)
    # swap M5 and M6 (bias pair): positions exchanged, or refused with the connectivity blame
    a0, b0 = d0.devices["M5"].pins["d"], d0.devices["M6"].pins["d"]
    v, res = O.apply_ops(s, 0, [{"op": "swap", "a": "M5", "b": "M6"}])
    r = res[0]
    if r["status"] == "applied":
        dr = s.drawing(v.idx)
        assert v.deliverable and dr.devices["M5"].pins["d"].x == b0.x and dr.devices["M6"].pins["d"].x == a0.x
    else:
        assert r["status"] == "failed" and {b["kind"] for b in r["blame"]} & (CONN | set(GATE)), r


def _segs(dr):
    return sorted(tuple(sorted((tuple(a), tuple(b)))) for w in dr.wires for a, b in zip(w.pts, w.pts[1:]))


@needs_xschem
def test_reroute_keeps_the_wires_of_pins_that_stay(ota):
    """A change that leaves a pin in place keeps that pin's wires: flipping a vertical two-terminal part about its
    own axis moves no pin, so the re-route plan is a pure instance flip and no wire changes."""
    s = ota
    d0 = s.drawing(0)
    part = next(n for n, d in d0.devices.items() if len(d.pins) == 2 and len({p.x for p in d.pins.values()}) == 1)
    geo = O.EditGeometry(s.versions[0].sch)
    plan = O.plan_reroute(geo, {part: O.Xform(mirror=True, ax=geo.anchor(part)[0])})
    assert plan["dels"] == [] and plan["adds"] == [] and plan["routes"] == 0
    assert [p[0] for p in plan["places"]] == [part]
    v, res = O.apply_ops(s, 0, [{"op": "flip", "dev": part}])
    r = res[0]
    assert r["status"] == "applied" and v.deliverable and r["mode"] == "reroute", r
    assert "n2s_replace_wires {} {}" in r["tcl"] and r["reason"] == ""
    assert _segs(s.drawing(v.idx)) == _segs(d0)
    # a MOS flip moves only its gate (and bulk) pin: the drain / source wires stay as drawn
    m = s.drawing(0).devices["M6"]
    v, res = O.apply_ops(s, 0, [{"op": "flip", "dev": "M6"}])
    if res[0]["mode"] == "reroute":
        kept = {sg for sg in _segs(d0) if any(_same_pt(q, (m.pins[r].x, m.pins[r].y)) for q in sg for r in "ds")}
        assert kept <= set(_segs(s.drawing(v.idx))), kept - set(_segs(s.drawing(v.idx)))


def _same_pt(p, q):
    return abs(p[0] - q[0]) < 1e-6 and abs(p[1] - q[1]) < 1e-6


def test_route_cost_and_note():
    before = {"route": {"crossings": 1, "wire_len": 2000.0, "text_hits": 0}}
    same = {"route": {"crossings": 1, "wire_len": 2150.0, "text_hits": 0}}          # +7.5 %: within the allowance
    worse = {"route": {"crossings": 3, "wire_len": 2900.0, "text_hits": 1}}
    assert O._route_cost(before, O._route_delta(before, same)) == 0 and O._route_note(before, same) == ""
    d = O._route_delta(before, worse)
    assert d == {"crossings": 2, "text_hits": 1, "wire_len": 900.0}
    assert O._route_cost(before, d) == 3 * 2 + 2 * 1 + (900 - 200) / 100
    note = O._route_note(before, worse)
    assert "crossings 1 -> 3" in note and "wire length 2000 -> 2900 (+45%)" in note and "text 0 -> 1" in note


@needs_xschem
def test_swap_reports_worse_routes(ota):
    """A swap whose best mode adds crossings or a detour is applied with what got worse in its reason, and the
    modes it compared are listed with their route deltas."""
    s = ota
    v, res = O.apply_ops(s, 0, [{"op": "swap", "a": "M1", "b": "M2"}])
    r = res[0]
    assert r["status"] in ("applied", "failed"), r
    if r["status"] == "applied":
        assert v.deliverable
        _check_route_note(r)
        done = [m for m in r["modes"] if "route_delta" in m]
        assert done and all(set(m["route_delta"]) == {"crossings", "text_hits", "wire_len"} for m in done)
        if "routes got worse" in r["reason"]:
            assert len(done) == 2 and "the best of the" in r["reason"]   # not clean: the other mode was tried too


@needs_xschem
def test_tcl_edit_with_a_floating_or_dangling_wire_is_blamed(ota):
    """A wire end that touches nothing, or a wire that reaches no part, is a structural problem the gate does not
    see: the edit fails with the points and is undone (no version)."""
    s = ota
    n0 = len(s.versions)
    d0 = s.drawing(0)
    _, y0, x1, _ = d0.bounds()
    st = O.precheck(s.circuit, s.versions[0].sch)
    assert st["dangling"] == [] and st["floating"] == []
    v, res = O.apply_ops(s, 0, [{"op": "tcl", "script": f"n2s_addwire {x1 + 100:g} {y0:g} {x1 + 100:g} {y0 + 40:g}"}])
    r = res[0]
    assert r["status"] == "failed" and "(undone)" in r["reason"], r
    kinds = {b["kind"] for b in r["blame"]}
    assert {"floating_wire", "dangling_wire"} <= kinds
    fl = next(b for b in r["blame"] if b["kind"] == "floating_wire")
    assert fl["points"] == [[x1 + 100, y0]] or fl["points"] == [[x1 + 100, y0 + 40]]
    # a stub off the left-most signal port (wired to its device on the right), pointing away from the drawing
    port = min((lab for lab in d0.labels if lab.kind == "port" and not O._is_rail(lab.net)), key=lambda lab: lab.x)
    assert not any(lab.y == port.y and lab.x < port.x for lab in d0.labels)
    stub = f"n2s_addwire {port.x:g} {port.y:g} {port.x - 40:g} {port.y:g}"
    v, res = O.apply_ops(s, 0, [{"op": "tcl", "script": stub}])
    r = res[0]
    assert r["status"] == "failed" and [b["kind"] for b in r["blame"]] == ["dangling_wire"], r
    assert r["blame"][0]["points"] == [[port.x - 40, port.y]] and port.net in r["reason"]
    assert v.idx == 0 and len(s.versions) == n0


def test_wire_defects_on_a_synthetic_drawing():
    dr = _synthetic()
    assert O.wire_defects(dr) == {"dangling": [], "floating": []}
    dr.wires.append(DWire("w", [(100, 40), (100, 80)]))                # from the interior of net w's wire: a stub
    dr.wires.append(DWire("zz", [(500, 500), (540, 500)]))             # touching nothing at all
    got = O.wire_defects(dr)
    assert got["dangling"] == [(100, 80, "w"), (500, 500, "zz"), (540, 500, "zz")]
    assert got["floating"] == [("zz", (500, 500))]


def test_lattice_router_rules():
    """The re-route planner's A*: never enters a device box, crosses another net's wire only straight across (never
    along it, never bending on it), and joins the target piece."""
    # source pin at (0, 0); target wire x = 200, y 0..100; a foreign vertical wire at x = 100 (y -50..50) and a
    # device box 40..80 x -20..20 in between
    pins = {("p", "A", "g"): (0.0, 0.0)}
    wires = {("w", 0): ((200.0, 0.0), (200.0, 100.0)), ("w", 1): ((100.0, -50.0), (100.0, 50.0))}
    src, tgt = {("p", "A", "g")}, {("w", 0)}
    path = O._route_piece(src, tgt, src | tgt, pins, {}, wires, [(40.0, -20.0, 80.0, 20.0)])
    assert path and path[0] == (0, 0) and path[-1][0] == 20
    segs = O._path_segments(path)
    for (x1, y1), (x2, y2) in segs:
        assert x1 == x2 or y1 == y2
        for t in range(11):                            # no point strictly inside the device box
            x, y = x1 + (x2 - x1) * t / 10, y1 + (y2 - y1) * t / 10
            assert not (41.5 < x < 78.5 and -18.5 < y < 18.5), segs
    corners = [segs[0][0]] + [b for _, b in segs]
    assert not any(c[0] == 100 and -50 <= c[1] <= 50 for c in corners)   # no bend or end on the foreign wire
    assert not any(a[0] == b[0] == 100 for a, b in segs)                 # never along it
    assert any(min(a[0], b[0]) < 100 < max(a[0], b[0]) for a, b in segs)  # crosses it straight
    # a target whose four lattice neighbours are other nets' wire ends: no route (crossing at an end would connect)
    tp = ("p", "B", "d")
    stubs = {("w", 10 + k): (end, far) for k, (end, far) in enumerate(
        [((190.0, 0.0), (190.0, -40.0)), ((210.0, 0.0), (210.0, 40.0)), ((200.0, -10.0), (240.0, -10.0)),
         ((200.0, 10.0), (160.0, 10.0))])}
    assert O._route_piece(src, {tp}, src | {tp}, {**pins, tp: (200.0, 0.0)}, {}, stubs, []) is None
    # ... and the same target is reached once one approach is free
    del stubs[("w", 10)]
    assert O._route_piece(src, {tp}, src | {tp}, {**pins, tp: (200.0, 0.0)}, {}, stubs, [])[-1] == (20, 0)


@needs_xschem
def test_edit_batch_with_plan_ops_and_a_failure(ota):
    s = ota
    n0 = len(s.versions)
    ops = [{"op": "orient", "dev": "M2", "gate": "L"},
           {"op": "move", "dev": "CL", "dx": 20, "dy": 0},
           {"op": "move_label", "net": "nowhere", "dx": 10, "dy": 0},
           {"op": "tcl", "script": "error {deliberate}"},
           {"op": "move", "dev": "M2", "dx": 0, "dy": 10}]
    v, res = O.apply_ops(s, 0, ops, tag="batch")
    assert [r["status"] for r in res] == ["applied", "applied", "refused", "failed", "applied"]
    assert "deliberate" in res[3]["reason"]
    assert len(s.versions) == n0 + 2                       # one engine version for the plan op, one for the edits
    vp, ve = s.versions[n0], s.versions[n0 + 1]
    assert vp.source == "engine" and vp.tag == "batch-plan" and ve.parent == vp.idx and ve.tag == "batch-edit"
    assert v is ve and ve.deliverable and len(ve.ops) == 2
    assert orientation_descriptor(s.drawing(ve.idx).devices["M2"])["gate"] == "L"
    log = [json.loads(x) for x in (Path(s.out) / "ops.jsonl").read_text().splitlines()]
    assert log[-1]["versions"] == [vp.idx, ve.idx] and log[-1]["result_version"] == ve.idx


@needs_xschem
def test_bad_tcl_edit_is_blamed_and_never_delivered(ota):
    s = ota
    n0 = len(s.versions)
    finals = [v.idx for v in s.deliverable()]
    m1 = s.drawing(0).devices["M1"]
    g, d = m1.pins["g"], m1.pins["d"]
    # an L-shaped wire from M1's gate (VINP) to its drain (X): a short
    script = f"n2s_addwire {g.x:g} {g.y:g} {d.x:g} {g.y:g}\nn2s_addwire {d.x:g} {g.y:g} {d.x:g} {d.y:g}"
    v, res = O.apply_ops(s, 0, [{"op": "tcl", "script": script}])
    r = res[0]
    assert r["status"] == "failed" and "connectivity" in r["reason"] and "(undone)" in r["reason"]
    merged = [b for b in r["blame"] if b["kind"] == "merged_net"]
    assert merged and {"VINP", "X"} <= set(merged[0]["src_nets"])
    assert any(t.startswith("M1.") for t in merged[0]["blame"])           # terminals to look at
    assert Path(r["sch"]).exists() and v.idx == 0 and len(s.versions) == n0
    assert [v.idx for v in s.deliverable()] == finals                      # nothing new can be delivered
    # deleting a device is blamed too; forbidden commands and Tcl errors fail without a version
    v, res = O.apply_ops(s, 0, [{"op": "tcl", "script": "xschem select instance M3\nxschem delete"},
                                {"op": "tcl", "script": "xschem saveas /tmp/elsewhere.sch"},
                                {"op": "tcl", "script": "exec ls"},
                                {"op": "tcl", "script": "n2s_move M99 10 0"}])
    assert [r["status"] for r in res] == ["failed"] * 4
    assert any(b["kind"] == "missing_device" for b in res[0]["blame"])
    assert "not available" in res[1]["reason"] and "exec" in res[2]["reason"] and "no instance M99" in res[3]["reason"]
    assert v.idx == 0 and len(s.versions) == n0
    v, res = O.apply_ops(s, 0, [{"op": "tcl", "script": "puts [n2s_anchor M1]"}])
    assert res[0]["status"] == "refused" and "changes nothing" in res[0]["reason"] and len(s.versions) == n0


@needs_xschem
@pytest.mark.parametrize("pid", DEV_PAIRS)
def test_edit_ops_on_dev_pairs(pid, tmp_path):
    """Every edit op on a real dev pair: a deliverable version, or a failure blamed on connectivity / a structural
    drawing error (undone, no version)."""
    from n2s.studio.session import Session
    s = Session(_dev_deck(pid), tmp_path / pid, pid, render=False)
    v0 = s.from_plan({}, "rules")
    assert v0.deliverable, v0.checks
    dr = s.drawing(0)
    trans = [d.name for d in s.circuit.devices if d.kind in ("nmos", "pmos", "npn", "pnp")]
    cen = {n: d.center() for n, d in dr.devices.items()}
    pairs = [(a, b) for i, a in enumerate(trans) for b in trans[i + 1:]
             if dr.devices[a].kind == dr.devices[b].kind and abs(cen[a][1] - cen[b][1]) < 1]
    seg = next(w for w in dr.wires if not O._is_rail(w.net) and w.pts[0][1] == w.pts[-1][1]
               and abs(w.pts[0][0] - w.pts[-1][0]) >= 40)
    port = next(lab for lab in dr.labels if lab.kind == "port" and lab.x > dr.bounds()[0] + 1)
    a, b = pairs[0]
    cases = [("move", 0, {"op": "move", "dev": trans[0], "dx": 20, "dy": 0}),
             ("move", 0, {"op": "move", "dev": a, "dx": 0, "dy": -20}),
             ("flip", 0, {"op": "flip", "dev": trans[1]}),
             ("swap", 0, {"op": "swap", "a": a, "b": b}),
             ("align", "moved", {"op": "align", "devs": [b, a], "axis": "row"}),
             ("nudge_wire", 0, {"op": "nudge_wire", "net": seg.net, "at": [(seg.pts[0][0] + seg.pts[-1][0]) / 2,
                                                                             seg.pts[0][1]], "dx": 0, "dy": 10}),
             ("move_label", 0, {"op": "move_label", "net": port.net, "dx": 0, "dy": 10}),
             ("tcl", 0, {"op": "tcl", "script": f"n2s_move {T.tcl_quote(trans[0])} 0 -10"})]
    ok, base_of = set(), {0: 0}
    for kind, base, op in cases:
        base = base_of.get(base, 0)
        n = len(s.versions)
        v, res = O.apply_ops(s, base, [op])
        r = res[0]
        if r["status"] == "applied":
            assert v.idx == n and v.deliverable and v.parent == base, (op, v.checks)
            ok.add(kind)
            if kind == "move" and op["dev"] == a:
                base_of["moved"] = v.idx
            if kind == "flip":
                g0 = orientation_descriptor(dr.devices[op["dev"]])["gate"]
                assert orientation_descriptor(s.drawing(v.idx).devices[op["dev"]])["gate"] != g0
            if kind == "align":
                d2 = s.drawing(v.idx)
                assert _mid_y(d2, a) == _mid_y(d2, b)
        else:
            assert r["status"] == "failed", (op, r)
            assert {x["kind"] for x in r["blame"]} & (CONN | set(GATE) | set(O.EDIT_PROBLEMS)), r
            assert v.idx == base and len(s.versions) == n
        _check_route_note(r)
    assert {"move", "flip", "swap", "nudge_wire", "move_label", "tcl"} <= ok, ok
    if "moved" in base_of:
        assert "align" in ok


def _check_route_note(r):
    """An applied device-moving edit whose routes got worse says so (crossings, detour, wires through text)."""
    if r["status"] != "applied" or "modes" not in r:
        return
    m = next(x for x in r["modes"] if x["mode"] == r["mode"] and "route_delta" in x)
    d = m["route_delta"]
    if d.get("crossings", 0) > 0:
        assert "routes got worse" in r["reason"] and "crossings" in r["reason"], r
    if d.get("text_hits", 0) > 0:
        assert "wires through device text" in r["reason"], r


HIER_PAIRS = ("ag-1131", "amsnet-751")      # drawn sub-cells: lower-case ports (ag-1131), upper-case (amsnet-751)


@needs_xschem
@pytest.mark.parametrize("pid", HIER_PAIRS)
def test_edit_ops_on_hierarchical_dev_pairs(pid, tmp_path):
    """Edit ops on designs whose sub-circuits are drawn as cells (subcircuit symbols): deliverable versions, or -
    when the base's own saved drawing cannot be staged again (a defect outside the edit) - an infrastructure
    failure that blames no edit, runs nothing and makes no version."""
    from n2s.studio.session import Session
    s = Session(_dev_deck(pid), tmp_path / pid, pid, render=False)
    v0 = s.from_plan({}, "rules")
    assert v0.deliverable and v0.metrics.get("cells"), v0.checks
    blk = next(d.name for d in s.circuit.devices if d.kind == "subckt")
    ops = [{"op": "move", "dev": blk, "dx": 0, "dy": 20}, {"op": "flip", "dev": blk},
           {"op": "move", "dev": "no_such_part", "dx": 10, "dy": 0}]
    infra = O.restage_error(s, v0.sch)
    n = len(s.versions)
    v, res = O.apply_ops(s, 0, ops)
    assert res[2]["status"] == "refused" and "unknown device" in res[2]["reason"]
    if infra:
        assert v.idx == 0 and len(s.versions) == n
        for r in res[:2]:
            assert r["status"] == "failed" and r["infrastructure"] and "not the edit's fault" in r["reason"], r
            assert [b["kind"] for b in r["blame"]] == ["restage_error"] and r["blame"][0]["edit_blamed"] is False
        pytest.xfail(f"{pid}: its saved drawing does not re-stage ({infra}); needs the shared fix in "
                     "n2s.io.xschem_hier._subcircuit_symbol (case-insensitive port / pin roles)")
    assert len(s.versions) == n + 1 and v.idx == n and v.parent == 0 and v.deliverable, (res, v.checks)
    for r in res[:2]:
        assert r["status"] == "applied" or {b["kind"] for b in r["blame"]} & (CONN | set(GATE)), r
        _check_route_note(r)
    assert any(r["status"] == "applied" for r in res[:2])
