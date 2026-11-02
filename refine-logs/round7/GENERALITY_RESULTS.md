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
