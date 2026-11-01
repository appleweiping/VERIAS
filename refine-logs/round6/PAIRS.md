# Round 6: easier ALIGN pairs (simple and medium) added to the 39

User request (2026-11-01, verbatim in HANDOFF.md section 1): besides the 39 pairs, add simple drawings and medium
netlists with their correct official drawings, run the framework on them, put them in the deck (simple first; the 39
stay), fix the framework until every drawing matches its official drawing, then verify with ngspice.

## How the pairs were found and checked

Sources searched: ALIGN-public at 8d3cc2e (CircuitsDatabase, examples, docs, dev/Experimental, align/config, tests,
history of align/config/basic_template.sp), 2019-01-ALIGN (Design Database, Circuit_Annotation, pptx media),
ALIGN-pdk-asap7, ALIGN-pdk-sky130, Website, hierarchical-symmetry, PnR-testcases (read-only clones; nothing executed).
Every proposal was traced wire by wire by one agent (zoomed pixel crops) and re-traced adversarially by a second agent
(workflow `r6-discover-easy-pairs`, run wf_513a3d27-b44); only pairs whose drawing shows exactly the netlist's devices
and connections were added. `scripts/r6_build_pairs.py` copies every file byte for byte from the git history (blob ids
checked, recorded in `data/align_pairs/manifest.json`), crops a table cell where the drawing is one cell of a figure,
and writes the recipes; `scripts/align_pairs_inputs.py` builds the generation inputs (the 39 earlier inputs are
byte-identical).

## Simple: the ALIGN primitives table (13 pairs)

Figure `docs/sphinx_docs/source/images/primitives.png` (added in d68c801b, 2021-11-16; referenced by
docs/sphinx_docs/source/notes/adding_pdk.rst). Each official drawing is one cell of the table (crop box in the
manifest). The figure uses the pre-2021 template names (`_S` = shared source); where today's template has an extra bulk
pin the figure does not draw, the 2020 template (b143b125, the names printed in the figure) is used.

