# Round 7: generality test on unseen circuits - results

Protocol: `refine-logs/round7/GENERALITY_PROTOCOL.md` (fixed before the sample existed; §7 and deviation 5 added
before the draw). This file records the freeze, the draw, the one-shot results (never replaced) and anything done
after them (labelled separately).

## 1. Freeze and draw

- Method under test: the framework at commit `dae82b5` (local annotated tag `r7-generality-freeze`; marker
  `data/locked/nsx_v1/r7_freeze.json`), production arm `rules+r5+r7`, seed 0, LLM-free. Framework code identical to
  the commit gated on all 55 ALIGN pairs as g8 (`ac82903`: 55/55 certified, re-verified, name-bound; ngspice 55/55,
  973/973 mutants; deliverables byte-identical to `results/round7/deliverables_r7_s0`); only the sampler
  (`draw_r7.py`, deviation 5) and records differ.
- Published by pushing the freeze commit on the working branch (deviation 5: tag pushes are refused by this
  session's git proxy); origin's branch head checked equal to `dae82b5`, then T_push = 2026-11-02T04:46:59Z.
- R_dev = 33094874 (T1 + 86400 s, T1 = committer time of `65b62d4`); R_test = 33597352, the first quicknet round at
  or after T_push + 600 s (available 04:57:00Z; drawn 04:57:15Z). Both beacons fetched from api.drand.sh and checked
  (round number; randomness = sha256(signature)): R_dev randomness `94e80e08...`, R_test `7833303d...`.
- Manifest `data/locked/nsx_v1/r7_sample.json` (sha256 `dc7d01d4...6675`), drawn by the locked rules of
  `scripts/nsx_tools/draw.py` (dev split: 10 of 61 projects excluded; test order SHA256(seed || cell id); quotas,
  caps <= 2 per project and <= 4 per author, G-fill as registered).
- The sample: 51 cells (quota 56; caps and the G-fill rules leave 5 slots unfilled; moves: sky130/L -> sky130/M 1,
  sg13g2/S -> sky130/S 2, sg13g2/M -> sky130/M 2). Strata: sky130 S 10, M 11, L 7, H 4; sg13g2 S 6, M 6, L 3, H 4.
  39 projects, 34 author clusters; 4 to 53 devices (flattened).

## 2. Disclosures

- Quarantined P0 cell `c_5b60e850a224` (a ceiling-pair partner listed in candidates.json, not a frame cell; it went
  through the dev pipeline before the blinding guard was strengthened; excluded from everything; it cannot be
  sampled).
- Protocol deviations 1-5 (§3 of the protocol), all recorded before the draw.
- Development before the freeze, on NSX-dev P0 cells only (protocol §7): the generality fixes P1-P8 and the
  follow-up; the hierarchical-cell fixes (four hierarchical P0 cells); BJT / diode support in the ngspice check; the
  search budget bounding a drawing in progress; an input-side check of all 101 usable P0 cells.
- Nothing in the framework was changed between the freeze and the end of the one-shot run.

## 3. One-shot results (frozen code; run directory `/tmp/claude-0/r7/nsx_test`, copied to `results/round7/nsx_test/`)

Harness restarts (the method was not changed; recorded before any result was looked at):
- Attempt 1 (04:57): the input builder (`make_inputs.py`) numbered items over the dev pool only and raised KeyError
  on the first sampled cell; no input was built and the framework ran on no cell. Fix 4cf2a0e: sampled cells are
  numbered as the registered loader does (`nsx_v1`: pool v1, nsx<k>); the C-raw input depends only on the cell id.
- Attempt 2 (05:00): the input builder raised on one cell (its C-raw deck kept an unflattened sub-cell instance and
  could not be read back) and left the 19 cells after it unbuilt; the run was stopped about 5 minutes into the run
  step (6 jobs had finished; their outputs were not opened; kept as `/tmp/claude-0/r7/nsx_test_attempt2`). Fix
  94824fc: one cell's failure is that cell's ingest failure, and a cell the frozen loader marks ingest_ok=False
  (unknown models, unresolved sub-cells) gets no deck - an ingest failure, never a black-box input.
- Attempt 3 (05:04): the one-shot run reported below (all 51 cells through every step).


### 3.1 Measures (intention to treat over all 51 sampled cells; `results/round7/nsx_test/STATS.json`, `SUMMARY.md`)

| measure (protocol §4) | one-shot result |
|---|---|
| 1. ingest (C-raw input built) | 44 / 51 |
| 2. certified, re-verified and independently name-bound | 35 / 51 (Netgen MATCH 35) |
| 3. ngspice equivalent | 35 / 51; mutants as expected 629 / 630 |
| C-raw = designer netlist, drawing maps back (independent check) | 34 / 51 |
| 4. DF vs the designer's drawing (35 cells with an accepted reference and a certified drawing) | mean 0.438, median 0.383; 13 / 35 below 0.30 (ALIGN, same framework: 0.849) |
| 6. runtime per cell | median 65 s, max 943 s; no timeout; 9 cells reached the 900 s search budget |
| 5. visual review | two independent reviewers + verification (§3.3) |

Rungs of the 44 drawn cells: 35 at rung 0, 1 at rung 1, 1 at rung 3, 7 unverified (rung 6: no drawing verified,
not even the all-label fallback).

### 3.2 Failures by cause (16 of 51 cells fail a hard requirement)

| cause | cells | kind |
|---|---|---|
| D/S-swapped MOS keeps its per-terminal parameters (sky130 `ad/as`, `pd/ps`, `nrd/nrs` differ by terminal): the drawn drain carries the source's area, every candidate fails the certificate | 6 (c_055d009cee01, c_30f9107d3caf, c_59777bbdab4e, c_9167c4c8cfe8, c_e2f79f8eee41, c_e3023d9d7ac7) | framework |
| unresolved multiplicity (`m=M_P`: a designer's parameterized cell without values) compared as a value on one side and as text on the other | 1 (c_de85829562a7) | framework |
| certified but not independently name-bound | 2 (c_39862f957bc0 Netgen MATCH; c_7072a47e4098 Netgen PIN_MISMATCH) | to diagnose |
| one net declared as several ports (`nclk` x3, `GND` x2): the ngspice check compares port lists | 2 (c_a55f6cb6e93d, c_38cb3f49a61c) | checker / input |
| IHP RF devices (`rfnmos`, `rfcmim`) unknown to the PDK converter | 2 (c_435b7018b84e, c_a277ddafe7e2) | framework (ingest) |
| repository Tcl hook needed to netlist the cell (never executed: safety rule) | 3 (c_01f5b7f8b8af, c_4274e02010c4, c_78541b2770e9) | policy |
| sub-cells referenced but not defined in the cell's netlist (`sky130_cm_levelshifter`, ...) | 1 (c_47e661beb675) | input incomplete |
| the designer's netlist line is malformed (parameters without separating spaces) | 1 (c_337a95e4165d) | input error |

Checker limits found (no drawing at fault): the C-raw check does not evaluate sub-cell parameter expressions
(`l=L_N/2` vs the framework's 10 um, c_c078c83bf9f4, connectivity reported NO); the ngspice control mutant "swap
drain / source" of a latch moved the bistable DC operating point (c_00d9dfa3546b, the drawing itself equivalent).

## 5. After the one-shot run (protocol §6; separately labelled, the one-shot numbers above stand)

### 5.1 Fixes by cause (general rules; each first confirmed on the cells that showed the cause)

| # | cause (one-shot cells) | fix | single-cell re-run after the fix |
|---|---|---|---|
| F1 | a MOS drawn with drain / source exchanged left `ad/as`, `pd/ps`, `nrd/nrs` on the drawn roles (6 sky130 cells: every candidate unverified) | `n2s.realize.swap_ds_attrs`: the per-terminal parameters travel with their terminal (as `n2s.semantics` intends) | c_59777bbdab4e: 24/24 candidates verified at rung 0; certified, name-bound, ngspice 18/18, C-raw ok |
| F2 | an unresolved multiplicity (`m=M_P`) got the counting fallback 1 as its value on the input side only (1 cell) | flatten: an unresolved m stays unresolved | c_de85829562a7: certified, name-bound, ngspice 17/17, C-raw ok |
| F3 | a bus pin list `ctl[15],...,ctl[0]` read as one port (1 cell, Netgen PIN_MISMATCH) | `n2s.datasets.spice_ports` splits bus lists | c_7072a47e4098: certified, name-bound, ngspice 18/18, C-raw ok |
| F3' | the name-binding check read only the first line of the drawn cell's `.subckt` (1 cell) | `scripts/r4_native_lvs.name_bound` joins continuation lines (checker) | c_39862f957bc0: name-bound, ngspice 18/18, C-raw ok |
| F4 | a net declared as several pins (`nCLK nCLK nCLK`, `GND GND`) kept as repeated ports (2 cells, ngspice port lists differ) | `spice_ports`: one port per net | c_a55f6cb6e93d, c_38cb3f49a61c: certified, name-bound, ngspice 18/18, C-raw ok |
| F5 | IHP RF devices `rfnmos` / `rfcmim` unknown to the PDK converter (2 cells not ingested) | PDK registry aliases (rfnmos, rfpmos -> MOS; rfcmim -> capacitor with body) | c_435b7018b84e, c_a277ddafe7e2: ingested, certified, name-bound, ngspice 18/18, C-raw ok |
| F6 | the C-raw check did not evaluate sub-cell parameter expressions, read ports differently from the loader and compared bus ports in the wrong spelling (checker only) | `check_craw`: expression evaluation, the loader's port rule, xschem spelling | c_c078c83bf9f4 C-raw ok |

Not fixed (not framework faults): 3 cells need a repository Tcl hook to be netlisted (the pipeline never runs
repository code), 1 cell's netlist references sub-cells it does not define, 1 cell's netlist line is malformed by
the designer's own quoting. They stay ingest failures in every count.

### 5.2 Sample 1 re-run after F1-F6 (framework `a68c19e`; run `/tmp/claude-0/r7/nsx_test_after`, copied to `results/round7/nsx_test_after/`)

Same 51 cells, same harness, every step (intention to treat). Two checker defects found in this re-run were fixed
(F7, F8 below) and applied to the same drawings; both readings are kept (`STATS_asrun.json`, `STATS.json`).

| measure | one-shot (§3.1) | after F1-F6, checkers as run | same drawings, checkers F7 |
|---|---|---|---|
| 1. ingest | 44 / 51 | 46 / 51 | 46 / 51 |
| 2. certified, re-verified, name-bound | 35 / 51 | 46 / 51 (Netgen MATCH 44) | 46 / 51 |
| 3. ngspice equivalent | 35 / 51 | 44 / 51 | 46 / 51 |
| mutants as expected | 629 / 630 | 821 / 827 | 827 / 827 |
| C-raw = designer netlist, drawing maps back | 34 / 51 | 45 / 51 | 45 / 51 |
| 4. DF (cells with an accepted reference) | 0.438 (35 cells), 13 below 0.30 | 0.432 (42 cells), 16 below 0.30 | (unchanged) |
| 6. runtime | median 65 s, max 943 s | median 46.5 s, max 973 s; no timeout; 7 at the 900 s budget | |

- Every ingested cell is drawn at rung 0 (44), 1 (1) or 3 (1); no all-label fallback, no unverified cell.
- The 5 cells not ingested are input problems, not framework faults: 3 need a repository Tcl hook to be netlisted
  (never executed), 1 references sub-cells it does not define, 1 has a malformed designer netlist line.
- DF on the 35 cells drawn in both runs: 0.438 -> 0.439 (F1-F6 do not touch the layout). The 7 newly drawn cells
  score 1.00, 0.41, 0.43, 0.07, 0.29, 0.33, 0.28. ALIGN mean of the same framework: 0.849.

Defects found in this re-run (fixed after it, §5.3): two drawn cells that ngspice simulates identically (worst
deviation 0 and 1e-16) were reported DIFFERENT because the static parameter comparison read `ad/as` by key on a
dummy drawn with drain and source exchanged (F1 keeps them with their terminal); the controls of two multistable
cells flipped state (a latch under the drain/source control, a comparator under the shuffled control); Netgen
reported "netlists match uniquely" but PIN_MISMATCH on two bus cells (pins spelled `ctl[0]` vs xschem's `ctl_0_`);
one cell's C-raw input carried the designer's comma-joined bus pin (`bias[2],bias[1],bias[0]`) as an extra,
unconnected port (`spice_ports` split bus lists in pin comments but not on the `**.subckt` line).

### 5.3 Fixes after the re-run and the visual review (before freeze 2; commits `3abe62b`, `0f63346`, `8958a10`)

| # | cause | fix | check |
|---|---|---|---|
| F7 | checker: per-terminal MOS parameters compared by key; equivalent decks simulated in different device order / orientation (multistable cells flip) | `r6_ngspice_check`: `ad/as`, `pd/ps`, `nrd/nrs` paired by terminal through the net correspondence (unique incidence signatures); each side simulated in the original's order and orientation; the drain/source control carries its parameters | sample-1 drawings 46/46, 827/827; ALIGN 55/55, 973/973, no outcome changed |
| F8 | checker: Netgen compared bus-bit pins by spelling | `r4_native_lvs`: the original deck's ports take xschem's spelling of the drawn pins (`emit_name`, the map `name_bound` applies) | unit test; sample 2 |
| F3b | framework (ingest): a bus pin on xschem's `**.subckt` line kept as one joined port | `datasets.spice_ports` splits it like the pin comments | unit test; sample 1 re-run 2 |
| V1 | preview renderer: a label read back from a file has no flip flags, so `render.to_svg` drew right-aligned net labels from their anchor into the device (the deck and the review images use this renderer; the draw.io file was right) | the text side follows the anchor's position in the label box, as the draw.io writer encodes it | renders before / after |
| V4 | visual check: capitals wider than the 0.6 em estimate, so a wire through `M7_DUMMY` passed G5 | tried: `display.check_lines` (G4-G6) with each line at least as wide as its Arial advance widths. **Reverted** after gate g10: on ALIGN it saw a real but minor wire through the 'M' of `MRESET_N` (ex_double_tail_sense_amplifier), and the search took a worse candidate (DF 0.53 -> 0.37); the NSX defect behind it was rated minor | g10 fail, reverted (`8958a10`) |
| V5 | a port glyph attached to no wire (joined by name only) was not a defect for the search | tried: `metrics.floating_port_glyphs` weighed like a floating rail glyph. **Reverted** after gate g10: the clock port `phi1` of cdb_lfa_switched_capacitor_filter, drawn beside its own label (the ALIGN convention), counted as floating (DF 0.83 -> 0.30); the NSX claims behind it were rated minor and the bus-port glyphs are removed at their cause by F3b | g10 fail, reverted (`8958a10`) |
| L1 | layout (diagnosis cause 2): the inverter-column term paired the halves of two transmission gates and a gate's dummies; a drain = source MOS seeded differential pairs | `place.no_inverter_half` (TG members and channel-free MOS are never inverter-column halves); `proto_I6.seeds_and_trees` skips channel-free MOS off the rails | unit tests; ALIGN has no TG (scan) |
| L2 | layout (diagnosis cause 1): an LC-tank supply (`VDC`) not inferred because a tank capacitor was not a load | `intent.topology_supplies`: a capacitor whose other end is an R / L load's other end is a load | unit test; scan: only this cell changes |

### 5.4 Visual review of the one-shot drawings (protocol measure 5)

Two independent reviewers (agents) listed the defects a reader would notice on full and tiled images of the 37
drawn cells; a skeptical verifier then checked every claimed severe defect against its image. Result: 43 severe claims
on 14 cells; 25 confirmed severe, 18 confirmed but minor (a stroke crossing one letter, an unwired bus port glyph,
a knot of wires). The 25 confirmed severe claims are 13 distinct defects on 9 cells (the reviewers overlap), and
all 13 are net-label texts (gate / drain stub labels) printed over a symbol or over parameter text.

Cause: the images (and the review deck) are drawn by the preview renderer `render.to_svg` from the delivered
draw.io file, and a label read back from a file has no flip flags, so the renderer drew every right-aligned label
from its anchor into the device; the draw.io file places it on the other side (V1, §5.3). Checked by rendering two
of the cells before and after the fix: c_0414b71c268e 'dvdd' over MD4's 'w=0.5 l=1' becomes a clear label at the
drain stub's end; c_5685a425ebe4 'bias[2]' across M1's gate becomes a label left of the gate stub
(`/tmp/claude-0/r7/rcheck/`). Of the real defects behind the minor claims, the unwired bus-port glyphs are removed at their cause (F3b); V4 / V5 were tried and reverted (§5.3). The visual
measure of the method is therefore the review of the drawings made after freeze 2, rendered by the fixed renderer
(§6).
