"""Model access layer: provider-neutral request/response types (round 7, ported from round 6/6b).

Nothing here knows about circuits or about any provider. A caller builds a `ModelRequest` (system text, messages with
text and images, optional tools, an output contract) and receives a `ModelResponse` (text, parsed JSON when asked for,
tool calls, usage, cost, latency). Providers (n2s.model.providers) turn one request into one model call; the wrappers
in n2s.model.client add the replay cache and the ledger.

Images. `Message.images` and `ToolResult.images` hold local image FILE paths (str / Path) or raw image BYTES
(PNG / JPEG / GIF / WebP, sniffed). Both are hashed by content, so a path and the bytes of the same picture give the
same request fingerprint.

Order of text and images. A plain Message (`text` + `images`) leaves the order to the provider (Anthropic: images
first, OpenAI-compatible and Claude Code: text first). When the order matters (labels next to their pictures, images
before the prompt) give the message ORDERED `parts` instead: [("text", str) | ("image", path or bytes), ...]. Every
provider then sends the parts in that order, and the order is part of the request fingerprint. `text` and `images` of
such a message are derived from its parts (text parts joined with newlines; images in order), so code that only reads
`text` / `images` still sees the content.

Tool calling. A request may offer tools (`ToolSpec`: name, description, JSON-schema input). The reply then carries
`ToolCall`s; the caller runs them and answers in the next user turn with `ToolResult`s (text, images, error flag).
The model layer only carries these; the engineering layer registers and executes the tools.

Stdlib only.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class ToolSpec:
    """A tool the model may call; `input_schema` is a JSON schema of the call's input object."""
    name: str
    description: str
    input_schema: dict = field(default_factory=lambda: {"type": "object", "properties": {}})


@dataclass
class ToolCall:
    """One tool call in an assistant turn; `id` links it to its ToolResult."""
    id: str
    name: str
    input: dict = field(default_factory=dict)


@dataclass
class ToolResult:
    """The outcome of one ToolCall, sent back in the next user turn; `images` are paths or image bytes."""
    call_id: str
    content: str
    images: list = field(default_factory=list)
    is_error: bool = False


_PART_KINDS = ("text", "image")


@dataclass
class Message:
    role: str                                         # 'user' | 'assistant'
    text: str = ""
    images: list = field(default_factory=list)        # local PNG/JPEG paths or image bytes shown with this message
    tool_calls: list = field(default_factory=list)    # ToolCall (assistant turns)
    tool_results: list = field(default_factory=list)  # ToolResult (user turns)
    # optional ORDERED content [("text", str) | ("image", path or bytes)]; text/images are then derived from it
    parts: list = field(default_factory=list)

    def __post_init__(self):
        if not self.parts:
            return
        norm = []
        for p in self.parts:
            if not (isinstance(p, (tuple, list)) and len(p) == 2 and p[0] in _PART_KINDS):
                raise ValueError(f"Message.parts items are ('text', str) or ('image', path or bytes), not {p!r:.80}")
            if p[0] == "text" and not isinstance(p[1], str):
                raise ValueError("a ('text', ...) part holds a str")
            norm.append((p[0], p[1]))
        if self.tool_calls or self.tool_results:
            raise ValueError("Message.parts cannot be combined with tool calls or tool results")
        text = "\n".join(v for k, v in norm if k == "text")
        images = [v for k, v in norm if k == "image"]
        if (self.text or self.images) and (self.text != text or list(self.images) != images):
            raise ValueError("give a Message either ordered parts or text/images, not both")
        self.parts, self.text, self.images = norm, text, images


# ------------------------------------------------------------------------------------------------ images
_MAGIC = ((b"\x89PNG\r\n\x1a\n", "image/png"), (b"\xff\xd8\xff", "image/jpeg"), (b"GIF87a", "image/gif"),
          (b"GIF89a", "image/gif"))
_EXT = {"image/png": ".png", "image/jpeg": ".jpg", "image/gif": ".gif", "image/webp": ".webp"}


def sniff_mime(data: bytes, default: str = "image/png") -> str:
    """Media type of image bytes from their magic number."""
    for magic, mt in _MAGIC:
        if data.startswith(magic):
            return mt
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return default


def image_bytes(img) -> bytes:
    """The bytes of one image entry (a path or bytes); OSError if a path cannot be read."""
    if isinstance(img, (bytes, bytearray, memoryview)):
        return bytes(img)
    return Path(img).read_bytes()


def image_mime(img) -> str:
    """Media type of one image entry: from the file suffix when it names one, else from the content."""
    if not isinstance(img, (bytes, bytearray, memoryview)):
        suf = Path(img).suffix.lower()
        for mt, ext in _EXT.items():
            if suf == ext or (suf == ".jpeg" and mt == "image/jpeg"):
                return mt
    return sniff_mime(image_bytes(img))


def image_suffix(img) -> str:
    return _EXT.get(image_mime(img), ".png")


def _hash_image(h, img) -> None:
    try:
        h.update(hashlib.sha256(image_bytes(img)).digest())
    except OSError:
        h.update(str(img).encode())


