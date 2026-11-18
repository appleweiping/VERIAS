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

## Step s1: C3's sideways fix, then C1 (accepted on the probe gate; the dev_confirm90 confirmation fails one check)

**What changed** (commit `6c1a6018`, code tree `21d75db69c3c3537`):
- **Sideways fix** (`studio/draft.py`).
  - `plan_from_drawing` gives no `orient` entry for a transistor drawn sideways, with or without `pin`. Sideways means
    the drain / collector and source / emitter pins differ more in x than in y: the drain points left or right.
  - Without `pin`, such a transistor used to get `flip_v: true`, i.e. it was drawn upside down.
  - The predicate `sideways(d, kind)` is pinned placement's own test, now shared. With `pin=True` the part is still
    listed in `not_carried`.
- **C1** (`place.py`): `plan_islands(plan)`, and `place(..., islands=None)` defaults to it.
  - A plan with rows or cols is placed as ONE placement. Its label nets are still drawn as labels (engine7 `lnets`),
    and no automatic bridge label is added.
  - Plans without rows / cols keep the round-2 island cut: relations only (the prior, `propose()`) and empty plans
    (rules, the hierarchical writer's cells).
  - The placement records `n_islands` and `islands_cut`.
  - One placement of every device, as V2 measured with `N2S_ABL=noislands`, rather than
    `island_split(c, (), auto_bridges=False)`. The two are identical on all 30 probe pairs: no probe circuit is
    disconnected apart from its rails. An arrangement's rows / cols describe the whole sheet.
- **Plan key `islands: bool`** overrides the default.
  - `tools.MODEL_PLAN_KEYS` / `MODEL_PLAN_SCHEMA` and the draw_plan description; `SKILL.md` regenerated.
  - `sanitize_plan`: a non-boolean value is dropped and reported.
  - ops: a new plan op `islands {value}`, refused on a pinned plan.
  - `ops.plan_decisions`: decision id `islands`.
  - Adherence readback from the placement record. engine7 writes `info["islands"] = {cut, n, auto_labels, pinned}`,
    `Session.from_plan` copies it to `Version.metrics["islands"]`, and `ops.placement_record` reads it (an editor
    version uses its base's record).
  - `plan_from_drawing` does not emit the key: the default already gives an official drawing's plan one placement.
  - Pinned placements record `islands_cut` false.
- **Prompt-visible text changed** (not the house rules; `knowledge/*` untouched): the draw_plan schema and
  description, and the ops catalogue (the new op). Model requests that carry them get new replay-cache keys.
- **Tests:**
  - `tests/round7/test_readability.py`, 11 tests: sideways with and without pin, near-level channel, upright
    upside-down still flipped; `plan_islands`; an arrangement plan is one placement with its label nets still labels;
    no automatic bridge labels; empty and relation plans place as the explicit island mode and as a golden; plans
    without rows / cols place as the step-s0 placer read from git; schema, sanitize, op, decision, readback; Session
    through xschem.
  - `test_studio_ops`: the registry includes `islands`. The old-vs-new legacy regression asks for the old island mode
    explicitly (`islands: true`), because the legacy plan has rows; it also gains a legacy plan without rows, which
    the default cuts exactly as the old engine did.
  - round7 suite: 471 passed, 1 xfailed.

### Gate on dev_probe30 (`runs/gate/s1_probe` vs `runs/gate/s0_probe`, `--targets oracle --area-rule rise10`): PASS

| arm | group | exact | DF-X_all | Δ [95% CI] | W/T/L | bends | crossings | area/dev |
|---|---|---|---|---|---|---|---|---|
| rules | overall | 30/30 | 0.510 → 0.510 | +0.000 | 0/30/0 | 52.7 → 52.7 | 11.2 → 11.2 | 7.9 → 7.9 |
| | complex | 10/10 | 0.330 → 0.330 | +0.000 | 0/10/0 | 110.6 → 110.6 | 27.3 → 27.3 | 9.0 → 9.0 |
| prior | overall | 30/30 | 0.578 → 0.578 | +0.000 | 0/30/0 | 52.5 → 52.5 | 11.2 → 11.2 | 9.1 → 9.1 |
| | complex | 10/10 | 0.425 → 0.425 | +0.000 | 0/10/0 | 105.7 → 105.7 | 26.3 → 26.3 | 10.2 → 10.2 |
| oracle | overall | 30/30 | 0.735 → 0.818 | +0.083 [+0.039, +0.130] | 12/15/3 | 32.1 → 28.7 (−10%) | 3.27 → 3.00 (−8%) | 13.7 → 13.2 (−4%) |
| | simple | 10/10 | 0.838 → 0.834 | −0.004 [−0.011, +0.000] | 0/9/1 | 9.4 → 9.5 | 0.6 → 0.4 | 9.4 → 9.4 (+1%) |
| | medium | 10/10 | 0.744 → 0.823 | +0.079 [+0.004, +0.156] | 4/5/1 | 30.0 → 26.8 | 3.5 → 3.4 | 13.8 → 13.3 |
| | complex | 10/10 | 0.622 → 0.796 | +0.174 [+0.095, +0.253] | 8/1/1 | 56.9 → 49.9 (−12%) | 5.7 → 5.2 (−9%) | 18.0 → 16.7 (−7%) |
| oracle_pin | overall | 30/30 | 0.942 → 0.942 | +0.000 | 0/30/0 | 25.4 → 25.4 | 2.6 → 2.6 | 17.2 → 17.2 |
| | complex | 10/10 | 0.954 → 0.954 | +0.000 | 0/10/0 | 45.5 → 45.5 | 4.2 → 4.2 | 23.6 → 23.6 |

**Other arms.** rules, prior and oracle_pin are byte-identical to s0: 0 of 30 drawings changed in each.

**oracle, ladder and terms:**
- 16 of 30 drawings changed. Islands: 4.5 → 1 (complex 9.4 → 1).
- Rungs: ag-2455 1 → 0; all 30 pairs at rung 0.
- Label rollbacks: 9 → 7 nets.
- Ports joined by name: 1 → 4 (ag-2334 IBUF / VB4, ag-2580 biasn / biasp; ag-1324 VP no longer).
- Terms: label_f1 0.693 → 0.696, port_side 0.910 → 0.917, orient_inv 0.883 → 0.880; tau_x +0.220, tau_y +0.173,
  row_ari +0.163, col_ari +0.079.
- Types (mean Δ DF-X_all):
  - amplifier −0.014 (n 7; within the 0.02 limit);
  - power +0.142, reference_bias +0.179, comparator +0.166;
  - every other type +0.000.
- Worst pairs: ar-2393 −0.096, ag-1446 −0.038, ag-2580 −0.024.
- Best pairs: ag-2455 +0.403, ag-1546 +0.328, ag-1324 +0.305.

**Attribution** (oracle arm with `draft.sideways` patched off = C1 alone; scratch run, same harness):

| set | C1 alone vs s0 | sideways fix on top of C1 |
|---|---|---|
| probe 30 | +0.087 [+0.045, +0.133], 12 W / 1 L; complex +0.171; bends 32.1 → 29.0, crossings 3.27 → 3.10; complex bends 56.9 → 51.1, crossings 5.7 → 5.4 | −0.004 [−0.012, +0.002], 2 W / 3 L; bends 29.0 → 28.7, crossings 3.10 → 3.00 |
| confirm 90 | +0.083 [+0.059, +0.111], 35 W / 2 L; complex +0.157; crossings 2.97 → 3.19 | −0.001 [−0.004, +0.002], 7 W / 6 L; crossings 3.19 → 3.07, bends 31.3 → 30.7 |

- C1 alone reproduces the spec's V2 exactly: +0.087 [+0.045, +0.134], worst ag-2580 −0.024; complex bends 56.9 →
  51.1, crossings 5.7 → 5.4.
- The sideways fix is not "appearance only" as the spec assumed: two probe pairs lose DF-X (below).

**Visual review** (base | new | official rendered with `engine_gate.py render`; PNGs deleted after viewing):
- **ar-2393, −0.096** (amplifier, medium; the only pair below −0.05). This is the sideways fix.
  - XMR1-4 are anti-parallel PMOS pairs of a CMFB network, drawn sideways by the official between the bias stacks.
  - At s0 they carried `flip_v` (upper net = drain). Upright, their upper / lower nets swap.
  - The anti-parallel pairs form a current-flow cycle either way. CP-SAT settles it differently: objective 670 → 636,
    but 10 instead of 8 devices off their plan slots.
  - col_ari 0.534 → 0.221, pair_recall 1.0 → 0.6.
  - Neither drawing resembles the official grid. The new one has all four MR devices upright.
- **ag-1446, −0.038** (power, simple). The official draws the pass switches XMP3 / XMP2 sideways in the VSTO → VOUT
  path.
  - Upside down (s0), MP3's series net was its source, VSTO, which stacked it over CSTO: by accident, as in the
    official.
  - Upright, its drain-side series connection stacks it over MN1 instead. col_ari 0.632 → 0.263.
  - Both drawings read equally well; the new one follows the convention.
- **Checklist 6 (no upside-down transistors):** all 17 sideways transistors of ag-1446, ag-1077, ar-2393, ct-013,
  ag-1211 and ag-1324 were upside down at s0 (the spec's "17 transistors in 6 pairs"); none is in s1.
- **Checklist 2 (complex drawings are not a one-row strip):** slot grid rows × cols (s0 → s1):

  | pair | s0 | s1 |
  |---|---|---|
  | ag-2455 | 3 × 25 | 8 × 16 |
  | ag-1324 | 4 × 27 | 8 × 17 |
  | ag-2456 | 5 × 25 | 8 × 12 |

  - ag-2455 viewed: the regulator core is on top and the bias section below, as in the official.
  - Still left: one label per pin (C9) and empty slots (C5).
- **xschem gate:** the 16 changed oracle drawings were staged through `Session` (save, reopen, xschem netlist twice,
  name-bound compare and isomorphism, stable sha). All 16 are deliverable.

### Confirmation on dev_confirm90 (`runs/gate/s1_confirm` vs `runs/gate/s0_confirm`): FAIL on oracle crossings

- **rules, prior, oracle_pin:** byte-identical to s0 (0 of 90 drawings changed).
- **oracle:** 90/90 exact, all at rung 0 (ag-2455, ag-2560 and i2n-2188 1 → 0).

| group | DF-X_all | Δ [95% CI] | W/T/L | bends | crossings | area/dev |
|---|---|---|---|---|---|---|
| overall | 0.734 → 0.817 | +0.083 [+0.057, +0.111] | 36/49/5 | 32.6 → 30.7 (−6%) | 2.97 → 3.07 (**+3.4%**) | 13.9 → 13.5 (−3%) |
| simple | 0.825 → 0.832 | +0.006 [−0.005, +0.026] | 1/27/2 | 12.7 → 12.1 | 0.83 → 0.73 | 11.3 → 11.3 |
| medium | 0.722 → 0.803 | +0.081 [+0.042, +0.123] | 13/16/1 | 27.3 → 26.5 | 1.87 → 2.23 (+20%) | 12.8 → 12.6 |
| complex | 0.655 → 0.815 | +0.160 [+0.109, +0.215] | 22/6/2 | 57.8 → 53.6 (−7%) | 6.20 → 6.23 (+0.5%) | 17.7 → 16.6 (−6%) |

- **Other measures:**
  - Types: no type loses (amplifier −0.002, n 14; the rest ≥ 0).
  - Terms: label_f1 0.771 → 0.766, port_side 0.895 → 0.905, orient_inv 0.791 → 0.793.
  - Worst pairs: ar-2393 −0.096, ag-1446 −0.038, ag-3036 −0.029, ag-2580 −0.024.
  - Label rollbacks 17 → 18 nets; ports joined by name 7 → 10.
- **The failing check.** The oracle is the targeted arm, so its crossings must fall overall and in the complex tier.
  They rise +3.4% overall and +0.5% in complex.
  - On the 60 confirm pairs outside the probe: C1 alone raises crossings 2.82 → 3.23. The sideways fix brings them to
    3.10. Bends fall 32.9 → 31.8.
- **Cause: label rollbacks under one placement.**
  - In one placement, the realiser's all-or-nothing label path (`realize.py`, `label_rollbacks`) finds no free stub
    at some pin of a plan label net. The net is then drawn as one wire tree across the sheet.
  - New rollbacks: ag-3303 VB2 (1 → 9 crossings), ag-1694 VB7 (0 → 4), ag-2533 VX (0 → 4), ag-1444 VB3 (1 → 4),
    ag-1060 VR2 (9 → 11), and others.
  - The 9 pairs with a new rollback: 21 → 38 crossings. The other 81 pairs: 246 → 238.
  - ag-3303 viewed: the official draws the bias generator XM14-20 as a separate block, joined by the VB1 / VB2
    labels. In s1, VB2 is a wire from M5's gate over the top of the sheet, and the bias PMOS sit in the top row.
    The supply-row cost (W_RAIL) outweighs the plan's row targets (W_PLAN).
- **Tried within the step:** dropping the plan's label nets from the placement's HPWL / row-span terms when the
  circuit is not cut. DF-X +0.008 over s1 on the 90 pairs, crossings 3.07 → 3.10: no help, reverted.
- **Not done** (outside C1):
  - a ladder preference for a pitch at which the plan's label nets do not roll back (costs area on those pairs);
  - per-cluster or partial labels (C9);
  - label-room-aware compaction (C5).

**Decision: accepted, default on.**
- The step's gate (dev_probe30) passes in every arm. The spec's V2 effect is reproduced exactly, and the three other
  arms are unchanged.
- On dev_confirm90 the DF-X gain holds (+0.083 [+0.057, +0.111], complex +0.160), bends and area fall, and no type
  loses. The oracle's crossings do not fall: +0.1 per pair. This is traced to label rollbacks of plan label nets
  and is left open for the label steps (C4 (d) / C9) to fix and re-measure.
- The next baseline is `runs/gate/s1_probe` (and `runs/gate/s1_confirm`).

### Proposed house-rule text (step 1)

Not applied (`knowledge/*` changes once, in a later batch):
- "When your plan gives rows / cols, the whole circuit is placed as one arrangement: label nets are drawn as labels
  but do not split the drawing into separate islands. Ask for `islands: true` only when the circuit has independent
  sub-circuits (e.g. a separate bias generator joined only by labels) that you want placed side by side."
- "Transistors are drawn upright (channel vertical, PMOS source / PNP emitter toward the supply). A pass switch or a
  resistor-like transistor that a textbook draws sideways is drawn upright here; do not use flip_v to imitate a
  sideways drawing."

## Step s2: C3, the two-terminal axis and direction in the soft placer (accepted)

**What changed** (commits `60c8bcdc` and `239cd775`, code tree `8e63eca6fab9790e`):
- **Shared helper** (`pinplace.py`).
  - `two_terminal_pose(c, infos, axis, first, every)` and `apply_pose(pl, post)` are pinned placement's own
    two-terminal / switch handling, moved out of `pin_place`.
  - `pin_place` calls them with `every=True`: every two-terminal part gets its rail-marker flipV, as before. The 30 / 90
    pinned drawings are byte-identical.
- **Soft placer** (`place.py`). `_place_single` calls the helper (`two_terminal_plan_pose`) for the parts the plan
  names in `axis` / `first`.
  - Before placement, a vertical part with a direction gets its upper / lower nets, so it joins the current-flow rows
    and the vertical stacks.
  - The row count follows. `_pose_levels` adds the posed parts' edges to the levels; before, a part made vertical lost
    the "+1 row for horizontal parts" without adding its chain step.
  - After placement, a horizontal part or a switch with `first` gets flipH and is fixed, so realize's "p toward its
    connections" heuristic keeps it.
  - **Plan rows win against a posed part's current-flow edge.** An order edge between a posed part and a device that
    the plan's own rows put the other way round is left out. This rule is not in the spec (below).
  - Plans without `axis` / `first` place exactly as at s1. The golden test reads `place.py` at `6c1a6018`. Rules, prior
    and hierarchical cells (empty plans) are unchanged.
- **Relaxed pinned plans** (`engine7.py`). A pinned plan that routes at no pitch is relaxed to the soft placer. It is
  tried with `axis` / `first` first, then without them as before s2. `info["pin_relaxed"]["two_terminal_pose"]` says
  which one drew. No probe or confirm pair relaxes.
- **Plan keys `axis` {dev: V|H} and `first` {dev: role | net}.** They are model-facing soft keys
  (`pinplace.SOFT_KEYS`); `PIN_ONLY_KEYS` are the rest of the pin keys.
  - `tools.MODEL_PLAN_KEYS` / `MODEL_PLAN_SCHEMA` (one definition, `pinplace.PIN_SCHEMA`) and the draw_plan
    description (858 characters); `SKILL.md` regenerated. `PLAN_KEYS` lists each key once.
  - `plan_problems` rejects entries no placer can honour: a kind without the key, axis H on a source, or a `first` that
    is neither a role nor a pin's net.
  - `first` also takes the net on one pin (`pinplace.first_role`). The match is exact, then case-insensitive unless
    the value is a role name, so "a" on a capacitor is a wrong role, not net A. A net on both pins is refused.
  - `sanitize_plan` validates both keys without pin and maps a net to its role.
  - `plan_from_drawing` emits both keys with and without pin. pin=True's plan minus `PIN_ONLY_KEYS` equals the
    pin=False plan.
  - ops: a new plan op `axis {dev, axis, first}`, allowed on pinned plans too; it stores the role. Decisions
    `axis:<dev>` / `first:<dev>`, with an adherence readback from the drawn pins (a net name is resolved on the drawn
    device).
- **Prompt-visible text changed** (not the house rules; `knowledge/*` untouched): the draw_plan schema and description,
  and the ops catalogue (the new op). Model requests that carry them get new replay-cache keys.
- **Not done:**
  - the decision ledger (`ledger.plan_decisions`) does not list `axis` / `first`; it does not list `islands` either;
  - an editor version's two-terminal flips are not carried into a plan redraw as `axis` / `first`; only orient is
    carried;
  - `propose()` emits no `axis` / `first`.
- **Tests.** `tests/round7/test_readability.py` has 12 new tests:
  - the soft placer joins the rows, with a net name for `first`;
  - plan rows win;
  - a horizontal `first` stays fixed, and a switch takes `first`;
  - island cut, and unhonourable entries ignored;
  - golden: plans without the keys place as s1 (git);
  - the helper is shared with pin_place;
  - the relaxation tries with the keys, then without;
  - schema / plan_problems, sanitize, plan_from_drawing, op / decisions / readback;
  - Session through xschem.

  Also updated: three pinplace tests, one readability test and the ops registry test, because axis / first are no
  longer pin-only. The round7 suite has 483 passed, 1 xfailed.

### Gate on dev_probe30 (`runs/gate/s2_probe` vs `runs/gate/s1_probe`, `--targets oracle --area-rule rise10`): PASS

| arm | group | exact | DF-X_all | Δ [95% CI] | W/T/L | bends | crossings | area/dev |
|---|---|---|---|---|---|---|---|---|
| rules | overall | 30/30 | 0.510 → 0.510 | +0.000 | 0/30/0 | 52.7 → 52.7 | 11.2 → 11.2 | 7.9 → 7.9 |
| | complex | 10/10 | 0.330 → 0.330 | +0.000 | 0/10/0 | 110.6 → 110.6 | 27.3 → 27.3 | 9.0 → 9.0 |
| prior | overall | 30/30 | 0.578 → 0.578 | +0.000 | 0/30/0 | 52.5 → 52.5 | 11.2 → 11.2 | 9.1 → 9.1 |
| | complex | 10/10 | 0.425 → 0.425 | +0.000 | 0/10/0 | 105.7 → 105.7 | 26.3 → 26.3 | 10.2 → 10.2 |
| oracle | overall | 30/30 | 0.818 → 0.839 | +0.022 [+0.012, +0.032] | 16/14/0 | 28.7 → 25.8 (−10%) | 3.00 → 2.60 (−14%) | 13.2 → 13.2 (+0%) |
| | simple | 10/10 | 0.834 → 0.837 | +0.002 [+0.000, +0.007] | 1/9/0 | 9.5 → 8.7 | 0.4 → 0.4 | 9.4 → 9.4 |
| | medium | 10/10 | 0.823 → 0.838 | +0.015 [+0.003, +0.028] | 5/5/0 | 26.8 → 24.3 | 3.4 → 3.3 | 13.3 → 13.2 |
| | complex | 10/10 | 0.796 → 0.843 | +0.048 [+0.031, +0.066] | 10/0/0 | 49.9 → 44.3 (−11%) | 5.2 → 4.0 (−23%) | 16.7 → 16.8 (+1%) |
| oracle_pin | overall | 30/30 | 0.942 → 0.942 | +0.000 | 0/30/0 | 25.4 → 25.4 | 2.6 → 2.6 | 17.2 → 17.2 |
| | complex | 10/10 | 0.954 → 0.954 | +0.000 | 0/10/0 | 45.5 → 45.5 | 4.2 → 4.2 | 23.6 → 23.6 |

**Other arms.** rules, prior and oracle_pin are byte-identical to s1: 0 of 30 drawings changed in each.

**oracle, ladder and terms:**
- 17 of 30 drawings changed. All 30 pairs at rung 0, no rung change.
- Label rollbacks: 7 → 7 nets.
- Ports joined by name: 4 → 5. ag-2580 Vref is new: its route failed at rung 0 and the port was joined by name at
  the same pitch. The drawing is exact and xschem-deliverable; ports are step C4.
- Terms:
  - orient_inv 0.880 → 0.962, now equal to oracle_pin's 0.962;
  - row_ari +0.040, pair_recall +0.041, tau_y +0.019, tau_x −0.001;
  - label_f1 and port_side unchanged.
- Types (mean Δ DF-X_all): power +0.040 (n 12), reference_bias +0.030 (n 4), amplifier +0.008 (n 7); every other
  type +0.000.
- Worst pairs: no changed pair loses; the 17 changed pairs range from +0.000 to +0.110. Nothing to review.
- Best pairs: ag-2580 +0.110, i2n-1347 +0.083, i2n-1732 +0.064, ag-2456 +0.060, ag-2334 +0.051.
- Area per device: complex +1% (i2n-1347 23.5 → 24.7: one more row for the VIN branch resistors), within rise10.

**Attribution** (the first version `60c8bcdc` had the shared helper and the row count, but not the plan-rows rule;
its runs are kept in `runs/gate/s2a_{probe,confirm}_60c8`):

| version | probe vs s1 | complex | W/T/L | crossings (complex) | confirm vs s1 | worst confirm pair |
|---|---|---|---|---|---|---|
| spec C3 as measured (V3) | +0.016 [+0.008, +0.025] | +0.035 | 14/14/2 | 3.00 → 2.60 (5.2 → 4.1) | +0.030 [+0.018, +0.044], 50/33/7 | ag-1694 −0.060 |
| + plan rows win (accepted) | +0.022 [+0.012, +0.032] | +0.048 | 16/14/0 | 3.00 → 2.60 (5.2 → 4.0) | +0.033 [+0.022, +0.047], 54/33/3 | ag-3303 −0.031 |

- The first version reproduces the spec's V3 "on top of V2" figure (+0.016 [+0.007, +0.026]): +0.016 [+0.008, +0.025].
- Its only confirm pair below −0.05 was ag-1694 (reference_bias, complex), −0.060: row_ari −0.33, tau_y −0.19.
  - The official hangs the R1 / R2 / R3 ladder from a Vout bus at the top, above XM5, which drives Vout. R1 / R2 are
    on plan row 0 and XM5 on row 1.
  - Posed vertical with Vout on top, R1 / R2 got the current-flow edge XM5 → R. W_ORDER 60 against W_PLAN 6 pushed
    them below XM5.
  - With the rule, ag-1694 is +0.009 over s1.
  - The rule was chosen on the probe: its own gain there (+0.016 → +0.022, 2 losses → 0) decides it. On the confirm set
    it changes 13 drawings (12 better, ag-1223 −0.012).
- The pose-level row count (`_pose_levels`) changes no probe or confirm oracle drawing: the oracle's plan rows already
  give enough rows. It matters for plans without rows; the unit test covers it.

**Visual review** (base | new | official, `engine_gate.py render`; PNGs deleted after viewing):
- **i2n-1347** (checklist 1). R13, R17 and R9 are vertical with VIN on top, as in the official; at s1, VIN was at
  their bottom pins and wires looped back up.
  - They now hang from a VIN wire along the top of the sheet.
  - Bends 87 → 57, crossings 11 → 5. These are the spec's numbers for this pair (87 → 57).
  - Left: VIN is a wire, not a rail (C6).
- **ag-2456** (probe, crossings 1 → 3, DF-X +0.060). RF1 and CF1 are vertical and Cm2 horizontal, as in the
  official. The two extra crossings come from a CP-SAT reshuffle: the VB2 wire now runs along the bottom to the output
  stage. At the first version this pair was −0.001; with the plan-rows rule it is +0.060.
- **ag-2455** (checklist 2): unchanged in arrangement; Cm2 is drawn horizontal, as in the official.
- **ag-1694** (the first version's −0.060): diagnosed above, not re-rendered after the fix (+0.009 over s1).
- No pair is below −0.05 on either set at `239cd775`.

**xschem gate:** the 17 changed probe drawings were staged through `Session` at `239cd775` (save, reopen, xschem
netlist twice, name-bound compare and isomorphism, stable sha). All 17 are deliverable. The 58 changed confirm
drawings: see the confirmation below.

### Confirmation on dev_confirm90 (`runs/gate/s2_confirm` vs `runs/gate/s1_confirm`): PASS

- **rules, prior, oracle_pin:** byte-identical to s1 (0 of 90 drawings changed).
- **oracle:** 90/90 exact, all at rung 0; 58 of 90 drawings changed.

| group | DF-X_all | Δ [95% CI] | W/T/L | bends | crossings | area/dev |
|---|---|---|---|---|---|---|
| overall | 0.817 → 0.850 | +0.033 [+0.022, +0.047] | 54/33/3 | 30.7 → 27.1 (−12%) | 3.07 → 2.80 (−9%) | 13.5 → 13.5 (+0%) |
| simple | 0.832 → 0.870 | +0.039 [+0.010, +0.078] | 10/19/1 | 12.1 → 10.9 | 0.7 → 0.6 | 11.3 → 11.3 |
| medium | 0.803 → 0.831 | +0.028 [+0.015, +0.040] | 18/10/2 | 26.5 → 24.3 | 2.2 → 2.3 (+3%) | 12.6 → 12.7 (+1%) |
| complex | 0.815 → 0.850 | +0.034 [+0.023, +0.046] | 26/4/0 | 53.6 → 46.2 (−14%) | 6.2 → 5.4 (−13%) | 16.6 → 16.6 (−0%) |

- **Types:** every type gains (power +0.053, comparator +0.057, rf +0.051) except data_converter −0.001 (n 5).
- **Terms:** orient_inv 0.793 → 0.941; label_f1 −0.004, port_side −0.003.
- **Worst pairs:** ag-3303 −0.031, ar-1876 −0.025, ag-1518 −0.016.
- **Best pairs:** ar-5191 +0.398, i2n-687 +0.353, ar-707 +0.125.
- **Ladder events:**
  - Label rollbacks 18 → 19: new ag-1060 VR1 and ag-1157 VCTRL; i2n-2188 Q- no longer.
  - Ports joined by name 10 → 14: ag-1103 VB_PA / VB_PA2, i2n-805 Vb, ag-2580 Vref. The three pairs gain DF-X
    (+0.101, +0.095, +0.110), but each name-joined port is a port the router could not reach at rung 0. Ports are step C4.
- **Medium crossings** rise +3% (2.2 → 2.3). The gate checks overall and complex.
- **Cumulative s0 → s2** (`runs/gate/s2_confirm/compare_vs_s0_confirm.md`):
  - oracle +0.116 [+0.090, +0.145], 63 W / 4 L; complex +0.195;
  - crossings 2.97 → 2.80 overall and 6.2 → 5.4 complex;
  - the check that failed at s1 (oracle crossings on dev_confirm90) now passes cumulatively. The only pair below
    −0.05 is ar-2393 (−0.096, the s1 sideways fix, reviewed at s1).
- **xschem gate on the 58 changed confirm drawings** (`Session` at `239cd775`): 57 are deliverable.
  - **lt_Notch_and_band_suppress_filters** is not deliverable: isomorphism holds, the name-bound compare fails.
  - The compare's only diff is `Vin: parameter value="" AC 1 drawn as AC 1`: the writer's handling of an independent
    source's "AC 1" parameter, not geometry.
  - It predates s2. The same oracle plan without axis / first (the s1 placement, per the golden test) fails the same
    way.
  - Left open for the writer; outside this step's scope, and the gate is not changed.

**Decision: accepted, default on.**
- The probe gate passes in every arm; rules, prior and oracle_pin are byte-identical.
- The oracle gains +0.022 [+0.012, +0.032] with no losing pair, complex +0.048. Bends −10%, crossings −14% (complex
  −23%), area unchanged.
- The confirmation passes too: +0.033 [+0.022, +0.047], no pair below −0.05. It also resolves, cumulatively, the
  crossing check that failed at s1.
- "Default on" here means: the soft placer honours `axis` / `first` whenever a plan carries them, and the oracle /
  draft plans now carry them (plan_from_drawing). A plan without the keys keeps the engine's own two-terminal pose.
  There is no switch to turn off.
- The next baseline is `runs/gate/s2_probe` (and `runs/gate/s2_confirm`).

### Proposed house-rule text (step 2)

Not applied (`knowledge/*` changes once, in a later batch):
- "Two-terminal parts in a current branch (resistors, capacitors, inductors, diodes, sources between a supply and
  ground, or in series with a transistor) stand vertical, with the end nearer the supply on top. Say so in the plan
  when it matters: `axis {R1: "V"}` and `first {R1: "VDD"}` (the net, or the pin role p/n, a/k for a diode, drawn on
  top). Series parts in a signal path (an input resistor, a coupling capacitor, a feedback resistor between two
  nodes at one height) lie horizontal: `axis {R2: "H"}`, with `first` naming the net drawn on the left."
- "A part you hang against the current flow (e.g. a feedback divider drawn from an output bus at the top, above the
  device that drives that output) keeps the rows you give it: give both devices rows, the part above."

## Step s3: C2, the label policy after placement (accepted on the probe gate; the dev_confirm90 confirmation fails the type check)

**What changed** (commit `5a216ac3`, code tree `740210c740ec3854`):
- **Label policy** (`src/n2s/labelpolicy.py`, new). After `place`, before the exactness ladder, `engine7.realize_plan`
  adds to the label set every net that meets all of:
  - not a rail (`is_ground` / `is_supply`);
  - on at least 2 devices;
  - the official dev label rate of its class and fan-out is ≥ `rate` (default 0.2). The rate is read from
    `knowledge/learned_conventions.json` `labels.by_class_fanout`, else `labels.by_class`, with at least 5 dev cases.
    The class is `net_class`; the fan-out counts pins without MOS bulks, as the conventions were fitted. The file is
    only read;
  - its devices' slot span (Δcol + Δrow) is ≥ `span` (default 4);
  - not in the plan's `wire_nets` or `port_side`, and not already a label net (the plan's, or an island bridge);
  - not supply-like. Until C6 lands this is the spec's short list: VBAT*, V+ / V−, and a VIN* that powers a
    transistor. "Powers" means no gate / base / control pin on the net and at least one transistor upper terminal
    (PMOS source, NMOS drain, NPN collector, PNP emitter): a regulator's input.
  - The nets go through realize's all-or-nothing label path with rollback. A net whose labels cannot all be placed
    stays a wire and is reported in `label_rollbacks`.
  - `info["label_policy"]` records the mode, thresholds, nets, exclusions (with the reason) and rollbacks.
- **When.** Only when the plan has no `label_nets` key. A plan's own list, even an empty one, stays authoritative.
  - Every plan read from a drawing carries `label_nets`: oracle, oracle_pin and Claude drafts read back.
    `propose()` also emits `label_nets`. The policy therefore changes the rules arm, the prior arm, hierarchical
    cells (`io/xschem_hier` draws them with `realize_plan(cell, {})`) and drafts that leave labels to the engine.
- **Plan key `label_policy`: `{rate, span}` | `"none"`.**
  - Absent: the default above. Given thresholds: applied in addition to the plan's `label_nets`. `"none"`: off.
  - In `tools.MODEL_PLAN_KEYS` / `MODEL_PLAN_SCHEMA` (one definition, `labelpolicy.SCHEMA`; a string must be
    "none", which `plan_problems` checks). The draw_plan description is 897 characters. `SKILL.md` regenerated.
  - `sanitize_plan`: "none" in any case is kept; a rate outside [0, 1], a span that is not a whole number ≥ 0 and
    unknown entries are dropped and reported; any other value is dropped whole.
  - ops: a new plan op `label_policy {mode: on|none, rate, span}`, allowed on pinned plans (labels are not a
    placement setting). Decision `label_policy`. The adherence readback reads the version's label-policy record
    (`Version.metrics["label_policy"]`, set by `Session.from_plan`). It is honoured when the engine ran the policy
    as asked and every net it chose is drawn with labels.
  - **`label_net` / `wire_net` on a plan without `label_nets`.** `label_net` would give the plan a list and so turn
    the policy off, dropping every policy label. It therefore writes the default thresholds into the plan, so the
    policy's labels stay, and says so in its note. `wire_net` no longer creates an empty `label_nets`: the policy
    stays on and the net stays a wire.
  - `plan_from_drawing` does not emit the key: a drawing carries its label decisions as `label_nets`.
- **`net_class` moved** unchanged, with `is_clock` and `CLOCK_RE`, from `studio/brief.py` to `src/n2s/netclass.py`;
  `brief` re-exports the same objects. The engine must not import the studio modules: the tool tests replace
  `studio.brief` with a fake. `labelpolicy` reads the conventions file with its own cached reader.
- **Prompt-visible text changed** (not the house rules; `knowledge/*` untouched): the draw_plan schema and
  description, and the ops catalogue (the new op). Model requests that carry them get new replay-cache keys.
- **Not done:**
  - the decision ledger (`ledger.plan_decisions`) does not list `label_policy` (nor `islands`, `axis`, `first`);
  - `propose()` emits `label_nets` and so never uses the policy.
- **Tests.** `tests/round7/test_readability.py` has 11 new tests:
  - the modes of the key;
  - a deterministic label set on a fixture with given slots. Rails, wire_nets and port_side are never labelled; the
    supply-like reasons are recorded; the span and rate thresholds hold;
  - the supply-like names and the VIN topology (a VIN on gates is a signal);
  - the brief and the policy share `net_class` and the conventions;
  - the engine labels only without a plan list; an explicit list and `"none"` turn it off; given thresholds add;
  - plans with a label list (arrangement, pinned, relations) draw byte-identically with the policy off;
  - dev pair i2n-1732: Vbat is never labelled, even when its devices are placed far apart;
  - schema / plan_problems, sanitize, the op (with label_net / wire_net) and decisions / readback;
  - Session through xschem.

  The ops registry test lists the new op. The round7 suite has 494 passed, 1 xfailed.

### Gate on dev_probe30 (`runs/gate/s3_probe` vs `runs/gate/s2_probe`, `--targets rules,prior --area-rule rise10`): PASS

| arm | group | exact | DF-X_all | Δ [95% CI] | W/T/L | bends | crossings | area/dev |
|---|---|---|---|---|---|---|---|---|
| rules | overall | 30/30 | 0.510 → 0.533 | +0.023 [+0.010, +0.038] | 12/17/1 | 52.7 → 38.0 (−28%) | 11.2 → 5.2 (−54%) | 7.9 → 7.6 (−4%) |
| | simple | 10/10 | 0.649 → 0.649 | +0.000 | 0/10/0 | 10.8 → 10.8 | 0.8 → 0.8 | 6.3 → 6.3 |
| | medium | 10/10 | 0.550 → 0.575 | +0.025 [+0.000, +0.051] | 3/7/0 | 36.6 → 30.6 (−16%) | 5.6 → 4.1 (−27%) | 8.4 → 8.2 (−3%) |
| | complex | 10/10 | 0.330 → 0.374 | +0.044 [+0.020, +0.065] | 9/0/1 | 110.6 → 72.6 (−34%) | 27.3 → 10.6 (−61%) | 9.0 → 8.4 (−7%) |
| prior | overall | 30/30 | 0.578 → 0.596 | +0.018 [+0.006, +0.030] | 11/15/4 | 52.5 → 38.3 (−27%) | 11.2 → 5.4 (−52%) | 9.1 → 8.7 (−4%) |
| | simple | 10/10 | 0.714 → 0.714 | +0.000 | 0/10/0 | 9.9 → 9.9 | 0.4 → 0.4 | 7.1 → 7.1 |
| | medium | 10/10 | 0.594 → 0.605 | +0.011 [−0.008, +0.031] | 3/5/2 | 41.8 → 34.8 (−17%) | 7.0 → 4.6 (−34%) | 9.8 → 9.3 (−6%) |
| | complex | 10/10 | 0.425 → 0.468 | +0.043 [+0.020, +0.065] | 8/0/2 | 105.7 → 70.1 (−34%) | 26.3 → 11.2 (−57%) | 10.2 → 9.7 (−5%) |
| oracle | overall | 30/30 | 0.839 → 0.839 | +0.000 | 0/30/0 | 25.8 → 25.8 | 2.6 → 2.6 | 13.2 → 13.2 |
| | complex | 10/10 | 0.843 → 0.843 | +0.000 | 0/10/0 | 44.3 → 44.3 | 4.0 → 4.0 | 16.8 → 16.8 |
| oracle_pin | overall | 30/30 | 0.942 → 0.942 | +0.000 | 0/30/0 | 25.4 → 25.4 | 2.6 → 2.6 | 17.2 → 17.2 |
| | complex | 10/10 | 0.954 → 0.954 | +0.000 | 0/10/0 | 45.5 → 45.5 | 4.2 → 4.2 | 23.6 → 23.6 |

**oracle and oracle_pin** are byte-identical to s2: 0 of 30 drawings changed in each.

**rules and prior, ladder and terms:**
- 13 (rules) and 15 (prior) of 30 drawings changed. All 30 pairs exact in both arms; no rung change.
- Label rollbacks: rules 1 → 5 nets (new: ag-1546 VQ2, ag-2484 VO1, ag-2533 VX, ar-2393 VREFCM); prior 0 → 5 (ag-1077
  CLK_bar, ag-1324 VB1, ag-2455 VX3, ag-2456 VB1, ag-2580 VBN1). Rolled-back nets stay wires; every drawing is exact.
- Ports joined by name: 0 → 0 in both arms.
- The policy labelled 49 nets in 15 pairs (rules) and 56 in 15 pairs (prior). The official drawings join 45 and 49
  of them by name (precision 0.92 and 0.88).
- Kept as wires because supply-like: VIN of ag-2455, ag-2460, ag-2533 and i2n-1347, in both arms. i2n-1732's Vbat
  never reaches that test on the probe (span 1); the unit test places its devices far apart.
- Terms:
  - label_f1: rules 0.436 → 0.612, prior 0.441 → 0.591;
  - port_side: rules 0.602 → 0.610, prior 0.647 → 0.640;
  - orient_inv and the placement terms unchanged (same placement).
- Types (mean Δ DF-X_all), both arms: power +0.037 / +0.036 (n 12), reference_bias +0.014 / +0.010 (n 4),
  comparator +0.067 (n 1, ag-1077); oscillator +0.125 in rules (n 1, ct-013); every other type +0.000.
- Worst pairs: rules i2n-1347 −0.042; prior i2n-1732 −0.042, i2n-1347 −0.042, ag-1474 −0.010, ag-2580 −0.008. None
  is below −0.05.
  - **i2n-1347** (both arms): VOUT (out, fan-out 6, rate 0.50, span 10) is labelled. It is a declared port, and a
    labelled port net gets its port glyph in the corner column (`ensure_ports`), so the VOUT port leaves the right
    side: port_side 0.667 → 0.333. Bends 133 → 124 and crossings 51 → 42 in rules. The port placement of labelled
    port nets is spec C4(d).
  - **i2n-1732** (prior): Vbg (bias, fan-out 3, rate 0.209, span 5) is labelled; the official draws it as a wire
    (label_f1 1.0 → 0.667). Vbat is not labelled.
- Best pairs: rules ct-013 +0.125, ag-2455 +0.092, ag-2460 +0.084, ag-2456 +0.075; prior ag-2455 +0.084, ag-2533
  +0.078, ag-1077 +0.067, ag-2460 +0.064.
- Area per device falls in every tier (complex −7% / −5%).

**Attribution and sensitivity** (probe, rules and prior; each variant is the accepted code with one change, patched
in a scratch wrapper of the gate run; nothing else differs):

| variant | rules Δ DF-X | rules bends / crossings | rules complex bends / crossings | prior Δ DF-X | prior bends / crossings |
|---|---|---|---|---|---|
| accepted (spec C2 with the supply-like list) | +0.023 [+0.010, +0.038] | 38.0 / 5.2 (−28% / −54%) | 72.6 / 10.6 | +0.018 [+0.006, +0.030] | 38.3 / 5.4 (−27% / −52%) |
| VIN on regulators not excluded (the spec's V1) | +0.024 [+0.012, +0.038] | 35.9 / 4.5 (−32% / −60%) | 66.3 / 8.6 | +0.019 [+0.008, +0.031] | 36.6 / 4.9 (−30% / −57%) |
| declared ports never labelled | +0.018 [+0.009, +0.029] | 39.2 / 5.6 (−26% / −50%) | 74.2 / 11.6 | +0.019 [+0.009, +0.030] | 39.3 / 5.6 (−25% / −50%) |
| span ≥ 5 | +0.016 [+0.005, +0.027] | 39.2 / 5.7 (−26% / −50%) | 73.9 / 12.0 | +0.015 [+0.004, +0.026] | 39.9 / 5.6 (−24% / −50%) |

- **The spec's V1 is reproduced exactly** without the VIN exclusion: rules complex 110.6 → 66.3 bends and
  27.3 → 8.6 crossings, DF-X +0.024 against V1's +0.023. The remaining differences in label sets are bookkeeping:
  V1 listed nets that were already island-bridge labels.
- **The VIN exclusion** costs 2.1 bends and 0.7 crossings per pair on the probe, and −0.001 DF-X. It was kept, as
  the task and the spec ask. On dev_confirm90 the official drawings label a regulator's VIN in only 3 of 11 pairs
  (ag-2455, ag-2456, ag-2526; the other 8 draw it as one wire or rail), so labelling it is usually a false positive.
  C6 is to draw it as a rail.
- **Declared ports never labelled** would avoid the corner-column port of i2n-1347, but loses label_f1 in rules
  (−0.005 DF-X), and the official drawings often label port nets (VB bias ports). Not adopted; C4(d) is the fix.
- **span ≥ 5** is worse on the probe in both arms. Not adopted. It was tried after the confirmation failed (below),
  as the one threshold change that removes some of its false positives (rules arm on dev_confirm90: 16 of the 24
  policy nets with span 4 match the official drawing, 82 of 94 with span ≥ 5). The probe decides.

**Visual review** (base | new | official, `engine_gate.py render`; PNGs deleted after viewing):
- **ag-2455** (rules, checklist 4):
  - VT, VG, VX1, VX3, VO1, VB1 and VFB are now labels at their pins, where s2 drew them as long wire trees: bends
    151 → 59, crossings 62 → 3.
  - VIN stays a long wire along the top of the sheet: excluded as supply-like, as specified, until C6 draws it as a
    rail. The official draws VIN as a top rail with ports.
- **i2n-1347** (rules, worst probe pair): VOUT is labelled at its six pins and its port glyph moved to the top-left
  corner column next to VSS. The official has VOUT on the right. VIN is still a long wire (C6). The wire tangle of
  the rules placement remains (C7 / C8).
- The confirmation pairs below −0.05 are reviewed below.

**xschem gate** (`Session` through `run7.py --root` at `5a216ac3`: save, reopen, xschem netlist twice, name-bound
compare and isomorphism, stable sha; CP-SAT pinned as in the gate harness):
- rules: the 36 changed confirm drawings plus every hierarchical confirm pair (21; their cells take the policy): 51 of
  51 deliverable.
- prior: the 42 changed confirm drawings: 42 of 42 deliverable.
- The changed probe drawings are among them (dev_confirm90 contains the probe). Every staged drawing has the gate
  harness's DF-X and rung, so the gate harness and the Session drew the same drawings.
- **Hierarchical cells.** The 21 hierarchical confirm pairs have 18 drawable cells; the policy acts in 3 of them:
  - ag-1525 `opamp`: VB2 and z labelled (z is a cell port: its pin goes to the corner column);
  - ag-1446 `comp`: VBN and VBP chosen, both rolled back to wires (no room for every label);
  - ag-2533 `bias`: VIN kept as a wire (supply-like).
  - Every cell is exact at rung 0 and every hierarchical pair is deliverable.

### Confirmation on dev_confirm90 (`runs/gate/s3_confirm` vs `runs/gate/s2_confirm`): FAIL on the type check (rules and prior)

| arm | group | exact | DF-X_all | Δ [95% CI] | W/T/L | bends | crossings | area/dev |
|---|---|---|---|---|---|---|---|---|
| rules | overall | 90/90 | 0.482 → 0.497 | +0.015 [+0.009, +0.023] | 30/55/5 | 49.2 → 37.8 (−23%) | 8.9 → 4.4 (−50%) | 8.1 → 7.8 (−3%) |
| | simple | 30/30 | 0.550 → 0.550 | +0.000 | 0/30/0 | 13.4 → 13.4 | 0.8 → 0.8 | 7.4 → 7.4 |
| | medium | 30/30 | 0.509 → 0.524 | +0.016 [+0.003, +0.029] | 10/17/3 | 35.5 → 28.8 (−19%) | 4.1 → 2.7 (−33%) | 7.9 → 7.7 (−3%) |
| | complex | 30/30 | 0.386 → 0.417 | +0.031 [+0.017, +0.044] | 20/8/2 | 98.6 → 71.1 (−28%) | 21.9 → 9.8 (−55%) | 8.9 → 8.3 (−6%) |
| prior | overall | 90/90 | 0.539 → 0.553 | +0.014 [+0.007, +0.021] | 31/49/10 | 48.7 → 36.8 (−24%) | 9.2 → 4.7 (−49%) | 9.1 → 8.7 (−5%) |
| | simple | 30/30 | 0.632 → 0.630 | −0.001 [−0.004, +0.000] | 0/29/1 | 13.4 → 13.0 | 1.0 → 1.0 | 8.0 → 8.0 |
| | medium | 30/30 | 0.538 → 0.553 | +0.015 [+0.005, +0.026] | 13/14/3 | 36.9 → 29.3 (−21%) | 5.6 → 3.2 (−44%) | 9.4 → 8.8 (−6%) |
| | complex | 30/30 | 0.447 → 0.475 | +0.028 [+0.011, +0.044] | 18/6/6 | 95.7 → 67.9 (−29%) | 21.0 → 9.8 (−53%) | 9.9 → 9.2 (−7%) |

- **oracle, oracle_pin:** byte-identical to s2 (0 of 90 drawings changed in each).
- **rules, prior:** 36 and 42 of 90 drawings changed. 90/90 exact; no rung change.
  - Label rollbacks: rules 2 → 11 nets, prior 0 → 12.
  - Ports joined by name: rules 7 → 6 (ag-1157 SW now routes), prior 8 → 8.
  - Bends, crossings and area fall overall, in the complex tier and in medium.
- **Terms:** label_f1 rules 0.550 → 0.675, prior 0.557 → 0.675; port_side rules 0.619 → 0.625, prior 0.684 → 0.687;
  orient_inv unchanged.
- **The check that fails: types.**
  - rules: switched_capacitor −0.029 (n 3).
  - prior: switched_capacitor −0.029 (n 3) and small_signal_model −0.029 (n 3).
  - Every other type gains or is unchanged: power +0.034 / +0.035 (n 17), comparator +0.042 / +0.044 (n 8),
    oscillator +0.030 / +0.022 (n 8), reference_bias +0.018 / +0.022 (n 9), rf +0.027 / +0.004, logic +0.013.
  - rules small_signal_model is −0.016, within the limit.
- **Pairs below −0.05:** rules i2n-1880 −0.086 and ag-1157 −0.052; prior i2n-1880 −0.086 and i2n-647 −0.071.
  - Next worst: ar-1713 −0.048 (both arms), i2n-1347 −0.042, i2n-1732 −0.042 (prior), ar-10 −0.039 (prior).
- **Best pairs:** rules ct-013 +0.125, ag-1080 +0.093, ag-2455 +0.092, ag-1133 +0.088; prior ag-1080 +0.111, ag-1133
  +0.088, ag-2455 +0.084, ag-2533 +0.078.

**Why the types fail.** Every loss is in label_f1, sometimes with port_side; the placement is the same, so no other
term moves. Two causes:
1. **Labels the official drawing does not use** (label_f1 only).
   - i2n-1880 (switched_capacitor): the switch control nets pg1 / pg2 / pg3 (other, fan-out 7 / 10 / 4, rate 0.82 /
     0.82 / 0.46, span 7 / 14 / 4).
   - ar-1713 and ar-10 (small_signal_model, n 3): X and Bp (other, fan-out 8 / 6, rate 0.82, span 5 / 4).
   - i2n-647 (prior): VD and VG (other, fan-out 3, rate 0.23, span 4).
   - None of these official drawings joins a signal net by name (at most its ground markers), so the policy's labels
     take label_f1 from 1.0 to 0.4-0.67 (ar-10: from undefined to 0).
   - Over all 90 pairs (rules arm) the policy chose 118 nets; the official drawings join 98 of them by name
     (precision 0.83). By the source of the official drawing: AnalogGenie 91 of 102, Image2Net 6 of 13,
     AnalogRetriever 0 of 2. The authors' label habits differ by source, which the circuit does not show. No
     threshold separates the false positives:
     - they spread over classes (other 4-5 and 6+, bias 4-5, out 6+), spans (4 to 14) and circuit sizes;
     - span ≥ 5 removes 8 of the 20 but also 16 of the 98 matching nets, and is worse on the probe (above).
2. **A labelled port net loses its port side.** ag-1157 (Voutn, out, rate 0.50), i2n-1347 (VOUT) and i2n-647 (VD /
   VG) are declared ports. A port net drawn with labels gets its port glyph in the top-left corner column
   (`engine7.ensure_ports`): port_side −0.25 in ag-1157 and −0.333 in i2n-1347. This is spec C4(d), the next step:
   put the port at the outermost label stub.

**Visual review of the pairs below −0.05** (base | new | official; PNGs deleted after viewing):
- **i2n-1880** (rules): s2 drew pg1 / pg2 / pg3 as wire trees running over and between the 21 switches, crossing
  the signal wires (bends 112, crossings 25). With the policy every switch carries a pg label at its control pin:
  bends 67, crossings 2, and the capacitor ladder reads left to right. The official draws the switches as boxes, with
  their control nets as short wires. More readable, less like the official in one term.
- **ag-1157** (rules): Voutn is labelled at its six pins, and Voutp is rolled back to a wire. The cross-coupled core
  is easier to follow (bends 40 → 27, crossings 4 → 1). The Voutn port moved from the right edge to the top-left
  corner column (cause 2).
- **i2n-647** (prior): VG and VD are labelled at the resistor ends instead of two long wires across the amplifier
  chain (bends 54 → 41, crossings 7 → 3). Their ports moved to the corner column; the official draws VG / VD as two
  bus lines along the top (cause 2).
- No drawing is broken: all are exact and deliverable through xschem.

**Decision: accepted on the probe gate, default on**, with the confirmation's type failure open.
- The probe gate passes in every arm.
  - rules +0.023 [+0.010, +0.038], prior +0.018 [+0.006, +0.030].
  - Bends −28% / −27%, crossings −54% / −52% (complex −61% / −57%), area −4%.
  - No pair below −0.05; oracle and oracle_pin byte-identical.
- The spec's V1 is reproduced exactly when the VIN exclusion is removed. The exclusion was kept as specified; it
  costs about 2 bends and 0.7 crossings per pair on the probe.
- **dev_confirm90:**
  - The aggregate confirms the gain: rules +0.015 [+0.009, +0.023], prior +0.014 [+0.007, +0.021]; bends −23% /
    −24%, crossings −50% / −49%.
  - Bends, crossings and area fall overall and in the medium and complex tiers (the simple tier is unchanged, or
    lower for prior bends); all 93 changed or hierarchical drawings are deliverable through xschem.
  - It fails the type check: switched_capacitor −0.029 in both arms (n 3, one pair: i2n-1880 −0.086) and
    small_signal_model −0.029 in prior (n 3).
  - The cause is label_f1 against official drawings that join no signal net by name, plus the corner-column port of
    labelled port nets (C4(d)).
  - Tried within this step: excluding declared ports, and span ≥ 5. Both are worse on the probe, so neither was
    adopted.
- **Default on** means: the engine labels long nets after placement whenever a plan has no `label_nets` key. A plan
  can turn it off with `label_policy: "none"`, or set its own thresholds.
- The next baseline is `runs/gate/s3_probe` (and `runs/gate/s3_confirm`).

### Proposed house-rule text (step 3)

Not applied (`knowledge/*` changes once, in a later batch):
- "Long nets that connect several devices far apart (a bias line feeding many current sources, a clock or control
  line to many switches, an internal node shared by distant stages) are drawn with a name label at each pin, not as
  one wire across the sheet. The engine does this by itself when your plan has no `label_nets`: it labels a net
  when official drawings usually label nets of its kind ({{pct:labels.by_class_fanout.bias|4-5}} of bias nets with
  4-5 pins, {{pct:labels.by_class_fanout.other|6+}} of named nets with 6 or more) and its devices end up at least 4
  slots apart. Give `label_nets` to decide yourself (then only your list is labelled), add `label_policy {rate,
  span}` to keep the engine's choice in addition to yours, or `label_policy: "none"` to turn it off."
- "Short nets between neighbouring devices stay wires. A supply that is not named as a rail (a regulator's VIN, a
  battery VBAT, V+ / V−) is not labelled like a signal: draw it as a rail along the top. A port net drawn with labels
  still has its port glyph; until the engine places it at the net (step C4), prefer `wire_nets` for an output port
  whose side matters."
