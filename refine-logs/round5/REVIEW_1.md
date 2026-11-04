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

## Open (seen, not fixed in this round; candidates for the next round after your review)

- Switched-capacitor filters: a layout template that mirrors the two halves about a horizontal axis through the OTA
  (inputs left, feedback capacitors above/below, loads right), as both official drawings do.
- High-speed comparator: the official draws the two output inverters as inverter symbols; a flat inverter pair has no
  symbol yet (only kept cells get glyphs). The latch interior of the DTSA is still busier than the official one.
- Bias generators drawn apart from the core (cascode current-mirror OTA), device size text (the official drawings show
  names only; ours show sizes and a legend), node-name annotations (blue italic, a round-4 mentor request).
- RF pairs: the official figures are concept drawings (capacitor bank as varactors, bias networks as one resistor,
  centre-tapped inductor); our drawings show every netlist device.
- Netlist/drawing differences that no drawing can remove (listed per pair in `inputs.json` notes): e.g. the official
  telescopic drawing shows an ideal current source Id, the deck has a pin `id`; the linear-equaliser deck leaves MN03's
  source unconnected.

Later causes found while running all 39 (same rule: framework fix, no per-circuit edit):

| # | Cause | Pairs | Fix |
|---|---|---|---|
| C14 | Mirror pairs the recognizer missed (DTSA reset pair, equaliser input stacks and loads, comparator M3/M4) | DTSA x2, equalisers, comparators | `n2s/mirror_pairs.py` (net-involution propagation from the differential signal ports), soft pairs on the shared axis |
| C15 | Left/right vote tied when the output stage was off-centre (high-speed comparator delivered with VIP left) | HSC x2 | input pair judged against each other and counted double |
| C16 | Ground names matched only an exact list (`vss_ota` was a wired pin, `vdd_ota` a supply) | 5T OTA | pattern rule like the supply rule |
| C17 | Bus-indexed instance names (`xm44<1>`) lost their index in the HTML label (duplicate names) | RF mixer | literal, escaped labels when a field contains < > & |
| C18 | Single-pin nets / dummy devices tied to a rail were never connected | RF mixer | lone pins get a name label (`Repr.lone_labels`) |
| C19 | A Spectre cell port named GND became node 0 when the drawn definition card was re-read | comparator, clock generator, charge pump | cards re-read without the SPICE gnd alias |
| C20 | Independent check: 3/4-pin passives exported with 2-pin symbols; kept-cell definitions nested in the top cell; block pins in drawing order; label-only cell pins not declared | RF, gate blocks | `eda/xschem.py`, `scripts/r4_native_lvs.py` |

## Per-pair status (final round-5 run, seed 0)

Run: `results/round5/run_r5_s0/` (main run + three reruns after C17-C19, all on the final code), deliverables:
`results/round5/deliverables_r5_s0/` (drawio / svg / png / json + `MANIFEST.json`), deck:
`results/round5/ALIGN_review_round5_v1.pptx`. Baseline = round-4 configuration on the same inputs (36 pairs; the four
RF decks did not load before C1).

