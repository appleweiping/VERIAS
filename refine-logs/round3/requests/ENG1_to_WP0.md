# ENG1 (WP-H / WP-P) -> WP0 / integrator (tests/round3, ACCEPTANCE.md, ownership matrix)

1. **Profile gate for the WP-H / WP-P rows.** The acceptance tests call `recognize(c)` / `place(c, st)` without a
   configuration; profile r2 (the default of `EngineConfig.from_env`, plan §3.1 "flags, not forks") keeps round 2
   bit-identical, so these rows are green under `N2S_PROFILE=r3`:
   `PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2 N2S_PROFILE=r3 pytest <WP-H/WP-P nodes>`.
   At the 10-27 flip they turn green by default; the R-3 smoke then needs `N2S_PROFILE=r2`. Please record this gate
   command in ACCEPTANCE.md.
2. **S10** (retire `test_I6_hierarchy_recognition.py::test_grouped_drawio_reads_back_identically[True]`): ENG1 may
   not edit the I6 test files; please apply `pytest.param(True, marks=pytest.mark.skip(reason="superseded:
   ACCEPTANCE.md S10"))`.
3. **K1 / K7**: adjusted assertion in `tests/round3/test_ENG1_contract.py::test_flatten_keeps_path_and_instance_parameters_k1`
   (xfail until WP-A flatten). Please replace the body of `test_I6_final_contract.py::test_flatten_keeps_path_and_instance_parameters`
   with it (and strengthen `test_I6_hierarchy_recognition.py::test_flatten_keeps_instance_hierarchy` the same way).
4. **WP0 skeleton check.** `test_unimplemented_functions_raise_not_implemented` requires every function of
   `n2s.roles / canon / hierarchy / containers` to contain `raise NotImplementedError`; the implemented functions
   keep a NotImplementedError branch for unsupported arguments (modes, kinds, empty inputs). Please add the
   implemented names to `IMPLEMENTED` (or exempt these four modules) so the guards can be simplified later.
5. **New module** `src/n2s/arrangement.py` (owner WP-H): the METHOD_V3 §2.2-2.5 arrangement objects and generators,
   re-exported by `hierarchy.py` (METHOD_V3 places them in hierarchy.py; a separate module keeps them out of the WP0
   stub check). Please add it to the ownership matrix (plan §3.3) under WP-H.
6. **Two documented reconciliations inside WP-H** (no test edits needed, recorded for the lead):
   - axis groups unite seeds of one common node (and derived pairs with their first parent seed), not seeds linked only
     by an agreeing mirrored net: with one shared axis, TRI's two tails compete for one slot and
     `test_I6_hierarchy_recognition.py::test_valid_pairs_keep_mirror_symmetry_and_tail_on_axis` becomes a coin flip;
     agreement still steers the joint selection (beta);
   - block-size control merges a tiny signal-path stage (input / gain / output) only into a stage of the same role:
     `test_I6_final_contract.py::test_stage_hierarchy_bias_amp` requires the 2-device output stage (M6, M7) while
     `test_I6_review2_contract.py::test_block_size_control` requires no tiny non-bias stage on LADDER (satisfied).
7. **DATA's K9** (`test_islands_invariant_to_net_renaming` must map the anonymized device names back with
   `an['dev_name_map']` once datasets.anonymize renames devices): agreed from WP-H; the island shim (rule L1) returns
   the connected components after rails, so the mapped partitions are equal.
8. **Harness results (server, r3/wp/ENG1):** prototype oracle 26/26 (`tests/round3/test_ENG1_oracle.py`); renaming
   invariance (`inv_ag.py`, name_free, AnalogGenie 2917): 2910 identical + 7 identical up to WL ties (3 recognition
   ties as in the prototype, 4 from block-size control), 0 different; declared mode AG-dev 107/107, AG-test 90/90,
   LTspice 54/54, ALIGN 30 + 3 ties; profile r2 smoke (`smoke_wp0.py` vs `r3/wp0/smoke3_before`): 36/36 artifacts and
   24/24 metric rows byte-identical.
