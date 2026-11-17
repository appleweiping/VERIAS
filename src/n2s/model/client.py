"""Profiles, replay cache and ledger of the model access layer (round 7, ported from round 6/6b). Stdlib only.

Selecting a model: `get_client(profile=None, ...)`
  * profile precedence: the explicit argument, else $N2S_MODEL_PROFILE, else `default` in the config file, else
    "claude-code-opus" (Claude Code CLI on the user's subscription).
  * A profile is a table [profiles.<name>] in configs/models.toml (or the file named by $N2S_MODELS).
    Inline specs "<provider>:<model>[@<base_url>]" also work, e.g. "anthropic:claude-opus-5-5",
    "openai_compat:deepseek-chat@https://api.deepseek.com/v1", "claude_code:opus".
  * Keys are never stored in configuration: a profile names the ENVIRONMENT VARIABLE that holds its key
    (`api_key_env`); a profile with a key-like field (api_key, key, token, secret, password) is refused.
Wrappers (added by get_client when asked for, or by hand):
  * CachedClient: replay by request fingerprint (identical prompt text + image bytes + settings -> stored reply).
    Directory from the argument, else $N2S_CACHE_DIR, else no cache. Modes readwrite | read (a miss is an error,
    no call) | write | off; $N2S_CACHE_MODE sets the default. Concurrent identical requests wait for one live call
    (an OS file lock, released by the OS when its holder dies). Failed and empty replies are never stored.
  * LedgerClient: one JSONL line per call (time, profile, provider, model, tag, tokens, turns, latency, cost, cached,
    ok, error, fingerprint, image/tool counts, meta). Path from the argument, else $N2S_MODEL_LEDGER, else none.
    (Round 2's llm.py keeps its own $N2S_CACHE / $N2S_LEDGER, which use another layout and schema.)

Delegating round 2's `n2s.llm.chat()` to this layer (llm.py is not changed here). `chat()` takes OpenAI-style
messages and returns {'text', 'usage': {'in', 'out'}, 'latency', 'cached', 'model'}; `request_from_chat` and
`chat_result` translate both ways, so its body could become:

    from n2s.model import chat_result, get_client, request_from_chat

    def chat(model, messages, temperature=0.0, max_tokens=4096, sample_id=0, tag="", timeout=300, retries=5,
             use_cache=True, extra=None):
        # round 2's routing: DeepSeek directly, everything else through the OpenAI-compatible proxy
        # ($OPENAI_BASE_URL / $OPENAI_API_KEY, as before); the profile keeps the endpoint, `model` picks the model
        profile = "deepseek-chat" if model.startswith("deepseek") else "openai-compat-proxy"
        client = get_client(profile, model=model, cache_mode="readwrite" if use_cache else "off")
        req = request_from_chat(messages, temperature=temperature, max_tokens=max_tokens, sample_id=sample_id,
                                tag=tag)
        r = client.complete(req)
        if not r.ok:
            raise RuntimeError(f"LLM call failed ({model}): {r.error}")
        return chat_result(r)

    (`extra` would go into the profile's extra_body; timeout/retries are profile settings, and the API clients'
    defaults are retries=2 with backoff 2 s / 4 s, where llm.py makes up to 5 attempts.)

What the adapter keeps and what differs from llm.py:
  * Order of text and images: kept. A message whose content mixes text and image parts becomes a Message with
    ordered `parts`, which every provider sends in that order and which the fingerprint hashes, so round 2's three
    callers keep their layouts: evals.pairwise ("Drawing A:", image A, "Drawing B:", image B), the EEschematic
    baseline (images first, then the prompt) and agent.critic_messages (text, then the image). A content list with
    text only is joined with newlines; one with images only becomes an image-only message.
  * System messages become the system text (an image in a system message raises ValueError); data: URL images are
    decoded to bytes (hashed by content, so the replay cache is independent of temp paths); only data: and file://
    image URLs are accepted.
  * json_output=False: callers parse JSON themselves with `extract_json`, as round 2 does.
  * Failures raise in chat() (r.ok is False), as in llm.py: HTTP errors, and also HTTP 200 replies with an error
    body or without `choices`, which llm.py fails on through r["choices"]. An empty but well-formed reply returns
    text '' as in llm.py, but is never stored in the replay cache.
  * Concurrent identical calls share one live call through an OS file lock, as llm.py's fcntl.flock does.
  * Round 2's existing cache entries are keyed differently (model + raw messages) and are not replayed by this
    layer; keep llm.py's own cache for reproducing round-2 results.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import socket
import threading
import time
from pathlib import Path

try:                                  # POSIX: flock; Windows: msvcrt.locking. Both are released when the holder dies
    import fcntl
except ImportError:                   # pragma: no cover - non-POSIX
    fcntl = None
try:
    import msvcrt
except ImportError:
    msvcrt = None

from .base import Message, ModelClient, ModelRequest, ModelResponse
from .providers import AnthropicClient, ClaudeCodeClient, OpenAICompatClient, ScriptedClient

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONFIG = ROOT / "configs" / "models.toml"
DEFAULT_PROFILE = "claude-code-opus"
ENV_PROFILE = "N2S_MODEL_PROFILE"
ENV_CONFIG = "N2S_MODELS"
ENV_CACHE_DIR = "N2S_CACHE_DIR"
ENV_CACHE_MODE = "N2S_CACHE_MODE"
ENV_LEDGER = "N2S_MODEL_LEDGER"
CACHE_MODES = ("readwrite", "read", "write", "off")

# keyword arguments each provider accepts from a profile (anything else in a profile is an error: catches typos)
_PROVIDER_KEYS = {
    "claude_code": ("cli", "timeout", "max_turns", "effort", "extra_args", "mcp_config", "strict_mcp_config",
                    "allowed_tools", "disallowed_tools", "restrict_tools", "permission_mode", "system_mode",
                    "persist_session", "kill_grace", "env_unset", "cwd"),
    "anthropic": ("api_key_env", "base_url", "timeout", "prices", "retries", "backoff", "anthropic_version",
                  "extra_body"),
    "openai_compat": ("base_url", "base_url_env", "api_key_env", "timeout", "vision", "prices", "extra_body",
                      "retries", "backoff", "max_tokens_key"),
    "scripted": ("replies", "default"),
}
_ALIASES = {"claude-code": "claude_code", "cc": "claude_code", "openai": "openai_compat", "deepseek": "openai_compat"}
_SECRET_KEYS = re.compile(r"^(api_?key|key|token|secret|password|auth(orization)?)$", re.I)
_PROFILE_META = ("description", "notes")


# ------------------------------------------------------------------------------------------------ configuration
def load_config(path=None) -> dict:
    """The TOML model configuration: the argument, else $N2S_MODELS, else configs/models.toml; {} if missing."""
    import tomllib
    p = Path(path or os.environ.get(ENV_CONFIG) or DEFAULT_CONFIG)
    if not p.exists():
        if path or os.environ.get(ENV_CONFIG):
            raise FileNotFoundError(f"model configuration not found: {p}")
        return {"profiles": {}}
    with open(p, "rb") as fh:
        cfg = tomllib.load(fh)
    cfg.setdefault("profiles", {})
    return cfg


def profiles(config=None) -> list:
    """Names of the configured profiles."""
    cfg = config if config is not None else load_config()
    return sorted((cfg.get("profiles") or {}))


def resolve_profile(profile: str | None = None, config=None) -> str:
    """Profile name: the argument, else $N2S_MODEL_PROFILE, else the config's `default`, else claude-code-opus."""
    if profile:
        return profile
    env = os.environ.get(ENV_PROFILE, "").strip()
    if env:
        return env
    cfg = config if config is not None else load_config()
    return str(cfg.get("default") or DEFAULT_PROFILE)


