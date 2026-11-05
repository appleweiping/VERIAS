Independent source-only oracle for A113 phase 1.

`literal.py` and `asc.py` use only the Python standard library. They never call
the production adapter, grammar, parser, extractor, writer, union helper or native
tools. The ASC audit constructs a point/edge graph and uses flood fill on the
original source and official ASY pins. Only these reviewer tests read coordinates.

The eight expected records were frozen before production implementation was
read or imported. They live outside the repository with original source and
license records at
`/workspace/n2s-cloud/continuation/source-oracle-A113-01/EXPECTED_FREEZE.json`.
`N2S_SOURCE_ORACLE_DIR` selects an equivalent independently verified package.
Original source files and private ASC coordinates are not redistributed here.
Tests explicitly skip when that external evidence package is unavailable.

Run from the checkout after sourcing `scripts/cloud/env.sh`:

```bash
pytest -q tests/round7/source_oracle
```

`test_a113_source_oracle.py` is the comparison layer: it imports production facts
only after loading the frozen independent oracle. Additional case-policy controls
use literal expectations and preserve the eight golden records. All checks are
static source observations; none establishes generation, native or simulation
success. Failed intermediate runs and source-review receipts remain external.