| # | pair | devices | round 5 | Netgen / name-bound | baseline (round-4 config) | netlist vs official drawing |
|---|---|---|---|---|---|---|
| 1 | ex_double_tail_sense_amplifier | 14 | certified, re-verified | MATCH / yes | certified, re-verified | PDF page 1 is the drawing; page 2 is a layout-pairing sketch |
| 2 | ex_high_speed_comparator | 15 | certified, re-verified | MATCH / yes | certified, re-verified | drawing names (mp0..mp7, mn0..mn6, vx/vy/vxx/vyy) differ from the deck (mn0..mn14, mp5..mp12, vin_d/vip_d/vin_o/vip_o); output inverters drawn as inverter symbols |
| 3 | ex_high_speed_comparator_charge_flow | 15 | certified, re-verified | MATCH / yes | certified, re-verified | same drawing as ex_high_speed_comparator |
| 4 | ex_switched_capacitor_filter | 23 | certified, re-verified | MATCH / yes | certified, re-verified | MOS switches drawn as switches with phase labels; the OTA instance xi0 drawn as an amplifier symbol |
| 5 | ex_telescopic_ota | 10 | certified, re-verified | MATCH / yes | certified, re-verified | drawing shows an ideal current source Id into M1; the deck has a port id instead |
| 6 | ex_telescopic_ota_guard_ring | 10 | certified, re-verified | MATCH_PROPERTY_ERRORS / yes | certified, re-verified | drawing shows Id; in this deck id is an internal net (no port, no source) |
| 7 | cdb_tb_single_ended_ota_testbench_2s_ota | 10 | certified, re-verified | MATCH / yes | certified, re-verified |  |
| 8 | cdb_tb_single_ended_ota_testbench_5t_ota | 6 | certified, re-verified | MATCH / yes | certified, re-verified |  |
| 9 | cdb_tb_single_ended_ota_testbench_cascode_ota | 10 | certified, re-verified | MATCH / yes | certified, re-verified |  |
| 10 | cdb_tb_single_ended_ota_testbench_cm_ota | 10 | certified, re-verified | MATCH / yes | certified, re-verified |  |
| 11 | cdb_tb_single_ended_ota_testbench_lv_cas_ota | 8 | certified, re-verified | MATCH / yes | certified, re-verified |  |
| 12 | cdb_lfa_cascode_current_mirror_ota | 20 | certified, re-verified | MATCH / yes | certified, re-verified | net17 is drawn as 'id'; bias generators M1nup/M1ndown, M1pup/M1pdown drawn separately |
| 13 | cdb_lfa_comparator_clocked | 14 | certified, re-verified | MATCH / yes | certified, re-verified | the two NOR instances are drawn as NOR gate symbols |
| 14 | cdb_lfa_comparator_not_clocked | 22 | certified, re-verified | MATCH / yes | certified, re-verified |  |
| 15 | cdb_lfa_current_mirror_ota | 12 | certified, re-verified | MATCH / yes | certified, re-verified |  |
| 16 | cdb_lfa_five_transistor_ota | 8 | certified, re-verified | MATCH / yes | certified, re-verified | c1's node 0 is vss_ota in the testbench (v3 is a 0 V source between them) |
| 17 | cdb_lfa_five_transistor_ota_stacked_single_ended | 14 | certified, re-verified | MATCH / yes | certified, re-verified |  |
| 18 | cdb_lfa_five_transistor_ota_v2 | 8 | certified, re-verified | MATCH / yes | certified, re-verified |  |
| 19 | cdb_lfa_fully_differential_telescopic_ota | 12 | certified, re-verified | MATCH / yes | certified, re-verified | generic telescopic drawing: m4 gate is vbiasnd (not the D1 mirror), vbiasn/vbiasp/vbiasp1 are not ports, c2/c3 not drawn |
| 20 | cdb_lfa_non_overlapping_clock_generator | 10 | certified, re-verified | MATCH / yes | certified, re-verified | every instance is a logic gate cell drawn as a gate symbol |
| 21 | cdb_lfa_switched_capacitor_filter | 23 | certified, re-verified | MATCH / yes | certified, re-verified | drawing is the examples/ SC-filter drawing relabelled (C1/C2/C3/CA/CL) |
| 22 | cdb_lfa_telescopic_ota_fully_differential | 11 | certified, re-verified | MATCH / yes | certified, re-verified | generic telescopic drawing: m4 gate is vbiasnd (the CMFB output), not the D1 mirror |
| 23 | cdb_lfa_telescopic_ota_fully_differential_sc_cmfb | 11 | certified, re-verified | MATCH / yes | no drawing | generic telescopic drawing: m4 gate is vbiasnd (the CMFB output) |
| 24 | cdb_lfa_telescopic_ota_stacked_single_ended | 38 | certified, re-verified | MATCH / yes | certified, re-verified |  |
| 25 | cdb_pm_charge_pump | 27 | certified, re-verified | PIN_MISMATCH / yes | certified, re-verified | gate instances drawn as gate symbols |
| 26 | cdb_pm_gate_driver_dldo | 10 | certified, re-verified | MATCH / yes | certified, re-verified | Circuit_diagram_gate_driver.PNG is the conceptual diagram (resistors/switches); Schematic.PNG is the transistor drawing |
| 27 | cdb_pm_sc_dc_dc_converter_3_1 | 9 | certified, re-verified | MATCH / yes | certified, re-verified | drawing is a 3:1 series-parallel concept figure: MOS drawn as switches |
| 28 | cdb_rf_bandpass_filter | 8 | certified, re-verified | PIN_MISMATCH / yes | - | the official figure is a simplified concept drawing (capacitor bank, bias networks abstracted); it does not show every netlist device |
| 29 | cdb_rf_lna | 30 | certified, re-verified | MATCH / yes | - | the official figure is a simplified concept drawing (capacitor bank, bias networks abstracted); it does not show every netlist device |
| 30 | cdb_rf_mixer | 39 | certified, re-verified | MISMATCH / yes | - | the official figure is a simplified concept drawing (capacitor bank, bias networks abstracted); it does not show every netlist device |
| 31 | cdb_rf_oscillator | 18 | certified, re-verified | PIN_MISMATCH / yes | - | the official figure is a simplified concept drawing (capacitor bank, bias networks abstracted); it does not show every netlist device |
| 32 | cdb_wl_adder | 9 | certified, re-verified | MISMATCH / yes | certified, re-verified | drawing has a load capacitor vout-vgnd and *_adder port names that neither deck has |
| 33 | cdb_wl_double_tail_sense_amplifier | 12 | certified, re-verified | MATCH / yes | certified, re-verified |  |
| 34 | cdb_wl_linear_equalizer_2_switches | 18 | certified, re-verified | PIN_MISMATCH / yes | certified, re-verified | deck: MN03 source n4 is used by no other device and MN06 drain is n3 (drawing: right mirror feeds the right input stack) |
| 35 | cdb_wl_linear_equalizer_4_switches | 24 | certified, re-verified | MISMATCH / yes | certified, re-verified |  |
| 36 | cdb_wl_single_to_differential_converter | 6 | certified, re-verified | PIN_MISMATCH / yes | certified, re-verified |  |
| 37 | cdb_wl_transimpedance_amplifier | 5 | certified, re-verified | MISMATCH / yes | certified, re-verified |  |
| 38 | cdb_wl_variable_gain_amplifier | 18 | certified, re-verified | MISMATCH / yes | certified, re-verified | drawing shows multi-finger devices as arrays of transistors |
| 39 | cdb_wl_variable_gain_amplifier_4_level | 26 | certified, re-verified | MISMATCH / yes | certified, re-verified |  |

