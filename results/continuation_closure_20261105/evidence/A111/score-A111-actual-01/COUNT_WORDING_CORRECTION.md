# External report count correction

The authorization binds **495 distinct paths: 485 common files plus 10 registered inputs**. All 10 inputs already occur in the authorization list. The wrapper checked the authorization list and then the registered inputs, so BEFORE/AFTER each contain 505 successful check rows representing 495 distinct paths. The original prose incorrectly described 495 common files plus 10 inputs.

Only external prose was corrected. The original report prose is preserved as `EXECUTOR_REPORT_v1.md`; original execution receipts, RESULTS, executor JSON, marker and artifact manifest remain unchanged. Their raw counters and original wording are historical evidence, not a revised count definition. The held common source set is 485 files.

This correction does not execute any scoring, normalization, generation, routing or tests.
