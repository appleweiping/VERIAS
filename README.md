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

**VERIAS** is an end-to-end neuro-symbolic Electronic Design Automation (EDA) framework that compiles raw flat or hierarchical SPICE netlists (`.sp` / `.cir`) directly into convention-faithful, LVS-certified, simulation-ready analog circuit schematics in native [`xschem`](https://xschem.sourceforge.io/) format (`.sch`), with closed-loop electrical verification in [`ngspice 42`](https://ngspice.sourceforge.io/) and SKILL export handoff for Cadence Virtuoso.

<p align="center">
  <img src="paper/figures/fig2_verias_framework.png" width="97%" alt="VERIAS Framework Architecture"/>
</p>

---

## Key Capabilities & Architectural Components

Translating transistor-level SPICE netlists into human-readable analog schematics is underdetermined by connectivity alone: expert engineers encode circuit function through vertical `VDD`-to-`VSS` potential descent, $Z_2$ mirror symmetry, continuous copper stage wiring, and collinear symbol pins. Unlike layered graph-drawing heuristics (which fracture vertical current flow) or unverified custom JSON pipelines (which remain sensitive to SPICE card order, misalign asymmetric symbol pins, and detach from simulation sign-off), **VERIAS** couples four modules:

1. **`C1`: Five-Head Equivariant Conductance-Laplacian Prior (`src/n2s/spectral_prior.py`)**:
   - Solves grounded Dirichlet conductance-Laplacian systems ($\mathbf{L}_{II}\mathbf{v}_I = -\mathbf{L}_{IB}\mathbf{v}_B$) combined with 1-WL typed neighborhood orbits and semantic port-polarity motif recognition.
   - Five gradient-boosted heads predict pairwise horizontal/vertical slot relations (`prec@0.7 = 0.8713 / 0.9105`), transistor gate-facing orientations (`prec@0.7 = 0.8604`), passive axes (`AUC = 0.9195`), and scale-calibrated net-label policies (`AUC = 0.9825`), cutting held-out SPICE permutation probability drift by **`1,331x`** (`0.00012` vs. `0.1597`) and end-to-end directional `DF-X` shift by **`185.5x`**.
2. **`C2`: Symmetry-Constrained CP-SAT, Continuous Wire Restoration, & Sub-Slot Pin Realization (`src/n2s/place.py`, `src/n2s/pinplace.py`, `src/n2s/realize.py`, `src/n2s/route.py`)**:
   - Integer slot optimization enforcing exact $Z_2$ mirror reflection (`c_a + c_b = 2 * c_axis`), healing chopped `netXX` stubs back into continuous copper stage wires (`H6.1/H6.2`), and scaling via Louvain modularity island tiling in `O(N log N)` up to **978 devices**.
   - **Sub-slot `10 px` pin-track alignment** shifts symbol anchors within collision-safe envelopes to align asymmetric MOSFET/BJT/passive terminals onto shared Manhattan tracks, lifting the `Core40` oracle realization ceiling from `0.8982` to **`0.9639` (`+6.57` pts)**.
3. **`C3`: Verifier-Guided Surgical Convention Refinement (`src/n2s/surgical.py`)**:
   - Monotonically repairs $Z_2$ inward/outward mirror facing, harmonic rail flips, boundary port alignment, and residual wire-body overlaps behind headless `xschem` verification without chopping continuous stage wires, achieving **`100.0%` `SymComp`** on `Core40`.
4. **`C4`: Multi-Trajectory Minimum Bayes Risk Arbitration (`src/n2s/verias.py`, `src/n2s/verify.py`, `src/n2s/drawcheck.py`)**:
   - Arbitrates across native `.sch` LLM drafts, wire-restored pin-surgical realizations, and the zero-LLM-call **`VERIAS-Zero`** floor behind mandatory dual-pass `xschem 3.4.4` re-save + SPICE re-netlisting + VF2/named graph-isomorphism LVS + zero-overlap (`R_overlap = 0`) verification.

---

## Headline Experimental Results

Evaluated across **4 benchmarks (`6,409` circuits spanning `1..978` devices)**, **8 external baselines**, and **3 foundation model tiers (`Pro`, `Flash`, `Flash-Lite`) plus zero-call `VERIAS-Zero`**:

### 1. B1: `AMSchem-Core40` (`N = 40`, Aligned with Human Reference Schematics)

| Method | Native `.sch` % | Valid_AM % | R_overlap ↓ | DF-X ↑ | S_AM ↑ | S_rel ↑ | S_orient ↑ | SymComp ↑ | Cross ↓ | LLM Calls ↓ | p_Holm vs. VERIAS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Analog-Canvas (`ac_shelf`) | 100.0 | 100.0 | 0.000 | 0.2698 | 0.3174 | 0.2713 | 0.6732 | 0.6979 | 0.00* | 0.00 | 1.64e-11 |
| virtuoso-bridge (`vb_planner`) | 82.5 | 82.5 | 0.000 | 0.3401 | 0.3067 | 0.3598 | 0.5669 | 0.7421 | 0.00* | 0.00 | 1.64e-11 |
| Weave CLI (`arXiv:2607.03835`) | 80.0 | 67.5 | 0.312 | 0.1245 | 0.2493 | 0.1771 | 0.2742 | - | 8.62 | 0.00 | 1.64e-11 |
| ELK (`elkjs`) | 87.5 | 87.5 | 0.000 | 0.2912 | 0.3108 | 0.2687 | 0.5610 | 0.7405 | 30.94 | 0.00 | 1.64e-11 |
| Rules Engine | 100.0 | 100.0 | 0.000 | 0.6107 | 0.5195 | 0.5488 | 0.6018 | 0.8332 | 2.30 | 0.00 | 1.72e-06 |
| Legacy Prior | 100.0 | 100.0 | 0.000 | 0.6833 | 0.5507 | 0.6585 | 0.6551 | 0.8526 | 2.83 | 0.00 | 7.99e-04 |
| LLM-Direct (`Pro`) | 80.0 | 77.5 | 0.031 | 0.6130 | 0.4981 | 0.6114 | 0.6428 | 0.8526 | 1.44 | 1.48 | 1.56e-02 |
| AMSchem Paper (`gpt-5.5`, Table III) | 0.0† | 85.0 | 0.475 | - | 0.4678 | 0.5717 | 0.6252 | - | - | 7.00 | - |
| AMSchem Paper (`gemini-3.1-pro`, Table II) | 0.0† | 90.0 | - | - | 0.5509 | 0.6279 | 0.6940 | - | - | 7.00 | - |
| AMSchem Gallery (`gpt-5.5` IR) | 0.0† | 100.0† | 0.000 | 0.6935 | 0.6762† | 0.7524 | 0.7961 | 0.7446 | 6.83 | 7.00 | 1.56e-02 |
| **VERIAS-Zero (Ours, 0 calls)** | **100.0** | **100.0** | **0.000** | 0.7111 | 0.5764 | 0.6612 | 0.7191 | 0.9852 | 3.02 | **0.00** | 2.47e-02 |
| **VERIAS (Ours, `Flash`)** | **100.0** | **100.0** | **0.000** | 0.7444 | **0.6143** | 0.7418 | 0.7707 | 0.9924 | **1.38** | 1.55 | - |
| **VERIAS (Ours, `Pro`)** | **100.0** | **100.0** | **0.000** | **0.7540** | 0.6060 | 0.7381 | 0.7870 | **1.0000** | 1.40 | 1.23 | - |

*\*Unrouted net-label-only placements (`0%` copper wire routing, `S_bend = 0.0000`). †Detached custom JSON IR (`0%` native `.sch` editor files).*

### 2. Multi-Benchmark Summary (`B2 SchemBench-6K`, `B3 ALIGN-50`, `B4 AnalogCoder-24`, `E5 Backbones`, & `Blind VRT`)
- **Multi-Backbone Generalization (`E5`)**: Every VERIAS tier surpasses official AMSchem (`0.6935`) on `DF-X` with **`100.0%`** overlap-free validity: `VERIAS (Pro)` **`0.7540`**, `VERIAS (Flash)` **`0.7444`**, `VERIAS-Zero (0 calls)` **`0.7111`**, and `VERIAS (Flash-Lite)` **`0.7025`** (rescuing `0.0%` valid direct `Flash-Lite` drafts to `100.0%`).
- **`B2 SchemBench-6K test_ablation150` (`N = 150`, Family-Disjoint Generalization)**: `VERIAS` (`1.00` call) achieves **`100.0%`** overlap-free validity, **`0.6765` `DF-X`**, **`0.9960` `SymComp`**, and `17.97` bends (`p_Holm <= 9.03e-21` vs. `Draft-Only` `29.3%` / `LLM-Direct` `36.0%`; significant single-component drops removing `C1` [`p_Holm = 0.0478`] and `C2` [`p_Holm = 0.00502`]); zero-call `VERIAS-Zero` reaches **`0.6166` `DF-X`** (`+5.84` pts over `Legacy Prior` `0.5582`, vs. `ELK` `0.2417` and `Weave` `0.1480`).
- **`B3 ALIGN-Industrial-50` (`3..978` devices, hierarchical & flattened)**: `VERIAS-Zero` achieves **`100.0%` (`50/50`)** certified overlap-free validity (`R_overlap = 0.000`, `2.84` mean crossings, `21.38` bends, including `0` crossings on flattened **978-device `mimo_bulk`**) vs. `ELK` (`74.0%` valid, `10,508.3` crossings) and `virtuoso-bridge` (`66.0%` valid).
- **`B4 AnalogCoder-24` Closed-Loop Simulation & Virtuoso Handoff**: `VERIAS` achieves **`100.0%` (`24/24`)** `ngspice 42` transient/DC waveform round-trip equivalence (`<= 5 mV`), **`100.0%`** Virtuoso SKILL preflight compliance, `0.79` crossings, `8.42` bends, and **`0.9499`** convention readability (`phi_read`).
- **Blind Multimodal Visual Round-Trip (`VRT`, 60 Schematics)**: `VERIAS` achieves **`1.0000` Device-F1** and **`0.9808` Edge-F1** (`86.67%` exact topological graph recovery) vs. `AMSchem Official` (`0.9663` Edge-F1, `73.33%` exact recovery).

---

## Repository Structure

```text
├── src/n2s/                     # Core VERIAS synthesis, routing, and verification library
│   ├── spectral_prior.py        # C1: 5-head equivariant Laplacian spectral & WL prior
│   ├── place.py                 # C2: Z2 symmetry-constrained CP-SAT & modularity island tiling
│   ├── pinplace.py              # C2: 10px sub-slot pin-track collinearity optimizer
│   ├── realize.py               # C2: Editor-native xschem symbol & label realization
│   ├── route.py                 # C2: Obstacle- and text-clearing negotiated A* corridor router
│   ├── surgical.py              # C3: Verifier-guided convention & symmetry refinement
│   ├── verias.py                # C4: Wire restoration & multi-trajectory MBR arbitration
│   ├── verify.py                # Dual-pass xschem re-netlisting & bounded VF2/named LVS verifier
│   ├── drawcheck.py             # 2D segment-bucketed physical overlap & crossing analyzer
│   ├── io/                      # SPICE, hierarchical xschem, and Virtuoso SKILL exporters
│   └── baselines/               # Wrappers for AMSchem, ELK, Weave, virtuoso-bridge, Analog-Canvas
├── scripts/r9/                  # End-to-end training, evaluation, statistics, and plotting suite
├── models/r9/                   # Trained C1 spectral prior checkpoints (dev-only provenance)
├── results/r9/                  # Machine-readable JSON & Markdown tables for all experiments
├── site/                        # Interactive All-40 Workbench & GitHub Pages monograph
└── paper/                       # LaTeX sources, arXiv package, and vector figures
    ├── figures/                 # Type-42 PDF + 420-DPI PNG figures (Figs. 1–6)
    ├── references.bib           # Verified BibTeX bibliography
    ├── preprint/                # Preprint manuscript + supplementary material
    ├── arxiv/                   # Self-contained 1-click arXiv submission archive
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
# 1. Train Component C1 (5-Head Equivariant Spectral Prior) strictly on SchemBench-6K dev split
python3 scripts/r9/train_spectral_prior.py

# 2. Evaluate & analyze Benchmark B1 (AMSchem-Core40, all 21 arms + tier breakdown)
python3 scripts/r9/run_verias_bench.py --split core40 --jobs 2
python3 scripts/r9/analyze_r9.py --split core40 --arms verias,verias_zero,amschem_official,llm_direct,prior,rules,elk,weave,vb_planner,ac_shelf --ref-arm verias --out-prefix results/r9/b1_core40_table1

# 3. Evaluate & analyze Benchmark B2 (SchemBench-6K locked test_ablation150)
python3 scripts/r9/run_verias_bench.py --split test --subset test_ablation --jobs 2
python3 scripts/r9/analyze_r9.py --split test --ids-subset test_ablation --arms verias,verias_no_c1,verias_no_c2,verias_no_c3,verias_no_c4,verias_draft_only,llm_direct,verias_zero,prior,rules,elk,weave,vb_planner,ac_shelf --ref-arm verias --out-prefix results/r9/b2_test_ablation150

# 4. Evaluate & analyze Benchmark B3 (ALIGN-Industrial-50, 3..978 devices) & B4 (AnalogCoder-24)
python3 scripts/r9/run_verias_bench.py --split align --jobs 2
python3 scripts/r9/run_analogcoder24.py

# 5. Run E2–E6 Diagnostics & Blind VRT, then regenerate Figs. 1–6 & Project Page
python3 scripts/r9/run_experiments_e2_e6.py --mode all --jobs 2
python3 scripts/r9/compose_fig2_framework.py
python3 scripts/r9/plot_figures_r9.py
python3 scripts/r9/build_project_site_assets.py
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
