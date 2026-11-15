"""Configuration, cache and ledger of the model access layer (round 6).

Selecting a model (`get_client(spec)`):
  * a profile name from the TOML file `configs/models.toml` (or the file in $N2S_MODELS), e.g. "claude-code-opus";
  * or an inline spec "<provider>:<model>[@<base_url>]", e.g. "claude_code:claude-opus-5-5",
    "anthropic:claude-opus-5-5", "openai_compat:deepseek-chat@https://api.deepseek.com/v1";
  * $N2S_MODEL is used when spec is None.
Keys are never stored in configuration: a profile names the ENVIRONMENT VARIABLE that holds its key.
Every call can be cached (replay by request fingerprint: identical prompt text + image bytes -> stored reply) and is
appended to a JSONL ledger (time, profile, provider, model, tag, tokens, cost, latency, ok, fingerprint). Tool-using
requests (round 6b) pass through both: the fingerprint covers tools, tool calls and tool results, the cache restores
the reply's tool calls and stop reason, and the ledger counts tools offered and tool calls returned.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

from .base import ModelClient, ModelRequest, ModelResponse
from .providers import AnthropicClient, ClaudeCodeClient, OpenAICompatClient, ScriptedClient

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONFIG = ROOT / "configs" / "models.toml"


def load_config(path=None) -> dict:
    import tomllib
    p = Path(path or os.environ.get("N2S_MODELS") or DEFAULT_CONFIG)
    if not p.exists():
        return {"profiles": {}}
    with open(p, "rb") as fh:
        return tomllib.load(fh)


def make_provider(provider: str, model: str, **kw) -> ModelClient:
    if provider in ("claude_code", "claude-code", "cc"):
        return ClaudeCodeClient(model=model, **{k: v for k, v in kw.items()
                                                if k in ("cli", "timeout", "max_turns", "effort", "extra_args")})
    if provider == "anthropic":
        return AnthropicClient(model=model, **{k: v for k, v in kw.items()
                                               if k in ("api_key_env", "base_url", "timeout", "prices")})
    if provider in ("openai_compat", "openai", "deepseek"):
        if "base_url" not in kw:
            raise ValueError("openai_compat needs base_url")
        return OpenAICompatClient(model=model, **{k: v for k, v in kw.items()
                                                  if k in ("base_url", "api_key_env", "timeout", "vision", "prices",
                                                           "extra_body")})
    if provider == "scripted":
        return ScriptedClient(model=model)
    raise ValueError(f"unknown provider {provider!r}")


class CachedClient(ModelClient):
    """Replay cache. Modes: readwrite | read (a miss is an error, no call) | write | off | replay_tag (round 6b:
    engine-only experiments re-draw the SAME first plans after a prompt change - a request is answered by the cached
    reply with the same tag kind and circuit, e.g. 'plan:<cid>:*', whatever its text; the reply is marked pinned).
    Concurrent identical requests (parallel jobs) wait for one live call instead of paying twice (in-flight lock)."""

    def __init__(self, inner: ModelClient, cache_dir, mode: str = "readwrite", lock_wait: float = 1800.0):
        self.inner, self.dir, self.mode = inner, Path(cache_dir), mode
        self.provider, self.model = inner.provider, inner.model
        self.dir.mkdir(parents=True, exist_ok=True)
        self.lock_wait = lock_wait
        self._tags = None

    def _by_tag(self, req: ModelRequest):
        """Cached reply for a request by tag (kind:cid:arm). Candidates with the same kind and cid are disambiguated
        (round-6b review): a cell name is not unique across circuits, so the reply whose plan names the most devices
        that the request's own text mentions wins; then the exact arm, then plan_loop (the arm every loop ablation
        shares its first plan with), then any."""
        import re as _re
        if self._tags is None:
            self._tags = {}
            for f in sorted(self.dir.glob(f"{self.inner.provider}__{self.inner.model}__*.json")):
                try:
                    d = json.loads(f.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                t = (d.get("request") or {}).get("tag") or ""
                parts = t.split(":")
                if len(parts) >= 2:
                    devs = set(((d.get("data") or {}).get("plan") or {}).get("devices") or {})
                    self._tags.setdefault(":".join(parts[:2]), []).append((t, f, {x.lower() for x in devs}))
        parts = (req.tag or "").split(":")
        cands = self._tags.get(":".join(parts[:2]), []) if len(parts) >= 2 else []
        if not cands:
            return None
        words = {w.lower() for m in req.messages for w in _re.findall(r"[A-Za-z_][\w.<>/]*", m.text or "")}

        def key(c):
            t, _f, devs = c
            hit = len(devs & words) / max(1, len(devs)) if devs else 0.0
            arm = t.split(":")[2] if len(t.split(":")) > 2 else ""
            return (-round(hit, 3), t != req.tag, arm != "plan_loop", t)
        return sorted(cands, key=key)[0][1]

    def complete(self, req: ModelRequest) -> ModelResponse:
        import os
        import time as _t
        fp = req.fingerprint()
        p = self.dir / f"{self.inner.provider}__{self.inner.model}__{fp[:32]}.json"
        # round 6b v4: replay_plan - the first plans are pinned by tag (as replay_tag) and every other request is a
        # readwrite request (e.g. a component added after the plans: script finishing on the same pinned plans)
        pin = self.mode == "replay_tag" or (self.mode == "replay_plan"
                                            and str(req.tag or "").split(":")[0].startswith("plan"))
        if pin:
            f = p if p.exists() else self._by_tag(req)
            if f is None and self.mode == "replay_tag":
                return ModelResponse("", self.provider, self.model, error=f"no pinned reply for tag {req.tag!r}")
            if f is not None:
                r = ModelResponse.from_dict(json.loads(f.read_text(encoding="utf-8")))
                r.cached = True
                r.raw = {**(r.raw or {}), "pinned_from": f.name}
                return r
        mode = "readwrite" if self.mode == "replay_plan" else self.mode
        if mode in ("readwrite", "read") and p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            r = ModelResponse.from_dict(d)          # tool calls come back as ToolCall (round 6b)
            r.cached = True
            return r
        if mode == "read":
            return ModelResponse("", self.provider, self.model, error="cache miss in read-only replay mode")
        lock = p.with_suffix(".lock")
        if mode == "readwrite":                # round 6b: one live call per identical request across jobs
            try:
                fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.close(fd)
            except FileExistsError:
                t0 = _t.time()
                # a lock older than lock_wait is stale (its holder was killed): do not wait on it (round-6b review)
                stale = lambda: _t.time() - lock.stat().st_mtime > self.lock_wait if lock.exists() else False
                while lock.exists() and not stale() and _t.time() - t0 < self.lock_wait and not p.exists():
                    _t.sleep(2)
                if p.exists():
                    r = ModelResponse.from_dict(json.loads(p.read_text(encoding="utf-8")))
                    r.cached = True
                    return r
                lock = None                         # the other call failed or timed out: call ourselves
        try:
            return self._store(req, self.inner.complete(req), fp, p, mode)
        finally:                                    # the lock goes only after the reply is written
            if mode == "readwrite" and lock is not None:
                try:
                    lock.unlink()
                except OSError:
                    pass

    def _store(self, req, r, fp, p, mode=None):
        if r.ok and (mode or self.mode) in ("readwrite", "write"):
            d = r.to_dict()
            d["request"] = {"tag": req.tag, "system_sha": __import__("hashlib").sha256(req.system.encode()).hexdigest(),
                            "fingerprint": fp}
            if req.tools:
                d["request"]["tools"] = [t.name for t in req.tools]
            p.write_text(json.dumps(d, indent=1), encoding="utf-8")
        return r


class LedgerClient(ModelClient):
    def __init__(self, inner: ModelClient, ledger, profile: str = ""):
        self.inner, self.ledger, self.profile = inner, Path(ledger), profile
        self.provider, self.model = inner.provider, inner.model
        self.ledger.parent.mkdir(parents=True, exist_ok=True)

    def complete(self, req: ModelRequest) -> ModelResponse:
        r = self.inner.complete(req)
        rec = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "profile": self.profile, "provider": r.provider,
               "model": r.model, "tag": req.tag, "usage": r.usage, "cost_usd": r.cost_usd,
               "latency_s": round(r.latency_s, 2), "cached": r.cached, "ok": r.ok, "error": r.error,
               "fingerprint": req.fingerprint()[:16],
               "n_images": sum(len(m.images) + sum(len(t.images) for t in m.tool_results) for m in req.messages),
               "n_tools": len(req.tools), "n_tool_calls": len(r.tool_calls),     # round 6b
               "meta": req.meta}
        with open(self.ledger, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
        return r


def get_client(spec: str | None = None, *, cache_dir=None, cache_mode: str = "readwrite", ledger=None,
               config=None) -> ModelClient:
    spec = spec or os.environ.get("N2S_MODEL") or "claude-code-opus"
    cfg = config if config is not None else load_config()
    prof = (cfg.get("profiles") or {}).get(spec)
    if prof is not None:
        prof = dict(prof)
        provider, model = prof.pop("provider"), prof.pop("model")
        client = make_provider(provider, model, **prof)
    else:
        if ":" not in spec:
            raise ValueError(f"unknown model profile {spec!r} (and not of the form provider:model)")
        provider, rest = spec.split(":", 1)
        model, _, base = rest.partition("@")
        client = make_provider(provider, model, **({"base_url": base} if base else {}))
    if cache_dir and cache_mode != "off":
        client = CachedClient(client, cache_dir, cache_mode)
    if ledger:
        client = LedgerClient(client, ledger, spec)
    return client


__all__ = ["get_client", "load_config", "make_provider", "CachedClient", "LedgerClient"]
