# Final production generation and display acceptance

This appendix validates the final production path after the reader, soft-pair deduplication, option-context, protected-symmetry and display fixes. It is separate from the frozen primary pilot and does not replace its outcome table. All inputs are from the original fixed12 ALIGN set at source commit `8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18`; exact raw files and the upstream license/credit are in `inputs/`.

## Final acceptance results

All **18/18** scheduled generation jobs produced saved raw and display files that passed the full semantic certificate. Every presentation hash matches the saved file, every raw hash matches the search output, every actual branching junction is marked, and visibility did not regress. There are **36 verified draw.io files**, not 36 independent circuits. `visible_full` remains a separate criterion: 4/6 paired displays and 5/12 independent acceptance displays pass it. The other drawings remain semantically verified but have reported visibility limitations; this is not a claim that every parameter label is fully readable.

The three fixed paired cases use seed0, common 8 arrangement / 12 move / 8 label caps and two placement seeds per arrangement. The strong control uses the same hard constraints and matched allowed soft-edit counts. These are equal candidate caps, not equal realized unique counts. They establish the production API/verification/display connection, not a statistically powered model advantage.

| Case | LLM J | Strong no-LLM J | LLM-source unique candidates | LLM / control selected source | Executed candidates LLM / control |
|---|---:|---:|---:|---|---:|
| five_transistor_ota | 0 | 0 | 0 | zsrc / zsrc | 5 / 10 |
| telescopic_ota | 0 | 0 | 0 | zsrc / zsrc | 12 / 19 |
| high_speed_comparator | 5 | 5 | 6 | llm0 / beam | 26 / 26 |

J is the unchanged raw selection objective X + Lw. The high-speed comparator ties J while the LLM drawing has more bends (43 vs 38), slightly longer wire (7700 vs 7660), and greater area (1147600 vs 682500). Neither this tie nor the actual LLM candidate consumption is a quality-win claim. Full W/area/candidate counts are in `comparison.csv`; all rows, certificates and traces are retained.

The independent **release12** group uses `anchor_v3_twinE`, `plan_record=None`, seed0 and the same caps for all twelve cases. It makes no API calls and uses no model-conditioned edits. All 12 raw/display pairs pass; 5/12 displays pass `visible_full`. SC-filter completes in 439.9 seconds under the recorded concurrent workload and passes the complete context contract. Its final J=25 belongs to this final-source acceptance, not to the earlier options-only replay (J=21). No means from these groups are merged with the old pilot. Two separate three-worker pools ran concurrently, so wall times include contention and presentation work and are not a strict speed comparison.

For all three generated 5T instances (the two paired arms and independent release12), the common tail wire occupies one horizontal level y=390, `tail` and `vop` are physically attached visible names, and real junctions are preserved. Wire cleanup leaves wire length unchanged. `*.display.json` retains before/after certificates, accepted/rejected cleanup proposals and annotations; raw search metrics are not overwritten by presentation metrics.

## Model requests and actual field use

The 5T plan reuses the separate explicit-mode smoke (max_tokens=4000); it is revalidated in the current context and causes zero new calls. Telescopic OTA and high-speed comparator each make exactly one fresh request, predeclared as `deepseek-flash`, `thinking.type=enabled`, `reasoning_effort=high`, max_tokens=8192. Both return `deepseek-flash`, finish with `stop`, validate as `ok`, and preserve response IDs, fingerprints and usage. Requests, source and inputs were frozen before these two calls; neither request was tuned or retried after an outcome.

The two new calls use 2,327 input and 15,040 output tokens; configured price estimates are null because a current Flash rate is not configured. No invoice total is inferred. Including the earlier invalidated input-parser run, corrected pilot and one-case mode smoke, the task totals are **17 successful responses, 20,525 input and 23,786 output tokens**. Only these final two requests have an explicit one-attempt-per-case ledger; successful response counts for the older calls do not reconstruct every HTTP retry. Reused historical usage is not newly billed usage. See `../round3_align_deepseek/MODEL_AUDIT.md` for the ten primary cache records without provider-version identity.

`field_consumption_audit.json` records normalized blocks, arrangements, device order, actual direction and every filtering reason. All three plans provide a valid consumed direction and semantic tie order; 5T has one suggested hard-pair verdict filtered because that constraint is protected. The two fresh plans have zero filtered fields and request no soft edits. Their arrangement slots are 3 each; 5T has one. Geometry deduplication removes all LLM-source candidates in 5T/telescopic, while six actual high-speed comparator candidates survive and the selected source is llm0. Function words and port-role descriptions remain diagnostic fields. Accepted JSON is therefore not reported as automatic layout influence.

## Frozen files and replay

- `source_hashes.json`: per-file final runtime inventory; `engine_integrity_final.json` confirms every frozen file was unchanged after execution.
- `final_source_intersection.json`: all 111 archived src/probe/scripts files match the final local source byte-for-byte. Other gate inventories have different scopes; their aggregate hashes need not match this one.
- `runtime.tar.gz`: exact generating runtime, SHA256 `9b3f8a8671679a5249c60253decdf4bb55a069b4ba9e14517d109ac648f4e497`.
- `source_hashes.json` SHA256 `1d137a8908b706a9e9ddb67ee9c706abfa0f19e2e679471930fc5eff340713c8`; frozen requests SHA256 `7401704047aee5a9ba3a54df5db88c01b411742297fc35901919dd1265aa5b85`.
- `results.json`, `comparison.csv`: six paired rows; `release12/results.json`, `release12/comparison.csv`: twelve independent no-LLM rows. `artifacts/` and `release12/artifacts/` hold raw/display draw.io, display SVG, certificates, candidate traces and acceptance records.
- `runtime_environment.json` records actual Python/package versions; `requirements_source.txt` preserves repository requirements. `acceptance.py` is the exact executed driver with original server paths; `execution.log` records completion.

To replay one saved plan without a new API request, extract `runtime.tar.gz` into a fresh directory, recreate the recorded environment, and invoke this package's `replay.py` with that runtime. The replay helper verifies source and input hashes against the frozen manifests, requires the recorded deterministic environment, and disables API calls. For example:

```sh
mkdir replay_runtime
tar -xzf runtime.tar.gz -C replay_runtime
export PYTHONHASHSEED=0 N2S_PROFILE=r3 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2
python replay.py --runtime replay_runtime --case five_transistor_ota --method anchor_v3 --out replay_outputs/five_t_llm
python replay.py --runtime replay_runtime --case high_speed_comparator --release12 --out replay_outputs/highspeed_rules
```

Use a new output stem. Repeating an API request would be a new plan/model experiment, not an exact replay. These three development cases and the fixed12 acceptance are not described as unseen data.

The delivered replay helper was actually executed once with the saved 5T plan and recorded environment, with API disabled. Raw and display SHA256 both exactly match the original paired LLM artifacts; both certificates and full visibility pass, J=0. `replay_verified/` preserves stdout, output, row and verification record. This replay is excluded from experiment counts.
