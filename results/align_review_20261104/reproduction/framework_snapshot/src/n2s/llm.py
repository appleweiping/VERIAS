"""Thin LLM client: OpenAI-compatible chat endpoint (Claude / GPT / Grok via proxy) + DeepSeek.

* deterministic on-disk cache keyed by (model, messages, params, sample_id) -> reproducible reruns
* token / latency accounting per call (written to a JSONL ledger) for cost reporting
* retries with backoff; images passed as data URLs
Keys come from the environment (OPENAI_API_KEY/OPENAI_BASE_URL, DEEPSEEK_API_KEY) or ~/.n2s_env.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import random
import threading
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

CACHE_DIR = Path(os.environ.get("N2S_CACHE", "/media/lenovo/data2/netlist2schematic/cache/llm"))
LEDGER = Path(os.environ.get("N2S_LEDGER", "/media/lenovo/data2/netlist2schematic/cache/llm_ledger.jsonl"))
ATTEMPT_LEDGER = Path(os.environ["N2S_ATTEMPT_LEDGER"]) if os.environ.get("N2S_ATTEMPT_LEDGER") else None
_lock = threading.Lock()


def _load_env_file():
    p = Path.home() / ".n2s_env"
    if p.exists():
        for line in p.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


_load_env_file()

# USD per 1M tokens (input, output). Used only for cost *estimates* in the paper's cost table;
# proxy billing may differ. Values are list prices as configured here and reported as estimates.
PRICES = {
    "claude-opus-5-5": (5.0, 25.0),
    "claude-fable-5-1": (15.0, 75.0),
    "claude-sonnet-5": (3.0, 15.0),
    "claude-haiku-4-5-20251001": (1.0, 5.0),
    "gpt-6-astra": (5.0, 40.0),
    "gpt-5.5": (1.25, 10.0),
    "grok-4.6": (3.0, 15.0),
    "deepseek-chat": (0.28, 0.42),
    "deepseek-reasoner": (0.28, 0.42),
}


def _endpoint(model: str):
    if model.startswith("deepseek"):
        return "https://api.deepseek.com/chat/completions", os.environ["DEEPSEEK_API_KEY"]
    base = os.environ["OPENAI_BASE_URL"].rstrip("/")
    return base + "/chat/completions", os.environ["OPENAI_API_KEY"]


def image_part(png_path_or_bytes, mime="image/png"):
    data = png_path_or_bytes if isinstance(png_path_or_bytes, (bytes, bytearray)) else Path(png_path_or_bytes).read_bytes()
    return {"type": "image_url", "image_url": {"url": f"data:{mime};base64," + base64.b64encode(data).decode()}}


def _key(model, messages, params, sample_id):
    h = hashlib.sha256()
    h.update(json.dumps([model, messages, params, sample_id], sort_keys=True, ensure_ascii=False).encode())
    return h.hexdigest()


def chat(model: str, messages: list, temperature: float = 0.0, max_tokens: int = 4096, sample_id: int = 0,
         tag: str = "", timeout: float = 300, retries: int = 5, use_cache: bool = True, extra: dict | None = None) -> dict:
    """Return final text, usage and request/response provenance; never persist reasoning text."""
    params = {"temperature": temperature, "max_tokens": max_tokens, **(extra or {})}
    k = _key(model, messages, params, sample_id)
    cp = CACHE_DIR / k[:2] / f"{k}.json"
    if use_cache and cp.exists():
        out = json.loads(cp.read_text(encoding="utf-8"))
        out["cached"] = True
        return out
    if not use_cache:
        return _call(model, messages, params, cp, tag, timeout, retries)
    # one live call per key across processes: concurrent configurations sending the same prompt share its answer
    with _key_lock(cp):
        if cp.exists():
            out = json.loads(cp.read_text(encoding="utf-8"))
            out["cached"] = True
            return out
        return _call(model, messages, params, cp, tag, timeout, retries)


class _key_lock:
    def __init__(self, cp):
        self.path = cp.with_name(cp.name + ".lock")
        self.fh = None

    def __enter__(self):
        try:
            import fcntl
        except ImportError:          # non-POSIX host: no cross-process lock (single-process use)
            return self
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fh = open(self.path, "w")
        fcntl.flock(self.fh, fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc):
        if self.fh is not None:
            import fcntl
            fcntl.flock(self.fh, fcntl.LOCK_UN)
            self.fh.close()
        return False


class LLMCallError(RuntimeError):
    """Failed request retaining every attempted HTTP call, without credentials or response reasoning."""
    def __init__(self, message, attempts):
        super().__init__(message)
        self.attempts = attempts
        self.latency_total = time.time() - attempts[0]["started_at"] if attempts else 0.0


def _attempt_event(record):
    path = ATTEMPT_LEDGER or LEDGER.with_name(LEDGER.stem + "_attempts.jsonl")
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(record, ensure_ascii=False) + "\n").encode("utf-8")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)


def _call(model, messages, params, cp, tag, timeout, retries):
    url, key = _endpoint(model)
    body = {"model": model, "messages": messages, **params}
    last = None
    attempts = []
    for attempt in range(retries):
        t0 = time.time()
        event = {"attempt_id": uuid.uuid4().hex, "attempt": attempt + 1, "request_key": cp.stem,
                 "model": model, "endpoint": url, "tag": tag, "started_at": t0,
                 "timeout": timeout, "request_params": params}
        _attempt_event(dict(event, event="start"))
        terminal = False
        try:
            req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                         headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
            r = json.load(urllib.request.urlopen(req, timeout=timeout))
            lat = time.time() - t0
            msg = r["choices"][0]["message"]
            text = msg.get("content") or ""
            if isinstance(text, list):
                text = "".join(p.get("text", "") for p in text if isinstance(p, dict))
            u = r.get("usage") or {}
            usage = {"in": int(u.get("prompt_tokens") or u.get("input_tokens") or 0),
                     "out": int(u.get("completion_tokens") or u.get("output_tokens") or 0)}
            reasoning = msg.get("reasoning_content")
            metadata = {"model": r.get("model"), "id": r.get("id"), "created": r.get("created"),
                        "system_fingerprint": r.get("system_fingerprint"),
                        "finish_reason": r["choices"][0].get("finish_reason"), "usage": u,
                        "has_reasoning_content": bool(reasoning),
                        "reasoning_content_length": len(reasoning) if reasoning is not None else 0}
            out = {"text": text, "usage": usage, "latency": lat, "model": model, "cached": False,
                   "response_model": r.get("model"), "response_id": r.get("id"),
                   "request_metadata": {"endpoint": url, "model": model, "params": params},
                   "response_metadata": metadata}
            completed = dict(event, event="finish", success=True, elapsed=lat,
                             usage=usage, response_metadata=metadata)
            _attempt_event(completed)
            attempts.append(completed)
            out["attempts"] = attempts
            out["latency_total"] = time.time() - attempts[0]["started_at"]
            cp.parent.mkdir(parents=True, exist_ok=True)
            tmp = cp.with_name(f"{cp.name}.{os.getpid()}.{threading.get_ident()}.tmp")
            tmp.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, cp)          # atomic: concurrent workers never read a half-written entry
            _ledger(model, usage, lat, tag, metadata)
            return out
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            failure = dict(event, event="finish", success=False, elapsed=time.time() - t0,
                           error_type="HTTPError", http_status=e.code, usage=None)
            if e.code in (400, 401, 403, 404):
                terminal = True
        except Exception as e:  # noqa: BLE001
            if attempts and attempts[-1]["attempt_id"] == event["attempt_id"] and attempts[-1]["success"]:
                raise LLMCallError("Provider responded but local persistence failed: " + type(e).__name__, attempts) from e
            last = type(e).__name__
            failure = dict(event, event="finish", success=False, elapsed=time.time() - t0,
                           error_type=type(e).__name__, usage=None)
        _attempt_event(failure)
        attempts.append(failure)
        if terminal or attempt + 1 >= retries:
            break
        time.sleep(min(60, 2 ** attempt + random.random() * 2))
    raise LLMCallError(f"LLM call failed ({model}): {last}", attempts)


def _ledger(model, usage, lat, tag, response_metadata=None):
    rate = PRICES.get(model)
    estimate = round((usage["in"] * rate[0] + usage["out"] * rate[1]) / 1e6, 6) if rate else None
    rec = {"t": time.time(), "model": model, "in": usage["in"], "out": usage["out"], "latency": round(lat, 2),
           "usd_est": estimate, "price_source": "repository-configured estimate" if rate else None, "tag": tag,
           "response_metadata": response_metadata}
    with _lock:
        LEDGER.parent.mkdir(parents=True, exist_ok=True)
        with open(LEDGER, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")


def cost_usd(model, usage):
    rate = PRICES.get(model)
    return (usage["in"] * rate[0] + usage["out"] * rate[1]) / 1e6 if rate else None


def extract_json(text: str):
    """Pull the first JSON object/array out of an LLM reply (handles ```json fences)."""
    import re
    m = re.search(r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```", text, re.S)
    cand = m.group(1) if m else None
    if cand is None:
        s = text.find("{")
        e = text.rfind("}")
        if s >= 0 and e > s:
            cand = text[s:e + 1]
    if cand is None:
        raise ValueError("no JSON in reply")
    return json.loads(cand)
