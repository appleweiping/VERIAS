"""Round-7 tests of the model access layer (src/n2s/model): request fingerprints, scripted client, replay cache,
ledger, profiles (configs/models.toml, $N2S_MODEL_PROFILE), the Claude Code CLI client (command line, result parsing,
process-group timeout, inherited pipes, interrupted callers) and the HTTP clients' request bodies and reply checks,
plus regression tests of the review findings (malformed JSON, HTTP 200 error bodies, interleaved images, cache locks
of dead holders). No network, no LLM, no real `claude` call: urlopen is patched (an unexpected call fails the test),
subprocess.Popen is faked for the command-line tests, and the process tests run small local stand-in scripts.

Run: cd /home/user/Netlist2Schematic && python3 -m pytest tests/round7/test_model.py -q
"""
from __future__ import annotations

import base64
import dataclasses
import io
import json
import os
import stat
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from n2s.model import (AnthropicClient, CachedClient, ClaudeCodeClient, LedgerClient, Message,  # noqa: E402
                       ModelRequest, ModelResponse, OpenAICompatClient, ScriptedClient, ToolCall, ToolResult,
                       ToolSpec, chat_result, extract_json, get_client, load_config, make_provider, price,
                       profiles, read_ledger, request_from_chat, resolve_profile)
from n2s.model import providers  # noqa: E402

# a 1x1 RGB PNG; fingerprints hash its bytes, not its path
PNG_B64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC"
PNG = base64.b64decode(PNG_B64)
# computed with the round-6 model layer (archive/round6-refactor, tests/round6b): plain requests must keep hashing
# the same so round-6 replay caches keep hitting
FP_PLAIN = "08b640fe9f664953245840c555b46b6d20bfeaf5d3d0f28d098098c2a93d5987"
FP_MULTI_IMAGE = "cf3681359334aec8fb5f149e51f4f39b298c2651dc414d31ad1d664784ea7713"
FAKE_KEY = "sk-test-0000-not-a-real-key"
KEY_ENV = "N2S_TEST_FAKE_KEY"

TOOLS = [ToolSpec("render", "Render the current schematic to a PNG.",
                  {"type": "object", "properties": {"scale": {"type": "number"}}}),
         ToolSpec("move", "Move one device.",
                  {"type": "object", "properties": {"device": {"type": "string"}, "dx": {"type": "integer"}},
                   "required": ["device"]})]
