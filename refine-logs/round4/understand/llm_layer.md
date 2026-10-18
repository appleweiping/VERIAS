# Round 4 / understand: the LLM layer and how its output is consumed

Scope: `src/n2s/{agent,llm,search,arrangement,config,ablation}.py`, `probe/m3/{agent,search,unique_search,place,context,drawing,config,hierarchy}.py`,
`scripts/{run_align_final,run_align_deepseek,run_bench}.py`, plus the R3b evidence in `results/round3b_final/` (formal_v4 rows,
candidate traces, plans, `CONSUMPTION_AUDIT_v4.json`) and the round-1/2 critic evidence (`results/PAPER_STATS.txt`,
`refine-logs/SELECTION_RESULT.txt`, `refine-logs/round3/method_proposals/A.md`).
All numbers below were recomputed from the delivered files (scratch scripts, read-only) unless marked "doc claim".
Nothing in the repository was modified.

---------------------------------------------------------------------------------------------------------------------

## 0. Three generations of "LLM layer" coexist in the code

| Generation | Entry point | What the LLM decides | Status |
|---|---|---|---|
| Round 1/2 "Schematic Intent" | `n2s.agent.run_agent` (src/n2s/agent.py:261-338), driven by `scripts/run_bench.py` (methods `agent_plan/agent_vis/agent_seeds/agent_roles/agent_labels`, run_bench.py:128-148) | circuit type, ports, **rails**, blocks, block order, symmetry pairs, axis devices, rows/cols sketch, relations, **label nets**; optional VLM critic rounds | Round-2 reproduction only. Final round-2 method `agent_labels` kept only `label_nets` (SELECTION.md). |
| R3 PLAN_V3 (historical 8/12/8) | `scripts/run_align_deepseek.py` -> `n2s.search.run_arrangement(unique_budget=None)` -> `probe.m3.search.run_method` | functional blocks over rule stages, primary + 2 alternative arrangements, satellites, soft-pair verdicts, signal_in/out | Frozen historical (results/round3_*) |
| R3b PLAN_V3 (current) | `scripts/run_align_final.py` -> `run_arrangement(unique_budget=UniqueBudget(24,...), selection_filter=filter_candidates)` -> `probe.m3.unique_search.run_unique_method` | same PLAN_V3 fields | Current formal_v4 (48 primary jobs) |

