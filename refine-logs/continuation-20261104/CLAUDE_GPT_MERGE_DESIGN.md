# Claude/GPT continuation and integration design

Decision record, 2026-11-04. Astra major design; all GPT-family semantic review is **same-family / provisional** under ARIS `f76ec8d6b77792e2242cca049e08d0cbb7d54e19`. This document authorizes no push and records no unrun test as successful. It continues the existing research and engineering work; paper writing, new idea generation and replacement benchmark campaigns remain out of scope.

## 1. Preserve both actual histories

The merge parents are GPT `09d4ca21e6f19c2f122e9ee874fced20f59b2e36` (16 commits beyond base) and Claude `6500929526dac6924d11de2425cdc0eb2f6342cd` (99 commits beyond base), with common base `3e9bdd54d6757851122bb9365990a87f4333b502`. All integrated changes belong on `gpt/align-review-open-pdk-20261104`. Keep main, the Claude branch, published freeze markers, old results and raw sources intact. The parent is performing a reviewed merge; do not flatten the 99 commits into an undocumented replacement or pick one entire side for every conflicted file.

The earlier GPT audit examined main and missed the parallel Claude branch. Its no-additional-pairs conclusion does not apply to the current repository. Claude completed R5–R7 layout work and collected 55 ALIGN records: the original 39, 13 official primitive-table crops and three official alternate/reference records. Read `CLAUDE.md`, `refine-logs/round7/HANDOFF.md`, `GENERALITY_PROTOCOL.md`, `GENERALITY_RESULTS.md` and round6 `PAIRS.md` as current history. Keep the older audit as a dated, limited observation and clearly correct its scope.

The original 93 source/image files and archived 39-record manifest remain immutable evidence. Keep Claude generation recipes (`inputs.json`) separate from strict preparation decisions (`strict_inputs.json`); neither schema may silently overwrite the other. Every added pair needs its official image/crop origin, source revision, extraction/expansion recipe and any known mismatch or ambiguity. An alternate picture or crop is an additional review record, not an independent foundry validation.

## 2. Separate historical evidence from current strict acceptance

Claude's historical reports of 55/55 certified/name-bound and generic ngspice agreement are retained with their actual source revision and validation profile. Their generic model checks are useful diagnostic evidence. They do not establish original foundry-model identity, literal terminal fidelity or current actual-native completeness automatically.

The original GPT source-aware preparation admitted 32 of 39 and blocked seven unresolved cases. Claude's broader generic grammar can admit additional masters using naming rules: resistor/passive body schemas and unknown Spectre devices can be inferred. Those rules do not supply the missing original PDK declaration. Keep historical generic parsing available where explicitly requested, but strict review admission must require an authoritative, recorded terminal/model interpretation. Do not silently turn a historical inferred schema into authoritative source data. Compute the actual strict count across all 55 after preparation; do not assume 48/55 or 47/55 and do not shrink the denominator to the successes.

Each case report should expose independent states:

- Source preparation and model/schema authority, with blockers and excluded statements.
- Saved-drawing extraction, literal ordered pin/attribute fidelity and typed boundary fidelity.
- Independent native extraction and its ordered ports or explicitly undeclared-boundary obligation.
- Original-image correspondence and human readability.
- Numerical scope: no explicit bench, diagnostic generic models, explicit authentic original models, or separately identified open-PDK synthetic/technology-port witness.

A failure in one axis cannot be relabelled a pass by another. A generic electrical pass does not resolve a visual conflict with the official image; a structurally valid label inventory does not establish readable layout. Exact correspondence to an official picture cannot be promised when the official picture and original source disagree: preserve both and report the concrete conflict.

## 3. Merge contracts by component

| Component | Preserve and integrate | Required boundary |
|---|---|---|
| `src/n2s/realize.py` | Claude R5–R7 placement/glyph conventions; GPT singleton, rail escape and actual D/S fixes | R2 legacy frozen. In R3 logical MOS D/S changes use physical reflection with literal role identity; vertical MOS reflect V, horizontal switches reflect H. Recompute every actual pin, including bulk, from final glyph geometry. Asymmetric terminal parameters remain on their literal source roles. |
| `src/n2s/route.py` | Claude deadline/RRR handling and GPT opt-in `tree_l1` | Default bbox behavior unchanged. Explicit heuristic enters evaluator cache/provenance. No claim of strict per-search wall bound or proven optimality; admission/deadline checks can overrun during an active route. |
| `src/n2s/binding.py`, `reverify.py` | Claude hierarchy/parser improvements and GPT resolved-name union | Actual blank ground and actual visible `0` join only via the same unambiguous canonical identity. `vss`, `agnd`, `0` remain distinct absent an explicit authoritative alias. Repeated lint/extraction implementations must agree; do not waive a split by source-backfilling pins. |
| `src/n2s/extract.py`, `pipeline.py`, `netlist.py` | Alias context, lexical source preparation and Claude supported hierarchy additions | Source aliases affect net interpretation only, never device/model/parameter identifiers. Preserve already parsed alias maps when rebuilding declared interfaces. Empty context/default R2 behavior unchanged. Detect destructive Spectre case collisions and unsupported conversion instead of silently collapsing `A` and `a`. |
| `src/n2s/eda/xschem.py` | Claude PDK/native symbol fixes plus strict actual typed-boundary fidelity | Source may validate an actual terminal; it may not promote an ordinary net label into a missing formal terminal. Preserve ordered source interface, source model identity and complete attributes. Actual saved native simulation must come from real symbol format, not a source reconstruction. |
| `probe/m3/{drawing,designer_search}.py` | R7 rung families, local rails, placement refinements and body-final; GPT selected-final and review policy | Explicit rung modes rather than `rung < 4` assumptions; record all attempted/skipped rungs and actual returned schematic. Export final saved geometry, not a candidate before mirror/body transforms. |
| `scripts/r4_{run_designer,export_deliverables}.py` and review harness | Existing 55-pair deliverable path plus independent native checker | Re-read the actual selected saved bytes, compare exact supported transforms and run required strict axes. Preserve old reports; emit a new verification profile with reasons for failures. |
| `spice/grammar.py`, `spice/spectre.py`, `pdk.py` | Historical general support and translator features | Label inferred master schemas explicitly. Strict source input must not bypass authority/case guards via direct parse. Generic X→M conversion remains diagnostic, never an authentic open-PDK simulation path. |

