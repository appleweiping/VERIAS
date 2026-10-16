# Bounded independent text-refinement check

`text_review_evidence/before.drawio` and `after.drawio` deliberately preserve the
**pre-fix counterexample**, not a successful final result. The device label shift
reduced severe lines from 3 to 2 but introduced a collision on the previously
clear `NODE` annotation and increased total failing lines from 3 to 4.
`new_collision.json` contains actual-file G1–G6 diagnostics. No wire, device or
pin movement was involved. The counterexample is reproduced by
`tests/round3/test_text_refinement_contract.py`.

The narrow fix requires every non-target text line to acquire no new failure
reason before the original whole-scene score can accept a move. No visibility
threshold or electrical contract changes. `regression.log` and XML are the
**post-fix** run: 11 passed, covering the new negative and all existing tests in
`test_readability_geometry.py`, including successful small text-only repair.

Exact isolated command:

```bash
PYTHONPATH=src /media/lenovo/data2/anaconda3/envs/n2s/bin/python -m pytest -q \
  tests/round3/test_text_refinement_contract.py \
  tests/round3/test_readability_geometry.py --junitxml=regression.xml
```

The accompanying readback probe confirms that an edited cosmetic
`n2s_label_dy` attribute can differ from the helper's reconstruction, but the
saved-file verifier reads the actual XML offset through `meta.scene`. Therefore
the attribute is not accepted as visible-geometry evidence. R2 writer logic is
unchanged and the refinement remains guarded by the R3 profile.