Important: the production R3/R3b path runs on the **probe** modules (`probe/m3/*`). `src/n2s/arrangement.py` is a separate
production port of `probe/m3/hierarchy.py` (+ pair classes from probe roles) used by `n2s.place.place_blockwise` /
`_place_h_contract` (src/n2s/place.py:1266, 2264) for the default ZS drawing. Its `from_plan` (arrangement.py:968-1061) is the
structural twin of `probe.m3.agent.validate_plan` but is referenced **only by tests** (tests/round3/test_ENG1_arrangement.py).
Two diverging implementations of the same arrangement grammar exist (arrangement.py doc lines 5-13 list deliberate
differences: production hierarchy leaves vs `refine_blocks`, CP-SAT min-cut vs probe's Kernighan-Lin split).

`src/n2s/search.py:1-108` is a retired label-set API: `Cand.score`, `CandidateEvaluator`, `pool_select`, `pool_value`,
`run_selector`, `run_suite`, `saved_label_set` all `raise NotImplementedError` yet stay in `__all__`. Only
`arrangement_context` (L111-120) and `run_arrangement` (L123-243) are live.

---------------------------------------------------------------------------------------------------------------------

## 1. Transport: `src/n2s/llm.py`

* `chat(model, messages, temperature, max_tokens, sample_id, tag, timeout, retries, use_cache, extra)` (L72-90). Cache key =
  sha256 of `[model, messages, params, sample_id]` (L66-69); cache dir `N2S_CACHE` (default server path, L22).
* Endpoints (L54-58): `deepseek*` -> `https://api.deepseek.com/chat/completions` with `DEEPSEEK_API_KEY`; else
  `OPENAI_BASE_URL` proxy.
* `_call` (L135-198): records attempt start/finish events (attempt ledger), stores `finish_reason`, `usage`,
  `has_reasoning_content`, `reasoning_content_length`; never persists reasoning text. HTTP 400/401/403/404 terminal.
* `_key_lock` (L93-113) uses `fcntl`; on Windows it silently becomes a no-op (L101-102): no cross-process de-dup locally.
* `extract_json` (L218-230): first fenced JSON, else first `{` .. last `}`.
* `PRICES` (L41-51) has no `deepseek-flash` entry: the R3b ledger's `usd_est` is null; REVIEWED_RESULTS uses official-rate
  ranges instead.

---------------------------------------------------------------------------------------------------------------------

## 2. Round-1/2 Schematic Intent (src/n2s/agent.py) — what the critic loop was

### 2.1 Prompts (verbatim locations)
* `SYSTEM` (L30-34): "senior analog IC designer ... Razavi / Gray-Meyer style ... answer ONLY with the requested JSON".
* `CONVENTIONS` (L36-45): rails top/bottom, PMOS above NMOS, signal L->R, matched devices mirror-symmetric, stacks share a
  column, bias block left, few crossings, wide-fanout nets as labels, identify real rails by function, independent
  sub-circuits as separate groups.
* `SCHEMA` (L47-61): `circuit_type, ports{inputs,outputs,bias,clocks}, rails{supply,ground}, blocks[{name,devices,function}],
  block_order, symmetry_pairs, axis_devices, rows{dev:int}, cols{dev:int}, relations[[a,rel,b]], label_nets`.
* `planner_messages` (L83-94): full netlist (`c.to_spice()`), optional caption, rule "hints" (`_hints` L64-80: diff pairs,
  mirrors, cascodes, cross-coupled, inverters, candidate symmetric pairs, name-based rails), conventions, schema; rows/cols
  sketch only if n <= 30.
* `CRITIC` (L234-237) + `critic_messages` (L240-254): netlist + hints + current intent + measured problems (crossings,
  bends, wirelength, n_labels, convention_score, conv_* and `metrics.problem_report`) + optional PNG of the current best
  drawing (`image_part`), asks for the FULL revised intent.

### 2.2 Validation (`validate_intent`, L98-143)
Drops unknown devices/nets; rails must be nets; ports exclude rails and name-rails; blocks deduplicated (first wins);
symmetry pairs only same-kind; rows 0..63, cols 0..127; relations in `RELS`. **label_nets are restricted to nets with
`classify_port(n) is not None` (port-like names) unless env token `declports`** (L135-142) — i.e., the LLM's label choice is
confined to the same name-based class a rule policy already uses (`run_bench.heuristic_labels`, L84-92).

### 2.3 Consumption (round-2 flat placer, src/n2s/place.py)
`intent_to_plan` (agent.py L154-177) -> `place(plan=...)`:
* rows/cols: `W_PLAN * |r - target|` with W_PLAN = 6 (place.py L278, L368-379);
* relations: `2 * W_PLAN` slack (L380-402);
* blocks compactness `W_BLOCK = 3`, block centroid order `W_BORDER = 4` (L404-427);
* versus rule terms W_ORDER = 60 (current flow), W_SYM = 40 (hard symmetry rows/axis), W_RAIL = 12, W_STACK = 8.
  LLM geometry is a weak soft preference inside a rule-dominated objective.
* LLM rails: honored via `rail_context` and re-recognition (agent.py L192-202) — the one place an LLM could correct rule
  rail roles. Removed in PLAN_V3 (see §3).

### 2.4 The `agent_vis` VLM critique loop and why it did not help
Code (`run_agent`, L261-338): candidate pool = `n_samples` plans (x `plan_seeds`) + rules default `{}`; sort by fixed
`score` (L181-188: crossings + 0.2 bends + 0.001 WL + 10(1-convention) + 5 hard + 0.3 n_labels + tiny area). Then for
`rounds` (2) rounds: render best to PNG, send critic prompt, re-realize the revised intent **at placement seed `rd`**
(`candidate(f"critic{rd}", rd, ...)`, L318) and accept iff the fixed score decreases (L322).

Design defects visible in code:
1. Whole-intent rewrite, re-placed from scratch — not a local repair; it can lose what worked.
2. The critic candidate uses a different CP-SAT seed (1, 2) than the plan (0): any change is confounded with seed noise.
3. Acceptance is by the same crossing/label score; a VLM-preferred aesthetic change survives only if it also lowers the
   score. The image adds nothing the score can reward.
4. If the rules default was best, the critic is shown `Current intent: {}` and must invent a full intent.
5. Only 2 greedy steps.

Evidence:
* Round 1 (PAPER_STATS.txt L131-138): AG main (Sonnet) 214 critic rounds, **36 accepted (16.8%)**, 28/107 circuits; the
  final selected intent was an LLM intent in only 55/107 (51%) (`llm_intent_used`, defined in scripts/paper_stats.py:187
  as "final intent non-empty"); ALIGN 11/66 accepted; anonymized names: **1/90 accepted, LLM intent used 4/45**.
* Round-1 ablation "-critic (plan only)" on n=45 (PAPER_STATS L28-30): crossings +0.267 (14 worse / 6 better, p=0.32),
  bends +1.82 (p=0.30) — not significant. RESULTS.md L80-82: full 6.09 vs plan-only 6.36 vs text critic 6.24 crossings.
* Round 2 selection (SELECTION_RESULT.txt): mean selection score agent_labels 22.48 < agent_roles 23.79 < **agent_vis
  23.98** (3 calls) < agent_seeds 25.36 < agent_plan 25.54; label-only won.
* Round-3 probe P6 (A.md L211-217): AG-dev 40/180 critic rounds accepted (22%), AG-test 32/180, ALIGN 6/66; critic
  candidates averaged **+0.77 crossings worse** than the best round-0 candidate (better/worse/same 49/70/61). Round-0 rules
  default beat the LLM plan on 56/90 AG-dev and 63/90 AG-test (A.md L84).
* Designer agreement (A.md L181-185, LTspice n=45, tau-b): Rules-BoN 0.473, agent_vis 0.482, agent_labels 0.463 —
  no meaningful difference.
Conclusion: the loop was a noisy re-sampler judged by a score the critic did not optimize for; it was removed from R3
(A.md L291, L508: "LLM repair ... removed (Q = 1)").

Also documented in A.md L82: **under X + Lw the round-2 LLM rows were the worst engine rows on every development set**
(AG-dev agent_labels 8.77 vs Rules-BoN 6.89; ALIGN 10.61 vs 8.12; LTspice 1.10 vs 0.35, human 1.06). README L197 still
claims "the LLM's label choices remove 16% more crossings" (crossings only, labels not charged). Doc vs evidence conflict.

---------------------------------------------------------------------------------------------------------------------

## 3. PLAN_V3: the current prompt, schema and validation (probe/m3/agent.py)

### 3.1 Request
* `semantic_plan(ctx, model, request_params, ...)` (src/n2s/agent.py:359-399) -> `render_plan_v3(ctx)` (probe agent L88-143)
  -> one `chat(...)`, `sample_id=0`, no caption/title. R3b params (`run_align_final.py` L15):
  `temperature 0, max_tokens 16384, thinking enabled, reasoning_effort high`; `use_cache=False`, timeout 180 s, <= 2 attempts
  (L92). Historical probe default `PARAMS = {temperature 0, max_tokens 4000}` (probe agent L20).
* `finish_reason == "length"` -> status `invalid`, no partial parse, no retry (agent.py L385-387).
* `record["plan"] = raw` (unvalidated; L391). Consumers re-validate deterministically in `anchor_slots`.

### 3.2 Prompt content (production branch, probe agent L88-143)
System (L26-27): "You are a senior analog designer deciding how a transistor-level schematic is arranged. You never give
coordinates. Answer only with the JSON object."
User message, in order:
1. `Cell cell_<sha8> (N devices). Netlist lines (order is arbitrary):` + flattened SPICE (`write_spice(hierarchical=False)`):
   `.param`/continuation cards first, device lines shuffled with a cid-seeded RNG (L93-102).
2. `Declared ports: name:direction` — in all 12 ALIGN cases every direction is `unspecified`.
3. `Rails (computed): supply ...; ground ...` from the rule RoleMap (L112). **Not a question**.
4. `Stages (id: devices | structures | role word):` — rule I6 stages with hard/soft pairs + margins and the rule role
   word (input/bias/output/other) (L113-124).
5. `Devices owned by the design level (bridge stages)` (L125-126).
6. `Stage signal flow (A -> B ...)` and `Feedback edges` (L127-130; `stage_flow` L150-183) — the same information the rule
   ZS order is built from.
7. `Soft pair candidates (answer mirror or do_not_mirror for each)` (L131-134) — soft + unenforced pairs.
8. `Banks`, `Hard pairs (fixed, not a question)` (L135-138).
9. `INSTRUCTION_R3` (L46-55): (1) name signal in/out nets, classify every port/source as signal/bias/clock/enable/other;
   (2) group whole stages into blocks, one function word from {bias, reference, input, gain, load, output, cmfb,
   compensation, startup, switch, clock, source, other}; blocks with <= 2 non-capacitor devices may attach_to a > 2 host,
   side left/right (host-local, before mirroring), precedence rules; (3) primary arrangement: main-band order, optional
   top/bottom band, optional mirror per block; (4) up to 2 alternatives; (5) verdict per listed soft pair; "Do not invent
   pairs".
10. `SCHEMA_R3` (L37-42, L56-57):
```
{"function": "str", "signal_in": ["net"], "signal_out": ["net"],
 "port_roles": {"port_or_source": "signal|bias|clock|enable|other"},
 "blocks": [{"id": "B1", "stages": ["S1", "S3"], "function": "input", "attach_to": "host block id or null", "side": "left|right|L|R or null"}],
 "primary": {"order": ["B2", "B1", "B3"], "top": [], "bottom": ["B4"], "mirror": []},
 "alternatives": [{"order": [], "top": [], "bottom": [], "mirror": []}],
 "pair_verdicts": [{"a": "M1", "b": "M2", "verdict": "mirror|do_not_mirror"}]}
```
What the LLM can NOT express: rails (round 2 could), label nets (round 2's only surviving decision), port sides, device
rows/columns, intra-stage arrangement, stage boundaries (only unions of rule stages), new symmetry pairs, vetoes of hard
pairs, wire/label policy.

### 3.3 `validate_plan` (probe agent L199-398)
* blocks: unknown/duplicate stages dropped (first wins) (L218-235); **coverage < 0.5 -> invalid** (L236-239); uncovered
  stages appended as singleton blocks by Z-src rank (L245-247; status becomes `partial`).
* unions above K_MAX = 16 core devices split along stage boundaries (`H.split_union`) (L249-262); a split block loses
  its attachment.
* satellites (production): accepted only if block <= 2 core devices, target exists, not self, host > 2 core, side in
  left/right/L/R; otherwise rejected with audit reason (L267-306).
* `arr_from` (L309-351): drops unknown block ids, satellites excluded from order/top/bottom/mirror (attachment precedence),
  missing blocks appended to the main order by Z-src rank (`order_appended`), alternatives truncated to 2 (L356).
  `H.make_arr(..., source="llm{k}")`. **Block titles are recomputed from rule I6 roles (`block_title`, hierarchy.py
  L120-142); the LLM's `function` word is only counted in `block_words`.**
* direction (L362-372): nets must exist; `direction_ok = signal_in and signal_out non-empty and none of them in rm.rails`;
  seeds/sinks = devices touching those nets -> `Direction(seeds, sinks, "llm")`.
* `port_roles`: kept if the value is a legal role word (L373). Never consumed.
* pair verdicts (L375-387): hard-pair verdicts dropped, non-candidates dropped.
* semantic order (L389-396): device -> position of its block in `order + top + bottom`; satellites inherit the host's
  position. Smell: top/bottom blocks get ranks *after* the main band, as if they were to the right; a one-block or
  host+satellite plan yields a **constant** order.
* status `ok` / `partial` / `invalid` (L397).

### 3.4 `anchor_slots` (L401-421)
Returns `slots = validated arrangements[:3]`, `pairs = soft_edit(pairs0, pc, verdicts)` (if `cfg.llm_pairs == "on"`),
`direction = sp.direction if direction_ok and llm_dir == "llm" else Z-src direction`, `order = sp.order if llm_tie == "llm"
and non-empty else Z-src order`. Invalid/cache-miss -> slots None + Z-src direction/order (ITT fallback).

`run_arrangement` (src/n2s/search.py L187-193) self-documents consumption:
`"function;blocks.function;port_roles": "diagnostic only"`.

---------------------------------------------------------------------------------------------------------------------

## 4. Every path by which plan fields reach the drawing (R3b)

`run_align_final.py job` (L128-160) disables API (`llm._call = no_api`, L135-136), loads the plan only for `anchor_v3`
(L138), calls `run_arrangement(..., unique_budget=UniqueBudget(target=24, max_attempts=256, max_seconds=900,
proxy_candidates=16), selection_filter=filter_candidates)` (L143). In `run_arrangement` the control gets `raw = {}`
(search.py L148).

`run_unique_method` (probe/m3/unique_search.py L199-297):

| Step | Model arm | Strong control | Code |
|---|---|---|---|
| 1 | ZS (decorated) at seeds b, b+1 with default pairs | same | L212-215 |
| 2 | shared proxy lookahead: up to 16 proxy-only placements (ZS, part x3, ZS neighbours, common grammar), ranked by `proxy_score` | same — **computed in the model arm too, then discarded** | L174-189, L216 |
| 3 | `proposals = slots['slots']` (<= 3 LLM arrangements) x 2 seeds with **model pairs** | `[prox0, part0, prox1]` x 2 seeds | L217-223 |
| 4 | rotation move / label / arr until 24 unique: moves expand the best-K/S candidate's queue first; labels = greedy over `ctx.eligible` by crossing count; arr = shared seeded `common_grammar` x shared `common_pairsets` | identical | L224-262 |
| 5 | `pool.select(order, direction)` after `filter_candidates` | same, with Z-src order/direction | L267 |
| 6 | `normalize(ctx, sch, direction)` final horizontal mirror if seeds' mean x > sinks' mean x | Z-src direction | L269 |

So the model's influence channels are exactly four:
1. **Up to 3 initial arrangements** (x2 seeds) that *replace* the control's three proxy/partition proposals (L219). When
   the LLM gives fewer than 3 (5T: 1, DC-DC: 1, HSC/ring/telescopic: 2), the empty slots are not refilled with rule
   proposals.
2. **Initial soft pairs** for those proposals only (L209, L223); children inherit; grammar arrangements use shared
   `common_pairsets`. Dead in formal_v4 (no soft candidates, §6.4).
3. **Semantic tie-break order** inside `Pool.select` (probe/m3/search.py L342-367): among filtered verified candidates with
   `K == K*` and `B <= B* + 2`, sort by `(-Kendall tau(x-centres, semantic rank), S, idx)`.
4. **Direction** for the final mirror (`normalize`, probe/m3/drawing.py L216-250) and for `agree`'s mirror flag.

Not consumed anywhere: `function`, `blocks[].function` (titles come from rule roles; containers are forced off in the
production drawing, drawing.py L68-71), `port_roles`. Leaf CP-SAT port terms use rule `st.ports_in/ports_out`
(probe/m3/place.py L200-208), not the LLM's signal_in/out. Gate side is the rule heuristic (`orient`, place.py L581-594).
Row assignment is the global current-flow level (`compose`, `align_rows="flow_level"`). Labels are chosen by the shared
greedy label stage, never by the LLM.

Within a proposal, what the arrangement controls (place.py): partition -> which devices share a CP-SAT leaf; order ->
x-offset of main-band leaves (gap 1 column, L476-486); top/bottom band -> leaf placed above/below at the centroid of the
main-band blocks it shares nets with (L504-536); mirror -> horizontal reflection of a whole leaf (L480); satellite ->
merged into the host leaf with a soft precedence `W_PREC = 50` (L209-221, L413-430). Everything inside a leaf (device
columns, symmetry axes, rows) is decided by rule weights W_ORDER 60, W_SYM 40 (hard pairs are constraints), W_RAIL 12,
W_GND 6, W_STACK 8, W_HPWL 2, W_VSPAN 3, W_PORT 2, W_WIDTH 1 (place.py L30).

Selection objective (probe/m3/drawing.py L108-140): `J = X + Lw` (crossings + label symbols of labels appearing >= 2 times
on non-name-rail nets), `K = J + 5*hard` (inf if unverified), `S = K + 0.2 B + 0.001 WL + 1e-6 area`. The shared filter
(src/n2s/selection_quality.py L12-38) keeps minimum-hard candidates within limits relative to the K/S anchor
(J <= J_a + max(2, ceil(0.2 J_a)), Lw <= +2, area <= 2x, WL <= 1.5x+200, B <= 1.5x+4), then minimum severe visual
defects, then minimum K, then minimum warnings.

---------------------------------------------------------------------------------------------------------------------

## 5. What the formal_v4 traces actually show

### 5.1 Plans (formal_v4/plans/*.json, 12 fresh deepseek-flash responses)
| Circuit | dev | rule stages | soft cands | status | LLM partition / notes | out tokens | lat s |
|---|---:|---:|---:|---|---|---:|---:|
| five_transistor_ota | 5 | 1 | 0 | ok | 1 block = ZS (duplicate input) | 7,491 | 48.9 |
| telescopic_ota | 10 | 2 | 0 | ok | S1 + satellite S2 (constant semantic order) | 4,068 | 23.4 |
| current_mirror_ota | 12 | 3 | 0 | ok | [S2,S1] + S3 bottom/top, mirror S1 | 14,854 | 87.8 |
| cascode_current_mirror_ota | 20 | 3 | 0 | ok | [S2,S1] + S3 satellite L; mirrors vary | 11,934 | 71.4 |
| double_tail_sense_amplifier | 14 | 2 | 0 | ok | primary = ZS (duplicate input) | 6,986 | 41.7 |
| high_speed_comparator | 15 | 2 | 0 | ok | [S2,S1] and reverse | 7,128 | 43.7 |
| linear_equalizer | 18 | 3 (S1 = 13 devices) | 0 | ok | S1 + switch satellite R; bias bottom/top/left | 14,406 | 77.9 |
| variable_gain_amplifier | 19 | 6 | 0 | ok | **merges the 4 identical gain cells S2-S5 into one 16-device block**; load top, bias bottom | 12,382 | 73.8 |
| switched_capacitor_filter | 32 | 5 | 0 | **invalid (length)** | — | 16,384 | 94.7 |
| telescopic_ota_with_bias | 36 | 4 | 0 | **invalid (length)** | — | 16,384 | 94.7 |
| ring_oscillator | 10 | 2 | 0 | ok | merges S1+S2 into one block; signal_in = [] | 7,720 | 45.4 |
| sc_dc_dc_converter | 9 | 2 | 0 | ok | merges S1+S2 (+ unknown "c1", repaired) | 13,816 | 75.7 |

* Output tokens 133,553 total, mean 11.1k per call for a ~0.5-1k-token JSON; reasoning content 13.7k-56.4k chars.
  >90% of output is hidden reasoning. HTTP 779.2 s total, mean 64.9 s per circuit (search wall ~94 s per arm).
* The two truncations are the two largest circuits (32 and 36 devices, 5 and 4 stages) — exactly where block-level
  decisions have the most room. No retry/fallback with lower effort exists.
* **No prompt offered a single soft pair candidate** ("Soft pair candidates ...: (none)" in all 12). With
  `protect_matched=True` (context.py L103, L109) matched branches become hard. `pair_verdicts` was structurally dead.
* Rule rail errors are visible in the prompts and are not correctable by the LLM:
  VGA `supply vout_vga1, vout_vga2` (the outputs; vps missing), ring `supply vccx, vctl` (control input as supply),
  DC-DC `supply net9, vout`, linear equalizer `supply ;` (empty; vps missing). The LLM itself labelled `vps: other` in
  the CTLE response.
* Consequence: LLM direction rejected in 3/10 valid plans (`direction_ok` requires in/out nets not in `rm.rails`, probe
  agent L366): VGA and DC-DC (outputs are "supply"), ring (no input). Audit: direction source llm 14 rows, zsrc 10
  (4 invalid-plan rows + these 6).
* Semantic order constant (tie-break provably inert) in 4/10 valid plans: 5T, telescopic (host + satellite), ring,
  DC-DC (single block). `kendall_b` returns 0.0 when one side is constant (drawing.py L255-256), so the ranking falls
  back to (S, idx) = the K/S anchor. Audit: `tie_changed_selected_drawing` model arm 2 (current_mirror x2), control 9 —
  the per-device Z-src BFS order is a *finer* tie-break than the block-level LLM order it replaces.

### 5.2 Candidate supply (CONSUMPTION_AUDIT_v4.json, aggregate_by_method)
* Model arm attempts (24 rows): unique 576, duplicate geometry 195, proxy-only 345, duplicate input 89, duplicate routed 8.
  Control: 576 / 199 / 345 / 113 / 6. Identical proxy work in both arms.
* Model-sourced: 92 attempts -> **54 unique (9.4% of the 576 unique outcomes)**, 30 duplicate geometry (mostly the
  second seed giving the identical CP-SAT leaf solution), 8 duplicate input (5T x4, double tail x4 = ZS itself).
* Per-row source mix (from `*.candidates.json`): typically zsrc 1, llm 2-6, move 6-11, label 4-12, common 2-6.

### 5.3 Initial proposal quality vs the control's proxy/partition proposals (best J among proposal candidates)
cascode 3 vs 5 (LLM better, both seeds); current mirror 0 vs 0; double tail 4 vs 4; HSC 6 vs 5 (LLM worse, both seeds);
linear eq 2 vs 1 (worse, both seeds); ring 2 vs 2 (s0), 5 vs 3 (s100, worse); DC-DC 2 vs 2; telescopic 0 vs 0;
VGA 12 vs 12 (equal to ZS 12). LLM proposals better in 2 rows, worse in 5, equal elsewhere. The crossing-proxy-ranked
rule proposals are at least as good initial arrangements as the LLM's, which is expected: the LLM sees no geometry.

### 5.4 Final outcomes
* 24 pairs: 4 wins / 19 ties / 1 loss on J; mean J 4.833 vs 4.958 (REVIEWED_RESULTS.md).
* **11/24 pairs produce byte-identical saved files** (current mirror x2, double tail x2, HSC x2, ring s100, filter x2,
  telescopic-with-bias x2); 13/24 identical placement + labels (5T x2 differ only by the LLM-direction final mirror).
  The 4 invalid-plan rows run the identical algorithm as the control (fallback = control proposals + Z-src
  direction/order) -> guaranteed ties by construction.
* J-floor: 5T, telescopic, current-mirror reach J = 0 at candidate index 0 (ZS) in both arms (6 pairs): no room to win.
* Wins: cascode s0 (llm2 direct, 3 vs 4), ring s0 (llm1 -> flip, 1 vs 2), VGA s0/s100 (llm0/llm1 -> move/label
  descendants, 10 vs 11, 9 vs 11). Loss: linear eq s100 (2 vs 0) — the selected model-arm drawing descends from
  `common2`, not from an LLM proposal; the loss is the trajectory change caused by *not* evaluating prox0/part0 (the
  control's winner descends from `proxy0`).
* Selected-root sources: model arm llm0 4, llm1 2, llm2 2, zsrc 6, common* 8, part0 2 (invalid rows); control part0 8,
  proxy0 3, zsrc 10, common0 3. The control's replaced proposals are selected roots in 11/24 rows; the LLM's in 8/24.
* VGA "win" costs bends 63 vs 38 (+66%) and 59 vs 38, and labels move from port nets (vin1, vin2) to internal nets
  (net3/net4/net5/net6). J rewards the change; a designer may not.
* Latency-matched extra no-model budget (N=48) reached lower J than the N=24 model arm in 3/4 completed cases.

---------------------------------------------------------------------------------------------------------------------

## 6. Why LLM-free ≈ LLM-intent (bottlenecks, ranked by evidence strength)

1. **Shared candidate space, by design.** `common_grammar` (unique_search.py L123-152) "expresses the validated model
   fields": random whole-stage unions <= K_MAX, order, top/bottom, per-block mirror, satellites. `prox_enumerate`
   enumerates all main-band permutations for <= 5 blocks x band x mirror subsets <= 2 x satellites. With 1-3 rule stages
   in 9/12 circuits, the LLM chooses <= 3 points in a space of a few dozen arrangements that the control samples anyway.
2. **Replacement, not addition.** The LLM's <= 3 proposals replace the control's 3 proxy/partition proposals
   (L219); the other ~18 of 24 unique outcomes come from identical machinery. Only 54/576 unique outcomes are
   model-sourced.
3. **The decisive geometry is inside rule leaves.** Stages are rule I6 units (CTLE: one 13-device stage; 5T: one stage;
   telescopic: one 9-device stage). Intra-leaf placement, symmetry, rows, gate sides, port sides, routing and labels
   are rule/solver decisions the LLM cannot address.
4. **Dead or degraded channels.** Soft pairs: 0 candidates offered. Direction: rejected in 3/10 valid plans by rule rail
   errors; otherwise mostly the same seeds/sinks as name-based Z-src (ALIGN nets are named vin/vout). Semantic order:
   constant in 4/10 plans and coarser than Z-src elsewhere. `function`, `blocks.function`, `port_roles`: discarded.
5. **The LLM is asked to do what rules already did, and denied what rules got wrong.** The prompt hands it the rule
   stages, rule role words, stage signal flow and fixed hard pairs; its answers largely restate them (5T and double-tail
   primaries are exactly ZS). It may not correct rails or choose labels — the two channels where round 1/2 had any
   semantic leverage, and where the prompts show rule errors.
6. **Selection does not reward what the LLM optimizes.** J/K/S measure crossings and label symbols; conventions,
   grouping, signal flow, supply-top/ground-bottom and designer agreement are not scored. Round-3 probe P3/P4 (A.md
   L188-199): LLM port sides raise designer tau-b by +0.115 [+0.057, +0.177], but "selection on J alone discards most of
   the agreement gain". `tau_designer` exists (drawing.py L268-288) but ALIGN items have no reference drawing.
7. **Budget saturation / floor.** 6 pairs are at J = 0 from candidate 0; 5T exhausts its reachable space (latency
   supplement stopped at 44/48 after 256 attempts); seed duplicates are frequent. Both arms find the same minima.
8. **One-shot, blind, no feedback.** One call per circuit, temperature 0, shared by both layout seeds; no candidate
   metrics, image or verification result returns to the model. High-effort thinking burns 11k output tokens on average
   and truncated the two largest cases.
9. **Fallback identity.** Invalid plans make the model arm algorithmically identical to the control (4/24 pairs).

---------------------------------------------------------------------------------------------------------------------

## 7. Do the metrics capture designer quality?

* `J = X + Lw` ignores bends (0.2 weight in S only as a tie-break), symmetric appearance, signal-flow direction (only a
  post-hoc mirror), rail orientation, functional grouping, label semantics (a label on an internal net costs the same
  as one on a bias/clock net), density and text crowding (handled only by the binary visibility filter).
* Rail misclassification is not penalized: `Jp = J + G_nr` exists (drawing.py L129-134) but `G_nr` counts only rail nets
  drawn with >= 2 glyphs, and all formal_v4 rows have `G_nr = 0`; the VGA outputs being "supply" for placement leaves
  no trace in any reported metric.
* Floor effects: 3/12 circuits are J = 0 in every arm, so the metric cannot rank them (telescopic model vs control still
  differ in B 15/16 and area 558k/660k).
* Label-heavy optima are preferred: filter control selects 20 label symbols (J = 28) over a 6-label candidate (J = 32)
  (REVIEWED_RESULTS L147-161).
* No reference-based metric in R3b. Round-2/3 human-reference evidence (LTspice tau-b) shows rules ≈ LLM variants
  (0.473 / 0.482 / 0.463).

---------------------------------------------------------------------------------------------------------------------

## 8. Bugs and design smells (code facts)

1. `validate_plan` semantic order puts top/bottom blocks after the main band (probe agent L391): bias drawn below the
   input stage is ranked as if it were rightmost. Inconsistent with `compose`, which centres band blocks under
   connected main-band blocks.
2. `direction_ok` rejects legitimate directions when rule rails are wrong or the circuit has no input (oscillator)
   (L366); the fallback is silent apart from the audit `source`.
3. Unused LLM slots are not refilled with rule proposals (unique_search.py L219): a one-proposal plan gives the model
   arm fewer strong starts than the control. The model arm also computes and discards the 16-candidate proxy ranking.
4. Length truncation -> invalid, no retry with lower effort or larger cap (agent.py L385-387). The prereg forbade
   adjustment after 16384.
5. EngineConfig LLM fields `llm_dir/llm_pairs/llm_tie/llm_rails/hints/caption/declports/prompt_guard/label_weight/
   label_basis/intent_drop` (src/n2s/config.py L133-148) are never read by engine code. The live switches are
   `ProbeConfig` (probe/m3/config.py L51-53) and raw `N2S_ABL`/`N2S_DROP` env tokens (`ablation.on`, agent.py L138,
   L193, L278). Three configuration systems.
6. `n2s.search` exports seven NotImplementedError stubs; `n2s.arrangement.from_plan` is test-only; production uses
   probe code.
7. `llm._key_lock` is a no-op on Windows.
8. Round-2 critic re-realizes at a different seed (agent.py L318), confounding critique with seed noise.
9. `validate_intent` restricts LLM labels to name-port-like nets (agent.py L140-142), so round-2 "LLM label choice" was
   bounded by a name rule.
10. Documentation drift: README L23-24 "DeepSeek proposes functional arrangements and legal soft constraints" (no soft
    candidates existed); README L197 round-2 "16% more crossings" vs A.md L82 (worst under X + Lw); agent.py module
    docstring (L1-10) describes the critic loop that R3b never runs; PROJECT_STATUS "model direction is used in 14 rows"
    does not say that in 13/24 pairs the placement and labels are identical anyway.

---------------------------------------------------------------------------------------------------------------------

## 9. What the LLM layer actually contributes (net)

* A plausible functional reading of the circuit (function names, I/O nets, port roles), almost entirely unused.
* Occasionally a stage-merge or satellite choice outside the proxy-ranked rule proposals (VGA 4-cell merge, cascode
  bias-left satellite, ring single leaf). These are the four J wins. The grammar can reach them, but not within the
  sampled budget.
* A different search trajectory, which can also lose (linear eq s100).
* No measurable effect on symmetry (dead channel), labels (not an LLM field), rails (not an LLM field) or intra-stage
  layout (not addressable).

## 10. Implications for round 4 (diagnostic only)
* To test whether semantics can matter, expose fields the rules get wrong (rails, port/clock/bias roles -> label and
  port-side policy, stage boundaries, symmetry vetoes) and score something they affect (reference agreement, convention
  checks, label-on-signal-net burden). Otherwise, an LLM-vs-control gap cannot appear by construction.
* Add the LLM's proposals to, rather than in place of, the rule proposals if the question is "does the LLM add value".
* Report identical-file pairs and structurally guaranteed ties separately from contested pairs.
* Any feedback loop must be local (moves on the current placement), seed-controlled and judged by a metric aligned with
  the critique; the round-2 critic failed on all three.
