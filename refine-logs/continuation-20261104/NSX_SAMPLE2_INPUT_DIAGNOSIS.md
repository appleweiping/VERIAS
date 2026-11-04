# Frozen NSX sample2 input diagnosis — read-only source audit

2026-11-04. Scope: only the two already drawn/authorized sample2 IDs
`c_d5e0a1a2fd7b` and `c_28ebba625211`. No framework file, frozen input, source
netlist, sample/frame record or execution result was edited. The original replay
remains `/workspace/n2s-cloud/claude-freeze2-replay` at frozen
`c5f16e717589a442f25e8db7b54a2301d68be798`; the authorized recovery evidence is
`/workspace/n2s-cloud/continuation/nsx-freeze2-recovery-01`.

Read-only probes imported the actual frozen modules with
`PYTHONDONTWRITEBYTECODE=1`, operated on circuit objects or strings in memory, and
wrote only new diagnosis receipts under `continuation/sample2-source-evidence/`.
No campaign, source code patch, Git operation or hypothetical passing baseline
was created. The original source and generated input hashes are in the receipts.

## Findings

| ID | Frozen outcome | Cause | Minimal proposed current-branch repair |
| --- | --- | --- | --- |
| `c_d5e0a1a2fd7b` |57 devices ingested, `.sp` written,126 round-trip issues | Checker compares `params_raw` expression text with the writer's deliberately specialized effective literals | Compare the serialized parameter contract using existing `semantics.effective_params`; retain original expressions/scopes as separate source provenance |
| `c_28ebba625211` | Source load rejects R1/R2, no generated `.sp` | Bare native R lines use a genuine PDK model identifier, but the converter adds model-kind declarations only for X-called PDK primitives | Recognize a registered compatible native R model form and add only its structural model-kind declaration, preserving original line/pins/model/W/L/m; never infer a substrate or numerical resistance |

The original driver correctly selects built inputs by `.sp` file existence,
not `INPUTS.json.ok` (`scripts/r7_nsx/run_sample.sh` lines41..46). Therefore the
57-device cell is among the48 built inputs that the original frozen driver would
run. It must not be silently removed from this recovery merely because the
round-trip diagnostic says false. The other cell has no built input and remains
an original ingest failure. Neither finding retroactively changes frozen scores.

## Parameter case: no loss of the bound values

Source simulation netlist SHA256:
`86050947f00fdde6db21bbee0a2aba91474706a00cb2d29b6ae8eed1f2001900`.
Generated frozen `.sp` SHA256:
`a0d9d0903ad99010196ab38ba49037282e874cf909bbefe8f8fd86df385cbd87`.
The frozen `_nsx_item` plus `make_condition(raw,seed=0)` and `deck_text` reproduce
that existing `.sp` **byte-for-byte** in memory.

The source uses nested real subcircuits and overrides, including:

- `x1 ... inverter_lv W_P=1u L_P=.13u W_N=1u L_N=.13u`;
- `x2 ... sc_bias_resistor ... Cs=1.8p`, which passes W/L through intermediate
  `W_P_R/L_P_R/W_N_R/L_N_R` defaults/overrides into transmission-gate children;
- `xM1 ... sg13g2_lv_nmos_stacked_x2 W_N=20u L_N=20u NG_N=20 M_N=1`, whose leaf
  length is `L_N/2`;
- `xM3 ... sg13g2_lv_pmos_stacked_x4 W_P=20u L_P=40u NG_P=20 M_P=1`, whose leaf
  length is `L_P/4`.

The strict parser already evaluates the correct instance scope. It retains
`params_raw`, `param_scope`, `_pvalues`, and `specialized_params`. For example:

| Device/key | Original expression/scope | Effective serialized value |
| --- | --- | --- |
| `x1/M1.l` | `L_P@x1` |`1.3E-7` |
| `x2/C1.value` | `Cs@x2` |`1.8E-12` |
| `xM1/M1_.l` | `L_N/2@xM1` |`0.0000100` |
| `xM1/M1_.w/ng/m` | `W_N/NG_N/M_N` in `xM1` |`0.0000200/20/1` |
| `xM3/M1__.l` | `L_P/4@xM3` |`0.0000100` |

`n2s.netlist._flatten_r3.bind_params` and leaf construction mark a local binding
specialized when its value differs from what the expression means in the global
scope. `n2s.semantics.effective_params` explicitly serializes those checked values,
because a flattened deck cannot carry different child-local meanings under one
global parameter name. `n2s.eda.spice_out._raw_params` uses that helper.

In contrast, `scripts/r7_nsx/make_inputs.py:signature` prefers `params_raw` and
compares raw strings in `diff_sig`. This produces126 differences such as
`L_P vs1.3E-7`; it is not evidence that the value changed.

Actual diagnostic results, saved in
`sample2-source-evidence/parameter-roundtrip.json`:

- original raw-text signature:126 differences;
- the same signature with only its parameter view replaced by existing
  `effective_params`:0 differences, including device identity/kind/pins/model,
  ports/directions, rails and globals;
- existing `semantics.signature` on each of57 bound devices:0 mismatched devices;
- in-memory negative: replace only the first serialized `l=1.3E-7` with
  `l=2.6E-7`, parse it with the frozen strict frontend: exactly
  `x1/M1.l:1.3E-7 vs2.6E-7` is detected.

This justifies a checker-contract repair. It does not justify deleting a warning,
assigning a missing symbol a default value, weakening scope/cycle errors, or
rewriting the frozen generated deck.

