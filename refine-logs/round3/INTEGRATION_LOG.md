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

---------------------------------------------------------------------------------------------------------------------

## 2026-10-14 — DATA (WP-I: benchmarks, conditions & NSX lock)

- **Branch / commit merged:** `r3/DATA` at `0e34865` (10 commits on main `65b62d4`), merged into main `4f75445` with
  `git merge --no-ff` (merge commit `cae1256`). No conflicts (no file in common with FE1). The branch touches the
  WP-I-owned files (`src/n2s/datasets.py`, `pdk.py`, `eda/xschem_read.py`, `designer_metrics.py`,
  `scripts/analyze_v3.py`, `scripts/nsx_tools/{dev_split.py,README.md}`, `prereg/NSX_v1.md`), a new subpackage
  `src/n2s/wpi/` (the implementation; the three plan modules re-export it), new data `data/raw/align_gold/` (ALIGN-public
  `.const.json` files at the pinned commit `8d3cc2e`, LICENSE, MANIFEST, extractor), its tests
  `tests/round3/test_DATA_*.py` and its request notes. `scripts/nsx_tools/draw.py` and the hashed tools are unchanged.
- **Integration fixes:** none. The `wpi/` facade layout keeps `test_WP0_skeleton` green without marking the three
  modules implemented (`requests/DATA_to_WP0.md` §1, option "keep the facade layout"; inlining stays open to WP0/DATA).
- **Sandbox changes:** `head`/`base` are now built with `git archive` of `src/ tests/ scripts/ data/`. `data/` is needed
  because `datasets.REPO_DATA` reads `data/raw/align_gold` and `data/locked/nsx_v1` from the tree. There is still no
  `probe/` in main. FE1's logs, smoke outputs and scripts moved to `r3/integ/archive/FE1/`, so the paths in the FE1
  entry now resolve there.
- **Trees compared:** `head` = main after the merge (`cae1256`); `base` = main before the merge (`4f75445`);
  `before_r2` = the untouched round-2 tree (copy of `r3/wp0/before`). Run 2026-10-15 04:25-04:34 CST, load 15-22 on
  40 cores, with another group's pytest running at the same time.

| Gate | Result |
|---|---|
| `tests/test_round2_fixes.py` | 12/12 passed (base 12/12) |
| `tests/round3/test_WP0_skeleton.py` | 82/82 passed (base 82/82) |
| DATA's own tests (`test_DATA_conditions` 16, `test_DATA_designer_gold` 12, `test_DATA_designer_metrics` 21, `test_DATA_pdk_nsx` 26) | 75/75 passed |
| WP-I acceptance: the 17 nodes in the ACCEPTANCE.md WP-I row, plus `test_I8_final_contract.py::test_xschem_sim_mode_primitives_are_typed_devices[*]` ×3 (joint with WP-A), 20 in all | 10 passed, 10 failed (base: 1 passed, 19 failed). 9 went from failed to passed, and nothing else changed. **WP-I is not done.** The 10 still failing: (a) 5 wait on WP-K's `metrics.py` re-export (`requests/DATA_to_WPK.md` §1): own-slot τ-b ×2, `test_mirrored_pairs_are_defined_by_pin_geometry_not_flip_flags`, `test_terminal_order_agreement_uses_pin_identity_only` and `test_I8_revised_acceptance.py::test_order_agreement_metric_is_chance_corrected`. A throwaway check (never committed) appended exactly those lines to a copy of head's `metrics.py`, and all 5 passed (`logs/shim_wpk.log`, `shim_wpk.sh`). (b) `test_I8_benchmark_protocol.py::test_locked_new_source_test_set_is_available_and_hash_frozen` cannot pass until the post-freeze NSX-v1 draw, and also needs WP-K's `load_set('newsrc_locked')`; this is by design. (c) `test_I1_contract_r3.py::test_k_coupling_is_part_of_the_circuit` needs WP-A (the parser keeps K) and WP-B/VER-G (the graph compares couplings). (d) The `xschem_sim_mode` ×3 cases need WP-A's parser to call `pdk.lookup` (`requests/DATA_to_WPA.md` §1) |
| Whole `tests/round3` suite, base -> head | 419 failed -> 410 failed, 314 passed -> 398 passed: 75 new DATA tests, and the 9 WP-I nodes above went from failed to passed. **No test went from passed to failed.** All 28 GUARD nodes are green on both trees, including the I4 determinism GUARD (K8) |
| `profile='r2'` bit-identity smoke (12 circuits × {`rules`, `rules_bon`}, `smoke_wp0.py`), `before_r2` vs `head` | 36/36 artifacts (`.drawio` + `.cands.json`) and all 24 metric rows are byte-identical; the sha256 lists of 37 files match. 95 CP-SAT solves per tree, none at the 120 s wall cap (max 34 s / 37 s) |
| LLM ledger (offline check) | no ledger file written |
| Harness gates G0–G3 (WP-I row) | not re-run at integration. As DATA reports: G0 and G2 pass on existing records. G1 waits for T1, because the NSX-dev-B split can only be drawn at the first beacon round 24 h after the candidate-hash push, and that push time is not in git (the lead has to supply it). G3 cannot be measured until NSX-dev-B exists; on P0 the converter reaches 0.98. Outputs are in `r3/wp/DATA/out/` (not committed) |

  Logs: `r3/integ/logs/` (`gate_summary.out`, `compare_round3.out`, `compare_round2_fixes.out`, `smoke_compare.out`,
  `shim_wpk.log`, `tests_{head,base}/*.{log,xml}`), scripts `r3/integ/{setup.sh,gates.sh,gate_summary.py,shim_wpk.sh}`.
