# SC source hierarchy pilot — bounded design, 2026-11-04

Decision: do one separately named **explicit-source-hierarchy pilot** for `ex_switched_capacitor_filter`. Preserve the ongoing 55-record flat review and its saved artifacts. This is a useful continuation of implemented Claude hierarchy and SC layout machinery, not a new general renderer or a replacement correctness denominator. The current flat drawing is electrically accepted but its layout obligation remains open. Same-family Astra design review is provisional.

## Evidence and exact scope

The actual corrected flat artifact is `/workspace/n2s-cloud/continuation/sc32-boundary-repair-01/schematic-boundary-preserved.drawio`, SHA256 `8f9aab9568e066d69f57b8329db499a9f36cb5285fafd29ef0061d3fda0c3c43`. I inspected its PNG and the official `data/raw/align_reference_schematics/images/switched_capacitor_filter.png`. The flat drawing is a very wide interleaved transistor/switch network. `round7/continuation/align55-review-01/ACTUAL_DF_LAYOUT_ONLY.json` records DF `0.33021201784954607`, with the source/annotation scope warning. This is not a finished readable comparison.

The source explicitly declares `switched_capacitor_filter`, containing 12 MOS, 10 capacitors and `xi0 telescopic_ota`: **23 top-level instances**. `telescopic_ota` explicitly contains 10 MOS. The existing official annotation also covers these same 23 top-level instances. No inferred grouping is necessary.

Read-only preflight receipt: `/workspace/n2s-cloud/continuation/sc-hierarchy-design/source-preflight.json`. It uses the exact current strict normalized source, `/workspace/n2s-cloud/round7/strict-input-preparation-55-final/ex_switched_capacitor_filter.sp`, and its recorded primitive registry. `compare_pin_fidelity(load_prepared(metadata), parse_design(...).flatten())` passes for **32 named devices / 108 roles and complete canonical electrical attributes**. This verifies that retaining the explicit hierarchy need not change the admitted source.

Root formal interface, in source order:

`voutn voutp vinp vinn id agnd vss vdd`

`xi0` ordered child bindings:

| Child formal | Actual top net |
|---|---|
| d1 | id |
| vdd | vdd |
| vinn | net64 |
| vinp | net66 |
| vss | vss |
| vbiasn | vbiasn |
| vbiasp1 | vbiasp1 |
| vbiasp2 | vbiasp2 |
| voutn | voutn |
| voutp | voutp |

The official triangle shows only its four signal pins. It omits the other six pins, all ten internal transistors, MOS bulks and capacitor values. Its ground glyphs visually conflate `agnd` and `vss`; the source does not. Our top view must show all ten real XI0 terminals, keep the two grounds distinct, retain the MOS gate/bulk semantics, and show values/attributes through the existing faithful representation. It should resemble the official organization without copying those omissions. The five internal phase/bias nets (`phi1`, `phi2`, `vbiasn`, `vbiasp1`, `vbiasp2`) remain internally undriven source nets; do not promote them to formal ports or invent a bench.

## Existing components and the small missing connection

- `src/n2s/design_hierarchy.py`: `parse_design`, `view`, `flatten`, `verify_view` retain definitions, ordered ports, instance paths and effective parameter scope. Use the current strict normalized text/registry, not historical generation recipes or an added `*n2s:keep` pragma.
- `src/n2s/hierarchy_render.py`: `HierarchyPage`, `HierarchyBundle`, `verify_hierarchy_drawio`, `_compose_saved_pages` already compose leaves extracted from saved pages and require child pages/links. `results/round3b_hierarchy/vco_guard_final/verification.json` records an existing 27-page positive. This is prior machinery, not a new proof of the SC pilot.
- `src/n2s/eda/hierarchy_xschem.py`: `_HierarchyWriter`, `write_hierarchy_bundle`, `verify_native_hierarchy` write actual child `.sch/.sym` files and descend into them with xschem. Child definitions are not substituted as source SPICE bodies.
- `src/n2s/cell_symbols.py::cell_function`, `symbols.py::cell_glyph`, `sc_template.py::{detect,layout,placement}` already recognize and draw this OTA/SC arrangement from connectivity. The preflight recognizes the correct OTA input/output/bias partition. `detect` currently returns `None` for `HierarchyView` because its child roles are formal names, while the R7 detector assumes `p0..p9`. A copy that changes only those role keys positionally makes the **existing** detector and complete layout succeed. This copy is diagnostic only, not a source or deliverable mutation.
- The current `render_hierarchy` sends mixed pages through ordinary flat `generate` and forces subcircuits to generic boxes. Running that unchanged is unlikely to achieve this layout goal. Its special dedicated-channel renderer is only for pages consisting entirely of child instances; it is not the SC solution.

