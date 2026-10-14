# I7 - Input completeness, native EDA output, re-netlisting, edit re-verification, incremental update

Round 3, **final design** (after the second review). Date: 2026-10-14. Repository HEAD: 6ca9248 (= server `dev/`).
Deadlines: DAC 2027 abstract 2026-11-11, full paper 2026-11-18. Shared schedule anchors (from I2/I4/I8): I2 API freeze
10-23, renderer/style freeze 10-27, method freeze `v3-method-freeze` 10-28.

Positioning (already decided): ANCHOR is a netlist-to-schematic **framework** whose output preserves the full circuit
(models, parameters, multiplicity, controlled-source and coupling relations, fixed port bindings) and can be continued in
EDA flows.

This document replaces the earlier `I7_design.md` of this round. It keeps that version's verified material and adds what
the second review asked for: a single scope reconciled with the tests on disk, one native target with an independent
netlister in the MVP, stable instance identity, net-name preservation, oriented passives, a non-circular LTspice
reference, an explicit authority rule for visible text, and a smaller MVP aligned with the freeze dates.

Evidence for this document (all new files; nothing tracked was modified):

| Where | What |
|---|---|
| `tests/round3/test_I7_input_completeness.py` (52 tests) | front end: silent drops, phantom devices, title policy, line/token ledger, directive semantics, flatten |
| `tests/round3/test_I7_output_fidelity.py` (17 tests) | re-netlisting, visible fidelity, re-verification after edits, reader robustness, xschem target, fairness, frozen prompt view |
| `tests/round3/test_I7_identity_and_names.py` (13 tests, new) | continuation comments, duplicate names, instance identity, net names, oriented passives, LTspice reference vs Weave's reader, independent SYMATTR scan, parameter-only ECO |
| `tests/round3/test_I7_tiers.py` (new) | the tier of every I7 test (GUARD / MVP / MVP-native / MVP-stretch / FULL), checked by a meta-test; `python test_I7_tiers.py MVP` prints the MVP node ids |
| server `r3/I7/` | round-1 scripts (`I7_audit_inputs.py`, `I7_eco_stability.py`, ...) |
| server `r3/I7/final/` | earlier round-3 probe (`I7_final_probe.py/.out`, `I7_conda_probe.out`, `I7_weave_align.py`) |
| server `r3/I7/r3final/` | this version: `I7_r3_probe.py/.out` (P1-P6), `I7_r3_p1b.py/.out` (Weave partition check), `run_tests.sh`, `pytest_r3final.txt`, copies of the four test files |

The I7 test files are my own untracked files. In this version I changed three existing tests so that they match the
rescoped MVP and I1's display rule (section 13), added `test_I7_identity_and_names.py`, and added the tier file.

---

## 1. Problem statement and reproduction

### 1.1 The user's point

Unsupported device statements are dropped without any message. In the user's example, six device statements (including a
behavioural source, a switch and a mutual inductance) parse to three devices, and no error is raised. The verifier then
only checks the truncated `Circuit`. On the output side, the main deliverable is draw.io, and it lacks:

- native EDA output that keeps models and parameters,
- automatic re-verification after the file is edited,
- incremental update,
- re-netlisting.

### 1.2 Reproduction

```
ssh -n pw-server 'bash /media/lenovo/data2/netlist2schematic/r3/I7/r3final/run_tests.sh'
# = cd r3/I7/r3final; PYTHONPATH=dev/src <n2s python> -m pytest -q -p no:cacheprovider \
#     test_I7_input_completeness.py test_I7_output_fidelity.py test_I7_identity_and_names.py test_I7_tiers.py -rA --tb=line
```

**Result on HEAD: `76 failed, 4 passed, 3 skipped in 59.46s`** (`r3/I7/r3final/pytest_r3final.txt`).

- The two earlier files alone still give `65 failed, 1 passed, 3 skipped`, the count the reviewer reproduced.
- The 4 passing tests are exactly the 4 GUARD tests:
  - `test_I7_GUARD_meg_and_milli_suffixes`;
  - `test_I7_GUARD_uncoupled_passives_stay_orientation_free`;
  - `test_I7_GUARD_ltspice_reference_connectivity_agrees_with_weave_reader`;
  - `test_I7_GUARD_every_test_has_exactly_one_tier`.
- The 3 skips:
  - the xschem netlister test (no xschem binary yet; MVP-native);
  - the LTspice `.asc` output test (FULL);
  - the ECO test (FULL).
- Tiers (`test_I7_tiers.py`): GUARD 4, **MVP 74**, MVP-native 2, MVP-stretch 1, FULL 2. All 74 MVP tests fail today.

Observed failure messages, verbatim and grouped:

| Group | Observed |
|---|---|
| User counterexample | `silently lost ['B1', 'S1', 'K1']: parsed devices = [('V1','vsrc'), ('L1','ind'), ('L2','ind')]` |
| End to end | `source had 6 device statements, Circuit has 3 (['L1','L2','V1']), yet evaluate() reports exact_strict=True with no input-completeness qualifier` |
| Element letters | Each of A, B, J, K, N, O, S, T, U, W, Z: `silently lost ['X1']` (11 cases) |
| `.control` block / text after `.end` | `phantom devices invented ...: [('R9','res'), ('echo','vcvs'), ('iplot','isrc'), ('let','ind'), ('meas','nmos')]` |
| Title line (default policy) | `phantom device from the title: [('Current','cap',{'p':'mirror','n':'bias'}), ...]` |
| Title policy API | `parse_netlist() got an unexpected keyword argument 'title'` (4 tests) |
| Line/token ledger | `Circuit carries no ledger` |
| Token mis-binding | `'M1 d g s b t5 nch_dnw w=1u l=0.1u' -> ('M1','nmos','t5',['d','g','s','b'],{...})`; `'X1 a b mysub $note' -> model '$note'`; `'M3 ... w = 1u' -> params {'': '', ...}`; `'X2 a b sub params: w=1u' -> model 'params:'`; `'Q1 c b e sub QPNP_HV 2' -> ('Q1','npn','sub',['c','b','e'])`; `'D1 a k dmod 3'` -> area lost; `M2` with 6 nodes -> model `'t5'` |
| Continuation comments (new) | `('X1','subckt','here',['a','b','mysub','$','note'],{'w':'1u'})`; `('R1','res','',['a','b'],{'r':'2k','value':'1k'})` from `+ 1k ; was r=2k before trim` |
| Duplicate names (new) | `duplicate instance silently kept/renamed: ['R1', 'R1_1']` and `['R1', 'r1']` |
| Directive semantics | `unexpected keyword argument 'dialect'` (3 PARHIER cases and scale); PARHIER collision `DID NOT RAISE`; `.option foo=1`, `.alter`: `DID NOT RAISE`; `.temp`: no ledger |
| Backslash continuation | `subckt port list mis-parsed: ['VDD','VSS','o1','o2','\\']`; `VCO_type2_65.sp: 8 devices (reference 32), unexpanded models ['\\']`; `vco_dtype_12_hierarchical.sp: 10 devices (reference 144)` (`_res` 24/158, `_res_constrained` 17/158) |
| Spectre | `[('I0','subckt'), ('I1','subckt'), ('M0','nmos'), ('M1','pmos')]` (subckt body leaks to top level); `{'M0':'subckt','M1':'subckt'}` |
| Include | `silently lost ['opamp_macro.lib']` |
| Flatten | `unresolved parameters after flatten: {'w':'{w}','l':'0.1u','m':'{m}'}`; `.global vbn ignored: tail gates on {'X1.M2':'X1.vbn','X2.M2':'X2.vbn'}`; `local node 'vneg' of X1 and X2 shorted together`; black box `silently lost ['X1']` |
| Tokenisation | `X1 bound to model '}' with pins ['a','b','mysub','w','*','2']`; `Q1 parsed as kind=npn model='sub'` |
| Instance identity (new) | `identity changed: ['I5', 'XI5']`; `['MxI0.MN0', 'MxI0.MP0', ..., 'xI0.MN0', ...]` |
| Net names (new) | `net names lost: ['VDD', 'VOUT', 'n1', 'tail'] -> ['_u1', '_u2', 'vdd', 'vout']` |
| Orientation (new) | `coupling not represented: ['L1','L2','R1','V1']`; `C ic=0.5 with swapped terminals reported equivalent` |
| LTspice reader | `transformer benchmarked without its coupling: devices ['L1','L2','R2','V1']`; `SYMATTR Value/SpiceLine dropped: {'V1':(None,None),'R2':(None,None)}`; independent scan (new): `449/449 SYMATTR Value texts missing from the reference IR, e.g. [('lt_Full_bridge_rectifier','V1','SINE(0 4.86 88)'), ('lt_Full_bridge_rectifier','D2','1N4148'), ...]` |
| Writer | `to_spice() is lossy` (`M1 out in 0 0 NMOS`, `F1 out 0 2`) |
| draw.io re-netlisting | every value lost, e.g. `'R1': (('res','',{'value':'1k'}), ('res','',{}))` |
| Visible text | `semantic attributes not visible ['V1 value','R1 value','R2 value','M1 model/W/L/m']` |
| Edit-Data / stale label | `device cells carry no attributes (bare mxCell)` |
| Re-verification | `No module named 'n2s.reverify'` (4 tests); `No module named 'n2s.eco'` (stretch) |
| Free text | `['0', '_u1', 'gain stage', 'vout']` (vin renamed by a note) |
| Compressed file | `ValueError: no mxGraphModel (compressed diagrams are not supported)` |
| Native target | `No module named 'n2s.eda'` |
| Fairness | `agnd and vss merged into one net for Weave` |
| Prompt view | `cannot import name 'topology_view'` (golden = round-2 `to_spice()`, checked byte-identical on HEAD) |

### 1.3 Additional evidence

From `r3/I7/final/I7_final_probe.out` (earlier this round):

- **Names only in the deliverable.** Every device cell of the divider shows only its name (`V1`, `R1`, `R2`, `R3`, `M1`).
- **Free text joins nets** (drawio.py:198). A note "Gain stage" on the vin wire renames vin. The same note on two wires
  shorts them (strict equivalence becomes False).
- **Compressed files are refused** (drawio.py:179-180).
- **Reference integrity.** Renaming `Vsense` to `Vx` in the F-stage drawing still gives `strict True`; the extracted F1
  has params `{'inst':'dev_F1'}`.
- **ALIGN semantic directives:** `switched_capacitor_filter.sp:9 .OPTION ... PARHIER=LOCAL ...`, `.TEMP 25.0` in two
  files. `.option scale=1e-6` leaves `w=2` unscaled. A global/subckt `.param w` collision stays `'{w}'`.
- **Weave adapter merges grounds:** `al_switched_capacitor_filter ['agnd','vss']`,
  `al_telescopic_ota_guard_ring ['0','vss']`. These are 2 of Weave's 3 non-exact ALIGN results in `A3_align`.
- **VLM read-back parser** turns `meas tran t1 MAX v(a)` into an NMOS.

From `r3/I7/r3final/I7_r3_probe.out` and `I7_r3_p1b.out` (this version):

