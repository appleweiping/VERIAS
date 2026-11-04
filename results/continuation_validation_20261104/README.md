# Continuation validation — 2026-11-04

This package preserves selected validation evidence and the earlier failures that led to it. It does **not** claim that the entire historical repository test suite is green. No tests, simulations, source repairs or model bindings were performed by this packager.

| Recorded run | Result | Source boundary |
| --- | --- | --- |
| Final05 core | **999 passed, 7 skipped, 1 XPASS** | Return 0; recorded Python snapshot unchanged |
| Final05 extended | **1569 passed, 30 skipped** | Return 0; same recorded snapshot |
| Unified02 whole-repository audit | 2199 passed, **142 failed, 2 errors**, 69 skipped, 1 XPASS | Historical raw audit; retained unchanged |
| Final03 | **Intentionally interrupted** | No acceptance result inferred from its partial log |
| Final04 core / extended | **1 / 6 failures** | Raw result and one source change during the run remain recorded |
| Post05 caption followup | **64 targeted passed, 0 skipped**; actual 14-page saved/native check, 76 devices / 254 ordered roles | Separate later source and artifact receipt |

The core and extended scopes overlap; these are not a combined unique-test total. Final05's `FINAL.json` records `source_changes_during_run={}`. Its original snapshot covers Python files under `src`, `probe`, `scripts` and `tests`, not every file on the machine. `POST05_SOURCE_BOUNDARY.json` separately proves the later change to `src/n2s/realize.py` plus the new caption test file; all other recorded Python files match. Broad Final05 was **not** rerun or relabeled after that display-only change.

The caption derivative moves only the existing `vbiasn` text anchor from x=278.6 to x=244.4. Its saved pins, wires, body geometry and electrical attributes match across all 14 pages, with no routing/search or numerical campaign. The exact before-parent subset, changed saved document, actual native bundle, source/diff, 64-case JUnit and independent provisional review with 8 checks are in the separate post05 archive. Two explicitly selected raster witnesses (the 26,400-byte detail crop and 79,305-byte independent before-view) total 105,705 bytes; other raster/presentation copies are omitted.

## Files and archives

Start with [INDEX.json](INDEX.json), the unchanged [Final05 raw result](continuation/final-regression-05/FINAL.json), and [exact original commands](continuation/final-regression-05/STAGES.json). Core and extended logs/XML, all available run snapshots, raw04 dispositions, interrupted03 and Unified02 failure inventory/log/XML are directly browsable. The historical raw04 disposition is a time-specific receipt: its pending alias item is closed by the later actual-file alias evidence and Final05, rather than edited away.

| Archive | Files | Uncompressed bytes | Compressed bytes |
| --- | ---: | ---: | ---: |
| `bounded_native_source_evidence.tar.gz` | 962 | 4,241,364 | 456,230 |
| `hierarchy_controls_and_contracts.tar.gz` | 970 | 20,079,466 | 2,602,637 |
| `post05_caption_followup.tar.gz` | 115 | 3,210,230 | 376,257 |

Every archive is below 100,000,000 bytes. [MEMBERS.json](MEMBERS.json) records each original path, portable member, byte count, SHA256 and selection reason. [SOURCE_SELECTION.json](SOURCE_SELECTION.json) lists the explicit roots/files and exclusions. Only regular files are archived; symlinks are excluded rather than followed. Caches, compiled binaries, existing archives and redundant raster/presentation files are omitted. Selected raw bytes are unchanged. Full final49, authentic PDK/model and NSX packages are deliberately not copied here.

`bounded_native_source_evidence.tar.gz` contains actual saved code-body/comment-only-format/ground/alias/K witnesses, independent replays, selected original language-context counterexamples and the latest alias closure. `hierarchy_controls_and_contracts.tar.gz` retains the original hierarchy counterexample, actual SC bench controls, geometry repair, and documented I5/I6/I8 migrations. These receipts keep their actual scope and source hashes; independent agent reviews are same-family/provisional where marked.

The latest owner alias receipt and precise ASAP7 note are also durable at `../../refine-logs/continuation-20261104/NATIVE_AUTHORIZED_ALIAS_FINAL_RECEIPT.json` and `ASAP7_AVAILABILITY_NOTE.json`. The public same-name ASAP7 r1p7 candidate exists, but the original r1p3 include bytes remain unbound; this package makes no model-substitution or original-PDK simulation claim. M1's independently packaged current positive remains at `../open_pdk_review_20261104/CURRENT_SOURCE_NATIVE_CLOSURE.json`.

## Integrity and reproduction

From this directory, verify all delivery files and all archive members without executing their contents:

```bash
python -B verify_package.py
```

`SECRET_SCAN.json` records zero unresolved sensitive-field findings. Two fixed-hash matches were manually reviewed as nonsecrets: parent-authorization prose and an archived source-code `Bearer ` prefix plus a variable, without any key value. No environment dump, credential file or response cache is included. This is a bounded content review of the selected payload, not a claim about excluded external directories.

