# A105 — recover source-derived terminal-stage layout without inventing an interface

2026-11-04. Astra design; same-family/provisional. Baseline is published
`a0e93d9b0d3925ee3cbe84c8d2f69a0a6e959e72` and its 143-page review. This is a
separate development protocol, not a revision of the completed searches or frozen
NSX results. No generation or numerical experiment was performed for this design.

## Decision and why work remains

Proceed with one bounded producer correction for the existing, admitted
`cdb_lfa_comparator_not_clocked`. Its actual saved/native 22 devices and 88 ordered
roles pass, but the delivered drawing interleaves the latch and following decision
stage, with 32 crossings. There is a concrete compatibility defect in the layout
rules, not missing model authority. The source and official image are sufficient
to diagnose and review this organization without asking the user to identify it.

The charge-pump's accepted structural supplement, endpoint-complete detail pages
and disclosed long mirror wires remain valid evidence. That bounded acceptance
does not establish the user's stronger goal of agreeing with official layouts or
generality across circuits. Re-searching CP is not the highest-value next step:
its remaining mirror distances involve competing stage organization, whereas the
comparator has an identifiable existing rule that strict source handling disabled.
The historical generality protocol also did not meet its own layout-quality
criterion: the recorded sample-1 follow-up mean DF was .432 on 42 references, with
16 below .30, versus ALIGN .849. Do not replace those numbers or run another blind
campaign to describe this small engineering repair as general success.

## Actual evidence and cause

Read and viewed: current ROOT_FINAL_DELIVERY_CHECK, CASE_INDEX, CP Astra and final
presentation receipts, GENERALITY_PROTOCOL/RESULTS, current comparator source,
official raster and generated raster, saved search/candidate/native receipts;
also the 2s OTA source and both actual rasters. The companion TRIAGE.md/json covers
all 55 records from existing evidence and separates source/reference conflicts.

Bound baseline files:

- Original `data/align_pairs/cdb_lfa_comparator_not_clocked/Netlist` SHA256
  `917e037c8c5f9f4ac7150ece0407b880836a2aeea03a73205fee0709f8adb93b`.
- Official `Schematic.png` SHA256
  `b5b68ca138ba536bf5a0995ded21d11bd5ab40fe86ec0138c4b597164cd888d0`.
- Packaged generated `schematic.drawio` SHA256
  `ee4d20a26f69b1bcdd6fb7f8c7e889dfaf08bf7903d0c48f791f16305417656b`.
- Existing continuation `align55-review-01/cdb_lfa_comparator_not_clocked/search.json`
  SHA256 `8e466e2cfcda20ae8630136b8f830ff3765268af0af377a23d67e287db1ce91d`.

The original is a whole-deck Spectre source without a formal interface. The strict
Circuit correctly has `interface.source=inferred, ports=[]`. In contrast, the old
generation recipe wrapped it with five picture-derived formal ports. Restore no
such wrapper. Image cVdd/source Vdd is only the documented comparison mapping;
do not create a source alias or infer a formal boundary from the picture.

Actual search was 24 unique/41 attempts, target reached, wall 880.274 seconds,
selected index17 `move:band`, normal rung0. All six intent candidates existed;
this is not simply a missed-proposal/time-budget problem. Its intent contains:

- S1 bias: M21,M9.
- S2 input: M0,M5,M11,M1,M2.
- S4 mirror-fed latch: M20,M3,M4,M6,M7,M10,M8.
- S3 final decision/output: M16,M18,M19,M13,M15,M12,M14,M17.

`src/n2s/intent.py:rule_intent` substitutes all source nets when formal ports are
empty. Names Von,Vop,Vout all become output-role hints. The `len(outs)==1` test
therefore suppresses side_out detection. Its split rule then uses
`n not in it.port_roles`, which excludes every internal net because all nets are
keys. Existing latchside does recognize S4 right of S2, but S3 stays on S2's axis
and the actual intent requests S4 above S3. The proper S3-right-of-S4 constraint
and existing two named-wire pieces for Von/Vop never arise.

Source facts independently support the missing organization: M16(nmos) and
M17(pmos) have common drain Vout, common gate net23, sources cgnd/Vdd, and no
other Vout incidence. M12/M14 are a same-kind input pair of S3 sharing nonrail
source net17, with gates Von/Vop. Those two nets are driven by S4 and are exactly
the nonrail shared signal nets between these stages. S4 is already recognized as
the latch fed through S2's mirror loads. The official raster confirms the
functional side-by-side organization and named Von/Vop joins. Existing annotation
claims of complete bulk equivalence are not re-certified by this layout review.

## Finite opt-in contract

