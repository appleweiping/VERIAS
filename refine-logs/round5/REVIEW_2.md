# Round 5, review 2: layout consistency with the official ALIGN drawings (by cause)

User request (2026-11-01): "原件对了，布局也要一致，差得很远的地方要修正。ppt更新。再来一轮，直到这些没问题了，我再来人工校对" -
the components are right; the layout must also agree with the official drawings, and the places that differ greatly
must be corrected; update the deck; iterate until these are fine, then the user proofreads.

## How layout agreement is measured now

Round 1 was judged by eye. Review 2 makes layout agreement measurable for every pair:

- **Annotations of all 39 official drawings** (`data/align_pairs/annotations/<id>.json`, ALIGN-Ref format of round 4:
  device centres in OUR device names, mirror pairs and their axis, rows, columns, functional groups, port anchors,
  rails, net presentation, netlist/drawing differences). 11 pairs reuse the adjudicated round-4 annotations of the
  same image (two annotators + adjudication); 5 re-map a round-4 annotation to our names by connectivity; 23 are new.
  Every new or re-mapped annotation was checked by a second, adversarial annotator who traced the drawing again and
  corrected it. They are evaluation data only: the generator never reads them.
- **Designer fidelity DF** (round-4 metric, `src/n2s/designer_fidelity.py`): mean of left/right order agreement,
  top/bottom order agreement, row and column grouping agreement, share of official mirror pairs drawn mirrored, port
  sides, label nets. `scripts/r5_layout_fidelity.py` scores a run; `scripts/r5_gate.py` is the no-regression gate
  (each pair certified, re-verified from its file, independently name-bound, and DF not lower than before).
- **A written diagnosis per pair** (layout differences ours vs official, each with a general drawing rule), produced
  by an agent per pair from the official drawing, its annotation and our drawing.

## Causes found and fixed in review 2 (framework, never per circuit)

| # | Cause | Pairs | Fix |
|---|---|---|---|
| C21 | Four round-1 deliverables came from jobs that ran before a later routing fix (both equalisers and the ALIGN SC filter: every candidate fell back to "all nets as labels") and were never re-run because they stayed certified | equalisers x2, SC filter | full re-run on the current code; the gate now reports the routing rung |
| C22 | The objective's aspect term measured the spread of device CENTRES: a single-column drawing is ~0 wide, so flipping one transistor's gate halved the "aspect" and the selection preferred flipped gates (TIA N1) | stacked drawings | aspect of the drawn circuit's extent (devices, ports, labels, wires; text boxes excluded), round-5 conventions only |
| C23 | Switched-capacitor networks were placed like transistor circuits (one wired tangle or a grid joined by labels); the official drawings mirror the two halves about the HORIZONTAL axis through the amplifier, run each signal path left to right, hang switches to ground towards the axis and run feedback in the outer rows | SC filters x2 | `n2s/sc_template.py` (structure from connectivity: one OTA glyph, switches = MOS gated by a clock phase, capacitors), horizontal switch glyphs, taller amplifier glyph (room for a capacitor on each input line), horizontal-axis pairs in the objective |
| C24 | Mirror-pair detection counted a device's own new mapping (a swapped self-map) and clock nets mapped to themselves as evidence, and the round-5 role rule called a switched input an internal node | SC filters (wrong pairs), cascode CM OTA (missed m22/m23, m24/m25) | evidence only from nets known before the candidate, never from identities; clocked switches pass inputs on |
| C25 | A port text next to the amplifier glyph grazed the glyph's name (severe visibility defect), so the template lost | cdb SC filter | amplifier glyph names block every grid cell they touch |
| C26 | A dummy transistor with every pin on VDD had no room for four rail glyphs; one pin stayed unattached and the whole drawing fell back to "all nets and rails as labels" | RF mixer | a device whose pins are all on one rail is drawn tied to one rail glyph |
| C27 | A gate-only netlist (clock generator) was drawn as one row of gates joined by name labels | clock generator | `n2s/logic_template.py`: gates layered left to right by logic depth, cross-coupled gates stacked in one column with their delay chains beside them |
| C28 | A stage that ends in the single output and has its own input pair was stacked on the preamplifier's axis; the official draws it to the right | unclocked comparator | round-5 intent: such a stage gets its own axis, right of the stage driving it |
| C29 | Current mirrors (shared gate and source, one diode-connected) were drawn with both gates on one side; designers draw them facing each other across the gate bar | telescopic family and others | facing-mirror orientation rule |

## Review-2 run and gate (iteration 1)

