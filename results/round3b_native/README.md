# Actual repeated-cell native hierarchy

The final-source flat level-1 acceptance is also preserved in `native_flat_final`: run with `python scripts/run_native_smoke.py --out /new/empty/flat-native-result`. SPICE export, actual xschem re-netlisting and editable-file re-verification pass; Netgen reports `MATCH`; ngspice agrees on 639 values with maximum normalized error 0. The changed-resistor simulation negative control disagrees as expected. This was rerun after the hierarchy common-source bus integration; its runtime checksum list is `runtime_flat_buses.sha256`.

`native_text_refine/report.json` records an actual three-level xschem hierarchy: 5 saved cells, 2 repeated leaf instances, and 12 flattened devices. Local `internal`/`drain` names remain separate and the two branches materialize different resistor overrides (1 kΩ and 1.5 kΩ). The MOS model is explicitly `level=1`; no PDK or surrogate models are claimed.

- The saved draw.io pages and their actual parent-child electrical composition verify.
- xschem descends into the actual saved `.sch` children through generated `type=subcircuit` symbols. Its resulting netlist passes electrical attributes and every ordered cell interface.
- Netgen returns `MATCH` against the resolved numeric source reference. The original symbolic source hierarchy produces `PIN_MISMATCH`; both reports are retained. This does **not** claim that the raw parameterized hierarchy passes Netgen.
- ngspice compares the original symbolic hierarchy directly with the actual xschem hierarchy: DC, AC and transient checks agree on 1,151 values, maximum normalized error 0, no substituted models.
- Editing the saved left leaf's R1 to 1.1 kΩ fails both the electrical contract and simulation comparison. Deleting the actual top `out2` port fails the ordered interface contract; sidecar data does not recreate it.

The source is `native_text_refine/source.sp`; actual generated netlist is `native_text_refine/xschem_actual.sp`. All `.sch`, `.sym`, sidecars, negative edits, LVS logs and JSON certificates are included. The raw hierarchical Netgen result remains a documented compatibility limitation, not a passing result.

Each instance has its own native cell with effective parameters materialized. Original definitions are preserved in the source design, and repeated equal environments can reuse drawing geometry, but this backend does not claim a single parameterized native master reused across differing overrides. It does not invoke Virtuoso.

## Reproduce

Run from the repository root with xschem, Netgen and ngspice configured (on the project server, use the existing `tools/eda_env.sh` environment):

```sh
export PYTHONPATH=src:.:scripts N2S_PROFILE=r3
export N2S_REPO="$PWD" N2S_DEV="$PWD" N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=1 PYTHONHASHSEED=0
export N2S_XSCHEM=/media/lenovo/data2/netlist2schematic/tools/eda_bin/xschem
export N2S_NGSPICE=/media/lenovo/data2/netlist2schematic/tools/eda_bin/ngspice
/media/lenovo/data2/anaconda3/envs/n2s/bin/python scripts/run_hierarchy_native_smoke.py --out /new/empty/native-result
```

The output directory must be new because negative-edit bundles are retained instead of overwritten. The reusable API is `n2s.eda.hierarchy_xschem.write_hierarchy_bundle(bundle, directory)` followed by `verify_native_hierarchy(top_sch, design)`. It consumes the actual `HierarchyBundle` from `render_hierarchy` and refuses an unverified page bundle or a child symbol whose geometry cannot preserve its ordered pins.

The same positive and negative native checks were rerun after the final shared text-only refinement. Earlier `native_final` evidence is retained unchanged.

After the additional text-refinement guard, the existing positive native bundle and both edited bundles were independently re-netlisted under the final source again. Their verdicts are unchanged in `final_compatibility.json`; the simulation was not needlessly repeated because the saved native files were unchanged. The final source checksum list is `runtime_guard_final.sha256`.

Related native regressions: `tests/round3/test_EDA_xschem.py tests/round3/test_integrated_native.py`, 31 passed; the log is also saved with the hierarchy evidence. The runtime source checksum list is included. The source and extracted decks are independently available for inspection.

The use of native subcircuit symbols follows the [xschem symbol property documentation](https://xschem.sourceforge.io/stefan/xschem_man/symbol_property_syntax.html).
