"""Round-6b MCP server: Claude Code calls the workbench's tools over the Model Context Protocol (stdio JSON-RPC).

Run: source scripts/env_local.sh && python -m pytest tests/round6b -q
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HAS_XSCHEM = shutil.which("xschem") is not None
INV = ".subckt inv vdd gnd a y\nM1 y a gnd gnd nmos w=1u l=1u\nM2 y a vdd vdd pmos w=2u l=1u\n.ends inv\n"
PLAN = {"devices": {"M2": {"col": 0, "row": 0, "gate": "left"}, "M1": {"col": 0, "row": 1, "gate": "left"}},
        "ports": {"a": "left", "y": "right"}}


def _rpc(i, method, params=None):
    return {"jsonrpc": "2.0", "id": i, "method": method, "params": params or {}}


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_mcp_handle_full_session(tmp_path):
    from n2s.engineer.mcp_server import JobServer, handle
    deck = tmp_path / "inv.sp"
    deck.write_text(INV)
    srv = JobServer()
    r = handle(srv, _rpc(1, "initialize", {"protocolVersion": "2025-06-18"}))
    assert r["result"]["capabilities"]["tools"] is not None
    assert handle(srv, {"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
    names = [t["name"] for t in handle(srv, _rpc(2, "tools/list"))["result"]["tools"]]
    assert names == ["start"]
    r = handle(srv, _rpc(3, "tools/call", {"name": "start", "arguments": {"deck": str(deck), "out": str(tmp_path / "j")}}))
    assert not r["result"]["isError"]
    names = [t["name"] for t in handle(srv, _rpc(4, "tools/list"))["result"]["tools"]]
    assert {"brief", "rules", "draw_plan", "apply_ops", "show", "status", "finalize", "cells"} <= set(names)
    r = handle(srv, _rpc(5, "tools/call", {"name": "draw_plan", "arguments": {"plan": PLAN}}))["result"]
    kinds = [c["type"] for c in r["content"]]
    assert not r["isError"] and kinds[0] == "text" and "image" in kinds
    assert "Electrical check of the saved file" in r["content"][0]["text"]
    r = handle(srv, _rpc(6, "tools/call", {"name": "apply_ops", "arguments": {"ops": [
        {"op": "gate", "device": "M1", "side": "right"}]}}))["result"]
    assert not r["isError"]
    r = handle(srv, _rpc(7, "tools/call", {"name": "finalize", "arguments": {}}))["result"]
    assert "delivered v" in r["content"][0]["text"] and "complete" in r["content"][0]["text"]
    s = json.loads((tmp_path / "j" / "session.json").read_text())
    assert s["electrical_ok"] and s["driver"] == "agent_cc"
    assert handle(srv, _rpc(8, "nope"))["error"]["code"] == -32601


@pytest.mark.skipif(not HAS_XSCHEM, reason="xschem not installed")
def test_mcp_stdio_subprocess(tmp_path):
    deck = tmp_path / "inv.sp"
    deck.write_text(INV)
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{ROOT / 'src'}:{ROOT}:{ROOT / 'scripts'}" + (":" + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    msgs = [_rpc(1, "initialize"), {"jsonrpc": "2.0", "method": "notifications/initialized"},
            _rpc(2, "tools/call", {"name": "start", "arguments": {"deck": str(deck), "out": str(tmp_path / "j")}}),
            _rpc(3, "tools/call", {"name": "draw_plan", "arguments": {"plan": PLAN}}),
            _rpc(4, "tools/call", {"name": "status", "arguments": {}})]
    r = subprocess.run([sys.executable, "-m", "n2s.engineer", "mcp"], input="\n".join(json.dumps(m) for m in msgs) + "\n",
                       capture_output=True, text=True, cwd=str(ROOT), env=env, timeout=600)
    lines = [json.loads(x) for x in r.stdout.splitlines() if x.strip()]
    assert [x["id"] for x in lines] == [1, 2, 3, 4], r.stderr[-2000:]
    assert "delivered now" in lines[3]["result"]["content"][0]["text"]
