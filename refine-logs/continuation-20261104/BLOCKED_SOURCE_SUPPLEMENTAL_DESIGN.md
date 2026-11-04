# Remaining source blockers and bounded supplemental evidence

2026-11-04, Astra design, **same-family / provisional**. Read-only review of actual original sources, their official images, the existing annotations, strict preparation, and the pinned ALIGN declaration audit. No source, registry, campaign state or framework code was changed. ARIS claim/evidence separation is applied to this engineering continuation; no new paper or broad research stage is proposed.

## Decision

Keep the running strict-source 55-case profile unchanged: **47 admitted, 8 blocked**. The original PDK/model declarations have not been recovered for those eight. The bounded new opportunity is the two clocked-comparator reference records: their shared original Virtuoso image supports an explicit, case-scoped **official-image-supported structural schema** for the literal `pch_25` master. This is sufficient to propose a separate supplemental structural validation, after an independent check of the trace below. It does not establish an original foundry model, a voltage rating, numerical behavior or a general `pch_*` naming rule.

Recommend implementing that small supplement and including its actual saved/native results in the new deck when they pass. Preserve the strict-source blocked status beside the supplemental status. The other six records remain blocked in this amendment; their partial evidence is documented rather than broadened into an unsupported registry.

## 1. Clocked comparator: exact evidence chain

Official revision: `ALIGN-analoglayout/ALIGN-public@8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18`.

- Source path: `CircuitsDatabase/Sized_Netlists/Low_frequency_analog/Comparator_clocked/Netlist_comparator`, git blob `0b911fdaf2afac626a9479a34f4b71b3765a5226`.
- Local original: `data/align_pairs/cdb_lfa_comparator_clocked/Netlist_comparator`, SHA-256 `2244a92c1b938b25dde945b8719972ced2ec5cb234408285d1f6fc99a64aefa6` (CRLF archive).
- Local alternate copy: `data/align_pairs/cdb_lfa_comparator_clocked_alt/Netlist_comparator`, SHA-256 `8a58de8cd5162a172dce2fdba15a27532104e4fe1300d0b8d347c062a0eae2af` (LF). Read and compared: normalizing line endings makes the source texts identical. Preserve each raw hash rather than claiming raw-byte identity.
- Primary structural image: `data/align_pairs/cdb_lfa_comparator_clocked/Schematic.PNG`, 957×433 pixels; git blob `3e570de7e5dc2332d5cb51f5f7ef7be7fd663ccd`; actual local SHA-256 checked as `0feb37c127987d74291fd3e164edc9bc72ca0730a1d387b6275a2f1edcd83dc6`.
- Alternate concept image: `data/align_pairs/cdb_lfa_comparator_clocked_alt/image.PNG`, SHA-256 `5f94e1d1737b2a88d9fb07e4e98288351babb003528aee7b3f3b1ec790a9404a`. It corroborates the input-pair topology but omits body pins and instance names; it is **not** the authority for the missing body/ordered-pin schema. Both records may cite the primary image because their source identity and same-directory provenance are explicit.

Original physical lines 27–28, unchanged:

```spectre
M0 (net020 VINP net023 VDD) pch_25 l=20u w=400n m=1 nf=1
M1 (net021 VINN net023 VDD) pch_25 l=20u w=400n m=1 nf=1
```

Source positional indices below are **zero based within the four-node list**. Pixel coordinates are in the original primary image, x right and y down; they are approximate locators, not generation inputs. Existing annotation coordinates were used as locators and checked against the actual image. Suggested review regions (left, top, right, bottom): common input pair/tail `(185,35,490,225)`; M0 with incident connections `(185,105,320,225)`; M1 `(350,105,490,225)`. Preserve the original image unchanged; an optional zoom is only a review derivative.

