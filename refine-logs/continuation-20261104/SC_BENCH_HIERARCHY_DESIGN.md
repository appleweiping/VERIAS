# Complete SC testbench hierarchy — bounded design, 2026-11-04

Decision: one additional bounded pilot is reasonable, using a **complete root page with an SC region and a testbench/context region**, plus the original source-defined child pages. Reuse the existing SC placement and split-wire representation. Do not create an invented SC subcircuit, remove bench devices, or present the official core image as evidence that the whole testbench layout matches. Keep the 76-device flat artifact and its exhausted-budget/inventory failure visible. Same-family design assessment is provisional.

## Evidence and scope

Read the complete `data/align_pairs/cdb_lfa_switched_capacitor_filter/2019_06_19_SC_Filter_testbench.sp` and viewed `schematic.PNG`. The official image contains only the 23-instance SC core, and is a relabelled/rescaled version of the examples SC image, as the existing annotation already records. It is not a drawing of the full source testbench.

Read-only receipt: `/workspace/n2s-cloud/continuation/sc-bench-hierarchy-design/source-preflight.json`. Using the current public source parse-context and registry APIs, `design.flatten()` agrees with `load_prepared` on **76 named devices / 254 roles / complete attributes**. No routing or generation was run in this design task.

The actual hierarchy has **14 instance pages**, depth two:

- Root has **38 instances**: 12 switches + 10 capacitors + OTA `xi0` = 23 core instances; 12 voltage sources + current source `i5` + clock `xi3` + CMFB `xi13` = 15 context instances.
- OTA `xi0`: 10 MOS, 11 ordered formals.
- Clock `xi3`: 10 child calls, expanding to 24 MOS. Its ten child pages are seven two-MOS inverter instances, one two-MOS transmission gate, and two four-MOS NAND instances.
- CMFB `xi13`: five MOS and two capacitors.

The source-defined clock and CMFB remain actual child pages. The root **does not define a separate SC-core cell**; `design.view(depth=...)` can expand existing cells but cannot legally manufacture that definition.

The unique source OTA and its signal-connected phase-switch/passive network yield exactly the 23 official core instances. A diagnostic analysis-only subset, with `vinn`/`vinp` identified from actual external independent sources, passes the **existing** SC detector and complete 22-slot-plus-OTA layout. The full 38-instance root correctly fails that detector because it contains source/clock/CMFB context. This is a bounded composition problem, not a need to replace the SC layout algorithm.

## Preserve source facts that the reference does not show

- OTA formals are `D1 vdd vinn vinp vss vbiasn vbiasnd vbiasp1 vbiasp2 voutn voutp`. Both `D1` and `vbiasnd` bind to `id`; they remain two separate physical formal pins. The official triangle shows only four signal pins, so **seven** formals need explicit disclosure here.
- Distinct nets remain distinct: `0`, `vss`, `agnd`, `vdd`, `vdd!`. In particular, keep the real zero-volt source `v8` between `vss` and `0`, and the separate `v9`/`v11` supply sources. Equal voltage values are not net aliases.
- Preserve all source values and waveforms, including v1/v2 phase difference, clock PULSE, i5 current, and `.GLOBAL vdd!`. Do not reduce voltage sources to rail annotations.
- Preserve the source's unused/context connections: `vbias_cm` is driven by v5 but the active CMFB call uses `id`; the alternative CMFB call is commented out. `vg` remains an actual CMFB terminal even though it has no second root connection.
- Clock `xi6_tg` uses internal `d_dd`, not formal `d_vdd`. It is an undriven source net and must remain visibly represented. Its child has nMOS bulk `0` and pMOS bulk tied to `a`. The cell is **not** an inverter/NAND by the implemented recognizer; do not force a Boolean gate glyph or repair `d_dd` by name similarity.
- Original model cards remain unavailable. Source AC/TRAN directives do not make this a validated numerical bench for generic substituted models.

## Minimum useful implementation

### 1. Source-only region analysis

Add an opt-in analysis helper to the supplemental hierarchy runner, not an ALIGN-case coordinate table. Find a unique defined OTA through `cell_function`; traverse the channel/passive graph from its four signal connections through supported phase-gated MOS and passives, with rail and independent-source boundaries. Do not traverse another opaque child or independent source as a core element. Require an unambiguous result accepted by the existing SC detector.

