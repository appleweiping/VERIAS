# Kept OPTION cards — post-freeze defect repair

The original fixed ALIGN run rejected every switched-capacitor-filter candidate with seven `CardMismatch`
issues, despite `exact_bound=True`. This was a verifier representation defect, **not a demonstrated routing or
scale failure**. The source frontend retained simulator/output `.OPTION` keys verbatim, while the drawing
extractor treated them as extra applied options. The bare `POST` flag was also lost, and the context comparator
skipped retained option directives.

The repair is confined to `src/n2s/extract.py` and `src/n2s/semantics.py`. Applied `parhier`, `temp` and `tnom` retain
their structured meaning. Kept options, including bare flags, remain verbatim context cards and are compared
under the C2 text-preservation contract. Unknown/unsupported options still fail input auditing; this change does
not silently whitelist or discard them. Edited option values and deleted flags now fail the complete certificate.

Validation on the independent `hierarchy_tree`, without replacing the frozen experiment runtime:

- `options_regression.log`: **119 passed** in 16.65 seconds. Five new cases include an actual saved drawing,
  changed `INGOLD`, removed `POST`, and mixed applied/kept options; the rest cover FE1 semantics, VERG and the
  integrated frontend.
- `options_native_regression.log`: **182 passed** in 25.58 seconds, covering integrated native output, SPICE
  round trips and saved-file verification. These suites overlap other acceptance evidence; counts are not added
  into a claimed number of unique tests.

```bash
PYTHONPATH=src N2S_PROFILE=r3 PYTHONHASHSEED=0 N2S_CPSAT_DET=1 N2S_CPSAT_WORKERS=2 \
  python -m pytest -q tests/round3/test_kept_options.py \
  tests/round3/test_FE1_semantics.py tests/round3/test_VERG_engine.py \
  tests/round3/test_integrated_frontend.py

PYTHONPATH=src N2S_PROFILE=r3 python -m pytest -q \
  tests/round3/test_integrated_native.py tests/round3/test_EDA_spice_roundtrip.py \
  tests/round3/test_VERD_file_layer.py
```

The native command requires the configured xschem installation described in `../round3_native/README.md`.
`filter_replay/` records a separately pinned five-arm reproduction of the original filter case, using its original
input, plan, seed and budgets, without another API call. Only these two files are overlaid onto the archived
frozen runtime. The original failed rows and their expensive retries remain in the main experiment evidence;
they are not retrospectively replaced, and the reproduction is not a newly unseen test.
