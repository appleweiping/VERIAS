# Round 4 deep read: correctness verification and native EDA

Scope: `src/n2s/{extract,graph,binding,verdict,reverify,simcheck,drawio,schema,eco,junctions}.py`, `src/n2s/eda/*.py`,
`src/n2s/wpi/xschem_read.py`. I also read the directly coupled code in `pipeline.py` (`_evaluate_r3`), `display.py`
(S==D and visibility), `railspec.py`, `search.py` (`run_arrangement`), `probe/m3/drawing.py` (the candidate gate and
objective), `scripts/run_native_smoke.py`, `scripts/run_align_deepseek.py` (preflight),
`scripts/audit_align_delivery.py`, `scripts/replay_release_certificates.py`, `scripts/oracles/netgen_lvs.py`,
`scripts/mutation_verify.py`, and the evidence in `results/round3_native`, `round3b_native`, `round3_release_gate`,
`round3_production_display`, `round3_junctions`, `round3b_final` (REVIEWED_RESULTS, file_audit).
No existing file was modified.

---------------------------------------------------------------------------------------------------------------------

## 1. Where verification sits in the production flow

```
source deck --(n2s.netlist.parse_top, our parser + ledger)--> reference IR c   [same IR object drives generation]
  -> recognize / place (CP-SAT) / realize (router)  -> in-memory Schematic sch
  -> probe/m3/drawing.draw(): for each pitch rung: realize -> verify(ctx, sch, "verified")
        = pipeline.evaluate(c, sch, cfg=r3)  (to_drawio -> read_drawio -> full r3 certificate)
     if no rung verifies: rung 4 = every signal net as labels, rung 5 = rail pins as labels too   (drawing.py:72-94)
  -> measure(): X (crossings), Lw (wire-replacing label symbols), J = X+Lw, hard = overlaps + wire-through-symbol,
     K = J + 5*hard (inf if unverified), S = K + 0.2*bends + 0.001*WL + 1e-6*area                (drawing.py:108-132)
  -> search selects among VERIFIED candidates only (probe/m3/search.py:131-147, gate="verified")
  -> search.run_arrangement: text = to_drawio(sch); verdict = evaluate(c, sch)  (search.py:173-174); writes .drawio (210)
  -> junctions.write_presentation: evaluate(before) -> cleanup + junction dots + node names -> WRITE file ->
     read_drawio(saved bytes) -> evaluate(via_drawio=False) -> all_branches_marked audit        (junctions.py:137-175)
  -> post hoc: replay_release_certificates.py / audit_align_delivery.py re-read saved bytes from disk and call the
     same pipeline.evaluate(via_drawio=False)   (replay:142-144; audit:48-49)
```

Consequences:
* The verifier is not only a certificate; it is the router's acceptance oracle inside generate-and-test. Every
  selected drawing passed it by construction (80/80 main search, 24/24 + 24/24 primary in r3b). Any blind spot of the
  verifier is therefore *selected for* by the search (Goodhart): an acceptance mode that a human would misread is
  not penalized unless a metric catches it.
* "Saved-file verification" is real for the post-hoc audits and the display copy (bytes read from disk). In the
  search itself the verdict is computed on `to_drawio(sch, cfg=r3)`, a second serialization of the same object
  (search.py:173 vs pipeline.py:140); it equals the written bytes when the active writer is `object` (N2S_PROFILE=r3),
  and the release gate re-read from disk closes the gap anyway.
* "Independent audit" (round3b_final/file_audit) = a separate process running the same `n2s.pipeline.evaluate` on the
  saved bytes. Process-independent, not implementation-independent.

---------------------------------------------------------------------------------------------------------------------

## 2. The round-3 certificate: composition

`schema.compose_verified` (schema.py:112-117):
`verified = input_complete AND exact_bound AND interface_complete AND exact_attr != False AND lint_clean AND NOT verify_undecided`.
`compose_levels` (120-139): `full` (exact_attr not None and verified) > `bound` > `topo` > `fail`; `visible_full` =
exact_full AND V (G1-G6), a separate level. `pipeline._evaluate_r3` (pipeline.py:115-231) fills the parts:

| Part | Field | Computed by | Input it reads |
|---|---|---|---|
| I | input_complete | source ledger (`c.ledger.complete`), pipeline.py:149-152 | the parser's own line/char/token accounting |
| T/B | exact_bound | `binding.verify_file(ref, xml)` pipeline.py:144 | the serialized/saved draw.io text |
| P | interface_complete | same Verdict (`complete`) | visible names of ports/rails |
| A/R/C/SD | exact_attr | `graph.verify(ref, ext, binding={"nets": {}})` (147) + `display.visibility_report(ext, scene)` S==D (168-177) | `ext = extract(read_drawio(xml), naming="r3", ir="canon")` |
| L | lint_clean | any error of part L among all issues (178-179) | reader + extractor issues |
| - | verify_undecided | binding or attr VF2 hit 30 s (164) | |
| V | visible_full (separate) | visibility_report G1-G6 (181) | draw.io scene |
| diag | exact_topo, ged_sim, conn_f1, conventions | topo_equivalent, recognize() | |

Issue registry: verdict.py:34-94 (codes with `part`, `severity`, `sound`). VerifyPolicy defaults (verdict.py:133-146):
ground_glyph='node0', require_devices, mode strict (MOS bulk kept), attrs/cards/visible on, timeout_s 30,
orbit_cap 64, enforce_hidden 'header'.

---------------------------------------------------------------------------------------------------------------------

## 3. Reading layer: `drawio.read_drawio` (drawio.py:868-1148)

* Decodes mxfile / bare mxGraphModel / compressed diagrams (base64 + raw inflate + URL decode), `<object>`/`<UserObject>`
  wrappers (data on the wrapper, geometry/style on the inner mxCell), placeholders, HTML labels (decode_label 730-740),
  parent-relative geometry, `visible="0"` chains. defusedxml (no DTD/entity expansion).
* Mode: 'n2s' if the root provenance or any `n2s=`/n2s_role marker exists, else 'foreign' (published typing rule:
  a single-token text whose anchor touches a wire end/pin within TOL is a net label, 1105-1114), 'legacy' on request.
* Symbols (`_symbol_from_style`, 595-622): stencil decoded from the style; **pin positions come from the stencil's own
  `<constraint name=role>` elements in the file**; if they match the library symbol (|dx|,|dy|<0.6) the LIB Symbol is
  returned. `BUILTIN_MAP` (579-592) maps draw.io's own electrical shapes for LLM-written files, pins scaled from ours.
