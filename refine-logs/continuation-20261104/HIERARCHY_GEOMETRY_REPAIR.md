# Bounded hierarchy producer geometry fixes

Source is frozen in `source/`; `RECEIPT.json` binds SHA256 hashes and exact focused commands. The 58 focused tests passed in 9.68 seconds. The patch compares the complete realizer with the earlier hierarchy snapshot; it includes intervening named-glyph hooks as well as these two geometry fixes.

## Ring glyph pocket

Before: actual v9.p=(1260,1580) could escape its first two cells, but the selected vdd rail25 terminal=(1220,1600) and its label sealed a hard-obstacle pocket between two actual buses and source bodies. All four normal rungs failed. The R3 ring fallback now rejects only proven disconnection in a free graph that is a superset of router moves. It opens actual terminal cells, ignores soft costs/reservations/wires, and returns unknown on frame contact or a cumulative 100000-cell cap. Unknown retains the old candidate. Ring order, straight stubs, R2, source pins, routing costs and budgets are unchanged.

After: the same source and placement select the next legal ring position, rail25 terminal=(1220,1610), and actual single-rung RRR0 saved verification passes in 2.35 seconds. Four tests cover a closed pocket/opening, outer detour unknown, cumulative cap and untouched R2 branch. Before/after raw geometry and images are retained at the receipt paths.

## Logic full-model text

Pilot02 then correctly stopped on its source-defined clock child: all nine recognized logic gates had actual U power exits blocked by their own two-line full source-model name. Example xi3 body=(80,80,150,120), text=(64.6,49.2,165.4,78), vdd=(80,80); the first U cell (80,70) lay inside that text. The true generic TG was unaffected.

The R3 inv/nand/nor producer now acts only if its actual label box blocks the first or second actual U escape cell. It widens the existing single-output lead and its actual pin together by a grid-rounded amount calculated from the existing text box. The body, input and power local geometry stay fixed; reflected glyphs compensate instance x so those world positions also stay fixed. Full source names, role order, attributes and pin maps remain unchanged. The normal stencil/constraints serialize the geometry; there is no new label-offset field or source-based readback repair. Unobstructed short labels and the R2 branch stay unchanged.

Fifteen tests cover inv/nand/nor under H/V reflection, saved actual pin positions, full text in SVG and exact nontrigger bytes. The focused actual clock candidate passed in 12.97 seconds: exact_full/visible_full, all five ports bound, dangling/unattached=0, no fallback and visual severe/warnings=0. Its wide aspect (10.95) remains disclosed. A fresh coherent 14-page pilot03 is run separately by the layout executor with the same one-candidate/page budget; this report does not claim its completion or numerical simulation.
