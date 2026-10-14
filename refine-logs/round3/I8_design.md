# I8 — Generalization and professional-readability claims: final design (round 3, after review_c)

Issue owner: I8. Status: final design. Date: 2026-10-14. Code base: repository HEAD `6ca9248`. The server checkout
`/media/lenovo/data2/netlist2schematic/dev` matches it file by file. That checkout is not a git repository.

Deadlines: DAC 2027 abstract 2026-11-11, full paper 2026-11-18.

Positioning, already decided: ANCHOR is a netlist-to-schematic **framework**. Its output keeps the full circuit
(models, sizes, multiplicity, controlled-source relations, fixed port bindings; I1/I2) and can be continued in an EDA
flow (I7). The generalization claims must therefore be tested on what a designer actually has:
- real open-PDK netlists that were never used in development;
- no description and no title;
- hierarchy;
- scoring against what designers draw, never against ANCHOR's own rules.

This version replaces the earlier I8 design of 2026-10-13. It answers every must-fix item of review_c (§13).
Several facts from the earlier version are corrected in §2.3. The most important correction: the round-2 ALIGN and
LTspice runs were **not** description-free, because the circuit title reached the LLM.

---------------------------------------------------------------------------------------------------------------------

## 0. What changed after review_c (one line each)

1. **Title leak found and closed.** `Circuit.to_spice()` writes `* {name}` into the planner and critic prompts. ALIGN and
   LTspice names are functional titles. Circuit names become opaque ids (a guard refuses anything else at prompt
   time), C-raw strips titles, comments and paths, and a prompt-level test enforces it (§2.3 A, §4.4).
2. **Label agreement is computed only on name-stripped input (C-anon).** It is always shown next to trivial policies and
   the designers' own label density, and it is called "label-style agreement", not readability (§4.5).
3. **The name-free gate `g_free` is frozen in the method** (jointly with I3). The cached round-2 responses show that the
   LLM proposed labels on 87/90 anonymized cells and the old gate removed all of them. A pre-registered activity check
   decides whether the anonymized comparison is testable (§2.3 B, §4.5).
4. **Order agreement is Kendall τ-b per axis.** Its expectation under own-slot permutation is exactly 0. This is proven
   and verified per method (|mean| ≤ 0.004). The legacy `ref_agree` is reported only with a per-method, per-circuit
   own-slot κ (§2.3 C, §4.7).
5. **Mirrored pairs and rail/flow agreement are defined from pin geometry only**, with no flip flags and no recognizer
   roles (§4.7).
6. **Validity anchors:** a human–human ceiling (cross-project pairs plus a redraw task), a pre-registered reference
   quality screen, and reporting relative to the ceiling. The "human scores 1.0" check is demoted to a unit test (§4.7).
7. **Convention rules:** a pre-registered designer-compliance threshold. The convention score leaves every readability
   claim. The paper states that it stays in `agent.score` with weight 10 (§4.8).
8. **Lock integrity:**
   - parser and reader development on a disjoint pool (PDK collateral, plus projects drawn by the beacon);
   - a drand beacon seed;
   - an anonymized pre-registration;
   - a separate evaluation freeze;
   - the manifest is sealed and frozen **before** the method freeze, from counts that do not need the toolchain (§4.3).
9. **Hierarchical parameters are bound per instance**, keeping both the expression and its value. In the MVP, C-hier
   verifies hierarchy and does not evaluate hierarchical readability (§4.2).
10. **Primary results restructured.** Ingest coverage is a primary result. Exactness is a framework property, not a
    comparative metric, because every verified method saturates (§7).
11. **Executable schedule with go/no-go gates G0–G6.** The toolchain path needs no Docker: everything is on the
    litex-hub conda channel except the IHP PDK (§5).

---------------------------------------------------------------------------------------------------------------------

## 1. Problem statement

The paper's generalization and readability evidence does not support the claims made from it.

1. **The "generalization" conditions do not remove what they claim to remove.**
   - The 90 anonymized inputs keep their AnalogGenie description and device names, and they rename the supply rails.
   - The ALIGN and LTspice "no description" runs passed a functional circuit title to the LLM.
   - The anonymized arms disabled the LLM channel through a name rule.
2. **The held-out set is an i.i.d. split of one captioned source.**
   - Every AG-test functional class also occurs in AG-dev.
   - ALIGN was used in development.
   - LTspice is a small, mostly discrete, single-author set.
   - No test set was locked after the method froze.
3. **The loaders cannot ingest the inputs the claims are about.**
   - PDK X-card primitives are parsed as black boxes, and quoted parameter expressions become pins.
   - Hierarchical designs are dropped or flattened without trace, and hierarchical parameters are left unevaluated.
4. **The readability metrics are circular, uncalibrated or leaky.**
   - The convention score takes its truth from the generator's recognizer and is part of the selection objective.
   - `ref_agree` has a method-dependent chance level of 0.36–0.44.
   - Label agreement leaks through the net names.
   - Agreement with human drawings is partly inherited from the netlist line order.
   - The VLM judges disagree with each other.
5. **No designer evidence exists.** The study files exist, but no responses were ever collected.

---------------------------------------------------------------------------------------------------------------------

## 2. Reproduction

### 2.1 Acceptance tests (every test asserts the correct behaviour and fails on HEAD `6ca9248`)