* Edges: `sourcePoint`/`targetPoint`/`Array` points relative to the parent; **an attached terminal (`source`/`target`
  + `exitX/exitY`) overrides the free point** (1083-1088, `_terminal_point` 1151-1167 handles flipH/flipV, not
  `rotation`). `Inst.pin_xy` (schematic.py:51-52) also handles only flips. The writer never rotates, so generated files
  are consistent; a user-rotated symbol in an edited file is misread (most likely fail-closed via UnattachedPin /
  NoCorrespondence, but the reader's geometry then differs from what draw.io renders).
* Text: in n2s mode only typed cells (netlabel/port/rail/alias/legend/directives) carry names; other text is annotation
  (UntypedText warning; FreeTextNearWire warning at <=10 px, 1115-1124). Text never connects.
* Hidden vs visible cross-check (pass 4, 1127-1132): n2s_name vs device line 1, n2s_net vs label text ->
  HiddenVisibleMismatch (error with header).
* Electrical cells on page >1 -> ExtraPageWithElectricalCells (L error).
* Scene for visibility: `display.scene_from_drawio(source_xml)`; note it builds wire polylines from
  sourcePoint/targetPoint (display.py:1003-1018), not from terminals, i.e. a different geometry interpretation from the
  connectivity reader. Identical for generated files; can diverge after manual edits.

Writer (`_to_drawio_object`, 353-509): every data cell is an `<object>` wrapper; device label line 1 = instance name,
lines 2+ = parameter tokens, tokens equal to stored fields become placeholders (`_device_label` 244-279); wires are bare
edges with `n2s=wire;n2snet=<source net>` (hidden naming hint); provenance on cell id 0.

---------------------------------------------------------------------------------------------------------------------

## 4. Geometric connectivity: `extract.py`

Electrical rules (docstring 3-8; `_geom_unions` 167-202): a pin or dot on any point of a wire segment connects; a wire
END on another wire (T) connects; coincident pins connect; interior/interior crossings do NOT connect unless a dot is
there; equal visible names are one net. TOL = 1.5 px (53), grid index cell 32 px. Oblique segments allowed (LLM
drawings).

`extract_drawn` (379-649) builds a DrawnCircuit without reference knowledge:
* naming priority (518-576): visible name (label/port/named rail glyph) > text-less ground (node 0 or the declared global
  ground of a visible alias cell) > hidden `n2s_net` of the wires (naming only) > hport name > synthetic `_uN`.
  Issues: LabelConflict (two visible names), NetNameConflict / NetNameSplit (hidden), HiddenVisibleMismatch.
* drawn rails (578-586): named nets carrying a gnd/vneg (low) or vdd (high) glyph.
* devices (588-647): kind from the symbol name (`sym_kind`, SYM_KIND table 92-114); name = visible line 1;
  3-terminal MOS bulk = `binding.implied_bulk` = the UNIQUE drawn rail of the polarity class, else
  ImpliedBulkUnresolved (never invented except in 'foreign' mode, reported). `*_lt3` = bulk tied to source.
  KindSymbolMismatch, DuplicateInstance, UnattachedPin, DanglingWireEnd.
* `extract()` r3 (880-961): **device parameters come from the hidden attribute layer `n2s_p_<k>`** (`_record` 785-864),
  evaluated in the directives-box `.param` scope; `n2s_v_<k>` cache checked (StaleValue); `n2s_ref_*`, `n2s_expr`,
  `n2s_model`. Cards (.param/.model/.global/.option/.temp/K/undrawn .subckt/testbench) come from the **visible** lines
  of the directives box, which are cross-checked against stored `n2s_card_<i>` (VisibleTextMismatch, 895-905).

So for device attributes the chain is: source == hidden D (part A), visible text == render(D) (part SD, display.py).
For cards the visible text itself is compared with the source.

---------------------------------------------------------------------------------------------------------------------

## 5. Name-bound binding: `binding.verify_file` (binding.py:1082-1345)

1. Read: `_read_view` (388-401). Text input -> `_view_from_text` (404-443) which re-parses the XML (`_scan`, wrappers,
   n2s markers, RoleShapeMismatch cross-check), builds a bare-mxCell copy (`_bare_copy` 284-323) and calls the same
   `read_drawio`. Schematic input -> `_view_from_schematic` (494-526) typed from `inst.role` (used by the release
   gate/audit path, `via_drawio=False`). The two paths are not identical (see bugs).
2. Alias cells vs interface (1107-1113); text-less glyph resolution through `railspec.resolve` (1120-1129): text-less
   gnd = node 0 (or declared+shown global ground); text-less vdd/vneg/body without a declared+shown alias ->
   TextlessSupplyGlyph.
3. `_build` (557-645): its own union-find over the same predicates (`extract.TOL/_on_segment/_near`). Equal visible
   names union; all text-less glyphs of one shape are one net. Floating typed labels -> FloatingLabel (sound error).
4. Names: >1 name on a net -> AliasConflict; a visible name not in the reference -> UnknownName; reference case
   collisions -> CaseCollision.
5. Devices (`_drawn_devices` 717-774, `_bijection` 777-791): total bijection by canonical instance name
   (DeviceUnknown/Missing/Duplicate/Unnamed/KindMismatch; subckt kind includes the cell name); line 1 must be a single
   name token (DeviceTextGrammar).
6. Hidden cross-check (`_hidden_check` 1358-1408): wire n2s_net per drawn net, n2s_name, n2s_net/n2s_port, n2s_dir,
   n2s_bulk. Under 'header' policy a mismatch is a soundness error. Hidden data can only REJECT here.
7. Correspondence: `_fast_path` (816-874) unit propagation under the device bijection (MOS d/s and unoriented R/C/L
   ends interchangeable; anchored names must match), then anchored VF2 (`_anchored_vf2` 910-920; node labels = kind
   (+cell) + canonical device name, net labels = visible name or 'free', edge labels = role multisets) with a 30 s
   deadline -> VerifyUndecided.
8. Port directions (1233-1241), flags and first cause in fixed order (CAUSE_ORDER 69-71; 1246-1262).
9. Completeness (1264-1304): required ports = declared (Interface/.subckt), else inferred by
   `recognize.classify_port` (975-985, 1039-1041); required rails = declared, name-class, and rail-like bulk/port
   names (`required_names` 988-1042). A required name must be VISIBLE and BOUND. `native` names count label, port and
   rail cells alike (1269) - a port drawn as a plain net label satisfies interface_complete.
10. Orbit (1306-1314) up to 64 correspondences, used only for orbit-min/max convention metrics.

Equivalence notion = schematic LVS with name anchors: devices pinned by instance name, ports/rails/visible internal
labels pinned by name, unlabeled internal nets free, MOS d/s symmetric. With devices pinned the net map is forced up to
local d/s and passive-end swaps, so VF2 is rarely needed.

---------------------------------------------------------------------------------------------------------------------

## 6. Attribute engine: `graph.verify` / `correspond` (graph.py:913-1162)

* Bound level (attrs off) then full level: device node label = name + `semantics.signature` (kind, canonical model,
  canonical params); edge label = (sorted roles, MOS pin-attached records ad/pd/nrd vs as/ps/nrs via
  `incidence_records`, semantics.py:657-697) - so a d/s swap on a MOS with asymmetric pin records IS detected; F/H ctrl,
  K members and B/E/G V(n)/I(x) are pseudo-net nodes ('ctrl:<V>', 'kref:<L>', 'vnode').
* `oriented` (semantics.py:807-825): explicit, C/L with ic=, K-coupled, or referenced branch current. MOS model
  asymmetry (LDMOS/asymmetric BSIM) is NOT represented: d/s always interchangeable.
* `_cards_equal` (1084-1088): C1 (param/model/subckt/global/option/temp) and C2 (testbench text) Counters + expression
  provenance.
* In the pipeline the attribute correspondence is run with `binding={"nets": {}}` (pipeline.py:147): all nets free on
  both sides; names are bound only in verify_file. The two correspondences are computed independently; with devices
  pinned by name this is practically harmless.
* `equivalent()` keeps round-2 anonymous semantics when the CALLER module is in `LEGACY_CALLERS`
  (graph.py:259-270, 1186): the same call means different things depending on `sys._getframe(...).f_globals["__name__"]`.
  The r3 pipeline path calls `verify`/`topo_equivalent` explicitly, so it is unaffected, but this is a footgun.

---------------------------------------------------------------------------------------------------------------------

## 7. Displayed text: `display.py` (S==D and V)

* Policy 'dl' (display.py:3-21, 110-164): line 1 = name; value kinds show every key; MOS/BJT/diode/subckt keys constant
  across the family go to a LEGEND cell; layout keys (ad as pd ps nrd nrs sa sb sd sca scb scc) and pin records are
  hidden and shown only as a count token `(+k)` (221-222).
* S==D (`text_matches` 352-365): parse(visible lines) == parse(render(D)) on name/model/params/refs/hidden-count.
  Semantic (accepts '1000' for '1k'). Legend checked likewise (visibility_report 800-812).
* V (G1-G6, 22-34; constants 58-67): not hidden, font >= 6 px, contrast >= 3:1, estimated text box (0.6 x font per
  char, 1.2 x font per line), ownership <= 40 px from own body and >= 4 px closer than any other body, no collision with
  wires/bodies/text, on page.
* Device text cells are bound to devices by `n2s_name` first (hidden), else visible line 1 (scene_from_drawio 1057);
  the name is then compared in text_matches, so a mismatch surfaces.
* V is excluded from `verified`. Historical evidence: release gate 117/122 verified but only 52/122 visible_full
  (round3_release_gate/README.md); production display 5/12 independent displays visible_full; r3b formal_v4 after the
  text refinement: 118/120 visible (round3b_final/file_audit/README.md).

---------------------------------------------------------------------------------------------------------------------

## 8. Edit utilities

* `reverify.reverify` (reverify.py:400-410). draw.io (`_reverify_drawio` 427-683): inventory (pages, library shapes),
  identity (n2s_name > 'dev_<name>' id > visible name; diff only), stored-data D vs visible text (S==D, legend,
  directives CardMismatch 697-722), its own lint (`_components` 351-396, O(pins x segments) and an O(pins x keys)
  UnattachedPin loop at 612), then **the verdict is `pipeline.evaluate(src, read_drawio(text, scene=True),
  via_drawio=False)`** (657-674) - one contract, fail-closed on exceptions (VerifyUndecided). Report.verified also
  requires no other error-level issue except part V (680-682). Repairs: `relabel` (S := render(D)) and `adopt_visible`
  (D := parse(S)).
* `reverify` .sch (922-986): `X.renetlist` (xschem's own netlister), `_name_pinned_sch` (older name-pinned VF2 + net
  name check, 738-820), native port declarations/direction/order from xschem's netlist header, `graph.verify`,
  source ledger, optional ngspice `sim_agree`.
* `eco.update` (eco.py:64-126): parameter-only ECO; identity, same device set and kinds, connectivity unchanged via
  `_name_pinned_verdict(attrs=False)`; patches n2s_p_* and regenerates labels/legend; then reverify. Anything else ->
  NeedsRegeneration.
* `junctions` (junctions.py): `junction_report` (18-49) finds branch points with >=2 arms and degree >=3 at wire ends,
  pins, hports, dots; unmarked ones are "missing"; branch points whose wires carry >1 hidden route name are
  "conflicting". `annotate_junctions` adds dots only at points where extraction already connects (no new
  connectivity) and one name label per unnamed >=3-pin node. `write_presentation` re-verifies the saved bytes and
  requires all_branches_marked and no visibility regression. The RAW certificate does not include the junction audit:
  a raw file may contain an unmarked 4-way meeting (two wire ends on one interior point) that extraction connects but a
  human reads as a bare crossing; only the display copy is guaranteed to mark it. The 98-file audit found no missing
  legitimate dots (round3_junctions/README.md), so this is a latent, not observed, risk.

---------------------------------------------------------------------------------------------------------------------

## 9. Native EDA (src/n2s/eda, wpi/xschem_read)

### 9.1 xschem writer and re-netlister (eda/xschem.py)
* `write_sch(sch, c)` (664-667) takes the in-memory Schematic AND the source circuit `c`:
  - device attributes (model, value, W/L/m, extra keys) come from the SOURCE device `self.devs.get(inst.dev)` (326,
    336, `_common_attrs` 350-363), not from the draw.io file's stored/visible data;
  - stock symbols are placed by solving the 8 rotation/flip transforms so that stock pin offsets coincide with our
    role-labelled pin coordinates (`solve_transform` 128-147);
  - a 3-terminal MOS gets a bulk LABEL whose net is the SOURCE `dev.pins['b']` (`_bulk_label` 408-416), not the
    drawing's implied bulk;
  - rail/port/label names come from `inst.net` (the source net name stored on the in-memory Inst) (499-530);
  - wires are copied with junction dots cut into segments (`_wires` 558-570); `lab=` on wires is ignored by xschem.
* `renetlist` (937-967) runs xschem headless (private HOME/TMP) and `parse_xschem_netlist` (836-934) restores names:
  labelled nets by the sidecar map, xschem auto nets by majority vote of the SOURCE incidence table in the sidecar
  (naming only; conflicts reported). Connectivity is xschem's own.
* `netgen_l1` (796-831) compares xschem's LVS netlist with the source deck through tools/netgen_lvs.sh (reported,
  never in the verdict). `conformance` (991-1021) checks stock symbol pin geometry/format.
