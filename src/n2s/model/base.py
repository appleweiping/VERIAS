"""Model access layer: provider-neutral request/response types (round 6).

The framework (circuit analysis, editor operations, checks, records) never imports a provider. It builds a
`ModelRequest` (system text, messages with text and image FILES, an output contract) and receives a `ModelResponse`
(text, parsed JSON when requested, usage, cost, latency). Providers live in n2s.model.providers and are selected by
configuration (n2s.model.config), so the same framework runs with Claude Code on a subscription, the Anthropic API,
an OpenAI-compatible endpoint (DeepSeek, vLLM, a proxy) or a replay cache.

Tool calling (round 6b): a request may offer tools (`ToolSpec`: name, description, JSON-schema input); the reply then
carries `ToolCall`s, the caller runs them and answers in the next user turn with `ToolResult`s (text and image files).
The model layer only carries these; the engineering layer registers and executes the tools.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class ToolSpec:
    """A tool the model may call (round 6b): `input_schema` is a JSON schema of the call's input object."""
    name: str
    description: str
    input_schema: dict = field(default_factory=lambda: {"type": "object", "properties": {}})


@dataclass
class ToolCall:
    """One tool call in an assistant turn (round 6b); `id` links it to its ToolResult."""
    id: str
    name: str
    input: dict = field(default_factory=dict)


@dataclass
class ToolResult:
    """The outcome of one ToolCall, sent back in the next user turn (round 6b); `images` are local PNG/JPEG paths."""
    call_id: str
    content: str
    images: list = field(default_factory=list)
    is_error: bool = False


@dataclass
class Message:
    role: str                         # 'user' | 'assistant'
    text: str = ""
    images: list = field(default_factory=list)      # local PNG/JPEG paths shown with this message
    tool_calls: list = field(default_factory=list)    # ToolCall, assistant turns (round 6b)
    tool_results: list = field(default_factory=list)  # ToolResult, user turns (round 6b)


def _hash_image(h, p) -> None:
    try:
        h.update(hashlib.sha256(Path(p).read_bytes()).digest())
    except OSError:
        h.update(str(p).encode())


def _canon(v) -> bytes:
    return json.dumps(v, sort_keys=True, ensure_ascii=False, default=str).encode()


@dataclass
class ModelRequest:
    system: str
    messages: list
    max_tokens: int = 16000
    temperature: float | None = None
    json_output: bool = True          # the reply must contain one JSON object (parsed into ModelResponse.data)
    tag: str = ""                     # caller label for the ledger, e.g. 'plan:telescopic_ota'
    meta: dict = field(default_factory=dict)
    tools: list = field(default_factory=list)       # ToolSpec offered to the model (round 6b)
    # round 6b: index of an independent sample of an otherwise identical request (a baseline that repeats one prompt
    # and expects a fresh reply each time, e.g. EEschematic's example-description calls); 0 = the request itself.
    # Never sent to the provider; it only keeps the replay cache from answering sample k with sample j's reply.
    sample: int = 0

    def fingerprint(self) -> str:
        """Content hash (text + image bytes) used by the replay cache. Tool calls, tool results (with their image
        bytes), offered tools and a nonzero sample index are hashed only when present, so a plain request keeps its
        round-6 fingerprint and existing replay caches keep hitting (round 6b); their sections start with a NUL byte
        that prompt text lacks."""
        h = hashlib.sha256()
        h.update(self.system.encode())
        for m in self.messages:
            h.update(f"\n<{m.role}>\n".encode())
            h.update(m.text.encode())
            for p in m.images:
                _hash_image(h, p)
            if m.tool_calls:
                h.update(b"\x00tool_calls\x00" + _canon([[c.id, c.name, c.input] for c in m.tool_calls]))
            for r in m.tool_results:
                h.update(b"\x00tool_result\x00" + _canon([r.call_id, r.content, bool(r.is_error), len(r.images)]))
                for p in r.images:
                    _hash_image(h, p)
        h.update(json.dumps([self.max_tokens, self.temperature, self.json_output]).encode())
        if self.tools:
            h.update(b"\x00tools\x00" + _canon([[t.name, t.description, t.input_schema] for t in self.tools]))
        if self.sample:
            h.update(b"\x00sample\x00" + str(int(self.sample)).encode())
        return h.hexdigest()


@dataclass
class ModelResponse:
    text: str
    provider: str
    model: str
    data: dict | None = None
    usage: dict = field(default_factory=dict)        # input_tokens, output_tokens, cache_read, cache_write
    cost_usd: float | None = None
    latency_s: float = 0.0
    cached: bool = False
    error: str | None = None
    raw: dict = field(default_factory=dict)
    tool_calls: list = field(default_factory=list)  # ToolCall requested by the model (round 6b)
    stop_reason: str = ""                           # the provider's stop/finish reason, e.g. 'tool_use', 'end_turn'

    @property
    def ok(self) -> bool:
        return self.error is None

    def to_dict(self) -> dict:
        d = asdict(self)
        d.pop("raw", None)
        return d

    @classmethod
    def from_dict(cls, d: dict) -> ModelResponse:
        """Inverse of to_dict (replay cache): unknown keys are ignored, tool calls become ToolCall again."""
        r = cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        r.tool_calls = [c if isinstance(c, ToolCall) else ToolCall(**c) for c in (r.tool_calls or [])]
        return r


class ModelError(RuntimeError):
    pass


def extract_json(text: str):
    """First complete JSON object in a reply (```json fences allowed); None if there is none."""
    if not text:
        return None
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    cands = [m.group(1)] if m else []
    start = text.find("{")
    while start >= 0:
        depth, in_str, esc = 0, False, False
        for j in range(start, len(text)):
            ch = text[j]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
                continue
            if ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    cands.append(text[start:j + 1])
                    break
        start = text.find("{", start + 1) if not cands else -1
    for c in cands:
        try:
            v = json.loads(c)
            if isinstance(v, dict):
                return v
        except json.JSONDecodeError:
            continue
    return None


class ModelClient:
    """Interface every provider implements."""
    provider = "base"
    model = ""

    def complete(self, req: ModelRequest) -> ModelResponse:  # pragma: no cover - interface
        raise NotImplementedError

    def describe(self) -> dict:
        return {"provider": self.provider, "model": self.model}


__all__ = ["Message", "ModelRequest", "ModelResponse", "ModelClient", "ModelError", "extract_json",
           "ToolSpec", "ToolCall", "ToolResult"]
