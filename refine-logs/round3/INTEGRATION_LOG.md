# Round 3 — integration log

Kept by the integrator. One entry per merge into `main`: group, branch and commit merged, integration fixes made by
the integrator (any file, kept minimal), the gates run on the server and their results, and the requests still open.
Server sandbox: `/media/lenovo/data2/netlist2schematic/r3/integ/` (fresh copy of main's `src/ tests/ scripts/` per
merge; `configs/` is untracked in git and copied from `r3/wp0/after/configs`). Gate environment (R-5):
`PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2`, `N2S_ABL` unset, no `python -I`, offline (`HOME` without keys,
`N2S_LEDGER` redirected), at most 6 worker processes.

---------------------------------------------------------------------------------------------------------------------

## 2026-10-14 — FE1 (WP-B part 1: `spice/numbers.py`, `semantics.py`, `display.py`)

- **Branch / commit merged:** `r3/FE1` at `9d5c17a` (8 commits on main `65b62d4`), merged with `git merge --no-ff`
  (merge commit `b5d3de3`). No conflicts. The branch touches only FE1-owned files (`src/n2s/spice/numbers.py`,
  `src/n2s/semantics.py`, `src/n2s/display.py`), its new tests `tests/round3/test_FE1_*.py` and its request notes.
- **Integration fix (1):** `tests/round3/test_WP0_skeleton.py` `IMPLEMENTED` now marks `n2s.spice.numbers`,
  `n2s.semantics`, `n2s.display` as implemented (`None`), exactly as asked in `requests/FE1_to_WP0.md` (commit
  `e2023d2`). `test_unimplemented_functions_raise_not_implemented` fails by construction for a module that is no longer
  a stub; its three parametrizations for these modules are therefore no longer collected.
  `test_new_module_imports_and_exports` stays in force for the three modules.
- **Trees compared:** `head` = main after the merge and the fix (`e2023d2`); `base` = main before the merge (`65b62d4`);
  `before_r2` = the untouched round-2 tree (copy of `r3/wp0/before`). Run 2026-10-15 03:29-03:38 CST, load 9-23 on
  40 cores.

| Gate | Result |
|---|---|
| `tests/test_round2_fixes.py` | 12/12 passed (base 12/12) |
| `tests/round3/test_WP0_skeleton.py` | 82 passed, 0 failed (base 85: the 3 stub-check parametrizations above are no longer collected) |
| FE1's own tests (`test_FE1_numbers` 68, `test_FE1_semantics` 41, `test_FE1_display` 36, `test_FE1_reference_verdicts` 32) | 177/177 passed |
| WP-B acceptance (ACCEPTANCE.md WP-B row, 71 collected nodes; S2, S3 and the WP-F Weave test excluded) | 7 passed (the GUARDs), 64 failed — identical to base, no transition. Expected: none of these tests calls the FE1 modules yet; they wait on VER-G (`graph.equivalent`/`topo_equivalent`), WP-A (dialect, cards, refs, flatten), WP-C (`binding.verify_file`), WP-D/WP-G (labels, legend, directives box) and WP-K (`evaluate` result fields). WP-B is **not done** |
| Whole `tests/round3` suite, base -> head | 419 failed -> 419 failed (same nodes), 140 passed -> 314 passed: +177 new FE1 tests, -3 removed stub-check parametrizations; **no test went from passed to failed**; all 28 GUARD nodes green on both trees (incl. the I4 determinism GUARD, K8) |
| `profile='r2'` bit-identity smoke (12 circuits × {`rules`, `rules_bon`}, `smoke_wp0.py`) `before_r2` vs `head` | 36/36 artifacts (`.drawio` + `.cands.json`) and all 24 metric rows byte-identical (sha256 lists of 37 files identical); 95 CP-SAT solves per tree, 0 at the 120 s wall cap (max 42 s) |
| LLM ledger (offline check) | no ledger file written |

  Logs: `r3/integ/logs/` (`gate_summary.out`, `compare_round3.out`, `compare_round2_fixes.out`, `smoke_compare.out`,
  `tests_{head,base}/*.{log,xml}`), scripts `r3/integ/{setup.sh,gates.sh,gate_summary.py}`.
- **Open requests from FE1** (`refine-logs/round3/requests/`): `FE1_to_VER-G.md` (semantics calls for node/edge labels,
  F/H and K reference nodes, N/A rule), `FE1_to_WP-A.md` (strict numbers, per-statement dialect, `Canon` params,
  `pin_params`/`refs`, raising on bad references, card fields), `FE1_to_WP-D.md` (scene on read, labels and legend
  from `display`, re-evaluating `n2s_p_<k>` with the directives-box `.param` values), `FE1_to_WP-G.md` (label text,
  legend lines, box sizes from the verifier's estimator), `FE1_to_WP-K.md` (schema-3 attribute/visibility fields).
  `FE1_to_WP0.md`: applied by the integrator (above), closed.
- **Departures from the plan / I1 recorded by FE1** (for the lead; not changed at integration): ngspice-checked scale
  tables (`a` = atto in spice/ngspice/hspice, LTspice R-notation accepted, `x` suffix and Spectre `_` rejected);
  legend grouping by MOS family (nmos + pmos) rather than per (kind, model); `Canon` has a fifth field `dialect` and
  string shims (`str()`, `.lower()`, `.upper()`) for the K3 migration; subcircuit cell names are not attributes; for
  duplicate draw.io style keys the visibility check takes the least visible value.