- **For the lead:**
  - **r2 data invariance of the anon sets.** `datasets.anonymize` and `anon_set` now build C-anon under every profile.
    `test_I8_benchmark_protocol.py` requires this: it calls them, and `run_bench.load_set('anon_test')`, with no
    profile set. As a result, the unchanged `run_bench.load_set('anon'|'anon_test')` returns C-anon items under
    `profile='r2'` as well. The engine's r2 output is unchanged (smoke above), but these two sets get different inputs
    than in round 2, and the smoke does not cover them. The round-2 behaviour is kept as `anonymize_r2` /
    `anon_set_r2`, and `requests/DATA_to_WPK.md` §2 asks for `*_keepdesc` sets to reproduce the round-2 T5 numbers.
    The lead needs to confirm this contract-driven exception to the r2 byte-identity invariant.
  - **K9 (new conflict).** `test_I6_hierarchy_recognition.py::test_islands_invariant_to_net_renaming` (WP-H) compares
    island partitions by device name before and after `D.anonymize`, but C-anon renames devices. The test fails on both
    trees, so no status changed. Fix: map names back with `dev_name_map`, or call `anonymize_r2`
    (`requests/DATA_to_WPH.md`). K9 is not yet in ACCEPTANCE.md's conflict table (`requests/DATA_to_WP0.md` §2).
  - **Round-2 LTspice selection effect** (`requests/DATA_to_WPF_WPE.md`). The Weave `.asc` reader mirrors mirrored
    symbols twice. Because of this, the round-2 LTspice set drops all 14 human drawings that use a mirrored symbol;
    none of the 54 it includes has one. The r3 default reader `weave_fixed` recovers 13 of the 14. Profile `r2` is
    unchanged. This bears on any claim about the round-2 LTspice human-reference set.
  - **Gate-procedure caveat.** The I8 test files put `$N2S_DEV/src` (default: the dev tree) ahead of the tree on
    `sys.path`. The full-suite gates still import `n2s` from the tree, because earlier modules import it first; neither
    log contains a `dev/src` path. Run in isolation without `N2S_DEV=<tree>`, though, these files silently test the dev
    tree's round-2 code. Isolated acceptance runs must set `N2S_DEV` to the tree (as `shim_wpk.sh` does).
- **Open requests from DATA** (`refine-logs/round3/requests/`):
  - `DATA_to_WPK.md`: the `metrics.py` re-export (unblocks 5 acceptance cases), the `load_set` entries `newsrc_locked`,
    `nsx_dev`, `anon_raw`, `*_keepdesc` and `align_hier`, `--condition`, the τ/MP result fields via
    `analyze_v3.agreement_row`, and which ids the split file uses.
  - `DATA_to_WP0.md`: the stub-test layout (no action taken: facades kept), ACCEPTANCE.md notes for the locked-set and
    K-coupling nodes, and K9.
  - `DATA_to_WPA.md`: the parser hook for `pdk.lookup` on X-called primitives, keeping K couplings in the parsed IR,
    and `Circuit.interface.ports`.
  - `DATA_to_WPJ.md`: the opaque id in `prompt_netlist` under `prompt_guard`, and the C-title prompt line.
  - `DATA_to_WPH.md`: K9, mapping names back in the islands test.
  - `DATA_to_WPF_WPE.md`: the double-mirror finding; `read_asc` should store pins once, and `weave.py` should drop
    `flipH` for pre-mirrored pins under r3.
