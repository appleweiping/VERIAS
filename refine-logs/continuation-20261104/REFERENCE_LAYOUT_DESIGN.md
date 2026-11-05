# A114 — Source-proved external reference placement, v2 interface clarification

Status: ROOT APPROVED / FROZEN DESIGN AND FUTURE BUDGET CEILINGS. Root fully read v2 and its concrete interface section and approved this design plus one future real-OTA seed0 target4/64-attempt/180s ceiling and one already-exposed polarity-dual seed0 target1/64-attempt/180s ceiling. This is **not implementation or pilot GO**. Rebase on the completed A111 interfaces; schedule implementation only after the current A110/A111 actual-artifact window ends and root coordinates the shared place/intent/runner freeze. Every pilot still requires independently frozen expectations, source review and explicit root GO.

Original v1 and v2 remain byte-identical outside the repository at `/workspace/n2s-cloud/continuation/astra-A114-reference-layout-design-01/`. V1 SHA256 `9cce6f664b5d79d73ed8d3df637a29aa76d900ae668a3bd55b0c055a49b943c6`; v2 SHA256 `ada08e2171d4335537857c51f3f300732c22de024d06022ee3986072f702afa5`. This approved copy preserves their design and adds only the explicit approval/scheduling status. Default/legacy/R2 behavior remains unchanged. No implementation, position, route, score or new pilot was performed by this documentation step.

## Actual defect and immutable evidence

The A112 artifact `4cdc2086b33b005561333bab20068df31811774a04cd51f339d6f048bab20d6b` passes the bounded bridge review, but m4 lies right of m5, opposite the original official 2s OTA. This is a remaining whole-case functional-layout gap.

Read-only evidence is under `/workspace/n2s-cloud/continuation/astra-A112-actual-review-01/`: `ASTRA_REVIEW.json`, `BIAS_ORDER_CAUSE.json`, and `ARCHIVED_INTENT_AND_CANDIDATE_SCORES.json`. The latter copies exact original intent and all four persisted DCO/metric records, plus hashed code excerpts with line numbers. No new scores were computed.

| Archived candidate | X | Original DCO | Original ref_miss |
|---|---:|---:|---:|
| zsrc /0 |2|6.6553|0|
| intent_flat /1 |1|8.262|1|
| proxy0 /2 |1|5.212|1|
| proxy1 /3 selected |0|1.95|1|

The selected candidate explicitly reports `reference_violations=[[m4,row/left,m5]]`. `rule_intent` (`intent.py:935–940`) anchors bias S3 only left of `core[0]`, which is output S1 in this hierarchy order. A106 (`intent.py:955–978`) then adds S1 right_of input S2 without retargeting bias. Consequently m4 can be inside the lower input-region envelope and still satisfy both group relations. `reference_mirrors` already proves the desired m4→m5,m6 relationship, but only the soft objective consumes it (`designer_objective.py:226–243`). The proxy proposal can violate it and win the finite pool. `_face_mirrors` (`place.py:1876–1897`) faces whichever partner is already left; it does not put the reference on the left.

The existing recognizer and predicate should be reused, not replaced by instance-name conditions or a larger objective weight. Merely changing `core[0]` cannot enforce the relation on all proxy/flat paths.

## Bounded semantic scope: external simple reference serving the complete core

Introduce explicit `reference_layout_mode=legacy|external_core_left` (name provisional), default legacy. Require canonical R3, existing R5 source intent and A111 resolved_actual direction mode in the supported DesignerPool/UniquePool runner; reject R2, legacy direction or unsupported runner enablement before mutation. It is independent of case IDs, source hashes, official image coordinates, device names and component count thresholds.

The first supported topology is deliberately narrower than all bias circuitry. A qualifying record must prove:

