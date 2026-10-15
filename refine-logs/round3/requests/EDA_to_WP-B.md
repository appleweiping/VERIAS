# EDA (WP-E) -> WP-B (owner of `src/n2s/spice/numbers.py`, `semantics.py`, `display.py`)

1. **LTspice micro sign.** The Circuits-LTSpice files are Latin-1 and write micro as `µ` (U+00B5; e.g. `SYMATTR Value 16µ`
   on L1 of `Transformer-step-down-2-1.asc`). `eda.ltspice.read_asc_file` now keeps it (`16µ`), but
   `spice.numbers.classify("16µ", "ltspice")` returns `ambiguous` ("characters 'µ' after the number"). LTspice reads `µ`
   (and Greek mu U+03BC) as 1e-6. Request: accept `µ`/`μ` as the micro suffix in the `ltspice` scale table (please
   confirm against the ngspice oracle with `ngbehavior=lt`, or leave it ambiguous and tell me; then the value is compared
   as text).
2. **Display of K couplings.** `eda.ltspice.read_asc` creates `Device(kind='coupling', pins={}, params={'k': '<text>'},
   refs={'l': [('L1',), ('L2',)], 'k': '<text>'}, letter='K')` and marks the coupled inductors `oriented=True`; the same
   record shape your docstrings and `semantics.KEY_ALIASES['coupling']` assume. No change requested, just confirming the
   shape so `display_plan`/`signature` see the same thing from the LTspice reader and the SPICE front end.
