# Continuation regression evidence — 2026-11-05 UTC

`regression08/` preserves the failed pre-correction checkpoint: core999 passed /7 skipped /1 historical XPASS; extended2125 passed /4 failed /30 skipped. The complete captured source/test/ALIGN input set stayed unchanged throughout. These overlapping suites must not be added as unique test counts.

The four failures expose two compatibility gaps introduced by opt-in layout/scoring work: standalone legacy helper callers lacked the new `uses_actual` method, and default strict-runner calls passed new keywords through a previously three-argument builder interface. Original assertions remain unchanged. The narrow source correction passed all94 related tests with original assertions unchanged; its patch, before/after hashes, independent-review scope and logs are in `compatibility_fix/`. The original failed archive is not relabelled as passing.

`regression09/` is the completed corrected checkpoint: core999 passed /7 skipped /1 historical XPASS; extended2129 passed /30 skipped, with no failures or errors. Both commands returned0 and the captured producer/test/ALIGN inputs remained unchanged. The suites overlap. The source snapshot, exact commands, logs, JUnit and byte-verified archive manifest are included.

This checks the active A105–A113 implementation and compatibility correction. Isolated A114/A115/A116 work and A117 preparation are not part of this run. Passing these suites does not close remaining official-layout, original-model, native-transport or full-batch obligations.

Full logs, JUnit XML, before-run hashes, final source-stability check and the runner failure inputs/records are preserved here. Other temporary suite products remain in the recorded external run directory.

`a114/` preserves the subsequently promoted reference-layout implementation,
its 194-test run, both failed actual pilots, registration and independent reviews.
OTA misses its frozen X0 requirement; both pilots hit the A111 selection-reader
schema defect. All 37 native calls, including 30 intended mutations, are retained.
These results are separate from regression09 and remain failed whole cases.

`native_facts_v4/` records the bounded raw-text observer acceptance and promotion.
The initial missing-fixture collection failure and the corrected 136-test pass
are both preserved. No complete native transport claim follows from this module.
`A114_NATIVE_V4_ARCHIVE_RECEIPT.json` binds all 747 copied evidence files to their
unchanged external originals; only interpreter cache files were omitted.