Run `results/round5/run_r5b_s0/` (seed 0, `--arms rules+r5`, all 39 pairs), deliverables
`results/round5/deliverables_r5b_s0/`, deck `results/round5/ALIGN_review_round5_v2.pptx` (status line of each slide: the
certificate, the independent check and the layout DF now and in round 1), DF table `results/round5/layout_fidelity_r5b.md`.

- 39/39 drawings certified on the saved file, re-verified from the saved bytes and independently name-bound (xschem +
  Netgen). Acceptance suite: 996 passed, the same 3 pre-existing failures as round 1; `tests/round4` 24 passed,
  `tests/round5` 12 passed (7 new for review 2).
- Gate against a re-run of the round-1 code (`scripts/r5_gate.py`, tolerance 0.02): 4 pairs clearly better (both SC
  filters 0.18 / 0.29 -> 0.83, clock generator 0.10 -> 0.49, cascode current-mirror OTA 0.44 -> 0.47), none less
  certified, two below the DF tolerance and accepted as such:
  - RF mixer 0.42 -> 0.34: round 1 had drawn every net and rail by name labels (rung 5, 109 labels; the tied-dummy fix
    C26 lets it route); the wired drawing (5 labels) places devices differently. Both are far from the official concept
    figure (open item below).
  - DC-DC converter 0.40 -> 0.38: `vin` was classified as an output in round 1 and drawn on the right; it is now an input
    on the left, as officially. Both drawings are far from the official switch ladder (open item below).

| # | pair | DF round 1 | DF review 2 | change |
|---|---|---|---|---|
| 1 | ex_double_tail_sense_amplifier | 0.53 | 0.53 | +0.00 |
| 2 | ex_high_speed_comparator | 0.77 | 0.77 | +0.00 |
| 3 | ex_high_speed_comparator_charge_flow | 0.77 | 0.77 | +0.00 |
| 4 | ex_switched_capacitor_filter | 0.26 | 0.83 | +0.58 |
| 5 | ex_telescopic_ota | 0.85 | 0.85 | +0.00 |
| 6 | ex_telescopic_ota_guard_ring | 0.88 | 0.88 | +0.00 |
| 7 | cdb_tb_single_ended_ota_testbench_2s_ota | 0.74 | 0.74 | +0.00 |
| 8 | cdb_tb_single_ended_ota_testbench_5t_ota | 0.74 | 0.74 | +0.00 |
| 9 | cdb_tb_single_ended_ota_testbench_cascode_ota | 0.66 | 0.66 | +0.00 |
| 10 | cdb_tb_single_ended_ota_testbench_cm_ota | 0.70 | 0.70 | +0.00 |
| 11 | cdb_tb_single_ended_ota_testbench_lv_cas_ota | 0.78 | 0.78 | +0.00 |
| 12 | cdb_lfa_cascode_current_mirror_ota | 0.44 | 0.47 | +0.04 |
| 13 | cdb_lfa_comparator_clocked | 0.53 | 0.53 | +0.00 |
| 14 | cdb_lfa_comparator_not_clocked | 0.40 | 0.40 | +0.00 |
| 15 | cdb_lfa_current_mirror_ota | 0.70 | 0.70 | +0.00 |
| 16 | cdb_lfa_five_transistor_ota | 0.55 | 0.55 | +0.00 |
| 17 | cdb_lfa_five_transistor_ota_stacked_single_ended | 0.86 | 0.86 | +0.00 |
| 18 | cdb_lfa_five_transistor_ota_v2 | 0.82 | 0.82 | +0.00 |
| 19 | cdb_lfa_fully_differential_telescopic_ota | 0.92 | 0.92 | +0.00 |
| 20 | cdb_lfa_non_overlapping_clock_generator | 0.10 | 0.49 | +0.39 |
| 21 | cdb_lfa_switched_capacitor_filter | 0.18 | 0.83 | +0.66 |
| 22 | cdb_lfa_telescopic_ota_fully_differential | 0.71 | 0.71 | +0.00 |
| 23 | cdb_lfa_telescopic_ota_fully_differential_sc_cmfb | 0.72 | 0.72 | +0.00 |
| 24 | cdb_lfa_telescopic_ota_stacked_single_ended | 0.54 | 0.54 | +0.00 |
| 25 | cdb_pm_charge_pump | 0.30 | 0.30 | +0.00 |
| 26 | cdb_pm_gate_driver_dldo | 0.60 | 0.60 | +0.00 |
| 27 | cdb_pm_sc_dc_dc_converter_3_1 | 0.40 | 0.38 | -0.02 |
| 28 | cdb_rf_bandpass_filter | 0.63 | 0.63 | +0.00 |
| 29 | cdb_rf_lna | 0.42 | 0.42 | +0.00 |
| 30 | cdb_rf_mixer | 0.42 | 0.34 | -0.08 |
| 31 | cdb_rf_oscillator | 0.37 | 0.37 | +0.00 |
| 32 | cdb_wl_adder | 0.72 | 0.72 | +0.00 |
| 33 | cdb_wl_double_tail_sense_amplifier | 0.43 | 0.43 | +0.00 |
| 34 | cdb_wl_linear_equalizer_2_switches | 0.43 | 0.41 | -0.02 |
| 35 | cdb_wl_linear_equalizer_4_switches | 0.38 | 0.41 | +0.03 |
| 36 | cdb_wl_single_to_differential_converter | 0.55 | 0.55 | +0.00 |
| 37 | cdb_wl_transimpedance_amplifier | 0.50 | 0.50 | +0.00 |
| 38 | cdb_wl_variable_gain_amplifier | 0.40 | 0.40 | +0.00 |
| 39 | cdb_wl_variable_gain_amplifier_4_level | 0.22 | 0.22 | +0.00 |