def make_provider(provider: str, model: str, **kw) -> ModelClient:
    """One provider client. Unknown or key-like settings raise ValueError (a key never goes into configuration)."""
    provider = _ALIASES.get(provider, provider)
    if provider not in _PROVIDER_KEYS:
        raise ValueError(f"unknown provider {provider!r} (known: {', '.join(sorted(_PROVIDER_KEYS))})")
    for k in kw:
        if _SECRET_KEYS.match(k):
            raise ValueError(f"profile setting {k!r} looks like a secret: keys are never stored in configuration, "
                             f"name the environment variable that holds it with api_key_env")
    kw = {k: v for k, v in kw.items() if k not in _PROFILE_META}
    bad = sorted(set(kw) - set(_PROVIDER_KEYS[provider]))
    if bad:
        raise ValueError(f"provider {provider!r} does not take {', '.join(bad)}")
    if provider == "claude_code":
        return ClaudeCodeClient(model=model, **kw)
    if provider == "anthropic":
        return AnthropicClient(model=model, **kw)
    if provider == "openai_compat":
        return OpenAICompatClient(model=model, **kw)
    return ScriptedClient(model=model or "scripted", **kw)


def client_for_profile(profile: str, config=None, model: str | None = None) -> ModelClient:
    """The bare provider client of a profile name or an inline spec (no cache, no ledger); `model` replaces the
    profile's model (same endpoint and settings, another model)."""
    cfg = config if config is not None else load_config()
    prof = (cfg.get("profiles") or {}).get(profile)
    if prof is not None:
        prof = dict(prof)
        try:
            provider = prof.pop("provider")
        except KeyError:
            raise ValueError(f"profile {profile!r} has no provider") from None
        m = prof.pop("model", "")
        return make_provider(provider, model or m, **prof)
    if ":" not in profile:
        raise ValueError(f"unknown model profile {profile!r} (known: {', '.join(profiles(cfg)) or 'none'}; "
                         f"or give an inline spec provider:model[@base_url])")
    provider, rest = profile.split(":", 1)
    m, _, base = rest.partition("@")
    return make_provider(provider, model or m, **({"base_url": base} if base else {}))


