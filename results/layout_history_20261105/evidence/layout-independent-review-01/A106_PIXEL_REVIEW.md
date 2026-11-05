# A106 actual source, artifact and transfer review

The original A106 implementation/diff/receipt were independently copied before
control evaluation into a106_actual_source_capture/. Exact backend identity is
unknown/null; this same-family review is provisional.

The actual selected pilot raster and official OTA raster were opened directly.
The output stage now occupies x560..630, strictly right of the input-stage
x80..480; their vertical extents overlap600px. The gain/load stack, output and
compensation network remain visually traceable. The C/R bridge lies in the
interstage band, with the capacitor above the resistor; this differs from the
official horizontal C/R chain but avoids the old return route below both stages.
Crossings remain0, bends remain27, and total wirelength falls5730 to4110. Physical
source-circuit aspect, excluding text cards, changes0.819 to0.956. The full view
retains the long source parameter context and all ten devices/symbolic text; its
card-inclusive aspect remains tall. No new named-wire cut or fallback is present.
The exact boxes, wire coordinates and card bounds are in A106_ACTUAL_GEOMETRY.json.

Independent fresh native extraction of the exact final saved pilot passes all
ten-device/36-role/full-attribute checks and the six original ordered formal
terminals. Existing visibility checks report zero hard/severe/warning findings;
no severe collision was observed in the actual raster. No numerical simulation
is claimed; original model/testbench limitations remain.

Five actual negative obligations reject: a physically wrong gain-gate net, wrong
RC endpoint, changed parameter, changed model and a native formal iopin changed
to an ordinary label. The first reviewer gain-wire edit retained a draw.io
source=dot2 binding, so it changed intermediate geometry/hints while retaining
the original electrical gate. Saved validation rejected its resulting name
conflict, while native structure correctly still matched. That initial corrupted
file/report/failed SUMMARY.json are preserved. A separately recorded correction
removes the old endpoint binding and independently confirms actual extracted
m7.g=net1; fresh actual native checks then reject it. No verifier expectation was
relaxed. See a106_real_mutations/FINAL_SUMMARY.json and the construction note.

The independently frozen polarity-dual/single-C transfer control is **not
fulfilled**. It has the requested PMOS differential driver, NMOS common-source
gain device, actual PMOS diode-mirror load, single compensation C and explicit
six-port boundary. The existing hierarchy merges its two-device output stage
into the seven-device input block, while its capacitor stays a relation device.
The finite A106 helper therefore declines because no distinct existing output
stage remains. Source bytes, frozen expectations and default intent are unchanged.
No control routing/rendering, extra candidate or source tuning was performed.
A106_DUAL_PREFLIGHT.json records the failed registered checks and exact decline.

The original source helper follows the finite existing-stage design, and this
bounded review finds no new undeclared semantic choice in A106's raw diff. The
real pilot supplies a useful local layout correction. It does not satisfy the
registered transfer obligation or demonstrate a general single-C stage rule;
that remaining decomposition limitation must stay visible before broad adoption.