1. A real primitive MOS reference R is explicitly diode-connected D=G=N, N is not a rail, and S differs from N. All source terminals including B are preserved; no inferred model, body or sizing.
2. Reuse and independently check `reference_mirrors`: N receives excitation from an actual declared boundary or a supported literal source/resistor; outside R, transistor contacts on N are gates only. There are no other MOS D/S writers on N. Mirror outputs O have the same MOS polarity and exact source net as R, and gate N. Unknown/black-box/contact schemas decline.
3. R is the sole device of an existing source bias/reference stage. This is checked against semantic stage membership, not the current proxy placement block. R is not a member of a differential hard pair, stack chain, rung, explicit alignment or another preserved composite. Do not split a multi-device bias generator, cascode reference, bandgap, replica block or author-defined subcircuit.
4. Every directly biased core stage is derived from the actual mirror-output instances and their source stage ownership. For this initial mode, those stages must cover the complete non-bias active core in the connected design being arranged. If there is an unrelated active core, mixed independent component, unknown stage ownership, or a mirrored/right-to-left functional region, decline rather than impose a global left position without evidence.
5. The intended view has vertical differential axes and left-to-right core flow. Horizontal-axis SC source intent, explicit flow_rtl, split/named-only bias distribution and conflicting explicit source group relations are out of this first topology scope. Fixed-template status is a candidate property and never makes an otherwise eligible source inapplicable. Do not force their bias circuits left.
6. All mirror outputs and the reference already share a common device row in the candidate. A114 does not choose a new row or distort a current-flow stack. If a statically qualified topology produces a candidate without this common row, that candidate cannot satisfy this mode and is rejected with a recorded reason; do not silently call it supported after leaving the violation.

Conditions 3–5 intentionally prevent a blanket "all bias left" transformation. The source may support later extensions, but those require their own actual cause and design. The 2s OTA and the already exposed polarity-dual control have a single external diode reference feeding the input tail and the output load; source proof determines applicability without reading the reference picture.

## Which core stages receive the relation

For a qualifying R, compute `hosts(R)={source_stage(o): o in O and stage(o) is active core}`. Replace only that qualified bias stage's incidental `left_of core[0]` convention with `left_of H` for each proved host H. Existing unrelated bias relations remain untouched. Keep the reference-to-output row/left/facing objective and all weights unchanged, so reports still describe the same convention.

Because hosts must cover the complete active core in the first supported mode, a dedicated reference position before the core has source justification. Stage-order or ID permutation must not change this set. Explicit contradictory relations, source groups containing R and O together, or ambiguous coverage decline. Do not topologically break a cycle and pretend the proof succeeded.

These relations improve intent proposals and reports; they are not the enforcement mechanism. The actual placement postcondition below applies to proxy, flat and compiled proposals alike.

## One finite all-path transformation before scoring/routing

Integrate a small source-proof-bound helper in the common `placement()` path after `compose` and before normal `orient`, then run existing orientation and existing A109/A112 bridge placement in their present order. Confirm every non-template proxy/shared lookahead/intent/device-move path passes through this boundary before placement hashing, cache lookup, realization or candidate scoring. For an eligible source, fixed-template candidates retain their input bytes but are rejected as candidate violations before scoring; they are not successful out-of-scope candidates. Only a source classified inapplicable before any candidate may retain ordinary template behavior. No new proposal, seed, solver objective, routing cost or candidate order is added.

Plan on a copy and commit atomically:

