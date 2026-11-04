# Reproduce the actual-artifact review

The package uses relative paths in `CASE_INDEX.json`. Original raw inputs, normalized inputs, drawings, actual native files, official references, and unchanged original execution reports are preserved separately. Runtime paths inside copied forensic reports describe their original execution; the case index supplies portable paths.

Use a framework checkout matching `SOURCE_CODE_HASHES.json` for the full final05 replay, with the caption-only correction recorded in `POST05_CAPTION_SOURCE_HASHES.json`. `framework_snapshot/` preserves the exact relevant verification/rendering source bytes for review. The full final05 regression predates that decorative caption correction; its focused checks and fresh 76-device/254-role check are recorded separately. Python dependencies, Xschem, ngspice, LibreOffice, and Poppler must be installed as in the framework's toolchain instructions.

From this review directory, use the actual checkout path:

```sh
N2S_REPRO_REPO=/path/to/Netlist2Schematic
python reproduction/portable_review.py --repo "$N2S_REPRO_REPO" --package . --action verify-files
python reproduction/portable_review.py --repo "$N2S_REPRO_REPO" --package . --action replay --out /tmp/align55-native-replay
python reproduction/portable_review.py --repo "$N2S_REPRO_REPO" --package . --action render --out /tmp/align55-render
soffice -env:UserInstallation=file:///tmp/align55-repro-profile --headless --convert-to pdf --outdir /tmp/align55-render /tmp/align55-render/ALIGN_55_Review.pptx
pdftoppm -scale-to 1600 -png /tmp/align55-render/ALIGN_55_Review.pdf /tmp/align55-render/page
```

`--action replay --ids prim_cm cdb_lfa_comparator_clocked cdb_lfa_five_transistor_ota_v2` was tested against the copied relative files: primitive and supplemental profiles passed; the exact retained ASAP7 include remained external-context blocked. This is an expected blocked status, never an additional native pass. Original-model numerical simulation is not attempted by this structural replay.

`--action render` reads accepted saved artifacts, never searches or changes connectivity. It reproduces source-kind labels and complete original raw-source notes, explicit child-boundary captions, the four overlapping clock details, and the historical-control qualification on the separate SKY130 appendix. The overlap rule uses actual owner body/text boxes, retains the previous font floor, and increases overlap until every complete symbol and full instance/master caption occurs in at least one tile. The caption derivative is already present in the copied actual root drawing/SVG.

`executed/` contains the exact cloud composition, source-note, crop, caption, native-replay, and check helpers. Their execution-time paths are retained for audit, with `HELPER_HASHES.json`; the adapter above resolves the relative case index for a new workspace. `PRESENTATION_REPAIR_RECEIPT.json` and `CAPTION_PRESENTATION_DELTA.json` bind the presentation-only changes. Original 133-page failure rasters and hashes remain in `evidence/presentation-before-final/`.

PPTX ZIP timestamps and workspace paths in notes can differ after reproduction. Compare actual source/drawing/native hashes, page counts, source bounds, viewport geometry, and rendered pixels rather than expecting byte-identical ZIP files.

The final notes compaction preserves every raw/normalized source paragraph and all visual slide/media XML bytes, replacing repeated full status dumps with concise current status plus relative full-record/hash pointers. This avoids a measured63MB notes expansion and12.9GB LibreOffice load. `NOTES_COMPACTION_RECEIPT.json` records the exact pre/post PPT hashes and visual-entry identity; the full-status backup remains in the prior-presentation evidence.

## Gate-driver136-page checkpoint

The accepted gate-driver comparison is page57; measured actual-SVG details134–135 retain128SVGunits of overlap and the complete M14 body+caption in one tile. M1 moves to136. The previous134-page PPT/PDF/index/fullPNGhash map is preserved in `evidence/delivery-v1-134/`. Its independent receipts remain historical, with the new changed-page review linked separately. Strict admission stays47/8; the new type context supplies a structural PMOS signature, without original HVT model recovery. The exact upstream declaration files are under `inputs/context/gate_driver_official_schema_v1/`.

The independent-output-directory check is `evidence/GATE136_RECOMPOSITION_CHECK.json`: all427 slide/media entries agree visually; two alt-description cache filenames differ only by workspace-path hash.

To reproduce this checkpoint without repeating search, use the preserved checkpoint and copied accepted artifacts:

```sh
python -B reproduction/recompose_gate_checkpoint.py --repo "$N2S_REPRO_REPO" --package . --out /tmp/align136-recomposed
soffice -env:UserInstallation=file:///tmp/align136-repro-profile --headless --convert-to pdf --outdir /tmp/align136-recomposed /tmp/align136-recomposed/ALIGN_55_Review.pptx
pdftoppm -scale-to 1600 -png /tmp/align136-recomposed/ALIGN_55_Review.pdf /tmp/align136-recomposed/page
python -B reproduction/portable_review.py --repo "$N2S_REPRO_REPO" --package . --action replay --ids cdb_pm_gate_driver_dldo --out /tmp/align-gate-native-replay
```

`--action render` describes the earlier generic source-driven presentation recipe; use the checkpoint recompose command above for the exact136-page gate update and its custom measured detail overlap. `check_render_no_cache.py` uses Poppler's `-i` switch to avoid extracting redundant image caches.

Finalize inventory with `python -B reproduction/finalize_gate_checkpoint.py --package .` after all receipts/documents settle. It checks50 actual selected byte copies against preserved49-case hashes plus the gate artifact and excludes only recognized caches. Do not edit data after the final hash freeze.
