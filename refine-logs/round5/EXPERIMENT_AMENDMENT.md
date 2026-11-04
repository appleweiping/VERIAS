# Round 5 evidence campaign amendment

This is an engineering continuation on the existing development corpus, not a
new held-out performance claim. Historical round-4 results/splits remain intact.
Paper writing and new baseline comparisons are paused by the user.

## Question and evidence limits

Primary obligation: for an explicitly selected, source-faithful ALIGN DUT, does
the final saved drawing preserve named devices, full supported attributes,
ordered named pin/net assignments, and its visible ordered interface through
actual xschem extraction? Failure includes missing native tools, missing/extra
devices or fields, swapped named MOS pins, failed readback and severe visibility
failures. All 39 original IDs remain in the denominator; source blockers are
reported separately and never promoted to passes.

Supporting obligation: do actual ngspice source/native comparisons reject
missing/aborted/nonfinite output and real saved-file value/wire/port mutations?
Explicit diagnostic models establish simulation-only evidence. No compatible
original FinFET/PDK models have been supplied for the 39 pairs; those numerical
checks must remain `not_simulatable`, not a blanket success.

Official reference correspondence and designer readability are independent
judgments. A source directory association, parse pass or electrical certificate
does not prove an official image matches the selected scope. No first/only or
general LLM advantage claim is part of this campaign.

## Fixed execution

- Source corpus: all original 39 IDs from data/align_pairs/manifest.json,
  ALIGN-public commit 8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18.
- Source preparation: audited line-traced adapter; original 93 files preserved.
  Only source-declared DUT selection and recorded syntax/context conversions.
- Method: existing rule-intent designer search, label_port keep, port_bar true.
- Seed: 0. Budget: target 24 unique outcomes, at most 256 attempts and 900 seconds
  checked by the existing search. Any exhausted budget remains visible.
- CPU: two solver workers per job, at most two concurrent schematic jobs on the
  current five-CPU machine. No GPU or remote experiment service.
- M0: the original five-transistor spine already passed before changes; after
  changes the Generalized 5t, adder and TIA pilot each reached 24 outcomes and
  passed the explicit saved/native profile. Pilot data is not the full result.
- Full campaign starts only after the fresh code-review blockers are resolved.

## Outputs and review

`run_align_review.py` writes one record per requested ID and an incremental
RUN_MANIFEST. Its pipeline status requires saved structure, presentation and
actual native kind/model/attribute/pin/name/port checks. Simulation and official
reference statuses are independent fields. Exit status is nonzero on any
requested failed/blocked structural pipeline; it never trusts generation alone.

The plain PPT is built from those records and original official images. It
includes every original ID, honest failure/blocked panels and readable netlist
continuation pages. Multiple official images require an explicit selection.
Generated diagrams never become reference GT. PDF/raster previews are inspected.

Fresh sol reviewers read actual code, mutations, logs/raw and final artifacts.
astra provided the major design contract. Under the pinned ARIS Codex contract,
these are same-family/provisional semantic reviews; deterministic tests retain
only their exact mechanical evidence. No universal defect-free claim is made.

## Post-campaign visual defect amendment (2026-11-04)

The first final structural replay passed 32 cases and retained seven source
blockers. Pixel review still rejected two equalizer drawings that had become
isolated all-label grids, a very wide filter overview, overflowing PPT code panels,
and a missing visible placeholder-sizing notice. Structural success was not
used to waive these findings. The first run, repairs, raw scores and failed
presentation previews remain archived.

Astra traced the equalizers to an internal singleton source node with no visible
endpoint; separately, an inverted voltage source could have its required escape
cell blocked by a newly placed rail glyph. Sol implements these general R3
geometry fixes under A-037/A-040 without changing source nodes or verifier rules.
Only the three affected original cases are regenerated under the same seed,
target 24 / max 256 attempts / 900-second between-evaluation budget. Other chosen
drawings are retained and all 32 saved artifacts are freshly checked afterward.
New diagnostics/accounting expose actual fallback policy under A-038/A-039;
historical candidate counts and time-limit outcomes are not rewritten.

PPT code uses measured wrapping and bounded fixed line spacing (A-036). All 39
three-column comparisons remain; source continuations and unchanged-geometry SVG
detail excerpts are additional pages. Detail enlargement is not a new layout or
a human readability pass. Final presentation acceptance requires actual rendered
page inspection; official source/image differences remain explicit.

### Explicit large-filter routing profile

The old `bbox` profile's live stack remained in the first normal routing
evaluation beyond the 900-second between-evaluation budget. The per-pin 200,000
expansion cap and repeated RRR searches permit this overrun; it is not a strict
wall timeout. Astra confirmed that distance to the entire tree's bounding box
becomes zero across large empty regions. A bounded synthetic L-shaped-tree probe
motivates an opt-in exact Manhattan-to-tree heuristic (`tree_l1`, A-041).

This is an engineering profile change, not a new performance baseline campaign.
Historical default/R2 routing, source input and prior results remain intact.
The new profile retains costs, RRR and expansion limits, records its effective
mode/fallback, and is evaluated in a separate fresh run. Its changed paths must
pass the same saved/native contract and rendered review. The current router's
goal termination does not establish global cost optimality, so no such claim is
made for either profile. The old slow run and interruption/limit records remain
visible rather than being rewritten as a completed budget.

### Ground-name semantic consistency

The completed old-profile and tree_l1 runs still selected all-label fallback for
the large filter. A bounded first-normal-rung probe instead showed all 254 named
pins and connectivity partitions correct, with no unattached pins. The binding
and independent reverify union-find implementations incorrectly kept a typed
blank ground and a literal 0 label in two groups, although both resolved to node
0 and actual native extraction agreed. A-042 repairs that semantic inconsistency;
it does not suppress split detection. Legacy source-guessing single_ground
comparison remains unchanged. Mixed-ground numerical positives and wrong-label
native/numerical negatives support the fix.

A separate adjacent regression exposes an already parsed gnd-to-0 alias being
honored by binding but ignored by R3 extraction. A-043 supplies only the explicit
validated alias interpretation context to that consumer; it does not copy source
pins, values or model fields into the drawing. Default/empty context is unchanged.
The final fresh large-filter run is `run-10-ground-semantics-filter`, using the
same seed/soft budget and explicit tree_l1 profile. The completed run-08/run-09
fallbacks and source execution snapshot are retained. Final source/native and
pixel checks, plus the complete regression, are rerun under the final checker.

The target-24 filter search exceeded 26 minutes inside a routed evaluation under
the historical soft-budget policy. A separate `run-11-single-candidate-filter`
therefore requests exactly one production candidate, with the same source,
seed and tree_l1 profile, to obtain a concrete review artifact (A-044). All normal
gates still apply. Its scope is explicitly one candidate, not best-of-24; the
long run is preserved separately and is never reclassified as completed by this
fallback. If it supplies a later completed selection, that selection needs the
same fresh artifact checks before replacement.

The long run did subsequently complete: three unique candidates, `time_limit`,
1611.952 seconds. Its old DCO policy selected the all-signal-label inventory
(candidate 2, rung 4), although a verified normally wired candidate existed.
The old selection and scores are preserved. Astra approved an explicit
`review_wired` policy (A-045): after the unchanged verification/hard/severe
priorities, prefer known normal realizations before unchanged DCO/S. Legacy
designer/j behavior remains available. A fresh bounded two-candidate validation
records this policy and its achieved budget; it is not best-of-24 evidence and
does not establish that the very wide filter is already easy to read at overview
scale. Final diagrams still require native and actual-pixel checks.
