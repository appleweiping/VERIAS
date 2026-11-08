"""Model providers (round 6). Each turns a ModelRequest into one model call; none knows anything about circuits.

  ClaudeCodeClient    `claude -p` headless (Claude Code CLI on the user's subscription; no API key). Images are
                      passed as files the model opens with Claude Code's Read tool (the only tool allowed).
  AnthropicClient     Anthropic Messages API over HTTPS (key from an environment variable; images inline base64).
  OpenAICompatClient  any OpenAI-compatible /chat/completions endpoint (DeepSeek, OpenRouter, vLLM, a proxy).
  ScriptedClient      deterministic replies for tests and dry runs.
Wrappers: CachedClient (replay by request fingerprint) and LedgerClient (one JSONL line per call), in client.py.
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

from .base import ModelClient, ModelRequest, ModelResponse, extract_json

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
        if resp.data is None:
            resp.error = "no JSON object in the reply"
    return resp


# ------------------------------------------------------------------------------------------------ Claude Code
class ClaudeCodeClient(ModelClient):
    """One `claude -p` call per request. The system text replaces Claude Code's default system prompt; image files are
    copied into a private work directory and listed in the prompt; only the Read tool is allowed (to view them)."""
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
            cmd = [self.cli, "-p", "--model", self.model, "--output-format", "json",
                   "--system-prompt", req.system, "--max-turns", str(self.max_turns),
                   # the model may read the files of THIS request only (its working directory: the images);
                   # benchmark references and everything else on the host are denied (round 6)
                   "--allowedTools", "Read(./**)",
                   "--disallowedTools", "Bash,Edit,Write,WebFetch,WebSearch,Task,Agent,Glob,Grep,NotebookEdit",
                   ] + self.extra_args
            env = dict(os.environ)
            if self.effort:
                env["CLAUDE_EFFORT"] = self.effort
            t0 = time.perf_counter()
            try:
                p = subprocess.run(cmd, input=prompt, cwd=str(wd), env=env, capture_output=True, text=True,
                                   timeout=self.timeout)
            except subprocess.TimeoutExpired:
                return ModelResponse("", self.provider, self.model, error=f"timeout after {self.timeout}s",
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
            resp = ModelResponse(text, self.provider, self.model, usage=usage, cost_usd=out.get("total_cost_usd"),
                                 latency_s=dt, error=err,
                                 raw={k: out.get(k) for k in ("session_id", "num_turns", "duration_api_ms",
                                                              "modelUsage", "stop_reason", "permission_denials")})
            return _finish(resp, req)
        finally:
            shutil.rmtree(wd, ignore_errors=True)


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
        msgs = []
        for m in req.messages:
            content = [{"type": "image", "source": {"type": "base64", "media_type": mt, "data": d}}
                       for mt, d in (_b64(p) for p in m.images)]
            content.append({"type": "text", "text": m.text})
            msgs.append({"role": m.role, "content": content})
        body = {"model": self.model, "max_tokens": req.max_tokens, "system": req.system, "messages": msgs}
        if req.temperature is not None:
            body["temperature"] = req.temperature
        t0 = time.perf_counter()
        try:
            out = _post(f"{self.base_url}/v1/messages", body, {"x-api-key": key, "anthropic-version": "2023-06-01"},
                        self.timeout)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            detail = e.read().decode()[:500] if isinstance(e, urllib.error.HTTPError) else str(e)
            return ModelResponse("", self.provider, self.model, error=f"HTTP: {detail}",
                                 latency_s=time.perf_counter() - t0)
        text = "".join(b.get("text", "") for b in out.get("content", []) if b.get("type") == "text")
        u = out.get("usage", {})
        usage = {"input_tokens": u.get("input_tokens", 0), "output_tokens": u.get("output_tokens", 0),
                 "cache_read": u.get("cache_read_input_tokens", 0) or 0,
                 "cache_write": u.get("cache_creation_input_tokens", 0) or 0}
        resp = ModelResponse(text, self.provider, self.model, usage=usage, cost_usd=price(self.model, usage, self.prices),
                             latency_s=time.perf_counter() - t0, raw={"stop_reason": out.get("stop_reason")})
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
            if m.images and self.vision:
                content = [{"type": "text", "text": m.text}] + [
                    {"type": "image_url", "image_url": {"url": f"data:{mt};base64,{d}"}}
                    for mt, d in (_b64(p) for p in m.images)]
            else:
                content = m.text + ("\n[images omitted: text-only model]" if m.images else "")
            msgs.append({"role": m.role, "content": content})
        body = {"model": self.model, "messages": msgs, "max_tokens": req.max_tokens, **self.extra_body}
        if req.temperature is not None:
            body["temperature"] = req.temperature
        t0 = time.perf_counter()
        try:
            out = _post(f"{self.base_url}/chat/completions", body, {"authorization": f"Bearer {key}"}, self.timeout)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            detail = e.read().decode()[:500] if isinstance(e, urllib.error.HTTPError) else str(e)
            return ModelResponse("", self.provider, self.model, error=f"HTTP: {detail}",
                                 latency_s=time.perf_counter() - t0)
        ch = (out.get("choices") or [{}])[0]
        text = (ch.get("message") or {}).get("content") or ""
        u = out.get("usage", {}) or {}
        usage = {"input_tokens": u.get("prompt_tokens", 0), "output_tokens": u.get("completion_tokens", 0),
                 "cache_read": (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0, "cache_write": 0}
        resp = ModelResponse(text, self.provider, self.model, usage=usage, cost_usd=price(self.model, usage, self.prices),
                             latency_s=time.perf_counter() - t0, raw={"finish_reason": ch.get("finish_reason")})
        return _finish(resp, req)


class ScriptedClient(ModelClient):
    """Replies from a list (or a function of the request): tests, dry runs and rule-based stand-ins."""
    provider = "scripted"

    def __init__(self, replies=None, fn=None, model: str = "scripted"):
        self.replies, self.fn, self.model = list(replies or []), fn, model
        self.calls = []

    def complete(self, req: ModelRequest) -> ModelResponse:
        self.calls.append(req)
        if self.fn is not None:
            text = self.fn(req)
        elif self.replies:
            text = self.replies.pop(0)
        else:
            text = "{}"
        if not isinstance(text, str):
            text = json.dumps(text)
        return _finish(ModelResponse(text, self.provider, self.model, usage={"input_tokens": 0, "output_tokens": 0},
                                     cost_usd=0.0), req)


__all__ = ["ClaudeCodeClient", "AnthropicClient", "OpenAICompatClient", "ScriptedClient", "PRICES", "price"]
