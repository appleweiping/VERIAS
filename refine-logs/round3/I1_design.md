# I1 — Parameter-aware equivalence and an attribute-preserving drawing (final design, round 3, revision 2)

Status: final design after the second review (`needs_changes`: 10 must-fix, 8 should-fix; all answered in §14).
Revision 1 of this file (written after the first review) is kept at
`/media/lenovo/data2/netlist2schematic/r3/I1/final/prev_I1_design_v1.md`; this revision supersedes it.
Date: 2026-10-14. Deadlines: DAC abstract 2026-11-11, full paper 2026-11-18. Proposed method freeze (I8): 2026-10-28.

Positioning (already decided): ANCHOR is a netlist-to-schematic **framework**. Its output must keep the whole circuit:
- device models, values, sizes and multiplicity;
- controlled-source and coupling relations;
- parameter, model and other circuit-level cards;
- fixed port bindings (I2).

The output must be usable for further EDA work. It is not just a topology visualizer.

---

## 0. Summary

**Problem.** The round-2 "exact" check is an anonymous graph isomorphism over device kinds and pin roles.
- Device models, values, sizes, `m`, controlling sources and circuit-level cards never enter it.
- The emitted file carries none of them.
- Result: the verifier accepts 100 % of attribute mutants (1,463/1,463 per method on ALIGN).

**Contract.** A file F is *full-exact* for a netlist N when all of these hold for the circuit re-read from F:
- **T** topology;
- **B** name bindings for devices and named nets (shared with I2);
- **A** attributes;
- **R** relations, as pseudo-net nodes so the graph stays bipartite;
- **C** circuit-level cards: parsed cards compared as values, the rest as normalized text;
- **S≡D**: the visible text agrees with the stored data.

A separate, geometric check **V** decides whether each attribute is actually *visible*. It covers style, layer,
contrast, size, ownership and collisions.

**Result fields.**
- `exact_strict` and `exact_nobulk` keep their round-2 (topology) meaning. They are never redefined.
- The new verdict is `exact_full`:
  - strict bulk only;
  - `None` when N carries nothing beyond topology, which is every AnalogGenie input.
- `visible_full` adds V on top of `exact_full`.

**One verifier, shared with I2.**
- It is a VF2 isomorphism whose device-node label contains the instance name and the attribute signature.
- Measured on the 156-device ALIGN circuit `al_test_vga`:
  - the name-pinned check takes **1.27 s**;
  - the round-2 anonymous checks of one `evaluate()` take **1,486.8 s**: 695.6 s strict, 212.3 s nobulk and 578.9 s
    for the net mapping.

**Independent readers.** The contract is never checked only by our own encoder/decoder pair.
- **Weave `verify.js`.** Weave's own `.asc` reader agrees with our LTspice reference IR on the pin partition for
  53/54 circuits. The 54th cannot be parsed by Weave.
- **ngspice-41.** It judges the raw-text mutants and re-netlisted decks.
- **draw.io desktop.** It re-saves every file, and its SVG export calibrates the text-geometry estimator.
- **xschem (I7).** Its own netlister reads the native output.

**MVP.** 14 person-days of I1-owned work.
- 10 days of method code must merge by the 10-28 freeze.
- 4 days of evidence follow after it.
- This assumes I7's front end and object writer/reader land on time, and I2's correspondence API is frozen by 10-23.

---

## 1. Problem statement and reproduction

### 1.1 The user's point

`graph.py` compares device kinds and pin connections only. All of these pass the strict check:
- a resistor changed from 1k to 1Meg;
- a MOS changed to another model and another W;
- a CCCS pointed at another controlling V source.

A generated voltage-divider drawing shows only `V1, R1, R2`. Re-extraction loses every value, yet the check reports
`exact_strict=True`. The output therefore does not prove that the design was preserved.

### 1.2 Fail-first tests

All three files have server copies under `/media/lenovo/data2/netlist2schematic/r3/I1/`.

| File | Origin | Result on round-2 HEAD (6ca9248) |
|---|---|---|
| `tests/round3/test_I1_param_equivalence.py` (33 tests) | analysis stage | **31 failed, 2 passed** (GUARDs: `1k = 1000 = 1e3`; MOS D/S symmetry). Reviewer rerun: same, 16.75 s. |
| `tests/round3/test_I1_contract_r3.py` (16 tests) | revision 1 | **11 failed, 5 passed** (5 GUARDs), log `r3/I1/test_I1_contract_r3.out` |
| `tests/round3/test_I1_final_contract.py` (30 tests, **new**) | this revision | **29 failed, 1 passed** in 35.61 s. The pass is `test_GUARD_ltspice_reference_ir_matches_weave_reader`. Log `r3/I1/final/test_I1_final_contract.out`; md5 `80ec13ba1699c7fd6c46f11818454da7` |

Command, run from `r3/I1/final` (or `r3/I1` for the older files):
`PYTHONPATH=/media/lenovo/data2/netlist2schematic/dev/src /media/lenovo/data2/anaconda3/envs/n2s/bin/python -m pytest -q -p no:cacheprovider -rA <file>`.

#### Failures observed in `test_I1_param_equivalence.py` (`I1_pytest.out`)

- **Attributes ignored by `equivalent(…, 'strict')`.** All of these return True:
  - R 1k→1Meg; `1Meg→1M` (SPICE `M` = milli); C 1p→10p; V 1.8→3.3; diode `1N4148→BAT54`;
  - MOS `nch_lvt→nch_hvt`; W 1u→2u; model and W together; `m` 8→16; `nf` 2→4;
  - E/G/H gains; X `gain=100→10`;
  - a CCCS controlled by V1 vs V2;
  - a divider with ratio 2/3 vs 1/3 (`Ra=2k` on top vs `R1=1k` on top, no common names).
- **The emitted file has no values.**
  - Divider texts are `V1 | R1 | R2 | vin | vout`.
  - Re-extracted params are `{'inst': 'dev_V1'}`…
  - The same drawing verifies against `R2` = 2k, 1Meg and 1.
  - Exchanging the R1/R2 texts still verifies.
- **ALIGN `five_transistor_ota`.**
  - `mn2 m=16→1` is still equivalent.
  - The drawing loses all 30 attributes.
- **Parser.**
  - `nfin= 12` → `{'nfin': ''}`.
  - `R2 a b resistor r=20k` → `value='resistor'`.
  - A scoped `.param p1=2` leaves `nf='p1'`.
  - An X override `w=2u` leaves `w='{w}'`.
  - The X-level `m=4` is lost.
- **`to_spice`.**
  - `M1 … nch_lvt W=1u L=180n m=2` → `M1 d g s b NMOS`.
  - `F1 out 0 V1 2` → `F1 out 0 2`, which re-parses as `ctrl='2'`.
- **Baselines.**
  - The Weave adapter writes `1k/1p/NMOS` placeholders.
  - The LTspice reader gives `{'R1': '', 'C1': ''}`.

#### Failures observed in `test_I1_final_contract.py` (this revision; first assertion line of each failure)

| Group | Test | Observed on round 2 |
|---|---|---|
| A reporting | `test_exact_strict_keeps_round2_topology_meaning` | `exact_strict` is True against R2=1Meg (the GUARD part holds); `exact_full` missing |
| | `test_exact_full_is_na_without_attributes` | missing keys `attr_preserved, attr_total, attr_visible, ctx_total, exact_full, ref_total, verify_level, visible_full` |
| | `test_full_level_is_strict_bulk_only` | `exact_full` missing |
| B relations | `test_ctrl_relation_is_a_pseudo_net_and_graph_stays_bipartite` | F1 and V1 share only `('N','0')`; there is no ctrl node |
| | `test_ctrl_reference_must_resolve_to_a_voltage_source` ×2 | `F1 out 0 Vmissing 2` and `F1 out 0 R1 2` parse silently (DID NOT RAISE) |
| | `test_weave_adapter_never_fabricates_a_controlling_source` | DID NOT RAISE: `weave.py:171` writes `V1` |
| C expressions | `test_parametric_expression_is_kept_and_its_definition_is_in_the_file` | R1 shows `'R1'` only |
| | `test_scoped_param_flatten_keeps_expression_and_per_scope_value` | `{'X1.M1': 'p1', 'X2.M1': 'p1'}` |
| D cards | `test_circuit_directives_are_carried_and_compared` | `'.param rb=20k'` not in the file; the visible text is `' v1 r1 d1 '` |
| | `test_header_edit_is_detected` | no directives box carries `.param rb=20k` |
| E data vs text | `test_edit_data_wrap_is_benign`, `test_stored_data_must_match_visible_text`, `test_benign_label_html_rewrite` | no `exact_full` |
| F visibility | `test_hidden_styles_do_not_count_as_visible` ×5 (`noLabel=1`, `fontColor=none`, `textOpacity=0`, `fontSize=1`, `visible="0"`) | no `visible_full`; the reader accepts the hidden text |
| | `test_text_moved_next_to_another_symbol_is_not_owned` | no `visible_full` |
| G dialect | `test_spectre_instance_syntax_sets_dialect_without_simulator_line` | Spectre-syntax `r=1M` (1 MΩ) equals SPICE `1M` (1 mΩ) |
| H mutants | `test_text_swap_between_same_kind_devices_is_rejected` | no `exact_full` |
| | `test_unnamed_drawing_never_reaches_full` | no `verify_level` |
| I LTspice | `test_ltspice_k_and_function_circuits_are_flagged` | `lt_Example_of_mutually_coupled_inductors` has no `requires` flag |
| K parser | `test_x_params_keyword_is_not_a_pin` | `('params:', {'p0':'a','p1':'b','p2':'opamp'}, {'gain':'100'})` |
| | `test_behavioural_source_is_rejected_or_kept_never_dropped` | E1 silently dropped |
| | `test_bjt_polarity_is_not_guessed_silently` | `('npn', None)` for `2N3906` |
| | `test_drain_source_areas_on_one_net_compare_as_a_multiset` | `{1p,2p}` vs `{1p,1p}` reported equivalent |
| L metrics | `test_secondary_metrics_stay_topological` | `ged_sim`/`conn_f1` are 100/1.0 (GUARD part holds); `attr_precision` missing |

**Earlier assertions this revision supersedes**, documented in the new file's docstring:
- `test_I1_param_equivalence.py:189` and `:202`, and `test_I1_contract_r3.py:149`, assert `not ev["exact_strict"]` for
  an attribute-only change. Read them as `ev["exact_full"] is False`, because `exact_strict` stays topological (§3.2).
- `test_I1_contract_r3.py::test_result_levels_are_separate_and_na_without_attributes` used revision-1 key names.
  The final keys are those of `test_exact_full_is_na_without_attributes`.
- `test_I1_param_equivalence.py::test_weave_adapter_passes_true_values` asserted a wrong fix and is replaced by
  `test_I1_contract_r3.py::test_weave_adapter_true_values_and_polarity`, as in revision 1.

### 1.3 Census and mutation study (analysis stage; `I1_census.out`, `I1_mutation.out`)

**Attribute content of the benchmarks**
- AnalogGenie: 0 of 63,126 devices carry an attribute beyond the kind (AG-dev 0/2,586, AG-test 0/1,725).
- ALIGN: 598/598 devices carry attributes. In 23/33 circuits, same-kind devices differ in model or size.
- LTspice: the `.asc` files carry `SYMATTR Value` for 449/489 devices. The IR keeps none.

**Saved round-2 drawings (`A3_align`).** The exact drawings preserve 0/598 attributes (Weave 0/400).

**Mutation study**
- ANCHOR, Rules-BoNL and ELK each accept 1,463/1,463 mutants: 579 size ×2, 567 model swaps, 317 parameter-set
  exchanges.
- Weave accepts 1,021/1,021.
- Direct `equivalent()` calls accept 1,005/1,005.

### 1.4 Probes for this revision

Probe scripts and logs are in `r3/I1/final/`: `I1_final_probe.py`, with outputs `I1_final_probe_f{1,2,4,5,6,7,8,9,10}.out`.

