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

---------------------------------------------------------------------------------------------------------------------

## 2026-10-14 — EVAL-A (WP-L: reader evidence / VLM battery; WP-V: oracles & validation harness)

- **Branch / commit merged:** `r3/EVALA` at `550b714` (8 commits on main `65b62d4`), merged into main `6753415` with
  `git merge --no-ff` (merge commit `2182c05`). No conflicts: no file in common with FE1 or DATA. The branch touches
  the WP-L-owned files (`src/n2s/comprehension.py`, `evals.py`, `stimuli.py`, `scripts/{make_tasks,make_stimuli,
  rescore_readback,reselect_label_weight,run_evals}.py`, `human_study/README.md` marked retired), the WP-V files
  (`scripts/oracles/*`, `scripts/{i1_mutate,mutation_verify,i1_oracle,i1_textcal,audit_inputs,fidelity_bench}.py`,
  the frozen operator list `refine-logs/round3/I5_E3_operators.md`), its tests `tests/round3/test_EVALA_*.py`, the
  skip marks `retired: ROUND3_DECISIONS U2` on the three human-study test files (S9, per the lead's U2 decision) and
  its request notes.
- **Integration fix (1):** `tests/round3/test_WP0_skeleton.py` `IMPLEMENTED` now marks `n2s.comprehension` and
  `n2s.stimuli` as implemented (`None`), as asked in `requests/EVALA_to_WP0.md` §1 and as done for FE1 (commit
  `0f965c6`). Their two `test_unimplemented_functions_raise_not_implemented` parametrizations failed by construction
  and are no longer collected; `test_new_module_imports_and_exports` stays in force for both modules.
- **Sandbox changes:** `head`/`base` now also carry `refine-logs/` (`git archive` of `src/ tests/ scripts/ data/
  refine-logs/`), because `test_EVALA_oracles.py::test_operator_list_is_frozen_and_complete` reads
  `refine-logs/round3/I5_E3_operators.md` from the tree; both trees get it. DATA's logs and scripts moved to
  `r3/integ/archive/DATA/`, so the paths in the DATA entry now resolve there. The oracles find their tools at the
  pw-server defaults (`tools/eda_bin/{ngspice,netgen}`, `tools/netgen_lvs.sh`, `tools/drawio-app/drawio` under
  `xvfb-run`, `tools/weave/cli` with `/usr/bin/node`); none of the 14 oracle tests skipped. Procedure incident: while
  the gates ran, a mis-quoted monitoring command started the system Python 2.7 `pytest` in `r3/integ/` for 13 s; it
  stopped at collection (137 syntax/import errors, 0 tests run), left only `r3/integ/.pytest_cache` (removed) and no
  `.pyc` files, and did not touch the gate processes or their logs.
- **Trees compared:** `head` = main after the merge and the fix (`0f965c6`); `base` = main before the merge
  (`6753415`); `before_r2` = the untouched round-2 tree (copy of `r3/wp0/before`). Run 2026-10-15 05:03-05:14 CST,
  load 22-31 on 40 cores, with FE2's and VER-D's gate runs on the server at the same time.

| Gate | Result |
|---|---|
| `tests/test_round2_fixes.py` | 12/12 passed (base 12/12) |
| `tests/round3/test_WP0_skeleton.py` | 80/80 passed (base 82/82: the 2 stub-check parametrizations above are no longer collected) |
| EVAL-A's own tests (`test_EVALA_oracles` 14, `test_EVALA_vlm_battery` 12) | 26/26 passed |
| WP-L acceptance (ACCEPTANCE.md WP-L row: `test_I4_task_ground_truth{,_v2,_v3}`, `test_I4_readback_v2`, `test_I4_readback_scoring`, `test_I4_reselect_report`, `test_I4_stimuli_factorial.py::test_drawing_editor_changes_only_the_target_net`; 26 nodes) | 26/26 passed (base: 3 passed, 23 failed). `test_I4_reselect_report` ran on the saved `runs/A3_test` (read only) and did not skip. **WP-L acceptance is green** |
| S9 (`test_I4_human_study_instrument`, `test_I4_study_design_v2`, `_v3`; 12 nodes) | 12 skipped `retired: ROUND3_DECISIONS U2` (base: 12 failed). Their battery-relevant assertions are in `test_EVALA_vlm_battery.py` |
| WP-V acceptance (ACCEPTANCE.md WP-V row): oracles on fixtures + frozen operator list = `test_EVALA_oracles` (above); the two Weave GUARDs (`test_I7_GUARD_ltspice_reference_connectivity_agrees_with_weave_reader`, `test_GUARD_ltspice_reference_ir_matches_weave_reader`); `test_I1_contract_r3.py::test_GUARD_drawio_resave_still_verifies` | all passed. The draw.io GUARD runs (does not skip) and passes on **both** trees: the draw.io desktop oracle is already wired on pw-server, independently of this merge. `I5_E3_operators.md` entered git in `263f83c`, one commit before the harness itself (`48a5a31`), with no expected rates. **WP-V acceptance rows are green**; the WP-A row's conformance-corpus harness item (with WP-V) is not built (below) |
| Whole `tests/round3` suite, base -> head | 410 failed -> 375 failed, 398 passed -> 445 passed, 3 skipped -> 15 skipped: 26 new EVAL-A tests passed, 23 WP-L nodes went from failed to passed, the 12 S9 nodes from failed to skipped, and the 2 stub-check parametrizations are no longer collected. **No test went from passed to failed.** All 28 GUARD nodes are green on both trees, including the I4 determinism GUARD (K8) |
| `profile='r2'` bit-identity smoke (12 circuits × {`rules`, `rules_bon`}, `smoke_wp0.py`), `before_r2` vs `head` | 36/36 artifacts (`.drawio` + `.cands.json`) and all 24 metric rows are byte-identical; the sha256 lists of 37 files match. 95 CP-SAT solves per tree, none at the 120 s wall cap (max 48 s / 46 s) |
| LLM ledger (offline check) | no ledger file written. No `runs/`, `cache/`, `dev/` or `repo/` file on the server is newer than the gate start |

  Logs: `r3/integ/logs/` (`gate_summary.out`, `compare_round3.out`, `compare_round2_fixes.out`, `smoke_compare.out`,
  `tests_{head,base}/*.{log,xml}`), scripts `r3/integ/{setup.sh,gates.sh,gate_summary.py}`.
- **For the lead:**
  - **Read-back column meaning (not profile-gated).** `evals.visual_roundtrip` / `score_reading` now score
    name-anchored by default under every profile: `vrt_exact` / `vrt_f1` mean the name-checked values, records carry
    `vrt_scoring='named'`, and the round-2 name-agnostic values are `vrt_exact_iso` / `vrt_f1_iso` (`vrt_ged`
    unchanged). `legacy=True` (`run_evals.py --legacy-vrt`) returns the exact round-2 record, and the prompt (so the
    response-cache key) is unchanged. The WP-L acceptance tests require the new default
    (`test_I4_readback_scoring.py::test_readback_misreading_names_is_not_exact`). The engine's r2 output is unchanged
    (smoke above), but this is a second contract-driven exception to r2 byte-identity, next to DATA's anon sets; the
    lead needs to confirm it. Saved round-2 `evals.jsonl` files have no `vrt_scoring` key and keep their meaning;
    `analyze_v2.py` still reads `vrt_exact` (`requests/EVALA_to_WP-K.md` §1).
  - **Not built by EVAL-A** (in the plan's WP-V/WP-L lists, not in the group's assigned files): the ~60-deck
    conformance corpus (ACCEPTANCE.md WP-A row, harness item "with WP-V") and `launch_v3_i4.sh`. The λ sweep reads the
    round-2 equal pools until v3 pools exist; the E3 certificate rows wait on WP-C (`binding.verify_file`), and
    `mutation_verify.py` records `not_implemented` until then.
  - **Smoke findings reported by EVAL-A** (not re-run at integration): ngspice accepts 33 of 39 ALIGN decks and our
    parser agrees on 30; the 3 disagreements are VCO decks with backslash line continuations (a WP-A parser issue).
    The one raw-text mutant that disagrees with ngspice deletes `nfin`, which the oracle strips before ngspice by
    design. Drawing-editor feasibility (9 of 12 AG-test circuits): copied label positions work for 20 of 21 nets,
    bridging for 7 of 10 nets with crossings; label positions computed from scratch succeed for only 46% of nets, so
    `make_stimuli.py` copies positions from the labelled drawing.
- **Open requests from EVAL-A** (`refine-logs/round3/requests/`):
  - `EVALA_to_WP0.md`: §1 applied by the integrator (above). §2 open: list `test_EVALA_vlm_battery.py` under WP-L and
    `test_EVALA_oracles.py` under WP-V in ACCEPTANCE.md, and record S9 as resolved (the lead's U2 decision; the new
    file is `test_EVALA_vlm_battery.py`, not the `test_I4_vlm_battery.py` that S9 names).
  - `EVALA_to_WP-B.md`: `graph.MODES` listing `'topo_nobulk'` with the round-2 `'nobulk'` meaning in `equivalent`,
    `connection_f1` and `ged_similarity`; until then `evals.topo_mode()` falls back to `'nobulk'`.
  - `EVALA_to_WP-J.md`: `realize_intent(..., wire_label_nets=...)` (I4 §4.4); until then `make_stimuli.py` uses a local
    copy of the I4 prototype that handles only intents whose sole key is `label_nets`.
  - `EVALA_to_WP-K.md`: `analyze_v2.py` / `make_tables_v2.py` read `vrt_exact_iso` / `vrt_f1_iso` for round-2
    comparability when `vrt_scoring == 'named'`; judge consistency classes as columns; `metrics.net_styles` with the
    I4 §4.2 field names.
  - `EVALA_to_WP-C.md`: keep `binding.verify_file(ref, drawio_text).verified` as the harness entry point, and name the
    bound / electrical levels on the Verdict.
  - `EVALA_to_WP-A.md`: keep the `strict` / `title` keywords of `parse_netlist`, expose the ledger dispositions
    (`Circuit.ledger.statements[*].disposition`); the flatten separator is EVAL-A's to adapt to.
