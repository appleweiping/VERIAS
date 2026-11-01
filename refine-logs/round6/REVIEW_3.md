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

## Results

(filled after the final run: gate, DF, ngspice)
