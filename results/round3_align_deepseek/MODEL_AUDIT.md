# DeepSeek model and thinking-mode audit

The frozen pilot requested `deepseek-chat` with `temperature=0` and `max_tokens=4000`. It did **not** explicitly set `thinking` or `reasoning_effort`. A requested alias, a returned model ID, and an inference mode are distinct facts.

A read-only authenticated `GET https://api.deepseek.com/models` at 2026-10-16 03:15:19 UTC returned `deepseek-flash` (display name DeepSeek-V4.1-Flash) and `deepseek-v4-pro` (display name DeepSeek-V4-Pro), both supporting low/high/max effort with high as the default. The exact discovery response is retained in `deepseek_models_discovery.json`. This request generated no completion.

Current [model documentation](https://api-docs.deepseek.com/api/list-models/) and [thinking-mode documentation](https://api-docs.deepseek.com/guides/thinking_mode/) describe mode separately from model identity; current explicit model IDs default to thinking enabled/high. The historical chat/reasoner aliases once distinguished modes, but the current discovery response does not list those aliases. The pilot's alias still returned two successful Flash responses. The old response records do not preserve reasoning-field presence, so historical effective mode must not be reconstructed from today's defaults or from latency.

| Evidence | Returned provider identity | Mode evidence |
|---|---|---|
| Ten exact-prompt cache reuses in primary v2 | Not recorded; unknown | No explicit mode; provider response mode unrecorded |
| Two fresh primary v2 responses | `deepseek-flash`, response IDs retained | No explicit mode; full response metadata was not yet retained |
| Separate one-case integration smoke | `deepseek-flash`, ID and system fingerprint retained | Explicit enabled/high; returned reasoning field present, 3,159 reasoning tokens |
| Final production closure: telescopic OTA and high-speed comparator | `deepseek-flash`, IDs and system fingerprints retained | Explicit enabled/high, max_tokens=8192 fixed before both calls; both finished with stop |

The explicit-mode smoke is in `../round3_model_mode_smoke`; it is not appended to the main statistical comparison. It uses the predefined 5T development circuit once, with a fresh cache, the same raw input, and the normal strict layout gate. Its validated plan yields a verified and fully visible J=0 drawing. No new LLM-source candidate survives geometry deduplication in this simple circuit and the selected source is `zsrc`; this is an interface/provenance smoke, not evidence of improved quality.

The client cache key includes requested model, messages, effective request parameters (including explicit thinking/effort when supplied), and sample ID. Different model IDs and modes do not share keys. A mutable alias may still point to a newer provider implementation while an old cached response is replayed. Explicit IDs are also provider-managed identifiers, not immutable weight hashes. Use a fresh cache for a fresh model-version experiment, and retain returned identity/fingerprint. Do not silently relabel old cached responses.

The final CLI supports `--model`, `--thinking enabled|disabled`, and `--reasoning-effort none|low|high|max` during `prepare`. Omitted mode controls preserve the old request configuration. The manifest freezes the effective parameters; `plans` uses that manifest. Later commands reject supplied thinking/effort flags rather than silently changing the frozen request. For example:

```sh
python scripts/run_align_deepseek.py prepare --out results/new_mode_run --data data/raw/align_examples --ids five_transistor_ota --model deepseek-flash --thinking enabled --reasoning-effort high --methods anchor_v3 --seeds 0
```

Then run `preflight`, `plans`, and `run` with the same output directory. Set a new `N2S_CACHE`/`N2S_LEDGER` for a fresh-call study. No additional multi-model campaign was conducted here.

New responses preserve endpoint/request parameters, returned model/ID/created/fingerprint/finish reason, complete usage counters, and only the presence/character count of reasoning content. Reasoning text is never persisted by this client. Current thinking mode ignores temperature; retaining `temperature=0` for backward compatibility is not a determinism guarantee. Six targeted regression cases plus seven existing arrangement-integration tests cover parameter forwarding, manifest locking, model/mode cache isolation and reasoning-text exclusion.

Through the frozen pilot there were 14 successful live responses (17,402 input and 5,373 output tokens). The separate explicit-mode smoke adds one successful response (796 input and 3,373 output tokens), giving 15 successful responses with 18,198 input and 8,746 output tokens before the final production closure. The final three-case closure reuses that 5T plan and makes exactly two additional successful calls (2,327 input and 15,040 output tokens), one each for the predefined telescopic OTA and high-speed comparator under the current protected-symmetry context. The task total is therefore **17 successful responses, 20,525 input tokens and 23,786 output tokens**. These last two requests explicitly log one HTTP attempt each; all other final production searches, including the independent fixed12 no-LLM acceptance, make zero calls. See `../round3_production_display` for frozen requests, actual field consumption and raw/display certificates. This closure is not appended to the original pilot comparison. The legacy client does not keep an HTTP-attempt/retry ledger, so these are successful-response counts, not a complete attempt count. Replays and search seeds add no completion calls.

The smoke reports zero prompt-cache hits and 796 misses; its current public peak/off-peak price envelope is USD 0.0021432–0.0042864, not an invoice. The smoke's original legacy cost-estimate field contains zero because `deepseek-flash` lacked a configured rate; that record remains preserved and is explicitly **not** a zero-cost claim. The final client and automatic reporter now use null/unavailable for unknown configured prices. See [official pricing](https://api-docs.deepseek.com/quick_start/pricing/) and the retained response usage. No all-task dollar total is invented for the twelve historical responses whose provider identity was not recorded at call time.
