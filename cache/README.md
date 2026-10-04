# LLM records

This directory holds the complete record of the project's LLM calls. With the response cache, every LLM-dependent
result of the paper can be replayed without API access and without cost.

## `llm_cache.tar.gz`: response cache

The archive is a copy of the cache directory `cache/llm/` on the experiment server, taken after all round-2 runs had
finished.

* **Contents.** 8,492 cached responses as `llm/<first two hex digits>/<key>.json`.
* **Lock files.** The empty `*.json.lock` files are per-key locks that prevent concurrent workers from writing the
  same entry twice. They carry no data.
* **Key.** The SHA-256 of the JSON list `[model, messages, params, sample_id]`; see `src/n2s/llm.py:_key`. A repeated
  request with the same model, messages, decoding parameters and sample index is therefore answered from the cache.
* **Entry format.** Each entry is a JSON object with the fields:

  | Field | Content |
  |---|---|
  | `text` | response text |
  | `usage` | `{"in": …, "out": …}` token counts |
  | `latency` | original latency in seconds |
  | `model` | model name |
  | `cached` | flag |

  Entries contain no request headers and no credentials.

To replay the experiments, extract the archive next to the code checkout and point the client to it:

```bash
tar -xzf cache/llm_cache.tar.gz -C ../cache          # creates ../cache/llm/
export N2S_CACHE=$PWD/../cache/llm
```

Reported LLM times include the original latency of cached calls (`latency`). The paper's cost tables therefore do not
depend on whether a call was replayed.

## `llm_ledger.jsonl`: call ledger

The ledger has one JSON line per live (non-cached) LLM call made by the project's code, from the first experiments
(2026-10-03) to the end of round 2 (2026-10-05, UTC+8). It covers development runs, the final runs and the VLM
evaluations. Each line has the fields:

| Field | Content |
|---|---|
| `t` | Unix time |
| `model` | model name |
| `in`, `out` | input and output tokens |
| `latency` | seconds |
| `usd_est` | cost estimate from the list prices in `src/n2s/llm.py:PRICES` |
| `tag` | method, circuit and call kind |

Summary (8,736 parseable records):

| Model | Calls | Estimated cost (USD) |
|---|---|---|
| claude-sonnet-5 | 3,723 | 96.36 |
| gpt-6-astra | 2,360 | 193.62 |
| grok-4.6 | 1,522 | 77.70 |
| claude-opus-5-5 | 533 | 6.34 |
| claude-haiku-4-5-20251001 | 388 | 3.42 |
| deepseek-chat | 210 | 0.20 |
| **Total** | **8,736** | **377.63** |

In total: 37.0 M input tokens and 11.7 M output tokens. Costs are list-price estimates; actual proxy billing may
differ.

**Data-quality note.** One record was cut off when the experiment server crashed (2026-10-05, 00:26 UTC+8). The next
record, written after the restart, continues on the same line. The file is kept unmodified; parsers should split such a
line at the second `{"t":` or skip it.
