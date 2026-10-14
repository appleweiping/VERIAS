# FE1 -> WP0 (integrator; owner of `tests/round3/test_WP0_skeleton.py`)

**Request.** Mark the three modules FE1 implemented as no longer stubs, so
`test_WP0_skeleton.py::test_unimplemented_functions_raise_not_implemented` stops checking them for
`raise NotImplementedError`. Exact change (line 36-40, the `IMPLEMENTED` dict):

```diff
 IMPLEMENTED = {"n2s.verdict": {"_c", "make_issue", "is_error", "issues_field"},
                "n2s.schema": {"_f", "compose_verified", "compose_levels", "normalize_row", "check_row"},
                "n2s.config": {"profile", "apply_flags", "_conv", "_router", "_repr", "_set"},
                "n2s.labels": {"current_gate"}, "n2s.placers": {"register"}, "n2s.routers": {"register"},
-               "n2s.recognize_legacy": None}          # None: verbatim round-2 code, not a stub module
+               "n2s.recognize_legacy": None,          # None: verbatim round-2 code, not a stub module
+               "n2s.spice.numbers": None, "n2s.semantics": None, "n2s.display": None}   # implemented by WP-B/FE1
```

**Why.** The test fails by construction for any implemented module (it lists every function that does not raise).
On branch `r3/FE1` the three parametrizations `[n2s.spice.numbers]`, `[n2s.semantics]`, `[n2s.display]` fail for this
reason only; every other WP0 test and all of `tests/test_round2_fixes.py` pass (server, 2026-10-14, 94 passed /
3 failed). With the change applied to a copy (not committed; `r3/wp/FE1/wp0_patch_check.sh`) the file gives
82 passed, 0 failed. `test_new_module_imports_and_exports` stays in force for the three modules (their `__all__` names
all exist).

**Invariant.** No round-2 code path imports the three modules (only `netlist.py` names `Canon` under
`TYPE_CHECKING`), so `profile='r2'` output is unchanged.