Avoid treating CRLF-only differences as semantic changes. Review each conflicting function and its tests; do not suppress regressions by replacing expected values or relaxing assertions solely to accommodate the merge.

## 4. Actual ports and absent interfaces

A declared `.subckt` has an ordered formal interface, including literal `0` if the source actually declares it. A typed blank ground glyph may supply its actual `0` terminal. A plain net label cannot repair a deleted typed terminal. A declared empty interface must remain strictly empty.

A whole-deck source with no declaration (`interface.source == 'inferred'`, no source formal ports) is different: the source ordered-port axis is `not_declared`, not passed. Its actual native boundary must match the independently re-read saved drawing's typed terminals, in order, with all named nodes present in the source. An extra terminal, a deleted terminal, a reordered native header or ordinary-label substitution must fail the independent boundary obligation. Preserve the helper `required_structural_checks_passed` so every caller applies this conditional profile consistently.

Do not retain the Claude writer fallback that promotes a `netlabel` solely because its name occurs in `required_ports`. If an explicit label-shaped formal-port representation is desired in a later change, it needs its own saved typed identity and reader/exporter/negative-test contract. That schema addition is unnecessary for this merge; retain real typed terminals in production.

## 5. Selected output and body-final contract

Preserve a selected normalized snapshot after the already authorized mirror and before body redraw. This snapshot must match the actual selected candidate under the documented mirror operation. Save it separately so final provenance remains reviewable. `_sch` and `_final_sch` must identify the same final object; hashes, SVG/PNG, native exports and reports must refer to the same final saved drawio.

The only newly authorized body-final transform is a matching-polarity MOS body-tied glyph for which both source and before-extracted actual geometry prove B=S under the explicit net alias context. Removing the separate B endpoint is valid only when the actual chosen glyph itself implies B=S. Preserve D/G/S world coordinates, device identity, kind, model and complete attributes. Preserve every non-converted device's shape, world pins and orientation. Wires/rail geometry may reroute, but all named source-pin incidence partitions and the actual ordered typed boundary must remain identical. Do not compare only candidate mirror flags or accept an arbitrary redraw because its graph is isomorphic.

Use a small pure transform guard and existing extraction/evaluate/reverify checks in the producer; it need not invoke native tools for every candidate. Pass nonempty source net-alias context into extraction, not merely a name-folding function after extraction. Record converted devices and changed wires/labels/rails/ports. On any failed transform, visibility or electrical condition, retain the complete prebody snapshot and a reason.

The exporter independently re-reads before and final bytes and reruns the bounded transform check. The actual final native bundle then must pass the full required native profile, including literal named pin/attribute fidelity; its failure rejects the deliverable. Existing `scripts/verify_align_ngspice.py::compare_pin_fidelity` and `required_structural_checks_passed` are reusable gates. A producer-local proof is not a native certificate.

## 6. Selection, fallback provenance and honest budgets

Retain historical `designer` and `j` behavior. The new `review_wired` policy keeps verified/hard/severe priorities, then prefers valid signal-wired modes over the all-signal-label inventory, then uses the existing DCO/S priorities. Its later primitive/replica/side preference overrides must compare the extended priority prefix, not bypass that wiring priority. This corrects the observed selection defect without changing source correctness gates or retrospectively claiming the old selected output was wired.

R7 adds local-rail tee rungs 7–10 and rail-label rungs 11–14, whose signal networks can remain wired. Therefore numerical rung threshold tests cannot classify them as all-signal fallbacks. Use explicit realization modes and preserve requested versus effective label-net sets, singleton named nets, rollbacks, attempts, route failures, actual selected rung and skipped/deadline reasons. Rung 6 is a no-verified-rung sentinel, not an invented successful attempt.

