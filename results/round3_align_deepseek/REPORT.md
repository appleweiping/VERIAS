# ALIGN / DeepSeek integrated framework pilot

Development data; paired geometry outcomes. No human comprehension or unseen-source claim.

Manifest: `c206238fd9c847eb5645092c13c6e6e17ea758504508bbea5b74b9c70b3a711d`. Model: `deepseek-chat`.

| Method | Rows/planned | Verified/planned | Fully visible/planned | Mean X | Mean Lw | Mean J | Mean B | Mean W (wirelength) | Mean area | Mean wall (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| anchor_v3 | 16/16 | 15/16 | 6/16 | 2.53 | 0.27 | 2.80 | 30.53 | 7452.67 | 1240053.33 | 61.84 |
| anchor_v3_twinE | 16/16 | 15/16 | 7/16 | 2.40 | 0.27 | 2.67 | 29.67 | 7238.67 | 1134606.67 | 65.55 |
| c_proxy | 16/16 | 15/16 | 7/16 | 2.20 | 0.00 | 2.20 | 31.27 | 7918.00 | 1313100.00 | 61.28 |
| c_beam | 16/16 | 15/16 | 7/16 | 2.33 | 0.27 | 2.60 | 30.87 | 7470.00 | 1257573.33 | 61.66 |
| c_level | 16/16 | 15/16 | 7/16 | 2.33 | 0.27 | 2.60 | 30.33 | 7250.67 | 1153106.67 | 78.75 |

Paired ΔJ = DeepSeek − control (negative favors DeepSeek); only jointly verified pairs:

- anchor_v3_twinE: n=11, mean ΔJ=+0.182; win/tie/loss=2/6/3.
- c_proxy: n=11, mean ΔJ=+0.545; win/tie/loss=0/7/4.
- c_beam: n=11, mean ΔJ=+0.273; win/tie/loss=1/8/2.
- c_level: n=11, mean ΔJ=+0.182; win/tie/loss=1/8/2.

Failed/unverified rows: 5; missing rows: 0 (all failures retained).
Plans: 12/12; validation statuses: {'ok': 12}; live calls: 2; cached responses: 10; new live tokens in/out: 2591/898. Response token totals including reused cache records: 15064/4468 (cached response usage is historical, not new API usage).

New API cost estimate: USD 0.001103 using repository-configured rates USD 0.28/0.42 per million input/output tokens. This is not an invoice; provider prompt-cache discounts and current account pricing are not reconstructed.

API usage, requested model and provider response model (when available) are recorded in plans/*.json. Older reused cache records may lack the provider response model. The five arms share 8 arrangement, 12 move and 8 label evaluation caps, two seeds per arrangement, eligibility and selection. Early exhaustion/deduplication can reduce actual evaluations, reported per row. LLM planning time is extra and reported; no latency-credit claim is made. Hard pairs are fixed; non-LLM controls match the plan's soft-pair add/drop counts using topology scores. These are count-conditioned matched controls. Verified and fully visible are separate contract levels; neither is a human-readability score.

PLAN_V3 field audit: blocks/stages, primary/alternative order, bands, mirrors and validated satellites reach placement; signal_in/out reach direction normalization; primary order reaches tie-breaking; allowed pair verdicts reach soft constraints. function, block function and port_roles are diagnostic text only. Per-candidate sources, slots, parents, hashes, edits and gate outcomes are saved in artifacts/*.candidates.json; per-row counters show deduplication/refill and actual evaluations.

Default rule-only diagnostics (one generation, no search; not an equal-budget comparison):

Rows 12/12; verified 7/12.

Latency-derived extra-budget control (3 fixed dev circuits, two paired seed blocks; separate from primary):

- al_five_transistor_ota s0: extra moves=9, verified=True, ΔJ DeepSeek−extra-control=0, wall=4.789s.
- al_five_transistor_ota s100: extra moves=9, verified=True, ΔJ DeepSeek−extra-control=0, wall=1.279s.
- al_linear_equalizer s0: extra moves=2, verified=True, ΔJ DeepSeek−extra-control=1, wall=50.625s.
- al_linear_equalizer s100: extra moves=2, verified=True, ΔJ DeepSeek−extra-control=0, wall=44.294s.
- al_ring_oscillator s0: extra moves=1, verified=True, ΔJ DeepSeek−extra-control=0, wall=26.334s.
- al_ring_oscillator s100: extra moves=1, verified=True, ΔJ DeepSeek−extra-control=1, wall=31.286s.

This converts observed planner latency to an evaluation allowance; it does not guarantee equal wall time. Actual wall time and evaluation count remain separately reported. Four dev cases are repeated at seed blocks 0 and 100; the other eight acceptance cases remain development-exposed ALIGN data.