For a fresh run of the captured command scopes, initialize the project's documented cloud/tool environment from the checkout and print the plan first:

```bash
source scripts/cloud/env.sh
source scripts/cloud/eda-env.sh
source scripts/cloud/pdk-env.sh
.venv/bin/python results/continuation_validation_20261104/replay_commands.py --repo "$PWD" --out /tmp/n2s-validation-fresh
```

Add `--execute` to run into that new, nonexisting output directory. `--require-recorded-source` additionally refuses to execute if the supplied checkout differs from the recorded05 Python snapshot. The helper preserves the recorded test selection, maps only the original checkout/output prefixes and interpreter, and records actual arguments, source differences and results. It does not reconstruct an older checkout or promise the old totals on newer code. The unchanged original driver and core script are preserved as evidence. Tool/PDK-symbol prerequisites and any new skips must be evaluated from the new run; package verification itself needs no EDA tools or network.

## Final presentation stage

[FINAL_PRESENTATION_STAGE.json](FINAL_PRESENTATION_STAGE.json) binds the final 134-page PDF/PPT to the copied [delta receipt](final_presentation/FINAL_PRESENTATION_DELTA.json), [export lineage](final_presentation/PDF_EXPORT_LINEAGE.json), [notes compaction receipt](final_presentation/NOTES_COMPACTION_RECEIPT.json) and independent visual reviews for [001–045](final_presentation/evidence/independent_visual_review_001_045.json), [046–090](final_presentation/evidence/independent_visual_review_046_090.json) and [091–134](final_presentation/evidence/independent_visual_review_091_134.json). The first45 pages use an explicit [final binding](final_presentation/evidence/independent_visual_review_001_045_final_binding.json) to unchanged reviewed PNG bytes. All134 actual PNG hashes and final PDF/PPT bytes were checked; all420 visual XML/media/relationship entries match the full-notes parent. The packaging receipt records1263 source lines and zero bounding-box overflows.

All three reviews report zero blocking findings, with their stated overview readability, pixel-only scope and same-family/provisional limits retained. Initial046–090 findings are preserved beside their final closure; the001–045 original133-page receipt is preserved separately, while its latest receipt records both historical and final bindings through unchanged-page bytes. Final artifact hashes: PDF `039290024b07d4fcf0337509a93d379cf6adf70edee2b083f8434eacc85414f9`; PPT `6131bb965a131657c61d7a892ab1f02e912cf0b6400560dda4da40117897c27a`.

The [latest caption review](final_presentation/POST05_CAPTION_INDEPENDENT_REVIEW.json) adds an actual final108 pixel binding. Its earlier receipt remains unchanged in the post05 archive, whose hash INDEX.post05 continues to record; this loose followup is a separate later snapshot.

Only receipts are appended: no PNG/PDF/PPT duplication, no framework changes, and no new native/numerical campaign. This stage does not relabel Final05 as a later broad regression. [Prior metadata](prior_to_final_presentation/INDEX.json) and its checksum manifest preserve the base package lineage. The existing three evidence archives remain byte-identical. `append_presentation.py` preserves the exact append/verification command; it is one-shot and requires the original presentation files and no existing appended stage.

## Portable checksum-manifest correction

The original published checksum/index and observed clean-checkout failure are preserved in [integrity_correction_20261104](integrity_correction_20261104/README.md). Its top manifest incorrectly required an ignored Python bytecode cache. The current manifest uses [delivery_manifest.py](delivery_manifest.py) for an exact regular-file inventory. Only the top self-manifest and explicit runtime caches (`__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.pyc`, `.pyo`) are excluded. Nested historical `SHA256SUMS.json` files remain hashed evidence. Any symlink/nonregular node, missing/unlisted actual evidence, tampered bytes, duplicate inventory path or current-manifest expectation for a runtime cache fails verification. Benign runtime caches may be present without becoming evidence.

For checks that execute no framework/EDA work:

```bash
python -B results/continuation_validation_20261104/verify_package.py
python -B results/continuation_validation_20261104/test_delivery_manifest.py
```

Both [finalize_evidence.py](finalize_evidence.py) and the durable [append_presentation.py](append_presentation.py) use the same package-local helper; the finalizer also copies the package-local verifier/helper into its stage. Their historical one-shot inputs and destination requirements still apply. When deliberately producing a reviewed updated delivery, regenerate its manifest with:

```bash
python -B results/continuation_validation_20261104/delivery_manifest.py --write
python -B results/continuation_validation_20261104/verify_package.py
```

Regeneration records current bytes; it does not independently authenticate changed evidence. Preserve and review the previous manifest before using `--write`. The original three evidence archives and all selected actual raw/native/circuit artifacts are unchanged by this correction. The existing historical test totals are not new acceptance results.
