# Common-source display cleanup

The saved 5T result has its 10 px tail-bus jog straightened into one horizontal
bus at y=390. The middle T and junction dot, all external connections, device
geometry, and the original experiment file remain unchanged. `tail` and `vop`
are then named by the presentation stage.

`five_transistor_ota.display.drawio` was written by the production
`n2s.junctions.write_presentation` helper and independently read back. Its
semantic contract and full visibility certificate both pass. The accompanying
JSON records the original and final metrics and exact changed polyline. X=0 and
Lw=0 remain unchanged; bends decrease from 4 to 3; wire length remains 1240 px.
The PNG is a draw.io desktop export of that actual saved file.

The original is `results/round3_align_deepseek/artifacts/al_five_transistor_ota__anchor_v3__s0.drawio`.
This is a separate post-selection display result, not a new search result or a
replacement for the frozen benchmark geometry or score.

The deterministic cleanup only considers equal-model/equal-parameter MOS pairs
with the same physical source node and same-row source pins, existing pin-to-T
paths, and a jog no larger than 10 px. It preserves the extractor's complete
geometric connectivity partition. Extra anchors/branches, foreign wires,
symbol/text collisions, or oblique external wires cause conservative refusal.
Wire-net metadata never creates a connection. It does not attempt a general
router or mirror arbitrary wire trees.

Validation: `PYTHONPATH=src:. N2S_PROFILE=r3 python -m pytest -q tests/round3/test_wire_cleanup.py`
gave **8 passed**. These include the actual saved 5T positive and independent
collision/branch/text/metadata counterexamples. Production entry points write
separate `.display.drawio`, `.display.json`, and `.display.svg` sidecars. To
reproduce annotation-only behavior, use the annotation CLI's `--keep-route`.
