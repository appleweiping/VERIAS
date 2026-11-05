# A107 — opt-in final-artifact caption placement at actual obstacle edges

2026-11-04. Astra same-family/provisional. Frozen design before implementation;
the parent authorized this bounded correction under the existing user goal.
No layout search, source change, visibility relaxation or score change is added.

## Actual cause and feasibility

The A105 comparator pilot reached4 unique candidates in62.838s, selected the
existing intent_flat proposal and passed actual22-device/88-role native fidelity.
Its functional stages are now side by side and crossings fell32 to22. It remains
failed for delivery because M8/M10 each have three severe G4 caption findings.
Both captions are closer to a real junction dot than to their owning device.

The original A097 pass and its24 body-relative anchors cannot repair either
caption. An explicit in-memory repeat confirmed6 severe before/after with no
changes. Separate horizontal shifts of +/-2,4,6,8,10,12px also all fail. These
diagnostics are preserved; a duplicate executor call overwrote one JSON receipt,
documented in caption-diagnostic-01/ASTRA_DIAGNOSTIC_ORIGIN_NOTE.md. No failed
attempt is a successful correction or a new independent trial.

The caption executor then derived, without rendering or modifying a file, two
legal positions from actual box edges. Receipt:
`continuation/caption-executor-A105-edge-diagnostic-01/DIAGNOSTIC.json`.
Input actual presentation SHA256
`4b9ff54b90f2c39cc164ecf14f536a0d39581ed77b5601fe21d1e16d0ce9d3bf`.

- M8: owner(1240,250,1280,310), dot16(1237,327,1243,333).
  Caption(1151.6,294,1238,337.2) -> (1153.6,279.8,1240,323), dx=2,dy=-14.2.
- M10: owner(1360,250,1400,310), dot15(1397,327,1403,333).
  Caption(1402,294,1488.4,337.2) -> (1400,279.8,1486.4,323), dx=-2,dy=-14.2.

The caption's nearest side touches its owner's bounding-box boundary, with no
positive-area body overlap. Its bottom is the foreign dot's top minus existing
OWN_MARGIN_PX=4. The full unchanged G1–G6 checker finds all target lines clean,
no new reason on another text cell, and sequentially both yield0 severe/0 warning.
The existing 1px wire-clearance convention is unchanged: first-line shrunken top
is280.8, beyond the gate wire y280. This is a finite two-dimensional sampling gap
in A097, not permission to change margins or shrink fonts. Actual serialization,
native checks and pixel review remain unperformed at this design checkpoint.

## Minimal optional producer API

Only extend the existing text-refinement helper in realize.py and focused tests.
Use an explicit default-false keyword, e.g. edge_fallback=False, and require an
explicit R3 profile context when it is true. Saved readback may have only
header n2s_version=3, not meta.profile; do not silently infer an R3 execution
profile from an ambient environment or misread a missing key as R2. An explicit
R2 request cannot enter the new branch. Legacy callers remain exactly unchanged.

Keep the existing vertical pass,24 body-anchor order, acceptance policy and
successful results. The extra branch runs only after those passes, only when
explicitly requested, and only for a multiline actual device caption still
having G4 findings. Do not move already successful captions or target plain
net labels, ports, annotations or single-line text. Do not enable this in the
default drawing/search path or add a new R7 flag at this stage.

For each eligible caption, use its actual owner rectangle O, current whole-text
box(width w,height h), and foreign body boxes causing the current G4 ownership
test to fail. Sort offending boxes deterministically by rect_distance to the
current caption, geometry and ID; consider at most4, recording a cap if more.
No completeness claim is made when capped. The full scene remains in every test.

For each considered foreign rectangle B propose at most8 positions:

1. Put text.right=O.left or text.left=O.right; combine each with
   text.bottom=B.top-OWN_MARGIN_PX or text.top=B.bottom+OWN_MARGIN_PX.
