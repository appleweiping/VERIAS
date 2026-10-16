# Constraint-aware search admission — post-freeze defect repair

This directory records a bounded repair after the ALIGN/DeepSeek pilot was frozen. It does not replace any
pilot rows, timings, cache records, or original code snapshots. The repair changes only `probe/m3/search.py`;
validation is limited to the regressions and development comparisons described here.

The original `Pool.add_arr` checked only `Arrangement.key()`. A validated proposal with the same arrangement as
the reserved ZS slot but different legal soft pairs could therefore be replaced by a default-pair reserve
candidate **before `make_state` ran**. The frozen `high_speed_comparator` trace exposed this: three validated
proposals and three duplicate refills, while all 20 ANCHOR evaluated candidates had empty `pair_edits`.

## Repair boundary

- `Pool.keys` remains a set of structural arrangement keys, used by `ReserveStream` and the existing `n_arr`
  statistic. Reserve ordering, structural exclusions, default-pair refills, evaluation budgets, and paired-seed
  slot policy are unchanged.
- A separate set identifies attempted slots by `(arrangement key, hard-pair fingerprint, soft-pair fingerprint)`.
  Different soft constraints reach the actual leaf solver and placement before any final-geometry decision.
  Seed differences alone do not create extra slots; proposer names and edit provenance are not part of this key.
- Slot streams and beam admission use the same constraint-aware rule for LLM proposals and matched controls.
  Hard-pair validation/edit protection is unchanged. Final `placement_hash` duplicate handling and the routed
  evaluation cache are unchanged: a newly admitted constraint set may still produce duplicate geometry.

Frozen search SHA-256: `48dcc287f3a48801add155945d9eb47fe38f2763a8f91e7779f69600ac96e02d`.
Fixed search SHA-256: `181991f2381d653c0965b05a3fd9d8fb65eaf77f7830dc5e4e4a3835c37ecc3c`.
`search_before.py` is the exact frozen file used by the comparison; it is an evidence snapshot, not another
production implementation.

## Development validation

`search_constraint_fix.log`: **29 passed in 164.09 seconds**, comprising five new targeted cases and the existing
M3 search / production arrangement bridge regressions. No live LLM API was used.

```bash
cd /media/lenovo/data2/netlist2schematic/r3/codex_20261015/hierarchy_tree
PYTHONPATH=src:. N2S_PROFILE=r3 PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2 OPENAI_OFFLINE=1 \
  /media/lenovo/data2/anaconda3/envs/n2s/bin/python -m pytest -q \
  tests/round3/test_search_constraint_dedup.py \
  tests/round3/test_M3_search.py tests/round3/test_integrated_arrangement.py
```

The new cases exercise the real leaf solver and placement. They check LLM and matched soft edits, attempted hard
edits remaining protected, unchanged seed/provenance deduplication, final-geometry refills retaining default
pairs, and control stream/beam admission. Their placement-only evaluator isolates admission behavior and does
not stand in for electrical drawing verification.

`compare_noedit.py` loads both frozen and repaired search implementations against the same unchanged dependencies
and the embedded `fx_multi` development fixture. Both versions run actual leaf solves and placement, then compare
the complete recorded admission/refill trace: arrangement and pair fingerprints, seed, leaf specs, final geometry
hash, candidate slot/source, reserve sequence, and counters. `noedit_comparison.json` and
`search_noedit_comparison.log` record **identical traces: 5 make_state calls, 4 candidates, 202 reserve draws**.

```bash
PYTHONPATH=src:. N2S_PROFILE=r3 PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2 OPENAI_OFFLINE=1 \
  /media/lenovo/data2/anaconda3/envs/n2s/bin/python results/round3_search_fix/compare_noedit.py
```

The compatibility basis is also explicit in the code: when every proposal uses the default pair set, the new
constraint-qualified key has a constant hard/soft suffix, so its membership decision is the old structural-key
decision. This development comparison does **not** claim that all 12 ALIGN cases were rerun or that the frozen
pilot measurements already include the repair. The independently saved two-arm comparator reproduction uses
the original plan solely to reproduce this known defect, not as a new held-out evaluation.

## Original comparator trigger: two-arm bug-reproduction smoke

`comparator_smoke/` contains `replay.py`, `provenance.json`, `results.jsonl`, and the saved artifacts. The runner
unpacked the original frozen runtime into a separate directory and overlaid **only** the fixed `probe/m3/search.py`.
It reused the original `high_speed_comparator` plan, input, and seed 0; it made no API calls and incorporated none
of the later reader or hierarchy fixes. Provenance records the original archive, plan, and before/after hashes.

| Observation | Frozen result | Repair reproduction |
| --- | --- | --- |
| ANCHOR J | 7 | 4 |
| Matched no-LLM twin J | 4 | 4 |
| ANCHOR evaluated candidates carrying soft edits | 0 / 20 | 17 / 19 |

Both repaired outputs pass the complete drawing contract and `visible_full`. The ANCHOR trace records two LLM
`make_state` calls carrying the two requested drops, two evaluated `llm0` arrangement candidates, and a final
selection descended from `llm0` through a move. The twin performs 20 evaluations. The saved make-state traces,
candidate records, drawings, certificates/metrics, and original-plan provenance allow this path to be inspected.

This reproduces and repairs the lost-soft-constraint mechanism. **The repaired LLM arm ties the control here; it
does not demonstrate an LLM advantage.** These two runs remain separate development evidence and do not overwrite
the frozen 12-case pilot or retroactively change its measurements.
