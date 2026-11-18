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
- **Primary: DF-X_all under DF-X version 2** (`n2s.fidelity.DFX_VERSION = 2`; set 2026-11-18, before any val or
  test read). Fidelity to the official drawing (`n2s.fidelity.score`, name-bound device map): the mean of the
  defined terms among tau_x_abs, tau_y_pos, row_ari, col_ari, orient_inv, pair_recall, port_side and label_f1. An
  undefined term leaves the mean, which is taken over the remaining terms. A failed pair counts 0, so failures stay
  in every denominator.
- **DF-X version 2 vs version 1** (version 1 = DF-X as first frozen). Two changes, each a measured artefact on dev
  (LLM_SPEC.md R0; DEV_LOG.md, R0 entry). Nothing else differs.
  1. *Orientation ignores a switch's control pins (cp, cn).* A switch is oriented by its switched branch p-n, as a
     two-terminal part: its axis, and which end is up or left, with the ends matched through the net map.
     - Why: the official drawings draw switches without control pins (230 of 232 dev official switches have 2 pins,
       2 have 3). Our xschem symbol has 4 pins. Under version 1 the 4-pin switch had no orientation descriptor, so it
       never agreed with the reference.
     - Effect on LLM-direct (dev_confirm90): switched capacitor 0.463 -> 0.522, +0.002 over the 90 pairs.
  2. *label_f1 is undefined when the reference has no label nets*, whatever the candidate draws.
     - Why: F1 against an empty set is 0 as soon as one net is labelled, the same score as getting every label of a
       labelled drawing wrong. Version 1 was also asymmetric: an arm that drew no label on such a pair had the term
       dropped, while an arm that drew one label got 0.
     - Effect: 10 of the 90 dev_confirm90 pairs (6 amplifiers); +0.010 over the 90 for LLM-direct.
  - **Not changed:** rails stay in label_f1. Dropping them moves DF-X the other way (-0.007) and is not an artefact.
  - **Consequence:** DF-X no longer sees over-labelling on a reference without label nets. That stays visible in the
    labels and markers ratios (secondary) and in the selection's label-excess term.
  - **Version 1 stays a column.** A version-2 score carries the version-1 score of the same drawing (`DF_X_v1`, its
    net-dependent terms under `v1`), computed in full: its own twin-net completion, and its own best map in
    `best_score`. `analyze7.py --dfx 1` tabulates it. Records scored before version 2 are re-scored offline from
    their saved drawings (`scripts/r7/rescore_dfx.py`; it checks that the recomputed version 1 equals the
    record's value). `analyze7.py --dfx 2` refuses records that carry version 1 only, so a table never mixes the
    two versions.
  - **Shift on the existing dev records** (427 records, version 1 reproduced exactly on all): every arm goes up,
    by +0.007 (external grid baselines) to +0.025 (oracle, candidate B); no pair goes down. Paired differences
    between arms move by at most 0.009. Twin-transcription ceiling: 0.801 under version 2, 0.785 under version 1.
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
- **Reference noise.** The agreement of two independent transcriptions of the same figure bounds attainable fidelity.
  It is reported next to every headline number: DF-X 0.801 under version 2 (0.785 under version 1), on the 31
  matched dev twins, all AnalogGenie (`scripts/r7/validate_metrics.py`, `results/r7/metric_validation.json`).

## Budget
- **Model:** Claude Opus 5.5 through Claude Code on the subscription for every model-in-the-loop arm.
  - Same model and the same maximum of **5 answered calls per pair**: draft 1, at most 2 repairs, at most 2
    look→fix rounds.
  - A format retry counts against the 5.
  - An infrastructure failure (CLI timeout, usage limit, overload) is retried with backoff and never answered as a
    model error. A pair that still fails is marked `infra_error`, re-run on resume, and left out of every arm's
    table, never counted as a method failure.
- **Ledger:** token and turn usage is recorded per call, and per step in each run record (`steps`, `spent`).
- **Replay cache:** identical requests replay from `runs/r7/llm_cache`. Requests carry no absolute paths or
  wall-clock values, so a re-run at the frozen commit replays every unchanged prompt at no model cost.

## Arm labels (run_studio.py)
- **Derived arms:** `<arm>@<source>`, e.g. `draft_only@llm_draft_loop`. They come from one live run and have their
  own files; analyze7 refuses to mix derived and standalone records.
- **Controls:**
  - `prior_full`: the studio's full proposal through the engine.
  - `prior_bon~<arm>`: k set per pair to that arm's candidate count.
  - `random_edits`: as many edits as llm_plan made.
  - `draft_random_fix`: the same draft plus random plan ops, as many as llm_draft_loop's look→fix applied.
  - `+ex<n>`: a non-default exemplar count, e.g. `llm_loop+ex3` is the no-draft ablation.
- **Selection:** the reference-free score is drawcheck + compactness + prior log-likelihood + labels excess. The
  last term is the nets labelled beyond the dev official label rates by net class and fan-out; margin 2, from
  600 dev drawings, p95 1.64. Every multi-candidate record carries `o2`: each candidate's DF-X, the best, the
  selected, and the regret.
- **Code version:** every record carries `code_version` (HEAD, plus a diff hash when the tree is dirty), the prior
  file and sha, and the rules sha. Tables refuse mixed versions.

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
    (`train_prior.py --holdout`). The learned drawing conventions (house-rule numbers, label rates, port sides)
    are fitted without those families too (`learn_conventions.py`, 2,392 of 2,499 exact dev pairs; no rate moved
    by more than 0.03). Exemplars exclude the query's family, and near-duplicates (similarity >= 0.99) for
    benchmark queries.
  - **One method for all splits.** The knowledge file is the same for dev, val and test, so the house-rules text
    in every prompt is the same. The prior: the hold-out prior for dev runs; for val and test, the full-dev prior.
    Their val accuracy is equal (x 0.704 vs 0.707, y 0.787 vs 0.788).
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