Add an explicit default-false option, e.g.
`rule_intent(..., infer_undeclared_terminal_stage=False)`, forwarded only by an
explicit new engineering-run option through the shared arm builder. Do not add it
to R7_FLAGS or change default/declared/R2 behavior. All old calls, disabled calls
and declined cases retain their old intent/placement behavior and default receipt
shape. The new option records a requested/applied/declined layout-only report.

Eligibility is computed from the current parsed source and current stage
partition, not instance/net spellings, case IDs, an image, a cached approval flag
or the old five-port recipe:

1. Require explicit R3/r5 conventions, existing latchside/sidesplit support,
   `interface.source == inferred` and an empty formal port list. A declared cell,
   including a declared zero-port cell, cannot use this inference.
2. Find exactly one nonrail terminal net whose complete incident device roles are
   exactly the D pins of one PMOS and one NMOS, both with the same G net. Both
   source pins must resolve to the existing distinct high/low rail roles in the
   appropriate polarity. Require actual D/G/S/B source roles; do not assume bulk
   ties or alter them. No passive, unknown-cell, source, third driver, gate reader
   or additional terminal incidence is allowed on this output in this amendment.
   A rail, internal gate-driven node, duplicate candidate, feedback output or
   ambiguous source classification makes the inference decline.
3. Both output devices must belong to one existing non-input stage. Keep its
   complete membership. Require the existing own_input_pair evidence in that
   stage, with the two distinct gate nets driven by one upstream stage. That
   upstream stage must itself satisfy the existing mirror-fed-latch test against
   a distinct driver stage. Do not weaken the latch predicate or manufacture a
   stage membership to satisfy this condition.
4. Require the terminal stage's nonrail connections to the other core stages to
   be exactly the two input-pair nets from that latch, with their full source
   incidences accounted for. Reject a reverse read/drive link or an unclassified
   cross-stage terminal. These checks restrict this correction to the demonstrated
   topology; a generic arbitrary two-stage-output recognizer is out of scope.
5. Supply the unique output as a **local layout anchor** to the existing side_out
   path, before axis/vertical relations are constructed. Do not rewrite
   `Circuit.interface`, source text, model/attributes, recognizer port membership
   or global `Intent.port_roles`. The latter still carries legacy display hints;
   membership in that dict is not evidence of a source-declared boundary.
6. Reuse existing side_out/latchside relations, independent axis groups,
   `_r7_side_stages`, `_r7_split_far`, Placement.split_nets/split_wired and the
   existing realize path. Only the two validated interstage nets may bypass the
   all-net `port_roles` membership exclusion in this new path. Preserve actual
   typed terminals and their ordinary producer policy. For the real case the
   observed typed boundary remains Vn,Von,Vop,Vout,Vp; source-port status remains
   not_declared and actual native order must match actual typed geometry. This
   is a named-wire split, never source-based native-header backfilling.

The expected intent is S2 left of S4 left of S3, with the existing bias relation
retained. These three functional stages have independent axes and overlapping
vertical extents. Only Von/Vop have two wired named pieces. Use existing sorting,
leaf solving, routing, selection, scores and representation priorities. No new
coordinates, symbol abstraction, objective weight or routing budget is required.

Record complete candidate output incidences, output/gate/rail identities, stage
memberships, input-pair and latch evidence, selected cut-net incidences, apply/
decline reason and a source/context signature. Never reuse this report against a
mutated Circuit. Any missing/ambiguous evidence leaves the old rule unchanged.

## Implementation ownership and finite pilot

Sol layout_executor owns the bounded intent/helper, optional shared arm/runner
forwarding and focused tests. No parser, source-preparation, native validator,
realizer or scoring change is initially necessary. If existing split realization
fails, preserve that failure for a separate diagnosed amendment; do not bypass
strict checks or expand this design silently.

First perform a cheap no-routing preflight of the original strict source. Require
the expected stage relations/cut incidences above, no dropped relations and only
the existing `intent_flat` arrangement once the incorrect vertical link is gone.
Hash raw/normalized source and all Circuit/interface/electrical fields before and
after. Test unchanged defaults before generating a new candidate.

Then one fresh **development pilot: target4 unique /64 attempts /180 seconds,
seed0**, the same rules+r5+r7 and review_wired/bbox settings as the old case plus
this explicit option. Leave proposal order unchanged: existing zsrc proposals
followed by the corrected compiled intent. Log actual unique/attempt/wall/stop
status, every rejection, selected final artifact and final metrics. This is a
new bounded intervention, not another allowance added to the old24 or a new
best-of24 claim. If time expires before the convention is evaluated, report it;
do not automatically reset, extend or cherry-pick an unrecorded trial.