2. Put text.bottom=O.top or text.top=O.bottom; combine each with
   text.right=B.left-OWN_MARGIN_PX or text.left=B.right+OWN_MARGIN_PX.

Deduplicate coordinates. This bounds the extra class to32 proposals per caption,
derived entirely from current geometry and the existing margin constant. Use a
fixed order and the existing deterministic score/improvement policy, never case
names, hardcoded device coordinates, net names, image positions or a grid sweep.
Do not quantize in a direction that violates the existing margin; actual writer
roundtrip and checker decide validity, not arithmetic tolerance exemptions.

Each accepted proposal must clear every target-line reason, strictly improve the
existing full-scene severity score, and add no reason to any other text line.
Use the same G1–G6, ownership-distance limit, wire tolerance, font and contrast.
Serialize actual offset attrs through the existing writer and recheck that scene
before committing the change. Consider later captions against the updated scene.
If no legal proposal exists, retain the failure without moving physical geometry.

Record per-caption current G4 blockers, considered/capped count, actual tested
proposal count, edge formula, offsets, before/after issues, serialized recheck
and accepted/declined result. Default calls must not acquire new metadata fields.

## Exact selected-artifact continuation

Preserve the failed A105 run and all4 candidate files/scores/budget receipts.
Create a separately named final-artifact derivative of its exact selected and
presentation lineage. Do not reroute, solve a new placement, normalize/mirror the
diagram again or pick a different candidate. Reuse the explicit text-only helper
once; use the fresh final saved bytes for every acceptance check.

Only the device text x/y offsets may change. Bind parent/result hashes and verify
all bodies, physical pins, orientation, pin maps, wire polylines, junction dots,
typed boundaries, label strings, complete non-offset attrs, source/context cards
and annotations unchanged. Prefer applying the writer-computed offset fields to
the exact XML instead of reconstituting an unrelated diagram. Any reserialization
must demonstrate the same complete invariant; do not discard unrecognized text or
context. The existing failed body-tie redraw is not part of this derivative.

Fresh evaluate/reverify, annotation/presentation checks and actual native
physical/inventory/name/pin/full-attribute/boundary verification are mandatory.
The actual declared status stays not_declared, with the observed five typed
terminals preserved. A text-only improvement is not a new search winner: old
candidate DCO/severity remains historical; new final-artifact metrics are separate.

Finally render the actual saved derivative and inspect the two caption/device
regions at native resolution and a readable enlarged view. Body-box contact
could put real font ink against a pin/stroke despite a box-based pass. Require
clear actual ink and unambiguous ownership, complete text and no change to the
source labels. If this pixel check fails, preserve the derivative as failed and
report the remaining spatial cause; do not add a display waiver.

## Focused controls and limits

- Actual M8/M10 geometry succeeds only under the explicit option; default/old24
  behavior remains the recorded failure. Apply the two fixes sequentially and
  prove no transferred text issue.
- A mirrored synthetic box/obstacle fixture and a top/bottom orientation exercise
  the same edge formulas, with all physical geometry/strings unchanged.
- Existing A097 success stays unchanged; R2, disabled option, no-G4 and single-line
  cases preserve prior behavior. Dense/blocked scenes remain failed.
- A proposal that clears G4 but intersects a wire/symbol, exceeds ownership range
  or harms another caption must fail. Actual serialized offsets and roundtrip
  text boxes must match the checked proposal; mutate an offset into a collision
  to show the visible gate still rejects it.
- Source parameter/model/pin or typed-port mutations must still fail the ordinary
  saved/native gates. No verifier edit is authorized by A107.

This fixes only the demonstrated caption sampling gap. The new comparator still
has22 crossings and possible final-inverter alignment differences from the
official picture. Report those residuals separately; neither coarse-stage
ordering nor zero text findings establishes exact official layout. The possible
pre-normalization DCO/direction discrepancy is also separate and must not override
actual saved geometry. A106 implementation and future benchmark planning retain
their own scopes and evidence.