## Resistor case: authoritative two-terminal native R model

Source simulation netlist SHA256:
`cb14a127c95c049f629449c9beff01c25de6ead5c20c62d9cb511150c7452fc1`.
The actual lines are:

```spice
R1 net3 net2 sky130_fd_pr__res_generic_l1 W=1 L=1000 m=1
R2 vss net10 sky130_fd_pr__res_generic_l1 W=1 L=200 m=1
```

These are already primitive R statements; they are not X subcircuits. The restored
pinned Xschem symbol
`/workspace/n2s-cloud/nsx-toolchain/pdk/sky130A/libs.tech/xschem/sky130_fd_pr/res_generic_l1.sym`
formats `@name @pinlist sky130_fd_pr__@model W=@W L=@L m=@mult` and has exactly
two terminal boxes, named P/M with pin numbers1/2. It has no body terminal.
The pinned Netgen setup separately lists this device among metal resistors.

The installed PDK's `.config/nodeinfo.json` records primitive-library commit
`ce7e41ed298100b3974fb47c601ac8eadef50c4e`. The exact official upstream model source
at that commit was read over verified HTTPS and retained, with LICENSE and hashes:

- `models/sky130_fd_pr__model__r+c.model.spice`, SHA256
  `83add388bf5337dd816f40a60decd3e9cff4a63271a5a6ae45bfd3f9c8f9415f`, line136:

  ```spice
  .model sky130_fd_pr__res_generic_l1 r tc1r={tc1rl1} tc2r={tc2rl1} rsh={rl1} dw={"-tol_li/2-li_dw/2"} tnom=30.0
  ```

- `models/r+c/res_typical__cap_typical.spice` declares `rl1=12.2` and
  `tol_li=0`, and includes the model source. It also includes the broader parameter
  library. These references establish genuine model identity/type, not a complete
  standalone numerical R simulation closure installed by this diagnosis.

The raw W/L tokens and multiplicity must be preserved. There is no need to assign
an ohmic `value`, convert units, use the symbol's displayed resistance formula as
a simulator model, copy a substrate from neighboring devices, or map its identity
to another resistor family. The existing broad registry's optional third body for
some resistor families must not be extrapolated into an actually two-pin R line.
The authoritative model is a native SPICE resistor with sheet-resistance/width
correction and temperature parameters, not an inferred three-pin wrapper.

`to_primitive_spice` processes X lines only. Native R lines take the `out.append`
branch, so `_MODEL_CARD['res']='r'` never acts on them. The resulting text lacks a
`.model` declaration for this external model, and the strict grammar correctly
rejects the undecidable value/model token. Current merged and frozen versions
have the same bug.

The in-memory diagnosis added only `.model sky130_fd_pr__res_generic_l1 r` as a
**structural kind declaration**, leaving both R lines unchanged. The same frozen
frontend then loads22 devices, including:

- R1 pins `{p:net3,n:net2}`, model unchanged, raw `{w:1,l:1000,m:1}`;
- R2 pins `{p:vss,n:net10}`, model unchanged, raw `{w:1,l:200,m:1}`;
- neither device acquires a body or an invented value.

This probe is recorded in `sample2-source-evidence/bare-resistor-model.json`.
It is not a generated input, numerical model replacement or changed frozen
baseline. HTTPS sources, fixed revision and source hashes are recorded in that
folder's `SOURCES.json`.

## Minimal proposed fix and tests, pending root authorization

Only on the current GPT branch, labeled after-fix:

1. In the C-raw round-trip signature, use the same existing `effective_params`
   parameter view that the writer serializes. Keep original expressions and
   scopes in source provenance; do not change the frontend evaluator or writer.
   Keep exact identity, pins, models, ports/directions, rails and globals checks.
2. Extend PDK structural declaration handling to compatible, registered native
   model-form R statements. Keep the original text, pin count, W/L/m and model
   identity. Do not rewrite them into X form or infer a third pin. Preserve
   existing explicit model cards without replacing their coefficients; numeric
   resistors and parameter-valued resistors stay unchanged. Unknown or
   incompatible model/element kinds remain rejected. This can use the existing
   registry and model-card machinery rather than a second model parser.
3. Add focused fixtures for nested defaults/overrides, reused parameter names in
   separate instances, arithmetic `L_N/2`/`L_P/4`, capacitor Cs and multiplicity.
   Positive round-trip uses effective values; changing one bound numeric value
   must fail. Unresolved expressions remain unresolved and cycle/ambiguous scope
   failures must not become passes.
4. Add native PDK resistor fixtures reproducing these exact two lines, both
   leading comments and hierarchy, a predeclared real model card, numeric and
   parameter-valued resistors, unknown models, and a wrong primitive kind. Check
   that no body/value is added and the model/attribute/source lines remain intact.
5. After authorization, regenerate these two inputs in a new after-fix output
   directory and rerun focused existing parameter/PDK/round-trip tests. Reproduce
   the original written deck's hash for the parameter case. For the resistor
   case, saved/native structure is a later separate validation; the structural
   type card must not be reported as a real physical resistor simulation model.

Current and frozen relevant sources are byte-identical at diagnosis time:
`src/n2s/wpi/pdk.py`, `datasets.py`, `semantics.py`, `spice/params.py`, and
`scripts/r7_nsx/make_inputs.py`. The report therefore distinguishes a cause-level
current-branch proposal from the unchanged frozen recovery evidence. No fix has
been applied by this task.
