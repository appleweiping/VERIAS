# Round 7, review 4: layout fixes by cause, the body-tie line, and the generality test

User request (2026-11-01, `refine-logs/round7/HANDOFF.md` §1): explain the body-tie line seen in the small drawings and
missing in the large ones; fix the layout problems; then test generality on a batch of circuits never seen; confirm the
framework is good enough.

## 1. The body-tie line

The short line inside the transistor symbol of the primitive cells is the body tied to the source (`nmos_lt3` /
`pmos_lt3`: bulk = own source). In the large drawings a MOS whose bulk is its own source at a non-rail node was drawn
as a 4-terminal symbol with a separate bulk wire (the 5T OTA's input pair: one wire from m0's body to m2's body along
the gate line, which reads like a connection between the inputs). Round 7 draws every such device with the body-tied
glyph in every drawing (flag `bodyfinal`). Drawing the glyph during the search (`bodysource`) changed which arrangement
the objective selects on several pairs (DTSA -0.22) although the glyph says nothing about the layout; so the glyph is
applied to the CHOSEN placement after selection: the drawing is redrawn with the same placement and labels, mirrored as
selected, and kept only if it verifies at no higher rung with no more defects. A MOS whose bulk is on the rail of its
type keeps the plain 3-terminal symbol (bulk implied on the rail); a bulk elsewhere keeps the 4-terminal symbol with
its bulk wire.

## 2. How the causes were found

Six diagnosis agents (one per circuit family: OTA / bias, telescopic, comparators, power / logic, RF, wireline)
compared every far pair's drawing with its official drawing, traced each difference into the code and checked the
candidate pools; their findings are in `refine-logs/round7/diag_*.json`. Each proposed rule was implemented behind its
own flag (by the lead or by an implementation agent in an isolated worktree), tried on the pairs it touches and on the
pairs it could hurt, merged only when no touched pair dropped by more than 0.02 DF, and then gated on all 55 pairs.

## 3. Causes and fixes (all in the production arm `rules+r5+r7`, `scripts/r4_run_designer.py` R7_FLAGS)

