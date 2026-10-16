# R3b v4: reviewed ALIGN / DeepSeek comparison

The final frozen run completed all 48 primary jobs, 12 single-candidate rule
diagnostics and six latency-budget jobs. The model made a small improvement in
the declared geometric score, with mixed secondary costs: **4 wins, 19 ties and
1 loss across 24 equal-budget pairs**. This supports a limited, case-dependent
benefit; it does not establish general superiority or better human comprehension.

Only `formal_v4` contributes to the tables below. The two interrupted trials and
development runs are preserved under [protocol repairs](PROTOCOL_REPAIRS.md),
including their failures, costs and original planned denominators.

## Frozen scope and acceptance

The implementation is commit `825cbc25dd5df3b630c17757b33f57cf19bdf862`.
[The manifest](formal_v4/manifest.json) fixes the original twelve ALIGN examples
at source commit `8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18`, with 5–36 flattened
devices, seeds 0 and 100, the model configuration, inputs and every runtime hash.
DEV4 and the other eight acceptance examples remain explicitly identified; this
is a familiar-source evaluation, not an unseen external holdout.

Each primary arm evaluated exactly **24 distinct placement/effective-label-set
and routed-drawing outcomes**. Both arms used the same constraints, legal
grammar, refill algorithm, attempt/time caps and selection policy. The strong
control read no model plan. This matches actual unique candidate counts, not
CPU time: duplicate/proxy work, route durations and API costs remain separately
recorded. The bounded sampler does not exhaust the common legal space.

| Job group | Completed / planned | Full target budget | Raw verified / fully visible | Display verified / fully visible |
|---|---:|---:|---:|---:|
| Strong no-model control | 24 / 24 | 24 / 24 at N=24 | 24 / 24 | 24 / 24 |
| DeepSeek arm | 24 / 24 | 24 / 24 at N=24 | 24 / 24 | 24 / 24 |
| Single-candidate rule diagnostic | 12 / 12 | 12 / 12 at N=1 | 12 / 11 | 12 / 11 |
| Extra no-model latency budget | 6 / 6 | 4 / 6 at N=48 | 6 / 6 | 6 / 6 |

The [independent saved-file audit](file_audit/README.md) reread all **120 primary
and rule-diagnostic files** under the final source: 120 verified, 118 fully
visible, no warning-only failures, and all 60 display junction checks passed.
All 96 primary raw/display files are fully visible with zero severe defects or
warnings. The two failing visibility files are the rule-default filter raw and
display copies: three G4 text-ownership failures on `dev_m12`, margin −2 px.
They remain in the denominator. Electrical-contract verification is distinct
from visibility, and visibility is distinct from measured human understanding.

## Primary results

The primary score is **raw J = crossings X + wire-replacement label symbols Lw**.
Every one of the 24 pairs qualifies for the equal-budget comparison; there is no
budget-incomplete primary subset. The same frozen response is reused for both
layout seeds, so these are 24 layout-search pairs across 12 circuits, not 24
independent model samples.

| Circuit | Rule diagnostic J, seed 0 | Strong J, seeds 0 / 100 | DeepSeek J, seeds 0 / 100 |
|---|---:|---:|---:|
| five_transistor_ota | 0 | 0 / 0 | 0 / 0 |
| telescopic_ota | 0 | 0 / 0 | 0 / 0 |
| current_mirror_ota | 0 | 0 / 0 | 0 / 0 |
| cascode_current_mirror_ota | 5 | 4 / 3 | 3 / 3 |
| double_tail_sense_amplifier | 7 | 4 / 4 | 4 / 4 |
| high_speed_comparator | 7 | 5 / 5 | 5 / 5 |
| linear_equalizer | 4 | 1 / 0 | 1 / 2 |
| variable_gain_amplifier | 12 | 11 / 11 | 10 / 9 |
| switched_capacitor_filter | 43 | 28 / 28 | 28 / 28 |
| telescopic_ota_with_bias | 11 | 3 / 4 | 3 / 4 |
| ring_oscillator | 3 | 2 / 2 | 1 / 2 |
| sc_dc_dc_converter | 6 | 2 / 2 | 2 / 2 |

The default column uses one candidate and is diagnostic, not a matched control.
The filter and biased OTA responses were truncated; their model-arm rows retain
the fixed fallback and remain included. All four score improvements are on
valid-response rows. DEV4 gives 1 win / 6 ties / 1 loss; the other eight examples
give 3 wins / 13 ties / 0 losses. Neither subset is an untouched human-readability
or external-generalization test.