Record both exact device sets and all cross-region net incidences. Require the sets to be disjoint and their union to equal all 38 root instances. The source context must remain unchanged throughout.

For this source the only analysis input boundaries are `vinn`, `vinp`, obtained from independent-source connections into nonrail channel/passive nets. This is **layout analysis**, not a source formal interface. Prefer an optional detector argument for analysis input boundaries, or a clearly isolated placement-only view. Do not write temporary inferred analysis ports into the delivered Circuit, draw.io source metadata, or native header.

The actual cross-region nets are:

`agnd id phi1 phi2 vbiasn vbiasp1 vbiasp2 vdd vinn vinp voutn voutp vss`

Keep a complete computed incidence table. The reference image is not an input to this selection.

### 2. Compose placements, not independent electrical schematics

Use the existing SC placement on the selected core. Obtain one placement for the 15 remaining context devices using the existing source-only R3/R7 placer. Translate that placement into a separate band below or beside the core, using its actual occupied row/column bounds and existing glyph/text spacing. Merge `row`, `col`, `info`, actual flips and core alignment rules into **one Placement covering the original full root Circuit**. Assert exact device coverage and no overlapping slots before realization.

Then call the existing realizer once on the complete 38-instance root. This avoids inventing a cross-page electrical composition contract or reconstructing missing connections after two unrelated diagrams are rendered. The root's existing whole-deck/A027 boundary rules continue unchanged.

Reuse `Placement.split_nets` plus `Placement.split_wired` (implemented in `realize.py` around the split-net section): for each applicable cross-region signal, core pins form one wired piece and context pins another wired piece, visibly joined by the same net name. Single-terminal pieces get their existing physical named stub. Rail glyphs retain their existing exact names and semantic policy. Phase labels can use the current SC clock-label convention.

Do **not** put all thirteen cut-net names in global `label_nets`: that would dissolve the SC core feedback and signal wires into another label inventory. Keep core signal paths physically wired, with a name where the context attaches. Record split rollbacks and unnamed pieces; failure to attach a cross-region name must fail strict extraction. In the actual final file, the existing source pin/attribute verifier must prove the complete 38-instance root and the complete 76-leaf composition.

This needs only a small source-driven Placement composition helper; it does not need a new routing algorithm, electrical partition API, synthetic subcircuit wrapper, or source-independent renderer. Preserve the positional/default paths and R2 behavior.

### 3. Complete real child pages

Make the supplemental page cap an explicit bounded argument (e.g. 16 for this run); keep exact expected page-set equality. Raising 12 to 16 admits the actual 14-page tree without dropping or deduplicating pages.

OTA and CMFB pages use one existing R7 candidate each. The clock page contains a genuine non-Boolean transmission-gate child, so do not call the pure-logic template after pretending every instance is a gate. Try one existing R7 candidate with recognized gate glyphs where valid and a complete named-port box for the transmission gate. Each clock leaf gets its actual two/four-MOS page. If the clock page requires the already-existing dedicated-channel macro renderer as a documented fallback, check its actual readability separately; do not call that a logic-template result.

Audit the unknown-source-defined-child geometry path before running: current `choose_symbol` falls back to positional `subckt_symbol` unless a complete named-role/generic path is selected. Reuse the existing named generic-box geometry with true `subckt` symbol identity and every declared physical role, as `hierarchy_render._electrical_symbols` already does. Do not rely on hidden role maps or change the device to a black box. This applies to root clock/CMFB and the clock's transmission-gate instance. Keep recognized glyph behavior unchanged.

### 4. Fixed bounded effort

One composite root placement, one candidate per ordinary child page, existing per-page deadline and an explicit outer process cap; no new 24-candidate wholebench search. Retain all requested/effective budgets and partial failure evidence. Reuse current strict actual-saved-page and native-hierarchy APIs, source parse context and name maps. Do not weaken the no-pasted-source-body guard or numeric fail-closed behavior.

If the reused clock/CMFB/context placement cannot yield readable valid pages within that effort, stop the pilot and mark those pages unresolved. A legible core viewport can still be delivered with explicitly limited scope and the full retained source artifacts; it cannot certify a readable complete testbench.