**F1. Parser facts** (`…_f1.out`)

| Input | Observed |
|---|---|
| Spectre syntax `R2 (b 0) resistor r=1M`, with or without `simulator lang=spectre` | `('R2','res','resistor',{'r':'1M'})`, raw text only. `_SPECTRE_RE` (`netlist.py:145`) matches either way, but the dialect never reaches number handling. |
| `X1 a b opamp params: gain=100` | `model='params:'`, pins `{'p0':'a','p1':'b','p2':'opamp'}` |
| `E1 out 0 VALUE={V(a)*2}` | silently dropped (only R1 remains) |
| `Q1 c b e 2N3906` | `npn` (`_bjt_polarity`, `netlist.py:170-174`) |
| `M1 x g x 0 nch ad=1p as=2p` | one edge `('M1','x',('ds','ds'))`; the areas are not on the edge (`graph.py:52-53`) |
| D/S node swap without area swap | equivalent (True) |
| `F1 out 0 V1 2` | `params={'ctrl':'V1','value':'2'}`; F1's graph neighbours are only `['0','out']` |

**F2/F3. Where the large-circuit time goes** (`…_f2.out`, saved `A3_align` drawings, step-wise timing)

| Circuit (devices) | Drawing | Name-pinned VF2 | Anonymous VF2 strict / nobulk (round 2) | `iso_net_mapping` | `connection_f1` / `ged_similarity` on a 1-pin mutant |
|---|---|---|---|---|---|
| `al_unity_gain_buffers` (50) | agent_labels / ELK / Weave | 0.128 / 0.106 / 0.131 s | 0.115/0.063, 0.188/0.114, 0.128/0.107 s | 0.13 / 0.08 / 0.16 s | 0.7–0.9 s / 0.9–1.0 s |
| `al_powertrain_binary` (63) | agent_labels / ELK / Weave | 0.088 / 0.086 / 0.039 s | 0.056/0.054, 0.144/0.097, 0.150/0.133 s | 0.03 / 0.11 / 0.08 s | 0.7–0.9 s / 0.5–1.2 s |
| `al_test_vga` (156) | agent_labels | **1.271 s** | **695.6 / 212.3 s** | **578.9 s** | 7.3 s / 7.7 s |
| `al_test_vga` (156) | ELK | **0.750 s** | **438.4 / 97.7 s** | **381.9 s** | 5.2 s / 4.6 s |
| `al_test_vga` (156) | Weave (not exact) | 0.000 s (node counts differ → False) | — | — | — |

One round-2 `evaluate()` therefore spends this much in anonymous VF2 calls (strict + nobulk + mapping):
- `al_test_vga` agent_labels drawing: **1,486.8 s**;
- `al_test_vga` ELK drawing: **918.0 s**;
- name-pinned check, same drawings: 1.27 s and 0.75 s.

Up to 50–63 devices, both checks are below 0.2 s.

Round-2 wall times of `al_test_vga`:

| Method | Wall (s) |
|---|---|
| agent_labels | 5,418 |
| ELK | 5,357 |
| Rules | 2,015 |
| Rules-BoNL | 5,669 |
| Weave (not exact) | 1,831 |

ELK's own layout is fast: it takes 13.7 s on the 63-device circuit. The ELK wall is therefore explained by the
anonymous checks:
- `evaluate()` calls the check three times: strict, nobulk and `iso_net_mapping`;
- `annotate.fair_render` calls it again (`annotate.py:208, 237, 240`).

Each candidate in the safe-mode ladder calls it up to 6 more times (`agent.py:215-226`).

**F10. Verification is not the bottleneck for typical sizes** (`…_f10.out`). On the AG-test L tier (30 circuits,
26–45 devices, saved agent_labels drawings):
- the three anonymous calls of one `evaluate()` take 0.127 s in the median (max 0.344 s);
- the name-pinned VF2 takes 0.032 s in the median;
- the median wall is 277.6 s;
- one evaluate's verification is therefore 0.05 % of the wall time.

The name-bound verifier therefore removes a real cost only for the largest designs. It does not answer I6's runtime
concern for the 26–45-device tier.

**F4. Parametric values in ALIGN** (`…_f4.out`, round-2 IR after flattening)

| Non-literal values (106 of 2,360, in 8/33 circuits) | Count |
|---|---|
| empty values (`nfin= 12` split) | 16 |
| model names stored as values (`resistor`, `capacitor`) | 12 (7 + 5) |
| parameter identifiers | 78 |

The most frequent identifiers are `p1` ×16, `nfpf_dp` ×10, `rl` ×7, `nfpf_sw` ×7 and `nfpf_cm` ×6.

Two source files define the same `.param` name with different values in different scopes:
- `comparator1.sp`: `_par0`/`_par1` = 1 in `INVERTER_1`, 1 in `INVERTER_2`, 2 in `comparator` (lines 5, 11, 31);
- `VCO_type2_65.sp`: `_ar0`/`_ar1`.

**F5. Pin-attached parameters** (`…_f5.out`). There are no `ad/as/pd/ps/nrd/nrs` in ALIGN (33 circuits) or LTspice
(54). The multiset rule (§4.4) is required for PDK inputs (I8's new-source set) but has no effect on the current
benchmarks.

**F6. The reader ignores visibility** (`…_f6.out`). On the divider drawing, each of the following still gives
`exact_strict=True` with R2's text read as `'R2'`:
- `noLabel=1`, `fontColor=none`, `textOpacity=0`, `fontSize=1` on R2;
- `visible="0"` on R2;
- R2 moved to a hidden layer.

`read_drawio` (`drawio.py:175-215`) never reads `visible`, the layer, or text styles.

**F7. Text ownership and collisions in saved round-2 drawings** (`…_f7.out`)

Method of the probe: the text box is `realize._label_box` on the re-read instance. Ownership means that the box is
strictly nearer to another symbol body than to its own.

| Run / method | Device texts | Nearer another symbol | Drawings affected | Over a wire | Over another symbol | Over another text |
|---|---|---|---|---|---|---|
| ALIGN agent_labels | 598 | 14 | 1 | 0 | 14 | 8 |
| ALIGN Rules-BoNL | 598 | 14 | 1 | 0 | 14 | 18 |
| ALIGN ELK | 598 | 15 (+19 ties) | 5 | 240 | 12 | 77 |
| ALIGN Weave* | 598 | 153 | 21 | 201 | 109 | 6 |
| LTspice agent_labels | 470 | 0 | 0 | 0 | 0 | 0 |
| LTspice ELK / Weave* | 470 | 0 / 80 | 0 / 29 | 75 / 70 | 0 / 50 | 0 / 8 |
| AG-test agent_labels | 1,725 | 0 | 0 | 0 | 0 | 0 |
| AG-test ELK / Weave* | 1,725 | 0 / 279 | 0 / 66 | 576 / 273 | 0 / 95 | 0 / 2 |

\* Weave's numbers measure **our re-rendering** of its `.asc`. `asc_to_schematic` (`weave.py:107-131`) reads only
`SYMATTR InstName` and ignores LTspice's `WINDOW` text positions, so they say nothing about Weave's own text placement
(§6.1).

**F8. Our LTspice reference IR vs Weave's independent `.asc` reader** (`…_f8.out`; test
`test_GUARD_ltspice_reference_ir_matches_weave_reader` passes)
- Weave's `verify.js` `compare()` gives the same pin partition on **53/54** circuits.
- The 54th (`lt_professional_input_stage`) cannot be parsed by Weave: the voltage source `Mains_voltage` starts with
  `M`, and Weave reads the kind from the first letter.
- Name differences: 18 are case only (`VCC` vs `Vcc`) and 59 are our synthetic `_U*` nets that Weave treats as rails.
  There are 0 others.

**F9. LTspice subsets** (`…_f9.out`)
- K couplings: 5 circuits. `.function`: 3. Together 8 → **core subset 46 circuits, 432 devices**.
- `.param`: 4 (3 of them also use `.function`). `.ic`: 1.
- F/H devices: 2 circuits (4 devices).
- No `.lib` and no `.model` in the 54.

**Revision-1 probes, still valid** (`r3/I1/I1_design_probe_p*.out`, `I1_ltdir_probe.out`, `oracle/`)

| Probe | Finding |
|---|---|
| P1 | Wrapping device cells in `<object>` drops the devices read 5/10/12 → 1 and makes the check False. Cause: `drawio.py:182` keys cells by `mxCell@id`. |
| P2 | A draw.io desktop re-save keeps every wrapper and custom attribute (5/10/12). Unmodified re-saved files still verify. |
| P3 | LTspice `SYMATTR`: Value 449, Value2 19, SpiceLine 10 (`Rser` 9). 53/54 circuits have analysis cards. |
| P4 | ALIGN display load: "show all" median 30 characters per device (p90 37, max 45); "distinguish + legend" median 11 (p90 15, max 29). |
| P5 | Weave drops every M/Q `k=v` (`core.js:162`) and guesses polarity (`:169-170`). Fed ALIGN's true model names, Weave draws 234/298 PMOS as NMOS and still prints `MATCH`. |
| P6 | ngspice-41 runs from the conda package cache. `listing e` + `show` expose resolved `w`, `nf`, X-level `m`, `1M` = 1e-3, `1Meg` = 1e6, and the F control. |

---

## 2. Root cause

Attributes exist partly in the IR, but nothing downstream uses them, and several stages destroy them.

### 2.1 Verifier (`src/n2s/graph.py`)

- **`circuit_graph` (39-58).**
  - A device node is labelled only `d.kind` or `sub:<model>` (43-44).
  - Two pins on one net collapse into one edge with a sorted role tuple (52-53), so pin-attached values have no place.
  - `Device.model` and `Device.params` (`netlist.py:40-46`) are never read.
  - The F/H control is a plain string `params['ctrl']` (`netlist.py:310-314`) and never part of the graph.
- **`equivalent` (61-68)** matches that label and the edge roles with anonymous VF2. Instance names are graph keys that
  are never compared.
  - On the 156-device `al_test_vga` this costs 695.6 s (strict), and `iso_net_mapping` repeats it (578.9 s) (F2).
- **Inherited blindness.** `ged_similarity` and `connection_f1` (150-177) and `iso_net_mapping` (180-189) have the
  same blindness.
- **Consumers:**
  - `pipeline.evaluate` (39-40, 56-57, 60-62);
  - `agent.score` (184);
  - the ladder (`agent.py:218, 225`);
  - `annotate._try_label`/`fair_render` (208, 237, 240);
  - `evals.visual_roundtrip` (`evals.py:39`).

### 2.2 Emitted file

- **Writer.**
  - `realize.realize` sets `label=d.name` (`realize.py:103-104`).
  - `_label_box` (`realize.py:338-366`) reserves one line of `7·len+4` px.
  - `to_drawio` writes `value=label` (`drawio.py:82, 87`).
- **`read_drawio`:**
  - keys cells by `mxCell@id` (182), so draw.io's own `<object>`/`<UserObject>` encoding loses devices (P1);
  - strips HTML without mapping `<br>`/`<div>` (193);
  - turns every text cell into a net label (198);
  - ignores `visible`, layers, `noLabel`, `fontColor`, `textOpacity` and `fontSize` (F6).
- **Metrics.** `metrics.readability` (121-171) has no text measure.

### 2.3 Extraction (`src/n2s/extract.py`)

- Line 166 sets `model=""`.
- Line 184 sets `params={"inst": id}`.
- Lines 176-178 invent a bulk (`"0"`/`"VDD"`) for 3-terminal symbols; this is I2's issue.

### 2.4 IR and parser (`src/n2s/netlist.py`)

- `.model` cards are reduced to polarity (202-209).
- `.param` and every other dot-card are dropped (227).
- `.subckt` header defaults are lost (219).
- `_parse_params` turns `k= v` into `k=''` (254-262).
- The HSPICE R/C form stores the model as the value (294-298).
- `X … params:` makes `params:` the model (315-316).
- `E … VALUE=` is dropped. `VALUE={…}` is consumed as a `k=v` pair, so only 2 nodes remain (306-309), and
  `_make_device` returns `None` for fewer than 4 nodes (330-331).