* What the xschem path validates independently: the geometric connectivity rules (T, pin-on-wire, crossings) and the
  pin geometry of the drawing under a native netlister; instance naming; positional port order/direction. What it
  does NOT validate: the draw.io deliverable's attribute layer, visible text, implied-bulk convention, or the symbol
  glyphs as drawn in draw.io (it re-injects truth from the source for all of these).
* Writing xschem from a re-read draw.io file would need an adapter: read_drawio sets `net=""` for a text-less ground
  glyph, which the writer would emit as `lab=""` (xschem.py:503).

### 9.2 Evidence actually produced
* `scripts/run_native_smoke.py` / `results/round3_native`: ONE flat deck with 5 devices (V1, R1-R3, M1 level-1 nch,
  4 nets). draw.io verified+visible; xschem netlist verified with exact_attr; reverify of the .sch passes; netgen
  MATCH (but on `write_lvs_spice(c)` vs `write_lvs_spice(extracted)` - both emitted by our oracle writer, generic setup
  `permute default / property default`); ngspice 639 values agree, max_ratio 0, comparing `write_spice(c)` (our
  re-emission of the source, line 46/59) against xschem's raw netlist; the resistor mutation (2k->2.1k) is tested
  against our own export, not through the xschem path.
* `results/round3b_native`: a three-level hierarchy, 5 cells, 12 flattened devices; xschem descends into saved child
  .sch; netgen MATCH only against the resolved numeric reference (raw symbolic hierarchy -> PIN_MISMATCH, documented);
  ngspice 1,151 values vs the ORIGINAL symbolic deck, max error 0; edited R1 and deleted port are detected.