def get_client(profile: str | None = None, *, model: str | None = None, cache_dir=None, cache_mode: str | None = None,
               ledger=None, config=None, config_path=None) -> ModelClient:
    """The client of a profile (see resolve_profile), optionally with another `model` on the same endpoint, wrapped
    in the replay cache (when a cache directory is given or $N2S_CACHE_DIR is set and the mode is not 'off') and in
    the ledger (when a ledger path is given or $N2S_MODEL_LEDGER is set)."""
    cfg = config if config is not None else load_config(config_path)
    name = resolve_profile(profile, cfg)
    client = client_for_profile(name, cfg, model)
    cache_dir = cache_dir or os.environ.get(ENV_CACHE_DIR) or None
    mode = cache_mode or os.environ.get(ENV_CACHE_MODE) or "readwrite"
    if mode not in CACHE_MODES:
        raise ValueError(f"cache mode {mode!r} not in {CACHE_MODES}")
    if cache_dir and mode != "off":
        client = CachedClient(client, cache_dir, mode)
    ledger = ledger or os.environ.get(ENV_LEDGER) or None
    if ledger:
        client = LedgerClient(client, ledger, name)
    return client


# ------------------------------------------------------------------------------------------------ cache
def _safe(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", s or "") or "_"


def _read_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _lock_fd(fd: int, blocking: bool = False) -> bool:
    try:
        if fcntl is not None:
            fcntl.flock(fd, fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB))
        elif msvcrt is not None:      # pragma: no cover - Windows
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_LOCK if blocking else msvcrt.LK_NBLCK, 1)
        return True
    except OSError:
        return False


