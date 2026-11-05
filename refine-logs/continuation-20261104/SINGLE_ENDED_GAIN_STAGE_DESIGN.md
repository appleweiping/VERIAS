# A106 — a source-defined common-source second stage beside its driver

2026-11-04, Astra design; same-family/provisional. Separate amendment approved
by the parent under the user's existing scope, frozen before implementation.
Execute only after A105's actual pilot/source validation is complete. No tests,
routing or new generation were performed for this design. Preserve a0e93d9b,
all143 pages and the completed24-candidate run.

## Actual cause, distinct from A105

`cdb_tb_single_ended_ota_testbench_2s_ota` has six real declared ports and one
correctly recognized output, vout. The current source/official ten-device drawing
is already admitted, with36 ordered roles. There is no missing-interface issue.
Source and official rasters were viewed: the official places the common-source
second stage beside the input, with a short interstage compensation connection;
the current drawing puts that stage and RC network below the input with long
return wires. The issue is visible even though it has zero crossings and no
automatic visibility findings. More detail pages cannot correct that organization.

Current saved intent: S1(output)={m6,m7,r0}, S2(input)={m3,m5,m1,m0,m2},
S3(bias)={m4}; pairs only m0/m1 and m2/m3; axis_groups only [[S2]]. The side_out
logic in `src/n2s/intent.py:rule_intent` visits paired multi-stage axes and requires
own_input_pair. Thus S1 cannot be considered at all, and its one PMOS/one NMOS is
not a same-kind differential input pair. The only relative constraint is S3
left_of S1. There is no S1 right_of S2 constraint. The selected common0 index7
has DCO2.35, versus proxy0 index2 at2.4, both with zero crossings; the chosen
below-input arrangement violates no encoded stage relation. Do not tune weights
or blame selection before repairing this missing source-supported convention.

Actual current m7/m6 are at y620/y980, r0 at y820, with x range overlapping the
input stage at y80..500. c0 at y640 is a design-level relation device. The existing
vendored decomposition intentionally treats bridging capacitors as relations;
`probe/m3/place.py:compose` already places such devices between the blocks they
join. Reuse that mechanism, not a new compensation template or vendor edit.

Bound evidence:

- Packaged original `inputs/cdb_tb_single_ended_ota_testbench_2s_ota/2s_ota.sp`:
  SHA256 `45f3d6619ba4d4349333b57a06e6f34aafef6d828684914e77e7833a842b0f31`.
- Official `2s_ota.png`:
  `5d0a980f0429fc9c3be63819885f21865a7d17e611b5f9d3ee47ca61c7f8feb5`.
- Packaged actual `generated/schematic.drawio`:
  `46334189db4aa6fd80094b818fa128794dafd7d9496eaf628a5cab662452d8c9`.
- Existing continuation search SHA256
  `3b0cfdddc67077dc956b31f345875358b5be9e5c086fc4e2cf2e750e62b2ff2f`:
  target24 reached,111.275s, selected7 common0, X0/Lw0/B27/WL5730.
- Read-only trace: `continuation/next-goal-triage-01/two-stage-ota-cause/DIAGNOSIS.json`.

## Conservative recognition, explicit opt-in

Use a separate default-false R3/r5 option, e.g.
`single_ended_gain_stage=False`, forwarded by the shared arm/runner after A105
freezes. It must not change A105 eligibility, global port inference, default R7
flags, source parser or frozen R2. Implement this as a separate helper near the
existing intent rules. Recompute evidence from the actual source/context each
call. Decline without changing the old intent if any condition is ambiguous.

1. Require a source-declared interface with exactly one current signal-output
   formal and two distinct nonrail read-only formal nets feeding an actual
   same-kind differential pair in an existing driver stage. The pair's source
   node is common and nonrail. Do not use a case ID, literal names, an image or
   nominal device sizes as recognition evidence. This amendment does not infer
   ports in a whole deck.
2. At that output, active device incidences must be exactly one PMOS D and one
   NMOS D in the same existing non-input stage, with distinct gate nets and
   source pins on the existing respective high/low rails. Preserve actual bulk
   pins independently; no implied source/body repair. The output must not gate
   another active device or feed an unknown active path.
3. Exactly one of those two output devices is a demonstrated bias-mirror load:
   an actual same-kind diode-connected reference outside the output stage has
   D=G equal to the load's G and matching S/B net identities. The other device's
   G is a channel-drain node of one unique, distinct driver stage containing
   the input pair. Reject two possible bias assignments, a same-gate CMOS
   inverter, a missing diode reference, extra signal-driven output incidence
   or ambiguous driver stage. Do not infer bias merely from an `ibias` spelling.
