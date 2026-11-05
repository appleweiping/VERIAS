# A114 actual-layout review and smallest next direction

Status: read-only post-pilot design review, same-family/provisional. Both frozen A114 pilots remain failed pipeline results; the OTA also fails the frozen X0 condition. No rerun, replacement candidate, budget reset, source edit or acceptance reclassification is recommended.

## Decision

Keep the A114 reference-left/facing convention and the source/physical equivalence requirements. Correct the **future experimental expectation**, rather than undoing the functional layout to recover a smaller crossing score: the literal official OTA uses an explicit nonconnecting hop at the same functional crossing now present in the selected A114 OTA. Its existence does not prove that every possible embedding requires a crossing, but it invalidates treating X0 as a necessary consequence of matching that official organization.

The smallest useful algorithmic extension is an **explicit, observable wire-crossover presentation**, applied consistently to admissible crossings. No evidence here justifies another placement heuristic, changed routing weights, case-specific reroute, new seed or enlarged search. Retain X as its existing crossing count and cost; a hop must never turn X1 into a reported X0. A future profile may require zero *ambiguous* crossings instead of requiring zero geometric crossings, after the presentation/observer contract is separately frozen. That is a new disclosed criterion, not a pass for these pilots.

## What the existing evidence establishes

| Artifact/obligation | Recorded or directly observed result |
|---|---|
| A114 OTA four accepted candidates | X = 2, 2, 1, 5; unchanged selection chose proxy0, index 2 |
| Selected/final OTA | A114 reference observer passes; X1; no label-cut fallback; pipeline failed |
| OTA existing native matrix | Four accepted positives plus final native positive; 24/24 prescribed mutants detected; all 29 charged native requests consumed |
| A114 exposed dual | One zsrc candidate, X2; reference observer passes; pipeline failed |
| Dual existing native matrix | Accepted positive plus final native positive; 6/6 prescribed mutants detected; all 8 charged native requests consumed |
| Shared pipeline failure | Saved selection provenance rejected by the consumer; the isolated OTA cause identifies legitimate A111 fields missing from its whitelist |
| A112 selected archive | X0, but m4 right of m5 and recorded reference-order violation |
| Literal official OTA image | m4 left of m5, with an explicit hop where the ibias distribution passes the m5-drain/tail-net wire |

The native reports independently retain ordered 10 devices/36 terminals for the OTA and 9/34 for the dual, with their declared six-formal boundaries. These are existing saved-drawing electrical/native results, not numerical or complete image-equivalence claims. Original model/context limitations remain. A future fix to the provenance consumer cannot erase the separate X0 failure or prove crossover readability.

`SAVED_ARTIFACT_OBSERVATIONS.json` is a fresh **read-only** exact-rational intersection/endpoint-graph inspection of the saved final XML, with no production imports. It supplies observations, not new candidate geometry or an oracle derived from the producer. The files/hashes distinguish `selected.drawio` from the later presentation `schematic.drawio`; they are not interchangeable.

## Source and literal-picture correspondence

Original OTA source, independently visible in the supplied deck:

* m4: D=G=ibias, S=B=vss, nch_lvt.
* m5: D=net4, G=ibias, S=B=vss, nch_lvt.
* m6: D=vout, G=ibias, S=B=vss, nch_lvt.
* m0 and m1: S=B=net4; their drains are net1 and net3 respectively.
* c0 connects net3–net2 and r0 connects net2–vout; the horizontal compensation branch remains a separate requirement.

This proves the two crossing nets are different. Source connectivity licenses recognition of the reference and its outputs; it does not by itself mandate a picture's left/right ordering. The external reference convention plus the official image supplies that layout choice.

In final A114 OTA XML the unique proper crossing is w22 × w9, at observed drawing coordinates (440,410). w22's endpoint-connected component reaches m4 D/G, m5 G, m6 G and the ibias boundary. w9's component reaches m5 D and m0/m1 S. These component identities were checked from connected endpoints and device incidences, not accepted merely from `n2snet` strings. The observed coordinates are forensic locators only and must not enter a routing rule, fixture expectation or frozen source contract.

The official image's local hop is on that same ibias-versus-tail-drain relation. The A114 preview has an ordinary black crossing without a dot or hop. The router/extractor currently defines this as electrically nonconnecting, which is consistent with the native positive, but that convention is less explicit than the source picture's hop. Neither electrical success nor an existing zero-warning counter proves the missing visual distinction is present.

The dual must be assessed separately. Its two final crossings are:

1. ibias × vout, adjacent to the first biased output M408: the bias component contains M406 D/G, M408 G and M403 G; the output component contains M408 D, M407 D, C409 and vout.
2. n411 × n412: a mirror/input signal connection versus the driver/compensation connection.

Only the first has the analogous bias-distribution barrier explanation. The second is not justified by the OTA's official hop, and this exposed synthetic dual has no new official-image authority. A blanket “allow two” rule would have no basis. Its arrangement and signal detour remain reportable readability limitations even if a future crossover primitive makes both nonconnections explicit.

## Exactly what can be proved about X0

There is a useful **local conditional obstruction**, not a demonstrated global crossing lower bound. Consider the compact NMOS-tail corridor between the upper tail-net connection and the lower source rail, with the gate on the left of the tail device and the next biased output to its right. The connected forbidden set formed by the upper drain lead, the closed transistor body and the lower source lead spans that corridor from top to bottom. A continuous bias path travelling from its left side to its right side while remaining in the corridor must meet this set: crossing a lead produces a wire crossing; passing through the body violates the symbol barrier. The PMOS dual reverses the vertical picture. This argument uses roles, ordering and canonical body/lead topology, not measured candidate offsets.