* No native (xschem/netgen/ngspice) check was run on any of the 12 ALIGN outputs. ALIGN decks use FinFET-style models
  (nfin) for which the level-1 surrogates in `simcheck._surrogates` (121-141) are not faithful.
* `simcheck.conformance` (222-269, parser vs ngspice `listing e` + R/C/L values) exists but is only used in a unit test
  on a small deck; it has not been run on the ALIGN inputs. The ALIGN "semantic SPICE preflight"
  (run_align_deepseek.py:166-223) is parse -> write_spice -> parse self round trip, i.e. not external evidence.
* Virtuoso (eda/virtuoso*.py): offline prototype, explicitly unvalidated (no license/PDK).
* LTspice (eda/ltspice.py): reader for foreign .asc via the round-2 Weave geometry; `write_asc` not implemented.
* `wpi/xschem_read.py`: reference reader for DESIGNER xschem drawings with two-way validation against xschem's own
  netlist (topology, class, W/L/nf/m) and pin-coordinate match, plus `wired_pin_share >= 0.5` (`accept_reference`,
  730-800). Used by `datasets.nsx_reference` (datasets.py:825-833) and designer metrics, but not by any round-3/3b ALIGN
  result (grep: only scripts/analyze_v3.py, make_tasks.py).

### 9.3 Mutation / false-accept measurement
`scripts/mutation_verify.py` (frozen operators in refine-logs/round3/I5_E3_operators.md) can measure false accepts of
the r3 verifier vs netgen with Clopper-Pearson bounds, but its netgen side compares OUR extraction of the mutant
(`_extracted`, line 48-51). No recorded r3 run on production outputs exists under results/ (only the round-2
`results/logs/E3_anon.log`). Negative evidence for r3 is unit-level (e.g. test_VERC_binding.py: swapped port texts,
implied bulk ambiguity, hidden name mismatch, textless supply, undecided never verified, fast path vs VF2 agreement
under random relabelings; test_EDA_reverify.py; test_I7_output_fidelity.py).

