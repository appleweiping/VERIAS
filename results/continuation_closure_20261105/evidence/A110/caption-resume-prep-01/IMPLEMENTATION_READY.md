# A110 implementation ready for independent audit and common source freeze

Implemented only the assigned production files: `src/n2s/realize.py`, new
`src/n2s/font_ink.py`, and `tests/round7/test_line_gap_device_text.py`.
The external sole-derivative script is `derive_a110.py`; its helper tests never
read or solve the real parent. No runner, selector, parser, renderer, source
adapter or source card was changed by this executor.

Current validation: **133 passed**, zero failures, in `UNIT_FINAL_03.xml`.
Coverage includes A110 finite geometry/font/token controls, original A107 and
body-anchor tests, text-refinement/readability/FE1 checks, and synthetic exact
XML/token/attribute mutation controls. Earlier receipts remain preserved.

`PREFLIGHT_FINAL_03.json` is a read-only original-parent/style/font preflight
with current production Python file hashes. It is not the coordinated freeze.
The original A105 remains SHA256
`4b9ff54b90f2c39cc164ecf14f536a0d39581ed77b5601fe21d1e16d0ce9d3bf`.
**Real A105 scene proposals: 0. New derivative files: 0.**

The explicit option requires `profile='r3'` and `caption_source_xml`. Actual
reader evidence must identify a version-3 object-writer file, and the source
must exactly bind the input instances/geometry/labels/attributes, wires, dots,
ports, containers and header. Unsupported raw style keys/values, font/render
positions or wire widths are rejected before the legacy passes. The old
default and A107 callers do not acquire this new requirement.

The candidate method is the frozen two layouts × sixteen source-independent
wire-gap x positions × two analytic y-interval midpoints, capped at 64 per
caption. It retains the unchanged legacy passes and full G1–G6, whole-box
Euclidean ownership with all foreign bodies, exact literal-token ordering,
three-decimal serialized offsets, and at least one-pixel actual ink clearance.
Ink uses actual same-font CairoSVG character paths and conservative actual
primitive/stroke envelopes. Each accepted proposal must improve the scene and
add no other-line issue. Final combined saved visibility/ink is checked again.

The font envelope and planned actual PNG outputs are **native 1× and 4× only**.
There is no arbitrary-scale proof and no 2200-width view. A later PPT/SVG render
at another scale requires its own actual-scale validation. Final actual PNG
inspection remains mandatory even when these mechanical checks pass.

Before `--execute`, root must release a coordinated full production source
freeze. The script requires its `source_hashes` mapping to match a fresh
`--preflight` result exactly. A fresh output directory is mandatory and cannot
be reused. If either M8 or M10 remains unresolved, it writes a failure receipt
and no drawing. If both clear, it patches only original label newlines and
offsets, saves at most one derivative, and runs actual source/semantic/native
22/88/five-observed-boundary/NOT_DECLARED gates plus 1×/4× views. Mechanical
success remains pending independent actual-file and pixel review.
