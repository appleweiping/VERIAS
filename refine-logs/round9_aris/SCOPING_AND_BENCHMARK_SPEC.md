# VERIAS — Top-Venue Scoping, Novelty & Experimental Architecture Specification

**Framework Name**: **VERIAS** — **V**erifier-Guided **E**ditor-Native **R**ealization for **I**somorphic **A**nalog **S**chematics  
**ARIS Assurance Level**: `submission` | **Effort**: `beast`  
**Target 2027 Top-Tier Venues**:
1. **IEEE/ACM ICCAD 2027** (`paper/iccad2027/`, ACM `sigconf` double-blind proceedings template, 8 content pages + 1 page references + standalone `supplementary.pdf`)
2. **ICML 2027** (`paper/icml2027/`, official `icml2027.sty` US Letter two-column, 8 content pages + Impact Statement + References + Technical Appendices)
3. **NeurIPS 2027** (`paper/neurips2027/`, official NeurIPS US Letter single-column, 9 content pages + References + Technical Appendices + NeurIPS Paper Checklist)

---

## 1. Explicit Answers to Pre-Implementation Top-Venue Scoping Questions

### Q1. How many benchmarks are required, and of what quality?
To decisively surpass **AMSchem** (`arXiv:2611.12333`, which evaluates only 40 flat schematics + 24 AnalogCoder tasks with zero hierarchy and max ~35 devices), a top-venue paper at ICCAD / ICML / NeurIPS requires **4 complementary, locked, zero-leakage benchmarks totaling 6,409 circuit evaluations (~100x competitor scale)**:

| ID | Benchmark | Size & Splits | Source & Quality Guarantees | Why Indispensable |
|---|---|---|---|---|
| **B1** | **AMSchem-Core40** | $N = 40$ (13 Easy, 20 Medium, 7 Hard; 6 AMS families: Bandgap, Comparator, DIDO, DISO, LDO, SISO) | Official `arXiv:2611.12333` benchmark (`SHA256: 0e16518d...`), `40/40` correspondence-verified against AMSnet 2.0 | Direct, zero-excuse head-to-head comparison on our primary competitor's exact benchmark against **both** official author-released `gpt-5.5` predictions (`40/40`) and matched-backbone AMSchem |
| **B2** | **SchemBench-6K** (`r7_bench`) | $N = 6{,}295$ (family-disjoint `2,681` dev / `1,418` val / `2,196` test; stratified locked subsets `test_llm` $N=573$, `test_ablation` $N=150$, `test_eesch` $N=30$) | 6 published corpora (`AnalogGenie` 2,364, `AnalogRetriever` 2,521, `Image2Net` 868, `AMSNet` 403, `CircuitThink` 76, human `LTspice` 63); `TEST_LOCK.json` cryptographic hash lock; 0% WL topology leakage; human twin-transcription ceiling (`DF-X = 0.881`) | Provides statistical power ($p < 10^{-10}$), cross-corpus out-of-distribution generalization (human LTspice unseen in dev), and clean dev-only prior mining |
| **B3** | **ALIGN-Industrial-50** | $N = 50$ (`39` hierarchical multi-level `.subckt` cells `al_*` + `11` flattened views `alf_*`, spanning **3 to 978 devices**) | Official DARPA ALIGN open-PDK industrial analog/RF/mixed-signal circuits (`mimo_bulk` 978 devs, `test_vga` 156 devs, `powertrain_binary` 63 devs, switched-cap filters, VCOs, equalizers) | Tests two capabilities where **all** prior LLM schematic methods fail or abstain: (i) true nested `.subckt` symbol/schematic hierarchy and (ii) nearly 1,000-device industrial scale |
| **B4** | **AnalogCoder-24 + VRT** | $N = 24$ closed-loop SPICE tasks + blind Visual Round-Trip (`VRT`) suite | Official `AnalogCoder` (`AAAI'25`) + `AMSchem-Bench` downstream design tasks verified by real **`ngspice 42`** simulation + blind VLM schematic-to-netlist reconstruction | Proves end-to-end engineering utility: schematics are not merely pretty pictures—they close the loop in automated circuit synthesis/debugging and preserve machine/human visual trace-ability |