| Mean over 24 primary pairs | Strong no model | DeepSeek | DeepSeek − strong |
|---|---:|---:|---:|
| Raw J | 4.958 | 4.833 | −0.125 |
| Raw crossings X | 2.750 | 2.667 | −0.083 |
| Raw label symbols Lw | 2.208 | 2.167 | −0.042 |
| Raw bends B | 33.125 | 34.792 | +1.667 |
| Raw wire length | 8,207.50 | 7,892.08 | −315.42 |
| Raw area | 1,212,729.17 | 1,160,337.50 | −52,391.67 |
| Search wall seconds, excluding API | 94.415 | 94.043 | −0.371 |
| Evaluator seconds | 70.995 | 70.613 | −0.382 |

Wire length and area use drawing-coordinate units, not physical silicon area.
The mean J reduction is about 2.52%, with higher bend count. Search wall time
includes search/placement/proxy work and normalization; evaluator time sums
recorded candidate evaluations. Neither is CPU time or end-to-end API-plus-
presentation latency, and three-worker scheduling affects wall measurements.
The tiny wall-time difference is not evidence of a runtime advantage.

Raw and display J agree for every saved job in the primary/default matrix.
The display means are B=32.500 versus 34.417 and area=1,214,479.17 versus
1,164,062.50 for strong versus DeepSeek. Full raw/display X, Lw, J, B, wire
length, area, visibility and hashes are in
[raw_display_comparison.csv](formal_v4/raw_display_comparison.csv); every
case/seed delta is in [paired_deltas.csv](formal_v4/paired_deltas.csv).

The largest regressions must remain visible alongside averages:

| Metric | Case / seed | Strong | DeepSeek | Increase |
|---|---|---:|---:|---:|
| Raw/display J | linear_equalizer / 100 | 0 | 2 | +2 |
| Raw bends | variable_gain_amplifier / 0 | 38 | 63 | +25 |
| Display bends | variable_gain_amplifier / 0 | 35 | 63 | +28 |
| Raw/display wire length | linear_equalizer / 0 | 5,210 | 7,690 | +2,480 |
| Raw/display area | linear_equalizer / 0 | 830,000 | 1,433,800 | +603,800 |
| Search wall seconds | linear_equalizer / 0 | 84.046 | 114.279 | +30.233 |
| Evaluator seconds | linear_equalizer / 0 | 32.712 | 56.980 | +24.268 |

## Model consumption and failures

All twelve new HTTP requests returned a response with actual
`response.model=deepseek-flash`, a response ID, fingerprint, usage and reasoning
presence/length metadata. The request explicitly used thinking enabled, high
effort, temperature 0, max_tokens 16384, timeout 180 seconds and at most two
attempts. All twelve needed one attempt. Ten responses validated; the filter
and biased OTA hit `finish_reason=length`. There were no HTTP failures, no
replacement requests after truncation and no old-response reuse.

The [independent consumption audit](CONSUMPTION_AUDIT_v4.json) distinguishes
acceptance from actual influence:

* Ten valid plans contained 23 proposals, producing 23 effective proposals.
  Across both layout seeds and the two placement seeds per proposal, 92 model
  attempts produced 54 unique outcomes, 30 geometry duplicates and 8 input
  duplicates. Eighteen model-arm rows gained direct new candidates; two had
  only duplicate proposals; four used the truncated-response fallback.
* Eight of 24 selected model-arm outcomes descend from a model proposal: four
  directly and four after a move/label step. Sixteen selected outcomes descend
  from common/rule proposals. Direction/tie information can still affect a
  common candidate, so common ancestry does not prove zero model consumption.
* Direction provenance is model-derived in 14 rows and rule-derived in 10;
  there were five final mirrors and two semantic tie events in the model arm.
  No control row consulted a plan or generated a model-sourced candidate.
* All raw `pair_verdicts` were empty. This run provides no empirical model-soft-
  symmetry benefit, despite regression coverage for the mechanism. One unknown
  stage in the DC–DC plan was repaired. Attachment-side, precedence and rejected-
  attachment counters were zero after the corrected contract.

Request identity and per-case statuses are in
[plan_summary.json](formal_v4/plan_summary.json); raw plans, validation receipts,
attempt traces and final candidate lineage remain in the frozen delivery.
No reasoning text or credentials are included.

## Label burden: the filter example

Full visibility does not make a diagram easy to understand. In filter control
seed 0, the original K/S anchor already used 20 label symbols: X=7, Lw=20,
J=27, severe=3. Visibility selection chose its move descendant with X=8,
Lw=20, J=28 and severe=0. Thus that gate did not increase the label count, but
the declared geometric objective still favored a label-heavy result.