Local copies are in `E:\DAC_ANCHOR\Netlist2Schematic\tests\round3\`. Server copies are under
`/media/lenovo/data2/netlist2schematic/r3/I8/`.

| File | Tests | Server run, log | Observed today |
|---|---|---|---|
| `test_I8_benchmark_protocol.py` | 4 | `r3/I8/run_tests.sh`, `I8_pytest.out` | `anonymize()` keeps the caption ("Five-transistor OTA: Minp/Minn form ...") and the names Minn/Minp/Mload1/Mload2/Mtail. 45/45 `anon_test` items carry a description. `load_set('newsrc_locked')` raises `ValueError`. |
| `test_I8_pdk_hierarchy_inputs.py` | 7 | same | sky130 XM1/XR1/XC1 → `subckt`. XM1 gets 24 pins, including `'W/nf'` and `"0.29'"`. sg13 MOS → `subckt`. `.control` lines become devices (`let`→ind, `dc`→diode, `meas`→nmos). A trailing `\` is unresolved. There is no hierarchy object. 3 ALIGN hierarchical VCOs are missing. |
| `test_I8_eval_noncircular.py` | 6 | same (17 failed in total for the three files) | `sym_pairs=[(M1,M2),(M1,M3),(M2,M3),(R1,R2)]`. `classify_port('drain'/'vmain'/'sink'/'xmn0_inet3')=='in'`. Human 0.675 vs rules 1.000 on `lt_Full_bridge_rectifier`. The last test is retired (it targets an outcome) and is replaced by a provenance test. |
| `test_I8_revised_acceptance.py` | 9 | `r3/I8/final/run_tests.sh`, `I8f_pytest.out` (9 failed, 107.29 s) | `evaluate() got an unexpected keyword argument 'gt'`. Name gate: admissible before renaming `['tail','vbn','vinn','vinp','vout','x']`, after renaming `[]`. Anonymize loses the supply rail (`['0','n1',…,'n7']`). 5/5 device-line permutations change the layout or the crossing count of a 7-device diode bridge. There is no `metrics.order_agreement`. |
| **`test_I8_final_contract.py`** (new, this round) | 14 | `r3/I8/final_c/run_tests.sh`, `I8c_pytest.out` (**14 failed in 11.30 s**) | See below. |

Observed failures of `test_I8_final_contract.py`:
1. `test_llm_prompt_carries_no_circuit_title[align-…]`: the prompt contains `* five_transistor_ota`.
2. `test_llm_prompt_carries_no_circuit_title[ltspice-…]`: the prompt contains `* lt_Full_bridge_rectifier`.
3. Three condition tests (raw strips title, comments and path; raw is order-free; anon names carry no port identity):
   `datasets.make_condition(item, condition, seed) is missing`.
4. `test_flatten_binds_subckt_defaults_instance_overrides_and_params`:
   - `{'X1.M1.w': '{wn}', 'X1.M1.l': '{lglob}', 'X2.M1.w': '{wn}', …, 'X1.M2.w': '{wp}', …}`;
   - the instance override `wn=3u` is lost, and the global `.param lglob` is not bound.
5. `test_reported_order_agreement_has_zero_expectation_under_own_slot_permutation`:
   - expectation **0.469** (ELK, `lt_AM_modulator_bjt`) and **0.404** (ANCHOR, `lt_professional_input_stage`);
   - required: |mean| ≤ 0.05.
6. `test_mirrored_pairs_are_defined_by_pin_geometry_not_flip_flags` and
   `test_terminal_order_agreement_uses_pin_identity_only`: the metric functions are missing.
7. `test_xschem_sim_mode_primitives_are_typed_devices` ×3:
   - `XM1[3]` (a bus instance with a quoted `ad=` expression) is parsed as kind `'subckt'` with model `"0.29'"`;
   - `XR1 … sky130_fd_pr__res_xhigh_po_0p35` → `subckt`;
   - `XQ1 … npn13G2` → `subckt`.
8. `test_pre_freeze_nsx_tools_exist_and_import_nothing_from_n2s`: `scripts/nsx_tools` does not exist.

In total, 40 I8 acceptance tests fail today.

### 2.2 Analysis scripts (read-only inputs; outputs next to each script)

| Script (server) | Output | Main observation |
|---|---|---|
| `r3/I8/I8_dataset_audit.py` | `I8_dataset_audit.out` | The 90 anonymized items are renamed copies of AG-dev and AG-test (45/45 each), with captions kept 90/90. 0 exact-isomorphic dev/test duplicates; 1/90 within one edit; WL Jaccard median 0.197. 0/90 test circuits fall in an unseen class. 33 hierarchical AG netlists are excluded. 4 ALIGN VCOs are dropped (`'\\'`). 0 PDK models anywhere; 0/3336 AG MOS carry W/L/m. Recognizer pairs are not a matching in 11/90 dev, 8/90 test, 2/33 ALIGN and 1/54 LTspice circuits. |
| `r3/I8/I8_runs_audit.py` | `I8_runs_audit.out` | D3_lt convention score: human 0.910 vs ANCHOR 0.992 (human higher 0 / lower 16 / tie 36). VLM inter-judge κ 0.142 / 0.161 / 0.004. |
| `r3/I8/I8_calibrate.py` | `I8_calibrate.out` | Content-free layouts score `ref_agree` 0.357 (random grid) and 0.378 (netlist order). |
| `r3/I8/final/I8f_*.py` | `I8f_*.out` | Order inheritance; Kendall τ-b and its content-free baselines; label leak; human–human pairs in LTspice; rule compliance; study power; probes (§2.4). |
| **`r3/I8/final_c/I8c_checks.py`** (new) | `I8c_checks.out` | A: title leak and LLM echo. B: own-slot chance. C: label policies under `g_free`. D: hierarchical parameters (§2.3). |
| **`r3/I8/final_c/I8c_anon_cache.py`** (new) | `I8c_anon_cache.out` | Cached LLM label proposals on the anonymized arms under `g_name` and `g_free` (§2.3 B). |
| **`r3/I8/final_c/I8c_align_params.py`** (new) | `I8c_align_params.out` | Unevaluated parameters in the kept ALIGN designs (§2.3 E). |
| **`r3/I8/final_c/I8c_probe.sh`, `I8c_conda.sh`** (new) | `I8c_probe.out`, `I8c_conda.out` | Tooling, GitHub, drand, conda channel availability (§2.3 H). |

No live LLM or VLM call was made. Cached planner responses were read directly from
`/media/lenovo/data2/netlist2schematic/cache/llm/<k[:2]>/<k>.json`. The key `k` was recomputed with `llm._key` from the
exact round-2 messages (`model='claude-sonnet-5'`, `temperature=0.0`, `max_tokens=6000`, `sample_id=0`). The keys were
found for 33/33 ALIGN, 54/54 LTspice, 90/90 AG-test and 90/90 anonymized items, which confirms that the reconstructed
prompts are byte-identical to the round-2 prompts.

### 2.3 Facts verified in this round

**A. The circuit title reaches the LLM (review must-fix 1, confirmed and quantified).**
- `Circuit.to_spice` starts with `lines = [f"* {self.name}"]` (netlist.py:91). `agent.planner_messages` (agent.py:88)
  and `agent.critic_messages` (agent.py:247) paste `c.to_spice()` into the prompt. The baselines `llm_direct.py:56` and
  `eeschematic.py:987` do the same.
- The title line is in the planner prompt for 33/33 ALIGN, 54/54 LTspice and 90/90 AG-test items, and in the critic
  prompt too.
  - ALIGN names come from the file stem (`datasets.align`, datasets.py:78) and LTspice names from the `.asc` stem
    (datasets.py:137–138). Both are functional titles.
  - AG names are opaque ids (`ag0851`).
- **The LLM uses the title.** The cached `circuit_type` shares a title word in **30/33** ALIGN and **48/54** LTspice
  plans, and in 0/90 AG-test plans. Some echoed words cannot come from the netlist:
  - `lt_Temperature_Variation_LTSpice` → "diode temperature sensor";
  - `lt_RC_sawtooth_response` → "rc sawtooth test circuit";
  - `lt_Transistor_beta` → "bjt beta measurement test circuit";
  - `lt_Ferranti_effect_lines` → "ferranti effect transmission lines";
  - `al_powertrain_thermo` → "16 bit thermometer coded pmos pull up array".
  This is association, not a causal estimate. The causal estimate is experiment X2b (C-title vs C-raw).
- **Correction of the earlier I8 design (§2.3.1 of 2026-10-13).** A3_align and D3_lt were *caption-free* runs, not
  *description-free* runs. **No round-2 run had neither a description nor a title.**

**B. In the anonymized arms the model proposed labels, and the gate removed all of them (review must-fix 3).**

Source: `I8c_anon_cache.out`. The cached round-2 planner responses were re-validated under both gates. Rails were
identified through the anonymization map, because the round-2 `anonymize` renamed `vdd` to `n<k>`.

| Set (run) | Plans with proposed label nets | Proposed nets | Kept by `g_name` (round 2) | Kept by `g_free` | Of the rest: rails / single-pin |
|---|---|---|---|---|---|
| anon (E3_anon) | 45/45 | 209 | **0** (0 cells) | **127** in 31/45 cells | 41 / 41 |
| anon_test (E3_anon_test) | 42/45 | 197 | **0** (0 cells) | **124** in 35/45 cells | 43 / 30 |
| AG-test, named (A3_test) | 83/90 | 477 | 309 in 79 cells | 266 in 74 cells | 0 / 211 |

- The round-2 runs confirm the zero: 0/45 rows per method with `label_wire_nets > 0` in E3_anon and E3_anon_test
  (reviewer's `rv8_check.out`).
- The channel was silenced by the name gate, not by the model. These cached responses still had the caption. Whether
  the channel is active without a description is tested by the pre-registered activity check (§4.5).
- On named input, `g_free` drops 211/477 = 44% of the LLM's proposals because they are single-pin nets. This matches
  I3's figure. It is a method change and is declared (§12, D4).

**C. Chance level of order agreement under own-slot permutation (review must-fix 4).**

Source: `I8c_checks.out` §B. D3_lt, 51 circuits with ≥3 reference devices. 200 permutations of the device names over
each drawing's own device positions.

| Method | `ref_agree` | own-slot chance | κ = (A−C)/(1−C) | Kendall τ-b (mean of axes) | τ-b own-slot mean | max per-circuit \|own-slot mean\| |
|---|---|---|---|---|---|---|
| human | 1.000 | 0.440 | 1.000 | 1.000 | −0.0029 | 0.071 |
| Weave | 0.477 | 0.396 | 0.130 | 0.148 | 0.0022 | 0.052 |
| ELK | 0.490 | 0.427 | 0.109 | 0.093 | 0.0013 | 0.076 |
| Rules | 0.587 | 0.359 | 0.354 | 0.415 | −0.0005 | 0.068 |
| Rules-BoN | 0.595 | 0.359 | 0.366 | 0.432 | −0.0036 | 0.065 |
| Rules-BoN+L | 0.596 | 0.360 | 0.368 | 0.435 | −0.0035 | 0.086 |
| ANCHOR (agent_labels) | 0.587 | 0.358 | 0.355 | 0.420 | −0.0035 | 0.053 |

- The reviewer's own-slot figures (ANCHOR 0.358, Rules-BoN 0.361, Weave 0.395, ELK 0.429, human 0.445) are reproduced
  within permutation noise.
- A single random-grid chance of 0.357 would understate ELK's chance by 0.07.
- The τ-b own-slot means are 0 within Monte-Carlo noise for every method. The per-circuit maxima are consistent with
  200 permutations. §4.7 proves that the expectation is exactly 0.

**D. Label decisions leak through names (review must-fix 2).**

Source: `I8c_checks.out` §C and `I8f_lt_agree.out`. LTspice, 52 circuits with drawings, 262 non-rail nets. The
designers drew 9 nets with ≥2 label instances in place of a wire, in 6 circuits.

| Policy | Admissible set | TP | FP | FN | micro-F1 |
|---|---|---|---|---|---|
| label none | – | 0 | 0 | 9 | 0.000 |
| label every name-admissible net (`g_name`; leak) | 44 nets | 9 | 35 | 0 | **0.340** |
| ANCHOR (agent_labels, round 2, `g_name`) | – | 4 | 12 | 5 | 0.320 |
| label every `g_free` net | 262 nets | 9 | 253 | 0 | **0.066** |
| `g_free` nets with ≥3 pins | – | 7 | 96 | 2 | 0.125 |

- Designer label density: 9/262 = **0.034** labelled nets per non-rail net. ANCHOR's density: 16/262 = 0.061.
- In LTspice and xschem a net gets a non-automatic name essentially only when the designer attaches a label or port, so
  the name gate preselects the designer's label nets (9/9 inside a 44-net set).
- Note on the reviewer's script (`rv8_check.py`, part 3): it built the designer set as `{n … if k >= 2 and n in elig}`,
  so its "fn_all=0" is true by construction. The fact itself is confirmed independently: `I8f_lt_agree.py` counts the
  designer label nets without that filter and finds 9/9 admissible by name.

**E. Hierarchical parameters are not bound (review must-fix 9).**
- `flatten_circuit` copies `params=dict(sd.params)` (netlist.py:360). It never substitutes subckt defaults, `.param`
  values or instance overrides; the X-instance's own `dev.params` are dropped (netlist.py:350–361). `parse_netlist`
  skips `.param` lines (netlist.py:227) and drops `k=v` tokens on `.subckt` lines (netlist.py:219).
- Kept ALIGN designs (`datasets.align()`, 34 designs, `I8c_align_params.out`): **89/1576 devices in 8 designs** carry
  unevaluated parameter values:
  - by key: nf 38, nfin 32, value 19, r 7, w 5, l 5;
  - examples: `al_adder` `xI0_MN0 nf='p1'`; `al_comparator1` `xI1_m0 nf='_par0'`; `al_sc_dc_dc_converter` `m8 nfin=''`.
  - Across the 39 ALIGN files, 14 have `.param` and 10 have X-instance parameters.
  - This agrees with I1's count of "90 unresolved after flattening".
- The synthetic acceptance test (§2.1, item 4) shows that the instance override `wn=3u` and the global `.param lglob`
  are both lost.

**F. Exactness saturates (review must-fix 10).** Source: reviewer's `rv8_xl.out`.
- A3_test: 90/90 `exact_strict` for weave, elk, rules, rules_bon, rules_bonl and every agent variant; `direct` 0/90.
- A3_align: 33/33 for every method except weave (30/33) and direct (1/33).

**G. Runtime** (`rv8_xl.out`).
- A3_test: agent_labels median 90.8 s (max 354); rules_bon 169.9 s (max 399).
- A3_devxl_final (17 XL cells): agent_labels median 376 s, max 9254 s.
- A3_align: agent_labels max 5418 s; median 618 s for cells with more than 45 devices.

**H. Tooling** (`I8c_probe.out`, 2026-10-14T16:03+08:00; `I8c_conda.out`; I7's `I7_conda_probe.out`).
- Absent on pw-server: xschem, netgen, ngspice, magic, volare, ciel. `docker` is installed, but its daemon is inactive.
- **GitHub is reachable now:**
  - 2 × `git ls-remote IHP-Open-DesignLib HEAD` in 1 s each;
  - `curl https://github.com` 200 in 0.52 s; codeload 200 in 1.59 s.
  - Earlier the same morning: a 90 s timeout, then 66 s, then 4 s. The reviewer saw no response. So access is
    intermittent, and the mirroring script must retry.
- The drand quicknet beacon is reachable (round 33053879 at the probe time).
- **The litex-hub conda channel has the whole open toolchain except IHP** (read-only `conda search`):
  - xschem 3.4.4 (11.8 MB);
  - ngspice 39.3;
  - netgen 1.5.272;
  - magic 8.3.465;
  - open_pdks.sky130a 1.0.471 and open_pdks.gf180mcuc 1.0.471;
  - all builds date from 2024-02.
  - IHP SG13G2 needs a git clone of IHP-Open-PDK.
  - No root access and no Docker are needed.
- The n2s env lacks statsmodels and scikit-learn. It has scipy 1.17.1, numpy 2.4.6 and networkx 3.6.1.
- data2 has 282 GB free.

### 2.4 Evidence carried over from the previous round (still valid)

- **Order inheritance** (`I8f_order.out`, `I8f_lt_agree.out`).
  - `place._place_single` builds the CP-SAT model in netlist order (place.py:150). Symmetry groups and HPWL sets are
    sorted by name (place.py:133, 229).
  - Shuffling the LTspice device lines changes 31/54 layouts and lowers rules τ from 0.420 to 0.275.
  - "Netlist order in one row" reaches τ_x 0.420, higher than ANCHOR's 0.336.
  - Random grid: τ 0.001.
- **Designers violate ANCHOR's rules** (`I8f_rule_compliance.out`, LTspice human drawings).
  - flow_down compliance 0.875; 16/53 drawings violate it; it is the reason in 15/16 penalized human drawings
    (`I8_lt_detail.out`).
  - stack_aligned 0.45; rail_orientation 0.991.
- **LTspice is not 54 independent drawings** (`I8f_hh_ceiling.out`). There are 12 strictly isomorphic pairs by one
  author, mostly re-used drawings. It supplies no human–human ceiling.
- **Study power** (`I8f_power.out`).
  - 4 arms × 12 × 12: power 0.17 for one task, 0.40 for the composite.
  - 2 arms × 16 × 16 (composite): 0.93 for accuracy 0.60→0.75.
  - Pilot 6 × 8: 0.14.

---------------------------------------------------------------------------------------------------------------------

## 3. Root cause

1. **The conditions are mis-specified.**
   - `datasets.anonymize` (datasets.py:147–163):
     - keeps `caption` (l.162), the device names and the models (l.159);
     - renames every non-ground net, including vdd, to `n<k>` (l.153–158);
     - has no device map and no structured port list.
   - The description is removed only by `abl("nocap")` (run_bench.py:137–138).
2. **The title is part of the serialized netlist.**
   - `to_spice` emits `* {name}` (netlist.py:91), and three LLM consumers paste it (agent.py:88, 247;
     llm_direct.py:56; eeschematic.py:987).
   - Loaders use human-readable names as `Circuit.name` (datasets.py:78, 137–138).
3. **The LLM gate depends on names.** `validate_intent` keeps a label net only if `classify_port(n) is not None`
   (agent.py:140–142), and `classify_port` rejects `^(net|n|node|_n|_u|x)\d+$` (recognize.py:59–67). Consequences:
   - renaming to `n<k>` disables the channel;
   - in xschem or LTspice netlists, "named" ≈ "the designer labelled it", which leaks into label agreement.
