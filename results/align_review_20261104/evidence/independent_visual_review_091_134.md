# Actual final raster review: pages 091–134

Reviewed all 44 final pages with contact sheets, native-size changed views/footer strips, and exact pixel comparison to the 43 individually reviewed initial pages. Final PDF SHA-256: `039290024b07d4fcf0337509a93d379cf6adf70edee2b083f8434eacc85414f9`.

No blank or missing page, title/footer collision, or unresolved blocking presentation issue was observed. Partial viewport cuts remain explicit; the rail-only page 116 is sparse. Tiny notes require native-size viewing or zoom.

This review makes no electrical or numerical equality claim. It is separate from deck production; the reviewer previously implemented the SC placement helper, and the same-family assessment remains provisional.

Initial 43-page checkpoint and resolved caption/seam findings are preserved in the JSON lineage. Clock details now occupy 124–127; original 127–133 moved to 128–134.

| Final page | Raster SHA-256 prefix | Finding |
|---|---|---|
| 091 | `47cd7311e9fe282e` | Actual NAND child shown with four readable transistor symbols, port names and parameters. Full child title fits; implementation scope and lack of image-only pin proof are explicit. Small directive/body notes require native-size viewing. Final footer distinguishes bundle root scope from declared child boundary. |
| 092 | `ac338bbc6b936a55` | Second actual NAND child has four readable transistor symbols and parameters; full long title fits. Actual-child and ordered-port scope are stated; dense notes are small but not clipped. Final footer distinguishes bundle root scope from declared child boundary. |
| 093 | `99d19b35088305d2` | CMFB implementation shows five switch symbols, two capacitors and named terminals clearly. Parameter/directive panels fit beneath; no visible content/footer collision. Final footer distinguishes bundle root scope from declared child boundary. |
| 094 | `7e4664c560b01a38` | Example SC upper input excerpt: vinn, m6/m7, c0 and m4/m5 are readable. Wires continue outside the intentionally partial viewport; lower continuation appears in following tiles. |
| 095 | `1f908a1b12284407` | Example SC upper feedback/output-side excerpt: c1, m0, m3 and c3 are readable. Cut continuation wires do not imply a complete page; explicit excerpt caption present. |
| 096 | `563b94b485bbd7d0` | Example SC center/lower-left excerpt: c2/c5 and m8/m9 with phase and rail names readable. Top-edge continuations are deliberately cropped and overlap adjacent tiles. |
| 097 | `8adf8c7a98522787` | Example SC amplifier/output excerpt: amplifier, bias names, c6 and c8/c9 loads are readable. Some continuation wires leave viewport; partial scope stated. |
| 098 | `1c0edde9ab1bd63f` | Example SC lower input excerpt: vinp, m12, c4, m10 and source parameter legend readable. Upper continuations intentionally leave viewport. |
| 099 | `1db45f17622f5144` | Example SC lower feedback excerpt: c7, m11/m14 and associated phase/rail names readable. Clear continuation to earlier tiles, no blank or clipped page frame. |
| 100 | `8178e4ffaacc6238` | Example OTA upper detail: paired transistor stacks, bias labels and outputs readable. Input/tail region continues into next explicitly partial detail. Final footer distinguishes bundle root scope from declared child boundary. |
| 101 | `15a17b9a378d17c9` | Example OTA lower detail: input pair, tail transistor, independent bias device, parameter/body notes readable. Overlap with prior detail gives visual continuation. Final footer distinguishes bundle root scope from declared child boundary. |
| 102 | `ad009aade24abc4e` | CDB SC upper-left detail: vinn, m6, c0, m4 and phase names readable. Rail glyph at lower edge is a partial continuation covered by adjacent row. |
| 103 | `2f96ce7b975210a1` | CDB SC upper-middle detail: m7/m5 and phase/rail names readable; long feedback wires continue beyond viewport. Excerpt scope explicit. |
| 104 | `dfa491c361f07158` | CDB SC upper amplifier-side detail: c1, m3, c3 and vbiasp1 name readable. Amplifier itself lies below this intentionally cropped viewport. |
| 105 | `1b295de363509a64` | CDB SC upper-right detail: m0 with phi1/vss and long feedback loop readable; sparse because source layout contains a large loop. |
| 106 | `1f15826895f9b1cf` | CDB SC middle-left detail: m8 and phase/rail names clear; upper feedback paths readable. Right/bottom edge capacitor fragment belongs to neighboring tile. |
| 107 | `9593bebebf61b46d` | CDB SC middle detail: c2/c5 and m9, phi2, agnd/vss readable. Wires continue across tile edges without title/footer overlap. |
| 108 | `b00664345516aa58` | CDB SC amplifier/id detail: corrected tiny internal vbiasn and vbiasnd captions are visibly separate. Large external vbiasn/id, distinct pin lines, triangle and feedback capacitor readable. Duplicate top-edge label fragment is part of the explicitly partial viewport; full vbiasp1 name is readable on104. |
| 109 | `cd4d77f29159fb52` | CDB SC output detail: voutn/voutp and both 60f load capacitors/rail names readable. Long incoming wires intentionally cropped. |
| 110 | `180e604604c2fdf1` | CDB SC lower input detail: vinp, m12, c4 and phi1/vss readable. Sparse but not blank; continuation wires intentionally leave viewport. |
| 111 | `39f062e06ad7118c` | CDB SC lower-middle detail: m10 and phase/rail names readable with long feedback segments. Sparse geometry reflects the retained source drawing. |
| 112 | `25827b40f00036f4` | CDB SC lower feedback detail: m11, c7 and phi2/vss readable. Top agnd glyph is cropped at seam; adjacent tile contains its fuller view. |
| 113 | `afba2af4dbffdad7` | CDB SC lower-right detail: m14, phi1/vss and feedback loop readable. Explicit excerpt rather than standalone whole circuit. |
| 114 | `1b615b30d9677d67` | Context supply detail: v11 and value1 readable with clipped continuation wires. Sparse single-source tile, not blank. |
| 115 | `e97bbfd2bae8e0cc` | Context supply detail: v9 and value1, distinct vdd glyph and ground symbol readable. Wide rail bus reflects retained geometry. |
| 116 | `e0f6b70931cbd463` | Context rail-only detail: vdd! glyph/name and horizontal bus visible. Sparse low-information tile; tiny neighboring model-name fragment at lower-right is cropped. Explicit excerpt prevents a whole-circuit claim. |
| 117 | `f9867d4d294bfa71` | Context upper right: i5=40u, id and full true clock/CMFB model names and upper named roles readable. Boxes continue into page121; both captions explicitly mark partial excerpts. |
| 118 | `50aca31b66fb38a0` | Context lower left: v1/v2 SIN phases and v5=375m/vbias_cm names readable, plus source parameter/directive notes. Values are visible; this visual review does not verify their electrical equality. |
| 119 | `099a348978fc81c9` | Context lower middle: v10=490m, v3=700m and v8=0 with distinct vss name readable. Wire/rail continuation is explicit. |
| 120 | `95254d855412a558` | Context lower right: v7=550m/agnd and v4=300m/vbiasp2 readable. Repeated v8 fragment at left is cropped, while its complete symbol appears on119. |
| 121 | `95e9033e52b669e2` | Context clock/CMFB lower connections: v0 PULSE string, clk, v6=550m/vcm readable. Upper child-box fragments connect visually to117; explicitly partial scope. |
| 122 | `9404f9efe7d5937a` | CDB OTA upper detail: paired telescopic branches, inputs/outputs, biases and nfin text readable. Tail/input continuation cropped at bottom and covered by123. Final footer distinguishes bundle root scope from declared child boundary. |
| 123 | `bf0d99c908a9e465` | CDB OTA lower detail: distinct vbiasnd tail transistor and separate D1 diode device, parameter/directive/body notes readable. Upper wires are intentional continuation, not missing full-source proof. Final footer distinguishes bundle root scope from declared child boundary. |
| 124 | `9027309af792f678` | Clock child detail1/4: xi3, xi2, xi1 and supply/phase names readable. The right xi7 fragment is intentionally cropped here; overlap tile125 contains its full NAND glyph and full instance/master caption. Explicit overlap/excerpt scope is visible. |
| 125 | `0a6d74ccd0827fc1` | Clock child detail2/4: complete xi7 NAND glyph and full true master name are readable together, resolving the initial seam issue. xi5/xi4 and phi2 are readable; clipped xi1 at left is fully shown on124. |
| 126 | `ab0158e071e20c36` | Clock child detail3/4: xi4 and xi0, names and signal wires readable. Right xi8 fragment is cropped in this partial viewport; complete xi8 appears on127. Overlap caption explicitly states at-least-one-tile completeness. |
| 127 | `355f9d6474c2ef03` | Clock child detail4/4: complete xi8 NAND and full master name, xi6 inverter and genuine named transmission-gate box readable. d_dd label visible; no pure-logic or whole-circuit equivalence claim is introduced. |
| 128 | `a84c4af095980ceb` | Clocked comparator upper detail: input pair, CLK-controlled devices and sizes readable. Lower devices continue into129; caption explicitly says enlarged excerpt. |
| 129 | `676537ecbba60b4f` | Clocked comparator middle detail: transistor names, sizes and nets readable despite dense wiring; no text/body or footer overlap found. Upper/lower boundary fragments covered by adjacent tiles. |
| 130 | `8b1b0e249ba4c140` | Clocked comparator lower detail: two internal branches, latch/output region, device sizes and blue internal-net names readable. Top is intentionally cropped and overlaps129. |
| 131 | `528a3aa81d8fb2cf` | Alternate comparator upper detail: input pair, clock controls and sizes readable. Variant title and strict-source-blocked/supplemental status remain visible. |
| 132 | `75f9fd2737da247d` | Alternate comparator middle detail: dense transistor and wire organization readable, with explicit partial-view/status captions. No visible title/footer collision. |
| 133 | `24e4b12e08ba1807` | Alternate comparator lower detail: internal branches, bottom devices and names readable. Boundary fragments are partial continuation; no image-only electrical-equivalence conclusion made. |
| 134 | `35fcbc50764fd8c5` | Synthetic SKY130 witness: OP/AC/transient panels, axes and legends readable, with no overlaps. Caption explicitly says12 historical negative controls, separate synthetic bench, excludes PDK signoff and is outside the55-case denominator. Plot appearance is not numerical equality evidence in this review. |

All findings concern visible pixels. Earlier complete comparison pages and strict source/native/numerical checks are outside this receipt.