| Probe | Observation |
|---|---|
| P1 LTspice reference vs an independent reader | Weave's `verify.js` (its own `.asc` parser, symbol table and wire union) against a netlist written from **our** reading of each of the 54 included files: **53/54 pin partitions MATCH**. The 54th (`lt_professional_input_stage`) is not comparable: its V source is named `Mains_voltage`, and Weave's netlist grammar reads any `M...` line as a MOS. Our connectivity reading is therefore confirmed by independent code; values and directives are not (Weave never compares `Value`). |
| P2 Net names on the **final** round-2 drawings | `A3_align` (33 drawings, 558 source nets): `rules` keeps **315/558** names verbatim (324 case-insensitively), 208 nets come back as `_uN`, **0/33** drawings keep every name; `agent_labels` 322/558, 1/33; `rules_bonl` 315/558, 0/33. Meanwhile **524/558** source names are written into the files as wire `n2snet` (drawio.py:98) and ignored by `extract`. Examples: `al_adder` loses `n1 n2 vgnd vps xI0_n1 xI1_n1`; `al_block_spacing_bug` loses `tail vss` (`vss` becomes `0`). (The LTspice reference already uses `_uN` names, so its rates are not meaningful.) |
| P3 Instance identity through `to_spice` | The instance-name set changes in **38/2950** AnalogGenie circuits (`I0`→`XI0`, Spectre subckt instances) and **11/34** ALIGN designs (`xI0_MN0`→`MxI0_MN0`), because of `_prefixed` (netlist.py:109-110). |
| P4 Orientation | A transformer with the secondary winding reversed (`L2 b 0` vs `L2 0 b`) is `equivalent(..., 'strict') == True` (K is dropped and `ind` is unordered, graph.py:26). A capacitor with `ic=0.5` and swapped terminals is also equivalent. |
| P5 Continuation comments | `X1 a b mysub` + `+ w=1u $ note here` → model `here`, pins `[a,b,mysub,$,note]`. `R1 a b` + `+ 1k ; was r=2k before trim` → `{'r':'2k','value':'1k'}`. A `;` comment on an M continuation is dropped only because M discards every token after `rest[4]`. |
| P6 Directive census | ALIGN (39 files): `.subckt` 97, `.ends` 97, `.param` 42, `.model` 3, `.temp` 2, `.option` 2 (keys `ingold artist psf measout parhier probe march accuracy post`), `.end` 2. **No** `.option scale`, `.include`, `.lib` or `.global`. Circuits-LTSpice (54 included files, TEXT `!` statements): `.tran` 33, `.ac` 17, `.step` 10, K 9, `.param` 7, `.function` 4, `.dc`/`.op`/`.ic`/`.tf` 1 each. |

Tooling facts (read-only checks):

