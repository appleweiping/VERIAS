# Claude/GPT integration continuation — 2026-11-04

Work branch: `gpt/align-review-open-pdk-20261104`.
Parents: GPT `09d4ca21e6f19c2f122e9ee874fced20f59b2e36` and Claude
`6500929526dac6924d11de2425cdc0eb2f6342cd`; common base
`3e9bdd54d6757851122bb9365990a87f4333b502`.
Main and Claude branch refs are preserved. Paper writing is paused.

## Current review delivery

- [136-page PPT](../../results/align_review_20261104/ALIGN_55_Review.pptx) and
  [PDF](../../results/align_review_20261104/ALIGN_55_Review.pdf):55 three-column
  comparisons,12 source continuations,2 partial core/context views,24 child pages,
  42 enlarged details and1 separate synthetic PDK witness.
- [55-case package](../../results/align_review_20261104/README.md):original raw
  source, normalized source, saved editable drawing, official reference, actual
  native artifacts, per-case statuses, provenance and relative reproduction helpers.
- [Final regression and counterexamples](../../results/continuation_validation_20261104/README.md).
- [Real open-PDK witness](../../results/open_pdk_review_20261104/README.md) and
  [frozen second-sample reconstruction](../../results/nsx_freeze2_reconstruction_20261104/README.md)
  have separate sources, denominators and claims.

The previous GPT takeover inspected main and missed Claude's99-commit branch.
This integration preserves its complete history alongside16 prior GPT commits.
The original39 manifest records and93 source/image files remain unchanged;13
primitive reference crops and3 alternate reference views are retained from Claude.
These55 records are not55 independent topologies. See the
[dataset audit](CLAUDE_55_DATASET_AUDIT.md). Earlier dated audits remain historical.

## Acceptance and limits

Strict preparation admits47 records and blocks8. Three blocked records have
explicitly separate supplemental source profiles: two image-supported comparators
and one official-MockPDK-schema-supported, image-corroborated gate-driver. This
does not change strict admission or establish original library bindings. The
final package contains50 selected artifacts:43 flat native structural passes,
3 original-source hierarchy passes,3 supplemental passes, and1 matched drawing
with unresolved external native context. Five records have no admitted generated
artifact. Original-model numerical validation is unavailable for these ALIGN cases.
Structural, image and numerical verdicts remain distinct.

At the gate-driver checkpoint, charge pump, RF bandpass, LNA, mixer and oscillator
still have no admitted drawing. Further review found a finite image-supported
charge-pump structural supplement worth implementing. The four RF cases retain
unbound multiterminal primitive roles or geometry semantics.
The gate-driver supplement preserves10 devices/40 ordered roles and all source
parameters, including M4/M6 lr/wr/nr. Its unlabelled official image leaves lower-stack
instance assignments ambiguous; it is not full named-image pin proof. The additional
ASAP7 case preserves the actual original include, whose r1p3 binding is unresolved.
A public r1p7 same-name candidate exists, but it is not an established replacement;
the ngspice41 trial rejected its level72/version107 model. See
[the disposition](ASAP7_INCLUDE_DISPOSITION.md),
[open-PDK source audit](OPEN_PDK_SOURCE_AUDIT.md) and
[gate-driver evidence](../../results/gate_driver_review_20261104/README.md).
No guessed PDK or omitted include is used to turn a block into a pass.

The SC source hierarchy preserves32 devices/108 ordered roles; the clock hierarchy
preserves28/112; the complete SC testbench preserves76/254 across14 source pages.
The full testbench includes23 SC-core instances and15 context instances at its root.
Its official reference shows only the core. Partial views and enlarged excerpts
are labelled; the saved complete artifact retains all context. Actual-file controls
reject16 SC32,28 SC76 and the recorded clock/supplemental mutations. Wide overviews
need the supplied detail pages or vector zoom; a DF score does not prove pin identity
or human readability.

## Repairs and final verification