def _canon(v) -> bytes:
    return json.dumps(v, sort_keys=True, ensure_ascii=False, default=str).encode()


# ------------------------------------------------------------------------------------------------ request / response
@dataclass
class ModelRequest:
    system: str
    messages: list
    max_tokens: int = 16000
    temperature: float | None = None
    json_output: bool = True          # the reply must contain one JSON object (parsed into ModelResponse.data)
    tag: str = ""                     # caller label for the ledger, e.g. 'plan:telescopic_ota'
    meta: dict = field(default_factory=dict)       # free-form, copied to the ledger; never sent, never hashed
    tools: list = field(default_factory=list)      # ToolSpec offered to the model
    # Index of an independent sample of an otherwise identical request (best-of-n, repeated prompts); 0 = the request
    # itself. Never sent to the provider; it only keeps the replay cache from answering sample k with sample j's reply.
    sample: int = 0

    def fingerprint(self) -> str:
        """Content hash used by the replay cache: system and message text, image BYTES, max_tokens, temperature and
        json_output. Ordered parts, tool calls, tool results, offered tools and a nonzero sample index are hashed only
        when present, so a plain request hashes exactly as in round 6 and round-6 replay caches keep hitting; their
        sections start with a NUL byte that prompt text lacks. `tag` and `meta` are not hashed."""
        h = hashlib.sha256()
        h.update(self.system.encode())
        for m in self.messages:
            h.update(f"\n<{m.role}>\n".encode())
            h.update(m.text.encode())
            for p in m.images:
                _hash_image(h, p)
            if m.parts:                       # the order of text and images (their content is hashed above)
                h.update(b"\x00parts\x00" + _canon([[k, v] if k == "text" else [k] for k, v in m.parts]))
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

    def n_images(self) -> int:
        return sum(len(m.images) + sum(len(r.images) for r in m.tool_results) for m in self.messages)


@dataclass
class ModelResponse:
    text: str
    provider: str
    model: str
    data: dict | None = None
    # input_tokens, output_tokens, cache_read, cache_write, turns (model turns used by this call)
    usage: dict = field(default_factory=dict)
    cost_usd: float | None = None     # list-price estimate (API) or the CLI's own figure (Claude Code)
    latency_s: float = 0.0
    cached: bool = False
    error: str | None = None
    raw: dict = field(default_factory=dict)          # provider details worth keeping (never the request, never keys)
    tool_calls: list = field(default_factory=list)   # ToolCall requested by the model
    stop_reason: str = ""                            # the provider's stop/finish reason, e.g. 'tool_use', 'end_turn'

    @property
    def ok(self) -> bool:
        return self.error is None

    @property
    def turns(self) -> int | None:
        t = (self.usage or {}).get("turns")
        return None if t is None else int(t)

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


def _object_end(text: str, start: int) -> int:
    """End (exclusive) of the brace-balanced span that opens at text[start] == '{' (braces inside JSON strings do not
    count); -1 when it never closes."""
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
                return j + 1
    return -1


def _json_object(s: str):
    try:
        v = json.loads(s)
    except (json.JSONDecodeError, ValueError):
        return None
    return v if isinstance(v, dict) else None


_FENCE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.S)
_JSON_START = re.compile(r"\{\s*[\"}]")


def extract_json(text: str):
    """The JSON object of a reply; None if there is none.

    A ```json fenced block is preferred when it parses. Otherwise the reply is scanned for TOP-LEVEL brace-balanced
    spans only, and the first one that parses as a JSON object is returned: a span that does not parse (prose such as
    "{braces}", or a malformed answer with a trailing comma, a // comment or single quotes) is skipped as a whole, so
    an object nested inside a malformed answer is never returned in its place. A '{' that never closes ends the
    search when it looks like the start of a JSON object ('{' then '"' or '}': a truncated answer, whose nested
    objects are not the answer either); any other unclosed '{' is a stray character and is skipped."""
    if not text:
        return None
    m = _FENCE.search(text)
    if m:
        v = _json_object(m.group(1))
        if v is not None:
            return v
    start = text.find("{")
    while start >= 0:
        end = _object_end(text, start)
        if end < 0:
            if _JSON_START.match(text, start):
                return None
            start = text.find("{", start + 1)
            continue
        v = _json_object(text[start:end])
        if v is not None:
            return v
        start = text.find("{", end)
    return None


class ModelClient:
    """Interface every provider and wrapper implements."""
    provider = "base"
    model = ""

    def complete(self, req: ModelRequest) -> ModelResponse:  # pragma: no cover - interface
        raise NotImplementedError

    def describe(self) -> dict:
        """Provider and model (never a key)."""
        return {"provider": self.provider, "model": self.model}


__all__ = ["Message", "ModelRequest", "ModelResponse", "ModelClient", "ModelError", "extract_json",
           "ToolSpec", "ToolCall", "ToolResult", "sniff_mime", "image_bytes", "image_mime", "image_suffix"]