def _unlock_fd(fd: int) -> None:
    try:
        if fcntl is not None:
            fcntl.flock(fd, fcntl.LOCK_UN)
        elif msvcrt is not None:      # pragma: no cover - Windows
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    except OSError:
        pass


class CachedClient(ModelClient):
    """Replay cache: one JSON file per (provider, model, request fingerprint) in `cache_dir`.

    Modes: readwrite (hit -> stored reply, miss -> live call, stored if ok) | read (a miss is an error and makes no
    call) | write (always call, store) | off (pass through). Only successful replies with text or tool calls are
    stored (a failed or empty reply is never replayed); a replayed reply has cached=True. Files are written
    atomically.

    In readwrite mode concurrent identical requests (threads or processes) make one live call. The caller takes an
    exclusive OS lock (flock; msvcrt.locking on Windows) on `<entry>.lock`; the others poll for the stored reply and
    for the lock. The OS releases the lock when its holder exits or is killed (SIGKILL, OOM, a crash), so a dead
    holder never blocks anyone: the next caller takes the lock at once and makes the call itself. A caller still
    waiting after `lock_wait` seconds (a live but stuck holder) makes the call without the lock. The lock file holds
    "host:pid" of its holder for inspection and is removed on release."""

    def __init__(self, inner: ModelClient, cache_dir=None, mode: str = "readwrite", lock_wait: float = 1800.0,
                 poll: float = 1.0):
        d = cache_dir or os.environ.get(ENV_CACHE_DIR)
        if not d:
            raise ValueError(f"CachedClient needs cache_dir or ${ENV_CACHE_DIR}")
        if mode not in CACHE_MODES:
            raise ValueError(f"cache mode {mode!r} not in {CACHE_MODES}")
        self.inner, self.dir, self.mode = inner, Path(d), mode
        self.provider, self.model = inner.provider, inner.model
        self.lock_wait, self.poll = float(lock_wait), float(poll)
        self.dir.mkdir(parents=True, exist_ok=True)

    def describe(self) -> dict:
        return {**self.inner.describe(), "cache": str(self.dir), "cache_mode": self.mode}

    def path(self, req: ModelRequest) -> Path:
        return self.dir / f"{_safe(self.provider)}__{_safe(self.model)}__{req.fingerprint()[:32]}.json"

    def _hit(self, p: Path):
        d = _read_json(p) if p.exists() else None
        if d is None:
            return None
        r = ModelResponse.from_dict(d)
        r.cached = True
        return r

    @staticmethod
    def storable(r: ModelResponse) -> bool:
        """Only a successful live reply that says something (text or tool calls) is stored."""
        return r.ok and not r.cached and bool((r.text or "").strip() or r.tool_calls)

    def complete(self, req: ModelRequest) -> ModelResponse:
        if self.mode == "off":
            return self.inner.complete(req)
        fp = req.fingerprint()
        p = self.dir / f"{_safe(self.provider)}__{_safe(self.model)}__{fp[:32]}.json"
        if self.mode in ("readwrite", "read"):
            r = self._hit(p)
            if r is not None:
                return r
        if self.mode == "read":
            return ModelResponse("", self.provider, self.model, error="cache miss in read-only replay mode")
        lock, fd = p.with_suffix(".lock"), None
        if self.mode == "readwrite":
            fd, held = self._acquire(lock)
            if fd is None and held:               # another caller is making this call: wait for its reply
                r, fd = self._wait(lock, p)
                if r is not None:
                    return r
            if fd is not None:
                r = self._hit(p)                  # stored between our first look and taking the lock
                if r is not None:
                    self._release(lock, fd)
                    return r
        try:
            r = self.inner.complete(req)
            if self.storable(r):
                self._store(req, r, fp, p)
            return r
        finally:                                  # the lock goes only after the reply is written
            if fd is not None:
                self._release(lock, fd)

    @staticmethod
    def _acquire(lock: Path) -> tuple:
        """(fd, held): fd of the lock file when this caller now holds the lock, else None; held is True when another
        caller holds it (False when the lock file cannot be used at all, e.g. a read-only directory)."""
        for _ in range(8):
            try:
                fd = os.open(lock, os.O_CREAT | os.O_RDWR, 0o644)
            except OSError:
                return None, False
            if not _lock_fd(fd):
                os.close(fd)
                return None, True
            try:                                  # the holder we waited for may have removed the file meanwhile:
                same = os.fstat(fd).st_ino == os.stat(lock).st_ino   # then we locked an orphan; lock the new one
            except OSError:
                same = False
            if same:
                try:
                    os.ftruncate(fd, 0)
                    os.write(fd, f"{socket.gethostname()}:{os.getpid()}\n".encode())
                except OSError:
                    pass
                return fd, False
            _unlock_fd(fd)
            os.close(fd)
        return None, True

    @staticmethod
    def _release(lock: Path, fd: int) -> None:
        try:
            lock.unlink()                         # first, while still held: a waiter that opened it re-checks
        except OSError:
            pass
        _unlock_fd(fd)
        try:
            os.close(fd)
        except OSError:
            pass

    def _wait(self, lock: Path, p: Path) -> tuple:
        """Wait for the holder: (stored reply, None), or (None, fd) once this caller holds the lock (the holder
        finished without a usable reply, or died), or (None, None) after lock_wait (call without the lock)."""
        t0 = time.monotonic()
        while time.monotonic() - t0 < self.lock_wait:
            time.sleep(min(self.poll, max(0.0, self.lock_wait - (time.monotonic() - t0))))
            r = self._hit(p)
            if r is not None:
                return r, None
            fd, held = self._acquire(lock)
            if fd is not None:
                return None, fd
            if not held:
                return None, None
        return self._hit(p), None

    def _store(self, req: ModelRequest, r: ModelResponse, fp: str, p: Path) -> None:
        d = r.to_dict()
        d["cached"] = False
        d["request"] = {"tag": req.tag, "fingerprint": fp,
                        "system_sha": hashlib.sha256(req.system.encode()).hexdigest(),
                        "sample": req.sample, "time": time.strftime("%Y-%m-%dT%H:%M:%S")}
        if req.tools:
            d["request"]["tools"] = [t.name for t in req.tools]
        tmp = p.with_name(f"{p.name}.{os.getpid()}.{threading.get_ident()}.tmp")
        tmp.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, p)


