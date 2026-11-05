# A113 preflight 02 corrections

Only the owned source-contract/adapter files and dedicated executor tests changed. The grammar and all other production modules remain untouched. Preflight01 is preserved. The intermediate02 receipt preceding root's final uppercase model-type request is retained as `PREFLIGHT_before_model_type_fix.json`.

The initial source-only probes confirmed three issues: a valid Spectre primitive with `foo=1 Foo=2` was rejected as a duplicate; SPICE `.model Foo nmos` followed by `.model foo pmos` silently replaced the first declaration; and SPICE subcircuit formals `A a` were accepted despite its case-insensitive semantics. Independent review additionally found unknown Spectre masters acquiring invented positional roles and a Mick source Prefix override retaining the stale stock invocation.

Final behavior:

- Source records and devices expose `case_policy`. Spectre primitive fragments use `sensitive`; SPICE and frozen LT source manifests use `insensitive`; limited JSON uses `sensitive`. Device parameter lookup, duplicate detection and absent-field reporting follow that policy. Exact raw spelling/order remain unchanged. Spectre `foo/Foo` and `W/w` are separate supplied facts; absent `nf` does not become supplied from `NF`.
- The Spectre adapter remains a primitive instance/comment/blank reader. Native Spectre declarations, hybrid SPICE dot directives, unresolved masters and unsupported case aliases are rejected explicitly. It cannot invent positional terminal roles for `Mystery`. No broader Spectre grammar is claimed.
- SPICE model, subcircuit and formal-name duplicate checks use its case-insensitive policy. A statement's grammar context contains only global model declarations plus declarations from its own source subcircuit. Sibling model names cannot change its kind or model-definition provenance. Tests cover top/shared/local shadows and distinct sibling NMOS/PMOS definitions.
- SPICE model type keywords are case-insensitive in the semantic grammar context; `.model Foo NMOS` and PMOS/NPN/PNP variants preserve the exact raw card and referenced model token.
- A LT source Prefix that differs from the proven stock schema is rejected, as are unsupported source electrical attributes. The original QN and source attributes remain separate from stock defaults.

Validation: dedicated executor source tests plus the existing FE2 frontend suite passed, 123 tests in 1.35 seconds. This is a bounded source-phase result; the independent complete source oracle is maintained separately. Its original eight goldens are not modified. Generation/native/simulation remain zero, with no Circuit bridge, new language grammar, native integration or reserve access.