4. **One i.i.d. source, nothing locked.** `load_set('ag_test')` re-samples the AnalogGenie pool (run_bench.py:66–69).
   `load_set` has no other source and no freeze mechanism.
5. **Inputs are excluded, mis-parsed or left unevaluated** (with I7).
   - `analoggenie(exclude_subckt=True)` (datasets.py:29–35).
   - `align()` silently `continue`s (datasets.py:77–82).
   - Only `+` continuations are handled (netlist.py:177–195).
   - Every X-card becomes `subckt`, and whitespace tokenization splits quoted expressions (netlist.py:265–319).
   - `.control` bodies are parsed as devices (netlist.py:213–231).
   - Flattening drops the instance tree and the parameter bindings (netlist.py:346–369).
6. **The convention metric is circular.**
   - Truth from `recognize`/`classify_port`/`upper_lower` (metrics.py:194, 306–307).
   - The rules are ANCHOR's own rules: flow_down role order (metrics.py:225–240); symmetry credited only by `flipH`
     (metrics.py:268–279).
   - It is optimized with weight 10 in `agent.score` (agent.py:187) and shown to the critic (agent.py:241–242).
7. **The agreement metric is uncalibrated and inherits order.**
   - `reference_agreement` (metrics.py:325–347) is a raw fraction. Pairs that are level in the generated drawing count
     as disagreement (l.341–343), so its chance level depends on each method's geometry.
   - The placer is order- and name-dependent (place.py:133, 150, 229).
8. **No calibrated external instrument exists.** The VLM judges reach κ 0.00–0.16 with each other, and no designer
   data exists.

---------------------------------------------------------------------------------------------------------------------

## 4. Full design

### 4.0 Invariants (each is enforced by a test or a script guard)

| ID | Invariant | Enforcement |
|---|---|---|
| E1 | **Condition content.** A condition contains exactly the information its name says. **No LLM prompt** (planner, critic, LLM-direct, EEschematic) contains a caption, a title, a cell or subckt name, a file path or a netlist comment, except where the condition explicitly adds one (C-desc, C-title). `Circuit.name` is always an opaque id. | `test_I8_final_contract.py::test_llm_prompt_carries_no_circuit_title`, `test_raw_condition_*`, `test_anon_condition_*`; `test_I8_benchmark_protocol.py` |
| E2 | **Lock.** No code that imports `n2s` touches a sampled NSX cell before both freezes (§4.3). Pre-freeze NSX tooling lives in `scripts/nsx_tools/` and imports nothing from `n2s`. `load_set('newsrc_locked')` refuses when HEAD ≠ the freeze tag or a sha256 mismatches (an override is logged). | `test_pre_freeze_nsx_tools_exist_and_import_nothing_from_n2s`; `test_locked_new_source_test_set_is_available_and_hash_frozen` |
| E3 | **Ground-truth independence.** No metric reported as readability or convention evidence takes its truth from `recognize`, `classify_port`, `upper_lower` or any other generator component. A metric that is also part of some method's selection objective (crossings, bends, Lw, `convention_score_internal`) is labelled as such in every table. | `test_evaluate_with_ground_truth_does_not_call_generator_components` |
| E4 | **Input completeness.** Every element line is represented or rejected with a reason (I7 ledger). Rejects are failures under intent-to-treat (ITT). | I7 tests; `<set>.rejects.json` |
| E5 | **Calibration.** Every agreement metric has expectation 0 under its own-slot null (τ-b, ARI) or is shown with its own-slot chance and κ. | `test_reported_order_agreement_has_zero_expectation_under_own_slot_permutation`; `test_order_agreement_metric_is_chance_corrected` |
| E6 | **Order blindness.** The method is invariant to device-line order. Evaluated inputs are line-shuffled and auto-numbered names are renumbered. | `test_layout_does_not_depend_on_device_line_order`; `test_raw_condition_is_order_free_*` |
| E7 | **Independent verification.** The full-fidelity "independently verified" claim on NSX is decided by a chain whose reference and comparator are not ANCHOR code (§4.6). | netgen runs, logged |
| E8 | **Name-free label gate.** The admissible label set is a function of topology and typed rails only. It is identical for the LLM and every control, in every condition. | `test_llm_label_gate_is_name_independent` (with I3's `labels.label_space`) |
| E9 | **Separate freezes.** Method code (`v3-method-freeze`) and evaluation code (`v3-eval-freeze`: reader, metrics, condition builders, analysis script) are tagged separately. Both precede unsealing. | Freeze guard in `load_set('newsrc_locked')` |

### 4.1 Data model (shared with I1, I2, I6 and I7)

**`Circuit`**, in addition to the I1/I7 fields (`ledger`, `params_raw`, `unresolved`, …):
- `name`: an opaque id (`top`, `nsx017`, `al007`, `ag0851`). Any human-readable title is kept in the item as
  `item['title']` and never enters a prompt (E1).
- `top_ports: list[Port(name, direction ∈ {in, out, inout}, typ ∈ {signal, supply, ground})]`. Sources:
  - xschem `*.ipin`/`*.opin`/`*.iopin` and `*.PININFO` comments;
  - `.subckt` lines.
- `hierarchy: {inst_path: {cell, portmap, params_inst, env_resolved, children}}` (I6 `Circuit.hierarchy`; filled by
  `flatten_circuit`). `Device.path` holds the instance path.
- `meta: {source, pdk, pdk_version, condition}`.

**`Device`** (I7/I1):
- `model`: the full PDK model name.
- `params_raw`: verbatim and authoritative.
- `params`: resolved SI literal, or the raw text if the value is unresolvable (the key is then listed in `unresolved`).
- `n2s_x_<key>` provenance `"<expr>@<inst_path>"` (I1, amendment 3).
- `mult`: the effective multiplicity, including the hierarchy.
- `prim ∈ {nmos, pmos, res, cap, diode, npn, pnp, …}`, resolved through the PDK registry.

**Benchmark item**:
```
{id, circuit, title|None, caption|None, condition, source, ref_schematic|None,
 ref_quality:{wired_pin_share, rating_mean, rating_n}, gt_ports, gt_structures|None, gt_class, class_seen,
 dev_rename|None, net_rename|None, order_seed,
 provenance:{project, author, repo, commit, path, license_spdx, sha256_sch, sha256_spice, xschem_version,
             pdk, pdk_version, released_at, frozen_at, ref_netlists:[committed|lvs|xschem_renetlist]},
 novelty:{iso_seen, nearest_dev_wl_jaccard, class_seen}}
```

### 4.2 Input fidelity for new sources (implemented in I7; I8 owns the PDK content, the xschem cases and the acceptance)

**xschem netlisting specification** (should-fix):
- **ANCHOR's input is the simulation-mode netlist** (`xschem -n -s -q -x --rcfile <pdk xschemrc> -o <dir> cell.sch`;
  flags to be confirmed against `xschem --help` of the pinned build).
  - Not `lvs_netlist`: that mode drops `ad/as/pd/ps` and would sidestep the quoted-expression bug.
  - The LVS-mode netlist is generated in addition, for netgen.
- **Pinned**:
  - the PDK `xschemrc` and the `XSCHEM_LIBRARY_PATH`;
  - the xschem build;
  - the open_pdks or IHP-Open-PDK version, recorded per cell (§4.3, step 3).
- **Cases with a test** (`test_I8_final_contract.py`, `test_I8_pdk_hierarchy_inputs.py`):
  - bus instances (`XM1[3]`, expanded per element);
  - quoted parameter expressions;
  - 3-terminal resistors (sky130 `res_xhigh_po_*`, IHP `rppd`/`rhigh`/`rsil` with body);
  - IHP HBTs (`npn13G2`);
  - `.control` blocks;
  - trailing `\` continuations.
- **Cases to add with the toolchain**: `spice_ignore`/`lvs_ignore` attributes, dummy devices (kept, flagged), and
  `*.PININFO`. Pin orders are checked against the pinned `.sym` files.

**PDK registry** (`src/n2s/pdk.py`; plugs into I7's `registry.lookup(model) -> (kind, pin_order)`):

```python
@dataclass
class DeviceRule:
    pattern: str
    prim: str
    pins: tuple
    param_keys: tuple
    mult_keys: tuple
