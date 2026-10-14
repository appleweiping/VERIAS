# EVAL-A (WP-L / WP-V) -> WP0 / integrator: `tests/round3/test_WP0_skeleton.py`

**Request.** In `tests/round3/test_WP0_skeleton.py`, mark the two modules EVAL-A implemented as no longer stub
modules, exactly as `n2s.recognize_legacy` is marked:

```python
IMPLEMENTED = {...,
               "n2s.comprehension": None,     # WP-L (EVAL-A): implemented, not a stub module
               "n2s.stimuli": None}           # WP-L (EVAL-A): implemented, not a stub module
```

**Why.** `test_unimplemented_functions_raise_not_implemented[n2s.comprehension]` and `[n2s.stimuli]` assert that every
function of a stub module raises `NotImplementedError`. Branch `r3/EVALA` implements both modules (I4 §4.3 / §4.4), so
these two parametrizations fail by construction there (measured on pw-server, sandbox `r3/wp/EVALA/t5.out`: the other
`test_WP0_skeleton.py` cases and all of `tests/test_round2_fixes.py` pass). `test_new_module_imports_and_exports`
stays green for both (every `__all__` name exists). No other WP0 assertion is affected.

**Not done by EVAL-A** because `test_WP0_skeleton.py` is not an EVAL-A file (ownership rule).

## 2. `tests/round3/ACCEPTANCE.md` rows (manifest kept by WP0)

- **S9** asked WP-L to re-write the battery-relevant assertions of the retired human-study tests "in a new
  `test_I4_vlm_battery.py`". The group naming rule for new tests put them in
  `tests/round3/test_EVALA_vlm_battery.py` (12 tests: netlist/annotation ground truth and connectivity as primary
  tasks, positive-control gate, no 'equivalent' conclusion, orthogonal edit cells with fixed N1 geometry, lenient
  read-back parse, judge consistency, offline rescoring, solver-environment refusal). Please list that file under
  WP-L and record S9 as resolved: `test_I4_human_study_instrument.py`, `test_I4_study_design_v2.py`,
  `test_I4_study_design_v3.py` are skip-marked `retired: ROUND3_DECISIONS U2` on `r3/EVALA`.
- WP-V row: add `tests/round3/test_EVALA_oracles.py` (14 fixture tests: frozen operator list, ngspice dump oracle,
  X2 raw-text mutants, netgen verdicts incl. the declared m=2 semantics, netlist-level LVS operators vs netgen, drawing
  mutants vs the round-2 contract, draw.io re-save / SVG export, X7 text calibration, Weave verify wrapper and the
  LTspice GUARD, input audit, fidelity / silent corruption). All green on pw-server.
