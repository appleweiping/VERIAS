# EDA (WP-E) -> WP-I (owner of `src/n2s/datasets.py`)

`eda/ltspice.read_asc` is ready on branch `r3/EDA` (values, K, TEXT directives, IOPIN ports, `.asc` line ledger,
rejection of unsupported symbols by name). Three WP-E acceptance tests read the LTspice benchmark through
`datasets.circuits_ltspice()` and wait for it to use `read_asc`:
`test_I7_identity_and_names.py::test_I7_ltspice_values_match_an_independent_symattr_scan`,
`test_I7_input_completeness.py::test_I7_ltspice_mutual_inductance_directive_not_dropped`,
`::test_I7_ltspice_device_values_are_kept`. With the change below applied to a throwaway copy (server script
`r3/wp/EDA/eda_patchcheck.py`, nothing committed) all three pass; see the GUARD note at the end.

1. **Loader.** In `circuits_ltspice()` replace the round-2 reader by
   ```python
   from .eda.ltspice import read_asc, read_asc_file
   c, sch = read_asc(text, "lt_" + p.stem, profile=<profile>)   # or read_asc_file(p, "lt_" + p.stem, profile=...)
   stats = c.meta["extract_stats"]                              # what extract(sch) returned in round 2
   ```
   keeping your existing exclusions (`sch.meta.get("unsupported")` is still set by the shared geometry reader;
   `c.meta["asc_ledger"].complete is False` says the same with `file:line` reasons for the manifest), the unattached-pin
   rule, the duplicate-name rule and `add_ltspice_dots(sch)`. Connectivity is unchanged by construction (same geometry
   reader, same `extract`); `tests/round3/test_EDA_ltspice.py::test_every_value_text_is_in_the_ir_and_connectivity_is_unchanged`
   checks r3 == r2 pins on every admitted file.
2. **Profile.** `profile='r2'` returns exactly the round-2 IR (no values, no K): use it for the r2 bit-identity smoke
   (`lt_Example_of_mutually_coupled_inductors` is one of the 12 smoke circuits and gains a K device under r3).
   `profile='r3'` is what the acceptance tests above need (the default of `read_asc`).
3. **Decoding.** `read_asc_file` decodes UTF-16 / UTF-8 / Latin-1 (`decode_asc`); `p.read_text(errors="ignore")` drops
   LTspice's `µ` (byte 0xB5 in the Latin-1 files: `16µ` becomes `16`, a factor 1e6). Prefer `read_asc_file`.
4. **Flags.** Copy `c.requires` into the item: `item["requires"] = set(c.requires)` -
   `test_I1_final_contract.py::test_ltspice_k_and_function_circuits_are_flagged` reads `it.get("requires")` on the
   item dict ({'K'} for K files, {'func'} for `.func`/`.function`).
5. **GUARD interaction (needs the lead, see EDA_to_WP0.md conflict K9).** With K couplings as `coupling` devices the two
   Weave-reader GUARDs fail as written (`test_I7_GUARD_...`: comparable 46 < 50; `test_I1_final_contract.py::test_GUARD_...`:
   `KeyError: 'K1'`) although connectivity agrees on every file (0 disagreements).