```

Rules:
- sky130:
  - `sky130_fd_pr__(n|p)fet_*` → mos (d g s b);
  - `sky130_fd_pr__res_*` → res (p n [b]);
  - `sky130_fd_pr__cap_mim_*` → cap;
  - diodes; `pnp_05v5`.
- sg13g2:
  - `sg13_(lv|hv)_(n|p)mos` → mos;
  - `rhigh|rppd|rsil` → res (with body);
  - `cap_cmim` → cap;
  - `npn13G2*` → npn.
- gf180:
  - `(n|p)fet_0[35]v[03]` → mos;
  - resistors and capacitors.
- Multiplicity: `m`, `mult`, `nf`, `ng`, with PDK-specific semantics.

**Hierarchical parameter binding** (review must-fix 9; implemented by I7 in `flatten_circuit`, accepted by
`test_flatten_binds_subckt_defaults_instance_overrides_and_params`):
1. **Parse.**
   - Global `.param`.
   - `.subckt name ports [params:] k=v …` defaults.
   - Subckt-local `.param`.
   - X-instance `k=v` overrides.
2. **Scope.** For instance path `p` of cell `S`, `env(p)` is a chain map. Precedence follows I7's dialect table:
   - ngspice and xschem default: instance override > subckt-local `.param` > subckt default > parent env > global;
   - HSPICE `PARHIER=GLOBAL` puts global first;
   - the ngspice precedence is to be confirmed with the ngspice oracle before the parser freeze.
3. **Evaluate** with a whitelisted AST evaluator:
   - SI-suffixed numbers; names in `env`; `+ − * / ** %`; unary minus; parentheses;
   - `min max abs sqrt exp log int floor ceil pow` and the ternary;
   - cycle detection;
   - unknown names leave the raw text and the key in `unresolved`.
4. **Store per device**:
   - `params_raw[k]`: the verbatim expression, e.g. `{wn}`;
   - `params[k]`: the resolved literal, e.g. `3u`;
   - `n2s_x_<k>`: `"{wn}@X1"`;
   - `mult`: the product along the path.
   - `Circuit.hierarchy[p]` records `cell`, `portmap`, `params_inst` and `env_resolved`.
5. **Verify** under C-hier:
   - the flattened Circuit against xschem's flattened reference under the full contract (resolved values);
   - each `.subckt` body against its reference body under the symbolic contract (raw expressions).

**MVP scope statement for hierarchy.** C-hier verifies the hierarchy and the parameter binding. It does **not** evaluate
hierarchical readability: drawings stay flat, and per-cell hierarchical drawing is I6's stretch goal. The paper says
exactly this.

**Loaders.**
- Never drop silently: every loader returns `(items, rejects)` and writes `<set>.rejects.json`.
- `align()` keeps the 4 VCOs once `\` is handled.
- Circuit names become opaque (E1). ALIGN uses `al<NNN>` and LTspice `lt<NNN>`, with the old name in `item['title']`.
- AG ids are already opaque and are unchanged. This keeps I3's cache-key replay valid on AG.

### 4.3 Pools, lock and sampling

**Pools.**

| Pool | Content | Who may look at it |
|---|---|---|
| **P0, PDK collateral** (fixed by rule now) | IHP-Open-PDK `libs.tech/xschem` (sg13g2 tests and examples); sky130 xschem library examples from open_pdks/xschem_sky130; gf180mcu xschem examples | Parser, PDK map and reader development from today |
| **NSX-dev-B** (drawn by the beacon, §below) | 15% of the eligible projects, as whole projects | Development after the draw |
| **Ceiling pool** | Cross-project near-duplicate cells (different authors, same symbol multiset and port count), set aside before sampling, ≤10 pairs | Ceiling only (§4.7) |
| **NSX-v1** (sealed) | Stratified sample from the remaining projects | Nobody before both freezes, except the annotators and raters (who are not method developers) |
| AG-dev, AG-test, ALIGN, LTspice | Development-exposed | Secondary, labelled as development-exposed |

**Sources** (permissive licences, human-drawn xschem schematics):
- IHP SG13G2: IHP-Open-DesignLib tape-outs (Apache-2.0); iic-jku repositories.
- sky130:
  - efabless Chipalooza IPs (each with its own LICENSE);
  - RTimothyEdwards chipalooza_projects;
  - TinyTapeout analog projects (Apache-2.0);
  - iic-jku sky130 repositories.
- gf180mcu and sky130: SSCS chipathon 2024/2025 (Apache-2.0).
- Excluded:
  - repositories without a LICENSE (survey list: TO_May2025, SKY130_PLL1, sky130_ht_ip__hsxo_cpz1,
    sky130_ak_ip__comparator, EF_LDOR1V8, sky130_ef_ip__cdac3v_12bit);
  - P0;
  - cells containing standard cells;
  - testbenches.
- The survey counted 679 unique candidate cells from 59 repositories (S 313 / M 178 / L 108 / 46–80 devices 80;
  274 hierarchical).

**Enumeration with independent tooling only** (`scripts/nsx_tools/`; must not import `n2s`; enforced by a test). It
needs **no EDA toolchain**, so the manifest can be frozen early:
1. **Mirror.** `nsx_mirror.sh` clones each repository on pw-server with retries. The pinned SHA is chosen by a
   pre-declared rule: the last commit before 2026-10-14T00:00Z. It records the SHA, the licence SPDX and the
   first-commit date.
2. **Cells.** `.sch` files that are not testbenches: path and name rules, plus no simulator-code or analysis symbols.
3. **Count.** `nsx_count_sch.py` counts primitive symbol instances (`C {…/nfet_01v8.sym}` and so on) recursively
   through local subcells and expands buses. It flags hierarchical cells and standard cells. Tiers are defined by this
   count (pre-registered). Eligibility: 4–150 primitives (MVP 4–45 for flat cells), ≥2 MOS.
4. **Within-pool dedup.** Same (project, cell basename) across forks, or the same symbol multiset plus port count plus
   basename, collapse to one. Cross-author pairs with the same symbol multiset and port count go to the ceiling pool.
5. **Caps and cluster unit.**
   - Cluster unit = project: one tape-out project inside an aggregator, one TinyTapeout project, or one Chipalooza IP.
   - Author = GitHub owner, or the IP author tag.
   - Caps: ≤2 cells per project and ≤4 per author. CIs are clustered by author.
6. **Publish** `projects.json` and `candidates.json` (provenance, counts, strata, caps) and their SHA-256 (time T1), as
   an anonymized OSF registration (see below).

**Beacon draw** (review must-fix 8b):
- R = the first drand quicknet round at or after T1 + 24 h:
  `R = ceil((T1 + 86400 − 1692803367) / 3) + 1`.
  Chain `52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971`, period 3 s.
- ρ = randomness(R).
- **Dev split:** order projects by `SHA256(project_id ‖ ρ ‖ "dev")`; the first ⌈0.15·|projects|⌉ form NSX-dev-B.
- **Test sample** from the remaining projects: seed = `SHA256(candidates_sha256 ‖ ρ ‖ "test")`.
  - **MVP:** PDK {sky130, sg13g2} × tier {S ≤10, M 11–25, L 26–45} × 8 = 48 flat cells, plus ≤8 hierarchical cells
    (≤80 flattened devices) = **≤56**.
  - **Full:** 3 PDKs × 4 tiers (XL 46–150) × 8, plus 24 hierarchical = 120.
  - **G-fill fallback**, pre-registered: an under-filled stratum takes all of its cells; the deficit moves to the same
    tier of the other PDK, then to the adjacent tier. Moves are reported.
- The list is hashed before R exists, so the sample cannot be steered (review must-fix 8b).

**Sealed manifest, frozen before the method freeze** (review must-fix 8e):
- `nsx_sample_freeze.py` builds `manifest.json` in memory: the cell list, provenance and the sha256 of the `.sch` and
  sky130/IHP files.
- It writes only `manifest.json.enc` (`openssl enc -aes-256-cbc -pbkdf2`; the passphrase is held by the custodian, §12
  D3) and prints `SHA256(manifest.json)`, which is published.
- The method developers do not know which cells were sampled; the sampled cells are mixed into the ~600-cell candidate
  pool that the independent tools process.
- The custodian decrypts for the annotators and raters, who are not method developers and are blind to tool outputs.

**Freeze and one-shot protocol**:
1. **Manifest sealed** (≈10-17).
2. `v3-method-freeze` (10-28): src/, prompts, selection config (I4 `configs/reader_cost.json`), model identifiers with
   snapshot fingerprints, temperature, seeds, candidate budget, `g_free`, `canonical_order`.
3. `v3-eval-freeze` (≤10-30): `xschem.py` reader, metrics, `make_condition`, `analyze_v3.py`, the netgen setup
   (review must-fix 8d). Both tarball hashes go into the pre-registration.
4. Unseal. The frozen code parses the cells (rejects count by ITT), then the one-shot runs.
5. Any later fix is reported as a separately labelled re-run, never as a replacement.

**Pre-registration and double-blind review** (review must-fix 8c):
- An OSF registration with an anonymized view-only link (embargoed), or a hash-only commitment: the paper cites the
  SHA-256 of the pre-registration PDF, and the de-anonymized registration follows acceptance.
- Contents:
  - hypotheses, primary metrics, margins, tests;
  - N, strata, caps, G-fill;
  - exclusion rules, the quality screen, timeouts;
  - conditions;
  - `g_free` and the trivial policies;
  - the freeze hashes, the candidate hash, the beacon round formula;
  - the survey-exposure statement.

**Survey exposure** (residual attack). The team saw cell names and device counts during the survey, not drawings or
results. This is documented. Mechanical rules, the beacon and the seal prevent steering.

**Functional class** (should-fix):
- Pre-registered keyword rules over the README text and cell names:
  - the AG taxonomy;
  - plus POR/brown-out, crystal oscillator, temperature sensor, level shifter, bootstrapped switch, LDO and BGR.
- The same rules are applied to AG-dev captions, so `class_seen` = the class occurs in AG-dev.
- A second rater labels 30% of the cells (κ reported).
- The unseen-class stratum is descriptive.

**Post-cutoff stratum** (should-fix): projects whose first commit is after the recorded training cutoff of the backbone
(claude-sonnet-5, per the artifact names) and of the VLM judges (gpt-6-astra, grok-4.6). The cutoffs are to be supplied
(§12, D8). The stratum is descriptive and probably near-empty.

### 4.4 Conditions (`datasets.make_condition(item, condition, seed) -> item`; one loader flag each; reported separately)

| Condition | Content | Notes |
|---|---|---|
| **C-raw** | The simulation-mode netlist without title, comments, `** sch_path` and pin-direction comments (directions move into `top_ports`). The top cell is renamed `top`; subckt names become `cell_<k>`. **Device lines are shuffled** (seeded). **Auto-numbered instance names** (`^[A-Za-z]+\d+$`, including the bus suffix) are **renumbered by a seeded permutation within their letter class**. Semantic instance names and all net names are kept. No caption. | NSX default and primary for X1 and X4. Removes the title leak (must-fix 1) and drawing-order leaks (should-fix). |
| **C-anon** | C-raw, then: every non-rail net (**ports included**) → uniform `n<k>` in random order; ports listed in `top_ports` with direction; rails kept typed (`vdd`, `vdd2`, …, `vss`/`0`; domains numbered, class preserved); every device → `<letter><k>` with random index (type-preserving, order-free); `cell_<k>` names; `net_rename`/`dev_rename` stored for scoring. | Primary for label-style agreement and for H3. Port identity is structured information equal for every method; no name-based leak (must-fix 3). |
| **C-desc** | C-raw plus a one-sentence description written blind from the README before any run and stored in the sealed manifest. | Secondary; only cells with a README sentence. |
| **C-title** (continuity, development-exposed sets only) | C-raw plus the original title line. | X2b: measures how much the round-2 ALIGN/LTspice numbers depended on the title. |
| **C-hier** | Hierarchical input, flattened for placement, with `Circuit.hierarchy` attached and parameters bound (§4.2). | Descriptive (X3). |
| **AG `anon_raw` / `anon_test_raw`** | The existing 45 + 45 AG items under C-anon. | Gives the round-2 T5 numbers a counterpart without a description and without names. Development-exposed. |
| `anon_keepdesc` | The round-2 `anonymize` behaviour, unchanged. | Only for continuity with round-2 T5. |

**Prompt rendering.**
- `to_spice()` keeps its first line `* {name}`, but `Circuit.name` is always an opaque id.
- `agent.prompt_netlist(c)` is the single serializer for every LLM consumer (planner, critic, LLM-direct, EEschematic).
  It raises if `c.name` does not match `^(top|[a-z]{2,3}\d{3,5}(_anon)?)$`.
- Why the line is kept with an opaque id rather than removed: AG prompts stay byte-identical, so I3's cache-key replay
  on AG stays valid. Only the ALIGN and LTspice prompts change, and they must, because they leaked.
- The E1 tests assert on the rendered planner and critic text.

### 4.5 Label admissibility, activity check and label-style agreement (review must-fix 2 and 3; jointly with I3)

**Gate `g_free`**, frozen in the method:
- Admissible set: `A(c) = {n : n is not a typed rail, and pins(n) ≥ 2 with MOS bulk excluded}`.
- Implemented as I3's `labels.label_space(c, gate='g_free')`.
- `validate_intent` and every label control call it. The `declports` variant is removed.
- `g_name` survives only as a secondary analysis for round-2 continuity.

**Pre-registered activity check** (must-fix 3: make sure X2 is not settled in advance). On the C-anon one-shot runs,
report:
- (a) the share of cells whose validated LLM label set is non-empty;
- (b) the share of cells whose selected ANCHOR drawing differs from the strongest control's (placement hash or label
  set).
- H3 is tested only if (b) ≥ 25%. Otherwise it is reported as "not testable: the LLM channel is inactive without
  names".
- Pre-evidence (§2.3 B): under `g_free`, the cached round-2 responses would have kept labels in 66/90 anonymized cells
  (those responses had the caption).

**Trivial policies**, evaluated next to every method on every label metric:
- `P_none`;
- `P_free_all` (all of `A(c)`);
- `P_free_fanout3`;
- `P_named_all` (C-raw only: the leak policy);
- `P_rule_r2` (round-2 heuristic);
- the I3 controls (Topo, congestion, greedy, local search at equal budget).

**Label-style F1** (designer label nets = non-rail nets drawn with ≥2 label instances in place of a wire):
- **Primary only on C-anon**, mapped back through `net_rename`. On C-raw it is shown only next to `P_named_all`.
- Always reported with the designers' own label density (LTspice: 0.034 per non-rail net) and each method's density.
- Called **"label-style agreement"**, never readability.
- Minimum support: computed as a result only if the set has ≥20 designer label nets across ≥10 cells. Otherwise it is
  descriptive (LTspice: 9 nets in 6 cells → descriptive).
- Decision rule: "designer-like label choice" only if the method beats the best trivial policy and the best I3 control
  by ΔF1 ≥ 0.05, with an author-clustered bootstrap lower bound > 0.

### 4.6 Independent verification chain on NSX (contracts from I1/I2)

**References**, independent of ANCHOR:
- (a) the repository's committed netlist;
- (b) the LVS or layout-extracted netlist;
- (c) the xschem re-netlist under the pinned PDK.
If (a) or (b) disagree with (c), the cell is flagged `ref_inconsistent` and not used as exactness evidence.

**Comparator.** netgen LVS (litex-hub 1.5.272) with the PDK setup file (`sky130A_setup.tcl`; IHP SG13G2 setup):
- pins are matched by name, which checks the I2 fixed port binding;
- properties W, L, nf, m/mult, R and C values are compared under the PDK's rules (I1 `exact_attr`);
- unknown models are mismatches.

**ANCHOR side**:
- **L1, independently extracted:** I7's xschem writer → xschem netlist → netgen. No ANCHOR code is in the chain. Only
  L1 may be called "independently verified".
- **L2, self-extracted:** draw.io → `extract` → SPICE → netgen. The reference and the comparator are independent, the
  extractor is not.
- Weave and ELK are L2 only, so cross-method tables use L2.

**Levels reported:** I1's `exact_topo`, `exact_bound` and `exact_attr`; I2's `verified`.

### 4.7 Designer-grounded evaluation (review must-fix 4, 5 and 6)

All metrics in this section are computed on C-raw (primary) and C-anon, over flat NSX cells whose reference passes
validation and the quality screen.

**(a) Order agreement: Kendall τ-b per axis** (`metrics.order_agreement(sch, ref, tol=5) -> {tau_x, tau_y, tau,
n_pairs_x, n_pairs_y}`).
- Coordinates are quantized to the tolerance grid. A reference axis with all devices level is skipped. A generated axis
  with all devices level scores 0.
- **Own-slot null, exact.** Let a method place n devices at slots g_1..g_n, and let π be a uniform random assignment of
  device names to these slots.
  - τ-b = (C − D) / √((P − T_g)(P − T_r)).
  - The tie counts T_g and T_r are invariant under π.
  - For every device pair (i, j), the pair (π(i), π(j)) is uniform over ordered pairs of distinct slots, so
    E[sign(g_π(i) − g_π(j))] = 0.
  - Hence E[τ-b] = 0 for every method and every circuit, whatever the method's geometry.
  - Verified: own-slot means −0.0036…+0.0022 for all 7 drawing sources (§2.3 C).
  - So τ-b is the per-method, per-circuit chance-corrected statistic the review asks for.
- **Legacy `ref_agree`** is reported only for continuity, and only together with its own-slot chance and κ, computed
  per method and per circuit with 1000 permutations (`metrics.ref_agree_kappa`).
- **Per-method significance:** the own-slot permutation null of the mean τ over cells (sign-symmetric, 10 000 draws).

**(b) Row and column grouping, ARI.** Devices are clustered by y (rows) or x (columns), with gap > tol. Implemented in
numpy (no scikit-learn). Expectation 0 under permutation by construction of the ARI.

**(c) Mirrored pairs from pin geometry** (`metrics.pin_coords(sch)`, `metrics.mirror_pairs_from_pins(pins, kinds,
tol)`).
- Devices a and b of the same kind and the same pin-role set are mirrored iff there is an x0 such that for every pin
  role r: |y_a(r) − y_b(r)| ≤ tol and |x_a(r) + x_b(r) − 2·x0| ≤ tol.
- Only devices whose pin pattern is not itself reflection-symmetric take part (MOS, BJT). Candidate pairs are reduced
  to a matching by preferring the smallest |x_a − x_b|.
- Pin coordinates come from the drawn geometry, so flipH, rotation plus flipV and mirrored symbols are all equivalent.
  Weave and ELK are not zeroed by construction.
- Truth = the pairs the designer drew mirrored. Output = F1.
- **Position symmetry** (centres symmetric about a common axis, same row) is reported separately for 2-terminal
  devices.

**(d) Terminal-order agreement** (`metrics.terminal_order_agreement(pins_gen, pins_ref, tol)`).
- For every device present in both drawings and every unordered pair of its terminals (by pin identity; bulk
  excluded) that is not level in the reference: agreement if the vertical order is the same in the generated drawing.
- Score = agreements / counted pairs.
- No recognizer role and no `upper_lower`.
- Baseline: "every symbol in its default orientation". If designers rarely rotate symbols, that baseline is high, and
  it is reported.

**(e) Label-style F1**, as in §4.5.

**Content-free baselines** in every table: random grid; export-order row and grid (on the *unshuffled* export, to show
how much order explains); name-order grid; default orientation.

**Ceilings** (review must-fix 6):
- (i) **Cross-project pairs** from the ceiling pool (§4.3). Their netlist isomorphism is verified after the toolchain
  arrives. Gate: ≥6 verified pairs by distinct authors.
- (ii) **Redraw task.** 2 designers independently redraw 8 cells from NSX-dev-B (C-raw netlists, xschem, the same PDK
  symbols, without seeing the original). Designer-vs-designer and designer-vs-original agreement on (a)–(e) give the
  ceiling.
- Every agreement metric is reported as: absolute value; chance (0 for τ-b and ARI; the default-orientation baseline
  for (d)); the ceiling with its CI; and the ratio to the ceiling.
- Without a ceiling, X4 is reported only as between-method contrasts, with no "close to designers" language.
- The check that the human drawing scores 1.0 is an **implementation unit test**, not evidence.

**Reference quality screen** (pre-registered):
- `wired_pin_share` ≥ 0.5 (the share of device pins attached to at least one wire segment).
- Two analog-literate raters, blind to every method, rate each sampled reference drawing as rendered by xschem:
  "readable enough to accept in a design review", 1–5. References with a mean ≥ 3 are accepted.
- Rejected references form their own stratum. Label-style F1 is still reported on them.
- Hierarchical cells are excluded from X4.

**Reference reader** (`src/n2s/xschem.py`, in the evaluation freeze). It reads `.sch` plus the pinned `.sym` files (C,
N, lab_pin, lab_wire, ipin/opin/iopin, rotation and flip) into the Schematic IR. A reference is accepted only if:
- (1) its extracted netlist equals xschem's on topology, device class and instance attributes W, L, nf, m/mult. Computed
  parasitic parameters are not compared, since that would require re-implementing xschem's format strings
  (should-fix);
- (2) its pin coordinates match xschem's own (via the Tcl API; the exact command is to be confirmed with the pinned
  build).

**Structure ground truth** (`gt_structures`, for X5 only):
- One annotator, blind to tool outputs, labels diff pairs, mirrors, cascodes, tails, blocks, signal path and feedback
  loop from the designer drawing plus the README.
- 30% of the cells are double-annotated (κ reported).

### 4.8 Convention score (review must-fix 7)

- Renamed `convention_score_internal`. Labelled "agreement with ANCHOR's own drawing rules; also part of ANCHOR's
  selection objective". Always printed with the human drawing's value (LTspice: 0.910 vs ANCHOR 0.992). Moved to an
  appendix. **Removed from every readability claim.**
- **It stays in `agent.score` with weight 10** (agent.py:187; I4's published `configs/reader_cost.json`) in the frozen
  method. The paper states this. Re-weighting is a user decision (§12, D6). The recommendation is to keep it as a
  declared house style, because changing it now would be a fork after seeing the data.
- **Designer compliance, pre-registered.**
  - For each rule (flow_down, pmos_above_nmos, rail_orientation, stack_aligned, symmetry, signal_flow), compliance =
    the share of applicable instances in accepted NSX reference drawings that satisfy the rule.
  - The rules are evaluated with the annotated `gt_structures` and `gt_ports`, never with the recognizer.
  - A rule may be called a "designer convention" only if compliance ≥ 0.90 **and** the author-clustered lower 95% bound
    is ≥ 0.80.
  - Development-exposed values for the record (LTspice): flow_down 0.875 (16/53 drawings violate it), stack_aligned
    0.45, rail_orientation 0.991.

### 4.9 Order invariance of the method (E6; with I6)

`place.canonical_order(c) -> list[str]`:
- Devices are ordered by WL colour after 3 iterations on the bipartite device–net graph (typed rails, port directions),
  then by kind, then by hop distance to the nearest typed port. The instance name breaks only the remaining ties.
- `_place_single`, `symmetry_groups`, `island_split` and the router's net order iterate in this order. The name sorts
  at place.py:133 and 229 are replaced.
- Acceptance: `test_layout_does_not_depend_on_device_line_order`.
- Cost: order-blind agreement numbers are lower (rules τ 0.420 → 0.275 on shuffled LTspice), and the paper uses them.

### 4.10 Designer comprehension study (with I4; I8 owns the stimuli, the generalization aspects and the power analysis)

- **Pilot (MVP).**
  - Stimuli from AG-test, ALIGN core and LTspice (development-exposed, stated), with I4's recognizer-free task ground
    truth and I4's renderer (style freeze 10-27).
  - 6–8 designers, 8 circuits, 3 arms: ANCHOR, the strongest non-LLM control, and the designer drawing where one exists.
  - Composite of 4 tasks, plus a preference item.
  - The pilot is for variance estimation and instrument validation only (power 0.14–0.22). It also runs the redraw task
    (§4.7).
- **Full study (after the deadline).**
  - NSX stimuli.
  - 2 primary arms, ≥16 participants × 16 circuits (power 0.93 for 0.60→0.75).
  - Every arm emitted as xschem `.sch` through I7's writer from its Schematic IR and rendered by xschem with the same PDK
    symbols, so the designer drawing is not re-rendered by a different tool (should-fix; decision D14).
  - Mixed-effects logistic and log-time models; statsmodels must be installed.
- **Ethics:** filing by 10-16 (I4). No recruiting before approval.

### 4.11 VLM instruments (secondary)

- Report the inter-judge κ (0.142 / 0.161 / 0.004) and each judge's κ against the designers' majority on the
  preference item.
- A judge is used in a claim only if the **lower bound** of its 95% CI for κ vs designers is ≥ 0.4.
- A 6–8-person pilot cannot calibrate judges, and the paper says so.

### 4.12 Interfaces

```python
# n2s.netlist
flatten_circuit(c, sep=".") -> Circuit                         # binds params per instance; fills hierarchy, Device.path

