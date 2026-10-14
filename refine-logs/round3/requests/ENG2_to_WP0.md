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

**Harness record: libavoid gate (plan §5.1 10-24, ACCEPTANCE WP-F "libavoid gate result recorded").**
- Command (server, ENG2 sandbox): `bash r3/wp/ENG2/gate.sh` = `scripts/run_factorial.py --set ag_main_sl --blocks
  libavoid_gate --workers 6 --timeout 900` (pinned env PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2, profile
  r2, P=anchor seed 0, O=heuristic+local, Rep=stub/terminal, pitch ladder, no label fallback).
  Rows: `r3/wp/ENG2/fx/libavoid_gate_agdev.jsonl` (+ `.summary`, `.log`, `.analysis.txt`); earlier adapter versions
  `_v1` / `_v2` kept next to it.
- Result (2026-10-15, adapter v3 = commit 5a2b993): **libavoid passes on 82/90 AG-dev S-L circuits (91.1%) at some
  rung, 61/90 at rung 0**; ANCHOR's router 90/90 (88 at rung 0). The gate used is the **round-2 exactness gate**
  (`graph.equivalent strict` on the re-read draw.io): WP-C's certificate (`binding.verify_file`) is not merged, so the
  formal "certified" gate must be re-run with it (same command; `run_factorial` switches to the certificate
  automatically when `verify_file` stops raising NotImplementedError). Contact audit of every kept drawing:
  0 T-contacts, 0 collinear overlaps, 0 pin touches. H1 router contrast on the same rows
  (`analyze_factorial.py`): ANCHOR vs libavoid GMR of (1+X) 0.694 [0.631, 0.760] on the 82 complete pairs, ITT bounds
  0.684-0.946, Wilcoxon ITT p = 9.4e-11 (development data, descriptive).
- Adapter history: v1 (enum `.value` passed to setRoutingParameter -> wrong parameters, 74/90), v2 (enum objects,
  pin segments not nudged, straight representation stubs, electrical-only checks, 76/90), v3 (snap variants for
  nudged segments + own-tree trimming, 82/90). Failing: ag1072, ag0217, ag1197, ag2251, ag1103, ag0804, ag0438,
  ag1955 (residual collinear overlaps after snapping; the leftover labels cannot be placed).

**R-3 evidence (r2 bit identity).** `r3/wp/ENG2/smoke.sh` (server) ran WP0's `smoke_wp0.py` on the ENG2 tree and
compared with WP0's round-2 reference `r3/wp0/smoke3_before`: 36/36 artifacts (.drawio + .cands.json) byte-identical,
results.jsonl (24 rows, every metric) byte-identical, 0/95 CP-SAT solves at the wall cap; plus the 24 SVG renders of the
smoke drawings (round-2 `render.py` vs ENG2 `render.py`) byte-identical. Log: `r3/wp/ENG2/smoke_eng2/compare.out`.