| Device / source index | Literal source node | Physical role supported by the image | Image trace |
|---|---|---|---|
| M0 / 0 | `net020` | D | Lower M0 lead on x≈250.5, pin y≈190; its column reaches the source of known bare-PMOS M4 and branches to M10 and M11. This is the left input-pair drain component. |
| M0 / 1 | `VINP` | G | Left gate pin near `(213.5,162.5)`, stub from x≈195, explicit red `VINP`; the nearby cyan instance name is `M0`. |
| M0 / 2 | `net023` | S | Upper source lead rises from x≈250.5 to the common horizontal y≈116.5. That component also reaches M1's upper lead and the lower/drain lead of known bare-PMOS M3 at x≈333. |
| M0 / 3 | `VDD` | B | Separate side/body stub near y≈162.5, x≈256–260, with the explicit red `VDD` label above it. It is separate from the common-source component. |
| M1 / 0 | `net021` | D | Lower M1 lead at x≈425.5, pin y≈190; its column reaches the source of known bare-PMOS M2 and branches to M10 and M12. |
| M1 / 1 | `VINN` | G | Right gate pin near `(462,162.5)`, outward stub x≈468–481 with explicit red `VINN`; nearby cyan name `M1`. |
| M1 / 2 | `net023` | S | Upper lead on x≈425.5 joins the same horizontal y≈116.5 and the M3 drain junction at `(333,116)`. |
| M1 / 3 | `VDD` | B | Separate mirrored body stub near y≈162.5, x≈414–420, explicitly labelled `VDD`. |

The M0/M1 symbol polarity and source-lead convention can be checked against the visible PMOS glyphs and the same-image instances whose source text uses the explicit keyword `pmos`: M3 at line 24 (`D=net023`, `S=B=VDD`), M4 at line 23 (`S=net020`), and M2 at line 22 (`S=net021`). Do not infer D/S from being higher/lower in a drawing alone. The image's source arrows/glyph convention and these incident connections jointly support the ordered D/G/S/B interpretation. The thicker gate marking can be retained as a visual observation; it does **not** prove a 2.5 V rating or any oxide/model parameters.

The current annotation `data/align_pairs/annotations/cdb_lfa_comparator_clocked.json` records the same mapping, including body stubs, source direction and wire components. That is corroborating prior work, not the sole authority: it was written against Claude's normalized generation input, and its inferred type labels must not be accepted circularly without the original pixels/source trace. The primary image is sufficient for the narrow terminal/type interpretation; it shows no W/L, m or nf, so those attributes are preserved exclusively from the source. In particular, retain the unusual **`l=20u`**, not a guessed 20 nm correction.

## 2. Minimal supplemental implementation contract

Use an opt-in named profile such as `align_official_image_schema_v1`, in fresh preparation/output directories. Do not alter `align_bare_mos_4pin_v1`, the current strict manifest, the generic parser fallback, or the active 47-case run. The immutable descriptor contains the two approved source hashes, original official image hash, evidence region/trace, exact master `pch_25`, arity four, kind `pmos`, ordered roles `[d,g,s,b]`, and the scope `structural_only / image_adjudicated`. Store the review evidence outside generator layout inputs.

Only the primitive schema is supplied to the existing audited parsing/extraction/native machinery. Actual nodes, instance identity, attributes, cell scope, declaration status and parameter expressions still come from the unmodified source. Do not inject image coordinates, image-derived transistor sizes or image-derived source pin values. Do not infer a type from `pch` or `25`, accept another similarly named master, or register `pch_25` globally for unrelated decks. Reject a descriptor with a mismatched source/image hash or unsupported instance arity.

The source top is a whole-deck Spectre cell, with the NOR subcircuit explicitly defined. Its top interface is not a declared seven-port `.subckt`. Preserve that fact; do not copy the seven visible reference pins into a source formal header. Use the existing undeclared-interface plus actual saved typed-native-boundary validation. Retain the same preparation rules for hierarchy and full source scope as the strict profile; no arbitrary DUT cropping to reduce the case.

Reuse the descriptor when re-reading actual saved drawio/native text where schema context is necessary. Context authorizes interpretation of the actual literal master and its pin positions; it must never supply missing pins, device names, model names, parameter values or connectivity to an incomplete artifact. M0/M1 must retain a real B=VDD endpoint because their S=net023 is distinct; the body-tied symbol fallback is invalid for them.

First replay the two existing best Claude saved artifacts with this profile and current strict gates. If either fails a real saved-file contract, preserve that failure and use the current repaired framework for a bounded replacement; do not bypass it because the legacy certificate passed. Both reference records share one source circuit: reuse source preparation and electrical evidence when the actual artifact hash is identical, but keep the two official-image comparisons distinct. Record actual search targets/time and stop reasons; no unrun best-of-24 claim.

Required acceptance/negative checks:

1. Positive: source trace remains complete; literal models and all original attributes survive; actual saved extraction plus native structure/name-bound/ordered-pin/full-attribute/boundary gates pass using the same explicit schema authority.
2. Change the descriptor's source or image hash, master (`pch_26`), or four-pin signature: reject admission. A new unrelated source using `pch_25` does not inherit approval.
3. Mutate actual saved M0/M1 G, D/S or B connection: reject literal pin fidelity. In particular B→net023 must fail even if a topology matcher permits a D/S symmetry or the MOS still looks plausible.
4. Remove the physical bulk endpoint or replace its real connection with hidden `n2s_b` text: reject. Change the actual model label or W/L/m/nf: reject; source metadata may not repair it.
5. Delete/reorder an actual typed boundary terminal or substitute an ordinary net label: fail the existing boundary contract. Do not weaken the whole-deck `not_declared` distinction.
6. Keep simulation `not_simulatable / original_model_unavailable`. Do not add numerical `.model` defaults, an arbitrary 2.5 V supply, an HVT/BSIM substitute or a SKY130 port to make this profile numerical. If a native structural tool requires a type declaration, its provenance is the supplemental type schema, not a recovered foundry model, and it must not be used as numerical evidence.

Recommended deck wording: **“Strict source profile: blocked—original pch_25 declaration unavailable. Supplemental structure: [actual result], using official-image-supported PMOS D/G/S/B schema. Original-model simulation: unavailable.”** Show the literal original source and image alongside the actual final generated drawing. The alternative figure also has documented omitted bulks and M10 orientation differences; do not describe it as literal all-pin identity merely because its layout score is high.

## 3. The remaining six records

The pinned declaration audit `/workspace/n2s-cloud/REMAINING_PRIMITIVES_AUDIT.md` searched all 141 non-Unsized SPICE/model decks plus relevant ALIGN/PDK definitions, with 286 checked text files and hashes in `remaining-primitives-sources/sources.json`. The following conclusions were checked against actual source lines/images in this review.

| Record | Existing authoritative evidence | Decision for this bounded amendment |
|---|---|---|
| `cdb_pm_gate_driver_dldo` | Exact official MockPDK `PCH_HVT` derives from PMOS D/G/S/B. The actual source M5 line 20 is four nodes `(Dout Din Vdd Vdd)`. The official bitmap shows a PMOS in the shared-input inverter branch. | Keep strict blocked. The source does not select that MockPDK; no model default may be imported. A later explicit supplemental type-context review could cover M5, but its source binding is an added context, not recovered. The bitmap has no names, and two other NMOS stacks are explicitly ambiguous in the existing annotation, so no full named-image equality claim. |
| `cdb_pm_charge_pump` | Official screenshot has named M4/M9 and five capacitor symbols; official mock HVT types exist. Source uses five **two-terminal** `mimcap` calls and HVT MOS. | Keep blocked here. It is a possible future image-supported structural case, but needs its own seven-device trace plus a faithful master/geometry-parameter/native representation; a capacitor symbol does not supply numerical C from `lt/wt`. Do not let this context silently authorize the RF **three-terminal** `mimcap`. |
| `cdb_rf_bandpass_filter` | Official concept drawing shows tank/varactors and abstracted capacitor bank. Original source has three-node `resistor`, `mimcap`, `moscap`; testbench has `MODEL_PATH`. | Blocked. The image hides extra pins and much of the bank. It does not prove missing terminal roles or model/geometry semantics. |
| `cdb_rf_mixer` | Source includes two-terminal geometry-based `resistor` and three-terminal `mimcap`. Image omits 27 of 39 historical kept-view devices and differs in RF− coupling/output/bias scope. | Blocked. Even a separately documented two-terminal resistor schema would not resolve the MIM third terminal or original resistance; concept image cannot reconstruct the omitted source. |
| `cdb_rf_lna` | Three-terminal resistor/MIM/ind calls; concept image explicitly omits body/extra terminals, input inductor and source-follower/output circuitry. | Blocked. The official base IND/RES definitions are two-terminal and do not supply the extra role. |
| `cdb_rf_oscillator` | Four-node `ind` at original line 85, plus three-node passives. Concept image shows a center tap connected to a supply tee. | Blocked. The visible center tap can support one role hypothesis but the remaining unseen terminal is not thereby proven to be a substrate. Other passive schemas remain unresolved. |

Existing annotations sometimes call unseen third/fourth terminals `b`/`ct`. Those labels came from the old generic schema; when the terminal is absent from the image and no original declaration exists, they are assumptions rather than new authoritative evidence. Do not use the annotation's resulting type names to justify the same parser fallback that created them. An opaque all-positional-pin review diagram could preserve such unknown calls, but it would be a separately labelled representation, not a typed electrical/model pass, and is unnecessary for this small amendment.

## 4. Official-layout obligation: what remains