# ------------------------------------------------------------------------------------------------ ledger
_LEDGER_LOCK = threading.Lock()


class LedgerClient(ModelClient):
    """Appends one JSON line per call to `ledger` (cache hits included, marked cached=true; their tokens and cost
    are those of the original call, so sum live calls with `not cached`)."""

    def __init__(self, inner: ModelClient, ledger=None, profile: str = ""):
        path = ledger or os.environ.get(ENV_LEDGER)
        if not path:
            raise ValueError(f"LedgerClient needs a ledger path or ${ENV_LEDGER}")
        self.inner, self.ledger, self.profile = inner, Path(path), profile
        self.provider, self.model = inner.provider, inner.model
        self.ledger.parent.mkdir(parents=True, exist_ok=True)

    def describe(self) -> dict:
        return {**self.inner.describe(), "ledger": str(self.ledger), "profile": self.profile}

    def record(self, req: ModelRequest, r: ModelResponse) -> dict:
        u = r.usage or {}
        rec = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "profile": self.profile, "provider": r.provider,
               "model": r.model, "tag": req.tag,
               "input_tokens": int(u.get("input_tokens") or 0), "output_tokens": int(u.get("output_tokens") or 0),
               "cache_read": int(u.get("cache_read") or 0), "cache_write": int(u.get("cache_write") or 0),
               "turns": u.get("turns"), "latency_s": round(float(r.latency_s or 0.0), 3),
               "duration_api_s": (round(r.raw["duration_api_ms"] / 1000.0, 3)
                                  if isinstance((r.raw or {}).get("duration_api_ms"), (int, float)) else None),
               "cost_usd": r.cost_usd, "cached": bool(r.cached), "ok": r.ok,
               "error": (r.error or "")[:300] or None, "stop_reason": r.stop_reason,
               "fingerprint": req.fingerprint()[:16], "sample": req.sample, "n_images": req.n_images(),
               "n_tools": len(req.tools), "n_tool_calls": len(r.tool_calls), "meta": req.meta}
        return rec

    def complete(self, req: ModelRequest) -> ModelResponse:
        r = self.inner.complete(req)
        line = json.dumps(self.record(req, r), ensure_ascii=False, default=str) + "\n"
        with _LEDGER_LOCK, open(self.ledger, "a", encoding="utf-8") as fh:
            fh.write(line)
        return r


