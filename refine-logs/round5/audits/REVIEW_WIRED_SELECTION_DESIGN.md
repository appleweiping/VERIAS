# A044: explicit preference for normal routing in the review deliverable

Astra design approval, same-family / provisional. This is a bounded presentation-selection amendment to the existing search, not a new baseline or an electrical verification change.

Actual supplied evidence: run-10 produced three unique candidates and exceeded its between-evaluation time budget (1611.952 seconds). It selected intent-stack candidate 2 at rung 4, `all_signal_labels`, with Lw=140 and X=0. A verified normal wired candidate 0 exists; the independent target-1 production run-11 also passes every gate at rung 0, Lw=0 and X=120. Thus the previous fixes now make a valid wired representation available, but the existing weighted designer score can still select an all-label inventory.

Approve a separately named `review_wired` selection policy with this lexicographic order:

1. verified before unverified;
2. fewer existing hard defects;
3. fewer existing severe visual defects;
4. known normal realizations before all-signal-label fallbacks;
5. unchanged DCO, unchanged S, then stable candidate index.

The new representation preference must not outrank the existing verification or defect priorities. It must not modify DCO values, fabricate a score improvement, reinterpret run-10 as having used this policy, or relabel the result as best-of-24.

Determine fallback status from the actual realization provenance (`all_signal_labels` and `all_signal_and_rail_labels`). Existing historical rung 4/5 is a compatible fallback indicator; rung 0..3 is normal routing. Missing or inconsistent provenance must not silently count as trusted normal routing. This policy prefers normal routing; it does not guarantee zero labels or human readability, since legitimate bias/clock labels and poor wired placements remain possible.

Keep historical `designer` and `j` behavior exactly unchanged. The review runner may default explicitly to `review_wired`, and must persist the actual selection policy, exact rule, candidate counts, actual budget/elapsed time, chosen candidate ID, selected realization mode, and unchanged component metrics. Save/export the actual selected final schematic using the existing verified path.

Validation should use the actual archived wired and inventory candidates, proving that the legacy key still gives its prior choice and the new key chooses the valid wired candidate. Also cover higher-priority hard/severe defects, unverified wired candidates, deterministic ties, both all-label fallback variants, and unknown provenance. Reverify the actual newly selected saved artifact with the existing structural and native gates.

A fresh target-2 filter run is a reasonable bounded production demonstration if its two Z-src seeds are known to yield two unique normal candidates. Target 2 alone does not guarantee that the proposal stream stops before the intent fallback: duplicate seeds may leave the target unmet. If uniqueness is not established, explicitly bound the proposal stream as seed-only and record that scope rather than relying on an undocumented assumption. Retain all earlier runs and describe the new result as an explicitly recorded two-candidate review selection. No further scoring or layout changes are authorized by this amendment.

The final pixels still need review at the intended three-column scale. A wired structural pass may remain too wide for readable labels; that limitation must remain visible in the case report and deck.