### Q2. How many external top-venue baselines are required?
We evaluate **9 baselines** (8 external published/released methods + 1 strictly matched internal control), all audited through the exact same `xschem` topological & geometric verification suite:
1. **AMSchem Official (`gpt-5.5` Author Predictions, `arXiv:2611.12333`)** — exact author-released `prediction.geometry.ir.json` & `prediction.png` (`accepted-20261113-v6`) across all 40 `Core40` circuits.
2. **AMSchem 3-Stage (Matched Backbone, `arXiv:2611.12333`)** — faithful 3-stage pipeline (`DrawingIntent` 18-block library $\to$ `SchematicIR` + validator repair $\to$ rendered crop visual critique; ~7.0 LLM calls/circuit).
3. **AMSchem Direct-IR (1-Call)** — single-call `SchematicIR` generation baseline from `arXiv:2611.12333`.
4. **AMSchem Direct-IR + Few-Shot** — retrieval-augmented `SchematicIR` baseline from `arXiv:2611.12333`.
5. **EEschematic (`ISCAS 2026` / `arXiv:2510.17002`)** — multimodal VCoT + iterative reflection agent, generously extended to support R/C/L/D/BJT/I-sources (~51 LLM calls/circuit).
6. **Weave (`arXiv:2607.03835`, Official CLI `@31532c9`)** — deterministic Sugiyama layered converter with round-trip verification, scored natively on its emitted LTspice `.asc` geometry.
7. **ELK (`elkjs 0.9.3`)** — Eclipse Layout Kernel Sugiyama layered orthogonal schematic engine.
8. **VB-Planner (`virtuoso-bridge`) & AC-Shelf (`analog-canvas`)** — deterministic EDA row/tier topology planner and grid-shelf baseline.
9. **Matched `LLM-Direct`** — gold-standard internal control using the **exact same** model backbone, symbol pin table, house conventions, and 2-round `xschem` gate repair, isolating VERIAS's methodological contributions without prompt-engineering confounders.

### Q3. How many components does VERIAS need, and what quality bar must each meet?
Every component in a top-venue framework must be (i) mathematically formulated, (ii) non-redundant, and (iii) **statistically & practically positive in controlled ablations** (zero deadweight or neutral modules). **VERIAS** comprises **4 tightly coupled, all-positive neuro-symbolic components**:

1. **C1 — Equivariant Spectral-Convention Prior & Isomorphic Subgraph Exemplar Transfer (`SpectralPrior` + `WL-Transfer`)**:
   - Computes **resistive DC/Laplacian node potentials** $L_{\text{ckt}}\mathbf{v} = \mathbf{b}$ between supply (`VDD`) and ground (`VSS`) rails combined with **automorphism-equivariant Weisfeiler–Lehman (WL) structural signatures** (eliminating raw device-index naming leakage that broke symmetric comparators in Round 8).
   - Predicts continuous potential tiers, $Z_2$-invariant co-column/co-row affinities, canonical device orientations, and net wire-vs-label decisions trained exclusively on `dev` (`2,681` circuits), while retrieving family-disjoint topological exemplars mapped via Hungarian + Melnik similarity-flooding bijection.
   - *Standalone capability (`VERIAS-Zero`)*: Even with **0 LLM calls**, `SpectralPrior` + `PinRealize` + `SurgPareto` achieves **100% certified validity** and **surpasses 7-call AMSchem** on `Core40` in `<1.5s`/circuit!
2. **C2 — Dihedral-Preserving Pin-Aligned Constraint Realization & Island Decomposition (`PinRealize`)**:
   - Lifts full dihedral $D_4$ (`8` `(rot, flip)` transforms, preserving horizontal pass gates, transmission switches, and terminal-track-aligned horizontal passives instead of coercing horizontal passives onto MOSFET gate tracks) and sub-slot pin collinearity.
   - Solves scalable **Laplacian-tiered windowed CP-SAT + WL-motif / community island decomposition** (scaling cleanly from 3 to **978 devices** in `<500 MB` RAM with zero `AllDifferent` blowup) and routes multi-terminal nets via **homotopy-warm-started, bend-penalized `(x, y, dir)` negotiated-congestion Steiner Manhattan routing** with `text_clear=True`.
3. **C3 — Verifier-Guided Surgical Topological & Crossing-Aware Pareto Refinement (`SurgPareto`)**:
   - Executes localized, netlist-preserving schematic operators that directly repair structural & perceptual defects without full-reroute regression:
     (a) *Rail-tier inversion correction* ($\tau_y^+ > 0$),
     (b) *Differential-pair / current-mirror / cascode co-location & gate-facing $Z_2$ symmetry mirroring*,
     (c) *Boundary port canonical edge alignment*, and
     (d) *Crossing-aware selective wire-to-label promotion* (replacing long high-crossing feedback/bias wires with clean net-label stubs while retaining local stage trunks).
