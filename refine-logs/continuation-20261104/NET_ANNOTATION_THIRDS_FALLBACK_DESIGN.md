# Finite annotation fallback after all legacy positions fail

2026-11-04. Astra read-only design, same-family/provisional. This corrects a concrete
candidate-sampling omission; no source, route, physical symbol or verification
threshold changes are needed.

## Actual failure

Charge-pump pilot03 successfully applied A100: I10 is right of M9, faces left, and
VPULSED is their actual horizontal wire from (1610,510) to (1520,510). Root search
used one real intent_converge candidate. Annotation then failed, correctly stopping
before child generation and final native composition.

Evidence: `continuation/charge-pump-source-hierarchy-pilot-03/annotation-diagnostic/`
`VPULSED_CANDIDATE_BLOCKERS.json`, `DIAGNOSTIC.json`, `top-unaccepted.png`; actual
selected source geometry remains in `attempts/top/selected.drawio`.

VPULSED's measured annotation is 44 by 12 px. The old mid-point boxes intersect
VCTL at x1550; the quarter boxes intersect I10's inflated body at x1608; the
three-quarter boxes intersect M9/VCTL. All six old positions legitimately fail.
At segment fraction 1/3 the upper candidate is [1558,495,1602,507]: 8 px from VCTL
and 6 px from I10's already inflated body. It is a new candidate, not a reduced
clearance. Actual acceptance must still run every existing obstacle test.

## Bounded API and algorithm

Add a keyword-only explicit option to `n2s.net_annotations.annotate_net_names`,
for example `position_fallback=None | "thirds"`. Default behavior and records stay
unchanged; unknown options fail clearly. The hierarchy runner enables this only
through an explicit recorded option for the affected continuation.

1. Run the complete current legacy pass, in the same net/segment/fraction order,
   across every requested net. Preserve all successful annotation cells, IDs and
   geometry. Do not simply append fractions inside the old segment loop: that
   would pre-empt a later segment's existing successful position and could shift
   other previously successful labels.
2. Only after the whole legacy pass, retry its unplaced nets in their existing
   deterministic order. Try the same sorted actual segments, with fractions 1/3,
   2/3; horizontal above/below, vertical right/left, in the existing side order.
   No dense grid scan, arbitrary off-wire placement or iterative nudging.
3. Quantize each new candidate to the exact saved text-cell x/y/width/height first.
   Validate that actual box with every unchanged existing condition: frame,
   GAP-inflated bodies/text/dots and previously placed annotations, own-wire
   clearance, and distance greater than OTHER_NET_PX=7 from every other net wire.
   Only then create the non-electrical annotation cell. Do not remove a blocking
   obstacle, rename a node or introduce an electrical net-label/port symbol.
4. Reuse the net's original unused `netname_k` ID slot or another deterministic
   collision-free ID that cannot alter prior IDs. Add each success to the blocked
   set for subsequent fallback candidates. Leave remaining failures in unplaced.
5. For explicit fallback attempts, record attempted/placed/still-unplaced nets,
   chosen actual segment/fraction/side and final saved bbox. Preserve the original
   legacy result in provenance. No optional record is needed on default calls.

Do not change FONT_PX, FRACS, GAP, OTHER_NET_PX, verifier distance, net-name identity
checks or the mandatory gate-output-name condition. The actual saved annotation
must still satisfy NetAnnotationMismatch/Detached checks and normal visibility.
This option provides no automatic acceptance when a legal position does not exist.

## Verification and continuation

Focused tests: the actual 90 px counterexample; a mirrored or vertical equivalent;
blocked thirds remain unplaced; nearby other-net ambiguity is rejected; fractional
positions are checked after saved-coordinate rounding; existing successful labels
and all non-annotation geometry remain byte/structurally unchanged; default and
explicit-off compatibility; idempotent readback/reannotation with the same option.
Use a renamed net in at least one small fixture, so no VPULSED case rule exists.
Saved-file name association and a wrong-name negative must remain effective.

Resume from the already selected pilot03 root bytes and recorded A100 selection.
Preserve the failed report and annotation diagnostic. The new derivative must bind
the exact selected SHA, current source/schema and original one-candidate receipt;
annotation cannot be presented as a newly searched/better root candidate. No root
rerouting or extra root candidate is authorized by this design. Generate the four
previously ungenerated child instance pages once under their existing 1/64/180
allowance, then run actual full35/130 saved/native, physical-bulk/cap, source-letter,
attributes, ordered-boundary, annotation and visibility checks.

The NOR direction is visibly corrected in pilot03, but its final delivery remains
pending annotation and complete hierarchy verification. Mirror separation remains
the disclosed layout difference from the A100 review. No numerical or universal
official-layout claim follows from this correction.
