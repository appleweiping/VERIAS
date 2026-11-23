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
2. Its component ablations, each removing one component (`drivers.KNOBS`; arm-name suffixes):
   - no draft (prior proposal + LLM plan edits; `llm_loop+ex3`, which shows the method's version-2 exemplar section
     since the merge review, so it differs from the method by the draft only);
   - no realise (the draft only);
   - no look→fix;
   - no learned prior (`-noprior`);
   - no house rules (`-norules`);
   - no exemplars (`-noex`);
   - no learned selection (`-nosel`);
   - ~~no analysis brief (`-nobrief`)~~: since 2026-11-22 the default has no brief. The exploration arm
     `draft_only-brief2` takes its place ("The analysis brief", below).
   The r7-llm merge put five more components in the default (merge review, 2026-11-18). Each one the lead keeps
   (decision below, "Components of the method") gets its ablation here too:
   - candidate C, the exemplar transfer (`-nocopy`);
   - B', the mirror post-pass (`-nomirror`);
   - the arrangement checks in the repair and the look→fix (`-nocheck`);
   - R4 (auto-named internal nets wired, not labelled) and the selection weight `W_ARRANGEMENT` have no knob: if
     kept, they are ablated offline from the same run's candidates (R4: the pre-R4 label list, as
     `scripts/r7/mirror_offline.py` rebuilds it; W_ARRANGEMENT: the final selection re-made with weight 0).
   The ablations run on dev_confirm90 and on `TEST_SUBSETS.json:test_ablation`, as the others.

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
- AMSchem (round 8, re-implemented from arXiv:2611.12333: `amschem`, `amschem_direct`, `amschem_direct_fewshot`;
  BASELINES.md "AMSchem").
- **Benchmark B1 (round 8): AMSchem Core40** (`data/r8_core40/manifest.json`, split `core40`; 40 cases, tiers
  13 / 20 / 7).
  - It is locked like test (n2s.benches.LOCKED): no method or constant is chosen on it.
  - Every arm runs on all 40 cases at the frozen tag.
  - It is scored with AMSchem's metrics (n2s.amschem_metrics) besides DF-X.
  - The 8 cases whose topology family occurs in our dev split are reported with and without them.

## Endpoints
- **Primary: DF-X_all under DF-X version 2** (`n2s.fidelity.DFX_VERSION = 2`; set 2026-11-18, before any val or
  test read). Fidelity to the official drawing (`n2s.fidelity.score`, name-bound device map): the mean of the
  defined terms among tau_x_abs, tau_y_pos, row_ari, col_ari, orient_inv, pair_recall, port_side and label_f1. An
  undefined term leaves the mean, which is taken over the remaining terms. A failed pair counts 0, so failures stay
  in every denominator.
- **DF-X version 2 vs version 1** (version 1 = DF-X as first frozen). Two changes, each a measured artefact on dev
  (LLM_SPEC.md R0; DEV_LOG.md, R0 entry). Nothing else differs.
  1. *Orientation ignores the control pins (cp, cn) of a switch and of a voltage-controlled source (vccs, vcvs).*
     The device is oriented by its output branch p-n, as a two-terminal part: its axis, and which end is up or left,
     with the ends matched through the net map (`n2s.fidelity.CONTROL_PINS`). A flip of the control pins alone is
     not an orientation change; a flip of the output pins is. cccs and ccvs have no control pins (2-pin kinds).
     - Why: the official drawings draw these devices without control pins. On dev, 230 of 232 official switches
       have 2 pins (2 have 3), and 176 of 177 official vccs / vcvs have 2 pins (vccs 164 of 164, vcvs 12 of 13; the
       one 4-pin vcvs is an LTspice drawing). Our xschem symbols have 4 pins. Under version 1 a 4-pin device had no
       orientation descriptor, so it never agreed with the reference.
     - Effect on LLM-direct (dev_confirm90): switched capacitor 0.463 -> 0.522, +0.002 over the 90 pairs (switch);
       ar-10 (vccs) 0.575 -> 0.591 and ar-3941 (vcvs) 0.972 -> 1.000, +0.0005 over the 90 (controlled sources).
     - The controlled sources joined the switch on 2026-11-18, still before any val or test read (DEV_LOG.md,
       "DF-X version 2 amended"). A version-2 score names its control-pin kinds (`dfx_control_kinds`), and
       `analyze7.py --dfx 2` refuses a version-2 record scored before the amendment (the field missing), so a table
       never mixes the two definitions.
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
    With the controlled sources (540 records of 16 arms, version 1 reproduced exactly on all): every probe30 arm
    gains a further +0.0009 (ar-3941, +1/36 in every arm) and LLM-direct dev_confirm90 +0.0005; every arm is then
    +0.008 to +0.026 above version 1. No paired difference between the probe30 arms moves, and the twin ceiling does
    not move (no twin has a vccs or vcvs).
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
- **Paired per-pair differences.** Mean, 95% bootstrap CI (2,000 resamples), W/T/L, and the exact sign test and the
  Wilcoxon signed-rank test (zeros dropped). Holm correction over the external baselines, and separately over the
  ablations.
