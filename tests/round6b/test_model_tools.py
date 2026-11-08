"""Round-6b model-layer tests: native tool calling (ToolSpec / ToolCall / ToolResult) through the Anthropic,
OpenAI-compatible, scripted, cached and ledger clients; the unchanged replay fingerprint of plain requests; the
command lines of ClaudeCodeClient.complete and .run_agent (MCP). No network and no claude CLI: the providers' HTTP
helper (`_post`) and subprocess.run are monkeypatched.

Run: source scripts/env_local.sh && python -m pytest tests/round6b/test_model_tools.py -q
"""
from __future__ import annotations

import base64
import json
import subprocess
from pathlib import Path

import pytest

from n2s.model import AnthropicClient, CachedClient, ClaudeCodeClient, LedgerClient, Message, ModelRequest
from n2s.model import OpenAICompatClient, ScriptedClient, ToolCall, ToolResult, ToolSpec, providers

# a 1x1 RGB PNG; the fingerprints below hash its bytes, not its path
PNG_B64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC"
# computed with the round-6 model layer BEFORE tool calling was added (commit bc1a6aa): must never change
FP_PLAIN = "08b640fe9f664953245840c555b46b6d20bfeaf5d3d0f28d098098c2a93d5987"
FP_MULTI_IMAGE = "cf3681359334aec8fb5f149e51f4f39b298c2651dc414d31ad1d664784ea7713"
DENIED = "Bash,Edit,Write,WebFetch,WebSearch,Task,Agent,Glob,Grep,NotebookEdit"

TOOLS = [ToolSpec("render", "Render the current schematic to a PNG.",
                  {"type": "object", "properties": {"scale": {"type": "number"}}}),
         ToolSpec("move", "Move one device.",
                  {"type": "object", "properties": {"device": {"type": "string"}, "dx": {"type": "integer"}},
                   "required": ["device"]})]
