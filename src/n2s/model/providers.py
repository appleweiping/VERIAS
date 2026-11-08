"""Model providers (round 6). Each turns a ModelRequest into one model call; none knows anything about circuits.

  ClaudeCodeClient    `claude -p` headless (Claude Code CLI on the user's subscription; no API key). Images are
                      passed as files the model opens with Claude Code's Read tool (the only tool allowed).
  AnthropicClient     Anthropic Messages API over HTTPS (key from an environment variable; images inline base64).
  OpenAICompatClient  any OpenAI-compatible /chat/completions endpoint (DeepSeek, OpenRouter, vLLM, a proxy).
  ScriptedClient      deterministic replies for tests and dry runs.
Wrappers: CachedClient (replay by request fingerprint) and LedgerClient (one JSONL line per call), in client.py.

Native tool calling (round 6b): AnthropicClient, OpenAICompatClient and ScriptedClient send `req.tools` and return the
model's `ToolCall`s; tool calls and results in the message history are serialized in each provider's own format.
Claude Code runs its own agent loop instead: `ClaudeCodeClient.run_agent` drives the tools of an MCP server.
"""
from __future__ import annotations

import base64
import json
import mimetypes
import os
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from .base import ModelClient, ModelRequest, ModelResponse, ToolCall, extract_json

# USD per million tokens (input, output, cache read, cache write); for reporting only, overridable in config.
PRICES = {
    "claude-opus-5-5": (5.0, 25.0, 0.5, 6.25),
    "claude-sonnet-5-5": (3.0, 15.0, 0.3, 3.75),
    "claude-haiku-5-5": (1.0, 5.0, 0.1, 1.25),
    "deepseek-chat": (0.27, 1.10, 0.07, 0.27),
    "deepseek-reasoner": (0.55, 2.19, 0.14, 0.55),
}


def price(model: str, usage: dict, table=None) -> float | None:
    p = (table or PRICES).get(model)
    if not p:
        return None
    i, o, cr, cw = p
    return round((usage.get("input_tokens", 0) * i + usage.get("output_tokens", 0) * o +
                  usage.get("cache_read", 0) * cr + usage.get("cache_write", 0) * cw) / 1e6, 6)


def _finish(resp: ModelResponse, req: ModelRequest) -> ModelResponse:
    if resp.error is None and req.json_output:
        resp.data = extract_json(resp.text)
        # round 6b: a turn of a tool-using conversation need not carry JSON (data may stay None)
        if resp.data is None and not (req.tools or resp.tool_calls):
            resp.error = "no JSON object in the reply"
    return resp


# ------------------------------------------------------------------------------------------------ Claude Code
# Claude Code built-in tools a headless call never gets (round 6); run_agent also denies Read unless allowed (6b).
_CC_DENIED = ("Bash", "Edit", "Write", "WebFetch", "WebSearch", "Task", "Agent", "Glob", "Grep", "NotebookEdit")


