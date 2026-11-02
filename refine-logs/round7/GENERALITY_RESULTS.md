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