def read_ledger(path) -> list:
    """All records of a ledger file (malformed lines skipped)."""
    out = []
    p = Path(path)
    if not p.exists():
        return out
    for ln in p.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(ln))
        except ValueError:
            continue
    return out


# ------------------------------------------------------------------------------------------------ round-2 adapter
_DATA_URL = re.compile(r"^data:([\w/+.-]+)?(;base64)?,(.*)$", re.S)


def _part_image(part: dict):
    url = ((part.get("image_url") or {}).get("url") if isinstance(part.get("image_url"), dict)
           else part.get("image_url")) or ""
    m = _DATA_URL.match(url)
    if m and m.group(2):
        return base64.b64decode(m.group(3))
    if url.startswith("file://"):
        return url[len("file://"):]
    raise ValueError("only data: and file:// image URLs can be sent through the model layer")


def request_from_chat(messages: list, *, temperature: float | None = 0.0, max_tokens: int = 4096,
                      sample_id: int = 0, tag: str = "", json_output: bool = False) -> ModelRequest:
    """A ModelRequest from OpenAI-style chat messages (round 2's llm.chat input). System messages become the system
    text. A content list that mixes text and image_url parts becomes a Message with ordered `parts` (the order is
    sent as given and hashed); text-only content is joined with newlines; image-only content becomes an image-only
    message. data: image URLs are decoded to bytes, file:// URLs become paths; other URLs raise ValueError."""
    system, msgs = [], []
    for m in messages:
        role, content = m.get("role", "user"), m.get("content")
        parts = [("text", content)] if isinstance(content, str) else []
        for part in content if isinstance(content, list) else []:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "text":
                parts.append(("text", part.get("text", "")))
            elif part.get("type") == "image_url":
                parts.append(("image", _part_image(part)))
        texts = [v for k, v in parts if k == "text"]
        imgs = [v for k, v in parts if k == "image"]
        if role == "system":
            if imgs:
                raise ValueError("images in a system message cannot be sent through the model layer")
            system.append("\n".join(texts))
            continue
        role = "assistant" if role == "assistant" else "user"
        if texts and imgs:
            msgs.append(Message(role, parts=parts))
        else:
            msgs.append(Message(role, "\n".join(texts), imgs))
    return ModelRequest(system="\n\n".join(system), messages=msgs, max_tokens=max_tokens, temperature=temperature,
                        json_output=json_output, tag=tag, sample=int(sample_id or 0))


def chat_result(r: ModelResponse) -> dict:
    """Round 2's llm.chat return shape from a ModelResponse."""
    u = r.usage or {}
    return {"text": r.text, "usage": {"in": int(u.get("input_tokens") or 0), "out": int(u.get("output_tokens") or 0)},
            "latency": r.latency_s, "cached": r.cached, "model": r.model, "cost_usd": r.cost_usd}


__all__ = ["get_client", "load_config", "profiles", "resolve_profile", "make_provider", "client_for_profile",
           "CachedClient", "LedgerClient", "read_ledger", "request_from_chat", "chat_result", "DEFAULT_PROFILE",
           "CACHE_MODES"]
