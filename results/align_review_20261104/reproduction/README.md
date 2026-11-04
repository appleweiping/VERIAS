# Reproduce the actual-artifact review

The package uses relative paths in `CASE_INDEX.json`. Original raw inputs, normalized inputs, drawings, actual native files, official references, and unchanged original execution reports are preserved separately. Runtime paths inside copied forensic reports describe their original execution; the case index supplies portable paths.

For the latest143-page checkpoint use the final07 matching checkout and `CURRENT_SUPPLEMENTAL_SOURCE_HASHES.json`/A104 final freeze. `current_supplemental_verification_snapshot/` preserves the exact current supplemental/annotation/extraction source files. Earlier `SOURCE_CODE_HASHES.json`, `POST05_CAPTION_SOURCE_HASHES.json` and `framework_snapshot/` remain historical final05/caption evidence; they are not the latest framework profile. The full current-source regression archive is linked separately from source-specific positive checks. Python dependencies, Xschem, ngspice, LibreOffice, and Poppler must be installed as in the framework's toolchain instructions.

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

## Charge-pump143-page checkpoint

The accepted5-page source hierarchy uses root27 plus four separate actual child-instance pages,35 leaves/130 ordered roles. Main source pagination stays on55–56; four children136–139, independent full PU/PD detail views140–141, central-output inset142, separateM1 appendix143. Both full halves retain complete mirror endpoints and overlap across VCTL/C0; the inset does not replace either full half. Root15crossings and separatedmirrorpairs remain disclosed differences from official layout. MIM p/n are source positions; numeric C remains absent.

The previous136 checkpoint is commit `fa43af93a6ae6cdb596cc42c25cc10ae8db9911c`; fullhashmap and bounded changed-page rasters are preserved in `evidence/delivery-v2-136/`. Exact priorPPT retrieval requires that commit in the matching framework checkout:

```sh
python -B reproduction/recompose_charge_checkpoint.py --repo "$N2S_REPRO_REPO" --package . --out /tmp/align143-recomposed
soffice -env:UserInstallation=file:///tmp/align143-repro-profile --headless --convert-to pdf --outdir /tmp/align143-recomposed /tmp/align143-recomposed/ALIGN_55_Review.pptx
pdftoppm -scale-to 1600 -png /tmp/align143-recomposed/ALIGN_55_Review.pdf /tmp/align143-recomposed/page
python -B reproduction/portable_review.py --repo "$N2S_REPRO_REPO" --package . --action replay --ids cdb_pm_charge_pump --out /tmp/align-charge-native-replay
```

Use this checkpoint recipe for the exact latest composition; earlier gate136 and generic render recipes remain historical. Native and physical endpoint/control proof is distinct from source pagination and independent finalPDF pixel review.

The latest current supplemental/annotation verification snapshot is under `current_supplemental_verification_snapshot/`, hash-bound in `CURRENT_SUPPLEMENTAL_SOURCE_HASHES.json`. The earlier `framework_snapshot/` remains historical; use the final07 matching checkout/full validation archive for current replay. `evidence/charge-current-source-closure/` preserves the final owner delivery,66checks (2genuine/38actualintentionalrejections),144prior-profile checks, sharedA103closure and unchanged earlier-artifact bindings. Independent copied-file currentCP replay is under `evidence/charge-portable-current-replay/`. The143ordered slide visuals/media were independently recomposed and compared in `evidence/CHARGE143_RECOMPOSITION_CHECK.json`; ZIPpartnames and notes can differ.

A104 context closure preserves explicitly parsed CASE_SENSITIVE source dialect through actual R3 geometry extraction; it does not fill source nodes/values into the drawing or claim a general native Spectre translator. The owner19actualcases,30A103cases and96defaultcases/1legacyintentional skip are recorded in `evidence/A104-source-context-closure/FINAL_FREEZE.json`. Historical A103/66-control phase reports remain unchanged and clearly separated.

Final07 is complete: core999pass/7skip/1historicalXPASS and extended1813pass/30skip, all706 captured inputs unchanged (`evidence/final07-regression/FINAL.json`). Finalize the latest inventory only after receipts settle:

```sh
python -B reproduction/finalize_charge_checkpoint.py --package . --review evidence/independent_charge_pump_presentation_review_143.json --native-closure evidence/A104-source-context-closure/FINAL_RECEIPT.json --regression evidence/final07-regression/FINAL.json
```

`CURRENT_SOURCE_NATIVE_CLOSURE.json` binds current A104 source/artifact/independent-review/final07 evidence; earlierphase receipts remain historical, without overwriting their scope.
