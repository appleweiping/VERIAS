# Public ALIGN VCO hierarchy

Source: `ALIGN-public/examples/vco_dtype_12_hierarchical`, copied as `vco_flat_buses/source.sp`. This is the complete public input, not a reduced demonstration: 4 definitions, 26 child instances, 27 actual pages, 144 transistor leaves and 27 ordered root ports.

`vco_flat_buses/verification.json` certifies all 27 actual saved pages, all 27 pages' full visibility, and the fully composed output reconstructed from their actual electrical geometry. It passes electrical attributes, child-page binding and ordered interfaces. The 3 formerly failing macro pages now use boxes sized to their interfaces and one physical orthogonal channel per signal net. Only supply, bias and clock connections use repeated local named stubs. Original definition and instance records remain intact; equal cell/environment pairs reuse geometry, while each instance retains an independent linked page and local namespace.

The saved-file geometry audit checks all 74 macro signal terminals without any net-name or hidden-metadata union. Actual interblock wires and feedback channels remain present. `vco_flat_buses/edits` preserves two actual modified documents and full failing certificates: removing an `on<1>` signal branch, and adding a junction dot at the crossing of distinct `oo<1>`/`on<1>` nets. Both the page gate and composed output reject these edits.

The leaf generation path now reuses `cleanup_common_source_buses` after the initial saved-file electrical check. Eight repeated `diff2sing_v1` pages have their MP3/MP4 common-source bus made literally horizontal at y=320, eliminating the 10 px jog. The original T dot, device and pin positions stay fixed. Cleanup is accepted only after another actual-file electrical/visibility check and a junction-dot audit. `before_cleanup` preserves the actual input pages; `bus_acceptance.json` verifies all 8 before/after pairs, and the manifest records their separate geometry metrics. Each edited page changes from 9 to 8 bends, retains wire length 2840 px, and retains zero crossings and zero substitute wire labels. This step changes wire geometry and is not described as the earlier text-only edit.

The first shared readability revision is retained in `vco_release`: 27/27 electrical pages passed, and 19/27 passed full visibility. The remaining 8 repeated one leaf layout with MP2 text too close to a branch dot. A broad route-obstacle expansion was rejected because it blocked legal pin exits (`vco_dot_clearance` preserves the failed trial). The final bounded text-only refinement keeps the original G1–G6 thresholds and repairs all 8 repeated pages. Its certificate and actual saved-file geometry comparison are retained separately in `vco_text_refine`.

## Reproduce

Run from the repository root:

```sh
export PYTHONPATH=src:.:scripts N2S_PROFILE=r3
export N2S_REPO="$PWD" N2S_DEV="$PWD" N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=1 PYTHONHASHSEED=0
python scripts/render_design_hierarchy.py data/raw/align_examples/vco_dtype_12_hierarchical.sp \
  --top vco_dtype_12_hierarchical --out /new/vco --time-limit 1
python scripts/audit_hierarchy_channels.py data/raw/align_examples/vco_dtype_12_hierarchical.sp \
  /new/vco/hierarchy.drawio --top vco_dtype_12_hierarchical --out /new/vco/edits
python -m pytest tests/round3/test_explicit_hierarchy.py tests/round3/test_hierarchy_render.py -q
```

The server Python is `/media/lenovo/data2/anaconda3/envs/n2s/bin/python`. No LLM or paid API is used. `text_refine_tests.log` records 46 passing tests on the text-refinement runtime: 15 hierarchy tests and 31 xschem/native tests. The hierarchy cases include repeated parameter overrides, equal-to-default explicit overrides, changed child links/pages/port order/attributes, a physical branch cut and a false crossing dot. The independent native hierarchy result is under `../round3b_native`.

Open `vco_flat_buses/hierarchy.drawio` to navigate all 27 editable pages. Per-page draw.io and SVG files, manifest and full page certificates are retained. `top.png` and `diff2sing.png` are actual draw.io exports. The top has many parallel channels and remains wide; no claim of minimum crossing count or optimal macro placement is made. `runtime_flat_buses.sha256` identifies the final snapshot; earlier checksum lists and trial files remain as evidence.

The subsequent guard against transferring a visibility defect to another label was checked by regenerating the entire VCO with the final source. `final_compatibility.json` proves all 27 individual draw.io pages plus the linked document are byte-identical to `vco_text_refine`, with all electrical, composition and visibility gates still passing. The same final source independently re-netlisted the saved native hierarchy: its positive case passes, and both native negative edits remain rejected. `runtime_guard_final.sha256` identifies that final snapshot. The 46-test suite was not repeated for this guard; the actual saved-file compatibility replay was run instead.

After the later common-source bus integration, `bus_tests.log` records 22 passing hierarchy-render, wire-cleanup and junction-presentation tests. The complete VCO and its actual wire-cut/false-dot edits were regenerated and reverified. The final-source flat xschem/Netgen/ngspice smoke is preserved in `../round3b_native/native_flat_final`; the repeated-cell native evidence remains alongside it.
