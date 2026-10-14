# ENG2 -> WP0 (integrator; owner of `tests/round3/test_WP0_skeleton.py`)

**Request 1 (stub check).** ENG2 implemented the three WP0 stub modules it owns. Mark them as no longer stubs so
`test_WP0_skeleton.py::test_unimplemented_functions_raise_not_implemented` stops requiring `raise NotImplementedError`
in their functions (same change as FE1's, `IMPLEMENTED` dict, lines 36-40):

```diff
-               "n2s.labels": {"current_gate"}, "n2s.placers": {"register"}, "n2s.routers": {"register"},
+               "n2s.labels": {"current_gate"}, "n2s.placers": None, "n2s.routers": None, "n2s.contacts": None,
```

On branch `r3/ENG2` the parametrizations `[n2s.placers]`, `[n2s.routers]`, `[n2s.contacts]` fail for this reason only;
every other WP0 test and all of `tests/test_round2_fixes.py` pass (server, 2026-10-15). `config.py` needs no change:
ENG2's new config API lives in `EngineConfig` (methods `active`, `current_label_gate`, `assign`, `diff`,
`field_names`), which the test already treats as implemented (`IMPLEMENTED_METHODS["EngineConfig"] = "*"`).
`test_new_module_imports_and_exports` stays in force (every `__all__` name exists).

**Request 2 (conflict K9, new).** `tests/round3/test_I5_component_attribution.py::test_engine_config_maps_every_ablation_flag[default]`
pins the ROUND-2 defaults (`gate_side == 'heuristic+local'`, ...) for an empty N2S_ABL. It passes under the default
profile (r2). Under `N2S_PROFILE=r3` it fails by construction, because METHOD_V3 §3.3 / §7.1 removes `_optimize_flips`
from the r3 profile (`R3.gate_side = 'heuristic'`). When the profile default flips at the freeze, read the test as a
statement about `profile('r2')` (e.g. run it with `N2S_PROFILE=r2`, or have it call `EngineConfig.from_env({..., 'N2S_PROFILE': 'r2'})`).
ENG2 did not edit the test.

**R-3 evidence (r2 bit identity).** `r3/wp/ENG2/smoke.sh` (server) ran WP0's `smoke_wp0.py` on the ENG2 tree and
compared with WP0's round-2 reference `r3/wp0/smoke3_before`: 36/36 artifacts (.drawio + .cands.json) byte-identical,
results.jsonl (24 rows, every metric) byte-identical, 0/95 CP-SAT solves at the wall cap; plus the 24 SVG renders of the
smoke drawings (round-2 `render.py` vs ENG2 `render.py`) byte-identical. Log: `r3/wp/ENG2/smoke_eng2/compare.out`.
