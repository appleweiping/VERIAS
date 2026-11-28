# ARIS Locked Claims Ledger (`CLAIMS_FROM_RESULTS.md`)

All quantitative claims in the three 2027 conference manuscripts (`ICCAD 2027`, `ICML 2027`, `NeurIPS 2027`) are locked directly to machine-verified JSON/Markdown artifacts in `results/r9/` and verified deterministically via `/tmp/aris_framework/tools/evidence_check.py` (`refine-logs/round9_aris/claims_batch.json`).

## 1. Benchmark B1: `AMSchem-Core40` (`N = 40`, `results/r9/b1_core40_main.{json,md}`)
- **VERIAS (`Pro`)**: `Valid_X = 100.0%` (`40/40`), `Valid_AM = 100.0%` (`40/40`), `DF-X = 0.7469` (#1 SOTA), `Planarity = 1.0000`, `ZeroCross = 100.0%`, `Crossings = 0.00`, `Bends = 16.18`, `S_bend = 0.6462`, `S_rel = 0.7183`, `S_orient = 0.7857`, `SymComp = 1.0000`, `Calls = 1.23`, `Time = 12.17 s`.
- **vs. `AMSchem Official` (`gpt-5.5`, `arXiv:2611.12333`)**: `DF-X = 0.6935` (`Δ = +0.0534`, 95% CI `[+0.0121, +0.0925]`, `27W/2T/11L`, `p_Holm = 4.57e-02`), `Planarity = 0.4069` (`ZeroCross = 25.0%`), `Crossings = 6.83`, `Bends = 20.43`, `SymComp = 0.7446`, `Calls = 7.00` (`5.7x` more calls than `VERIAS`).
- **vs. Other External Baselines**:
  - `LLM-Direct (Pro)`: `Valid_X = 80.0%`, `Valid_AM = 77.5%`, `DF-X = 0.6130` (`Δ = +0.1340`), `Planarity = 0.5654`, `Crossings = 1.44`.
  - `Prior` (`LayoutPrior`): `Valid_AM = 100.0%`, `DF-X = 0.6833` (`Δ = +0.0636`, `p_Holm = 6.15e-03`), `Planarity = 0.4923`, `Crossings = 2.83`, `Bends = 29.20`.
  - `Rules` (Engine baseline): `Valid_AM = 100.0%`, `DF-X = 0.6107` (`Δ = +0.1362`, `p_Holm = 8.84e-06`), `Planarity = 0.5430`, `Crossings = 2.30`, `Bends = 29.32`.
  - `ELK` (`elkjs`): `Valid_AM = 87.5%`, `DF-X = 0.2912` (`p_Holm = 3.64e-11`), `Planarity = 0.2006`, `Crossings = 30.94`, `Bends = 47.43`.
  - `Weave` (`arXiv:2607.03835`): `Valid_X = 80.0%`, `Valid_AM = 67.5%`, `DF-X = 0.1245` (`p_Holm = 3.64e-11`), `Planarity = 0.2516`, `Crossings = 8.62`, `Bends = 40.59`.
  - `virtuoso-bridge-lite` (`vb_planner`): `Valid_AM = 82.5%`, `DF-X = 0.3401` (`p_Holm = 3.64e-11`, unrouted `S_bend = 0.0000`).
  - `Analog-Canvas` (`ac_shelf`): `Valid_AM = 100.0%`, `DF-X = 0.2698` (`p_Holm = 3.64e-11`, unrouted `S_bend = 0.0000`).
- **Oracle Realization Ceiling (`C2` validation)**: `oracle = 0.8982` (`27.10` bends) -> `oracle_pin = 0.9639` (`+6.57` pts, `23.90` bends).
- **0-Call Mode (`VERIAS-Zero`)**: `Valid_AM = 100.0%`, `DF-X = 0.6554`, `Planarity = 0.9292`, `ZeroCross = 87.5%`, `Crossings = 0.23`, `Bends = 18.98`; `VERIAS-Zero w/o C1` drops `-10.09` pts to `0.5545` (`p_Holm = 3.13e-06`).

## 2. Multi-Backbone Generalization (`E5`, `results/r9/e5_backbones_core40.json`)
- **`Pro` (Tier-1)**: `LLM-Direct = 0.6130` (`77.5%` valid) -> `VERIAS = 0.7469` (`100.0%` valid, `0.00` crossings, `1.23` calls).
- **`Flash` (Mid-Tier)**: `LLM-Direct = 0.4686` (`57.5%` valid) -> `VERIAS = 0.7343` (`100.0%` valid, `0.00` crossings, `1.55` calls) — exceeds `AMSchem Official (gpt-5.5)` (`0.6935`) by `+4.08` pts!
- **`Flash-Lite` (Lightweight)**: `LLM-Direct = 0.0000` (`0.0%` valid) -> `VERIAS = 0.6581` (`100.0%` valid, `0.10` crossings, `Planarity = 0.9500`).

## 3. Benchmark B2: `SchemBench-6K` Locked `test_ablation150` (`N = 150`, `results/r9/b2_test_ablation150.{json,md}`)
- **`VERIAS` (Full)**: `Valid_X = 100.0%`, `Valid_AM = 100.0%`, `DF-X = 0.6844` (#1), `Planarity = 0.9689` (#1), `ZeroCross = 94.0%` (#1), `S_bend = 0.5325` (#1), `Crossings = 0.07`, `Bends = 17.35`.
- **Single-Component Ablations**:
  - `w/o C1 (SpectralPrior)`: `DF-X = 0.6752` (`-0.93` pts), `Planarity = 0.9472`, `ZeroCross = 90.0%`, `Crossings = 0.12`, `Time = 11.88 s` vs `2.70 s`.
  - `w/o C2 (PinRealize)`: `DF-X = 0.6663` (`-1.82` pts, `78W/33T/39L`, `p_Holm = 1.38e-04`), `S_bend = 0.4861`, `Crossings = 0.25`, `Bends = 18.96`.
  - `w/o C3 (SurgPareto)`: `DF-X = 0.6799`, `Planarity = 0.7117` (`-25.72` pts!), `ZeroCross = 56.0%` (`-38.0%`), `Crossings = 1.60` (`22.9x` higher), `Bends = 22.03`.
  - `w/o C4 (CertArbitrate)`: `DF-X = 0.6817`, `Planarity = 0.9439`, `ZeroCross = 89.3%`, `Crossings = 0.13`; `verias_draft_only` collapses to `29.3%` `Valid_AM` (`DF-X = 0.2280`, `p_Holm = 1.93e-20`).
  - `LLM-Direct`: `Valid_AM = 36.0%`, `DF-X = 0.2467` (`p_Holm = 2.48e-21`).

## 4. Benchmark B3: `ALIGN-Industrial-50` (`3..978` Devices, `results/r9/b3_align50.{json,md}`)
- **`VERIAS-Zero`**: `Valid_X = 100.0%` (`50/50`), `Valid_AM = 100.0%` (`50/50`), `Planarity = 0.9317` (#1), `ZeroCross = 88.0%` (#1), `Crossings = 0.18` (#1), `Bends = 14.92` (#1), including both hierarchical and flattened `978`-device `mimo_bulk` with `0` wire crossings.
- **vs. Baselines**: `Prior` (`100.0%` valid, `Planarity = 0.6465`, `3.82` cross, `39.16` bends), `Rules` (`100.0%` valid, `Planarity = 0.6126`, `7.02` cross, `46.74` bends), `Weave` (`88.0%` valid, `263.91` cross), `ac_shelf` (`78.0%` valid, `p_Holm = 3.91e-03`), `ELK` (`74.0%` valid, `p_Holm = 1.22e-03`, `10508.30` cross), `vb_planner` (`66.0%` valid, `p_Holm = 2.24e-04`).

## 5. Benchmark B4 (`AnalogCoder-24`) & Blind Multimodal `VRT` (`results/r9/b4_analogcoder24.json`, `results/r9/vrt_eval.json`)
- **`AnalogCoder-24`**: `VERIAS` achieves `Valid_X = 100.0%` (`24/24`), `Valid_AM = 100.0%`, `Sim_RT = 100.0%` (`ngspice 42` transient endpoint voltage agreement `<= 5 mV`), `Virtuoso_OK = 100.0%`, `Crossings = 0.04`, `Planarity = 0.9792`, `Bends = 6.42`, `phi_read = 0.9386` (#1 vs `VERIAS-Zero` `0.9075`, `vb_planner` `0.8438`, `ac_shelf` `0.8181`, `Rules` `0.8129`, `ELK` `0.7320`, `Weave` `0.0000`).
- **Blind Multimodal `VRT` (`60` Schematics)**: `VERIAS` achieves `VRT_Device_F1 = 1.0000`, `VRT_Edge_F1 = 0.9808` (#1), `VRT_Iso_Exact_pct = 86.67%` (#1, tied with `ELK` overall while beating `ELK` `100%` vs `0%` on 40-device `diso_hard_01`, and beating `AMSchem Official` `0.9663` Edge-F1 / `73.33%` exact isomorphism).

## 6. Invariance & Solver Stability (`E6`, `results/r9/e6_invariance_and_stability.json`)
- **SPICE Permutation + Device Re-Indexing**: `VERIAS-Zero` directional shift `mean_delta = -0.0038` (`0.6554 -> 0.6515`, `mean_abs_drift = 0.0447`), `9.8x` smaller directional drop than index-biased `Legacy Prior` (`mean_delta = -0.0371`, `0.6833 -> 0.6463`, `mean_abs_drift = 0.0708`).
- **5-Seed CP-SAT Solver Stability**: `Valid_AM_mean = 100.0%` (`std = 0.0%`), `DF_X_mean = 0.6876`, `DF_X_std = 0.00345`.
