# WP-M3 — probe engine, F5 go/no-go and iteration 0

Date: 2026-10-14/15 (server clock 10-15). Owner: WP-M3. Branch `r3/M3`; engine deployed read-only at
`pw-server:/media/lenovo/data2/netlist2schematic/r3/m3/engine` (`GIT_HEAD`, `MANIFEST.sha256`). No LLM or VLM call was
made. Nothing in `dev/`, `repo/`, `runs/` or `cache/` was touched. Rules were written into `M3_dev_log.md` before the runs.

## 1. What was built

`probe/m3` assembles the round-2 engine (`n2s`, profile r2, unchanged), the I6 prototype (vendored verbatim with its
sha256) and the method A/B/C/judge probe code behind the METHOD_V3 §2 interfaces. Its modules are written as the
production module skeletons (the module docstring maps each to its production file and owner):

| probe module | METHOD_V3 objects | port target |
|---|---|---|
| `canon` | WL colours, `canonical_order` (I8 §4.9) | `n2s/canon.py` (WP-H) |
| `roles` | `RoleMap` (I6 R0-R3, declared rails), M7 pair classes (hard: accepted diff/cc seeds, margin >= 0.5; soft; unenforced), `PairSet`, soft/matched edits | `n2s/roles.py`, `recognize.py` (WP-H) |
| `hierarchy` | stages (I6 `refine_blocks`, T_min 2, K_max 16), `Arrangement` (key, I6 role-word titles), `Direction`, `zsrc` (seed precedence, BFS levels, ZS, ZL, ZLO, ZLM, direction, main path), `decorate` (M17 satellites + band rule), `rand`, `part` (i)-(iii), `prox_enumerate`, `ReserveStream`, beam neighbours, stage-union split | `n2s/hierarchy.py` (WP-H) |
| `place` | leaf CP-SAT with global (flow-level) rows, hard/soft symmetry, satellite precedence, `col_mode='level'`; the I6 lemma (witness hint, 4x retry, CONSTRUCTIVE return, symmetry-preserving compaction); `LeafCache`; `compose` (bands, mirrors, satellites, relation devices, `flow_level`/`local` rows); gate-side heuristic; route-only moves; compose-only proxy score | `n2s/place.py` (WP-P) |
| `drawing` | round-2 realize without the flip local search, strict gate on the emitted file + pitch ladder, J, J', K, S, G_nr, `normalize`, `agree`, tau | `n2s/realize.py` (WP-G), `metrics.py` (WP-K) |
| `labels` | `g_free` label space, `eligible` (minus the Z-src main path), I3 struct roles, crossing participation | `n2s/labels.py` (WP-J) |
| `search` | `Pool` with lexicographic (K, S) acceptance/selection, slots and twin mixes, shared reserve refills, beam slots, round-robin moves with the 12-evaluation snapshot (Z-twin-E as an exact prefix), label stage, symmetric tie-break with bends cap, bonus dE, methods `anchor_v3`, `anchor_v3_twin(E)`, `c_struct8`, `c_rand`, `c_beam`, `c_part`, `c_proxy`, `c_level`, `c_flat8`, `mix:<m>` | `n2s/search.py` (WP-J) |
| `agent` | `PLAN_V3` renderer (C-raw, opaque cell, no title, no ZS order, hard pairs as context), `SemanticPlan`, `validate_plan` (all §2.5 repairs), offline-only cache lookup (`CacheMiss` -> ITT) | `n2s/agent.py` (WP-J) |
| `config` | `ProbeConfig`; one flag per §3 row (M2-M17, L2-L4, redesign flags) | `n2s/config.py`, `ablation.py` (WP-F) |
| `stats` | §4.5 acceptance rule, §5.2 promotion, §6.1 transfer rule and prompt-hash gate | `scripts/analyze_components.py`, `transfer_check.py` (WP-K) |
| `splits`, `data` | §4.4 split writer; T/C loaders | WP-K split writer |
| `run_f5`, `run_iter0` | F5 gate; iteration 0 | — |

