"""Engine readability step s8 (round 7, refine-logs/round7/READABILITY.md; spec READABILITY_SPEC.md C7, C8): the
two-terminal axis policy when the plan is silent, and the router's tree start.

  * n2s.axispolicy: levels through R / L chains (harmonic interpolation), a diode whose cathode sits on a supply-like
    port drawn cathode up and no level edge, the bridge rule after placement and the re-solve; only for circuits of
    at least min_devices devices, only for parts the plan does not name, never for pinned plans; plan key
    axis_policy;
  * n2s.route.tree_start: a net's tree grows from the terminal at one end of its longer extent (plan key route_tree).

No model calls; the engine only. Inline circuits are our own; dev pairs only."""
from __future__ import annotations

import copy
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s import axispolicy as AP  # noqa: E402
from n2s.engine7 import realize_plan  # noqa: E402
from n2s.place import analyze_devices, place  # noqa: E402
from n2s.recognize import recognize  # noqa: E402

_spec = importlib.util.spec_from_file_location("_s5_tests_s8", Path(__file__).resolve().parent / "test_readability_s5.py")
S5 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S5)
_circuit, _dev_pair = S5._circuit, S5._dev_pair

# a regulator core (our own): VIN feeds the pass device and the bias branch from above; a zener from n_z up to VIN
# (reverse-biased); R1 / R2 a divider through an unlevelled net; RB a series base resistor between two columns
REG = """* regulator fixture (n2s readability test circuit)
.subckt reg VIN VOUT VSS
Q1 VIN NB VOUT npn
Q2 NB NF NE npn
Q3 NC NC VIN pnp
Q4 NB NC VIN pnp
RE NE VSS 1k
R1 VOUT NF 10k
R2 NF VSS 10k
RZ VIN NZ 10k
DZ NZ VIN zener
RB NZ NQ 1k
Q5 NC NQ NE2 npn
RE2 NE2 VSS 1k
C1 NB NF 1p
.ends reg
.end
"""

# a small circuit (fewer than 11 devices): the policy never applies
SMALL = """* small fixture (n2s readability test circuit)
.subckt sm IN OUT VDD VSS
R1 VDD OUT 10k
M1 OUT IN NS VSS nmos
R2 NS VSS 1k
C1 IN OUT 1p
.ends sm
.end
"""


ON = {"axis_policy": {}}      # the policy with its default settings, whatever AP.DEFAULT_ON says


def _reg():
    return _circuit(REG, "reg")


# ============================================================================================ params
def _on(monkeypatch):
    """The policy as the default for plans without the key (the spec's default; AP.DEFAULT_ON may be off)."""
    monkeypatch.setattr(AP, "DEFAULT_ON", True)


def test_params_modes(monkeypatch):
    monkeypatch.setattr(AP, "DEFAULT_ON", False)
    assert AP.params(None) == (None, "off") and AP.params({}) == (None, "off")
    assert AP.params({"axis_policy": {}}) == (AP.DEFAULT, "explicit")
    _on(monkeypatch)
    assert AP.params(None) == (AP.DEFAULT, "default")
    assert AP.params({}) == (AP.DEFAULT, "default")
    assert AP.params({"axis_policy": "none"}) == (None, "none")
    assert AP.params({"axis_policy": "NONE"}) == (None, "none")
    assert AP.params({"pin": True}) == (None, "pinned")
    pol, mode = AP.params({"axis_policy": {"min_devices": 4, "bridge": False}})
    assert mode == "explicit" and pol == {"min_devices": 4, "levels": True, "bridge": False}
    # malformed values count as absent / default per setting
    assert AP.params({"axis_policy": 3})[1] == "default"
    pol, _ = AP.params({"axis_policy": {"min_devices": True, "levels": "yes"}})
    assert pol == AP.DEFAULT


def test_silent_parts_skip_named_parts():
    c = _reg()
    parts = AP.silent_parts(c, {})
    assert {"R1", "R2", "RZ", "DZ", "RB", "RE", "RE2", "C1"} == set(parts)
    named = AP.silent_parts(c, {"axis": {"R1": "V"}, "first": {"RB": "p"}, "orient": {"DZ": {"flip_v": True}}})
    assert not {"R1", "RB", "DZ"} & set(named)