| id | figure row | netlist (template) | correspondence |
|---|---|---|---|
| prim_switch | Switch | NMOS_S (8d3cc2e) | exact |
| prim_dcl | Diode-connected load (DCL) | DCL_NMOS_S (8d3cc2e) | exact |
| prim_dp | Differential pair (DP) | DP_NMOS (8d3cc2e) | exact |
| prim_ccp_s | Cross-coupled pair (CCP_S) | CCP_NMOS (8d3cc2e; 2020 name CCP_NMOS_S) | exact |
| prim_ccp | Cross-coupled pair1 (CCP) | CCP_NMOS (b143b125, separate sources) | exact |
| prim_cm | Current mirror (CM) | SCM_NMOS (8d3cc2e) | exact |
| prim_cmfb | Current mirror1 (CMFB) | module CMFB_NMOS of examples/cascode_current_mirror_ota/*.v, expanded with DCL_NMOS_S / NMOS_S | exact |
| prim_cmc | Differential load (CMC) | CMC_S_NMOS (8d3cc2e; 2020 name CMC_NMOS) | exact |
| prim_cmc_s | Current mirror load (CMC_S) | CMC_NMOS (8d3cc2e; 2020 name CMC_NMOS_S) | exact |
| prim_ls | Level shifter (LS) | LS_NMOS (b143b125) | exact |
| prim_dummy | Dummy | DUMMY1_NMOS_S (8d3cc2e) | near: the gate lead crosses the drain-source loop without a dot (the figure has no dots at all); read as connected it is exact |
| prim_dummy1 | Dummy1 | DUMMY_NMOS_S (8d3cc2e) | exact |
| prim_decap | Decoupling cap (decap) | DCAP_NMOS (8d3cc2e) | exact |

Not added: the cascode pair (CP) row - no ALIGN revision has a template with two series MOS and separate gates.

## Medium (3 pairs)

| id | official drawing | netlist | correspondence |
|---|---|---|---|
| cdb_lfa_comparator_clocked_alt | CircuitsDatabase/.../Comparator_clocked/image.PNG (README illustration, a clean redraw) | the input of cdb_lfa_comparator_clocked (12 MOS + 2 NOR) | exact |
| a2019_telescopic_ota_visio | 2019-01-ALIGN .../ota_2018_12_06/Circuit Description/Switched_capacitor_filter_ota.pdf (crop box rendered) | subckt cascode_current_mirror_ota of the 2018 SC-filter testcase netlist (10 MOS + I3) | exact (the same Visio drawing as cdb_lfa_fully_differential_telescopic_ota, whose ALIGN-public netlist differs from it) |
| a2019_telescopic_ota_virtuoso | 2019-01-ALIGN .../switched_capacitor_filter_2018_10_09/Telescopic OTA/schematic_ota.PNG | the same subckt | exact (the M2 bulk-to-ground tie is drawn only as a flight line) |

## Examined and not added

- Comparator_not_clocked/image.PNG: M20 missing, M9 not diode-connected, net13 broken (the drawing has errors).
- 2019-01-ALIGN Design Examples A3 / A4 / PM1 schematics: byte-identical to the official drawings of three existing pairs.
- ALIGN-pdk-asap7 / sky130 example schematics: byte-identical to existing official drawings.
- 2019 equalizer slides: CTLE (tail mirror drawn as ideal sinks), adder (load cap not drawn), SDC and VGA (drawings
  differ from the netlists); 2019 SC-filter Virtuoso testbench (a source terminal joined only by a flight line; 29
  instances) and the 16-switch Visio SC filter (clock generator, CMFB and sources not drawn): near, not exact.
- Website, hierarchical-symmetry, PnR-testcases: no transistor-level drawings.

## Found by the completeness critic, not added in this iteration

- **ALIGN Website repository (`ALIGN-analoglayout/Website` c36e48d, `doc.pdf`), no license file**: Virtuoso screenshots
  of the OTA_class cells on slide 15 whose netlists are in ALIGN-public `CircuitsDatabase/Unsized_Netlists/Low
  frequency analog/OTA_topologies/generator/OTA/` (auCdl): `fully_differential_pmos` (5 MOS, exact), `single_ended`
  (5 MOS, exact), `single_ended_cascode_pmos` (11 MOS, exact); six more cells near (unwired bulk loops, swapped output
  labels) or mismatched. Slides 17 and 23 also draw the current mirror and the differential pair (second drawings of
  prim_cm / prim_dp). Re-traced by a second agent (workflow r6-verify-critic-pairs): all five exact (the slide
  pairs differ only in pin names / size marks; extraction `pdfimages -f 15 -l 15 -png doc.pdf`, images i-007, i-016,
  i-028; doc.pdf blob 2d4579fb). Not copied into the repository
  because the Website repository carries no license (ALIGN-public and 2019-01-ALIGN are BSD-3-Clause); to be added on
  the user's decision. Note for building them: auCdl writes `*.GLOBAL gnd!` followed by an uncommented `+ vdd!`
  continuation, which a SPICE reader joins to the preceding `.PARAM`; the recipe must comment that continuation out.
- **ALIGN-public history, commit 4963d05 (BSD-3-Clause; deleted in the next commit)**: `Single_ended_OTA_testbench.pdf`
  draws eight testbenches of the telescopic OTA; five correspond exactly to their netlists (ac_1..ac_4, tran_1; 6-8
  elements each: sources, load, the OTA drawn as an amplifier symbol), dc_1 / dc_2 are near (load capacitor not
  drawn), noise_1 differs. Not added yet: they need the OTA cell kept as an amplifier glyph and source conventions -
  next iteration.
- ALIGN-public history `examples/ldo_error_amp` (25 MOS; two dummy devices not drawn): complex, not easier.