The five §6.1 ports, each with tests (`tests/round3/test_M3_ports.py`): canonical_order (the engine works on the circuit
with devices in canonical order; drawings do not depend on line order), rule L1 (labels are routing-only; islands and
auto-bridges never run), the I6 lemma with slack domains, the gate-side heuristic (`_choose_orientations`; the HPWL
flip search is never called), flow-level rows.

Tests: `tests/round3/test_M3_{arrangement,blockwise,drawing,search,flags,components,ports}.py`, the METHOD_V3 §7.2
assertions retargeted to the probe engine: **59 passed, 1 skipped** (containers: a WP-G/H output feature) in 174 s on
pw-server (`r3/wp/M3/logs/pytest_M3.log`). Invariant: `src/` is untouched; `tests/test_round2_fixes.py` +
`tests/round3/test_WP0_skeleton.py`: **97 passed** (`logs/pytest_regress.log`).

## 2. Splits (§4.4)

`data/splits/dev_splits_r3.json`, sha256 `fb36c4dd389f6279566c6feb7a9d71ef56cbc11889cc604b725292910c384710`.
T = AG-dev S-L 90 (+ XL 17), ALIGN 33 (+ 4 VCOs, not loadable by the round-2 loader), LTspice 52 (54 files; two
circuits occur in two folders), AG anon_raw 45, P0-T 30. AG-fresh 120 (40 per tier) **equals the 10-15 dry run id for
id**; AG-fresh-H 30 (sealed); C = AG-fresh-C 90 + P0-C 75 (+ NSX-dev-B after G1). MP exception: 27 ALIGN (incl. the 4 VCO ids) + 41 LTspice
ids. Transfer set: 40 ids, 25 AG-fresh-C M/L and 15 flat P0-C M/L cells (the 15 need WP-I's converter by 10-22, else
the pre-declared replacement rule applies). WL hash = the dry-run WL (production `canon` pending; WP-K
re-derives, `requests/M3_to_WP-K.md`).

## 3. F5 probe-engine go/no-go (§6.6) — **GO**

`r3/m3/f5/f5_gate.out` (runs A and B: `f5_runA.jsonl`, `f5_runB.jsonl`; engine df0ef55 for 31 circuits, fa2a013 for the
32nd; the two commits differ only in the LTspice loader's id deduplication, which changed which 20th T circuit the
F5 rule picks).

| Condition | Result |
|---|---|
| `anchor_v3_twin` end to end on 12 smoke + 20 T circuits, >= 95% verified | 0 errors; **32/32 verified (100%)** |
| byte-identical across two runs | **32/32** rows identical in every field except wall-clock timings (incl. the sha256 of the selected draw.io file); the two runs ran concurrently under load 15-25 |
| ZS/ZL equal judge 2's `J1_lvl.py` on 3 fixtures | **pass** (`test_zsrc_matches_judge_probe_on_fixtures[fx_twostage, fx_ota5, fx_srcbias]`; J1_lvl's construction is copied verbatim into `probe/m3/testing.py` as the oracle; ZS compared on the stage blocks, since J1_lvl appends the design-level relation devices as singleton blocks) |
| the five ports present with tests | **pass** (`test_M3_ports.py`, 9 tests) |
| M-tier effort <= 400 s per row-block | **pass**: M tier (n 9) R_eff (E23 t_eval) mean 143, max 175 s; measured effort mean 50, max 124 s; wall mean 58, max 135 s |

For the record: L tier (n 9) R_eff mean 207 / max 248 s, but measured effort mean 267 / max 673 s (wall max 710 s,
`al_switched_capacitor_filter`, 15-35 s per routed evaluation); XL (ag0205) 589 s. The C matrix compute plan (§6.2)
uses E23's 6.2 s per evaluation at M/L; the measured L-tier evaluations under the current load are slower on the
largest ALIGN/AG circuits (see §4 F).

## 4. Iteration 0 (zero-LLM, T, seed block 0) — tuning data, no decision

(running; see below)