- `flatten_circuit` (346-369):
  - ignores instance parameters, `.param` scopes and X-level `m`;
  - globalizes rail-named nets (358).
- Numbers are never interpreted, so the dialect never matters. The Spectre form is recognized (145, 266-276), but its
  case-sensitive scale factors are not applied.
- Polarity is guessed from model names (156-174) without recording that it is a guess.

### 2.5 Re-serialization and benchmark readers

- **`Circuit.to_spice` (89-106)** writes `NMOS/PMOS/NPN/PNP`, keeps only `value` and drops the F/H control. It feeds:
  - the prompts;
  - the baselines;
  - the published "input" netlists.
- **Weave adapter.**
  - It writes placeholders (`weave.py:154-169`).
  - It fabricates `ctrl='V1'` (171).
  - It raises on any other kind, e.g. subckts (176). No ALIGN IR reaches this line (§6.1).
  - It merges distinct ground-named nets into `0` (143-147). This makes 2 of the 3 non-exact Weave ALIGN drawings.
  - It reads back only `InstName` (128-131), and no `WINDOW`.
- **`datasets.circuits_ltspice` (116-144)** builds the LTspice reference IR from that reader plus our geometric
  extractor (126-131). The 449 values, 4 CCCS controls, 9 K lines, 7 `.param` and 4 `.function` lines are all lost.
  The human `.asc` "positive control" is therefore compared with our own reading of the same file.

---

## 3. The verification contract

### 3.1 Definitions

- **N**: the complete parsed input (devices, models, parameter scopes, cards, interface) produced by I7's strict
  front end (`ledger.complete`), with a dialect per statement.
- **F**: an emitted file.
- **Reading F gives:**
  - **D**: the stored data of each electrical cell (draw.io `<object>` attributes; for `.asc`, the `SYMATTR`s);
  - **S**: the visible text, after resolving placeholders and normalizing HTML;
  - **G**: the geometry, from which `extract` builds **X**.
- The **header** is the directives box, re-parsed by the same front end.

| Part | Holds iff |
|---|---|
| **T** topology | X and N have the same device kinds and terminal incidences under a bijection of devices and of nets (every net with at least one pin). MOS D/S and R/C/L ends are interchangeable. Bulk is strict. |
| **B** binding (shared with I2) | The device bijection maps every device to the **same instance name** (case per dialect). Every user-visible net or port name maps to the same-named net (I2). Missing, extra or duplicate names fail. |
| **A** attributes | For every bound device pair: same canonical model identifier and same canonical parameter set. Parametric values compare by their **evaluated** value; the expression text is checked separately as provenance. Pin-attached keys travel with their terminal and are a multiset when D and S share a net. |
| **R** relations | Same typed references under the bijection: F/H/W control → V source; K → inductors plus coefficient; B and E/G `VALUE` → nets and branch currents. Every reference resolves to an element of an allowed kind. |
| **C** circuit-level cards | **C1, parsed and compared by value:** `.param` (qualified name → canonical expression and value), `.model` (name, type, canonical params), `.subckt` definitions that are not drawn (black boxes) by the same contract recursively, `.global`, `.temp`/`.option` keys that change semantics, `.ic`/`.nodeset` under the net bijection. **C2, normalized text multiset:** analyses, outputs, `.meas`, `.control` blocks, `.lib`/`.include` lines (plus content sha256 when resolvable). |
| **S≡D** | For every electrical cell the visible text parses (with the display grammar) to exactly what the stored data renders to under the policy. When values are expressions, the stored value cache equals the re-evaluation of the stored expression. |
| **V** visibility (geometric, §4.7) | Every attribute's text line is on page 1 and passes G1–G6: not hidden by style or layer, readable contrast and size, owned by its own symbol, and free of collisions with wires, other symbols and other text. |

### 3.2 Levels and result fields (must-fix 5)

`pipeline.evaluate` writes `schema_version=3`. **Existing keys keep their meaning:**

| Field | Meaning | Values |
|---|---|---|
| `exact_strict`, `exact_nobulk` | **Unchanged round-2 semantics:** anonymous kind+role isomorphism. Also emitted under I2's names `exact_topo_strict`/`exact_topo_nobulk`, with identical values. Tables print them only as "topology-exact". | bool |
| `verified` (I2) | T∧B, sound and complete, strict bulk | bool |
| `exact_full` | `verified` ∧ A ∧ R ∧ C ∧ S≡D, **strict bulk only**; there is no nobulk variant | `True`/`False`/`None` |
| `visible_full` | `exact_full` ∧ V | `True`/`False`/`None` |
| `verify_level` | `full` if `exact_full`; else `bound` if `verified`; else `topo` if `exact_strict`; else `fail`. With `exact_full=None`, the top level is `bound`. | str |
| `exact_attr_unbound` | Diagnostic only: attribute-labelled anonymous VF2 for drawings without instance names. Never contributes to `exact_full`. | bool/None |

**When `exact_full` is `None`.** It is None iff `attr_total + ref_total + ctx_total == 0`, i.e. the input carries
nothing beyond topology.
- A model token counts only when it is not a bare kind keyword (`nmos`, `pmos`, `npn`, `pnp`, `d`).
- This makes every AnalogGenie input N/A; it is reported as "—", never as a pass.
- `visible_full` is None in the same cases.

**Counters**
- `attr_total`, `attr_preserved`, `attr_shown` (text present and S≡D), `attr_visible` (passes G1–G6);
- `ref_total`, `ref_preserved`;
- `ctx_total`, `ctx_preserved` (C1);
- `tb_total`, `tb_preserved` (C2);
- `expr_total`, `expr_preserved`.

**Diagnostics**
- `attr_mismatches`: the first 5 tuples `(part, where, expected, got)`;
- `attr_precision`, `attr_recall` over `(device, key, canonical value)` triples on bound devices (should-fix 2);
- `text_collisions`, `own_violations`, `hidden_text`, `n_text_lines`, `legend_entries`, `text_block_area`;
- `verify_path` (`fast` | `vf2`), `verify_ms`, `verify_undecided`.

**Round-2 result files** need no shim for `exact_strict`, because its meaning is unchanged. A script that wants the
full level must name `exact_full`, and on schema-2 rows it gets a `KeyError`, never a silent topology value. This
keeps the 10 analysis scripts that read `exact_strict`/`exact_nobulk` (30 occurrences: `paper_stats.py` 13,
`make_gallery.py` 4, `stats.py` 3, `summarize.py` 2, `analyze.py` 2, `run_bench.py` 2, `rescore.py`,
`label_ablation.py`, `select_final.py`, `analyze_v2.py` 1 each) correct without edits.

**Coordination with I2.** I2's design (§4.6 there) stops emitting `exact_strict`. That is its decision 2, option (a).
I1 asks for option (b): keep the key, as a deprecated alias with its round-2 meaning. Both options avoid mixing
meanings; (b) also keeps old scripts running (decision 1).

### 3.3 Equivalence policy (stated in the paper; it is not LVS)

- **Structural.**
  - No series or parallel reduction: `m=2` ≠ two `m=1` devices (GUARD).
  - `nf` ≠ `m`.
  - `mult` and `m` are kept apart; their product is also compared.
- **Exact numbers.**
  - Literals compare as exact decimals after per-dialect scale normalization (§4.3).
  - Values that come from expression evaluation compare at relative 1e-12, and this tolerance is reported.
- **Model names are identifiers.**
  - They are case-folded only in case-insensitive dialects, and a model token is never read as a number (`2N3904`).
  - `.model` contents are compared through C1. Device physics is not compared.
- **Defaults.** An absent key equals its SPICE default (`m=1`, `nf=1`, area 1). The default table is per kind.
- **Expressions.** Evaluated values decide A. The expression text decides `expr_preserved`, which is part of
  `exact_full`: a drawing that freezes `nf=p1` into `nf=2` is not full-exact. Unresolvable expressions compare as
  canonical text.
- **Hierarchy (MVP: flat).** Both sides are flattened by the same flattener: I2's `/` separator, X-level `m`
  multiplied, instance parameters bound, expressions evaluated in scope. §4.6 defines the hierarchical contract that
  I6 will use.

### 3.4 Which check each consumer uses

| Call site | Round 2 | Final |
|---|---|---|
| `pipeline.evaluate` (`pipeline.py:39-40`) | anonymous strict/nobulk | `exact_strict`/`exact_nobulk` unchanged (`topo_equivalent`); `verify()` for `verified`/`exact_full`/`visible_full` |
| `pipeline.evaluate` net map (`pipeline.py:60-62`) | `iso_net_mapping` (anonymous VF2 again) | the bound mapping from `verify()` |
| `agent.score` (`agent.py:184`) | `exact_strict` | gate: `verified ∧ exact_full is not False`. Hard term += `text_collisions + own_violations` (existing weight 5, no new weight). |
| ladder (`agent.py:218, 225`) | anonymous strict | accept a rung iff the same gate holds (name-pinned, 1.3 s instead of 696 s on `al_test_vga`) |
| `annotate._try_label` / `fair_render` (`annotate.py:208, 237, 240`) | anonymous nobulk | I2's anchored fast path with the new label anchored; attributes are untouched by labels |
| `evals.visual_roundtrip` (`evals.py:39`) | anonymous nobulk | **unchanged**, topology-level VLM read-back (I4 owns any name-anchored variant) |
| `ged_sim`, `conn_f1` (`pipeline.py:56-57`) | topology | **unchanged**, topology-only for round-2 comparability; attribute agreement is `attr_precision/recall` |
| I7 `reverify`, `renetlist_exact` | — | `verify(source, renetlisted)` with the same contract |

---

## 4. Full design

### 4.1 Ownership and amendments

| Piece | Owner |
|---|---|
| Lexer, statement ledger, scopes, flatten, `write_spice`, frozen `topology_view`, `.asc` reader, `<object>` writer and reader decode, directives box writer, reverify CLI, xschem target | **I7** |
| Number semantics per dialect, canonical values incl. expressions, defaults, signature, pin-attached multiset, ref typing and allowed kinds, card normalization (C1/C2), attribute part of `verify`, levels and fields, display rule, S≡D, geometric visibility G1–G6, text metrics, Weave/ELK attribute handling, evidence X1–X10 | **I1** (this document) |
| `correspondence`/`verify` skeleton, fast path, name and port anchors, rails, bulk policy, `Verdict` | **I2** (I1 supplies labels and parts A/R/C) |
| Hierarchical pages, recognizer confidence | **I6** (I1 supplies `signature`, §4.6) |
| New-source sized test set, freeze, netgen tooling | **I8** |

**Amendments I1 makes to other designs** (to be agreed in the merge review; decisions in §12):

1. **I7 `params.py` (`I7_design.md:415`).** "`M`/`m` is milli in every dialect" is wrong for Spectre. The per-dialect
   table of §4.3 replaces it.
2. **I7 visible-policy row for MOS (`I7_design.md:526`).** "W, L (or nfin), nf, m≠1 must be visible" is replaced by
   "distinguish + legend" (§4.7), which keeps nfin.
3. **I7 attribute family (`I7_design.md:500`).** `n2s_p_<key>` stays the raw expression and is authoritative.
   - I1 adds `n2s_v_<key>`, the evaluated value, as a **checked cache**: on read, it is recomputed from the raw
     expression and the header scope.
   - A difference is a `StaleValue` error and makes `exact_full=False`, so the cache can never silently diverge.
   - Reason: A compares evaluated values. Consumers that cannot evaluate expressions need a literal: the Weave adapter,
     and literal-only symbol formats in I7's xschem writer. The cache saves re-implementing the evaluator in each of
     them, and the check keeps it honest.
4. **I7 `.func` (`I7_design.md:410`).** Revision 1 asked to keep `.function` as an opaque card. This revision
   **withdraws** that request and follows I7: rejected in the MVP. The 3 LTspice circuits carry `requires={'func'}` and
   are reported as a flagged subset (must-fix 10).
