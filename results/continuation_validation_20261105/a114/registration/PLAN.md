# A114 registered two-case pilot — awaiting root execution GO

The promoted A114 implementation passed the root's 194 related tests. This registration was prepared afterward. Its source-only preflight loaded the two existing sources, built their canonical contexts/contracts and confirmed identical expanded ProbeConfig values, without placement, scoring, routing, native execution or simulation. `SOURCE_PREFLIGHT.json`, `CONFIG.json`, `EFFECTIVE_BEHAVIOR.json` and `SOURCE_FREEZE.json` preserve that work. No pilot has started and both fresh output directories are absent.

## Exact inputs and one common algorithm

- OTA: unchanged A112 `INPUTS.json` entry; original `2s_ota.sp` SHA256 `45f3d6619ba4d4349333b57a06e6f34aafef6d828684914e77e7833a842b0f31`; existing normalized source and placeholder parameter context retained. Exactly 10 devices, 36 ordered roles, formals `vp vn vout vdd vss ibias`; reference m4, outputs m5/m6 and independently frozen host sets.
- Dual: unchanged exposed `tests/round7/fixtures/a108_exposed_dual.cir` SHA256 `21d476393e714ea96ed8cdfde82c2977aadfd053809e8399ccc7293d5b0af4d0`. Exactly 9 devices, 34 ordered roles, formals `vinp vinn vout vdd vss ibias`; reference M406, outputs M403/M408. Existing illustrative model cards are retained; it is not an official or held-out source.

Both use rules+r5+r7 with the full unchanged R7_FLAGS expansion, R3/object/cert/interface execution, production/verified, seed0, bbox routing, review_wired selection, unchanged legacy proposal order, single_ended_gain_stage, preserve_complete_gain_stage, compensation_bridge, gain_drain_side, resolved_actual and external_core_left. The undeclared-terminal-stage option remains false as in A112; both sources declare their interfaces, so it is inapplicable. No per-case layout override exists. The sole case difference is the approved target: OTA4, dual1. Each has max64 attempts, soft180s search and **one outer600s window covering generation, its automatic final native validation, and the subsequent native/mutation matrix**. Any exhaustion remains a partial/failed result; no reset or retry.

`CONFIG.json` distinguishes base EngineConfig from ProbeConfig. `EFFECTIVE_BEHAVIOR.json` freezes the actual draw representation overlay, containers-off production drawing, body-final overlay, pitch ladder and bulk4 override status. Base representation flags are not asserted to be final glyph choices. Actual saved stencils/roles decide geometry and native evidence. The existing A110 caption behavior remains governed by the same frozen production source; no A115/A116 feature is silently enabled.

## Registered commands

After explicit authorization, run in `/workspace/Netlist2Schematic`:

```bash
source scripts/cloud/env.sh
source scripts/cloud/eda-env.sh
.venv/bin/python /workspace/n2s-cloud/continuation/A114-pilot-registration-01/run_pilot_once.py --case ota --authorization ROOT_GO.json
.venv/bin/python /workspace/n2s-cloud/continuation/A114-pilot-registration-01/run_pilot_once.py --case dual --authorization ROOT_GO.json
```

The registration contains each complete child CLI command. Run sequentially; a failed OTA does not permit replacement input or reseeding. Root may authorize one case at a time by listing its key. Required authorization fields: decision `GO_A114_REGISTERED_ONE_SHOT`, `cases`, `registration_sha256`, `source_freeze_sha256`, and `allow_native_matrix:true`. Approval of implementation or this plan does not satisfy that guard.

Fresh roots: `/workspace/n2s-cloud/continuation/layout-A114-ota-pilot-01` and `layout-A114-dual-pilot-01`. Persistent case STARTED and NATIVE_STARTED markers reside beside this registration and prevent repeat invocation. Child workers use the same explicit R3/hash/CP-SAT environment. Source, input and external script hashes are checked before and after. Timeout kills the process group; logs, artifacts and partial markers remain.

## Native scope: at most37 calls