---------------------------------------------------------------------------------------------------------------------

## 10. Independence from the generator

| Shared component | Generator use | Verifier use | Common-mode risk |
|---|---|---|---|
| `netlist.parse_top` / ledger | builds the IR that is placed/drawn | builds the reference and `input_complete` | parser mis-reading of the deck is invisible (preflight is a self round trip; ngspice conformance not run on ALIGN) |
| `symbols.LIB` + `stencil_style` | glyph prims and pin constraints written into the file | pins read back from the same constraints | glyph-vs-role inconsistency invisible (checked by eye: nmos/pmos defs consistent, symbols.py:65-83) |
| `drawio` writer/reader | to_drawio | read_drawio (both verifier routes) | rendering assumptions (straight edges between points, attachment fractions, no rotation) |
| `railspec` | `rail_text` | `resolve` (documented inverse) | project-specific rail/alias convention agreed by construction |
| `binding.implied_bulk` / `three_terminal_ok` | decides 3-terminal symbols | resolves drawn bulks | convention, explicit, fail-closed on ambiguity |
| `display.render_text/parse_text` | device labels | S==D | render bug that drops a shown key passes S==D; caught only by V (not in `verified`) |
| `semantics` canonicalization | param formatting | A-part comparison | canonicalization bug symmetric on both sides |
| `recognize.classify_port` | port drawing | required ports when none declared | ALIGN declares ports via .subckt, so low risk there |
| `extract._on_segment/TOL` | - | both `extract_drawn` and `binding._build` | two union-finds, same predicates |

Verifier-only code: the extraction union-finds, binding/VF2 engines, hidden cross-checks, card/directive comparison,
visibility geometry. Genuinely external tools (xschem netlister, netgen comparator, ngspice) have only been exercised on
two toy designs, with xschem files built from source attributes.

---------------------------------------------------------------------------------------------------------------------

## 11. Bugs, gaps and design smells (ranked)