4. Require one explicit two-terminal compensation path from that driver's output
   node to the final output: either one capacitor, or one capacitor and one
   resistor joined by a private degree-two internal node. Every intermediate
   incidence must be accounted for and must not be a formal/rail node. For the
   actual case it is c0(net3,net2), r0(net2,vout); r0's existing membership in S1
   and c0's relation-device ownership stay unchanged. Allow either physical
   p/n orientation while preserving source pin roles; do not invent C/R values,
   remove the path or treat arbitrary feedback as compensation. An extra branch
   or unsupported device makes this narrow inference decline.
5. Require no active reverse link from the output stage to the driver stage and
   no other unclassified signal path between them. Preserve shared rails and
   the demonstrated bias network. This only establishes a placement convention;
   it is not an analog stability/gain/model-validation claim.

For this source, the uniquely classified gain device is m7, bias load m6,
diode reference m4, driver node net3, driver stage S2 and output stage S1.

## Reuse existing placement and selection contracts

Append only the source-supported `S1 right_of S2` relation. If needed, add S1 as
its own singleton axis group without inventing a pair; remove no unrelated
pair/axis/bias relation. Merge the pair (S1,S2) into the existing
`ctx._r7_side_stages` convention list even when latch_side is empty. This is an
explicitly authorized new path: the current list is populated only by latch-side
recognition, which does not describe this circuit.

Existing `DesignerPool.select_designer/stages_beside` then prefers the actual
side-by-side drawing only when it is as sound under verification, hard defects,
severe visibility and representation priority. Keep its key and objective weights
unchanged. If no actual candidate satisfies the relation and overlapping vertical
extent, retain the normal selection but report this convention as unfulfilled;
do not claim the layout issue solved from intent alone.

Use the existing compiled intent_flat, current leaf solver, relation-capacitor
placement, routing and source-preserving annotation/native pipeline. No new
coordinates, forced individual device positions, passive regrouping or added
named-wire cuts are part of the first implementation. A bad actual passive
placement after this change would require its own measured cause; do not
preemptively add a template or broaden the vendor decomposition.

Record the actual output pair and pin incidences, gain/load/reference roles,
driver-stage membership, compensation path and apply/decline reason. No new
general provenance subsystem is needed. Source, interface, params/models and
all old source sizing-context limitations remain unchanged.

## Development protocol and acceptance

Run this only after the A105 patch freezes and its result is preserved. Capture
default/off and eligible source-only context before editing; verify no source
mutation and no effect on the A105 whole-deck comparator, one-stage5T OTA, a
declared inverter, a multioutput/latch cell, or R2. A broken diode reference,
extra compensation branch, extra output reader, ambiguous gain assignment and
same-gate output pair must decline. Internal-name/instance-order transformations
should preserve recognition up to mapping; they are metamorphic controls, not
independent circuits.

Register one fresh **target4 unique /64 attempts /180 seconds, seed0** development
pilot with rules+r5+r7, review_wired/bbox and unchanged proposal order. Do not add
allowance to the old24, reset time after a failed attempt, run all55 or rerun
frozen NSX. Reuse the existing source registry and placeholder parameter context;
no new numerical benchmark is justified by this layout repair.

Before adoption require:

- Actual saved and native10 devices/36 roles/full attrs/references; exact six
  formal ports in original order, unchanged source/context hashes, zero hard/
  severe/warning visibility findings and complete valid node annotations.
- Actual output stage devices strictly to the right of the input-stage devices,
  with vertical extents overlapping; the gain/load stack remains connected to
  vout. Source-defined c0/r0 form a readable direct bridge between the actual
  driver and output, not a long return path below both stages. All ten devices
  and the full symbolic parameter text/context remain visible in the supplied
  overview/detail views; no hidden source simplification.
- No new wire-replacement label cuts or all-label fallback. Report source-circuit
  bounding box/aspect separately from the long parameter-card box, plus X/B/WL,
  stage extents and text scale. X0 is the current baseline; any new crossings
  require explicit actual-image tradeoff review and cannot silently be called
  an unqualified improvement. The old taller arrangement is not accepted merely
  because another metric improves.
- A source-aware pixel review of the final saved raster against the official
  functional arrangement, followed by existing DF as a diagnostic only. Never
  use image coordinates/DF for generating or selecting the candidate.
- Actual saved/native negative controls preserve rejection of the wrong gain
  gate, wrong RC endpoint, changed parameter/model and missing formal terminal.

For bounded transfer, independently author and hash-freeze one synthetic
polarity-dual two-stage OTA (NMOS common-source stage with an actual PMOS mirror
load and a single compensation C) before examining its new drawing. Keep its
real source roles, model/parameter declarations and exact boundary explicit.
One first compiled-intent candidate with actual saved/native verification tests
the same cause; it is a synthetic engineering control, not foundry evidence or
a new blinded corpus result. Default and declined paths remain byte-identical.

Implementation must be sequential with A105 because both touch intent and the
arm builder. The same Sol owner may proceed after A105's actual pilot and source
validation complete. This authorization covers only the bounded implementation
and pilot above; no original-source edits, historical-result replacement, test
relaxation, extra search allowance or wider layout campaign is included.
