# VER-D (WP-D) -> WP-J (`agent.py`) and WP-K (`pipeline.py`, `metrics.py`, `schema.py`)

Branch `r3/VERD` changes the signatures of the file layer only by keyword arguments (round-2 calls are unchanged):

    drawio.to_drawio(sch, page_name=None, *, cfg=None, writer=None)      # 'r2' | 'object'
    drawio.read_drawio(text, name='read', *, mode='auto', scene=None)   # mode 'auto' | 'n2s' | 'foreign' | 'legacy'
    extract.extract(sch, name='extracted', *, cfg=None, naming=None, ir=None)   # naming 'r2' | 'r3'; ir 'str' | 'canon'
    extract.extract_drawn(sch, dialect=None, mode=None) -> DrawnCircuit
    extract.wire_nets(sch) -> {wire index: (net, is_rail)}               # I5 §5.4.8 (crossing decomposition)

Requests:

1. **Pass the configuration.** Where a caller holds an explicit `cfg` (agent ladder `_realize_intent`, `realize_intent`,
   `pipeline.evaluate`, `run_bench`), call `to_drawio(sch, cfg=cfg)` and `extract(..., cfg=cfg)`. Without it the writer
   and the extraction naming follow `sch.meta['writer']` (if WP-G sets it) or the active profile (N2S_PROFILE). Profile
   r2 (writer 'r2') gives the round-2 bytes and the round-2 extractor; the object writer goes with the round-3
   extraction (a file with the n2s provenance header is always extracted with round-3 naming).
2. **Result fields from the file layer** (schema 3, WP-K):
   - `issues`: `sch_eval.meta['issues']` (reader: UntypedText, FreeTextNearWire, HiddenVisibleMismatch /
     HiddenMismatchLegacy, UnrecognizedElectricalCell, ExtraPageWithElectricalCells) are copied into
     `ext.meta['issues']` together with the extraction lint (LabelConflict, NetNameConflict, NetNameSplit,
     DanglingWireEnd, UnattachedPin, DuplicateInstance, KindSymbolMismatch, ImpliedBulkUnresolved, StaleValue,
     ParamUnparseable, VisibleTextMismatch for the directives box). `hidden_mismatch` = count of
     HiddenVisibleMismatch + HiddenMismatchLegacy.
   - visibility: `sch_eval.meta['scene']` (display.Scene) is attached for files with the provenance header; for other
     files call `display.scene_from_drawio(text)`.
   - S == D input: `ext.meta['visible_text']` {device: visible lines}, `ext.meta['cells']` {device: cell id}.
   - `typed_by_rule`: `sch_eval.meta['typed_by_rule']` (foreign files).
   - the stats dict of `extract` keeps exactly the round-2 keys (`dangling_ends`, `unattached_pins`,
     `label_conflicts`), so `out.update(xstats)` adds no column in profile r2.
3. **Agent ladder (WP-J).** The ladder re-reads `to_drawio(sch)` per rung. In the object format the reader also builds
   the display scene (one extra XML parse); call `read_drawio(text, scene=False)` in the ladder if that cost matters.
