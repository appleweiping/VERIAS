# A069 — current-branch NSX input contract fixes

This is a separate CURRENT GPT branch after-fix input check. The original frozen
c5f16e71 replay, source input files, generation/results and historical counts were
not edited. No campaign or Git mutation was performed. Read-only diagnosis and
authoritative PDK sources remain in `NSX_SAMPLE2_INPUT_DIAGNOSIS.md` and
`sample2-source-evidence/`.

## Implemented scope

- `scripts/r7_nsx/make_inputs.py:signature` now compares the existing writer's
  `semantics.effective_params` contract. Bound child-scope expressions serialize
  as their checked values; raw expressions/scopes remain on the source IR.
  Names, kinds, pins, model identity, interface directions/order, rails and
  globals are checked as before. The parser/evaluator/writer were not changed.
- `src/n2s/wpi/pdk.py` adds a structural resistor type declaration for only the
  explicitly proven native two-terminal SKY130 metal models
  `sky130_fd_pr__res_generic_{l1,m1,m2,m3,m4,m5}`, and only when the existing
  registry agrees that the kind is resistor. Official primitive-library
  ce7e41ed298100b3974fb47c601ac8eadef50c4e,
  `models/sky130_fd_pr__model__r+c.model.spice:136..141`, declares all six as
  native `.model ... r`. The report records `structural_kind_only`.
  Original R lines, pins, W/L/m and model strings remain intact. No value, unit
  conversion, numerical coefficient or body pin is invented. Existing `.model`
  declarations or same-name `.param` uses are left alone. Unknown or
  incompatible families are not admitted by an arbitrary resistor regex.

The declaration is not a physical simulation model. Numerical checks still need
the actual model/parameter dependency closure; no numerical PDK pass is claimed.

## Focused checks

```bash
source /workspace/n2s-cloud/env.sh
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q \
  tests/round7/test_nsx_input_contract.py \
  tests/round7/test_r7_nsx.py::test_craw_deck_round_trip \
  tests/round7/test_r7_nsx.py::test_passive_cards_wrapper_adds_model_cards \
  tests/round7/test_round7_generality.py::test_converter_writes_cards_for_pdk_passives \
  tests/round3/test_integrated_frontend.py \
  --junitxml=/workspace/n2s-cloud/continuation/nsx-input-current-fixes.xml
```

Result: **26 passed in2.71s**, no skips or failures. New fixtures cover nested
instance overrides and arithmetic, scoped capacitance and multiplicity, retained
expression provenance, a changed bound-length negative, unchanged/unresolved
expressions and a renamed-expression negative, all six proven native R families,
existing coefficient cards, parameter-valued and numeric resistors, unregistered
families, incompatible element kinds, registry disagreement and irrelevant
control-block declarations.

## Actual authorized two-case input rebuild

The current modules loaded the same two source netlists from the frozen recovery
mirror and wrote only this new directory's `inputs/`. `REPORT.json` records the
current module paths and source hashes; `inputs/INPUTS.json` and per-ID rename
receipts retain normal converter/input provenance. No diagnostic monkeypatch was
used.

- `c_d5e0a1a2fd7b`:57 devices, ingest true, round-trip true with0 issues. New
  `.sp` SHA256 `a0d9d0903ad99010196ab38ba49037282e874cf909bbefe8f8fd86df385cbd87`
  is **byte-identical** to the original frozen generated input. This repairs a
  checker false negative; it does not produce a better circuit.
- `c_28ebba625211`:22 devices, ingest true, round-trip true with0 issues. New
  `.sp` SHA256 `a774d77a26bf7f762d5927c7331b9e87b47119be30a7f5cba171fa4d5bb850ac`.
  The frozen run still has no input file for this case. Both original source
  R1/R2 lines remain native two-pin resistors with their original model and raw
  dimensions/multiplicity, with one explicit structural type declaration.

Original simulation source hashes and any pre-existing frozen generated input
were checked unchanged before/after this rebuild. The original frozen driver
still runs its original48 existing `.sp` files and retains its original input
status count. These two current-branch inputs are not retroactively inserted
into that baseline or its campaign.

Files are frozen for root's broader regression and review. No commit was made.
The executor's focused checks establish only this bounded input-preparation
contract; semantic review and complete saved/native/campaign outcomes remain
separate work.