5. **I2 result schema (`I2_design.md:548`).** Keep `exact_strict`/`exact_nobulk` with their round-2 meaning, in
   addition to `exact_topo_*` (§3.2).

### 4.2 Data model

I1 builds on I7's IR:
- `Device`: `params_raw`, `params`, `mult`, `refs`, `letter`, `spiceprefix`, `src`, `blackbox`, `pin_names`;
- `Circuit`: `models`, `params`, `globals`, `options`, `sim_context`, `directives`, `subckts`, `hierarchy`, `ledger`,
  `dialect`.

I1 adds or fixes the following.

**`Device`**
- `dialect`, per statement.
- `kind_source ∈ {model_card, keyword, registry, part_table, heuristic}`.
  - `part_table` is a small table of known discrete parts, e.g. `2N3906`→pnp and `2N3904`→npn. P3 counts `2N3904` ×72
    in the LTspice set; the diodes `1N4148` ×25 and `1N5819` ×15 need no polarity, only the rule that a model token is
    never a number.
  - `heuristic` forces the model to be shown on the device and is reported (`kind_heuristic` count).
- `param_scope[key]`: the scope path in which the value was evaluated, e.g. `X1/` or `<top>`.
- `refs` is typed:
  - `{'ctrl': DevRef}` for F/H/W;
  - `{'l': [DevRef…], 'k': Canon}` for K (I7 kind `coupling`);
  - `{'v_nodes': [NetRef…], 'i_branches': [DevRef…]}` for B and E/G `VALUE`.
- `pin_params[role]`: pin-attached keys moved out of `params` (`ad pd nrd` on `d`, `as ps nrs` on `s`).

**`Canon`** (value object, `semantics.py`)
- `('num', Decimal)`;
- `('expr', text, value: Decimal | None, scope)`;
- `('src', {dc, ac: (mag, phase), tran: (FUNC, (Canon…))})`;
- `('id', text)`.

**Derived, not stored:** `attr_total(c)`, `ref_total(c)`, `ctx_items(c) -> (C1 Counter, C2 Counter)`,
`expr_items(c)`.

### 4.3 Numbers per dialect (`src/n2s/spice/numbers.py`, must-fix 4)

The dialect comes from the statement:
- `simulator lang=` switches;
- Spectre instance syntax `name (nodes) master k=v` (`_SPECTRE_RE`) sets `spectre` even without a `simulator` line,
  as `test_spectre_instance_syntax_sets_dialect_without_simulator_line` requires;
- ALIGN `.sp` is `hspice`;
- `.asc` values are `ltspice`;
- the default is `spice`.

`parse_number(tok, dialect)` receives it explicitly. No caller may omit it.

| Dialect | Case | `M` | `MEG` | Other |
|---|---|---|---|---|
| `spice`/`ngspice` | insensitive | milli | mega | `f p n u m k meg g t mil`; trailing unit letters ignored |
| `hspice` | insensitive | milli | mega | `x` = mega and `a` = atto must be confirmed by the ngspice oracle (`ngbehavior=hs`); until then a token with `x` is **rejected** in strict mode (ALIGN has none) |
| `ltspice` | insensitive | milli | mega | R-notation `4k7` is **rejected** until confirmed (none of the 54 circuits uses it, P3) |
| `spectre` | **sensitive** | **mega** | invalid (rejected) | `T G M K k _ % c m u n p f a` |

Rules that hold in every dialect:
- **Identifier positions are never numbers.** The element grammar decides: M/Q/D model tokens, F/H/W control tokens,
  X cell names. `2N3904` is a model.
- **Canonical value** is the exact `Decimal`. `270e-9 = 270n = 0.27u`; SPICE `1M` ≠ Spectre `1M`.
- **Display.**
  - Engineering notation with `{f,p,n,u,m,k,Meg,G,T}` and the mantissa in [1, 1000).
  - All digits of the literal are kept and nothing is rounded, so the displayed text parses back to the identical
    `Decimal` in SPICE dialect.
  - The legend footer states "values: SPICE units (m = 1e-3, Meg = 1e6)".
  - A drawing of a Spectre deck therefore shows `1Meg` for Spectre `1M`; the header records the source dialect.

### 4.4 Signatures, relations, cards, expressions (`src/n2s/semantics.py`)

**`signature(dev)`**
- Shape: `(kind, Canon(model), frozenset((key, Canon) for electrical keys))`. Pin-attached keys are excluded.
- Aliases per kind:
  - `r`/`resistance`→`value` (resistors);
  - `c`→`value` (capacitors);
  - `l`→`value` for inductors only (**not** the MOS `l`);
  - `mult` stays separate from `m`.
- Defaults are removed before comparison.

**Pin-attached keys** (`PIN_ATTACHED = {'d': ('ad','pd','nrd'), 's': ('as','ps','nrs')}`)
- They are stored on the incidence edge as part of the edge label.
- When d and s land on the same net, the collapsed edge (`graph.py:52-53` today) carries the **multiset** of the two
  pin records. So `ad=1p as=2p` ≡ `ad=2p as=1p` there, and ≠ `ad=1p as=1p` (should-fix 8;
  `test_drain_source_areas_on_one_net_compare_as_a_multiset`).
- A D/S swap without an area swap is detected on distinct nets (`test_drain_source_swap_without_swapping_areas_is_a_change`).

