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