def test_small_circuit_never_applies():
    c = _circuit(SMALL, "sm")
    assert len(c.devices) < AP.DEFAULT_MIN_DEVICES
    assert AP.context(c, ON) is None
    assert AP.context(c, {"axis_policy": {"min_devices": 2}}) is not None


# ============================================================================================ levels
def test_interpolated_levels_fill_rl_chains_only():
    c = _circuit("""* divider (n2s readability test circuit)
.subckt dv A B VDD VSS
M1 A G VSS VSS nmos
R1 VDD X 1k
R2 X Y 1k
R3 Y VSS 1k
C1 Z VSS 1p
R4 A Z 1k
.ends dv
.end
""", "dv")
    lvl = {"VDD": 0, "A": 0, "VSS": 1}
    il = AP.interpolated_levels(c, lvl)
    # X, Y between VDD (0) and VSS (deepest + 1 = 2... the deepest finite level is 0 here, so ground sits at 1)
    assert il["X"] < il["Y"]
    assert 0 < il["X"] < 1 and 0 < il["Y"] < 1
    # Z hangs off A through R4 only (C1 is no DC path): it takes A's level
    assert abs(il["Z"] - 0) < 1e-9
    assert "G" not in il


def test_supply_like_diode_cathode_up_and_no_level_edge():
    c = _reg()
    ctx = AP.context(c, ON)
    assert ctx is not None and ctx["supply_like"] == ["VIN"]
    base, lvl0 = analyze_devices(c)
    assert (base["DZ"].upper, base["DZ"].lower) == ("NZ", "VIN")        # round 2: anode up, VIN pushed down
    assert lvl0["VIN"] > lvl0["NZ"]
    infos, lvl = analyze_devices(c, None, ctx)
    assert (infos["DZ"].upper, infos["DZ"].lower) == ("VIN", "NZ")      # cathode up on the supply-like port
    assert infos["DZ"].level_edge is False
    assert lvl["VIN"] == 0
    # RZ hangs from VIN: vertical, VIN on top (a supply-like port is on top like a supply)
    assert infos["RZ"].vertical and infos["RZ"].upper == "VIN"
    # R1 / R2: NF is levelled through the R chain between VOUT and VSS, so both stand vertically
    assert infos["R1"].vertical and infos["R1"].upper == "VOUT"


def test_analyze_devices_without_context_is_unchanged():
    c = _reg()
    a, la = analyze_devices(c)
    b, lb = analyze_devices(c, None, None)
    assert la == lb
    assert {k: (v.upper, v.lower, v.vertical) for k, v in a.items()} == \
        {k: (v.upper, v.lower, v.vertical) for k, v in b.items()}


# ============================================================================================ bridge + re-solve
def test_place_records_decisions_and_resolves():
    c = _reg()
    st = recognize(c)
    pl = place(c, st, plan=ON, time_limit=2.0, seed=0, workers=1)
    rec = pl.axis_policy
    assert rec["mode"] == "explicit" and rec["applied"] and rec["levels"] and rec["bridge"]
    assert rec["supply_like"] == ["VIN"]
    assert set(rec["decisions"]) <= {"R1", "RZ", "DZ", "RB", "C1"}       # non-rail silent parts only
    assert rec["decisions"] and rec["resolved"] != rec["kept_first"]
    assert rec["kept_first"] == (rec["grid"][1] > rec["grid"][0])
    for d, v in rec["decisions"].items():
        assert v == "H" or v.startswith("V:")
        inf = pl.info[d]
        if not rec["resolved"]:
            continue
        if v == "H":
            assert not inf.vertical
        else:
            assert inf.vertical and inf.upper == v[2:]


def test_policy_off_equals_round2_placement():
    c = _reg()
    st = recognize(c)
    off = place(c, st, plan={"axis_policy": "none"}, time_limit=2.0, seed=0, workers=1)
    assert off.axis_policy["applied"] is False and off.axis_policy["mode"] == "none"
    # the same as a placement of a circuit below the size threshold: analyze_devices without context
    small = place(c, st, plan={"axis_policy": {"min_devices": 999}}, time_limit=2.0, seed=0, workers=1)
    assert (off.row, off.col) == (small.row, small.col)


