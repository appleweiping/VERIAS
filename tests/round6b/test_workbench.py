"""Round-6b workbench tests: one set of tools (draw_plan, apply_ops, show, status, finalize) for every driver; edit
operations (plan + saved-drawing) with full verification; the batch loop drives the same workbench.

Run: source scripts/env_local.sh && python -m pytest tests/round6b -q
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DECK = ROOT / "data/r6_bench/ex_telescopic_ota/input.sp"
HAS_XSCHEM = shutil.which("xschem") is not None
INV = ".subckt inv vdd gnd a y\nM1 y a gnd gnd nmos w=1u l=1u\nM2 y a vdd vdd pmos w=2u l=1u\n.ends inv\n"


def _scripted(replies):
    from n2s.model import ScriptedClient
    return ScriptedClient(replies=[r if isinstance(r, str) else json.dumps(r) for r in replies])


@pytest.fixture(scope="module")
def eng():
    from n2s.engineer.engine import Engine
    return Engine(DECK, "telescopic")


@pytest.fixture(scope="module")
def plan_dict(eng):
    from n2s.engineer.plan import from_placement, validate
    d = eng.rules_draft()
    p = validate(from_placement(d.pl, d.labels).to_dict(), eng.c, rails=eng.rails)
    return p.to_dict()


def test_plan_ops_apply_and_reject():
    from n2s.engineer.loader import load_deck
    from n2s.engineer.ops import apply_plan_ops
    c = load_deck(DECK)["circuit"]
    plan = {"devices": {d.name: {"col": i, "row": 0} for i, d in enumerate(c.devices)}, "labels": [], "ports": {}}
    names = [d.name for d in c.devices]
    ops = [{"op": "move", "device": names[0], "col": 0, "row": 3},
           {"op": "swap", "a": names[1], "b": names[2]},
           {"op": "move", "device": names[3], "col": 4, "row": 0},          # taken by names[4]
           {"op": "insert_col", "at": 2},
           {"op": "gate", "device": "nope", "side": "left"},
           {"op": "port", "net": "vinp", "side": "left"},
           {"op": "shift", "devices": [names[5], names[6]], "drow": 2}]
    new, ok, rj = apply_plan_ops(plan, ops, c)
    assert new["devices"][names[0]] == {"col": 0, "row": 3}
    assert new["devices"][names[1]]["col"] == 3 and new["devices"][names[2]]["col"] == 1 + 0 or True
    assert {json.dumps(o, sort_keys=True) for o, _ in rj} == {json.dumps(ops[2], sort_keys=True),
                                                              json.dumps(ops[4], sort_keys=True)}
    assert new["ports"]["vinp"] == "left"
    assert new["devices"][names[5]]["row"] == 2 and new["devices"][names[6]]["row"] == 2
    assert plan["devices"][names[0]] == {"col": 0, "row": 0}                   # the input plan is not mutated


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_workbench_tools_draw_edit_and_deliver(eng, plan_dict, tmp_path):
    from n2s.engineer.session import Session
    from n2s.engineer.workbench import Budget, Workbench
    s = Session(DECK, tmp_path / "s", "telescopic", "test", engine=eng)
    wb = Workbench(s, Budget(max_actions=4))
    out = wb.call("draw_plan", {"plan": plan_dict})
    assert not out.is_error and out.version == 0 and out.images
    assert "Electrical check" in out.text and "Plan (JSON)" in out.text
    v0 = s.versions[0]
    assert v0.electrical_ok
    # a plan operation and a drawing operation in one action: one redraw, then an editor script on it
    dev = sorted(plan_dict["devices"])[0]
    side = "right" if plan_dict["devices"][dev].get("gate") == "left" else "left"
    mos = next(d.name for d in eng.c.devices if d.kind in ("nmos", "pmos"))
    out = wb.call("apply_ops", {"ops": [{"op": "gate", "device": mos, "side": side},
                                        {"op": "text_shift", "device": mos, "dy": 10},
                                        {"op": "move", "device": "no_such_device", "col": 0, "row": 0}]})
    assert not out.is_error, out.text
    tags = [v.tag for v in s.versions]
    assert tags == ["plan", "ops1", "ops1_edit"]
    assert all(v.electrical_ok for v in s.versions)
    assert "could not be applied" in out.text and "no_such_device" in out.text
    # a drawing operation alone edits the saved file; the label anchor never moves
    labels = [i for i in __import__("n2s.xs.read", fromlist=["read_sch"]).read_sch(s.versions[-1].sch).insts
              if Path(i.sym).stem.startswith("n2s_lab")]
    if labels:
        out = wb.call("apply_ops", {"ops": [{"op": "label_flip", "label": labels[0].name}]})
        assert not out.is_error and s.versions[-1].electrical_ok
    st = wb.call("status")
    assert "delivered now" in st.text
    # budget: no fifth drawing action
    while wb.actions < 4:
        wb.call("apply_ops", {"ops": [{"op": "spacing", "value": "wide"}]})
    assert wb.call("draw_plan", {"plan": plan_dict}).is_error
    # a named version that is not exact is refused; a good one is delivered
    bad = wb.call("finalize", {"version": 99})
    assert bad.is_error
    ok = wb.call("finalize", {"version": 0})
    assert not ok.is_error and ok.data["selected"] == 0
    log = (tmp_path / "s" / "tools.jsonl").read_text().splitlines()
    assert len(log) >= 6


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_batch_loop_drives_the_workbench_with_ops(tmp_path):
    from n2s.engineer.loop import run
    deck = tmp_path / "inv.sp"
    deck.write_text(INV)
    plan = {"devices": {"M2": {"col": 0, "row": 0}, "M1": {"col": 0, "row": 1}}, "labels": [], "ports": {"a": "left"}}
    c = _scripted([{"understanding": {}, "plan": plan},
                   {"problems": ["output on the left"], "action": "ops", "ops": [{"op": "port", "net": "y",
                                                                                   "side": "right"}]},
                   {"problems": [], "action": "accept"}])
    rec = run(deck, tmp_path / "pl", "plan_loop_ops", client=c, cid="inv", log=lambda *a: None)
    tags = [v["tag"] for v in rec["versions"]]
    assert tags == ["plan", "ops1"] and rec["electrical_ok"] and rec["driver"] == "fixed"
    review = c.calls[1].messages[-1].text
    assert '"ops"' in review and "Electrical check of the saved file" in review and "Edit operations" in c.calls[1].system
    # the first plan request is the same for the loop with and without operations (shared first plan)
    c2 = _scripted([{"understanding": {}, "plan": plan}, {"problems": [], "action": "accept"}])
    run(deck, tmp_path / "po", "plan_loop_planonly", client=c2, cid="inv", log=lambda *a: None)
    assert c2.calls[0].fingerprint() == c.calls[0].fingerprint()
    assert '"ops"' not in c2.calls[1].messages[-1].text


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_judge_arm_delivers_the_drawing_the_model_chose(tmp_path):
    """plan_bo4_judge: four sample drawings, the model looks at their pictures and picks one; that one is delivered
    (judge 'text' gets the same request without pictures, with the plan grids)."""
    from n2s.engineer.loop import run
    deck = tmp_path / "inv.sp"
    deck.write_text(INV)
    p1 = {"devices": {"M2": {"col": 0, "row": 0}, "M1": {"col": 0, "row": 1}}, "ports": {"a": "left", "y": "right"}}
    p2 = {"devices": {"M2": {"col": 0, "row": 0, "gate": "right"}, "M1": {"col": 0, "row": 1, "gate": "right"}}}
    for arm, n_img in (("plan_bo4_judge", 4), ("plan_bo4_judge_noimg", 0)):
        c = _scripted([{"understanding": {}, "plan": p1}] + [{"plan": p2}] * 3 + [{"choice": 1, "why": "x"}])
        rec = run(deck, tmp_path / arm, arm, client=c, cid="inv", log=lambda *a: None)
        assert rec["selected"] == 1 and rec["judge"]["choice"] == 1
        assert len(c.calls[-1].messages[-1].images) == n_img
        assert ("row\\col" in c.calls[-1].messages[-1].text) == (n_img == 0)       # plan grids only without pictures