1. **Native evidence is toy-scale and partly tautological.** 5-device flat + 12-device hierarchy; xschem files get
   parameters, bulk nets and net labels from the source IR (xschem.py:326, 350-363, 408-416, 499-530); netgen compares
   two decks emitted by our own `write_lvs_spice`; ngspice compares our re-emitted `write_spice(c)` (flat smoke) with
   level-1 models. PROJECT_STATUS.md:143-145 ("passes the full preservation check ... Netgen MATCH ... 639 values")
   does not state the scale.
2. **No recorded r3 fault-injection study on real outputs** although the harness exists (mutation_verify.py). The
   false-accept rate of the certificate on ALIGN-scale drawings is therefore unmeasured.
3. **Parser common mode.** Reference = our parser's IR; ALIGN preflight is parse/write/parse; `simcheck.conformance`
   (ngspice listing) never run on the 12/39 ALIGN decks.
4. **Raw files are certified without the junction audit**; the 4-way-meeting-without-dot case connects in extraction
   but reads as a bare crossing to a human (junctions.py:18-49 is display-only). Not observed in the 98-file audit.
5. **Two verification read paths differ.** Text path (in-search, `_view_from_text`) checks n2s marker vs shape
   (RoleShapeMismatch) and alias typing from raw cells; Schematic path (release gate / audit, `_view_from_schematic`)
   types by `inst.role` only. Minor, but the "same contract" claim is not literally true.
6. **Bug (warning only):** `_view_from_schematic` treats `meta['free_text']` entries as tuples (binding.py:520-523),
   but read_drawio stores dicts (drawio.py:1119); the UntypedText issue then carries the stringified dict as `cell`.
7. **Hidden names can satisfy a reference.** Unlabelled drawn nets are named from hidden wire `n2s_net`
   (extract.py:550-559); B/E/G `V(n)` references are resolved by net NAME in `graph._build_side` (458-465). An internal
   net referenced by a behavioural source may thus be matched through hidden data. Narrow (ALIGN examples do not use
   B-sources), but it contradicts "hidden data never anchors" for that case.
8. **interface_complete accepts a plain net label as a port** (binding.py:1269, 1283-1303); only the xschem path
   requires native port symbols (reverify.py:942-955). Floating named port/rail glyphs are not linted.
9. **`equivalent()` caller-dependent semantics** via `sys._getframe` (graph.py:259-270, 1186): a correctness footgun for
   any future caller in pipeline/agent/evals.
10. **Rotation unsupported** in reader geometry (drawio.py:1151-1167, schematic.py:51-52); relevant only for
    hand-edited files (reverify/ECO claims).
11. reverify keeps a weaker duplicate ImpliedBulkUnresolved lint ("any ground/supply drawn", reverify.py:617-623) and
    quadratic loops (351-396, 612); harmless for the verdict (final verdict = pipeline.evaluate) but a smell.
12. MOS d/s always symmetric; asymmetric device models are not represented (pin records ARE handled).
13. "verified" does not imply readable parameters: layout keys only as `(+k)`, and V is outside `verified`
    (52/122 visible in the release gate; 118/120 after the r3b text refinement).
14. Verifier and generator share TOL=1.5 px snapping; xschem connects only exact coincidence. Never exercised on real
    outputs, so near-miss divergence is untested (grid-routed outputs make it unlikely).

---------------------------------------------------------------------------------------------------------------------

## 12. Is "electrical correctness" trustworthy enough for a DAC paper?

Yes for a carefully worded claim; no for the stronger wording currently used in places.

Defensible: "Every reported drawing is re-read from its saved draw.io bytes and passes a name-bound schematic-LVS check
against the parsed source netlist: exact device bijection by instance name, connectivity isomorphism with ports,
rails and visible labels anchored by name, model/parameter/reference/card preservation, visible text consistent with
the stored data, and lint-clean geometry; undecided counts as failure." The engine is exact (VF2 with timeout ->
undecided), fail-closed on exceptions, has many soundness error codes, handles case, aliases, d/s pin records, K/F/H
references and cards, and has been run on 120-122 saved files.

Must be qualified:
* "independently read back" (README.md:164) means a separate reader in the same codebase, sharing symbol, rail and
  display conventions with the writer; not an independent tool.
* The certificate is relative to OUR parse of the deck and OUR reading rules of draw.io; native-tool agreement
  (xschem/netgen/ngspice) was shown only on two toy designs with source-injected attributes and level-1 models.
