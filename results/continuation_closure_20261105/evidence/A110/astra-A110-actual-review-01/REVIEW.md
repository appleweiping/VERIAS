# A110 actual pixel/layout review — bounded acceptance supported

Verdict: PASS for the frozen A110 two-caption ink/semantic correction, with remaining readability/layout limitations. This is not whole-caption-block visual perfection, exact official layout, original-model Q or whole-framework acceptance. Root retains release authority for the common485-file source hold.

Actually viewed the full final `schematic_native.png`, both `dev_M8_native.png`/`dev_M10_native.png` and their4x enlarged counterparts, the original A105 presentation PNG, and the official comparator reference `data/align_pairs/cdb_lfa_comparator_not_clocked/Schematic.png`. Final drawio SHA256: `bfb702a6a48e835511bdae902200272d8fe5a36d4262b8df347e43eeecc935d6`.

Both four-line captions retain the complete token sequence: instance, `lr=120n`, `nr=1`, `wr=600n`. Letters are legible and separate from dot/lead/wire ink at the inspected1x/4x scales. M10's text sits just to the right of the vertical lead with visible white clearance. M8's horizontal net18 wire runs BETWEEN `lr=120n` and `nr=1`; it touches neither line's actual ink. The pair satisfies the frozen per-line A110 contract, which allowed passage through a gap between text lines.

Independent direct raster measurements count every nonwhite antialias pixel, not only black core pixels:

- M8 native crop, x73..129: `lr` ink ends at y107, wire occupies y109..110, `nr` ink begins y113. Row108 is pure white above the wire; rows111..112 are pure white below it.
- M8 4x crop, x292..519: rows430..435 and444..453 are pure white between the upper/lower text and wire. These are six and ten pixel rows at4x, respectively.
- M10 native crop, y33..57: lead ink occupies x89..90; column91 is pure white; text begins x92. The same inspected region at4x has six pure-white columns364..369 between lead and caption ink.

These measurements are local critical-gap evidence, not a claim about arbitrary rescaling or every possible font/rendering platform. All other target letters and nearby dot/owner/neighbor geometry were visually inspected in the actual crops and full view. The unchanged global estimator reports0 severe/0 warnings; that producer report supplements, rather than replaces, the actual inspection.

`check.py` independently parses original/final XML using the standard XML parser, expands the existing literal placeholders and checks token equality. After masking only the two captions' label/dx/dy and corresponding offset x/y, the entire semantic XML tree is identical. Thus bodies, actual symbol geometry/orientation, every wire/dot/port/card and all other fields are unchanged. The original parent is independently bound to `4b9ff54b90f2c39cc164ecf14f536a0d39581ed77b5601fe21d1e16d0ce9d3bf`. This is not based only on a producer `wire_geometry_changed=false` flag.

Existing real native output was read and hash-bound, not rerun: actual netlist SHA256 `84c42e992c374235701485604b92110bee9b9c334bdfca4f5ea068dfe36bd7d9`,22 devices/88 ordered roles, complete attributes and physical-native report pass. Root source is NOT_DECLARED; the five actual typed export boundaries `Vn,Von,Vop,Vout,Vp` match native in order. They are not five source-declared formals. No explicit original models/testbench: simulation remains not_simulatable. No A115 future strict-native claim is retroactively attributed to this runner.

Remaining issues are real and must remain in final presentation planning:

1. M8's parameter block is visually bisected by the horizontal wire. Its individual text lines are clear, but the wire interrupts reading the four-line block as one unit. It is not a fully clear whole-caption envelope. Future final-PPT quality work should address this through a general reviewed rule, not a fresh A110 offset or extra solve.
2. The existing22 crossings and long upper/feedback runs remain. Semantic XML invariance confirms this change did not correct routing topology or create a new cleaner circuit layout.
3. Generated broad left-to-right functional organization is retained, but the official output stack and vertical staging differ. The far-right generated output pair is stretched between the shared top and bottom rows rather than forming the compact separate official output stack. A110 does not close this functional-layout gap.
4. The full-width circuit and small parameter text still require careful ordinary-PPT scale/detail treatment. A cropped detail must be labelled and linked to the full artifact, and must not conceal the bisected-caption limitation.

The finite producer receipt reports M10 eight and M8 six checked proposals (both unpack layout), one actual derivative. No extra candidate, reroute, offset test, rendering or simulation was executed in this review. All485 common source hashes were independently checked unchanged. DIRECT_PROOF.json preserves raw pixel-strip counts, exact XML changes, native status and source-hold hash evidence. Assurance remains same-family/provisional.
