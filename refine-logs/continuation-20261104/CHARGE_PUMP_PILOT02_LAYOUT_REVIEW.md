# Charge-pump pilot02: actual semantic layout review and bounded next step

2026-11-04. Astra read-only, same-family/provisional review. Actual generated and
official PNGs inspected; source connectivity and the current convergence/placement
code read. No new search, routing, source edit or production edit performed here.

## Evidence and decision

Actual artifact: `continuation/charge-pump-source-hierarchy-pilot-02/pages/top.png`,
SHA256 `94f94f98dd16dde455944198fab6397eea9c497a81045801a2ce5021234a3a86`.
Actual five-page document SHA256
`584a9b4109cbeeddb0a096979aaa4c5bd8edee1a6130a3a786b8e1baead9be64`.
REPORT.json SHA256 `a908b6a3e7d0071283c249cf5d455890d9355346e78e5e117f79404607dbbe0e`.
Official Schematic.PNG SHA256
`b0f0abbfc19e65e0c20e51d62ce5aa04199f2b710513aff2a1866fbd8d00e132`.

The pilot actually selected intent_converge as its first and only root candidate
under the unchanged 1 unique / 64 attempts / 180 seconds budget. The root is fully
wired (rung0, Lw0), with X17/B53/WL21060 versus pilot01 X31/B108/WL32270. Five real
source-instance pages compose to 35 leaves/130 roles. Structural success and zero
visibility defects do not by themselves establish agreement with the official layout.

The actual pixels show a substantial functional improvement: the PU branch stays
on the left, the PD branch on the right, and their shared output is central. Both
phase feedback networks are now traceable within their own half. The two mirror
bias nets remain long: M2/M3 span much of the left half; M13/M12 span much of the
right half. They do not cross an unrelated functional half and have visible complete
endpoints. This is a disclosed placement difference from the compact official pairs,
not an electrical failure or proof of exact official-layout agreement.

One concrete implementation defect should be repaired before final layout acceptance:
I10/NOR is placed to the left of M9, although its PD-path inputs approach from the
right. Its output points right and its inputs wrap back across the output column.
The official reference corroborates the functional convention; no reference
coordinates are required to correct it.

## Smallest cause-level amendment

`probe/m3/place.py:block_leaf_specs` currently adds `prec=((g,), loads)` to every
gate/load relation in a convergence arrangement. A mirrored right-path block gets
the intended right-to-left world order automatically. The shared sink block is not
mirrored, so this blanket local-left rule also forces its right-path gate to the
wrong side. `src/n2s/intent.py:converging_paths` already records unambiguous sink
A/B membership in `_r7_converge_sink`; `_face_glyphs` already orients actual glyphs
towards their actual readers. The missing piece is directional sink precedence.

Use a new explicit opt-in for this amendment, default off, enabled only on the
pilot's already validated A099 convergence path. The precise public argument name
is an implementation choice; record requested/effective status. Existing declared
convergence calls, R2, other R3/R7 calls and default metadata remain unchanged.

For a gate and its same-block loads inside the actual shared sink:

1. Require the gate and every affected load to have the same unique A or B side.
   Use actual gate-input roles from `gate_pins` and MOS gate roles to establish
   readers; an arbitrary cell pin is not evidence of a load. Ambiguous, mixed-side,
   unknown-reader or absent-side cases retain the existing rule and record why the
   amendment did not apply. Do not change group membership or source fields.
2. Desired world order for A is gate before loads (left to right). Desired world
   order for B is loads before gate (right to left). Convert this order to local
   leaf coordinates by reversing it exactly once when the block is in `a.mirror`.
3. Feed that tuple into the existing precedence mechanism, weights and LeafSpec
   cache key. Do not introduce coordinates, a new cost, a hand-selected column or
   extra candidate allowance. Non-sink gate precedences remain unchanged.
4. Keep `_face_glyphs` as the orientation mechanism after placement. Do not force a
   horizontal flip independently of actual gate/output positions. Preserve physical
   role mapping, source D/G/S/B and hierarchical ordered ports.

This is a placement-convention correction, not an electrical-verifier relaxation.
The separate charge-pump-only C/M source-letter check closes an existing A098
obligation and must also pass; shared PDK M/X compatibility must not be changed.

## Verification and one next pilot

Focused tests should cover A and B sink gates, mirrored and unmirrored leaves,
mixed/unknown load sides, non-sink gates, and a renamed equivalent source. Default
and explicit-off specs/cache keys must match prior bytes. Reused contexts must not
retain stale opt-in state. A small actual saved/readback test should establish that
the B gate points toward a leftward load with all physical terminals intact.

Then one fresh pilot03 with the same five pages and the same 1/64/180 per-page
allowance is sufficient. Preserve pilot01/02. Record actual proposal, attempts,
stop reason and effective amendment; do not call this best-of24. Require fresh
source/saved/native35/130, full attributes, exact source card letters, all physical
bulks/cap endpoints, ordered child boundaries, GND distinct from 0 and visibility.
Inspect actual pixels for a left-facing NOR on the PD input side of M9 and no new
functional interleaving or illegible text. Success is not implied by applying the rule.

## Mirror distance and presentation boundary

Do not silently promote this review into a new pair-compaction campaign. The long
mirror nets follow the existing whole-stage, one-band decomposition: each reference
belongs to an earlier path stage while its copy belongs to the common sink. Making
both pairs adjacent would require regrouping or a two-dimensional stage arrangement,
not the small gate-precedence correction above. Blindly adding a mirror constraint
inside one leaf cannot move a partner in another leaf and risks misleading evidence.

If the next actual drawing preserves the now coherent halves and fixes the NOR
reversal, it may be delivered as a source-faithful, functionally organized comparison
with the remaining mirror separation explicitly stated. Include a full overview and
separate PU/PD detail views, each retaining both endpoints of its mirror wire; detail
views must crop the same saved drawing and must not reassemble or relocate devices.
The overview is not a legibility certificate at reduced slide scale. Show the full
source-derived hierarchy and attributes, and label the compact official pair spacing
as a residual layout difference. Do not claim pixel/layout identity, every official
convention matched, or numerical model validation.

Root assigns one core owner for the bounded place/intent opt-in and tests;
`sc_bench_layout` retains runner/pilot/pixel ownership; the source/native owner retains
the supplemental source-letter closure. No broad campaign or template is authorized
by this review.