# n2s.agent
def prompt_netlist(c: Circuit) -> str      # the only serializer for LLM prompts; raises on a non-opaque c.name (E1)

# n2s.pdk
PDK_MAPS: dict[str, list[DeviceRule]]                          # 'sky130', 'sg13g2', 'gf180'
def lookup(model: str, pdk: str | None) -> tuple[str, tuple[str, ...]] | None   # I7 registry hook

# n2s.xschem  (evaluation freeze)
def read_sch(path: str, sym_dirs: list[str]) -> Schematic
def validate_reference(sch: Schematic, spice_text: str, pdk: str) -> dict       # topology/class/W,L,nf,m + pin coords
def wired_pin_share(sch: Schematic) -> float

# n2s.datasets
def make_condition(item: dict, condition: str, seed: int) -> dict
    # condition in {'raw','anon','desc','title','hier','anon_keepdesc'}
    # adds: condition, top_ports, net_rename, dev_rename, order_seed; caption per condition; name opaque
def nsx_locked(manifest: str, *, allow_unfrozen: bool = False) -> list[dict]   # sha256 + freeze-tag guard
def nsx_dev() -> list[dict]                                                     # P0 + NSX-dev-B

# n2s.labels  (I3)
def label_space(c: Circuit, gate: str = "g_free", mode=None) -> set[str]

# n2s.place  (with I6)
def canonical_order(c: Circuit) -> list[str]

# n2s.metrics  (evaluation freeze)
def order_agreement(sch, ref, tol=5.0) -> dict                 # {'tau_x','tau_y','tau','n_pairs_x','n_pairs_y'}
def ref_agree_kappa(sch, ref, n_perm=1000, seed=0) -> dict     # legacy ref_agree + own-slot chance + kappa
def grouping_ari(sch, ref, axis: int, tol=5.0) -> float
def pin_coords(sch) -> dict[str, dict[str, tuple[float, float]]]
def mirror_pairs_from_pins(pins, kinds, tol=5.0) -> set[frozenset]
def terminal_order_agreement(pins_gen, pins_ref, tol=5.0) -> float
def label_decisions(sch) -> set[str]
def label_f1(pred: set, gold: set) -> tuple[float, float, float]
def conventions(sch, c, st=None, ext=None, netmap=None, *, gt=None) -> dict

# n2s.pipeline
def evaluate(c, sch, st=None, via_drawio=True, *, gt=None) -> dict   # gt → no generator component; key
                                                                      # 'convention_score_internal'

# scripts/run_bench.py
load_set(name in {'newsrc_locked','newsrc_recent','newsrc_dev','anon_raw','anon_test_raw','align_hier', ...})
--condition {raw,anon,desc,title,hier}  --label-gate {g_free,g_name}  --timeout 1800

