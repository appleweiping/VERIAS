# Audited Codex continuation — 2026-11-04

Start with actual saved evidence. Claude had already produced useful artifacts;
this continuation reused them and investigated real failures. Final artifact,
test and delivery status belongs in
[`results/round5_review/README.md`](../../results/round5_review/README.md).
`implement-stage/{SPEC,ASSUMPTIONS,BUILD_NOTE}.md` records scope and decisions.

## Verified starting point

- Local HEAD and `origin/main` initially matched
  `3e9bdd54d6757851122bb9365990a87f4333b502`; the remote-tracking branch still
  matched that base when checked today. Later local commits must not be described
  as already pushed. Uncommitted old Windows/server material was not available.
- Earlier round-4 work included 12 primary and 17 extra input records, with 15
  extra generated drawings. Those images are not additional official references.
- Cloud baseline: **980 passed, 26 skipped, 1 XPASS**, plus 24 round-4 tests.
  Native EDA tools were initially absent. Strict loading admitted **18/39**;
  some were full decks rather than the illustrated DUT.
- Initially missing final outputs were a takeover finding, not the current
  state. Three-column PPT/PDF artifacts now exist; their existence does not
  establish a frozen or fully accepted final review deck.

## Source evidence and admitted inputs

Retain all 39 original pairs and the original manifest. All **93 source/image
hashes remain preserved**; upstream blob checks account for checkout CRLF
conversion. Official ALIGN is pinned to
`8d3cc2e9aa5511315203eb5cbfd00d2c88fdbd18`, still upstream HEAD at this audit.
Tree/image inspection found **0 additional genuine official pairs** to add.

`data/align_pairs/pair_check.json` records **5 visible topology matches,
16 core-only, 10 conflicts, 8 unresolved**. Never replace these judgments with
parser, electrical or numerical pass counts. The gate-driver transistor reference
is explicitly `Schematic.PNG`; the abstract diagram remains auxiliary. Image
scope and actual source scope remain recorded.

Fresh `/workspace/n2s-cloud/round5/final-inputs/manifest.json` has **32 parsed,
7 blocked**, with identical decisions to canonical preparation. It records actual
source/top, normalized path, trace, registry use, reference and parameter authority.
Undefined PDK masters/multiterminal primitives stay blocked; do not guess kind,
drop terminals or invent simulation models. Same-name official mock models do
not establish the original source's missing library binding. Same-commit OTA
placeholders are archived with provenance and explicitly are not foundry sizing.

Prepare with `--output`, not `--out`, using external metadata/output paths:

```sh
source scripts/cloud/env.sh
source scripts/cloud/eda-env.sh
source scripts/cloud/pdk-env.sh
python scripts/prepare_align_review.py --output /workspace/n2s-cloud/round5/final-inputs --metadata /workspace/n2s-cloud/round5/final-inputs/inputs.json
```

Absolute normalized paths are runtime-specific; regenerate on another host.

## Implemented corrections and verification

F1 rejects incomplete/nonfinite simulation evidence and integrates saved-file
reverify. F2 preserves the selected drawing through final direction/export. F3
adds source-preserving adapters and all-39 admission decisions. A026–A045 records
the subsequent ground/boundary, registry, rails/unused ports, MOS orientation,
flat-deck CLI, parameter cards, label anchors, resume, pagination, singletons,
realization provenance/deduplication, escape clearance, opt-in tree routing,
net-alias and review-selection amendments. Read the ledger before extending
semantics; frozen R2 and default paths remain protected.

Actual tools: xschem **3.4.5**, Netgen **1.5.272**, ngspice **41**. Numerical
fixtures have explicit diagnostic model/bench provenance. Saved structure,
actual native extraction, numerical agreement, official-image correspondence and
human readability remain separate. Unsupported original-source simulation stays
`not_simulatable`; generic numerical agreement is not PDK signoff.

The pre-comparator final-verification checkpoint was **999 passed, 7 skipped,
1 XPASS**, plus a separate **366 passed** suite. It supersedes the older
997-pass/two-missing-symbol-library checkpoint. A043 native `name_bound` then
needed a final integration correction: earlier limited-axis reports had missed
its failure. The corrected comparator passed **116 focused tests, zero skips**
and fresh independent replay of both exact saved files: complete required profiles,
6 pins and 631 numerical points each. Wrong-label controls still fail; old failed
reports and saved bytes are unchanged. Use the delivery README for authoritative
later regression totals rather than summing historical checkpoints.

## Search evidence and final delivery

Run-10 (`run-10-ground-semantics-filter`) completed **3/24 unique, `time_limit`**,
selected index 2 and passed electrical gates. Its selected `all_signal_labels`
result is a label inventory, not evidence of a readable wired layout. Keep its
actual budget/scores. Separate run-11 (`run-11-single-candidate-filter`) reached
**target 1**, selected index 0, `wire_routing`, and passed saved/presentation/native
checks. This is one-candidate evidence, not a completed best-of-24 campaign.
Preserve earlier failed/interrupted runs; soft budgets are not hard deadlines.

Current status: A043 comparator review is closed. A045 `review_wired` is implemented;
run-12 completed two candidates and selected a normal rung-0 wired drawing.
The delivery README records final selection, final checks and package status. Reviewable geometry does not establish universal
readability, optimality or defect freedom.

ARIS is pinned to `f76ec8d6b77792e2242cca049e08d0cbb7d54e19`; actual pinned
Codex skills/shared contracts were read. sol handles routine execution/review,
astra major design. Reviews are fresh-context, same-family/provisional assurance.
Paper writing and new baseline campaigns stay paused. Detailed audits/reviews:
`refine-logs/round5/{audits,reviews}/`; external run/numerical/mutation evidence:
`/workspace/n2s-cloud/`.
## Current completion status

Final source and native replay: 39 retained, 32 passed, 7 source blockers; formal-port checks 25 passed, 7 not declared with independent saved/native boundary checks, 7 not run. `run-12-review-wired-filter` completed two real candidates and selected a normal rung-0 wired schematic under the explicit review policy; historical scores and exhausted budgets remain intact. Final full regression: 999 passed / 7 skipped / 1 historical XPASS, plus 397 extended tests passed. The notes/manifest-only PPT update also passed its four focused checks.

The frozen deck contains 76 pages (39 comparison, 11 source continuation, 26 generated detail). Independent pixel reviewers inspected all 76 pages; no new mandatory presentation defects remain. Very wide/tall overviews still require SVG/details and user comparison. No original-PDK simulation, full official-image pin proof, optimal-layout or universal defect-free claim is made. See `results/round5_review/README.md`, `SUMMARY.json`, the source/native manifest, review receipts and evidence archive for exact scope and files. Paper writing remains paused.
