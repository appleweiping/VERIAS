# I2 - Equivalence with fixed port and name bindings (final design, round 3b)

Owner: I2. Status: final design after the second review. Date: 2026-10-14.

Server workspaces (all under `/media/lenovo/data2/netlist2schematic/r3/I2/`):
- `.` (analysis stage);
- `final/` (first final stage, v2 prototype);
- `review_rv/` (reviewer's probes);
- `fin2/` (this stage, v3 prototype with the final rules).

Tests:
- `tests/round3/test_I2_port_binding.py` (analysis stage);
- `tests/round3/test_I2_contract_r3.py` (first final stage);
- `tests/round3/test_I2_final_r3b.py` (this stage).

All numbers in this document come from runs whose outputs are in `fin2/`, unless a section names another file.

## 0. Summary

**What was wrong.** The round-2 "exact" check is an anonymous graph isomorphism. A net node carries only its rail
class and a device node only its kind. The port check only asks whether a name string occurs somewhere in the drawing.

**The new contract.** This design replaces that with an LVS-style contract checked on what the emitted file **shows**.

- **Soundness (`exact_bound`).** The circuit re-extracted from the visible content corresponds to the netlist under
  fixed anchors:
  - every visible net name, rail name and device instance name denotes the netlist object of that name;
  - a text-less ground glyph denotes SPICE node `0`, or a declared global ground named in a visible legend;
  - a 3-terminal MOS symbol is legal only where ONE shared implied-bulk rule, used by both the generator and the
    verifier, resolves it to a named, drawn rail.
- **Completeness (`interface_complete`).** Every interface port and every rail domain is shown by name.
  Completeness is reported natively (method output) and after the shared baseline annotation.
- **Verified.** `verified = exact_bound AND interface_complete AND (exact_attr if I1 attributes apply) AND NOT
  verify_undecided`.

**What the re-verification with the final rules shows** (v3 prototype, 3,693 saved drawings, 19 runs; section 7 E2).
These are the facts that must-fix 1 asked for:

- **ANCHOR is not 100% sound.** 69 of its 807 published drawings imply a bulk rail that is drawn nowhere. The
  analysis prototype passed them through a free pseudo-net. Per run:

  | Run | Unsound / n |
  |---|---|
  | AG-dev | 11/90 |
  | ALIGN | 1/33 |
  | B3 | 6/45 |
  | each of the 6 C3 arms | 6/45 |
  | E3_anon | 5/45 |
  | E3_anon_decl | 5/45 |
  | T3 | 5/30 |

  Rules, Rules-BoN and ELK fail on the same circuits. Weave never implies an undrawn rail: its LTspice 3-terminal
  shape ties bulk to source. Weave is sound on 90/90 AG-dev and 30/30 T3.
- **The ground glyph.** Under the strict ground rule, AnalogGenie drawings fail for every method as published: 0/90
  AG-dev and at most 1/90 AG-test. AG has no node `0`, and VSS is drawn as a text-less ground glyph. A visible,
  declared ground alias (a legend line) makes them sound again without any change of geometry. Whether to adopt it is
  decision D1.
- **The correspondence is unique on all 3,189 sound drawings** (orbit size 1). The round-2 convention scores were
  computed through a name-inconsistent automorphism in 43 drawings.

**Effort.** The minimum viable version (MVV) is about 9 working days and lands by the 2026-10-28 method freeze.

---

## 1. Problem statement and reproduction

### 1.1 The user's point

The isomorphism ignores net names, and the port check only counts whether the names appear. Swapping the `vinp`/`vinn`
labels of a generated drawing still gives `exact_strict=True` and `ports_named=3/3`. Differential inputs, feedback
ports and several supply domains need an equivalence check with **fixed port bindings**.

### 1.2 Reproduction

`<py>` = `/media/lenovo/data2/anaconda3/envs/n2s/bin/python`; tests run with `PYTHONPATH=dev/src`, i.e. on the
round-2 code.

| Test file | Result on round-2 code | Log |
|---|---|---|
| `test_I2_port_binding.py` (analysis) | 15 failed (50.26 s; reviewer re-run 9.23 s) | `r3/I2/pytest_I2.log` |
| `test_I2_contract_r3.py` (first final stage) | 22 failed, 11 passed (8 GUARD + 3 name cases that already round-trip) | `r3/I2/final/pytest_contract_r3.log` |
| `test_I2_final_r3b.py` (this stage) | **14 failed, 1 passed (GUARD), 12.79 s** | `r3/I2/fin2/pytest_final_r3b.log` |

Command: `cd r3/I2/fin2 && PYTHONPATH=/media/lenovo/data2/netlist2schematic/dev/src <py> -m pytest -q -p no:cacheprovider -rA --tb=line test_I2_final_r3b.py`

**Observed failures, analysis file** (unchanged; full list in the analysis JSON):

| # | Test | Observed on round 2 |
|---|---|---|
| 1 | `vinp`/`vinn` port texts swapped in the `.drawio` | `exact_strict` True/True, `ports_named` 4/4, `ged_sim` 100, `conn_f1` 1.0, `convention_score` 0.9167 on both. The extracted netlist says `M1.g='vinn'`. |
| 2 | `ports_named` after the swap | 4 of 4 |
| 3, 4, 6 | `equivalent()` with M1/M2 gates exchanged; `dvdd`/`avdd` exchanged; loads moved between `0` and `vee` | True |
| 5 | `avdd`/`dvdd` rail texts swapped | `exact_strict` True |
| 7 | lone `vee` | drawn as a text-less ground and re-read as `'0'` |
| 8 | starved ring oscillator | `vccx` never drawn; bulks re-read as the invented `vdd`; `exact_strict` True |
| 9 | same circuit, devices reordered | `iso_net_mapping` maps `vinp->vinn` |
| 10-12 | device labels `M3`<->`M5`; label nets `n1`<->`ntail`; `vout->vx` | True |
| 13 | `.subckt amp a b y vdd vss` | `ports_total=0` |
| 14 | flattened `X1_inp` | counted as a port |
| 15 | `annotate._try_label` puts `vinp` on the `vinn` pin | accepted |

**Observed failures, this stage's file** (`pytest_final_r3b.log`):

| Group | Test | Observed on round 2 |
|---|---|---|
| A | `test_bulk_only_rail_is_drawn_by_name` | "the NMOS bulk rail VSS is drawn nowhere" (3-terminal symbols; VSS absent) |
| A | `test_three_terminal_mos_without_a_drawn_bulk_rail_is_not_verified` | verified ("an invisible bulk connection (VSS) verifies") |
| A | `test_three_terminal_nmos_with_two_drawn_low_rails_is_not_verified` | verified although `0` and `vee` are both drawn |
| A | `test_generator_and_verifier_share_one_implied_bulk_rule` | `ModuleNotFoundError: n2s.binding` |
| B | `test_hidden_bulk_attribute_does_not_make_an_undrawn_rail_visible` | verified |
| B | `test_hidden_device_name_disagreeing_with_the_visible_text_is_an_error` | verified (`True is False`) |
| C | `test_untyped_text_is_never_an_anchor_and_never_connects` | two identical free notes short `vinp` and `vout`: not exact |
| D | `test_textless_supply_glyph_is_not_a_name` | verified (extract.py:79 invents `vdd`) |
| D | `test_global_directive_is_honoured_by_flatten` | gates on `['X1.vbn','X2.vbn']` (`.global vbn` ignored) |
| E | orbit / undecided / fast path vs VF2 | `KeyError: 'orbit_size'`; `n2s.binding` missing (2 tests) |
| F | `test_equivalence_modes_are_explicit` | `cannot import name 'topo_equivalent'` |
| F | `test_result_schema_3_fields` | missing `exact_topo`, `exact_bound`, `interface_complete`, `verified`, ... |
| GUARD | `test_GUARD_unedited_drawing_verifies` | passes |

### 1.3 The review's disputed facts, re-checked this stage

| Must-fix | Check | Observed (file in `fin2/`) | Verdict |
|---|---|---|---|
| 1 | Re-ran the reviewer's `rv_bulk.py` unchanged | `rv_bulk.out`: agent_labels drawings accepted with `implied_bulk_ambiguous`: A3_dev 11, A3_align 1, B3 6, each of 6 C3 arms 6, E3_anon 5, E3_anon_decl 5, T3 5 = **69**. Rules/Rules-BoN/ELK identical, Weave 0. | confirmed |
| 1 | v3 prototype with the final rules on all 3,693 drawings | `rescore_v3.log`: AG-dev sound 79/90 for every generated method, Weave 90/90; first failing cause `implied_bulk` in all 11 | confirmed; the 100% claim is retracted (8.3) |
| 2 | Generator and verifier use different implied-bulk rules | `realize.choose_symbol` (realize.py:27-28) uses **netlist** rail counts; `extract` (extract.py:176-178) uses **drawn** rails and invents `'0'`/`'VDD'` when none is drawn | confirmed |
| 2 | Hidden attribute rescues an undrawn rail? | `f2_probe.out` P4: bulk-only VSS drawn with 3-terminal symbols; round-2 `exact_strict` True; v3 `implied_bulk`; adding hidden `n2s_bulk=VSS` to every device leaves it unsound | the v3 rule ignores hidden data |
| 3 | Untyped text becomes a net label | P1: `W=2u L=180n` far from any wire, read as `('note1','netlabel','W=2u L=180n')` (drawio.py:198). P2: two `see note 1` notes at the `vinp`/`vout` anchors merge the nets (round 2 `exact_strict` False, net `see note 1`). P3: a parameter note on the `vinp` anchor gives `label_conflicts=1`. v3: all three sound, the notes counted as free text. | confirmed |
| 4 | `.global` skipped | netlist.py:227 skips every `.`-keyword and `global`; P6: `.global vbn` gives gates `X1.vbn`, `X2.vbn` | confirmed |
| 4 | Text-less supply glyph | P5: VDD text erased on both supply glyphs; round 2 `exact_strict` True (extract.py:79 invents `vdd`); v3 strict not sound (`textless_supply=1`; first cause `implied_bulk`, because the PMOS bulk now has no named rail); sound only with a declared global supply | confirmed |
| 5 | "`Verdict.mapping` is unique given the anchors" | False in general: the ISLAND circuit (two equal capacitors between two unnamed nets) has orbit 2 (`f2_real.out`). On all 3,189 sound published drawings, orbit = 1. | statement corrected (3.8) |
| 6 | annotate uses the regex and an anonymous check | annotate.py:137 (`classify_port`), :208, :237, :240 (`equivalent(..., "nobulk")`) | confirmed |
| 6 | ELK shares the bulk rule | elk.py:12/37 call `realize.choose_symbol`; elk.py:84-89 has its own ground-text rule. ELK fails on the same 11 AG-dev circuits. | confirmed |
| 7 | API conflict | tests 3/4/6 call `equivalent(a,b,'strict')` expecting name-awareness; I1 (I1_design.md:451) makes `'strict'` name-bound and `'topo'` the round-2 mode; I1 keeps `exact_strict` with a new meaning (I1_design.md:312) | settled in 4.8 and decision D2 |

---

## 2. Root cause

1. **Anonymous graph** (`src/n2s/graph.py`).
   - `net_class` (31-36) and `circuit_graph` (39-58) label a net with `gnd|vdd|sig` (50) and a device with its kind
     (43-44).
   - `equivalent` (61-68) is therefore invariant under every class-preserving renaming of nets and every
     kind-preserving permutation of device names (Lemma 1, 7.E0).
   - `iso_net_mapping` (180-189) returns the first VF2 isomorphism, possibly a name-inconsistent automorphism.
   - `ged_similarity` (150-160, calling `equivalent` at 158) and `connection_f1` (163-177) are anonymous.
2. **Name-set port check** (`src/n2s/pipeline.py:42-47`).
   - `n.lower() in drawn` tests occurrence, not binding.
   - The port set is `recognize.classify_port` (recognize.py:62), not the declared interface.
3. **The reader trusts untyped and hidden content** (`src/n2s/drawio.py`).
   - Every text cell with a value becomes a net label (198).
   - Tags are stripped by regex (193).
   - The role comes from the hidden style key `n2s=` (211).
   - Wires carry the hidden `n2snet` (98 write, 240 read).
4. **The extractor invents names** (`src/n2s/extract.py`).
   - Labels are merged by lower-cased string (72-79).
   - A text-less supply glyph becomes `vdd` (79); a text-less ground becomes `0` (135-137).
   - A label conflict is only a statistic (138-141).
   - The device name is whatever text the cell carries (166).
   - An implied bulk goes to `roots[0]` or to the invented `'0'`/`'VDD'` (176-178).
5. **The generator implies undrawn rails.**
   - `choose_symbol` (realize.py:23-37) uses a 3-terminal symbol whenever the bulk is the single rail of its class in
     the **netlist** (27-28), even if that rail is drawn nowhere.
   - ELK uses the same function (elk.py:37).
   - `_place_rail` hides the ground name when there is a single ground-named rail (realize.py:387; ELK copy at
     elk.py:89).
   - `GROUND_NAMES` includes `vee/vneg/vnb` (netlist.py:36).
6. **Reference model.**
   - `Circuit.ports` is filled only for `.subckt` definitions (netlist.py:56, 219).
   - `.global` is skipped (227).
   - `flatten_circuit` makes every rail-named net global (358).
   - Loader separator `_` (datasets.py:64, 67).
7. **Consumers inherit the anonymous check.**
   - `agent.score` gate (agent.py:184);
   - the safe-mode ladder (agent.py:218, 225);
   - `annotate.add_port_labels` (137) and `fair_render` (208, 237, 240);
   - the anonymized arm (run_bench.py:172-188);
   - `evals.visual_roundtrip` (39-41);
   - `metrics.conventions` via the pipeline mapping (pipeline.py:60-62, metrics.py:199-207).
8. **Paper text that rests on it.**
   - method.tex:68-70 ("The check ignores names, so we also check that every named port appears by name");
   - intro.tex:31 and 39 ("with every named port shown");
   - setup.tex:36-37;
   - results.tex:3-4 and 27;
   - experiments.tex:46-50 and 64;
   - abstract.tex:6;
   - README.md:7 ("verified to be electrically identical") and 52.

---

## 3. The contract

### 3.1 Result fields (schema 3; names reconciled with I1)

| Field | Definition | Owner |
|---|---|---|
| `exact_topo`, `exact_topo_nobulk` | Round-2 anonymous VF2, unchanged code path. Kept so every round-2 number stays reproducible. `None` on timeout. | I1 |
| `exact_bound` | **Soundness** (called *sound* in the text). A correspondence exists between the reference and the circuit extracted from the file's visible content, under the anchors of 3.3-3.6, and no soundness error of 3.9 is present. | I2 policy; I1 engine |
| `exact_attr` | I1's attributes, relations, directives and visibility. `None` (N/A) when the reference has none, e.g. all of AnalogGenie. | I1 |
| `interface_complete` | Every required name (3.7) is visible and bound to its net. | I2 |
| `interface_complete_native` | The same, counting only names the method drew itself. Cells added by the shared baseline annotation (`portlab_*`) are excluded. | I2 |
| `verified` | `exact_bound AND interface_complete AND (exact_attr if exact_attr is not None) AND NOT verify_undecided` | joint |
| `verify_undecided` | The correspondence search hit its limit. **Never verified; every table states this.** | I2 |
| `verify_level` | `attr` / `bound` / `topo` / `fail` | I1 |

- **Not emitted in schema 3:** `exact_strict` and `ports_named` (decision D2). A shim maps schema-2 rows:
  `exact_strict` becomes `exact_topo`, `ports_named` becomes `ports_shown`.
- **I1's B clause.** I1's part B ("declared ports are present", I1_design.md:271) is **completeness**. It moves into
  `interface_complete`, so `exact_bound` is soundness only (must-fix 6).

### 3.2 Visible-only principle and typed cells (must-fixes 2 and 3)

1. **Anchors are visible text and visible conventions only.**
   - A visible convention is a glyph shape with registered semantics: ground glyph, supply glyph, negative-supply
     glyph, port glyph (with direction), LTspice 3-terminal MOS (`*_lt3`: bulk = source), our 3-terminal MOS
     (implied bulk, 3.6).
   - Every symbol library registers its shapes in one registry. This covers our library, EEschematic's
     `gnd_ee`/`vdd_ee`, and draw.io's `mxgraph.electrical.*`.
2. **Hidden attributes are cross-checked, never trusted.**
   - In files that carry the n2s provenance header (I7's writer, schema 3 onward), any disagreement between a hidden
     attribute and the visible content is the soundness error `HiddenVisibleMismatch`. The attributes are
     `n2s_name`, `n2s_net`, `n2s_bulk`, `n2s_port`, `n2s_dir` and the role. The new writer emits no hidden wire net.
   - In legacy round-2 files the hidden wire `n2snet` is cross-checked and **reported separately** (`hidden_mismatch`),
     not folded into soundness (decision D3).
   - Reason: the EEschematic adapter writes the hidden net `gnd` for its own ground. All 30/30 EEschematic files
     disagree with the visible VSS for that reason alone (`f2_hidden.out`), while ANCHOR, Rules and ELK have 0
     mismatches and Weave 1 (an already unsound drawing).
3. **Every text cell is typed before any name rule applies.** The cell-type schema is shared with I1 and I7:

| `n2s_role` | Visible content | Anchor? | Connects? | Owner |
|---|---|---|---|---|
| `device` | line 1 = instance name (or `name:cell`); lines 2+ = parameter tokens (I1 4.6 display rule) | line 1 only | via its pins | I7 / I1 |
| `port` | net name; direction glyph (`port_in/out/inout`) | yes | yes (its pin) | I2 |
| `netlabel` | net name | yes | yes (its anchor pin) | I2 |
| `gnd`, `vdd`, `vneg` | net name; text-less only under 3.5 | yes | yes | I2 |
| `alias` | `ground = G` / `supply = S` | declares an alias, checked against the `Interface` | no | I2 |
| `legend` | model lines | no (I1's V check) | no | I1 |
| `directives` | SPICE statements | re-parsed by the front end | no | I7 |
| `header` | provenance | no | no | I7 |
| `annot` | free text | no | no | I2 |
| *(untyped text)* | anything | **no**; warning `UntypedText` | **no** | - |

- **Device-label grammar.** Line 1 must be a single instance-name token. A parameter token (`k=v`) or whitespace on
  line 1 is `DeviceTextGrammar` (error). Lines 2+ are compared by I7's `VisibleTextMismatch`/I1's V check, never used
  as names.
- **No separate `param` role.** Parameters are semantic only inside the device cell (lines 2+) or in I1's `legend`
  cell. A free-standing parameter text such as `W=2u L=180n` next to a device is `annot`: inventoried, never semantic,
  never a name.
- **A typed `netlabel` whose anchor touches nothing** is `FloatingLabel` (error). It claims a name it does not bind.
- **Foreign files** (no provenance header, e.g. hand-made or third-party drawings) are typed by a published rule. A
  text is a `netlabel` iff its anchor touches a wire end or pin **and** its text is a single token without `=`. All
  other text is `annot`. The count is reported as `typed_by_rule` and the verdict carries `mode=foreign`. All 3,693
  published files are n2s-mode files, because every method, LLM-direct and EEschematic included, is serialized by our
  writer. The rule therefore changes no published number.
- **This must precede the "unknown names are errors" rule.** It is implemented in v3 (R5).
  - Probe P1-P3 show the round-2 reader turning annotations into nets.
  - v3 keeps the drawing sound with the notes counted as free text.
  - `test_untyped_text_is_never_an_anchor_and_never_connects` fixes it.

### 3.3 Name codec

Unchanged from the first final design (`final/` stage):

- **One module, `n2s/names.py`**, used by the writer, reader, extractor, router and metrics.
- **Name-bearing cells are written with `html=0`.** A net named `x<b>` is otherwise rendered as `x` by draw.io.
- **The reader decodes `html=1` text as a browser does:** tags dropped, `<0>` kept, entities decoded, `<br>`/`<div>`
  turned into newlines. It never lower-cases on its own.
- **`canon(name, dialect)`:** case-folded for SPICE/HSPICE/ngspice/LTspice, exact for Spectre. If a case-folding
  comparison meets a reference with case-colliding names, the result is `CaseCollision`, not a merge.
- **Routing keys are tuples `(net, kind, index)`.** `route.base_net` (route.py:37-41) is removed; it cut `vdd!` to
  `vdd` and `k#2` to `k`.
- **Hierarchical names** use `/`. Flattened nets have `net_origin='hier'`, and a collision raises.

### 3.4 Device identity

- **Total bijection** from drawn devices to reference devices by `canon(line 1)`.
- **Errors:** `DeviceUnknown`, `DeviceMissing`, `DeviceDuplicate`, `DeviceUnnamed`, `DeviceKindMismatch` (kind, and
  cell name for subcircuits).
- **Drawings that show no instance names** cannot reach `exact_bound`. The anchored nets-only check is reported as
  the diagnostic column `exact_bound_nets_only` (decision D8).

### 3.5 Alias and rail rules = the EDA export rules (must-fix 4)

**One table, `n2s/railspec.py`, is the single source** for:

- the verifier's resolver;
- the generator's rail text (`realize`, `elk`, `annotate`);
- **I7's writers** (draw.io, xschem `.sch`, LTspice `.asc`).

The resolver is the inverse of the writer function `rail_text(net, iface) -> (glyph, visible_text, legend_entry)`.

| Net | draw.io (verifier reading) | xschem (I7) | LTspice `.asc` (I7) |
|---|---|---|---|
| SPICE node `0` (and dialect ground aliases resolved **by the parser**, e.g. ngspice `gnd`) | text-less `gnd` glyph | `gnd.sym` (net name of the netlisted output to be confirmed by I7's oracle) | `FLAG 0` |
| declared global ground G != 0 (`.global` + `Interface.ground_alias`, or a dataset declaration, D1) | text-less `gnd` glyph **plus a visible `alias` cell `ground = G`**; otherwise G is written on the glyph | a ground symbol whose net name G is shown (a generated symbol if the stock `gnd.sym` hides its `lab`; to be confirmed by I7) | `FLAG G` (a named flag; LTspice has no named ground) |
| any other ground-class net | `gnd` glyph **with** its name | `lab_pin` / `gnd.sym` with the name shown | `FLAG name` |
| negative supply (`vee`, `vneg`, `vnb`, declared `negsupply`) | **`vneg` glyph with its name**, never the ground glyph | `lab_pin` with the name | `FLAG name` |
| declared global supply S | text-less `vdd` glyph **only with a visible `alias` cell `supply = S`**; otherwise named | `vdd.sym` `lab=S` shown | `FLAG S` |
| any other supply | `vdd` glyph with its name | `vdd.sym` with the name | `FLAG name` |

Further rules:

- **Text-less glyph without a matching declaration.**
  - A text-less ground glyph denotes node `0`. If the reference has no node `0`, the result is `UnknownName('0')`
    (`ground_glyph_not_node0`).
  - A text-less supply glyph without a declared global supply is `TextlessSupplyGlyph` (error). It never becomes
    "the unique supply-class net", so the verifier cannot certify a drawing whose re-netlisted form renames VSS to
    `0` or VCC to `vdd`.
- **Aliases are parser semantics.** Dialect ground aliases and `.connect` are applied when the netlist is parsed and
  recorded in `Interface.aliases`. The verifier never guesses an alias.
- **`.global` must be supported by the parser inside the MVV** (I7 implements it; `test_global_directive_is_honoured_by_flatten`).
- **Two different names on one drawn net** is `AliasConflict` (error) unless the parser declared them aliases.
- **Acceptance (with I7, E3b).** For every rail of every benchmark circuit,
  `renetlist(write_sch(...))` returns the source rail name, and declared subcircuit ports keep their names.

### 3.6 One shared implied-bulk rule (must-fix 2 iii)

```python
# n2s/binding.py  (imported by realize.py, baselines/elk.py and the verifier; prototype: fin2/I2_verify_v3.py)
def implied_bulk(kind: str, drawn_rails: dict[str, str]) -> str | None:
    """drawn_rails = {name: 'low'|'high'} for every NAMED drawn net that carries >= 1 rail glyph; the class comes from
    the glyph SHAPE (gnd or vneg glyph -> 'low', vdd glyph -> 'high'); a text-less ground glyph counts under the name
    the resolver (3.5) gave it. Returns the unique candidate of the MOS polarity class, else None."""

def three_terminal_ok(dev, planned_rails) -> bool:     # generator side
    return dev.kind in ('nmos', 'pmos') and implied_bulk(dev.kind, planned_rails) == dev.pins['b']
```

**Verifier.**

- A 3-terminal symbol of our library takes its bulk from `implied_bulk(kind, rails read from the drawing)`. `None` is
  `ImpliedBulkUnresolved` (error).
- The LTspice-style `*_lt3` shape means bulk = source, by its own registered semantics.
- Hidden `n2s_bulk` is only cross-checked.

**Generator.**

1. `planned_rails` is the set of rail nets the realization will draw **as rail glyphs**:
   - every rail that appears on a non-bulk pin;
   - every bulk-only rail, which is always drawn, because rule 2 makes all of its MOS 4-terminal.

   This set does not depend on the symbol decisions, so there is no oscillation.
2. A MOS gets a 3-terminal symbol iff `three_terminal_ok(dev, planned_rails)` **and** its bulk appears on a non-bulk
   pin.
3. In the ladder rung that draws rails as labels (`rail_labels=True`), `planned_rails` is empty, so every MOS is
   4-terminal.
4. The verifier on the serialized file is the gate (`agent._realize_intent`), so any divergence between plan and
   realization is caught, not certified.

**Scope** (`f2_probe.out` P7; the round-2 rule compared with this rule on the benchmark netlists):

| Benchmark | Circuits whose symbol choice changes | Devices |
|---|---|---|
| AG-dev | 11 of 107 (exactly the 11 bulk-only-rail circuits) | 41 of 1,962 MOS |
| AG-test | **0 of 90** | 0 |
| ALIGN | 1 of 34 (`ring_oscillator`) | 5 |
| LTspice | 0 | 0 |

### 3.7 Required names (completeness)

1. **Interface ports.**
   - Declared first: `.subckt` top cell, Spectre `subckt`, xschem `ipin/opin/iopin`, LTspice `IOPIN`, interface file
     (full version).
   - Otherwise `classify_port` inference, tagged `ports_source='inferred'`. Inference excludes `hier` and generated
     nets.
   - LLM port roles never create bindings.
2. **Rails, in this order with a source tag.**
   - `declared`: interface, `.global`, Spectre `global`, dialect `!` names;
   - node `0` and parser aliases;
   - `topology`: I6's rail inference R1-R4 (DC source to a rail, bulk-only nets), tagged inferred;
   - `name`: the split classes `TRUE_GROUND`/`NEG_SUPPLY`/`SUPPLY`, extended to `vps`, `vss[_a-z0-9]*`,
     `vdd[_a-z0-9]*`, also tagged inferred.
   - A name-class net that is used only as a signal (e.g. `vdd_sense` on a gate) is reported as ambiguous. It is
     required by name either way.
3. **Internal user-named nets.** Optional (`require_named_nets=False`). Generated names are never required.
4. **Counters.**
   - `ports_bound` = required ports visible on the net they name under the correspondence.
   - `ports_native` excludes annotation cells.
   - `ports_shown` (old meaning) is transparency only.
5. **Port direction (MVV, cheap).** When both the reference and the drawing declare a direction (LTspice `IOPIN`,
   xschem pins, I7's `n2s_dir` with a direction glyph), a mismatch is `PortDirectionMismatch` (error).
   - No direction is claimed for AnalogGenie or ALIGN, which declare none.
   - Orientation-dependent pins are not collapsed. For a K-coupled inductor (dot = first node) and for a MOS model
     flagged asymmetric in I8's PDK registry, the role labels stay `p/n` and `d/s` instead of `t`/`ds`. This changes
     `graph._role_label` (23-28) jointly with I1.

### 3.8 Correspondence, orbit and undecided (must-fix 5)

- **One engine.** I1's propagation and DFS in graph.py (I1 4.5) receives the anchors from I2:
  - the device bijection by name;
  - `('name', canon)` net labels for visible names, else `('free',)`;
  - I1's attribute and pin-attached edge labels.
- **Two paths.** The fast path (unit propagation) and anchored VF2 run under one resolver. The engine can
  **enumerate** solutions up to a cap K (default 64).
- **The correspondence is not unique in general.** Correction of the earlier statement: an anchor-preserving
  automorphism maps every device to itself (names are bound) and permutes only nets. Such a net permutation must map
  each device's set of symmetric pins (MOS d/s, R/C/L ends) onto itself. It is non-trivial only on "symmetric
  islands": nets touched exclusively by symmetric pins of devices whose symmetric pins all lie in the island.
  - The synthetic ISLAND circuit has orbit 2.
  - **Measured: all 3,189 sound published drawings have orbit size 1** (`rescore_v3.log`).
- **Metrics over the orbit.** `Verdict.orbit` holds every correspondence up to K, with `orbit_size` and
  `orbit_capped`.
  - **Invariant by construction** (Lemma 2, 7.E0): metrics that use device identity and the reference only.
    `metrics.conventions` `pmos_above_nmos`, `symmetry`, `axis_spread_px` and `signal_flow` (metrics.py:242-315)
    use `_dev_insts` by name.
  - **Invariant on sound drawings:** `rail_orientation`, because rails are anchored.
  - **May vary:** `flow_down` and `stack_aligned` (metrics.py:225-240, 283-300), through d/s and p/n choices inside
    an island.
  - **Reporting:** `convention_score` = **minimum over the orbit**, plus `convention_score_max`; if `orbit_capped`,
    both are computed over the first K and flagged. Measured spread on published drawings: 0 (no key varies).
  - The anonymized arm (run_bench.py:172-188) composes every orbit element with the inverse rename and reports the
    same min/max.
- **Undecided.** On timeout the verdict is `verify_undecided=True`, `exact_bound=False`, `verified=False`.
  Convention metrics are not computed. **Every table prints an undecided column and the footnote "undecided counts as
  not verified".** Measured: 0 undecided (fast path decided 3,672/3,676 device-bound drawings, VF2 4).

### 3.9 Soundness errors (any one makes `exact_bound` False)

- **Naming:** `UnknownName` (incl. `ground_glyph_not_node0`), `AliasConflict`, `TextlessSupplyGlyph`,
  `FloatingLabel`, `DeviceTextGrammar`, `CaseCollision`;
- **Devices:** `DeviceUnknown/Missing/Duplicate/Unnamed/KindMismatch`, `ImpliedBulkUnresolved`;
- **Symbols and ports:** `RoleShapeMismatch`, `UnrecognizedElectricalCell` (I7), `UnattachedPin`,
  `PortDirectionMismatch`;
- **Hidden data:** `HiddenVisibleMismatch` (n2s-header files);
- **Search:** no correspondence; `verify_undecided`.

`UntypedText`, `FreeTextNearWire` and `hidden_mismatch` in legacy files are warnings and are reported.

---

## 4. Full design

### 4.1 Ownership (consistent with I1 4.1 and I7 11)

| Piece | Owner |
|---|---|
| IR and front end: `.global`, dialect aliases, flatten scoping and `/`, BJT grammar, `Interface` built by the parser; `<object>` writer/reader; xschem/LTspice writers | I7 |
| Correspondence engine (propagation, DFS, attributed VF2, solution enumeration), attribute semantics, `equivalent` modes, `verify_level` | I1 |
| `names.py` (codec); `binding.py`: anchors, cell typing, `extract_drawn`, `railspec`, `implied_bulk`, completeness, `Verdict`, `verify_file`, orbit metrics; generator rail/port/bulk rules; consumers; schema-3 I2 fields | I2 |
| Rail inference R1-R4 (topology source of 3.7) | I6 |
| Typed-rail anonymization, NSX declared pins, netgen tooling | I8 |

### 4.2 Data model (`netlist.py`, one model shared with I7/I8)

```python
@dataclass(frozen=True)
class PortDecl:
    name: str; index: int; direction: str | None          # 'in'|'out'|'inout'|None
    role: str                                               # 'signal'|'supply'|'ground'|'negsupply'|'bias'|'clock'
    source: str                                             # 'declared'|'cli'|'inferred'

@dataclass(frozen=True)
class RailDecl:
    net: str; kind: str                                     # 'supply'|'ground'|'negsupply'
    source: str                                             # 'declared'|'global'|'node0'|'topology'|'name'

@dataclass
class Interface:
    ports: list[PortDecl]; rails: dict[str, RailDecl]
    ground: str = "0"
    aliases: dict[str, str] = field(default_factory=dict)  # parser-applied (dialect, .connect)
    ground_alias: str | None = None                         # declared global ground shown by an 'alias' cell (3.5, D1)
    supply_alias: str | None = None
    dialect: str = "spice"; source: str = "declared"        # 'declared'|'inferred'|'mixed'

Circuit.interface: Interface        # always present
Circuit.net_origin: dict[str, str]  # 'user'|'hier'|'generated'
```

`GROUND_NAMES` is split into `TRUE_GROUND` and `NEG_SUPPLY`. `is_ground('vee')` becomes False, and
`rail_kind(net, iface)` serves placement.

### 4.3 Reference correctness (parser pieces in the MVV, implemented by I7, accepted by I2 tests)

| Defect | Fix | Test |
|---|---|---|
| `.global` skipped (netlist.py:227) | global nets = `{0}` + `.global` + Spectre `global` + dialect `!`; everything else prefixed on flatten | `test_global_directive_is_honoured_by_flatten` (r3b) |
| rail-named nets globalized on flatten (358) | removed | contract_r3 F |
| flatten separator `_` (datasets.py:64, 67) | `/` plus collision error | contract_r3 F |
| `0` vs `gnd` | dialect alias table in the parser, recorded in `Interface.aliases` | contract_r3 F |
| BJT 4-node (288-293) | grammar table (I7) | contract_r3 F |
| top interface lost | the parser fills `Circuit.interface` for the chosen top cell; `datasets.load_spice_top` (51-67) stops re-implementing it | port_binding 13, 14 |

### 4.4 Reader and extractor (`drawio.py`, `extract.py`)

```python
@dataclass
class DrawnNet:   id: str; names: set[str]; display: set[str]; glyphs: list; textless_ground: bool
                  textless_supply: bool; wires: list[int]; hidden: set[str]
@dataclass
class DrawnDevice: cell: str; name: str; kind: str; text_lines: list[str]; pins: dict[str, str]
                   implied_bulk: bool; shape_semantics: str; hidden: dict
@dataclass
class DrawnCircuit: nets: dict[str, DrawnNet]; devices: list[DrawnDevice]; free_text: list; issues: list
                    mode: str          # 'n2s' | 'foreign'
                    alias_cells: dict  # {'ground': G, 'supply': S} from typed 'alias' cells

def extract_drawn(sch, dialect='spice') -> DrawnCircuit
def extract(sch, name='extracted') -> tuple[Circuit, dict]   # back-compat; no invented names
```

- **Geometry rules unchanged.** Production adds a uniform-grid index for pin-on-segment tests. The O(pins x
  segments) loops of extract.py:89-110 dominate the 156-device case (6-25 s, 4.10).
- **Roles from shapes** via the registry; typing per 3.2.
- **No invention:** no `'vdd'` for a text-less supply, no `'0'`/`'VDD'` bulk, no `_uN` names that could collide.
- **Issues replace `stats['label_conflicts']`.**

### 4.5 Verifier (`binding.py`; I1's engine underneath)

```python
@dataclass
class VerifyPolicy:
    ground_glyph: str = "node0"          # 'node0' (contract) | 'single_ground' (round-2 convention; comparison tables only)
    require_devices: bool = True
    require_named_nets: bool = False
    mode: str = "strict"                 # 'strict' | 'nobulk'
    attrs: bool = True                   # I1 attributes inside the correspondence when the IR carries them
    timeout_s: float = 30.0
    orbit_cap: int = 64
    force_path: str | None = None        # 'fast' | 'vf2' (tests only)
    enforce_hidden: str = "header"       # 'header' (n2s-header files) | 'always' | 'never'

@dataclass
class Verdict:
    sound: bool; complete: bool; complete_native: bool; verified: bool; undecided: bool
    mapping: dict | None; device_map: dict | None; orbit: list; orbit_size: int | None; orbit_capped: bool
    ports: dict; rails: dict; issues: list; stats: dict       # stats: path, t_ms, typed_by_rule, ...

def verify_file(ref: Circuit, file_or_sch, policy=VerifyPolicy()) -> Verdict
def implied_bulk(kind, drawn_rails) -> str | None
def rail_text(net, iface) -> tuple[str, str, str | None]     # railspec, shared with I7 writers
def required_names(ref) -> tuple[list[PortDecl], dict[str, RailDecl], str]
```

`verify_file` algorithm:

1. Read and type the cells (3.2); `extract_drawn`.
2. Resolve each drawn net's name with the railspec resolver (3.5), using `alias` cells checked against `ref.interface`.
3. Run the device bijection (3.4) and resolve implied bulks with `implied_bulk` (3.6).
4. Cross-check hidden data (`enforce_hidden`).
5. Run the engine with the anchors: fast path, then anchored VF2 under `timeout_s`, enumerating up to `orbit_cap`.
   A timeout gives `undecided`.
6. On failure, produce diagnostics per anchor (incidence multisets, e.g. "`vinp` expected at {M1.g}, drawn at
   {M2.g}"); device errors are listed by cell.
7. Compute completeness (3.7), native and annotated, and port directions.

### 4.6 Generator (`realize.py`, `symbols.py`, `drawio.py` writer, `route.py`, `baselines/elk.py`)

- **Bulks.** `choose_symbol` calls `three_terminal_ok` (3.6). ELK uses the same `choose_symbol`, so it inherits the
  rule.
- **Rail text.** `_place_rail` (realize.py:383-400) and elk.py:84-89 call `rail_text` (3.5). A `vneg` glyph is added
  to `symbols.py`.
- **Ports.** `port_nets` = declared signal ports, else inferred excluding `hier` (replacing realize.py:130-131 and
  agent.py:210). Direction glyphs are drawn when declared. LLM intents may add terminals but never remove required
  ones.
- **Device text.** Line 1 is the instance name; I1's parameter lines follow.
- **Writer.** `html=0` name cells; typed cells (3.2); no hidden wire nets; I7's `<object>` attributes.
- **Router.** Tuple keys.

### 4.7 Evaluation (`pipeline.evaluate`, schema 3)

```
schema=3, exact_topo, exact_topo_nobulk, exact_bound, exact_attr, verify_level, interface_complete,
interface_complete_native, verified, verify_undecided, verify_path, verify_ms,
ports_source, ports_total, ports_bound, ports_native, ports_shown, ports_missing, ports_misbound,
rails_total, rails_bound, rails_missing, devices_bound, exact_bound_nets_only,
issues (';'-joined codes), hidden_mismatch, typed_by_rule, orbit_size, orbit_capped,
conv_* (min over orbit), convention_score (min), convention_score_max, ged_sim, conn_f1 (mode='topo')
```

- `evaluate(c, sch, st=None, via_drawio=True, policy=VerifyPolicy())`.
- Convention metrics are computed only for sound drawings (round 2 also reported them "on exact drawings"). For
  undecided drawings they are `None`.

### 4.8 API (settled; must-fix 7)

```python
n2s.graph.equivalent(a, b, mode='strict', binding=None) -> bool
#   'topo' | 'topo_nobulk'  : round-2 anonymous graphs, unchanged code path
#   'bound'                 : T and B (names bound by `binding`)
#   'strict' (= 'attr')     : every applicable check (bound, plus I1 attributes when present), strict bulk
#   'nobulk'                : 'strict' without MOS bulk pins
#   binding=None for two netlists = Binding.interface(a, b): devices by canonical instance name; the union of both
#   interfaces (declared ports in order, else inferred; all rails; parser aliases) anchored by name; internal nets free
n2s.graph.topo_equivalent(a, b, mode='strict')   # thin alias of equivalent(..., 'topo'|'topo_nobulk')
n2s.binding.verify_file(ref, file_or_sch, policy) -> Verdict
n2s.binding.implied_bulk, three_terminal_ok, rail_text, required_names, Binding, VerifyPolicy, Verdict
n2s.extract.extract_drawn(sch, dialect) -> DrawnCircuit
n2s.pipeline.evaluate(c, sch, st=None, via_drawio=True, policy=VerifyPolicy()) -> dict   # schema 3
```

- The meaning of `equivalent(..., 'strict')` changes. It becomes name-bound, which is what tests 3/4/6 and I1's
  tests expect.
- No caller is left on an implicit default. Every call site names its mode (4.9).
- `iso_net_mapping` is removed; its users take `Verdict.mapping`/`orbit`.

### 4.9 Caller audit (every use of the anonymous check, the mapping or the old fields)

| Call site | Today | After |
|---|---|---|
| graph.py:158 (`ged_similarity`) | `equivalent(a,b,mode)` | `equivalent(a,b,'topo'/'topo_nobulk')` (GED stays topology-only) |
| pipeline.py:39-40 | `exact_strict/nobulk = equivalent(...)` | `exact_topo*` = `'topo'` modes; `exact_bound` etc. from `verify_file` |
| pipeline.py:42-47 | name-set port check | `ports_*` from `Verdict` |
| pipeline.py:56-57 | `ged_sim`/`conn_f1` gated on `exact_strict` | gated on `exact_topo`; values unchanged (topology metrics) |
| pipeline.py:60-62 | `iso_net_mapping` | `Verdict.orbit` (min/max) |
| agent.py:184 (`score`) | gate `exact_strict` | gate `verified` (ANCHOR draws the interface itself); undecided scores 1e9 |
| agent.py:218, 225 (ladder) | `equivalent(c, ext, 'strict')` on re-read file | `verify_file(c, to_drawio(sch)).sound`; completeness recorded |
| agent.py:257 `CAND_KEYS` | `exact_strict` | `verified`, `exact_bound` |
| annotate.py:137 | `classify_port` | `required_names(c)` ports, the same set ANCHOR must draw |
| annotate.py:208 (`_try_label`) | anonymous `'nobulk'` | `verify_file(c, trial, policy(mode='nobulk')).sound` with the new label anchored; a wrong-net label is rejected |
| annotate.py:237, 240 (`fair_render`) | anonymous `'nobulk'` | `exact_bound` (`'nobulk'` policy) |
| elk.py:37, 84-89 | `choose_symbol`, own ground text | `choose_symbol` with `three_terminal_ok`; `rail_text` |
| evals.py:39-41 | `equivalent(c, rc, 'nobulk')` | explicit `'topo_nobulk'` (the published read-back metric keeps its meaning); name-anchored columns are I4's, secondary |
| run_bench.py:172-188 | `iso_net_mapping` + rename | orbit composed with the inverse rename; I8's typed-rail anonymization replaces `orig_gnd` |
| run_bench.py:193, 262 | `exact_strict` | `verified` |
| scripts/rescore.py:41-66 | `iso_net_mapping`, `exact_strict` | as run_bench |
| scripts/analyze_v2.py:122 | `equivalent(..., 'nobulk')` for AG-dev/AG-test twin detection | explicit `'topo_nobulk'`: duplicate detection is a topology question and must not become name-bound |
| scripts/analyze_v2.py:165, 314 | `ports_named/ports_total` | `ports_bound/ports_total` with `ports_source`; schema-2 shim |
| scripts/summarize.py:9, 34; analyze.py:67; paper_stats.py:115; label_ablation.py:23; select_final.py:26 | `exact_strict` | schema-2 rows via shim (`exact_topo`); schema-3 rows name the field (`verified` for selection, `exact_bound` for cross-method tables) |

### 4.10 File-by-file changes

| File | Change |
|---|---|
| `src/n2s/names.py` (new) | codec, `canon`, `first_line`, `HIER_SEP` |
| `src/n2s/binding.py` (new) | `Binding`, `VerifyPolicy`, `Verdict`, `verify_file`, `implied_bulk`, `three_terminal_ok`, `rail_text`/railspec, `required_names`, typing rules, orbit metrics |
| `src/n2s/netlist.py` | `PortDecl`, `RailDecl`, `Interface`, `Circuit.interface/net_origin`; split name classes; parser fills the interface (with I7) |
| `src/n2s/recognize.py` | `classify_port` excludes `hier`/generated nets |
| `src/n2s/drawio.py` | codec; typed cells; shape registry; free text; hidden values kept apart; `html=0`; no wire `n2snet` |
| `src/n2s/extract.py` | `extract_drawn`; no invented names; issues; grid index |
| `src/n2s/graph.py` (I1 owns) | modes per 4.8; `topo_equivalent`; solution enumeration; context-aware `_role_label`; `iso_net_mapping` removed |
| `src/n2s/pipeline.py` | schema 3 |
| `src/n2s/realize.py`, `symbols.py`, `route.py` | `three_terminal_ok`, `rail_text`, `vneg` and port-direction glyphs, declared ports, tuple keys |
| `src/n2s/metrics.py` | conventions over the orbit (min/max); net identity from extraction, not hidden `n2snet` (metrics.py:18-24) |
| `src/n2s/agent.py` | gate, ladder, `CAND_KEYS` |
| `src/n2s/baselines/annotate.py`, `elk.py`, `weave.py` | 4.9; Weave adapter keeps distinct grounds (I7, weave.py:143-147) |
| `src/n2s/datasets.py` | interface from the parser; dataset ground declaration for AG (D1); id parsing |
| `src/n2s/evals.py` | explicit `'topo_nobulk'` |
| `scripts/run_bench.py`, `rescore.py`, `analyze_v2.py`, `summarize.py`, `select_final.py`, `paper_stats.py`, `label_ablation.py`, `analyze.py` | 4.9; schema-2 shim |
| `paper/sections/{abstract,intro,method,setup,experiments,results,conclusion}.tex`, `README.md` | section 8 |
| `tests/round3/test_I2_final_r3b.py` (new), `test_I2_contract_r3.py`, `test_I2_port_binding.py` | must pass (read `exact_strict` as `verified`, `ports_named` as `ports_bound`; contract_r3 H column names superseded by r3b F) |

---

## 5. Minimum viable version (abstract 2026-11-11, paper 2026-11-18)

Method freeze (I8): 2026-10-28. Window 10-15 to 10-28 = 10 working days. The I2 API is frozen on 10-22 so that I1, I6
and I7 build on it. Prerequisite: I7's IR fields and the cell-type schema land on D1-D2 (I7's own day plan).

**In the MVV:**

1. Codec, typed cells (3.2) and the shape registry; `html=0` name cells; tuple route keys.
2. `extract_drawn`: no invented names; issues; hidden cross-check (`enforce_hidden='header'`).
3. `binding.py`:
   - railspec resolver (3.5) with alias cells;
   - `implied_bulk` (3.6);
   - device bijection;
   - completeness (native and annotated);
   - port-direction check;
   - `Verdict` and diagnostics.
4. I1 engine hook: anchors in, solutions out (orbit cap), timeout leading to undecided; `equivalent` modes;
   `topo_equivalent`.
5. Parser pieces with I7: `Circuit.interface` (declared top ports), **`.global`**, split rail classes, `/` flattening.
6. Generator:
   - `three_terminal_ok`;
   - `rail_text` (named non-0 grounds, or the dataset legend, D1);
   - `vneg` glyph;
   - declared ports and direction glyphs;
   - device text line 1.

   ELK inherits the rule.
7. Consumers (4.9): agent gate and ladder, annotate (`required_names`, bound label check), anonymized arm, metrics
   over the orbit, schema 3 plus the shim.
8. Regression gate: the production verifier must reproduce the v3 prototype on all 3,693 saved drawings
   (`fin2/rescore_v3.jsonl`), field by field: `sound`, `cause`, `complete`, `orbit_size`.
9. Re-runs with explicit IDs:

   | Run | Circuits to regenerate | Methods |
   |---|---|---|
   | A3_dev | 11: ag0851 ag1539 ag1819 ag2302 ag2375 ag2400 ag2441 ag2459 ag2463 ag2504 ag2617 | agent_labels, rules, rules_bon, rules_bonl, elk |
   | A3_align | `ring_oscillator`, plus every design with missing declared ports/rails: ANCHOR 16 designs, Rules-BoN 20, ELK 20, Weave 21 (annotation only) | as listed |
   | B3 | 6: ag0851 ag1819 ag2302 ag2400 ag2459 ag2617 | ANCHOR |
   | C3 | the same 6 | 6 ANCHOR arms, 4 Rules arms |
   | E3_anon, E3_anon_decl | 5: ag0851 ag1819 ag2302 ag2400 ag2459 | ANCHOR (E3_anon also Rules, Rules-BoN) |
   | T3 | 5: ag0851 ag1819 ag2400 ag2459 ag2617 | ANCHOR, rules, rules_bon, elk |

   - Cached LLM intents are reused, so there are **no new LLM calls**.
   - **AG-test: 0 regenerations** from I2's rules (P7). Under D1(b) AG-test drawings get only the legend line;
     under D1(a) all AG drawings are regenerated (budgeted in D1).
10. Experiments E1(a-c), E2, E3, E4; E5 (netgen) if D5 is approved; E6-lite.

**Day plan:**

| Day | Work | Tests made to pass |
|---|---|---|
| D1 (10-15) | `names.py`, typed cells, shape registry, writer `html=0`, reader decode, tuple keys | contract_r3 B; r3b C |
| D2 (10-16) | `extract_drawn`, issues, hidden cross-check, foreign typing | contract_r3 D; r3b B |
| D3 (10-19) | `binding.py`: railspec, alias cells, `implied_bulk`, device bijection, completeness, direction | port_binding 1, 2, 5, 7, 10-12; r3b A, D (supply) |
| D4 (10-20) | engine hook (anchors, enumeration, timeout), `equivalent` modes, `topo_equivalent`, orbit metrics | port_binding 3, 4, 6, 9; r3b E, F (modes) |
| D5 (10-21) | schema 3 + shim; conventions over orbit; agent gate/ladder; annotate; anonymized arm | port_binding 13-15; r3b F (schema); contract_r3 I |
| D6 (10-22) | generator: `three_terminal_ok`, `rail_text`, `vneg`, declared ports, direction glyphs, ELK; parser hooks with I7 (`.global`, interface). **API freeze.** | port_binding 8; r3b A (bulk-only), D (`.global`); contract_r3 C, F |
| D7 (10-23) | regression vs v3 on 3,693 drawings; launch re-runs (IDs above) | regression |
| D8 (10-26) | E1 (benign edits, real-producer faults, injected bugs), E2 tables, E4; E5 if installed | - |
| D9 (10-27) | E3 cost analysis; paper text; buffer. Freeze 10-28. | all |

**Cut order if late:** E5, then E1(d) (injected bugs), then direction glyphs (check only when both sides declare,
which needs no glyph for netlist-vs-netlist), then foreign typing (no published file is foreign).

**Deferred to the full version (about +6 days):**

- interface file and CLI (1);
- hierarchical pin binding per level, with I6 (2);
- edit round-trip re-verification and xschem binding acceptance on edited files, with I7 (1);
- E1(d-e) full scripted editor faults and second-author classes (1);
- E6 full multi-domain set (1).

---

## 6. Baseline fairness under the new rules (must-fix 6)

1. **One verifier, one policy, one shape registry, one railspec for every method.** The registry includes
   EEschematic's and draw.io's electrical shapes.
2. **One required-name set.** `annotate.add_port_labels` gets `required_names(c)`, the same `Interface` ANCHOR's
   generator gets. Its per-label check is name-bound, so annotation can no longer hang a name on the wrong net
   (analysis test 15). In the published drawings it never did: no ELK or Weave drawing fails on a misbound annotation
   label (E2).
3. **The headline cross-method comparison is soundness (`exact_bound`).** Completeness is reported separately, native
   and annotated.
   - Measured: ELK and Weave show **0** port names natively on AG-dev, AG-test and ALIGN. Every one comes from our
     annotation.
   - The annotation completes Weave on 59/90 AG-dev and 56/90 AG-test, and ELK on 73/90 and 89/90.
   - Completeness is therefore never folded into a headline "exact" for methods that cannot name ports without
     annotation.
4. **The bulk rule is shared.** ELK calls the same `choose_symbol`, so the same `three_terminal_ok`. Weave's `*_lt3`
   shape keeps its registered LTspice meaning (bulk = source).
5. **Ground semantics are the same for all.** Every method's AG drawings draw VSS as a text-less ground; the D1 choice
   applies to all methods' files identically.
6. **Legacy hidden data is not used against any method** (3.2, D3): EEschematic's adapter-written hidden `gnd` would
   otherwise fail 2 drawings.
7. **Device names.** `verified` requires instance names for every method. `exact_bound_nets_only` is reported for
   methods that print none. In the published data every method prints them, so the column changes no number.
8. **Round-2 comparison kept.** Tables show `exact_topo` next to `exact_bound` per method.

---

## 7. Experiments, metrics and statistics

All statistics are paired by circuit. Analysis scripts are frozen before the re-runs. Proportions carry Wilson 95%
intervals where they are estimates; deterministic properties are stated as lemmas, not estimated. Paired continuous
differences use the Wilcoxon signed-rank test with `r = Z/sqrt(n)` and a bootstrap 95% CI of the median difference.

### E0 - Lemmas instead of acceptance experiments (should-fix "reframe E1")

- **Lemma 1.** Let π be a bijective renaming of nets that preserves `net_class`, and σ a kind-preserving permutation
  of device names. Then `circuit_graph(π∘σ(X))` is isomorphic to `circuit_graph(X)`, because node labels are kind and
  class only (graph.py:43-50). Hence the round-2 check accepts **every** class-preserving name fault. The earlier
  "994/994 port swaps accepted" is a tautology and is no longer reported as an experiment; one sentence states the
  lemma.
- **Lemma 2.** Under a total device-name bijection, conventions that depend only on device identity and the reference
  are invariant over the orbit, and rail-anchored ones are invariant on sound drawings. Proof sketch in 3.8.

### E1 - Verifier validation

**(a) False alarms on benign edits** (must be 0). This is the measurable part.

- Setup: v3 prototype (`fin2/mutation_v3.log`, harness `final/I2_mutation_v2.py` with the verifier swapped).
- Base: the published drawing with the ground text repaired (text only). 343 of 355 bases are sound; the other 12 are
  the bulk-only-rail drawings.
- Inputs: ANCHOR on AG-dev, AG-test, ALIGN and LTspice, plus AG-test Rules-BoN.

| Benign class | n | bound check accepts | round-2 check accepts |
|---|---|---|---|
| translate (+37, +23) | 343 | 343 | 342 (+1 timeout) |
| mirror (whole drawing, attachments mirrored) | 343 | 343 | 342 (+1) |
| html markup around every name | 343 | 343 | 342 (+1) |
| free note naming a net, far away | 343 | 343 | 342 (+1) |
| reference MOS d/s swap | 343 | 343 | 342 (+1) |
| reference R/C/L p/n flip | 343 | 343 | 342 (+1) |
| reference device order reversed | 343 | 343 | 342 (+1) |
| invisible reference nets renamed | 316 | 316 | 315 (+1) |
| reference names upper-cased (SPICE) | 343 | 343 | 342 (+1) |
| **total** | **3,060** | **3,060 (0 false alarms, 0 undecided)** | 3,051 (+9 timeouts) |

All round-2 timeouts (27 rows) are mutants of `al_test_vga`, where the anonymous VF2 does not finish
(`f2_mut.out`).

**(b) Name-fault classes.** These are reported once and without CIs, since detection is by construction (Lemma 1 for
the old check; anchoring for the new one) except for automorphisms.

| Fault class | n | bound check accepts | round-2 check accepts |
|---|---|---|---|
| port swap | 751 | 0 | 748 (+3 timeouts) |
| port rename to an unknown name | 827 | 0 | 824 (+3) |
| internal label-net swap | 40 | 0 | 38 |
| rail swap (two named rails) | 273 | 0 | 4 |
| ground text erased (VSS becomes node 0) | 282 | 0 | 281 (+1) |
| device swap | 891 | **5** | 888 (+3) |
| device rename to an unknown name | 1,021 | 0 | 1,018 (+3) |
| device name erased | 901 | 0 | 898 (+3) |
| device name duplicated | 891 | 0 | 0 (rejected by accident: name-keyed graph nodes) |
| connectivity control (merge) | 625 | 0 | 0 |

- The 5 accepted device swaps are anchor-preserving automorphisms: `al_powertrain_thermo` x3,
  `al_powertrain_binary`, and `lt_Parallel_resistor_when_negligible`. In the last, R1 and R2 are in parallel and
  differ only in value. All 5 become detectable once I1's attributes are bound.
- The round-2 check accepts 4 rail swaps and rejects 269: a rail swap moves a net between classes (e.g. a supply name
  onto a ground glyph net) and so changes the class labels.

**(c) Real producers' faults.** Drawings that pass the round-2 anonymous check but are not sound (`f2_real.out`):

| Producer | Drawings | Cause |
|---|---|---|
| LLM-direct | AG-dev `ag0881`, `ag2459`, `ag2481`; B3 `ag0348` | a visible name on the wrong net |
| LLM-direct | B3 `ag0851` | one drawn net carries two names |
| LLM-direct | ALIGN `al_inverter_v1`, B3 `ag1072` | floating labels |
| Weave | ALIGN `telescopic_ota_guard_ring` | `vss` and `0` merged; exact only bulk-agnostically |
| EEschematic | `ag2875` | a name on the wrong net |
| ANCHOR (agent_labels), Rules, Rules-BoN, Rules-BoNL, ELK | 69, 46, 22, 12, 17 drawings across all runs (`f2_cnt.out`) | an undrawn implied bulk |
| agent_plan, agent_roles, agent_seeds, agent_vis (non-final configs) | 12, 14, 12, 14 | an undrawn implied bulk |

These are the evidence that the stricter contract matters. They come from real producers, not from our mutations.

**(d) Scripted editor faults and injected generator bugs (MVV-lite, D8).** These are written by a team member other
than the verifier's author, before seeing results.

- **Editor faults:**
  - drag a label onto the adjacent wire;
  - copy-paste a port onto another net;
  - delete a wire and redraw it to a neighbouring pin;
  - retype a label with different case (benign in SPICE, a fault in Spectre);
  - resave through diagrams.net (benign; I7's E3c harness).
- **Injected generator bugs** (monkeypatched realize, on AG-test and ALIGN):
  - label stub on the wrong wire end;
  - MOS `pin_map` with g and d exchanged;
  - mirror without pin remap for asymmetric symbols (diode, BJT, controlled sources);
  - rail glyph on the wrong pin;
  - port terminal at another net's escape.
- **Metrics:** detection by the round-2 check vs the bound check, and the number of bugged drawings still verified
  (target: only automorphic cases).

**(e)** Independence is completed by netgen (E5).

### E2 - Re-verification of every published artifact with the final rules (must-fix 1)

v3 prototype (`fin2/I2_verify_v3.py`, rules R1-R7). Source: `fin2/rescore_v3.jsonl`/`.log`, 3,693 drawings, 0
errors. Policies:

- **sg:** the round-2 single-ground convention, for comparison only.
- **st:** the strict contract.
- **dc:** strict plus a visible typed legend `ground = G` and `Interface.ground_alias = G`, applied when the circuit
  has no node 0 and exactly one ground-class net (D1(b)). Text only, geometry unchanged.

**Soundness** (headline, comparable across methods):

| Run | Method | n | topo | sound sg | sound st | **sound dc** | first dc cause |
|---|---|---|---|---|---|---|---|
| AG-dev | ANCHOR (agent_labels) | 90 | 90 | 79 | 0 | **79** | implied_bulk 11 |
| AG-dev | Rules / Rules-BoN / Rules-BoNL | 90 | 90 | 79 | 0 | **79** | implied_bulk 11 |
| AG-dev | ELK | 90 | 90 | 79 | 0 | **79** | implied_bulk 11 |
| AG-dev | Weave | 90 | 90 | 90 | 0 | **90** | - |
| AG-dev | LLM-direct | 90 | 4 | 1 | 0 | **1** | alias 65, no_corr 14, floating 7, implied 3 |
| AG-test | ANCHOR | 90 | 90 | 90 | 1 | **90** | - |
| AG-test | Rules / Rules-BoN / Rules-BoNL / ELK / Weave | 90 | 90 | 90 | 0-1 | **90** | - |
| AG-test | agent_roles, agent_vis (not the final config) | 90 | 90 | 88 | 1 | **88** | implied_bulk 2 (`ag0232`, `ag0297`) |
| AG-test | LLM-direct | 90 | 0 | 0 | 0 | **0** | alias 70, no_corr 11, ... |
| ALIGN | ANCHOR | 33 | 32 (+1 anonymous timeout) | 32 | 7 | **32** | implied_bulk 1 (`ring_oscillator`) |
| ALIGN | Rules / Rules-BoN / ELK | 33 | 32-33 | 32 | 7 | **32** | implied_bulk 1 |
| ALIGN | Weave | 33 | 31 | 30 | 6 | **30** | alias 1, ground glyph 1, no_corr 1 |
| ALIGN | LLM-direct | 33 | 2 | 1 | 1 | **1** | alias 20, no_corr 7, ... |
| LTspice | all 8 incl. human | 52 | 46 (+6 not re-scored) | 52 | 52 | **52** | - |
| XL (AG-dev) | ANCHOR | 17 | 17 | 17 | 0 | **17** | - |
| T3 | ANCHOR / Rules / Rules-BoN / ELK | 30 | 30 | 25 | 0 | **25** | implied_bulk 5 |
| T3 | Weave | 30 | 30 | 30 | 0 | **30** | - |
| B3 | ANCHOR | 45 | 45 | 39 | 0 | **39** | implied_bulk 6 |
| B3 | LLM-direct | 45 | 6 | 3 | 0 | **3** | - |
| C3 (each of 6 arms; Rules in 4) | ANCHOR / Rules | 45 | 45 | 39 | 0 | **39** | implied_bulk 6 |
| E3_anon, E3_anon_decl | ANCHOR (+Rules, Rules-BoN) | 45 | 45 | 40 | 40 | **40** | implied_bulk 5 |
| E3_anon_test(_decl) | ANCHOR, Rules, Rules-BoN | 45 | 45 | 45 | 45 | **45** | - |
| AG (F_eesch) | EEschematic | 30 | 3 | 2 | 0 | **2** (0 if legacy hidden data were enforced) | no_corr 12, alias 13, ... |

- **ANCHOR (agent_labels) over all 19 runs:** 738/807 sound under dc. The **69** failures are exactly the reviewer's
  count. They come from 11 AG-dev circuits, re-used across subsets, and `ring_oscillator`.
- **Under st (no ground declaration):** every method's AG drawings are 0/90 (AG-dev) and at most 1/90 (AG-test,
  `ag2897`); ALIGN is 7/33 for ANCHOR.
- Undecided: 0 for every run and method.
- **Legacy hidden data.** The v3 run enforced the legacy hidden wire nets. Only 2 drawings have a hidden mismatch as
  their sole failure, both EEschematic; under D3 they count as sound, which is the 2 in the table. No other number
  changes.
- **The round-2 check missed real failures.** Every drawing that is topo-exact but not sound fails for a reason the
  round-2 check cannot see: an undrawn implied bulk, a name on the wrong net, merged rails, or a floating label
  (E1(c)). None fails for a reason that is an artifact of the new rules, except the 2 legacy hidden-data cases above.

**Completeness among sound drawings, dc policy** (native = without annotation cells):

| Run | Method | sound and complete | sound and complete natively | ports shown / native / total | rails shown / total |
|---|---|---|---|---|---|
| AG-dev | ANCHOR | 79 | 79 | 457 / 457 / 457 | 165 / 176 |
| AG-dev | Rules-BoN | 79 | 79 | 457 / 457 / 457 | 165 / 176 |
| AG-dev | ELK | 73 | 1 | 450 / **0** / 457 | 165 / 176 |
| AG-dev | Weave | 59 | 1 | 414 / **0** / 457 | 176 / 176 |
| AG-test | ANCHOR | 90 | 90 | 418 / 418 / 418 | 178 / 178 |
| AG-test | Rules-BoN | 90 | 90 | 418 / 418 / 418 | 178 / 178 |
| AG-test | ELK | 89 | 1 | 417 / **0** / 418 | 178 / 178 |
| AG-test | Weave | 56 | 1 | 371 / **0** / 418 | 178 / 178 |
| ALIGN (declared) | ANCHOR | 17 | 17 | 129 / 129 / 176 | 55 / 62 |
| ALIGN (declared) | Rules-BoN | 13 | 13 | 121 / 121 / 176 | 55 / 62 |
| ALIGN (declared) | ELK | 13 | 0 | 116 / **0** / 176 | 55 / 62 |
| ALIGN (declared) | Weave | 12 | 0 | 116 / **0** / 176 | 53 / 62 |
| LTspice | ANCHOR / Rules-BoN / human | 52 | 52 | 37 / 37 / 37 | 60 / 60 |
| LTspice | ELK | 52 | 27 | 37 / 0 / 37 | 60 / 60 |
| LTspice | Weave | 50 | 29 | 34 / 3 / 37 | 60 / 60 |

**ALIGN names ANCHOR does not draw** (16 designs):

- **Ports:**
  - `n1 n2` (adder); `tail`; `id` (2 designs); `d1`;
  - `AN AP BN BP ON OP RDY` (comparator1); `DIP`;
  - `on_d[0..15]` (powertrain_binary/thermo); `s0..s3`, `vmirror_vga`;
  - `s0_ctle s3_ctle vmirror_ctle`; `cmfb_p1`.
- **Rails:** `vps` (4 designs), `vss_ota`, `vccx/vssx`.
- The ALIGN declared signal-port total is 176. The analysis stage's 182 counted the rail-like declared ports (`vps`,
  `vss_ota`, ...) as signal ports; they are rails here.

**Production report.** Per method x benchmark, before and after regeneration: `exact_topo`, `exact_bound`,
`interface_complete` (native/annotated, with `ports_source`), `verified`, undecided, and cause counts.

### E3 - Cost of completeness and of the bulk rule

- **Design.** Same placements; realizations before and after the I2 generator rules. The rules are 4-terminal symbols
  for the 12 bulk-only circuits, declared ports and rails on ALIGN, and ground text per D1.
- **Metrics.** Crossings, bends, wirelength, area per device, labels, symbol overlaps. Paired Wilcoxon with effect size
  and bootstrap CI. The ANCHOR vs Rules-BoN gap is reported before and after.
- **Preview (D1(a), naming VSS on every ground glyph).** Rules, same placement, 197 AG circuits
  (`final/e3_vss.log`):

  | Metric | Change | p |
  |---|---|---|
  | crossings | +0.09 | 0.20 |
  | bends | -0.25 | 0.50 |
  | wirelength | +0.6% | 2.4e-7 |
  | area | +1.2% | 1.7e-14 |

  Under D1(b) geometry is unchanged by construction.

### E4 - Runtime

v3, read + extract + verify, 20 workers on a server at load average about 60:

| Tier | n | median | p95 | max |
|---|---|---|---|---|
| S (up to 10 devices) | 1,470 | 0.03 s | 0.08 s | 0.22 s |
| M (up to 25) | 1,168 | 0.17 s | 0.34 s | 0.83 s |
| L (up to 45) | 988 | 0.32 s | 0.73 s | 2.1 s |
| XL (more than 45) | 67 | 0.92 s | 5.6 s | 24.8 s |

- The XL maximum is Weave's `al_test_vga` (156 devices), dominated by the geometry loops (4.4). ANCHOR's
  `al_test_vga` takes 6.0 s.
- The fast path decided 3,672/3,676 device-bound drawings; VF2 decided 4 (LLM-direct/EEschematic, at most 6 devices);
  0 undecided.
- **The round-2 anonymous mapping did not finish within 20 s on 15 sound drawings** (XL set). In the analysis run it
  caused the 240 s job timeouts on `al_test_vga` for 3 methods.
- **Production report:** fast-path coverage, VF2 fallback and undecided counts per tier and method, and time with the
  grid index.

### E5 - Independent oracle (netgen; decision D5)

1. Write each extracted `DrawnCircuit` (names as drawn) and the source as SPICE subcircuits with their required ports.
2. Run `netgen -batch lvs` with pin matching by name.
3. Report agreement with `exact_bound` on all E2 drawings and E1 mutants (Cohen's kappa), with every disagreement
   adjudicated.

netgen is shared with I8's verification chain.

### E6 - Multi-domain and split-supply binding (with I8)

**Locked set before the runs (about 20-30 circuits):**

- the 27 Circuits-LTspice split-supply files (`vcc/vee`, `v+/v-`). 26 of them are excluded today for unsupported
  symbols; they become usable with I7's black boxes;
- ALIGN `mimo_bulk` (`vdda_bb/vddd`), `switched_capacitor_filter` (`agnd/vss`) and `telescopic_ota_guard_ring`
  (`0/vss`);
- NSX cells with two or more domains;
- 8 hand-written textbook circuits, committed before any run.

**Measures:** `verified` and rail completeness per method; `rail_domain_swap`, `gnd_vee` and `implied_bulk_relocate`
detection.

**Fallback wording if not ready:** "supply-domain binding is unit-tested only".

### E7 - Name-anchored read-back: not part of I2

The re-scored cached VLM answers (AG-test, GPT 0.631 vs 0.574, p=0.08; Opus 0.423 vs 0.308) are post hoc. They are
confounded by label density (4.14 vs 0.54 label symbols). They are handed to I4 for pre-registration, with a metric
restricted to names visible in both drawings, and are not claimed here.

---

## 8. Paper claims

### 8.1 Claims the paper can make after the MVV

- **The contract.** "A drawing counts as verified only if the circuit re-extracted from the **visible** content of the
  emitted file corresponds to the netlist with every visible net, rail and device name bound to the netlist object of
  that name, every implied connection resolved by a published drawing convention, and every interface port and rail
  shown by name. A search that times out counts as not verified."
- **Interfaces.** "Declared interfaces are used where the source declares them (ALIGN, LTspice). AnalogGenie declares
  none; its ports are inferred by a name rule, and completeness there is relative to that rule."
- **Re-verification exposed real errors.** "Re-verifying all 3,693 published drawings with the stricter contract
  exposed errors the anonymous check could not see:
  - 69 of 807 ANCHOR drawings, and the same circuits for every rule-based method and ELK, implied a bulk rail that is
    drawn nowhere (Weave: none);
  - LLM-direct, Weave and EEschematic drawings carried names on wrong nets or merged rails."

  After the generator fix, report E2-after for ANCHOR and all methods.
- **Correctness tool, not a contribution.** "Name-bound checking is standard LVS practice; we adopt it as the
  framework's correctness contract."
- **Lemma 1** about the round-2 check, one sentence.
- **Netgen agreement** (E5), if run.

### 8.2 Wording that must change

| Location | Current | Change |
|---|---|---|
| abstract.tex:6, intro.tex:31 | "checked for graph isomorphism with the netlist" | "checked for name-bound equivalence (LVS-style) with the netlist" |
| intro.tex:39 | "drawn exactly, with every named port shown" | numbers from E2-after; "every declared or inferred port and every rail shown by name and bound to its net" |
| method.tex:68-70 | "The check ignores names, so we also check that every named port appears by name." | describe 3.1-3.9; drop the sentence |
| setup.tex:36-37, experiments.tex:46-47 | isomorphism plus "every named port is visible" | soundness and completeness as separate columns; port source stated |
| experiments.tex:50 | "mapped to input nets through the isomorphism" | "through the name-bound correspondence (unique on every sound drawing; minimum over the orbit otherwise)" |
| experiments.tex:64, results.tex:3-4, 27, conclusion.tex:5 | "All 237 ANCHOR drawings ... isomorphic ... show every named port" | E2-after numbers; topo-exact reported next to them |
| README.md:7, 52 | "verified to be electrically identical" | the contract and its limits (with I1/I7) |

### 8.3 Claims the paper must not make

- **"ANCHOR's soundness stays at 100%" (retracted).** It was an artifact of the analysis prototype's free bulk
  pseudo-net; E2 shows 79/90 AG-dev, and Weave is better on this point. Nothing about soundness goes into the
  2026-11-11 abstract until E2-after exists.
- **"ALIGN completeness 182/182" or any after-fix completeness figure before it is measured.**
- **Novelty of name-bound checking.** It is a correctness repair.
- **That ANCHOR's soundness shows difficulty.** The generator writes the names it is checked against; the evidence is
  baselines under the same rules, real-producer faults (E1c) and netgen (E5).
- **Electrical or simulation equivalence** (I1/I7).
- **Correctness of an inferred interface;** AnalogGenie completeness as evidence (circular).
- **Supply-domain binding on real designs** unless E6 runs.
- **Port direction claims** beyond sources that declare directions; hierarchical binding (I6, full version).
- **Read-back advantages from name-anchored scoring** (I4).

---

## 9. Risks

| Risk | Mitigation |
|---|---|
| Stricter rules favour Weave on bulk-only rails (AG-dev 79 vs 90) | Reported as a finding (8.1). After the generator fix the cause is gone; E3 reports the cost. |
| Declared ports and 4-terminal symbols add clutter on ALIGN and 12 AG-dev drawings | E3 measures it; it applies to every method through annotation. |
| D1(a) changes all AG drawings after AG-test was scored | D1(b) keeps geometry; if (a), budget AG regeneration plus VLM re-evaluation and disclose (I8 locked-method protocol). |
| Prototype vs production drift | Regression gate on all 3,693 drawings (D7). |
| Automorphic device swaps remain | Listed; closed by I1 attributes. |
| VF2 time-outs on large unnamed drawings | Undecided is never verified and is reported; grid index for geometry. |
| AG ports inferred by regex | Stated as inferred; ALIGN and LTspice are the evidence sets. |
| Three issues (I1, I2, I7) touch `netlist.py`, `drawio.py`, `extract.py`, `graph.py` | Ownership table (4.1); I7 IR first; cell-type schema frozen on D1-D2; I2 API on 10-22. |
| Railspec vs real EDA netlisting (xschem `GND` naming) | I7's E2/E3b oracle confirms before the freeze; table in code. |
| Field-name conflict with I1 (`exact_strict` kept there) | Decision D2. |
| Multi-domain set not ready | "Unit-tested only" wording. |

## 10. Effort estimate

- **MVV: about 9 working days** of I2 work (7 development + 2 regression, re-runs, experiments, tables). The reviewer
  estimated 7-8; the extra day is the typed-cell schema and the regression gate.
- **Full version: about +6 days.**
- **Compute:** about half a server day for the re-runs (cached intents, no LLM calls).
- **API:** VLM re-evaluation only for changed drawings (D4).

## 11. Dependencies

| Issue | What I2 needs from it | What I2 gives it |
|---|---|---|
| **I7** (hard) | IR and front end: `.global`, aliases, flatten `/`, `Interface` built by the parser; cell-type roles in the `<object>` model; writers that call `railspec.rail_text`; renetlist oracle for the railspec acceptance (3.5) | `verify_file`, `required_names`, `implied_bulk`, typed-cell rules, `ports_bound` for `reverify` |
| **I1** (hard) | engine with anchors and solution enumeration; attribute labels; `equivalent` modes; field names | binding policy, anchors, completeness, `exact_bound` semantics (soundness only), orbit metrics |
| **I8** | typed-rail anonymization; NSX declared pins; netgen; locked protocol for the D1 disclosure | `ports_source` and rail tags in the protocol |
| **I6** | rail inference R1-R4 (topology source); hierarchical binding (full version) | per-level `Interface` and bound container ports |
| **I4** | - | name-anchored read-back handed over (E7) |
| **I3, I5** | tables regenerate with schema 3 | - |

## 12. Decisions that need the user

- **D1. AnalogGenie ground.** AG has no node 0; VSS is drawn as a text-less ground by every method.
  - (a) Name VSS on every ground glyph. EDA-faithful, but changes all 197 AG drawings: geometry preview +1.2% area,
    crossings n.s. Needs VLM re-evaluation and disclosure.
  - (b) Declare VSS as the dataset's global ground and add a visible legend line `ground = VSS` to every method's AG
    files. Text only; geometry and AG-test unchanged; disclose that the VLM evaluations saw legend-free PNGs.
  - (c) Keep the files and report AG soundness only under the round-2 single-ground convention.
  - **Recommendation:** (b) for the paper tables; (a) as the frozen deliverable default for new inputs and EDA export.
- **D2. Field names.** Drop `exact_strict`/`ports_named` in schema 3 (recommended, review must-fix 7), or keep
  `exact_strict` with I1's new meaning (I1_design.md:312). Either way I1's `exact_bound` is soundness only and
  completeness moves to `interface_complete`. The I1, I2 and I7 round-3 tests read `verified`.
- **D3. Legacy hidden data.** Report hidden wire-net mismatches in round-2 files separately (recommended). The
  alternative is to enforce them, which turns EEschematic 2/30 into 0/30 for an adapter artifact.
- **D4. Re-run and VLM budget.** The ID lists of section 5, plus VLM re-evaluation of the changed ALIGN drawings
  (16-21 designs per method) and the 12 bulk-only drawings.
- **D5. netgen installation** (private conda env on data2, shared with I8) for E5.
- **D6. Multi-domain set (E6).** Composition, size (about 20-30) and locking with I8 before the freeze.
- **D7. Port-direction glyphs in the MVV** (only for sources that declare directions).
- **D8. Baselines without instance names.** `verified` requires names (recommended), with `exact_bound_nets_only` as
  the secondary column.
- **D9. AG completeness in the paper.** Reported as relative to the inferred rule (recommended). The evidence sets are
  ALIGN (declared) and LTspice (human flags).

## 13. Changes from the critique

**Must-fix items:**

| # | Critique | Resolution | Evidence |
|---|---|---|---|
| 1 | Retract "ANCHOR soundness stays 100%"; re-run E2 with production rules | Retracted (8.3); E2 re-run with the final rules (v3): AG-dev 79/90 for ANCHOR and every non-Weave generator, Weave 90/90; 69 failing ANCHOR drawings, per run | `rv_bulk.out`, `rescore_v3.log` |
| 2 | Verdict from visible content; hidden only cross-checked; one shared implied-bulk function | 3.2 (visible anchors, cross-check, `HiddenVisibleMismatch`); 3.6 `implied_bulk`/`three_terminal_ok` used by realize, ELK and the verifier; scope 11 AG-dev + 1 ALIGN, 0 AG-test | P4, P7; r3b A, B |
| 3 | Type every text cell first | Cell-type table and device-label grammar with I1/I7 (3.2); untyped text = warning, never anchor; foreign typing rule | P1-P3; r3b C |
| 4 | Alias rules = EDA export; `.global` in the MVV | `railspec` table shared with I7's writers (3.5); text-less ground only for node 0 or a declared, visibly legended global ground; text-less supply only for a declared global supply; parser `.global` in the MVV | P5, P6; r3b D |
| 5 | "Mapping unique" wrong; metrics over automorphisms; undecided | Corrected (3.8): orbit enumeration, Lemma 2, min/max; measured orbit 1 on 3,189 sound drawings; 43 round-2 conventions used a name-inconsistent automorphism; undecided never verified, printed in every table | `rescore_v3.log`, `f2_summ.out`, `f2_real.out`; r3b E |
| 6 | Baseline fairness in the MVV; soundness separate from completeness | annotate on `required_names` with a bound label check; `fair_render` on `exact_bound`; ELK shares the bulk and rail-text rules; native vs annotated completeness (ELK/Weave 0 native port names); headline = soundness (6) | `f2_summ.out` |
| 7 | Settle API and field semantics; audit callers | I1's modes adopted (`'strict'` name-bound, `'topo'` round 2); `topo_equivalent` alias; schema 3 without `exact_strict`/`ports_named` (D2); caller audit 4.9 | r3b F |

**Should-fix items:**

| Critique | Resolution |
|---|---|
| Independent oracle | E5 netgen (D5) |
| Reframe E1 | E0 lemmas; E1 = benign false alarms, real-producer faults, scripted editor faults and injected generator bugs by a second author |
| Verifier-side tests | `test_I2_final_r3b.py`: no-drawn-rail, two low rails, hidden `n2s_bulk`, hidden `n2s_name`, untyped text, text-less supply, `.global`, timeout, fast path vs VF2 property, orbit, schema |
| Rail sources | Declared, then node 0, then topology (I6), then name; tagged (3.7) |
| Multi-domain evidence | E6 locked set with real LTspice split-supply files; fallback wording |
| Read-back post hoc and confounded | Out of I2; to I4 with a both-visible-names metric (E7) |
| Scope re-runs per run | Explicit ID lists (5); AG-test 0 from I2 rules; D1 budget |
| Large-design timing | E4 per tier; anonymous mapping timeouts reported; grid index |
| Direction/role checks | `PortDirectionMismatch` when both sides declare; orientation-aware `_role_label` for K-coupled inductors and registry-flagged asymmetric MOS (3.7) |

**Residual reviewer attacks:**

| Attack | Answer |
|---|---|
| Standard LVS, not a contribution | Agreed (8.1, 8.3). |
| Tautological for own outputs | E2 found 69 own-output failures; E1(c) real-producer faults; the value shows in edits and EDA round trip (I7). |
| AG interface guessed | Stated (8.1, D9). |
| No real multi-supply data | E6 or "unit-tested only". |
| Parallel/identical swaps | Closed by I1 attributes; listed. |
| Circularity | Second-author E1(d); netgen E5. |
| Hidden attributes | Never anchors (3.2). |
| Stricter contract favours Weave | Reported honestly; fixed generator; E3 cost. |

---

## Appendix A - Artifacts (server, `r3/I2/fin2/`)

| File | Content |
|---|---|
| `I2_verify_v3.py` | v3 prototype: v2 plus R1 shared `implied_bulk`, R2 text-less supply rule, R3 declared ground legend, R4 hidden as error, R5 typed text, R6 native completeness, R7 orbit |
| `I2_rescore_v3.py`, `f2_run_v3.sh`, `rescore_v3.jsonl/.log` | E2 with sg/st/dc policies, orbit, conventions (min/max and round-2) |
| `f2_summ.py/.out`, `f2_ids.py/.out`, `f2_real.py/.out`, `f2_cnt.py/.out`, `f2_hidden.py/.out` | E2 details: conventions, timing, completeness, ID lists, real-producer faults per method, orbit sanity, hidden mismatches |
| `f2_mut.py/.out` | E1 details: round-2 timeouts (all `al_test_vga`), the 5 accepted device swaps |
| `f2_probe.py/.out` | probes P1-P7 (typed text, hidden bulk, text-less supply, `.global`, shared bulk rule scope) |
| `I2_mutation_v3.py`, `f2_run_m3.sh`, `mutation_v3.jsonl/.log` | E1(a, b) on v3 |
| `test_I2_final_r3b.py`, `pytest_final_r3b.log` | this stage's tests on round-2 code (14 failed, 1 passed) |
| `rv_bulk.out` | the reviewer's recount, re-run |

Earlier stages: `r3/I2/` (analysis), `r3/I2/final/` (v2 prototype, `rescore_v2*`, `mutation_v2*`, `e3_vss*`).