1. Bind exact source identities/roles/attributes/semantic stage membership and the explicit mode. Validate complete candidate membership, nonnegative integer grid and no conflicting alignment/rung metadata.
2. For a qualifying reference, preserve its row. If it is already strictly left of the active core envelope and all outputs with the required physical clearance, leave its column unchanged. Otherwise find an existing empty grid cell in that row strictly before the core envelope. Choose the nearest legal column to the core (largest column), without changing any other device.
3. If there is no such cell, reserve one new prefix column before the whole existing non-reference layout: translate every other placed device by exactly +1 column, and place R in the released left prefix cell. This uniform translation preserves every other pair's relative row/column position, hard symmetry, stack and interstage order. Do not insert through the middle of another stage or compact the newly empty old reference cell. At most one added column per moved qualifying reference; no enumeration of alternative offsets.
4. If multiple independent qualifying singleton references exist, process in canonical source rank and plan the whole set before committing. Shift already planned references consistently when a further prefix is reserved. References cannot be outputs of one another under the gate-only proof. Verify all final postconditions simultaneously. For an eligible source, any collision, candidate symmetry membership or conflict rejects the candidate atomically; do not partially rearrange a subset or reclassify the source as inapplicable.
5. Preserve source hierarchy and current `block_of` memberships. Update geometry and optional block bounds using deterministic type-aware key ordering without inventing blocks or changing source semantics. Preserve every non-reference relative displacement under prefix translation. Record original/revised rows/columns and the bounded reason for any translation.
6. Run normal orientation after positions are final. Reuse existing gate-facing logic only if it can satisfy the eligible reference and its nearest same-row output without changing a hard-pair/composite orientation. Require R's gate to face right and that target's gate left, with source D/G/S/B mapping intact. Unsupported realized glyphs, forced candidate orientation conflicts or failed facing reject the eligible candidate, not the static topology, and cannot authorize rewritten transistor roles.
7. A109/A112 run after this helper. They may place only their proved passive bridge and apply monotone horizontal shifts; they must preserve the reference postcondition. Carry mode/source/geometry binding into placement/cache hashes and reports. Repeated processing of the same bound placement is idempotent; source/config/geometry mismatch invalidates the binding rather than reapplying another prefix column.

Physical proof uses the actual canonical symbol families and minimum horizontal pitch, not centers alone. Check reference body right edge plus one grid-cell clearance is left of every host core body and output. Prefix translation leaves non-reference geometry unchanged up to a common offset; row unchanged preserves the existing vertical source order. Prove this for every supported MOS3/MOS4/LT3 realization and body-final setting; unknown realized glyph/style rejects the eligible candidate. No assumption that requested bulk4 equals realized bulk4 is allowed. Final saved-file verification still decides acceptance.

## Actual postcondition and failure semantics

For statically eligible designs, all successful candidates under this mode must show R left of every source-proved host and output, common row with outputs, inward gate facing for R/nearest output, complete source fidelity, and unchanged hard-pair/stack relations. A candidate failing the geometry preconditions is charged as a failed attempt under the existing budget. A statically unsupported topology remains unchanged with an explicit not_applicable reason and cannot be counted as evidence of this layout capability.

At final readback, independently derive physical world coordinates/roles from the saved diagram and compare source facts. Do not trust the helper's report coordinates. Require source/native 10/36/six formals on the real OTA (or exact independent-control totals), all attributes/body semantics, existing physical-native and annotation gates, no new hard/severe/warning defects, no label-cut fallback and actual-pixel clearance. For the real OTA retain X0 and A112's horizontal direct C/R plus D-facing bridge. M4/M5 order must now match the source-proved convention and official organization; an electrical pass alone cannot close that remaining layout gap.

No new source attributes, body ties, formals, generic numerical models or simulation claims. Keep original placeholder/PDK limitations and all A106/A109/A112 evidence. Acceptance of a future A114 result would be a new bounded case improvement, not a rewritten historical pass.

## Independent controls before implementation and candidate freeze

A fresh independent reviewer should freeze expected source records, source-host sets and geometry predicates before execution:

- Current OTA: R=m4, outputs m5/m6, hosts=input/output, shared lower row; original source and six formals unchanged.
- Existing exposed polarity dual `tests/round7/fixtures/a108_exposed_dual.cir`: R=M406, outputs M403/M408, PMOS upper reference row. It is already exposed synthetic engineering evidence, not held-out generality or a new official case. Keep its exact source hash/models and do not change values.
- Source/name/stage-order permutation controls verify the same structural host coverage. No expected host set may be learned from produced geometry.
- Nontrigger/decline controls: internal diode load receiving a signal drain, multi-device/cascode bias stage, unrelated active core, right-to-left and horizontal-axis views, fixed template, split bias nets, incompatible hard pair/alignment, unresolved terminal schema, reference/output different rows and conflicting relations. Static source exclusions and candidate-only failures are asserted as different statuses.
- Geometry-only tests of the helper exercise existing-space versus single-prefix branch, multiple references, atomic failure, repeated application, all placement entry paths and all supported actual glyph/body modes. Use synthetic placement records, not routing or new candidate probes. Check default/off/R2 byte-equivalent behavior and unchanged non-reference differences.
- Actual-file negative controls after scheduled generation: reference moved to the wrong side, broken gate/bulk/wire incidence, changed source parameter or declared formal. Use the already required finite actual mutation gate; no extra candidate searches.

