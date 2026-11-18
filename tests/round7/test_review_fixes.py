"""Review fixes of the readability branch (refine-logs/round7/READABILITY.md, "Review fixes"): one regression test per
confirmed finding. No model calls; the engine and the plan tools only."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.drawing import DDevice, DLabel, DPin, DWire, Drawing  # noqa: E402

BENCH = ROOT / "data/external/r7_bench"


def _dev(name, pins, box):
    return DDevice(name=name, kind="res", x=box[0], y=box[1], pins={r: DPin(r, x, y, n) for r, (x, y, n) in pins.items()},
                   bbox=box)


# ---------------------------------------------------------------------------- F1: baselines keep round-2 completion
def test_legacy_port_completion_is_the_round2_one():
    """ensure_ports(legacy=True) (the external baselines' completion): name-joined pins 8 grid steps left of the
    bounds taken before the stubs, from the top of the drawing, in the order met, and placed when met (a later stub
    sees them); the engine's default (no legacy) still uses the step-s4 column."""
    from n2s.engine7 import COLUMN_GAP, ensure_ports

    def drawing():
        d = Drawing(name="t")
        d.devices["R1"] = _dev("R1", {"p": (100, 100, "A"), "n": (100, 160, "B")}, (90.0, 100.0, 110.0, 160.0))
        d.wires.append(DWire("A", [(100, 100), (100, 60)]))
        d.labels.append(DLabel("A", 100, 60, "net", "A"))
        return d
    d = drawing()
    ensure_ports(d, ["VSS", "A", "VDD"], legacy=True)
    pins = [(lab.net, lab.x, lab.y) for lab in d.labels if lab.kind == "port"]
    assert pins == [("VSS", 90.0 - 80, 60.0), ("A", 90.0 - 80, 90.0), ("VDD", 90.0 - 80, 120.0)]
    d2 = drawing()
    ensure_ports(d2, ["VSS", "A", "VDD"])
    assert {lab.x for lab in d2.labels if lab.kind == "port"} == {90.0 - COLUMN_GAP * 10}


# drawings of the two label-grid baselines at commit 7a431180 (before the readability branch): sha256[:16] of to_json
BASELINE_SHAS = {"ag-1047/ac": "7c48090faf1bf3b0", "ag-1047/vb": "b47c9a3e615d1eb9",
                 "ag-2455/vb": "b978b60a03b2c885", "i2n-1347/ac": "cc8f8400529c148b", "ar-1713/vb": "7f512f6e8cfd2aab"}


@pytest.mark.skipif(not BENCH.exists(), reason="benchmark not available")
def test_label_grid_baselines_draw_as_before_the_branch():
    """vb_planner / ac_shelf drawings are byte-identical to the ones of commit 7a431180 (the review measured 172 of
    180 dev_confirm90 baseline drawings moved by step s4's port column before the fix, 0 after)."""
    from n2s.baselines import ac_shelf, vb_planner
    from n2s.bench7 import load_design
    for key, sha in BASELINE_SHAS.items():
        pid, arm = key.split("/")
        c = load_design((BENCH / pid / "input.sp").read_text(), pid, flatten=False)
        dr = (ac_shelf if arm == "ac" else vb_planner).draw(c)
        assert hashlib.sha256(dr.to_json().encode()).hexdigest()[:16] == sha, key


# ---------------------------------------------------------------------------- F2: rails contradict other decisions
def _session(pid="i2n-1347"):
    import tempfile

    from n2s.studio.session import Session
    return Session((BENCH / pid / "input.sp").read_text(), tempfile.mkdtemp(), pid, render=False)


@pytest.mark.skipif(not BENCH.exists(), reason="benchmark not available")
def test_rail_op_removes_the_net_from_wire_label_and_port_side():
    """The `rail` op makes VIN a rail and removes it from wire_nets / label_nets / port_side with a note (the label_net,
    wire_net and port_side ops already refuse a plan rail); before the fix the plan kept both and the engine dropped
    the wire decision silently."""
    from n2s.bench7 import load_design
    from n2s.studio.ops import apply_plan_ops
    c = load_design((BENCH / "i2n-1347" / "input.sp").read_text(), "i2n-1347", flatten=False)
    rail = [{"op": "rail", "net": "VIN", "role": "supply"}]
    p, res = apply_plan_ops({"wire_nets": ["VIN", "VOUT"]}, rail, c)
    assert p == {"wire_nets": ["VOUT"], "rails": {"supply": ["VIN"], "ground": []}}
    assert res[0]["status"] == "applied" and "VIN removed from wire_nets" in res[0]["reason"]
    p, res = apply_plan_ops({"label_nets": ["VIN"], "port_side": {"VIN": "L"}}, rail, c)
    assert p["label_nets"] == [] and p["port_side"] == {} and p["rails"]["supply"] == ["VIN"]
    assert "label_nets, port_side" in res[0]["reason"]
    # a wire decision of the same call is superseded by the rail, not blamed on the engine
    p, res = apply_plan_ops({}, [{"op": "wire_net", "net": "VIN"}] + rail, c)
    assert "wire_nets" not in p and res[0].get("superseded")


@pytest.mark.skipif(not BENCH.exists(), reason="benchmark not available")
def test_plan_problems_and_sanitize_reject_a_rail_listed_elsewhere():
    from n2s.studio.draft import sanitize_plan
    from n2s.studio.tools import plan_problems
    s = _session()
    for key, val in (("wire_nets", ["VIN"]), ("label_nets", ["VIN"]), ("port_side", {"VIN": "L"})):
        plan = {"rails": {"supply": ["VIN"], "ground": []}, key: val}
        errs = plan_problems(s, plan)
        assert any(e.startswith("plan.rails.supply: 'VIN' is also in plan." + key) for e in errs), errs
        clean, dropped = sanitize_plan(s, plan)
        assert clean["rails"] == {"supply": ["VIN"], "ground": []} and "VIN" not in (clean.get(key) or [])
        assert dropped[key][0]["item"] == "VIN" and "rail of the plan" in dropped[key][0]["why"]
        assert plan_problems(s, clean) == []


# ---------------------------------------------------------------------------- F3: no pull on a pinned drawing
def test_port_policy_pull_on_a_pinned_drawing_is_not_honoured():
    """pin_place has no placer to pull: a port_policy with pull > 0 on a drawing pinned placement drew is reported not
    honoured ('pinned: no placement pull'); the same plan relaxed to the soft placer (pinned False) is honoured."""
    from n2s.studio.ops import adherence, decision_id
    d = Drawing(name="t")
    d.devices["R1"] = _dev("R1", {"p": (100, 100, "A"), "n": (100, 160, "B")}, (90.0, 100.0, 110.0, 160.0))
    plan = {"port_policy": {"pull": 20, "free": 0}}
    rec = {"mode": "explicit", "tail": 3.0, "pull": 20, "free": 0, "unmet": []}

    def entry(pinned):
        adh = adherence(plan, d, {"cut": False, "n": 1, "pinned": pinned}, None, rec)
        return next(a for a in adh if a["decision"]["type"] == "port_policy")
    e = entry(True)
    assert not e["honoured"] and e["detail"].startswith("pinned: no placement pull")
    assert entry(False)["honoured"]
    plan0 = {"port_policy": {"pull": 0, "free": 0}}
    adh = adherence(plan0, d, {"pinned": True}, None, dict(rec, pull=0))
    assert next(a for a in adh if a["decision"]["type"] == "port_policy")["honoured"]
    assert decision_id({"type": "port_policy", "value": plan["port_policy"]})


# ---------------------------------------------------------------------------- F4: malformed policy objects
def test_malformed_policy_objects_count_as_absent():
    from n2s import axispolicy as AP
    from n2s import labelpolicy as LP
    from n2s import portpolicy as PP
    # the engine's params: an object with an unknown or invalid entry is a malformed value (as absent)
    assert AP.params({"axis_policy": {"levls": True}}) == AP.params({})
    assert AP.params({"axis_policy": {"min_devices": "x"}}) == AP.params({})
    assert AP.params({"axis_policy": {}})[1] == "explicit"                    # an empty object: on, defaults
    assert AP.params({"axis_policy": {"min_devices": 5}}) == ({"min_devices": 5, "levels": True, "bridge": True},
                                                               "explicit")
    assert LP.params({"label_nets": [], "label_policy": {"rate": 5}}) == (None, "plan_labels")
    assert LP.params({"label_policy": {"rate": 0.5, "bogus": 1}}) == (LP.DEFAULT, "default")
    assert LP.params({"label_nets": [], "label_policy": {}}) == (LP.DEFAULT, "explicit")
    # sanitize: an object none of whose entries survives is dropped whole (it would turn the policy on)
    assert AP.sanitize({"min_devices": "x"})[0] is None and AP.sanitize({})[0] == {}
    assert AP.sanitize({"min_devices": 5, "levls": 1}) == ({"min_devices": 5}, ["axis_policy.levls: unknown entry"])
    assert PP.sanitize({"pull": -1})[0] is None and PP.sanitize({})[0] == {}


@pytest.mark.skipif(not BENCH.exists(), reason="benchmark not available")
def test_sanitize_drops_an_emptied_policy_object():
    from n2s.studio.draft import sanitize_plan
    s = _session()
    clean, dropped = sanitize_plan(s, {"axis_policy": {"min_devices": "x"}})
    assert "axis_policy" not in clean and dropped["axis_policy"]
    clean, dropped = sanitize_plan(s, {"label_nets": [], "label_policy": {"rate": 5}})
    assert clean == {"label_nets": []} and dropped["label_policy"]
    clean, _ = sanitize_plan(s, {"label_nets": [], "label_policy": {}})
    assert clean["label_policy"] == {}                                          # given empty: kept (defaults)


# ---------------------------------------------------------------------------- F5: the engine's own label rates
def test_label_policy_reads_the_engine_snapshot_not_the_knowledge_file(monkeypatch):
    """The label policy reads label_rates.json (the frozen copy of the two label tables of
    knowledge/learned_conventions.json at sha 45bbbda5dc934e25); a changed or missing knowledge file does not move the
    engine's default drawings. The snapshot's sha is pinned here: a new snapshot needs an engine-gate run."""
    from n2s import labelpolicy as LP
    snap = json.loads(LP.RATES.read_text())
    assert snap["meta"]["source_sha256"].startswith("45bbbda5dc934e25")
    assert LP.rates_sha() == "38d12bf5c7dce0ff"
    assert hashlib.sha256(json.dumps(snap["labels"], sort_keys=True).encode()).hexdigest() == \
        snap["meta"]["labels_sha256"]
    monkeypatch.setattr(LP, "CONVENTIONS", Path("/nonexistent/learned_conventions.json"))
    LP._CONV.clear()
    assert LP.label_rate("VB", 4, LP.conventions())[0] is not None


# ---------------------------------------------------------------------------- F13 / F15: xschem text measures
OTA = """* five-transistor OTA with a bias mirror (n2s review-fix test circuit)
.subckt dut VDD VSS VINP VINN VOUT IBIAS
M1 X VINP T VSS nmos W=2u L=0.5u
M2 VOUT VINN T VSS nmos W=2u L=0.5u
M3 X X VDD VDD pmos W=4u L=0.5u
M4 VOUT X VDD VDD pmos W=4u L=0.5u
M5 T IBIAS VSS VSS nmos W=2u L=1u
M6 IBIAS IBIAS VSS VSS nmos W=2u L=1u
.ends dut
"""


def _text_overlap():
    import importlib.util
    spec = importlib.util.spec_from_file_location("_text_overlap_rf", ROOT / "scripts/r7/text_overlap.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_text_measures_count_text_on_text_and_area_with_texts(tmp_path):
    """text_overlap.text_measures (engine_gate `text`): a port glyph put on a device's name counts as one text-on-text
    overlap; the area with every text box is at least the area without."""
    from n2s.bench7 import load_design
    from n2s.engine7 import realize_plan
    from n2s.io.xschem import write_xschem
    to = _text_overlap()
    c = load_design(OTA, "t", flatten=False)
    r = realize_plan(c, {}, time_limit=2.0)
    m0 = to.text_measures(write_xschem(r.drawing, tmp_path / "a" / "design.sch", c))
    assert {"text_text", "label_on_sym", "area_text", "area_ink", "device_hit", "label_hit"} <= set(m0)
    assert m0["area_text"] >= m0["area_ink"] > 0
    from n2s.io.xschem import read_sch, sinst_text_boxes
    doc = read_sch(tmp_path / "a" / "design.sch")
    m1 = next(i for i in doc.insts if str(i.props.get("name")) == "M1")
    name_box = next(b for t_, s_, b in sinst_text_boxes(m1) if s_ == "M1")
    dr = r.drawing
    dr.labels.append(DLabel("X", name_box[0] + 2, (name_box[1] + name_box[3]) / 2, "net", "X"))
    m2 = to.text_measures(write_xschem(dr, tmp_path / "b" / "design.sch", c))
    assert m2["text_text"] >= m0["text_text"] + 1


# ---------------------------------------------------------------------------- F8: plan label nets and the pitch
@pytest.mark.skipif(not BENCH.exists(), reason="benchmark not available")
def test_label_pitch_keep_draws_the_plan_label_nets_at_a_wider_pitch():
    """oracle ag-1444 (medium, not in the probe): VB3, a label net of the official drawing, rolls back to a wire at
    the first exact pitch (step s1's one placement). label_pitch "keep" keeps the first wider rung where it does not;
    the default ("first") keeps the drawing as before and records the tries; both are exact."""
    from n2s.bench7 import load_design
    from n2s.engine7 import realize_plan
    from n2s.recognize import recognize
    from n2s.studio.draft import plan_from_drawing
    pid = "ag-1444"
    c = load_design((BENCH / pid / "input.sp").read_text(), pid, flatten=False)
    plan = plan_from_drawing(Drawing.from_json((BENCH / pid / "reference.json").read_text()), c)
    assert "VB3" in plan["label_nets"]
    r0 = realize_plan(c, plan, st=recognize(c))
    assert r0.exact and r0.rung == 0 and "VB3" in r0.info["label_rollbacks"]
    assert r0.info["label_pitch"]["mode"] == "first" and r0.info["label_pitch"]["rolled_back"] == ["VB3"]
    r1 = realize_plan(c, {**plan, "label_pitch": "keep"}, st=recognize(c))
    lp = r1.info["label_pitch"]
    assert r1.exact and r1.rung >= 1 and "VB3" not in r1.info["label_rollbacks"]
    assert lp["wider"] and lp["rung_first"] == 0 and lp["rolled_back"] == [] and lp["tries"][0]["rolled_back"] == ["VB3"]


def test_label_pitch_plan_exposure():
    from n2s.labelpitch import params
    from n2s.studio import ops as O
    from n2s.studio import tools as T
    from n2s.studio.draft import sanitize_plan
    assert params({}) == ("first", "default") and params({"label_pitch": "KEEP"}) == ("keep", "explicit")
    assert params({"label_pitch": 3}) == ("first", "default")
    assert "label_pitch" in T.MODEL_PLAN_KEYS and T.MODEL_PLAN_SCHEMA["properties"]["label_pitch"]["enum"] == \
        ["keep", "first"]
    draw = [t for t in T.TOOL_DOCS if t[0] == "draw_plan"][0]
    assert "label_pitch" in draw[1] and len(draw[1]) <= 900
    assert 'label_pitch "keep" | "first"' in (ROOT / "src/n2s/studio/SKILL.md").read_text()
    import types
    from n2s.bench7 import load_design
    c = load_design(OTA, "t", flatten=False)
    s = types.SimpleNamespace(circuit=c)
    assert T.plan_problems(s, {"label_pitch": "wide"}) and not T.plan_problems(s, {"label_pitch": "keep"})
    assert sanitize_plan(s, {"label_pitch": "Keep"}) == ({"label_pitch": "keep"}, {})
    p, dropped = sanitize_plan(s, {"label_pitch": 1})
    assert "label_pitch" not in p and "label_pitch" in dropped
    p, res = O.apply_plan_ops({"label_nets": ["X"]}, [{"op": "label_pitch", "mode": "keep"}], c)
    assert res[0]["status"] == "applied" and p["label_pitch"] == "keep" and res[0]["decisions"] == ["label_pitch"]
    assert O.apply_plan_ops({}, [{"op": "label_pitch", "mode": "wide"}], c)[1][0]["status"] == "refused"
    d = Drawing(name="t")
    rec = {"mode": "keep", "tries": [{"rung": 0, "rolled_back": ["X"]}, {"rung": 1, "rolled_back": []}],
           "rung_first": 0, "rung": 1, "rolled_back": [], "wider": True}
    adh = {a["id"]: a for a in O.adherence(p, d, lpitch=rec)}
    assert adh["label_pitch"]["honoured"] and "first exact rung 0" in adh["label_pitch"]["detail"]
    assert not {a["id"]: a for a in O.adherence(p, d)}["label_pitch"]["honoured"]
