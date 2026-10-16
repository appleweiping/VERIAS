"""Production arrangement bridge must retain the design and enforce the complete gate."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("ortools")

from n2s.netlist import parse_top


def test_craw_view_preserves_cards_interface_and_input_audit():
    from probe.m3.context import craw_view
    c = parse_top(".param rv=2k\n.subckt top inp out vss\nR1 inp out {rv}\nC1 out vss 2p\n.ends top\n",
                  "top", title=False, profile="r3")
    view = craw_view(c)
    assert view is not c
    assert view.devices is not c.devices
    assert view.interface == c.interface
    assert view.ledger is c.ledger and view.ledger.complete
    assert view.params == c.params
    assert view.hierarchy == c.hierarchy
    assert view.requires == c.requires


def test_production_gate_uses_composed_verdict(monkeypatch):
    import n2s.pipeline
    from n2s.schematic import Schematic
    from probe.m3.drawing import verify
    seen = []
    def fake(c, sch, **kwargs):
        seen.append(kwargs["cfg"].profile)
        return {"verified": False, "exact_bound": True, "exact_attr": False}
    monkeypatch.setattr(n2s.pipeline, "evaluate", fake)
    sch = Schematic("test")
    ok, _ = verify(SimpleNamespace(c=object()), sch, "verified")
    assert not ok
    assert seen == ["r3"]
    assert sch.meta["production_verdict"]["exact_attr"] is False


def test_semantic_planner_records_real_model_and_validation(monkeypatch):
    import n2s.agent
    import probe.m3.agent
    messages = [{"role": "user", "content": "opaque cell input"}]
    monkeypatch.setattr(probe.m3.agent, "render_plan_v3", lambda ctx: messages)
    monkeypatch.setattr(probe.m3.agent, "validate_plan", lambda raw, ctx:
                        SimpleNamespace(status="ok", repairs={}, arrangements=[1, 2]))
    seen = []
    def fake_chat(model, msgs, **kwargs):
        seen.append((model, msgs, kwargs))
        return {"text": '{"blocks": []}', "model": model,
                "usage": {"in": 10, "out": 5}, "latency": 0.5, "cached": False}
    monkeypatch.setattr(n2s.agent, "chat", fake_chat)
    r = n2s.agent.semantic_plan(object(), model="deepseek-chat")
    assert seen[0][0] == "deepseek-chat"
    assert seen[0][1] == messages
    assert r["model"] == "deepseek-chat" and r["live_calls"] == 1
    assert r["status"] == "ok" and r["n_arrangements"] == 2
    assert r["usage"] == {"in": 10, "out": 5}
    assert len(r["prompt_sha256"]) == 64


def test_prepare_manifest_rejects_silent_input_changes(tmp_path):
    from scripts.run_align_deepseek import checked_item, load_item
    p = tmp_path / "tiny.sp"
    p.write_text(".subckt tiny inp out\nR1 inp out 1k\n.ends tiny\n")
    item = load_item(p)
    entry = {"file": p.name, "sha256": item["sha256"]}
    p.write_text(".subckt tiny inp out\nR1 inp out 2k\n.ends tiny\n")
    with pytest.raises(ValueError, match="changed since freeze"):
        checked_item(entry, tmp_path)


def test_production_prompt_is_flat_title_free_and_lists_undirected_ports(monkeypatch):
    import probe.m3.agent as planner
    c = parse_top(".subckt secret_amplifier_name vin vout vss\nR1 vin vout 1k\nC1 vout vss 2p\n"
                  ".ends secret_amplifier_name\n", "secret_amplifier_name", title=False, profile="r3")
    c.title = "secret_amplifier_name"
    pc = SimpleNamespace(hard=[], soft=[], unenforced=[])
    h = SimpleNamespace(stage_ids=[], relations=[])
    rm = SimpleNamespace(supply=set(), ground={"vss"}, res={})
    ctx = SimpleNamespace(c=c, cid="al_secret_amplifier_name", cfg=SimpleNamespace(production=True),
                          h=h, pc=pc, rm=rm)
    monkeypatch.setattr(planner, "stage_flow", lambda _: ([], []))
    text = planner.render_plan_v3(ctx)[1]["content"]
    assert "secret_amplifier_name" not in text
    assert ".subckt" not in text and ".ends" not in text
    assert "vin:unspecified" in text and "vout:unspecified" in text and "vss:unspecified" in text
    netlist = text.split("```")[1]
    assert len([line for line in netlist.splitlines() if line.strip()]) == 2


def test_production_context_allows_matched_soft_pair_edits():
    from n2s.search import arrangement_context
    c = parse_top(".subckt tiny inp out\nR1 inp out 1k\n.ends tiny\n", "tiny", title=False, profile="r3")
    ctx = arrangement_context({"id": "tiny", "circuit": c})
    assert ctx.cfg.llm_pairs == "on"
    assert ctx.cfg.gate == "verified" and ctx.cfg.production
    assert ctx.c.ledger is c.ledger


def test_control_matches_edit_count_without_copying_llm_pair_choice(monkeypatch):
    from n2s.search import arrangement_context, run_arrangement
    from probe.m3.roles import PairClasses, PairSet
    import probe.m3.search
    c = parse_top(".subckt tiny a b\nR1 a x 1k\nR2 x b 1k\nR3 a y 2k\nR4 y b 2k\n.ends tiny\n",
                  "tiny", title=False, profile="r3")
    item = {"id": "tiny", "circuit": c}
    ctx = arrangement_context(item)
    low, high = ("R1", "R2"), ("R3", "R4")
    ctx.pc = PairClasses((), (low, high), (), {low: 0, high: 1}, {})
    ctx.pairs0 = PairSet(frozenset(), frozenset((low, high)))
    raw = {"blocks": [{"id": "B1", "stages": list(ctx.h.stage_ids)}],
           "primary": {"order": ["B1"]},
           "pair_verdicts": [{"a": "R3", "b": "R4", "verdict": "do_not_mirror"}]}
    seen = []
    def stop(*args, **kw):
        seen.append(kw["pairs"])
        raise RuntimeError("test stop before search")
    monkeypatch.setattr(probe.m3.search, "run_method", stop)
    with pytest.raises(RuntimeError, match="test stop"):
        run_arrangement(item, context=ctx, plan_record={"plan": raw})
    assert seen[0].n_soft_edits == 1
    assert seen[0].soft == frozenset((high,))  # score-based drop, not the model's selected pair