## Approved future budget ceilings — execution remains gated

After independently frozen expectations, source review, tests, one coordinated source freeze and explicit root pilot GO, the approved future ceilings are exactly:

1. One new real-OTA development pilot: seed0, target4 unique, at most64 attempts/180s generation, one unchanged selection policy. No offset trials, alternate seeds, retry after failure or spending the old A112 allowance again.
2. One first-candidate run for the already exposed A108 polarity dual: seed0, target1 unique, at most64 attempts/180s. Freeze expected source counts and reference predicate beforehand; do not search for a replacement dual if it declines or fails.
3. For each saved positive candidate, actual native validation and the independent frozen finite mutation set, retained in new directories. No numerical simulation is needed for this placement-only change. Original model limitations stay explicit.

Root approved these future budget ceilings; each actual run still must be concretely registered and receive explicit root pilot GO. No current execution GO is implied. Existing source-only/placement-record unit controls have no generation allowance and may not call the router to choose a better design. A failed bounded pilot remains failed; broader admitted-set common-profile regression/generation and a new PPT/deck/pagemap are later separately registered integration work.

## Coordination and decision boundary

The design is accepted, but do not implement in place.py, intent.py or the runner until root schedules implementation after the current A110/A111 actual window and coordinates their completed source interfaces. Preserve A112 acceptance and its remaining-gap disclosure. Shared configuration integration must enable one supported profile consistently across applicable admitted sources, never case flags secretly chosen for successful pictures. This draft does not freeze that final common configuration.

## v2 concrete interface contract: eligibility is immutable, candidate failures are charged

The following is normative for v2 and resolves any remaining v1 ambiguity. Current interfaces were read directly during A110/A111 implementation: `place.placement`, `search.Evaluator.__call__`, `unique_search.UniquePool.propose/can_attempt`, `designer_search.DesignerPool.accepted_view/select_designer`, `drawing.normalize`, `_body_tie_final`, `r4_run_designer.persist_selection`, and `run_align_review.generate_pair`. Exact read-time hashes are in `INTERFACE_REVIEW_v2.json`; rebase line numbers to the eventual joint source freeze rather than treating this actively edited snapshot as frozen production.

### A. Two levels of state, never a candidate-controlled applicability flag

Build one immutable `ReferenceContract` in the source/intent context before the first proposal. It contains mode/version, source fingerprint, complete reference/output identities and host membership, explicit orientation convention and source eligibility. It has no placement coordinates. Source eligibility is `not_requested`, `not_applicable(reason)` or `required`. A source-binding/analysis error is a case error, never `not_applicable`.

For `required`, each proposal has an independent stage/status record: `pending`, `grid_pass`, `saved_pass`, `accepted_view_pass`, or `rejected(reason, stage)`. `fixed_template`, `different_rows`, `candidate_pair_or_alignment_conflict`, `unresolved_realized_glyph`, `post_bridge_order_failure` and `orientation_conflict` are candidate rejections. They cannot rewrite `ReferenceContract.required` or invoke legacy fallback. A missing report/status for a required contract is failure.

The v1 list combined static and candidate predicates. Their split is now explicit: source topology/semantic intent decides applicability once; rows, fixedness, currently imposed pair/alignment and actual glyph orientation decide admissibility for each candidate. No candidate may evade the requirement by carrying `applied=false`, changing stage IDs or omitting the report. A source-inapplicable case can still run its existing pipeline, but records A114 `not_applicable`, never A114 pass.

### B. Preserve placement's return type; use one typed pre-route rejection

