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
python verify_package.py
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
