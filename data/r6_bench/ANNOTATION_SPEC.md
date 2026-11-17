# Reference annotation spec (round 6)

One file per pair, `data/r6_bench/<pair>/reference_annotation.json`. It describes the OFFICIAL drawing
(`reference.png`) in NETLIST names (`input.sp`). It is read only by the evaluation (`n2s.designer_fidelity`); no
generator ever sees it. The format is round 4's ALIGN-Ref format; worked example:
`data/raw/align_reference_schematics/annotations/telescopic_ota.json`.

Coordinates: pixels of `reference.png`, origin top-left, y downward.

```json
{
 "circuit": "<pair_id>", "image": "reference.png", "image_px": [W, H],
 "coordinate_convention": "pixels, origin top-left, y grows downward",
 "devices": [ {"drawn_name": "<label in the drawing or null>", "netlist_name": "<instance name in input.sp>",
               "netlist_kind": "nmos|pmos|npn|pnp|res|cap|ind|diode|vsrc|isrc|subckt|...",
               "glyph": "mos_transistor|bjt|resistor|capacitor|inductor|diode|source|switch|box|...",
               "absorbed_into": "<abstract symbol id or null>", "center": [x, y], "bbox": [x0, y0, x1, y1],
               "gate_side": "left|right|top|bottom|null", "source_toward": "up|down|left|right|null"} ],
 "abstract_symbols": [ {"id": "INV1", "kind": "inverter|opamp|comparator|nor|nand|buffer|transmission_gate|switch|block",
                        "netlist_devices": ["m11", "m13"], "center": [x, y]} ],
 "ports": [ {"net": "<netlist net>", "side": "left|right|top|bottom|interior", "anchor": [x, y],
             "drawn_as": "pin_stub|text_label|none"} ],
 "rails": [ {"net": "<net>", "summary": "top|bottom|left|right|mixed"} ],
 "net_presentation": [ {"net": "<net>", "style": "wire|label_only|wire_and_label|split_wire_and_labels"} ],
 "symmetry": [ {"axis": "vertical|horizontal", "coord": x_or_y, "pairs": [["m3", "m4"], ...]} ],
 "groups": [ {"name": "<function>", "devices": ["..."]} ],
 "signal_flow": "<one sentence>", "topology_differences": "<differences between drawing and netlist>",
 "confidence_notes": "<uncertain mappings>"
}
```

Rules:

1. **Device coverage.**
   - Every device of the netlist appears exactly once in `devices` with its exact `netlist_name`, or it is listed in an
     `abstract_symbols.netlist_devices` entry. An inverter drawn as a gate symbol is the typical case for the second.
   - For hierarchical decks (X instances of defined subcircuits), annotate the TOP cell. A drawn op-amp/OTA block is a
     device with `netlist_kind: subckt` and its X name.
2. **Name mapping.** When the drawing's labels differ from the netlist names, map devices by TOPOLOGY: the nets each
   terminal connects to, the pairs, the mirrors.
   - AnalogGenie: `reference_alt.png` (the Cadence redraw) uses the netlist names. Use it to find the mapping, but
     annotate positions on `reference.png`.
   - Put uncertain mappings in `confidence_notes`.
3. **Positions.** `center` is the centre of the device glyph. `gate_side` is where the gate/base terminal leaves the
   glyph. `source_toward` is the side the source/emitter terminal points to.
4. **Ports.**
   - `pin_stub`: a drawn terminal/stub/arrow with the net name at the drawing edge.
   - `text_label`: the name written on an interior wire (e.g. a bias name over a gate bar).
   - `none`: an implicit connection (e.g. a supply symbol).
5. **Labels.** `label_only` / `split_wire_and_labels` mark nets that are joined by name labels rather than one wire.
   Clocks are typical.
6. **Symmetry and groups.**
   - `symmetry` lists the mirror pairs the designer drew symmetric about one axis.
   - `groups` lists the functional blocks the drawing makes visible (dashed boxes, captions, clear clusters).
7. **Elements not in the netlist.** Elements drawn but absent from the netlist (test sources, loads) are not devices.
   Describe them in `topology_differences`.

Validate with `python scripts/r6_annotation_check.py --ids <pair>` until there are no errors.
