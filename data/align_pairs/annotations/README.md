# Annotations of the 39 official ALIGN drawings (round 5, review 2)

One JSON per pair (`<pair id>.json`), in the ALIGN-Ref format of round 4 (`src/n2s/designer_fidelity.py`,
`load_reference`): every drawn symbol mapped BY CONNECTIVITY to a device of our generation input
(`data/align_pairs/inputs/<id>.sp`, our device names), with its centre / bbox / gate side in pixels of the frame image
(`image`, origin top-left, y down), plus abstract symbols (gates, amplifier, switch glyphs), external elements
(elements of the drawing that are not netlist devices), ports, rails, net presentation, mirror pairs and their axis,
rows, columns, functional groups, signal flow, netlist/drawing differences and confidence notes.

**Evaluation data only.** The generator never reads these files. They make "the layout agrees with the official
drawing" measurable: `scripts/r5_layout_fidelity.py` scores a set of drawings (designer fidelity DF and its terms),
`scripts/r5_gate.py` is the no-regression gate of review 2.

Provenance:
- 11 pairs reuse an adjudicated round-4 annotation of the same image (two annotators + adjudication,
  `data/raw/align_reference_schematics/annotations/`); only `circuit` / `image` changed (field `provenance`).
- 5 pairs re-map a round-4 annotation of the same image to our device names by connectivity (our netlists name and
  number the devices differently), adding devices the old annotation listed as external elements (i5, c1, bias M1).
- 23 pairs are new. Every new or re-mapped annotation was checked by a second, adversarial annotator who traced the
  drawing again (mapping by connectivity, swapped mirror partners, centres on zoomed grid crops, pairs, rows, ports)
  and corrected the file in place.

Helpers used: `scripts/r5_annotation/grid.py` (zoomed crop with a labelled pixel grid) and
`scripts/r5_annotation/overlay.py` (draws an annotation over its frame image for checking).