### Minimal implementation contract

1. Add an opt-in hierarchy page-renderer hook, or an equivalent small supplemental runner that assembles the existing `HierarchyPage`/`HierarchyBundle` objects. Default hierarchy rendering and R2 stay unchanged. The page callback receives the materialized local view; it returns the **actual final saved** R7 schematic plus the existing selection/provenance receipt. Do not rerender a winning placement after measuring it.
2. Support both exact legacy positional roles and exact declared formal-name roles at the SC template/OTA glyph boundary. Validate the formal list against the actual child definition; require complete, unique, ordered one-to-one roles. For positional input preserve existing geometry/output. For named input map each generated glyph `p<i>` to the corresponding existing formal role, in definition order, and retain all physical pins. `sc_template.detect` must look up the actual role for each formal name. Do not merely set a nonidentity pin-map hint that serialization can discard. Reject mixed, missing, duplicated or ambiguous mappings.
3. Retain `_page_circuit` semantics: child definitions are represented on required linked pages, and marked drawn so no hidden source `.subckt` body is embedded in the top page. Keep that definition available for recognition/schema only. Do not force `generic=True` for a recognized complete OTA on this opt-in path; unknown complete child cells may retain the existing box fallback.
4. For this pilot, use the existing source-only SC template as the first fixed placement; it already produces the bilateral chains, feedback rows and central amplifier. Use existing R7 realization/routing, faithful switch/MOS symbols, `review_wired` selection, saved-file validation and artifact persistence. Child OTA uses the existing source-only R7 renderer. Keep every top formal terminal, including `id`, `agnd`, `vss`, `vdd`; retain all ten child page terminals.
5. Budget each page separately and truthfully. A small fixed-template/target-4, at-most-64-attempt, 180-second requested budget is sufficient for the initial pilot, with an external bounded process cap and retained timeout evidence because existing budget checks can occur between routed evaluations. Do not run another 24-candidate SC search. If the reused template cannot produce a readable strictly valid top page within this bounded effort, retain the failure and stop; do not expand into new routing research or all-label acceptance.

These are source-representation changes, not layout coordinates from an image. The generator must not load the official image/annotation/DF score. Evaluate DF only after final artifact selection. The generic applicability rule is “source-defined child cell with a complete interface and an implemented recognized drawing convention,” not a circuit ID check. Defer comparator/other-cell rollout until this pilot passes.

## Strengthen the pilot's proof; do not inherit a weaker green flag

The existing hierarchy certificates are useful but insufficient alone for this continuation's strict contract:

- `verify_native_hierarchy` currently checks graph equivalence and cell port order; graph equivalence permits some terminal symmetries. Add the existing named-role/full-attribute fidelity check over composed leaves.
- `write_hierarchy_bundle` currently receives `page.circuit` from the source view, and its additional per-net labels call `_pin_of_net` against that circuit. For the strict pilot, construct exporter page circuits by **re-reading and extracting actual saved page bytes**, as `verify_align_ngspice.verify_saved_drawing` already does. The source is a comparison reference and schema authority only. Do not export from original source device incidence/values, cached candidate objects, or the manifest's expected ports.
- Keep only actual typed boundary terminals and their actual nets. Source order can order the observed complete terminal set, as the current `_drawn_interface` contract does; it cannot supply a missing terminal. `diagram.n2s_ports` is an additional consistency check, not an electrical terminal.
- Native extra labels/name maps may describe actual extracted connectivity, never repair a missing wire or name a detached pin from expected source incidence. Preserve parent/child connection order as physically saved. Require missing/extra actual header ports to fail.
- `X.renetlist`'s flat-directory API explicitly requires exactly one `.sch`, so do not point the flat review wrapper at the multi-cell directory or copy `top.sch` to a temporary directory that loses its children. Reuse `hierarchy_xschem`'s direct `run_xschem(top.sch)` descent, and parse/restore each local name using only maps generated from that actual saved page. Names must resolve uniquely; refuse unresolved or conflicting maps. Never resolve a native leaf to its expected source incidence.