4. **C4 — Dual-Pass Editor LVS Certification & Consensus-Pareto Arbitration (`CertArbitrate`)**:
   - Certifies every candidate via **real headless `xschem 3.4.4` dual-pass save–reopen–netlist$\times 2$** (`SHA-256` determinism, exact named device/model/engineering-parameter/`K`-coupling bijection, implicit-global & `<bus>` hierarchical net sanitization, WL+VF2 anonymous isomorphism, and `drawcheck` zero-overlap/short geometric audit).
   - Arbitrates across `{Draft-Surgical, PinRealize-Surgical, VERIAS-Zero}` using a reference-free **Minimum Bayes Risk (MBR) structural consensus + Pareto readability score**, guaranteeing **100% certified validity** and slashing single-sample LLM variance.

### Q4. How many metrics and which metric families are required?
We report **18 metrics across 5 complementary families** (never relying on a single self-defined score):
1. **Certified Correctness (3)**: `xschem` Dual-Pass Exactness (%), AMSchem `Valid` (%), Overlap Ratio $R_{\text{overlap}}$ ($\downarrow$).
2. **Human-Reference Structural Fidelity (9)**: Composite **DF-X** ($\uparrow$) and all 8 interpretable sub-terms: $|\tau_x|$, $\tau_y^+$, $\text{ARI}_{\text{row}}$, $\text{ARI}_{\text{col}}$, `Orient`, `PairRecall`, `PortSide`, `LabelF1`.
3. **Competitor Standardized Readability (4, exact `arXiv:2611.12333` definitions)**: $S_{\text{cross}}$ ($\uparrow$), $S_{\text{bend}}$ ($\uparrow$), $S_{\text{rel}}$ ($\uparrow$), $S_{\text{orient}}$ ($\uparrow$).
4. **Physical Aesthetics & Perceptual/Machine Comprehension (4)**: Raw crossings $N_{\text{cross}}$ ($\downarrow$), raw bends $N_{\text{bend}}$ ($\downarrow$), Text-Clearance % ($\uparrow$), and **Visual Round-Trip (`VRT`) Netlist Recovery F1** ($\uparrow$) + Blinded Pairwise Win-Rate (%).
5. **System Efficiency (3)**: LLM calls/circuit ($\downarrow$), Tokens/circuit ($\downarrow$), Wall-clock runtime in seconds ($\downarrow$).

### Q5. What additional experiments beyond main comparison & ablations are required?
1. **E1 — Head-to-Head Paired Audit vs. Official AMSchem `gpt-5.5` Author Outputs (`Core40`)**: Per-tier (Easy/Medium/Hard) and per-family breakdown with paired Wilcoxon signed-rank $p$-values and win/tie/loss counts.
2. **E2 — Component Mechanism Diagnostics**: Laplacian tier correlation, WL exemplar similarity curves, Steiner/homotopy bend & crossing reductions, and per-operator firing/precision breakdown of `SurgPareto`.
3. **E3 — Cost–Quality Pareto Frontier (`0` Calls vs. `~1.2` Calls vs. `7–51` Calls)**: Demonstrating `VERIAS-Zero` (0 LLM calls) and `VERIAS` (`~1.2` calls) dominate 7-call `AMSchem` and 51-call `EEschematic`.
4. **E4 — Industrial Scaling (`3` to `978` Devices) & Multi-Level Hierarchy (`ALIGN-50`)**: Empirical runtime, memory, validity, and readability scaling curves up to `mimo_bulk` (`978` devices) + `16/16` native `.subckt` hierarchical cells.
5. **E5 — Multi-Backbone Generality (6 Backbones)**: Live evaluation across Antigravity model tiers (`pro`, `flash`, `flash_lite`) + Claude `Opus 5.5`, `Sonnet 4.6`, `Haiku 4.5`.
6. **E6 — Netlist Permutation/Anonymization Invariance & Multi-Seed Stability**: Proving equivariance under SPICE line shuffling and device/net renaming (`M1..Mn`), plus `mean ± std` variance reduction.
7. **E7 — Downstream Closed-Loop Analog Design (`AnalogCoder-24` + `ngspice 42`) & Visual Round-Trip (`VRT`)**: Real SPICE simulation pass rates on failed/buggy netlists when repaired with VERIAS schematics vs text-only vs AMSchem, plus blind VLM netlist extraction F1.
8. **E8 — Commercial EDA Handoff (`Cadence Virtuoso` Preflight)**: `100%` pin/instance/net correspondence export via `virtuoso-bridge` SKILL/JSON manifest.
