# Explicit four-terminal BJT preservation

2026-11-04, Astra design; **same-family / provisional**. Bounded active-framework correction, not a PDK model or new simulation study. No framework code was changed by this review.

## Actual defect and existing support

The valid `ONLY_VEE` input in `tests/round3/test_I2_port_binding.py` contains:

```spice
Q1 c1 vinp e vee npn
Q2 vout vinn e vee npn
```

The parser already preserves ordered `c,b,e,s` and the literal substrate `vee`. The current saved drawing loses `s`; evaluation correctly fails `NoCorrespondence` and binds only one of two rails. Evidence: `/workspace/n2s-cloud/continuation/legacy-contract-triage/negative-rail-positive.json` and its `vee-r3.drawio` sibling. This is an active generation gap; neither the failure nor the source should be rewritten to retire it as an obsolete test.

Three separate causes require attention:

1. `src/n2s/symbols.py::_bjt` creates only `npn`/`pnp` with C/B/E. `realize.py::choose_symbol` always returns those three-pin symbols for BJT kinds.
2. Both `extract.py` and `binding.py` retain `PIN_ROLES[kind]` plus `symbols.OPTIONAL_PINS`. The base BJT roles are C/B/E and optional pins currently cover passives only. Merely drawing a fourth pin would still lose it during these projections.
3. `eda/xschem.py::solve_transform` deliberately compares the intersection of roles. A four-pin BJT can therefore geometrically fit the three-pin stock BJT on C/B/E and silently lose S if stock eligibility is not constrained. Fix the BJT dispatch, not this shared transform algorithm: MOS implied-bulk and other existing uses rely on its present behavior.

Existing pieces can be reused: the source Q grammar accepts C/B/E/[S]; drawio stencils carry actual named connection constraints; routing/extraction unions actual pin geometry; `spice_out.device_tokens` can emit actual retained pins; xschem's generated-symbol path already emits a real symbol with `@pinlist`, model and provided attributes. The strict named-pin/native harness already rejects missing/misconnected substrate pins once the end-to-end representation is retained.

No generic four-pin BJT symbol exists in the current `LIB` or stock xschem devices. Actual installed PDK examples exist at:

- `/workspace/n2s-cloud/nsx-toolchain/pdk/sky130A/libs.tech/xschem/sky130_fd_pr/npn_05v5.sym`: C/B/E/S; X wrapper and SKY130 model format.
- `/workspace/n2s-cloud/nsx-toolchain/pdk/ihp-sg13g2/libs.tech/xschem/sg13g2_pr/npn13G2.sym`: C/B/E/S; X simulation wrapper, separate Q LVS format, model/Nx defaults.

They demonstrate an independent visible S terminal, but they cannot be attached to bare `npn`/`pnp` Q devices without inventing a technology binding. Do not copy their model/default dimensions/multiplicity. Reuse the existing generic generated-symbol machinery instead.

## Minimal implementation contract

### New symbols and explicit R3 selection

Add distinct `npn4` and `pnp4` names. Leave existing `npn`/`pnp` geometry, constraints, primitives, labels and names unchanged. Preserve C/B/E coordinates and polarity convention in the new shape; add an independent physical S terminal, visibly identified as substrate. A compact candidate keeps the current 40×60 box and adds S at the unused right-middle `(40,30)` with a separate short lead/visible S marker. It must not draw that lead as a connection to the base or the collector/emitter strokes. Check actual rendered pixels and text clearances; coordinates can be adjusted if necessary without touching the old symbols.

Enable the new symbol only in the explicit R3 generation path and only when the actual device has exactly C/B/E/S roles. Use an explicit `choose_symbol` policy argument with a legacy default, supplied from `cfg.profile`, or an equally explicit local R3 branch. Do not use environment variables or rely solely on `bulk_rule != 'r2'`: an explicit R3 ablation can still select the old MOS bulk rule and must preserve an explicit BJT substrate. R2 selection remains exactly the old behavior. Three-terminal R3 devices remain exactly three-terminal; never create a substrate because a model name, supply name or symbol template happens to suggest one.

Keep an identity C/B/E/S pin map. Source substrate remains a real terminal even when its net equals E or 0; there is no new BJT implied-substrate rule. Placement, mirroring, routing, labels and rail connections use the final symbol's actual `pin_xy`, including S. Do not reinterpret BJT `s` as MOS source or `b` as MOS bulk.

### Preserve S through actual saved read-back

