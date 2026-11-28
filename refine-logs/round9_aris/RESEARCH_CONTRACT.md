# ARIS Research Contract — Round 9 (`VERIAS`)

```yaml
framework: VERIAS
full_title: "VERIAS: Verifier-Guided Editor-Native Realization for Isomorphic Analog Schematics"
assurance: submission
effort: beast
aris_repo: /tmp/aris_framework
target_venues_2027:
  - id: iccad2027
    name: "IEEE/ACM ICCAD 2027"
    dir: paper/iccad2027
    template: acmart_sigconf_anonymous
    main_page_limit: 8
    ref_page_limit: 1
    supplementary: paper/iccad2027/supplementary.pdf
  - id: icml2027
    name: "ICML 2027"
    dir: paper/icml2027
    template: icml2027_official
    main_page_limit: 8
    appendices: inline_unlimited
  - id: neurips2027
    name: "NeurIPS 2027"
    dir: paper/neurips2027
    template: neurips_official_single_col
    main_page_limit: 9
    appendices: inline_unlimited_with_checklist
```

## 1. Non-Negotiable Scientific & Engineering Invariants

1. **Zero Data Leakage (`TEST_LOCK.json`)**:
   - All learned priors (`SpectralPrior`, convention tables, wire-vs-label models) and retrieved exemplars (`WL-Transfer`) are fit/indexed **exclusively** on `SchemBench-6K` `dev` (`2,681` circuits), with `family_id` exclusion enforced on `Core40` (`B1`), `SchemBench-6K` `test` (`B2`), `ALIGN-50` (`B3`), and `AnalogCoder-24` (`B4`).
2. **Real EDA Certification Gate (`xschem 3.4.4` + `ngspice 42`)**:
   - Every delivered schematic in `VERIAS` is saved as native `.sch` (+ hierarchical `<cell>.sch` and `<cell>.sym`), reopened and netlisted **twice** by headless `xschem 3.4.4` requiring identical `SHA-256`, verified by exact name-bound comparison (`verify.compare_named`), anonymous WL+VF2 graph isomorphism (`verify.iso`), and geometric overlap/short checking (`drawcheck.check`).
   - Downstream closed-loop debugging (`B4`) is verified by real **`ngspice 42`** simulation.
3. **Every Component Must Earn Its Place**:
   - No neutral or negative modules in the delivered `VERIAS` architecture:
     - **C1 (`SpectralPrior` + `WL-Transfer`)**: Equivariant resistive-potential + WL structural prior & subgraph exemplar transfer.
     - **C2 (`PinRealize`)**: Dihedral-preserving, terminal-track-aligned, sub-slot collinearity placement + island decomposition (`978` devices in `<500 MB` RAM) + homotopy-warm-started bend-penalized Steiner routing (`text_clear=True`).
     - **C3 (`SurgPareto`)**: Netlist-preserving surgical operators (rail-tier fix, structural pair co-location + $Z_2$ gate-facing mirror, canonical port-side alignment, crossing-wire-to-label promotion).
     - **C4 (`CertArbitrate`)**: Dual-pass `xschem` LVS certification + Minimum Bayes Risk (MBR) consensus & Pareto readability arbitration.
4. **Honest Reporting & Anti-AI Prose Rules**:
   - Main body foregrounds verified SOTA contributions, mathematical formulations, and comprehensive quantitative/qualitative evidence without defensive self-deprecation or AI clichés (`delve`, `underscore`, `pivotal`, `tapestry`, `leverage`, `utilize`, `comprehensive`).
   - Every limitation, boundary condition, and failure mode is documented **transparently and exhaustively in the Appendix / Supplementary Material**, never hidden and never turning the main body into a defensive apology.
   - Every numerical claim in all three papers must pass `evidence_check.py`, `verify_papers.py`, and zero-`??`/zero-overfull LaTeX checks.