Reuse the existing 55 annotations and their adjudication notes. Do not redo their full coordinate annotation. They are useful quantitative comparison evidence, but **DF is not an electrical or pixel-readability certificate**: `src/n2s/designer_fidelity.py` averages defined order/grouping/mirror/port-side/label terms and works with abstracted or omitted devices. It does not prove all source pins, readable sizes, absence of crossing ambiguity, or complete correspondence to a concept image. Some annotations openly record uncertain mappings and mismatched scope.

The minimum next step is a hash-bound visual review of the actual final deck/artifacts, with one overview plus readable zooms as needed for each of 55 records. For unchanged artifact/image hashes, reuse a prior actual image review when its scope and receipt exist; refresh every changed final artifact and every unreviewed page. Record, per case, (a) reference scope/abstractions/conflicts, (b) source device/terminal coverage from strict evidence, (c) visible readability defects in actual generated pixels and (d) the existing DF terms with coverage. A high DF must not hide a source conflict or unreadable wires.

Prioritize concrete flags: all-label fallbacks, very wide figures, body-final changes, ambiguous/omitted bulk pins, collapsed hierarchy, source/reference scope mismatch, known low-DF cases and the two supplemental comparator pages. A second independent workflow checks the new comparator type trace and any severe defect/ambiguous mapping claim; do not call two GPT workflows cross-family acceptance. Record image path/region, defect, severity, and action/status. Keep unresolved official-source contradictions visible rather than changing source connectivity to resemble a simplified drawing.

No new expensive 55-case search is needed for this review. The active campaign continues, the two supplemental comparator records run separately, and all blocked records remain in the delivery denominator.

## 5. Broader ngspice coverage of the 47 admitted artifacts

The real SKY130 M1 witness remains the primary new numerical extension. Do not run the old `r6_ngspice_check.py` across current artifacts and promote its `EQUIVALENT` strings into a new strict claim: its source-driven native/interface reconstruction, generic default models and text-hash substitutions belong to a historical diagnostic profile.

A small reusable additional path is reasonable **only as eligibility-driven, explicit diagnostic evidence**:

1. Produce a lightweight 47-record eligibility ledger from the already prepared source, verified actual saved artifact, actual native files, and available source-defined bench. No generation/search rerun. Each row records exact artifact/source/native hashes, model/parameter completeness and explicit reasons for `not_simulatable`.
2. Require actual **simulation-mode** xschem text from the same verified saved native bundle. If only LVS-mode text exists, netlist that bundle once in simulation mode; do not regenerate its circuit from the source or use source ports to repair the native header. Parse and check actual invocation form, full attributes, named pins and the existing boundary obligations before numerical comparison. The source side is the immutable strict-normalized source/DUT with its recorded scope, not `Circuit.to_spice()` as an unreviewed replacement oracle.
3. For a small eligible subset, declare one `diagnostic_generic` model/bench profile before inspecting results. Only already established primitive kinds may receive an explicit numerical model substitute; preserve literal source model identity in the trace and apply an auditable bijection to both sides if needed. Require resolved supported dimensions/multiplicity and explicit passive values; do not drop unsupported parameters, derive planar W from nfin, bind symbolic W/L to arbitrary defaults, convert geometric passives to invented values, or hash parameter text into electrical numbers. An actual authentic model can legitimately define its own defaults; arbitrary surrogate defaults cannot masquerade as missing source data.
4. Reuse the existing explicit `Testbench`/`sim_agree(models=...)` fail-closed path, with identical recorded stimulus/load/models/temperature, requested analyses, finite complete vector/axis checks, fixed tolerances and nontrivial observables. A source-provided complete bench is preferable. A newly designed bench is explicitly engineering context and does not become the original official operating condition. Whole-deck cases without a formal interface require a documented external bench binding, not an interface copied from the other side to force equality.
5. Include a real saved-file gate/bulk/value/connection mutation that both the strict structural gate and, where observable, numerical comparison reject. The unmodified actual native file is the positive. Missing models, unsupported cards, partial output, NaN, nonconvergence or no meaningful excitation fail or remain unsupported.

No need for a 47/47 surrogate target. Size-symbol templates, FinFET-only parameters without a compatible model, missing passive values and unresolved bench conditions stay `not_simulatable` with reasons. Stop after a small set of already eligible cases establishes the reusable path, or after documenting that none qualify without new assumptions. Keep actual numerical counts and scope separate from structural counts and original-PDK equivalence. This provides broader useful diagnostics without inventing original bindings or delaying the current deliverable for an artificial coverage number.