Add the two new names to the appropriate symbol-kind registry (`extract.SYM_KIND`, or consistent reader mappings). Extend the reusable optional-role contract for `npn` and `pnp` with `s`, so the existing binding and canonical extraction projections retain an **actually drawn** S. The required base roles C/B/E do not change; do not make every BJT four-terminal.

Use actual stencil constraints and connected geometry. `n2s_s`, `n2s_bulk`, a hidden source pin map, text at a non-terminal point or the reference circuit cannot recreate a missing S. A saved three-terminal replacement for a four-terminal source must fail. Review direct `SYM_KIND` consumers in reverify so the new names do not lose type visibility; avoid unnecessary changes if the mapping already suffices.

### Native generated symbol, no stock truncation

For a BJT with an actual fourth terminal, bypass the current three-terminal stock symbol. Use the existing generated-symbol path, with four actual pins in canonical Q order **C,B,E,S**. Do not rely on arbitrary dict insertion order. The generated four-pin symbol needs a distinct filename/key from any generated three-pin BJT (e.g. `n2s_npn4.sym`, `n2s_pnp4.sym`) to prevent mixed three/four-terminal bundles from reusing the wrong pin list.

For an ordinary Q source, actual xschem netlisting must produce `Qname C B E S model ...` in both required native modes, with original model and provided area/m/other supported attributes. Do not append the source substrate token to a netlist after xschem runs. The extra terminal must exist in the saved `.sym`/`.sch`, be connected there, and appear in the tool's actual output. Missing actual source-required S should be reported as unsupported/unplaced by the exporter, not sent through the three-pin stock path.

For an already registered X-called four-terminal BJT, preserve its X invocation, literal external master and original attributes through a generated four-pin wrapper symbol; do not convert it to Q or select a foundry-specific symbol implicitly. Confirm actual native invocation before claiming this structural path supported. This adds no PDK numerical model and does not alter the old NSX diagnostic converter or frozen replay.

### Fifth and other extra terminals

`wpi/pdk.py` already registers `npn13G2_5t` with C/B/E/S/T. This amendment does not invent its thermal semantics or a Q five-node syntax. In the new R3 BJT selection path, reject unsupported extra role sets explicitly and descriptively before making a four- or three-terminal symbol. The source remains preserved and the case remains unsupported. Never truncate T or turn an X-called five-terminal wrapper into an invalid five-node Q card. A future explicit five-pin X-symbol extension can be separate.

## Ownership and files

Recommended implementation owner: `review_f1` for `symbols.py`, `realize.py`, the minimal `extract.py` mapping/retention changes and focused tests. Coordinate `eda/xschem.py` with its current owner before editing; its changes should be limited to BJT pin-complete dispatch/generated-symbol identity and applicable checks. `binding.py` should consume the extended optional-role table without a separate special-case reconstruction. Parser/PDK/model/scoring changes are unnecessary for the reported Q4 input; if tests reveal another issue, report it before broadening scope.

## Acceptance and stopping rule

- Real positive: current `ONLY_VEE` saves visible Q1/Q2 S terminals attached to `vee`, preserves `vee` as a named negative supply distinct from 0, and passes source pin/attribute, saved evaluation/reverify and actual xschem native gates. Do not require numerical simulation of this unbenchmarked source.
- NPN and PNP Q4 fixtures with S distinct from E, S=E, S=0, and an ordinary non-rail substrate net preserve all four terminals. Include provided model/area/m attributes and a mirrored layout so stale fourth-pin coordinates cannot pass.
- A mixed Q3/Q4 saved bundle demonstrates unchanged three-pin behavior, correct distinct generated symbols and actual ordered native output. Explicit R2 selection remains unchanged even under an R3 environment; existing R2 symbols/outputs are not rewritten.
- Negatives on actual saved files: disconnect S (ensure no remaining real geometric attachment), connect S to a different existing node, replace Q4 with Q3 while retaining hidden hints, or alter model/attributes. The applicable strict gate fails; no source-side repair is allowed. A direct native terminal deletion must also fail literal pin fidelity.
- Registered X4 structural fixture retains X and four pins; registered X5 or an unexpected extra-role set produces an explicit unsupported result. No missing terminal may produce a positive certificate.
- Run focused existing parser/substrate, binding/extraction, reverify and actual-xschem tests plus new meaningful cases; the parent performs the combined regression once the amendment freezes. Inspect one generated Q4 preview at readable scale. No large layout campaign or new PDK simulation is needed for this correction.

Previously recorded unsupported-Q4 reports remain historical evidence. Update only the new-profile positive expectations after the actual implementation and native proof pass; retain mutation negatives and frozen R2 behavior.
