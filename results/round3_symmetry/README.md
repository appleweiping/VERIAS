# Matched transistor symmetry: diagnosis and bounded repair

This is post-freeze engineering evidence. It does not replace the original 12-case
ALIGN pilot or establish an LLM performance improvement. Original experiment
drawings, timings and candidate tables remain unchanged.

## What was actually wrong

`saved_geometry.json` audits 63 existing seed-0 drawings (five primary arms for
12 circuits plus three latency runs). All 101 recognized hard-pair occurrences
retained equal rows, opposite horizontal orientation and same-role reflected pin
coordinates. The five-transistor OTA's input pair and mirror load also shared an
axis. Thus the exporter was not generally destroying already enforced symmetry.

Two real gaps remained:

* In `telescopic_ota`, conservative recognition stopped at the first new internal
  net: only m3/m4 were paired. The matching m5/m6, m7/m8 and m9/m10 cascode/load
  branches were omitted.
* In `high_speed_comparator`, same-model, same-parameter reset loads mp7/mp8 and
  mp9/mp10 were classed as editable soft pairs. The original twin/beam/level/proxy
  outputs put mp7 and mp8 on different rows after a permitted soft drop.

## Repair and limits

`n2s.symmetry.matched_branches` propagates from an accepted high-confidence
differential/cross-coupled seed only when all model/parameter values match,
D/G/S/B roles correspond without swaps, and each device has exactly one possible
partner in both directions. One new non-rail net correspondence may be introduced
at each step. Different rails/body nets, unresolved parameters, parameter/model
mismatches, ambiguous partners, conflicting seed trees and unsupported device
kinds do not establish a protected match. All pin-attached parameters participate.

Each protected pair retains an origin, seed, parent pair(s), mapped roles and new
net evidence. This is a geometric constraint, not electrical interchangeability.
Protected branch pairs use existing hard placement constraints and cannot be
removed by either an LLM soft verdict or the matched control. Existing independent
axes stay separate; within an assigned group/stage, pairs share their axis. The
router is not required to make whole wire shapes mirror-symmetric.

The r3 core and production arrangement entry point use this protection. Historical
probe defaults remain unchanged. The r3 solver never silently retries without
symmetry: an exhausted budget uses the symmetry-preserving constructive witness;
an infeasible leaf raises `PlacementBug`. Explicit symmetry ablations remain
explicit ablations.

## Validation

`symmetry_final.log`: **40 passed, 4 deselected in 55.65 s**. This includes 12 new
tests covering cascode propagation, five-transistor mirror loads, model/W/M/body
and D/S mismatches, unresolved parameters, ambiguity, order independence, protected
soft-drop rejection, budget exhaustion, and a real saved draw.io with complete
electrical verification plus equal-row/common-axis/same-role pin reflection.

The first broader development run was **37 passed, 4 failed**, not fully green.
Those four are pre-existing future-I6 test fixtures outside the established
acceptance suite: `test_islands_invariant_to_net_renaming`,
`test_drawio_output_carries_functional_containers`, and both parameters of
`test_grouped_drawio_reads_back_identically`. They assume old anonymized device
names or bare mxCell geometry/guaranteed containers. Running those exact four
against the unchanged frozen tree produced the same four failures; see
`symmetry_focused.log` and `symmetry_baseline_legacy.log`. No gate was weakened and
these fixtures were not changed for this repair.

```bash
cd /media/lenovo/data2/netlist2schematic/r3/codex_20261015/symmetry_tree
PYTHONPATH=src:. N2S_PROFILE=r3 PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2 OPENAI_OFFLINE=1 \
  /media/lenovo/data2/anaconda3/envs/n2s/bin/python -m pytest -q \
  tests/round3/test_matched_symmetry.py tests/round3/test_M3_blockwise.py \
  tests/round3/test_M3_ports.py tests/round3/test_I6_hierarchy_recognition.py \
  -k 'not islands_invariant_to_net_renaming and not drawio_output_carries_functional_containers and not grouped_drawio_reads_back_identically'
```

## Four saved-plan engineering replays

`replay/` retains all source-module hashes, original input/plan hashes, plan
validation/repairs, before/after stages and pair classes, actual candidate sources,
drawings, PNG/SVG previews, full file certificates and independent geometry audits.
The runner is `scripts/replay_matched_symmetry.py`; it used the existing original
plans and seed 0, with **zero API calls**, in an independent runtime.

| Circuit | Arm | J | Saved-file verified | Protected geometry | visible_full |
| --- | --- | ---: | --- | --- | --- |
| telescopic_ota | ANCHOR | 0 | true | true | false |
| telescopic_ota | matched twin | 0 | true | true | false |
| high_speed_comparator | ANCHOR | 5 | true | true | true |
| high_speed_comparator | matched twin | 5 | true | true | true |

The telescopic drawings retain a separate text-association warning: bias devices
m1/m2 have G4 nearest-symbol margin 2.8 px, below the 4 px visibility threshold.
The electrical contract and protected transistor geometry pass, but full visual
clearance does not; this is recorded as `NotVisible` without relaxing the gate.

The comparator's prior search-fix replay had J=4. The increase to 5 is the
geometric cost of preserving matched branches, not evidence that the LLM became
worse. The comparator's old plan is explicitly **partial**: protection changes
one old stage into two current stages; one stage was uncovered and its two old
soft-drop verdicts were rejected as protected/hard. The trace records the repair
and actual candidate origins. These stale-plan runs are engineering evidence,
**not valid new-version LLM performance comparisons**. Fresh compatible plans
are tracked separately by the final paired acceptance task.

One initial audit erroneously demanded that a pair supported by two seed trees
share both independent axes. `geometry_recheck.json` records correction to the
actual assigned axis groups and the unchanged saved-drawing hashes. No candidate
search or routing was repeated for that audit correction.

```bash
PYTHONPATH=src:. N2S_PROFILE=r3 PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2 OPENAI_OFFLINE=1 \
  /media/lenovo/data2/anaconda3/envs/n2s/bin/python scripts/replay_matched_symmetry.py \
  ../align_deepseek_v2 results/round3_symmetry/replay
```