**Layout-only keys** (`ad as pd ps nrd nrs sa sb sd sca scb scc`, plus I8's PDK registry set) are verified. They may be
hidden on the page, where the device text ends in "(+k)".

**References and allowed kinds** (`REF_KINDS`)

| Element | Allowed reference | Dialects |
|---|---|---|
| F/H control | V source | spice, ngspice, hspice, ltspice |
| F/H control | any two-terminal instance (`probe=`) | spectre |
| W control | V source | all |
| K members | inductors (≥ 2, distinct) | all |
| B/E/G `I(x)` | V source | all |
| B/E/G `V(n)` | nets | all |

A missing reference or a disallowed kind is a parse error in strict mode (`UnsupportedNetlistError`, a `ValueError`;
`test_ctrl_reference_must_resolve_to_a_voltage_source`). On a drawing, the same condition is a `RefUnresolved` or
`RefWrongKind` issue (I7 reverify).

**Card items** (`ctx_items`)
- **C1 (parsed):**
  - `('param', qualified_name, Canon)`;
  - `('model', name, type, frozenset(params))`;
  - `('subckt', name, ports, body_signature)`;
  - `('global', net)`;
  - `('option', key, Canon)` for semantic keys (`scale`, `parhier`, `tnom`, `gmin`…; I7's whitelist);
  - `('temp', Canon)`;
  - `('ic'|'nodeset', net, Canon)`.
- **C2 (text):** analysis, output, `.meas`, `.control` and `.lib`/`.include` lines, after whitespace, case (per
  dialect) and continuation normalization.

**Expressions**
- Every value keeps `(raw text, evaluated value, scope)`.
- Evaluation follows I7's scope chain and dialect precedence.
- **Qualified names for scope collisions.** When the same `.param` name has different values in different scopes
  (F4: 2 ALIGN files), the flat drawing renames each scoped definition to `<name>__<scope>`, e.g. `_par0__INVERTER_1`.
  - Device expressions are rewritten the same way.
  - The rename is deterministic and collision-checked.
  - It keeps parametric dependence on a flat page (a `.step` on `_par0__INVERTER_1` still works) without needing the
    hierarchy.
  - Names without collisions keep their spelling.
  - The re-netlister (I7 `write_spice`) emits the qualified `.param` lines.
  - `expr_preserved` compares expressions modulo this documented renaming.

**`attr_diff(a, b, mapping)`** returns `[(part, where, expected, got)]`. It feeds `attr_mismatches`,
`attr_precision/recall` and I7's typed diff.

### 4.5 The verifier (`src/n2s/graph.py`, shared with I2; must-fix 6 and 7)

**Graph modes**

| Mode | Device node label | Net node label | Edge label |
|---|---|---|---|
| `topo`, `topo_nobulk` | round 2, unchanged (`kind` / `sub:<model>`) | `gnd`/`vdd`/`sig` | sorted role tuple |
| `full` (strict bulk only) | `(canon_name, kind, signature)` when bound; `(kind, signature)` for the unbound diagnostic | I2's anchor (the user-visible name) or `free`; **pseudo-nets** labelled `ctrl`, `kref`, `isense` | `(sorted roles, multiset of pin-attached records)` |

**Pseudo-nets keep the graph bipartite** (must-fix 7). A relation becomes a net-like node, never a device–device
edge:
- `('C', 'ctrl:Vsense')`, joined to the F/H by role `ctrl` and to `Vsense` by role `sense`;
- `('C', 'kref:L1')`, joined to the K device (role `k`) and to L1 (role `coupled`). K's coefficient is in K's signature.
- `I(Vx)` inside B/E/G expressions uses the same `ctrl:Vx` node, with role `isense`.

Pseudo-nets never match real nets, because their labels differ. `_node_cost_matrix`'s `bip` logic, the `('N', net)`
filter of the mapping, and the convention metrics are unaffected, since `topo` graphs contain no pseudo-nets
(`test_ctrl_relation_is_a_pseudo_net_and_graph_stays_bipartite`).

**`verify(ref, ext_or_drawn, policy) -> Verdict`** (I2's signature; I1 adds `attrs=True`, `cards=True`,
`visible=True`)

1. **Device bijection by canonical instance name.**
   - Baseline adapters, not the verifier, normalize producer prefixes (Weave `R`+name) and remove helper devices
     (`VSUPPLY_k`).
   - A duplicate, missing or extra name fails B.
2. **Fast path (I2).** It builds a *witness*: fixed-role pins bind nets, symmetric pins (MOS d/s, R/C/L) are oriented
   by propagation, and an unforced choice takes the straight orientation.
   - The witness is **checked** in O(pins): bijective device and net maps, every incidence matched, labels equal.
   - The fast path can return only "sound" (with a checked witness) or "undecided". It never returns False.
3. **Name-pinned VF2 decides** everything the fast path leaves undecided. It is VF2 isomorphism on the `full` graphs
   with name+signature device labels and anchored net labels. This is the reviewer's "simplest sound implementation".
   - Isomorphism (not subgraph matching) of the whole graphs is a **bijection on devices and on nets**. An extra
     device, an extra net with a pin, or a split or merged net fails.
   - Drawing objects that create no pin incidence (a floating wire or a free label) are I7 lint errors
     (`DanglingWireEnd`, `FreeTextNearWire`, `UnattachedPin`) and make `verified=False` through I2's completeness rule.
   - A timeout (`policy.timeout_s`, default 30 s) gives `verify_undecided=True`, which is never exact.
4. **A, R, C, S≡D** are checked on the bound pairs, the pseudo-nets and the header items.
5. **Unbound drawings.** If any device lacks a name, step 1 fails. The attribute-labelled **anonymous** VF2 then runs
   only as the diagnostic `exact_attr_unbound`, and `verify_level` is at most `topo`
   (`test_unnamed_drawing_never_reaches_full`).

**Measured cost (F2).**

| Circuit | Name-pinned VF2 | Round-2 anonymous VF2 (strict + nobulk) |
|---|---|---|
| `al_test_vga` (156 devices), agent_labels / ELK drawing | 1.27 s / 0.75 s | 907.9 s / 536.1 s (+ 578.9 s / 381.9 s for `iso_net_mapping`) |
| 50–63-device ALIGN circuits | 0.04–0.13 s | about 0.1–0.3 s |

The claim is "near-linear in practice on our benchmarks, measured". No complexity bound is claimed.

**`iso_net_mapping`** returns the bound `Verdict.mapping` (I2's identity-mapping test; convention metrics).

### 4.6 Hierarchical contract (defined now so I6 needs no second change; should-fix 7)

When N and F are both hierarchical (I6's collapsible blocks):

1. **Definitions.** Every `.subckt` used is compared by name with the full contract.
   - Ports compare by name and order.
   - Internal devices are name-bound.
   - Local `.param` and defaults are compared as C1 items in that scope.
2. **Instances.** Each X instance compares:
   - its cell name;
   - the port binding by declared port name;
   - the canonical instance-parameter overrides;
   - its `m`.

   The instance signature is `(subckt, cell, overrides, m)`.
3. **Top level.** It is verified flat, with X instances as devices.
4. **Mixed case.** A hierarchical F against a flat N is verified after flattening F with the same flattener. This is
   reported as `verify_level='full_flat'`, so a reader knows the hierarchy itself was not checked.

### 4.7 What the drawing must show, and how "visible" is checked (must-fix 2 and 3; should-fix 1)

**Stored layer (MVP).** Every electrical cell is I7's `<object>` with:
- `n2s_name`, `n2s_kind`, `n2s_model`;
- `n2s_p_<key>` (raw expression) and `n2s_v_<key>` (checked value cache);
- `n2s_ref_*`;
- `n2s_bulk`;
- `placeholders="1"`.

The visible label is generated from the same data. P2 shows that draw.io's own re-save keeps all of this.

**Display rule "distinguish + legend"** (`src/n2s/display.py`). Let G(k, m) be the devices of kind k and model m.

- **Legend.** `legend(k, m)` = the electrical keys whose canonical value (expression and value) is equal for **every**
  member of G(k, m), defaults included. It is shown once per group in a legend cell: `<model> (<kind>): k=v …`.
- **Device text.**
  - Line 1 is the instance name.
  - The following lines hold the remaining electrical tokens in canonical order (`model`, `w`, `l`, `nfin`, `nf`,
    `m`, `mult`, others), in lines of ≤ 16 characters.
  - "(+k)" is appended when k layout keys are hidden.
- **Model name.** It is shown on the device iff its kind has more than one model in the drawing, or
  `kind_source=heuristic`.
- **Values that are always on the device:** single-valued kinds (R C L V I E G F H B), including LTspice
  `Rser`/`Rpar`. F/H are shown as `2·I(Vsense)`.
- **Expressions** are shown as written (`nf=p1`, `{rb}`). Their definitions are in the directives box (header).
- **nfin is never dropped.** It is a key like any other: shown on the device where it varies (11/31 ALIGN circuits)
  and in the legend where it is constant.
- **Measured load (P4):** median 2 extra tokens / 11 characters per ALIGN device, against 5 / 30 for "show all";
  119/598 devices need no extra token.

**Checks** (`display.check_visible`; I7's `visible_consistent` calls it)
- **V1 completeness:** `parse(shown tokens) ⊕ legend(k, m)` equals the electrical part of the stored signature,
  expressions included.
- **V2 legend correctness:** every legend entry holds for every member of its group.
- **V3 distinguishability:** two same-kind devices with different signatures differ in (device text without name,
  legend line). This is a counter, implied by V1 and V2.
- **V4:** the "(+k)" count equals the number of hidden layout keys.
- **S≡D:** the visible text equals `render_text(stored data, policy)`. A hand-typed literal label that differs from the
  data gives `VisibleTextMismatch` and makes `exact_full=False`
  (`test_stored_data_must_match_visible_text`).

**Geometric visibility (G1–G6).** These are computed for every text box that carries an attribute: device text,
legend line, and the directives-box line for a `.param`.

| Check | Rule |
|---|---|
| **G1 not hidden** | The cell and every ancestor (layer, group) have `visible≠"0"`. The style has no `noLabel=1`, `fontColor` ∉ {`none`, `transparent`}, `textOpacity>0`, `opacity>0`. The HTML has no `display:none`/`visibility:hidden`/`color:transparent`. The cell is on page 1. |
| **G2 legible** | Effective font size ≥ 6 px. WCAG contrast ratio of `fontColor` against the effective background (`labelBackgroundColor`, else the cell fill under the text, else `mxGraphModel@background`, else white) ≥ 3:1. |
| **G3 box** | Text box from draw.io's label rules: `labelPosition`, `verticalLabelPosition`, `align`, `verticalAlign`, `spacing*`, `<mxPoint as="offset">`, and group-relative geometry. Width = max line length × 0.6 × font size; height = lines × 1.2 × font size. Vertical text (`horizontal=0`, rotation 90/270, LTspice `VTop`/`VBottom`) uses the swapped box. Any other rotation is **not assessed**, i.e. counted not visible. The estimator is calibrated in X7 against draw.io's own SVG export. |
| **G4 owned** | For a device text: d_own = distance(box, own symbol body) ≤ 40 px, and d_other − d_own ≥ 4 px, where d_other is the distance to the nearest *other* symbol body. Legend and header lines are owned by their cell. |
| **G5 collision-free** | The box overlaps no wire segment, no other symbol body and no other text box (1 px tolerance). |
| **G6 inside page** | With `page="1"`, the box lies inside the page. Pageless diagrams (our writer emits `page="0"`, `drawio.py:112`) pass trivially. |

`attr_visible` counts attributes whose text line passes G1–G6 **and** S≡D. `visible_full` requires all of them
(`test_hidden_styles_do_not_count_as_visible`, `test_text_moved_next_to_another_symbol_is_not_owned`).
- The G4 thresholds (40 px, 4 px) are pre-registered.
- F7 shows they are attainable: ANCHOR has 0 violations on AG-test and LTspice and 14 in one ALIGN drawing, with the
  10th-percentile ownership margin 15–30 px.
- The thresholds are not tuned after X6.

**Why this rule.**
- It cannot hide a real sizing knob: a varying key is on the device and a constant key is in the legend.
- It depends only on the netlist, never on the structure recognizer. This avoids the circularity the user raised
  about convention scores.

### 4.8 The file (with I7)

- **Directives box (header; must-fix 1).**
  - It is I7's `n2s_role="directives"` object. It holds every C1 and C2 item as one SPICE statement per line, in the
    circuit's dialect: `.param` (qualified names where needed), `.model`, undrawn `.subckt … .ends` bodies, `.global`,
    `.option`/`.temp`, `.ic`/`.nodeset`, K lines, `.lib`/`.include`, and analyses/outputs.
  - It also stores the same statements as data (`n2s_card_<i>`), so S≡D applies to it.
  - It is placed below the routed drawing, outside the routing grid.
  - On read it is re-parsed by I7's front end with its own ledger.
  - It is compared as C (`test_circuit_directives_are_carried_and_compared`, `test_header_edit_is_detected`).
- **Legend cell.** `n2s_role="legend"`, with one data attribute per `(model, key)`. It is not SPICE and is never fed to
  the parser.
- **Provenance.** I7's provenance header (`n2s_version`, source sha256, dialect, ledger summary) is not semantic.
- **The reader must accept:**
  - `<object>`/`<UserObject>` (P1/P2);
  - `label`, or `value` on the wrapper;
  - placeholders;
  - `<br>`/`<div>`/`&nbsp;` normalization;
  - edges whose `source/target` point to wrapper ids;
  - compressed diagrams;
  - layers and groups (visibility inheritance, relative geometry).

  The I1 tests use a `cell_index(root)` reference implementation (`test_I1_final_contract.py`).

### 4.9 Layout effects (`realize.py`, `render.py`, `annotate.py`, `metrics.py`)

- **Label boxes.** `_label_box` becomes multi-line:
  - width `max(7·len(line1), 6·max len(attr lines)) + 4`;
  - attribute lines in font size 10;
  - height `16 + 12·n_attr_lines`;
  - same side rules.

  `render.py` and `annotate.py` draw one text element per line.
- **Text blocks.** The legend and the directives box are text blocks outside the routing grid. Their area is
  `text_block_area`, excluded from `area_per_dev` and identical across methods.
- **Pitch.** The first `PITCH_LADDER` rung (`agent.py:230`) becomes
  `max(160, sym_w + 6 + text_w_p90 + 20) × (140 + 12·(lines_p90 − 1))`. This is uniform per drawing in the MVP; the
  full version uses per-column widths in CP-SAT.
- **Metrics.** `metrics.readability` adds `text_collisions` (G5), `own_violations` (G4), `hidden_text` (G1/G2) and
  `n_text_lines`.

### 4.10 Extraction, pipeline, selection

- **`extract`.**
  - It fills `model`, `params_raw`/`params` (re-evaluated in the header scope), `pin_params`, `refs`, and
    `kind_source='drawing'` from the wrapper data.
  - It records visible text and text boxes for S≡D and V.
  - Data without a symbol, or a symbol without data, is a lint error (I7).
- **`pipeline.evaluate`** calls `verify()` and writes the §3.2 fields.
- **`agent.score` and the ladder** use the gate of §3.4. ANCHOR writes every attribute itself, so a full-level failure
  is a serialization bug, and such a candidate is rejected like any unverified one.
- **Saved LLM intents** are replayed from `runs/*/artifacts/*.intent.json` `label_nets`. This needs no prompt and no
  API call, so it survives the `to_spice` change and the LTspice value import.

### 4.11 Interfaces

```python
# n2s/spice/numbers.py (I1)
parse_number(tok: str, dialect: str) -> Decimal | None         # None: not a number in this dialect
canon_number(tok: str, dialect: str) -> Canon                    # raises AmbiguousScale in strict mode ('x', '4k7')
format_eng(d: Decimal) -> str                                    # parse_number(format_eng(d), 'spice') == d
# n2s/semantics.py (I1)
PIN_ATTACHED, LAYOUT_KEYS, DEFAULTS, KEY_ALIASES, REF_KINDS
canon_params(dev) -> dict[str, Canon];  signature(dev) -> tuple;  pin_records(dev) -> dict[role, frozenset]
refs_canon(dev, mapping) -> dict;  ctx_items(c) -> tuple[Counter, Counter];  expr_items(c) -> Counter
attr_total(c) -> int;  ref_total(c) -> int;  attr_diff(a, b, mapping) -> list[tuple]
# n2s/graph.py (shared with I2)
circuit_graph(c, mode='topo'|'topo_nobulk'|'full', named=True) -> nx.Graph
topo_equivalent(a, b, mode='strict'|'nobulk') -> bool           # round-2 semantics, used for exact_strict/nobulk
verify(ref, drawn, policy=VerifyPolicy(attrs=True, cards=True, visible=True)) -> Verdict
equivalent(a, b, mode='strict', bind='interface', attrs=True, bind_devices=False) -> bool    # I2's API
# n2s/display.py (I1; consumed by I7 render_text / visible_consistent)
legend(c) -> dict[(kind, model), dict[key, Canon]];  shown_keys(c) -> dict[dev, list[key]]
check_visible(c, cells) -> list[Issue];  text_box(cell, style, geometry) -> tuple | None
# n2s/drawio.py (with I7)
cell_index(root) -> dict[id, (holder, mxCell)];  label_of(holder, cell) -> str;  effective_visibility(cell) -> bool
```

### 4.12 File-by-file changes

| File | Change |
|---|---|
| `src/n2s/spice/numbers.py` (new, I1) | dialect tables, `Decimal` canon, exact display, ambiguity rejection |
| `src/n2s/semantics.py` (new, I1) | `Canon` (incl. expressions), aliases, defaults, signature, pin records, `REF_KINDS`, `ctx_items` C1/C2, `attr_diff` |
| `src/n2s/display.py` (new, I1) | distinguish + legend, `check_visible`, G1–G6 and the text-box estimator |
| `src/n2s/graph.py` (with I2) | `full` mode, pseudo-nets, name+signature labels, `topo_equivalent`, A/R/C/S≡D parts of `verify`; `ged_similarity`/`connection_f1` stay `topo` |
| `src/n2s/netlist.py` (with I7) | `kind_source`, part table, per-statement dialect (Spectre syntax), typed refs and allowed kinds, `pin_params`, expressions with scope, qualified names on collision |
| `src/n2s/drawio.py` (with I7) | `n2s_v_*` cache, legend cell, directives data, `cell_index`, visibility inheritance, group geometry |
| `src/n2s/extract.py` | lines 166 and 184 replaced: attributes, refs, pin params, visible text and boxes |
| `src/n2s/realize.py`, `render.py`, `baselines/annotate.py` | multi-line boxes, text blocks outside the grid, pitch rung; `annotate` checks through I2's fast path |
| `src/n2s/metrics.py` | `text_collisions`, `own_violations`, `hidden_text`, `n_text_lines`, `text_block_area` |
| `src/n2s/pipeline.py` | §3.2 fields; `exact_strict`/`exact_nobulk` via `topo_equivalent` |
| `src/n2s/agent.py` | gate and hard term (§3.4); prompts use I7's frozen `topology_view` |
| `src/n2s/datasets.py` (with I7) | LTspice `SYMATTR Value/Value2/SpiceLine` and `TEXT !` via I7's `read_asc`; `requires` flags (`K`, `func`); ALIGN `dialect='hspice'`; AG documented attribute-free |
| `src/n2s/baselines/weave.py` | true values, no fabricated ctrl (raise), `Value/Value2/SpiceLine` and `WINDOW` read-back, helper removal, per-key survival counters, polarity-adapted variant |
| `src/n2s/baselines/elk.py` | the same text formatter; node sizes include text boxes |
| `scripts/run_bench.py`, `scripts/rescore.py` | schema 3, `--text-policy {topology,dl}`, intent replay |
| `scripts/analyze_v2.py`, `scripts/paper_stats.py` | level-explicit columns (`exact_strict` printed as "topology-exact") |
| `scripts/export_outputs_v2.py`, `scripts/make_gallery.py` | publish the original input plus `write_spice(c)`, never the prompt view |
| `scripts/i1_mutate.py`, `scripts/i1_oracle.py`, `scripts/i1_textcal.py` (new) | drawing-side mutants and benign edits; ngspice dump oracle; draw.io SVG calibration of G3 |
| `paper/sections/*.tex` | §8 relabelling |
| `tests/round3/test_I1_final_contract.py` | new (this stage) |

---

## 5. Minimum viable version (method by the 10-28 freeze, evidence by 11-08)

**Phase A — method code, merged by 10-28.** Merge order: I7 front end and object writer → I2 correspondence → I1.

| # | Work | Days |
|---|---|---|
| A1 | `numbers.py` (4 dialects, Spectre syntax detection), `semantics.py` (Canon with expressions, signature, pin multiset, `REF_KINDS`, C1/C2), GUARD tests | 2.0 |
| A2 | Verifier parts on I2's `correspondence`: `full` graphs, pseudo-nets, name+signature labels, A/R/C/S≡D, levels and N/A, call sites (score, ladder, `fair_render`, `evaluate`) | 2.0 |
| A3 | Front-end deltas the contract needs on top of I7: scoped evaluation with expression retention and qualified names, X `params:`, X-level `m`, HSPICE R/C model form, E/G `VALUE` reject, BJT part table and `kind_source`, ref resolution, LTspice `SYMATTR` import and `requires` flags | 2.0 |
| A4 | Emission and visibility: `n2s_v` cache, distinguish + legend, directives-box content, G1–G6 and estimator, text metrics and hard term, multi-line boxes, pitch rung | 3.0 |
| A5 | Weave adapter (true values, no fabricated ctrl, `Value/Value2/SpiceLine/WINDOW` back, per-key survival, polarity-adapted variant); ELK formatter and node sizes | 1.0 |

Phase A total: **10.0 days.**

**Phase B — evidence, 10-28 → 11-08. No method change.**

| # | Work | Days |
|---|---|---|
| B1 | X1 drawing-side mutants and benign edits (incl. draw.io re-save, Edit-Data wrap) and X7 SVG calibration | 1.5 |
| B2 | X2–X4 ngspice oracle harness (from P6), Weave `verify.js` conformance (from F8) | 1.0 |
| B3 | Re-runs with no LLM calls (attended part): ALIGN 33 + LTspice 54 × {Rules-BoNL, ANCHOR intent replay, ELK, Weave adapted/native} × {topology, D+L} | 0.5 |
| B4 | Tables, paper relabelling (§8) | 1.0 |

Phase B total: **4.0 days.**

**MVP total: 14 person-days.**
- **If I7's front end slips,** I1 must also build the tokenizer, ledger and object reader decode: +4 days. The deadline
  then forces the cut line below.
- **Cut line (11 days):**
  - drop A5's polarity-adapted Weave variant (report Weave native only);
  - drop the G2 contrast rule (keep G1, G3–G6);
  - drop the X7 calibration (report the estimator as uncalibrated);
  - limit B3 to the ALIGN core 21 + LTspice core 46.
- **Compute.**
  - Round-2 wall on ALIGN was dominated by `al_test_vga` (5,357–5,669 s per method). Of that, about 1,487 s per
    `evaluate()` is anonymous VF2 (F2), which the name-pinned check reduces to about 1.3 s.
  - Expect roughly 4–6 h serial per policy for the 4 no-LLM method variants on ALIGN + LTspice, i.e. under 2 h wall
    when parallelized on the server.
  - Text boxes may lengthen routing (risk 1). Run ALIGN first as the canary.

**Deferred to the full version (about +10 days):**
- hierarchical pages with the §4.6 contract (I6);
- per-column pitch and text-aware CP-SAT widths;
- dashed control/coupling connectors (read as `n2s=ctrl`, never wires);
- incremental re-netlist / ECO (I7);
- netgen property LVS (I8);
- an nfin oracle (BSIM-CMG/OSDI or netgen);
- a Spectre writer;
- the `full` display policy in the main tables;
- the human readability study on value-carrying drawings (I4).

---

## 6. Baseline fairness under the new rules

### 6.1 Weave

**Facts**
- Weave writes `SYMATTR Value/Value2` from its own parse (`core.js:1216-1220`). It keeps:
  - R/C/L/V/I/D value tails, E/G gains, F/H `ctrl gain`, X parameters;
  - directives, as `TEXT !`.
- It drops every M/Q `k=v` and guesses polarity (P5).
- `verify.js` compares pin partitions only (F8).

**Input**
- Weave receives `write_spice(c)` in LTspice dialect: true values, source specifications, gains, F/H control and model
  names.
- An F/H without a control **raises** instead of being given `V1` (`test_weave_adapter_never_fabricates_a_controlling_source`).
- Helper rail sources stay and are removed before verification.
- Unsupported kinds still raise (`weave.py:176`), but no ALIGN circuit reaches that line. `datasets.align` skips
  circuits with subckt devices (`datasets.py:81`), and the 33 ALIGN IRs contain only nmos 269, pmos 298, res 12 and
  cap 19 (checked, `final/weavechk.sh`).
- Weave produced all 33 ALIGN drawings. The 3 that are not exact are:
  - `al_switched_capacitor_filter` and `al_telescopic_ota_guard_ring`, where the adapter merges distinct ground-named
    nets into `0` (`weave.py:143-147`; I7 Q8; fixed with I2/I7);
  - `al_test_vga`.

  The reviewer's "subckt raise explains 30/33" does not hold.

**Read-back**
- `asc_to_schematic` keeps `Value`, `Value2`, `SpiceLine` and the `WINDOW` lines.
- Text geometry for G3–G5 comes from explicit `WINDOW` lines. Weave writes them for some rotated symbols
  (`core.js:1203-1208`).
- Without a `WINDOW` line, LTspice places text by the default window of the symbol's `.asy` file. That file is not on
  the server: Weave's `symbols.json` holds only `pins`, `ord` and `bbox` (checked, 5,093 symbols).
- For such texts, Weave's (and the human `.asc`'s) `visible_full` is reported as **not assessed**, never as failed,
  until the `.asy` defaults are available (decision 8, LTspice install).
- The F7 Weave numbers are our re-rendering and are **not** used.

**Variants**
- **Weave-native** (appendix): polarity errors are counted.
- **Weave-adapted** (main tables): a documented `nmos*↔pmos*` relabel where the IR polarity differs. It is
  geometry-neutral, because the pin coordinates are identical in `symbols.json`.

**Reported per key:** survival of each attribute key (value, dc, ac, gain, ctrl, model, w, l, nf, nfin, m). Weave
fails A on every sized MOS. This is a property of its native output format, not of its layout, and the paper says so.

### 6.2 Other methods

| Method | Rule |
|---|---|
| ELK | Our writer, i.e. the same data layer, legend and directives box. Node sizes include the text boxes. The F7 baseline (240 text-over-wire cases on ALIGN) is what text-aware sizing must remove. |
| Rules / Rules-BoN / Rules-BoNL / ANCHOR | Same writer and display rule. ANCHOR is replayed from saved `label_nets`; no new LLM calls. |
| LLM-direct, EEschematic | Their saved outputs came from the lossy prompt view. `exact_full` is reported "N/A — attributes withheld from the input", not as a failure. If they are re-run (API calls needed), they get `write_spice(c)` and every level. |
| Human LTspice drawings | No longer a self-referential positive control. The reference IR is cross-checked against Weave's independent reader (F8: 53/54 partitions agree), and `Value` strings against Weave's `parseAsc`. The human `.asc` is verified like any `.asc`; its visibility uses `WINDOW` geometry. |
| Port labels (`annotate.fair_render`) | Every added label is accepted only through I2's anchored check with attributes unchanged. A wrong-net label is rejected. |

---

## 7. Experiments

**Pre-registration.** All operators, thresholds (G2 3:1, G4 40/4 px, G2 6 px), sample sizes and seeds are written to
`refine-logs/round3/I1_prereg.md` before any run (I8's freeze).

**Statistics**
- Rates: exact Clopper–Pearson 95 % CIs, plus a 10k cluster bootstrap by circuit, because mutants of one circuit are
  correlated.
- Paired metrics: Wilcoxon signed-rank with Holm correction; median paired deltas with 10k bootstrap CIs.

### X1 — Drawing-side mutation study (soundness and completeness of the file check; must-fix 9)

**Corpus.** Every emitted drawing of ANCHOR, Rules-BoNL, ELK and Weave-adapted on ALIGN 33 and LTspice core 46. The 8
flagged LTspice circuits are reported separately.

**Semantic mutants** (must be rejected; expected verdict in brackets). About 20 per drawing, stratified:

| Operator | Expected verdict |
|---|---|
| M1 swap complete device texts and data between same-kind devices | `exact_full=False` (B) |
| M2a visible value edited | S≡D fails |
| M2b stored value edited | A fails (with placeholders the text follows the data), or S≡D fails (literal label) |
| M2c both edited | A fails |
| M3 attribute text moved next to the neighbouring symbol (offset) | `visible_full=False`, G4 |
| M4 hidden style (`noLabel`, `fontColor=none`, `textOpacity=0`, `fontSize≤5`, `visible=0`, hidden layer, contrast < 3:1) | G1/G2 |
| M5 object data ≠ visible text (literal label) | S≡D |
| M6 wire end reattached to another pin | T |
| M7 header edit (`.param` value, `.model` param, K coefficient, delete an analysis line) | C1/C2 |
| M8 `n2s_ref_ctrl` retargeted (with its visible text) | R |
| M9 device duplicated by copy/paste | B, lint |
| M10 `n2s_v` cache edited without its expression | `StaleValue` |

**Benign edits** (must be accepted):

| Edit | Expected |
|---|---|
| B1 draw.io desktop re-save (headless) | same verdict |
| B2 Edit-Data wrap into `UserObject` | same |
| B3 label HTML rewritten as `<div>`/`<br>`/`&nbsp;`/`<span style>` | same |
| B4 text box moved by less than the G4 margin | same |
| B5 font family change; size ≥ 6 px | same |
| B6 whole-drawing translation | same |
| B7 layer reorder | same |
| B8 compressed save | same |
| B9 symbol moved with its wire endpoints | same |

**Measures:**
- false accepts per operator (target 0, reported with the CP upper bound ≈ 3/N);
- false rejects per benign edit (target 0);
- the same mutants judged by the round-2 check and by Weave `verify.js` (Weave drawings only).

### X2 — Front-end sensitivity on raw input text (independent oracle; must-fix 9's "true by construction" caveat)

Raw-token mutants are applied to the input text, never through our IR. There are 40 per circuit, stratified:
- numeric ×2/×10/÷10;
- `Meg↔M`, and Spectre `M↔m`;
- model swap;
- delete a `k=v`;
- add `m=2`;
- X-instance parameter or scoped `.param` change;
- `.model` parameter change;
- F/H retarget;
- K member or coefficient change;
- source change;
- D↔S without the area swap;
- E/G control-pin swap.

**Oracle verdict.** ngspice-41 `listing e` + `show`, with `ngbehavior=hsa` (ALIGN) or `lta` (LTspice) and surrogate
model cards that only let the deck load. The verdict is "changed" vs "same".
- nfin (rejected by BSIM4, P6) is reported separately (decision 11).

**Reporting.** Reported as **parser sensitivity**: does a semantic change reach the IR? This is not verifier
soundness, which X1 covers. Every disagreement is root-caused.

**Completeness rewrites** (oracle must say "same"; we must say equivalent):
- `1k↔1000↔1e3`;
- key and name case in insensitive dialects;
- `k=v` order;
- explicit defaults;
- `.param` indirection;
- D↔S with areas swapped;
- R/C/L end swap;
- Spectre `r=1M` ↔ SPICE `1Meg`.

### X3 — Reference-IR conformance (shared harness with I7's E2)

- **ALIGN.** Our flattened IR vs ngspice's expanded listing: instance set, node incidence, resolved w/l/nf/m/value.
  Target: the 106 non-literal values → 0 mangled (F4); 100 % agreement where ngspice accepts the deck.
- **LTspice.** Our IR vs Weave `verify.js` (current 53/54, F8) and `parseAsc` `Value` strings.
- **Independent netlisters.** LTspice itself is not installed on the hub. PyLTSpice/spicelib, wine, xschem and netgen
  are absent on the server (F9). LTspice `-netlist` on the Windows hub is decision 8.

### X4 — EDA round trip with independent readers

- **Re-netlisted decks.** Each drawing goes through `extract` → `write_spice` → ngspice dump B, compared with dump A
  of the raw input under name binding. Target: 100 % where ngspice accepts.
- **Simulation agreement** on the LTspice core subset ngspice can run: `.op` and `.ac` at 20 log points, relative
  1e-6 / absolute 1e-9. Report k/46 and every exclusion reason (LTspice-only syntax, `Rser=`, standard part models).
- **Native target (I7).** The `.sch` netlisted by **xschem's own netlister** and compared with N by `verify()`. This
  is the only path that supports "continuable in an EDA flow" (decision 8).

### X5 — Attribute coverage of the deliverable

Per method × set:
- `exact_strict` (topology), `verified`, `exact_full`, `visible_full`;
- `attr_preserved/shown/visible`, `ref_preserved`, `ctx_preserved`, `tb_preserved`, `expr_preserved`;
- `kind_heuristic`, `weave_polarity_errors`.

AG: attribute columns "—". Expected: ANCHOR, Rules-BoNL and ELK 100 % `exact_full` on ALIGN and LTspice core;
Weave-adapted `exact_full` only on circuits without sized MOS.

### X6 — Readability cost of showing values

- **Design.** Paired drawings under the `topology` and `D+L` policies (and `full` in the appendix), for every method,
  on ALIGN 33 (and core 21) and LTspice 54.
- **Measures:** crossings, bends, wirelength, `area_per_dev` (text blocks excluded), `text_block_area`,
  `text_collisions`, `own_violations`, ladder rung, runtime, `exact_full` (must be 100 % for ANCHOR and the Rules
  controls), `visible_full`.
- **Cross-method claims** (ANCHOR vs Weave/ELK) are redone on `D+L` drawings, never reused from round 2. The cost is
  reported even if it erodes the crossing gains.

### X7 — Text-geometry estimator calibration

- Every emitted file is exported by draw.io desktop to SVG (headless, pinned AppImage). The exported text extents per
  cell are compared with G3's box.
- **Target:** ≥ 99 % of boxes contain the exported extent within ±4 px.
- **On failure:** the estimator constant is fixed once and the run is repeated. This is pre-registered as the only
  allowed adjustment.

### X8 — Verification runtime

- Name-pinned vs anonymous VF2 per `evaluate()` on all ALIGN drawings (F2 extended) and the AG L tier (F10).
- End-to-end wall per method on ALIGN before and after.
- The claim is limited to what is measured: large symmetric designs (156 devices).

### X9 — Regression and continuity

- `exact_strict` reproduces every round-2 verdict on all saved drawings.
- AG renders are byte-identical under I1 alone: no attributes means no new text. I2's changes are attributed to I2.
- No-LLM methods under `topology` reproduce the round-2 geometry where CP-SAT is deterministic.

### X10 — Parser fidelity counts

Before → after:
- ALIGN non-literal values 106 (16 empty, 12 model-as-value, 78 identifiers) → 0 mangled, 78 kept as expressions with
  values;
- scoped collisions 2 files → qualified names;
- X `params:`, X-level `m`, E `VALUE`;
- heuristic polarity;
- LTspice imported Value 449, Value2 19, SpiceLine 10, CCCS controls 4, K 9 lines, `.param` 7, `.function` 4 (flagged).

---

## 8. Paper claims

### 8.1 Allowed after the fix and the re-runs (numbers from X1–X8)

- "Every emitted draw.io file is re-read and checked against the complete parsed input: device kinds and terminals,
  bound by instance name, with ports and named nets bound by name; model names; element values and source
  specifications; sizes and multiplicity (W, L, nf, nfin, m); controlled-source gains and controlling elements;
  inductor couplings; and parameter, model and analysis cards. Values are compared exactly after per-dialect unit
  normalization; parametric values by their evaluated value, with the expression kept."
- "The check is attributed structural equivalence. It does no series/parallel reduction, uses no tolerances on
  literals, and compares model names as identifiers. It is not LVS."
- "On N drawing-side mutants (text swaps, value edits, hidden or displaced text, header edits, rewired pins) the check
  has x false accepts (95 % CI upper bound …) and 0 false rejects on M benign edits, including draw.io's own re-save
  and Edit-Data wrapping. The topology check of round 2 accepts y %."
- "Every attribute is stored in the file and, under a pre-registered geometric rule, visible on its device or in a
  per-model legend; showing them costs Δ crossings / Δ area (median, CI)."
- "Re-netlisting a drawing reproduces the input as ngspice reads it on k of K decks; simulation agrees on k′ of 46
  LTspice circuits." The xschem claim only if I7's xschem path lands.
- "Name-bound verification takes 1.3 s on the largest (156-device) design, where an anonymous isomorphism check took
  696 s." This is a measured implementation fact, not a method contribution.

### 8.2 Must be stated as limits

- AnalogGenie inputs (all 372 AG-dev/AG-test/anonymized inputs) carry no attributes. On them only topology and
  bindings are checked, and `exact_full` is N/A.
- The parameter-carrying evidence is ALIGN 33 and LTspice core 46. The 8 LTspice circuits with K or `.function`
  depend on I7 and are reported separately. A sized new-source set comes from I8.
- Model names are compared as identifiers, plus `.model` contents; device physics is not compared. PDK (ASAP7)
  simulation equivalence is not shown. nfin is not oracle-checked unless decision 11 says so.
- The draw.io extractor is ours. Independence comes from ngspice (decks), Weave `verify.js` (the LTspice reference),
  draw.io's SVG export (text geometry) and, if it lands, xschem's netlister. "Independently verified" is used only for
  the xschem path.
- For ANCHOR's own output, attribute preservation holds by construction, because the writer has the IR. The contract
  matters for edited and third-party files. It is a **corrected contract, not a novelty**.
- The geometric visibility rule is a proxy. It cannot rule out that a reader misattributes a label in a dense layout
  (human study, I4).
- The LLM saw a topology-only prompt view; its role stays label selection.

### 8.3 Must be withdrawn or relabelled ("topology-exact" for every round-2 number)

**Round-2 LaTeX**
- `abstract.tex:4` ("both verified and readable") and `:10-11` ("every \sys{} drawing is exact"; "verified Weave tool");
- `intro.tex:10, 22, 38-39` ("every output is verified … drawn exactly");
- `method.tex:15-17, 85`;
- `setup.tex:25, 37`;
- `experiments.tex:3-5, 47, 65-67, 159-160, 177-178` ("Correctness does not depend on the LLM … 100 % exact"), `182`;
- `results.tex:4-6, 29-30, 47, 84-85`;
- `conclusion.tex:5-6`;
- `related.tex:26`.

**Revised PDF.** Edits start from `paper/ANCHOR_DAC2027_Revised.pdf`, which already says "topology check". Its title
word "Verified" stays only if `exact_full` and X1 land (decision 9).

**New statements required**
- The round-2 LTspice results were computed with 449 values, 4 CCCS controls, 9 K lines (5 circuits), 7 `.param` and
  4 `.function` lines removed.
- The round-2 Weave inputs used placeholder values. For the 4 LTspice CCCS devices (2 circuits) they also used a
  fabricated controlling source `V1` (`weave.py:171`).
- The published round-2 "input" netlists (`examples/all_outputs_round2/netlists/**`) are lossy prompt views.

---

## 9. Risks

1. **Readability cost.** Multi-line text and text blocks enlarge blocked cells, so routing may be worse and slower,
   and the ladder may climb.
   - Mitigations: distinguish + legend (median 11 characters), text blocks outside the grid, font size 10, the pitch
     rung, and the hard term for collisions and ownership.
   - The cost is reported (X6). ALIGN runs first as a canary.
2. **Visibility rule false rejects.** The text-box estimator may misplace boxes. Mitigations: X7 calibration and
   rotated cells counted not visible. A benign edit that fails V is a false reject and counts in X1.
3. **Normalization pitfalls.**
   - Spectre `M`, HSPICE `x`, LTspice R-notation;
   - model tokens that look like numbers;
   - `mult` vs `m`; defaults;
   - expression equality;
   - qualified names.

   Guards: per-dialect GUARDs, rejection of ambiguous tokens, X2's completeness rewrites.
4. **Name binding needs stable names.** Flattening separators and `_uniquify_names` must be identical on both sides.
   LLM-written drawings with wrong names fail, correctly; the unbound diagnostic must never mask that.
5. **Oracle gaps.** ngspice's HSPICE/LTspice modes are partial and nfin is unsupported. Every X2/X3 disagreement is
   triaged and listed.
6. **Freeze collision.** If Phase A misses 10-28, the round-3 method ships without I1. The paper must then say
   "topology check" throughout (I8 rule).
7. **Weave becomes strong on LTspice.** Weave carries values natively, so on circuits without sized MOS it may reach
   `exact_full`. This is fair and is reported.
8. **Merge conflicts** in `netlist.py`, `drawio.py`, `extract.py`, `graph.py` and `datasets.py`. Order: I7 → I2 → I1.
   I2's API freeze on 10-23 is a hard dependency.
9. **Scope creep into I7** (`.function`, behavioural sources, K drawing). The MVP flags those circuits instead of
   waiting.
10. **Credibility cost of relabelling.** Every round-2 "exact" becomes "topology-exact". The paper must present I1 as a
    corrected contract.

---

## 10. Effort

| Part | Person-days |
|---|---|
| Phase A (method, by 10-28) | 10.0 |
| Phase B (evidence and paper, by 11-08) | 4.0 |
| **MVP total (I1-owned)** | **14** |
| If I7's front-end pieces slip and I1 builds them | +4 |
| Cut line (§5) | 11 |
| Full version (§5 deferred list) | +10 |

---

## 11. Dependencies

| Issue | Dependency |
|---|---|
| **I7** (hard, first) | strict front end (ledger, dialect per statement, scopes, flatten); `write_spice` and frozen `topology_view`; `<object>` writer and reader decode; directives-box writer; `read_asc`; reverify; xschem target. Amendments 1–4 of §4.1. |
| **I2** (hard, API by 10-23) | `correspondence`/`verify`/`Verdict`, fast path with checked witness, name/port anchors, bulk policy, completeness rule. I1 adds labels and parts A/R/C/S≡D/V. Amendment 5 (keep `exact_strict`). |
| **I6** | hierarchical contract §4.6; I1 offers `signature()` to break three-way diff-pair conflicts (should-fix 5): a pair must have equal `(model, w, l, nf, nfin, m)`; mirror ratios come from `w·m·nf`. Only where attributes exist; AG unchanged. |
| **I8** | freeze date; sized new-source set replacing any synthetic "AG-sized" set (if one is kept, sizes must be equal within graph-automorphism orbits and sampled from ALIGN's empirical distribution); netgen tooling |
| **I4** | VLM read-back/preference and the human study on `D+L` drawings for ALIGN/LTspice (decision 10) |
| **I3 / I5** | label-control and ablation results on ALIGN/LTspice re-run under `D+L`; AG results unaffected |

---

## 12. Decisions that need the user

1. **Result schema.** Keep `exact_strict`/`exact_nobulk` with their unchanged round-2 meaning, next to the new
   `exact_full` (I1 recommends; review must-fix 5). The alternative is I2's "stop emitting" (I2 decision 2).
2. **Numbers per dialect.** Spectre `M` = mega, overriding I7's "milli in every dialect" guard.
3. **Display rule.** "Distinguish + legend" as the deliverable default, replacing I7's fixed MOS row.
4. **Expressions.** Show expressions with the `.param` in the header, use qualified names for scope collisions, and
   store a checked evaluated-value cache (`n2s_v_*`). This amends I7's "resolved values are never stored".
5. **Selection gate.** `verified ∧ exact_full≠False` as the hard gate. Ownership and collisions as hard-term penalties
   (recommended). The stricter alternative also requires `visible_full` in the ladder, at the risk of extra rungs on
   dense ALIGN designs.
6. **LTspice scope.** Report the core 46. The 8 K/`.function` circuits form a flagged subset until I7 supports them.
   `.function` stays rejected in the MVP.
7. **Weave in the main table.** Polarity-adapted (documented relabel), with native in the appendix — or the reverse.
8. **Independent netlister** for "continuable in EDA flows":
   - xschem via I7 (about 12 MB conda download, needs approval);
   - and/or LTspice on the Windows hub (download from analog.com, needs approval) for an `-netlist` cross-check of the
     LTspice reference. Its `.asy` files would also give the default text windows needed to assess the visibility of
     Weave's and the human `.asc` drawings (§6.1).

   Without either, the claim is limited to ngspice-checked decks.
9. **Paper title.** Keep "Verified" only with `exact_full` and X1 results; otherwise rename.
10. **Re-evaluation budget.** VLM read-back and preference on the `D+L` drawings of ALIGN + LTspice need about 1.5k API
    calls. Otherwise readability claims on those sets are restricted to topology-policy drawings. AG is unaffected.
11. **nfin oracle.** Surrogate translation for ngspice, or netgen via I8 (download), or report nfin as oracle-uncovered.
12. **Freeze.** Confirm 10-28 with Phase A inside it, or take the 11-day cut line.

---

## 13. Effort/benefit note on runtime (for I6)

- The name-pinned check removes about 1,487 s per `evaluate()` on `al_test_vga`, plus the ladder and `fair_render`
  calls. It should bring that circuit's wall time from 5,357–5,669 s down substantially; X8 measures by how much.
- For the 26–45-device AG tier, verification is 0.05 % of the wall time (F10), so I1 does not address I6's runtime
  concern there.

---

## 14. Response to the review

### Must-fix items

| # | Reviewer must-fix | Resolution |
|---|---|---|
| 1 | Circuit-level content is missing from the file; X4 is circular | Part **C** (§3.1): C1 parsed cards (`.param` qualified, `.model`, undrawn `.subckt`, `.global`, semantic `.option`/`.temp`, `.ic`/`.nodeset`) compared by value; C2 (analyses, outputs, `.meas`, `.control`, `.lib`/`.include`) compared as normalized text. Both are carried in the directives box with stored data (§4.8), so X4 re-netlists from the file alone. Facts re-checked: LTspice analyses 53/54, `.param` 4, `.function` 3, K 5 circuits (F9, P3); ALIGN `comparator1.sp` `_par0` scoped at lines 5, 11, 31 (F4). Tests: `test_circuit_directives_are_carried_and_compared`, `test_header_edit_is_detected`. |
| 2 | The MVP reader must handle wrappers; attributes need a stored layer in the MVP | The `<object>` stored layer, wrapper/`UserObject` reading, placeholders and HTML normalization are all in Phase A (A4, with I7). S≡D is part of `exact_full`. Tests: `test_edit_data_wrap_is_benign`, `test_stored_data_must_match_visible_text`, `test_benign_label_html_rewrite`; revision-1 `test_object_wrapped_cells_are_read`. |
| 3 | "Visibly" must be geometric | G1–G6 (§4.7): style, layer, contrast, size, ownership (d_own ≤ 40 px, margin ≥ 4 px), collisions, page. `attr_visible` counts only passing lines; `visible_full`. F6 shows that today all hidden variants verify; F7 gives baselines. Tests: `test_hidden_styles_do_not_count_as_visible` ×5, `test_text_moved_next_to_another_symbol_is_not_owned`. |
| 4 | Dialect-aware numbers | §4.3. The dialect comes from statement syntax, including Spectre instance syntax without a `simulator` line (F1 confirms `r=1M` is parsed with `_SPECTRE_RE`). `parse_number` requires the dialect. Tests: revision-1 Spectre tests, `test_spectre_instance_syntax_sets_dialect_without_simulator_line`. |
| 5 | Do not redefine `exact_strict`/`exact_nobulk` | Kept unchanged (§3.2). New `exact_full` is strict-only and `None` when `attr_total+ref_total+ctx_total == 0`. Counted: 10 scripts, 30 occurrences. Tests: `test_exact_strict_keeps_round2_topology_meaning`, `test_exact_full_is_na_without_attributes`, `test_full_level_is_strict_bulk_only`. |
| 6 | The fast path is underspecified; "O(pins), no VF2" is wrong | §4.5. The fast path only builds and checks a witness ("sound" or "undecided", never False). Name-pinned VF2 isomorphism decides, which is a bijection on devices and nets. The unbound fallback is a diagnostic only. Measured: 1.27 s vs 695.6 s strict (1,486.8 s for all three anonymous calls of one `evaluate()`) (F2). The O(pins) claim is withdrawn. Test: `test_unnamed_drawing_never_reaches_full`. |
| 7 | Keep the graph bipartite for controlled sources; fix `weave.py:171` | Pseudo-net nodes `ctrl:`/`kref:` with roles `ctrl`/`sense`/`k`/`coupled`/`isense`; `REF_KINDS` checks; the Weave adapter raises instead of fabricating `V1`. Tests: `test_ctrl_relation_is_a_pseudo_net_and_graph_stays_bipartite`, `test_ctrl_reference_must_resolve_to_a_voltage_source` ×2, `test_weave_adapter_never_fabricates_a_controlling_source`. |
| 8 | Preserve parametric expressions | `Canon ('expr', text, value, scope)`. A compares values; `expr_preserved` (part of `exact_full`) compares the expression; the display shows the expression with its `.param` in the header; qualified names handle the 2 scope-collision files; `n2s_v_*` is a checked cache. F4 sizes the problem: 78 identifier values in 8 ALIGN circuits. Tests: `test_parametric_expression_is_kept_and_its_definition_is_in_the_file`, `test_scoped_param_flatten_keeps_expression_and_per_scope_value`. |
| 9 | Redesign the mutation study | X1 is now drawing-side: M1–M10 semantic mutants and B1–B9 benign edits. The raw-text study (X2) is relabelled "front-end sensitivity" and judged by ngspice. |
| 10 | Scope the LTspice claims; break the reader circularity | Core 46 circuits; the 8 K/`.function` circuits flagged (`requires`) and reported separately (F9). The reference IR is cross-checked by Weave `verify.js`: 53/54 partitions agree, and the GUARD test passes. The `Value` cross-check uses `parseAsc`. LTspice `-netlist` is decision 8. Test: `test_ltspice_k_and_function_circuits_are_flagged`. |

### Should-fix items

| Item | Resolution |
|---|---|
| Display policy keeps nfin | Distinguish + legend (§4.7). nfin is shown where it varies and in the legend where it is constant. |
| Secondary metrics | `ged_sim`/`conn_f1` stay topology-only. `attr_precision/recall` are separate. `evals.py:39` stays topology-level and is documented (§3.4; `test_secondary_metrics_stay_topological`). |
| Weave measured, not asserted | Per-key survival reported. `WINDOW` geometry for visibility, or "not assessed" (§6.1). Checked: the 30/33 is **not** caused by `weave.py:176`. No ALIGN IR contains a subckt device; 2 of the 3 non-exact Weave drawings come from the adapter's ground merging (`weave.py:143-147`), the third is `al_test_vga`. |
| Parser defects now | X `params:`, E `VALUE`, BJT part table plus `kind_source`, HSPICE R/C model form, `k= v` (A3). Tests: `test_x_params_keyword_is_not_a_pin`, `test_behavioural_source_is_rejected_or_kept_never_dropped`, `test_bjt_polarity_is_not_guessed_silently`. |
| Parameters and the recognizer | `signature()` offered to I6 to resolve three-way pair conflicts. "AG-sized" is dropped in favour of I8's set; if one is kept, sizes are orbit-equal and drawn from ALIGN's distribution (§11). |
| Factual errors and runtime budget | "ALIGN up to 500 devices" is corrected: the maximum `n_dev` in `A3_align` is 156 (F3). Where the time goes is measured (F2, F10), and the budget is based on it (§5). |
| Hierarchy | Contract defined (§4.6). |
| Drain/source areas | Multiset on the collapsed edge (§4.4). F5 shows no current benchmark is affected. Test: `test_drain_source_areas_on_one_net_compare_as_a_multiset`. |

### Residual attacks

| Attack | Answer |
|---|---|
| Writer and reader share a grammar | The verdicts that support claims use independent readers: ngspice dumps for decks (X2, X4), Weave `verify.js` for the LTspice reference (F8), draw.io's SVG export for text geometry (X7), xschem's netlister for the native target (X4, I7). "Continuable in EDA flows" is claimed only with the xschem or LTspice path (decision 8). |
| Keeping parameters is basic | Agreed. The paper presents a corrected contract plus relabelling, not a contribution (§8.2). |
| The evidence base is small | Stated: ALIGN 33 + LTspice core 46, with I8's sized set as the extension (§8.2). |
| Models are compared by name only | Stated as a limit. ngspice sim agreement only on k/46. |
| Clutter may erase the gains | X6 reports the cost on matched text policies, even if negative. |
| Readers may still misattribute labels | The ownership rule is a proxy, stated as such. The human study belongs to I4 (decision 10). |
| The LLM saw topology only | Stated (§8.2). |
| 0/N by construction | Answered by X1's drawing-side mutants and benign edits. |

---

## Appendix — evidence files

Server directory: `/media/lenovo/data2/netlist2schematic/r3/I1/`.

| What | Files |
|---|---|
| Analysis stage | `test_I1_param_equivalence.py`, `I1_pytest.out`, `I1_repro.py/.out`, `I1_census.py/.out`, `I1_mutation.py/.out` |
| Revision 1 | `test_I1_contract_r3.py/.out`, `I1_design_probe.py`, `I1_design_probe_p{1,3,4}.out`, `I1_ltdir_probe.py/.out`, `oracle/` (ngspice P6, draw.io P2) |
| This revision | `final/test_I1_final_contract.py/.out` (local copy `tests/round3/test_I1_final_contract.py`), `final/I1_final_probe.py`, `final/I1_final_probe_f{1,2,4,5,6,7,8,9,10}.out`, `final/weave_compare.js`, `final/prev_I1_design_v1.md` |
