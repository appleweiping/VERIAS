# Request M3 -> WP0 / integrator (owner of `tests/round3/ACCEPTANCE.md`), 2026-10-14

ACCEPTANCE.md line 231 says the METHOD_V3 tests are added "when frozen". WP-M3 now has a green probe-engine suite on
branch `r3/M3`. Please add this section (verbatim proposal) to `tests/round3/ACCEPTANCE.md`:

```
## WP-M3 — probe engine (METHOD_V3 §6.1, §6.6 F5, §7.1)

| Gate | Node ids / command |
|---|---|
| probe-engine unit tests (targets `probe.m3`; the production WPs retarget the same assertions to `n2s.*` when they port) | `tests/round3/test_M3_arrangement.py`, `test_M3_blockwise.py`, `test_M3_drawing.py`, `test_M3_search.py`, `test_M3_flags.py`, `test_M3_components.py`, `test_M3_ports.py` (all; `test_M3_drawing.py::test_containers_follow_selected_arrangement_quotient_ok` is skip-marked: containers are WP-G/WP-H output features, not part of the probe search) |
| the five §6.1 ports | `tests/round3/test_M3_ports.py` (all) |
| ZS/ZL equal judge 2 `J1_lvl.py` on 3 fixtures | `tests/round3/test_M3_arrangement.py::test_zsrc_matches_judge_probe_on_fixtures[*]` |
| frozen splits | `tests/round3/test_M3_components.py::test_split_assignment_is_frozen` (`data/splits/dev_splits_r3.json`, sha256 in `data/splits/dev_splits_r3.sha256`) |
| F5 go/no-go | harness: `python -m probe.m3.run_f5 run` twice + `compare` on pw-server `r3/m3/f5/` (`f5_gate.out`) |
```

Notes for the manifest:
- The §7.2 table assigns `test_M3_*.py` files to WP-H/P/G/J/K/I. WP-M3 wrote them against the probe engine (one import
  line per file selects the engine). When a production WP ports a module, it copies the test, switches the import to
  `n2s.*`, and adds the copy under its own WP row; the probe-engine originals stay as the oracle.
- `test_M3_designer_gold.py` (WP-I: LTspice designer mirror pairs from pins, ALIGN `.const.json`, reference
  acceptance, tau under C-raw rename) is not written by WP-M3 (WP-I's files and data).
- The suite needs `ortools` (it importorskips without it) and runs in about 4 minutes on pw-server.
