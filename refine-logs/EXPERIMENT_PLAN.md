# EXPERIMENT PLAN (v1, 2026-10-02) — incorporates reviewer round-0 (claude-fable-5-1, verdict PROCEED WITH CAUTION, 5.5/10)

Core claim to test: *Verified connectivity is necessary but no longer sufficient (Weave achieves it). LLM semantic intent +
convention-aware constraint solving + verified routing yields schematics that humans/independent readers prefer and read
back more accurately than verified baselines, at modest cost, scaling to real analog designs.*

## Integrity rules (fixed before any reported run)
- Exactness is checked on the emitted draw.io file by geometric extraction (writer-independent). Report strict + bulk-agnostic.
- Crossings = general segment intersections without a junction dot (oblique segments included); bends = geometric corners.
- Convention metrics = *design-objective satisfaction* (secondary). Headline readability comes from signals the placer cannot
  optimize: blind pairwise preference (neutral prompt, both orders, ≥2 judges from different vendors), visual round-trip
  (2 readers), agreement with human reference drawings, and the human study.
- Matched budget: every selection-based method gets the same number of candidates (rules best-of-N via CP-SAT seeds with the
  same score()). Best-of-N / critic acceptance is disclosed.
- Weave gets LTspice-conventional input (ground→0, supply sources; helpers removed before scoring); weave_self_match reported.
- Evaluation outside any LLM-declared rail context; structures for convention metrics from the input netlist only.
- Results summaries committed to `results/` (raw runs on server).

## Datasets (freeze 2026-10-16)
| tier | source | n | role |
|---|---|---|---|
| G (generic) | Circuits-LTSpice human .asc (Schemato/Weave test set), basic-symbol subset | ~60–117 | head-to-head with Weave + Schemato numbers; human-reference metrics |
| S/M/L/XL | AnalogGenie topologies (2,917 w/o subckt), stratified 30/tier (XL: all 17) | ~107 | main transistor-level benchmark |
| R (real) | ALIGN-public examples, flattened | 34 (1–978 dev) | real designs + scalability |
| T (textbook refs) | AMSnet 2.0 / Masala-CHAI images with netlists (if obtainable) | ≥25 | reference agreement + human study |
| P (perturbed) | anonymized net/device names + shuffled lines of S/M/L subset | 60 | name-robustness of rules vs LLM |

## Methods
Ours: `agent_vis` (full), `agent_plan` (no critic), `agent_novis` (text critic). Backbones: Claude Sonnet 5 (main), GPT-6-astra,
DeepSeek (open-weight-class, cheap), Claude Haiku 4.5 (weak).
Baselines: Weave (official CLI), rules-only (= Hsu&Lin-class proxy, also best-of-N), raw ELK layered on pin graph with our symbols,
LLM-direct (2 backbones), EEschematic re-implemented on our backbones (S/M tiers), Schemato published numbers (G tier only).

## Metrics
Exact strict / bulk-agnostic (+weave_self_match); crossings, bends, wirelength/dev, area/dev, labels, ladder level;
convention satisfaction (secondary; printed also for human references); reference agreement (pairwise left/right & above/below
relation agreement with human drawing, T and G tiers); visual round-trip exact/F1 (readers: GPT-6-astra, Grok-4.6);
blind preference win-rate vs each baseline (judges: GPT-6-astra, Grok-4.6; both orders); human study (≥5 designers × 30 circuits,
Krippendorff α, binomial test, judge–human agreement) — requires user to recruit raters; cost: tokens, $ estimate, calls, wall-clock.

## Ablations (strong + weak backbone, S/M/L subset)
rules-only; rules best-of-N (matched budget); plan without rule hints; plan without critic; critic text-only vs visual;
rounds 0/1/2/4; no symmetry constraints; no rip-up-reroute; no block constraints; no rail-role inference.

## Statistics
3 CP-SAT seeds × LLM temperature 0 (plus n=3 samples at T=0.7 for best-of-N), mean ± std; paired Wilcoxon per circuit
(crossings, bends, area) vs each baseline; win-rate with 95% Wilson CI; pass@1 exactness.

## Scalability
exactness, crossings, labels, CP-SAT time, routing time, LLM tokens vs device count up to 978 (ALIGN mimo_bulk).

## Timeline (abstract 11-11, paper 11-18)
- 10-03..10-09: integrity fixes (done/doing), ELK baseline, EEschematic port, G/T tiers, rules best-of-N, rail roles, hierarchical
  placement for >150 devices, human-study kit to user.
- 10-10..10-16: full runs main table (4 backbones), ablations, evals (VRT, preference); freeze data.
- 10-17..10-27: scalability, perturbation, statistics, figures; auto-review loop rounds 1–2.
- 10-28..11-10: paper writing (IEEE, 6+1 pages), paper-improvement loop, audits (claims, citations, kill-argument).
- 11-11 abstract; 11-12..11-18 polish, final audits, submit-ready PDF.