IMG_ANTHROPIC = {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": PNG_B64}}
IMG_OPENAI = {"type": "image_url", "image_url": {"url": "data:image/png;base64," + PNG_B64}}


@pytest.fixture
def png(tmp_path):
    p = tmp_path / "tiny.png"
    p.write_bytes(base64.b64decode(PNG_B64))
    return p


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setenv("N2S_TEST_KEY", "dummy-not-a-key")
    return "N2S_TEST_KEY"


def _conversation(png):
    """user asks -> assistant calls two tools -> user returns both results (one with an image, one an error)."""
    return [Message("user", "Draw the inverter."),
            Message("assistant", "Render, then move M1.",
                    tool_calls=[ToolCall("toolu_1", "render", {"scale": 1}),
                                ToolCall("toolu_2", "move", {"device": "M1", "dx": 2})]),
            Message("user", "Continue.",
                    tool_results=[ToolResult("toolu_1", "rendered", [str(png)]),
                                  ToolResult("toolu_2", "no device M1", is_error=True)])]


def _fake_post(seen, reply):
    def post(url, body, headers, timeout):
        seen.update(url=url, body=json.loads(json.dumps(body)), headers=headers)
        return reply
    return post


# ------------------------------------------------------------------------------------------- fingerprint
def test_plain_request_fingerprint_unchanged(png):
    """Existing replay caches keep hitting: a request without tools hashes exactly as in round 6."""
    r1 = ModelRequest(system="s", messages=[Message("user", "hello")], tag="t")
    r2 = ModelRequest(system="You draw schematics.",
                      messages=[Message("user", "plan this", [str(png)]),
                                Message("assistant", '{"plan": {}}'),
                                Message("user", "review it")],
                      max_tokens=4000, temperature=0.2, json_output=False, tag="x", meta={"k": 1})
    assert r1.fingerprint() == FP_PLAIN
    assert r2.fingerprint() == FP_MULTI_IMAGE


def test_fingerprint_covers_tools_calls_and_results(tmp_path, png):
    conv = _conversation(png)
    other = tmp_path / "other.png"
    other.write_bytes(base64.b64decode(PNG_B64) + b"\x00")
    changed_input, changed_image, changed_error = _conversation(png), _conversation(png), _conversation(png)
    changed_input[1].tool_calls[0] = ToolCall("toolu_1", "render", {"scale": 2})
    changed_image[2].tool_results[0] = ToolResult("toolu_1", "rendered", [str(other)])
    changed_error[2].tool_results[1] = ToolResult("toolu_2", "no device M1", is_error=False)
    retold = [ToolSpec("render", "other text", TOOLS[0].input_schema)]          # same tool, another description
    reqs = [ModelRequest(system="s", messages=conv[:1]),
            ModelRequest(system="s", messages=conv[:1], tools=TOOLS),
            ModelRequest(system="s", messages=conv[:1], tools=retold),
            ModelRequest(system="s", messages=conv[:2], tools=TOOLS),
            ModelRequest(system="s", messages=conv, tools=TOOLS),
            ModelRequest(system="s", messages=changed_input, tools=TOOLS),
            ModelRequest(system="s", messages=changed_image, tools=TOOLS),
            ModelRequest(system="s", messages=changed_error, tools=TOOLS)]
    fps = [r.fingerprint() for r in reqs]
    assert len(set(fps)) == len(fps), fps
    assert ModelRequest(system="s", messages=_conversation(png), tools=TOOLS).fingerprint() == fps[4]   # deterministic


# ------------------------------------------------------------------------------------------- Anthropic
def test_anthropic_tool_use_request_and_reply(monkeypatch, png, key):
    seen = {}
    monkeypatch.setattr(providers, "_post", _fake_post(seen, {
        "content": [{"type": "text", "text": "Moving M1."},
                    {"type": "tool_use", "id": "toolu_9", "name": "move", "input": {"device": "M1", "dx": -1}}],
        "stop_reason": "tool_use", "usage": {"input_tokens": 100, "output_tokens": 20}}))
    r = AnthropicClient(api_key_env=key).complete(ModelRequest(system="s", messages=_conversation(png), tools=TOOLS))
    body = seen["body"]
    assert seen["url"].endswith("/v1/messages")
    assert body["tools"] == [{"name": t.name, "description": t.description, "input_schema": t.input_schema}
                             for t in TOOLS]
    assert body["messages"] == [
        {"role": "user", "content": [{"type": "text", "text": "Draw the inverter."}]},
        {"role": "assistant", "content": [
            {"type": "text", "text": "Render, then move M1."},
            {"type": "tool_use", "id": "toolu_1", "name": "render", "input": {"scale": 1}},
            {"type": "tool_use", "id": "toolu_2", "name": "move", "input": {"device": "M1", "dx": 2}}]},
        {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "toolu_1",
             "content": [{"type": "text", "text": "rendered"}, IMG_ANTHROPIC], "is_error": False},
            {"type": "tool_result", "tool_use_id": "toolu_2",
             "content": [{"type": "text", "text": "no device M1"}], "is_error": True},
            {"type": "text", "text": "Continue."}]}]
    assert r.ok and r.text == "Moving M1." and r.data is None          # a tool turn need not carry JSON
    assert r.tool_calls == [ToolCall("toolu_9", "move", {"device": "M1", "dx": -1})]
    assert r.stop_reason == "tool_use" and r.usage["input_tokens"] == 100


def test_anthropic_plain_request_keeps_round6_body(monkeypatch, png, key):
    seen = {}
    monkeypatch.setattr(providers, "_post", _fake_post(seen, {
        "content": [{"type": "text", "text": "no json here"}], "stop_reason": "end_turn", "usage": {}}))
    r = AnthropicClient(api_key_env=key).complete(
        ModelRequest(system="s", messages=[Message("user", "look", [str(png)])]))
    assert "tools" not in seen["body"]
    assert seen["body"]["messages"] == [{"role": "user", "content": [IMG_ANTHROPIC, {"type": "text", "text": "look"}]}]
    assert r.error == "no JSON object in the reply"                    # without tools JSON is still required
    assert r.tool_calls == [] and r.stop_reason == "end_turn"