39/39 drawings certified and re-verified from their saved files; 39/39 independently name-bound.


Netgen verdict vs the raw deck: 27 MATCH, 1 MATCH_PROPERTY_ERRORS (expression parameters), 5 PIN_MISMATCH and 6 MISMATCH
that are naming-level only (bracketed bus pins renamed by xschem, `resistor`/`capacitor` class words in the raw decks,
dummy devices); the name-bound comparison (device names, pins, nets) passes on all 39.

## My visual comparison with the official drawings (before your review)

- Close to the official arrangement: telescopic family (6 pairs: Vinp left, Voutn left, mirror reference left, cascode
  columns, shared supply/ground lines), the testbench OTAs (2s, 5t, cascode, cm, lv-cascode), current-mirror OTA,
  five-transistor OTAs, DTSA (latch above pre-amp on one axis, VIN left), gate driver, TIA, single-to-differential,
  adder, DC-DC (switches + capacitors).
- Same elements, different arrangement: comparators (clocked: NOR gates drawn as gates on the right, core layout still
  differs; not clocked: three sections stacked instead of side by side), high-speed comparator (output inverters still
  transistors, PMOS row not split around the axis), cascode current-mirror OTA (bias generators interleaved with the
  core instead of drawn apart), equalisers and VGAs (long rows), clock generator and charge pump (gates in rows).
- Furthest from the official: both switched-capacitor filters (OTA triangle and switches are drawn, but the halves are
  not mirrored about a horizontal axis around the OTA and many nets are joined by labels), and the RF pairs (the
  official figures are concept drawings; capacitor bank and resistor networks are now blocks, the rest is drawn device
  by device).
