# A099: reuse converging-path layout for an undeclared whole deck

2026-11-04, Astra same-family/provisional. Read-only design based on actual pilot01
pixels, original source/image, current intent/search code and one source-only
preflight. No new layout template, weights, candidate allowance or source interface.

## Actual cause and evidence

Pilot01 has five real source-instance pages,35 leaves/130 ordered roles and zero
G1–G6 issues, but its top drawing is not acceptable as the final layout comparison.
The two pulse paths and both mirror connections span much of the page. M2/M3 and
M13/M12 are far apart; the control branches interleave before the right-hand output
stage. Actual top:31 crossings,10 wire-replacement labels,108 bends. These metrics
corroborate the visible functional fragmentation; they are not a layout certificate.

`src/n2s/intent.py:converging_paths` already implements the applicable R7 convention:
two independent control cones join one central stage, with the right cone mirrored
and gate symbols facing their loads. It requires formal ports, so the correctly
undeclared original top (`source=inferred, ports=[]`) makes it return False.
Independently, `run_designer_method` always evaluates zsrc first, so a target-one
generic-root run cannot reach even a correctly constructed intent proposal.

Source-only preflight (no added ports, no routing):
`continuation/charge-pump-source-hierarchy-pilot-01/CONVERGENCE_PREFLIGHT.json`.

- Read-only control candidates: PD,PU.
- Unique common complementary-MOS drain output without active readers: VCTL.
- Existing stages: S1={C0,M12,M4,I0,M9,M3,I10}; S2={M15,M13,M14,C3};
  S3={M5,C4,M6,M8,M7}; S4={I1,M2,M1,C1,M0}; S5={M19,I11,C5,M18,M17,M16}.
- Cone(PD)={S1,S2,S5}, cone(PU)={S1,S3,S4}; only their common sink S1 overlaps.
- Existing selected zsrc order is S2,S3,S4,S5,S1. The current compile report has
  only intent_flat and no convergence repair. The source-based opportunity is real.

## Opt-in interpretation API

Extend `converging_paths(ctx,it,rails,*,infer_undeclared=False)` (or an equivalently
named public helper) while leaving all existing default calls unchanged. The new
branch may run only when `c.interface.source == "inferred"` and its ports list is
empty. Explicit declared-empty cells do not qualify. Nonempty/declared interfaces
retain their existing convention path; do not broaden legacy interpretation.

Derive **layout anchors**, not formal ports:

1. Use existing `_reads_drives` and `gate_pins` with the actual source-backed
   formal-role bridge. Exclude rails. Input candidates must have only supported
   read-terminal incidences (MOS gates/BJT bases or known gate-cell inputs), no
   active drivers, no unclassified incident terminal, and no declared clock/bias
   interpretation. Require exactly two unambiguous candidates.
2. Require exactly one output candidate with no active readers, whose active
   incidences are exactly the drains of one PMOS and one NMOS. Any other active
   terminal, unknown cell or additional output candidate rejects this inference.
   Non-active load incidences may be supported two-terminal capacitors connected
   directly to known rails; do not traverse them or invent external boundary pins.
3. Compute bounded device reachability using the same read/drive semantics, with
   rails and the common output removed from propagation. Each input must reach
   exactly one of the two output MOS, and the two inputs must reach different
   members. Order the path driving the PMOS output on the left and the path
   driving the NMOS output on the right. This is a source-polarity convention,
   not PU/PD naming, source-line order, image coordinates or a case-name rule.
   Ambiguous/cross-coupled control reachability declines the convention.
4. Apply the existing stage-cone checks unchanged: one output-driver stage,
   both input cones reach it, both remaining cones are nonempty and disjoint.
   No new grouping or rewriting of stage membership. Reuse existing depth order,
   sink-side propagation, relations, `flow_rtl` and glyph-facing mechanism.
5. Record inferred anchors, actual incidence evidence, reachability, cone/sink
   sets and apply/decline reason as **layout-only** provenance. `Circuit`, raw/
   normalized source, interface ports/source/aliases/directions, parameter values
   and all saved/native verification inputs must remain unchanged. In particular
   do not manufacture a five-port wrapper to activate the old rule.