- **Significance (r7-llm review).** A difference is called significant only when at least 6 pairs differ and the
  Wilcoxon p is below 0.05, whatever the bootstrap CI.
  - Which p (set 2026-11-18, before any val or test run): on val and test, a comparison inside a Holm family (the
    external baselines; the ablations and matched controls) is called significant on its **Holm-adjusted** Wilcoxon
    p; the raw p is reported beside it. A comparison outside every family (the primary method vs LLM-direct, one
    pre-registered test) uses the raw p. On dev, raw p is used for the go / redesign decisions and the tables say so. A percentile CI over mostly tied pairs is anti-conservative:
  5 W / 25 T / 0 L gives a CI above 0 with exact p 0.0625.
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
  - **Exception: EEschematic** (external baseline, set 2026-11-18 before any EEschematic run). Its published call
    structure needs far more calls (up to 4 per placement round and 2 per corrected wire; about 50 per dev pair
    estimated from round 6b). It runs with the paper's own VCoT caps and a guard of 150 answered calls, and its
    calls, tokens, model time and guard hits are reported next to its DF-X. A matched-budget row
    (`eeschematic+calls5`: the same run stopped after 5 answered calls, replayed from the cache) is reported beside
    it. Details: BASELINES.md, "Budget".
  - An infrastructure failure (CLI timeout, usage limit, overload) is retried with backoff and never answered as a
    model error. A pair that still fails is marked `infra_error`, re-run on resume, and left out of every arm's
    table, never counted as a method failure.
- **Ledger:** token and turn usage is recorded per call, and per step in each run record (`steps`, `spent`).
- **Replay cache:** identical requests replay from `runs/r7/llm_cache`. Requests carry no absolute paths or
  wall-clock values, so a re-run at the frozen commit replays every unchanged prompt at no model cost. Requests must
  not depend on `PYTHONHASHSEED` either (set / dict order in prompt text): the brief and the draft request are tested
  for it, and since the merge review the EEschematic prompts too (their wire_correct prompts listed a Python set in
  hash order, so a re-run under another seed missed the cache from that call on; BASELINES.md).

## Arm labels (run_studio.py)
- **Derived arms:** `<arm>@<source>`, e.g. `draft_only@llm_draft_loop`. They come from one live run and have their
  own files; analyze7 refuses to mix derived and standalone records.
- **Controls:**
  - `prior_full`: the studio's full proposal through the engine.
  - `prior_bon~<arm>`: k set per pair to that arm's candidate count.
  - `random_edits`: as many edits as llm_plan made.
  - `draft_random_fix`: the same draft plus random plan ops, as many as llm_draft_loop's look→fix applied.
  - `+ex<n>`: a non-default exemplar count, e.g. `llm_loop+ex3` is the no-draft ablation.