Keep `placement(ctx,state,cfg) -> (pl,geom,block_of)`. Introduce a small `ReferenceCandidateRejected` exception with a finite reason code, failure stage, contract hash and JSON-safe observed facts. It does not carry a fallback placement.

- For a required contract, check `state.fixed is not None` before the existing fixed branch: raise `fixed_template`. The template input is not modified or routed. An inapplicable source retains the existing branch unchanged.
- Compose a nonfixed candidate, plan the reference change on a copy, orient, then execute existing A109/A112 bridge logic.
- **Before returning the final tuple**, verify the required grid/role postcondition again on the resulting placement, including the bridge's column shifts and actual planned orientations. Different rows, conflicts, failed placement or a failed post-bridge assertion raise the typed candidate exception. No return of the original eligible-but-invalid tuple.
- Keep the helper bounded and atomic; no route, new offset probe, score call or extra proposal is hidden in this handling.

`UniquePool.propose` already appends an attempt record before `factory()` and before `placement()`, and already catches candidate exceptions inside the per-attempt boundary. Add a typed `except ReferenceCandidateRejected` immediately before its existing generic `except Exception`. Write `status=reference_layout_rejected`, `failure_stage`, reason and contract hash, return `None`, and let the existing `finally` publish elapsed time and the finish event. Preserve the existing leaf charge when state creation succeeded. **Do not append a Cand, add an actual/draw hash, increment n_eval/n_routed_requests, or remove the attempt.** `can_attempt` therefore continues to charge the same max_attempts/max_seconds cap. A duplicate proposal is still charged and classified by the existing duplicate-input rule.

This also closes proxy bypass: `UniquePool.propose(proxy=True)` calls `placement` before computing proxy_score, so an invalid eligible proxy receives the same charged rejection and no proxy score. `_template_attempts` and `_block_attempts` submit actual fixed proposals through this method; no separate free template rejection pass is needed. Read-only regeneration of an already accepted base inside `_block_attempts` is not a new candidate attempt; its existing recorded exception handling remains.

### C. Realized glyph failures return an Eval, then fail mandatory pool admission

The source-independent geometry observer described below reads `text` returned by `draw`, not `pl.reference_layout_report`. In `Evaluator.__call__`, after `draw()` and before constructing/caching `Eval`, run it on the exact serialized returned drawing whenever the context contract is required. Record a separate `m.reference_layout` result with contract hash, observed-text SHA, status and findings. Preserve `m.verified` as its existing electrical verification result; a layout violation is not relabelled as an electrical failure.

Include the requested mode/contract version/hash in placement and evaluation cache keys before lookup. Every `placement()` call still runs the post-bridge guard before lookup. Required-mode cache hits must carry a matching actual-text hash and observer result; missing or mismatched binding cannot pass by reusing a legacy Eval. Do not silently repair a corrupted cache result from the producer report.

In `UniquePool.propose`, immediately after the existing `e=self.ev(...)` and `n_routed_requests += 1`, retain the actual returned raw text/hash and observer result in the attempt record. Add a **mandatory default-no-op candidate-admission hook**; it is activated by the required contract and cannot be replaced by the existing optional `accept(e)` callback. The latter remains an additional AND condition. A realized glyph/order/facing failure returns `None` with `reference_layout_rejected`; the routed request stays counted, but no candidate/unique hash/target count is added. This avoids throwing after routing and accidentally omitting n_routed_requests from accounting.

Before appending any candidate or updating `actual_keys/draw_hashes`, build the existing `Cand` as a temporary object and invoke the DesignerPool admission hook. For required mode the hook:

1. Requires a passing raw serialized observer result bound to `e.text`.
2. Calls A111's `accepted_view(temp_cand)` exactly once through its existing content-addressed cache; the current key is payload/config based, not candidate idx. Rejected temporary objects do not consume candidate indices or poison a future object with the same prospective idx.
3. Requires passing observer status on that **actual accepted serialized view**, matching the contract and its own text hash, plus its normal electrical validity. Accepted-view exceptions, missing proof or final geometry violations reject the attempt and preserve the raw/accepted diagnostic texts. This is done before n_unique can satisfy the target.

