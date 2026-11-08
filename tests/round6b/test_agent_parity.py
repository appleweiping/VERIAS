"""Round-6b parity: the fixed loop and the API agent driver are the same framework - driven through the same
workbench with the same plan and operations they produce the same versions, files and delivered drawing.

Run: source scripts/env_local.sh && python -m pytest tests/round6b -q
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

HAS_XSCHEM = shutil.which("xschem") is not None
INV = ".subckt inv vdd gnd a y\nM1 y a gnd gnd nmos w=1u l=1u\nM2 y a vdd vdd pmos w=2u l=1u\n.ends inv\n"
PLAN = {"devices": {"M2": {"col": 0, "row": 0, "gate": "left"}, "M1": {"col": 0, "row": 1, "gate": "left"}},
        "ports": {"a": "left", "y": "left"}}
OPS = [{"op": "port", "net": "y", "side": "right"}, {"op": "gate", "device": "M1", "side": "right"}]


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_fixed_loop_and_api_agent_give_the_same_drawings(tmp_path):
    from n2s.engineer.design import run_design
    from n2s.engineer.agent import cell_runner
    from n2s.engineer.loop import run
    from n2s.model import ScriptedClient
    deck = tmp_path / "inv.sp"
    deck.write_text(INV)
    fixed = ScriptedClient(replies=[json.dumps({"understanding": {}, "plan": PLAN}),
                                    json.dumps({"problems": ["output left"], "action": "ops", "ops": OPS}),
                                    json.dumps({"problems": [], "action": "accept"})])
    ra = run(deck, tmp_path / "fixed", "plan_loop_ops", client=fixed, cid="inv", log=lambda *a: None)
    agent = ScriptedClient(replies=[{"text": "plan", "tool_calls": [{"name": "draw_plan", "input": {"plan": PLAN}}]},
                                    {"text": "fix", "tool_calls": [{"name": "apply_ops", "input": {"ops": OPS}}]},
                                    {"text": "done", "tool_calls": [{"name": "finalize", "input": {}}]}])
    rb = run_design(deck, tmp_path / "agent", "plan_loop_ops", client=agent, cid="inv", cell_runner=cell_runner,
                    log=lambda *a: None)
    assert rb["driver"] == "agent_api" and ra["driver"] == "fixed"
    va, vb = ra["versions"], rb["versions"]
    assert [v["tag"] for v in va] == [v["tag"] for v in vb] == ["plan", "ops1"]
    assert [v["sha256"] for v in va] == [v["sha256"] for v in vb]
    for v1, v2 in zip(va, vb):
        assert v1["electrical_ok"] == v2["electrical_ok"] and v1["score"] == v2["score"]
        p1, p2 = Path(v1["sch"]).parent / "plan.json", Path(v2["sch"]).parent / "plan.json"
        assert p1.read_text() == p2.read_text()
    assert ra["selected"] == rb["selected"] and ra["sha256"] == rb["sha256"]
    assert (tmp_path / "fixed" / "final" / "inv.sch").read_bytes() == (tmp_path / "agent" / "final" / "inv.sch").read_bytes()
    # the agent saw the workbench's tools and got the picture of the saved drawing back as a tool result
    tools = [t.name for t in agent.calls[0].tools]
    assert {"draw_plan", "apply_ops", "finalize"} <= set(tools)
    tr = agent.calls[1].messages[-1].tool_results[0]
    assert "Electrical check of the saved file" in tr.content and tr.images
    assert not agent.calls[2].messages[-3].tool_results[0].images          # older picture dropped


def test_claude_code_job_driver_command(tmp_path, monkeypatch):
    """The headless Claude Code driver gives `claude -p` only the n2s MCP tools (and reading the job's pictures)."""
    from n2s.engineer.agent import run_claude_code_job
    from n2s.model.base import ModelResponse
    deck = tmp_path / "inv.sp"
    deck.write_text(INV)
    seen = {}

    class FakeCC:
        def run_agent(self, prompt, system, mcp_config, allowed_tools, cwd, max_turns=40, timeout=None):
            seen.update(prompt=prompt, system=system, cfg=mcp_config, allowed=allowed_tools, cwd=cwd)
            return ModelResponse("done", "claude_code", "x")
    rec = run_claude_code_job(deck, tmp_path / "job", FakeCC())
    srv = seen["cfg"]["mcpServers"]["n2s"]
    assert srv["args"][-2:] == ["mcp", str((tmp_path / "job").resolve())]
    assert seen["allowed"][0] == "mcp__n2s__*" and seen["allowed"][1].startswith("Read(")
    assert "draw_plan" in seen["system"] and "Edit operations" in seen["system"]
    assert rec["driver"] == "agent_cc" and rec.get("undrawn") == ["flat"]        # the fake agent drew nothing