# scripts/nsx_tools  (standalone; must not import n2s)
nsx_mirror.sh, nsx_enumerate.py, nsx_count_sch.py, nsx_dedup.py, nsx_sample_freeze.py (drand, sealing),
nsx_netlist.sh (xschem sim + LVS mode), nsx_verify_netgen.sh, nsx_annotate_export.py
```

### 4.13 File-by-file changes

| File | Change |
|---|---|
| `src/n2s/netlist.py` (with I7) | Tokenizer; `.control`/`.lib` skipping; `\` continuation; X-card → PDK primitive; bus-instance names; `top_ports` from `*.ipin`/`*.PININFO`; hierarchical parameter binding with `params_raw`/`params`/provenance; `Circuit.hierarchy`, `Device.path`; ledger; hard error on unknown cards. |
| `src/n2s/pdk.py` (new) | sky130 and sg13g2 rules (MVP); gf180 (full). |
| `src/n2s/xschem.py` (new) | Reader, reference validation, `wired_pin_share`. |
| `src/n2s/datasets.py` | `make_condition`; opaque circuit names plus `item['title']`; `anon_keepdesc` keeps the round-2 behaviour; `nsx_locked`/`nsx_dev`; reject logs; novelty fields. |
| `src/n2s/agent.py` | `validate_intent` uses `labels.label_space(c, 'g_free')`; `declports` removed; `prompt_netlist(c)` with the opaque-name guard used at agent.py:88 and :247. |
| `src/n2s/baselines/llm_direct.py`, `eeschematic.py` | Use `prompt_netlist` (llm_direct.py:56, eeschematic.py:987). |
| `src/n2s/place.py`, `route.py` (with I6) | `canonical_order`; replace the name sorts at place.py:133 and 229; iterate in canonical order (place.py:150). |
| `src/n2s/recognize.py` | `classify_port` token-boundary rules, excluding flattened internal nets. Used only by the generator and the internal diagnostic. Docstring corrected. Frozen in the method tag. |
| `src/n2s/metrics.py` | `order_agreement`, `ref_agree_kappa`, `grouping_ari`, `pin_coords`, `mirror_pairs_from_pins`, `terminal_order_agreement`, `label_decisions`, `label_f1`; `conventions(gt=...)`; docstring no longer says "method-independent". |
| `src/n2s/pipeline.py` | `evaluate(gt=...)`; `convention_score_internal`. |
| `src/n2s/evals.py`, `scripts/run_evals.py` | Judge-vs-designer κ with CI; preference-item import. |
| `scripts/run_bench.py` | New `load_set` entries; `--condition`, `--label-gate`, `--timeout`; trivial label policies as methods; freeze guard; per-call model fingerprints. |
| `scripts/nsx_tools/*` (new) | §4.3. |
| `scripts/analyze_v3.py` (new) | X1–X8 tables; author-clustered bootstrap; cluster sign-flip tests; own-slot permutation; Holm; TOST. |
| `scripts/make_comprehension_study.py` (new, with I4) | Stimuli, Latin square, preference item, redraw task. |
| `data/locked/nsx_v1/` (new) | `projects.json`, `candidates.json`, `manifest.json.enc`, `LICENSES/`. Cell files only where the licence permits, otherwise download scripts. |
| `prereg/NSX_v1.md` (new) | §4.3. |
| `tests/round3/test_I8_*.py` | The five files of §2.1 are the acceptance suite. Retired: `test_I8_eval_noncircular.py::test_convention_score_does_not_rank_rules_above_the_human_reference`. |
| `paper/sections/{abstract,setup,experiments,results}.tex` | §8. |

---------------------------------------------------------------------------------------------------------------------

## 5. Minimum viable version and executable schedule (review must-fix 11)

**Go/no-go gates.**

| Gate | Date | Condition | If it fails |
|---|---|---|---|
| **G0** | 10-16 | The user approves (D1) a user-space conda env on pw-server from litex-hub (xschem 3.4.4, netgen 1.5.272, ngspice 39.3, magic 8.3.465, open_pdks.sky130a 1.0.471) plus an IHP-Open-PDK clone. Ethics filed (I4). The repository mirroring is approved (D2). | NSX leaves the DAC paper. The paper reports the development-exposed conditions only (AG `anon_raw`/`anon_test_raw`; ALIGN and LTspice under C-raw and C-title) and states that no locked new-source test exists. |
| **G1** | 10-17 | Candidates published (T1 ≈ 10-16); beacon round R reached; dev split and sample drawn; **sealed manifest hash published**. Needs only `nsx_tools` and GitHub, no EDA toolchain. | Retry daily. If no manifest exists by 10-20, NSX becomes a descriptive pilot. |
| **G2** | 10-20 | The toolchain works. xschem netlists ≥80% of P0 + NSX-dev-B cells and ≥80% of all candidates in both PDKs (blind; the reference netlists of the sampled cells are produced in the same batch). | Fall back to sky130 only (open_pdks from litex-hub). If sky130 also fails: use only the committed netlists (reference a), flagged; no L1. |
| **G3** | 10-27 | Ingest coverage of the parser with the PDK map on NSX-dev-B ≥ 0.85 (accepted / attempted) per PDK. | NSX is reported as a descriptive pilot: no confirmatory claim; the ITT tables are still published. |
| **G4** | 10-28 / ≤10-30 | `v3-method-freeze` (I1, I2, I3, I4 config, I6 MVP, I7 parser, `g_free`, `canonical_order`); `v3-eval-freeze`; pre-registration final. | Items that miss the freeze are excluded or evaluated in a labelled re-run. |
| **G5** | 11-05 | One-shot runs complete (timeout 1800 s per cell and method; a timeout is a failure). | Report the completed subset by ITT, with denominators. |
| **G6** | 11-08 | The abstract text is fixed from results available on 11-08. **It must not depend on NSX or study outcomes.** Two variants are prepared in advance: NSX done / NSX descriptive. | Use the "descriptive" variant. |

**Calendar.**

| Dates | Work | Owner / depends |
|---|---|---|
| 10-14 → 10-16 | Decisions D1–D3; ethics filing; `nsx_tools`: mirror (retries), enumerate, `.sch` count, within-pool dedup, licences, caps, ceiling set-aside; publish T1 hashes; anonymized OSF skeleton | I8, user |
| 10-14 → 10-21 | Parser, PDK map and parameter binding on **P0 only** (NSX-dev-B after G1); `make_condition` and the title policy; `g_free`; `canonical_order`; `classify_port`; metrics; `evaluate(gt=)`; all five I8 test files green | I7, I3, I6, I8 |
| 10-15 → 10-20 | Conda env and PDKs; xschem netlisting of P0, NSX-dev-B and all candidates (blind); reader development on P0 + NSX-dev-B | I8 (G2) |
| 10-17 → 10-27 | Class keyword labels and second rater; reference quality ratings and structure annotation of the sampled cells (custodian-decrypted, annotators only); pilot stimuli (I4) | annotators, I4 |
| 10-27 → 11-07 | Pilot study, if approved: 6–8 designers, 8 circuits, 3 arms, preference item, redraw task | I4, I8 |
| 10-28 / ≤10-30 | G4 freezes; unseal | all |
| 10-30 → 11-05 | **One-shot runs** on NSX (C-raw, C-anon; C-desc where available): ANCHOR ×3 LLM repeats; Rules-BoN; Rules-BoN+L; I3 controls; trivial policies; Weave; ELK. AG `anon_raw`/`anon_test_raw`. Optional: ALIGN (≤45 devices) and LTspice under C-raw vs C-title (D7). | I8 |
| 11-03 → 11-08 | netgen L2 for all methods, L1 for ANCHOR if the I7 writer is in the freeze; metrics; `analyze_v3.py` | I8 |
| 11-08 → 11-11 | Abstract (G6) | I8 |
| 11-11 → 11-18 | Paper sections, limitations, artefact manifest | I8 |

**MVP scope**:
- **Primary**:
  - ingest coverage (R1);
  - fidelity among accepted cells (R2, descriptive);
  - X+Lw for ANCHOR vs the strongest I3 control on C-raw (H2) and C-anon (H3, subject to the activity check);
  - τ-b vs designer drawings on C-raw with content-free baselines and the ceiling if G-ceiling passes.
- **Secondary**:
  - Weave and ELK;
  - ARI, mirror F1, terminal order;
  - label-style F1 (C-anon, next to the trivial policies);
  - VLM κ;
  - the convention score in an appendix with the human values;
  - the leakage audit table.
- **Hierarchical cells:** verified, descriptive, not drawn hierarchically.
- **Dropped from the MVP:**
  - gf180 and the XL tier;
  - per-cell hierarchical drawing;
  - a second full annotator;
  - the full study (N ≥ 16) — **the professional-comprehension gap stays open in the DAC submission, and the paper says
    so**;
  - VLM validity claims;
  - xschem rendering of all arms.

---------------------------------------------------------------------------------------------------------------------

## 6. Baseline fairness under the new rules

1. **Same input.** The same parsed Circuit (frozen parser and PDK map), the same title-free serialization, the same
   condition, the same shuffled order and renumbered names, and the same typed `top_ports` and rails. No method sees a
   README, caption or title except under C-desc or C-title.
2. **Same label space.** Every label policy (LLM, I3 controls, trivial policies) chooses from `label_space(c, 'g_free')`.
   Budgets and seed schedules are matched as I3 specifies.
3. **Same selection objective where shared.** Rules-BoN, Rules-BoN+L and ANCHOR select with the same frozen I4 config.
   Any metric that is also in a selection objective is labelled in the tables (E3).
4. **External baselines.**
   - Weave and ELK get the same port-name labels and junction-dot handling as in round 2.
   - Generic MOS/R/C symbols for PDK primitives in every method's draw.io output.
   - Mirroring and terminal order are measured from pin geometry, so no flip encoding is favoured.
5. **Same verification.** The same netgen references and contract. Cross-method claims use L2; ANCHOR's L1 is extra.
6. **Same resources.** 1800 s per cell and method, the same CPU count; a timeout is a failure.
7. **Failures counted.** Every failure, timeout and reject has its denominator. Paired geometric tests use the cells
   where both methods drew, and the excluded counts are reported.
8. **LLM variance.** 3 repeats (seed offsets 0, 1, 2); the per-cell mean enters the tests; model fingerprints are logged
   per call. A silent model update invalidates the one-shot run and is reported.
9. **Data exposure declared.** AG, ALIGN and LTspice are development-exposed. Only NSX-v1 is confirmatory. Round-2
   numbers computed with the old `anonymize`, `classify_port`, name gate or titles are labelled as such.

---------------------------------------------------------------------------------------------------------------------

## 7. Experiments, metrics and statistics

**Common rules**:
- Paired over cells.
- Author-clustered bootstrap CIs (10 000 resamples).
- Cluster sign-flip permutation tests (10 000) on mean paired differences.
- Holm correction within each family.
- TOST with pre-declared margins.
- LTspice analyses are clustered by isomorphism class.

### X1 — Locked new-source evaluation (NSX-v1; confirmatory)

- **R1, ingest coverage (primary; review must-fix 10).**
  - Accepted / rejected, with the reason (ledger category), per PDK × tier and for H, by ITT.
  - Claim rule: "ANCHOR ingests real open-PDK netlists" only if the author-clustered lower 95% bound of the acceptance
    rate is ≥ 0.85.
- **R2, fidelity among accepted cells (descriptive framework property).**
  - `exact_topo`, `exact_bound`, `exact_attr` and `verified` at L2 (all methods) and L1 (ANCHOR).
  - Not a comparative headline: every verified method saturates on the round-2 sets (§2.3 F).
- **H2, LLM label contribution on realistic input (C-raw).**
  - X+Lw per cell (crossings plus wire-replacing label symbols; X and Lw also reported separately, I4 terms), ANCHOR vs
    the strongest non-LLM label control named in the pre-registration.
  - One-sided superiority, α = 0.05.
  - Non-inferiority of `verified` with δ = 0.03.
- **H4, external baselines.** X+Lw and crossings vs Weave and vs ELK (family of 2, Holm).
- **Strata (descriptive, with CIs):** PDK; tier; novelty (iso-seen / near / novel); class seen vs unseen; post-cutoff.

### X2 — Conditions

- **H3.**
  - The H2 contrast on C-anon, plus the C-raw minus C-anon interaction (cluster sign-flip on difference-of-differences).
  - Tested only if the activity check passes (§4.5). Otherwise reported as not testable.
  - Pre-registered wording: "if H3 is null while H2 is positive, the contribution depends on meaningful names".
- **X2b, title effect (development-exposed; optional D7).** ALIGN (≤45 devices) and LTspice under C-title vs C-raw with
  the frozen method: Δ X+Lw, Δ label set, and the circuit_type echo rate.
- AG `anon_raw` / `anon_test_raw` (secondary). C-desc where available.

### X3 — Hierarchy (descriptive)

- On the H stratum and on the ALIGN VCOs once parsed:
  - hierarchy-preserving exactness (flat, per cell, and resolved parameters);
  - parameter-binding coverage (`unresolved` count, ALIGN today: 89/1576);
  - crossings;
  - runtime vs the flattened run.

### X4 — Agreement with designers' drawings

- Scope: NSX flat cells with an accepted reference, on C-raw (primary) and C-anon.
- Primary: τ-b (mean of the axes), ANCHOR vs the strongest control. TOST equivalence margin ±0.10.
- Family: ANCHOR vs Weave and vs ELK (Holm).
- Secondary: row and column ARI, mirror F1, terminal-order agreement.
- Each method's own-slot permutation p-value.
- Content-free baselines; the ceiling and the ratio to it; legacy `ref_agree` with own-slot κ.
- Label-style F1 on C-anon, next to every trivial policy and the designers' density (§4.5 rule).
- LTspice secondary (development-exposed, no ceiling).

### X5 — Circularity diagnostics

- `convention_score_internal` with the human value.
- Per-rule designer compliance against the §4.8 threshold.
- Conventions recomputed with `gt_structures`.
- Recognizer precision and recall vs the annotations (also measures I6's conflict problem).
- Inter-annotator κ.
- Exploratory Spearman of each automatic metric with the pilot composite (no claim).

### X6 — Comprehension (with I4)

- Pilot, descriptive (§4.10).

### X7 — VLM calibration

- §4.11.

### X8 — Leakage and exposure audit table

- For every evaluation set:
  - source and licence; development exposure;
  - isomorphic / near / class overlap with development;
  - caption, title, names, PDK models and hierarchy present;
  - rejects with reasons;
  - within-set isomorphism clusters.
- Reproduced by `I8_dataset_audit.py` and `nsx_dedup.py`.

**Margins** (pre-registered):
- δ_verified = 0.03;
- label-style superiority ΔF1 ≥ 0.05;
- X+Lw non-inferiority +0.5 per cell (about 8% of Rules-BoN's AG-test mean);
- τ-b equivalence ±0.10;
- rule compliance 0.90 / 0.80;
- ingest 0.85;
- activity 25%.

**Compute budget** (should-fix).
- NSX MVP: ≤56 cells × (ANCHOR 3 repeats × 2 conditions + about 7 non-LLM methods × 2 conditions).
- A3_test medians: agent_labels 91 s, Rules-BoN 170 s.
- Estimate: about 40 CPU-hours, or about 3 h on 16 workers.
- LLM calls: about 340 planner calls on NSX, plus 270 on the AG anonymized arms, plus about 520 for the optional X2b.
  There is no critic in agent_labels.
- The budget is pre-registered. Calls are cached, and the cache key includes the prompt, so a re-run is free and exact.

---------------------------------------------------------------------------------------------------------------------

## 8. Paper claims

### 8.1 What the paper can say now, reworded from round-2 data

- "On a random, non-duplicated held-out split of the same AnalogGenie source (same functional classes, generic models,
  descriptions available), ANCHOR's geometric gains persist."
- "The ALIGN and LTspice runs had no description, but the circuit title (a functional name) was part of the prompt.
  The LLM's stated circuit type repeated title words in 30/33 and 48/54 circuits."
- "In the anonymized arms the LLM proposed label nets in 87/90 circuits, but the name rule removed all of them, so those
  arms measured the rule-based pipeline."
- State the VLM inter-judge κ (0.14 / 0.16 / 0.00), and that no designer study has been completed.

### 8.2 Claims the paper may make after the fix, conditional on outcomes

1. "NSX-v1: N cells from k projects in 2 open PDKs, sampled with a drand-derived seed, the manifest sealed before the
   method freeze. The frozen parser accepted a% (lower bound …) of the cells. Among accepted cells, ANCHOR's output was
   independently verified under the full contract for x% (L1)." Failures are listed by cause.
2. "Relative to the strongest non-LLM label control, ANCHOR changed X+Lw by Δ [CI] on raw netlists and by Δ' [CI] on
   fully anonymized netlists." Called a contribution only where significant. If H3 is null or untestable, the paper
   says the contribution depends on names.
3. "Against the designers' own xschem drawings (order-blind input), ANCHOR's device-order agreement was τ = … (chance 0;
   designer–designer ceiling …), mirrored-pair F1 …, vs control … and Weave …."
4. "Label-style agreement on anonymized input: F1 … vs label-all … and the best non-LLM control …; designers label
   3.4% of nets." A designer-like claim is made only under the §4.5 rule.
5. "A pilot with n designers (descriptive) …"
6. "Hierarchical inputs: m of M processed with per-instance parameter binding and hierarchy-preserving verification;
   drawings are flat."

### 8.3 Claims the paper must not make

- That the round-2 ALIGN or LTspice runs show behaviour without a description (they had the title).
- That the anonymized round-2 arms show robustness to unnamed netlists, or say anything about the LLM.
- That the convention score or any of its rules measures designer conventions or readability. That it is independent
  of the method (it is in the selection objective with weight 10).
- That `ref_agree` 0.589 vs 0.596, or any raw-order agreement, shows designer-like layout. Netlist order alone reaches
  τ_x 0.420, and the raw fraction has chance 0.36–0.44.
- That label choices are designer-like from F1 on named input or on LTspice (9 positives; the leak policy reaches 0.340).
- That exactness rates distinguish methods.
- Generalization to industrial or proprietary PDKs, to professional designers' conventions (NSX is student, hobby and
  shuttle work), or to complex hierarchy (verified, drawn flat).
- That VLM preference reflects designer preference, unless X7 supports it.
- That the pilot shows a comprehension benefit. That any automatic metric predicts comprehension.
- "Unseen classes" or "post-cutoff" generalization, unless the strata are large enough. Otherwise descriptive.

---------------------------------------------------------------------------------------------------------------------

## 9. Risks

1. **Tooling.** If D1 is not approved, G0 fails.
   - The litex-hub builds date from 2024-02 and may be older than 2025 repositories, with risks of symbol or model drift
     and xschem format differences.
   - Mitigation: per-cell PDK pinning through volare/ciel when the litex-hub version mismatches; `ref_inconsistent`
     flags. A home-made `.sch` netlister is not acceptable as the reference (circularity).
2. **GitHub is intermittent** (90 s timeouts in the morning, 1 s in the afternoon). Mitigation: mirror with retries,
   starting today.
3. **Freeze collision.** The I1/I2/I3/I6/I7 fixes must land by 10-28. I6 proposes 11-01 (D3). Whatever misses is
   excluded or re-run under a label.
4. **Parser rejects on NSX after the freeze.** They shrink N and bias toward simple cells. ITT and per-stratum reject
   rates handle the reporting. NSX-dev-B (a random 15% of projects) estimates the reject rate before the freeze (G3).
5. **The dev split reduces N.** The G-fill fallback applies. sg13g2 L may be thin.
6. **Sealing practicality.** The custodian must decrypt for the annotators. A leak of the manifest to developers is
   recorded as a protocol deviation.
7. **Prompt changes invalidate the LLM cache** for ALIGN and LTspice (AG is unchanged by design). New calls cost money
   and time; they are budgeted (§7).
8. **`g_free` changes ANCHOR on named input** (44% of proposals dropped as single-pin). Round-2 numbers no longer
   replicate. Declared (D4; I3).
9. **Order invariance lowers agreement** (0.420 → 0.275 on LTspice). The lower numbers are reported.
10. **Negative outcomes.** H2/H3 may be null, the activity check may fail, the label rule may fail. The pre-registration
    obliges reporting, and the framing is prepared (D13).
11. **Reader errors** (flip, rotation, `lab_pin`, buses). Mitigation: two-way validation (attributes plus pin
    coordinates).
12. **People.** Annotators, raters, redraw designers and pilot participants may not be available in time. Fallback: one
    annotator on a subset; no ceiling → contrasts only; no pilot → an explicit statement.
13. **Contamination.** Public schematics, including designers' label choices, may be in the pretraining data. The
    post-cutoff stratum is small.
14. **Double-blind anonymity** of the pre-registration (hash-only fallback).
15. **Runtime** of hierarchical cells. They are capped at 80 flattened devices in the MVP, and timeouts count as
    failures.

---------------------------------------------------------------------------------------------------------------------

## 10. Effort estimate (person-days of I8-owned work; I7 parser, I3 controls and I4 instrument not included)

| Item | MVP | Full |
|---|---|---|
| Tooling: conda env, PDK pinning, statsmodels | 1.5 | 2 |
| `nsx_tools`: mirror, enumerate, `.sch` count, dedup, licences, caps, ceiling set-aside | 3 | 3.5 |
| Beacon draw, dev split, sealed manifest, freeze guard, pre-registration | 1.5 | 2 |
| xschem reference netlisting, reader, two-way validation | 3 | 4 |
| `make_condition` (raw, anon, desc, title), opaque names, prompt tests | 1.5 | 1.5 |
| `g_free` integration and activity check (with I3) | 0.5 | 0.5 |
| Metrics (τ-b, legacy κ, ARI, pin-geometry mirrors, terminal order, label F1, baselines), `evaluate(gt)` | 2.5 | 3 |
| `canonical_order` (with I6) | 1 | 1 |
| Hierarchical parameter acceptance and C-hier verification wiring (binding implemented by I7) | 0.5 | 1.5 |
| Annotation, rating, redraw coordination (people time included) | 3 | 7 |
| netgen verification (L2; L1 with the I7 writer) | 1.5 | 2 |
| One-shot runs and analysis | 2.5 | 3.5 |
| Paper text, artefact | 1.5 | 2 |
| Study stimuli and pilot (I8 share) | 1.5 | 4 |
| gf180, XL, hierarchical per-cell, xschem rendering of all arms | — | 4 |
| **Total** | **25** | **≈ 42** |

The calendar, not compute, is the bottleneck. Toolchain approval, ethics and people decide whether the MVP holds.

---------------------------------------------------------------------------------------------------------------------

## 11. Dependencies

- **I1**: the full-fidelity contract (`exact_topo`/`exact_bound`/`exact_attr`), resolved literals plus provenance in
  flattened scopes. Needed for R2 and the netgen property check.
- **I2**: fixed port bindings and `verified`. Needed for `evaluate(gt)` ports and netgen pin matching.
- **I3**: `labels.label_space` with `g_free`, the strongest non-LLM controls and the matched budgets (H2, H3, label-style
  F1).
- **I4**: the frozen selection config, the X and Lw definitions, the recognizer-free task ground truth, the study
  instrument, the ethics filing and the renderer freeze.
- **I6**: the conflict-resolved recognizer, `Circuit.hierarchy` and `Device.path`, `canonical_order` jointly, and
  hierarchical drawing (stretch).
- **I7**: the parser, ledger, PDK registry hook, parameter binding (§4.2), the xschem writer (L1, study rendering) and
  the conda xschem env.
- **I5** (informational): whole-system comparisons on NSX still confound mechanisms; I5's factorial attribution is not
  replicated on NSX in the MVP.

---------------------------------------------------------------------------------------------------------------------

## 12. Decisions that need the user

1. **D1 — Toolchain on pw-server.** Approve a user-space conda env from litex-hub (xschem 3.4.4, netgen 1.5.272, ngspice
   39.3, magic 8.3.465, open_pdks.sky130a 1.0.471; roughly 100 MB to a few GB with the PDK) plus a git clone of
   IHP-Open-PDK at a pinned tag (no root, no Docker). Recommended. The alternative is to start the Docker daemon (a
   system service change) and pull IIC-OSIC-TOOLS (tens of GB). Shared with I7 and I1/I2 (netgen).
2. **D2 — Mirroring** about 60 public repositories at pinned SHAs onto pw-server (data2 has 282 GB free), and the licence
   policy.
3. **D3 — Freeze dates and custodian.**
   - Manifest seal ≈10-17.
   - Method freeze 10-28 (I6 proposes 11-01; one date is needed).
   - Evaluation freeze ≤10-30.
   - Who holds the sealing passphrase (proposed: the user).
4. **D4 — `g_free` replaces the name gate in the method** (with I3). Labels may then sit on auto-named nets, and 44% of
   the current proposals are dropped as single-pin.
5. **D5 — Order-invariant placement** (`canonical_order`, with I6). Round-2 agreement numbers fall.
6. **D6 — The convention term in `agent.score`.** Keep weight 10 as a declared house style (recommended), or re-weight
   rules below designer compliance before the freeze. Either way it leaves the evidence.
7. **D7 — Opaque circuit names** for ALIGN and LTspice: their prompts change and need new LLM calls. Also: run the
   optional X2b title-effect experiment (about 520 calls)?
8. **D8 — Backbone and training cutoffs** (claude-sonnet-5; judges gpt-6-astra and grok-4.6) for the post-cutoff
   stratum.
9. **D9 — People.** Class labels (1 + a second rater on 30%); structure annotator; 2 reference-quality raters; 2
   redraw designers; pilot participants (with I4). All are blind to tool outputs.
10. **D10 — Pre-registration venue.** OSF anonymized view-only registration, or a hash-only commitment.
11. **D11 — Artefact redistribution.** Cell files with licences, or manifests plus download scripts.
12. **D12 — Accept G3.** If ingest coverage on NSX-dev-B is below 0.85 on 10-27, NSX becomes descriptive.
13. **D13 — Abstract strategy.** Two prepared variants; no dependence on NSX or study outcomes. If H2/H3 are null, the
    headline is framework fidelity (R1, R2) and independent verification, with LLM labelling as an optional component.
14. **D14 — Full-study rendering.** Emit every arm as xschem `.sch` through the I7 writer and render with xschem, rather
    than re-rendering the designer drawing in draw.io.

---------------------------------------------------------------------------------------------------------------------

## 13. Response to review_c

### Must-fix

| # | Review item | Verified? | Resolution |
|---|---|---|---|
| 1 | The title reaches the LLM; ALIGN and LTspice ran with a description; C-raw must strip the title; E1 must cover the prompt text | **Confirmed and extended.** agent.py:88/247 + netlist.py:91; also `llm_direct.py:56`, `eeschematic.py:987`. The LLM echoes title words in 30/33 ALIGN and 48/54 LTspice cached plans. Corrects the earlier I8 claim (§2.3 A). | Opaque `Circuit.name` enforced by a guard in the single prompt serializer `prompt_netlist`; C-raw strips title, comments, paths and PININFO and renames cells; a separate C-title arm (X2b); E1 covers every LLM prompt; tests `test_llm_prompt_carries_no_circuit_title`, `test_raw_condition_*`, `test_anon_condition_*`. Paper wording §8.1. |
| 2 | Label F1 leaks the reference through names | **Confirmed** (9/9 designer label nets lie in the 44-net name-admissible set; label-all 0.340 vs ANCHOR 0.320). The reviewer's script was tautological on this point; the fact holds by the independent count. | Primary only on C-anon; trivial policies, I3 controls and the designers' density (0.034) always shown; minimum support of 20 nets in 10 cells; called "label-style agreement" (§4.5). Under `g_free`, label-all drops to 0.066. |
| 3 | Name gate decides X2 in advance; `p<k>` vs `n<k>` leaks port identity; show that anon reruns are not trivially equal | **Confirmed**, and the cause is located: the model proposed labels in 87/90 anonymized cells; `g_name` kept 0; `g_free` keeps 251 nets in 66/90 (§2.3 B). | `g_free` frozen in the method (with I3); C-anon uses uniform `n<k>` for every non-rail net with structured `top_ports`; pre-registered activity check (≥25% of cells differ from the strongest control) gates H3. |
| 4 | Chance per method and per circuit by own-slot permutation | **Confirmed** (own-slot chance 0.358–0.440; κ ANCHOR 0.355, Rules-BoN 0.366, Weave 0.130, ELK 0.109). | Kendall τ-b, whose own-slot expectation is exactly 0 (proof §4.7(a); verified |mean| ≤ 0.004 for all 7 sources). Legacy `ref_agree` only with per-method, per-circuit own-slot κ (1000 permutations). Per-method own-slot permutation tests. Test: `test_reported_order_agreement_has_zero_expectation_under_own_slot_permutation` (today 0.469 / 0.404). |
| 5 | Mirroring by "opposite flip" repeats the representation bias; rail/flow by recognizer roles | Agreed. | Mirror pairs from pin coordinates (reflection about a common axis, matching); terminal-order agreement by pin identity, no roles; default-orientation baseline. Tests `test_mirrored_pairs_are_defined_by_pin_geometry_not_flip_flags`, `test_terminal_order_agreement_uses_pin_identity_only`. |
| 6 | No validity anchor; "human = 1.0" is a tautology | Agreed. LTspice has no independent pair (`I8f_hh_ceiling.out`). | Ceiling: cross-project pairs set aside before sampling (gate ≥6 pairs) plus a 2-designer redraw task on 8 NSX-dev-B cells. Pre-registered quality screen (`wired_pin_share` ≥ 0.5 and blind rating ≥ 3/5 by 2 raters). Every metric reported as absolute, chance, ceiling and ratio. "Human = 1.0" demoted to a unit test. |
| 7 | `gt_structures` removes only half the circularity; rule compliance; state that the score stays in `agent.score` | Agreed. | Rule-wise designer compliance with a pre-registered threshold (≥0.90, lower bound ≥0.80) on NSX references with annotated truth. Convention score removed from every readability claim, renamed internal, appendix only. The paper states that it remains in `agent.score` with weight 10 (§4.8). |
| 8 | Lock integrity (a)–(e) | Agreed. | (a) P0 PDK collateral now, and NSX-dev-B = 15% of projects drawn by the beacon, disjoint from NSX. (b) drand quicknet round fixed by formula after the candidate hash is public (reachable, §2.3 H). (c) OSF anonymized or hash-only pre-registration. (d) `v3-eval-freeze` separate from `v3-method-freeze` (E9). (e) Manifest sampled from toolchain-free `.sch` counts and **sealed ≈10-17, before the method freeze**; plaintext hash published; custodian. |
| 9 | Hierarchical parameter fidelity unspecified | **Confirmed**: netlist.py:350–361; ALIGN 89/1576 devices in 8 designs unevaluated; synthetic test fails. | Per-instance binding with dialect precedence, a whitelisted evaluator, `params_raw` + `params` + provenance + `mult`; flat and per-cell verification. MVP statement: C-hier verifies hierarchy and does not evaluate hierarchical readability (§4.2). Test `test_flatten_binds_subckt_defaults_instance_overrides_and_params`. |
| 10 | Exactness rate is not a useful primary | **Confirmed** (A3_test 90/90 for every verified method). | R1 ingest coverage is a primary result with a claim rule (lower bound ≥ 0.85). R2 fidelity is descriptive. The comparative primaries are geometry (H2, H3, H4) and designer agreement (X4). |
| 11 | Executable schedule with go/no-go gates | **Partly superseded by the probe.** xschem and netgen are still absent and Docker is still inactive, but GitHub is reachable today (1 s) and **litex-hub provides xschem, netgen, ngspice, magic and open_pdks sky130/gf180 without Docker** (§2.3 H). | Gates G0–G6 (§5): toolchain approval 10-16; sealed manifest 10-17 (no toolchain needed); toolchain plus netlisting 10-20 with a sky130-only fallback; ingest coverage on NSX-dev-B 10-27, otherwise descriptive; freezes 10-28/30; abstract fixed 11-08 without depending on NSX. |

### Should-fix

| Item | Resolution |
|---|---|
| xschem netlisting specification and the corner cases | Simulation-mode netlist as input; LVS netlist only for netgen; pinned xschemrc, library path, builds; tests for buses, quoted expressions, 3-terminal resistors and IHP HBTs (fail today); `spice_ignore`/`lvs_ignore`, dummies and PININFO added when the toolchain lands (§4.2). |
| Reader validation without parasitic parameters | Topology, class, W/L/nf/m plus pin coordinates (§4.7). |
| Render every method with xschem | Full study, through the I7 writer (D14). The pilot uses I4's renderer on development-exposed stimuli, with no xschem designer drawing involved. |
| Record the backbone and judge cutoffs; post-cutoff stratum is descriptive | §4.3, D8. |
| `class_seen` by keyword rules plus a second rater | §4.3. |
| Runtime, timeouts, API budget, parallelism | 1800 s timeout as a failure; budget in §7; hierarchical cells capped at 80 devices. |
| VLM κ lower bound; a pilot cannot calibrate judges | §4.11. |
| Freeze `classify_port` in the method tag; label round-2 numbers | §4.13, §6.9. |
| Type-preserving, order-free renaming; shuffle C-raw too | §4.4; test `test_raw_condition_is_order_free_*`. |
| C-desc written blind and hash-locked | §4.4 (stored in the sealed manifest). |
| Paper now: titles in ALIGN/LTspice; anonymized arms disabled the LLM | §8.1, with the cached-response evidence. |

### Residual reviewer attacks (acknowledged in the paper's limitations)

- NSX is open-source student, hobby and shuttle work in open PDKs. Nothing is shown for industrial netlists,
  proprietary PDKs or production-scale hierarchy.
- Agreement with designers' drawings is style agreement. Without the full study, readability claims stay geometric.
- On name-stripped input the LLM label role may add nothing over strong non-LLM controls (H3 may be null or untestable).
- Hierarchy is verified but drawn flat.
- About 56 cells, clustered by author, with many strata: most stratified results are descriptive. A non-significant
  difference is reported as inconclusive, not as "no effect".
- Contamination by pretraining on public schematics. The post-cutoff stratum is too small to exclude it.
- Lock credibility after the survey. Mitigated by the disjoint, beacon-drawn dev pool, the sealed manifest and the
  separate evaluation freeze; not eliminated.
- One LLM backbone; VLM evidence remains essentially non-informative.
- Whole-system comparisons against Weave and ELK still confound representation, placement, routing and search (I5).

---------------------------------------------------------------------------------------------------------------------

## Appendix — locations

- Design: `E:\DAC_ANCHOR\Netlist2Schematic\refine-logs\round3\I8_design.md` (this file).
- Tests (local): `E:\DAC_ANCHOR\Netlist2Schematic\tests\round3\`:
  - `test_I8_benchmark_protocol.py`
  - `test_I8_pdk_hierarchy_inputs.py`
  - `test_I8_eval_noncircular.py`
  - `test_I8_revised_acceptance.py`
  - `test_I8_final_contract.py`
- Server:
  - original analysis: `/media/lenovo/data2/netlist2schematic/r3/I8/` (`run_tests.sh`, `run_py.sh`, `I8_*.py/.out`);
  - previous round: `r3/I8/final/` (`I8f_*`);
  - this round: `r3/I8/final_c/`:
    - `run_tests.sh`, `run_py.sh`;
    - `I8c_checks.py/.out`, `I8c_anon_cache.py/.out`, `I8c_align_params.py/.out`;
    - `I8c_probe.sh/.out`, `I8c_conda.sh/.out`;
    - `test_I8_final_contract.py`, `I8c_pytest.out`.
- Reviewer's checks: `r3/I8/review/`, `r3/I8/review_c/`.