## Required proof and mutations

Keep the existing gate hierarchy/SC tests and positives. New tests should target the actual new Placement/region behavior rather than re-run all completed searches:

1. Root partition must contain exactly the source's 38 instances once; reject omitted/duplicated source, clock or CMFB instances. The actual hierarchy must contain all 14 pages and 76 leaves.
2. Positive actual final saved root and actual native hierarchy pass full named 76-device / 254-role / attribute fidelity, actual declared child headers, root `not_declared` plus actual inferred native boundary, and existing visibility checks.
3. Delete a shared-net label or detach one actual region endpoint; change a shared name to another existing source net; reject the resulting source mismatch. A hidden expected cut table cannot reconnect it.
4. Delete or alter v5, i5, v8, a source waveform or its phase; distinguish source retention/attributes from merely matching the official 23 objects.
5. Merge vdd with vdd!, or agnd/vss with 0; fail. Change `d_dd` to `d_vdd`, the transmission-gate bulk, or either repeated `id` formal; fail.
6. Delete a context child/native file or paste its source body into code text; the existing physical page and native code guards must reject it. Preserve actual child instance paths when two source definitions use the same local transistor names.
7. Confirm no image/annotation/DF values enter region selection, placement or candidate selection. Reordering source statements must not change the chosen core set.

Mutate saved files and run checks directly, without regeneration. A missing mutation target is an audit error, not evidence of rejection.

## Review and delivery

Keep a complete root page and full native bundle. Also export a **viewport of the actual saved SC region**, with bounds derived from its actual device/wire/label extents, for comparison to the official core image. A crop is a presentation of the accepted full artifact, not a separately certified circuit. Include all 23 core devices and their actual boundary names; link to the context region and full root. Provide the context region at a readable scale and navigation to all real child pages.

Post-selection DF against the 23-object official annotation measures only the core organization. Label it `official_core_layout_only`, and show the 15 undisplayed-in-reference context instances separately. Do not count the reference's absence of sources/clock/CMFB as permission to omit them, or present wholebench layout as passed merely because core DF improved.

The old annotation undercounts the CDB OTA's extra `vbiasnd` formal and refers to the simpler example source in one topology note. Preserve it as historical image evidence but add the actual-source scope note above. Do not treat its prose as an electrical schema.

Acceptance requires pixel review of core, context, clock, CMFB and OTA pages. The core must retain recognizable paired paths, feedback and output loads; the context must show source values/waveforms and named links clearly; child pages must expose every source device/role. If any page is a tiny label inventory or unreadable routing grid, report layout incomplete for that scope, regardless of electrical proof or DF.

No framework code, Git state or source file was changed by this design task. The recommended implementation is limited to this source-driven region rule, existing rendering paths and their necessary contract tests; no broader hierarchy campaign is proposed.

## Bounded implementation clarifications

For a nonrail, nonphase cut with exactly one physical core role and exactly one context role belonging to an independent voltage/current source, using `far_set=core` is valid. The existing split API puts a real named stub on that single core pin and retains the actual typed port with the context source. Every other cut retains `far_set=context` plus `split_wired`. This must not collapse the two `id` formals or dissolve multi-terminal core signal/feedback wires. Preserve complete cut incidences and actual typed-terminal identities; verify the final saved and native artifacts.

For the observed v9 rail-symbol pocket, a R3 **ring-candidate-only** free-grid reachability precheck is permissible. Reject only when it proves disconnection in a graph containing every path the router could legally use: use certain hard walls, conservatively open terminal cells the router can open, and do not treat crossing penalties or other soft costs as walls. A temporary finite search frame cannot prove disconnection by clipping an outside detour; reaching that frame returns unknown. Prefer exploring from the candidate rail's entry/terminal to detect a small closed pocket. Exhausting a closed component without the source proves rejection; reaching the source proves possible reachability, not a guaranteed successful route. Enforce a cumulative visit cap per `_place_rail` invocation, rather than restarting 100k expansions for every ring candidate. Cap/uncertainty returns unknown and preserves the old candidate with a diagnostic. Retain the existing candidate order, straight-stub path, R2 behavior, routing costs and routing budgets.
