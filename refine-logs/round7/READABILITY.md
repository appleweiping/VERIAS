# Engine readability, round 7: gated steps (dev split only)

Branch `r7-readability`. The changes C1-C9 of `READABILITY_SPEC.md` are applied one step at a time; every step is
measured with the same harness on the same dev pairs and accepted only if it passes the gate against the last
accepted step. Val and test references are never read.

## Method

**Harness.** `scripts/r7/engine_gate.py` (tests: `tests/round7/test_engine_gate.py`). It is the diagnosis harness
of the spec (`verify/vh.py`) ported into the repo. It imports this checkout's own `src`: there is no snapshot and
no ablation switch (`N2S_ABL` / `N2S_DROP` are cleared).

| command | what it does |
|---|---|
| `run --arms A,.. --pairs SET --out DIR --jobs 3` | realises and measures every (pair, arm); writes `DIR/<arm>.jsonl` (sorted by pair), `DIR/dr/<arm>_<pair>.json` (the drawing) and `DIR/meta.json` |
| `compare BASE NEW [--targets ..] [--area-rule ..]` | the paired comparison and the gate verdict; writes markdown and JSON (default `NEW/compare_vs_<base>.{md,json}`); exit 0 = pass, 3 = fail |
| `table DIR` | the summary of one run (overall and by tier, with the official drawings' values) |
| `same A B [--common] [--ignore k,..]` | determinism: records identical except wall time, drawings byte-identical |
| `render DIR --arm A --pairs P,.. [--base B] [--review compare.json]` | base, new and official drawings side by side (PNG, xschem renderer), for the visual review |

**Arms and plans.** Each arm's plan is built exactly as `scripts/r7/run7.py` `make_plan` builds it (the function is
imported):
- rules: `{}`;
- prior: learned relations at tau 0.7 from the dev hold-out prior `models/r7/layout_prior_devholdout.pkl` (sha
  `bc44f359b0d779ce`);
- oracle: `plan_from_drawing(ref, c)`;
- oracle_pin: `plan_from_drawing(ref, c, pin=True)`.

The design is loaded as the studio loads it: `load_design(deck, pair, flatten=False)`, then `recognize`. The plan
is realised by `engine7.realize_plan(c, plan, time_limit=5.0, seed=0, st=st)`. CP-SAT runs with one worker
(`N2S_CPSAT_WORKERS=1`) on its deterministic time budget (`N2S_CPSAT_DET=1`); BLAS/OpenMP use one thread. There is
no xschem round trip: "exact" is the engine ladder's own check (strict equivalence plus bound ports). The xschem gate
(`Session`) stays the final judge of a deliverable drawing.