No full55 generation, full regression, frozen NSX rerun or CP re-search is part
of this pilot. Relevant focused tests and source-only eligibility scans may run;
broader current-source verification follows only a successful frozen patch under
the parent's existing completion protocol. Keep a0e93d9b and all143 old pages.

## Acceptance and controls

All of these are needed before replacing any displayed case:

- Actual final saved readback/reverify and native physical format/inventory,
  graph, named 22/88 pin/full-attribute checks pass; source/card/ground/context
  unchanged. Source boundary is not_declared; actual typed/native boundary passes.
- Zero hard/severe/warning display defects and required annotations verified
  from actual XML. No all-signal-label fallback. Only the two proven interstage
  cuts are added; every incidence appears on the correct named wired piece.
- Actual device bounding boxes satisfy S2 strictly left of S4 strictly left of
  S3, with vertical extent overlap between adjacent stages. M17/M16 remain the
  final Vout inverter inside S3. The selected image must visibly retain these
  regions, rather than satisfying centroid constraints while interleaving parts.
- Both Von/Vop joins are readable with complete endpoints/names, local feedback
  remains traceable within its stage, and the output no longer threads across
  the latch region. Actual crossing count must decrease from32; report bends,
  wirelength, aspect, full-view text scale and any new long route. A lower score
  alone is not acceptance. Compute existing DF only after selection, with the
  historical recipe/alias scope caveat; do not optimize against reference pixels.
- Agent pixel review compares the actual final diagram and official functional
  grouping without needing the user to first flag the known error. Provide
  endpoint-complete details if still needed; details cannot excuse failed
  arrangement criteria. If criteria fail, retain the old delivery and this pilot
  as evidence, and diagnose a new cause rather than increase the search budget.

Controls are registered before the pilot and do not constitute a new unseen
corpus experiment:

1. Pure/context controls: default/disabled and R2 byte equality; declared exact
   five-port synthetic comparator keeps legacy behavior; declared-empty rejects;
   real declared 2s OTA and existing CP interpretation are unchanged. Name/order
   permutations of the development source must preserve output/stage/cut
   evidence up to that permutation, not necessarily exact layout coordinates.
2. Inference negatives: a second eligible output, output-to-input feedback,
   same-polarity drain pair, swapped D/S role, source rail ambiguity, output tied
   to a rail, extra passive/unknown incidence, extra interstage link, or a broken
   latch/mirror relationship must decline without editing source or interface.
3. One independently authored synthetic eligible mirror-fed latch plus a final
   differential decision/CMOS output stage, with neutral node/instance names and
   a distinct bias/reference arrangement, is held out from implementation tuning.
   Freeze its source/hash and expected structural relations before its first
   render. Use one first compiled-intent candidate and the same strict actual
   saved/native checks. Report this as a small synthetic transfer control, not
   independent foundry or NSX generality. A rename-only clone is metamorphic,
   not this held-out topology control.
4. On the real pilot's actual saved/native artifacts, wrong Von/Vop far-piece
   label, missing typed terminal, deleted connecting wire and D/S or value/model
   mutation must still be rejected. No source/name-map repair is allowed. Keep
   at least the native raw text and exact corrupted drawings for these controls.

## Distinct remaining work and external blockers

The 2s OTA is a separate actionable producer defect. Its declared six-port source
already yields the unique vout. Actual S1={m6,m7,r0} is an unpaired output stage,
absent from the paired axis_groups (only S2), and lacks a same-kind own_input_pair.
Thus the existing side_out loop cannot place it beside S2. Its accepted selected
layout has no S1-right-of-S2 constraint and draws the output and Miller RC network
below the input. This requires a separate source-defined common-source output /
compensation-stage rule; A105 must not silently broaden to it. The exact ten-device
source and official image make that work possible without new PDK evidence.

Clocked-comparator source-defined NOR hierarchy is another existing-machinery
opportunity, requiring its existing supplemental physical-bulk/source contracts.
Keep it out of this pilot. Do not equate its20-to14 abstract-object DF with a
same-object layout score. VGA4 crossings alone are not a priority because the
actual grouping is already coherent; inspect causes before changing it.

Conversely, the DC/DC3:1 source and reference have different xp3/xn0 connections;
official DTSA/bias/phase ambiguities also cannot be repaired by rewiring the source.
The four RF cases still need authoritative exact-master multi-terminal role
definitions (BPF includes a four-terminal spiral; LNA has a three-terminal
inductor; mixer lacks three-terminal MIM; oscillator has four-terminal inductor
and three-terminal passives). ASAP7 needs authenticated r1p3 include contents and,
separately, a compatible numerical model engine; r1p7 is not the original binding.
Those specific missing facts do not block A105 or the independent 2s OTA work.
