# Round 6, review 3: easier pairs, framework fixes by cause, ngspice verification

User request (2026-11-01, HANDOFF.md section 1): add simple and medium ALIGN pairs (official netlist + correct official
drawing) beside the 39, test the framework on them, fix the framework so every drawing agrees with its official drawing
(unless the official drawing itself is wrong) without breaking another pair, deliver a new plain deck (netlist | ours |
official per slide; easier pairs first, the 39 kept), and verify the drawings with ngspice (no Virtuoso available).

## New pairs (refine-logs/round6/PAIRS.md)

13 simple pairs (the ALIGN primitives table: one cell = one official drawing, the primitive's official template = the
netlist), 3 medium pairs (a second official drawing of the clocked comparator; the 2019 telescopic OTA drawn as a Visio
figure and as a Virtuoso screenshot, with the exact netlist from the 2019 design database). Every pair was traced by one
agent and adversarially re-traced by a second; 25 further candidates were examined and rejected (duplicates of existing
drawings, drawings with errors, near matches).

## Causes found and fixed in round 6 (framework, never per circuit)

| # | Cause | Pairs | Fix | Kept |
|---|---|---|---|---|
| C34 | The xschem export wrote a two-pin X-called passive (ALIGN `xr0 a b resistor l=..`, Spectre `C0 (a b) mimcap ..`) without its model word, so the drawing's own netlist read as a call of a subcircuit named by its last node (found by the new ngspice check) | charge pump, RF mixer | the xschem writer keeps the model word whenever the SPICE writer does (`eda/xschem.py` `_keeps_model`) | yes |
| C35 | A one- or two-transistor cell without rails (an ALIGN primitive) was drawn like a circuit: pairs stacked vertically, pins at the side of the drawing, a bulk wire | all 13 primitives | `n2s/cell_template.py`: transistors upright, a pair side by side and mirrored, facing each other unless both gates are separate input pins, the lower-numbered device left; preferred when it verifies as soundly as the best search candidate | yes |
| C36 | Pins could only leave sideways; ALIGN draws a drain's pin at the end of a lead going up and a source's going down | primitives | vertical pin glyphs `port_up` / `port_down` (registered in the verifier's shape table) | yes (primitive cells) |
| C37 | A bulk tied to its own source was drawn with a bulk wire; ALIGN draws a 3-terminal symbol | primitives | `nmos_lt3` / `pmos_lt3` glyphs: the 3-terminal symbol with the body joined to the source inside it; the readers already take `*_lt3` as bulk = source | yes (primitive cells) |
| C38 | A gate-glyph network driven by a transistor core (the clocked comparator's NOR latch) was placed inside the core with long wires; both official drawings draw it as its own block beside the core, joined by name. Only for a SINK network (one connected network whose outputs no transistor uses): the charge pump's gates drive its switches and its official drawing keeps each gate next to them | clocked comparator (x2) | `logic_template.block_beside` (the block laid out as a logic diagram right of the core), split nets in realize (each block's pins wired inside it, one name label per block), the intent's `split_nets` in the objective (two names intended, more cost as usual) | yes |
| C39 | An output pin between two stacked transistors hung off one transistor pin; when that pin's side was taken by the device text the wire made a loop; the official drawings tap the output from the middle of the stack wire | telescopic OTAs, cascode stacks | `Repr.port_tap` | yes |
| C40 | (tried) a lone device stacked over its only same-kind series partner | clocked comparator +0.06 DF | `LeafSpec.series_cols` | NO: high-speed comparator x2 -0.04 (input pair pulled apart under the latch); ablation flag `seriescols` |

## ngspice verification (scripts/r6_ngspice_check.py)

For every delivered drawing two netlists are simulated and compared: the ORIGINAL netlist (the generation input built
from the official files, read by the script's own SPICE / Spectre reader - nothing of the project's parser on that side)
and xschem's own netlist of the delivered drawing (connectivity from the drawing geometry). Both are flattened to
primitive devices with the same generic models (level-1 MOS, polarity from the model name; R / C / L values from their
parameters, an unresolved expression mapped to a value derived from its text), a voltage source on every port (one
realistic vector, four random ones, each source with its own AC magnitude and phase), DC operating point and AC at five
frequencies per vector. Compared: the voltage / phasor at every terminal of every device (devices matched by instance
name; MOS drain / source and the two ends of a passive as unordered pairs), every port current, every device's values,
and the structure (each net described by the terminals it touches, so a dangling dummy moved to another dangling net is
also seen). Mutation test per drawing: twelve terminal moves, a gate / drain swap and a value scaled by 1.1 must be
detected; a drain / source swap and a reshuffled, renamed netlist must not.

## Results (final run)

Run `results/round6/run_r6c_s0/` (seed 0, `--arms rules+r5`, all 55 pairs; code = this commit), deliverables
`results/round6/deliverables_r6c_s0/`, deck `results/round6/ALIGN_review_round6.pptx` (simple pairs first, then
medium, then the 39), layout fidelity `results/round6/layout_fidelity_r6c.md`, gate `results/round6/gate_r6c.md`,
ngspice `results/round6/ngspice_r6c/NGSPICE.md`.

- **Certification**: 55/55 drawings certified, re-verified from the saved file and independently name-bound (xschem +
  Netgen); Netgen against the raw deck 40 MATCH (charge pump and mixer now MATCH after C34; the others are the naming /
  parse artefacts of round 5 and the parenthesised 2020 templates of prim_ccp / prim_ls).
- **ngspice**: 55/55 electrically and structurally equivalent to their original netlists; 973/973 mutants as expected
  (12 terminal moves, a gate / drain swap, a value scaled by 1.1, a size parameter doubled as written and a model
  flavour swap - all detected; a drain / source swap and a reshuffled renamed netlist - not detected).
- **Layout fidelity (the 39)**: mean 0.630 -> 0.637; better: clocked comparator 0.50 -> 0.71 (C38), RF LNA 0.42 -> 0.49,
  two-switch equaliser 0.50 -> 0.54 (C39); one exception: adder 0.72 -> 0.66 (see below). Every other pair unchanged.
- **Layout fidelity (new pairs, annotations by two agents)**: two-device primitives 1.00 (prim_dp 0.90), telescopic OTA
  Visio 0.71 / Virtuoso 0.80; clocked-comparator redraw 0.59 (that drawing puts the NOR latch BELOW the core, the
  other official drawing to its right, as we do: 0.71 against that one); single-device primitives have no DF (the
  metric needs two devices). All 16 annotations were written by one agent and re-traced by a second.

**Gate exception (recorded)**: cdb_wl_adder 0.72 -> 0.66. The output tap (C39) is right for this circuit - the official
drawing takes vout from the middle of the transistor stack - but with it a candidate that puts the load resistor R2
(vps to vout) into the stack scores best; the official draws R2 in a column beside the stack. Neither drawing has the
official arrangement; the missing convention is "a load from a supply to a stack's output node drawn beside the stack"
(next iteration).

## Code review (workflow r6-review-changes) and what was done

Confirmed weaknesses of the ngspice check, all fixed before the final check: a MOS with both w and nfin ignored nfin;
model / master names were not compared; an instance multiplier m= on a cell was not applied; an unresolved positional
value took a fixed default; an undefined cell named n... / p... could be read as a MOS; global supplies (vdd!) were not
driven; distinct ports could collide after name sanitising. The check now also compares every parameter as written
(expressions by their value in each side's scope), drives global nets, and simulates both netlists in one canonical
device order (equivalent netlists give identical ngspice decks, so an ill-conditioned latch cannot differ by pivoting).
Deferred - records only, no drawing, selection or verdict changes (12 findings in all, 8 confirmed, 4 refuted; the
ngspice and provenance ones are fixed):
- the designer cost recorded for a primitive-cell candidate can belong to its left/right mirror image (the side vote or,
  when the vote is 0, the direction rule mirrors it in `DesignerPool.dco`, but cells are never mirrored when
  delivered). The cell is selected by rule (verified / hard / severe only), so only the recorded number is wrong; it
  hits prim_cmfb, whose row.json records DCO 4.25 for a delivered drawing that scores 2.25. Fix: no mirroring of a
  template_cell in dco();
- block candidates (logic block beside the core) are recorded with stage 'arr' and no parent; the delivered
  comparator drawing (#24) comes from the refined candidate #10 (move:bmirror). Fix: record parent=base idx;
- the split-net objective allows exactly two names per split net (true for both split nets today; a net feeding two
  gate pins of the block would be charged one extra name).

## Known remaining differences (for the user's review)

- Clocked comparator core: the cross-coupled latch pairs sit outermost and the reset switches inside; the official puts
  the latch pairs innermost (shorter cross wires). Candidate rule: cross-coupled pairs nearest the axis.
- 2019 telescopic OTA: the bias reference (I3 and the diode m4) is drawn above the core; the official puts it at the
  left with the mirror at the bottom (the round-5 bias-left rule was mixed and is still not kept).
- Adder: load resistor beside the stack (above).
- The 39: as in REVIEW_2 (RF mixer / oscillator, DC-DC switch ladder, charge pump, equaliser bridges, clock generator
  height).