| # | Cause | Flag | Main effect |
|---|---|---|---|
| C41 | A port's outward side was judged against the centre of the whole drawing; a bias block beside the core moved it, the bias pins wrapped around the core and the official bias-left arrangement lost on crossings | `portaxis` | a2019 Visio 0.71 -> 0.93, cdb FD telescopic x2 0.71 -> 0.93 |
| C42 | A device-level flip move undid the facing current mirror to save one bend | `facelock` | testbench 5T / lv-cascode / cascode, ex telescopic +0.03 to +0.06 |
| C43 | No convention placed a current-mirror reference (13 of 13 official drawings: in the outputs' row, left of them, gates facing) | `refmirror` | 5T OTA 0.55 -> 0.82 |
| C44 | Netlists that size every device by its own name (`w='m5_w*1'`) hid all mirror pairs; partnership did not cross to the complementary device on a private drain node | `pairsizes` | testbench cascode 0.66 -> 0.81, lv-cascode 0.78 -> 0.86 |
| C45 | Two stages joined by a load current mirror were stacked; the official drawings put them side by side | `loadmirror` | current-mirror OTA, testbench CM OTA |
| C46 | Nothing kept current flowing down a private series stack | `flowmiss` | current-mirror OTA 0.70 -> 0.81 (with C45, C47) |
| C47 | A second symmetry axis cost the same however many pairs left the shared one | `axispair` | (with C45, C46) |
| C48 | Clock / phase nets drawn only as labels still pulled devices together in the leaf placement (latch outermost) | `labelfree` | high-speed comparators 0.75 -> 0.87 (with C49) |
| C49 | Which member of a mirror pair goes left was a free tie (each latch member touches both nodes) | `halves` | (with C48) |
| C50 | A row bus of rail pins sealed in the drain exits of the devices between them; such placements fell back to all labels | `railtee`, `railintent` | charge pump, comparators |
| C51 | The leaf placement saw rails by name only (the wireline circuits' `vps` was no rail there) | `railaware` | wireline loads in the top row |
| C52 | Parallel replica cells (a VGA's gain steps) were interleaved | `replicas`, `chainrows` | VGA 0.78 -> 0.94, VGA-4 0.59 -> 0.95 |
| C53 | An inverter-like column (TIA, adder, phase splitter) was not drawn about its horizontal input / output line | `invcolumn`, `biastee` | TIA 0.50 -> 1.00, adder 0.66 -> 0.87 |
| C54 | The aspect term rewarded a gate flip / a wire detour | `aspectglyph` | TIA |
| C55 | Same-kind pairs on one differential drain pair were split over rows | `stagerow` | oscillator 0.37 -> 0.69 (with C57) |
| C56 | A Gilbert cell's commutating quad had no nested-symmetry convention | `quad` | mixer 0.34 -> 0.66 (with C57-C59) |
| C57 | Cross-half gate nets (LO phases, injection gates) were wired across the core | `splitlabels` | oscillator, mixer |
| C58 | A supply-to-node chain of passives was not one column | `chains` | LNA |
| C59 | Gate coupling / bias passives were not kept with their transistor; dummies and decaps sat in the core | `gatenet` | mixer |
| C60 | An output port was inferred as a rail by topology (three switch sources on the SC converter's vout) | `outnotrail` | DC-DC 0.38 -> 0.50 |
| C61 | No convention for a switched-capacitor network without an amplifier (SC power converter) | `scladder` | DC-DC 0.50 -> 1.00 |
| C62 | Logic-gate cells were not gates in the recognizer (inputs read, output drives) | `glyphio` | clock generator, charge pump |
| C63 | A latch with delay chains (non-overlapping clock generator) had no logic-diagram convention | `logicloop` | clock generator 0.49 -> 0.89 |
| C64 | Two input paths converging on one output stage (charge pump) were drawn as one flow | `converge` | charge pump 0.30 -> 0.64 |
| C65 | A latch fed through mirror copies of the preamplifier's loads was stacked above it | `latchside`, `sidesplit`, `sevstep` | unclocked comparator 0.47 -> 0.66 |
| C66 | Body-tie line inconsistent between small and large drawings (§1) | `bodyfinal` | every bulk-on-own-source MOS |
| G1-G7 | Generality defects found on unseen development cells (§5) | `dsrail`, `sizetext`, `quietcards`; P1-P3 no flag | ingest, ports, name binding, routing |

Metric fixes (scoring only, applied to every drawing compared): a two-terminal passive pair reflected with its ends
swapped is a mirror image (it looks the same); a label on a net that touches no device the official drawing shows is
not scored (an official drawing that omits part of the netlist has nothing to compare it with). Neither changes any
round-6 score except the single-to-differential converter (0.55 -> 0.75, its resistor pair drawn mirrored).

## 4. Tried and not kept

- Latch pulled to the axis (`xcinner`): replaced by C48 + C49.
- Split transistors (Mx / Mxs) as one stack (`splitstack`): the stacked telescopic arrangement turned tall and narrow.
- Body-tied glyph during the search (`bodysource`): changes the selected arrangement; replaced by `bodyfinal`.
- Passive ends free in the objective (`endsfree`): bandpass 0.63 -> 0.41 (kept in the metric only).
- Rail buses cut at other nets' pins everywhere (`railrun`): clocked comparators and DTSA lower.
- The comparator conventions on every proposal (instead of intent proposals with a fallback): clocked comparator and
  bandpass much lower.

## 5. Results (final gate g5, 2026-11-02, code 246b68a; `results/round7/`)

All 55 pairs, production arm `rules+r5+r7`, seed 0 (`results/round7/run_r7_s0`, deliverables
`results/round7/deliverables_r7_s0`, deck `results/round7/ALIGN_review_round7.pptx`):

- 55/55 certified, re-verified from the saved file, independently name-bound (xschem + Netgen MATCH).
- ngspice: 55/55 equivalent; 973/973 mutants as expected (`results/round7/ngspice_r7`).
- Layout fidelity DF (50 scored pairs; the 5 single-device / dummy primitive cells have no layout terms), both rounds
  scored with the round-7 metric (`results/round7/layout_fidelity_r7.md`, gate `results/round7/gate_r7.md`):

| | round 6 | round 7 |
|---|---|---|
| mean DF | 0.701 | 0.849 |
| median DF | - | 0.874 |
| pairs below 0.50 | 9 | 0 |
| pairs below 0.60 | 16 | 3 |
| pairs at or above 0.80 | 15 | 36 |
| pairs at or above 0.90 | - | 18 |

- 30 pairs better than round 6 (by more than 0.02), none worse; the largest change down is the wireline DTSA, 0.707 ->
  0.689 (-0.018, within the 0.02 tolerance: the latch halves now kept by `halves`, one position term lower).
- The lowest pairs: LNA 0.53 (the official sketch draws 10 of 30 devices), ex DTSA 0.53, mixer 0.59, DLDO gate driver
  0.60, charge pump 0.64, unclocked comparator 0.66.
- The deliverables of g5 are byte-identical to those of g4 (6eab278): the generality follow-up changed no ALIGN
  drawing. The pre-freeze fixes found on NSX-dev cells (hierarchical cells, BJT / diode checks, the time budget
  bounding a drawing in progress; HANDOFF 2026-11-02) were gated again: g7 (1294768) and g8 (ac82903, the frozen
  code) are byte-identical to g5, 55/55 certified and name-bound, ngspice 973/973; slowest ALIGN job 507 s (budget
  900 s).

## 6. Generality test

`refine-logs/round7/GENERALITY_PROTOCOL.md` (fixed before the sample exists) and `GENERALITY_RESULTS.md`.