**Measures** (per pair, on the engine's drawing):

| measure | definition |
|---|---|
| DF-X and its eight terms | `fidelity.score` with the identity device map (as run7's `df_named`) |
| DF-X_all | DF-X when the ladder drew the pair exactly, else 0 (as `analyze7`: failures count 0) |
| bends, crossings | fidelity's `bends_cand` / `crossings_cand`; the official values are `bends_ref` / `crossings_ref` |
| area per device | ink bounding box / s² / devices, where s is the median device ink size (in units of s²) |
| wire per device | Manhattan wire length / s / devices |
| labels | net labels drawn |
| rest | rung, `label_rollbacks`, `port_labelled`, `route_failed`, rows / cols / occupancy, `n_islands`, placement status and objective, drawing sha |

Tier and circuit type come from the manifest.

**Provenance.** `meta.json` records:
- the checkout's `code_version` (HEAD plus the dirty flag, `n2s.provenance`);
- `code_tree`: a hash of HEAD's tree under the code paths, so a later documentation-only commit keeps the same code
  identity;
- the prior file and its sha, the parameters and the pair list.

`compare` refuses to pass runs that differ in harness, parameters, prior or pairs, and it warns on a dirty run.

**Gate** (per arm, NEW against the last accepted step; `compare` computes it):

| # | check | rule |
|---|---|---|
| 1 | exact | every pair exact on the engine ladder. Rung changes, label rollbacks and ports joined by name are reported. |
| 2 | types | no circuit type loses more than 0.02 mean DF-X_all; a singleton type counts as that one pair. Pairs below −0.05 are listed for review: render them next to the official drawing and explain them. The list does not fail the gate by itself. |
| 3 | bends, crossings | for the arms the step targets (`--targets`), the mean falls overall and in the complex tier. For the other arms it may rise by at most 3%. |
| 3 | area per device | `--area-rule`, applied to every tier and overall: `rise10` (≤ +10%, until compaction C5 lands), `fall` (strictly lower, the C5 step), `noise` (≤ +3%, after C5) |
| 4 | statistics reported | paired bootstrap 95% CI of the mean DF-X_all difference (2000 resamples, seed 0, as `analyze7.boot_ci`), wins / ties / losses, the five worst pairs, and the label_f1, port_side and orient_inv terms |

Pair sets (`data/r7_bench/DEV_SUBSETS.json`): iterate on `dev_probe30`, confirm on `dev_confirm90`.

## Step s0: the gate tool and the baselines (accepted)

**What changed.** New `scripts/r7/engine_gate.py` and `tests/round7/test_engine_gate.py` (10 tests on synthetic
records), commits `ce384647` and `302f441b`. The engine is untouched and there are no plan keys.

### Determinism

- 5 pairs (ag-2455, i2n-1347, ag-1758, ag-1077, ar-510) × 4 arms, run three times: twice with 3 workers and random
  hash seeds, once serially with `PYTHONHASHSEED=7`.
  - Records identical except wall time; drawings byte-identical.
- The probe inside the dev_confirm90 run against the dev_probe30 run: 120 / 120 records identical.
- The baselines at `ce384647` against those at `302f441b` (same engine, harness changed only in `same` / `render`):
  480 / 480 identical apart from `code_version`.
- No harness fix was needed. Placement never reached CP-SAT's wall-clock safety cap (`place_wall_capped` false
  everywhere). The longest pair took 18 s on the probe and 27 s on dev_confirm90.
- The ce384647 runs are kept as determinism evidence in `runs/gate/det_s0_{probe,confirm}_ce38`.

### Reproduction of the spec table (dev_probe30)

| arm | spec | this harness | per pair |
|---|---|---|---|
| rules | 0.510 / 52.7 / 11.2 | 0.510 / 52.7 / 11.2 | 30/30 identical DF-X, bends and crossings |
| prior, full prior (`layout_prior.pkl`, run `runs/gate/s0_probe_fullprior`) | 0.594 / 48.7 / 9.6 | 0.594 / 48.7 / 9.6 | 30/30 identical |
| prior, hold-out prior (the gate's arm) | – | 0.578 / 52.5 / 11.2 | 20 pairs differ from the full prior |
| oracle | 0.735 / 32.1 / 3.3 | 0.735 / 32.1 / 3.3 | 30/30 identical |
| oracle_pin | 0.941 / 25.7 / 2.7 (spec, WIP `b61583f9`); 0.942 / 25.4 / 2.6 (DEV_LOG after review) | 0.942 / 25.4 / 2.6 | 18/30 identical to the WIP run |

Columns are DF-X / bends / crossings.

Two differences:
- **prior: −0.016 DF-X.** This is the only difference above 0.01, and it is expected. The full prior was fitted on
  dev drawings that include these 30 pairs' own families. The hold-out prior leaves out the 90 dev_confirm90 families
  (EXPERIMENT_PROTOCOL hold-out rule), so it cannot recall these pairs' official layouts. With the full prior the
  harness reproduces the spec exactly, so the gap is the prior file, not the harness.
  - Largest per-pair losses: ag-2460 −0.152, i2n-1732 −0.109, ag-2334 −0.092.
  - Largest per-pair gain: ar-4585 +0.120.
  - The gate uses the hold-out prior, as every dev run does.
- **oracle_pin: +0.001.** The spec measured the pre-review WIP snapshot. The reviewed pinned placement (`7a431180`)
  changed 12 pairs (|ΔDF-X| ≤ 0.042, ag-2580). It also raised area from 16.4 to 17.2 (complex 21.9 → 23.6): room
  below oversized blocks and collision splits.
  - These numbers equal the DEV_LOG's xschem-gated run (0.942 / 25.4 / 2.6).
  - On dev_confirm90 the harness gives the logged engine-only pinned result exactly: DF-X 0.940, rung 0 on 86 pairs and
    rung 1 on 4.

### Baselines at `302f441b` (code tree `a1ede199e46a09ba`)

`runs/gate/s0_probe` (dev_probe30) and `runs/gate/s0_confirm` (dev_confirm90). Every arm is exact 30/30 and 90/90.

**dev_probe30**

| arm | tier | DF-X_all | bends | crossings | area/dev | wire/dev | labels | islands | label_f1 | port_side | orient_inv |
|---|---|---|---|---|---|---|---|---|---|---|---|
| rules | all | 0.510 | 52.7 | 11.2 | 7.9 | 5.63 | 1.9 | 1.3 | 0.436 | 0.602 | 0.679 |
| | simple | 0.649 | 10.8 | 0.8 | 6.3 | 3.48 | 0 | 1 | 0.500 | 0.779 | 0.888 |
| | medium | 0.550 | 36.6 | 5.6 | 8.4 | 5.56 | 1.0 | 1.4 | 0.476 | 0.573 | 0.598 |
| | complex | 0.330 | 110.6 | 27.3 | 9.0 | 7.84 | 4.6 | 1.6 | 0.331 | 0.454 | 0.552 |
| prior | all | 0.578 | 52.5 | 11.2 | 9.1 | 6.26 | 2.1 | 1.3 | 0.441 | 0.647 | 0.687 |
| | simple | 0.714 | 9.9 | 0.4 | 7.1 | 3.70 | 0 | 1 | 0.500 | 0.698 | 0.888 |
| | medium | 0.594 | 41.8 | 7.0 | 9.8 | 6.57 | 1.1 | 1.4 | 0.476 | 0.692 | 0.604 |
| | complex | 0.425 | 105.7 | 26.3 | 10.2 | 8.51 | 5.1 | 1.6 | 0.348 | 0.552 | 0.570 |
| oracle | all | 0.735 | 32.1 | 3.3 | 13.7 | 5.18 | 13.1 | 4.5 | 0.693 | 0.910 | 0.883 |
| | simple | 0.838 | 9.4 | 0.6 | 9.4 | 3.79 | 0.6 | 1 | 0.533 | 0.971 | 0.938 |
| | medium | 0.744 | 30.0 | 3.5 | 13.8 | 5.67 | 7.2 | 3.2 | 0.693 | 0.943 | 0.855 |
| | complex | 0.622 | 56.9 | 5.7 | 18.0 | 6.07 | 31.4 | 9.4 | 0.852 | 0.815 | 0.854 |
| oracle_pin | all | 0.942 | 25.4 | 2.6 | 17.2 | 5.23 | 12.1 | 1 | 0.686 | 0.956 | 0.962 |
| | simple | 0.919 | 8.3 | 0.5 | 10.9 | 3.97 | 0.6 | 1 | 0.533 | 0.986 | 0.955 |
| | medium | 0.952 | 22.5 | 3.0 | 17.2 | 5.60 | 7.2 | 1 | 0.693 | 1.000 | 0.955 |
| | complex | 0.954 | 45.5 | 4.2 | 23.6 | 6.11 | 28.4 | 1 | 0.831 | 0.883 | 0.977 |
| official | all | 1 | 13.4 | 1.6 | 6.9 | 3.78 | 6.3 | – | – | – | – |
| | simple | 1 | 2.4 | 0.1 | 5.7 | 3.08 | 0.3 | – | – | – | – |
| | medium | 1 | 13.6 | 2.8 | 7.7 | 4.22 | 3.2 | – | – | – | – |
| | complex | 1 | 24.3 | 1.9 | 7.3 | 4.03 | 15.3 | – | – | – | – |

Ladder events on dev_probe30:

| arm | rung > 0 | label rollbacks | ports joined by name |
|---|---|---|---|
| rules | ag-1474 rung 2 | ag-2580 VBN2 | – |
| prior | ag-1474 rung 2 | – | – |
| oracle | ag-2455 rung 1 | 9 nets in 6 pairs | ag-1324 VP |
| oracle_pin | ag-2334 rung 1 | 12 nets in 8 pairs | ag-2580 biasn, biasp |

**dev_confirm90**

| arm | tier | DF-X_all | bends | crossings | area/dev | wire/dev | labels | islands | label_f1 | port_side | orient_inv |
|---|---|---|---|---|---|---|---|---|---|---|---|
| rules | all | 0.482 | 49.2 | 8.9 | 8.1 | 5.59 | 1.2 | 1.4 | 0.550 | 0.619 | 0.611 |
| | simple | 0.550 | 13.4 | 0.8 | 7.4 | 4.07 | 0.1 | 1 | 0.618 | 0.654 | 0.722 |
| | medium | 0.509 | 35.5 | 4.1 | 7.9 | 5.16 | 1.0 | 1.5 | 0.585 | 0.644 | 0.576 |
| | complex | 0.386 | 98.6 | 21.9 | 8.9 | 7.53 | 2.6 | 1.8 | 0.457 | 0.560 | 0.535 |
| prior | all | 0.539 | 48.7 | 9.2 | 9.1 | 6.07 | 1.4 | 1.4 | 0.557 | 0.684 | 0.637 |
| | simple | 0.632 | 13.4 | 1.0 | 8.0 | 4.12 | 0.1 | 1 | 0.618 | 0.709 | 0.738 |
| | medium | 0.538 | 36.9 | 5.6 | 9.4 | 6.02 | 1.1 | 1.5 | 0.585 | 0.685 | 0.608 |
| | complex | 0.447 | 95.7 | 21.0 | 9.9 | 8.08 | 3.0 | 1.8 | 0.475 | 0.659 | 0.566 |
| oracle | all | 0.734 | 32.6 | 3.0 | 13.9 | 5.31 | 9.5 | 3.9 | 0.771 | 0.895 | 0.791 |
| | simple | 0.825 | 12.7 | 0.8 | 11.3 | 4.61 | 0.7 | 1.1 | 0.643 | 0.952 | 0.801 |
| | medium | 0.722 | 27.3 | 1.9 | 12.8 | 5.06 | 6.8 | 3.1 | 0.807 | 0.874 | 0.787 |
| | complex | 0.655 | 57.8 | 6.2 | 17.7 | 6.28 | 21.1 | 7.6 | 0.847 | 0.859 | 0.783 |
| oracle_pin | all | 0.940 | 23.4 | 2.1 | 18.2 | 5.35 | 9.1 | 1 | 0.759 | 0.962 | 0.941 |
| | simple | 0.938 | 10.4 | 0.6 | 12.9 | 4.61 | 0.8 | 1 | 0.647 | 0.976 | 0.923 |
| | medium | 0.940 | 19.9 | 1.6 | 17.9 | 5.27 | 6.5 | 1 | 0.786 | 0.967 | 0.944 |
| | complex | 0.941 | 39.8 | 4.3 | 23.9 | 6.16 | 20.0 | 1 | 0.829 | 0.943 | 0.956 |
| official | all | 1 | 11.2 | 1.8 | 7.1 | 3.52 | 4.3 | – | – | – | – |
| | simple | 1 | 4.0 | 0.4 | 6.4 | 3.16 | 0.4 | – | – | – | – |
| | medium | 1 | 10.7 | 1.7 | 7.4 | 3.67 | 2.5 | – | – | – | – |
| | complex | 1 | 18.9 | 3.3 | 7.5 | 3.74 | 10.1 | – | – | – | – |

Ladder events on dev_confirm90:

| arm | rung > 0 | label rollbacks | ports joined by name |
|---|---|---|---|
| rules | 3 pairs (ag-787 rung 1, ag-1474 rung 2, ar-5191 rung 3) | 2 nets | 7 |
| prior | 3 pairs | 0 | 8 |
| oracle | 3 pairs | 17 nets | 7 |
| oracle_pin | 4 pairs | 22 nets | 5 |

**DF-X_all by circuit type** (the gate's type check):

| type | probe n | rules | prior | oracle | oracle_pin | confirm n | rules | prior | oracle | oracle_pin |
|---|---|---|---|---|---|---|---|---|---|---|
| power | 12 | 0.382 | 0.482 | 0.667 | 0.958 | 17 | 0.392 | 0.486 | 0.640 | 0.960 |
| amplifier | 7 | 0.593 | 0.642 | 0.816 | 0.895 | 14 | 0.597 | 0.616 | 0.810 | 0.889 |
| reference_bias | 4 | 0.524 | 0.575 | 0.673 | 0.981 | 9 | 0.494 | 0.563 | 0.657 | 0.963 |
| comparator | 1 | 0.455 | 0.569 | 0.677 | 0.982 | 8 | 0.385 | 0.444 | 0.595 | 0.970 |
| oscillator | 1 | 0.628 | 0.541 | 0.863 | 0.936 | 8 | 0.473 | 0.464 | 0.796 | 0.941 |
| current_mirror | 1 | 0.756 | 0.860 | 0.958 | 0.982 | 5 | 0.660 | 0.677 | 0.903 | 0.963 |
| filter | 1 | 0.831 | 0.831 | 0.831 | 1.000 | 5 | 0.502 | 0.533 | 0.803 | 0.907 |
| logic | 1 | 0.364 | 0.531 | 0.814 | 0.875 | 5 | 0.518 | 0.645 | 0.853 | 0.927 |
| other | 1 | 0.895 | 0.924 | 0.952 | 0.952 | 4 | 0.596 | 0.572 | 0.817 | 0.973 |
| small_signal_model | 1 | 0.537 | 0.500 | 0.540 | 0.833 | 3 | 0.394 | 0.464 | 0.771 | 0.939 |
| data_converter | – | | | | | 5 | 0.405 | 0.583 | 0.659 | 0.951 |
| rf | – | | | | | 4 | 0.394 | 0.511 | 0.751 | 0.964 |
| switched_capacitor | – | | | | | 3 | 0.488 | 0.456 | 0.710 | 0.846 |

**Run times.** dev_probe30 with 3 workers took 138 s; dev_confirm90 took 464 s.

**Notes for the later steps:**
- **Hierarchical pairs are measured at the top level only** (5 of the probe, 21 of the confirm set). The cells that
  `io/xschem_hier` draws with `realize_plan(cell, {})` take on new engine defaults but are not in these numbers. A
  step that changes defaults should also run the xschem gate (`run7.py --root`) on the hierarchical pairs.
- **A step's comparison is** `engine_gate.py compare runs/gate/<last accepted> runs/gate/<step> --targets <arms the
  change targets> --area-rule rise10`, on dev_probe30 first, then on dev_confirm90.

**Decision: accepted.** The tool reproduces the spec's measurements exactly where the code and the prior are the
same, and it is deterministic. The next baseline is `runs/gate/s0_probe` (and `runs/gate/s0_confirm`).
