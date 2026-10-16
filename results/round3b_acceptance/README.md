# Final R3b integration acceptance

Implementation commit: `825cbc25dd5df3b630c17757b33f57cf19bdf862`.
The exact 368-file isolated runtime is identified by `runtime_sources.json`.
Every checksum was compared with the local implementation before committing.
The complete archive used for this run had SHA-256
`958199d6990dd9492311fd81ab93fe503a5a19a9afeaf4640608111583b0fb71`.

`acceptance.log` and JUnit `acceptance.xml`: **1004 passed, 2 skipped, 1 xpassed,
0 failures**, 345.59 seconds. The selection is reproduced by
`bash scripts/server/verify_round3b.sh . /new/acceptance` using the documented
Python and native tool environment. It covers the original front-end, bound
attribute/reference/interface contracts, saved-file validation, arrangement and
constraint consumption, production pipeline, native xschem, explicit hierarchy,
crossing dots, common-source buses, readability, unique budgets and Virtuoso
offline adaptation. Actual VCO/native and final benchmark outputs have separate
file-level certificates; this suite does not replace them.

The two unchanged skips concern retired probe/skeleton expectations: a probe
engine's container test and a requirement that the legacy recognizer remain a
verbatim copy of the current implementation. Neither skip was added for R3b.
Actual production hierarchy/container paths and their output files were tested.
An existing non-strict xfail unexpectedly passed; no test expectation was changed.

`before_mirror_fix/` preserves the earlier 971-pass integration result and
`before_satellite_fix/` preserves the subsequent 990-pass run. The final run includes
saved-file reflection regressions and the explicit model attachment contract,
including actual left/right placement, rejected side values, per-proposal band
precedence and production row serialization. It reruns the complete selection,
rather than combining old and new test counts.

`initial_missing_fixture.log` retains the first test attempt: 969 passed, one
failure because the isolated transfer omitted the existing frozen-split fixture
`data/locked/nsx_v1/nsx_dev_pool.json`. Copying that unmodified file made its test
pass; the full final suite was then rerun with it included. This is a legacy
split-integrity dependency, not an expansion of the ALIGN benchmark. No failing
assertion was removed, skipped or weakened.
