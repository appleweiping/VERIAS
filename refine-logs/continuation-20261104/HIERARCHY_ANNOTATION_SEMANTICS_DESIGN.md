# A103: actual per-page annotation semantics in hierarchy verification

2026-11-04. Frozen bounded Astra design approved by root. Same-family/provisional.
No source, layout, candidate search or native-format change is authorized here.

## Demonstrated gap

`continuation/charge-pump-independent-final-01/ANNOTATION_IDENTITY_PROBE.json`
records an actual saved top/netname_17 visible label changed from VPULSED to
WRONGNODE while its n2s_annot_net remains VPULSED. The charge-pump helper passed
despite the false visible node name. Standalone public reverify correctly rejects
the same actual page with NetAnnotationMismatch. Physical/native topology did
not change, so those gates cannot substitute for annotation identity.

Shared `hierarchy_render.verify_hierarchy_drawio` evaluates each isolated actual
page and checks physical fidelity, but does not include reverify's annotation
semantics. Correct this shared entry point, not a case-specific label assertion.

## Minimal implementation contract

Inside the existing saved-page loop, retain one `page_xml` containing the exact
isolated actual diagram and the same `local_source = _page_circuit(view)` Circuit
used for the existing page evaluation. Determine the count of actual XML cells
marked `n2s_annot="net"`, before filtering by nonempty text or valid geometry.
Do not use a producer count, a cached selection certificate or a list of expected
node names as the observed count.

For a page with at least one such cell:

1. Call the existing public `reverify(page_xml, source=local_source, fmt="drawio")`.
   Pass the already parsed Circuit object, including its actual local dialect,
   explicit alias map and source-ground authority. Do not reparse serialized
   source with defaults, manufacture a formal header, or flatten the child source
   into its parent. Each page retains its own source instance namespace.
2. Require the full returned `verified` to be true **and** require
   `lint.net_annotations.n == lint.net_annotations.checked == actual_typed_count`.
   A missing count, skipped typed annotation, exception or undecided result fails
   this axis. Missing/invalid geometry and blank/whitespace-only text therefore
   cannot silently disappear from validation. Duplicate XML identity/markers must
   not reduce the observed count to make this equality pass.
3. Add a per-page annotation-semantic result with actual count, checked count,
   status, issue codes/details and exception information if any. The visible
   label and actual wire geometry remain authoritative. n2s_annot_net is not a
   replacement for the label, and stored wire-name metadata is not proof of the
   net beside the text. The existing reverify check resolves actual geometry and
   source-pinned correspondence.
4. AND this outcome with the existing page certificate before hierarchical
   composition. A failed page must keep the bundle verified=false even when
   native composition, full attributes and every physical pin still pass. Keep
   these distinct successful axes in the report; do not launder the false label
   through an unchanged native file.

Pages with zero typed net annotations remain not-applicable for this new axis
(or retain their previous record shape). Keep existing structural/visibility
checks. This amendment does not require every optional node annotation to exist,
nor does it make navigation titles or arbitrary commentary into electrical labels.
The producer's separate mandatory gate-output naming rule remains in force.

Use the complete existing public reverify result, as approved by root. Do not
filter away unrelated errors to obtain an annotation pass. If a legitimate page
reveals a different existing reverify issue, preserve the actual failure and report
it; do not weaken the shared check or silently substitute source connectivity.

## Controls and bounded replay

Required actual/focused controls:

- Current correct five-page charge-pump artifact passes with every actual typed
  annotation counted and checked; source/geometry/native bytes stay unchanged.
- The demonstrated visible WRONGNODE mutation is rejected with the old metadata
  and the unchanged correct native bundle still present.
- A child-page wrong name is checked against that child's local source, not a
  same-spelled parent net. Moving a typed label to a foreign net, beyond every
  wire, or beside two different nets is rejected by the existing semantic codes.
- Blank text, whitespace-only text and missing/invalid annotation geometry fail
  even when the low-level checker would otherwise skip their cells.
- Correct Spectre-origin GND remains distinct from 0; explicitly parsed standard
  SPICE ground aliases retain their legitimate interpretation. No new ground
  heuristic is introduced. Source case sensitivity must not be bypassed by
  inferring label aliases from spelling.
- No-annotation pages retain their old structural behavior, and ordinary
  non-electrical navigation text is not accidentally counted as a node annotation.

Read-only reverify the current saved SC32, SC76, clockgen28 and charge-pump35
hierarchies using their already bound source contexts. This is a verification
replay, not a new layout/search run. Retain old receipts and bind the new verifier
version plus actual source/document hashes. No universal claim is justified until
the current exact artifacts pass this shared semantic axis as well as their other
required gates.

The previous Astra pixel acceptance remains a layout review only. It does not
excuse this demonstrated semantic false pass; final delivery needs the corrected
shared-check result and the separate A102 invocation-letter audit.

## A103 completion: source-dialect case semantics

The later real fixture `continuation/annotation-case-diagnostic-03/REPORT.json`
uses an actual parsed Spectre source/view. Correct `internal` and wrong `INTERNAL`
both passed. The existing annotation comparison and its pinned graph's device
identity labels call `_fold` without a dialect, silently using SPICE semantics.
This is an A103 contract defect, not a new layout or language feature.

Use one effective comparison dialect: the supplied source Circuit's dialect takes
precedence; when absent, use the actual extracted Circuit's dialect; only when
neither supplies one retain the historical SPICE default. Pass that same dialect
explicitly to `_fold` for both the visible/source annotation comparison and the
device identity nodes/labels of both graphs inside `_pinned_net_mapping`. A source
Spectre identity must not be folded according to a default-SPICE drawing header.
Keep actual net graph identities intact; do not introduce another net alias pass
or normalize model/parameter tokens. Do not globally change `_fold`'s default or
expand this amendment to unrelated reverify identity/diff code without evidence.

When a source is supplied but the pinned correspondence is unavailable, reject
the annotation's source-name assertion explicitly; do not fall back to the drawn
name as substitute source evidence. With no source, actual-dialect lint may still
operate, but it cannot create a source-verified certificate.

Retain the pre-fix actual checkpoint. Test the real Spectre fixture unchanged:
`internal` passes and `INTERNAL` fails. Under explicit standard SPICE semantics,
the two spellings remain equivalent. A focused pinned-mapping test must keep
case-distinct Spectre device identities such as R/r separate, reject their wrong
binding, and preserve SPICE's equivalent-case matching. Source-dialect precedence
over an actual/default-SPICE header and the no-source/default fallback need small
tests. Re-run the already bounded A103 controls and correct artifact checks; no
layout regeneration or new numerical campaign is needed.
