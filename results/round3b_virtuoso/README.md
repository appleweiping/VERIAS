# Round3b measured-master Virtuoso handoff

**Preferred final handoff: `final_mirror_source/evidence/flat` and
`final_mirror_source/evidence/hierarchy`.** These were regenerated after the final
passive/source text-side and post-selection mirror normalization fixes.
`final_mirror_source/offline.log` records both saved source drawings and native
adaptations passing; `final_mirror_source/regression.log` and XML record all 29
existing backend/adaptation tests passing. `final_mirror_source/runtime_manifest.json`
records 108 source/probe/script/test/dependency hashes and the runtime archive SHA;
all were checked after transfer before execution. This run used one worker.
`comparison.json` in that directory confirms unchanged electrical, visibility,
adaptation and negative-control outcomes against `finalsource/`. Both
`finalsource/` and `evidence_final/` remain unchanged historical evidence.

This is **offline execution evidence, not native Virtuoso acceptance**. The
2026-10-16 environment checks in `environment_windows.json` and
`environment_server.json` expose no `virtuoso`, `icfb`, `spectre`, `si`, configured
PDK/license variables or common Cadence installation directories. The bounded
check is not a full-disk inventory. Native version/license/model validation is
unavailable; every package retains `native_execution: not_run` and
`native_netlist_verified: false`.

The baseline is synchronized commit `3c61bb3` plus this round's shared working
tree. Execution used an isolated snapshot at
`/media/lenovo/data2/netlist2schematic/r3/codex_20261015b/virtuoso`, never the old
frozen benchmark tree. `final_mirror_source/evidence/code_sha256.json` identifies the exact
adapter, SKILL support and production export script used. This directory does not
change any previous round3 result or benchmark number.

## Executed cases

| Case | Source/drawing | Native IR | Offline result |
|---|---|---|---|
| `final_mirror_source/evidence/flat` | Real saved draw.io, verified and fully visible | 1 cell, 3 devices, 6 pins | Adapted and routed; no label fallback; injected short rejected |
| `final_mirror_source/evidence/hierarchy` | Real saved 5-page hierarchy, verified and fully visible | 5 instance-scope cells, 8 total instances, 20 pins | Adapted and routed; top `vss` explicitly uses named wire stubs; injected short rejected |

Both cases use deliberately **synthetic, non-PDK** measured masters labelled
`OFFLINE_FIXTURE`. Their horizontal pins are 0.8 native units apart, so they
cannot rigidly fit the old 0.6-spacing resistor drawing. Local native placement
and routing use the configured pin access coordinates and bboxes. The original
functional order is retained; spacing expands when required. An explicit
hierarchy with a repeated middle cell and repeated leaf divider is preserved.

The native adapter does not require PDK pins to match the draw.io symbol exactly.
It rejects incorrect pin maps, off-grid access, overlapping bodies, accidental
shorts and disconnected anchors. Full physical routing is required by default.
The hierarchy fixture explicitly enables same-name wire-stub fallback and logs
the affected net; this is not presented as a fully physical unbroken wire route.
No source model/parameter/pin-order contracts are weakened to obtain a pass.

Each case contains source plus source hash, saved draw.io, source-file certificate,
portable original IR, template mapping, synthetic measurement TSV and a compiled
handoff package. `compiled/` contains adapted IR, geometry audit, native import
SKILL/support, expected post-check DB records, lossless name map, source-context
sidecar, netlisting request and SVG bbox/pin previews. Those SVGs show construction
geometry, not Cadence screenshots. No `native_actual.tsv` was manufactured.
`source_selfcheck_not_native.json` is explicitly a parser/semantic self-check on
the source, not an independent native-netlister result.

## Exact reproduction

From the repository/snapshot root on the server:

```bash
export PYTHONPATH=src:.
export N2S_PROFILE=r3 N2S_REPO="$PWD" N2S_DEV="$PWD"
export PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
PYTHON=/media/lenovo/data2/anaconda3/envs/n2s/bin/python
"$PYTHON" scripts/run_virtuoso_offline.py --output NEW_EMPTY_DIRECTORY
"$PYTHON" -m pytest -q tests/round3/test_virtuoso_backend.py \
  tests/round3/test_virtuoso_geometry.py --junitxml=regression.xml
```

Python was 3.11.17. The latest `final_mirror_source/regression.log` and
`final_mirror_source/regression.xml` record **29 passed in 2.06 s**, including nonrigid adaptation, bbox-driven
spacing, repeated children with different parent pin spans, explicit fallback,
measurement identity/access selection, actual DB coordinate/master tampering,
context preservation, changed model/value/device count and top port order.

The preserved correctness chain was checked earlier with the following exact
selection (no global `N2S_PROFILE` override for the mixed legacy/strict tests):

```bash
PYTHONPATH=src:. /media/lenovo/data2/anaconda3/envs/n2s/bin/python -m pytest -q \
  tests/round3/test_integrated_frontend.py \
  tests/round3/test_FE2_frontend.py::test_lenient_mode_keeps_the_rejections_in_the_ledger \
  tests/round3/test_FE2_frontend.py::test_mvp_rejections_name_the_statement \
  tests/round3/test_FE2_frontend.py::test_arity_mismatch_against_the_definition_is_rejected \
  tests/round3/test_VERG_engine.py::test_attribute_relation_and_orientation_changes_are_not_equivalent \
  tests/round3/test_VERG_engine.py::test_cards_and_expressions_are_compared \
  tests/round3/test_VERG_engine.py::test_explicit_binding_anchors_drawn_nets_by_visible_name \
  tests/round3/test_VERG_engine.py::test_drawn_references_resolve_through_the_device_binding \
  --junitxml=contract_regression.xml
```

`contract_regression.log` and XML record **29 passed**. Across the two selections:
**58 passed, zero failed/skipped** in that earlier acceptance. The mirror-source
compatibility run repeated only the 29 backend/adaptation tests plus the two
offline packages. This is a focused acceptance selection, not a claim that all
historical research tests were rerun.

## Actual laboratory handoff

Follow `docs/VIRTUOSO_PROTOTYPE.md` for the exact `measure-script`,
`apply-measurements`, `compile`, CIW `load`, `audit-db` and `audit-netlist`
commands. Replace all synthetic masters, pin masters, target library and CDF
properties with inspected laboratory mappings; do not run these synthetic
mappings as if they were a real PDK.

Measurement preserves terminal role selection and lists every pin/figure access;
it never infers model identity or automatically confirms a mapping. Native
import rechecks actual pin coordinates and bbox before creation, then checks and
saves the native DB and dumps actual master identities, transformed pin positions,
incidence and properties. Generated hierarchy symbol bboxes still require actual
lab pin-glyph extent validation; a mismatch must stop rather than be ignored.

An approved lab `context_procedure(cv cellKey n2sPackageDir)` must handle source
models/design variables/includes/globals before those designs can compile; the
sidecar preserves their source meaning even when no such procedure exists.
The native netlist interface preserves ordered cell ports, source-to-native
instance names and model/parameter context. `audit-netlist` checks an actual
supported SPICE deck with explicit native-to-source binding. It cannot establish
native provenance or simulation success by itself. Actual Virtuoso execution,
native netlisting and DC/AC/transient agreement remain **not run**.
