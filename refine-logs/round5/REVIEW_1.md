# Round 5, review 1: our drawings vs. the official ALIGN drawings (by cause)

Scope: the 39 pairs of `data/align_pairs/` (inputs: `data/align_pairs/inputs.json` → `inputs/*.sp`). Baseline = the
round-4 recommended configuration (`scripts/r4_run_designer.py --arms rules`, seed 0) on the round-5 inputs; fixed =
the same search with every round-5 convention (`--arms rules+r5`). Every delivered drawing must stay certified
(`pipeline.evaluate`), re-verified from its saved bytes (`n2s.reverify`) and independently name-bound
(`scripts/r4_native_lvs.py`, xschem + Netgen); this is the no-regression gate of every fix below.

## Causes found and what was changed (framework, not per circuit)

| # | Cause in the framework | Pairs affected | Fix (switch) |
|---|---|---|---|
| C1 | Front end rejected Cadence Spectre decks (`subckt/ends/global/parameters`, unparenthesised instances, instance names without an element letter); ALIGN's X-called generic primitives (`xp1 .. pmos`, `xr .. resistor`, 3/4-node `ind`, `moscap_rf_nw`) were undefined subcircuits; testbench decks; top-level decks without pins | 21 of 39 did not load | `n2s/spice/spectre.py` (line-for-line translation, original names restored), ALIGN generic registry in `spice/grammar.py`, per-pair recipes in `data/align_pairs/inputs.json` (DUT only, drawn sources/loads kept, pins from the official drawing) |
| C2 | Every rail pin got its own supply/ground glyph; the official drawings draw one supply line and one ground line | nearly all | `Repr.rail_bus`: rail pins of one row joined by one bus with one glyph |
| C3 | Left/right order of differential ports came from name order (vinn left); the official drawings put the n output left and each input on the side of the output it drives (single output right, its driving input right) | all differential circuits | `rule_intent(..., "r5")` port sides from topology; delivered orientation chosen by those sides (`side_mirror_vote`) |
| C3b | The final mirror decision of the search was never saved: deliverables were exported from the pre-mirror candidate | all (latent since round 4) | runner writes `selected.drawio`; exporter exports it |
| C4 | A port terminal of a net in the left half pointed into the drawing (voutn between the columns) | differential outputs | `Repr.port_outward` |
| C5 | Two stages on one symmetry axis were stacked by mean current-flow row (DTSA: pre-amp above latch); the official stacks them in signal-flow order away from the input pair's rail | DTSA x2, comparators | `rule_intent` 'r5' relation order |
| C6 | Inverters (complementary pair with shared gate and drain) not drawn as one column when the output net has a third device | latches | `LeafSpec.inv_cols` |
| C7 | Logic cells (NOR / NAND / INV instances) flattened into scattered transistors; the official draws gate symbols | comparator (clocked), clock generator, charge pump | `n2s/cell_symbols.py` recognises static-CMOS gates and amplifier cells; the input builder writes `*n2s:keep CELL` so the loader keeps those instances as blocks for every reader; `symbols.cell_glyph` draws NOR/NAND/INV/OTA glyphs (`Repr.cell_glyphs`); the drawing carries each kept cell's definition as a card |
| C8 | The OTA instance of the SC filters flattened into its transistors; the official draws an amplifier triangle | SC filter x2 | as C7 (OTA glyph: + / - inputs, outputs right, supply and bias pins on the edges) |
| C9 | MOS switches of switched-capacitor circuits drawn as transistors; the official draws switches with phase labels | SC filter x2, SC DC-DC | `Repr.switches`: MOS gated by a clock phase (phi1, phi2_bar, ...) drawn with a switch glyph (still a MOS for the certificate) |
| C10 | Objective loophole: a bias net drawn as "port terminal + one name label" counted as wired | telescopic family | `designer_cost_layout(port_labels=True)` |
| C11 | Declared pins that no device uses were never drawn, so the drawing could not be certified | SC-CMFB telescopic (all 24 candidates failed) | `realize._unused_pins` |
| C12 | draw.io writer anchored a mirrored, read-back net label on the wrong side (slanted wire) | any mirrored drawing with labels | anchor from the actual pin position |
| C13 | `reverify` omitted undrawn subcircuit definitions from the expected cards, the certificate requires them | drawings with kept cells | `reverify._card_text_lines` includes them |

All round-5 conventions are switched on together by the arm flag `r5` (`rules+r5`); rounds 2-4 are unchanged
(acceptance suite `scripts/server/verify_round3b.sh`: the same 3 pre-existing failures before and after).

## Open (seen, not fixed in this round)

- High-speed comparator: the official draws the two output inverters as inverter symbols; a flat inverter pair has no
  symbol yet (only kept cells get glyphs). The latch interior of the DTSA is still busier than the official one.
- RF pairs: the official figures are concept drawings (capacitor bank as varactors, bias networks as one resistor,
  centre-tapped inductor); our drawings show every netlist device.
- Netlist/drawing differences that no drawing can remove (listed per pair in `inputs.json` notes): e.g. the official
  telescopic drawing shows an ideal current source Id, the deck has a pin `id`; the linear-equaliser deck leaves MN03's
  source unconnected.

## Per-pair status

Filled from the round-5 run (see `refine-logs/round5/HANDOFF.md` §6 for the run folders).