The hierarchy runner can call this public option on the root after `build_arm`
returns its existing R7 context/intent. Existing flags already enable gate_flip;
the convention updates only context/intent placement state. There is no need to
change `build_arm` defaults or add this behavior to all R7 historical runs.

## Opt-in proposal ordering

Add an explicit optional search argument such as
`initial_proposal_order="legacy" | "converge_first"`, default legacy. The new
mode is used only by the pilot's opt-in root after validated convergence succeeds.
The first actual proposal is the compiled **intent_converge** arrangement, using
the existing convention-aware `make_state(...,conv=True)`, free-label handling,
gate orientation, pool/unique accounting and unchanged acceptance/selection keys.
Reuse the current intent-proposal implementation rather than write another renderer.

Keep all legacy calls/order/budgets/default metadata bytes unchanged. Do not run
zsrc/proxy work before this explicitly requested first candidate. With remaining
budget the existing stream may continue, deduplicating any already attempted
intent normally. Requested and effective proposal order, first actual candidate
source, applied anchor evidence and any fallback/decline reason are recorded.

If inference is unavailable, explicitly record the generic-root legacy fallback.
If the convention proposal fails, keep the failed actual attempt and its budget
charge; only use the existing stream within remaining budget. Never hide that
attempt or add a fresh target allowance. A budget-one failed outcome may remain
failed. No source/image-conditioned selection score or verification waiver.

## Pilot02 and acceptance

Fresh pilot02 only: same five pages,**one unique per page/64 attempts/180 seconds**,
same current finite source profile, bulk4 and tree_l1. The new root option activates
the existing convergence proposal; children retain their ordinary current path.
Keep pilot01 and its success-on-structure/failure-on-layout distinction. Actual
wall time/stop reasons remain recorded; no best-of24 claim.

Require fresh actual saved/native35/130/full attributes, all30physical bulks,
all cap endpoints, exact child/formal composition, whole-deck boundary and Spectre
GND≠0 checks. Zero G1–G6 defects remains necessary but insufficient for layout.
Inspect actual pixels to assess:

- The two complete control cones occupy coherent noninterleaved bands around
  the common output stage, with gate symbols facing their driven branch.
- Common-output and phase/bias wires are locally traceable instead of crossing
  unrelated branch bands repeatedly. No all-label substitute is accepted.
- Both M2/M3 and M13/M12 mirror connections are readable and meaningfully local;
  the sink's branch-specific devices and shared output capacitor remain clear.
- All source context, logic symbols and parameter text remain available. Compare
  against the official functional grouping, not exact pixel coordinates.

This is a cause-based next candidate, not a promise that the existing convention
fully fixes every mirror distance. If actual pilot02 still fragments a mirror or
branch, report that concrete residual before any additional producer or grouping
amendment. Do not label the case layout-complete from the new score alone.

## Ownership and focused tests

- Root assigns one implementation owner for `src/n2s/intent.py`,
  `probe/m3/designer_search.py` and focused tests. No changes to source/profile,
  parser, native guard or electrical verifier are needed.
- `sc_bench_layout` owns the hierarchy runner's explicit root opt-in, run receipts,
  actual five-page pilot02 and pixels. Coordinate the runner hook; no parallel edit
  of the two core files. Existing source/native owner runs independent final gates.
- Positive source-only35/130 preflight: exact two controls/unique sink and preserved
  source/interface hash; rename device/net identifiers and retain topology-based
  activation/polarity order. No literal M/PU/PD/VCTL matching in production code.
- Negative inference: third read-only input; second complementary output; unknown
  incident terminal; rail/clock/bias candidate; one control reaching both output
  devices; intersecting non-sink cones; explicit declared-zero boundary. All decline
  without source mutation or fabricated ports.
- Default behavior byte tests: old R7 declared-input call, readable old R3 and R2
  paths unchanged. Explicit new opt-in doesn't affect parsing/native source status.
- Search-order tests: default first zsrc unchanged; validated opt-in first actual
  source intent_converge; one-candidate allowance truly consumes one; failed/duplicate
  and unavailable-convention cases report truthful counts/fallback, with no budget
  reset. Relevant existing selection and source-hierarchy tests still pass.

This amendment does not authorize new coordinates/templates, more candidates,
official-image-derived input, a change to strict47/8, or a numerical-model claim.
