# Paper plan, round 2 (after ARIS review round 1 and the freeze-v2 re-runs)

## Positioning (decided after stage 1, see SELECTION.md)
* Contribution 1 (holds regardless): a netlist-to-schematic engine whose every output is re-read from the emitted,
  editable draw.io file and checked (graph isomorphism + port names), with analog conventions encoded as CP-SAT
  constraints and a junction-aware router. Large, robust gains over Weave/ELK on transistor-level circuits.
* Contribution 2 (the LLM): which semantic decisions an LLM should make, measured at matched budget against
  no-LLM controls (Rules-BoN, Rules-BoN+L name heuristic) and an exact control that only takes the LLM's label nets.
  - Outcome A (LLM label/role choice beats Rules-BoN+L, confirmed on held-out AG): "the LLM decides what becomes a
    label, a rail or a port; geometry stays with the solver". Title keeps "LLM Semantic Intent".
  - Outcome B (Rules-BoN+L matches it): lead with the verified engine; the LLM is an optional layer whose value is
    limited to semantics the names do not carry (anonymized arm). Retitle (review C10).
* Contribution 3: benchmark + evaluation protocol (dev/held-out split, pre-registered selection, fair baseline
  rendering, label-aware metrics, VLM judges from two vendors with ties reported, judge validation on human drawings).

## Must-fix text items from the review (M9, M10, S-items)
* exactness definition (names ignored; port names checked separately); no "correct by construction";
  "verified on the emitted file"; the ladder/fallback outcome is empirical (report counts)
* label rule wording: "only nets whose names are not auto-generated"
* selection score formula in the text: X + 0.2B + 0.001WL + 10(1-conv) + 5H + 0.3L + 2e-6 A n
* parameters: CP-SAT deterministic time 10, 2 interleaved workers, rip-up iterations, pitch ladder, island threshold,
  ELK options (direction RIGHT, star-decomposed nets)
* captions kept for AG/anonymized inputs; ALIGN/LTspice have none
* baselines: Weave/ELK/LLM-direct rows re-run on freeze-v2 with fair rendering (dots, residue, port labels)
* runtime: isolated, one job at a time; LLM time incl. cache replays; Weave/ELK tool time excludes our post-processing
* ALIGN: core set (>= 6 devices, one per isomorphism class), paired statistics, medians; ALIGN is exploratory for
  configuration differences (not held out in round 1)
* VLM: win/tie/loss for both judges, both orders; judge validation (human vs tools on Circuits-LTSpice)
* AI-disclosure: exact models and sections
* human-designer study: tool ready (human_study/), needs raters -> "in preparation" unless data arrive

## Floats (6 pages)
1. Fig. 1 teaser (figure* top of p.2 or [b] on p.1): one ALIGN design, Weave vs ANCHOR (draw.io-exported, cropped)
2. Fig. 2 pipeline (figure*), legend for all colors, >= 7 pt, no Type-3 fonts
3. Table I (table*): exactness + X/B/Lw per AG tier and ALIGN core, all methods
4. Table II: matched budget and label controls (dev S-L, held-out, ALIGN core): X, B, Lw, score, paired p (Holm)
5. Table III: independent readability (VRT 2 readers, preference 2 judges w/t/l, LT reference agreement, judge validation)
6. Table IV: ablations (engine components + intent components) and backbones/cost (merged if space is short)
7. Fig. 3 scalability (column width) with fitted slopes