Historical `_block_final` temporarily admits two extra candidates/four attempts and resets a phase clock. Preserve it only as a labelled legacy refinement allowance: record requested principal target/attempt/time budget, effective phase allowance, admitted counts, phase wall time and complete lifetime wall time. The restored outer timer does not make the phase an ordinary in-budget search. Do not advertise the outcome as a fixed original target or a hard 900-second run.

For `review_wired`, default final refinement must use remaining principal budget; if exhausted, record `skipped_budget`. An explicit separately declared allowance may be added later if useful, but no hidden extension or clock reset. A target-2 or timeout-limited run is reported as its actual number of unique candidates, never best-of-24. Existing high-quality R7 saved artifacts remain useful without rerunning them to manufacture new budget claims.

## 7. Verification and work order

1. Finish semantic conflict resolution and inspect auto-merges, particularly xschem port promotion, Spectre conversion, direct parser fallbacks, final schematic consumers, new rung classification and source registry propagation. Preserve source/artifact hashes and report the combined revision/diff snapshot before execution.
2. Run focused integration tests while owners stabilize their changes. Required regressions include frozen R2, asymmetric MOS D/S+bulk geometry, horizontal switch reflection, ordinary singleton stubs, self-blocking rails, mixed blank/label ground, explicit aliases/case collisions, declared literal-zero/empty/undeclared boundaries and deleted-port negatives, selected mirror/body transforms, rung provenance and review selection/budget edges. Keep simulator NaN/partial/error/return-code rejection tests.
3. Run the combined suite once after code freeze, including Claude round5/6/7 and existing GPT extended tests. Record existing expected failures/skips separately. Repeat only tests affected by a subsequent change or an unresolved failure; avoid multiple full reruns while code is still changing.
4. Prepare strict inputs for all 55 and replay their existing best R7 saved artifacts through current saved/native gates. This is a verification campaign, not new layout search. Keep every case in the ledger, with historical and strict status side by side. Source-blocked cases stay blocked. Repair/regenerate only cases whose actual saved evidence fails an identified general framework contract or readability requirement; retain both before/after artifacts and all search budgets.
5. Complete the small authentic SKY130 saved-file witness described in `OPEN_PDK_DESIGN.md`. It is separate from the ALIGN numerator and from the historical NSX generic simulations. Do not rerun all 55 to install a model library.
6. Resume the already drawn NSX second sample under the frozen-continuation decision below, once exact code and symbol/tool prerequisites are ready. A merged engineering run is separately identified and can reuse prepared source/reference data when hashes and semantics permit.
7. Produce the current review package: original source, actual final generated drawing and official image in three columns, with full-resolution/zoom views where needed, and explicit source/native/numeric/readability status. Small primitive crops are useful readable units but must be labelled as official-table crops with their audited recipes. No claimed zero-defect result without reviewing actual pixels.

Delivery acceptance requires preserved historical evidence, complete all-case status, honest unresolved blockers, the actual-saved/native positive and mutation negatives for admitted inputs, no unexplained newly introduced regression, and a truthful open-PDK witness. It does not require inventing missing original models or hiding genuine source/image conflicts.

## 8. Frozen sample-2 continuation

Freeze 2 is `c5f16e717589a442f25e8db7b54a2301d68be798`; its marker is `data/locked/nsx_v1/r7_freeze2.json`. The existing `r7_sample2.json` contains the already drawn 49-cell sample. Claude's tip documents a started run, but no completed sample-2 output was committed. Check known persisted output locations and processes before starting; do not assume a missing Git artifact proves that no run ever occurred.

Proceed with a **frozen-code reconstruction / continuation** in a new external run directory, using this exact tree, existing sample, seed, production arm and protocol timeout/worker policy. Do not redraw the sample or inspect unselected locked cells. Record actual current date, environment/tool and symbol revisions, model availability, source closure checksums, CPU/worker allocation and runtime. Report environmental differences from the historical setting. A current run cannot be called a recovered completed experiment or an exact reproduction of historical wall-clock choices merely because its source tree matches.

An isolated local clone with detached original commit is a practical reversible alternative to a git worktree when the guard requires Git metadata. A pure `git archive` is also valid if its wrapper supplies verifiable original metadata without changing the frozen method. Prefer the local clone over fabricating a new root commit and pretending it has the original SHA. The runner's `r7common.sample_manifest` checks that the named local tag resolves to the manifest's exact freeze commit and that the locked candidate hash matches. Recreate a missing local historical tag only after verifying both the manifest and published marker/ancestry; never move an existing disagreeing tag, push a recreated tag, bypass the guard or rewrite the old manifest. Keep the sample manifest outside or copied alongside the frozen tree if it was committed after the freeze.

Keep the historical frozen numerical checker unchanged for this reconstruction and label its generic surrogate scope. The new real-PDK checker is an additional experiment, not an alteration hidden inside the frozen run. Preserve first-sample original failures and after-fix results. If framework fixes are made after seeing sample 2, all merged reruns are engineering/after-fix results on an exposed sample; no fresh-unseen generality claim follows. There is no need to start a third draw to finish the user's current request.
