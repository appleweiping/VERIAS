# Bounded multiline device-caption fallback

2026-11-04, Astra same-family/provisional design. No production files changed.
This responds to the actual gate-driver run, not a new layout campaign.

## Actual failure and cheap proof

Source-preserving gate-driver run 01 reached four candidates; selected normal
wired drawing passes ten devices/40 roles/all attributes/all ten physical bulks,
but M6's three text lines fail G4. The foreign body is **Dout junction dot4**, not
the output port. Exact saved file:
`/workspace/n2s-cloud/continuation/gate-driver-layout-pilot-01-export-01/schematic.drawio`
SHA256 `87a6d56270ca7ab0fc868a6c84eb679ee1a9c0730e998800935c50dad838d427`.

- M6 body `[320,280,360,340]`; text `[362,324,441.2,367.2]`.
- Dot4 `[357,347,363,353]`: text distance 0 versus own-body distance 2.
- Local Vdd rail `[380,280,400,300]` obstructs upward-only text movement.
- Current `realize._refine_device_text` tries only dy in ±2…±12. The three-line
  box is too tall for the local vertical interval between that rail and dot.
- The route preserves the text's centerline clearance but its generated junction
  body still competes with the caption. Moving a port is not the appropriate fix;
  deleting/reclassifying the dot or relaxing G4 would hide the actual contract.

I tested only 24 finite text-anchor alternatives in the existing saved scene,
with unchanged `display.check_lines`, no generation/routing or saved-file edit.
`M6_ALTERNATE_TEXT_ANCHORS.json` beside that file records every result. Aligning
the caption's right edge with the body's right edge and its bottom 2 px above
the body yields offset delta `(-81.2,-89.2)`, zero scene severe/warnings (from
3/0), no new issue on any other text cell. Gap 6 also passes; the other 22 trial
anchors do not. These numbers are diagnostic observations, not production rules.

## Minimal producer change

Own `src/n2s/realize.py` and new focused tests. Existing drawio object writer
already serializes both x/y label offsets (`mxPoint as="offset"`), and actual
scene readback consumes both coordinates. Reuse that mechanism; no serializer
format or electrical schema change is needed.

1. Leave the existing local ±12 dy pass, scoring, order and nontransfer check
   unchanged. Only a multiline device caption with a remaining G4 failure after
   that stage may enter a second finite fallback. Successful existing cases and
   explicit R2 must remain byte-identical.
2. Derive proposals from the actual body box and actual estimated whole-caption
   width/height: above/below with left/center/right alignment, and left/right with
   top/center/bottom alignment. Try gaps 2 then 6: at most 24 proposals per affected
   caption, deterministic order. No free search, image coordinates, device-name
   switch or source-net-specific placement. Stop at a full-scene zero when found.
   If runtime needs a tighter scene-level cap, stop with the original failure
   visible; never accept an unchecked candidate.
3. Evaluate the complete scene under unchanged G1–G6. Require the target caption
   to have no remaining reasons, a strict existing score improvement, and no new
   failure on any other text cell. Existing ownership distance/margin tests also
   bound how far a caption may move away from its symbol. If no anchor qualifies,
   leave the caption and failed verdict intact.
4. Add `n2s_label_dx` only for an accepted nonzero horizontal move, alongside the
   existing `n2s_label_dy`. `label_style` must emit it, `_label_box` must include it,
   and therefore SVG/text-line rendering, native artifact previews and actual
   drawio scene checks must agree on caption position. Text content, instance
   geometry/flip, pin map, device/source attributes, wires, dots, ports and rail
   bodies remain exactly unchanged. Do not add zero attributes to nontriggers.
5. Record actual fallback mode/anchor/dx/dy and before/after diagnostics. Existing
   `max_shift=12` must not falsely describe an accepted corner fallback: retain
   the old diagnostic bytes on nontriggers and distinguish the local-stage bound
   from the finite body-relative fallback when it is used.
6. Re-read actual serialized output and run its ordinary visibility and fidelity
   gates. The scene-only diagnostic above is not delivery acceptance. Do not
   make the supplemental gate ignore visibility or certify an earlier candidate.

This change changes only decorative caption placement. It does not move an
electrical symbol, reroute the same candidate, alter selection priorities, add
interface/source information or broaden source admission.

## Focused checks and actual replay

- Minimal three-line MOS caption + nearby output junction + local rail reproduces
  legacy-only failure and new full-scene success with the original G4 thresholds.
  Roundtrip the actual object-writer XML and inspect emitted x/y offsets.
- Mirrored H/V examples and a nontrigger confirm body/world-pin/wire/dot/port/
  attribute equality. R2 and already-readable R3 drawing bytes stay unchanged.
- A neighboring port or annotation blocks an otherwise plausible fallback:
  no new issue may be transferred to that label. A deliberately blocked scene
  must retain failure when no finite proposal works.
- Preserve all visible parameter text, including `lr/wr/nr`; do not abbreviate
  or delete a line to gain space. SVG positions and saved drawio check agree.
- Actual producer rerun: only the gate-driver case under the same explicit
  four-unique/64-attempt/180-second budget and current supplemental profile.
  Keep failed run 01 and its selected bytes. Record real target/stop/wall data;
  the new run is not a silent relabeling of the old run or best-of-24.
- Fresh saved/native gates: ten devices/40 ordered roles/all attributes/all ten
  physical B endpoints, original Spectre ground policy and complete visibility.
  Inspect final pixels. Run affected producer/serialization/native regressions;
  no unrelated frozen NSX, 55-case generation or numerical campaign is required.

The root assigns implementation after this bounded design review. Broader layout
or port/wire changes remain outside this amendment unless a new actual failure
requires a separate decision.
