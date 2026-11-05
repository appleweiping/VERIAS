# A105 independent synthetic preflight: oracle adjudication before rendering

2026-11-04. Astra same-family/provisional design review. No rendering, routing,
source editing or budget retry was performed by this adjudication.

**Approve a narrow correction of the preflight oracle; do not declare the transfer
control passed.** The initial failed TRANSFER_PREFLIGHT.json, its script,
expectations, freeze and source remain immutable evidence. The correction is
made after reading topology/preflight only and before the first render.

The source has23 devices/88 roles, including the deliberately independent
current-fed, resistor-degenerated reference I392/R391/M301. Its n101 net joins
the reference to M304's gate. With A105 disabled, the existing bias-name rule
already splits n101 and places reference stage S2 below latch stage S1.
Enabling A105 preserves both decisions and adds exactly n131/n132 at the
terminal-stage boundary. It removes the obsolete S1-above-S3 core relation and
adds S3-right-of-S1, while preserving S1-right-of-S4. All three core stage
memberships/independent axes and both complete cut-incidence checks already pass.

The failed assertion compared the **total** split_nets to the two newly authorized
cuts. That is stricter than both the frozen control prose ("only n131/n132 split
at the terminal-stage boundary") and A105's instruction to preserve unrelated
bias conventions. Removing n101 merely to pass it would alter an unrelated rule.

The other failed assertion required the entire compiled list to be only
intent_flat. A105 requires that specifically in the original ALIGN preflight,
where removing the faulty core vertical relation leaves no vertical relation.
This different reference topology legitimately retains S2-below-S1. Its compiler
therefore retains intent_stack and intent_flat. The frozen synthetic protocol
said **one first compiled-intent candidate**; it never required the whole source
to have only a flat arrangement or forbade a separate bias tier.

## Corrected oracle, frozen before first render

Keep every original source, interface, device/role, output, membership, cut
incidence, independent-core-axis, horizontal-order, vertical-overlap, native,
actual annotation and display criterion. Change only the two overspecified tests:

1. Require report.cuts and the terminal-stage far-piece map to equal exactly
   n131/n132 with their original complete incidences. Require enabled.split_nets
   minus disabled.split_nets to equal those two nets, preserve every disabled
   split and the legacy bias mapping, and reject any additional new cut. In this
   frozen source the total is therefore n101,n131,n132; n101 is not an A105 cut.
2. Require no dropped relations and the registered core order/independent axes;
   preserve the disabled reference/bias relation. Do not impose a global
   arrangement-count restriction. Require a nonempty compiled stream and render
   its first candidate exactly once under the already frozen protocol. For the
   current unchanged source/code this is **intent_stack**, not a hand-picked
   intent_flat. Its reference tier does not waive the core adjacent-stage
   vertical-overlap requirement, which must be checked on the actual drawing.

Publish corrected expectations as a new version with hashes linking the original
freeze, failed preflight, diagnostic and this adjudication. The reviewer should
write a new preflight script/report, never overwrite the failed versions. Its
result still must pass all unchanged obligations and the new baseline-difference
checks before rendering. A first actual render that fails remains failed; this
decision supplies no additional candidate, seed, wall allowance or source tuning.

This is a bounded oracle defect, not evidence of producer transfer success and
not a revised blind sample. It neither excuses the separate real-case caption
failure nor weakens A105's extra-interstage-incidence guard.
