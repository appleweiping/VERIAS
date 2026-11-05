# Frozen A115 native_facts v4 independent review

**PASS for the bounded pure observer; same-family/provisional.** R4 is corrected. No new actionable blocker was found in the complete v3→v4 code/test delta and support contract. This intentionally resumes the v3 independent reviewer; it is separate from the implementation executor's replay.

Directly verified staged/frozen source SHA256 `54d0112dfd1fb98b37db87d55d3ffca186dfc010bd3762af45e7d23b6d57ab14`, test SHA256 `eb3c22de734f691408282a014c2ab9b685425b8c7b9617ab758e502b5758375d`, and implementation-receipt SHA256 `d0f63550db3c0929382db313f2bec613083e86afbbe324dcb64fbfc3707d2a79`. Exact reviewed source/test copies and the delta/support/receipt are frozen here.

- Original independent harness: **28/28 pass**, exit 0, copied unchanged.
- Independent v3 additional harness: **52/52 pass**, exit 0, copied unchanged. Its three v3 `.end` failures now pass.
- New independent scoped termination/control assertions: **17/17 pass**, exit 0.
- Implementation test suite independently rerun: **136/136 pass**, exit 0.

These are fresh reviewer executions. Executor replay results were read as claims, not counted as independent execution. Legacy result filenames `CONTROL_RESULTS_v2.json` and `ADDITIONAL_RESULTS_v3.json` are preserved because the unchanged scripts write them; both identify the actual v4 module hash. Exact subprocess commands, cwd, PYTHONPATH, bytecode-disable setting, stdout/stderr and exit status are in the corresponding `*_EXECUTION_v4.json` and output files.

The first active `.end` now sets termination before later device/global/definition branches can run. Meaningful trailing statements retain exact raw bytes/tokens, become `inactive_after_end`, and carry `native_statement_after_end`; comments and blank lines remain permissible. A malformed `.end` with extra tokens still terminates and reports `native_invalid_end`. A trailing `.ends` cannot repair an already unclosed definition. The original failure inputs no longer contribute an active card or a global union.

The new 17 controls additionally place a duplicate scoped definition, a duplicate card, a global declaration and transport-looking comments after termination. Only the pre-end Amp card/interface survive; ordered pin roles, raw node spelling, model/value presence and definition-local namespaces remain exact. The trailing duplicate does not cause an active collision, and the global cannot retroactively change the earlier local node. Both full text and mixed-LF/CRLF bytes match the literal input. Explicit title-line and comment policies retain their existing behavior.

Control regions remain opaque until the first `.endc`. An internal `.end`, `.global` or nested-looking `.control` is data, as the support contract now states. The added controls verify that such text cannot terminate or globally union the active deck, and that the following real scoped card still decodes. This does not claim control-language validation or execution, and does not expand the supported domain.

R1–R3's bounded scalar handling, strict nested map import and typed immutable records remain covered by the unchanged original controls. The additional unchanged harness retains checks for source-free signatures/imports, raw field presence, exact ordered terminals/roles, parameter duplicates and X invocation. The full source change adds only termination state/ordering and documentation; it introduces no source/Circuit/expected-incidence input or external execution path.

All recorded inputs stayed byte-identical across this review, including the v3 review artifacts, original failure outputs and both copied reviewer scripts. Prior fixture freeze verification and review limitations remain recorded in the v3 report. The original repository has known unrelated A114 promotion drift disclosed by root; this review makes no whole-repository stability claim and edited neither original nor stage.

No native tools, generation, simulation, actual new corpus, source comparison or saved physical observer ran. Actual-format origins and physical attachments still require later saved-artifact evidence. This verdict does not establish N_strict, numerical equivalence, broad dialect completeness or promotion. Root owns the promotion decision and timing.
