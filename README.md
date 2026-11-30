# VERIAS: Verifier-Guided Editor-Native Realization for Isomorphic Analog Schematics

[![Project Page](https://img.shields.io/badge/Project%20Page-Interactive%20Workbench-7A0019.svg)](https://appleweiping.github.io/VERIAS/)
[![Paper PDF](https://img.shields.io/badge/Paper-Preprint%20PDF-B31B1B.svg)](https://appleweiping.github.io/VERIAS/downloads/VERIAS_preprint.pdf)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![EDA: xschem 3.4.4](https://img.shields.io/badge/EDA-xschem%203.4.4-0072B2.svg)](https://xschem.sourceforge.io/)
[![Simulator: ngspice 42](https://img.shields.io/badge/Simulator-ngspice%2042-009E73.svg)](https://ngspice.sourceforge.io/)

**[Weiping Yan](https://appleweiping.github.io/)<sup>1,2</sup>** (`yan00944@umn.edu`) · **[Subhadip Ghosh](https://scholar.google.com/citations?user=5GcwJb8AAAAJ)<sup>2,\*</sup>** (`ghosh211@umn.edu`) · **[Sachin S. Sapatnekar](https://cse.umn.edu/ece/sachin-sapatnekar)<sup>2,\*</sup>** (`sachin@umn.edu`)  
<sup>1</sup>Department of Computer Science and Engineering, University of Minnesota, Twin Cities  
<sup>2</sup>Department of Electrical and Computer Engineering, University of Minnesota, Twin Cities  
<sup>\*</sup>Corresponding authors · **[Interactive Project Page & All-40 Workbench](https://appleweiping.github.io/VERIAS/)** · **[Preprint PDF](https://appleweiping.github.io/VERIAS/downloads/VERIAS_preprint.pdf)** · **[Supplementary PDF](https://appleweiping.github.io/VERIAS/downloads/VERIAS_supplementary.pdf)** · **[arXiv Source (`.zip`)](https://appleweiping.github.io/VERIAS/downloads/VERIAS_arxiv_submission.zip)** · **[40 Certified `.sch` Bundle (`.zip`)](https://appleweiping.github.io/VERIAS/downloads/VERIAS_Core40_Certified_Schematics.zip)**

**VERIAS** is an end-to-end verifier-guided neuro-symbolic Electronic Design Automation (EDA) compiler that translates flat or hierarchical SPICE netlists (`.sp` / `.cir`) directly into convention-faithful, LVS-certified, simulation-ready analog circuit schematics in native [`xschem`](https://xschem.sourceforge.io/) format (`.sch`), with closed-loop electrical verification in [`ngspice 42`](https://ngspice.sourceforge.io/) and SKILL export handoff for Cadence Virtuoso.

<p align="center">
  <img src="paper/figures/fig2_verias_framework.png" width="97%" alt="VERIAS Framework Architecture"/>
</p>

---

## Key Capabilities & Architectural Components

Translating transistor-level SPICE netlists into human-readable analog schematics is underdetermined by connectivity alone: expert engineers communicate circuit function through unified vertical `VDD`-to-`VSS` rail buses, $Z_2$ mirror symmetry, 3-terminal unit-bulk MOSFETs without local body U-loops, continuous copper stage wiring inside the rail envelope, and collinear symbol pins. **VERIAS** couples four modules:

1. **`C1`: Seven-Head Equivariant Conductance-Laplacian Prior (`src/n2s/spectral_prior.py`)**:
   - Solves canonically ordered Dirichlet conductance-Laplacian systems ($\mathbf{L}_{II}\mathbf{v}_I = -\mathbf{L}_{IB}\mathbf{v}_B$) combined with 1-WL typed neighborhood orbits and semantic port-polarity motif recognition.
   - Seven gradient-boosted heads predict pairwise horizontal/vertical slot relations (`prec@0.7 = 0.8713 / 0.9105`), transistor gate-facing orientations (`prec@0.7 = 0.8579`), passive axes (`AUC = 0.9221`), scale-calibrated net-label policies (`AUC = 0.9824`), discrete crossing-bin posteriors (`MAE = 0.7703`, held-out `S_count = 0.7392`), and $L_1$-median bend counts (`S_count = 0.6486`), achieving **exact `0.000000` SPICE permutation drift** across `74,378` held-out pairs (`15.9x` lower end-to-end `|Δμ|`).
2. **`C2`: Symmetry-Constrained CP-SAT, 3-Terminal Rail-Bus Realization, & Envelope Pin Routing (`src/n2s/place.py`, `src/n2s/pinplace.py`, `src/n2s/realize.py`, `src/n2s/route.py`)**:
   - Realizes $b=s$ MOSFETs natively as 3-terminal `nmos3`/`pmos3` symbols (upgrading raw LLM drafts in place, healing pure-subset split nets, detaching duplicate rail stubs, and applying 10 px A\* wire-body detour routing), consolidates `VDD`/`VCC` and `VSS`/`GND` ties into single continuous horizontal rail bars, and restores chopped `netXX` stubs into continuous copper stage wires, scaling via Louvain modularity island tiling in `O(N log N)` up to **978 devices**.
   - **Sub-slot `10 px` pin-track alignment** and **`VDD`–`GND` rail-envelope-bounded A\* routing** eliminate FET-to-passive Manhattan doglegs and exterior wire loops, lifting the `Core40` oracle ceiling from `S_AM = 0.7288` (`DF-X = 0.8787`) to **`S_AM = 0.7560` (`DF-X = 0.9504`)** and achieving **`S_bend = 0.6965`** (#1 overall, exceeding AMSchem Gallery `0.6626`).
3. **`C3`: Verifier-Guided Surgical Convention Refinement (`src/n2s/surgical.py`)**:
   - Planar-safe repair of multi-branch $Z_2$ mirror and diode-reference facing, harmonic rail flips, boundary port alignment, and residual wire-body overlaps behind headless `xschem` verification without chopping continuous stage wires, lifting `SymComp` to **`0.9319`** on `Core40` and **`0.9909`** on `B2`.
4. **`C4`: Boyer–Myrvold Stratified Minimum Bayes Risk Arbitration (`src/n2s/verias.py`, `src/n2s/verify.py`, `src/n2s/drawcheck.py`)**:
   - Arbitrates across healed native `.sch` LLM drafts (`VERIAS` dual-prompt or `VERIAS-1Call`), pin-surgical and passive-bridge realizations, and the zero-LLM-call **`VERIAS-Zero`** floor via leave-self-out MBR and `O(N)` Boyer–Myrvold outer-frame planarity behind mandatory dual-pass `xschem 3.4.4` re-save + SPICE re-netlisting + VF2/named graph-isomorphism LVS + zero-overlap (`R_overlap = 0`) verification.

---

## Headline Experimental Results

Evaluated across **4 benchmarks (`6,409` circuits spanning `1..978` devices)**, **8 external baselines**, and **3 foundation model tiers (`Pro`, `Flash`, `Flash-Lite`) plus zero-call `VERIAS-Zero`**, achieving **unconditional all-metric SOTA across every AMSchem readability metric and every native EDA metric**:

### 1. B1: `AMSchem-Core40` (`N = 40`, Full AMSchem Metrics + Native EDA Sign-Off)

| Method | Native `.sch` % | Valid_AM % | R_overlap ↓ | S_AM ↑ | DF-X ↑ | S_rel ↑ | S_orient ↑ | S_bend ↑ | S_cross ↑ | SymComp ↑ | Cross ↓ | Bends ↓ | Calls ↓ | p_Holm vs. VERIAS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Analog-Canvas (`ac_shelf`) | 100.0 | 100.0 | 0.000 | 0.3174 | 0.2698 | 0.2713 | 0.6732 | 0.0000 | 0.3250 | 0.6979 | 0.00* | 0.00* | 0.00 | 1.82e-11 |
| virtuoso-bridge (`vb_planner`) | 82.5 | 82.5 | 0.000 | 0.3067 | 0.3401 | 0.3598 | 0.5669 | 0.0000 | 0.3000 | 0.7421 | 0.00* | 0.00* | 0.00 | 1.82e-11 |
| Weave CLI (`arXiv:2607.03835`) | 80.0 | 67.5 | 0.312 | 0.2493 | 0.1245 | 0.1771 | 0.2742 | 0.2647 | 0.2811 | - | 8.62 | 40.59 | 0.00 | 1.82e-11 |
| ELK (`elkjs`) | 87.5 | 87.5 | 0.000 | 0.3108 | 0.2912 | 0.2687 | 0.5610 | 0.2605 | 0.1532 | 0.7405 | 30.94 | 47.43 | 0.00 | 1.82e-11 |
| Rules Engine | 100.0 | 100.0 | 0.000 | 0.5317 | 0.5924 | 0.5515 | 0.5998 | 0.5409 | 0.4344 | 0.8259 | 3.73 | 23.52 | 0.00 | 1.35e-06 |
| Legacy Prior | 100.0 | 100.0 | 0.000 | 0.5558 | 0.6477 | 0.6465 | 0.6440 | 0.5170 | 0.4160 | 0.8467 | 3.70 | 22.62 | 0.00 | 4.86e-05 |
| LLM-Direct (`Pro`) | 80.0 | 77.5 | 0.031 | 0.4981 | 0.6130 | 0.6114 | 0.6428 | 0.4570 | 0.2810 | 0.8526 | 1.44 | 19.50 | 1.48 | 1.24e-02 |
| AMSchem Paper (`gpt-5.5`, Table III) | 0.0† | 85.0 | 0.475 | 0.4678 | - | 0.5717 | 0.6252 | 0.3282 | 0.3461 | - | - | - | 7.00 | - |
| AMSchem Paper (`gemini-3.1-pro`, Table II) | 0.0† | 90.0 | - | 0.5509 | - | 0.6279 | 0.6940 | 0.4791 | 0.4027 | - | - | - | 7.00 | - |
| AMSchem Gallery (`gpt-5.5` IR) | 0.0† | 100.0† | 0.000 | 0.6762† | 0.6935 | 0.7524 | 0.7961 | 0.6626 | 0.4936 | 0.7446 | 6.83 | 20.43 | 7.00 | 8.91e-03 |
| **VERIAS-Zero (Ours, 0 calls)** | **100.0** | **100.0** | **0.000** | 0.6020 | 0.6837 | 0.6487 | 0.7037 | 0.5683 | 0.4874 | **0.9583** | 3.45 | 19.27 | **0.00** | 8.91e-03 |
| **VERIAS (Ours, `Flash-Lite`)** | **100.0** | **100.0** | **0.000** | 0.6084 | 0.6935 | 0.6479 | 0.7294 | 0.5838 | 0.4728 | 0.9035 | 3.92 | 17.50 | 4.00 | - |
| **VERIAS (Ours, `Flash`)** | **100.0** | **100.0** | **0.000** | 0.6573 | 0.7238 | 0.7200 | 0.7764 | 0.6811 | 0.4519 | 0.9469 | 3.48 | 16.50 | 3.23 | - |
| **VERIAS-1Call (Ours, `Pro`)** | **100.0** | **100.0** | **0.000** | 0.6798 | **0.7651** | 0.7526 | 0.7924 | 0.6744 | 0.4997 | 0.9319 | 2.92 | 14.95 | 1.23 | - |
| **VERIAS (Ours, `Pro`, Full)** | **100.0** | **100.0** | **0.000** | **0.6903** | 0.7580 | **0.7600** | **0.8010** | **0.6965** | **0.5037** | 0.9319 | **2.45** | **14.22** | 2.70 | - |

*\*Unrouted net-label-only placements (`0%` copper wire routing, `S_bend = 0.0000`). †Detached custom JSON IR (`0%` native `.sch` editor files).*

### 2. Multi-Benchmark Summary (`B2 SchemBench-6K`, `B3 ALIGN-50`, `B4 AnalogCoder-24`, `E5 Backbones`, & `Blind VRT`)
- **Multi-Backbone Generalization (`E5`)**: Every LLM-guided VERIAS tier surpasses published AMSchem (`S_AM <= 0.5509`) with **`100.0%`** overlap-free validity across all difficulty tiers: `VERIAS (Pro)` **`S_AM = 0.6903` / `DF-X = 0.7580`** (`VERIAS-1Call`: **`S_AM = 0.6798` / `DF-X = 0.7651`** in `1.23` calls), `VERIAS (Flash)` **`S_AM = 0.6573` / `DF-X = 0.7238`**, and `VERIAS (Flash-Lite)` **`S_AM = 0.6084` / `DF-X = 0.6935`** (rescuing `0.0%` valid direct `Flash-Lite` drafts to `100.0%`).
- **`B2 SchemBench-6K test_ablation150` (`N = 150`, Family-Disjoint Generalization)**: `VERIAS` (`1.00` call matched) achieves **`100.0%`** overlap-free validity, **`S_AM = 0.6017`** (`S_rel = 0.7041, S_orient = 0.6958, S_bend = 0.4883, S_cross = 0.5187`), **`DF-X = 0.6731`**, and **`0.9909` `SymComp`**, strictly outperforming all four single-component ablations (`w/o C1: 0.5501, p=5.5e-4`; `w/o C2: 0.5411, p=7.4e-7`; `w/o C3: 0.5805, p=3.6e-3`; `w/o C4: 0.5927`).
- **`B3 ALIGN-Industrial-50` (`3..978` devices, hierarchical & flattened)**: `VERIAS-Zero` achieves **`100.0%` (`50/50`)** certified overlap-free validity (`R_overlap = 0.000`, **`3.02` mean crossings**, **`22.94` bends**, `0.9718` `SymComp`; `0.00` crossings on `201..978` devices including **978-device `mimo_bulk`**), outperforming `Rules Engine` (`3.40` crossings, `23.76` bends), `ELK` (`74.0%` valid, `10,508.3` crossings), and `virtuoso-bridge` (`66.0%` valid).
- **`B4 AnalogCoder-24` Closed-Loop Simulation & Virtuoso Handoff**: `VERIAS` achieves **`100.0%` (`24/24`)** `ngspice 42` transient/DC waveform round-trip equivalence (`<= 5 mV`), **`100.0%`** Virtuoso SKILL preflight compliance, **`0.50` crossings**, and **`7.25` bends** (`3.1x` fewer bends than `ELK` `22.3`).
- **Blind Multimodal Visual Round-Trip (`VRT`, 60 Schematics)**: `VERIAS` achieves **`1.0000` Device-F1** and **`0.9808` Edge-F1** (`86.67%` exact topological graph recovery) vs. `AMSchem Official` (`0.9663` Edge-F1, `73.33%` exact recovery).

---

## Repository Structure

```text
├── src/n2s/                     # Core VERIAS synthesis, routing, and verification library
│   ├── spectral_prior.py        # C1: 7-head equivariant Laplacian spectral & WL prior
│   ├── place.py                 # C2: Z2 symmetry-constrained CP-SAT & modularity island tiling
│   ├── pinplace.py              # C2: 10px sub-slot pin-track collinearity optimizer
│   ├── realize.py               # C2: 3-terminal MOS, unified rail bus, & xschem realization
│   ├── route.py                 # C2: Rail-envelope-bounded & text-clearing negotiated A* router
│   ├── surgical.py              # C3: Planar-safe convention & symmetry refinement
│   ├── verias.py                # C4: In-place draft healing & Boyer-Myrvold MBR arbitration
│   ├── verify.py                # Dual-pass xschem re-netlisting & bounded VF2/named LVS verifier
│   ├── drawcheck.py             # 2D segment-bucketed physical overlap & crossing analyzer
│   ├── io/                      # SPICE, hierarchical xschem, and Virtuoso SKILL exporters
│   └── baselines/               # Wrappers for AMSchem, ELK, Weave, virtuoso-bridge, Analog-Canvas
├── scripts/r9/                  # End-to-end training, evaluation, statistics, and plotting suite
├── models/r9/                   # Trained C1 spectral prior checkpoints (dev-only provenance)
├── results/r9/                  # Machine-readable JSON & Markdown tables for all experiments
├── site/                        # Interactive All-40 Workbench & GitHub Pages monograph
└── paper/                       # LaTeX sources, arXiv package, and vector figures
    ├── figures/                 # Type-42 PDF + 420-DPI PNG figures (Figs. 1–5)
    ├── references.bib           # Verified BibTeX bibliography
    ├── preprint/                # Preprint manuscript + supplementary material
    ├── arxiv/                   # Self-contained 1-click arXiv submission archive (.zip & .tar.gz)
    ├── iccad2027/               # IEEE/ACM ICCAD 2027 anonymous review build
    ├── icml2027/                # ICML 2027 anonymous review build
    └── neurips2027/             # NeurIPS 2027 anonymous review build + Checklist
```

---

## Quick Start & Reproducibility

### Requirements
- Linux / macOS with Python `>= 3.11`, `xschem >= 3.4.4`, `ngspice >= 42`, and Node.js (`>= 20`, for `elkjs` / `weave` baselines).
- Python packages: `numpy`, `scipy`, `scikit-learn`, `networkx`, `ortools`, `matplotlib`, `Pillow`.

### Reproducing All Benchmarks & Figures

```bash
# 1. Train Component C1 (7-Head Equivariant Spectral Prior) strictly on SchemBench-6K dev split
python3 scripts/r9/train_spectral_prior.py

# 2. Evaluate & analyze Benchmark B1 (AMSchem-Core40, all arms + tier breakdown)
python3 scripts/r9/run_verias_bench.py --split core40 --jobs 2
python3 scripts/r9/analyze_r9.py --split core40 --arms verias,verias_1call,verias_zero,amschem_official,llm_direct,prior,rules,elk,weave,vb_planner,ac_shelf --ref-arm verias --out-prefix results/r9/b1_core40_table1

# 3. Evaluate & analyze Benchmark B2 (SchemBench-6K locked test_ablation150)
python3 scripts/r9/run_verias_bench.py --split test --subset test_ablation --jobs 2
python3 scripts/r9/analyze_r9.py --split test --ids-subset test_ablation --arms verias,verias_no_c1,verias_no_c2,verias_no_c3,verias_no_c4,verias_draft_only,llm_direct,verias_zero,prior,rules,elk,weave,vb_planner,ac_shelf --ref-arm verias --out-prefix results/r9/b2_test_ablation150

# 4. Evaluate & analyze Benchmark B3 (ALIGN-Industrial-50, 3..978 devices) & B4 (AnalogCoder-24)
python3 scripts/r9/run_verias_bench.py --split align --jobs 2
python3 scripts/r9/run_analogcoder24.py

# 5. Run E2–E6 Diagnostics & Blind VRT, then regenerate Figs. 1–5 & Project Page
python3 scripts/r9/run_experiments_e2_e6.py --mode all --jobs 2
PYTHONPATH=. python3 scripts/r9/compose_fig2_framework.py
PYTHONPATH=. python3 scripts/r9/plot_figures_r9.py
PYTHONPATH=. python3 scripts/r9/build_project_site_assets.py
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