Mean DF over the 39 pairs: 0.562 (round-1 deliverables) -> 0.602 (review 2).

## Still far from the official drawings (next iteration)

Lowest DF after iteration 1: VGA 4-level 0.22, charge pump 0.30, RF mixer 0.34, RF oscillator 0.37, DC-DC 0.38,
unclocked comparator 0.40, VGA 0.40, equalisers 0.41 / 0.41, RF LNA 0.42, cdb DTSA 0.43, cascode current-mirror OTA 0.47,
clock generator 0.49 (structure right, drawn too tall). Prepared and running (second worktree, gate pending):
- one symmetry axis per differential signal path (`mirror_pairs.unify_axis_groups`: the recognizer splits the
  comparators' input pair and latch, the telescopic FD OTA, into two axis groups), stacked stages sharing the host's
  axis (coaxial composition on with the round-5 conventions), mirror partners propagated along series stacks
  (cascode CM OTA m10/m11, equaliser tail stacks MN04/MN06, MN05/MN07).
Planned from the per-pair diagnoses: bias-generator stacks as their own column beside / below the core (cascode and
current-mirror OTAs, telescopic with bias), per-half output buffers on their own side of the axis (high-speed
comparator), precharge switches at the height of the node they reset, a switch-ladder drawing for SC converters
(DC-DC), compact gate rows (clock generator).

## Iteration 2 (causes C30-C33)

| # | Cause | Pairs | Fix |
|---|---|---|---|
| C30 | Rails were declared by name only: `vps` (the wireline circuits' positive supply, reached only through load resistors) was never a supply, and the inference then took the loaded outputs `vout1/vout2` of the VGAs for supplies | VGA x2, equalisers, single-to-differential, adder | `n2s.intent.topology_supplies`: a non-signal port reached only through loads (and PMOS sources) whose other ends are drains is the supply; declared to the role map (round-5 runs) |
| C31 | The recognizer split one differential path into two pair groups (input pair vs latch), so the placement used two symmetry axes | DTSA x2, comparators, high-speed comparator, FD telescopic OTAs | `mirror_pairs.unify_axis_groups`: one pair group per intent axis group; stacked blocks share the host's axis (coaxial composition on for round 5) |
| C32 | A stage made only of per-half output inverters was stacked above the core | high-speed comparator x2 | such a stage keeps the shared axis but gets no vertical relation (the solver puts each inverter beside its half) |
| C33 | Mirror partnership stopped where a single-ended branch breaks the strict net map | cascode CM OTA (m10/m11), equalisers (tail stacks) | partners propagate along private series nodes |

Run `results/round5/run_r5c_s0/`, deliverables `results/round5/deliverables_r5c_s0/` (39/39 certified, re-verified,
independently name-bound), deck `results/round5/ALIGN_review_round5_v3.pptx`, DF table
`results/round5/layout_fidelity_r5c.md`. Gate against iteration 1: 5 pairs better (VGA 0.40 -> 0.77, VGA 4-level
0.22 -> 0.59, cdb DTSA 0.43 -> 0.71, equaliser 0.41 -> 0.50, unclocked comparator 0.40 -> 0.46), two small trade-offs
accepted (clocked comparator 0.53 -> 0.50: the core is now one symmetric block with the NOR latch centred instead of on
the right; FD telescopic 0.92 -> 0.89: same structure, one axis), none less certified.

Tried and NOT kept: a bias reference (diode whose gate net only biases) forced left of the paired core as a soft
precedence - one large gain (cdb 5T OTA 0.55 -> 0.83) but five losses of 0.03-0.07 (testbench OTAs, telescopic OTAs);
it needs a narrower rule (height of the biased devices, mirror-copy adjacency).

| # | pair | DF round 1 | iteration 1 | iteration 2 |
|---|---|---|---|---|
| 1 | ex_double_tail_sense_amplifier | 0.53 | 0.53 | 0.53 |
| 2 | ex_high_speed_comparator | 0.77 | 0.77 | 0.75 |
| 3 | ex_high_speed_comparator_charge_flow | 0.77 | 0.77 | 0.75 |
| 4 | ex_switched_capacitor_filter | 0.26 | 0.83 | 0.83 |
| 5 | ex_telescopic_ota | 0.85 | 0.85 | 0.85 |
| 6 | ex_telescopic_ota_guard_ring | 0.88 | 0.88 | 0.88 |
| 7 | cdb_tb_single_ended_ota_testbench_2s_ota | 0.74 | 0.74 | 0.74 |
| 8 | cdb_tb_single_ended_ota_testbench_5t_ota | 0.74 | 0.74 | 0.74 |
| 9 | cdb_tb_single_ended_ota_testbench_cascode_ota | 0.66 | 0.66 | 0.66 |
| 10 | cdb_tb_single_ended_ota_testbench_cm_ota | 0.70 | 0.70 | 0.70 |
| 11 | cdb_tb_single_ended_ota_testbench_lv_cas_ota | 0.78 | 0.78 | 0.78 |
| 12 | cdb_lfa_cascode_current_mirror_ota | 0.44 | 0.47 | 0.47 |
| 13 | cdb_lfa_comparator_clocked | 0.53 | 0.53 | 0.50 |
| 14 | cdb_lfa_comparator_not_clocked | 0.40 | 0.40 | 0.46 |
| 15 | cdb_lfa_current_mirror_ota | 0.70 | 0.70 | 0.70 |
| 16 | cdb_lfa_five_transistor_ota | 0.55 | 0.55 | 0.55 |
| 17 | cdb_lfa_five_transistor_ota_stacked_single_ended | 0.86 | 0.86 | 0.86 |
| 18 | cdb_lfa_five_transistor_ota_v2 | 0.82 | 0.82 | 0.82 |
| 19 | cdb_lfa_fully_differential_telescopic_ota | 0.92 | 0.92 | 0.89 |
| 20 | cdb_lfa_non_overlapping_clock_generator | 0.10 | 0.49 | 0.49 |
| 21 | cdb_lfa_switched_capacitor_filter | 0.18 | 0.83 | 0.83 |
| 22 | cdb_lfa_telescopic_ota_fully_differential | 0.71 | 0.71 | 0.71 |
| 23 | cdb_lfa_telescopic_ota_fully_differential_sc_cmfb | 0.72 | 0.72 | 0.72 |
| 24 | cdb_lfa_telescopic_ota_stacked_single_ended | 0.54 | 0.54 | 0.54 |
| 25 | cdb_pm_charge_pump | 0.30 | 0.30 | 0.30 |
| 26 | cdb_pm_gate_driver_dldo | 0.60 | 0.60 | 0.60 |
| 27 | cdb_pm_sc_dc_dc_converter_3_1 | 0.40 | 0.38 | 0.38 |
| 28 | cdb_rf_bandpass_filter | 0.63 | 0.63 | 0.63 |
| 29 | cdb_rf_lna | 0.42 | 0.42 | 0.42 |
| 30 | cdb_rf_mixer | 0.42 | 0.34 | 0.34 |
| 31 | cdb_rf_oscillator | 0.37 | 0.37 | 0.37 |
| 32 | cdb_wl_adder | 0.72 | 0.72 | 0.72 |
| 33 | cdb_wl_double_tail_sense_amplifier | 0.43 | 0.43 | 0.71 |
| 34 | cdb_wl_linear_equalizer_2_switches | 0.43 | 0.41 | 0.50 |
| 35 | cdb_wl_linear_equalizer_4_switches | 0.38 | 0.41 | 0.43 |
| 36 | cdb_wl_single_to_differential_converter | 0.55 | 0.55 | 0.55 |
| 37 | cdb_wl_transimpedance_amplifier | 0.50 | 0.50 | 0.50 |
| 38 | cdb_wl_variable_gain_amplifier | 0.40 | 0.40 | 0.77 |
| 39 | cdb_wl_variable_gain_amplifier_4_level | 0.22 | 0.22 | 0.59 |

Mean DF: round 1 0.562, iteration 1 0.602, iteration 2 0.630.