def test_named_parts_keep_the_plan():
    c = _reg()
    st = recognize(c)
    plan = {"axis": {"RB": "H", "R1": "V"}, "first": {"R1": "n"}, **ON}
    pl = place(c, st, plan=plan, time_limit=2.0, seed=0, workers=1)
    assert "RB" not in pl.axis_policy["decisions"] and "R1" not in pl.axis_policy["decisions"]
    assert not pl.info["RB"].vertical
    assert pl.info["R1"].vertical and pl.info["R1"].upper == "NF"


def test_engine_exact_and_records_policy():
    c = _reg()
    r = realize_plan(c, ON, time_limit=2.0, seed=0)
    assert r.exact
    ap = r.info["axis_policy"]
    assert ap["applied"] and ap["mode"] == "explicit"
    r0 = realize_plan(c, {"axis_policy": "none"}, time_limit=2.0, seed=0)
    assert r0.exact and r0.info["axis_policy"]["applied"] is False


def test_pinned_plan_untouched():
    c = _reg()
    assert AP.context(c, {"pin": True, "rows": {}, "cols": {}}) is None


def test_dev_pair_i2n_1347_vin_on_top():
    """The spec's visual check 1: with the rules plan, R13 / R17 / R9 hang from VIN (VIN on top) and the zener D2 no
    longer pushes VIN below the nets it feeds."""
    c, _ref = _dev_pair("i2n-1347")
    ctx = AP.context(c, ON)
    assert ctx is not None and "VIN" in ctx["supply_like"]
    infos, lvl = analyze_devices(c, None, ctx)
    for d in ("R13", "R17", "R9"):
        assert infos[d].vertical and infos[d].upper == "VIN", d
    assert infos["D2"].upper == "VIN" and infos["D2"].level_edge is False
    assert lvl["VIN"] == 0


# ============================================================================================ plan exposure (C7)
def _session(c):
    import types
    return types.SimpleNamespace(circuit=c)


def test_tool_schema_and_problems_axis_policy():
    from n2s.studio import tools as T
    assert "axis_policy" in T.MODEL_PLAN_KEYS and "axis_policy" in T.PLAN_KEYS
    assert T.MODEL_PLAN_SCHEMA["properties"]["axis_policy"] is AP.SCHEMA
    draw = [t for t in T.TOOL_DOCS if t[0] == "draw_plan"][0]
    assert "axis_policy" in draw[1] and len(draw[1]) <= 900


def test_sanitize_axis_policy():
    assert AP.sanitize("None") == ("none", [])
    assert AP.sanitize("auto")[0] is None
    keep, probs = AP.sanitize({"min_devices": 8, "levels": False, "bridge": "yes", "x": 1})
    assert keep == {"min_devices": 8, "levels": False}
    assert len(probs) == 2
    keep, probs = AP.sanitize({"min_devices": -1})
    assert keep is None and probs              # review fix F4: an object with no valid entry is dropped whole


def test_ops_axis_policy_round_trip_and_readback():
    from n2s.studio import ops as O
    c = _reg()
    p, res = O.apply_plan_ops({}, [{"op": "axis_policy", "min_devices": 5, "bridge": False}], c)
    assert res[0]["status"] == "applied" and res[0]["decisions"] == ["axis_policy"]
    assert p["axis_policy"] == {"min_devices": 5, "levels": True, "bridge": False}
    assert [d for d in O.plan_decisions(p) if d["type"] == "axis_policy"] == \
        [{"type": "axis_policy", "value": p["axis_policy"], "id": "axis_policy"}]
    p2, res2 = O.apply_plan_ops({}, [{"op": "axis_policy", "mode": "none"}], c)
    assert res2[0]["status"] == "applied" and p2["axis_policy"] == "none"
    for bad in ({"op": "axis_policy", "mode": "none", "levels": True}, {"op": "axis_policy", "mode": "auto"},
                {"op": "axis_policy", "min_devices": -2}, {"op": "axis_policy", "bridge": "yes"}):
        assert O.apply_plan_ops({}, [bad], c)[1][0]["status"] == "refused", bad
    # pinned plans: refused (the drawn arrangement is kept)
    assert O.apply_plan_ops({"pin": True}, [{"op": "axis_policy", "mode": "none"}], c)[1][0]["status"] == "refused"
    r = realize_plan(c, p, time_limit=2.0, seed=0)
    rec = r.info["axis_policy"]
    assert rec["mode"] == "explicit" and rec["min_devices"] == 5 and rec["bridge"] is False
    adh = {a["id"]: a for a in O.adherence(p, r.drawing, axis=rec)}
    assert adh["axis_policy"]["honoured"], adh["axis_policy"]
    adh_off = {a["id"]: a for a in O.adherence(p2, r.drawing, axis=rec)}
    assert not adh_off["axis_policy"]["honoured"]
    assert not {a["id"]: a for a in O.adherence(p, r.drawing)}["axis_policy"]["honoured"]     # no record
    r0 = realize_plan(c, p2, time_limit=2.0, seed=0)
    assert {a["id"]: a for a in O.adherence(p2, r0.drawing, axis=r0.info["axis_policy"])}["axis_policy"]["honoured"]


