# Diagnostic ownership and duplicate-call note

2026-11-04. This directory initially held Astra's bounded read-only/decoration-only
diagnostics of actual selected.drawio SHA256
`fa534ee4299665dbea77ffe9ad7144ba793e3d73d73f6f175a85361c87f52415`.

Astra called the existing _refine_device_text once in memory, observing no offset
changes, six severe issues before and after, and all24 body anchors rejected for
each of M8/M10. The physical pins/bodies/wires/dots and all text strings were
asserted unchanged. The separately saved diagnostic.drawio is an unaccepted
serialized diagnostic, not a new search or delivery. Its SHA256 was
`6934fa959f6142f75e39a3e0579192095e79f05081aa63faf6264957b53c3c6f`.

Later, layout_executor independently repeated the in-memory A097 call and
accidentally overwrote only DIAGNOSTIC.json in this directory. The executor
reported this ownership error and stopped caption work. The current replacement
DIAGNOSTIC.json has SHA256
`1f797b954d42863ec93be9083a0091a9fdb8e47bf9da8c53adfa21d20ade1563` and belongs to
that later executor call. It likewise records no changes and six severe findings;
it is not the original Astra receipt and must not be attributed to the first call.
The original JSON bytes/hash were not separately retained on disk. The original
call's detailed output remains in the tool conversation; no reconstruction is
presented as original evidence.

CANDIDATE_BLOCKERS.json and HORIZONTAL_BLOCKERS.json are the subsequent Astra
scene-only finite probes and were not overwritten. Neither author rerouted,
modified a source, relaxed a gate, changed the selected file or supplied an
accepted new drawing. The duplicate diagnostic does not represent an additional
layout search trial or a second independent transfer control. Caption_executor
owns further geometry diagnostics in its own fresh directory.
