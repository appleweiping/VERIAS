# Direction normalization: saved-file regression and repair

This is a fixed DEV counterexample from the stopped `formal_v2` run, not a new search or a replacement benchmark result. No model call or candidate search was made in this audit. The old failed artifact remains unchanged in `tests/round3/fixtures/readability/linear_equalizer_mirrored.drawio` and in the original run.

For `al_linear_equalizer / anchor_v3_twinE / seed 100`, all 24 candidates had passed the visibility gate. Candidate 20 was selected, then horizontal direction normalization kept vertical R/C labels on the symbol's right instead of reflecting their side. Its actual saved file acquired three severe wire collisions: C4 lines `w=3.464u`, `l=3.464u`, and R3 line `100`. They were already present in the raw file; common-source cleanup and node naming did not introduce them.

The R3 multiline label side and bounding box now follow `flipH` for vertical passives and sources. Text stays upright. Production direction normalization compares G1–G6 diagnostics from the actual serialized before/after files, line by line. A new failure reason or an increased severity rejects the mirror, keeps the selected drawing, and records `dir_mirrored=false`, `dir_ok=false` and a detailed `direction_normalization_report`. Numeric ownership margins describe the same G4 failure class, so warning-to-severe transitions are checked explicitly. Thresholds, candidate budgets and selection policies are unchanged. The guard is enabled only for `cfg.production`; historical probe verification behavior is unchanged.

`evidence/report.json` records the actual result:

- Selected pre-normalization geometry: verified, visible, zero severe/warnings.
- Old saved mirrored file: electrically verified, three severe wire collisions.
- Fixed saved mirrored file: verified and visible, zero severe/warnings, 56/56 attributes.
- Wire geometry, device geometry and dots are identical to the original mirrored artifact. Crossings remain 0, bends 43 and wire length 6,930.
- Existing VCO bundle: all 27 saved pages and actual parent-child composition still verify, with full visibility.
- Existing native hierarchy: actual xschem extraction still passes; edited-resistor and deleted-port negatives still fail. The flat native saved file also passes actual xschem re-verification. No simulation was repeated, since these native files were unchanged.

The fixed drawing is `evidence/fixed.drawio`, with SVG and PNG previews. Per-file certificates, full before/after normalization diagnostics, native extracted decks and final source manifest are included. Source manifest SHA-256: `7e79d6883360bfede1a53585dabb3eaea19e049a74180dca78b975bc0fd4a51c`.

Focused regression: `tests/round3/test_readability_geometry.py`, **29 passed**. It covers actual saved text-box reflection for resistor, capacitor and six source symbols in both orientations; the real linear-equalizer artifact; rejecting an electrically valid but visually worse mirror; and warning-to-severe rejection without a new reason. The full acceptance suite is run separately by the integration task.

Reproduce from the repository root:

```sh
export PYTHONPATH=src:.:scripts N2S_PROFILE=r3
export N2S_REPO="$PWD" N2S_DEV="$PWD" N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=1 PYTHONHASHSEED=0
python -m pytest tests/round3/test_readability_geometry.py -q
python results/round3b_mirror/audit_mirror.py --out /new/empty/mirror-evidence
```

To include the existing native/VCO compatibility evidence on the project server, add:

```sh
export N2S_XSCHEM=/media/lenovo/data2/netlist2schematic/tools/eda_bin/xschem
python results/round3b_mirror/audit_mirror.py --out /new/empty/mirror-evidence \
  --compatibility-base /media/lenovo/data2/netlist2schematic/r3/codex_20261015b/hierarchy
```

The actual isolated runtime was `.../experiment/mirror_fix/tree`, using `/media/lenovo/data2/anaconda3/envs/n2s/bin/python`. The frozen `formal_v2` source and artifacts were not modified.