| Recorded candidate | X | Lw | J | B | Wire length | Area | Severe |
|---|---:|---:|---:|---:|---:|---:|---:|
| Rule diagnostic / candidate 0 | 43 | 0 | 43 | 127 | 26,970 | 2,385,000 | 3 |
| Visible lower-label candidate 10 | 26 | 6 | 32 | 108 | 26,690 | 2,862,300 | 0 |
| Visible candidate 13 | 19 | 11 | 30 | 98 | 25,360 | 2,904,600 | 0 |
| Original score anchor 19 | 7 | 20 | 27 | 82 | 19,570 | 2,350,400 | 3 |
| Selected candidate 21 | 8 | 20 | 28 | 81 | 20,310 | 2,896,800 | 0 |

[The read-only diagnostic](formal_v4/filter_label_tradeoff.json) records source
hashes and the actual selection limits. Unselected candidates have original
evaluation traces, not separately saved drawings; no candidate was rerouted or
reselected to create this table. Comparing this result to another engine's old
15-crossing/10-label result would not be a controlled causal comparison.

## Latency allowance supplement

The fixed 5T, linear-equalizer and ring cases each received an extra no-model
target of 24 unique outcomes, using the preregistered model-latency / baseline-
evaluation-time formula and its cap. This is a separate route-time allowance,
not a claim of equal total wall time.

| Circuit / seed | Model J at N=24 | Strong J at N=24 | Extra strong actual / target | Extra strong J |
|---|---:|---:|---:|---:|
| 5T / 0 | 0 | 0 | 44 / 48, attempt limit | 0 |
| 5T / 100 | 0 | 0 | 44 / 48, attempt limit | 0 |
| linear / 0 | 1 | 1 | 48 / 48 | 1 |
| linear / 100 | 2 | 0 | 48 / 48 | 0 |
| ring / 0 | 1 | 2 | 48 / 48 | 0 |
| ring / 100 | 2 | 2 | 48 / 48 | 1 |

All six saved raw/display pairs verify and are fully visible. The two 5T jobs
exhausted the 256-attempt cap and are not full-budget successes. Of the four
completed extra budgets, three have lower J than the N=24 model arm and one
ties. This small fixed supplement shows that extra deterministic search can
recover or exceed some model gains; it does not establish universal dominance.
Full costs and secondary metrics are in
[latency_comparison.csv](formal_v4/latency_comparison.csv).

## Requests and cost

| Phase | HTTP attempts / responses | Input tokens | Output tokens | HTTP seconds | Official-rate estimate USD |
|---|---:|---:|---:|---:|---:|
| Initial DEV capacity diagnostic, 8192 | 4 / 4 | 5,360 | 25,098 | 148.392 | 0.015844–0.031688 |
| Superseded DEV, 16384 | 4 / 4 | 5,360 | 38,269 | 224.746 | 0.023088–0.046176 |
| Superseded remaining eight requests | 8 / 8 | 10,512 | 82,992 | 483.129 | 0.051090–0.102180 |
| Final v4 twelve fresh requests | 12 / 12 | 17,804 | 133,553 | 779.180 | 0.081278–0.162557 |
| Total R3b, excluding earlier R3 | 28 / 28 | 39,036 | 279,912 | 1,635.446 | 0.171300–0.342600 |

V3 reused the superseded responses and incurred zero new requests. V4's first
two interface-check responses count once within its twelve, and two layout seeds
do not double-count a response. Layout workers and the latency supplement made
zero calls. Interrupted-search costs and in-flight uncertainty remain in their
separate interruption records; no completed rows are spliced into this table.

Configured client prices remain `null`. The estimates use the
[official pricing documentation](https://api-docs.deepseek.com/quick_start/pricing),
checked 2026-10-16, with recorded cached/uncached input counts and peak/off-peak
rates. They are a range, not an account invoice. The returned model alias and
fingerprint are recorded; an immutable backend build is not independently
identified. See [the complete attempt ledger audit](formal_v4/api_cost_audit.json).

## Reproduction and limits

[RUN.md](RUN.md) provides executable saved-plan replay and separate fresh-API
commands. The [delivery archive](formal_v4_delivery.tar.gz) includes 140 actual
drawings: 120 primary/default, 12 latency and eight interface-smoke files. Its
[integrity record](FORMAL_V4_INTEGRITY.json) checks every archived file; input
SPICE bytes, upstream license, runtime archive, package versions, plans,
certificates and traces are all included. `report_analysis.py` regenerates the
read-only comparison files from the delivered rows and certificates.

The evidence closes this fixed framework acceptance and fair-budget experiment.
It does not establish professional comprehension, unseen-source generalization,
simulation equivalence beyond the declared serialized contract, or a universal
LLM advantage. The retained regressions, label burden and truncated responses
are limitations of the observed method, not omitted cases.