The new hook is centralized in the common pool path, so it covers compiled/free-fallback proposals, proxy materializations, moves and fixed submissions uniformly. It does not alter legacy behavior when not requested. The initial A114 runner supports the existing DesignerPool/UniquePool path only; enablement on historical fixed-slot Pool runners is rejected as an unsupported configuration before search rather than leaving an unguarded API path.

### D. An observer that does not trust the producer

Add a small independently callable saved-reference observer in a separate module from the placement planner. Inputs are the actual source-bound immutable contract and serialized draw.io bytes (plus the source interpretation context for existing identity/alias rules). It must not read planner coordinates, `applied`, `before/after` maps, cached DCO, stage bounding boxes from a producer report or expected per-pin net substitutions.

It reparses actual saved devices, source identities, symbol definitions, physical pin maps, transforms and body bounds. For every contracted reference/output/host, require exact identity coverage and supported actual glyph roles. Check physical reference body-right plus G against every actual host body-left; check same physical gate-row for the mirror outputs; determine inward gate side from observed G relative to the observed D/S channel, not placement flip flags. The nearest output tie rule is frozen (horizontal distance, canonical source rank), not selected retrospectively for success. Missing names, duplicate IDs, conflicting actual maps, unknown stencils or unavailable geometry fail closed. Existing source/saved/native full-pin fidelity remains separately mandatory.

The contract is freshly built and source-hash validated by the runner; it is not reconstructed from a producer's optional `row` report. The independent review test suite separately derives expected source records and implements numerical inequality checks directly from saved XML/pins, so it can reject a corrupted production observer as well as a corrupted planner. Include controls with forged `applied=true` and fabricated all-pass planner coordinates paired with an actually moved reference.

### E. Five enforcement points, including transformations after selection

1. **Placement completion:** grid/role guard after orientation **and after A109/A112**, before the first proxy score/hash/cache use. Invalid eligible tuple never leaves placement.
2. **Realized candidate:** observer on exact `draw` serialization in Evaluator, then mandatory pool admission. Actual pin offsets/body modes can fail even if the planned grid passed.
3. **A111 accepted view:** in `DesignerPool.accepted_view`, run the observer after actual resolve/serialize/readback and normal electrical evaluation; bind the result to accepted-view bytes. Mandatory admission runs this before Cand append. Required A114 mode uses `resolved_actual`, so selection never relies on legacy hypothetical orientation.
4. **Optional transform adoption and final object:** extend `normalize` and `_body_tie_final` only for required mode to check the proposed transformed serialization before accepting it. If a proposed mirror/body derivative breaks the reference constraint, preserve the already observed valid parent and record `reference_postcondition_failed` as an explicit rejected transform. This is the existing guarded-transform behavior, not a fallback to an invalid candidate. If the parent is missing/invalid, reject admission or the final case; never bless it. After all body/direction processing, observe the final object again before persistence. No new route or candidate is attempted to rescue a failure.
5. **Actual persisted delivery:** `persist_selection` reads back `selected.drawio` and stores its observed result/hash. `generate_pair` independently rebuilds/validates the contract from actual source context and checks both actual selected bytes and final `schematic.drawio` after `write_presentation`. Checks are unconditional for a required contract—never gated by a producer's `applied` flag. AND these results into generation/pipeline acceptance alongside existing source/native/presentation obligations. Preserve failed artifacts and diagnostics; a native structure pass cannot override an A114 layout failure.

Add a defensive required-mode filter at `select_designer` before its initial `min` and before every cell/replica/side-stage preference subset: only candidates with a currently bound passing accepted-view observer result are selectable. Infinity/verified ordering alone is insufficient because `min` can choose an invalid candidate when all are invalid. Normally the admission hook has already excluded them; this defense catches stale or tampered cache state without a new search or silent selection fallback. It must not remove historical failed attempts or invent extra remaining budget.

### F. No-admissible-candidate result and precise counters