def test_sanitize_plan_axis_policy():
    from n2s.studio.draft import sanitize_plan
    c = _reg()
    p, dropped = sanitize_plan(_session(c), {"axis_policy": {"min_devices": 4.0, "levels": 1}})
    assert p["axis_policy"] == {"min_devices": 4} and "axis_policy" in dropped
    p, dropped = sanitize_plan(_session(c), {"axis_policy": "auto"})
    assert "axis_policy" not in p and "axis_policy" in dropped
    p, dropped = sanitize_plan(_session(c), {"axis_policy": "NONE"})
    assert p["axis_policy"] == "none" and not dropped


def test_roots_fed_through_rl_are_relevelled():
    """A net with no channel edge into it sits at level 0 (the supply's level) in the round-2 levels; fed through a
    resistor from a lower net it is re-levelled between that net and its own channel successors (lens P3)."""
    c = _circuit("""* PNP emitter fed through a divider (n2s readability test circuit)
.subckt rt VDD VSS G OUT
M1 OUT G VDD VDD pmos
R2 OUT Y 1k
R1 Y E 1k
Q1 VSS VSS E pnp
M2 A G VDD VDD pmos
M3 A A VSS VSS nmos
M4 B A VSS VSS nmos
M5 B G VDD VDD pmos
M6 C B VSS VSS nmos
M7 C G VDD VDD pmos
.ends rt
.end
""", "rt")
    assert AP.context(c, ON) is None                                   # 10 devices: below the default size
    ctx = AP.context(c, {"axis_policy": {"min_devices": 2}})
    assert ctx is not None
    base, _ = analyze_devices(c)
    infos, _ = analyze_devices(c, None, ctx)
    assert not base["R1"].vertical and not base["R2"].vertical        # round 2: Y unlevelled, E at level 0
    assert infos["R2"].vertical and infos["R2"].upper == "OUT"
    assert infos["R1"].vertical and infos["R1"].upper == "Y"          # E below Y: fed from above through R1


def test_dev_pair_ag_1758_divider_polarity():
    """ag-1758 (dev): R2 (Vout - Y) and R1 (Y - n2, a PNP emitter) stand vertically with Vout / Y on top, as the
    official drawing has them (the round-2 rule drew both horizontally)."""
    c, _ref = _dev_pair("ag-1758")
    infos, _ = analyze_devices(c, None, AP.context(c, ON))
    assert (infos["R2"].vertical, infos["R2"].upper) == (True, "Vout")
    assert (infos["R1"].vertical, infos["R1"].upper) == (True, "Y")


def test_default_key_absent_follows_default_on(monkeypatch):
    """Without the key the policy runs only when AP.DEFAULT_ON is set; with it off, a plan without the key draws
    exactly as with "none" (the round-2 rule)."""
    c = _reg()
    st = recognize(c)
    monkeypatch.setattr(AP, "DEFAULT_ON", False)
    assert AP.context(c, {}) is None
    off = place(c, st, plan={}, time_limit=2.0, seed=0, workers=1)
    none = place(c, st, plan={"axis_policy": "none"}, time_limit=2.0, seed=0, workers=1)
    assert off.axis_policy["mode"] == "off" and not off.axis_policy["applied"]
    assert (off.row, off.col, off.flipH) == (none.row, none.col, none.flipH)
    monkeypatch.setattr(AP, "DEFAULT_ON", True)
    on = place(c, st, plan={}, time_limit=2.0, seed=0, workers=1)
    assert on.axis_policy["mode"] == "default" and on.axis_policy["applied"]


