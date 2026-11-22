# Model access: running the framework on your own model API

The framework does not depend on a model provider. Circuit analysis, editor operations (xschem), the save / reopen
/ netlist / verify gate, checks, repairs, selection and the run records all talk to one interface. That interface
is `n2s.model.ModelClient`: `complete(ModelRequest) -> ModelResponse`. Which model answers is a configuration choice
(a *profile*). Every access mode runs the same pipeline and builds the same request text.

```
  circuit analysis · house rules · exemplars ─┐
  editor ops (xschem) · gate · checks ────────┼──> drivers (n2s.studio.drivers) ──> ModelRequest
  selection · records / ledger ───────────────┘                                        │
                                                                                        v
           ModelClient ── CachedClient (replay) ── LedgerClient (tokens, cost, latency) ── provider
                                                                                        │
                    claude_code (Claude Code CLI, subscription) | anthropic (Messages API) |
                    openai_compat (any /chat/completions endpoint) | scripted (tests)
```

## 1. Access modes

| Mode | How the model is reached | Used for |
|---|---|---|
| `claude_code` (default) | the local `claude -p --output-format json` CLI on a Claude subscription, no key | all our development and experiments (Claude Opus 5.5) |
| `anthropic` | Anthropic Messages API with your key | your own Anthropic account |
| `openai_compat` | any OpenAI-compatible `/chat/completions` endpoint (OpenAI, DeepSeek, a local vLLM or Ollama server, a proxy) | other vendors and self-hosted models |
| `scripted` | fixed replies | tests and dry runs |
| interactive / agent | Claude Code drives the n2s MCP tools itself (`.mcp.json`, `src/n2s/studio/mcp_server.py`; `SKILL.md`) | interactive work in the editor |

## 2. Configure a profile

Profiles live in `configs/models.toml`. To use another file, set `$N2S_MODELS=/path/to/models.toml`.

**Keys never go in the file.** A profile names the *environment variable* that holds the key (`api_key_env`). The
loader refuses a profile that contains `api_key`, `token`, `secret` or `password`.

```toml
[profiles.my-gpt]
provider = "openai_compat"
model = "gpt-5.5"
base_url = "https://api.openai.com/v1"
api_key_env = "OPENAI_API_KEY"
prices = [1.25, 10.0, 0.125, 0.0]   # USD per million tokens: input, output, cache read, cache write (reporting only)

[profiles.my-local]
provider = "openai_compat"
model = "qwen3-coder"
base_url = "http://localhost:8000/v1"
api_key_env = "LOCAL_LLM_KEY"        # any non-empty value if the server ignores keys
vision = false                       # the look -> fix step needs images; set false for a text-only model

[profiles.my-anthropic]
provider = "anthropic"
model = "claude-opus-5-5"
api_key_env = "ANTHROPIC_API_KEY"
```

Put the key in your shell or in `.env`, which is gitignored:
`export OPENAI_API_KEY=...`.

**Choosing a profile.** In order of precedence:
1. the argument `get_client("<name>")`, or the harness flag `--profile <name>`;
2. `$N2S_MODEL_PROFILE`;
3. `default` in `configs/models.toml`, which is `claude-code-opus`.

**Inline specs.** These work without a profile: `--profile openai_compat:gpt-5.5@https://api.openai.com/v1` or
`--profile anthropic:claude-opus-5-5`.

## 3. Run the same pipeline on your model

```bash
# one netlist, method arm, your profile
python3 scripts/r7/run_studio.py --split dev --arm llm_draft_loop --ids ar-4369 --profile my-gpt --out-root runs/mine
```

```bash
# the editor-scripting baseline on the same profile
python3 scripts/r7/run_direct.py --split dev --ids ar-4369 --profile my-gpt --out-root runs/mine
```

```bash
# tables (one profile per table; the records carry the profile and the model)
python3 scripts/r7/analyze7.py --split dev --root runs/mine --arms llm_draft_loop --out runs/mine/table.md
```

**What stays identical across providers:**
- **The request.** Same system text, user text, images, max_tokens and JSON mode. The request fingerprint
  (`ModelRequest.fingerprint`) does not depend on the provider.
- **The gate.** Every version is saved by xschem, reopened, netlisted by xschem and compared with the deck by name
  and by isomorphism, before it can be delivered.
- **The budget.** At most 5 answered calls per pair for the method. Format retries count against it.

**What can differ:**
- **Sampling controls.** The Claude Code CLI does not take `temperature`. The API providers send it when the
  request sets it.
- **Images.** The look -> fix step sends the rendered picture of the saved file. An `openai_compat` profile with
  `vision = false` sends the text only, so the model fixes from the gate's findings without the picture.
- **Cost accounting.** The CLI reports subscription usage. The APIs report tokens, priced with the profile's
  `prices`.

## 4. Replay cache and ledger

- **Replay cache.** `CachedClient` (`$N2S_CACHE_DIR`, `--cache-dir`; mode `readwrite` | `read` | `off`) answers an
  identical request from disk. Re-running a frozen commit therefore costs no model calls.
  - Requests carry no paths or wall-clock values, and do not depend on `PYTHONHASHSEED`.
  - A cache entry is keyed by provider, model and request fingerprint (`<provider>__<model>__<fingerprint>.json`),
    so several backbones can share one cache directory without answering each other's requests.
- **Ledger.** `LedgerClient` writes one JSON line per call, with tokens, latency, cost estimate, cache hit and the
  caller's tag. analyze7's Cost table reads it.

## 5. Add a provider

1. Subclass `n2s.model.base.ModelClient` in `src/n2s/model/providers.py`. Implement
   `complete(req: ModelRequest) -> ModelResponse` (set `text`, `data` via `extract_json` when `req.json_output`,
   `usage`, `latency_s` and `error` on failure), and `describe()`.
2. Register it in `client.make_provider` and `_PROVIDER_KEYS`, with the settings it accepts. Unknown settings are
   refused.
3. Add a request-body test next to the existing ones in `tests/round7/test_model.py`:
   - `test_anthropic_request_body_and_reply`;
   - `test_openai_compat_request_body_and_tool_calls`.

   The framework itself needs no change.

## 6. Code map
| File | Content |
|---|---|
| `src/n2s/model/base.py` | `ModelRequest`, `ModelResponse`, `Message` (text, images, ordered parts), `ToolSpec` / `ToolCall` / `ToolResult`, `extract_json` |
| `src/n2s/model/providers.py` | `ClaudeCodeClient`, `AnthropicClient`, `OpenAICompatClient`, `ScriptedClient`, prices |
| `src/n2s/model/client.py` | profiles, `get_client`, `CachedClient`, `LedgerClient`, the round-2 chat adapter |
| `configs/models.toml` | the profiles |
| `tests/round7/test_model.py` | fingerprints, cache, ledger, profiles, CLI command and parsing, API request bodies, key redaction |
