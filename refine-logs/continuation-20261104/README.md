# Claude/GPT integration continuation — 2026-11-04

Work branch: `gpt/align-review-open-pdk-20261104`.
Parents: GPT `09d4ca21e6f19c2f122e9ee874fced20f59b2e36` and Claude
`6500929526dac6924d11de2425cdc0eb2f6342cd`; common base
`3e9bdd54d6757851122bb9365990a87f4333b502`.
Main and Claude branch refs are preserved. Paper writing is paused.

## Current review delivery

- [143-page PPT](../../results/align_review_20261104/ALIGN_55_Review.pptx) and
  [PDF](../../results/align_review_20261104/ALIGN_55_Review.pdf):55 three-column
  comparisons,12 source continuations,2 partial core/context views,28 child pages,
  45 enlarged details and1 separate synthetic PDK witness.
- [55-case package](../../results/align_review_20261104/README.md):original raw
  source, normalized source, saved editable drawing, official reference, actual
  native artifacts, per-case statuses, provenance and relative reproduction helpers.
- [Charge-pump repairs, current regression and counterexamples](../../results/charge_pump_review_20261104/README.md),
  with [earlier integration evidence](../../results/continuation_validation_20261104/README.md).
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

Strict preparation admits47 records and blocks8. Four blocked records have
explicitly separate supplemental source profiles: two image-supported comparators,
one official-MockPDK-schema-supported, image-corroborated gate-driver, and the
source-hierarchical charge pump with explicitly supported HVT MOS and two-terminal
MIM signatures. This
does not change strict admission or establish original library bindings. The
final package contains51 selected artifacts:43 flat native structural passes,
3 original-source hierarchy passes,4 supplemental passes, and1 matched drawing
with unresolved external native context. Four records have no admitted generated
artifact. Original-model numerical validation is unavailable for these ALIGN cases.
Structural, image and numerical verdicts remain distinct.

The charge-pump supplement now preserves35 leaf devices and130 ordered roles over
five actual source pages, including30 physical MOS bulk terminals and10 capacitor
endpoints. Capacitance is not invented from geometry: the original MIM model,
dimensions and flags remain intact, with no numerical value added. The four RF
cases (bandpass, LNA, mixer and oscillator) retain unbound multiterminal primitive
roles or geometry semantics and have no admitted drawing.
The gate-driver supplement preserves10 devices/40 ordered roles and all source
parameters, including M4/M6 lr/wr/nr. Its unlabelled official image leaves lower-stack
instance assignments ambiguous; it is not full named-image pin proof. The additional
ASAP7 case preserves the actual original include, whose r1p3 binding is unresolved.
A public r1p7 same-name candidate exists, but it is not an established replacement;
the ngspice41 trial rejected its level72/version107 model. A further bounded public
r1p3 recovery audit found no authenticated matching release; the original
contributor's earliest public repository already contains r1p7. See
[the disposition](ASAP7_INCLUDE_DISPOSITION.md),
[open-PDK source audit](OPEN_PDK_SOURCE_AUDIT.md) and
[gate-driver evidence](../../results/gate_driver_review_20261104/README.md) and
[charge-pump repair evidence](../../results/charge_pump_review_20261104/README.md).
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
long gate-label repairs retain frozen R2 behavior. See the assumption ledger A046–A104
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

The charge-pump follow-up corrects three generic causes exposed by the actual
saved drawings: layout anchors for an explicitly opted-in, undeclared whole-deck
interface; sink-side gate ordering; and a final annotation fallback that checks
the actual serialized text box at thirds of a wire segment. Existing defaults
and the electrical geometry of the selected root remain unchanged. The final
root continues the exact third selected candidate without another root search;
each of its four source-instance children uses one actual first candidate.
The first failed functional layout, second direction-defective layout and third
missing-annotation result remain archived. The final functional arrangement is
readable with complete PU/PD details, but mirror spacing differs from the official
image and15 wire crossings remain. This is not exact official layout equality.

An actual wrong invocation-category counterexample also exposed a validation gap:
saved C-to-X or M-to-X changes could pass structural checks when supplied a
separately correct native artifact. The finite original-source supplement helpers
now compare normalized source invocation categories independently against both
saved and native devices. The guard does not infer category from raw Spectre
instance-name initials or alter intentional PDK adaptation rules. Old false-pass
bytes and the new rejected replays are retained in the charge-pump evidence package.

Independent review then demonstrated a wrong visible node name that the shared
hierarchy gate had missed. Every actual page containing typed network annotations
now also receives full single-page reverify under its parsed local source context.
The actual annotation count must equal the checked count; absent, nonfinite or
nonpositive geometry fails explicitly. Correct CP pages retain all21 checked
annotations. Wrong names, detached text, blank annotations and a zero-width box
remain actual rejected controls, with the earlier false passes preserved.

Explicit Spectre review exposed a separate case-context loss: valid R1/r1 devices
were treated as duplicates, and wrong-case node annotations could pass. The active
draw.io verification path now preserves the parsed source dialect through identity
lookup, actual geometry extraction, display tokens, references and temporary typed
diffs. The correct case-distinct drawing passes; exchanged identities, exact
duplicates, wrong-case models and changed values are rejected. The19 new actual
tests include both ambient profiles and ordinary SPICE controls; existing defaults
remain separately tested. This is a bounded saved-drawing fix, not a new native
Spectre numerical-model capability. Source, drawings and candidate budgets of all55
records remain unchanged by these verification repairs.

Final regression07 passed999 core checks (7 skips,1 historical XPASS) and1813
extended checks (30 skips), with zero failures or errors. Its706 captured producer,
test-fixture and ALIGN dataset/context files did not change during execution and
match the actual staged Git blobs; see
[the input check](CHARGE_REGRESSION_STAGED_INPUT_CHECK.json). The fresh CP tests
produce40 actual reports: two genuine positives and38 expected mutation rejections.
These are a new execution at the final source snapshot, distinct from the retained
earlier66-test campaign. Raw commands, XML, actual artifacts and failures are in
the charge-pump package. The core and extended suites have overlapping scopes.

The whole historical collection was also audited; its retired proposal contracts,
missing historical assets and optional baselines are classified separately. Its
142 failures/2 errors and later regression04 failures are retained as historical
raw evidence. They are not silently converted into a claim that every collected
repository test passes. Final commands, XML, source hashes and failed-run dispositions
are in the validation package. Same-family independent reviews are provisional;
no universal zero-defect guarantee follows from these tests.

The real SKY130 witness uses pinned, licensed BSIM4 models at1.8V,TT,27°C. The latest recorded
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
