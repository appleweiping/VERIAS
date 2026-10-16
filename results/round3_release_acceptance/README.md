# Final integrated acceptance

The original integrated acceptance selection was retained and extended with the
new explicit-hierarchy, hierarchy-rendering, Virtuoso-package, junction-display,
OPTION-card, explicit-model-mode, matched-symmetry, search-deduplication, and
common-source-cleanup regressions. The exact command is `verify_release.sh`.
It includes all 12 cases in `test_matched_symmetry.py` and all 8 cleanup cases.
Historical future-I6 suites are not part of this acceptance scope.

The full run collected **931 cases** and finished in **329.83 s**:
**927 passed, 1 failed, 2 skipped, 1 XPASS**. The original log and JUnit XML are
retained under `first_run/`; they have not been rewritten as a green full run.

The sole failure was an obsolete expectation in
`test_ENG1_blockwise.py::test_place_blockwise_mode_keeps_the_place_contract`:
it expected the exactly matched M8/M9 mirror loads to remain soft symmetry.
The new matched-branch policy correctly protects these devices, propagated from
their unique M5/M6 branch pairing. R1/R2 remain soft. Only that test expectation
was updated; additional assertions require the actual matching evidence, hard
enforcement, shared axis/row, and opposite horizontal orientation. No production
source changed after the full run or the 122-file compatibility gate.

Both relevant complete test files were then rerun:

```sh
PYTHONPATH=src:. N2S_REPO=$PWD N2S_DEV=$PWD N2S_PROFILE=r3 \
PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2 OPENAI_OFFLINE=1 \
python -m pytest -q tests/round3/test_ENG1_blockwise.py \
  tests/round3/test_matched_symmetry.py --junitxml=../release_acceptance/focused.xml
```

Result: **21 passed in 22.70 s** (`focused.log`, `focused.xml`). The updated test
and its exact diff are retained beside those logs. This targeted rerun closes
the only failure; the other 927 passing cases were not run a second time.

Production source identity and complete saved-file verification are recorded in
`../round3_release_gate/final_sources.json` and `SUMMARY.json`. Its combined
source hash is `153e405b1472ee4d821b91594f683b32ea7edcc58e01127a99cd34220bc39069`.