class ClaudeCodeClient(ModelClient):
    """One `claude -p` call per request. The system text replaces Claude Code's default system prompt; image files are
    copied into a private work directory and listed in the prompt; only the Read tool is allowed (to view them).
    `run_agent` (round 6b) instead lets Claude Code drive the tools of an MCP server in its own agent loop."""
    provider = "claude_code"

    def __init__(self, model: str = "claude-opus-5-5", cli: str | None = None, timeout: float = 900,
                 max_turns: int = 8, effort: str | None = None, extra_args=()):
        self.model = model
        self.cli = cli or os.environ.get("N2S_CLAUDE_CLI") or shutil.which("claude") or "claude"
        self.timeout = timeout
        self.max_turns = max_turns
        self.effort = effort
        self.extra_args = list(extra_args)

    def complete(self, req: ModelRequest) -> ModelResponse:
        if req.tools or any(m.tool_calls or m.tool_results for m in req.messages):   # round 6b: fail, never drop
            return ModelResponse("", self.provider, self.model,
                                 error="claude_code takes tools only through run_agent (an MCP server), not complete()")
        wd = Path(tempfile.mkdtemp(prefix="n2s_cc_"))
        try:
            parts = []
            imgs = []
            for m in req.messages:
                txt = m.text
                if m.images:
                    names = []
                    for k, p in enumerate(m.images):
                        dst = wd / f"img_{len(imgs) + 1:02d}{Path(p).suffix or '.png'}"
                        if not Path(p).exists():        # a failed call, never a crashed job
                            return ModelResponse("", self.provider, self.model, error=f"image not found: {p}")
                        shutil.copy2(p, dst)
                        imgs.append(dst)
                        names.append(str(dst))
                    txt += "\n\n[Images for this message - open each with the Read tool before answering:\n" + \
                           "\n".join(f"  {n}" for n in names) + "]"
                parts.append(txt if m.role == "user" else f"[previous assistant reply]\n{txt}")
            prompt = "\n\n".join(parts)
            if req.json_output:
                prompt += "\n\nReturn your final answer as ONE JSON object (you may wrap it in ```json fences)."
            # round 6b: the model opens the images one Read per turn (2 images took 3 turns), so a request with n
            # images gets at least n + 2 turns (every Read, the answer, one spare): EEschematic's wiring calls carry
            # up to 7 renders, which fill the profile's 8 turns with no spare; requests with <= 6 images are unchanged
            turns = max(int(self.max_turns), len(imgs) + 2)
            cmd = [self.cli, "-p", "--model", self.model, "--output-format", "json",
                   "--system-prompt", req.system, "--max-turns", str(turns),
                   # the model may read the files of THIS request only (its working directory: the images);
                   # benchmark references and everything else on the host are denied (round 6)
                   "--allowedTools", "Read(./**)",
                   "--disallowedTools", ",".join(_CC_DENIED),
                   ] + self.extra_args
            return _finish(self._run(cmd, prompt, wd, self.timeout), req)
        finally:
            shutil.rmtree(wd, ignore_errors=True)

    def run_agent(self, prompt: str, system: str, mcp_config: dict, allowed_tools: list[str], cwd,
                  max_turns: int = 40, timeout: int | None = None) -> ModelResponse:
        """Round 6b: one headless Claude Code agent run that calls the tools of the MCP server(s) in `mcp_config`
        ({"mcpServers": {...}}, written to a private temp file; --strict-mcp-config ignores every other MCP config).
        Only `allowed_tools` may run (e.g. "mcp__n2s__render"); Claude Code's built-in tools, Read included, are
        denied unless listed there. Returns the final result text (data = its JSON object, or None; never an error
        for a missing JSON object)."""
        allowed = [str(t) for t in allowed_tools]
        denied = [t for t in _CC_DENIED + ("Read",) if not any(a == t or a.startswith(t + "(") for a in allowed)]
        td = Path(tempfile.mkdtemp(prefix="n2s_cc_mcp_"))
        try:
            cfg = td / "mcp_config.json"
            cfg.write_text(json.dumps(mcp_config, indent=1), encoding="utf-8")
            cmd = [self.cli, "-p", "--model", self.model, "--output-format", "json",
                   "--system-prompt", system, "--max-turns", str(max_turns),
                   "--mcp-config", str(cfg), "--strict-mcp-config"]
            if allowed:
                cmd += ["--allowedTools", *allowed]
            if denied:
                cmd += ["--disallowedTools", ",".join(denied)]
            cmd += self.extra_args
            resp = self._run(cmd, prompt, cwd, timeout or self.timeout)
            resp.data = extract_json(resp.text)
            return resp
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def _run(self, cmd: list, prompt: str, cwd, timeout) -> ModelResponse:
        """One `claude -p` process (prompt on stdin) and its JSON result: usage, cost, result text, CLI errors.
        Shared by complete() and run_agent() (round 6b)."""
        env = dict(os.environ)
        if self.effort:
            env["CLAUDE_EFFORT"] = self.effort
        t0 = time.perf_counter()
        try:
            p = subprocess.run(cmd, input=prompt, cwd=None if cwd is None else str(cwd), env=env,
                               capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return ModelResponse("", self.provider, self.model, error=f"timeout after {timeout}s",
                                 latency_s=time.perf_counter() - t0)
        dt = time.perf_counter() - t0
        try:
            out = json.loads(p.stdout)
        except json.JSONDecodeError:
            return ModelResponse(p.stdout[-2000:], self.provider, self.model, latency_s=dt,
                                 error=f"claude CLI rc={p.returncode}: {(p.stderr or p.stdout)[-500:]}")
        u = out.get("usage", {}) or {}
        usage = {"input_tokens": u.get("input_tokens", 0), "output_tokens": u.get("output_tokens", 0),
                 "cache_read": u.get("cache_read_input_tokens", 0),
                 "cache_write": u.get("cache_creation_input_tokens", 0),
                 "turns": out.get("num_turns")}
        text = out.get("result") or ""
        err = None
        if out.get("is_error") or out.get("subtype") not in (None, "success"):
            err = f"claude CLI: {out.get('subtype')} {str(out.get('result', ''))[:300]}"
        return ModelResponse(text, self.provider, self.model, usage=usage, cost_usd=out.get("total_cost_usd"),
                             latency_s=dt, error=err, stop_reason=str(out.get("stop_reason") or ""),
                             raw={k: out.get(k) for k in ("session_id", "num_turns", "duration_api_ms",
                                                          "modelUsage", "stop_reason", "permission_denials")})


# ------------------------------------------------------------------------------------------------ HTTP helpers
def _post(url: str, body: dict, headers: dict, timeout: float) -> dict:
    data = json.dumps(body).encode()
    rq = urllib.request.Request(url, data=data, headers={"content-type": "application/json", **headers},
                                method="POST")
    with urllib.request.urlopen(rq, timeout=timeout) as r:
        return json.loads(r.read().decode())


def _b64(path) -> tuple:
    mt = mimetypes.guess_type(str(path))[0] or "image/png"
    return mt, base64.b64encode(Path(path).read_bytes()).decode()


def _anthropic_images(paths) -> list:
    return [{"type": "image", "source": {"type": "base64", "media_type": mt, "data": d}}
            for mt, d in (_b64(p) for p in paths)]


def _anthropic_message(m) -> dict:
    """One Message as Anthropic content blocks; tool turns (round 6b): tool_result blocks first in a user turn,
    text then tool_use blocks in an assistant turn. Plain messages keep their round-6 shape."""
    if not (m.tool_calls or m.tool_results):
        content = _anthropic_images(m.images)
        content.append({"type": "text", "text": m.text})
        return {"role": m.role, "content": content}
    content = []
    for r in m.tool_results:
        blk = {"type": "tool_result", "tool_use_id": r.call_id}
        inner = ([{"type": "text", "text": r.content}] if r.content else []) + _anthropic_images(r.images)
        if inner:                                   # the API refuses empty text blocks
            blk["content"] = inner
        blk["is_error"] = bool(r.is_error)
        content.append(blk)
    content += _anthropic_images(m.images)
    if m.text:
        content.append({"type": "text", "text": m.text})
    content += [{"type": "tool_use", "id": c.id, "name": c.name, "input": c.input} for c in m.tool_calls]
    return {"role": m.role, "content": content}


class AnthropicClient(ModelClient):
    provider = "anthropic"

    def __init__(self, model: str = "claude-opus-5-5", api_key_env: str = "ANTHROPIC_API_KEY",
                 base_url: str = "https://api.anthropic.com", timeout: float = 600, prices=None):
        self.model, self.api_key_env, self.base_url, self.timeout = model, api_key_env, base_url.rstrip("/"), timeout
        self.prices = prices

    def complete(self, req: ModelRequest) -> ModelResponse:
        key = os.environ.get(self.api_key_env)
        if not key:
            return ModelResponse("", self.provider, self.model, error=f"environment variable {self.api_key_env} not set")
        msgs = [_anthropic_message(m) for m in req.messages]
        body = {"model": self.model, "max_tokens": req.max_tokens, "system": req.system, "messages": msgs}
        if req.temperature is not None:
            body["temperature"] = req.temperature
        if req.tools:
            body["tools"] = [{"name": t.name, "description": t.description, "input_schema": t.input_schema}
                             for t in req.tools]
        t0 = time.perf_counter()
        try:
            out = _post(f"{self.base_url}/v1/messages", body, {"x-api-key": key, "anthropic-version": "2023-06-01"},
                        self.timeout)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            detail = e.read().decode()[:500] if isinstance(e, urllib.error.HTTPError) else str(e)
            return ModelResponse("", self.provider, self.model, error=f"HTTP: {detail}",
                                 latency_s=time.perf_counter() - t0)
        blocks = out.get("content", []) or []
        text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
        calls = [ToolCall(b.get("id") or f"call_{k}", b.get("name", ""), b.get("input") or {})
                 for k, b in enumerate(blocks, 1) if b.get("type") == "tool_use"]
        u = out.get("usage", {})
        usage = {"input_tokens": u.get("input_tokens", 0), "output_tokens": u.get("output_tokens", 0),
                 "cache_read": u.get("cache_read_input_tokens", 0) or 0,
                 "cache_write": u.get("cache_creation_input_tokens", 0) or 0}
        resp = ModelResponse(text, self.provider, self.model, usage=usage, cost_usd=price(self.model, usage, self.prices),
                             latency_s=time.perf_counter() - t0, raw={"stop_reason": out.get("stop_reason")},
                             tool_calls=calls, stop_reason=out.get("stop_reason") or "")
        return _finish(resp, req)


class OpenAICompatClient(ModelClient):
    provider = "openai_compat"

    def __init__(self, model: str, base_url: str, api_key_env: str = "OPENAI_API_KEY", timeout: float = 600,
                 vision: bool = True, prices=None, extra_body=None):
        self.model, self.base_url, self.api_key_env = model, base_url.rstrip("/"), api_key_env
        self.timeout, self.vision, self.prices, self.extra_body = timeout, vision, prices, dict(extra_body or {})

    def complete(self, req: ModelRequest) -> ModelResponse:
        key = os.environ.get(self.api_key_env)
        if not key:
            return ModelResponse("", self.provider, self.model, error=f"environment variable {self.api_key_env} not set")
        msgs = [{"role": "system", "content": req.system}]
        for m in req.messages:
            msgs += self._messages(m)
        body = {"model": self.model, "messages": msgs, "max_tokens": req.max_tokens, **self.extra_body}
        if req.temperature is not None:
            body["temperature"] = req.temperature
        if req.tools:
            body["tools"] = [{"type": "function", "function": {"name": t.name, "description": t.description,
                                                               "parameters": t.input_schema}} for t in req.tools]
        t0 = time.perf_counter()
        try:
            out = _post(f"{self.base_url}/chat/completions", body, {"authorization": f"Bearer {key}"}, self.timeout)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            detail = e.read().decode()[:500] if isinstance(e, urllib.error.HTTPError) else str(e)
            return ModelResponse("", self.provider, self.model, error=f"HTTP: {detail}",
                                 latency_s=time.perf_counter() - t0)
        ch = (out.get("choices") or [{}])[0]
        msg = ch.get("message") or {}
        text = msg.get("content") or ""
        calls = [_openai_call(tc, k) for k, tc in enumerate(msg.get("tool_calls") or [], 1)]
        u = out.get("usage", {}) or {}
        usage = {"input_tokens": u.get("prompt_tokens", 0), "output_tokens": u.get("completion_tokens", 0),
                 "cache_read": (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0, "cache_write": 0}
        resp = ModelResponse(text, self.provider, self.model, usage=usage, cost_usd=price(self.model, usage, self.prices),
                             latency_s=time.perf_counter() - t0, raw={"finish_reason": ch.get("finish_reason")},
                             tool_calls=calls, stop_reason=ch.get("finish_reason") or "")
        return _finish(resp, req)

    def _content(self, text: str, images) -> str | list:
        if images and self.vision:
            return [{"type": "text", "text": text}] + [
                {"type": "image_url", "image_url": {"url": f"data:{mt};base64,{d}"}}
                for mt, d in (_b64(p) for p in images)]
        return text + ("\n[images omitted: text-only model]" if images else "")

    def _messages(self, m) -> list:
        """One Message as chat messages. Tool turns (round 6b): an assistant turn carries its tool_calls; each tool
        result becomes a 'tool' message, and their images (with the turn's own text and images) follow in ONE user
        message, since a 'tool' message holds text only."""
        if not (m.tool_calls or m.tool_results):
            return [{"role": m.role, "content": self._content(m.text, m.images)}]
        if m.role == "assistant":
            return [{"role": "assistant", "content": m.text or None,
                     "tool_calls": [{"id": c.id, "type": "function",
                                     "function": {"name": c.name, "arguments": _openai_args(c.input)}}
                                    for c in m.tool_calls]}]
        out = [{"role": "tool", "tool_call_id": r.call_id,
                "content": ("[tool error] " if r.is_error else "") + r.content} for r in m.tool_results]
        imgs = [p for r in m.tool_results for p in r.images] + list(m.images)
        if m.text or imgs:
            out.append({"role": "user",
                        "content": self._content(m.text or "Images returned by the tool calls above.", imgs)})
        return out


def _openai_args(inp: dict) -> str:
    """Tool-call input as the 'arguments' JSON string; a call whose arguments did not parse goes back verbatim."""
    if set(inp) == {"_raw"} and isinstance(inp["_raw"], str):
        return inp["_raw"]
    return json.dumps(inp)


def _openai_call(tc: dict, k: int) -> ToolCall:
    """choices[0].message.tool_calls[k-1] -> ToolCall; arguments that are not a JSON object -> {"_raw": text}."""
    fn = tc.get("function") or {}
    args = fn.get("arguments")
    if isinstance(args, dict):
        inp = args
    elif not args:
        inp = {}
    else:
        try:
            v = json.loads(args)
        except (json.JSONDecodeError, TypeError):
            v = None
        inp = v if isinstance(v, dict) else {"_raw": str(args)}
    return ToolCall(tc.get("id") or f"call_{k}", fn.get("name") or "", inp)


def _is_tool_reply(reply) -> bool:
    return isinstance(reply, dict) and isinstance(reply.get("tool_calls"), list) and \
        set(reply) <= {"text", "tool_calls", "stop_reason"}


class ScriptedClient(ModelClient):
    """Replies from a list (or a function of the request): tests, dry runs and rule-based stand-ins.
    A reply {"text": str, "tool_calls": [{"name", "input", "id"?}]} returns tool calls (round 6b; missing ids become
    "call_<n>", n counting this client's tool calls); any other non-string reply is sent as its JSON text."""
    provider = "scripted"

    def __init__(self, replies=None, fn=None, model: str = "scripted"):
        self.replies, self.fn, self.model = list(replies or []), fn, model
        self.calls = []
        self.n_tool_calls = 0

    def complete(self, req: ModelRequest) -> ModelResponse:
        self.calls.append(req)
        if self.fn is not None:
            text = self.fn(req)
        elif self.replies:
            text = self.replies.pop(0)
        else:
            text = "{}"
        calls, stop = [], ""
        if _is_tool_reply(text):
            for c in text["tool_calls"]:
                self.n_tool_calls += 1
                calls.append(ToolCall(str(c.get("id") or f"call_{self.n_tool_calls}"), c["name"],
                                      dict(c.get("input") or {})))
            stop = text.get("stop_reason") or ("tool_use" if calls else "end_turn")
            text = text.get("text") or ""
        elif not isinstance(text, str):
            text = json.dumps(text)
        return _finish(ModelResponse(text, self.provider, self.model, usage={"input_tokens": 0, "output_tokens": 0},
                                     cost_usd=0.0, tool_calls=calls, stop_reason=stop), req)


__all__ = ["ClaudeCodeClient", "AnthropicClient", "OpenAICompatClient", "ScriptedClient", "PRICES", "price"]