# ============================================================================================ C8: router tree
def _terms(cells):
    from n2s.route import Terminal
    return [Terminal("n", c, e, ("pin", f"d{i}", "p")) for i, (c, e) in enumerate(cells)]


def test_tree_start_modes():
    from n2s import route as R
    assert R.DEFAULT_TREE == "centroid" and set(R.TREE_MODES) == {"centroid", "extreme", "cheapest"}
    wide = _terms([((10, 5), "U"), ((0, 5), "U"), ((5, 9), "D"), ((20, 5), "U")])
    assert R.tree_start(wide, "extreme").cell == (0, 5)               # wider than tall: the leftmost
    tall = _terms([((3, 10), "L"), ((3, 0), "L"), ((5, 20), "R")])
    assert R.tree_start(tall, "extreme").cell == (3, 0)               # taller than wide: the topmost
    assert R.tree_start(wide, "centroid").cell == R.tree_start(wide, "cheapest").cell == (10, 5)
    assert R.tree_mode({}) == "centroid" and R.tree_mode({"route_tree": "Cheapest"}) == "cheapest"
    assert R.tree_mode({"route_tree": "trunk"}) == "centroid"


def test_route_tree_modes_route_every_net():
    """Every mode connects every terminal of a small open-field net (no obstacles) into one tree."""
    from n2s import route as R
    cells = [((2, 2), "D"), ((12, 2), "D"), ((7, 12), "U"), ((20, 8), "L")]
    for mode in R.TREE_MODES:
        res = R.route_all({"n": _terms(cells)}, set(), (0, 0, 30, 20), tree=mode)
        assert not res.failed, mode
        nodes = {c for e in res.net_edges["n"] for c in e}
        assert all(c in nodes for c, _ in cells), mode


def test_engine_route_tree_key_exact_and_recorded():
    c = _reg()
    for mode in ("centroid", "extreme", "cheapest"):
        r = realize_plan(c, {"route_tree": mode}, time_limit=2.0, seed=0)
        assert r.exact and r.info["route_tree"] == {"mode": mode}, mode
    r0 = realize_plan(c, {}, time_limit=2.0, seed=0)
    rc = realize_plan(c, {"route_tree": "centroid"}, time_limit=2.0, seed=0)
    assert r0.info["route_tree"] == {"mode": "centroid"}
    assert r0.drawing.to_json() == rc.drawing.to_json()               # the default is the round-2 tree


def test_route_tree_plan_exposure():
    from n2s.studio import ops as O
    from n2s.studio import tools as T
    from n2s.studio.draft import sanitize_plan
    assert "route_tree" in T.MODEL_PLAN_KEYS
    draw = [t for t in T.TOOL_DOCS if t[0] == "draw_plan"][0]
    assert "route_tree" in draw[1] and len(draw[1]) <= 900
    c = _reg()
    assert T.plan_problems(_session(c), {"route_tree": "trunk"})
    assert not T.plan_problems(_session(c), {"route_tree": "extreme"})
    p, dropped = sanitize_plan(_session(c), {"route_tree": "EXTREME"})
    assert p["route_tree"] == "extreme" and not dropped
    p, dropped = sanitize_plan(_session(c), {"route_tree": 3})
    assert "route_tree" not in p and "route_tree" in dropped
    p, res = O.apply_plan_ops({}, [{"op": "route_tree", "mode": "cheapest"}], c)
    assert res[0]["status"] == "applied" and p["route_tree"] == "cheapest" and res[0]["decisions"] == ["route_tree"]
    assert O.apply_plan_ops({}, [{"op": "route_tree", "mode": "trunk"}], c)[1][0]["status"] == "refused"
    r = realize_plan(c, p, time_limit=2.0, seed=0)
    adh = {a["id"]: a for a in O.adherence(p, r.drawing, tree=r.info["route_tree"])}
    assert adh["route_tree"]["honoured"]
    assert not {a["id"]: a for a in O.adherence(p, r.drawing)}["route_tree"]["honoured"]
