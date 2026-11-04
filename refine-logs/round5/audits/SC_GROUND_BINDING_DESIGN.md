# A042: mixed ground representation falsely rejected by file binding

Astra major-design diagnosis; same-family / provisional. This is a verifier semantic correction with independent saved-geometry evidence, not a waiver of connectivity checks or a change to the ALIGN source.

## Exact current evidence

One bounded current-code first-placement run used seed 0, `rung0=True`, `tree_heuristic='tree_l1'`, `label_port='keep'`, and `port_bar=True`. It finished in 137.03 seconds. No other candidates, proxy stream, pitch rungs, or full search were started by this diagnostic.

Artifacts:

- `/workspace/n2s-cloud/visual-fallback-probe/cdb_lfa_switched_capacitor_filter/after_guards_tree_l1_rung0/schematic.drawio`
- the same directory's `report.json`, `placement.json`, and `incidence.json`.

The actual drawing has zero failed route terminals, zero extraction issues, and all 254 source device pins covered exactly. Comparing source-net incidence partitions to the independently extracted drawing yields **no source-net splits and no source-net merges**. All previous unattached-pin defects are gone. The sole rejection is `NoCorrespondence`, detail `fast`.

The same saved file through `binding._build` instead creates two drawn networks whose canonical visible name is `0`:

| Binding component | Actual representation | Device terminals |
|---|---|---:|
| `#1` | 22 ordinary textless ground glyphs | 22, including corrected `v7.n` and `v8.n` |
| `#17` | explicit literal `0` labels | 17 MOS bulk terminals |

The source has one node `0`. `extract_drawn` and canonical extraction already correctly treat both visible forms as this same node. The name-bound verifier therefore disagrees with its own rail semantics and the independent extractor, despite the correct actual pin partition.

The implementation is explicit: `_build` binds a blank ground glyph to `('textless','gnd')` and a literal label to `('name','0')`. After the strict resolver returns `0`, it adds `0` to the former component's name set but does not union the two identities. Its docstring calls this an intentionally preserved conservative false alarm from the old I2 prototype and says it was absent in the 3,693 published drawings. This newly exercised case exposes that limitation.

This also explains two otherwise misleading observations. The all-rail-label fallback removes the textless representation, so only the `name` identity remains and the case passes. Conversely, the earlier pre-guard rung-0 drawing accidentally connected a cleanup `0` label to each of the failed ground glyphs at v7/v8. That physical bridge joined the two identity classes and masked this verifier defect while the actual source pins remained unattached. Removing only those two old cleanup labels (`lab36`, `lab37`) recreates two `0` groups, recorded in `remove_accidental_label_bridges.json` one directory above.

This is not an implied-bulk ambiguity: the source's five distinct rails force four-pin MOS symbols. Nor is it a PDK/model error, an isomorphism timeout, or a reason to replace the source topology from the official image.

## Minimal correct change

Within strict `_build` processing, after the existing `railspec.resolve` callback has returned a nonempty unambiguous canonical name (not an Issue), union `('textless', glyph)` with `('name', resolved_key)`. This applies the meaning of the actual typed glyph and, where required, its declared and visibly shown alias. It does not use a source device-pin map to recover missing connectivity.

Keep the existing errors for ambiguous/unresolved supply glyphs, invalid alias cells, unknown names, symbol/role conflicts, and device-pin mismatches. A textless ground defaults to literal node `0`; it must not merge `vss`, `agnd`, or any similar-looking ground name without an already authorized explicit alias. A name label never becomes a formal port or rail glyph. Boundary and native checks stay unchanged.

Preserve the legacy `policy.ground_glyph='single_ground'` comparison branch. That historical policy can guess a ground identity from the source's sole ground-like net, so it is not the strict resolver contract and should not gain a new union under this amendment. A private `_build` keyword selected by the existing policy is sufficient; no new public configuration or CLI is needed. Both `_build` call sites in `verify_file` must use the same policy condition. R2 rendering and old comparison behavior stay frozen.

Update the old conservative-false-alarm docstring and record the amendment. Do not normalize every producer glyph into a visible `0` merely to bypass the verifier, and do not return to all-signal labels.

## Acceptance

Use the exact current saved normal drawing above as the main positive artifact: verification should pass after the semantic correction without rerouting or changing a single geometric cell. Run the real native export/graph/name-bound/ordered-boundary checks on that same file. A fresh amended generation can then stop at its real first verified normal rung, with ordinary wired signal paths.

Small tests should cover mixed textless ground and explicit `0` labels; an authorized declared-and-shown global alias; an unresolved textless supply; a missing/wrong alias; separate `0`, `vss`, and `agnd`; and the unchanged historical single-ground comparison behavior. Mutating a bulk label from `0` to another existing net, moving a terminal label off its wire, deleting a required actual connection, or merely adding a source-side alias without the required visible alias cell must still fail where applicable. Mutation negatives must change actual electrical meaning, not remove a geometrically redundant contact.

Keep three conclusions separate: the current normal drawing's source pin partition is exact; the binding defect is corrected only by applying the strict glyph/name semantics; and the 76-device layout's readability still needs inspection at the final slide scale. Electrical validation does not certify visual quality. No surrogate or native structural check is target-PDK numerical signoff.
