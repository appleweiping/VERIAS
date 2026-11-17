# Gallery fixtures (tests/round7/test_gallery.py)

Four entries copied unchanged from the analog-canvas Gallery harvest (`scripts/r7/harvest_gallery.py`,
2026-11-17), laid out like `data/external/gallery/` so `scripts/r7/build_gallery_ir.py --gallery` runs on them.

| Path | Entry | Source dataset | License |
|---|---|---|---|
| `analoggenie/entries/ag-589.json.gz` | AnalogGenie #589, verdict `match` | AnalogGenie (https://github.com/xz-group/AnalogGenie) | MIT |
| `analoggenie/entries/ag-1044.json.gz` | AnalogGenie #1044, verdict `notation` | AnalogGenie | MIT |
| `analoggenie/entries/ag-1128.json.gz` | AnalogGenie #1128, verdict `error` | AnalogGenie | MIT |
| `circuitthink/entries/ct-019.json.gz` | CircuitThink #19, verdict `match` | CircuitThink (https://github.com/7jiangyq/CircuitThink) | Apache-2.0 |

Each entry is the Gallery's redraw of the dataset's official figure (project JSON plus the SPICE netlist the
Gallery extracted from it). `source_netlists/<id>.json.gz` holds the dataset's own netlist for the same circuit,
and `comparisons.json.gz` holds the comparison rows (verdicts) of these entries only. All files are gzipped JSON.
Circuits from reference datasets keep their dataset's license, as stated by the Gallery's usage policy. No
analog-canvas code is included.

What each one covers:
- `ag-589`: a known-good drawing (dataset netlist equivalent). Route-anchored and free net labels, junction dots,
  pin-on-pin contacts, rotated resistors, a horizontally mirrored port.
- `ag-1044`: `vertical` and `both` mirrors, and a behavioural inverter whose card order comes from the
  `.subckt inverter` line in the netlist.
- `ag-1128`: K-coupled inductors written in dot order (card order reconciled with the wiring), and dashed bulk
  routes ending on the hidden auxiliary bulk pin of 3-terminal MOS symbols.
- `ct-019`: a known-good CircuitThink drawing with power labels anchored on junctions and free net labels.
