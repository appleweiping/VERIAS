# Logic source hierarchy continuation — 2026-11-04

Approve one bounded `cdb_lfa_non_overlapping_clock_generator` hierarchy pilot after the source-context correction below. Reuse the SC pilot's actual-saved-page composition and native descent, the existing logic-loop placement, and one candidate per page. Keep the 28-MOS flat run and the 55-record denominator as historical baseline evidence. This same-family Astra design assessment is provisional; it is not a new cross-family acceptance or a numerical-model result.

## Actual source and layout evidence

Read `data/align_pairs/cdb_lfa_non_overlapping_clock_generator/Netlist` and viewed its `Schematic.PNG`. The file is a **Spectre whole deck with no declared root interface**, not a zero-port `.subckt`. It defines four genuine CMOS cells and instantiates ten of them:

| Definition | Instances | MOS per instance | Ordered formal interface |
|---|---|---:|---|
| NOR | I36, I1 | 4 | GND VDD VIN1 VIN2 VOUT |
| INV1x | I37, I43 | 2 | GND VDD VIN VOUT |
| INV_L2x | I39, I40, I41, I38 | 2 | GND VDD VIN VOUT |
| NAND | I44, I45 | 4 | GND VDD VIN1 VIN2 VOUT |

Total: ten top calls, 28 CMOS leaves / 112 physical roles. The source supplies every device dimension, `m=1` and `nf=1`; the two inverter definitions differ in L (60n versus 120n), so they cannot be replaced by one generic inverter definition. Bare `nmos`/`pmos` masters retain the current documented primitive-kind interpretation; there are no original numerical model cards or bench.

The official image has exactly these ten gate symbols. The upper block is the NOR pair with two two-inverter delay chains returning right-to-left between it; the NAND latch is below; I37 and I43 feed a left-side clock spine. The source-only existing `logic_template.layout_loops` reproduces that organization. No new layout algorithm or reference coordinates are required. The screenshot has no legible names/values and does not visually identify VIN1 versus VIN2 or individual supply stubs. Our view must preserve those identities and make them readable instead of copying that ambiguity.

Read-only receipt: `/workspace/n2s-cloud/continuation/clockgen-hierarchy-design/source-preflight.json`. No routing or generation was performed in this design task. It records that all four definitions are recognized by `cell_symbols.cell_function`. As with SC before its bridge, current named-role detection returns `None`, but a diagnostic positional-role copy makes the existing detector and loop layout succeed for all ten calls.

The SC pilot's actual top/child PNGs in `/workspace/n2s-cloud/continuation/sc-source-hierarchy-pilot-01/body-disclosed/pages/` were also inspected. They now show coherent SC halves, central OTA, traceable feedback and a readable ten-transistor child with body disclosure. Its saved/native proof is reusable machinery; it is not evidence that the clock pilot has already passed.

## Source-context prerequisite: preserve Spectre GND

The current normalized source text still literally contains `GND`. The existing strict loader reads it as SPICE with default ground aliases and changes it to node `0`, including child formal names. The preflight demonstrates:

- Current `load_prepared` versus current `parse_design(normalized)` passes 28 devices / 112 roles and attributes; this merely shows the two share the same interpretation.
- Original Spectre parsed without ground aliases versus normalized text parsed without ground aliases passes all 28 / 112 and full attributes.
- Original Spectre without aliases versus the current strict interpretation fails **26 named roles, all GND-to-0 differences**. Attributes agree.

Thus the new pilot must use the source-owner's public parse-context API recording `ground_aliases=False` for this Spectre source. Apply that context in preparation, `load_prepared`, `parse_design`, actual saved extraction where relevant, and actual-native reading. No source-byte edit, new guessed binding, or case-ID-specific substitution is needed. Preserve the old files and mark the affected old claim; never silently upgrade earlier artifacts to the corrected source context. Root has assigned this bounded correction to the source owner.

The strict native hierarchy reader currently calls `parse_netlist` with default ground aliases; that must not reintroduce the error after source loading is fixed. Native identifiers may need a reversible emitted spelling when a target tool treats a literal source name as reserved. Verify GND and 0 remain distinct with one tiny actual-tool fixture. If a target needs escaping, use an actual-artifact name bijection, recorded in the saved map, not source-incidence reconstruction. This is source/native identity work, not a new clock numerical benchmark.

## Minimal implementation

1. Extend the opt-in supplemental runner to accept a selected admitted source and choose an existing template by source topology: SC or gate-only logic. It can be a small shared helper plus a clock entry point; do not duplicate the full SC pipeline or change the default flat runner. Consume the public preparation context. Require strict source versus `design.flatten()` equality before generating anything.
2. Reuse the existing `formal_role_map` and `formal_cell_glyph` contract. The glyph branch in `realize.choose_symbol` already supports formal physical roles. Three remaining consumers assume `p<i>`: `logic_template.detect`, `logic_template.glyph_gates`, and `cell_symbols.gate_pins`. Replace that assumption with the same complete ordered-role mapping. Legacy positional schemas must retain identical results; missing/mixed/reordered/duplicate schemas fail. Preserve VIN1/VIN2 identities even though logic functions are commutative. Mirrors move the actual glyph and all of its pins; they do not swap source roles invisibly.
3. Root uses `logic_template.placement(ctx, loops=True)` with the existing R7 representation and routing. This gives gate-facing directions and the delay-chain structure from connectivity and source input ordering. Do not feed images, annotations or DF into generation. Use the established `rules+r5+r7` context; verify glyph-I/O classification works after the formal-role bridge.
4. Retain **11 actual instance pages**: root plus the ten child instances. Each child shows its real two- or four-transistor CMOS circuit. Do not collapse four definitions into four shared native pages in this pilot: the current proof, page keys, local names and name restoration are instance-scoped. Geometry caching is optional only if the existing exact-environment check is reused; do not add new deduplication semantics.
5. Render one fixed top placement and one existing R7 candidate per child, recording the actual per-page budget, wall time, fallback, final artifact hashes and selection provenance. Use the SC pilot's page deadline and a bounded outer process cap; stop on an exhausted page instead of starting a new search campaign. All-label inventories or unreadable child pages do not satisfy the layout objective. Keep failed artifacts.
6. Use `HierarchyBundle`, `verify_hierarchy_drawio(..., fidelity_checker=compare_pin_fidelity)`, `write_hierarchy_bundle(..., saved_document=..., fidelity_checker=...)`, and `verify_native_hierarchy`. The strict writer must continue reading actual saved bytes and using extracted circuits. Native leaf restoration uses actual saved bijective name maps only. Do not reintroduce source Circuit export, source bodies in code blocks, source interface backfill, or incidence votes.