# ------------------------------------------------------------------------------------------- OpenAI-compatible
def test_openai_compat_tool_calls_request_and_reply(monkeypatch, png, key):
    seen = {}
    monkeypatch.setattr(providers, "_post", _fake_post(seen, {
        "choices": [{"message": {"content": None, "tool_calls": [
            {"id": "call_a", "type": "function",
             "function": {"name": "move", "arguments": json.dumps({"device": "M2", "dx": 3})}},
            {"id": "call_b", "type": "function", "function": {"name": "render", "arguments": "{not json"}}]},
            "finish_reason": "tool_calls"}],
        "usage": {"prompt_tokens": 50, "completion_tokens": 9}}))
    c = OpenAICompatClient("deepseek-chat", "https://example.invalid/v1", api_key_env=key, vision=True)
    r = c.complete(ModelRequest(system="s", messages=_conversation(png), tools=TOOLS))
    body = seen["body"]
    assert seen["url"] == "https://example.invalid/v1/chat/completions"
    assert body["tools"] == [{"type": "function", "function": {"name": t.name, "description": t.description,
                                                               "parameters": t.input_schema}} for t in TOOLS]
    assert body["messages"] == [
        {"role": "system", "content": "s"},
        {"role": "user", "content": "Draw the inverter."},
        {"role": "assistant", "content": "Render, then move M1.", "tool_calls": [
            {"id": "toolu_1", "type": "function", "function": {"name": "render", "arguments": '{"scale": 1}'}},
            {"id": "toolu_2", "type": "function",
             "function": {"name": "move", "arguments": '{"device": "M1", "dx": 2}'}}]},
        {"role": "tool", "tool_call_id": "toolu_1", "content": "rendered"},
        {"role": "tool", "tool_call_id": "toolu_2", "content": "[tool error] no device M1"},
        {"role": "user", "content": [{"type": "text", "text": "Continue."}, IMG_OPENAI]}]
    assert r.ok and r.text == "" and r.data is None
    assert r.tool_calls == [ToolCall("call_a", "move", {"device": "M2", "dx": 3}),
                            ToolCall("call_b", "render", {"_raw": "{not json"})]     # invalid JSON tolerated
    assert r.stop_reason == "tool_calls" and r.usage["input_tokens"] == 50


def test_openai_compat_text_only_model_and_raw_arguments_round_trip(monkeypatch, png, key):
    seen = {}
    monkeypatch.setattr(providers, "_post", _fake_post(seen, {
        "choices": [{"message": {"content": '{"done": true}'}, "finish_reason": "stop"}], "usage": {}}))
    conv = [Message("user", "go"),
            Message("assistant", "", tool_calls=[ToolCall("call_b", "render", {"_raw": "{not json"})]),
            Message("user", tool_results=[ToolResult("call_b", "bad arguments", [str(png)], is_error=True)])]
    c = OpenAICompatClient("deepseek-chat", "https://example.invalid/v1", api_key_env=key, vision=False)
    r = c.complete(ModelRequest(system="s", messages=conv, tools=TOOLS))
    msgs = seen["body"]["messages"]
    assert msgs[2] == {"role": "assistant", "content": None, "tool_calls": [
        {"id": "call_b", "type": "function", "function": {"name": "render", "arguments": "{not json"}}]}
    assert msgs[3] == {"role": "tool", "tool_call_id": "call_b", "content": "[tool error] bad arguments"}
    assert msgs[4] == {"role": "user",
                       "content": "Images returned by the tool calls above.\n[images omitted: text-only model]"}
    assert len(msgs) == 5
    assert r.ok and r.data == {"done": True} and r.tool_calls == [] and r.stop_reason == "stop"


# ------------------------------------------------------------------------------------------- scripted / cache / ledger
def test_scripted_tool_call_replies():
    c = ScriptedClient(replies=[
        {"text": "Rendering.", "tool_calls": [{"name": "render", "input": {"scale": 2}},
                                              {"name": "move", "input": {"device": "M1"}, "id": "mine"}]},
        {"tool_calls": [{"name": "render"}]},
        '{"done": true}',
        {"plan": {}}])
    req = ModelRequest(system="s", messages=[Message("user", "go")], tools=TOOLS)
    r1 = c.complete(req)
    assert r1.ok and r1.text == "Rendering." and r1.data is None and r1.stop_reason == "tool_use"
    assert r1.tool_calls == [ToolCall("call_1", "render", {"scale": 2}), ToolCall("mine", "move", {"device": "M1"})]
    assert c.complete(req).tool_calls == [ToolCall("call_3", "render", {})]
    plain = ModelRequest(system="s", messages=[Message("user", "go")])
    r3 = c.complete(plain)                                      # string replies behave as in round 6
    assert r3.data == {"done": True} and r3.tool_calls == [] and r3.stop_reason == ""
    r4 = c.complete(plain)                                      # other dicts are still sent as their JSON text
    assert r4.text == '{"plan": {}}' and r4.data == {"plan": {}} and r4.tool_calls == []
    assert len(c.calls) == 4 and c.calls[0] is req and c.calls[0].tools == TOOLS


