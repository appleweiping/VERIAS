"""n2s.model - the independent, configurable model access layer (round 7; ported from round 6/6b). Stdlib only.

    from n2s.model import Message, ModelRequest, get_client
    client = get_client()                      # profile: argument > $N2S_MODEL_PROFILE > configs/models.toml default
    r = client.complete(ModelRequest(system="You draw schematics.", messages=[Message("user", "Plan this ...")]))
    r.ok, r.text, r.data, r.usage, r.cost_usd, r.latency_s

base.py       ModelRequest / ModelResponse / Message (text + images, or ordered parts) / ToolSpec / ToolCall /
              ToolResult, extract_json
providers.py  ClaudeCodeClient (`claude -p`, subscription, default), AnthropicClient, OpenAICompatClient,
              ScriptedClient; terminate_all() stops the CLI process groups still in flight (for harnesses)
client.py     profiles (configs/models.toml), get_client, CachedClient (replay), LedgerClient (JSONL), and the
              round-2 adapter (request_from_chat / chat_result; see client.py for how llm.chat() can delegate)

Environment: N2S_MODEL_PROFILE (profile), N2S_MODELS (config file), N2S_CACHE_DIR / N2S_CACHE_MODE (replay cache),
N2S_MODEL_LEDGER (ledger), N2S_CLAUDE_CLI (path of the claude CLI); API keys only in the variables profiles name.
"""
from .base import Message, ModelClient, ModelError, ModelRequest, ModelResponse, extract_json  # noqa: F401
from .base import ToolCall, ToolResult, ToolSpec  # noqa: F401
from .client import CachedClient, LedgerClient, client_for_profile, get_client, load_config  # noqa: F401
from .client import chat_result, make_provider, profiles, read_ledger, request_from_chat, resolve_profile  # noqa: F401
from .providers import AnthropicClient, ClaudeCodeClient, OpenAICompatClient, ScriptedClient  # noqa: F401
from .providers import PRICES, price, terminate_all  # noqa: F401

__all__ = ["Message", "ModelClient", "ModelError", "ModelRequest", "ModelResponse", "extract_json",
           "ToolCall", "ToolResult", "ToolSpec",
           "CachedClient", "LedgerClient", "client_for_profile", "get_client", "load_config", "chat_result",
           "make_provider", "profiles", "read_ledger", "request_from_chat", "resolve_profile",
           "AnthropicClient", "ClaudeCodeClient", "OpenAICompatClient", "ScriptedClient", "PRICES", "price",
           "terminate_all"]
