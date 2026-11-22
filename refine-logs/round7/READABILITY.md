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
| 5 | labels (review fix) | every arm: the mean distance of a pair's label count from the official drawing's, \|labels − official\|, rises by at most 3% overall and in the complex tier |
| 6 | split (review fix) | `--split dev_probe30` on a dev_confirm90 run: the probe and the other 60 pairs are compared on their own; the other 60 are binding. Pairs whose DF-X rose while their crossings (+3) or bends (+5 and +20%) rose are listed as hidden rises |

Review fixes also cap `--area-rule fall` at "no rise" for a group whose base area is below the official drawings',
and add `engine_gate.py text` (xschem text measures). See "Review fixes" at the end.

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

## Step s4: C4, ports (accepted on the probe gate; the dev_confirm90 confirmation fails one check: oracle crossings flat)

**What changed** (commits `10dfc3d3`, `43dafa70`, `54e4a1de`; code tree `3eafe8baf36638d3`):

Diagnosis first:
- Before s4, 40 of 144 signal ports in the oracle probe drawings floated, joined by name only (38 in oracle_pin, 6
  in rules and prior). 10 / 9 oracle / oracle_pin port tails were longer than 3 pitches (up to 5.5 / 6.5).
- 22 of the 23 floating oracle ports whose route failed were bottom-side (`B`) requests. The cause is a bug: a port
  glyph's coarse cell box covers the cell directly above its connection point. That is the one cell a
  bottom-side port's wire must take (its forced first step), so **every** bottom-side port failed to route and floated.
- The others: labelled port nets (their pin went to the corner column), and nets the ladder joined by name.

Changes:
- **`src/n2s/realize.py`**
  - **Bottom-side exit.** `_commit_port` keeps the exit cell of the port terminal open when only the glyph's own
    box covered it.
  - **Tail cap (C4b).** `realize(port_tail=...)`, in device pitches. `device_pitch` is fidelity's median
    nearest-neighbour distance of the device centres, so the engine and the measure use the same pitch.
    - A requested side whose straight tail (distance plus sideways offset) would exceed the cap is drawn at the
      anchor pin's free exit instead (`_place_port_exit`). It is recorded in `meta["port_side_unmet"]` with why
      `tail`.
    - After routing, a tail the router drew longer than the cap (a detour; `_tail_path`) is cut back to the cap
      with the glyph on a short stub at the cut. If that fails, the whole tail comes out and the glyph is re-hung
      off the rest of the tree. Recorded with why `route`.
    - `_rip_edges` / `_unrip_edges` take the edges out of the router's occupancy and put them back exactly.
  - **Exit lanes** (not in the spec, needed for the bends check).
    - The anchor of a side port prefers a pin that faces the side, when that pin is within one pitch of the
      outermost pin and its straight lane to the device extent is clear.
    - The glyph is tried first on the anchor's exit lane, 2-4 grid steps out (`_lane_offsets`), and only where the
      first two cells of its own exit are free (`_lane_free`).
    - Before this, top / bottom ports put the glyph at the anchor's column while gates exit sideways: 2-3 bends per
      tail. The variant without lanes added +87 tail bends on the oracle probe.
  - **Re-hang (C4c).** A port glyph the router cannot reach is re-hung on a straight stub off its routed tree,
    from the stub end reaching furthest toward the side (`_hang_port`), instead of floating
    (`meta["ports_rehung"]`).
  - **Labelled port nets (C4d).** The port glyph takes the place of the label of the net's outermost pin toward its
    requested side, else toward its class side (outputs right, the rest left).
    - It goes on a tail out beyond the device extent, within the cap, unless that pin faces away from the side.
    - Otherwise, or when the tail does not fit, it goes at the label stub of the pin reaching furthest toward the
      side (`_place_port_stub`, `_outward`).
    - If the tail route fails, realize drops the glyph and records `meta["port_tail_dropped"]`; engine7 redraws that
      pitch with `side_tail_off` (the glyph at the label stub). That case came from dev_confirm90 ag-1060: before
      the fix, its pin lost its name, no pitch was exact, and the oracle fell to the all-label rung 4.
    - All-or-nothing rollback is unchanged: a rolled-back net drops the glyph too and gets its port as before.
- **`src/n2s/place.py` (C4a).** A CP-SAT pull of each port_side net's outermost device toward its side, per slot
  beyond `free` (L its column, R width − column, T its row, B last row − row). **Off by default** (`pull` 0); see
  "Attribution" below.
- **`src/n2s/engine7.py`**
  - **Corner column (C4e).** `ensure_ports` places the name-joined columns last, 3 grid steps out
    (`COLUMN_GAP`, was 8). A column moves out one step at a time, up to 24, until no pin glyph or text touches a
    device box, an estimated device name, a wire, a label or its text (`_ink_boxes`, `_column_spots`).
    - An R column clears the drawing by the glyph and text width: the xschem writer draws a pin without wires with
      its text to the left.
  - The pinned plans' side columns for name-joined pins (`sides=`) now apply to every plan with `port_side`
    (extended, not duplicated).
  - The tail cap goes to every realize call of the ladder. `info["ports"]` records mode, tail, pull, free, unmet,
    rehung, at_label, side_tail_off, by_name and stubbed.
- **New `src/n2s/portpolicy.py`**: plan key, schema, params, sanitize, side requests.
- **New `src/n2s/portcheck.py`**: `port_report(d)` per port glyph.
  - How it is attached: on a pin; on a wire whose piece reaches a pin; or by name, meaning floating (also a glyph
    wired only to a net label).
  - Its tail: the chain from the glyph to the first pin, junction or branch, in pitches, with its bends.
  - The rail / drawn-nowhere classes.
- **New plan key `port_policy: {tail, pull, free} | "none"`** (default `{tail: 3, pull: 0, free: 2}`; `"none"`: no
  cap, no pull, no lanes).
  - `tools.MODEL_PLAN_KEYS` / `MODEL_PLAN_SCHEMA` (one definition, `portpolicy.SCHEMA`). `plan_problems` checks the
    string `"none"`.
  - The studio's schema validator gains `exclusiveMinimum`, so a tail of 0 is rejected.
  - The draw_plan description is rewritten to stay at most 900 characters (899): same content, shorter wording, and
    `port_policy` added. `SKILL.md` regenerated.
  - `draft.sanitize_plan`: `"none"` in any case is kept. A tail that is not positive, a pull / free out of range and
    unknown entries are dropped and reported.
  - ops: new plan op `port_policy {mode: on|none, tail, pull, free}`. It is allowed on pinned plans, where the cap
    applies and the pull only acts if the plan is relaxed. Decision `port_policy`.
  - The adherence readback reads the version's port record (`Version.metrics["ports"]`, set by `Session.from_plan`).
    It is honoured when the engine used the settings asked and no drawn tail exceeds the cap; the detail lists the
    unmet sides.
  - The `port_side` op's note for a label net now says that its glyph takes the place of the label of its outermost
    pin.
  - `plan_from_drawing` does not emit the key: a drawing carries `port_side`, not a policy.
- **`scripts/r7/engine_gate.py`**
  - The records carry the engine's port record.
  - New command `ports [BASE] NEW`: floating glyphs (signal / rail / drawn nowhere), tails above the cap, the longest
    tail, tail bends and unmet sides, base → new. Exit 3 when NEW has a floating signal glyph or a tail above the cap.
  - The measurements and `HARNESS` are unchanged, so s3 runs stay comparable.
- **Prompt-visible text changed** (not the house rules; `knowledge/*` untouched): the draw_plan schema and
  description, and the ops catalogue (the new op, the `port_side` note). Model requests that carry them get new
  replay-cache keys.
- **Not done:**
  - **Rail ports.** A declared VDD / GND port is still a name-joined pin in the (moved-in) corner column: 50 on the
    probe and 155 on dev_confirm90 per arm. Spec C4 does not cover them (the lens's "rail ports at the rail's marker"
    is a separate change).
  - **Ports of nets drawn nowhere** (only implied bulks) can only be joined by name: 4 on the probe, 8 on
    dev_confirm90.
  - The decision ledger does not list `port_policy` (nor `islands`, `axis`, `first`, `label_policy`).
- **Tests** (round7 suite 508 passed, 1 xfailed). `tests/round7/test_readability.py` has 14 new s4 tests:
  - port_report classes, floating detection (a glyph on nothing, a glyph wired only to a label), tails and bends;
  - the bottom-side exit cell (unit, and no floating port on an OTA with three bottom ports);
  - the tail cap (ROW fixture: a 5.6-pitch left tail is drawn at the pin and reported; `"none"` and `{tail: 8}` draw
    the side);
  - the pull (on, off, R side; `"none"` = no pull);
  - golden placement against the step-s3 placer for every plan with the default policy, including plans with
    `port_side`;
  - labelled port nets get their glyph in place of a label (requested side, class side, a one-pin net);
  - the side-tail retry (`side_tail_off`, and dev pair ag-1060 at rung 0);
  - `_tail_path` and the exact rip / unrip;
  - the column at 3 grid steps that moves clear of a label's text;
  - params / sanitize; the schema and `plan_problems`; the op, decisions and readback;
  - dev probe pairs ag-2456 (oracle, oracle_pin) and i2n-1347 (rules): every signal port wired, no tail above 3;
  - Session through xschem with the readback.

  Updated tests:
  - `test_studio_ops`: the old-engine regression shims the old realize to ignore `port_tail`; the drawings are still
    byte-identical. The OTA port-side test now states IBIAS's top side as unmet within the cap, and VOUT's re-hang
    under `"none"`. The registry lists the new op.
  - `test_pinplace`: unpinned labelled port nets now get their glyph wired on the requested side, not in the
    top-left column.

### Gate on dev_probe30 (`runs/gate/s4_probe` vs `runs/gate/s3_probe`, `--targets oracle,oracle_pin --area-rule rise10`): PASS

| arm | group | exact | DF-X_all | Δ [95% CI] | W/T/L | bends | crossings | area/dev |
|---|---|---|---|---|---|---|---|---|
| rules | overall | 30/30 | 0.533 → 0.533 | +0.000 [−0.002, +0.004] | 1/27/2 | 38.0 → 38.1 (+0%) | 5.2 → 5.2 (+0%) | 7.6 → 7.2 (−5%) |
| | complex | 10/10 | 0.374 → 0.377 | +0.003 [−0.003, +0.012] | 1/8/1 | 72.6 → 72.8 (+0%) | 10.6 → 10.6 (+0%) | 8.4 → 8.2 (−2%) |
| prior | overall | 30/30 | 0.596 → 0.597 | +0.001 [−0.001, +0.005] | 2/27/1 | 38.3 → 38.3 (+0%) | 5.4 → 5.4 (+0%) | 8.7 → 8.3 (−4%) |
| | complex | 10/10 | 0.468 → 0.474 | +0.006 [+0.000, +0.016] | 2/8/0 | 70.1 → 70.3 (+0%) | 11.2 → 11.2 (+0%) | 9.7 → 9.6 (−2%) |
| oracle | overall | 30/30 | 0.839 → 0.840 | +0.001 [−0.003, +0.006] | 4/22/4 | 25.8 → 23.5 (−9%) | 2.6 → 2.4 (−8%) | 13.2 → 12.6 (−4%) |
| | complex | 10/10 | 0.843 → 0.847 | +0.003 [−0.007, +0.015] | 3/5/2 | 44.3 → 40.5 (−9%) | 4.0 → 3.8 (−5%) | 16.8 → 16.4 (−2%) |
| oracle_pin | overall | 30/30 | 0.942 → 0.941 | −0.001 [−0.004, +0.001] | 1/27/2 | 25.4 → 22.9 (−10%) | 2.6 → 2.3 (−9%) | 17.2 → 16.2 (−6%) |
| | complex | 10/10 | 0.954 → 0.951 | −0.003 [−0.010, +0.003] | 1/7/2 | 45.5 → 40.3 (−11%) | 4.2 → 3.8 (−10%) | 23.6 → 22.3 (−6%) |

Per tier (simple / medium):
- oracle bends −18% / −6%, crossings −25% / −9%;
- oracle_pin bends −24% / −1%, crossings −20% / −7%;
- area falls in every tier of every arm.

- **Ladder:** all 120 exact. No rung change. Label rollbacks unchanged in every arm. Ports joined by name by the
  ladder: oracle 5 → 0, oracle_pin 2 → 0.
- **Terms:**

  | term | rules | prior | oracle | oracle_pin |
  |---|---|---|---|---|
  | port_side | 0.610 → 0.613 | 0.640 → 0.651 | 0.917 → 0.923 | 0.956 → 0.949 (−0.007) |
  | label_f1 | +0.000 | +0.000 | +0.002 | +0.000 |
  | orient_inv | unchanged | unchanged | unchanged | unchanged |
  | placement terms | unchanged | unchanged | unchanged | unchanged |

  The port_side term falls by at most 0.007 in any arm (test: ≤ 0.02).
- **Types:** the largest loss is −0.018 (oracle current_mirror, n 1, ag-972). rules and prior comparator: −0.016
  (n 1, ag-1077).
- **Worst pairs:**

  | arm | pairs |
  |---|---|
  | oracle | ag-2456 −0.028, ag-972 −0.018, ag-2455 −0.016, ar-2393 −0.016 |
  | oracle_pin | ag-2456 −0.028, ag-2484 −0.016 |
  | rules / prior | ag-1077 −0.016 (CLK: the old corner column read as L, its glyph now sits on the class-side tail at the top) |

  None is below −0.05. Every oracle loss is port_side: requested sides that need a tail over 3 pitches (ag-2456 VB2
  4.7 and VREF 3.5; ag-2455 VB2; ag-972 VNB2 at a label stub).
- **Determinism:** the run reproduces a scratch run of the same code (120/120 records and drawings) and the run at
  `43dafa70` (120/120, which the ag-1060 retry does not touch). The probe inside the dev_confirm90 run equals the
  probe run (120/120).

**Port glyphs** (`engine_gate.py ports`; the s4 tests on the 30 pairs):

| arm | floating signal glyphs | tails > 3 pitches | longest tail (pitch) | port-tail bends | requested sides unmet |
|---|---|---|---|---|---|
| rules | 6 → 0 | 0 → 0 | 0.67 → 2.29 | 107 → 109 | 0 |
| prior | 6 → 0 | 0 → 0 | 0.67 → 0.67 | 87 → 89 | 0 |
| oracle | 40 → 0 | 10 → 0 | 5.52 → 3.00 | 174 → 106 | 12 (10 tail, 2 route) |
| oracle_pin | 38 → 0 | 9 → 0 | 6.46 → 3.00 | 201 → 118 | 11 (9 tail, 2 route) |

- 144 signal ports per arm.
- Unchanged in every arm: 50 rail ports and 4 ports of nets drawn nowhere stay name-joined (see "Not done").

**Attribution** (probe; scratch wrappers of the gate run at the final code, each with one change; Δ against s4):

| variant | oracle Δ DF-X | oracle bends / crossings | oracle_pin bends / crossings | port_side oracle / pin | area | floating signal |
|---|---|---|---|---|---|---|
| `port_policy: "none"` (no cap, no lanes) | +0.001 | +19% / +15% | +20% / +19% | +0.007 / +0.003 | 0% | 0 |
| corner column at 8 grid steps (C4e off) | 0 | 0 / 0 | 0 / 0 | 0 | +5% (rules, prior, oracle), +4% (pin) | 0 |
| bottom-side exit bug kept | −0.002 | −2% / −1% | −2% / −3% | −0.006 / −0.006 | +1% | 4 per oracle arm |
| no glyph in place of a label (C4d off) | 0 | 0 / 0 | 0 / 0 | 0 | +1% | 2-3 per arm |

- The cap and the lanes give almost all of the bend and crossing reduction. They cost 0.007 / 0.003 port_side.
- Moving the column in gives the area reduction (−4% to −6%).
- The other two parts mostly wire glyphs that floated: the re-hang catches most bottom-side ports even with the bug
  kept.
- C4d costs rules / prior 0.008 / 0.004 port_side on the probe: the old corner column read as L for left-side
  official ports.

**The pull (C4a) is off by default.** It is kept behind `port_policy {pull, free}`.
- Measured on the oracle arm against s3:
  - linear pulls (weight 2 / 4) raised crossings and area (+24% complex area at weight 4);
  - a free zone helps;
  - 9 settings were scanned on the probe. `{pull 1, free 2}` passed with DF-X +0.013 [+0.002, +0.027] (10 W / 4 L),
    tau_y +0.015, row / col ARI +0.034 / +0.032, crossings −8%.
  - Every placement was OPTIMAL in both runs, so the gain is the objective choosing among equal-cost layouts (ports'
    devices toward their official side), not search noise.
- **On dev_confirm90 the same setting fails the crossings check:** DF-X +0.006 [+0.001, +0.011], but oracle crossings
  252 → 262 summed over 90 pairs (+4% against s3; complex +0%).
  - The setting was chosen on the probe, and the confirmation shows it does not hold crossings down. It was not
    tuned further on confirmation data.
  - Plans that ask for a pull still get it. With the default, every plan places exactly as at s3 (golden test).

**xschem gate** (`Session` through `run7.py --root runs/xs_s4` at `54e4a1de`: save, reopen, xschem netlist twice,
name-bound compare and isomorphism, stable sha):
- Pairs: the 30 probe pairs and all 21 hierarchical dev_confirm90 pairs, each in all four arms: **184 of 184
  deliverable**.
- The 21 hierarchical pairs' 18 drawable cells are drawn with `realize_plan(cell, {})` and take the new defaults.
- Every staged drawing read back from its saved file has the gate harness's DF-X (184 / 184), so the Session and the
  harness drew the same drawings.
- Ports touch the interface check, which passes everywhere.

**Visual review** (base | new | official; PNGs deleted after viewing):
- **ag-2456 oracle** (worst probe pair):
  - the VB2 / VREF tails no longer cross the left half of the sheet (they are drawn at their pins; the side is
    unmet, −0.028);
  - the bottom-side ports VB3 / VOUT, which floated, are wired;
  - VB1 / VIN take a label's place; VDD / VSS sit closer.
- **i2n-1347 rules:** VOUT (labelled by the s3 policy) left the top-left corner column for a tail to the right edge,
  where the official has it. This was s3's open C4(d) case; ag-1157's Voutn on dev_confirm90 moved the same way.
- **i2n-1733 oracle_pin:** Vc's 5.8-pitch wrap-around tail is cut back. Dn_PD / Dn_FD (bottom side) no longer float.
- **ag-1103 oracle** (worst dev_confirm90 pair, −0.048): RFOUT and VB_DA would need 4-9-pitch tails and are drawn at
  their pins; VB_PA / VB_PA2 tails are cut back. The sheet loses its long wire runs to the edges; the official's
  sides are lost for those ports.
- **ag-1060 oracle:**
  - Q is drawn at its pin (a 4.7-pitch tail would be needed);
  - Q_bar and U take a label's place (Q_bar after the side-tail retry);
  - L, which floated at the bottom, is wired with a 2.4-pitch tail; the long run along the bottom is L's own tree.
