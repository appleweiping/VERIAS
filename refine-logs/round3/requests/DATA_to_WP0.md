# Request DATA (WP-I) -> WP0 / integrator (`tests/round3/test_WP0_skeleton.py`, `tests/round3/ACCEPTANCE.md`)

## 1. Stub-module test vs implemented modules

`test_WP0_skeleton.py::test_unimplemented_functions_raise_not_implemented` fails for any function *defined* in
`n2s.designer_metrics`, `n2s.pdk` or `n2s.eda.xschem_read` that does not contain `raise NotImplementedError`. To keep
the test green without editing it, branch `r3/DATA` keeps the implementations in `src/n2s/wpi/{designer_metrics,pdk,
xschem_read}.py` and the three plan modules re-export them (same public API, `__all__` complete).

Preferred clean-up at integration (either):
- mark the three modules as implemented: `IMPLEMENTED["n2s.designer_metrics"] = None`, `IMPLEMENTED["n2s.pdk"] = None`,
  `IMPLEMENTED["n2s.eda.xschem_read"] = None`; DATA then inlines `wpi/*.py` into the facades (mechanical move), or
- keep the facade layout as is.

## 2. Acceptance manifest notes for the WP-I row

- `test_I8_benchmark_protocol.py::test_locked_new_source_test_set_is_available_and_hash_frozen` cannot be green before
  the post-freeze NSX-v1 draw (ROUND3_DECISIONS §3.1: the sample is drawn by beacon after the method freeze). Before the
  draw `D.nsx_locked` raises "drawn only after the freezes" (and `run_bench.load_set('newsrc_locked')` does not exist
  yet, WP-K). Suggest marking it "green after the draw" in ACCEPTANCE.md (not a skip: the guard is the evidence).
- `test_I1_contract_r3.py::test_k_coupling_is_part_of_the_circuit` is listed under WP-I [WP0 assignment] but it parses
  K lines with `parse_netlist` and compares with the verifier: it needs WP-A (K kept in the parsed IR) and WP-B (graph
  compares couplings). DATA's part (K kept in the LTspice benchmark IR,
  `::test_ltspice_benchmark_keeps_k_couplings`) is green.
- `test_I8_final_contract.py::test_xschem_sim_mode_primitives_are_typed_devices[*]` (WP-A with WP-I): `n2s.pdk.lookup`
  returns the right (kind, pin order) for all three lines; the parser hook is WP-A's (request DATA_to_WPA.md).
- New conflict (K9): `test_I6_hierarchy_recognition.py::test_islands_invariant_to_net_renaming` (WP-H) compares island
  partitions by **device names** between a circuit and `D.anonymize(...)`. The I8 tests require C-anon to rename
  devices (`test_anonymized_variant_renames_role_bearing_device_names`, `test_anonymized_condition_keeps_typed_rails_...`),
  so the I6 test must map names back with `an["dev_name_map"]` (or use `D.anonymize_r2`). It fails on main and on
  r3/DATA alike today (no status change), but WP-H cannot turn it green as written. Request to WP-H filed.