* The verifier is also the search's acceptance oracle, so any blind spot is optimized against; an external post hoc
  check on the actual outputs is the scientifically relevant evidence, and it is missing.
* verified != visible != understood.

### Cheap additional independent checks (in order of value / cost)
1. **xschem + netgen on every saved ALIGN output** (hours of compute, ~100 lines of glue): read the SAVED draw.io,
   extract `ext` (r3), call `write_bundle(sch_read, ext)` (attributes from the drawing, not the source; map text-less
   gnd to '0'; use 4-terminal symbols or drawn implied bulks), run xschem's own LVS netlister, and compare xschem's
   netlist directly with the ORIGINAL ALIGN deck in netgen with a property-aware setup (W/L/nf/nfin/m). This makes
   connectivity, pins and parameters checked by two external tools from the deliverable. Report MATCH counts.
2. **Run the existing r3 mutation harness on the 120 saved files** (operators already frozen): wire endpoint shifts,
   label swaps/renames, dot insertion/removal at crossings, pin-touching wire moves, parameter edits in hidden vs
   visible text, bulk-rail changes, port-glyph deletion. Report false accepts with Clopper-Pearson bounds vs netgen.
3. **Parser conformance**: run `simcheck.conformance` (ngspice `listing e` instance set, node order, R/C/L values) on
   all 39 ALIGN decks to remove the parser common mode for topology.
4. **Rendering check**: export each saved file to SVG/PNG with draw.io itself and re-extract wire endpoints, or at least
   assert attachment points == free points and no rotation/edgeStyle other than `none` in saved files.
5. Add the junction audit (no unmarked degree>=3 branch) to the raw certificate, or define the display copy as the
   deliverable everywhere.

---------------------------------------------------------------------------------------------------------------------

## 13. Relevance to (a) LLM-free ~= LLM-intent

* Correctness parity is by construction: both arms use the same hard gate; every selected file is verified
  (r3b formal_v4: 24/24 + 24/24 raw and display verified and fully visible). The certificate is a binary feasibility
  filter with no gradient; it cannot register an intent benefit.
* Failure to verify is repaired by the fallback ladder (more labels at rung 4/5, drawing.py:84-94), which converts
  routing difficulty into Lw; selection is on J = X + Lw, then hard overlaps, bends, wire length, area
  (drawing.py:129-132). These are generic graph-drawing quantities; three of twelve ALIGN cases have J = 0 in every
  arm and r3b has 19 ties / 4 wins / 1 loss over 24 pairs (REVIEWED_RESULTS.md).
* LLM plan fields that carry intent (function, block function, port roles) are "diagnostic only"
  (search.py:188-193); geometric de-duplication removes all LLM-source candidates for 5T and telescopic OTA
  (round3_production_display/README.md). The convention score that might reward intent is computed with the
  generator's own `recognize` (pipeline.py:196-202, binding.orbit_conventions) and is not in the objective.
* So, from the verification/evaluation side, there is no channel through which better "intent" can show up unless
  it changes crossings or label counts.

## 14. Relevance to (b) do current metrics capture designer-quality schematics?

* The certificate measures fidelity, not quality. V (G1-G6) measures text legibility/ownership with pre-registered
  but arbitrary thresholds (font >= 6 px, contrast >= 3:1, ownership <= 40 px, 4 px margin).
* J/X/Lw/bends/WL/area ignore analog conventions (signal flow, PMOS-above-NMOS, mirror symmetry, stack alignment,
  input-left/output-right); `conventions()` covers some of these but is circular (generator's recognizer) and is
  only reported.
* Reference-based infrastructure exists and is validated: `wpi/xschem_read.accept_reference` (two-way validation
  against xschem's own netlist and pin-coordinate match), `designer_metrics` (Kendall tau-b order agreement,
  grouping ARI, mirrored-pair F1 from pin geometry, terminal order agreement, label F1), ALIGN `.const.json` pair gold.
  None is used in the round-3/3b ALIGN tables. Human-drawn xschem schematics of open-PDK designs (NSX set) plus these
  metrics are the most direct path to designer-quality evaluation; ALIGN const.json symmetry pairs give a cheap
  mirrored-pair F1 on the existing outputs.
* Visual-semantic gaps a designer would care about but no metric checks: d/s orientation (arrow/source placement),
  wires through symbol bodies only counted in `hard`, port drawn as label, floating rail glyphs, unmarked 4-way
  meetings in raw files.