| Tool | Status |
|---|---|
| ngspice 41 | Runs from the conda package cache `/media/lenovo/data2/anaconda3/pkgs/ngspice-exe-41-hb224a76_0` with no install (I1's probe P6). |
| xschem | `xschem 3.4.4` (11.8 MB) is on the litex-hub channel at conda.anaconda.org (not on the tuna mirror). Its dependencies are already in the local package cache: `tk-8.6.13/8.6.14/8.6.15`, `cairo-1.18.4`, `xorg-libx11-1.8.12/13`. Only the xschem package itself must be downloaded. I8 needs the same binary (I8 decision 1). |
| LTspice | Not installed on the hub (5 standard install paths checked). |
| draw.io desktop | Installed on the hub (`%LOCALAPPDATA%\Programs\draw.io`), so its own editor code is available for E4. |
| node | Server v22.20.0; hub `D:\devtools\node`. Weave's `verify.js` runs on the server. |
| disk | data2 has 282 GB free (92% used). |

---

## 2. Root cause

The front end does no accounting. Anything it cannot map is discarded, anything that looks like an element becomes one,
and names are rewritten on the way out. The verifier compares the drawing only with this filtered, renamed `Circuit`,
using a graph that ignores names, attributes and the orientation of passives. On the output side, IR attributes never
reach the deliverable, the reader throws away the net names the writer stored, and no independent netlister is in the
loop.

### Input side

**`src/n2s/netlist.py`**

- **`_join_continuations` (177-195)**
  - Only `+` continuation is handled; a trailing `\` is not.
  - There is no title rule, no `.control/.endc`, and no stop at `.end`.
  - Inline comments are stripped from `line` (186-190), but a `+` line is appended as `s[1:]`, where `s` was computed at
    183 **before** stripping (191-192). Comments on continuation lines therefore become tokens (P5).
  - Stripping is not quote- or brace-aware, and `$` is recognised only as `"$ "`.
- **`parse_netlist` (198-238)**
  - The `.model` scan (201-209) keeps polarity only.
  - Lines 227-228 skip every `.` directive and the Spectre keywords without a record.
  - Lines 229-231 drop `None` results silently.
- **`_parse_params` (254-262)** splits on whitespace: `{w * 2}` becomes three pins, `w = 1u` becomes `params['']`.
- **`_parse_device_line` (265-319)**
  - Only M Q R C L D V I E G F H X are handled; any other letter returns `None` (319).
  - `IndexError/ValueError` are swallowed (317-318).
  - M takes `nets = rest[:4]`, `model = rest[4]` and ignores the rest (284-287). Q takes `model = rest[3]` (288-293),
    so the substrate is dropped. X takes `model = rest[-1]` (315-316).
- **`_make_device` (322-333)** returns `None` silently when there are too few nets.
- **`_uniquify_names` (336-343)** renames exact duplicates (`R1_1`). Case variants (`R1`, `r1`) stay as two devices,
  although SPICE instance names are case-insensitive.
- **`flatten_circuit` (346-369)**
  - Global nets come from the name heuristics `is_ground/is_supply` (358), not from `.global`.
  - Black-box instances vanish.
  - Instance parameters and `m` are not bound (359-360).

**`src/n2s/datasets.py`**

- `load_spice_top` (51-67) and `align()` (74-84) drop designs with residual subckts (81) or exceptions (79-80)
  silently. Flatten uses `sep='_'` (64, 67).
- `circuits_ltspice` (116-144) builds the **reference netlist** with our own `asc_to_schematic` + `extract`
  (126, 131). This is the same reader family that later reads drawings, so the reference is circular. It also drops
  files silently (129-130 unsupported symbols, 132 unattached pins, 135-136 duplicates) and keeps no manifest.

**`src/n2s/baselines/weave.py:asc_to_schematic` (86-132)** reads only `SYMATTR InstName`; Value, Value2, SpiceLine,
SpiceModel and every `TEXT !` directive (K, .model, .param) are ignored.

**`src/n2s/evals.py:31-34`** parses the VLM read-back with the same lenient parser and turns any exception into an
empty circuit, so unparsed lines and phantom devices are invisible.

### Verification

- **`graph.py:26`** maps every `SYMMETRIC_2T` kind (netlist.py:34: res, cap, ind) to the unordered role `t`. Once K
  is represented, the dot convention makes inductor terminal order part of the circuit; `ic=` makes capacitor and
  inductor terminal order part of it too.
- **`graph.equivalent` (61-68)** is anonymous VF2 over kinds and roles. Names, attributes and references play no part
  (I1 owns the replacement `verify`).

### Output side

- **`netlist.py:Circuit.to_spice` (89-106)**
  - MOS and BJT models are written as `kind.upper()` (95, 97).
  - Only `params['value']` is written for other elements (101-104).
  - The F/H control is dropped: `F1 out 0 2` re-parses with `ctrl='2'`.
  - No `.model`, `.param`, `.subckt` or `.global` is written.
  - `_prefixed` (109-110) renames instances whose first letter is not the SPICE letter: `I5`→`XI5`, `xI0_MN0`→`MxI0_MN0`
    (P3). Nothing records the mapping.
  - This text is both the LLM prompt (agent.py:88, 247; llm_direct.py:56; eeschematic.py:987) and the shipped netlist
    (scripts/export_outputs_v2.py:70, make_gallery.py:80).
- **`realize.py:103-104`**: the device label is `d.name` only.
- **`drawio.py:to_drawio` (54-113)**: bare `mxCell`, `value=label`, no attributes. It does write `n2snet=<net>` on every
  wire style (98).
- **`drawio.py:read_drawio` (175-241)**
  - Raises on compressed files (179-180); iterates bare `mxCell` only (182).
  - Treats every text cell with a value as a net label (198).
  - Skips unmapped shapes silently (208-210).
  - Keeps the wire `n2snet` in `Wire.net` (240), which nothing downstream uses for naming.
- **`extract.py:extract` (62-185)**
  - Lower-cases every label and rail name (74, 79), so `VOUT` comes back as `vout`.
  - Names a net only from labels, ports and rails; all other nets become `_uN` (142-148), although the wires carry the
    source name. With several labels, it picks the alphabetically first one (138-141).
  - Skips unknown symbols (163-165) and devices with missing roles (179-182) silently.
  - Invents a MOS bulk when the symbol has no bulk pin: the first ground or supply root, or `'0'`/`'VDD'` (176-178).
  - Re-creates devices with `model=''` and `params={'inst'}` (184).
- **`pipeline.py:evaluate` (27-65)**: no input-completeness term; the port check is a name-set count (I2).
- **`baselines/weave.py:to_ltspice_netlist` (138-178)**: renames every ground-named net to `0` (144-147), which merges
  distinct grounds, and replaces values with dummies (158-169).
- **No independent netlister, no reverify, no ECO module.**

---

## 3. Verification contract (consistent with I1, I2, I8)

For a deliverable artifact A in {`sch` (xschem, native), `drawio`}:

| Field | Definition | Owner |
|---|---|---|
| `input_complete` | `ledger.complete`: every physical line belongs to exactly one statement, every non-blank character of an element or directive statement belongs to exactly one token, every token has exactly one declared role, no statement is `rejected`, and no title ambiguity is unresolved | I7 |
| `identity_kept[A]` | Every source instance and every source net is recovered from A under its IR name (case as in the source; mapping through the recorded `NameMap` when a format forces a different spelling) | I7 |
| `renetlist_exact[A]` | The circuit re-netlisted from A is attribute-exact equivalent to the source (I1 `verify(level='attr')`): kind, model, resolved parameters (raw text when unresolvable), multiplicity, control and K references, B sense pins, orientation of oriented passives, circuit directives. For `sch` the re-netlister is **xschem's own netlister**; for `drawio` it is our reader (**self-consistency only**). | I1 (semantics), I7 (re-netlisting) |
| `ports_bound[A]` | Fixed port binding: each declared port is bound to the same-named net with the same direction | I2 |
| `refs_resolved[A]` | Every reference resolves in the re-netlisted circuit: F/H/W controls, K inductors, B nodes and branch currents, and nodes or instances named in kept testbench lines | I7 |
| `visible_consistent[A]` | Displayed text equals the text rendered from the stored attributes, and every attribute the display policy requires (I1 "distinguish + legend") is shown. For `sch` xschem renders `@value/@model/...` itself; we check the symbol templates once per symbol. | I1 (policy), I7 (check) |
| `lint_clean[A]` | No unrecognized electrical cell, unattached pin, dangling end, label or net-name conflict, duplicate instance, kind/symbol mismatch or unresolved implied bulk | I7, I2 |
| `verified[A]` | Conjunction of the seven fields above | |
| `verified` | `verified[sch] AND verified[drawio]` when the native target is emitted | |
| `sim_agree` (extra evidence) | ngspice: source deck vs **xschem-netlisted** deck, same model cards and testbench | I7 |

**Authority rule for visible text and attributes (must-fix 9).**

- The stored attributes (D) are the **record** of the design. The visible text (S) is **derived** from D by a
  deterministic renderer (`render_text`, using I1's display policy).
- Verification requires `S == render(D)`. Any difference is a hard reverify error (`VisibleTextMismatch`, I2's
  `HiddenVisibleMismatch` for names). There is no silent preference for either side.
- When a designer types into a label, draw.io replaces the placeholder template with literal HTML. S then no longer
  matches D, and reverify fails and shows both texts.
- The repair is explicit: `n2s relabel` regenerates S from D after an intended Edit-Data change. To apply a typed value,
  the designer edits D (Edit Data) or runs `n2s adopt-visible <cell>`, which parses S into D and reports the change.
- Back-annotation (`n2s renetlist`) reads D and refuses files where `S != render(D)`.
- For net labels and ports, the visible text **is** the name (I2: `html=0` name cells). A name attribute that disagrees
  with it is I2's `HiddenVisibleMismatch`.

**Other rules.**

- Rail-name heuristics (`is_ground/is_supply`) are drawing hints only and never change connectivity.
- The round-2 `exact_strict` stays reproducible as I1's `exact_topo` ("topology-exact, round-2 definition").
- The headline claim uses `verified[sch]`, because only that path has an independent netlister.

---

## 4. Full design

### 4.1 Data model

New package `src/n2s/spice/`; the IR extensions live in `netlist.py` (one data model shared with I1, I2 and I8).

```python
@dataclass
class Token:   text: str; line: int; col: int; end: int; role: str     # role from ROLES; never None after parsing
@dataclass
class Statement:
    id: str                    # "<file>:<first line>"
    file: str; lines: tuple[int, int]; raw: str; dialect: str
    cls: str                   # element|model|param|subckt|ends|include|lib|global|option|temp|func|if|alter|
                               # analysis|output|measure|ic|control|title|comment|blank|after_end|pragma|spectre_kw|unknown
    disposition: str           # device|blackbox|applied|kept_verbatim|external_ref|comment|title|rejected
    tokens: list[Token]; ref: str | None; reason: str | None
class Ledger:
    statements: list[Statement]; line_owner: dict[tuple[str, int], str]
    title_policy: str; dialect: str
    complete: bool             # no rejected; exact line coverage; exact character coverage; every token has a role
    def summary(self) -> dict; def rejected(self) -> list[Statement]
class UnsupportedNetlistError(ValueError)     # ONE error listing every rejected statement as "file:line: reason: raw"
class TitleAmbiguityError(UnsupportedNetlistError)
```

**Token roles:** `name`, `node`, `model`, `value`, `value_part` (DC/AC/function segments of V/I), `param`
(`k=v`, key and value kept), `area`, `ref` (control source, inductor), `keyword` (`params:`, `on/off`), `expr`
(B/VALUE expression; sense references extracted), `comment`, `continuation` (`+`, `\`), `directive`, `directive_arg`,
`title_text`, `control_text`, `after_end_text`, `pragma`.

**Device additions.**

| Field | Meaning |
|---|---|
| `path: tuple[str, ...]` | Hierarchical identity: `('xI0', 'MN0')` after flatten, `('I5',)` for an AnalogGenie instance. `name` is the display join with `/` (I2's separator). |
| `letter`, `spiceprefix` | Original element letter and prefix (e.g. `X` for a PDK X-called MOS), for exact re-emission |
| `params_raw` | Verbatim parameter text, authoritative for re-emission |
| `params` | Resolved values (I1 `Canon`); for flattened scopes the resolved literal plus provenance (I1 amendment 3) |
| `mult` | Effective multiplicity including hierarchy |
| `refs` | Typed: `{'ctrl': DevRef}` (F/H/W), `{'l': [DevRef...], 'k': value}` (K), `{'v_nodes': [NetRef...], 'i_branches': [DevRef...]}` (B, E/G VALUE) |
| `oriented: bool` | Derived (4.4): terminal order is part of the circuit |
| `src`, `blackbox`, `pin_names`, `kind_source` | Statement id, black-box flag, subckt port names, provenance of the kind (I1) |

**New kinds.** `coupling` (K; no pins, refs plus `k`); `generic` (B S W J Z T in the MVP: exact pins, letter, model,
parameters and expression with references; typed kinds in the full fix); `blackbox` (empty or external subckt); MOS
with 5-7 terminals and BJT with substrate (`s`) when the model is known.

**Circuit additions.** `models{name: ModelCard(type, level, params_raw)}`, `params`, `globals`, `options` (applied:
`parhier`), `sim_context` (`temp`, `tnom`), `directives` (kept verbatim in order, with parsed references), `subckts`
kept after flatten, `hierarchy` (I8), `title`, `ledger`, `dialect`, `name_map` (4.3), `legacy_names` (round-2
spelling of every device and net, for intent replay, 4.5).

### 4.2 Front end (`spice/lexer.py`, `spice/grammar.py`, `spice/params.py`, `spice/ledger.py`; replaces netlist.py:177-369)

**Lexer: physical lines first, then statements (must-fix 2).**

1. Each physical line is split into code and comment **before** joining. Comment rules:
   - full-line: `*` (SPICE), `//` (Spectre/ALIGN);
   - inline: `;`, and `$` or `//` when preceded by whitespace; applied outside quotes, braces and parentheses;
   - a `$` inside a token (`1k$x`) is dialect-dependent and is **rejected** in strict mode, naming the statement.
2. Continuations (`+` at the start, `\` at the end) join the **code parts** only. This fixes the P5 defect; the comment
   spans become `comment` tokens of the statement they sit in.
3. Blocks: `.control ... .endc` is one `control` statement (kept verbatim); everything after `.end` is one
   `after_end` statement (never parsed); `simulator lang=` switches the dialect per statement.
4. Invariants, enforced in code: every physical line has exactly one owner; within an element or directive statement
   every non-blank character is covered by exactly one token span. A violation is an internal error (a parser bug), not
   a user error.

**Title policy per source (must-fix 3).** The parameter is `title: bool | 'auto' | None`.

| Value | Behaviour |
|---|---|
| `None` (library default) | Fragment (include-file) semantics: no title line. Recorded as `title_policy='none'`. A first line that does not parse is rejected like any other line, naming `line 1`. |
| `True` | The first physical line is the title, even if it looks like an element; recorded as a `title` statement with its text. |
| `False` | Same as `None`, but explicit. |
| `'auto'` (CLI and `parse_deck(path)`) | First non-blank line is a comment: title (recorded). It cannot parse as an element or directive: title (recorded). **It parses as a valid element or directive: `TitleAmbiguityError` in strict mode**, naming line 1 and both readings; never consumed. |
| Spectre dialect | No title line. |

| Source | Policy | Evidence |
|---|---|---|
| AnalogGenie | `title=False`, `dialect='spectre_inst'` | all 2950 begin with an element line |
| ALIGN | `title=False`, `dialect='hspice'` | first lines: directive 30, comment 7, blank 2; `.subckt` would otherwise be swallowed under a naive rule |
| Circuits-LTSpice `TEXT !` directives | `title=False`, `dialect='ltspice'` (fragments) | |
| handmade (datasets.py:87-110) | `title=True` | all begin with `* ...` |
| xschem netlists (E3b re-netlists, I8 NSX exports) | `title=True` | begin with `** sch_path:` |
| PDK model or library files | `title=False` | |
| ngspice listings (E2 oracle) | `title=True` | |
| user CLI / `parse_deck` | `'auto'` | |
| VLM read-back (evals.py) | `title=False`, `strict=False` (explicit) | |

**R/C/L validity rule:** an R/C/L statement must have a value (positional, or `r=/c=/l=/value=`) or a model of that
name. Under this rule `Current mirror bias circuit` is not a valid element, so it is rejected (default) or consumed as
the title (`'auto'`). It is never a phantom capacitor.

**Tokenizer.** `{...}`, `'...'`, `"..."` and balanced `(...)` are single tokens. `k = v`, `k= v` and `k =v` become one
`k=v` (ALIGN writes `nfin= 12`). `params:` is a keyword.

**Supported subset and grammar (must-fix 10).** One entry per letter. Every token must receive a role; any token left
over or ambiguous rejects the statement (`file:line: unconsumed token 't5' (col 18) in M1`).

| Letter | MVP | Form and binding rule |
|---|---|---|
| R C L | typed | `n+ n- [value\|mname] [params]`; value or value parameter required |
| K | typed | `L1 L2 [L3...] k`; refs must resolve to inductors (checked after parse) |
| D | typed | `a k mname [area] [params]`; a trailing number is the area |
| Q | typed | `c b e [s] mname [area] [params]`: the model is the last token that is neither numeric nor `k=v`; the nodes are the tokens before it; 3 or 4 nodes |
| M | typed | `d g s b mname [params]`; 3 nodes only for a known VDMOS model (LTspice); 5-7 nodes only for a known model whose type allows them; otherwise rejected (ambiguous) |
| V I | typed | `n+ n- [[DC] v] [AC m [ph]] [FUNC(...)]`, every part role-tagged |
| E G | typed (linear); generic box (`VALUE=`, `TABLE`, `LAPLACE`) | `n+ n- nc+ nc- gain`; expression forms give sense references; `POLY(n)` rejected |
| F H | typed | `n+ n- vname gain`; `ctrl` must resolve to a V source; `POLY` rejected |
| X | typed / black box / PDK primitive | `nodes... subname [params:] [k=v...]`; with a known definition, `len(nodes) == len(ports)` (catches split expressions); X-called PDK primitives via I8's registry |
| B | generic box | `n+ n- V=expr\|I=expr`; `V(n)`, `V(n1,n2)`, `I(Vx)` extracted as references |
| S W | generic box | `n+ n- nc+ nc- mname [on\|off]` / `n+ n- vname mname` (W `ref`) |
| J Z | generic box | `d g s mname [area]` |
| T | generic box | `n1 n2 n3 n4 k=v...` |
| A N O U P Y, others | **rejected** (MVP) | variable arity (A, N) or no benchmark need; typed in the full fix |

A generic box is exact, not approximate: it keeps the letter, the pins in order, the model, every parameter and the
expression with its references, and re-emits the statement character-for-character. It is drawn as a labelled N-pin box.

**Directive classification.** Only a whitelist is applied or kept verbatim; everything else is rejected.

| Disposition | Directives (MVP) |
|---|---|
| applied | `.param`; `.global`; `.model` (every type, raw); `.subckt/.ends`; `.include/.inc/.lib file` resolved against `base_dir` and a search path (cycle guard); `.end`; `.title`; `.option parhier=`; `.temp`, `.option temp/tnom` (into `sim_context`); LTspice `.function` (opaque text, I1 amendment 5); Spectre `simulator lang=` |
| external_ref | `.include/.lib` of a PDK model library that is not on the search path, **only if** every device that needs it resolves through I8's PDK registry; recorded as a circuit directive |
| kept_verbatim (testbench, with parsed node and instance references) | analyses `.op .ac .dc .tran .noise .tf .sens .pz .disto .four .sp .step`; output `.print .plot .probe .save .meas/.measure`; `.ic .nodeset`; `.control ... .endc`; output- and accuracy-only option keys `ingold artist psf measout probe march accuracy post list node nomod` |
| rejected (strict) | unknown directives; unknown `.option` keys and `.option scale` (no benchmark uses it, P6); `.alter`; `.if/.else/.endif`; `.func` outside LTspice; `.data`; `.lib` section definitions; Spectre `subckt/ends/model/parameters/include/ahdl_include`; unresolved `.include` |
| after_end | all text after `.end` |

**Parameter evaluator (`spice/params.py`).** A safe evaluator over Python's `ast` with a node whitelist; numbers through
I1's `spice/numbers.py` (dialect scale tables; Spectre `M` = mega, I1 amendment 1); operators `+ - * / ^ **`,
comparisons and the ternary; functions `sqrt exp log ln log10 abs min max pow pwr int floor ceil sin cos tan atan if`.
Unresolvable values keep their raw text and are listed.

**Scope precedence.** For a name used inside a subckt, two lookup orders are evaluated:

| Order | Used when |
|---|---|
| global first (instance > global `.param` > subckt `.param` > subckt default) | `dialect='hspice'` without `.option parhier=local` (HSPICE default PARHIER=GLOBAL) |
| local first (instance > subckt `.param` > subckt default > global) | `dialect='hspice'` with `parhier=local`; `dialect='ngspice'` and `'spectre'` (to be confirmed by the E2 oracle before the freeze) |

If the two orders give different values and the dialect does not decide, the statement is **rejected** with the
parameter named. Computing both orders costs little and removes any guessing.

**Flatten.**

- Instance `m` multiplies `mult`; instance parameters are bound through the scope chain.
- Global nets are `{'0'}` plus `.global` plus dialect globals (`!`-suffixed in HSPICE/Spectre). Every other net is
  prefixed with the instance path. This fixes the local `vneg`/`vee`/`agnd` shorts.
- Empty or external subckts stay as `blackbox` devices with their port names. A missing definition is rejected
  (strict) or becomes a black box (`allow_blackbox=True`, recorded).
- Duplicate instance names within a scope are **rejected**; comparison is case-insensitive in case-insensitive
  dialects (`R1`/`r1`).
- Device and net identity is the path tuple (4.3); the hierarchy tree is kept for I6 and I8.
- `legacy_names` records the round-2 spelling (`'_'.join(path)`) for intent replay.

**PDK primitive registry hook (I8 owns the content).** `registry.lookup(model) -> (kind, pin_order)` turns X-called
PDK primitives (`XM1 ... sky130_fd_pr__nfet_01v8 ...`) into typed devices that keep `spiceprefix='X'`.

**Why not ngspice as the flattener.** The reviewer offered it. It is rejected as the front end and kept as the oracle
(E2): ngspice's expanded listing loses the statement and token mapping that the ledger needs, cannot read AnalogGenie's
Spectre instance syntax, implements one dialect's precedence, and would put an external binary on every parse.

**API.**

```python
parse_netlist(text, name='circuit', flatten=False, strict=True, title=None, dialect='auto',
              base_dir=None, search_path=(), allow_blackbox=False, restore_names=True) -> Circuit
parse_deck(path, **kw) -> Circuit                       # title='auto', base_dir=path.parent
```

Every call site states its mode (should-fix 10):

| Call site | Mode |
|---|---|
| `netlist.load_analoggenie_jsonl` (381) | strict, `title=False`, `dialect='spectre_inst'` |
| `datasets.load_spice_top` (53), `align()` | strict, `title=False`, `dialect='hspice'`, manifests |
| `datasets.handmade` (110) | strict, `title=True` |
| `eda.ltspice.read_asc` (TEXT directives) | strict, `title=False`, `dialect='ltspice'` |
| `evals.visual_roundtrip` (32) | **lenient**, `title=False`; reports `vrt_unparsed` and `vrt_parse_error` instead of turning an exception into an empty circuit (33-34) |
| `reverify` (directives box, re-netlisted xschem decks) | strict |
| tests of other issues | library default (`title=None`, strict), which keeps element-first fragments working |

Datasets write `data/manifests/<source>.json`: one row per input with sha256, dialect, title policy, ledger summary,
inclusion, and exclusion reasons with file:line.

### 4.3 Identity and naming (must-fix 4 and 5)

**Instance identity.**

- The IR identity of a device is its `path`. Comparison is case-folded in case-insensitive dialects; display keeps the
  source spelling.
- Every writer derives the format's spelling through one function, `emit_name(dev, fmt)`, and records it in a
  `NameMap(inst: {path: emitted}, net: {name: emitted})`.
- `emit_name` is the identity when the name is legal in the format and starts with the right letter. Otherwise:
  - flattened paths become `<letter>.<path joined by '.'>`. This is ngspice's own spelling of flattened instances
    (`m.xi0.mn0`), so a flat deck and its hierarchical source give the **same** ngspice names in simcheck;
  - AnalogGenie Spectre instances get the letter prefix (`I5` → `XI5`);
  - collisions are rejected at write time.
- Each format stores the map: SPICE as `*n2s:map inst XI5 I5` pragma comments (other tools ignore comments; our parser
  applies them when `restore_names=True` and records them as `pragma` statements); draw.io as `n2s_name` (IR name) plus
  `n2s_emit` on each cell; xschem as the instance `name` plus a sidecar `<cell>.n2s.json` in the bundle.
- `parse(write_spice(c))` restores the IR names exactly. Without a map (third-party files) the reader falls back to
  stripping a letter prefix that it can prove was added, and marks the match as heuristic.

**Net identity.**

- Nets are identified by the IR name (path-joined for flattened local nets). `emit_name` maps names that are illegal in
  a format (`/`, bus brackets, `!` where not allowed) and records the map.
- **draw.io:** every wire is an `<object n2s_role="wire" n2s_net="...">` edge. The reader uses `n2s_net` **for naming
  only, never for connectivity**: connectivity comes from geometry, labels, ports and rails (I2).
  - A drawn net takes its name from, in order: a visible label/port/rail on it (I2); else the `n2s_net` of its segments.
  - Segments without `n2s_net` (drawn by the user) inherit the name of their component.
  - Two different `n2s_net` values in one drawn net give `NetNameConflict`, an error: the edit merged two source nets.
  - One `n2s_net` value on two disconnected drawn nets gives `NetNameSplit`, an error (unless they are joined by
    same-named labels).
  - A visible label that disagrees with `n2s_net` is I2's `HiddenVisibleMismatch`.
  - Names keep their source case (extract.py:74 and 79 no longer lower-case; union keys are case-folded per dialect).
- **Referenced nets must be visible.** A net named by a B or E/G VALUE expression, `.ic/.nodeset`, `.meas/.print/.save`,
  `.global` or a port must carry a visible label (display policy), so a reader can follow `v(x)`. `refs_resolved`
  checks that the name exists in the re-netlisted circuit.
- **Contract:** for an unedited ANCHOR file, re-netlisting reproduces **every** source net name (test
  `test_I7_renetlisted_drawing_reproduces_every_source_net_name`). For an edited file, a net whose name cannot be
  recovered is reported as `NetRenamed(old -> _uN)` (info) unless it is referenced, in which case `refs_resolved`
  fails.

**Round-2 compatibility.** I2 moves the flatten separator from `_` to `/`. `Circuit.legacy_names` maps every device and
net to its round-2 spelling, so saved `label_nets` in `runs/*/artifacts/*.intent.json` replay onto the new names (I1
§4.9 intent replay).

### 4.4 Orientation of passives (must-fix 6)

`oriented(d)` is True for every device whose kind is not R/C/L. An R, C or L device is oriented when:

- it is an inductor named by a K statement (dot convention: the dot is on the first node);
- it carries an initial condition (`ic=`) or another sign-dependent parameter (table in `semantics.py`, I1);
- its branch current is referenced: `I(L1)` in a B or VALUE expression, `.meas/.print/.save i(R1)`, or a W control.

Consequences:

- **Equivalence (I1 amendment).** In `verify`, an oriented passive's p/n boolean σ is fixed to the identity; only
  non-oriented R/C/L keep the free σ (I1 §4.5). The round-2 `exact_topo` keeps its old semantics.
- **Drawing.** A K-coupled inductor shows a dot at its p terminal (part of the symbol style, so it flips with the
  symbol), the tag `K1` next to it, and the line `K1 L1 L2 0.99` in the directives box. A capacitor or inductor with
  `ic=` shows `+` at p. Flipping a winding in the editor moves both the pin roles and the dot, so the re-netlisted
  circuit differs and verification fails, as it should.
- **xschem.** A generated `n2s_ind_dot.sym` (stock `ind.sym` geometry plus a dot at pin 1); K goes into a `code_shown`
  block. xschem's netlister writes pins in symbol order, so orientation survives independently of our code.

Tests: `test_I7_reversed_transformer_winding_is_not_equivalent`, `test_I7_capacitor_with_initial_condition_is_oriented`,
`test_I7_GUARD_uncoupled_passives_stay_orientation_free`.

### 4.5 Emission

**`eda/spice_out.write_spice(c, dialect=c.dialect, hierarchical=True)`** emits, in order:

1. title, `*n2s:` pragmas (name map, source sha256), `.global`, `.option` (applied), `.temp`, `.param` (raw), `.model`
   (raw);
2. `.subckt` definitions (black boxes; kept hierarchy when `hierarchical`);
3. devices with original letter/prefix, nodes, model, raw parameters, area, references, K, B expressions;
4. kept-verbatim testbench lines in their original order;
5. `.end`.

Its property is `parse(write_spice(c)) ≅ c`, attribute-exact **and with identical names**. A randomized round trip over
the grammar table tests it. `Circuit.to_spice()` becomes an alias of `write_spice`, as I1's tests require.

**Frozen prompt view.** `netlist.topology_view(c)` is the round-2 `to_spice` body, byte-identical; the golden string is
in `test_I7_prompt_view_is_frozen_byte_identical`. It reads `params_raw['value']` (the round-2 token text) and
`legacy_names`, and it omits kinds round 2 did not have (K, generic boxes). It is used at all four prompt sites
(should-fix 1): `agent.py:88`, `agent.py:247`, `baselines/llm_direct.py:56`, `baselines/eeschematic.py:987`.

- Circuits whose round-2 IR is unchanged keep byte-identical prompts, so cached LLM responses stay valid.
- Circuits whose IR changes (LTspice values come back; 4 ALIGN VCOs are admitted) get different prompts. For
  `agent_labels` this does not matter: its only LLM output is `label_nets`, which I1 §4.9 replays from the saved
  `intent.json` by net name. New LLM calls are needed only for the 4 VCOs (decision 4).
- Export scripts (`export_outputs*.py`, `make_gallery.py`) ship the original input plus `write_spice(c)`, never the
  prompt view.

**draw.io object model.** Every electrical cell is an `<object>` wrapper with one attribute per field, so draw.io's
Edit Data dialog shows one row per field:

```xml
<object id="dev_M1" n2s_role="device" n2s_name="M1" n2s_emit="M1" n2s_kind="nmos" n2s_letter="M" n2s_model="nch"
        n2s_p_w="1u" n2s_p_l="0.18u" n2s_p_m="2" n2s_bulk="0" n2s_src="div:6" placeholders="1" label="...">
  <mxCell style="...;n2s=device;" vertex="1" parent="1"><mxGeometry .../></mxCell></object>
<object id="w3" n2s_role="wire" n2s_net="tail"><mxCell edge="1" source="dev_M1" target="dot2" style="..."/></object>
```

| Attribute | Meaning |
|---|---|
| `n2s_p_<key>` | one per parameter, raw text; for a flattened scope the resolved literal plus `n2s_x_<key>` provenance (I1 amendment 3) |
| `n2s_value`, `n2s_area`, `n2s_model` | positional value, area, model |
| `n2s_ref_ctrl`, `n2s_ref_1..k`, `n2s_expr` | F/H/W control; K inductors; B and VALUE expressions |
| `n2s_bulk` | always written; an implied bulk is never left implicit (should-fix 3) |
| `n2s_net` on wires | naming only (4.3) |

Other cells:

- **Ports:** `n2s_role="port" n2s_net n2s_port n2s_dir n2s_port_index` (I2).
- **Net labels:** `n2s_role="netlabel" n2s_net`; `html=0` name cells (I2).
- **Rails:** `n2s_role="gnd"|"vdd" n2s_net`, so several supply domains keep their names (P2 shows `vss` returning as `0`).
- **Legend cell** (I1): `n2s_role="legend"`, one line per (kind, model) group.
- **Directives box:** `n2s_role="directives"`, valid SPICE in the circuit's dialect (`.param/.model/.option/.temp/
  .global/.function`, K lines, testbench), re-parsed by the front end on reverify.
- **Provenance:** stored as data on the diagram root cell (`n2s_version`, `n2s_source_sha256`, `n2s_dialect`,
  `n2s_ledger_summary`, `n2s_name_map`), with no visible text (I1 amendment 4).

Device text comes from I1's `display.shown_keys` ("distinguish + legend"). Device text boxes are routing obstacles in
deliverable mode; the legend and directives box sit below the drawing, outside the routing grid (I1 §4.7).

### 4.6 Reading draw.io files (`drawio.py:read_drawio`, `extract.py`)

- **Decoding.** `<object>`/`<UserObject>` wrappers as well as bare `mxCell` (attributes from the wrapper; style and
  geometry from the inner cell); compressed `<diagram>` text (base64, raw inflate, URL-decode); page 1, with
  `ExtraPageWithElectricalCells` if other pages hold electrical cells; I1's `cell_index/label_of/set_label`.
- **Marking modes.**
  - `mode='n2s'` (automatic when the root-cell provenance is present): **only cells marked with `n2s_role` or
    `n2s=netlabel|port|gnd|vdd` carry names.** Free text is listed in `meta['free_text']` (id, text, distance to the
    nearest wire) and never joins nets; a note near a wire gives the warning `FreeTextNearWire` (drawio.py:198 fixed).
  - `mode='foreign'` keeps the round-2 heuristics for LLM-written files (LLM-direct baseline). It is reported
    separately; its leniency favours the baseline.
- **Inventory.** Every unmapped vertex goes to `meta['unrecognized_cells']` (id, shape, label).
  `shape=mxgraph.electrical.*` and n2s-marked cells give `UnrecognizedElectricalCell` (an error in reverify).
- **`extract`:**
  - copies the attributes into the `Device` (I1 §4.9) and keeps the visible text separately for the S-vs-D check;
  - names nets as in 4.3 and keeps case;
  - cross-checks `n2s_kind` against the symbol kind (`KindSymbolMismatch`);
  - lists skipped devices by id instead of `continue` (163-165, 179-182);
  - records label conflicts as (names, cell ids) (138-141); reverify makes them errors;
  - takes the bulk from the bulk pin or `n2s_bulk`. A MOS with neither gives `ImpliedBulkUnresolved` in `n2s` mode and
    is **never filled in** (176-178 apply only in `foreign` mode, and are reported).
- `schematic.Inst.attrs` is new; `realize` copies the device attributes into it (realize.py:103-104).

### 4.7 Native target with an independent netlister: xschem (`eda/xschem.py`) - MVP (must-fix 8)

Why xschem, and only xschem, in the MVP:

- It is a schematic-capture tool used in open IC flows, with its own batch netlister, so the native file is checked by
  code we did not write.
- I8 needs the same binary for the NSX source set (I8 decision 1), so one install serves both.
- It is installable on the server: one 11.8 MB package, with all dependencies already in the local conda cache.
- The alternatives are weaker within the deadline. LTspice is not installed on the hub, and Weave's `verify.js` checks
  only pin partitions. KiCad is not on conda-forge and has no netlister on the server.

| Component | Design |
|---|---|
| Writer | `write_sch(sch, c) -> str` and `write_bundle(sch, c, dir)` give `<cell>.sch`, generated `.sym` files when needed, `<cell>.n2s.json` (name map, source sha256) and an `xschemrc` with `XSCHEM_LIBRARY_PATH` = stock `devices/` + bundle |
| Symbols | Stock `res capa ind diode vsource isource vcvs vccs cccs ccvs nmos4 pmos4 npn pnp lab_pin ipin opin iopin gnd vdd code_shown`. Generated: `n2s_ind_dot.sym` (4.4); `<cell>.sym` for black boxes and generic boxes (type subcircuit or primitive; `format` reproduces the statement with `@pinlist`) |
| Geometry | Our pin offsets relative to the symbol centre match xschem's stock devices: MOS `g(-20,0) d(20,-30) s(20,30) b(20,0)`, BJT `b(-20,0) c(20,-30) e(20,30)`, two-terminals and sources `(0,-30)/(0,30)` (symbols.py:61-149). Rotation and flip per instance are **solved** by matching the 8 transformed stock pin offsets to our absolute pins. A conformance test runs per symbol after install; a kind whose stock geometry or `format` does not match gets a generated symbol with our geometry. |
| Attributes | `name` (= `emit_name`, with `spiceprefix=X` for PDK X-MOS), `value`, `model`, `w`, `l`, `m`, ... Stock symbols are used when their `format` covers the device's parameter set (checked by parsing the `.sym`); otherwise a generated `n2s_<kind>.sym` with the same geometry and `format="@spiceprefix@name @pinlist @model @n2s_params"` |
| Directives | `code_shown.sym` (visible, netlisted verbatim) for `.param/.model/.option/.temp`, K and the testbench |
| Ports | `ipin/opin/iopin` by I2 direction; the netlist is generated as `.subckt <cell> <ports>` so port binding can be checked by name |
| Re-netlist | `renetlist(bundle, exe) -> Circuit` runs `xschem -n -s -q -x --rcfile <bundle>/xschemrc -o <tmp> <cell>.sch` (flags confirmed against `xschem --help` after install) and parses the result with `dialect='ngspice', title=True`, applying the sidecar name map. The raw netlist is kept for E2 and simulation. |
| Environment (decision 1) | `conda create -p /media/lenovo/data2/netlist2schematic/envs/eda --offline`-style install using the cached `tk`, `cairo`, `xorg-libx11` plus the downloaded `xschem-3.4.4_558` from `conda.anaconda.org/litex-hub`; or I8's Docker/IIC-OSIC-TOOLS image if the user chooses that for I8 |

**Extractor differential test.** The same `Schematic` is written as `.drawio` and `.sch`. Our geometric extractor on
the `.drawio` and xschem's netlister on the `.sch` must agree, which validates `extract.py` against an independent
netlister on identical geometry.

### 4.8 The LTspice reference without circularity (must-fix 7)

The benchmark reference for Circuits-LTSpice must not come only from the reader that is being evaluated.

| Layer | Reference | Independent check | Status |
|---|---|---|---|
| Connectivity (pin partition by instance and pin index, flag names) | `eda/ltspice.read_asc` (our reader) | Weave's `verify.js`, whose `.asc` parser, symbol table and wire union are independent code | **53/54 MATCH today, 1 not comparable** (P1). Enforced as the GUARD test `test_I7_GUARD_ltspice_reference_connectivity_agrees_with_weave_reader`, which the `read_asc` rewrite must keep passing. |
| Attribute text (`SYMATTR Value/Value2/SpiceLine/SpiceModel`) | `read_asc` | a 10-line SYMATTR scanner inside the test, sharing no code with `read_asc` | `test_I7_ltspice_values_match_an_independent_symattr_scan` (449/449 missing today) |
| Directives (`TEXT !`: K, `.param`, `.model`, `.function`, testbench) | the SPICE front end in `dialect='ltspice'` | E2: ngspice (`ngbehavior=lt`) listing of the same directives; the K census against the raw files (9 K lines in 5 files) | MVP |
| Whole deck | - | **LTspice's own netlister** (`LTspice -netlist file.asc`) on the hub over all 54 (or 65) included files, compared by I1's `verify` | Only if the user installs LTspice on the hub (decision 3). Then it becomes the reference, and our reader is checked against it. |

`read_asc` also keeps a ledger at the `.asc` line level, rejects unsupported symbols **by name** (instead of
`meta['unsupported']`, weave.py:112), and reads `IOPIN` port directions.

### 4.9 Re-verification after edits (`reverify.py`)

```python
reverify(file_or_text, source: Circuit | str | None = None, fmt='auto', sim=False) -> Report
Report(verified: bool, issues: list[Issue], diff: CircuitDiff | None, renetlist: Circuit, lint: dict)
Issue(code, severity, ref, cell, detail)            # severity: error | warning | info
```

1. **Read** (decode, wrappers, pages; `n2s` mode when the provenance is present).
2. **Lint** (errors): `UnrecognizedElectricalCell`, `UnattachedPin`, `DanglingWireEnd`, `LabelConflict`,
   `NetNameConflict`, `NetNameSplit`, `DuplicateInstance` (copy/paste duplicates `n2s_name`), `KindSymbolMismatch`,
   `ImpliedBulkUnresolved`, `ParamUnparseable` (an invalid Edit-Data value is a rejection, not a crash),
   `ExtraPageWithElectricalCells`. Warning: `FreeTextNearWire`.
3. **Visible consistency** (3, authority rule): `shown = resolve_placeholders(label, attrs)` (HTML stripped, entities
   decoded) against `render_text(...)`; difference → `VisibleTextMismatch(dev, shown, expected)`; policy violation →
   `NotVisible(dev.key)` (I1 `check_visible`).
4. **Re-netlist** with attributes and names (4.3); the directives box is parsed with its own ledger.
5. **References**: `RefUnresolved(F1.ctrl='Vsense')`, `RefWrongKind`, unresolved B/VALUE `V()`/`I()`, unresolved
   testbench `v(x)`/`i(Vx)`; names compared per dialect.
6. **Verdict** only from I1's `verify(source, ren, level='attr')` with I2's binding.
   - Diagnostics are a typed diff: DeviceAdded/Removed/KindChanged/ModelChanged/ParamChanged/RefChanged, and
     PinMoved/NetsMerged/NetSplit/PortRebound/NetRenamed.
   - **Correspondence by identity** (should-fix 7): devices are matched by `n2s_name`, and nets through (device, pin
     role) incidences, which is exact while identities survive. VF2 cannot map a semantically edited graph and is not
     used for this. Inexact matching is used only for files without identities (third-party drawings), and its
     localisation is labelled heuristic.
   - Diagnostics never decide the verdict.
7. `verified` = no error issue and the I1/I2 verdict. `sim=True` adds ngspice on the xschem path.

Command-line interface:

- `n2s reverify edited.drawio --against src.sp [--json r.json]` → exit 0 (verified), 1 (not verified), 2 (unreadable).
- `n2s renetlist edited.drawio -o new.sp [--against src.sp]` → `write_spice` of the re-netlisted circuit plus the typed
  diff (back-annotation). It refuses files with `VisibleTextMismatch` or name conflicts.
- `n2s relabel edited.drawio`, `n2s adopt-visible edited.drawio <cell>` (authority rule).
- The same `reverify` runs on `.sch`, with xschem as the re-netlister.

**Hierarchy.** A flat drawing of a hierarchical source re-netlists to a flat deck whose instance paths and the name map
identify the source instances. Back-annotation into the hierarchical source text needs I6's representation; the MVP
diffs against the flattened source and says so.

### 4.10 Simulation (`simcheck.py`)

ngspice 41 runs from the conda cache without an install; I1 builds the dump harness (`scripts/i1_oracle.py`, I1 B1),
and I7 reuses it.

- **E2, front-end conformance:** ngspice's `listing e` and device dump are the oracle for our flattening and parameter
  resolution (`ngbehavior=hs` for HSPICE decks, `lt` for LTspice).
- **E3b, simulation agreement:** source deck vs **xschem-netlisted** deck, with identical model cards (generic
  surrogates where PDK models are absent) and the same testbench. Comparisons by name (identity map 4.3): `.op` node
  voltages and device currents, `.ac` at 20 log points, a short `.tran`; relative tolerance 1e-6, absolute 1e-9.
- Simulating our own `write_spice` decks is only a regression test and is never reported as evidence.
- **PDK-level simulation** (should-fix 11): sky130 and IHP models are open. If I8 installs them (volare/ciel, I8
  decision 1), E3b also runs PDK-level simulation on the NSX subset. Any claim is limited to that subset.

### 4.11 Incremental update (`eco.py`)

**MVP stretch: parameter-only ECO.** `update(prev_text, new_c)` re-netlists the previous file, diffs it by identity,
and, when only attributes changed, patches the `<object>` attributes and regenerates the label text. Geometry is
untouched and `reverify` runs automatically (test `test_I7_parameter_only_update_keeps_geometry_and_reverifies`).
Anything else returns `NeedsRegeneration` with the reason.

**Full fix.**

1. Diff by identity: unchanged, parameter-changed, rewired, added, removed.
2. Unchanged devices stay at their file positions through a new `fixed=` argument in `place.py` (fixed CP-SAT variables,
   or frozen obstacles when the device is off-grid).
3. Added devices are placed by a windowed CP-SAT over free slots near their connected pins; the window grows if
   infeasible.
4. Wires of nets whose pin set is unchanged are kept; only touched nets are ripped up and rerouted.
5. `reverify` runs automatically.

**Baselines for E5** (should-fix 6):

- from-scratch regeneration. Measured in round 1 on AG-test, binned by **n_dev 1-10 and 11-25** (not the paper's size
  tiers): median fraction of devices kept 0.95 and 0.385; all devices kept in 5/10 and 0/10 circuits; wire Jaccard 0.53
  and 0.26.
- **warm-started regeneration**: CP-SAT `AddHint` at the previous positions plus a displacement penalty (about half a day
  to build). This is the baseline a reviewer will ask for.

### 4.12 Further targets (full fix)

- **LTspice `.asc` writer** (`eda/ltspice.write_asc`): our own pin table (Weave's `symbols.json` has no licence).
  Oracles: Weave `verify` (connectivity) and LTspice `-netlist` if installed.
- **KiCad** (`eda/kicad.py`, `kiutils`, Sim.Device/Sim.Params/Sim.Pins fields): no independent netlister on the server.
- **Typed symbols** for B, S/W, J/Z, T and a transformer drawing; dashed coupling connectors (I1 deferred them too).
- **Full Spectre** (`subckt/ends/model/parameters/include`), `.if/.func`, XSPICE vector ports, POLY.

### 4.13 Pipeline, datasets, evaluation

- **`pipeline.evaluate`** adds `input_complete`, `ledger_*`, `identity_kept_drawio`, `renetlist_exact_drawio`,
  `visible_consistent`, `refs_resolved`, `lint_clean`, `ports_bound` (I2), `verified_drawio`, and, when the native target
  is emitted, `identity_kept_sch`, `renetlist_exact_sch`, `verified_sch`, `verified`. It uses I1's schema 3.
- **Loaders** never `continue` silently; every exclusion goes to the manifest with its reason.
- **`evals.visual_roundtrip`** parses in lenient mode with an explicit policy and reports `vrt_unparsed` and the
  rejected statements; no phantom devices.
- **4 ALIGN VCOs** (should-fix 8, pre-registered): they enter E1 and E2 (parsing) and are drawn by every method under a
  600 s per-circuit cap. Expected outcome: ANCHOR likely times out at 144-158 devices (round-2 median 131 s at 26-45
  devices). Timeouts count as not verified, are reported as such, and are kept out of the layout headline means. If
  I6's hierarchy lands, they are reported separately.

### 4.14 File-by-file changes

| File | Change | Phase |
|---|---|---|
| `src/n2s/spice/{__init__,lexer,grammar,params,ledger}.py` (new) | lexer with physical-line comments, title policy, tokenizer, grammar table, token roles, directive classes, evaluator, precedence, errors | pre-freeze |
| `src/n2s/netlist.py` | Device/Circuit fields, new kinds, `path`, `oriented`, `name_map`, `legacy_names`; `parse_netlist/parse_deck` delegate to `spice/`; flatten (parameters, m, globals, black boxes, case-insensitive duplicates); `to_spice` = `write_spice`; `topology_view` (frozen); `_uniquify_names` and `_prefixed` removed | pre-freeze |
| `src/n2s/eda/{__init__,spice_out,names}.py` (new) | `write_spice`, `emit_name`, `NameMap`, pragmas | pre-freeze |
| `src/n2s/eda/ltspice.py` (new) | `read_asc` (values, K, TEXT directives, IOPIN, ledger) | pre-freeze |
| `src/n2s/eda/xschem.py` (new) | writer, bundle, generated symbols, `renetlist`, conformance helpers | io-freeze (decision 2) |
| `src/n2s/drawio.py` | `<object>` writer (attributes, wires with `n2s_net`, legend and directives cells, root provenance, K dots); reader (decoding, wrappers, pages, marking modes, inventory) | pre-freeze |
| `src/n2s/extract.py` | attribute carry-through, case-preserving names, `n2s_net` naming with conflict detection, named skip lists, label-conflict list, no invented bulk in `n2s` mode | pre-freeze |
| `src/n2s/schematic.py`, `src/n2s/realize.py`, `src/n2s/symbols.py` | `Inst.attrs`; attribute copy; device text from I1's display; text boxes as obstacles; K dot and `+` marks; generic N-pin box | pre-freeze |
| `src/n2s/reverify.py`, `src/n2s/simcheck.py`, `src/n2s/cli.py` (new) | 4.9, 4.10; CLI `reverify/renetlist/relabel/adopt-visible` | io-freeze |
| `src/n2s/eco.py` (new) | parameter-only update (stretch); full ECO later | io-freeze / full |
| `src/n2s/place.py`, `src/n2s/route.py` | `fixed=`, frozen obstacles, warm-start hints | full |
| `src/n2s/pipeline.py` | evaluation fields (4.13) | pre-freeze |
| `src/n2s/datasets.py` | explicit title/dialect policies, strict parsing, manifests, `read_asc` | pre-freeze |
| `src/n2s/agent.py` (88, 247), `baselines/llm_direct.py` (56), `baselines/eeschematic.py` (987) | `topology_view` | pre-freeze |
| `src/n2s/baselines/weave.py` | real values; no ground merging when there are several ground nets; `.asc` reading through `eda/ltspice` | pre-freeze |
| `src/n2s/evals.py` | explicit lenient parse, `vrt_unparsed`, `vrt_parse_error` | pre-freeze |
| `scripts/audit_inputs.py`, `scripts/fidelity_bench.py`, `scripts/e4_mutation/` (asar reader, CDP driver, editor-model oracle), `scripts/mutation_reverify.py`, `scripts/eco_bench.py` (full), `data/manifests/` | experiment harnesses | post-freeze |
| `scripts/export_outputs*.py`, `scripts/make_gallery.py` | input plus `write_spice` | pre-freeze |
| `README.md`, `paper/sections/{method,setup,experiments}.tex` | corrections (section 8) | paper |
| `tests/round3/test_I7_*.py` | done in this stage | - |

### 4.15 Interfaces

```python
n2s.netlist.parse_netlist(text, name, flatten=False, strict=True, title=None, dialect='auto', base_dir=None,
                          search_path=(), allow_blackbox=False, restore_names=True) -> Circuit
n2s.netlist.parse_deck(path, **kw);  n2s.netlist.topology_view(c) -> str;  Circuit.to_spice() == write_spice(c)
n2s.netlist.oriented(dev) -> bool
n2s.spice.ledger.{Ledger, Statement, Token, UnsupportedNetlistError, TitleAmbiguityError}
n2s.eda.names.{NameMap, emit_name(dev_or_net, fmt) -> str}
n2s.eda.spice_out.write_spice(c, dialect=None, hierarchical=True) -> str
n2s.eda.ltspice.read_asc(text, name) -> (Circuit, Schematic)
n2s.eda.xschem.write_sch(sch, c) -> str;  write_bundle(sch, c, dir);  renetlist(sch_text_or_dir, exe) -> Circuit
n2s.drawio.read_drawio(text, name='read', mode='auto')          # 'n2s' | 'foreign'
n2s.reverify.reverify(file_or_text, source=None, fmt='auto', sim=False) -> Report
n2s.simcheck.{conformance(deck), sim_agree(src_deck, other_deck, models)}
n2s.eco.update(prev_text, new_c) -> (text, report)              # parameter-only in the MVP stretch
```

---

## 5. Minimum viable version for the deadline (must-fix 1 and 10)

### 5.1 Scope

**In the MVP:**

1. Strict front end with the line, character and token ledger; the title policy per source; physical-line comments;
   `.control/.end`; case-insensitive duplicate rejection; one error that lists every rejected statement.
2. The supported subset of 4.2: typed R C L K D Q M V I E G F H X; exact generic boxes for B S W J Z T and E/G
   `VALUE`; everything else rejected with file:line.
3. What the benchmarks and I8's NSX exports need, and no more: backslash continuation; `.param`, subckt defaults and
   instance binding with two-order precedence and collision rejection; `.global`; the local-rail fix; black boxes;
   instance `m`; `.include/.lib` resolution and PDK external references; `.temp`/`parhier`; the option whitelist.
4. Identity and names (4.3), oriented passives (4.4, with I1's `verify`).
5. `write_spice` with name map; `topology_view` at four sites.
6. draw.io object model, the authority rule, reader decoding, `extract` carry-through; LTspice `read_asc`; manifests;
   Weave adapter fix.
7. **One native target: xschem**, with its own netlister in the loop (needs decision 1).
8. `reverify` and the CLI.
9. Evidence: E1, E2-lite, E3 (a, b, c(i)), E4a, E6, E7.

**Not in the MVP, stated as limitations:** Spectre beyond instance syntax (rejected), POLY, `.if/.func` outside
LTspice, `.alter`, `.option scale`, letters A N O U P Y (rejected); typed drawing of B/S/W/J/Z/T and the transformer;
LTspice and KiCad output; full ECO (parameter-only ECO is a stretch item); hierarchical back-annotation; the 52 LTspice
files that need op-amp macro-model black boxes; image read-back of values (E3c(ii)) unless I4 runs it.

### 5.2 Schedule (person-days; two parallel streams after the IR lands)

| Window | Item | Days | Stream |
|---|---|---|---|
| **10-15 → 10-19** | F1 IR fields, lexer, line/character/token ledger, title policy, comments, `.control/.end`, duplicates, errors. **IR fields merged by 10-19** so I1 and I2 can build on them before I2's 10-23 API freeze. | 2.0 | A |
| 10-19 → 10-23 | F2 grammar table for the subset, tokenizer, Q/M arity rules, generic boxes, rejections | 1.5 | A |
| 10-21 → 10-26 | F3 directives, evaluator, precedence, includes, flatten (globals, local rails, m, black boxes, paths, `legacy_names`) | 2.0 | A |
| 10-19 → 10-21 | O1 `write_spice`, `NameMap`, pragmas, `topology_view` at four sites, export scripts | 1.0 | B |
| 10-21 → 10-26 | O2 draw.io object writer and reader, `n2s_net` naming, case-preserving names, `extract` carry-through, K dots (device text from I1's display) | 2.0 | B |
| 10-26 → 10-27 | F4 loaders and manifests, `read_asc` (values, K, directives, IOPIN), evals lenient mode, Weave adapter | 1.0 | A |
| **10-27 / 10-28** | renderer freeze (I4) / `v3-method-freeze` (I8) | | |
| 10-16 → 11-02 | O3 xschem env (with I8's tooling slot 10-14 → 10-17), writer, bundle, `renetlist`, symbol conformance tests | 2.5 | B |
| 10-28 → 11-02 | V1 `reverify`, lint, CLI | 1.5 | A |
| **11-02** | `v3-io-freeze` for serializers and the verifier (decision 2), before any NSX evaluation | | |
| 11-02 → 11-06 | V2 E2-lite and simulation agreement on I1's ngspice harness | 0.5 | A |
| 11-02 → 11-06 | V3 E1/E3 scripts and runs, E3c(i) SVG check, E6 Weave re-run | 1.0 | B |
| 11-02 → 11-07 | V4 E4a harness (draw.io web app from draw.io desktop's `app.asar`, read by a small Python asar reader, driven by headless Chrome over CDP; I1's re-save runner) and run, with an adjudication sample | 1.5 | A |
| stretch | parameter-only ECO | 0.5 | B |

**Totals:** pre-freeze 9.5, io-freeze 4.0, evidence 3.0 → **16.5 person-days** (17.0 with the stretch item). The
critical path to the method freeze is F1 → F2/F3 → F4, about 6.5 working days, which fits the 10 working days to 10-28
only with two parallel streams. Re-runs (E7) are compute and overlap 11-02 → 11-08.

**Floor option (about 10 person-days, decision 7):** F1-F4, O1, O2 and V1 only; no native target, no E4a harness. The
positioning must then be scaled back to "editable, visibly faithful drawing with explicit input accounting". The paper
must not claim "continued in EDA flows" or independent re-netlisting.

### 5.3 Tests the MVP makes pass (`test_I7_tiers.py`)

| Tier | Count | Tests | Made to pass by |
|---|---|---|---|
| GUARD | 4 | meg/milli suffixes; uncoupled passives orientation-free; LTspice reference vs Weave's reader; tier meta-test | must keep passing |
| MVP | 51 in `test_I7_input_completeness.py` | counterexample, end to end, element letters (11), control/tail, title (5), ledger, mis-binding (7), precedence (3), collision, scale (by rejection), `.temp`, `.option foo`/`.alter`, backslash, VCOs (4), Spectre subckt and model (**by rejection**, MVP), include, parameters, `.global`, local rail, black box, braces, BJT substrate, LTspice K and values | F1-F4 |
| MVP | 13 in `test_I7_output_fidelity.py` | writer round trip, draw.io re-netlist, visible values (device text or I1 legend), stale text, typed value, Edit-Data value, added part, dangling reference, label conflict, free text, compressed, Weave grounds, prompt view | O1, O2, V1, F4 |
| MVP | 10 in `test_I7_identity_and_names.py` | continuation comments (2), duplicates (2), instance identity (2), net names, reversed winding, capacitor `ic=`, independent SYMATTR scan | F1, F3, O1, O2, F4; I1 `verify` for orientation |
| MVP-native | 2 | xschem attributes; xschem netlister attribute-exact (skips without the binary) | O3 |
| MVP-stretch | 1 | parameter-only ECO | stretch |
| FULL | 2 | LTspice `.asc` output; incremental ECO with added device (both skipped) | full fix |

Changes made to the earlier tests in this stage, so that they match this scope: the two Spectre tests now also accept an
explicit rejection that names the statement and line 2; the visible-text test accepts W/L/m in I1's legend cell and
`180n` for `0.18u`; the LTspice output test's skip reason now says "full fix".

---

## 6. Baseline fairness under the new rules

1. **Serialization is separated from layout.** Every method's geometry goes through the same attribute writer, matched
   by instance name: ANCHOR, Rules, Rules-BoN, Weave (`.asc` → Schematic), ELK, EEschematic, LLM-direct and annotate.
   Serialization fidelity (`identity_kept`, `renetlist_exact[sch]`, `visible_consistent`) is reported apart from layout
   quality. Differences between methods can then only come from identity failures or wrong connectivity; no method is
   credited or penalised for the serializer.
2. **Weave input** (weave.py:138-178).
   - Real values instead of the dummies (158-169).
   - Rename to `0` only when exactly one ground-named net exists (144-147); otherwise keep the names, so Weave draws
     flags or labels.
   - Undo any adapter renaming before comparison (should-fix 2). The 2 ALIGN failures caused by the merge
     (`al_switched_capacitor_filter`, `al_telescopic_ota_guard_ring`) are re-run, and experiments.tex:65-66 is corrected.
   - The `VSUPPLY_*` helper sources stay, are removed before evaluation, and are documented as in round 2.
3. **Prompts.** `topology_view` is frozen at all four sites, so every LLM method keeps identical, value-less prompts and
   neither side gains from values. LLM-direct files are read in `foreign` mode (lenient round-2 reader), which favours
   the baseline and is reported separately.
4. **Drawing mode** (should-fix 9). The **main geometry tables use deliverable mode** (device text visible, legend and
   directives below the drawing), because that is the file that ships; every method gets the same text through the
   shared writer. Value-off numbers are a continuity column against round 2.
5. **Independent oracles for all methods.** Weave `verify` (connectivity) and the xschem netlister apply to every
   method's `.sch`/`.asc` through the shared writer. Weave's own `.asc` is also checked with `verify` as produced.
6. **Native output.** ELK, EEschematic and LLM-direct have no native output of their own; their geometry is serialized by
   the shared writer, and this is stated.

---

## 7. Experiments, metrics and statistics

| ID | Question | Design | Metrics and statistics | MVP? |
|---|---|---|---|---|
| E1 Input accounting | Is every line, statement and token accounted for? | AG (2950), ALIGN (39 incl. the 4 VCOs and `fixed_height.sp`), Circuits-LTSpice (131 `.asc`), I8's NSX set after its lock, and a conformance corpus of about 60 decks (one per element form and directive form, written from the ngspice/HSPICE manuals **before** the parser freeze, then held fixed) | Per source x class: statements, device, generic, blackbox, applied, external_ref, kept_verbatim, comment/title, rejected. Invariants as counts (0 lines without owner, 0 characters outside tokens, 0 tokens without role). Before/after table: 11 letters, 5 phantom types, 7 mis-binding forms, 2 continuation-comment forms, 4 VCOs, 9 K, 468 `SYMATTR Value*` lines, 4 F refs, 106 unresolved symbolic values, 50 dropped instance bindings, duplicate names. Membership changes with reasons. | yes |
| E2 Front-end conformance | Do we read decks as a simulator does? | ngspice 41 (`listing e`, device dump; `ngbehavior=hs/lt`) on the conformance corpus, ALIGN with generic model cards, and LTspice directives | Fraction of decks ngspice accepts; per instance: instance set, node incidence by name, resolved w/l/m/value (relative 1e-9); every disagreement listed | lite |
| E3a Self-consistency | Does our draw.io serializer lose anything? | draw.io → our reader | Attribute-exact and identity rates, **labelled self-consistency**, never presented as independent evidence | yes |
| E3b Independent re-netlisting | Does the native file, read by its own tool, give back the source? | xschem netlister on `.sch` for AG, ALIGN (1576 parameterised devices plus VCOs where drawn), LTspice (values, K, F refs), NSX | `renetlist_exact[sch]` (I1 attr + I2 binding) and `identity_kept[sch]` with Wilson 95% CIs per corpus; extractor differential agreement (our extractor on `.drawio` vs xschem on `.sch`, same geometry); ngspice simulation agreement on the simulatable subset (op max relative error, AC magnitude/phase at 20 points, tran NRMSE); PDK-level on NSX only if PDKs are installed | yes |
| E3c Visible fidelity | Does the picture show the semantics? | (i) draw.io desktop CLI SVG export on the hub (draw.io's own placeholder resolution and renderer; run minimised), per-cell text vs `render_text`; (ii) with I4: VLM image read-back extended to values | (i) visible-consistency rate, policy coverage (I1 V1-V4), text-collision rate; (ii) value recovery per attribute class, value-on vs value-off and baselines through the same renderer; McNemar exact on paired devices | (i) yes, (ii) decision 6 |
| E3d Identity (new) | Do names survive? | all methods' drawings and `.sch` files on ALIGN and NSX | Fraction of source instance names and net names recovered verbatim, before (P2: 315/558 ALIGN net names; P3: 38/2950 AG and 11/34 ALIGN instance sets changed) and after; target 100% for unedited ANCHOR files | yes |
| E4a Edit re-verification | Does reverify catch semantic edits without false alarms on benign ones? | About 100 circuits x about 15 edit classes x several instances, applied **with draw.io's own editor code** (web app from draw.io desktop's `app.asar`, headless Chrome over CDP; Graph API `moveCells`, `labelChanged` with HTML labels, `setAttributeForCell`, `removeCells`, `connectCell`, `importCells` from the electrical palette; saved by the editor's serializer, compressed and plain). Benign: move with leftover waypoints, reroute, flip with re-attached wires, note text, compressed save. Semantic: delete wire, re-attach an end, swap port labels, typed value, Edit-Data value/model, add part, delete part, copy/paste duplicate, rename label (merge), rename control source, **flip a coupled winding** | **Truth is independent of the mutation label**: an editor-model oracle (JS inside the draw.io runtime) from mxGraph terminal attachments, cell attributes and `graph.getLabel` text; two raters adjudicate a 10% random sample (Cohen's kappa) and every oracle/reverify disagreement. Per-class recall and benign false-alarm rate with Wilson CIs, for reverify and for the oracle against adjudicated truth; McNemar exact between the two verifiers on paired edits. The round-2 verifier is shown for context only. | yes |
| E4b Native edits | Our `.sch` reading vs xschem on xschem-edited files | same taxonomy through xschem's Tcl API in batch | agreement rate; disagreements adjudicated | full |
| E5 ECO | Does incremental update keep the drawing stable? | add load C, insert series device, delete device, change value, swap device type; AG-test by n_dev 1-10, 11-25, 26-45, and ALIGN | Fraction of unchanged devices kept (modulo shift), wire Jaccard on untouched nets, change in crossings, runtime; paired Wilcoxon signed-rank with effect size r against **both** regeneration (0.95/0.385 kept; 0.53/0.26 Jaccard) and **warm-started** regeneration | full (parameter-only sanity check in the MVP stretch, not a claim) |
| E6 Fairness and serialization | Do baselines change when treated fairly? | shared writer; Weave re-run with real values and without ground merging | Serialization fidelity per method; changed Weave outcomes (expected: the 2 merged ALIGN designs); layout metrics in deliverable vs value-off mode: paired Wilcoxon, r, bootstrap 95% CI of the median difference | yes |
| E7 Re-runs and accounting | Do round-2 conclusions hold on the corrected membership? | ALIGN (+4 VCOs, pre-registered expectation in 4.13), LTspice (values, K, recovered files) | Pre-stated limits (600 s per circuit per method for ANCHOR, defaults for Weave/ELK); timeouts count as not verified; old vs new membership side by side; `agent_labels` by intent replay; new LLM calls only for the VCOs, listed as a declared pre-registration deviation | yes |

---

## 8. Paper claims after the fix

### Can be claimed after the MVP

1. **Input accounting (E1, E2).** "ANCHOR accounts for every physical line, statement and token of its input. Each is
   represented (device, black box, exact generic element, applied directive, verbatim testbench text, comment or title)
   or rejected with a file:line error. Nothing is dropped, invented, re-bound or renamed silently." Give the per-source
   ledger table, the supported-subset table and the ngspice conformance rate.
2. **Verification through an independent netlister (E3b, E3d).** "A schematic counts as verified only if the input
   ledger is complete and the circuit that xschem's own netlister extracts from ANCHOR's native schematic matches the
   source attribute-exactly (type, model, resolved parameters, multiplicity, control and coupling references, winding
   orientation), under the source's own instance and net names, with fixed port bindings." Give the rate with CIs per
   corpus and the simulation agreement on the simulatable subset.
3. **Visible fidelity (E3c).** "The draw.io deliverable shows every attribute required by the display policy, as text
   derived from the stored attributes; stale or hand-typed text is detected." Give the rates.
4. **Edit re-verification (E4a).** "Re-verification reports semantic edits made in the draw.io editor as typed
   issues." Give recall and false-alarm rate with CIs against adjudicated truth, with the independent oracle's numbers.
5. **Baseline correction (E6).** "An input-adapter artifact (ground-net merging) caused 2 of Weave's 3 non-exact ALIGN
   results in our previous evaluation; corrected numbers are reported."

### Must be corrected

- **README.md:7** "every drawing is verified to be electrically identical to its netlist": replace with the contract of
  section 3 and its limits; state that round-2 Circuits-LTSpice results refer to value-less, K-less netlists.
- **method.tex:20-21** "accepts Berkeley SPICE ... and Spectre instance syntax": replace with the supported subset and
  state that other input is rejected.
- **experiments.tex:27-29** "33 flattened designs from ALIGN" and "the 54 files drawn only with basic symbols": the 4
  hierarchical VCOs were silently excluded (no hierarchical design was evaluated); LTspice exclusions were 63
  unsupported symbols and 14 unattached pins; values, K and F references were lost.
- **experiments.tex:35, 65-66:** the Weave input convention merged distinct grounds; the failure count is corrected.
- Round-2 "exact" means topology-exact without names: instance and net names were not preserved (P2, P3).
- AnalogGenie carries no parameters (63,126 statements) and cannot support any parameter-preservation claim.

### Must not be claimed

- **Novelty against Weave** for value preservation, rejection of unsupported elements, or output verification. Weave's
  parser throws on unknown lines, its `.asc` writer keeps Value/Value2 and `TEXT !`, and it has its own verifier. I7 is
  a soundness and framework-integrity contribution, not the paper's research novelty; the paper must say what the
  framework adds beyond layout quality (attribute-exact verification with identity and binding, input accounting,
  edit re-verification).
- **Independent evidence from draw.io re-netlisting**, which is serialization integrity (self-consistency), not
  evidence that the picture conveys the circuit.
- **ECO / incremental update** (parameter-only patching is a utility, not a result), and LTspice, KiCad, Virtuoso or
  OpenAccess output.
- **PDK-level simulation readiness**, except on the NSX subset if the PDKs are installed and simulated.
- **Full Spectre or HSPICE support**, or coverage beyond the subset table and the corpora.
- **That designers can continue work productively** in the outputs; there is no designer study (I4).
- **"verified" for the draw.io file alone** in a headline.

---

## 9. Risks

| Risk | Mitigation |
|---|---|
| The xschem download is not approved, or batch netlisting needs a display / the 3.4.4 flags differ | Decide with I8 decision 1 now; test right after install; `-x` should run without X, otherwise `xvfb-run`. Fallbacks: I8's Docker image; LTspice on the hub (decision 3); the floor option. |
| Two parallel streams are not available | Critical path is 6.5 days; the io-freeze (decision 2) moves O3 and V1 after 10-28; otherwise the floor option. |
| Coordination: `netlist.py`, `drawio.py`, `extract.py`, `graph.py`, `datasets.py` are shared with I1, I2, I6, I8 | Ownership in section 11; I7's IR fields merge first (10-19); amendments listed in section 11 need agreement before 10-23. |
| Prompt and cache invalidation | `topology_view` with a golden test at four sites; `legacy_names` for intent replay. |
| Strict parsing shrinks benchmarks | Generic and black-box dispositions; manifests with reasons; membership changes declared (decision 4). |
| Dialect precedence (ngspice local-first assumed) | Both orders computed; E2 oracle before the freeze; collisions rejected unless the dialect decides. |
| Value text changes every geometry metric | Deliverable mode primary, value-off continuity column; same text for every method. |
| The draw.io editor writes HTML labels, entities, waypoints or ids we do not expect | E4a uses draw.io's own code; reader strips HTML and decodes entities; disagreements adjudicated. |
| `n2s_net` on wires conflicts with I2's "no hidden names" | Naming only, cross-checked, errors on conflict (4.3); amendment A2 to be agreed. |
| VCO runtime (144-158 devices) | Pre-stated 600 s cap; timeouts reported, not hidden. |
| Effort overrun across all issues | 16.5 vs about 10 person-days floor (decision 7); typed symbols, LTspice/KiCad output and full ECO deferred. |
| Residual attack: "draw.io verified is only serialization integrity" | Accepted and labelled; the headline uses the xschem path. |
| Residual attack: "kept_verbatim directives can change meaning" | Only output- and accuracy-only keys are kept verbatim; `.temp/tnom/parhier` are applied and compared (I1 part C); `scale`, `.alter`, `.lib` sections and unknown options are rejected; the table is published. |
| Residual attack: "parameter evidence is narrow" | ALIGN (1576 parameterised devices), LTspice (449 values, 9 K, 4 F refs) and NSX after its lock; AG explicitly N/A. |
| Disk on data2 at 92% | The env is under 0.3 GB; artifacts pruned per run. |

## 10. Effort estimate

- **MVP: 16.5 person-days** (section 5.2): 9.5 before the method freeze, 4.0 before the io-freeze, 3.0 for evidence;
  plus 0.5 for the parameter-only ECO stretch. The earlier versions estimated 10 (round 1) and 14 days; the increase
  pays for identity, names, orientation, the independent LTspice checks and E4a with draw.io's own editor.
- **Floor option: about 10 person-days**, with the scaled-back positioning.
- **Full fix: about 33 person-days**, the MVP plus: typed symbols and conventions for K/transformer, B, S/W, J/Z, T (3);
  LTspice writer and oracles (2); KiCad (2); full ECO with the warm-start baseline (4.5); full Spectre, `.if/.func`,
  XSPICE, POLY (3); `.sch` reader and E4b (1); hierarchical back-annotation with I6 (1).

## 11. Dependencies and ownership

| Issue | I7 needs from it, or gives it |
|---|---|
| I1 | Owns the equivalence semantics of the new fields (`verify(level='attr')`), numbers per dialect, display policy (`display.py`), ngspice harness. I7 supplies the IR fields, ledger, `write_spice`, object writer/reader, `read_asc`. **Amendment A1:** oriented passives (4.4) fix σ in `verify`. I7 accepts I1's amendments 1-5 (Spectre `M` = mega; distinguish + legend; resolved literals with provenance for flattened scopes; provenance on the root cell; LTspice `.function` opaque). |
| I2 | Owns port binding, name classes, rails, label conflicts, `html=0` name cells, the `/` flatten separator. **Amendment A2:** wires carry `n2s_net` for naming only (4.3), cross-checked; this keeps I2's rule that hidden data never decides connectivity or the verdict. `reverify` calls I2's binding. |
| I8 | Owns the PDK primitive registry, `Circuit.hierarchy`, the NSX corpus and lock, the method freeze, and the tooling decision (xschem binary shared with I7). I7's front end parses NSX exports; I8's L1 check uses I7's xschem writer after the io-freeze. |
| I6 | Owns the hierarchy representation for back-annotation and the scale path for the VCOs. |
| I4 | Owns the human study and VLM value read-back (E3c(ii)); stimuli use deliverable mode after the 10-27 renderer freeze. |
| I3, I5 | Geometry metrics in deliverable mode through the shared writer; intent replay via `legacy_names`. |

Merge order: I7 IR fields and ledger (10-19) → I1 semantics and I2 binding (10-23) → I7 front end, writers, readers
(10-27) → method freeze (10-28) → I7 xschem and reverify (io-freeze 11-02) → I6/I8 evaluations and re-runs.

## 12. Decisions that need the user

1. **Native target and tooling (jointly with I8 decision 1).** Approve downloading `xschem-3.4.4` (11.8 MB, litex-hub
   at conda.anaconda.org) into a private env on data2, with its dependencies taken from the local conda cache. I8's
   Docker/IIC-OSIC-TOOLS option would also provide xschem. Without either, the MVP has no native target (floor option).
2. **Second freeze.** Allow the xschem writer, `reverify` and the CLI to land after the 10-28 method freeze under
   `v3-io-freeze` (11-02), developed without NSX data and before any NSX evaluation. Alternative: require them inside the
   10-28 freeze (adds about 4 person-days of pre-freeze pressure).
3. **LTspice reference.** Install LTspice on the hub so that `LTspice -netlist` becomes the independent reference for
   all included `.asc` files (strongest), or accept the MVP default (Weave partition GUARD plus the independent SYMATTR
   scan plus ngspice directive conformance).
4. **Benchmark membership changes after the method lock.** +4 ALIGN VCOs (pre-registered as likely timeouts), LTspice
   values and K (intent replay; no new LLM calls), Weave adapter fix. New LLM calls only for the 4 VCOs, declared as a
   deviation; or keep round-2 membership and report the new items separately.
5. **Main-table drawing mode.** Recommended (reviewer): deliverable mode primary, value-off as the continuity column.
6. **VLM value read-back** (E3c(ii), new VLM calls, with I4): yes or no.
7. **MVP (16.5 person-days) vs floor (about 10)**, and whether two parallel streams are available.
8. **Inter-issue amendments A1 (oriented passives in I1's `verify`) and A2 (`n2s_net` naming on wires, against I2's
   current "no `n2snet`").**
9. **Library default** `title=None` (fragment), with `'auto'` for decks and the CLI.
10. **Stated limitations:** Spectre beyond instance syntax, A/N/O/U/P/Y, POLY, `.if/.func` (non-LTspice), `.alter`,
    `.option scale`, typed drawing of B/S/W/J/Z/T, LTspice/KiCad output, full ECO.

## 13. Changes from the critique

**Must-fix items**

1. **Tests and design reconciled.** One native target (xschem) and one scope. Three tests changed to match it (Spectre
   subckt/model accept an explicit rejection; visible text follows I1's legend rule); a tier file assigns every test
   (GUARD 4, MVP 74, MVP-native 2, MVP-stretch 1, FULL 2) with a meta-test; the MVP table (5.3) lists what makes each
   group pass. Current run: 76 failed, 4 passed (all GUARD), 3 skipped.
2. **Token-level ledger.** Character coverage and token roles per statement; comments split per physical line before
   joining (fixes netlist.py:183-192, confirmed: `X1` model `here`; `R1` gets `r=2k` from a comment); M/Q grammar
   rules leave no token unbound; tests for continuation comments added.
3. **Title policy per source.** Table in 4.2 with the measured first-line classes; `'auto'` raises on a valid first
   statement instead of consuming it; ALIGN, AG, LTspice fragments and PDK files use `title=False`.
4. **Stable identity.** Device `path`, `emit_name` and `NameMap` with pragmas and sidecars; ngspice-compatible spelling
   of flattened names; `restore_names` on read; P3 measured 38/2950 AG and 11/34 ALIGN renames today; tests added.
5. **Net names.** `n2s_net` on wire objects for naming only, conflict and split errors, case preserved, referenced nets
   visible; P2 measured 315/558 ALIGN names surviving today with 524/558 stored in the files; test added.
6. **Oriented inductors.** `oriented(d)` for K members, `ic=` and branch-current references; I1 amendment A1; dot and
   `+` marks in draw.io and xschem; tests added (P4: both cases equivalent today).
7. **LTspice circularity.** Weave's independent reader agrees on 53/54 pin partitions today (1 not comparable), enforced
   as a GUARD test; independent SYMATTR scan test (449/449 values missing today); LTspice `-netlist` as decision 3.
8. **Native format with an independent netlister in the MVP.** xschem (4.7), with the install shared with I8;
   draw.io round trips labelled self-consistency.
9. **Authority rule.** Attributes are the record, text is rendered from them, any mismatch is a hard error; explicit
   repair commands; back-annotation refuses mismatched files (section 3).
10. **MVP rescoped.** Small supported subset with rejection of the rest; only benchmark and NSX needs; generic boxes
    instead of typed new kinds; Spectre beyond instance syntax rejected; ngspice kept as oracle, not flattener (reasons
    in 4.2); schedule aligned with the 10-19/10-23/10-27/10-28 anchors and a second io-freeze; floor option kept.

**Should-fix items**

1. All four prompt sites frozen (agent.py:88, 247; llm_direct.py:56; eeschematic.py:987).
2. Weave: real values, no ground merging, renaming undone before comparison.
3. extract.py:176-178 bulk invention: `ImpliedBulkUnresolved` in `n2s` mode.
4. drawio.py:198 free text: explicit marking; notes inventoried, never connectivity.
5. E4a mutations produced by draw.io's own editor code, with an independent oracle and adjudication.
6. ECO: warm-started regeneration baseline; bins named by n_dev.
7. reverify correspondence by identity and pin role; VF2 not used for edited graphs; heuristic only without identities.
8. VCO inclusion and expected outcome pre-registered (4.13).
9. Deliverable mode primary for geometry metrics.
10. Explicit strict/lenient mode at every call site; evals no longer turns exceptions into zeros silently.
11. Open-PDK simulation probed through I8's tooling; claim limited to the NSX subset if run.
12. LTspice count corrected to 468 `SYMATTR Value*` lines (449 `Value` lines on instances present in the reference);
    case-insensitive duplicate names rejected (test added).

**Newly found in this version**

- The final ALIGN drawings already store 524/558 source net names on their wires, which `extract` ignores (P2).
- `extract` lower-cases every label and rail name (extract.py:74, 79).
- ngspice 41 needs no install, and xschem's dependencies are already in the local conda cache.