- **Selection:** the reference-free score (`drivers.WEIGHTS`, `drivers.score_version`) has six terms:
  - drawcheck (-(10 errors + warnings + 0.1 info));
  - compactness;
  - prior log-likelihood;
  - labels excess: the nets labelled beyond the dev official label rates by net class and fan-out; margin 2, from
    600 dev drawings, p95 1.64;
  - arrangement (LLM_SPEC R3, `arrangecheck.arrangement_term` in [-3, 0]) times `W_ARRANGEMENT` = 4 (dev-tuned, see
    the table below);
  - label-only: -`LABEL_ONLY_PENALTY` (4) for a drawing that reaches more than half of its wireable devices only
    through labels.
  Every multi-candidate record carries `o2`: each candidate's DF-X, the best, the selected, and the regret. o2
  leaves out the versions the arm can never deliver (`final_selection.excluded`: a loop arm's B_unmirrored) and
  names them (merge review).
- **Code version:** every record carries `code_version` (HEAD, plus a diff hash when the tree is dirty), the prior
  file and sha, and the rules sha. Tables refuse mixed versions, and (merge review) an arm of several priors or
  arms side by side that used different priors. A dev run refuses a prior other than the hold-out prior unless
  `--i-know-prior-leaks` (recorded as `prior_leak`, which analyze7 refuses too).
- **Matched controls** take their count only from a source record of the run's code version without
  `infra_error` or error; the control names that record (`matched_source`). `--resume` re-runs a control whose
  source changed, and analyze7 refuses a control that no longer matches its source's last record.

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
    topology families (118 dev pairs) and, since the r7-llm review, every other dev pair whose topology similarity
    to one of the 90 is >= 0.99 (21 isomorphic pairs in other families; 139 in all; `n2s.topo_sim.holdout_ids`).
    The learned prior for dev runs is `models/r7/layout_prior_devholdout.pkl` (`train_prior.py --holdout`, 2,542
    circuits). The learned drawing conventions (house-rule numbers, label rates, port sides) are fitted without
    them too (`learn_conventions.py`, 2,371 of 2,499 exact dev pairs). Exemplars exclude the query's family, and
    near-duplicates (similarity >= 0.99) for benchmark queries. Since the merge review, a held-out dev query (one
    of the 139, so every dev evaluation pair) sees no held-out pair as an exemplar either
    (`topo_sim.exemplars(exclude_holdout)`): before, 5 of the 90 had another evaluation pair as their top exemplar
    (ag-2455 / ag-2456, sim 0.92; ag-1047 / ag-1077; ag-3257 -> ag-3352). Val and test queries keep the whole dev
    pool.
  - **One method for all splits.** The knowledge file is the same for dev, val and test, so the house-rules text
    in every prompt is the same. The prior: the hold-out prior for dev runs; for val and test, the full-dev prior.
    Their val accuracy is equal (x 0.706 vs 0.707, y 0.788 vs 0.788).
- **Val go/no-go:** 60 val pairs (20 per tier), once per accepted change. This is also the cross-type regression
  check.
  - The 60 pairs are `data/r7_bench/VAL_SUBSETS.json:val60` (`scripts/r7/val_subsets.py`; fixed 2026-11-18, before
    any val run, from val metadata only). Per tier 20 pairs of the test population (reference "exact"), picked
    round-robin over circuit types in name order, each type in sha256(id) order, as dev_confirm90's extension.
    Realised: 13 types, 5 sources, 19 hierarchical.
  - With 2 to 7 pairs per type, the type regression check on val60 has little power. A type loss beyond 0.02 on val60
    is therefore checked again on the deterministic arms over the whole val split before it blocks a change; the
    model arms are not re-run on more val pairs.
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

## Dev-tuned constants and pre-registered choices (r7-llm review; set 2026-11-18, before any val read)
**Constants chosen on dev_confirm90 / probe30 official drawings (in-sample).** Each is reported as dev-tuned and
confirmed on the 60 val pairs before any test read, never re-tuned on val. Confirmation is a paired comparison on
val against the component's off setting. The constant is kept when the val mean is >= 0 and the difference is not
significantly negative under the rule above. The val number is the one reported.

| constant | value | chosen on | dev evidence and its limits |
|---|---|---|---|
| `drivers.W_ARRANGEMENT` | 4 | probe30 pilot candidate sets (calibration) | out of calibration (the 60 non-probe dev90 pairs) A / B +0.0020, Wilcoxon p 0.32, n.s.; the pilot's own leave-one-out choice is 32 |
| `transfer.C_MIN_SIM` | 0.6 | dev90 (the lens) | 2-fold CV +0.028 vs +0.034 in-sample |
| `drivers.EX_MIN_SIM` | 0.6 | inherits C_MIN_SIM | as above |
| `drivers.HINT_MIN_CONF` | 0.85 | dev90 hold-out pairs (precision) | 95.5% at 0.85 on dev90; re-measured with the extended hold-out |
| brief v2 statement pruning (R5) | 70% dev-wide precision | dev-wide rates (hold-out excluded); the diagnosis behind it on probe30 drafts | |
| R6 house-rule edits | | the rules' gaps measured on probe30 drafts against probe30 official drawings | |
| `drivers.C_POLICY` | learned | probe30 pilot drafts (with context) | see below |

`arrangecheck.FACING_MIN_RATE` (0.70) and the rates the texts quote are dev-wide, with the hold-out excluded. They are
not tuned on the evaluation pairs, with one exception (merge review): the hint precision the hints header quotes
(`prompts.HINT_PRECISION`, "95%") was measured on the dev_confirm90 official drawings themselves (3,824 shown
relations, 95.5%). They are out of sample for the hold-out prior, but they are the evaluation pairs. The figure is a
constant, the same in every request (val and test too), and carries nothing pair-specific. On the 41 held-out dev
pairs that are not evaluation pairs (exact references; 20 family siblings, 21 near duplicates) the same hints match
in 99.4% (834 lines; siblings 99.1%, near duplicates 100%), so the quoted 95% is the lower of the two figures and is
kept.

**The C policy** (if C stays in the method: "Components of the method" below). The arms' own policy is `learned`;
`-copyprefer` gives prefer_c. The choice is pre-registered here, before the live dev_confirm90 run:
- prefer_c's +0.034 is a no-context figure;
- with context, prefer_c - llm_draft is -0.006 (9 W / 12 L) and learned +0.000.
Both policies stay recorded in every run (llm_draft+C, llm_draft+C_learned). The val run confirms the default by its
paired comparison against the other policy.

**Readability non-inferiority** (for C, B', R4 and W_ARRANGEMENT, and any later LLM-free DF-X gain).
- A component is non-inferior when, on the delivered drawings of the same pairs with and without it, the upper end of
  the paired 95% CI is:
  - at most +0.5 for crossings per drawing;
  - at most +2.0 for bends per drawing;
- and the lower end of the paired CI of util is at least -0.02.
- A component that gains DF-X but fails this is reported as a fidelity / readability trade-off, never as a plain
  gain. Bends are also compared with the official drawings' level of the same pairs.
- On dev every one of the four fails it (DEV_LOG "r7-llm review fixes" (13)). Whether they stay in the method is the
  lead's decision, recorded here before the live run.

**The analysis brief (decision recorded 2026-11-22, before the live dev_confirm90 run; protocol amendment).**
- **Evidence.** The live dev_probe30 check at 594528a4 (results/r7/dev_probe30_brief_check.md): brief v2 0.691,
  v1 0.673, none 0.689. v2 − none is +0.003 [−0.020, +0.026], 14 W / 3 T / 13 L, n.s.
  - The claim diagnosis (results/r7/brief_verdict/): 88.9% of the statements the brief draft follows, the draft
    without a brief follows too. Net +2 of 514 claim instances.
  - The adversarial review found that the remaining mechanisms do not stand out from one-draft noise (draft SD about
    0.05).
- **Decision.** Under the component rule (a component whose removal changes nothing is not part of the method), the
  brief text leaves the draft request and the no-draft ablation's request (drivers: no brief unless -brief2 /
  -briefv1).
  - The analysis stays the internal source of the hint rationales (which now name devices, not brief S-ids), of the
    arrangement checks, of B' and of the selection's arrangement term.
  - House rule H3.1 and the house-rule preamble no longer cite the brief.
  - The context note names only the sections a request carries.
- **Ablation list.** -nobrief is the default and is no longer an ablation. In its place, the exploration arm
  `draft_only-brief2` runs on dev_confirm90 at the same commit as the method, paired with `draft_only`.
- **Reconsideration rule (fixed now).** The brief is reconsidered before val only if draft_only-brief2 beats
  draft_only on dev_confirm90 with >= 6 differing pairs and Wilcoxon p < 0.05. Otherwise the paper reports it as
  explored and dropped (dev evidence only).

**Components of the method (the lead's decision; to be recorded here before the live dev_confirm90 run).**
- Status on 2026-11-18 (merge review): **not yet recorded.** The merged default draws C (`drivers.C_ARMS`, policy
  `learned`), B' (`MIRROR_POLICY` replace), R4 and the arrangement checks, with `W_ARRANGEMENT` = 4.
- **Recorded 2026-11-22, before the live dev_confirm90 run.** Evidence: offline on the merged engine, 90
  dev_confirm90 drafts re-staged, no model calls (results/r8/components_offline.md, scripts/r8/components_offline.py);
  the r7-llm review numbers (results/r7/review_fixes.json).
  - **C (exemplar copy): out.** Under the learned policy +0.000, and the exemplar section already gives the draft the
    official arrangement. It is drawn only with the exploration knob `-copy`.
  - **W_ARRANGEMENT: out (0).** On the 60 non-calibration pairs +0.0020 (p 0.32), and leave-one-out picks 32, not 4.
  - **R4 (internal nets wired): out.** DF-X +0.0037 (p 0.002), but it fails non-inferiority: crossings +0.39
    [+0.11, +0.74], bends +4.1 [+1.7, +7.3]. It is a fidelity / readability trade-off, exposed as
    `plan_from_drawing(wire_internal=True)` and measured offline only.
  - **B' (mirror post-pass): in.** DF-X +0.0068 [+0.0027, +0.0118] (p 0.006, 23 W / 10 L), pair_recall +0.108. It is
    non-inferior on the merged engine: crossings upper +0.41, bends upper +1.33, util lower −0.012. It failed on the
    pre-readability engine. Ablation: `-nomirror`.
  - **Arrangement checks in the repair and the look→fix: in, pending their live ablation `-nocheck`** on
    dev_confirm90. Out if neutral there.
  - **Realisation (candidate B): in, with a design task.** DF-X +0.011 [+0.004, +0.019] (p 0.002, 39 W / 16 L), but it
    fails non-inferiority against the draft A: crossings +0.60, bends +6.0, util −0.014 [−0.027, −0.001]. The engine
    re-routes every net, and its routes bend more than Claude's own wiring.
    - Before the live run, the engine must realise the draft's intent without that readability cost: for example,
      keep the draft's own wire geometry where the pinned slots leave the endpoints in place.
    - Re-measured offline with the same script. Ablation: `-norealise`.
  - **The analysis brief: out** (section above).
- For each of C, B', R4, the arrangement checks and W_ARRANGEMENT, the decision is "in the method" (its ablation
  above is then pre-registered) or "out" (the default is changed by knob or constant before the live run, and the
  component is reported as an exploration only).
- The C policy paragraph above applies only if C stays in the method.

**Components after the live dev_confirm90 run (recorded 2026-11-22, before any val read; DEV_LOG 2026-11-22
entries "every version of the method", "K3' / K4' live", and below).** The method is the arm `llm_draft`: K1 draft and
repair -> K2 candidate B' (with the K2 fix) -> K4' guard. About 1.3 model calls per pair.
- **K3, look -> fix: out.**
  - Old loop (83eefe70, 90 pairs):
    - DF-X loop vs pre-loop −0.001, n.s.;
    - on the 53 pairs where it drew, crossings +0.6 and bends +4.1;
    - 13 of its 63 versions read better than their parent.
  - Verified loop K3' (814f47b6, first 40 pairs): the delivered drawing changed on 0 of 38 pairs.
    - Under the stated acceptance rule Claude declines to act; its notes say any real fix would add bends.
    - Kept rounds changed nothing measurable.
  - The look -> fix -> verify cycle of the goal stays in K1's repair, which shows Claude the picture of the saved file
    with the gate's blame and verifies the result.
  - `llm_draft_loop` (K3', `-openloop`, `-learnsel`) stays as an exploration arm.
- **K4, selection: the learned score is replaced by the guard K4'** (deliver B' unless it has more crossings than A or
  more than 1.5 A + 2 bends; GUARD_BEND_RATIO 1.5, GUARD_BEND_SLACK 2, fixed now).
  - Offline on the 90 drafts with the K2 fix: DF-X 0.694, crossings 0.39, bends 12.1.
  - The 83eefe70 method: 0.691, crossings 0.70, bends 15.9, at 2.66 calls.
  - Ablations: `-nosel` (always B'); `-learnsel` (the learned score).
- **K2 fix, label nets of the draft kept as labels: in.**
  - A pinned draft plan asks for label_pitch "keep" (results/r8/k2_label_keep.md, a no-call replay of the 90
    drafts).
  - B' DF-X +0.0032 [+0.0013, +0.0055] (Wilcoxon p 0.003, 17 better / 3 worse), crossings −0.26, bends −1.56,
    util −0.0017: non-inferior.
  - Ablation: `-lpfirst`. The fix also changes the evaluation-only `oracle_pin` arm, which uses the same pinned plans.
- **Pre-registered ablations of the method**, each paired with `llm_draft`. They run on dev_confirm90 and on
  test_ablation150. The K2 / K4' ones replay the method's own drafts with no extra call, so they also run on val60
  and on the whole test_llm:
  - K1: `-norules`, `-noex`, `-noprior`, `-nocheck`;
  - K2: `draft_only` (= `-norealise`), `-nomirror`, `-lpfirst`;
  - K4': `-nosel`, `-learnsel`.
- **Matched-cost reference.** LLM-direct (1 call + repairs).

**Val60 go/no-go at C2 and the freeze (recorded 2026-11-22, before any test read).** Sources:
results/r8/val60_c2.md and val60_c2_ablations.md. The method ran live; its K2 / K4' ablations replay its drafts.
- The method: DF-X 0.652, 60/60 deliverable, 1.40 calls per pair.
- **K2.**
  - draft_only: −0.003 [−0.011, +0.005], n.s. (dev −0.018, Holm p 0.002).
  - `-nomirror` −0.003 n.s.; `-lpfirst` −0.001 n.s.
  - The method reads better than each ablation: draft_only has crossings +0.10 and bends +1.8; `-nomirror` bends
    +0.6; `-lpfirst` bends +0.95.
  - The val mean is ≥ 0 and not significantly negative, so K2, B' and the K2 fix are kept.
- **K4' guard, against `-nosel`.**
  - DF-X −0.007 [−0.014, −0.0004]. Wilcoxon p 0.056 (Holm 0.11): n.s. under the rule.
  - Crossings −0.45, bends −7.7, util +0.018. The dev trade repeats.
  - It is a declared fidelity / readability trade. It is kept because the readability gain repeats. Its constants
    are reported as dev-tuned and are not re-tuned on val.
  - `-learnsel`: DF-X +0.002 n.s., crossings +0.13, bends +3.3, util −0.020.
- **Type check: losses beyond 0.02 on val60.**

  | component | type | val60 (pairs) | dev90 (pairs) |
  |---|---|---|---|
  | K2 | data_converter | −0.032 (6) | −0.002 (5) |
  | guard | current_mirror | −0.022 (5) | −0.001 (5) |
  | guard | power | −0.024 (4) | −0.018 (17) |
  | guard | switched_capacitor | −0.017 (4) | −0.044 (3) |

  - The protocol re-checks such losses on the deterministic arms over the whole val split. That does not apply to
    components that need the draft, so the dev numbers stand in for it.
  - The guard's DF-X cost sits on power and switched-capacitor circuits on both splits. It is reported by type.
  - Not blocking.
- **Decision: go.** The method is `llm_draft` at C2.
- **Freeze tag `r8-freeze`.**
  - It is C2's code plus one harness change: run_direct.py takes `--i-am-frozen` and `--subset` for the locked
    splits, as run_studio, run_amschem and run_eesch already do (tests/round8/test_run_direct_locked.py).
  - No method code differs from 1b8a23e4: `git diff 1b8a23e4 r8-freeze -- src` is empty.
  - Every test and Core40 record is made at the tag.
- **Test coverage** (TARGET.md §6, step 7):
  - **B2 test_llm (573):**
    - `llm_draft`, live;
    - its replays `draft_only`, `-nomirror`, `-lpfirst`, `-nosel` and `-learnsel`;
    - `llm_direct`;
    - the deterministic arms rules, prior, oracle, oracle_pin, elk, vb_planner, ac_shelf and weave.
  - **B2 full test (2,196):** the deterministic arms, in the same run, since test_llm is a subset.
  - **B2 test_ablation (150):** the K1 ablations `-norules`, `-noex`, `-noprior` and `-nocheck`; amschem,
    amschem_direct and amschem_direct_fewshot.
  - **B2 test_eesch (30):** EEschematic (`TEST_SUBSETS.json:test_eesch`, scripts/r8/test_eesch_subset.py). The
    reported subset is the longest completed prefix of its run order, at least 15 pairs.
  - **B1 Core40 (40):** every arm above except EEschematic, which runs on Core40 only after test_eesch, under the
    same prefix rule.
  - **B3 (ALIGN, reference-free):** registered below ("Benchmark B3"), before it runs.
- **Run order.** The main comparisons complete first if the budget ends.
  1. The deterministic arms on the full test split and on Core40 (no model calls).
  2. The method on test_llm, then its replays.
  3. LLM-direct on test_llm.
  4. Core40: the method and its replays, LLM-direct, AMSchem ×3.
  5. test_ablation: AMSchem ×3, then the K1 ablations.
  6. EEschematic on test_eesch.

  A stage the budget cuts short is reported as incomplete, with its completed pairs listed, never as a full result.
- **Expected cost per pair (val60 / dev90 measurements).**

  | arm | calls | output tokens |
  |---|---|---|
  | method | 1.40 | 17k |
  | LLM-direct | 1.07 | 4k |
  | AMSchem 3-stage | 7.1 | 48k |
  | a K1 ablation | about 1.6 | 16k |
  | EEschematic | about 71 | 182k |

**E5 backbones and E7 run-to-run variance (registered 2026-11-23, after the main test run and before these runs).**
Both run at r8-freeze, from the frozen worktree; no method or constant changes.
- **E5, backbone sensitivity.**
  - Arms: `llm_draft` (the method), LLM-direct and AMSchem 3-stage.
  - Data: all 40 Core40 cases.
  - Backbones: Claude Sonnet 5.5 and Claude Haiku 5.5 (profiles `claude-code-sonnet55`, `claude-code-haiku55`;
    the user's decision of 2026-11-22: Claude family only). One runs root per backbone:
    runs/r8_freeze_<profile>.
  - Reported: DF-X, validity, AMSchem's metrics and the paired differences within each backbone. The Opus rows are
    the main run's.
  - A val subset (TARGET E5) is not run: the budget goes to Core40, where AMSchem reports its own backbones.
- **E7, run-to-run variance.**
  - Pairs: `test_e7_50` = the first 50 pairs of test_ablation in sha256(id) order (runs/r8_freeze/test_e7_50.ids;
    deterministic, blind to results).
  - Arms: `llm_draft` and LLM-direct, run twice more each.
  - Each repeat has a fresh cache directory, so every call is live and the frozen cache stays untouched.
    Roots: runs/r8_e7_rep1 and runs/r8_e7_rep2.
  - Reported: per arm, the per-pair SD of DF-X over the three runs (the main run and two repeats), the mean of each
    run, and whether the ours − LLM-direct difference keeps its sign in every run.
  - The anonymised-netlist half of E7 (renamed nets, shuffled cards) needs the evaluation to map renamed nets back.
    It is not run and is listed as open.
- **Order:** E7 first (Opus 5.5), then E5 (Sonnet 5.5, then Haiku 5.5).

**Benchmark B3: ALIGN, reference-free (registered 2026-11-22, before any B3 run).**
- **Pairs.** `data/r8_align/manifest.json` (scripts/r8/import_align.py), split `align`, locked like test. 50 pairs:
  - the 39 ALIGN-public example designs as shipped (`al_*`; 16 hierarchical);
  - 11 flattened top cells (`alf_*`) of the hierarchical designs that flatten fully (n2s.datasets.load_spice_top,
    as round 2 drew ALIGN). They include test_vga (156 devices) and the 978-device stress case mimo_bulk.
  - No official drawing exists. 8 pairs share a topology family with dev pairs; they are reported, not excluded,
    since no reference is read.
- **Scoring, reference-free.** No DF-X. The AMSchem block keeps the absolute counts and no S_* score, because
  AMSchem's S_cross / S_bend are relative to a reference:
  - deliverable (the gate);
  - valid (deliverable and R_overlap 0);
  - R_overlap, crossings, bends, util;
  - time, calls, output tokens.

  The harness change is evaluation only (n2s.benches.reference / REFERENCE_FREE, amschem_metrics.scores with no
  reference, the harnesses' scoring blocks; tests/round8/test_reference_free.py). B3 records are at that later
  commit; `git diff r8-freeze -- src` touches only n2s/benches.py and n2s/amschem_metrics.py.
- **Arms.**
  - Deterministic (all 50): rules, prior, elk, vb_planner, ac_shelf, weave. The oracle arms need a reference and are
    refused.
  - Model arms: the method `llm_draft` with its replays `draft_only` and `-nosel`; LLM-direct; amschem,
    amschem_direct and amschem_direct_fewshot.
    - They run on the 38 as-shipped designs other than mimo_bulk.
    - The method also runs on the 10 flattened views other than mimo_bulk's, for the scaling experiment E4.
    - mimo_bulk (978 devices) is drawn by the deterministic arms only: an LLM-written 978-device file is outside every
      model arm's output budget. That is stated with the table.
- **Reported.**
  - By size bin (≤ 10, 11–25, 26–63, > 63 devices) and by view (as shipped / flattened).
  - The hierarchical designs: cells preserved and verified by xschem's netlist of the saved hierarchy (E8).
- **When.** The deterministic arms run after lane T1's test pass. The model arms run after stage 6 (EEschematic).
- **Run 2 (amendment 2026-11-23, before B3's model arms run).**
  - Run 1 (40eb51eb; results/r8/b3_align_deterministic.md) exposed four faults of our netlist / drawing I/O and
    hierarchy handling that every arm shares:
    1. backslash continuations;
    2. XML characters in stencil names;
    3. block widths per scope instead of design-wide;
    4. a header's first port read as a B card.
  - They are fixed at c4d5a81c (DEV_LOG 2026-11-23). B3 runs again there, as run 2: every deterministic arm, and
    then the model arms, which run only at c4d5a81c.
  - Both runs are reported, and the fixes are named. Open faults stay counted as failures: the hierarchical
    mimo_bulk (a net split across cells), linear_equalizer in the rules arm, and the flattened 978-device design
    (memory).
  - **Invariance for B1 / B2.** Faults 1, 2 and 4 cannot touch a Core40 deck. Fault 4 touched 5 test decks (ar-40,
    ar-41, ar-473, ar-6096, ar-9), and fault 3 can touch hierarchical decks. So the rules arm is replayed at
    c4d5a81c on the 122 hierarchical test_llm pairs plus those 5, and the saved files are compared with the frozen
    records. Changed drawings are listed; the frozen B2 numbers stay those of r8-freeze.

**Exemplar copy C, by sibling status.**
- On val, the C gain (and the R5 (b) exemplar effect) is reported split by the id distance of query and exemplar:
  <= 5 (same source batch), 6-100, and > 100 or another source.
- On dev the whole gain sits in the first two bins and the last gives -0.002, so the paper credits "exemplar transfer"
  only with what the far bin shows.

**Mirror rule and facing.**
- Every mirror-related gain (B', the selection term, H3.7, mirror findings in look -> fix) is reported with the
  secondary columns pair_mirror_nbr and pair_facing (n2s.fidelity), and with the paired readability.
- The live R3 mechanism is measured separately for mirroring (flagged pairs that end as mirror images, any facing) and
  for facing (pair_facing).
- A DF-X gain is not evidence for a facing rate: pair_recall is facing-free, and a mirror decision weighs on DF-X
  twice.

**One commit per table.**
- Arms whose records come from different code versions or carried different house-rule texts are not compared in one
  table: analyze7 refuses, unless `--allow-cross-version`, which the table names.
- LLM-direct is re-run at the commit of the draft arms. Its saved dev90 records (code 70299bc6, rules
  d8366a9d0b6ac366) predate R3's label-only repair and the R6 rules.

## Human evaluation (optional; needs at least 5 raters)
- Blind pairwise preference with a "both bad" option, plus edit effort to acceptance in xschem, on a stratified
  sample of the test subset.
- The same protocol as the analog-canvas Gallery review: flags and up to 12 boxes per drawing.
