# Ground-name policy split

2026-11-04, Astra design; same-family / provisional. Framework implementation belongs to `review_campaign` (netlist helpers) and `review_f1` (explicit consumers). This is a scoped merge correction, not a new inference method.

## Actual defect

Claude expanded the shared `netlist.is_ground_by_name` from membership in `GROUND_NAMES` to the additional pattern `(a|d)?(vss|gnd)[a-z0-9_]*!?`. Its transitive consumers include frozen R2 realization, extraction, recognition, graph classification and metrics. `/workspace/n2s-cloud/continuation/integration-review/r2-ground.json` demonstrates that an explicit R2 `vss_ota` circuit now acquires a ground glyph, `nmos3` and graph class `gnd`, whereas the original code gave no rail glyph, `nmos4` and `sig`.

Patching only `Circuit.ground_nets` and the R2 flattener cannot contain this global semantic change. A profile environment switch is also insufficient: explicitly selected R2 must behave as R2 even inside a process whose default profile is R3.

## Decision

Restore the existing public helpers to their exact legacy contract:

```python
def is_ground_by_name(net):
    return net.lower() in GROUND_NAMES

def is_ground(net):
    return is_ground_by_name(net) or net in _RAILS.get()[1]
```

Add explicitly named R3 helpers. `is_ground_by_name_r3` contains the existing Claude extension, without broadening its regex further. It is a pure name classifier. `is_ground_r3` combines that classifier with the already existing explicit `rail_context` membership only for probe/compatibility consumers that previously depended on that context. No helper reads `N2S_PROFILE`, introduces a new ambient profile context, inspects the call stack, or changes shared `GROUND_NAMES`, `TRUE_GROUND` or `NEG_SUPPLY` sets.

The existing R2 detector can select legacy versus R3 semantics in `Circuit.ground_nets`; R2 flattening remains explicitly legacy. In `_flatten_r3`, any existing broad-ground treatment in legacy-name metadata must use the explicit R3 helper. This does not authorize changing hierarchical net identity or interpreting a name as a global connection.

**Classification never aliases nodes.** `vss_ota`, `gnd_core`, `vss`, `agnd` and `0` remain distinct unless the source's actual parser/declaration semantics explicitly alias them. A named R3 ground glyph keeps the literal net text. Pattern matching does not permit a textless glyph to silently mean an arbitrary named rail, does not fabricate a formal port, and does not change model/parameter/name case semantics.

## Consumer boundary

Keep the legacy helper in R2 realization (`_Rails` with `rail_text='r2'`, `choose_symbol` with `bulk_rule='r2'`), R2 extraction, `graph.net_class`/topological graph, `_classify_port_r2`, `_recognize_r2`, `recognize_legacy`, legacy placement/local flip heuristics, metrics, routers, agent helpers and `datasets.anonymize_r2`. Their behavior is restored automatically by the public default. Do not alias an entire mixed module to the new helper.

Use explicit R3 imports at already R3-specific sites: `railspec._is_ground_name`, `roles.declare`, `_classify_port_r3`, `graph.interface_names`, `extract.wire_nets`, the R3 evaluation path's rail-label accounting, R3 binding/ground-name checks, the R3 drawio reverify lint and `realize._g_nr`. Explicit R5–R7 features such as intent, mirror-pair rules, cell templates, net annotations and the `probe/m3` pipeline should retain their extended name classification through those new imports. The probe's vendored helper imports may opt in without rewriting their function bodies; document the import change.

Shared helpers remain legacy by default unless an actual R3 caller demonstrably requires the broader policy. Prefer an existing explicit RoleMap/rail set. If necessary, a narrow optional predicate/rail-set argument with a legacy default can be passed by that R3 caller. Do not expand this fix into a wholesale rewrite of frozen metrics or unrelated baseline utilities. Any remaining intentional legacy behavior is explicit; historical exact R7 experiments execute from the separate frozen clone.

## Bounded acceptance

1. Re-run the reported `vss_ota` counterexample against original and merged R2 behavior: glyph set, rail set, selected symbol, graph class and relevant extracted bulk identity agree. Existing finite names, negative-supply membership and explicit legacy `rail_context` behavior still match the original.
2. Exercise explicit R2 with `N2S_PROFILE=r3`, and explicit R3 with `N2S_PROFILE=r2`. Results follow the explicit path and do not depend on the ambient default.
3. In R3, `vss_ota` and `gnd_core` still qualify as named ground rails through railspec/roles/probe. A saved drawing containing both and literal `0` retains three distinct named nodes. No alias-to-zero or accidental ground-domain merge is accepted.
4. Verify a single-ground MOS and a multiple-ground/body case through saved-file extraction and the existing native gate; ambiguous or absent implied bulk remains rejected or requires a real fourth terminal. Keep ordinary-label/deleted-terminal negatives.
5. Run the relevant focused regressions, then the parent's combined suite after all current fixes freeze. No expensive layout campaign is needed to establish this policy split. Do not weaken previous assertions to make the merge pass.

The separate Spectre project-function/source-ledger issue remains owned by the source adapter reviewer and is not part of this name-policy correction.
