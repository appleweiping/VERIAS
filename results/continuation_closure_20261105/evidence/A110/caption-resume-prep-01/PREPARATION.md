# A110 resumed preparation — production held

This record follows the parent's resumed assignment and the complete approved
`LINE_CLEARANCE_CAPTION_DESIGN.md`, read directly from the production checkout.
It does not amend that design. A112 actual pilot/native checks and explicit root
GO remain prerequisites to production edits, scene proposals and the sole new
artifact. No A110 implementation or acceptance result is claimed here.

## Actual font findings

`FONT_PREPARATION.json` and `measure_literal_fonts.py` record native-scale literal
outline measurements with the installed CairoSVG text routine. Nothing is
painted; no schematic is moved, proposed or rendered. Source module hashes and
the original A105 presentation hash are unchanged across the measurement.

The actual Cairo scaled FT face is LiberationSans. Its 19 SFNT tables match the
font file selected by Fontconfig for Arial, so this is stronger evidence than a
font-family name alone. The file is
`/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf`.
CairoSVG 2.9.1, cairocffi 1.7.1 and Cairo 1.18.4 are available. No missing-font
environment blocker was found.

The renderer aligns a line using whole-string `text_extents`, then constructs
each character path using separate advances. The adapter must preserve both
steps. At native scale, the literal `wr=600n` path starts at x=-0.015625 relative
to a start anchor, proving that zero-overhang assumptions are false here. `M10`
has a native text advance of 24 pixels while the unchanged G3 estimate is 21.6.
Actual font outlines therefore supplement, and cannot replace, G3/G4 boxes.
Final output-scale hinting and actual PNG ink review remain separate gates.

## Reuse and implementation seams after GO

Only `realize.py`, a minimal matching font adapter if necessary, dedicated tests
and the one external artifact script are in scope. Keep renderer, display
checker, parser, source cards, place/runners and selector unchanged.

`_refine_device_text` currently has the existing vertical pass, the 24 body
anchors and the default-off A107 edge pass. Add the explicit A110 option with
pre-mutation context/style checks and reject simultaneous experimental flags.
Leave the two legacy passes and their successes untouched. The A110 pass runs
only for remaining multiline G4 failures, with stable device ordering.

The saved A105 M8/M10 cells use canonical html=1 labels containing only the
writer's `<br>` separators and original placeholders; they are not arbitrary
HTML text. Their resolved literals and full original styles are in the font
receipt. Preserve raw placeholder/literal tokens while altering whitespace;
reject complex HTML or unsupported styling before mutation. `parse_text` is
currently whitespace-based, so an expression-aware splitter must be local to
the fallback and require before/after actual parser equivalence. It must never
repair or reinterpret parser errors.

The writer `_n` quantizes coordinates to three decimal places. Candidate offset
attributes and geometry points must be quantized through that rule before
acceptance. `text_lines` supplies actual anchors and baselines; `svg_symbol`
uses 1.6-pixel polyline strokes, 1-pixel filled polygon strokes and mirrored
local primitives. New ink checks must include owner strokes, all wires, actual
dot circles, foreign glyphs and other literal text. No owner exemption from G5
is an ink-clearance proof.

The frozen bounds remain two layouts, eight lines maximum, nearest four wire
levels, nearest two gaps, sixteen x candidates total per layout and at most two
analytic y interval midpoints per x: at most 64 proposals per failed caption.
Keep exact Euclidean whole-box G4 with every foreign body, positive one-pixel
ink clearance and unchanged full-scene G1–G6 acceptance. Record rejection and
budget counts without extending the finite list after failures.

## Verification preparation

The dedicated tests should exercise the frozen design's actual positive and
negative geometry, asymmetric left/right glyph extents and mirrored owners,
quoted/bracketed tokens and literal case/order, unsupported styles and fonts,
stroke-width sensitivity, serialized three-decimal offsets, no-solution
retention, token/value/native-attribute mutation rejection and the 64 bound.
Run existing A107 and relevant display/realize suites for default/R2 and legacy
success preservation. Verify real parse equivalence and actual serialized
scenes rather than duplicate the implementation's formulas as the only oracle.

The implementation window still needs the remaining full inherited handoff /
ledger / pinned runtime workflow reading before production edits; this prep
does not claim a complete historical reading audit. The full frozen A110 design,
AGENTS, pinned research-implement-feature skill, actual relevant display/parser/
writer/renderer/symbol code and A107 derivation script have been read directly.

## Sole actual derivative plan after successful finite solve

Reserved, currently absent directory:
`/workspace/n2s-cloud/continuation/caption-executor-A110-artifact-01`.
Use only the exact original A105 parent with SHA256
`4b9ff54b90f2c39cc164ecf14f536a0d39581ed77b5601fe21d1e16d0ce9d3bf`.
The A107 derivative remains failed evidence and is never an input.

If both mandatory captions are not clean, write only a failure receipt and no
accepted derivative. Otherwise patch the writer-computed fields into original
XML: target label newline separators and target n2s_label_dx/dy / geometry
offsets only. Mask precisely those allowed differences and compare the rest
exactly. Original raw token sequence, all model/parameter/source/context attrs,
all bodies/physical endpoints/orientations/wires/dots/ports and all non-target
text must stay unchanged.

Re-read the one saved drawing, run full evaluate/reverify/annotation checks,
actual native 22 devices/88 ordered roles/full attributes/five observed typed
boundaries with source NOT_DECLARED, plus physical saved-file invariants and
full final combined visibility/ink checks. Use actual saved SVG/PNG and enlarged
M8/M10 views for the final ink review. Retain the previous 22 crossings and all
prior failure/budget receipts explicitly. A mechanical pass is not adoption.

## Current state

- Production source edits: zero.
- New caption candidate proposals: zero.
- Candidate or schematic renders: zero.
- Actual new derivatives: zero.
- Ready to resume implementation preparation when root releases the A112 hold.