Required acceptance reports:

1. Strict prepared source equals the hierarchy's fully expanded source before rendering (already demonstrated in the preflight).
2. Actual saved top: exactly 23 named devices and all actual role bindings/attributes; actual child: exactly 10 named MOS with all roles and attributes. The source models `nmos_rvt`/`pmos_rvt`, W/L/nfin/nf and scope remain intact. The top child reference is `xi0`, literal master `telescopic_ota`.
3. Actual linked document page set = root + `xi0`, correct actual navigation, no hidden child definition substituting for a page, actual top 8-port and child 10-port boundaries; saved-page composition passes full named-leaf fidelity against the strict 32-device reference.
4. Actual saved native root/child `.sch/.sym` netlisted by xschem; every emitted cell header agrees with its actual typed boundary and source order. The flattened actual native leaves pass the same **32-device / 108-role, full-attribute** check, after transparent actual-artifact-only name restoration. Keep existing graph/name checks too. No source-backed pin or header repair.
5. Visibility and physical pins are assessed separately for both pages. Export the actual final page PNG/SVG and the existing flat view. No new original-PDK or numerical equivalence claim: original model cards and a valid bench are still absent.

Use the current `compare_pin_fidelity` rather than create another permissive equivalence metric. If small hierarchy wrappers are needed to apply it, isolate them to the supplemental hierarchy path and test them. Do not weaken global verification or redesign the flat native API to accept this pilot.

## Necessary positive and negative checks

One real SC positive plus the existing small repeated/parameterized hierarchy fixture are sufficient. Reuse existing hierarchy regression tests and native smoke; do not rerun unrelated completed 55 searches.

Mutations must fail in actual saved files: remove child page or `.sch`; redirect `xi0` to another child page; swap XI0 `vinn`/`vinp` or child header order; remove an actual top `vss` terminal while keeping labels/metadata; drop any of XI0's six non-signal pins; alter an internal child transistor's D/S or `nf`/model; cut an actual child bulk wire; join `agnd` to `vss`; replace a child with pasted source `.subckt` text; mutate a repeated instance's effective value/scope in the existing fixture. Keep earlier malformed saved/native evidence; no regeneration after mutation.

Template role-compatibility tests must show identical legacy positional placement and identity preservation for named roles, and rejection of incomplete/ambiguous roles. Verify no source/reference image reads occur in generation. Child internal names that collide with top names must remain instance-qualified in both composition and actual native output.

## Layout and delivery gate

The primary review page becomes: original official image | faithful **23-instance top view** | source-scope/verification notes. Add a linked ten-transistor OTA detail page and keep the 32-leaf flat view as a separate accessible artifact. The top view's extra six OTA terminals, visible bulks/values and separate ground names are deliberate source-fidelity disclosures, not unexplained mismatches.

Compute the existing DF terms and coverage using the final top page and existing 23-instance annotation. Do not compare a 32-leaf centroid score with a 23-instance top-view score as if only the layout optimizer changed; label the change in abstraction scope. Publish all terms, not just DF. The preexisting flat DF remains unchanged in the baseline report.

Acceptance also requires direct pixel review: central OTA with traceable paired input/output paths, coherent upper/lower SC halves, recognizable feedback and output loads, readable gate/bias/rail labels, no all-signal-label inventory or wide interleaved wire grid, and readable child page. A numerical DF increase alone is insufficient. Record any remaining crossings or deviations and keep layout status open if these checks fail. This design offers a concrete way to address the actual abstraction mismatch; it does not promise pixel-identical official drawings or numerical PDK signoff.

Suggested ownership: one Sol implementation owner for the optional page runner plus formal-role adapter; one independent Sol reviewer for saved/native composition and mutations. Coordinate shared `realize.py`/`hierarchy_xschem.py` edits with the current BJT owners before touching them. No framework source was changed in this design task.
