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

## Samples and scale (set 2026-11-18, before any test read)
Measured on the dev probe:
- LLM-direct: about 212 s and 1.4 model calls per pair.
- Complex circuits: about 370 s per pair.
- The draft arms need about 3-4 calls per pair; most of the cost is the draft.

The plan therefore:
- **Dev development set:** the 30-pair stratified probe (10 per complexity tier; `runs/r7/dev/llm_direct.jsonl`).
  Every design iteration is compared on it, paired.
- **Dev confirmation:** 90 pairs. The 30 above plus 60 more, drawn by the same stratified hash rule and balanced
  across circuit types where the dev split allows. The method and its ablations are decided here.
  - Both sets are in `data/r7_bench/DEV_SUBSETS.json` (`scripts/r7/dev_subsets.py`). The 90 cover all 13 types and
    include 21 hierarchical pairs.
  - **Hold-out.** Anything fitted on dev official drawings and used in a dev evaluation leaves out the 90 pairs'
    topology families (118 dev pairs): the learned prior for dev runs is `models/r7/layout_prior_devholdout.pkl`
    (`train_prior.py --holdout`). Exemplars already exclude the query's family. Val and test runs use the prior
    fitted on all of dev.
- **Val go/no-go:** 60 val pairs (20 per tier), once per accepted change. This is also the cross-type regression
  check.
- **Test:**
  - The method, LLM-direct, and all deterministic arms run on the full pre-registered `test_llm` subset (573).
  - The deterministic arms also run on the full test split.
  - The component ablations and matched-budget controls run on a pre-registered stratified 150-pair subset of
    `test_llm` (`TEST_SUBSETS.json:test_ablation`, by the same hash rule, fixed before the freeze).
- **Derived arms:** draft_only, draft_plan_only and llm_draft come from the same live run as llm_draft_loop (same
  draft, same pair), marked `derived_from`. The selection ablation on {A, B} is derived offline from the same
  versions.
- **Code version:** every record carries the git commit. A table never mixes commits; arms are re-run at the frozen
  tag.
- **Dev probe history:** the first deterministic dev probe ran before three gate/engine interface fixes
  (ENGINE_ISSUES 5-7). It is kept under `runs/r7/dev/_superseded_pre_portfix/` and is not used for any decision.

## Human evaluation (optional; needs at least 5 raters)
- Blind pairwise preference with a "both bad" option, plus edit effort to acceptance in xschem, on a stratified
  sample of the test subset.
- The same protocol as the analog-canvas Gallery review: flags and up to 12 boxes per drawing.