IMG_ANTHROPIC = {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": PNG_B64}}
IMG_OPENAI = {"type": "image_url", "image_url": {"url": "data:image/png;base64," + PNG_B64}}


# ------------------------------------------------------------------------------------------- fixtures
@pytest.fixture(autouse=True)
def _isolated(monkeypatch):
    """No test sees the caller's model settings, reaches the network or starts the real claude CLI."""
    for k in ("N2S_MODEL_PROFILE", "N2S_MODELS", "N2S_CACHE_DIR", "N2S_CACHE_MODE", "N2S_MODEL_LEDGER",
              KEY_ENV, "ANTHROPIC_API_KEY", "OPENAI_API_KEY", "OPENAI_BASE_URL", "DEEPSEEK_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("N2S_CLAUDE_CLI", "/nonexistent/claude-for-tests")

    def no_network(*a, **kw):
        raise AssertionError("unexpected network call")
    monkeypatch.setattr(urllib.request, "urlopen", no_network)


@pytest.fixture
def png(tmp_path):
    p = tmp_path / "tiny.png"
    p.write_bytes(PNG)
    return p


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setenv(KEY_ENV, FAKE_KEY)
    return KEY_ENV


def _conversation(png):
    """user asks -> assistant calls two tools -> user returns both results (one with an image, one an error)."""
    return [Message("user", "Draw the inverter."),
            Message("assistant", "Render, then move M1.",
                    tool_calls=[ToolCall("toolu_1", "render", {"scale": 1}),
                                ToolCall("toolu_2", "move", {"device": "M1", "dx": 2})]),
            Message("user", "Continue.",
                    tool_results=[ToolResult("toolu_1", "rendered", [str(png)]),
                                  ToolResult("toolu_2", "no device M1", is_error=True)])]


class _Reply:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()

    def read(self):
        return self.payload

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _fake_urlopen(seen: list, *replies):
    """urlopen stand-in: records each request (url, headers, body, timeout) and answers the replies in order; an
    Exception reply is raised."""
    queue = list(replies)

    def urlopen(rq, timeout=None):
        seen.append({"url": rq.full_url, "method": rq.get_method(), "timeout": timeout,
                     "headers": {k.lower(): v for k, v in rq.header_items()}, "body": json.loads(rq.data)})
        r = queue.pop(0)
        if isinstance(r, Exception):
            raise r
        return _Reply(r)
    return urlopen


def _http_error(code: int, body: str):
    return urllib.error.HTTPError("https://example.invalid", code, "err", {}, io.BytesIO(body.encode()))


# ------------------------------------------------------------------------------------------- base
def test_plain_request_fingerprint_matches_round6(png):
    r1 = ModelRequest(system="s", messages=[Message("user", "hello")], tag="t")
    r2 = ModelRequest(system="You draw schematics.",
                      messages=[Message("user", "plan this", [str(png)]),
                                Message("assistant", '{"plan": {}}'),
                                Message("user", "review it")],
                      max_tokens=4000, temperature=0.2, json_output=False, tag="x", meta={"k": 1})
    assert r1.fingerprint() == FP_PLAIN
    assert r2.fingerprint() == FP_MULTI_IMAGE
    # image bytes hash like the file holding them; tag and meta are not hashed
    r3 = ModelRequest(system="You draw schematics.",
                      messages=[Message("user", "plan this", [PNG]), Message("assistant", '{"plan": {}}'),
                                Message("user", "review it")],
                      max_tokens=4000, temperature=0.2, json_output=False, tag="other", meta={})
    assert r3.fingerprint() == FP_MULTI_IMAGE and r3.n_images() == 1


def test_fingerprint_covers_tools_calls_results_and_sample(tmp_path, png):
    conv = _conversation(png)
    other = tmp_path / "other.png"
    other.write_bytes(PNG + b"\x00")
    changed_input, changed_image, changed_error = _conversation(png), _conversation(png), _conversation(png)
    changed_input[1].tool_calls[0] = ToolCall("toolu_1", "render", {"scale": 2})
    changed_image[2].tool_results[0] = ToolResult("toolu_1", "rendered", [str(other)])
    changed_error[2].tool_results[1] = ToolResult("toolu_2", "no device M1", is_error=False)
    reqs = [ModelRequest(system="s", messages=conv[:1]),
            ModelRequest(system="s", messages=conv[:1], tools=TOOLS),
            ModelRequest(system="s", messages=conv[:1], tools=[ToolSpec("render", "other", {})]),
            ModelRequest(system="s", messages=conv[:2], tools=TOOLS),
            ModelRequest(system="s", messages=conv, tools=TOOLS),
            ModelRequest(system="s", messages=changed_input, tools=TOOLS),
            ModelRequest(system="s", messages=changed_image, tools=TOOLS),
            ModelRequest(system="s", messages=changed_error, tools=TOOLS),
            ModelRequest(system="s", messages=conv[:1], sample=1)]
    fps = [r.fingerprint() for r in reqs]
    assert len(set(fps)) == len(fps)
    assert ModelRequest(system="s", messages=_conversation(png), tools=TOOLS).fingerprint() == fps[4]


def test_extract_json_and_response_round_trip():
    assert extract_json('Here:\n```json\n{"a": {"b": [1, 2]}}\n```') == {"a": {"b": [1, 2]}}
    assert extract_json('use {braces} then {"ok": true} and {"later": 1}') == {"ok": True}
    assert extract_json('{"s": "a } brace"}') == {"s": "a } brace"}
    assert extract_json("no json") is None and extract_json("") is None
    r = ModelResponse("t", "p", "m", data={"x": 1}, usage={"turns": 3}, tool_calls=[ToolCall("c1", "n", {"a": 1})],
                      raw={"secret": "dropped"})
    d = json.loads(json.dumps(r.to_dict()))
    assert "raw" not in d
    back = ModelResponse.from_dict({**d, "unknown_field": 1})
    assert back.tool_calls == [ToolCall("c1", "n", {"a": 1})] and back.turns == 3 and back.data == {"x": 1}


# ------------------------------------------------------------------------------------------- scripted
def test_scripted_client_replies_and_tool_calls():
    c = ScriptedClient(replies=[
        {"text": "Rendering.", "tool_calls": [{"name": "render", "input": {"scale": 2}},
                                              {"name": "move", "input": {"device": "M1"}, "id": "mine"}]},
        {"tool_calls": [{"name": "render"}]},
        '{"done": true}',
        {"plan": {}},
        "not json",
        {"error": "scripted failure"}])
    tool_req = ModelRequest(system="s", messages=[Message("user", "go")], tools=TOOLS)
    r1 = c.complete(tool_req)
    assert r1.ok and r1.text == "Rendering." and r1.data is None and r1.stop_reason == "tool_use"
    assert r1.tool_calls == [ToolCall("call_1", "render", {"scale": 2}), ToolCall("mine", "move", {"device": "M1"})]
    assert c.complete(tool_req).tool_calls == [ToolCall("call_3", "render", {})]
    plain = ModelRequest(system="s", messages=[Message("user", "go")])
    assert c.complete(plain).data == {"done": True}
    r4 = c.complete(plain)
    assert r4.text == '{"plan": {}}' and r4.data == {"plan": {}}
    r5 = c.complete(plain)
    assert not r5.ok and r5.error == "no JSON object in the reply"
    assert c.complete(plain).error == "scripted failure"
    assert c.complete(plain).data == {}                          # list exhausted: the default reply
    assert len(c.calls) == 7 and c.calls[0] is tool_req
    fn = ScriptedClient(fn=lambda req: {"echo": req.messages[-1].text})
    assert fn.complete(ModelRequest(system="", messages=[Message("user", "hi")])).data == {"echo": "hi"}


# ------------------------------------------------------------------------------------------- cache
def test_cache_hit_miss_and_modes(tmp_path):
    inner = ScriptedClient(replies=['{"a": 1}', '{"a": 2}', '{"a": 3}', "no json", '{"a": 5}'])
    cache = tmp_path / "cache"
    c = CachedClient(inner, cache)
    req = ModelRequest(system="s", messages=[Message("user", "same")], tag="t")
    r1, r2 = c.complete(req), c.complete(req)
    assert (r1.cached, r2.cached) == (False, True) and r1.data == r2.data == {"a": 1} and len(inner.calls) == 1
    files = list(cache.glob("*.json"))
    assert len(files) == 1 and files[0].name.startswith("scripted__scripted__")
    stored = json.loads(files[0].read_text())
    assert stored["request"]["fingerprint"] == req.fingerprint() and stored["cached"] is False
    # another sample of the same prompt is a miss
    assert c.complete(ModelRequest(system="s", messages=[Message("user", "same")], sample=1)).data == {"a": 2}
    # read mode: hit replays, a miss is an error and makes no call
    ro = CachedClient(inner, cache, mode="read")
    assert ro.complete(req).cached
    miss = ro.complete(ModelRequest(system="s", messages=[Message("user", "new")]))
    assert not miss.ok and "cache miss" in miss.error and len(inner.calls) == 2
    # write mode always calls and overwrites; off passes through and stores nothing
    wr = CachedClient(inner, cache, mode="write")
    assert wr.complete(req).data == {"a": 3} and c.complete(req).data == {"a": 3}
    n = len(list(cache.glob("*.json")))
    # a failed reply is not stored
    bad = c.complete(ModelRequest(system="s", messages=[Message("user", "fails")]))
    assert not bad.ok and len(list(cache.glob("*.json"))) == n
    off = CachedClient(inner, cache, mode="off")
    assert off.complete(ModelRequest(system="s", messages=[Message("user", "x")])).data == {"a": 5}
    assert len(list(cache.glob("*.json"))) == n and not list(cache.glob("*.lock")) and not list(cache.glob("*.tmp"))


def test_cache_round_trips_tool_calls(tmp_path, png):
    inner = ScriptedClient(replies=[{"text": "Rendering.",
                                     "tool_calls": [{"name": "render", "input": {"scale": 2}, "id": "toolu_7"}]}])
    c = CachedClient(inner, tmp_path / "c")
    req = ModelRequest(system="s", messages=_conversation(png), tools=TOOLS)
    r1, r2 = c.complete(req), c.complete(req)
    assert not r1.cached and r2.cached and len(inner.calls) == 1
    assert r2.tool_calls == [ToolCall("toolu_7", "render", {"scale": 2})] and isinstance(r2.tool_calls[0], ToolCall)
    assert r2.stop_reason == "tool_use" and r2.text == "Rendering."
    assert json.loads(next((tmp_path / "c").glob("*.json")).read_text())["request"]["tools"] == ["render", "move"]


def test_cache_inflight_lock_and_stale_lock(tmp_path):
    class Slow(ScriptedClient):
        def complete(self, req):
            time.sleep(0.4)
            return super().complete(req)
    slow = Slow(replies=['{"a": 1}', '{"a": 2}'])
    cc = CachedClient(slow, tmp_path / "d", poll=0.05)
    req = ModelRequest(system="s", messages=[Message("user", "same")])
    out = []
    ts = [threading.Thread(target=lambda: out.append(cc.complete(req))) for _ in range(3)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len(slow.calls) == 1 and [o.data for o in out] == [{"a": 1}] * 3
    # a lock whose holder died long ago is ignored
    inner = ScriptedClient(replies=['{"b": 1}'])
    c2 = CachedClient(inner, tmp_path / "e", lock_wait=1.0, poll=0.05)
    req2 = ModelRequest(system="s", messages=[Message("user", "stale")])
    lock = c2.path(req2).with_suffix(".lock")
    lock.write_text("12345\n")
    old = time.time() - 3600
    os.utime(lock, (old, old))
    t0 = time.monotonic()
    assert c2.complete(req2).data == {"b": 1} and time.monotonic() - t0 < 1.0


def test_cache_dir_from_environment(tmp_path, monkeypatch):
    with pytest.raises(ValueError):
        CachedClient(ScriptedClient(), None)
    monkeypatch.setenv("N2S_CACHE_DIR", str(tmp_path / "envcache"))
    c = CachedClient(ScriptedClient(replies=['{"z": 1}']))
    c.complete(ModelRequest(system="s", messages=[Message("user", "x")]))
    assert c.dir == tmp_path / "envcache" and len(list(c.dir.glob("*.json"))) == 1


# ------------------------------------------------------------------------------------------- ledger
def test_ledger_lines(tmp_path, png):
    inner = ScriptedClient(replies=['{"a": 1}', {"text": "t", "tool_calls": [{"name": "render"}]}, "no json"])
    ledger = tmp_path / "logs" / "ledger.jsonl"
    c = LedgerClient(CachedClient(inner, tmp_path / "cache"), ledger, profile="scripted")
    req = ModelRequest(system="s", messages=[Message("user", "go", [str(png)])], tag="plan:inv", meta={"cid": "inv"})
    c.complete(req)
    c.complete(req)                                              # replay
    c.complete(ModelRequest(system="s", messages=_conversation(png), tools=TOOLS, tag="agent"))
    c.complete(ModelRequest(system="s", messages=[Message("user", "bad")], tag="bad"))
    lines = read_ledger(ledger)
    assert len(lines) == 4 and len(ledger.read_text().splitlines()) == 4
    first = lines[0]
    for k in ("time", "profile", "provider", "model", "tag", "input_tokens", "output_tokens", "cache_read",
              "cache_write", "turns", "latency_s", "cost_usd", "cached", "ok", "error", "fingerprint", "n_images",
              "n_tools", "n_tool_calls", "meta"):
        assert k in first, k
    assert (first["profile"], first["provider"], first["tag"], first["meta"]) == ("scripted", "scripted", "plan:inv",
                                                                                  {"cid": "inv"})
    assert first["turns"] == 1 and first["n_images"] == 1 and first["cost_usd"] == 0.0
    assert [ln["cached"] for ln in lines] == [False, True, False, False]
    assert (lines[2]["n_tools"], lines[2]["n_tool_calls"], lines[2]["n_images"]) == (2, 1, 1)
    assert lines[3]["ok"] is False and "no JSON" in lines[3]["error"]
    assert first["fingerprint"] == req.fingerprint()[:16]


def test_ledger_records_claude_code_usage(tmp_path):
    class Fixed(ScriptedClient):
        def complete(self, req):
            return ModelResponse('{"x": 1}', "claude_code", "claude-opus-5-5", data={"x": 1},
                                 usage={"input_tokens": 120, "output_tokens": 30, "cache_read": 7, "cache_write": 4,
                                        "turns": 5},
                                 cost_usd=0.0123, latency_s=12.3456, raw={"duration_api_ms": 9876})
    c = LedgerClient(Fixed(), tmp_path / "l.jsonl", "claude-code-opus")
    c.complete(ModelRequest(system="s", messages=[Message("user", "x")]))
    (ln,) = read_ledger(tmp_path / "l.jsonl")
    assert (ln["input_tokens"], ln["output_tokens"], ln["cache_read"], ln["cache_write"], ln["turns"]) == \
        (120, 30, 7, 4, 5)
    assert ln["latency_s"] == 12.346 and ln["duration_api_s"] == 9.876 and ln["cost_usd"] == 0.0123


# ------------------------------------------------------------------------------------------- profiles
def test_repository_profiles_and_default():
    cfg = load_config()
    assert cfg["default"] == "claude-code-opus"
    names = profiles(cfg)
    assert {"claude-code-opus", "anthropic-opus", "openai-compat-proxy", "deepseek-chat", "scripted"} <= set(names)
    for name in names:                                           # every profile builds (no key needed to build)
        c = get_client(name)
        assert c.provider in ("claude_code", "anthropic", "openai_compat", "scripted")
    for name, prof in cfg["profiles"].items():                   # keys are referenced only by variable name
        assert not ({"api_key", "key", "token", "secret", "password"} & set(prof)), name
    c = get_client()
    assert isinstance(c, ClaudeCodeClient) and c.model == "claude-opus-5-5" and c.max_turns == 8
    assert c.cli == "/nonexistent/claude-for-tests"              # $N2S_CLAUDE_CLI


def test_profile_env_override_and_precedence(monkeypatch):
    monkeypatch.setenv("N2S_MODEL_PROFILE", "anthropic-opus")
    assert resolve_profile() == "anthropic-opus"
    assert isinstance(get_client(), AnthropicClient)
    assert isinstance(get_client("scripted"), ScriptedClient)    # an explicit argument wins
    monkeypatch.setenv("N2S_MODEL_PROFILE", "deepseek-chat")
    c = get_client()
    assert isinstance(c, OpenAICompatClient) and c.base_url == "https://api.deepseek.com" and not c.vision
    c = get_client("openai-compat-proxy", model="gpt-5.5")      # same endpoint, another model
    assert c.model == "gpt-5.5" and c.base_url == ""             # URL comes from $OPENAI_BASE_URL at call time
    monkeypatch.setenv("OPENAI_BASE_URL", "https://proxy.invalid/v1/")
    assert c.base_url == "https://proxy.invalid/v1"


def test_inline_specs_custom_config_and_errors(tmp_path, monkeypatch):
    c = get_client("anthropic:claude-opus-5-5")
    assert isinstance(c, AnthropicClient) and c.model == "claude-opus-5-5"
    c = get_client("openai_compat:deepseek-chat@https://api.deepseek.com/v1")
    assert c.base_url == "https://api.deepseek.com/v1"
    assert get_client("claude_code:sonnet").model == "sonnet"
    with pytest.raises(ValueError, match="unknown model profile"):
        get_client("no-such-profile")
    with pytest.raises(ValueError, match="unknown provider"):
        get_client("nope:model")
    with pytest.raises(ValueError, match="base_url"):
        get_client("openai_compat:model")
    with pytest.raises(ValueError, match="secret"):
        make_provider("anthropic", "m", api_key="sk-oops")
    with pytest.raises(ValueError, match="does not take"):
        make_provider("anthropic", "m", max_turn=3)
    toml = tmp_path / "models.toml"
    toml.write_text('default = "mine"\n\n[profiles.mine]\nprovider = "scripted"\nmodel = "mine-model"\n\n'
                    '[profiles.leaky]\nprovider = "openai_compat"\nmodel = "m"\nbase_url = "https://x.invalid"\n'
                    'token = "abc"\n')
    monkeypatch.setenv("N2S_MODELS", str(toml))
    assert profiles() == ["leaky", "mine"]
    c = get_client()
    assert isinstance(c, ScriptedClient) and c.model == "mine-model"
    with pytest.raises(ValueError, match="secret"):
        get_client("leaky")
    monkeypatch.setenv("N2S_MODELS", str(tmp_path / "missing.toml"))
    with pytest.raises(FileNotFoundError):
        load_config()


def test_get_client_wraps_cache_and_ledger(tmp_path, monkeypatch):
    c = get_client("scripted", cache_dir=tmp_path / "c", ledger=tmp_path / "l.jsonl")
    assert isinstance(c, LedgerClient) and isinstance(c.inner, CachedClient) and c.profile == "scripted"
    assert c.describe()["cache"] == str(tmp_path / "c")
    c.complete(ModelRequest(system="s", messages=[Message("user", "x")]))
    assert len(read_ledger(tmp_path / "l.jsonl")) == 1 and len(list((tmp_path / "c").glob("*.json"))) == 1
    assert isinstance(get_client("scripted", cache_dir=tmp_path / "c", cache_mode="off"), ScriptedClient)
    monkeypatch.setenv("N2S_CACHE_DIR", str(tmp_path / "envc"))
    monkeypatch.setenv("N2S_CACHE_MODE", "read")
    monkeypatch.setenv("N2S_MODEL_LEDGER", str(tmp_path / "envl.jsonl"))
    c = get_client("scripted")
    assert isinstance(c, LedgerClient) and c.inner.mode == "read" and c.inner.dir == tmp_path / "envc"
    with pytest.raises(ValueError):
        get_client("scripted", cache_mode="sometimes")


# ------------------------------------------------------------------------------------------- Claude Code: command
def _cli_result(result: str, **over) -> str:
    d = {"type": "result", "subtype": "success", "is_error": False, "result": result, "num_turns": 7,
         "duration_ms": 8100, "duration_api_ms": 7900, "total_cost_usd": 0.12, "session_id": "sess",
         "stop_reason": "end_turn",
         "usage": {"input_tokens": 10, "output_tokens": 5, "cache_read_input_tokens": 3,
                   "cache_creation_input_tokens": 2}}
    d.update(over)
    return json.dumps(d)


class FakePopen:
    """subprocess.Popen stand-in: records the call, reads the prompt from the stdin pipe and writes a canned stdout
    into the stdout pipe when waited for (run_process passes pipe file descriptors and waits for the leader)."""
    seen: list = []
    stdout_text = ""
    returncode_value = 0
    on_call = None

    def __init__(self, cmd, stdin=None, stdout=None, stderr=None, cwd=None, env=None, start_new_session=False,
                 creationflags=0):
        self.cmd, self.cwd, self.env = list(cmd), cwd, env
        self.start_new_session = start_new_session
        self.pid = 999999
        self.returncode = None
        self._fds = [os.dup(stdin), os.dup(stdout), os.dup(stderr)]      # the caller closes its copies
        self.rec = {"cmd": self.cmd, "cwd": cwd, "env": env, "start_new_session": start_new_session}
        if FakePopen.on_call:
            self.rec.update(FakePopen.on_call(self) or {})
        FakePopen.seen.append(self.rec)

    def wait(self, timeout=None):
        if self.returncode is None:
            fin, fout, ferr = self._fds
            chunks = []
            while True:
                b = os.read(fin, 65536)
                if not b:
                    break
                chunks.append(b)
            self.rec["stdin"], self.rec["timeout"] = b"".join(chunks).decode(), timeout
            os.write(fout, FakePopen.stdout_text.encode())
            for fd in self._fds:
                os.close(fd)
            self.returncode = FakePopen.returncode_value
        return self.returncode


@pytest.fixture
def fake_popen(monkeypatch):
    FakePopen.seen, FakePopen.stdout_text, FakePopen.returncode_value, FakePopen.on_call = [], "", 0, None
    monkeypatch.setattr(providers.subprocess, "Popen", FakePopen)
    monkeypatch.setattr(providers.os, "killpg", lambda pgid, sig: None)   # the fake process has no group
    return FakePopen


def test_claude_code_complete_command_and_parsing(fake_popen, png, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY)
    fake_popen.on_call = lambda p: {"copied": sorted(x.name for x in Path(p.cwd).iterdir())}
    fake_popen.stdout_text = _cli_result('Looks fine.\n```json\n{"ok": true}\n```')
    c = ClaudeCodeClient(model="claude-opus-5-5", cli="/opt/claude", max_turns=8, timeout=60, effort="high")
    r = c.complete(ModelRequest(system="You draw schematics.",
                                messages=[Message("user", "look", [str(png)]), Message("assistant", "seen"),
                                          Message("user", "and this", [PNG])]))
    (call,) = fake_popen.seen
    assert call["cmd"] == ["/opt/claude", "-p", "--output-format", "json", "--model", "claude-opus-5-5",
                           "--system-prompt", "You draw schematics.", "--max-turns", "8", "--effort", "high",
                           "--tools", "Read", "--allowedTools", "Read(./**)", "--no-session-persistence"]
    assert call["copied"] == ["img_01.png", "img_02.png"] and call["start_new_session"] is True
    assert call["timeout"] == 60
    stdin = call["stdin"]
    assert stdin.startswith("look") and "[previous assistant reply]\nseen" in stdin and "img_02.png" in stdin
    assert stdin.endswith("Return your final answer as ONE JSON object (you may wrap it in ```json fences).")
    assert "look" not in " ".join(call["cmd"])                   # the prompt never goes on the command line
    assert "ANTHROPIC_API_KEY" not in call["env"]                # subscription, not API billing
    assert not Path(call["cwd"]).exists()                        # the private work directory is removed
    assert r.ok and r.data == {"ok": True} and r.text.startswith("Looks fine.")
    assert r.usage == {"input_tokens": 10, "output_tokens": 5, "cache_read": 3, "cache_write": 2, "turns": 7}
    assert r.turns == 7 and r.cost_usd == 0.12 and r.stop_reason == "end_turn"
    assert r.raw["duration_ms"] == 8100 and r.raw["duration_api_ms"] == 7900 and r.raw["session_id"] == "sess"

    # a plain request: no built-in tools at all; tools in a request are refused (they go through run_agent)
    fake_popen.stdout_text = _cli_result('{"plain": 1}')
    r = ClaudeCodeClient(model="sonnet", cli="/opt/claude").complete(
        ModelRequest(system="", messages=[Message("user", "hi")], json_output=True))
    assert fake_popen.seen[-1]["cmd"] == ["/opt/claude", "-p", "--output-format", "json", "--model", "sonnet",
                                          "--tools", "", "--no-session-persistence"]
    assert r.data == {"plain": 1}
    n = len(fake_popen.seen)
    r = c.complete(ModelRequest(system="s", messages=[Message("user", "x")], tools=TOOLS))
    assert not r.ok and "run_agent" in r.error and len(fake_popen.seen) == n


def test_claude_code_run_agent_command(fake_popen, tmp_path):
    def capture(p):
        cfg = Path(p.cmd[p.cmd.index("--mcp-config") + 1])
        return {"cfg": cfg, "mcp": json.loads(cfg.read_text())}
    fake_popen.on_call = capture
    fake_popen.stdout_text = _cli_result('Done.\n```json\n{"accepted": true}\n```', num_turns=12)
    c = ClaudeCodeClient(model="claude-opus-5-5", cli="/opt/claude", timeout=900, permission_mode="dontAsk",
                         extra_args=["--fallback-model", "sonnet"])
    mcp = {"mcpServers": {"n2s": {"command": "python", "args": ["-m", "n2s.mcp_server"]}}}
    r = c.run_agent("Draw it.", "You are an analog engineer.", mcp, ["mcp__n2s__render", "Read(/job/**)"],
                    tmp_path, max_turns=12)
    call = fake_popen.seen[-1]
    assert call["cmd"] == ["/opt/claude", "-p", "--output-format", "json", "--model", "claude-opus-5-5",
                           "--system-prompt", "You are an analog engineer.", "--max-turns", "12",
                           "--mcp-config", str(call["cfg"]), "--strict-mcp-config", "--tools", "Read",
                           "--allowedTools", "mcp__n2s__render", "Read(/job/**)", "--permission-mode", "dontAsk",
                           "--no-session-persistence", "--fallback-model", "sonnet"]
    assert call["mcp"] == mcp and not call["cfg"].exists()       # private temp file, removed after the run
    assert call["stdin"] == "Draw it." and call["cwd"] == str(tmp_path) and call["timeout"] == 900
    assert r.ok and r.data == {"accepted": True} and r.turns == 12
    # an MCP config given as a path is passed through; the round-6 deny list when not restricting with --tools
    cfg = tmp_path / "mcp.json"
    cfg.write_text(json.dumps(mcp))
    fake_popen.on_call = None
    fake_popen.stdout_text = _cli_result("All done.")
    c6 = ClaudeCodeClient(cli="/opt/claude", restrict_tools=False, persist_session=True, system_mode="append")
    r = c6.run_agent("x", "extra rules", str(cfg), ["mcp__n2s__*"], None, max_turns=None, timeout=30)
    cmd = fake_popen.seen[-1]["cmd"]
    assert cmd == ["/opt/claude", "-p", "--output-format", "json", "--model", "claude-opus-5-5",
                   "--append-system-prompt", "extra rules", "--mcp-config", str(cfg), "--strict-mcp-config",
                   "--allowedTools", "mcp__n2s__*",
                   "--disallowedTools", ",".join(providers.CC_DENIED + ("Read",))]
    assert fake_popen.seen[-1]["timeout"] == 30 and r.ok and r.data is None and r.text == "All done."


def test_claude_code_profile_options(fake_popen):
    fake_popen.stdout_text = _cli_result('{"a": 1}')
    c = make_provider("claude_code", "claude-opus-5-5", cli="/opt/claude", max_turns=4,
                      mcp_config={"mcpServers": {}}, strict_mcp_config=True, allowed_tools=["mcp__n2s__*"],
                      disallowed_tools=["WebSearch"])
    c.complete(ModelRequest(system="s", messages=[Message("user", "x")]))
    cmd = fake_popen.seen[-1]["cmd"]
    i = cmd.index("--mcp-config")
    assert cmd[:i] == ["/opt/claude", "-p", "--output-format", "json", "--model", "claude-opus-5-5",
                       "--system-prompt", "s", "--max-turns", "4"]
    assert cmd[i + 2:] == ["--strict-mcp-config", "--tools", "", "--allowedTools", "mcp__n2s__*",
                           "--disallowedTools", "WebSearch", "--no-session-persistence"]


@pytest.mark.parametrize("stdout,rc,expect", [
    (_cli_result("stopped", subtype="error_max_turns", is_error=True), 0, "error_max_turns"),
    (_cli_result('{"x": 1}'), 1, "rc=1"),
    ("Error: not logged in\n", 1, "claude CLI rc=1"),
    ("", 0, "claude CLI rc=0"),
])
def test_claude_code_errors(fake_popen, stdout, rc, expect):
    fake_popen.stdout_text, fake_popen.returncode_value = stdout, rc
    r = ClaudeCodeClient(cli="/opt/claude").complete(ModelRequest(system="s", messages=[Message("user", "x")]))
    assert not r.ok and expect in r.error


def test_claude_code_verbose_array_and_missing_cli(fake_popen, monkeypatch):
    events = [{"type": "system", "subtype": "init"}, {"type": "assistant", "message": {}},
              json.loads(_cli_result('{"v": 2}', num_turns=2))]
    fake_popen.stdout_text = "warning: something\n" + json.dumps(events)
    r = ClaudeCodeClient(cli="/opt/claude").complete(ModelRequest(system="s", messages=[Message("user", "x")]))
    assert r.ok and r.data == {"v": 2} and r.turns == 2

    def missing(*a, **kw):
        raise FileNotFoundError("claude")
    monkeypatch.setattr(providers.subprocess, "Popen", missing)
    r = ClaudeCodeClient().complete(ModelRequest(system="s", messages=[Message("user", "x")]))
    assert not r.ok and "not found" in r.error and "/nonexistent/claude-for-tests" in r.error


# ------------------------------------------------------------------------------------------- Claude Code: processes
def _alive(pid: int) -> bool:
    try:
        st = Path(f"/proc/{pid}/stat").read_text()
    except OSError:
        return False
    return st.rsplit(")", 1)[1].split()[0] not in ("Z", "X")


def _script(tmp_path: Path, name: str, body: str) -> str:
    p = tmp_path / name
    p.write_text(f"#!{sys.executable}\n" + body)
    p.chmod(p.stat().st_mode | stat.S_IXUSR)
    return str(p)


def _wait_for(pred, limit=5.0):
    t0 = time.monotonic()
    while time.monotonic() - t0 < limit:
        if pred():
            return True
        time.sleep(0.05)
    return pred()


@pytest.mark.skipif(os.name != "posix" or not Path("/proc").exists(), reason="POSIX process groups and /proc")
def test_claude_code_real_process_stdin_and_cleanup(tmp_path):
    """A stand-in CLI reads the prompt on stdin and answers JSON; a helper it leaves behind is terminated."""
    out = tmp_path / "seen.json"
    cli = _script(tmp_path, "fake_claude", f"""
import json, subprocess, sys
child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
prompt = sys.stdin.read()
open({str(out)!r}, "w").write(json.dumps({{"argv": sys.argv[1:], "stdin": prompt, "child": child.pid}}))
print(json.dumps({{"type": "result", "subtype": "success", "is_error": False, "result": '{{"echo": 1}}',
                   "num_turns": 1, "usage": {{"input_tokens": 1, "output_tokens": 1}}}}))
""")
    r = ClaudeCodeClient(cli=cli, timeout=30).complete(ModelRequest(system="sys", messages=[Message("user", "PROMPT")]))
    seen = json.loads(out.read_text())
    assert r.ok and r.data == {"echo": 1} and seen["stdin"].startswith("PROMPT") and "PROMPT" not in seen["argv"]
    assert _wait_for(lambda: not _alive(seen["child"])), "leftover child still running"


@pytest.mark.skipif(os.name != "posix" or not Path("/proc").exists(), reason="POSIX process groups and /proc")
def test_claude_code_timeout_kills_process_group(tmp_path):
    """On timeout the group gets SIGTERM first; a CLI that ignores it (and its child) gets SIGKILL after the grace."""
    pids, terms = tmp_path / "pids", tmp_path / "terms"
    cli = _script(tmp_path, "stuck_claude", f"""
import os, signal, subprocess, sys, time
def on_term(sig, frame):
    open({str(terms)!r}, "a").write("term\\n")
signal.signal(signal.SIGTERM, on_term)
IGNORE = "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)"
child = subprocess.Popen([sys.executable, "-c", IGNORE], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
open({str(pids)!r}, "w").write(f"{{os.getpid()}} {{child.pid}}")
while True:
    time.sleep(0.05)
""")
    c = ClaudeCodeClient(cli=cli, timeout=1.5, kill_grace=0.5)
    t0 = time.monotonic()
    r = c.complete(ModelRequest(system="s", messages=[Message("user", "x")]))
    dt = time.monotonic() - t0
    assert not r.ok and "timeout after 1.5s" in r.error and r.raw.get("timed_out")
    assert dt < 10
    leader, child = (int(x) for x in pids.read_text().split())
    assert terms.read_text().startswith("term")                  # SIGTERM came first
    assert not _alive(leader)
    assert _wait_for(lambda: not _alive(child)), "child survived the group kill"


# ------------------------------------------------------------------------------------------- Anthropic API
def test_anthropic_request_body_and_reply(monkeypatch, png, key):
    seen = []
    monkeypatch.setattr(urllib.request, "urlopen", _fake_urlopen(seen, {
        "id": "msg_1", "content": [{"type": "text", "text": "Moving M1."},
                                   {"type": "tool_use", "id": "toolu_9", "name": "move",
                                    "input": {"device": "M1", "dx": -1}}],
        "stop_reason": "tool_use",
        "usage": {"input_tokens": 1000, "output_tokens": 200, "cache_read_input_tokens": 100}}))
    c = AnthropicClient(model="claude-opus-5-5", api_key_env=key, timeout=42)
    r = c.complete(ModelRequest(system="sys", messages=_conversation(png), tools=TOOLS, temperature=0.3,
                                max_tokens=777))
    (call,) = seen
    assert call["url"] == "https://api.anthropic.com/v1/messages" and call["method"] == "POST"
    assert call["timeout"] == 42
    assert call["headers"]["x-api-key"] == FAKE_KEY and call["headers"]["anthropic-version"] == "2023-06-01"
    assert call["headers"]["content-type"] == "application/json"
    body = call["body"]
    assert (body["model"], body["max_tokens"], body["system"], body["temperature"]) == \
        ("claude-opus-5-5", 777, "sys", 0.3)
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
    assert r.ok and r.text == "Moving M1." and r.data is None
    assert r.tool_calls == [ToolCall("toolu_9", "move", {"device": "M1", "dx": -1})] and r.stop_reason == "tool_use"
    assert r.usage == {"input_tokens": 1000, "output_tokens": 200, "cache_read": 100, "cache_write": 0, "turns": 1}
    assert r.cost_usd == price("claude-opus-5-5", r.usage) == round((1000 * 5 + 200 * 25 + 100 * 0.5) / 1e6, 6)
    assert FAKE_KEY not in json.dumps(r.to_dict()) and FAKE_KEY not in json.dumps(c.describe())


def test_anthropic_plain_image_request_bytes_and_json(monkeypatch, key):
    seen = []
    monkeypatch.setattr(urllib.request, "urlopen", _fake_urlopen(seen, {
        "content": [{"type": "text", "text": '{"plan": {"rows": 2}}'}], "stop_reason": "end_turn", "usage": {}}))
    r = AnthropicClient(api_key_env=key, base_url="https://gw.invalid/", prices=[1, 2]).complete(
        ModelRequest(system="", messages=[Message("user", "look", [PNG])]))
    assert seen[0]["url"] == "https://gw.invalid/v1/messages" and "system" not in seen[0]["body"]
    assert "tools" not in seen[0]["body"] and "temperature" not in seen[0]["body"]
    assert seen[0]["body"]["messages"] == [{"role": "user", "content": [IMG_ANTHROPIC, {"type": "text",
                                                                                         "text": "look"}]}]
    assert r.ok and r.data == {"plan": {"rows": 2}} and r.cost_usd == 0.0


def test_api_key_missing_retries_and_redaction(monkeypatch, key, tmp_path):
    req = ModelRequest(system="s", messages=[Message("user", "x")])
    r = AnthropicClient(api_key_env="N2S_TEST_UNSET_KEY").complete(req)     # urlopen would fail the test
    assert not r.ok and r.error == "environment variable N2S_TEST_UNSET_KEY not set"
    # transient errors are retried with backoff; the final reply is used
    seen, sleeps = [], []
    monkeypatch.setattr(urllib.request, "urlopen", _fake_urlopen(
        seen, _http_error(529, "overloaded"), urllib.error.URLError("reset"),
        {"content": [{"type": "text", "text": '{"ok": 1}'}], "usage": {"input_tokens": 3, "output_tokens": 1}}))
    c = AnthropicClient(api_key_env=key, retries=2, backoff=0.5)
    c._sleep = sleeps.append
    r = c.complete(req)
    assert r.ok and r.data == {"ok": 1} and len(seen) == 3 and sleeps == [0.5, 1.0]
    # an auth error is not retried, and a key echoed in the error body is redacted everywhere
    seen.clear()
    monkeypatch.setattr(urllib.request, "urlopen", _fake_urlopen(
        seen, _http_error(401, f'{{"error": "invalid x-api-key {FAKE_KEY}"}}')))
    led = LedgerClient(c, tmp_path / "l.jsonl", "anthropic-opus")
    r = led.complete(req)
    assert not r.ok and len(seen) == 1 and "HTTP 401" in r.error and FAKE_KEY not in r.error and "***" in r.error
    assert FAKE_KEY not in (tmp_path / "l.jsonl").read_text()


# ------------------------------------------------------------------------------------------- OpenAI-compatible API
def test_openai_compat_request_body_and_tool_calls(monkeypatch, png, key):
    seen = []
    monkeypatch.setattr(urllib.request, "urlopen", _fake_urlopen(seen, {
        "choices": [{"message": {"content": None, "tool_calls": [
            {"id": "call_a", "type": "function",
             "function": {"name": "move", "arguments": json.dumps({"device": "M2", "dx": 3})}},
            {"id": "call_b", "type": "function", "function": {"name": "render", "arguments": "{not json"}}]},
            "finish_reason": "tool_calls"}],
        "usage": {"prompt_tokens": 50, "completion_tokens": 9, "prompt_tokens_details": {"cached_tokens": 20}}}))
    c = OpenAICompatClient("deepseek-chat", "https://example.invalid/v1/", api_key_env=key, vision=True,
                           extra_body={"top_p": 0.9})
    r = c.complete(ModelRequest(system="s", messages=_conversation(png), tools=TOOLS, temperature=0.0))
    (call,) = seen
    assert call["url"] == "https://example.invalid/v1/chat/completions"
    assert call["headers"]["authorization"] == f"Bearer {FAKE_KEY}"
    body = call["body"]
    assert (body["model"], body["max_tokens"], body["temperature"], body["top_p"]) == ("deepseek-chat", 16000, 0.0,
                                                                                       0.9)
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
    assert r.ok and r.text == "" and r.data is None and r.stop_reason == "tool_calls"
    assert r.tool_calls == [ToolCall("call_a", "move", {"device": "M2", "dx": 3}),
                            ToolCall("call_b", "render", {"_raw": "{not json"})]
    assert r.usage == {"input_tokens": 50, "output_tokens": 9, "cache_read": 20, "cache_write": 0, "turns": 1}


def test_openai_compat_base_url_env_text_only_and_content_parts(monkeypatch, key):
    seen = []
    monkeypatch.setattr(urllib.request, "urlopen", _fake_urlopen(seen, {
        "choices": [{"message": {"content": [{"type": "text", "text": '{"done": '}, {"type": "text", "text": "true}"}]},
                     "finish_reason": "stop"}], "usage": {}}))
    c = OpenAICompatClient("gpt-5.5", base_url_env="N2S_TEST_BASE_URL", api_key_env=key, vision=False,
                           max_tokens_key="max_completion_tokens")
    req = ModelRequest(system="s", messages=[Message("user", "look", [PNG])], max_tokens=99)
    r = c.complete(req)
    assert not r.ok and "N2S_TEST_BASE_URL" in r.error and not seen     # no URL configured: no call
    monkeypatch.setenv("N2S_TEST_BASE_URL", "https://proxy.invalid/v1")
    r = c.complete(req)
    body = seen[0]["body"]
    assert seen[0]["url"] == "https://proxy.invalid/v1/chat/completions"
    assert body["max_completion_tokens"] == 99 and "max_tokens" not in body
    assert body["messages"][1] == {"role": "user", "content": "look\n[images omitted: text-only model]"}
    assert r.ok and r.data == {"done": True} and r.stop_reason == "stop"


# ------------------------------------------------------------------------------------------- round-2 adapter
def test_request_from_chat_and_chat_result(png):
    msgs = [{"role": "system", "content": "Be terse."},
            {"role": "user", "content": [{"type": "text", "text": "Read this"}, IMG_OPENAI]},
            {"role": "assistant", "content": '{"a": 1}'},
            {"role": "user", "content": "again"}]
    req = request_from_chat(msgs, temperature=0.0, max_tokens=600, sample_id=2, tag="read")
    assert req.system == "Be terse." and [m.role for m in req.messages] == ["user", "assistant", "user"]
    assert req.messages[0].images == [PNG] and req.sample == 2 and not req.json_output
    assert req.messages[0].parts == [("text", "Read this"), ("image", PNG)] and req.messages[0].text == "Read this"
    same = ModelRequest(system="Be terse.",
                        messages=[Message("user", parts=[("text", "Read this"), ("image", str(png))]),
                                  Message("assistant", '{"a": 1}'), Message("user", "again")],
                        max_tokens=600, temperature=0.0, json_output=False, sample=2)
    assert req.fingerprint() == same.fingerprint()              # image bytes hash like the file holding them
    r = ScriptedClient(replies=['```json\n{"x": 1}\n```']).complete(req)
    out = chat_result(r)
    assert out["text"].startswith("```json") and out["usage"] == {"in": 0, "out": 0} and out["cached"] is False
    assert extract_json(out["text"]) == {"x": 1}
    with pytest.raises(ValueError):
        request_from_chat([{"role": "user", "content": [{"type": "image_url",
                                                         "image_url": {"url": "https://x.invalid/a.png"}}]}])


# ------------------------------------------------------------------------------------------- review fixes
# 1. extract_json: a malformed answer never yields one of its nested objects
@pytest.mark.parametrize("text", [
    '{"devices": {"M1": {"x": 1}}, "nets": [1, 2,],}',                                  # trailing commas
    '```json\n{"plan": {"rows": 2}, // two rows\n "ok": true}\n```',                      # // comment in a fence
    "{'plan': {\"rows\": 2}}",                                                            # single-quoted keys
    '```json\n{"plan": {"rows": 2, "devices": {"M1": {"row": 0}}}, "labels": ["vout",],}\n```',
    '{"plan": {"rows": 2}, "labels": [',                                                  # truncated reply
])
def test_extract_json_rejects_malformed_outer_object(text):
    assert extract_json(text) is None


def test_extract_json_top_level_candidates():
    assert extract_json('a { stray brace. {"ok": 1}') == {"ok": 1}                       # a stray '{' is skipped
    assert extract_json('```json\n{bad,}\n```\nFixed: {"ok": 2}') == {"ok": 2}           # a later top-level object
    assert extract_json('{"plan": {"rows": 2}, "x": "}{"}') == {"plan": {"rows": 2}, "x": "}{"}
    assert extract_json('[{"a": 1}]') == {"a": 1}                                          # as in round 6


def test_malformed_plan_is_a_failed_call_and_not_cached(tmp_path):
    reply = '```json\n{"plan": {"rows": 2, "devices": {"M1": {"row": 0}}}, "labels": ["vout",],}\n```'
    c = CachedClient(ScriptedClient(replies=[reply]), tmp_path / "c")
    r = c.complete(ModelRequest(system="s", messages=[Message("user", "plan")]))
    assert not r.ok and r.data is None and r.error == "no JSON object in the reply"
    assert not list((tmp_path / "c").glob("*.json"))


# 2. an HTTP 200 reply with an error body (or without choices/content) is a failed call, never cached
def test_openai_http200_error_bodies(monkeypatch, key, tmp_path):
    seen, sleeps = [], []
    monkeypatch.setattr(urllib.request, "urlopen", _fake_urlopen(
        seen, {"error": {"message": "upstream rate limit", "type": "rate_limit"}},          # transient: retried
        {"choices": [{"error": {"code": 502, "message": "upstream died"}, "finish_reason": "error"}]},
        {"error": {"message": f"invalid key {FAKE_KEY}", "type": "invalid_request_error"}}))   # final: no retry
    oc = OpenAICompatClient("claude-opus-5-5", "https://proxy.invalid/v1", api_key_env=key, retries=4, backoff=0.5)
    oc._sleep = sleeps.append
    c = CachedClient(oc, tmp_path / "c")
    req = request_from_chat([{"role": "user", "content": "Describe the circuit."}])
    r = c.complete(req)
    assert not r.ok and "invalid_request_error" in r.error and FAKE_KEY not in r.error and "***" in r.error
    assert len(seen) == 3 and sleeps == [0.5, 1.0]
    assert not list((tmp_path / "c").glob("*.json"))
    for body, expect in [({"id": "x", "usage": {}}, "no 'choices'"), ({"choices": []}, "no 'choices'"),
                         ({"choices": [{"message": {"content": ""}, "finish_reason": "content_filter"}]},
                          "content filter"), (["not", "an", "object"], "not a JSON object")]:
        seen.clear()
        monkeypatch.setattr(urllib.request, "urlopen", _fake_urlopen(seen, body))
        r = c.complete(req)
        assert not r.ok and expect in r.error and len(seen) == 1, (body, r.error)
    assert not list((tmp_path / "c").glob("*.json"))


def test_anthropic_http200_error_bodies(monkeypatch, key):
    seen, sleeps = [], []
    monkeypatch.setattr(urllib.request, "urlopen", _fake_urlopen(
        seen, {"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}},
        {"content": [{"type": "text", "text": "fine"}], "stop_reason": "end_turn", "usage": {}}))
    c = AnthropicClient(api_key_env=key, retries=2, backoff=0.25)
    c._sleep = sleeps.append
    req = ModelRequest(system="", messages=[Message("user", "x")], json_output=False)
    r = c.complete(req)
    assert r.ok and r.text == "fine" and len(seen) == 2 and sleeps == [0.25]
    for body, expect in [({"type": "error", "error": {"type": "invalid_request_error", "message": "bad"}},
                          "invalid_request_error"),
                         ({"id": "msg_1", "usage": {}}, "no 'content'"),
                         ({"content": [], "stop_reason": "refusal", "stop_details": {"category": "cyber"}},
                          "refused")]:
        seen.clear()
        monkeypatch.setattr(urllib.request, "urlopen", _fake_urlopen(seen, body))
        r = c.complete(req)
        assert not r.ok and expect in r.error and len(seen) == 1, (body, r.error)


def test_empty_reply_is_returned_but_never_cached(monkeypatch, key, tmp_path):
    seen = []
    empty = {"choices": [{"message": {"content": ""}, "finish_reason": "stop"}], "usage": {}}
    monkeypatch.setattr(urllib.request, "urlopen", _fake_urlopen(seen, empty, empty))
    c = CachedClient(OpenAICompatClient("m", "https://proxy.invalid/v1", api_key_env=key), tmp_path / "c")
    req = request_from_chat([{"role": "user", "content": "x"}])
    r1, r2 = c.complete(req), c.complete(req)
    assert r1.ok and r1.text == "" and not r2.cached and len(seen) == 2
    assert not list((tmp_path / "c").glob("*.json"))


# 3. interleaved text and images keep their order through the round-2 adapter, in every provider and the hash
IMG_B = PNG + b"\x00"


def _data_part(b: bytes) -> dict:
    return {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(b).decode()}}


PAIRWISE = [{"role": "user", "content": [{"type": "text", "text": "JUDGE\n\nDrawing A:"}, _data_part(PNG),
                                         {"type": "text", "text": "Drawing B:"}, _data_part(IMG_B)]}]
EESCHEMATIC = [{"role": "user", "content": [_data_part(PNG), _data_part(IMG_B), {"type": "text", "text": "PROMPT"}]}]


def _order(content) -> list:
    out = []
    for blk in content:
        if blk["type"] == "text":
            out.append(blk["text"])
        else:
            data = blk["source"]["data"] if blk["type"] == "image" else blk["image_url"]["url"].split(",", 1)[1]
            out.append("IMG_A" if base64.b64decode(data) == PNG else "IMG_B")
    return out


def test_request_from_chat_keeps_interleaved_order(key):
    oc = OpenAICompatClient("m", "https://x.invalid/v1", api_key_env=key)
    an = AnthropicClient(api_key_env=key)
    pw, ee = request_from_chat(PAIRWISE), request_from_chat(EESCHEMATIC)
    for client, body_msg in ((oc, lambda b: b["messages"][0]), (an, lambda b: b["messages"][0])):
        assert _order(body_msg(client.build_body(pw))["content"]) == ["JUDGE\n\nDrawing A:", "IMG_A", "Drawing B:",
                                                                     "IMG_B"]
        assert _order(body_msg(client.build_body(ee))["content"]) == ["IMG_A", "IMG_B", "PROMPT"]
    # the order is part of the fingerprint: other orders of the same content are other cache entries
    regrouped = [{"role": "user", "content": [{"type": "text", "text": "JUDGE\n\nDrawing A:"},
                                              {"type": "text", "text": "Drawing B:"}, _data_part(PNG),
                                              _data_part(IMG_B)]}]
    text_first = [{"role": "user", "content": [{"type": "text", "text": "PROMPT"}, _data_part(PNG),
                                               _data_part(IMG_B)]}]
    fps = {request_from_chat(m).fingerprint() for m in (PAIRWISE, regrouped, EESCHEMATIC, text_first)}
    assert len(fps) == 4
    assert pw.messages[0].text == "JUDGE\n\nDrawing A:\nDrawing B:" and pw.messages[0].images == [PNG, IMG_B]
    assert pw.n_images() == 2
    # a text-only model keeps the text; an image-only message sends no empty Anthropic text block
    tonly = OpenAICompatClient("m", "https://x.invalid/v1", api_key_env=key, vision=False)
    assert tonly.build_body(pw)["messages"][0]["content"] == \
        "JUDGE\n\nDrawing A:\nDrawing B:\n[images omitted: text-only model]"
    only = request_from_chat([{"role": "user", "content": [_data_part(PNG)]}])
    assert only.messages[0].parts == [] and an.build_body(only)["messages"][0]["content"] == [IMG_ANTHROPIC]
    with pytest.raises(ValueError):
        request_from_chat([{"role": "system", "content": [{"type": "text", "text": "s"}, _data_part(PNG)]}])


def test_claude_code_prompt_keeps_interleaved_order(fake_popen):
    fake_popen.stdout_text = _cli_result('{"winner": "A"}')
    r = ClaudeCodeClient(cli="/opt/claude").complete(request_from_chat(PAIRWISE, ))
    stdin = fake_popen.seen[-1]["stdin"]
    marks = [stdin.index(t) for t in ("Drawing A:", "img_01.png", "Drawing B:", "img_02.png")]
    assert marks == sorted(marks) and r.ok and r.text == '{"winner": "A"}'
    assert fake_popen.seen[-1]["cmd"][fake_popen.seen[-1]["cmd"].index("--tools") + 1] == "Read"


def test_message_parts_validation():
    m = Message("user", parts=[["text", "A:"], ("image", PNG)])
    assert m.parts == [("text", "A:"), ("image", PNG)] and m.text == "A:" and m.images == [PNG]
    assert dataclasses.replace(m) == m                           # derived fields agree with the parts
    for bad in (dict(parts=[("video", b"x")]), dict(parts=[("text", 3)]), dict(text="other", parts=[("text", "a")]),
                dict(parts=[("text", "a")], tool_calls=[ToolCall("c", "n", {})])):
        with pytest.raises(ValueError):
            Message("user", **bad)


# 4./5. the CLI call waits for its leader, not for pipes a descendant inherited; an interrupted caller stops the group
@pytest.mark.skipif(os.name != "posix" or not Path("/proc").exists(), reason="POSIX process groups and /proc")
def test_claude_code_returns_when_leader_exits_despite_inherited_pipes(tmp_path):
    pids = tmp_path / "pids"
    cli = _script(tmp_path, "bg_claude", f"""
import json, subprocess, sys
child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])    # inherits stdout and stderr
open({str(pids)!r}, "w").write(str(child.pid))
sys.stdin.read()
print(json.dumps({{"type": "result", "subtype": "success", "is_error": False, "result": '{{"answer": 42}}',
                   "num_turns": 1, "usage": {{"input_tokens": 1, "output_tokens": 1}}}}), flush=True)
""")
    t0 = time.monotonic()
    r = ClaudeCodeClient(cli=cli, timeout=30, kill_grace=1).complete(
        ModelRequest(system="s", messages=[Message("user", "x")]))
    assert r.ok and r.data == {"answer": 42} and time.monotonic() - t0 < 10
    assert _wait_for(lambda: not _alive(int(pids.read_text()))), "leftover child still running"


@pytest.mark.skipif(os.name != "posix" or not Path("/proc").exists(), reason="POSIX process groups and /proc")
def test_run_process_abandons_a_pipe_held_outside_the_group(tmp_path):
    pids = tmp_path / "pids"
    cli = _script(tmp_path, "escaping_cli", f"""
import subprocess, sys
child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True)
open({str(pids)!r}, "w").write(str(child.pid))
print("done", flush=True)
""")
    try:
        t0 = time.monotonic()
        rc, out, err, timed_out = providers.run_process([cli], "", timeout=30, kill_grace=0.5, drain_grace=0.3)
        assert rc == 0 and out.strip() == "done" and not timed_out and time.monotonic() - t0 < 5
    finally:
        try:
            os.kill(int(pids.read_text()), 9)
        except (OSError, ValueError):
            pass


@pytest.mark.skipif(os.name != "posix" or not Path("/proc").exists(), reason="POSIX process groups and /proc")
def test_interrupted_caller_stops_the_cli_group(tmp_path):
    pids = tmp_path / "pids"
    cli = _script(tmp_path, "slow_claude", f"""
import os, subprocess, sys, time
child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
open({str(pids)!r}, "w").write(f"{{os.getpid()}} {{child.pid}}")
time.sleep(60)
""")
    caller = tmp_path / "caller.py"
    caller.write_text(f"""
import sys
sys.path.insert(0, {str(ROOT / "src")!r})
from n2s.model import ClaudeCodeClient, Message, ModelRequest
try:
    ClaudeCodeClient(cli={cli!r}, timeout=600, kill_grace=1).complete(
        ModelRequest(system="s", messages=[Message("user", "x")]))
except KeyboardInterrupt:
    sys.exit(3)
""")
    p = subprocess.Popen([sys.executable, str(caller)])
    try:
        assert _wait_for(lambda: pids.exists() and len(pids.read_text().split()) == 2, 15)
        leader, child = (int(x) for x in pids.read_text().split())
        os.kill(p.pid, 2)                                        # Ctrl-C: SIGINT reaches the caller only
        assert p.wait(timeout=20) == 3
        assert _wait_for(lambda: not _alive(leader) and not _alive(child)), "CLI group survived the interrupt"
    finally:
        if p.poll() is None:
            p.kill()


# 6. a lock holder that died never blocks the next caller; a live holder in another process is waited for
_LOCK_SCRIPT = """
import os, signal, sys, time
sys.path.insert(0, {src!r})
from n2s.model import CachedClient, Message, ModelRequest, ScriptedClient
class Inner(ScriptedClient):
    def complete(self, req):
        open({marker!r}, "w").write("holding")
        if {die!r}:
            os.kill(os.getpid(), signal.SIGKILL)
        time.sleep(1.0)
        return super().complete(req)
CachedClient(Inner(replies=['{{"from": "holder"}}']), {cache!r}).complete(
    ModelRequest(system="s", messages=[Message("user", "same")]))
"""


def _lock_holder(tmp_path, die: bool):
    marker = tmp_path / ("dead" if die else "live")
    code = _LOCK_SCRIPT.format(src=str(ROOT / "src"), marker=str(marker), die=die, cache=str(tmp_path / "c"))
    return subprocess.Popen([sys.executable, "-c", code]), marker


@pytest.mark.skipif(os.name != "posix", reason="SIGKILL")
def test_cache_lock_of_a_killed_holder_is_not_stale(tmp_path):
    p, marker = _lock_holder(tmp_path, die=True)
    assert p.wait(timeout=30) == -9 and marker.exists()
    assert len(list((tmp_path / "c").glob("*.lock"))) == 1          # left behind, but nobody holds it
    inner = ScriptedClient(replies=['{"from": "next"}'])
    t0 = time.monotonic()
    r = CachedClient(inner, tmp_path / "c", lock_wait=60, poll=0.05).complete(
        ModelRequest(system="s", messages=[Message("user", "same")]))
    assert r.data == {"from": "next"} and time.monotonic() - t0 < 2 and len(inner.calls) == 1
    assert not list((tmp_path / "c").glob("*.lock"))


def test_cache_waits_for_a_live_holder_in_another_process(tmp_path):
    p, marker = _lock_holder(tmp_path, die=False)
    try:
        assert _wait_for(marker.exists, 20)
        inner = ScriptedClient(replies=['{"from": "waiter"}'])
        r = CachedClient(inner, tmp_path / "c", lock_wait=60, poll=0.05).complete(
            ModelRequest(system="s", messages=[Message("user", "same")]))
        assert r.cached and r.data == {"from": "holder"} and not inner.calls
        assert p.wait(timeout=30) == 0
    finally:
        if p.poll() is None:
            p.kill()
    assert not list((tmp_path / "c").glob("*.lock"))


# ------------------------------------------------------------------------------------------- stdlib only
def test_model_layer_imports_only_stdlib():
    code = ("import sys; sys.path.insert(0, %r); before = set(sys.modules); import n2s.model; "
            "new = {m.split('.')[0] for m in set(sys.modules) - before}; "
            "bad = sorted(m for m in new if m not in sys.stdlib_module_names and m != 'n2s' and not m.startswith('_'));"
            "print(bad); sys.exit(1 if bad else 0)") % str(ROOT / "src")
    p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stdout + p.stderr
