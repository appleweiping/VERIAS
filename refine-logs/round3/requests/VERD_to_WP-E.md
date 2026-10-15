# VER-D (WP-D) -> WP-E (owner of `reverify.py`, `eda/*`, `cli.py`, `eco.py`)

What `reverify` can take from the file layer on branch `r3/VERD` (I7 §4.9 steps 1-5):

1. **Read** `drawio.read_drawio(text)`: decoding, wrappers (also nested ones), compressed files, pages, layers, parent
   chains; `sch.meta['mode']`, `sch.header` (provenance), `sch.meta['issues']` (step-2 lint found while reading:
   UnrecognizedElectricalCell, ExtraPageWithElectricalCells, HiddenVisibleMismatch / HiddenMismatchLegacy,
   UntypedText, FreeTextNearWire), `sch.meta['unrecognized_cells']` (id, shape, label: a part dropped from draw.io's
   library is named by its cell id, `test_I7_device_added_in_the_editor_is_named_by_reverification`),
   `sch.meta['free_text']`, `sch.meta['scene']` (display.Scene for S == D and V).
2. **Re-netlist** `extract.extract(sch, naming='r3')`: devices named by their visible line 1, attributes from the stored
   layer (n2s_p_<k> raw, evaluated in the header scope of the directives box), every source net name back, K lines and
   cards from the directives box; `ext.meta['issues']` = reader issues + extraction lint (LabelConflict,
   NetNameConflict, NetNameSplit, DanglingWireEnd, UnattachedPin, DuplicateInstance, KindSymbolMismatch,
   ImpliedBulkUnresolved, StaleValue, ParamUnparseable, VisibleTextMismatch of the directives box);
   `ext.meta['visible_text']` / `ext.meta['cells']` for VisibleTextMismatch(dev, shown, expected) with
   `display.text_matches`.
   An Edit-Data change of `n2s_p_value` is carried into the re-netlisted device (`params['value']`), so the typed diff
   reports it (`test_I7_value_changed_in_edit_data_is_caught`: 'R2' and '5k' in the issues); a label typed by hand
   ('R2&nbsp;5k') arrives as the visible line 'R2 5k' and fails `display.text_matches`
   (`test_I7_value_typed_into_the_label_is_caught`); a stale label against changed data
   (`test_I7_stale_visible_text_is_flagged`) likewise. A renamed control source keeps `refs['ctrl']` (str IR: also
   `params['ctrl']`) = the stored `n2s_ref_ctrl`, so `semantics.ref_problems` on the re-netlist finds the dangling F1
   reference.
3. **Explicit label conflict** (`test_I7_explicit_label_conflict_is_a_hard_error`): a typed `n2s=netlabel` cell 'vout'
   on the vin wire gives `LabelConflict` (ref = the extracted net, detail lists both names) in `ext.meta['issues']`;
   reverify makes it an error.
4. The directives box is read by an interim parser (`extract.parse_directive_lines`); when WP-A's front end can parse a
   card block with its own ledger, `extract` will call it instead (request to WP-A).
