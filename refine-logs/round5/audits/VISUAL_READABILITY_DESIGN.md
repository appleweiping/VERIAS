# Round 5: real-wire fallback diagnosis and bounded correction

Design author: Astra, same-family / provisional review under the pinned ARIS process. This is continuation of the existing R3/R4 framework, not a new idea stage or permission to change ALIGN source semantics. No reference pixels, coordinates, or reference-netlist substitutions are used to generate layouts.

## Decision

Correct the producer's handling of a one-pin internal source net before changing the search objective. Keep the existing strict saved-drawing and native gates. A structurally valid all-label fallback remains a valid electrical representation but does not by itself satisfy the requested human-comparable schematic deliverable. Publish that distinction explicitly.

The change is a visible named termination for a source-declared one-pin internal net, not a repair of the source circuit and not a new formal port. Retain the old artifacts as pre-fix evidence and rerun the existing prepared sources under a separately identified amendment.

## Actual evidence

The rendered `/workspace/n2s-cloud/round5/final-slides/page-23.png` contains an isolated device-and-label grid for `cdb_wl_linear_equalizer_2_switches`. This is present in the selected drawio itself; PowerPoint rendering does not cause it.

The old candidate pools for the two equalizers contain 24 candidates each. Every candidate uses the all-signal-label fallback (rung 4), so changing the ranking cannot select a wired candidate that is absent. The selected 2-switch case reports requested `labels=[]`, `Lw=31`, `DCO=33`, and the 4-switch case reports `Lw=43`, `DCO=45`. The objective already counts the label burden. The recorded empty requested label set conceals the fallback's effective policy.

First-placement reproduction is in:

- `/workspace/n2s-cloud/visual-fallback-probe/cdb_wl_linear_equalizer_2_switches/trace.json`
- the same directory's `rung_0.drawio`, `rung_0.png`, through `rung_4.*`.

All four normal pitch rungs have `route_failed_nets=[]`, `final_failed=0`, and exactly one verification error: `UnattachedPin`, `MN03.s`. Rungs 0 through 3 already contain actual connected main paths. The fallback labels 19 nonrail source nets and passes. It is therefore incorrect to attribute this case to a lack of routing space or insufficient label penalties.

The unchanged prepared source contains `MN03 n3 vin2 n4 vgnd nmos ...`; `n4` occurs on no other terminal and is not in the formal interface. The source's right-hand branch is already asymmetric. The current producer creates only one routing terminal for this net, the router requires no connecting edge, and the saved drawing exposes an unnamed, bare pin. The extractor correctly rejects it. A circuit designer might suspect a source typo, but generation must retain `n4`, not replace it with `n3` or another visually plausible net from the official reference.

A no-code-change proof requested labels only on source degree-one names and retained actual interface glyphs. Both equalizers pass at rung 0 with **one emitted net label, `n4`**, `Lw=0`, `hard=0`, `visible_full=true`, and `visual_severe=0`:

| Case | Crossings | Bends | Actual emitted labels |
|---|---:|---:|---|
| 2 switches | 3 | 37 | one `n4` |
| 4 switches | 6 | 55 | one `n4` |

Files are `singleton_only.{drawio,png,json}` under the corresponding two case directories in `visual-fallback-probe`. The proof's requested set also included single-pin clock formal names because an initial diagnostic compared `PortDecl` objects with strings; `label_port=keep` retained those as ports, and they emitted no additional labels. The production fix and its tests must use port `.name` correctly and name only the internal singleton. The reproduction is evidence of the geometric remedy, not itself the production implementation.

Other visual defects are separate: the TIA is wired but has device-center aspect ratio about 15.6 and an excessively tall image. The switched-capacitor filter has an old rung-5 fallback with `Lw=143`, a 12600-by-1340 SVG, and only two evaluated unique candidates before the time limit. Neither can be declared visually acceptable just because pin, attribute, and native-graph checks pass.

## Producer patch specification (Sol implementation)

Own only `src/n2s/realize.py` and focused tests. Preserve R2 output behavior.

