# VERIAS: Verifier-Guided Editor-Native Realization for Isomorphic Analog Schematics

[![Project Page](https://img.shields.io/badge/Project%20Page-Interactive%20Workbench-7A0019.svg)](https://appleweiping.github.io/VERIAS/)
[![Paper PDF](https://img.shields.io/badge/Paper-Preprint%20PDF-B31B1B.svg)](https://appleweiping.github.io/VERIAS/downloads/VERIAS_preprint.pdf)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![EDA: xschem 3.4.4](https://img.shields.io/badge/EDA-xschem%203.4.4-0072B2.svg)](https://xschem.sourceforge.io/)
[![Simulator: ngspice 42](https://img.shields.io/badge/Simulator-ngspice%2042-009E73.svg)](https://ngspice.sourceforge.io/)

**[Weiping Yan](https://appleweiping.github.io/)<sup>1,2</sup>** (`yan00944@umn.edu`) · **[Subhadip Ghosh](https://scholar.google.com/citations?user=5GcwJb8AAAAJ)<sup>2,\*</sup>** (`ghosh211@umn.edu`) · **[Sachin S. Sapatnekar](https://cse.umn.edu/ece/sachin-sapatnekar)<sup>2,\*</sup>** (`sachin@umn.edu`)  
<sup>1</sup>Department of Computer Science and Engineering, University of Minnesota, Twin Cities  
<sup>2</sup>Department of Electrical and Computer Engineering, University of Minnesota, Twin Cities  
<sup>\*</sup>Corresponding authors · **[Interactive Project Page & All-40 Workbench](https://appleweiping.github.io/VERIAS/)** · **[Preprint PDF](https://appleweiping.github.io/VERIAS/downloads/VERIAS_preprint.pdf)** · **[Supplementary PDF](https://appleweiping.github.io/VERIAS/downloads/VERIAS_supplementary.pdf)** · **[40 Certified `.sch` Bundle (`.zip`)](https://appleweiping.github.io/VERIAS/downloads/VERIAS_Core40_Certified_Schematics.zip)**

**VERIAS** is an end-to-end neuro-symbolic Electronic Design Automation (EDA) framework that translates raw transistor-level and hierarchical SPICE netlists (`.sp` / `.cir`) into human-readable, LVS-certified, simulation-ready analog circuit schematics in native [`xschem`](https://xschem.sourceforge.io/) format (`.sch`), with closed-loop electrical verification in [`ngspice 42`](https://ngspice.sourceforge.io/) and SKILL export handoff for Cadence Virtuoso.

<p align="center">
  <img src="paper/figures/fig2_verias_framework.png" width="96%" alt="VERIAS Framework Architecture"/>
</p>

---

## Key Capabilities & Architectural Components

Unlike layered graph-drawing heuristics (which fracture vertical supply-to-ground current flow and explode wire crossings on dense arrays) or unverified LLM/JSON intermediate representations (which suffer from SPICE card-order sensitivity, pin-level dogleg bends, and detachment from native simulation loops), **VERIAS** decouples *semantic motif reasoning* from *certified physical pin realization* through four tightly coupled components:

1. **`C1` — Equivariant Spectral Topology Prior (`src/n2s/spectral_prior.py`)**:
   - Sign-canonicalized normalized circuit Laplacian eigenmaps ($K=8$) oriented against topological supply-to-ground rail potential, combined with 3-round Weisfeiler–Leman (WL) structural node hashes and analog motif indicators.
   - Provably equivariant under antisymmetric pair scoring to SPICE card shuffling and device re-indexing (`9.8x` lower directional drift on `Core40` than index-biased priors; net-label head held-out `ROC-AUC = 0.9831`).
2. **`C2` — Symmetry-Constrained CP-SAT & Sub-Slot Pin-Track Realization (`src/n2s/place.py`, `src/n2s/pinplace.py`, `src/n2s/realize.py`, `src/n2s/route.py`)**:
   - Integer slot optimization enforcing exact $Z_2$ differential mirror reflection (`c_a + c_b = 2 * c_axis`) with Louvain modularity 2D island tiling scaling in `O(N log N)` up to **978 devices**.
   - **Sub-slot `10 px` pin-track alignment** shifts symbol anchors within collision-safe envelopes to align asymmetric MOSFET/BJT/passive terminals onto shared Manhattan tracks, lifting the `Core40` oracle realization ceiling from `0.8982` to **`0.9639` (`+6.57` pts)**.
3. **`C3` — Crossing-Eliminating Surgical Pareto Search (`src/n2s/surgical.py`)**:
   - Verifier-in-the-loop discrete Pareto neighborhood optimization over multi-crossing trunk-to-label promotion, $Z_2$-equivariant column/mirror transpositions, and collinear port re-hanging, reducing pre-arbitration crossings by **`45x`** on `Core40` and **`11.2x`** on `SchemBench-6K`.
4. **`C4` — Dual-Trajectory Certified Arbitration (`src/n2s/verias.py`, `src/n2s/verify.py`, `src/n2s/drawcheck.py`)**:
   - Arbitrates across native LLM drafts, topology-extracted pin-surgical realizations, and the zero-LLM-call **`VERIAS-Zero`** floor behind a mandatory dual-pass `xschem 3.4.4` re-save + SPICE re-netlisting + VF2/named graph-isomorphism LVS + 2D segment-bucketed zero-overlap gate.

---

## Headline Experimental Results

Evaluated across **4 benchmarks (`6,409` circuits spanning `1..978` devices)**, **8 external baselines**, and **3 foundation model tiers (`Pro`, `Flash`, `Flash-Lite`) plus zero-call `VERIAS-Zero`**:

### 1. B1: `AMSchem-Core40` (`N = 40`, Head-to-Head vs. Official `AMSchem` `arXiv:2611.12333`)

| Method | Valid_X % | Valid_AM % | DF-X | Planarity | ZeroCross % | SymComp | Crossings | Bends | LLM Calls | p_Holm vs. VERIAS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Analog-Canvas (`ac_shelf`) | 100.0 | 100.0 | 0.2698 | 1.0000* | 100.0* | 0.6979 | 0.00* | 0.00* | 0.00 | 3.64e-11 |
| virtuoso-bridge (`vb_planner`) | 82.5 | 82.5 | 0.3401 | 0.8250* | 82.5* | 0.7421 | 0.00* | 0.00* | 0.00 | 3.64e-11 |
| Weave CLI (`arXiv:2607.03835`) | 80.0 | 67.5 | 0.1245 | 0.2516 | 12.5 | — | 8.62 | 40.59 | 0.00 | 3.64e-11 |
| ELK (`elkjs`) | 87.5 | 87.5 | 0.2912 | 0.2006 | 12.5 | 0.7405 | 30.94 | 47.43 | 0.00 | 3.64e-11 |
| Rules Engine | 100.0 | 100.0 | 0.6107 | 0.5430 | 32.5 | 0.8332 | 2.30 | 29.32 | 0.00 | 8.84e-06 |
| Legacy Prior | 100.0 | 100.0 | 0.6833 | 0.4923 | 27.5 | 0.8526 | 2.83 | 29.20 | 0.00 | 6.15e-03 |
| LLM-Direct (`Pro`) | 80.0 | 77.5 | 0.6130 | 0.5654 | 47.5 | 0.8526 | 1.44 | 19.50 | 1.48 | 2.19e-01 |
| AMSchem Official (`gpt-5.5`) | 100.0 | 100.0 | 0.6935 | 0.4069 | 25.0 | 0.7446 | 6.83 | 20.43 | 7.00 | 4.57e-02 |
| **VERIAS-Zero (Ours, 0 calls)** | **100.0** | **100.0** | 0.6554 | 0.9292 | 87.5 | 0.9455 | 0.23 | 18.98 | **0.00** | 5.06e-03 |
| **VERIAS (Ours, `Flash`)** | **100.0** | **100.0** | 0.7343 | **1.0000** | **100.0** | **1.0000** | **0.00** | **15.33** | 1.55 | 3.52e-01 |
| **VERIAS (Ours, `Pro`)** | **100.0** | **100.0** | **0.7469** | **1.0000** | **100.0** | **1.0000** | **0.00** | 16.18 | 1.23 | — |

*\*Unrouted net-label-only placements (`0%` copper wire routing, `S_bend = 0.0000`).*

### 2. Multi-Benchmark Summary (`B2 SchemBench-6K`, `B3 ALIGN-50`, `B4 AnalogCoder-24`, & `Blind VRT`)
- **`B2 SchemBench-6K` Locked `test_ablation150` (`N = 150`, `2,250` runs)**: `VERIAS` ranks #1 across `Valid_AM` (**`100.0%`**), `DF-X` (**`0.6844`**), `Planarity` (**`0.9689`**), `ZeroCross` (**`94.0%`**), and `S_bend` (**`0.5325`**), outperforming `LLM-Direct` (`0.2467`, `36.0%` valid, `p_Holm = 2.48e-21`) and every single-component ablation (`w/o C2`: `p_Holm = 1.38e-04`; `w/o C3`: Planarity drops `-25.72` pts, `p = 3.12e-12`).
- **`B3 ALIGN-Industrial-50` (`3..978` devices, hierarchical & flattened)**: `VERIAS-Zero` achieves **`100.0%` (`50/50`)** certified overlap-free validity—including both hierarchical and flattened **978-device `mimo_bulk`** with **`0` wire crossings**—at **`0.9317` Planarity** (`0.18` mean crossings, `14.92` bends) vs. `ELK` (`74.0%` valid, `10,508.3` crossings) and `virtuoso-bridge` (`66.0%` valid).
- **`B4 AnalogCoder-24` Closed-Loop Simulation & Virtuoso Handoff**: `VERIAS` achieves **`100.0%` (`24/24`)** `ngspice 42` transient/DC waveform round-trip equivalence (`<= 5 mV`), **`100.0%`** Virtuoso SKILL preflight compliance, `0.04` crossings, and **`0.9386`** readability (`phi_read`).
- **Blind Multimodal Visual Round-Trip (`VRT`, 60 Schematics)**: `VERIAS` achieves **`1.0000` Device-F1** and **`0.9808` Edge-F1** (`86.67%` exact topological graph recovery) vs. `AMSchem Official` (`0.9663` Edge-F1, `73.33%` exact recovery).

---

## Repository Structure

```text
├── src/n2s/                     # Core VERIAS synthesis, routing, and verification library
│   ├── spectral_prior.py        # C1: Equivariant Laplacian spectral & WL topology prior
│   ├── place.py                 # C2: Z2 symmetry-constrained CP-SAT & modularity island tiling
│   ├── pinplace.py              # C2: 10px sub-slot pin-track collinearity optimizer
│   ├── realize.py               # C2: Editor-native xschem symbol & label realization
│   ├── route.py                 # C2: Obstacle- and text-clearing negotiated A* corridor router
│   ├── surgical.py              # C3: Crossing-eliminating discrete Pareto local search
│   ├── verias.py                # C4: Dual-trajectory certified arbitration engine
│   ├── verify.py                # Dual-pass xschem re-netlisting & bounded VF2/named LVS verifier
│   ├── drawcheck.py             # 2D segment-bucketed physical overlap & crossing analyzer
│   ├── io/                      # SPICE, hierarchical xschem, and Virtuoso SKILL exporters
│   └── baselines/               # Wrappers for AMSchem, ELK, Weave, virtuoso-bridge, Analog-Canvas
├── scripts/r9/                  # End-to-end training, evaluation, statistics, and plotting suite
├── models/r9/                   # Trained C1 spectral prior checkpoints (dev-only provenance)
├── results/r9/                  # Machine-readable JSON & Markdown tables for all experiments
└── paper/                       # Camera-ready/review LaTeX sources & vector figures
    ├── figures/                 # Type-42 PDF + 300-DPI PNG figures (Figs. 1–6)
    ├── references.bib           # Verified BibTeX bibliography
    ├── iccad2027/               # IEEE/ACM ICCAD 2027 manuscript + supplementary material
    ├── icml2027/                # ICML 2027 manuscript
    └── neurips2027/             # NeurIPS 2027 manuscript + NeurIPS Paper Checklist
```

---

## Quick Start & Reproducibility

### Requirements
- Linux / macOS with Python `>= 3.11`, `xschem >= 3.4.4`, `ngspice >= 42`, and Node.js (`>= 20`, for `elkjs` / `weave` baselines).
- Python packages: `numpy`, `scipy`, `scikit-learn`, `networkx`, `ortools`, `matplotlib`, `Pillow`.

### Reproducing All Benchmarks & Figures

```bash
# 1. Train Component C1 (Equivariant Spectral Prior) strictly on SchemBench-6K dev split
python3 scripts/r9/train_spectral_prior.py

# 2. Evaluate & analyze Benchmark B1 (AMSchem-Core40, all 21 arms + tier breakdown)
python3 scripts/r9/run_verias_bench.py --split core40 --jobs 2
python3 scripts/r9/analyze_r9.py --split core40

# 3. Evaluate & analyze Benchmark B2 (SchemBench-6K locked test_ablation150, 15 arms)
python3 scripts/r9/run_verias_bench.py --split test --subset test_ablation --jobs 2
python3 scripts/r9/analyze_r9.py --split test --subset test_ablation

# 4. Evaluate & analyze Benchmark B3 (ALIGN-Industrial-50, 3..978 devices)
python3 scripts/r9/run_verias_bench.py --split align --jobs 2
python3 scripts/r9/analyze_r9.py --split align

# 5. Evaluate Benchmark B4 (AnalogCoder-24 closed-loop ngspice 42 + Virtuoso SKILL)
python3 scripts/r9/run_analogcoder24.py

# 6. Run E2–E6 Diagnostics (Mechanism, Scaling, Backbones, Invariance & 5-Seed Stability) & Blind VRT
python3 scripts/r9/run_experiments_e2_e6.py --mode all --jobs 2
python3 scripts/r9/run_vrt_eval.py --mode eval

# 7. Regenerate all publication figures (Figs. 1, 3, 4, 5, 6)
python3 scripts/r9/plot_figures_r9.py
```

---

## Citation

```bibtex
@article{yan2027verias,
  author    = {Weiping Yan and Subhadip Ghosh and Sachin S. Sapatnekar},
  title     = {{VERIAS}: Verifier-Guided Editor-Native Realization for Isomorphic Analog Schematics},
  journal   = {Preprint},
  year      = {2027},
  note      = {University of Minnesota, Twin Cities. Project page: \url{https://appleweiping.github.io/VERIAS/}},
  url       = {https://github.com/appleweiping/VERIAS}
}
```

---

## License

Released under the MIT License for academic and open-source EDA research. External benchmarks and tools (`AMSchem`, `ALIGN`, `AnalogCoder`, `xschem`, `ngspice`, `OR-Tools`, `ELK`) retain their respective open-source licenses as credited in `paper/references.bib`.