Source-context and native-name fixes preserve Spectre GND distinct from0 while
honoring explicitly validated ordinary-SPICE aliases. Actual geometry/native
extraction cannot backfill source pins. The native guard rejects pasted element
bodies, comment-only pin lists, hidden/hardcoded node substitutions and unsupported
external context. Four-terminal BJT substrate, physical MOS bulk, unused boundaries,
source attributes and hierarchical formals are checked explicitly. Rail-pocket and
long gate-label repairs retain frozen R2 behavior. See the assumption ledger A046–A097
and the linked design/review receipts in this directory.

Historical integration regression05 used one unchanged source snapshot:

| Suite | Result |
|---|---|
| Core acceptance |999 passed,7 skipped,1 historical XPASS;0 failures/errors|
| Extended current contracts |1569 passed,30 skipped;0 failures/errors|

After that unchanged-source regression, the final pixel review found one overlapping
OTA pin caption. A separate decoration-only producer correction passed64 focused
tests and a fresh complete SC76 saved/native check (76 devices/254 roles); only
one text anchor changes, with all14 pages' physical pins, body, wires and attributes
unchanged. The original artifact and regression05 source remain preserved. The
validation archive separately records this post05 source delta and review.

The gate-driver follow-up adds a bounded, generic body-relative text fallback after
the existing local text repair. It retains physical device, pin, wire and junction
geometry, requires all target-caption issues to clear without introducing issues
elsewhere, and checks the actual serialized drawing before accepting an anchor.
Its first failed drawing remains archived. The final corrective drawing has zero
reported severe/warning visual issues and passes actual native extraction of all
10 physical bulk terminals,10 devices and40 ordered roles. The owner suite passed
315 checks with no skips, including22 rejected actual mutations. Independent review passed84 checks without skips and reproduced all22 rejected
actual mutations. Full regression06 passed999 core checks (7 skips,1 historical
XPASS) and1629 extended checks (30 skips), with zero failures/errors and no
source changes during execution. Raw evidence is in the separate gate-driver package.
Test scopes overlap and must not be summed as unique tests.

The whole historical collection was also audited; its retired proposal contracts,
missing historical assets and optional baselines are classified separately. Its
142 failures/2 errors and later regression04 failures are retained as historical
raw evidence. They are not silently converted into a claim that every collected
repository test passes. Final commands, XML, source hashes and failed-run dispositions
are in the validation package. Same-family independent reviews are provisional;
no universal zero-defect guarantee follows from these tests.

The real SKY130 witness uses pinned, licensed BSIM4 models at1.8V,TT,27°C. The latest
positive replay preserves drawing/bench bytes and passes both native modes and1907
OP/AC/transient vector comparisons. The12 actual rejected mutation controls remain
preserved at their original recorded source snapshot; they were not rerun in that
latest positive replay. See [reproduction](../../docs/open-pdk-review.md). This synthetic
witness supplies no missing original ALIGN technology definitions.

The second sample is a new execution of the existing frozen49-record draw at its
original isolated commit, not recovered historical outputs or a new blind sample:
48 built inputs,47 drawings,1 generation timeout,46 generic diagnostic equivalents
and1 mutation-timeout ERROR. Original budgets, denominators and failures are retained.

## Reproduction and continued manual review

Source `scripts/cloud/{env,eda-env,pdk-env}.sh`. The final delivery mixes the original
flat campaign with separately recorded source-hierarchy and supplemental executions;
use the exact relative helpers and manifests in the delivery's `evidence/reproduction`
directory to replay those scopes. A new flat campaign alone does not recreate the
final composed deck. Use fresh output directories and retain failed/exhausted runs.
For feedback, identify the case ID and slide; fix the producer, then recheck its
actual saved/native artifact and applicable regression contracts before refreshing
presentation copies.

ARIS is fixed at `f76ec8d6b77792e2242cca049e08d0cbb7d54e19`.
The actual pinned README, installation instructions, applicable complete skills
and shared contracts were read. Literature/novelty/pre-experiment records were
reviewed before implementation, experiments and independent review; see the
[stage audit](../round5/audits/aris-process-audit.md). sol executes/reviews and astra
handles major design. No paper writing or unrelated baseline campaign was added.