1. Apply only to R3. Build ordinary terminals, actual rails, and formal ports using the existing code.
2. Once requested label handling has completed, inspect the remaining **ordinary net routing entries**. Select only entries with exactly one actual device-pin terminal, whose source net is not a rail or a formal port. `Terminal.owner` identifies the actual pin. Do not infer eligibility from names such as `n4`, do not join similar names, and do not create a `role=port` glyph.
3. Place one existing visible net-label symbol using `_place_label`, preserving the source's literal net identity. Add its real `label_terminal` as the second terminal on the same ordinary route key. The router must draw the stub; no verifier-side binding or hidden sidecar may supply it.
4. Record `singleton_named_nets` separately from requested multi-pin label cuts. A one-pin named termination is not a teleport between disconnected components. If placement fails, record a diagnostic and leave the strict gate to reject the result. Do not downgrade `UnattachedPin` globally.
5. Guard against unusual caller configurations that leave a formal port unresolved. Adding a name label must not conceal loss of a required interface glyph.

Meaningful tests: source singleton on different terminal roles (MOS d/g/s, explicit bulk or a passive terminal), unchanged adjacent multi-pin nets, formal one-pin port preserved, rail handling preserved, source net with punctuation preserved, R2 control unchanged. On a saved valid output, delete the visible singleton label or its required wire and confirm failure; mutate its name or connect it to a nearby different net and confirm failure. The exact native failure code may differ, but passing the original named pin mapping after the mutation is prohibited. If a label and pin happen to share the same physical point, removing a redundant wire alone is not a valid disconnection negative; choose a genuinely separated pin and terminal.

Actual-case acceptance: rerun 2- and 4-switch equalizers with the existing source preparation and a bounded target-1 search. Both must yield a normal pitch rung, only the source singleton named termination, and complete saved-file/native pin, value/model/parameter, graph, ordered-boundary, and name-bound checks. Capture the PNGs and confirm the main paths are actually wires. Source hashes, instance names, all pins, and declared ports must be unchanged. The source-reference discrepancy remains recorded.

## Diagnostics patch specification (independent Sol change)

Own `probe/m3/drawing.py` plus minimal consumers in `search.py` and `unique_search.py`; do not alter acceptance or scoring in this patch.

Add a compact trace for each real realization attempt:

- attempt index and actual pitch; normal pitch, all-signal-label, or all-signal-plus-rail-label mode;
- requested label names and the label names passed to this realization;
- realized label policy names after rollbacks, plus separate singleton terminations;
- verified flag and structured rejection codes/details;
- route failed nets and route statistics;
- the selected attempt index, fallback kind, and explicit success/failure.

Attach the trace to the returned schematic's metadata and copy it into the selected search row. The legacy `rung=6` means total failure while the returned image is the last normal-pitch drawing; it is not an actual seventh realization. Record the true returned attempt and the terminal outcome separately. Do not accidentally return the last fallback on total failure merely to simplify the trace.

Keep compatibility fields such as `labels` as requested values, but add unambiguous `requested_label_nets`, `realization_label_nets`, `singleton_named_nets`, and `emitted_net_label_counts`. Derive emitted counts from the serialized/read-back drawing. Do not call policy metadata an independently observed physical-connectivity measurement.

`UniquePool` currently calculates effective labels as requested-minus-rollback. For fallback this is false. Use the actual realization policy names in actual-output deduplication and logs. Keep attempts and deadlines bounded. Candidate-count metrics must distinguish evaluated unique outputs, electrically valid outputs, normal-pitch outputs, and visually admissible outputs; 24 unique fallback drawings must not be reported as 24 readable candidates. Add controlled small tests for normal success, rejection followed by label fallback, all-attempt failure, and rollback, and verify no geometry changes from diagnostics alone.

## Delivery and no-regression boundaries

Maintain independent statuses:

- source preparation and provenance;
- saved drawing electrical fidelity;
- native-tool structural fidelity;
- readability/official-image comparison;
- numerical simulation applicability and result.

`visible_full` means visible attributes satisfy the existing text/ownership checks; it is not a claim that a human can follow the circuit. A dedicated visual disposition must be set from the actual final pixels. All-label fallback, an untraceable main signal path, or unreadable scaling in the slide is `needs_visual_work`, even if structural validation passes. A source-reference topology conflict remains `source_reference_mismatch`, even after its faithful source drawing improves.

For this amendment, do not introduce a universal hard threshold for labels or aspect ratio from just three examples. Legitimate rail, bias, clock, and cross-sheet labels exist. A future generic physical-connectivity measure should group the actual saved geometry before global label-name union, then report per source net how many physical components contain its device terminals. A one-terminal named net has no cut; a rail is separate; legitimate explicitly requested remote nets are reported separately. Deleting ordinary labels to compute connectivity must not delete formal port glyphs or modify circuit extraction. This metric complements rather than replaces electrical validation and final-pixel review.

A bounded completion pass is:

1. Land and review the singleton producer fix, then diagnostics; preserve pre-fix records.
2. Reproduce both equalizers and the filter using identical prepared source hashes; investigate any remaining fallback from the actual per-rung rejection trace.
3. Rerun the 32 previously generated eligible cases under the same generation budget/profile and validate every saved final artifact and native bundle. Existing blocked source/PDK cases remain blocked; do not invent defaults to improve the count.
4. Compare the prior and new per-ID matrix: source hashes/pins/values/ports invariant, previously passing structural checks retained, true returned/exported drawio identical to the selected artifact, fallback count and actual label cuts reported. Avoid hand-written totals; derive them from reports.
5. Review final generated pixels for every eligible case; specifically compare the two equalizers, filter, and tall TIA at actual three-column slide scale. Improve bounded placement choices where real candidates permit it. If no acceptable candidate exists, label that case's visual limitation in the deck and outstanding-work ledger, rather than presenting structural green as visual completion.
6. Regenerate the three-column deck from the exact validated current artifacts; retain the original 39 rows and explicit missing/blocked/mismatch statuses. Native structural tools and any surrogate numerical checks remain separate from unavailable PDK signoff.

## Separate HVT model-authority decision

The fixed ALIGN tree contains several mock-PDK `.model PCH_HVT pmos` / `.model NCH_HVT nmos` definitions. Agreement in spelling and nominal kind does not prove that the unbound `gate_driver` source intended any of those libraries. Preserve the evidence as candidate structural schemas, with paths and hashes. Without an authoritative original include/library binding or equivalent source provenance, keep the input's model authority unresolved; do not import defaults, claim source-faithful primitive pin semantics from an unrelated mock library, or count a mock-PDK run as target-PDK signoff.

## Switched-capacitor filter: second confirmed producer defect (A040)

The bounded first-placement, rung-0 replay finished and is recorded in `/workspace/n2s-cloud/visual-fallback-probe/cdb_lfa_switched_capacitor_filter/{trace.json,rung_0.drawio}`. It has 76 devices, 122 crossings, 280 bends, `route_failed_nets=['0']`, and two routing failures. The exact rejected pins are `xi3/xi6_tg/m0.g`, `v7.n`, and `v8.n`.

The first is a source singleton: `xi3/d_dd` connects only to that gate and is addressed by the singleton fix. `vbias_cm` also has one source device terminal, but is already displayed as an inferred boundary terminal; the algorithm must inspect remaining physical terminals, not blindly label every degree-one source name.

The other two are real rail-placement failures. Both voltage sources have `flipV=True`, so their negative zero pins escape upwards. `_place_rail` checks a proposed symbol against the **old** blocked cells but does not check whether the new symbol itself blocks its source pin's required first escape step. For `v8.n`, the original pin is `(120,720)`; the chosen ground symbol has bounding box `(110,690,130,710)` and terminal `(120,690)`. The device's first routing step `(120,710)` is covered by the newly committed ground symbol. Thus the source pin cannot enter the router at all. The fallback labels the ground symbol but leaves the voltage-source pin unattached. This is not a reason to change voltage-source polarity, rename ground, or relax verification.

A tiny replay using only the actual `vsrc` symbol, `flipV=True`, its existing blocked body/text, and `_place_rail(..., ring=False, text='')` reproduces the same blockage in milliseconds after imports. Its record is `rail_escape_tiny.json` in the case probe directory. Equivalent synthetic coordinates are `Inst(..., LIB['vsrc'], x=100, y=720, flipV=True)` and `Terminal('0', (12,72), 'U', ...)` on the 10-pixel grid.

Minimal R3 correction: before committing either a straight-stub or ring candidate, calculate the candidate's symbol-body and label obstruction with the same `_block_inst` / `_block_box` rules that routing will use. Allow its actual terminal cell as the existing commit path does. Reject a candidate that covers the source terminal's required first escape cell, then continue to the existing farther-distance, label, or ring choices. Preserve R2 and the rail's actual shape, visible identity, and electrical meaning. Do not reject every wrong-facing rail indiscriminately: a farther or offset candidate may have a valid detour.

Focused positive/negative coverage should include upward escape to a ground glyph, downward escape to a supply glyph, horizontal side escapes, and normal-facing placements that previously worked, with named rail text included. Verify that a valid direct terminal contact is not falsely rejected by counting the candidate's own terminal as an obstruction. A real post-fix filter replay must determine whether other routing or composition limitations remain; this first-placement result does not establish that all four pitch rungs had identical rejection causes, or that these two changes alone produce a readable 76-device layout.