def test_cached_client_round_trips_tool_calls_and_ledger_counts(tmp_path, png):
    inner = ScriptedClient(replies=[{"text": "Rendering.",
                                     "tool_calls": [{"name": "render", "input": {"scale": 2}, "id": "toolu_7"}]}])
    c = LedgerClient(CachedClient(inner, tmp_path / "cache"), tmp_path / "ledger.jsonl", "test")
    req = ModelRequest(system="s", messages=_conversation(png), tools=TOOLS, tag="agent")
    r1 = c.complete(req)
    r2 = c.complete(req)                                        # replayed from the cache
    assert len(inner.calls) == 1 and not r1.cached and r2.cached
    assert r1.tool_calls == r2.tool_calls == [ToolCall("toolu_7", "render", {"scale": 2})]
    assert isinstance(r2.tool_calls[0], ToolCall) and r2.stop_reason == "tool_use" and r2.text == "Rendering."
    stored = json.loads(next((tmp_path / "cache").glob("*.json")).read_text())
    assert stored["request"]["tools"] == ["render", "move"]
    r3 = c.complete(ModelRequest(system="s", messages=_conversation(png), tag="agent"))   # no tools: another entry
    assert not r3.cached and len(inner.calls) == 2 and r3.tool_calls == []
    lines = [json.loads(ln) for ln in (tmp_path / "ledger.jsonl").read_text().splitlines()]
    assert [(ln["n_tools"], ln["n_tool_calls"], ln["cached"]) for ln in lines] == \
        [(2, 1, False), (2, 1, True), (0, 0, False)]
    assert lines[0]["n_images"] == 1                            # the tool result's image


# ------------------------------------------------------------------------------------------- Claude Code
def _cli_out(result: str) -> str:
    return json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": result,
                       "num_turns": 7, "total_cost_usd": 0.12, "session_id": "sess", "stop_reason": "end_turn",
                       "usage": {"input_tokens": 10, "output_tokens": 5, "cache_read_input_tokens": 3,
                                 "cache_creation_input_tokens": 2}})


def test_claude_code_run_agent_command_line(monkeypatch, tmp_path):
    seen = {}

    def fake_run(cmd, input=None, cwd=None, env=None, capture_output=None, text=None, timeout=None):
        cfg = Path(cmd[cmd.index("--mcp-config") + 1])
        seen.update(cmd=list(cmd), input=input, cwd=cwd, timeout=timeout, cfg=cfg, mcp=json.loads(cfg.read_text()))
        return subprocess.CompletedProcess(cmd, 0, stdout=_cli_out('Done.\n```json\n{"accepted": true}\n```'),
                                           stderr="")

    monkeypatch.setattr(providers.subprocess, "run", fake_run)
    c = ClaudeCodeClient(model="claude-opus-5-5", cli="/opt/claude", timeout=900,
                         extra_args=["--fallback-model", "claude-sonnet-5-5"])
    mcp = {"mcpServers": {"n2s": {"command": "python", "args": ["-m", "n2s.engineer.mcp_server"]}}}
    r = c.run_agent("Draw it.", "You are an analog engineer.", mcp, ["mcp__n2s__render", "mcp__n2s__move"],
                    tmp_path, max_turns=12)
    assert seen["cmd"] == ["/opt/claude", "-p", "--model", "claude-opus-5-5", "--output-format", "json",
                           "--system-prompt", "You are an analog engineer.", "--max-turns", "12",
                           "--mcp-config", str(seen["cfg"]), "--strict-mcp-config",
                           "--allowedTools", "mcp__n2s__render", "mcp__n2s__move",
                           "--disallowedTools", DENIED + ",Read",
                           "--fallback-model", "claude-sonnet-5-5"]
    assert seen["mcp"] == mcp and not seen["cfg"].exists()     # a private temp file, removed after the run
    assert seen["input"] == "Draw it." and seen["cwd"] == str(tmp_path) and seen["timeout"] == 900
    assert r.ok and r.data == {"accepted": True} and r.text.startswith("Done.")
    assert r.usage == {"input_tokens": 10, "output_tokens": 5, "cache_read": 3, "cache_write": 2, "turns": 7}
    assert r.cost_usd == 0.12 and r.stop_reason == "end_turn" and r.raw["session_id"] == "sess"

    # a built-in tool the caller allows is not denied; an explicit timeout wins; no JSON is not an error
    monkeypatch.setattr(providers.subprocess, "run", lambda cmd, **kw: (
        seen.update(cmd=list(cmd), timeout=kw["timeout"]) or
        subprocess.CompletedProcess(cmd, 0, stdout=_cli_out("All done."), stderr="")))
    r = c.run_agent("x", "s", mcp, ["Read", "mcp__n2s__render"], tmp_path, timeout=30)
    assert seen["cmd"][seen["cmd"].index("--disallowedTools") + 1] == DENIED and seen["timeout"] == 30
    assert r.ok and r.data is None and r.text == "All done."