## Whole-deck boundary contract — reuse A027, do not relax zero-port cells

Current `HierarchicalDesign.view()` unconditionally calls `_declared_interface`, so this undeclared root becomes `declared []`. Strict hierarchy checks then demand an empty actual header, even if the renderer has drawn inferred CLK/A/B/C/D terminals. Correct the provenance at its source: record that the root came from the whole-deck body, and preserve an **inferred/undeclared** interface for that root only. Every real `.subckt`, including one with explicitly zero formal ports, remains declared and strict. Do not infer this distinction merely from `ports == []`.

For the root, reports must expose two separate axes:

- `source_interface: not_declared` — no source formal-port-order pass is claimed.
- `inferred_native_boundary: passed|failed` — extract the actual typed terminals from the actual saved root page in this verification call and compare their complete ordered list to the actual native top header. All names must be existing source nets; missing/extra/reordered native terminals fail. Plain labels never become terminals. Rails are not automatically promoted to header pins. Keep deterministic observed-terminal ordering consistent with A027.

Source `n2s_ports=[]` remains a declaration-provenance fact, not a replacement for the observed boundary. When verifying a native-only edit, require the saved drawing path in the same call for this undeclared-root comparison; otherwise `not_checked`, not a pass. Source-defined children retain exact four/five-port ordered headers and complete physical glyph terminals.

The official annotation mentions an old seven-port wrapper. That was a historical generation recipe, not a declaration in this source. It must not authorize adding a new source interface. The new top can show legitimate inferred signal terminals and named supplies, with its actual boundary reported separately. DF's port-side term is layout-only and cannot upgrade those terminals to source formals.

## Acceptance and bounded regressions

Require all 11 actual saved pages, correct ten navigation links, exact child models/master identity, actual child terminal counts/order, and actual page composition equal to the corrected 28-device / 112-role reference with complete attributes. Require the actual native cell set and flattened leaves to match too. Keep `GND` distinct from `0`; retain `INV1x` versus `INV_L2x` dimensions; all top instance identities and local repeated `M0`/`M1` names remain instance-qualified.

Reuse the established SC positive and its mutations without regenerating SC. Add a small clock-specific set of actual-file negatives:

- Delete an instance page or point a parent link at the wrong child; substitute an INV1x page for INV_L2x.
- Swap a physical VIN1/VIN2 assignment or reorder a child native symbol header; Boolean equivalence cannot mask it.
- Change L, nf, model/kind or a D/G/S/B connection on one child; detect it only in that instance path.
- Delete a root native terminal while retaining the saved drawn terminal, add an unknown native terminal, or replace a drawn typed terminal with an ordinary label. Re-evaluate the boundary from that saved drawing and reject mismatches; do not require an invented historical seven-port source interface.
- Add a native signal terminal on an existing source net without its saved typed counterpart; this must fail despite source net membership.
- Keep an explicit `.subckt z` zero-port fixture strict, alongside an undeclared whole-deck fixture with actual inferred terminals.
- Keep an actual GND-versus-0 fixture distinct through saved/native extraction and name restoration.

The existing SC mutation helper hard-codes `xi0` and `m0` targets. Refactor only the common mutation mechanics or add a small separate clock audit using actual instance/role identities; do not accidentally run the SC edits against clock files or count missing mutation targets as rejection proof.

## Layout review and deliverables

After selection, compute the existing DF terms against the ten-gate official annotation and report common-object coverage. Preserve the flat baseline DF (about 0.121) with its different abstraction scope. Do not claim that a top-view DF increase came solely from optimizer improvement.

Inspect actual pixels for: NOR pair and two feedback chains visually coherent; NAND latch grouped below; clock/complement feeder spine readable on the left; outputs traceable on the right; gate names and all physical supply pins visible; no clipping, severe text overlap or all-net-label substitution. Existing glyph geometry may leave the feeder inverters horizontal instead of the official down-pointing orientation. That is an acceptable documented residual if the paths remain easy to follow; do not add a rotation subsystem for pixel imitation.

Deliver an official/top-view comparison, linked child pages with the real CMOS devices and body disclosure, full actual-native evidence and mutations, and the retained flat view. Source aliases and source/not-declared boundary status belong in the evidence notes. Numerical simulation remains unavailable without an explicit authoritative model/bench; this pilot establishes source and native structural fidelity and layout readability.

Do not launch a broader hierarchy campaign. The clock case is a direct reuse with two already-identified semantic boundaries. Comparator mixed-core/logic views can later use `glyph_gates` after its common role bridge, but still require their own admitted source context, actual child proof and pixel review. This task changes no source files, Git state or framework code.
