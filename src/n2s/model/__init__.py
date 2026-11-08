"""n2s.model - the independent, configurable model access layer (round 6). See base.py / providers.py / client.py."""
from .base import Message, ModelClient, ModelError, ModelRequest, ModelResponse, extract_json  # noqa: F401
from .base import ToolCall, ToolResult, ToolSpec  # noqa: F401  (round 6b: native tool calling)
from .client import CachedClient, LedgerClient, get_client, load_config  # noqa: F401
from .providers import AnthropicClient, ClaudeCodeClient, OpenAICompatClient, ScriptedClient  # noqa: F401