def test_claude_code_complete_command_line_unchanged(monkeypatch, png):
    """complete() shares the subprocess/parse code with run_agent (round 6b); its command line is the round-6 one."""
    seen = {}

    def fake_run(cmd, input=None, cwd=None, env=None, capture_output=None, text=None, timeout=None):
        seen.update(cmd=list(cmd), input=input, copied=sorted(p.name for p in Path(cwd).iterdir()))
        return subprocess.CompletedProcess(cmd, 0, stdout=_cli_out('{"ok": true}'), stderr="")

    monkeypatch.setattr(providers.subprocess, "run", fake_run)
    c = ClaudeCodeClient(cli="/opt/claude", max_turns=8)
    r = c.complete(ModelRequest(system="sys", messages=[Message("user", "look", [str(png)])]))
    assert seen["cmd"] == ["/opt/claude", "-p", "--model", "claude-opus-5-5", "--output-format", "json",
                           "--system-prompt", "sys", "--max-turns", "8",
                           "--allowedTools", "Read(./**)", "--disallowedTools", DENIED]
    assert seen["copied"] == ["img_01.png"] and "img_01.png" in seen["input"]
    assert seen["input"].endswith("Return your final answer as ONE JSON object (you may wrap it in ```json fences).")
    assert r.ok and r.data == {"ok": True} and r.usage["turns"] == 7
    # tools go through run_agent (an MCP server): complete() refuses them instead of silently dropping them
    r2 = c.complete(ModelRequest(system="sys", messages=[Message("user", "x")], tools=TOOLS))
    assert not r2.ok and "run_agent" in r2.error


def test_replay_tag_and_inflight_lock(tmp_path):
    """round 6b: engine-only stages replay the same first plan after a prompt change (by tag kind + circuit); two
    identical concurrent requests make one live call."""
    import threading
    import time as _t
    from n2s.model import CachedClient, Message, ModelRequest, ScriptedClient
    inner = ScriptedClient(replies=['{"plan": {"x": 1}}'])
    c = CachedClient(inner, tmp_path / "c")
    c.complete(ModelRequest(system="s1", messages=[Message("user", "old prompt")], tag="plan:cid1:plan_loop"))
    rt = CachedClient(ScriptedClient(), tmp_path / "c", mode="replay_tag")
    r = rt.complete(ModelRequest(system="s2", messages=[Message("user", "new prompt")], tag="plan:cid1:plan"))
    assert r.ok and r.data == {"plan": {"x": 1}} and r.raw.get("pinned_from")
    assert not rt.complete(ModelRequest(system="s2", messages=[Message("user", "x")], tag="plan:other:plan")).ok

    class Slow(ScriptedClient):
        def complete(self, req):
            _t.sleep(0.5)
            return super().complete(req)
    slow = Slow(replies=['{"a": 1}', '{"a": 2}'])
    cc = CachedClient(slow, tmp_path / "d")
    req = ModelRequest(system="s", messages=[Message("user", "same")], tag="t")
    out = []
    ts = [threading.Thread(target=lambda: out.append(cc.complete(req))) for _ in range(2)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len(slow.calls) == 1 and all(o.data == {"a": 1} for o in out)