- No drawing is broken.

### Confirmation on dev_confirm90 (`runs/gate/s4_confirm` vs `runs/gate/s3_confirm`): FAIL on oracle crossings

| arm | group | exact | DF-X_all | Δ [95% CI] | W/T/L | bends | crossings | area/dev |
|---|---|---|---|---|---|---|---|---|
| rules | overall | 90/90 | 0.497 → 0.497 | −0.001 [−0.002, +0.001] | 3/80/7 | 37.8 → 38.0 (+1%) | 4.4 → 4.5 (+2%) | 7.8 → 7.4 (−5%) |
| | complex | 30/30 | 0.417 → 0.415 | −0.002 [−0.006, +0.002] | 1/24/5 | 71.1 → 71.7 (+1%) | 9.8 → 10.1 (+3%) | 8.3 → 8.1 (−3%) |
| prior | overall | 90/90 | 0.553 → 0.552 | −0.001 [−0.003, +0.001] | 4/78/8 | 36.8 → 37.0 (+1%) | 4.7 → 4.7 (+1%) | 8.7 → 8.3 (−5%) |
| | complex | 30/30 | 0.475 → 0.474 | −0.001 [−0.005, +0.005] | 3/22/5 | 67.9 → 68.7 (+1%) | 9.8 → 9.9 (+1%) | 9.2 → 9.0 (−2%) |
| oracle | overall | 90/90 | 0.850 → 0.852 | +0.002 [−0.001, +0.005] | 14/65/11 | 27.1 → 25.4 (−7%) | 2.79 → 2.80 (+0.4%) | 13.5 → 13.0 (−4%) |
| | complex | 30/30 | 0.850 → 0.850 | +0.000 [−0.007, +0.007] | 7/16/7 | 46.2 → 44.2 (−4%) | 5.4 → 5.3 (−2%) | 16.6 → 16.2 (−2%) |
| oracle_pin | overall | 90/90 | 0.940 → 0.939 | −0.001 [−0.002, −0.000] | 2/82/6 | 23.4 → 21.6 (−8%) | 2.1 → 2.1 (−1%) | 18.2 → 17.1 (−6%) |
| | complex | 30/30 | 0.941 → 0.938 | −0.003 [−0.006, +0.000] | 2/23/5 | 39.8 → 37.9 (−5%) | 4.3 → 4.2 (−2%) | 23.9 → 22.5 (−6%) |

- **Exact and ladder:** all 360 exact. No rung change (ag-1060 oracle stays at rung 0; see the retry). Label rollbacks
  unchanged.
- **Port glyphs:**

  | arm | floating signal glyphs (of 373 signal ports) | tails > 3 pitches | longest tail (pitch) | requested sides unmet |
  |---|---|---|---|---|
  | rules | 43 → 0 | 1 → 0 | 3.33 → 2.92 | 1 |
  | prior | 51 → 0 | 0 → 0 | 0.71 → 3.00 | 0 |
  | oracle | 119 → 0 | 25 → 0 | 9.69 → 3.00 | 32 |
  | oracle_pin | 119 → 0 | 21 → 0 | 9.14 → 3.00 | 22 |

  Port-tail bends: oracle 383 → 251, oracle_pin 415 → 259.
- **Terms:**

  | term | rules | prior | oracle | oracle_pin |
  |---|---|---|---|---|
  | port_side | −0.005 | −0.006 | +0.011 | −0.009 |
  | label_f1 | +0.000 | +0.000 | +0.001 | +0.000 |

  Within the 0.02 test in every arm.
- **Types:** no type loses more than 0.012 (oracle rf, n 4). The s3 type failures (switched_capacitor,
  small_signal_model: label_f1 in rules / prior) are unchanged: +0.000.