If the unchanged attempt/time cap ends with no admissible candidate, return a structured case failure. The current designer method raises before returning its row when `pool.cands` is empty, which would otherwise lose rich attempt evidence. Use a narrow `NoReferenceAdmissibleCandidate` result/exception carrying the final immutable attempt ledger, actual counters, contract and stop reason. Catch it at the existing `generate_pair` per-case boundary before the generic handler; write `attempts.json`, `generation_failure.json` and a failed record, with no selected artifact or fake metrics. Other cases continue through the current per-case/ProcessPoolExecutor isolation.

The semantics are:

| Failure point | attempts | routed requests | unique candidates | continuation |
|---|---:|---:|---:|---|
| Required fixed/different-row/grid/post-bridge rejection | +1 | +0 | +0 | Next existing proposal if cap allows |
| Actual glyph/reference observer rejection after draw | +1 | +1 | +0 | Next existing proposal if cap allows |
| A111 accepted-view failure before admission | +1 | +1 | +0 | Next existing proposal if cap allows |
| Optional mirror/body derivative rejected, parent valid | No extra proposal | Existing derivative accounting retained | No extra candidate | Keep explicitly verified parent, record rejection |
| Final persisted-file violation | No new search | No rescue run | Keep historical count | Case fails; artifact retained |

Cache hits keep the existing requested-route accounting definition rather than falsely claiming a physical reroute; `Evaluator.n_computed` remains separately truthful. No rejection resets the attempt cap, redraw deadline, unique target or previous A106/A109/A112 budgets. A final guard failure after target completion does not reopen the pool.

### G. Minimal future edit map and additional tests

- New reference contract/planner exception and saved observer module(s): immutable static source contract, typed candidate failure, independent actual-geometry check.
- `place.py:placement/placement_hash`: bounded planner, eligible fixed rejection, post-orient/post-bridge guard, source/mode/hash binding.
- `search.py:Evaluator.__call__`: actual serialized observer result and cache binding; no scoring-weight change.
- `unique_search.py:UniquePool.propose`: typed pre-route catch plus mandatory admission hook before unique bookkeeping, and failed-text/evidence accounting.
- `designer_search.py:DesignerPool.accepted_view/select_designer/run_designer_method/_body_tie_final`: actual-view hook/filter, transform/final guard and structured empty-pool failure. Rebase on completed A111 rather than duplicate its normalization.
- `drawing.py:normalize`: required-mode proposed-transform observer before adoption.
- `r4_run_designer.py:persist_selection` and `run_align_review.py:generate_pair`: saved-file observer and explicit acceptance AND, preserving existing full native gate.
- `build_arm`/configuration threading: explicit mode and immutable required contract, unsupported runner/R2/direction combinations rejected before search.

Before any authorized pilot, focused interface tests must submit eligible fixed, wrong-row and facing-conflict states through actual `UniquePool.propose` and assert one charged attempt, no Cand, no proxy score or routing where rejected pre-route, no whole-run abort. Stub only the expensive draw boundary for accounting tests; independent actual-file tests verify geometry, not mocked success. Test raw-pass/accepted-view-fail; passing report with wrong actual XML; A109/A112 post-shift failure; stale cache; all candidates rejected; optional derivative rejected with valid parent; final presentation mutation causing pipeline failure despite native pass. Source-inapplicable fixed candidates must retain old behavior and explicit not_applicable status. The independent controls and approved future budget ceilings remain unchanged; implementation and actual pilot execution are not yet authorized.


## Separate integration issue retained, outside A114 implementation

The final common supported profile is not frozen. In the present A112 runner, actual drain-side fields are diagnostic and invocation is conditional on a producer `applied` flag. The future common profile must make every source-required acceptance check source-bound and mandatory, rather than allowing `applied=false` or a missing report to skip it. This is recorded for the later integration design, not added to the current A114 implementation scope. The common profile still needs consistent registered regression/generation on applicable admitted sources and truthful new artifact/deck provenance; the archived143-page deck and every earlier budget remain preserved.
