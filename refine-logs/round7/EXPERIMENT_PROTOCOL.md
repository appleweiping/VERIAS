# Round 7 experiment protocol (draft; finalised and tagged before the test split is read)

## Data
- **Benchmark:** `data/r7_bench`. dev 2,681 / val 1,418 / test 2,196. The split is frozen; see `data/r7_bench/README.md`.
- **dev:** all method development (prompts, house rules, prior training, engine fixes).
- **val:** go/no-go checks of each change, including the regression check across types.
- **test:** read once, at the frozen tag.
- **Coverage per arm:**
  - Model-in-the-loop arms run on the pre-registered subset `TEST_SUBSETS.json:test_llm` (573 pairs).
  - Deterministic arms run on the full test split, and on the subset for paired comparisons.

## Arms

**Ours (final configuration chosen on dev):**
1. Draft → realise → look → fix (LLM_DESIGN.md §6).
2. Its component ablations, each removing one component:
   - no draft (prior proposal + LLM plan edits);
   - no realise (the draft only);
   - no look→fix;
   - no learned prior;
   - no house rules;
   - no exemplars;
   - no learned selection.

**Controls at matched budget:**
- best-of-k engine search with the same number of candidates;
- random plan edits with the same number of edits.

**Diagnostics (not baselines):**
- oracle plan (the official drawing's own intent): the engine's ceiling;
- oracle selection: selection regret.

**External baselines.** Same input, same gate (xschem save/reopen/netlist/verify), same evaluation:
- the analog-canvas import shelf (`baselines/ac_shelf.py`);
- the virtuoso-bridge planner rules (`baselines/vb_planner.py`);
- LLM-direct, i.e. the mentor's editor-scripting approach on our gate (`baselines/llm_direct7.py`), with the same
  house rules, symbols, model and fix rounds;
- the round-2 product engine (rules), as the engineering reference;
- ELK, EEschematic (re-implementation) and Weave where they can be run. Weave needs the user's permission to run its
  Node CLI.

## Endpoints
- **Primary: DF-X_all.** Fidelity to the official drawing (`n2s.fidelity`, name-bound device map). A failed pair
  counts 0, so failures stay in every denominator.
- **Secondary:**
  - success rate: deliverable means name-bound exact + isomorphic through xschem's own netlist + round-trip stable +
    no gate error;
  - DF-X terms: order, rows/columns, orientation, mirror pairs, port side, label F1;
  - readability: crossings, bends, drawcheck warnings, utilisation vs the dev human distribution;
  - cost: wall time, model calls, tokens.
- **Reporting:**
  - every table is reported overall and by dataset, circuit type, complexity and hierarchical vs flat;
  - failures are listed per pair; the deck shows representative successes and failures per group.

## Statistics
- **Paired per-pair differences.** Mean, 95% bootstrap CI (2,000 resamples) and the Wilcoxon signed-rank test.
  Holm correction over the external baselines, and separately over the ablations.
- **Regression check.** A change is accepted on val only if no circuit type loses more than 0.02 DF-X_all, or loses
  success rate, beyond the CI.
- **Reference noise.** The agreement of two independent transcriptions of the same figure (DF-X 0.79 on dev) bounds
  attainable fidelity; it is reported next to every headline number.

## Budget
- **Model:** Claude Opus 5.5 through Claude Code on the subscription for every model-in-the-loop arm. Same model,
  same maximum calls per pair (draft 1 + at most 2 repair + at most 2 look→fix rounds).
- Token and turn usage is recorded per call by the ledger.

## Human evaluation (optional; needs at least 5 raters)
- Blind pairwise preference with a "both bad" option, plus edit effort to acceptance in xschem, on a stratified
  sample of the test subset.
- The same protocol as the analog-canvas Gallery review: flags and up to 12 boxes per drawing.
