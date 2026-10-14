# EDA (WP-E) -> WP0 (integrator; owner of `tests/round3/test_WP0_skeleton.py` and `tests/round3/ACCEPTANCE.md`)

## 1. Mark the WP-E modules as implemented

`test_WP0_skeleton.py::test_unimplemented_functions_raise_not_implemented` fails by construction for implemented
modules (8 parametrizations on branch `r3/EDA`: `n2s.eda.names`, `n2s.eda.spice_out`, `n2s.eda.ltspice`,
`n2s.eda.xschem`, `n2s.reverify`, `n2s.simcheck`, `n2s.cli`, `n2s.eco`); every other WP0 test passes (74/82).
Change (the `IMPLEMENTED` dict):

```diff
                "n2s.recognize_legacy": None,          # None: verbatim round-2 code, not a stub module
-               "n2s.spice.numbers": None, "n2s.semantics": None, "n2s.display": None}   # implemented by WP-B/FE1
+               "n2s.spice.numbers": None, "n2s.semantics": None, "n2s.display": None,   # implemented by WP-B/FE1
+               "n2s.eda.names": None, "n2s.eda.spice_out": None, "n2s.eda.xschem": None,  # implemented by WP-E/EDA
+               "n2s.eda.ltspice": {"decode_asc", "read_asc", "read_asc_file", "_kv_tokens", "_directive_statements"},
+               "n2s.reverify": None, "n2s.simcheck": None, "n2s.cli": None, "n2s.eco": None}
```
(`eda.ltspice.write_asc` is the I7 full-fix LTspice writer and still raises `NotImplementedError`, so that module keeps
the check for it.) `test_new_module_imports_and_exports` stays in force: every `__all__` name exists. Measured on a
throwaway copy of the branch with this change (server, 2026-10-15): `test_WP0_skeleton.py` 75 passed, 0 failed (the 7
modules marked `None` leave the parametrization).

**Invariant.** No round-2 code path imports these modules (`netlist.py` names `NameMap` under `TYPE_CHECKING` only), so
`profile='r2'` output is unchanged; `tests/test_round2_fixes.py` 12/12 on the branch.

## 2. Conflict K9 (needs the lead): K couplings as devices vs the two Weave-reader GUARDs

Plan §2.2 makes a K coupling a `Device(kind='coupling')`, and the WP-E acceptance test
`test_I7_input_completeness.py::test_I7_ltspice_mutual_inductance_directive_not_dropped` asserts `"K1"` among the
device names. Once `datasets.circuits_ltspice` reads through `eda.ltspice.read_asc` (request EDA_to_WP-I), the two
GUARDs written before K support fail although connectivity agrees on every file:

- `test_I7_identity_and_names.py::test_I7_GUARD_ltspice_reference_connectivity_agrees_with_weave_reader`: files with a
  K device become "not comparable" (`SPICE_LETTER` has no `coupling`), comparable drops 50 -> 46 < 50 (5 K files:
  diode-ring-mixer, Example-of-mutually-coupled-inductors, Transformer-step-down-2-1/-5-1/-up);
- `test_I1_final_contract.py::test_GUARD_ltspice_reference_ir_matches_weave_reader`: `inst[d.name]` raises
  `KeyError: 'K1'` (a coupling has no symbol).

Proposed resolution (GUARD semantics unchanged: Weave compares pin partitions, and a coupling has no pins):
```diff
# test_I7_identity_and_names.py
-SPICE_LETTER = {"nmos": "M", ..., "subckt": "X"}
+SPICE_LETTER = {"nmos": "M", ..., "subckt": "X", "coupling": "K"}
 ...
-        for d in c.devices:
+        for d in c.devices:
+            if not d.pins:            # K couplings: no pins, nothing for a pin-partition reader to compare
+                continue
# test_I1_final_contract.py
-                                       f"{VAL.get(d.kind, '1')}" for d in c.devices] + [".end"]
+                                       f"{VAL.get(d.kind, '1')}" for d in c.devices if d.pins] + [".end"]
```
Measured on a patched throwaway copy: with these two edits both GUARDs are green again with the r3 loader
(connectivity disagreements 0). Alternative if the lead prefers: keep K out of `c.devices` (then the K acceptance test
must read `c.requires`/a coupling list instead of device names).

## 3. ACCEPTANCE.md notes for the WP-E row

- `test_I7_output_fidelity.py::test_I7_value_changed_in_edit_data_is_caught` needs the WP-D/WP-G `<object>` device
  cells (it `pytest.fail`s on bare mxCell by design). `reverify` already handles the case: emulated in
  `tests/round3/test_EDA_reverify.py::test_edit_data_on_a_wrapped_cell_with_placeholders`.
- The "to be written by WP-E" items exist: randomized `parse(write_spice(c)) == c` =
  `tests/round3/test_EDA_spice_roundtrip.py::test_randomized_parse_write_spice_round_trip[*]` (60 decks) and
  `::test_randomized_ir_names_round_trip[*]` (30 IR fixtures); extractor differential test (20 circuits) =
  `tests/round3/test_EDA_xschem.py::test_extractor_differential_on_identical_geometry`.