Root clarified the design's “each saved positive candidate” requirement. Validate every actual accepted-view file (up to4 OTA plus1 dual) and each distinct final presentation. Existing `generate_pair` automatically validates the final presentation once. The additional matrix validates accepted files and applies all six frozen categories to **each** accepted file. Maxima: OTA1+4+24=29; dual1+1+6=8; total37. No reuse is planned; any later reuse requires byte-identical artifacts and identical source/configuration, and cannot authorize an extra call. A smaller admitted pool reduces actual calls. There is no numerical bench: `testbench=None` is explicit, so no ngspice/simulation branch is invoked.

`native_matrix_once.py` records every charged request before invoking `verify_saved_drawing` or `verify_native_bundle`, retains actual `.sch`, symbols, xschem output and reports, and never invokes a generator. A nonzero generation process may still leave actual accepted candidates; only those files enter the matrix. No absent candidate is reconstructed. Failed native baseline blocks that candidate's mutation controls. Tool failure is not credited as successful mutation detection. Matrix incompleteness or timeout is a failure, never permission to rerun.

## Six source-chosen categories per accepted artifact

1. Whole-scene horizontal reflection: actual devices, wires, ports and labels reflect together. Reference layout must fail; native electrical fidelity may remain valid. Record all axes instead of requiring all to fail.
2. Gate disconnect: m5.g / M403.g. Remove actual conductors and electrical anchors at that observed pin, using saved coordinates. Native ordered-terminal/source fidelity must fail. A missing selector is not_executed/failure; no substitute mutation.
3. Bulk disconnect: m4.b / M406.b. Remove actual B incidence. For supported3T/LT3, expose canonical4T only if every D/G/S world coordinate remains identical, then detach B. Record conversion, removed elements and actual change. No operation is a failure, not a negative success.
4. Actual stored reference model changed to A114_WRONG_MODEL. The independent original model is frozen in each case record. Source/native fidelity must fail. This metadata mutation does not claim unchanged visible-text semantics.
5. Actual stored reference width changed to123.456u with the corresponding numeric field and removed mutant-only expression provenance. Original width tokens are independently frozen; an identical original value makes the selector unavailable. Source/native fidelity must fail; visible text is separately reported.
6. Native formal downgrade: in a copy of that candidate's positive native bundle, change the unique actual vout iopin to lab_pin. This mutates the real native boundary, not the saved draw.io. Ordered native formals must fail; original saved geometry can remain valid.

The scripts specify deterministic transforms rather than future successful coordinates. Original sources and positive artifacts remain immutable. No alternate negative is chosen after seeing a result. The independent reviewer must assess the exact scripts and expected axes before execution. No fixed coordinates from A112 or from official figures enter generation.

## Positive acceptance and limitations

For each candidate require current contract/hash binding, exact source device/role/attribute/model/formal fidelity and actual reference body clearance/common gate row/inward facing. For final artifacts also preserve all existing source/native/annotation checks, A112 direct C/R or C-only drain-side geometry, stage ordering, no new hard/severe/warning defects, no label-cut fallback and actual full-image review. The real OTA retains X0. Selection DCO belongs to the A111 accepted view; final body/presentation evidence remains separate. A native pass cannot override a failed layout or readability axis.

This is one bounded development improvement plus one exposed control. It is not uniform supported-v1 acceptance, original-foundry numerical validation, a new benchmark family, a reserve test, or a replacement for A105–A112 history. All earlier failures and budgets remain unchanged. The generic native path retains its documented pre-A115 identity limitations; the pending source-free observer/native integration is not claimed here.

Practical failure conditions are explicit: unavailable mutation selector, nonidentical D/G/S conversion, invalid actual glyph, native tool failure, or an outer deadline prevents complete controls. Each preserves partial evidence and fails the corresponding scope without a substitute candidate, tool retry or extra budget.

## Root correction v2: precise negative-control credit

The native matrix now requires a concrete mismatch on the registered mutated instance and field: OrderedPinMismatch at the output gate/reference bulk, or AttributeMismatch at reference model/params.w, with the matching failed subaxis and native process status passed. An unrelated structure, name, attribute, pin or artifact error cannot credit these controls. Reflection and formal checks retain their registered axes. The six transforms, sources and all budgets are unchanged. Original registration and failure evidence remain preserved.