- **Worst pairs** (none below −0.05):

  | arm | pairs |
  |---|---|
  | oracle | ag-1103 −0.048, ag-1223 −0.034, ag-2456 −0.028 |
  | rules | ag-1080 −0.031 |
  | prior | i2n-2188 −0.042 |

  The rules / prior losses are labelled port nets that the old corner column read as L (CLK, OUTP, Q+, I−). Their
  glyph now sits on the class-side tail or a label stub, read as T / R / B. Gains in the same arms: ag-1157 Voutn
  and i2n-1347 VOUT moved to R, as the official draws them (s3's open C4(d) case).
- **The check that fails: oracle crossings must fall.**
  - They are flat: 251 → 252 summed over 90 pairs. The complex tier falls (−2%) and bends fall 7%.
  - The extra crossings come from ports that are now wired: ag-748 +3 (a bottom-side port that floated), ag-787 +2
    and ag-3257 +2 (labelled port nets on side tails; DF-X +0.048 and +0.021), and ag-1060 +2.
  - The 43dafa70 run showed oracle crossings −6%. That figure was an artefact: there ag-1060 fell to the all-label
    rung (0 crossings, 59 labels), and the retry fix removed it.
  - Not tuned further on confirmation data.

**Decision: accepted on the probe gate, default on** (`port_policy` absent = `{tail: 3, pull: 0, free: 2}`).
- The probe gate passes in every arm:
  - oracle: bends −9%, crossings −8%, area −4%, DF-X +0.001;
  - oracle_pin: bends −10%, crossings −9%, area −6%, DF-X −0.001;
  - rules / prior: area −5% / −4%, everything else flat.
- The s4 tests hold on the 30 pairs: no floating signal-port glyph (was 40 / 38 / 6 / 6), no tail above 3 pitches
  (longest 3.00, was 6.46), port_side down by at most 0.007 per arm.
- xschem gate 184 / 184.
- dev_confirm90 confirms everything except the oracle crossings check: flat, +1 crossing in 90 pairs; the complex tier
  falls.
- C4(a), the pull, is implemented and exposed, but off by default: it adds crossings on dev_confirm90.
- The next baseline is `runs/gate/s4_probe` (and `runs/gate/s4_confirm`).
- Superseded runs, kept as evidence:
  - `runs/gate/s4a_*_10df`: pull on, ag-1060 bug;
  - `runs/gate/s4b_*_43da`: pull off, ag-1060 bug.

### Proposed house-rule text (step 4)

Not applied (`knowledge/*` changes once, in a later batch):
- "Every port is drawn wired to its net, at the edge of the drawing on its side, with a short straight tail: at most
  3 device pitches (the longest port tail in the official drawings). The engine does this by itself.
  - When a requested `port_side` would need a longer tail, the engine draws the port at its net's outermost pin
    instead and reports the side unmet.
  - To get the side anyway, place the net's device near that edge (rows / cols, relations), or give `port_policy
    {tail: <pitches>}` (or `"none"` to draw every side whatever the tail)."
- "A port net drawn with labels still gets one port glyph: it replaces the label of the net's outermost pin toward its
  side (outputs right, the rest left, unless `port_side` says otherwise). You do not need `wire_nets` to keep an
  output port on the right."
- "`port_policy {pull: w}` asks the placer to move a port net's outermost device toward its requested side (w per
  slot beyond `free` slots). It is off by default because it adds crossings on dev circuits; use it when a port must
  sit on the edge and the plan gives no rows / cols."

## Step s5: C8 text, then C5 stage 1 (gl1) (accepted with compaction on by default; the text reservation is implemented behind plan key `text_clear`, OFF by default: it fails the oracle bends check)

**What changed** (commit `68f421f2`; code tree `2a291cdce7e5e122`):

Diagnosis first (xschem side, `scripts/r7/text_overlap.py`):
- The text model was checked against xschem itself: `validate` compares the modelled instance boxes (symbol, pin
  boxes, every drawn text) with xschem's own `instance_bbox` under a virtual X server. 331 instances of 4 saved probe
  drawings (rules, oracle, oracle_pin; flipped, upside-down and horizontal parts, markers, ports): largest difference
  0.1 px on any side.
- Wires through text in the saved s4 drawings (`runs/xs_s4`, probe; a wire must enter the text box by more than 1 px):

  | arm | device texts hit (pairs) | label texts hit (pairs) |
  |---|---|---|
  | rules | 4 (2) | 9 (8) |
  | prior | 7 (3) | 7 (6) |
  | oracle | 6 (2) | 5 (4) |
  | oracle_pin | 6 (2) | 5 (3) |

  dev_confirm90 (written with the Session's writer): device texts 23 / 29 / 10 / 7, label texts 26 / 23 / 21 / 16.
- Why: realize reserved the draw.io label box (`_label_box`): a transistor's name at y+22..38 (4-terminal: 22 lower)
  where the house symbol prints it at y+2..15, no value text at all, no ground-marker name (the writer always prints
  the net name right of the marker), and a port glyph of 10 units with an estimated text width where xschem draws a
  22-unit glyph and its text 25 units out at size 0.25.

Changes:
- **New `src/n2s/textmetrics.py`**: xschem 3.4.4's text extents (per-character advances at sizes 0.2 and 0.25,
  calibrated with `instance_bbox`; line heights 13 / 16; strings measure within 0.1 of the sum).
- **`src/n2s/io/xschem.py`**: `sym_text_boxes` / `sinst_text_boxes` (the visible texts of an instance, @attributes
  substituted, turned with it), `house_symdef`, `device_text_attrs` (@disp / @value / @model as `_device_record` sets
  them), `label_orient` (the writer's marker / port / net-label turn rule, now shared with compaction).
- **`src/n2s/realize.py`, plan key `text_clear` (default false)**:
  - `device_text_boxes`: a device's name and value boxes from the house symbol's own text records (engine flips map
    onto the house symbol's origin); `marker_boxes`: a ground / supply marker's name and a port's glyph and name.
  - Reserved point-wise (`_block_text`): the grid points inside the box shrunk by 1 px. Every routing step into the
    box has an end point there, so a wire can still run along a grid line just outside the text.
  - With text reserved, three engine paths needed fixing (all under `text_clear`): a port on a vertical tail is never
    mirrored (the writer draws it unmirrored, so it is reserved where it is drawn); a side port tries its anchor's
    exit lane two steps further out before a glyph off the lane (port-tail bends 106 → 102 oracle); a rail marker never
    covers its own pin's stub or first exit cells (dev_confirm90 i2n-1187 rules / prior: a ground marker drawn over
    the stub of an upward-facing pin made every pitch inexact once the marker's name was reserved, rung 0 → 5).
  - Without the key realize draws **byte-identically to step s4** (120 / 120 probe drawings with compaction off;
    test against the s4 realize from git history).
- **New `src/n2s/compact.py` (C5 stage 1, gl1), plan key `compact` (`"lines"` default, `"off"`)**:
  - After the engine ladder: a grid line is occupied when an instance's extent touches it (symbol box, plus every text
    as xschem draws it: device texts, marker / port glyphs and names, net-label names on the side the writer turns
    them to; an extent occupies the lines that bracket it) or a wire has a vertex on it or runs along it. Each gap of
    free lines keeps one line; the rest are removed and everything beyond moves by one grid step per line.
  - No coordinate changes order and no occupied lines merge: crossings stay crossings, pins stay on their wires, and
    no text comes closer to a wire than it was. Bends and crossings are unchanged by construction.
  - `engine7._compact` checks the result again and falls back to the columns only, the rows only, or the routed
    drawing. The checks:
    - the ladder's own exactness check;
    - the same rows and columns read back (`_readback`, fidelity's and plan_from_drawing's cluster ranks);
    - no port tail above the port policy's cap.
  - Two of these checks are measured in the drawing's device pitch, which compaction shrinks:
    - **Read-back:** in a pinned OTA, M1 (gate left) and M3 (gate right) share a slot column with centres 40 px apart.
      That is 0.27 pitch before compaction and 0.37 after, above the 0.35 tolerance, so they read as two columns.
      Without the check, the pinned read-back tests failed and oracle_pin col_ari fell by 0.011.
    - **Port tails:** ag-1324 oracle and ar-2393 oracle_pin with text_clear had tails of 3.14 / 3.20 pitches.
  - Recorded in `info["compact"]`: mode, applied, axes, lines removed, area, and why a fallback was taken.
  - Hierarchical cells (`realize_plan(cell, {})`) are compacted too.
- **Plan exposure** for both keys:
  - `tools.MODEL_PLAN_KEYS` / `MODEL_PLAN_SCHEMA` (`compact.SCHEMA`; `text_clear` boolean). The draw_plan description
    is rewritten to stay at 900 characters, and `SKILL.md` is regenerated.
  - `draft.sanitize_plan` drops a compact mode other than lines / off, and a non-boolean text_clear.
  - New ops plan ops `compact {mode}` and `text_clear {value}`, with decisions `compact` / `text_clear`.
  - Adherence readback from `Version.metrics["compact"]` / `["text_clear"]` (set by `Session.from_plan`):
    - compact: honoured when the engine ran the mode asked and kept the compacted drawing (or there was nothing to
      remove);
    - text_clear: honoured when the engine reserved the texts as asked.
  - `plan_from_drawing` emits neither: a drawing does not carry them.
- **Prompt-visible text changed** (not the house rules; `knowledge/*` untouched): the draw_plan schema and description,
  and the ops catalogue. Model requests that carry them get new replay-cache keys.
- **Tests** (round7 suite: 529 passed, 1 xfailed).
  - New: `tests/round7/test_readability_s5.py`, 23 tests:
    - text extents against the calibration;
    - engine device / marker boxes equal the writer's texts (names, values, flips, horizontal parts);
    - no wire through any text with text_clear, compacted or not; compaction adds none without it;
    - `_block_text` catches every routing step into a box (randomised);
    - vertical port tails never mirrored; the side-port order;
    - `removable` and the bracket rule;
    - compaction exact, idempotent, area down, rows / columns read back the same;
    - a failing compaction keeps the routed drawing; pinned plans; port tails within the cap on ag-1324 / ar-2393;
    - dev pairs i2n-1732 / ag-2533 / ag-2456 have 0 text hits with text_clear; i2n-1187 stays at rung 0;
    - the s4-identity golden test;
    - schema, sanitize, ops, readback and Session through xschem for both keys.
  - Updated: `test_studio_ops` (registry lists the two ops; the old-engine shim gives the old realize the text helpers
    so both engines compact the same routed drawing).

### Gate on dev_probe30 (`runs/gate/s5_probe` vs `runs/gate/s4_probe`, no bend targets, `--area-rule fall`): PASS

| arm | group | exact | DF-X_all | Δ [95% CI] | W/T/L | bends | crossings | area/dev |
|---|---|---|---|---|---|---|---|---|
| rules | overall | 30/30 | 0.533 → 0.533 | +0.000 [+0.000, +0.000] | 0/30/0 | 38.1 → 38.1 (0%) | 5.2 → 5.2 (0%) | 7.2 → 6.2 (−14%) |
| | complex | 10/10 | 0.377 → 0.377 | +0.000 | 0/10/0 | 72.8 → 72.8 | 10.6 → 10.6 | 8.2 → 7.5 (−8%) |
| prior | overall | 30/30 | 0.597 → 0.598 | +0.001 [−0.001, +0.004] | 2/27/1 | 38.3 → 38.3 | 5.4 → 5.4 | 8.3 → 6.9 (−16%) |
| | complex | 10/10 | 0.474 → 0.472 | −0.002 [−0.006, +0.000] | 0/9/1 | 70.3 → 70.3 | 11.2 → 11.2 | 9.6 → 8.7 (−9%) |
| oracle | overall | 30/30 | 0.840 → 0.841 | +0.000 [+0.000, +0.001] | 1/29/0 | 23.5 → 23.5 | 2.4 → 2.4 | 12.6 → 9.6 (−24%) |
| | complex | 10/10 | 0.847 → 0.848 | +0.001 [+0.000, +0.004] | 1/9/0 | 40.5 → 40.5 | 3.8 → 3.8 | 16.4 → 13.1 (−20%) |
| oracle_pin | overall | 30/30 | 0.941 → 0.941 | −0.000 [−0.002, +0.001] | 1/28/1 | 22.9 → 22.9 | 2.3 → 2.3 | 16.2 → 11.9 (−27%) |
| | complex | 10/10 | 0.951 → 0.953 | +0.001 [+0.000, +0.004] | 1/9/0 | 40.3 → 40.3 | 3.8 → 3.8 | 22.3 → 17.5 (−22%) |

Per tier, area falls in every tier of every arm:
- simple −19% / −27% / −33% / −37%;
- medium −18% / −16% / −22% / −27% (rules / prior / oracle / oracle_pin).

Other results:
- **Ladder:** all 120 exact. No rung change. Label rollbacks and ports joined by name unchanged.
- **Compaction applied:** in 28 / 29 / 30 / 29 of 30 drawings.
  - The drawings kept as routed: ag-972, amsnet-642 (rules); i2n-1733 (prior); ag-2334 (oracle_pin).
  - Median area ratio per drawing: 0.92 / 0.84 / 0.82 / 0.74; the smallest is 0.48.
- **Terms:** row / column ARI and both taus are unchanged in every arm, because the read-back check keeps them.
  - Every DF-X change is the port_side term: compaction moves the device extent, so a port can read as nearest to
    another side.
  - port_side: rules +0.000, prior +0.006, oracle +0.004, oracle_pin −0.001. label_f1 and orient_inv unchanged.
- **Types:** the largest loss is −0.002. **Worst pairs:** prior ag-2580 −0.021 (port_side), oracle_pin i2n-1733 −0.018
  (port_side). None is below −0.05.
- **Wires through text** (the drawings written with the Session's writer): unchanged in every arm. No new overlap,
  and compaction keeps every text clear of what it was clear of.
- **Ports:** no floating signal glyph, no tail above the cap; tail bends unchanged.
- **Determinism:** the committed run equals the scratch run of the same code (120 / 120 drawings), and the probe
  inside the dev_confirm90 run equals it (120 / 120).

**xschem gate** (`Session` through `run7.py --root runs/xs_s5` at `68f421f2`: save, reopen, netlist twice, name-bound
compare and isomorphism, stable sha), the 30 probe pairs:

| arm | deliverable | stable | close_dots | jog | device / label texts hit (saved .sch) |
|---|---|---|---|---|---|
| rules | 30 / 30 | 30 | 13 → 13 | 62 → 62 | 4 → 4 / 9 → 9 |
| oracle_pin | 30 / 30 | 30 | 17 → 17 | 22 → 22 | 6 → 6 / 5 → 5 |

- close_dots does not rise (the gate allows +10%).
- Every staged drawing read back from its saved file has the gate harness's DF-X (60 / 60).

### `text_clear` (default off): the C8 text reservation fails the oracle bends check

Probe (`runs/gate/s5x_probe_textclear`, scratch wrapper adding `text_clear: true` to every plan, same code, vs
`runs/gate/s4_probe`):

| arm | DF-X_all Δ | bends overall / complex | crossings overall / complex | area/dev | texts hit device / label |
|---|---|---|---|---|---|
| rules | −0.001 | 38.1 → 37.7 (−1%) / 72.8 → 71.9 (−1%) | 5.2 → 5.2 (+1%) / +0% | −15% | 4 → 0 / 9 → 0 |
| prior | +0.000 | 38.3 → 38.1 (−1%) / −0% | 5.4 → 5.3 (−1%) / +2% | −18% | 7 → 0 / 7 → 0 |
| oracle | +0.000 | **23.5 → 24.3 (+3.4%: 705 → 729 summed, limit 726)** / 40.5 → 40.4 | 2.4 → 2.4 / −5% | −24% | 6 → 0 / 5 → 0 |
| oracle_pin | +0.000 | 22.9 → 23.0 (+0%) / −1% | 2.3 → 2.4 (+3%) / +3% | −30% | 6 → 0 / 5 → 0 |

- All 120 exact. On the xschem side (`runs/xs_s5x_textclear`, rules and oracle_pin, 30 pairs):
  - deliverable 30 / 30 in both arms;
  - device texts hit 5 → 0 and 6 → 0, label texts 14 → 0 and 5 → 0 in the saved .sch;
  - close_dots 13 → 11 and 17 → 17.
- **The one failing check:** oracle bends overall +3.4% against the +3% noise limit (3 bends over). The complex tier
  falls slightly.
- **Where the bends come from** (oracle, per pair against s4):
  - i2n-1732 +11: Vbat is drawn as a wired bulk of 4-terminal PMOS. The house symbol prints each name at the top on
    the bulk side. In s4 the Vbat wires ran up through MP0..MP4's names; now they go around (Vbat 9 → 15 bends).
    Spec C6, supply-like rails, removes those bulk wires.
  - amsnet-642 +4 (R1's column passes R3's value); ag-2484 +3; ag-972 +3; the rest within ±2.
- **Attribution** (probe, oracle bends summed over 30 pairs, s4 705; scratch variants on the way to the final code):
  - device texts only, markers and ports as in s4: 721 (+2%). Ground-marker names then get crossed: label texts hit
    9 → 17 / 7 → 15 / 5 → 12 / 5 → 6.
  - Device and marker texts with the round-2 port box: 717 (+1.7%). Port names are then crossed 17 times (was 5).
  - The full model as first written (s4 side-port order, no 1 px edge tolerance): 755 (+7%).
  - With the exit lane tried further out first: 738 (+5%).
  - With the edge tolerance too, the final model: 729 (+3.4%).
  - Mirrored glyphs on vertical port tails (this would need the writer to honour them): 732, worse.
  - The whole s4 port reservation kept: oracle 720. But rules crossings rise +4% (155 → 161, fails), and oracle port
    names are newly crossed (5 → 6).
- **Not tuned further:** the remaining cost is the price of not crossing text, and it sits in one pair whose cause is
  spec C6's.
- **dev_confirm90** (`runs/gate/s5x_confirm_textclear` vs `runs/gate/s4_confirm`): the gate **passes** with text_clear
  on. Oracle bends rise +1% and complex +0%; rules crossings fall −5% and complex −6%.

  | arm | DF-X Δ [95% CI] | bends | crossings | area | rung changes |
  |---|---|---|---|---|---|
  | rules | +0.000 [−0.001, +0.002] | −0% | −5% | −19% | ag-1103 0 → 1, ag-787 1 → 0 |
  | prior | +0.001 [−0.000, +0.003] | −0% | +1% | −19% | none |
  | oracle | +0.001 [+0.000, +0.001] | +1% | −1% | −27% | none |
  | oracle_pin | +0.000 [+0.000, +0.000] | +1% | +0% | −34% | four 1 → 0 |

  - Worst pair: rules ar-5230 −0.042.
  - Wires through device texts: 25 / 34 / 10 / 7 → 0.
  - Wires through label texts: 35 / 33 / 24 / 18 → 1 / 1 / 1 / 0. The remaining one is ag-1080's net label OUTN: net
    labels keep their round-2 box, which is narrower than xschem's text.
  - Two regressions that text_clear would have to fix before it can be the default:
    - one floating signal port in prior: ag-1133 I+, joined by name;
    - one requested side unmet by route: prior i2n-2188 I+.
  - So the probe failure (3 bends over the limit, mostly i2n-1732) does not generalise as a bend cost.

### Confirmation on dev_confirm90 (`runs/gate/s5_confirm` vs `runs/gate/s4_confirm`, default configuration): PASS

| arm | group | exact | DF-X_all | Δ [95% CI] | W/T/L | bends | crossings | area/dev |
|---|---|---|---|---|---|---|---|---|
| rules | overall | 90/90 | 0.497 → 0.498 | +0.001 [−0.000, +0.002] | 4/85/1 | 38.0 → 38.0 | 4.5 → 4.5 | 7.4 → 6.1 (−17%) |
| | complex | 30/30 | 0.415 → 0.415 | +0.001 | 1/29/0 | 71.7 → 71.7 | 10.1 → 10.1 | 8.1 → 7.2 (−12%) |
| prior | overall | 90/90 | 0.552 → 0.552 | +0.000 [−0.001, +0.002] | 4/83/3 | 37.0 → 37.0 | 4.7 → 4.7 | 8.3 → 6.7 (−18%) |
| | complex | 30/30 | 0.474 → 0.472 | −0.002 [−0.005, +0.000] | 0/27/3 | 68.7 → 68.7 | 9.9 → 9.9 | 9.0 → 7.9 (−13%) |
| oracle | overall | 90/90 | 0.852 → 0.852 | +0.000 [+0.000, +0.000] | 1/89/0 | 25.4 → 25.4 | 2.8 → 2.8 | 13.0 → 9.4 (−27%) |
| | complex | 30/30 | 0.850 → 0.850 | +0.000 | 1/29/0 | 44.2 → 44.2 | 5.3 → 5.3 | 16.2 → 12.1 (−25%) |
| oracle_pin | overall | 90/90 | 0.939 → 0.939 | −0.000 [−0.001, +0.000] | 1/88/1 | 21.6 → 21.6 | 2.1 → 2.1 | 17.1 → 11.3 (−34%) |
| | complex | 30/30 | 0.938 → 0.938 | +0.000 | 1/29/0 | 37.9 → 37.9 | 4.2 → 4.2 | 22.5 → 15.5 (−31%) |

- **Ladder:** all 360 exact. No rung change.
- **Compaction:** kept as routed in 3 / 1 / 1 / 1 of 90 drawings. Median area ratio 0.86 / 0.84 / 0.75 / 0.67; the
  smallest is 0.40.
- **Types and pairs:** no type loses more than 0.005 (rules filter, n 5). Worst pairs: prior ag-1694 −0.031, rules
  ag-787 −0.024 (both port_side).
- **Wires through text, port glyphs and tails:** unchanged in every arm.

**Visual review** (base | new | official, xschem renderer; PNGs not kept):
- **oracle_pin ag-2455:** the same arrangement, narrower and shorter.
- **oracle_pin i2n-1733:** narrower; the Vc port moved in with its column.
  - The Dn_PD / Dn_FD port names still sit over the ground-marker names below MN1 / MN2. That is a text-on-text
    overlap the default reservation does not see; text_clear removes it.
- **prior ag-2580:** compacted; one port reads as the other side.
- No drawing is broken.

**Decision: accepted with the default configuration**:
- `compact` absent means `"lines"`: on.
- `text_clear` absent means false: off.

Why:
- The probe gate passes in every arm:
  - area −14% / −16% / −24% / −27% (rules / prior / oracle / oracle_pin; every tier falls);
  - bends and crossings unchanged by construction;
  - DF-X within ±0.002 (row / column terms unchanged);
  - no new wire through text, all exact;
  - xschem gate 60 / 60 with close_dots unchanged.
- dev_confirm90 confirms it: area −17% / −18% / −27% / −34%, everything else flat.
- The C8 text reservation is implemented, tested and verified on the xschem side: with `text_clear` no wire runs
  through any text in the saved .sch of the 30 pairs (rules / oracle_pin), all deliverable. It is **off by default**,
  because the probe gate fails one check with it on: oracle bends +3.4% (limit +3%).
  - dev_confirm90 passes with it on.
  - Before it can be the default, it also needs: net-label text (ag-1080 OUTN), and the floating glyph prior ag-1133
    I+.
  - Turning it on is a decision for a later step: after C6, which removes i2n-1732's wired Vbat bulks.
- The next baseline is `runs/gate/s5_probe` (and `runs/gate/s5_confirm`).
- Kept as evidence:
  - `runs/gate/s5x_probe_textclear` and `runs/gate/s5x_confirm_textclear` (text_clear on);
  - `runs/xs_s5`, `runs/xs_s5x_textclear` (xschem gates).

### Proposed house-rule text (step 5)

Not applied (`knowledge/*` changes once, in a later batch):
- "The engine removes empty grid rows and columns after routing (`compact`, default `"lines"`). It keeps one empty line
  between any two things and never changes how the rows and columns read. Use `compact: "off"` only to see the drawing
  as routed."
- "Names, values and port names are printed where the house symbols put them. A transistor's name sits at its top, on
  the side away from the gate, which is where a 4-terminal device's bulk wire leaves; a resistor's or capacitor's value
  sits under its name.
  - `text_clear: true` makes the engine route around every printed text, so no wire crosses a name, a value or a port
    name. It is off by default because it can add bends where a wire would have to pass a name (a wired bulk next to
    the name).
  - Ask for it when the drawing must not have a wire through text."

## Step s6: C5 stage 2, constraint compaction (accepted; `compact: "full"` is the new default)

**What changed** (commits `87b516a0` and `1a6b072f`; code tree `d888a7def34e9cbf`):

- **`src/n2s/compact.py`, `compact_full` (mode `"full"`)**: 1-D constraint compaction along x, then y, then both
  again, each pass solved by CP-SAT. The objective is minimum wire length along the axis plus 4 × the drawing's extent
  (grid steps); at that optimum, a second solve picks the least total movement, so nothing drifts on a tie.
  - **Rigid groups** move by whole grid steps:
    - an instance with its texts and pins;
    - a wire segment across the axis, with every vertex on it;
    - coincident vertices;
    - the devices of one slot line (placement `col` for x, `row` for y);
    - any two things that overlap in 2-D.
  - **Constraints.** The drawing as it is (every shift 0) always satisfies them.
    - Two things of different groups that face each other along the axis keep their order, with a gap of at least
      min(drawn, 1 grid step).
      - Boxes (symbols, device texts, marker / port / label glyphs and texts as xschem draws them, s5's model) are
        padded by 2 px on the other axis.
      - The constraints are generated between visible neighbours only; a pair with a third thing between them that
        faces both is implied.
      - So every pin stays on its wire, every crossing stays a crossing, and no text comes closer to a wire than it
        was.
    - A wire run along the axis keeps its direction and a length of at least min(drawn, 3 grid) between two bends
      that turn opposite ways (a Z, which would read as a jog), 2 grid for a U, else 1 grid.
    - Junctions of one net less than 20 px apart on the other axis stay at least min(drawn, 20 px) apart.
    - Side-by-side devices, and every device pair of two consecutive slot lines, keep their centres at least
      min(drawn, spacing) apart. The spacing starts at 80 px.
    - A port whose glyph and text lie beyond every device on one side stays beyond every device.
    - **Label sides (added in `1a6b072f`).** Every port, ground / supply marker and lone net label that reads as a
      side of the drawing keeps reading as that side. The reading is DF-X's port_side reading: the point against the
      extent of the device centres, normalised. In a pass the other coordinate is fixed, so the reading becomes linear
      bounds; the extreme devices stay extreme. Labels that read as inside are free, since a side added to a net can
      only gain the term.
  - The model is an LP over difference constraints plus the side bounds. One CP-SAT worker on a deterministic time
    budget. On the 120 cached probe drawings, at spacing 80 and 120, all 960 passes (both solves) were optimal; one
    `compact_full` call takes 0.26 s on average and 1.14 s at most. The probe gate run takes 158 s for 120 drawings
    (s5: 132 s).
- **`src/n2s/engine7.py`, `_compact_full`.** Stage 2 runs on stage 1's result (s5's line removal, unchanged; the
  routed drawing when stage 1 kept nothing). It tries the device spacing 80, then 100, then 120 px, and keeps the first
  drawing that passes all of these against the routed drawing:
  - the ladder's own exactness check;
  - the same rows and columns read back (`_readback`);
  - the same label sides (`compact.sides_kept`) as the stage-1 drawing;
  - no port tail above the cap.

  Otherwise the stage-1 drawing is kept. Recorded in `info["compact"]`: `stage` (`"full"` / `"lines"` / none) and
  `full` = {applied, spacing, tries, area_before, area_after, why}.
- **Why the spacing is raised.** The read-back tolerance is 0.35 of the drawing's device pitch. A slot column whose
  parts sit a gate width (40 px) apart, one with its gate left and one with it right, reads as one column only at a
  pitch above about 115 px. In the engine, 80 px fails the read-back in 9 / 12 / 11 / 6 of the 30 probe drawings
  (rules / prior / oracle / oracle_pin). In each of the 9 drawings I diagnosed (`rbdiag`, scratch) the cause is that
  case. The engine then compacts less instead of drawing something that reads otherwise.
- **Plan exposure**:
  - `compact` now takes `"full" | "lines" | "off"`, with `"full"` as the default (`compact.MODES` / `DEFAULT` /
    `SCHEMA`, hence `tools.MODEL_PLAN_SCHEMA`);
  - the draw_plan description (895 characters) and the ops catalogue;
  - the ops op `compact {mode}` accepts `full`;
  - the adherence readback: `full` is honoured only when the constraint-compacted drawing was kept, and otherwise
    reports the spacing tries and why;
  - `draft.sanitize_plan` (via MODES);
  - `SKILL.md` regenerated;
  - `plan_from_drawing` emits nothing, because a drawing does not carry the key;
  - `knowledge/*` is untouched. The prompt-visible text changed (schema enum, description, ops catalogue), so model
    requests that carry it get new replay-cache keys.
  - Hierarchical cells (`realize_plan(cell, {})`) use the default, so they are compacted fully too.
- **Tests** (round7 suite: 548 passed, 1 xfailed):
  - New: `tests/round7/test_readability_s6.py`, 19 tests:
    - the mode everywhere (schema, sanitize, plan_problems, SKILL.md);
    - per fixture (MIXED, OTA, pinned OTA, OTA with text_clear): exact, smaller than stage 1, the same read-back,
      bends and crossings;
    - the geometric promises: slot lines moved as one, device order, side-by-side spacing, wire directions and
      minimum runs, on-grid points, junction distances, ports beyond the extent;
    - drawcheck findings and wires through text not above stage 1's;
    - determinism; pins stay on wire ends;
    - a failing stage 2 keeps the stage-1 drawing;
    - the spacing raised until the drawing reads the same;
    - the op and the adherence readback;
    - Session through xschem;
    - dev pairs ag-2455 (oracle_pin) and i2n-1347 (oracle): stage 2 kept, smaller than stage 1, the same read-back,
      no tail above the cap; ag-1525 (oracle) and the fixtures: label sides kept, port_side unchanged.
  - Updated: the s5 tests that exercised stage 1 through the default now ask for `"lines"`; `"full"` is no longer
    the invalid example (now `"tight"`).

### Gate on dev_probe30 (`runs/gate/s6_probe` vs `runs/gate/s5_probe`, no bend targets, `--area-rule fall`): PASS

| arm | group | exact | DF-X_all | Δ [95% CI] | W/T/L | bends | crossings | area/dev |
|---|---|---|---|---|---|---|---|---|
| rules | overall | 30/30 | 0.533 → 0.533 | +0.000 [+0.000, +0.000] | 0/30/0 | 38.1 → 38.1 (0%) | 5.2 → 5.2 (0%) | 6.2 → 5.0 (−20%) |
| | complex | 10/10 | 0.377 → 0.377 | +0.000 | 0/10/0 | 72.8 → 72.8 | 10.6 → 10.6 | 7.5 → 6.1 (−20%) |
| prior | overall | 30/30 | 0.598 → 0.598 | +0.000 [+0.000, +0.000] | 0/30/0 | 38.3 → 38.3 | 5.4 → 5.4 | 6.9 → 5.6 (−20%) |
| | complex | 10/10 | 0.472 → 0.472 | +0.000 | 0/10/0 | 70.3 → 70.3 | 11.2 → 11.2 | 8.7 → 7.1 (−18%) |
| oracle | overall | 30/30 | 0.841 → 0.841 | +0.000 [+0.000, +0.000] | 0/30/0 | 23.5 → 23.5 | 2.4 → 2.4 | 9.6 → 7.3 (−24%) |
| | complex | 10/10 | 0.848 → 0.848 | +0.000 | 0/10/0 | 40.5 → 40.5 | 3.8 → 3.8 | **13.1 → 9.8** (−25%) |
| oracle_pin | overall | 30/30 | 0.941 → 0.941 | +0.000 [+0.000, +0.000] | 0/30/0 | 22.9 → 22.9 | 2.3 → 2.3 | 11.9 → 7.8 (−34%) |
| | complex | 10/10 | 0.953 → 0.953 | +0.000 | 0/10/0 | 40.3 → 40.3 | 3.8 → 3.8 | 17.5 → 10.4 (−41%) |

- **Area by tier.** Area falls in every tier of every arm:
  - simple −22% / −24% / −27% / −27% (rules / prior / oracle / oracle_pin);
  - medium −18% / −20% / −21% / −29%;
  - complex as in the table.
- **Area target.** The spec's target for complex oracle (at most 10 s² per device) is met: 9.8. The official
  drawings measure 7.3; s5 had 13.1.
- **Wire per device** falls by 14% / 14% / 16% / 21%. Official drawings measure 3.78 overall; the arms now measure
  3.52 / 3.82 / 3.34 / 3.39.
- **DF-X is unchanged pair by pair** in all 120 drawings (0 wins, 0 losses), and so is every term:
  - row / column ARI and both taus are kept by the read-back check;
  - port_side is kept by the side bounds and the side check;
  - label_f1 and orient_inv do not depend on geometry density.
  - No type moves; no pair is below −0.05.
- **Ladder and labels:** all 120 exact, no rung change; label rollbacks 5 / 5 / 7 / 12 nets and ports joined by name
  0 in every arm, all unchanged.
- **Bends and crossings** are unchanged by construction.
- **Stage 2 was kept in 120 / 120 drawings.** Device spacing (rules / prior / oracle / oracle_pin):
  - 80 px in 21 / 18 / 19 / 24 drawings;
  - 100 px in 1 / 3 / 1 / 2;
  - 120 px in 8 / 9 / 10 / 4.

  Every rejected spacing was rejected by the read-back check, never by exactness, label sides or port tails. Median
  stage-2 area ratio on top of stage 1: 0.81 / 0.80 / 0.76 / 0.69; the smallest is 0.28 (oracle_pin ag-2334, 40.6 →
  10.9).
- **Ports** (`engine_gate.py ports`):
  - no floating signal glyph, no tail above the cap;
  - port-tail bends are unchanged (109 / 89 / 106 / 118);
  - the longest tail is 1.40 / 0.67 / 2.67 / 2.42 pitches (s5: 1.33 / 0.73 / 3.00 / 2.88).
- **Wires through text** (drawings written with the Session's writer, `text_overlap.py --gate`): unchanged in every
  arm. Device texts hit: 4 / 7 / 6 / 6. Label texts hit: 9 / 7 / 5 / 5.
- **Determinism:**
  - the committed run equals the scratch run of the same code (120 / 120 records and drawings);
  - the drawing shas of a separate realisation (`cinfo`, scratch) equal the gate's (120 / 120).

**xschem gate** (`Session` through `run7.py --root runs/xs_s6` at `1a6b072f`: save, reopen, netlist twice, name-bound
compare and isomorphism, stable sha), the 30 probe pairs:
- The base is s5's drawings:
  - rules and oracle_pin: `runs/xs_s5`;
  - prior and oracle: `runs/xs_s5b`, the same code with `compact: "lines"` injected into every plan (scratch wrapper
    around run7). The stage-1 path is unchanged, so these are s5's drawings.

| arm | deliverable | stable | close_dots | jog | warnings | errors | device / label texts hit (saved .sch) |
|---|---|---|---|---|---|---|---|
| rules | 30 / 30 | 30 | 13 → 11 | 62 → 59 | 75 → 70 | 0 | 4 → 4 / 9 → 9 |
| prior | 30 / 30 | 30 | 19 → 18 | 45 → 45 | 64 → 63 | 0 | 7 → 7 / 7 → 7 |
| oracle | 30 / 30 | 30 | 18 → 16 | 26 → 25 | 44 → 41 | 0 | 6 → 6 / 5 → 5 |
| oracle_pin | 30 / 30 | 30 | 17 → 16 | 22 → 21 | 39 → 37 | 0 | 6 → 6 / 5 → 5 |

- close_dots falls in every arm; the gate allows +10%.
- Every staged drawing read back from its saved file has the gate harness's DF-X (120 / 120).
- **Hierarchical pairs.** The 5 hierarchical probe pairs are included above. The 21 hierarchical dev_confirm90 pairs
  (`runs/xs_s6h` vs `runs/xs_s5h`, rules and oracle_pin; 15 of them draw cells) are deliverable and stable 21 / 21 in
  both arms. close_dots 5 → 5 and 9 → 8; jog 28 → 28 and 17 → 17.

### Confirmation on dev_confirm90 (`runs/gate/s6_confirm` vs `runs/gate/s5_confirm`): PASS

| arm | group | exact | DF-X_all | Δ [95% CI] | W/T/L | bends | crossings | area/dev |
|---|---|---|---|---|---|---|---|---|
| rules | overall | 90/90 | 0.498 → 0.498 | +0.000 [+0.000, +0.000] | 0/90/0 | 38.0 → 38.0 | 4.5 → 4.5 | 6.1 → 4.9 (−21%) |
| | complex | 30/30 | 0.415 → 0.415 | +0.000 | 0/30/0 | 71.7 → 71.7 | 10.1 → 10.1 | 7.2 → 5.6 (−22%) |
| prior | overall | 90/90 | 0.552 → 0.552 | +0.000 [+0.000, +0.000] | 0/90/0 | 37.0 → 37.0 | 4.7 → 4.7 | 6.7 → 5.3 (−21%) |
| | complex | 30/30 | 0.472 → 0.472 | +0.000 | 0/30/0 | 68.7 → 68.7 | 9.9 → 9.9 | 7.9 → 6.3 (−20%) |
| oracle | overall | 90/90 | 0.852 → 0.852 | +0.000 [+0.000, +0.000] | 1/89/0 | 25.4 → 25.4 | 2.8 → 2.8 | 9.4 → 7.0 (−25%) |
| | complex | 30/30 | 0.850 → 0.851 | +0.000 [+0.000, +0.001] | 1/29/0 | 44.2 → 44.2 | 5.3 → 5.3 | 12.1 → 8.7 (−28%) |
| oracle_pin | overall | 90/90 | 0.939 → 0.939 | +0.000 [+0.000, +0.000] | 0/90/0 | 21.6 → 21.6 | 2.1 → 2.1 | 11.3 → 7.9 (−31%) |
| | complex | 30/30 | 0.938 → 0.938 | +0.000 | 0/30/0 | 37.9 → 37.9 | 4.2 → 4.2 | 15.5 → 10.5 (−32%) |

- Area falls in every tier of every arm (simple −22% / −25% / −26% / −28%, medium −18% / −21% / −21% / −30%).
- All 360 exact, no rung change; label rollbacks (11 / 12 / 19 / 22) and ports joined by name (0 / 2 / 0 / 1)
  unchanged.
- **Stage 2 kept in 89 / 89 / 89 / 87 of 90 drawings.**
  - Spacing 80 / 100 / 120 px (rules / prior / oracle / oracle_pin): 67 / 64 / 65 / 74; 2 / 4 / 1 / 4;
    20 / 21 / 23 / 9.
  - The 6 drawings that keep the stage-1 drawing:
    - rules ar-5230: labels read on other sides at every spacing. The side check caught what the side bounds did not
      model (see open items);
    - prior ag-1054, oracle_pin ag-1154 / ag-2560 / ag-1103: port tails above the cap at the compacted pitch.
      Stage 1 hit the same cap on its two-axis try in 3 of them;
    - oracle ag-1444: read-back at 80 and 100 px, a port tail at 120 px.
  - Rejected tries: read-back 41 / 46 / 45 / 21; port tails 1 / 3 / 5 / 10; label sides 3 / 0 / 0 / 0.
  - Median stage-2 area ratio 0.80 / 0.80 / 0.76 / 0.70.
  - The drawing shas of a separate realisation equal the gate's (360 / 360).
- DF-X changes in one drawing only, a win: oracle ag-1054 +0.010 (comparator mean +0.001). Its port_side goes 0.67 →
  0.75: the PHI1 port read as inside and now reads L, a side the official drawing has for PHI1. Labels inside are
  free, so a net can gain a side but never lose one. No type loses; no pair is below −0.05.

### Attribution

- **Label sides (`1a6b072f`).** Measured on `runs/gate/s6x_probe_nosides` and `s6x_confirm_nosides`, the first commit
  `87b516a0`: the same compaction without the side bounds and the side check. That variant passes the gate too:
  - probe area −21% / −21% / −25% / −37%, complex oracle 9.7, oracle_pin 9.9;
  - xschem (`runs/xs_s6x_nosides`) 30 / 30 per arm, close_dots 11 / 18 / 16 / 16.

  But it moved DF-X through port_side:
  - probe: rules −0.001 (ag-2533 −0.021), oracle_pin ag-1211 −0.014; port_side −0.006 / 0 / 0 / −0.004.
  - dev_confirm90: prior −0.002 [−0.003, +0.000] with 0 wins / 3 losses. The losses are ar-707 −0.056, ag-711
    −0.042 and ar-384 −0.042; oracle ag-1525 −0.036. port_side −0.004 / −0.011 / −0.002 / −0.001; the worst type is
    prior "other", −0.014 (n 4).
  - The two I traced (ar-707, ag-1525) are ports at a corner of the drawing whose reading flipped to the other axis's
    side: the extent shrank more along one axis than the port's offset from it.
    - prior ar-707 (rendered with base and official): the drawing looks the same, but Vin's port, 30 px above and
      left of D1, reads T instead of L once the rows come 20 px closer.
    - ag-1525: Vout reads T instead of R.
  - The side bounds remove all of it, at a cost in area: complex oracle 9.7 → 9.8, oracle_pin 9.9 → 10.4; overall
    1-3 points (−20% / −20% / −24% / −34% instead of −21% / −21% / −25% / −37%).
  - Constraining only labels that read as a side, and leaving labels inside free, costs the same as constraining
    every label (scratch run: oracle_pin complex 10.4 against 10.5). The cost is in the corner ports.
- **Spacing ladder and starting point** (scratch experiments on the cached routed drawings of the probe):
  - Stage 2 from the routed drawing at 80 px, without the read-back check: complex oracle 8.2. But 13 / 30 oracle
    drawings then read as other columns (9 / 12 / 13 / 7 per arm). In each of the 9 I diagnosed, parts of one slot
    column whose centres sit a gate width apart split once the pitch falls below about 115 px.
  - With the ladder 80 / 100 / 120 from the routed drawing: complex oracle 10.6. At 120 px, i2n-1347 became larger
    than stage 1's drawing (18.4 against 13.3), because stage 1 had brought its rows closer than 120 px.
  - Starting from stage 1's drawing fixes that: gaps already closer than the spacing are kept (min(drawn, spacing)),
    so stage 1's drawing is always a feasible point. This is the engine's order.
- **Against the spec's counterfactual.** The spec's greedy cgb compaction (left / up pushes) reached ×0.51 of the
  routed oracle area, with a worst pair at −0.060. Step s6 reaches ×0.58 of the s4 routed area (oracle 12.6 → 7.3;
  complex 16.4 → 9.8; oracle_pin ×0.48), with DF-X unchanged pair by pair.

### Visual review (base | new | official, xschem renderer; PNGs not kept)

- **oracle_pin ag-2455:** the same arrangement, narrower and shorter. Every column is still aligned, no symbol or
  label overlaps, and the dots are apart. The VB3 port glyph over M39's VSS marker name predates s6; it is in s5's
  drawing too, and text_clear removes it.
- **oracle_pin ag-1211** (−0.014 in the variant without side bounds): compacted and readable; port_side is restored
  by the side bounds.
- **oracle i2n-1347:** the read-back forces 120 px spacing, so area only goes 13.3 → 12.9. The same rows and columns
  as s5's drawing, slightly narrower; nothing overlaps.
- **oracle ag-1324:** many label-joined groups. Slot columns are glued across rows, so the bottom row (MN5 ... MN12)
  keeps the column spacing of the rows above, and large empty areas remain (13.0 against the official 8.1). This is
  the spec's 2-D island arrangement ("isl"), a placement change outside this step.
- **prior ar-707** (variant without side bounds; see attribution): the same picture, with a corner port read on the
  other side.
- **Checklist item 8** (after compaction: no jog of 2 grid steps or less, no junction dots closer than 20 px, no
  overlapping symbols or labels), measured on the saved .sch:
  - jog findings fall or stay (59 / 45 / 25 / 21); the remaining ones predate s6;
  - close_dots fall in every arm;
  - no device-overlap or label-on-foreign-net error in any arm.

### Open items

- **Spacing raised for split-looking columns.** In 4-10 of 30 probe drawings per arm the spacing has to go to 120 px.
  The cause: a slot column holds parts whose centres sit a gate width apart, and the read-back tolerance is 0.35
  device pitch. Making such a column read as one at a smaller pitch is a placement / realize change (for example
  aligning the parts' centres, or reading columns on the pin line). Compaction cannot do it.
- **Glued slot columns across rows.** Rows with different contents keep the widest row's column spacing, so drawings
  made of many label-joined groups (ag-1324) keep empty areas. The lever is the spec's 2-D island arrangement.
- **Corner-port side bounds** cost 1-3 points of area (oracle_pin complex 10.4 against 9.9 without them). The spec's
  complex target of at most 10 is stated for the oracle (9.8); oracle_pin is at 10.4.
- **Name-joined port columns** (`ensure_ports`) are placed after compaction, outside the compacted drawing.
- **Side bounds are not complete.** dev_confirm90 rules ar-5230 failed the side check at every spacing, so the
  engine kept stage 1. The bounds skip drawings whose device extent is narrower than the pitch on an axis (fidelity
  then normalises by the pitch, which compaction changes) and ties broken by the side letter. The check is the guard.
- **Port tails measured in pitches.** Stage 2 shrinks the pitch, so a tail can exceed the cap of 3 pitches. Tails
  decided the fallback in 5 confirm drawings, which then keep stage 1.
- **text_clear** stays off; s5's open items for it are unchanged.

### Decision: accepted, default on (`compact` absent means `"full"`)

- The probe gate passes in every arm:
  - area −20% / −20% / −24% / −34% (rules / prior / oracle / oracle_pin), every tier falls; complex oracle 13.1 →
    9.8, which meets the spec's target of at most 10;
  - DF-X unchanged pair by pair (every term);
  - bends and crossings unchanged, all exact, no rung change;
  - no new wire through text;
  - xschem gate 120 / 120 deliverable and stable, close_dots −15% / −5% / −11% / −6%, jogs not up.
- dev_confirm90 confirms it: area −21% / −21% / −25% / −31%, DF-X unchanged except one oracle win, all exact, and
  the 21 hierarchical confirm pairs deliverable.
- `"lines"` (stage 1 only) and `"off"` stay available through the key.
- The next baseline is `runs/gate/s6_probe` (and `runs/gate/s6_confirm`).
- Kept as evidence:
  - `runs/gate/s6x_probe_nosides`, `runs/gate/s6x_confirm_nosides` and `runs/xs_s6x_nosides`: the variant without
    side bounds, at `87b516a0`;
  - `runs/xs_s6`, `runs/xs_s6h`: the xschem gates;
  - `runs/xs_s5b`, `runs/xs_s5h`: s5's drawings through xschem, for prior / oracle and the hierarchical confirm
    pairs.

### Proposed house-rule text (step 6)

Not applied (`knowledge/*` changes once, in a later batch):
- "After routing, the engine compacts the drawing (`compact`, default `"full"`). It first removes empty grid lines,
  then packs parts, wires and labels closer by minimum wire length.
  - Every slot row and column stays aligned and in its order, and the rows and columns read as before.
  - Every port and marker stays on its side of the drawing.
  - No wire comes closer to a text than it was.
  - Junction dots stay apart, and no short jogs are added.
- Parts drawn in one column with their gates on opposite sides keep the drawing wider: their centres sit a gate width
  apart. Keep a column's transistors facing the same way where the circuit allows it.
- Use `compact: "lines"` for the drawing with only empty lines removed, or `"off"` for the drawing as routed."

## Step s7: C6, supply-like rails (the detector fails the probe gate and stays off by default; plan key `rails` on)

**Decision in one line.** The spec's default (the supply-like detector for plans without rows / cols) fails the
dev_probe30 gate on one check: the rules arm's area per device rises 4.3% in the complex tier (limit 3%). It is kept
behind `railpolicy.DEFAULT_DETECT = False` and the plan value `rails: "auto"`. Everything else of the step is on by
default and passes the gate: the plan key `rails`, `plan_from_drawing` reading it from the official markers, the
label policy's supply-like test (the detector replaces step s3's name list), and the rail drawing.

**What changed** (commits `40db2e43`, the detector as the default, gated FAIL, code tree `4e26c42e2378abb2`; and
`0e86745e`, detector off by default, code tree `fd58c2b5313e2f4f`):

- **`src/n2s/railpolicy.py` (new): the detector.** A declared port is supply-like when all of these hold. The spec's
  six conditions come first; the refinements (marked +) keep out the false positives the spec lists.
  1. it is a declared port and not a rail by its name;
  2. it is never on a control pin (transistor gate or base; switch or controlled-source control pin);
  3. every transistor terminal on it (MOS bulks aside) is an upper terminal (PMOS / PJFET source, NMOS / NJFET
     drain, NPN collector, PNP emitter), and there is at least one;
  4. no passive (R, C, L) ties it to a rail named as such, or (+) to another declared port. This drops an output
     pulled up to the deck's unnamed supply: IO_PIN (i2n-1232) to `+3.3`, PWROK (i2n-936) to `+3V_DUAL`;
  5. it does not have an 'out'-class name;
  6. the deck has no supply named as such on a pin other than a MOS bulk;
  7. (+) it has at least 2 pins, MOS bulks not counted. A one-pin net has no wire to save, so it stays a port;
  8. (+) it has supply evidence: a p-type upper terminal, the bulk of a MOS not tied to its own channel, two or
     more transistor upper terminals, three or more pins, or a source's + terminal. Without it, the net is one NMOS
     drain or NPN collector plus one other pin, which is where an output sits. This drops X / Y of ar-3019.

  **On the whole dev split** (decks only, plus the dev references for the check), the detector fires on 64 nets in
  62 pairs:
  - 24 carry official power markers;
  - 33 are the AnalogGenie LDO VIN family, drawn officially as a port plus a top rail line;
  - the rest include real supplies drawn as ports (ag-1210 VIN, i2n-925 INPUT, `vps`, `_5V`) and about 6 false
    positives (amsnet-20 D, ar-3036 M3_S / M4_S, i2n-669 Vi, r6_ag_599 IB1 / IB2).

  Without refinements 7 and 8 it fired on 107 nets; refinement 8 loses one true supply (i2n-1859 VIN, one NMOS drain
  and a diode cathode). Only supplies are detected. A plan names grounds itself.
- **Plan key `rails`** (`railpolicy.params`):
  - `{supply: [net], ground: [net]}`: these nets are rails besides those named as such; the detector is off;
  - `"auto"`: the detector's supplies;
  - absent: none (`DEFAULT_DETECT = False`). With the flag on, the absent key means the detector for a plan without
    rows / cols / pin and none otherwise, which is the spec's default, measured as `s7a` below.
- **`engine7.realize_plan`** draws the plan inside `netlist.rail_context` (new `netlist.rail_roles`, merged with an
  outer context): placement, the structures (recognised again under the rails), realize and the exactness ladder all
  run inside it. Metrics stay outside. Recorded in `info["rails"]` = {mode, supply, ground, detector verdict per
  declared port}.
- **`place`** (`rail_place_costs`): when the plan has rows, a rail of the context only (not named as such) gets no
  W_RAIL / W_GND cost, so the plan's own rows place its devices. Rails named as such keep their costs. On an island
  the whole plan's rows decide.
- **`realize`**:
  - `rail_label_nets`: a rail of the context beside a rail of the same role named as such (VIN beside a VDD that only
    reaches bulks: the AnalogGenie decks) is drawn with rail-name labels at its pins, not markers.
    - Reason: the extract check binds a 3-terminal MOS bulk to THE supply marker net. A second supply marker net
      turned every 3-terminal PMOS into a 4-terminal one with a VDD marker per bulk.
    - Measured with markers instead (rules, ag-2455): 18 VDD markers added, area 5.0 → 8.0, DF-X 0.459 (labels:
      0.464, bends 35 vs 53).
    - `choose_symbol`'s implied-bulk test is now "the bulk is THE marker net" (identical for every deck without such
      rails).
  - Those labels are placed after the signal label nets, so they never take a signal label's place.
  - A declared port's glyph takes the place of the label of its outermost pin toward the left (as for a labelled
    port net), so its pin is not joined by name in the corner column.
  - Pins whose label does not fit are wired together and named after routing.
- **`labelpolicy.supply_like`** is now the detector; step s3's name list (VBAT*, V+ / V-, VIN* powering a transistor)
  is gone.
  - The only drawing this changes at the default is ag-2533 (rules and prior). Its deck has VDD on channel pins, so
    VIN is no supply there and the policy labels it.
  - The s3 fixture POL was adapted: VBAT now feeds PMOS sources, I1 hangs from VIN. V+ (resistors to the outputs)
    is labelled now.
- **`portcheck`**: a net drawn with ground / supply markers counts as a rail. Its name-joined port glyph is a rail
  port, as VDD's is.
- **`draft.plan_from_drawing`** emits `rails` from the drawing's power / ground markers on nets that are not rails by
  name (a net with both kinds is a ground, as fidelity reads it), and only when there is one.
  - Probe: i2n-1347 VIN and i2n-1732 Vbat.
  - dev_confirm90 adds ar-328 VB, ar-5191 +5V and i2n-687 Vbat.
- **Plan exposure**:
  - `tools.MODEL_PLAN_KEYS` / `MODEL_PLAN_SCHEMA["rails"]` (= `railpolicy.SCHEMA`, object or "auto");
  - the draw_plan description (878 characters);
  - `plan_problems`: unknown nets, a net in both roles or twice, a net named as a rail of the other role, a string
    other than "auto";
  - `draft.sanitize_plan` drops these and reports them; a same-role named rail is dropped as a no-op;
  - ops:
    - plan op `rail {net, role: supply | ground | none}`, which writes the detector's list into the plan first on
      a plan with "auto";
    - plan op `rails {mode: auto | none}`;
    - `label_net` / `wire_net` / `port_side` on a plan rail are refused;
    - decisions `rail:<net>` and `rails`;
    - readback: markers of the role on the net or rail-name labels at its pins; "auto" from the record
      `Version.metrics["rails"]`, which `Session.from_plan` now stores;
  - `SKILL.md` regenerated; `engine_gate.py` records `rails` {mode, supply, ground}.
  - `knowledge/*` is untouched; the label_policy schema text changed (supply-like ports). The prompt-visible text
    changed (schema, description, ops catalogue), so model requests that carry it get new replay-cache keys.
- **Tests** (round7 suite: 565 passed, 1 xfailed):
  - new: `tests/round7/test_readability_s7.py`, 17 tests:
    - the LDO fixture is positive; the IO_PIN, PWROK and X / Y fixtures are negative, each condition one by one;
    - params modes (DEFAULT_DETECT on and off), clean;
    - the engine draws "auto" with markers and implied bulks, and the default equals `{rails: {}}` byte for byte;
    - the bulk-only-VDD LDO gets labels and keeps 3-terminal PMOS;
    - plans with rows are unchanged without the key, with the key and pinned;
    - a ground rail;
    - plan_from_drawing, schema, plan_problems, sanitize;
    - rail and rails ops with their readback;
    - the label policy's test is the detector;
    - dev pairs: i2n-1732 Vbat and i2n-1347 VIN positive, i2n-1232 IO_PIN / i2n-936 PWROK / ar-3019 X, Y negative;
  - updated: the s3 label-policy tests (detector semantics), `test_registry_covers_the_spec` (+ rail, rails).

### Gate on dev_probe30, the spec's default (`runs/gate/s7a_probe_40db` vs `runs/gate/s6_probe`, `--targets rules,prior --area-rule noise`): FAIL on rules area

| arm | group | exact | DF-X_all | Δ [95% CI] | W/T/L | bends | crossings | area/dev |
|---|---|---|---|---|---|---|---|---|
| rules | overall | 30/30 | 0.533 → 0.544 | +0.011 [+0.002, +0.026] | 6/23/1 | 38.1 → 33.8 (−11%) | 5.2 → 3.7 (−28%) | 4.98 → 5.11 (+2.8%) |
| | medium | 10/10 | 0.574 → 0.579 | +0.005 [+0.000, +0.015] | 1/9/0 | 30.6 → 29.3 | 4.1 → 3.5 | 5.24 → 5.39 (+3.0%) |
| | complex | 10/10 | 0.377 → 0.405 | +0.028 [+0.003, +0.066] | 5/4/1 | 72.8 → 61.3 (−16%) | 10.6 → 6.9 (−35%) | **6.06 → 6.32 (+4.3%) ✗** |
| prior | overall | 30/30 | 0.598 → 0.602 | +0.004 [−0.003, +0.012] | 5/23/2 | 38.3 → 36.9 (−4%) | 5.4 → 4.8 (−10%) | 5.6 → 5.6 (+0.4%) |
| | complex | 10/10 | 0.472 → 0.483 | +0.011 [−0.010, +0.033] | 4/4/2 | 70.3 → 66.9 (−5%) | 11.2 → 9.9 (−12%) | 7.1 → 7.2 (+1.1%) |
| oracle | overall | 30/30 | 0.841 → 0.841 | −0.000 [−0.004, +0.004] | 1/28/1 | 23.5 → 23.1 (−2%) | 2.4 → 2.2 (−6%) | 7.3 → 7.2 (−1.6%) |
| | complex | 10/10 | 0.848 → 0.852 | +0.004 [+0.000, +0.012] | 1/9/0 | 40.5 → 40.1 (−1%) | 3.8 → 3.8 | 9.8 → 9.5 (−3.4%) |
| oracle_pin | overall | 30/30 | 0.941 → 0.941 | +0.000 [−0.004, +0.004] | 1/28/1 | 22.9 → 22.5 (−2%) | 2.3 → 2.2 (−6%) | 7.8 → 7.7 (−0.9%) |
| | complex | 10/10 | 0.953 → 0.957 | +0.004 [+0.000, +0.013] | 1/9/0 | 40.3 → 39.9 (−1%) | 3.8 → 3.8 | 10.4 → 10.2 (−1.8%) |

- **Exactness and labels:** all exact, no rung change. Label rollbacks 5 → 6 (rules and prior); no port joined by
  name.
- **Types:** none loses more than 0.02. Power gains +0.023 / +0.009 (rules / prior), reference_bias +0.013 / +0.004.
- **Terms (rules / prior):**
  - label_f1 −0.016 / −0.010: the per-pin markers or labels make the supply a label net, while the officials draw
    one wired piece;
  - port_side +0.030 / +0.032;
  - orient_inv +0.011 / +0.007;
  - row_ari +0.018 / +0.011.
- **Below −0.05:** prior ag-2484 (−0.051); see the visual review.
- **Per pair** (DF-X, bends, crossings, area per device; rules then prior):
  - ag-2455: 0.472 → 0.464, 59 → 35, 3 → 1, **5.0 → 7.9** / 0.482 → 0.516, 70 → 63, 6 → 4, 6.8 → 6.5;
  - ag-2456: 0.337 → 0.346, 52 → 42, 2 → 3, 6.7 → 5.9 / 0.397 → 0.449, 52 → 45, 7 → 7, 7.4 → 8.3;
  - ag-2460: 0.402 → 0.577, 83 → 44, 12 → 7, 6.2 → 6.8 / 0.551 → 0.555, 83 → 54, 11 → 5, 7.3 → 8.7;
  - ag-2484: 0.369 → 0.427, 93 → 87, 14 → 10, 5.8 → 6.8 / 0.457 → 0.406, 64 → 89, 8 → 19, 7.4 → 6.6;
  - i2n-1347: 0.285 → 0.315, 124 → 100, 42 → 17, 6.1 → 4.9 / 0.262 → 0.339, 150 → 138, 55 → 39, 6.7 → 6.2;
  - i2n-1732: 0.461 → 0.512, 59 → 46, 11 → 5, 4.3 → 5.9 / 0.529 → 0.546, 52 → 42, 12 → 8, 4.8 → 4.8;
  - ag-2533 (label policy only): 0.359 → 0.373, 69 → 57, 7 → 5 / 0.740 → 0.731, 36 → 32, 1 → 1.
- **Why the area rises.** The rail costs put every device the supply feeds in the top row: 14 PMOS on VIN in
  ag-2455, a 14-column row, with sparse rows between it and the NMOS row (5 × 14 slots against 4 × 13).
  - Diagnosis on ag-2455 rules (scratch `area_diag.py`): forced to spacing 80 without the read-back check, the rails
    layout still measures 7.29 against 4.97. So the area comes from the placement, not from compaction.
  - Compaction adds the rest (spacing 120 instead of 80): the rails layout puts parts a gate width apart in one slot
    column (s6's read-back case).
  - The officials are larger still: ag-2455 5.44, ag-2460 12.0, ag-2484 8.0.
- The committed run equals the scratch run of the same code: 120 / 120 records and drawings.

**Attempts within the step** (rules and prior on the 7 changed pairs, scratch, none committed):
- **Markers instead of labels for VIN beside a bulk-only VDD** (4-terminal PMOS): area higher still (ag-2455 8.0,
  ag-2460 7.9, ag-2484 7.4), bends worse (ag-2455 53, ag-2460 64), prior ag-2484 −0.057.
- **Context rails drawn as one wire tree** (placement as a rail, drawn as a net): crossings up (rules ag-2456 2 → 8,
  prior ag-2484 8 → 24).
- **Rail labels placed before or after the signal labels**: identical drawings. The VO1 rollback in prior ag-2484
  is a placement effect.
- **No rail cost for context rails** (rules / prior): complex area +1.1% / +4%; medium rules +3.3%; bends worse
  (ag-2455 rules 55 against 35).
- **Rail weight 6 or 3 for context rails** (W_RAIL 12 for named rails): mixed and noisy. prior ag-2456 area 10.1
  (W 6); rules ag-2455 DF-X 0.415 (W 3).
- No variant passes on both arms, and tuning the weight on 7 pairs would fit noise. The spec's weights are kept;
  only the default is turned off.

**Confirmation of the spec's default on dev_confirm90** (attribution only; scratch wrapper setting `DEFAULT_DETECT`
at HEAD, rules and prior):
- PASS with `--targets rules,prior --area-rule noise`:
  - rules: +0.005 [+0.001, +0.010], complex +0.012 [+0.001, +0.028]; bends −4% (complex −6%); crossings −11%
    (complex −13%); area +1% (complex +2%);
  - prior: +0.002 [−0.000, +0.004]; bends −2%; crossings −3%; area +1%.
- The only pair below −0.05 is prior ag-2484. So the probe failure is concentrated in ag-2455's area; the probe gate
  decides.

### Gate on dev_probe30, as committed (`runs/gate/s7_probe` vs `runs/gate/s6_probe`, `--targets none --area-rule noise`): PASS

With the detector off, no arm is targeted for bends: rules and prior change only through the label policy's test
(ag-2533), and the oracle arms only through the official rails. With `--targets rules,prior` the verdict is FAIL:
prior crossings are flat (5.4 → 5.4, complex 11.2 → 11.2), not falling (`compare_vs_s6_probe_targets.md`).

| arm | group | exact | DF-X_all | Δ [95% CI] | W/T/L | bends | crossings | area/dev |
|---|---|---|---|---|---|---|---|---|
| rules | overall | 30/30 | 0.533 → 0.534 | +0.000 [+0.000, +0.001] | 1/29/0 | 38.1 → 37.7 (−1%) | 5.2 → 5.1 (−1%) | 5.0 → 5.0 (0%) |
| | complex | 10/10 | 0.377 → 0.378 | +0.001 [+0.000, +0.004] | 1/9/0 | 72.8 → 71.6 (−2%) | 10.6 → 10.4 (−2%) | 6.1 → 6.1 (0%) |
| prior | overall | 30/30 | 0.598 → 0.598 | −0.000 [−0.001, +0.000] | 0/29/1 | 38.3 → 38.2 (0%) | 5.4 → 5.4 (0%) | 5.6 → 5.6 (0%) |
| | complex | 10/10 | 0.472 → 0.471 | −0.001 [−0.003, +0.000] | 0/9/1 | 70.3 → 69.9 (−1%) | 11.2 → 11.2 (0%) | 7.1 → 7.1 (0%) |
| oracle | overall | 30/30 | 0.841 → 0.841 | −0.000 [−0.004, +0.004] | 1/28/1 | 23.5 → 23.1 (−2%) | 2.4 → 2.2 (−6%) | 7.3 → 7.2 (−2%) |
| | complex | 10/10 | 0.848 → 0.852 | +0.004 [+0.000, +0.012] | 1/9/0 | 40.5 → 40.1 (−1%) | 3.8 → 3.8 (0%) | 9.8 → 9.5 (−3%) |
| oracle_pin | overall | 30/30 | 0.941 → 0.941 | +0.000 [−0.004, +0.004] | 1/28/1 | 22.9 → 22.5 (−2%) | 2.3 → 2.2 (−6%) | 7.8 → 7.7 (−1%) |
| | complex | 10/10 | 0.953 → 0.957 | +0.004 [+0.000, +0.013] | 1/9/0 | 40.3 → 39.9 (−1%) | 3.8 → 3.8 (0%) | 10.4 → 10.2 (−2%) |

- **Medium and simple tiers** are unchanged in rules and prior. Oracle / oracle_pin medium: −0.004 DF-X; bends −3% /
  −4%; crossings −13% / −14%; area 0%.
- **Exactness and labels:** all 120 exact, no rung change. Label rollbacks 5 / 5 / 7 / 12 and ports joined by name
  0, all unchanged.
- **Drawings changed:**
  - rules and prior: 1 / 30 each (ag-2533: +0.014 / −0.009);
  - oracle and oracle_pin: 2 / 30 each:
    - i2n-1347: +0.038 / +0.042, bends 55 → 51 / 40 → 36, port_side 0.67 → 1.00, area 12.9 → 9.6;
    - i2n-1732: −0.042 / −0.042, bends 45 → 38 / 49 → 41, crossings 9 → 5 / 9 → 5. label_f1 1.00 → 0.67: Vbat
      gets 2 markers where the official draws one wired piece with one marker.
- **Types:** none loses more than 0.02. reference_bias −0.010 (oracle arms, i2n-1732); power +0.003.
- **Terms (oracle arms):** label_f1 −0.011, port_side +0.011, orient_inv 0.
- No pair is below −0.05.
- **Ports** (`engine_gate.py ports`, s6 → s7):
  - no floating signal glyph in any arm, and no tail above the cap;
  - floating rail glyphs 50 → 52 in the oracle arms: the VIN / Vbat ports are now name-joined rail ports, as VDD's
    are;
  - tail bends 109 → 110 / 89 → 89 / 106 → 104 / 118 → 116.
- The committed run equals the scratch run of the same code (120 / 120).

### Confirmation on dev_confirm90, as committed (`runs/gate/s7_confirm` vs `runs/gate/s6_confirm`, `--targets none`): PASS

| arm | group | exact | DF-X_all | Δ [95% CI] | W/T/L | bends | crossings | area/dev |
|---|---|---|---|---|---|---|---|---|
| rules | overall | 90/90 | 0.498 → 0.498 | +0.000 [+0.000, +0.000] | 1/89/0 | 38.0 → 37.9 | 4.5 → 4.5 | 4.9 → 4.9 |
| prior | overall | 90/90 | 0.552 → 0.552 | −0.000 [−0.000, +0.000] | 0/89/1 | 37.0 → 37.0 | 4.7 → 4.7 | 5.3 → 5.3 |
| oracle | overall | 90/90 | 0.852 → 0.851 | −0.001 [−0.002, +0.001] | 1/86/3 | 25.4 → 25.1 (−1%) | 2.8 → 2.7 (−2%) | 7.0 → 7.0 |
| | complex | 30/30 | 0.851 → 0.852 | +0.001 [+0.000, +0.004] | 1/29/0 | 44.2 → 44.0 | 5.3 → 5.3 | 8.7 → 8.6 (−1%) |
| oracle_pin | overall | 90/90 | 0.939 → 0.938 | −0.001 [−0.002, +0.001] | 1/86/3 | 21.6 → 21.4 (−1%) | 2.1 → 2.1 (−2%) | 7.9 → 7.8 |
| | complex | 30/30 | 0.938 → 0.940 | +0.001 [+0.000, +0.004] | 1/29/0 | 37.9 → 37.8 | 4.2 → 4.2 | 10.5 → 10.5 |

- All 360 exact, no rung change; label rollbacks and ports joined by name are unchanged.
- **Oracle arms**, 5 drawings changed:
  - win: i2n-1347;
  - losses, all from label_f1 (a supply drawn as one piece with one marker in the official, per-pin markers here):
    i2n-687 −0.048, i2n-1732 −0.042, ar-328 −0.012;
  - ar-5191: 0 (bends 18 → 15).
- No type loses more than 0.02 (reference_bias −0.005, current_mirror −0.002).

**xschem gate** (`Session` through `run7.py`: save, reopen, netlist twice, name-bound compare and isomorphism, stable
sha):
- **As committed** (`runs/xs_s7`, `0e86745e`): every drawing whose rails or labels changed is deliverable, named-ok,
  isomorphic and stable, with 0 errors (12 / 12):
  - rules and prior ag-2533;
  - oracle and oracle_pin i2n-1347, i2n-1732, ar-328, ar-5191, i2n-687.
  - Warnings on the probe pairs against `runs/xs_s6`: oracle i2n-1347 1 → 0, oracle_pin i2n-1347 1 → 0, others
    equal.
- **The detector on** (`runs/xs_s7auto`, scratch wrapper adding `rails: "auto"` to rules and prior; the 6 detector
  probe pairs and ag-2526): 14 / 14 deliverable, named-ok, isomorphic, stable, 0 errors.
  - This covers the label-drawn VIN beside a bulk-only VDD with 3-terminal PMOS, the VIN port glyph at a label stub,
    and the Vbat / VIN markers.
  - Warnings against `runs/xs_s6` (the 6 probe pairs): rules 19 → 4, prior 17 → 13. close_dots: rules 4 → 0, prior
    5 → 3.

### Visual review (base | new | official, xschem renderer; PNGs not kept)
- **rules i2n-1732 (detector on).** The base has Vbat as a port in the middle, five 4-terminal PMOS and Rbias / MN4
  hanging off long wires. With the detector, Vbat sits on top with supply markers over Rbias and MN4, and the PMOS
  are upright 3-terminal (Vbat is the one supply, so their bulks are implied). It reads like the official (Vbat
  rail on top). Area 4.3 → 5.9 comes from one more column.
- **rules ag-2455 (detector on).**
  - The 14 VIN PMOS form the top row with a VIN label each, and the parts on VSS fill the bottom row. Bends
    59 → 35.
  - The rows between are sparse, which is the area rise.
  - The official splits the circuit into two blocks, each with its PMOS on top: compact, but beyond a plan-free
    placement.
- **prior ag-2484 (detector on, −0.051).**
  - VIN takes labels at the PMOS sources, as in the base, where VIN was an island bridge.
  - The island cut changes: VB3 is no longer labelled, and VO1's labels no longer all fit, so VO1 is rolled back to
    a wire across the main island. Bends 64 → 89, crossings 8 → 19.
  - This is a placement effect of the rail costs.
- **oracle i2n-1347 / i2n-1732 (as committed).**
  - i2n-1347: the long VIN wire across the top (and the VIN port at its left end) becomes 7 supply markers over R13,
    Q10, R17, R9, D2, Q12 and Q14.
    - R13, R17 and R9 stand vertical with VIN on top, as in s6 (the spec's visual check 1).
    - The official draws one top line with one marker, so the per-pin markers cost label_f1 nothing here (VIN is a
      label net in neither: 0.00 both), and port_side rises 0.67 → 1.00.
  - i2n-1732: Vbat gets 2 markers, over Rbias and MN4.
    - The five PMOS become 3-terminal (Vbat is the deck's one supply, so their bulk is implied), as in the official.
      s6 drew them 4-terminal with a bulk wire bus to a Vbat port in the middle of the sheet.
    - Cleaner, but label_f1 1.00 → 0.67: two marker pieces where the official has one wired piece.

### Open items
- **The detector's default.** It passes dev_confirm90 (rules +0.005, complex +0.012, area +1% / +2%) but fails the
  probe's complex area check (+4.3%) through one pair. Flipping `railpolicy.DEFAULT_DETECT` restores it; it needs
  a placement that does not spread the rows when one rail feeds many devices. Candidate fixes:
  - row-count control (allow the rail row to wrap);
  - the spec's "Later" item: a supply whose pins share a row drawn as one rail segment reserved before routing.
- **label_f1 on rails.** Per-pin markers or labels make a supply a label net where the officials draw one wired
  piece with one marker (i2n-1732, i2n-687, ar-328 in the oracle arms; −0.04 each). This is the spec's "Later" item
  again (rail-line style).
- **Detector precision on the whole dev split** is about 6 false positives in 64. Refinement 8 loses i2n-1859 VIN.
  The AnalogGenie VIN family (33 nets) is drawn officially as a port plus a full-width top line, not with markers.
- **Marker-drawn context rails** keep their port glyph name-joined in the corner column, as VDD does (spec C4(c),
  rail ports at the marker, not done).

### Proposed house-rule text (step 7)

Not applied (`knowledge/*` changes once, in a later batch):
- "A supply without a supply's name is still the supply.
  - A declared port that only feeds transistors from above (PMOS sources, PNP emitters, NMOS / NPN pass devices'
    drains / collectors, MOS bulks), never a gate or base, with no output name and no resistor to another port, in
    a deck without VDD on its sources: a regulator's VIN, a battery Vbat, V+.
  - Draw it like VDD: supply markers, the parts it feeds in the top row, two-terminal parts standing under it.
  - State it in the plan: `rails: {"supply": ["VIN"]}`, or `rails: "auto"` to let the engine name such ports.
  - A ground other than GND / VSS goes under `rails.ground`.
- Where the deck also has a VDD that only reaches the bulks, the named VDD keeps the markers (the PMOS stay
  3-terminal) and the extra supply is drawn with its name label at each pin, with the port glyph at one of them.
- Do not list a net that drives a gate or base, or an output pulled up to the supply (IO_PIN, PWROK): it is a
  signal."

## Step s8: C7, the two-terminal axis policy, then C8, the router tree (neither passes; both behind plan keys, defaults off)

**Decision in one line.** Neither change passes the dev_probe30 gate after honest attempts, so neither is on by
default:
- C7 (axis policy when the plan is silent) fails on one check: rules area per device in the medium tier, +5.2%
  (limit 3%). It is kept behind `axispolicy.DEFAULT_ON = False` and the plan key `axis_policy`.
- C8 (router tree) is kept behind the plan key `route_tree` with the round-2 tree as the default. Three variants
  were tried, and each fails at least one targeted bends or crossings check (all arms are targeted).
- C9 was not attempted: the task allows it only when C7 and C8 are done.
- As committed, every drawing is byte-identical to step s7 (`runs/gate/s8_probe`), so nothing is accepted and the
  baseline stays `runs/gate/s6_probe`.

**Commits** on r7-readability:
- `09ee95a9`: C7, `n2s.axispolicy` and the plan key `axis_policy`, default off; code tree `23d711b31a8c9f7e`.
- `9faa3b4c`: C8, router tree modes and the plan key `route_tree`, default `"centroid"`; code tree
  `e90020b6dd4ec4d0`. The round7 suite passes: 588 passed, 1 xfailed.
- The record commit is documentation only, so `runs/gate/s8_probe` is valid at HEAD.

### C7: what changed

- **`src/n2s/axispolicy.py` (new).** It covers the R / C / L / diodes that the plan names in no `axis`, `first` or
  (diodes) `orient` flip_v. It acts only in circuits of at least `min_devices` devices (default 11, i.e. more than
  10) and never on pinned plans.
  - **levels** (lens P3), inside `place.analyze_devices` (unchanged without the policy):
    - Free nets get levels by harmonic interpolation along resistor / inductor edges, between the levelled nets.
      Supplies and supply-like ports sit at 0, grounds below the deepest level, and the other channel nets at their
      own level.
    - Free nets are the nets the channel levels do not reach, plus the **roots** of the channel graph that sit on an
      R / L edge. A root is a net with no channel edge into it: a PNP emitter or a diode-connected collector fed
      through a resistor. The round-2 rule put such a net at level 0, the supply's level, and that inverted the
      polarity (ag-1758 R1 / R2, i2n-1347 R1 / R2). A root also hangs on its channel successors.
    - A passive whose two nets now have different levels stands vertically, with the higher net on top.
    - A passive between a supply-like port (the `railpolicy` detector) and a signal net hangs under the port.
    - A diode whose cathode sits on a supply-like port is drawn cathode up and is no level edge (i2n-1347 D2).
    - The row count follows the parts these rules stand up.
    - Against the official axis and top net: i2n-1347 matches 17 of 22 parts (round 2: 6); ag-1758 matches 2 of 2
      (round 2: 0).
  - **bridge** (lens P2, "bridge2"):
    - After the first placement, every non-rail silent part lies horizontally only when the nearest pins of its two
      nets are within a quarter row of its pin line and on opposite sides. Otherwise it stands vertically, with the
      net whose nearest pin is higher on top. Pin positions are read at the first pitch, in two passes, as in the
      measured prototype.
    - Placement is then solved again with those decisions as the plan's `axis` / `first`
      (`two_terminal_plan_pose`).
    - The second placement is kept only when its slot grid (rows × columns) is no larger than the first one's;
      otherwise the first stays (record `kept_first`). This guard is not in the spec; it was added within the step,
      see the attempts below.
  - **Record:** `info["axis_policy"]` = {mode, applied, min_devices, levels, bridge, supply_like, decisions,
    resolved, kept_first, grid}.
- **Plan exposure:**
  - **Schema:** `axis_policy` is in `tools.MODEL_PLAN_KEYS` and `MODEL_PLAN_SCHEMA` (`axispolicy.SCHEMA`: an object
    or `"none"`) and in the draw_plan description. SKILL.md is regenerated.
  - **Validation:** `plan_problems` rejects a string other than `"none"`. `draft.sanitize_plan` keeps valid
    settings and drops and reports the rest.
  - **Op:** ops plan op `axis_policy {mode: on | none, min_devices, levels, bridge}`, refused on pinned plans, with
    decision `axis_policy`.
  - **Readback:** from `Version.metrics["axis_policy"]`, which `Session.from_plan` stores.
  - **plan_from_drawing** needs nothing new: it already names every two-terminal part in `axis` / `first`. The
    oracle arms therefore never see the policy, and their drawings are byte-identical with it on.
- **Tests:** `tests/round7/test_readability_s8.py`, 19 C7 tests:
  - params and the `DEFAULT_ON` switch; silent parts and the size threshold;
  - interpolation; the supply-like diode; root re-levelling; without a context `analyze_devices` is unchanged;
  - decisions and the guard; named parts kept; engine exact; pinned plans untouched;
  - dev pairs i2n-1347 (R13 / R17 / R9 hang from VIN, D2 cathode up) and ag-1758;
  - schema, sanitize and ops with readback.

### C7 gate: the spec's default (policy on for every plan without the key), FAIL on rules medium area

`runs/gate/s8a_probe_09ee_defaulton`: HEAD `09ee95a9` with `axispolicy.DEFAULT_ON = True`, set by a scratch wrapper
around `engine_gate.py run`. Nothing else differs. It equals the scratch run of the same code (40 of 40 records).

Against `runs/gate/s6_probe` (`--targets rules,prior --area-rule noise`): **FAIL**, `rules:area`.

| arm | group | exact | DF-X_all | Δ [95% CI] | W/T/L | bends | crossings | area/dev |
|---|---|---|---|---|---|---|---|---|
| rules | overall | 30/30 | 0.533 → 0.557 | +0.024 [+0.009, +0.042] | 11/15/4 | 38.1 → 33.8 (−11%) | 5.2 → 4.2 (−19%) | 5.0 → 5.0 (+1%) |
| | medium | 10/10 | 0.574 → 0.581 | +0.007 [−0.010, +0.027] | 3/5/2 | 30.6 → 28.9 (−6%) | 4.1 → 5.0 (+22%) | **5.2 → 5.5 (+5%) ✗** |
| | complex | 10/10 | 0.377 → 0.442 | +0.065 [+0.027, +0.102] | 8/0/2 | 72.8 → 61.8 (−15%) | 10.6 → 6.8 (−36%) | 6.1 → 6.0 (−1%) |
| prior | overall | 30/30 | 0.598 → 0.607 | +0.009 [+0.000, +0.018] | 9/16/5 | 38.3 → 37.3 (−3%) | 5.4 → 4.8 (−10%) | 5.6 → 5.4 (−3%) |
| | medium | 10/10 | 0.606 → 0.609 | +0.003 [−0.013, +0.021] | 2/6/2 | 34.8 → 35.4 (+2%) | 4.6 → 4.9 (+7%) | 5.9 → 6.0 (+2%) |
| | complex | 10/10 | 0.472 → 0.496 | +0.024 [+0.005, +0.043] | 7/0/3 | 70.3 → 66.6 (−5%) | 11.2 → 9.2 (−18%) | 7.1 → 6.5 (−9%) |
| oracle | overall | 30/30 | 0.841 → 0.841 | −0.000 [−0.004, +0.004] | 1/28/1 | 23.5 → 23.1 (−2%) | 2.4 → 2.2 (−6%) | 7.3 → 7.2 (−2%) |
| oracle_pin | overall | 30/30 | 0.941 → 0.941 | +0.000 [−0.004, +0.004] | 1/28/1 | 22.9 → 22.5 (−2%) | 2.3 → 2.2 (−6%) | 7.8 → 7.7 (−1%) |

- **The oracle arms are identical to step s7** (0 of 30 drawings changed in each). Against s6 they show only s7's
  committed change (i2n-1347, i2n-1732).
- **Against `runs/gate/s7_probe`** (C7 alone, `compare_vs_s7_probe.md`): the verdict is the same, FAIL on
  `rules:area` (medium 5.2 → 5.5).
  - rules: +0.023 [+0.009, +0.041], 11 W / 4 L; bends −10%, crossings −18%.
  - rules complex: +0.063 [+0.027, +0.099]; bends 71.6 → 61.8, crossings 10.4 → 6.8.
  - prior: +0.009 [+0.001, +0.019]; bends −2%, crossings −10%.
  - prior complex: +0.025; crossings −18%, area −9%.
- **Exactness:** all 120 exact. One rung change: prior ag-1474 2 → 0. Label rollbacks are 5 → 5 (rules) and
  5 → 7 (prior); no port is joined by name.
- **Types:** none loses more than 0.02 (power +0.054 / +0.020, reference_bias +0.018 / +0.007).
- **Terms** (rules / prior): orient_inv +0.055 / +0.031, port_side +0.052 / +0.022, label_f1 −0.016 / −0.010,
  col_ari +0.038 / +0.013, pair_recall +0.041 / +0.020.
- **No pair is below −0.05.** The worst is prior ag-1474 at −0.049; see the visual review.
- **Where the medium area comes from** (rules, area per device): ag-1758 4.92 → 5.97, i2n-1732 4.30 → 5.60,
  ag-1474 6.11 → 7.11, ag-1546 5.02 → 5.73, and the other way amsnet-642 5.22 → 3.89.
  - In ag-1758 and i2n-1732 the slot grid does not grow (4 × 4, 5 × 5), so the guard does not apply. The drawing
    grows because stood-up parts make taller columns after compaction.
  - The officials are larger still: medium 7.7 against 5.5.

**xschem gate of the C7 default's drawings** (`Session` through `run7.py --root runs/xs_s8a_defaulton`, scratch
wrapper setting `DEFAULT_ON` at `9faa3b4c`; the probe drawings that changed: rules 15, prior 14; base: s7's drawings
in `runs/xs_s6` / `runs/xs_s7`):
- All 29 are deliverable, named-ok, isomorphic and stable, with 0 errors.
- Warnings: rules 43 → 49, prior 37 → 49.
- close_dots: rules 7 → 12, prior 15 → 15. jog: rules 36 → 37, prior 22 → 34.
- The vertical parts add T-joints and short jogs next to them. Step s6's limit for close_dots, +10%, would fail on
  rules too.

**Attempts within the step** (scratch runs on snapshots of the code, rules and prior; Δ against `runs/gate/s7_probe`;
the probe's simple pairs have at most 10 devices and are unchanged in every variant):

| variant | rules: DF-X, bends, crossings, area (all / medium / complex) | prior: DF-X, bends, crossings, area (all / medium / complex) | fails |
|---|---|---|---|
| levels + bridge, re-solve always (spec as written) | +0.017, −9%, −1%; +3.4 / +0.4 / **+8.1%** | +0.013, −12%, −20%; −1.4 / **+4.1** / −6.6% | rules overall and complex area, prior medium area |
| levels only | +0.017, −9%, −16%; +0.8 / **+4.2** / −1.6% | +0.008, **−0%**, **+1%**; −2.4 / +0.3 / −5.9% | rules medium area; prior bends and crossings |
| bridge only | +0.018, −9%, −25%; +3.0 / +2.6 / **+5.1%** | +0.015, −9%, −19%; −1.7 / **+5.1** / −8.1% | area in both arms |
| row count kept at the channel levels (as the prototype) | +0.011, −7%, −10%; +2.6 / **+3.5** / **+3.4%** | +0.009, −7%, −23%; −1.9 / +2.5 / −6.5% | rules medium and complex area |
| + slot-grid guard on the re-solve | +0.021, −8%, −5%; −0.5 / +0.4 / −1.5% | +0.007, **+1%**, −6%; −4.5 / −1.1 / −9.6% | prior bends |
| guard, levels off | +0.010, −4%, −24%; −3.0 / −2.1 / −5.5% | +0.007, **+1%**, **+4%**; −3.1 / −1.6 / −5.9% | prior bends and crossings (complex +2% / +6%) |
| **guard + root re-levelling (committed)** | +0.023, −10%, −18%; +1.4 / **+5.2** / −1.2% | +0.009, −2%, −10%; −2.8 / +2.4 / −8.6% | rules medium area |
| the same, row count kept | +0.019, −8%, −16%; +0.4 / **+3.5** / −2.1% | +0.003, **−0%**, −24%; −4.9 / +1.5 / −12.8% | rules medium area; prior bends |

- Per pair, area moves ±15–30% under any perturbation of these placements (for example ag-2484 rules 5.78 → 7.64 in
  the first variant). Ten pairs per tier make the tier means noisy at the 3% level.
- The guard fixed the systematic part: in the first variant, re-solves that spread the slot grid made the complex
  drawings larger (ag-2455 rules: 4 × 13 → 8 × 8).
- No variant passes both arms. Tuning `min_devices` or the guard further on these 20 pairs would fit noise.

**Confirmation on dev_confirm90, the committed policy with the default on** (attribution only; a scratch snapshot
identical to `09ee95a9` with the default on; rules and prior against `runs/gate/s7_confirm`;
`--targets rules,prior --area-rule noise`): **FAIL** on the rules type check.

| arm | group | DF-X_all | Δ [95% CI] | W/T/L | bends | crossings | area/dev |
|---|---|---|---|---|---|---|---|
| rules | overall | 0.498 → 0.503 | +0.006 [−0.002, +0.015] | 21/51/18 | 37.9 → 34.7 (−9%) | 4.5 → 4.2 (−7%) | 4.9 → 4.9 (+0%) |
| | medium | 0.525 → 0.514 | −0.010 [−0.023, +0.002] | 4/16/10 | 29.0 → 27.2 | 2.7 → 3.1 (+13%) | 4.9 → 5.0 (+1%) |
| | complex | 0.416 → 0.443 | +0.027 [+0.007, +0.047] | 17/5/8 | 71.3 → 63.4 (−11%) | 10.0 → 8.7 (−13%) | 5.6 → 5.5 (−1%) |
| prior | overall | 0.552 → 0.556 | +0.004 [−0.002, +0.010] | 22/52/16 | 37.0 → 34.4 (−7%) | 4.7 → 4.2 (−11%) | 5.3 → 5.2 (−2%) |
| | complex | 0.471 → 0.485 | +0.014 [−0.000, +0.029] | 15/6/9 | 68.5 → 61.0 (−11%) | 9.9 → 8.4 (−16%) | 6.3 → 6.0 (−6%) |

- **Area passes on dev_confirm90**, and bends and crossings fall in both arms.
- **The rules type check fails:** data_converter −0.024, other −0.028.
- **Losses come from the medium tier**, in the placement terms, not the orientation:
  - i2n-1591 −0.094 (col_ari −0.28, tau_y −0.17);
  - ar-3982 −0.093 / −0.089 (row_ari −0.24, col_ari −0.48);
  - i2n-805 −0.079 (tau_x −0.45).
  The second placement reorders the columns there.
- **Exactness:** all 360 exact. Rung changes are improvements only (ag-787 1 → 0; ag-1474 2 → 0).

### C8: what changed, and the three variants

- **`src/n2s/route.py`:** `Router(tree=...)`, `tree_start`, `tree_mode`, `TREE_SCHEMA`.
  - `"centroid"` is round 2 and the default: the tree starts at the terminal nearest the centroid, and the nearest
    pending terminal joins next.
  - `"extreme"` is the spec's C8: the tree starts at the terminal at one end of the net's longer extent (leftmost,
    or topmost when taller than wide).
  - `"cheapest"`: the tree starts at the centroid terminal, and the pending terminal whose A* path costs least under
    the router's own step costs (length, bend 4, crossing 10, congestion) joins next. Nearest-first order bounds the
    search and breaks ties.
  - `engine7` passes the mode to every `realize` call and records `info["route_tree"]`.
- **Plan exposure:**
  - **Schema:** `route_tree` is in the model schema and the draw_plan description. The description was rewritten to
    899 characters. SKILL.md is regenerated.
  - **Validation:** `plan_problems` and `sanitize_plan` check it.
  - **Op:** ops plan op `route_tree {mode}`, with decision `route_tree`.
  - **Readback:** from `Version.metrics["route_tree"]`.
- **Tests:** 4 tests:
  - the modes and `tree_start`;
  - every mode connects an open-field net;
  - every mode is exact, and the default equals `"centroid"` byte for byte;
  - plan exposure and readback.

**C8 gates** (C7 off; against `runs/gate/s7_probe`, `--targets all --area-rule noise`: a router change targets every
arm). DF-X is unchanged by construction: fidelity's terms do not read wires.

| mode | rules bends / crossings (overall, complex) | prior | oracle | oracle_pin | verdict |
|---|---|---|---|---|---|
| extreme (scratch) | 37.7 → 38.0 ✗, 71.6 → 72.5 ✗ / 5.1 → 5.2 ✗, 10.4 → 10.0 | 38.2 → 37.6, 69.9 → 69.8 / 5.4 → 5.5 ✗, 11.2 → 10.9 | 23.1 → 23.2 ✗, 40.1 → 39.5 / 2.2 → 2.2, 3.8 → 3.8 ✗ | 22.5 → 22.3, 39.9 → 39.3 / 2.2 → 2.3 ✗, 3.8 → 4.0 ✗ | FAIL in all four arms |
| cheapest (`runs/gate/s8b_probe_9faa_cheapest`: HEAD with the mode as the default, scratch wrapper; equals the scratch run 120 / 120) | 37.7 → 37.1, 71.6 → 70.9 / 5.1 → 5.0, 10.4 → 10.0 | 38.2 → 37.6, 69.9 → 68.9 / 5.4 → 5.3, 11.2 → 11.2 ✗ | 23.1 → 22.7, 40.1 → 39.1 / 2.2 → 2.2, 3.8 → 3.7 | 22.5 → 22.0, 39.9 → 39.1 / 2.2 → 2.3 ✗, 3.8 → 3.9 ✗ | FAIL: prior crossings (complex flat), oracle_pin crossings |
| trunk + cheapest (scratch: the longest pair of facing pins first) | 37.7 → 37.7 ✗, 71.6 → 71.5 / 5.1 → 4.9, 10.4 → 9.8 | 38.2 → 38.6 ✗, 69.9 → 70.7 ✗ / 5.4 → 5.5 ✗, 11.2 → 11.7 ✗ | 23.1 → 23.5 ✗, 40.1 → 41.3 ✗ / 2.2 → 2.2 ✗, 3.8 → 3.8 ✗ | 22.5 → 22.3, 39.9 → 40.6 ✗ / 2.2 → 2.3 ✗, 3.8 → 4.1 ✗ | FAIL in all four arms |

- All three variants are exact 120 / 120 with no rung change. Area is within noise in every tier.
- The spec measured "extreme" before the label policy, ports and compaction existed (oracle −1.0, rules −4.4 bends
  per pair). On today's drawings it changes 26–29 of 30 drawings per arm, and the bends net out to +11 / −17 / +1 /
  −8 summed over 30 pairs.
- "cheapest" is the best of the three: bends fall in every arm. It still fails the crossings check in two arms.
- Most remaining structural bends need placement that lines pins up (the lens's "channel trunks plus placement"),
  not a different tree order.

### Gate on dev_probe30, as committed (`runs/gate/s8_probe` vs `runs/gate/s6_probe`, `--targets none --area-rule noise`)

**PASS.** Every drawing equals step s7's: `engine_gate.py same runs/gate/s7_probe runs/gate/s8_probe` gives
120 records and 0 differences, ignoring code_version. Both new keys are off without a plan asking for them. This is
therefore step s7's committed comparison with s6 again:

| arm | group | exact | DF-X_all | Δ [95% CI] | W/T/L | bends | crossings | area/dev |
|---|---|---|---|---|---|---|---|---|
| rules | overall | 30/30 | 0.533 → 0.534 | +0.000 [+0.000, +0.001] | 1/29/0 | 38.1 → 37.7 (−1%) | 5.2 → 5.1 (−1%) | 5.0 → 5.0 (+0%) |
| | complex | 10/10 | 0.377 → 0.378 | +0.001 [+0.000, +0.004] | 1/9/0 | 72.8 → 71.6 (−2%) | 10.6 → 10.4 (−2%) | 6.1 → 6.1 (+0%) |
| prior | overall | 30/30 | 0.598 → 0.598 | −0.000 [−0.001, +0.000] | 0/29/1 | 38.3 → 38.2 (−0%) | 5.4 → 5.4 (+0%) | 5.6 → 5.6 (+0%) |
| | complex | 10/10 | 0.472 → 0.471 | −0.001 [−0.003, +0.000] | 0/9/1 | 70.3 → 69.9 (−1%) | 11.2 → 11.2 (+0%) | 7.1 → 7.1 (+0%) |
| oracle | overall | 30/30 | 0.841 → 0.841 | −0.000 [−0.004, +0.004] | 1/28/1 | 23.5 → 23.1 (−2%) | 2.4 → 2.2 (−6%) | 7.3 → 7.2 (−2%) |
| | complex | 10/10 | 0.848 → 0.852 | +0.004 [+0.000, +0.012] | 1/9/0 | 40.5 → 40.1 (−1%) | 3.8 → 3.8 (+0%) | 9.8 → 9.5 (−3%) |
| oracle_pin | overall | 30/30 | 0.941 → 0.941 | +0.000 [−0.004, +0.004] | 1/28/1 | 22.9 → 22.5 (−2%) | 2.3 → 2.2 (−6%) | 7.8 → 7.7 (−1%) |
| | complex | 10/10 | 0.953 → 0.957 | +0.004 [+0.000, +0.013] | 1/9/0 | 40.3 → 39.9 (−1%) | 3.8 → 3.8 (+0%) | 10.4 → 10.2 (−2%) |

- All 120 drawings are exact.
- Against `runs/gate/s7_probe`: PASS, with 0 drawings changed in every arm.
- The step therefore adds no accepted drawing change. Its gate dir only confirms that the defaults are unchanged.
- No new dev_confirm90 run: the drawings equal s7's, so `runs/gate/s7_confirm` stands, and the s7 xschem gate
  (`runs/xs_s7`) covers them.

### Visual review (base s7 | new | official, xschem renderer; PNGs not kept)
- **rules i2n-1347** (C7 default, +0.122):
  - R9, R17 and R13 hang from a VIN wire along the top with VIN on top (the spec's visual check 1), and D2 is
    cathode up at the top.
  - Most resistors now stand in columns, as in the official.
  - Bends 124 → 94, crossings 42 → 15, area 6.1 → 4.3.
  - The base drew R14, R18, R19, R12, R11, R10 and R8 horizontally across the sheet.
- **rules ag-2455** (first variant, −0.076):
  - The re-solve turned a 4 × 13 strip into an 8 × 8 grid. Aspect is better, but the placement is sparser: area
    4.97 → 6.32, crossings 3 → 8.
  - With the guard (committed): −0.025, bends 59 → 73, crossings 3 → 14, area 4.97 → 5.24.
- **prior amsnet-642** (first variant, −0.065):
  - R1 / C1 and R2 / C2 stand vertically, as in the official.
  - R3 / R4 also stand vertically where the official draws them horizontally, from XM1's gate to the R1 column.
  - The input pair moved into one row, so col_ari falls 0.60 → 0.15. Bends 57 → 34, crossings 9 → 5.
- **prior ag-1474** (committed policy, −0.049):
  - R1, R2 and R3 now stand vertically, as in the official.
  - The second placement splits M17 (top) from M18 (bottom), and VZ becomes a label net. tau_y −0.58.

### Open items
- **C7.** The policy improves the complex tier clearly in both plan-free arms (probe rules +0.065, crossings −36%;
  dev_confirm90 complex +0.027 / +0.014) and costs area and placement fidelity in the medium tier.
  - Turning it on needs a medium-tier fix: a second placement that keeps the first one's column order (hints, or
    relations from the first placement), or a horizontal part placed in the channel between the two columns it
    bridges (the lens's long-term fix).
  - A planner can request it per plan now (`axis_policy: {}`), or with a larger `min_devices`.
- **C8.** The tree order is not where the remaining bends are. "cheapest" is available per plan.
- **C9 (labels per cluster)** was not attempted.

### Proposed house-rule text (step 8)

Not applied (`knowledge/*` changes once, in a later batch):
- "Two-terminal parts. Give every resistor, capacitor, inductor and diode an `axis` and a `first`.
  - A part in a branch (between a supply-side net and a lower net, or in a divider) stands vertically, with the net
    nearer the supply on top.
  - A part lies horizontally only where it joins two columns at its own height: a series resistor between two
    stacks, a feedback resistor or capacitor across an amplifier.
  - A zener or clamp diode from a supply-like port (VIN, Vbat) hangs cathode up under it.
  - If you leave parts out, `axis_policy: {}` lets the engine decide them by these rules in circuits of 11 or more
    devices. `"none"` keeps the engine's old rule."
- "`route_tree` is a router setting. Leave it out unless a drawing's wiring needs another try: `"cheapest"` joins
  each pin where it costs least."

## Review fixes (adversarial review of the branch at `d7b24d1e`: 17 findings)

Every finding was reproduced (or refuted) before anything was changed. Commits: `1eb4ba80` (F1), `05bbf8c1` (F2-F5),
`293a7e5f` (gate tooling for F7 / F8 / F11 / F13-F15, plan key `label_pitch`), then this record. Run dirs (all at the
committed `293a7e5f`, code tree unchanged by this record):
- `runs/gate/rf_probe_293a` (dev_probe30, four arms) and `runs/gate/rf_confirm_293a` (dev_confirm90, four arms);
- `runs/xs_rf` (xschem Session gate, all 90 dev_confirm90 pairs in the four arms);
- exploration runs with one default flipped (dirty, not committed): `runs/gate/rfx_probe_{first_off,keep_off,first_plan,
  keep_plan}`, `runs/gate/rfx_confirm_keep`, `runs/gate/rfx_confirm_textclear`, `runs/gate/rfx_confirm_detector`.

**No default drawing changed.** `engine_gate.py same runs/gate/s8_probe runs/gate/rf_probe_293a`: 120 records, 0
differ; `same runs/review_gate runs/gate/rf_confirm_293a` and `same runs/gate/s7_confirm runs/gate/rf_confirm_293a`:
360 records, 0 differ (code_version ignored). The new behaviours are behind plan keys whose defaults keep the drawings.

| # | sev. | finding | verdict | what was done |
|---|---|---|---|---|
| F1 | med | baselines share `ensure_ports`, moved by s4 | confirmed (172 / 180 baseline drawings differ from `7a431180`) | `ensure_ports(legacy=True)` = the round-2 completion, used by label_grid (vb_planner, ac_shelf) and run7's elk; 0 / 180 differ |
| F2 | low | `rails` may contradict wire_nets / label_nets / port_side | confirmed | plan_problems rejects, sanitize_plan drops the other entry, the `rail` op removes it with a note |
| F3 | low | port_policy pull on a pinned plan reads "honoured" | confirmed (sha identical with / without pull 20) | adherence: not honoured, "pinned: no placement pull" |
| F4 | low | a malformed policy object switches the policy on | confirmed | params: an object with an unknown / invalid entry counts as absent; sanitize drops an object none of whose entries survives |
| F5 | low | the label policy reads the knowledge file | confirmed | frozen copy `src/n2s/label_rates.json` (tables sha `38d12bf5c7dce0ff`, recorded in `info["label_policy"]["rates"]`) |
| F6 | low | lt_Notch_and_band_suppress_filters never deliverable | confirmed (all four arms, xschem gate) | not fixed here (a writer / value issue, outside geometry, labels and placement); listed as non-deliverable in every arm |
| F7 | high | steps accepted on the probe, gains do not carry to the other 60 | confirmed (numbers reproduced exactly) | `compare --split` (others binding); split tables below; the record no longer treats the confirmation as optional |
| F8 | high | C1 rolls plan label nets back to wires; DF-X hides crossing rises | confirmed | hidden-rise report in compare; plan key `label_pitch` ("keep" removes every rollback, crossings fall) - default off: it fails the new labels check; C9 attempted, not shipped |
| F9 | med | text_clear never re-gated; checklist item 5 fails | confirmed | re-gated on dev_confirm90 at HEAD (below) |
| F10 | med | dev_confirm90 not independent; a cited claim without a run | confirmed | per-step list of decisions that used dev_confirm90 (below); the detector claim re-run (`rfx_confirm_detector`) |
| F11 | med | bends / crossings reward wires turned into labels | confirmed | labels check (distance from the official count) in compare and the table |
| F12 | med | checklist items 1, 2 hold only in the oracle arms | confirmed | per-arm checklist (below); items 1, 2 open for plan-free plans |
| F13 | low | item 8 claimed from drawcheck; xschem text collisions remain | confirmed | `engine_gate.py text`: text-on-text, label text on a symbol, wires through text |
| F14 | low | rail port glyphs in a corner column, not counted | confirmed (155 / 155 / 157 / 157) | `ports` lists them as an open checklist failure |
| F15 | low | area ignores text; "fall" rewards density below the official | confirmed (direction and size reproduced) | text-aware area in `text`; "fall" capped at "no rise" below the official area |
| F16 | low | targets reported selectively | confirmed | targets table (below) |
| F17 | low | ~200 non-probe drawings never through the xschem gate | confirmed | `runs/xs_rf`: all 360 dev_confirm90 drawings (below) |

### F1: the external baselines keep the round-2 port completion
- Reproduced: vb_planner / ac_shelf on the 90 dev_confirm90 pairs, full drawing sha (`to_json`) at `7a431180` vs
  `d7b24d1e`: 172 of 180 differ.
- Fix: `engine7.ensure_ports(..., legacy=True)` reproduces the `7a431180` completion (each name-joined pin placed when its
  net is met, 8 grid steps left of the bounds taken before the stubs, no obstacle search); `baselines/label_grid.py`
  and `run7.py`'s elk arm pass it. After the fix: 0 of 180 differ. Our engine's completion is unchanged.
- elk itself was not run (elkjs); its drawings go through the same legacy function (unit test).
- Test: `test_review_fixes.py::test_legacy_port_completion_is_the_round2_one`, `::test_label_grid_baselines_draw_as_before_the_branch`
  (five pinned shas from `7a431180`).
- Merge note: baseline numbers from before the branch stay reproducible; nothing needs re-running for F1.

### F2-F5
- **F2** reproduced on `d7b24d1e`: `apply_plan_ops({'wire_nets': ['VIN']}, [rail VIN supply])` gave status applied,
  reason '', both keys kept; plan_problems [] and sanitize_plan kept both. Now: `_rails_problems` reports
  "plan.rails.supply: 'VIN' is also in plan.wire_nets ...", sanitize drops the wire_nets / label_nets / port_side entry
  (the engine draws the rail), the `rail` op removes the net from those keys ("VIN removed from wire_nets: ..."); a
  wire_net op earlier in the same call is reported superseded. plan_from_drawing produces no such conflict (checked on
  the 180 oracle / oracle_pin plans of dev_confirm90).
- **F3** reproduced: ag-2456 oracle_pin with `port_policy {pull 20, free 0}` gives the same drawing sha as without,
  `info["pinned"]` True, adherence honoured. Now adherence reads the placement record: not honoured, detail starts
  "pinned: no placement pull" (a plan relaxed to the soft placer is pulled and stays honoured).
- **F4** reproduced as reported. `axispolicy.params` / `labelpolicy.params` treat an object with an unknown or invalid
  entry as absent (as their docstrings say); an empty object is still "on with defaults". `axispolicy.sanitize`,
  `portpolicy.sanitize` and `draft._sanitize_label_policy` drop an object none of whose entries survives (reported)
  instead of keeping `{}`. Two existing tests encoded the old `{}` (updated).
- **F5**: `labelpolicy.conventions()` reads `src/n2s/label_rates.json`, a frozen copy of `labels.by_class_fanout` and
  `labels.by_class` from the knowledge file at sha `45bbbda5dc934e25` (identical tables: every drawing unchanged). The
  knowledge batch can change the prompts without moving the engine; moving the engine to new rates means a new
  snapshot (the test pins its sha) and an engine-gate run.

### F6: lt_Notch_and_band_suppress_filters (pre-existing, not fixed here)
- The deck's source card is `Vin n4 0 "" AC 1`. The parser keeps the value `"" AC 1`; the writer escapes it
  (`stage.sch`: `value="\"\" AC 1"`), but xschem's save writes it back as `value=""" AC 1"` (`pass1.sch`,
  `pass2.sch` in `runs/xs_rf/dev/rules/lt_Notch_and_band_suppress_filters/v0`), which reads as `AC 1`. The
  name-bound compare then reports `Vin: parameter value="" AC 1 drawn as AC 1` while the isomorphism holds.
- Fixing it means changing how a source value is parsed or written: outside this branch's remit (geometry, labels,
  placement) and outside the gate it would have to pass. Left for a separate change (normalise an empty-string
  token in the SPICE value at parse time, or escape it so xschem keeps it).
- Until then: non-deliverable in every arm, at HEAD and at the base (`runs/xs_rf`: named_ok False, isomorphic, stable, in all four arms; the review found the same with the `7a431180` source).

### F7: probe and the other 60 pairs
`engine_gate.py compare --split dev_probe30` compares the subset and the other pairs on their own; the others' checks
are part of the verdict. Cumulative s0 → HEAD (`runs/gate/s0_confirm` → `runs/gate/rf_confirm_293a`, every check
as a targeted step, area rule fall; reproduces the review's numbers):

| part | arm | DF-X_all Δ [95% CI] | W/T/L | bends | crossings | labels (official) | failing checks |
|---|---|---|---|---|---|---|---|
| probe 30 | rules | +0.024 [+0.012, +0.037] | 12/18/0 | 52.7 → 37.7 (−28%) | 11.23 → 5.10 (−55%) | 1.9 → 10.2 (6.3) | – |
| | prior | +0.020 [+0.008, +0.032] | 13/14/3 | 52.5 → 38.2 (−27%) | 11.23 → 5.40 (−52%) | 2.1 → 11.2 (6.3) | labels |
| | oracle | +0.106 [+0.059, +0.156] | 17/10/3 | 32.1 → 23.1 (−28%) | 3.27 → 2.23 (−32%) | 13.1 → 11.7 (6.3) | – |
| | oracle_pin | −0.001 [−0.006, +0.003] | 2/24/4 | 25.4 → 22.5 (−11%) | 2.57 → 2.20 (−14%) | 12.1 → 10.8 (6.3) | – |
| other 60 | rules | +0.012 [+0.005, +0.019] | 22/32/6 | 47.5 → 38.0 (−20%) | 7.75 → 4.22 (−46%) | 0.9 → 5.7 (3.4) | types |
| | prior | +0.010 [+0.002, +0.018] | 21/32/7 | 46.8 → 36.4 (−22%) | 8.23 → 4.37 (−47%) | 1.1 → 6.6 (3.4) | types, labels |
| | oracle | +0.123 [+0.092, +0.157] | 47/10/3 | 32.9 → 26.1 (−20%) | 2.82 → 3.00 (+7%) | 7.8 → 6.0 (3.4) | crossings |
| | oracle_pin | −0.002 [−0.004, −0.000] | 1/53/6 | 22.3 → 20.8 (−7%) | 1.93 → 2.03 (+5%) | 7.6 → 6.2 (3.4) | crossings |

Per step, each against its predecessor with the step's own targets and area rule, re-read with today's compare
(labels check and capped "fall" included; comparisons in the scratch dir, inputs `runs/gate/s*_confirm`):

| step | probe 30 | all 90 | other 60 (binding now) | oracle crossings, other 60 |
|---|---|---|---|---|
| s1 (C1) | pass | oracle crossings | oracle crossings | 2.82 → 3.10 |
| s2 (C3) | pass | pass | pass | 3.10 → 2.90 |
| s3 (C2) | prior labels | rules / prior types, labels | rules / prior types, labels | 2.90 → 2.90 |
| s4 (C4) | pass | oracle crossings | rules, oracle, oracle_pin crossings | 2.90 → 3.02 |
| s5 (C5 gl1) | pass | pass | pass | 3.02 → 3.02 |
| s6 (C5 full) | pass | pass | pass | 3.02 → 3.02 |
| s7 (C6) | rules / prior labels | prior labels | pass | 3.02 → 3.00 |

- s1, s3 and s4 would not have been accepted with the other 60 binding; s3 and s7 also fail the labels check that did
  not exist then.
- The cumulative effect outside the probe fails in every arm; the plan-free arms' bend / crossing falls hold there but
  come with labels above the official count, and the oracle arms' crossings rise there (F8).
- From here on a step is decided on dev_confirm90 with `--split dev_probe30` (the 60 others binding); the probe stays
  the iteration set. The earlier steps' decisions are not re-litigated in this record; their confirmation failures (s1,
  s3, s4) stand as open items, now visible in one table.

### F8: plan label nets rolled back to wires (C1) - `label_pitch`, and a C9 attempt
- Reproduced: the hidden-rise report (DF-X up, crossings +3 or bends +5 and +20%) on s0 → HEAD, dev_confirm90, lists
  oracle ag-1060, ag-1133, ag-1157, ag-2533, ag-3257, ag-3303, ag-3352, ar-5191, i2n-805 and oracle_pin ag-2560.
  Rollbacks of plan label nets behind them: ag-3303 VB2 (crossings 1 → 8, bends 43 → 54), ag-1060 VR1 / VR2 (9 → 15),
  ag-1157 VCTRL (3 → 8), ag-1444 VB3, ag-2533 VX. ag-3257 / ag-3352 / ag-1133 have no rollback: their rises come from
  the one placement itself (C1), which the oracle plans' rows / cols ask for.
- `label_pitch` (`n2s.labelpitch`, plan key, op, sanitize, readback): "keep" tries the wider pitch rungs when some of
  the plan's own label nets roll back at the first exact one and keeps the first where fewer do (it stops where none
  does); compaction removes most of the extra room. Default "first" (the ladder as before).
- "keep" as the default, dev_confirm90 (`rfx_confirm_keep` vs HEAD; targets oracle arms, area noise, split):

| arm | part | DF-X_all Δ [95% CI] | W/T/L | bends | crossings | area | labels (official) | fails |
|---|---|---|---|---|---|---|---|---|
| oracle | all 90 | +0.003 [+0.001, +0.005] | 16/74/0 | 25.1 → 24.0 (−5%) | 2.70 → 2.51 (−7%) | 7.0 → 7.0 | 7.9 → 8.9 (4.3) | labels |
| | other 60 | +0.004 [+0.001, +0.007] | 10/50/0 | 26.1 → 25.2 (−4%) | 3.00 → 2.83 (−6%) | 6.9 → 6.9 | 6.0 → 6.9 (3.4) | labels |
| oracle_pin | all 90 | +0.003 [+0.002, +0.006] | 17/73/0 | 21.4 → 20.3 (−5%) | 2.10 → 1.90 (−10%) | 7.8 → 7.9 | 7.8 → 8.9 (4.3) | labels |
| | other 60 | +0.003 [+0.001, +0.006] | 9/51/0 | 20.8 → 20.2 (−3%) | 2.03 → 1.93 (−5%) | 7.9 → 7.9 | 6.2 → 6.9 (3.4) | labels |

  - Rollbacks 19 → 0 (oracle) and 22 → 0 (oracle_pin); every drawing exact; no loss in any pair.
  - Per pair: ag-1060 crossings 15 → 9, labels 10 → 19 (official 10); ag-3303 8 → 5, labels 6 → 11 (official 6);
    ag-1157 8 → 6; ag-2533 bends 43 → 34.
  - It fails the labels check (F11) in both arms: every rolled-back net comes back with one label per pin, above the
    official count. On the probe it also fails oracle_pin complex area (+4%). **Not the default.**
- C9 (labels per cluster) was attempted to remove the per-pin excess: pins of a label net grouped (single linkage),
  each group wired and named once after routing. Probe, oracle arms, against the same code with the keys off:
  - grouping by neighbouring slots: labels 11.7 → 8.7 (official 6.3) but bends +26% / +13%, oracle crossings +19%,
    area +5%;
  - pins on one grid line: bends +20% / +10%;
  - only pins facing each other on one line (a straight wire): bends −3% / −6%, but area +5% / +6% (complex +8% /
    +15%: compaction keeps less), label distance 5.7 → 5.6 / 4.7 → 5.2;
  - with "keep" as well: bends −7% / −9%, crossings −6% / −17%, labels still above (5.7 → 5.9), area +5%.
  None passes; the code was not kept (C9 stays open: it needs compaction to treat a cluster's wire like a label stub).
  Provenance: the facing-pins variant is `runs/gate/rfx_probe_{first,keep}_plan` against `rfx_probe_first_off` (dirty
  tree); the first two groupings were run into the same dirs and overwritten, so their numbers above have no kept run.
- So the C1 crossing regression outside the probe stays in the defaults. A planner can ask for `label_pitch: "keep"`
  per plan.

### F9: text_clear, re-gated at HEAD on dev_confirm90
Rule fixed before the run: dev_confirm90, `--targets none --area-rule noise --split dev_probe30` (all 90 and the other
60 binding), labels check included; the text measures must fall. `runs/gate/rfx_confirm_textclear` (text_clear on for
every plan, dirty) against `runs/gate/rf_confirm_293a`:

| arm | DF-X_all Δ [95% CI] | W/T/L | bends | crossings | area | device texts hit | label texts hit | text on text |
|---|---|---|---|---|---|---|---|---|
| rules | −0.000 [−0.001, +0.001] | 1/87/2 | 37.9 → 37.9 | 4.5 → 4.3 (−5%) | 4.9 → 4.8 | 23 → 0 | 26 → 1 | 39 → 15 |
| prior | +0.001 [−0.000, +0.002] | 3/86/1 | 37.0 → 36.9 | 4.7 → 4.8 (+1%) | 5.3 → 5.3 | 29 → 0 | 23 → 1 | 29 → 12 |
| oracle | +0.000 [+0.000, +0.001] | 2/88/0 | 25.1 → 25.4 (+1%) | 2.7 → 2.7 | 7.0 → 7.0 (+1%) | 4 → 0 | 21 → 1 | 17 → 7 |
| oracle_pin | +0.000 [+0.000, +0.001] | 1/89/0 | 21.4 → 21.5 | 2.1 → 2.1 | 7.8 → 8.0 (+2%) | 1 → 0 | 16 → 0 | 14 → 4 |

- All 90 pairs: **every check passes in every arm**, all 360 drawings exact; no wire through a device text in any arm
  (checklist item 5 met), text-on-text overlaps down by 57-71%.
- The other 60 (binding): **FAIL** on two checks, each from one pair in a 20-pair complex group:
  - oracle labels (complex 5.95 → 6.20, +4%): ag-1060's VR1 no longer rolls back (labels 10 → 15, official 10);
  - oracle_pin complex area 10.59 → 10.97 (+3.6%): ag-1054 (+7.6 s² per device).
  - The probe part fails oracle_pin crossings 2.20 → 2.27 (+3%, as the review found: 66 → 68 summed).
- Decision by the rule: **text_clear stays off by default.** The failures are single pairs against a 3% band on 20-pair
  groups, which is the noise the review describes; the rule was not loosened after seeing them. A gate with an
  absolute tolerance (e.g. ±1 label or ±0.5 s² per pair in a group) would pass it; that choice is left to the lead
  before the next gated step. Plans can ask for it (`text_clear: true`).

### F10: which decisions used dev_confirm90
- s1: none (confirmation only; its failure was explained and set aside).
- s3: none (the type-check failure was explained and set aside).
- s4: the placement pull's default (off) - the probe had chosen `{pull 1, free 2}`; dev_confirm90 showed +4%
  crossings (commit `43dafa70`).
- s6: the label-side bounds of full compaction (commit `1a6b072f`: prior port_side −0.011, ar-707 −0.056, ag-1525).
- s7: the detector's default stayed off on the probe result; the committed comparison used `--targets none` after
  `--targets rules,prior` had failed (prior crossings flat) - the targets were changed after a FAIL.
- s7's open item cites "passes dev_confirm90 (rules +0.005, complex +0.012, area +1% / +2%)" with no run dir. Re-run at
  HEAD: `runs/gate/rfx_confirm_detector` (railpolicy.DEFAULT_DETECT
  True, rules and prior, dirty) against `runs/gate/rf_confirm_293a`, `--targets rules,prior --area-rule noise --split
  dev_probe30`:
  - the cited numbers reproduce: rules +0.005 [+0.001, +0.010], complex +0.012 [+0.001, +0.027], area +1% / +2%;
    bends −4% / −5%, crossings −11% / −12%; prior +0.002 [−0.000, +0.005], bends −1%, crossings −3%;
  - it now **fails** the labels check in both arms (rules overall 3.7 → 4.0, complex 8.1 → 9.2; prior 4.2 → 4.6,
    9.3 → 10.4: rails beside a named rail are drawn with rail-name labels) and, on the other 60, prior crossings
    (4.37 → 4.45, targeted, must fall) and rules labels; the probe part fails rules area (as at s7) and labels.
  - The detector stays off by default.
- From here on: `--targets` and `--area-rule` are fixed before a step's first run and stated with the step; every
  number cited names its run dir.

### F11: the labels check
- Added to `compare` for every arm: mean |labels − official labels| per pair may rise by at most 3% overall and in
  the complex tier; the tables show labels with the official count.
- Reproduced at HEAD (dev_confirm90): labels per pair rules 1.2 → 7.2, prior 1.4 → 8.1 against 4.3 official since s0;
  rules ar-1713 X labelled per pin (0 → 8 labels, official 1).
- Applied to the accepted steps (`rf_probe_293a` vs `s6_probe`): rules and prior **fail** it through one pair,
  ag-2533 (s7: VIN, no longer supply-like for the label policy, labelled per pin: rules 8 → 19 labels, prior 25 → 36,
  official 11). On dev_confirm90 vs `s6_confirm` only prior fails it (complex 8.9 → 9.3); the other 60 pass. This is
  an accepted step's drawing caught by a check that did not exist then; it is listed as open, not reverted.
- The bends / crossings falls of s3 are not claimed as readability on their own any more: C9 (one label per cluster)
  is still open, and the plan-free arms draw 1.7 - 2.4 times the official label count.

### F12: the visual checklist per arm (HEAD, dev_confirm90 complex)

| item | rules | prior | oracle | oracle_pin | official |
|---|---|---|---|---|---|
| 2: aspect > 2 (of 30 complex) | 22 | 23 | 12 | 11 | 12 |
| ag-1324 / ag-2455 / ag-2456 aspect | 3.66 / 3.20 / 2.52 | 3.16 / 2.56 / 2.62 | 1.95 / 1.73 / 2.01 | 1.84 / 1.92 / 2.05 | 1.94 / 1.62 / 1.56 |
| 1: i2n-1347 VIN on top of R13 / R17 / R9 | no (VIN at the bottom; 124 bends, 42 crossings vs 11 / 6) | no | yes | yes | yes |
| 3: no corner column | no (rail glyphs, F14) | no | no | no | yes |
| 5: no wire through device text (pairs hit) | no (23 texts in 10 pairs) | no (29 in 16) | no (4 in 4) | no (1 in 1) | – |
| 8: no text on text (xschem boxes) | no (39) | no (29) | no (17) | no (14) | – |

Items 1 and 2 are open for plan-free plans (rules, prior, hierarchical cells, propose()), pending the detector / C7
decisions and a row-count control.

### F13 / F15: xschem texts and area with texts (`engine_gate.py text runs/gate/s0_confirm runs/gate/rf_confirm_293a`)
Drawings written with the Session's xschem writer, xschem's text extents (n2s.textmetrics); sums over 90 pairs, area
per device with every text box vs without (both in s², s = median symbol size); `runs/gate/rf_confirm_293a/texts.md`:

| arm | device texts hit | label texts hit | text on text | label text on a symbol | area with texts | area without |
|---|---|---|---|---|---|---|
| rules | 29 → 23 | 33 → 26 | 34 → 39 | 32 → 88 | 7.98 → 5.06 (−37%) | 6.86 → 4.14 (−40%) |
| prior | 30 → 29 | 33 → 23 | 26 → 29 | 31 → 88 | 8.98 → 5.53 (−38%) | 7.76 → 4.52 (−42%) |
| oracle | 21 → 4 | 21 → 21 | 14 → 17 | 77 → 106 | 13.48 → 7.17 (−47%) | 11.88 → 5.94 (−50%) |
| oracle_pin | 13 → 1 | 15 → 16 | 21 → 14 | 111 → 102 | 17.38 → 7.96 (−54%) | 15.52 → 6.67 (−57%) |

- Text on text: mostly a port name over a device or marker name (ag-1077 rules `Outn` over `Msw1`, ag-1211 rules
  VCONT3 over M6, ag-2455 Cm2 over the VT label). drawcheck's "no overlapping labels" (s6, checklist item 8) does
  not see these: item 8 is open in every arm.
- Label text on a device symbol roughly triples with the s3 label policy in the plan-free arms (32 → 88, complex
  20 → 69); compaction adds none (it keeps texts as obstacles).
- The harness area overstates compaction's gain by about 3 points; the ranking of the steps does not change. The
  plan-free arms are below the official area (harness 4.9 / 5.3 against 7.1 overall, dev_confirm90); `--area-rule fall` is now
  capped at "no rise" for such a group. Not done: net labels placed with the xschem text box (realize still uses the
  draw.io label box unless `text_clear`).

### F14: rail port glyphs
`engine_gate.py ports runs/gate/s0_confirm runs/gate/rf_confirm_293a`: floating rail glyphs 155 → 155 (rules,
prior), 155 → 157 (oracle arms) in 90 pairs; the official drawings draw none. `ports` now prints them as an open
checklist failure (item 3); the exit code still counts signal ports only. Placing a rail port at its marker or on the
rail (spec C4(c)) is not done.

### F16: the spec's complex-tier targets

| arm | target (spec §3) | dev_probe30 (`rf_probe_293a`) | dev_confirm90 (`rf_confirm_293a`) | met |
|---|---|---|---|---|
| rules | ~60 bends, ~7 crossings | 71.6 bends, 10.4 crossings, area 6.1 | 71.3, 10.0, area 5.6 | no |
| prior | ~60 bends, ~7 crossings | 69.9, 11.2, area 7.1 | 68.5, 9.9, area 6.3 | no |
| oracle | ~45 bends, ~4 crossings, area ≤ 10 | 40.1, 3.8, area 9.5 | 44.0, 5.3, area 8.6 | probe yes; confirm: bends and area yes, crossings no |
| oracle_pin | (as oracle) | 39.9, 3.8, area 10.2 | 37.8, 4.2, area 10.5 | bends yes, crossings near, area no |
| official | – | 24.3, 1.9, area 7.3 | 18.9, 3.3, area 7.5 | – |

### F17: the xschem gate on every dev_confirm90 drawing at HEAD
`run7.py --root runs/xs_rf` (Session: xschem saves, reopens and netlists twice; name-bound compare and isomorphism;
stable sha) on all 90 dev_confirm90 pairs in the four arms at `293a7e5f` (clean tree):

| arm | staged | deliverable | named_ok | isomorphic | stable | DF-X of the saved file = engine gate's | rung = engine gate's |
|---|---|---|---|---|---|---|---|
| rules | 90 (60 non-probe, 21 hierarchical) | 89 | 89 | 90 | 90 | 90 | 90 |
| prior | 90 | 89 | 89 | 90 | 90 | 90 | 90 |
| oracle | 90 | 89 | 89 | 90 | 90 | 90 | 90 |
| oracle_pin | 90 | 89 | 89 | 90 | 90 | 90 | 90 |

- **356 of 360 deliverable.** The four failures are one pair, lt_Notch_and_band_suppress_filters, in every arm
  (F6, a value the xschem save does not keep; not a drawing problem).
- Every saved drawing reads back with the engine gate's DF-X and rung, so the Session drew exactly the drawings the
  gate measured (`rf_confirm_293a`, identical to `review_gate` and `s7_confirm`).

### Gate of the review-fix commits (`runs/gate/rf_probe_293a`, `runs/gate/rf_confirm_293a`; `--targets none --area-rule noise`)
- Against `runs/gate/s8_probe` (the drawings of the last commit before the fixes): **PASS**, 0 of 120 drawings changed.
- Against `runs/gate/s6_probe` (the last step accepted with a drawing change, as every step since s6 was gated):
  every check of the gate as it stood passes (s7's committed comparison again); the labels check added by F11 fails
  rules and prior (overall 4.5 → 4.7 / 4.8 → 5.2, complex 11.2 → 11.7 / 12.2 → 13.3), entirely through ag-2533 (s7).
- dev_confirm90 against `runs/gate/s6_confirm` with `--split dev_probe30`: the other 60 pass in every arm; all 90:
  only prior labels (complex 8.9 → 9.3, ag-2533).
- Tests: `python3 -m pytest tests/round7 -q` at `293a7e5f`: 602 passed, 1 xfailed.

### Open items after the review fixes
- C1's crossing regression on the other 60 (oracle +7%, oracle_pin +5% since s0) stays in the defaults; `label_pitch:
  "keep"` removes the rollback part of it per plan but labels per pin. C9 (labels per cluster, with compaction that
  treats a cluster's wire like a label stub) is the fix both need.
- The labels check fails rules / prior on ag-2533 (s7) against `s6_probe`, and prior (complex) on dev_confirm90.
- Checklist items 1, 2, 3, 5 and 8 are open for the plan-free arms (F12-F14); item 3 also for the oracle arms.
- lt_Notch_and_band_suppress_filters: not deliverable in any arm (F6).

### Proposed house-rule text (review fixes)
Not applied (`knowledge/*` changes once, in a later batch):
- "`label_pitch: \"keep\"`: when the drawing must keep your label_nets as labels even where the tightest pitch has no
  room for one label per pin. The drawing gets more labels; leave it out when a net may be drawn as a wire."
- "A net in `rails` is drawn with supply / ground markers: do not also list it in wire_nets, label_nets or port_side."