Leaving the corridor may avoid this particular crossing through a different global embedding or a long detour; changing gate facing, moving functional groups or substituting disconnected labels changes other requirements. A114 does not formally require confinement to that corridor, so the local argument cannot establish global impossibility. Four failed-to-X0 candidates are also not a proof. This review neither supplies an X0 construction nor claims one cannot exist.

The justified conclusion is narrower: preserving X0 from A112 after imposing a materially different reference/facing embedding was an unproved experimental aspiration. The official's explicit hop supports allowing a legible nonconnection in a future criterion; it does not determine a universal numeric crossing allowance. Do not hand-edit a long route to “prove” an X0 candidate or learn new routing constants from the selected coordinates.

## Smallest future crossover contract

Use one optional, uniformly frozen crossover policy in the common source-bound profile, not a case-ID or net-name exception. Its initial scope can be only two straight, orthogonal, interior wire segments. Existing routing junction rules already forbid crossings at bends, ends and junction nodes. Preserve those restrictions and actual source connectivity.

1. **Discover from the actual saved wire geometry.** Reconstruct both complete wire components and bind their terminal roles to source facts. They must be distinct electrical nets. Reject contacts at terminals, endpoints, branches, dots, collinear overlaps or unresolved identity. Never infer nonconnection from a producer's label alone, and never erase a real same-net junction with a hop.
2. **One deterministic depiction, no reroute.** Represent one continuous wire visibly passing over the other with a canonical arc/gap convention. Choose the horizontal segment for the hop, with a fixed side convention, uniformly for this initial H/V scope. Do not enumerate sides, radii or offsets. Preserve both centerlines and all electrical endpoints; add no net label, source component or conductive junction. The existing `stimuli.bridge_crossings` is unsuitable: it cuts wires and uses same-name label pairs, precisely the forbidden label-cut escape.
3. **A bound presentation primitive, not an arbitrary overlay.** The saved representation must explicitly bind the crossover to the two actual segments and its visible geometry. The renderer and saved observer must understand the same primitive. An opaque white patch, decorative unbound arc or sidecar “passed” flag cannot establish continuity. Draw.io's possible native jump style is an implementation candidate, not a verified capability here: both its actual saved/rendered behavior and the project's SVG/PNG path must be proved before choosing it.
4. **Actual ink clearance.** The entire hop stroke and its separation/gap envelope must clear every other wire, junction dot, device body/lead and text envelope except the two intentionally crossed segments. Keep a visible continuous path for each intended net and a positive visible separation at the nonconnection at the supported export scales. Freeze a single glyph geometry, stroke, clearance and scale policy from the renderer/style contract before implementation expectations; do not tune them against the observed OTA gap. If that canonical primitive does not fit, reject its crossover presentation with a reason—no shrinking or relocation search. A116 whole-caption envelopes and existing physical ink checks remain mandatory.
5. **Observe after every retained transform.** Geometry transformations, body-final processing and presentation may move a crossing. Recompute its depiction deterministically and check the actual retained bytes at raw/admitted/final/persisted seams, or reject the derivative and retain an already valid parent under existing rules. A stale decoration cannot survive merely because the old crossing report passed. The final SVG/PNG and supported native delivery must express the same nonconnection; existing native electrical rules alone are insufficient evidence of visual hopping.
6. **Metrics remain honest.** Preserve X, J and existing DCO weights on the underlying geometric crossings; report visible-hop count and unresolved/ambiguous-crossing count separately. A future profile requires every crossing to satisfy this contract, with zero unintended connections and zero unresolved crossings, alongside source fidelity, reference order/facing, passives and all current hard/ink gates. Do not introduce `X<=1`, `X<=2`, subtract “allowed” crossings from X, or call a high-crossing but explicit drawing optimal. The unchanged crossing cost still discourages excess crossings; official-layout/readability review remains a distinct obligation.

This is a bounded presentation/observer extension, not a new global routing framework. Current `render.to_svg` draws plain wire polylines and `drawio` emits ordinary edges; neither inspected path implements this contract. Therefore this review does not certify today's bare crossing as the proposed future crossover.

## Next scope and preserved outcomes

First retain the current failures and split the two diagnoses in the record: provenance-schema defect versus the X0 experimental failure. Fixing the former later needs the actual A111 hash/derivative validation, not simply deleting unknown-field checks; it does not authorize another A114 run.

If root accepts the direction, freeze a short crossover representation/observer design with exact backend evidence and style constants, then independent finite controls for distinct-net crossing, same-net junction, branch/end crossing, multiple/nearby crossings, body/text interference, stale transforms and deleted/fake hop geometry. Use analytic geometry/source roles and the already admitted sources; do not fit controls to these selected coordinates or expand the corpus. Any implementation or future renderer/native checks require their own authorized scope. No such execution occurred here.

Only after that should a **new** common-profile campaign be preregistered with the explicit nonconnection/readability criterion and its own limits. The A114 one-shot budgets stay consumed and their original X0 expectation stays in the historical result. The future campaign must evaluate all applicable admitted records under the same rule, preserve unavailable/blocked records, and disclose changes from the A114 profile. It is not currently GO. Paper writing remains paused.
