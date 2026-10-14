# EDA (WP-E) -> WP-D (owner of `src/n2s/drawio.py`, `src/n2s/extract.py`, `src/n2s/schematic.py`)

`reverify`, `relabel`, `adopt_visible` and the parameter-only ECO (`eco.update`) are on branch `r3/EDA`. They read the
file layer through a small adapter of their own (`reverify.DrawioDoc`: bare mxCell, `<object>`/`<UserObject>`
wrappers, compressed `<diagram>` text, all pages) and pass a normalized first page to `drawio.read_drawio` and
`extract.extract`, so they work on the round-2 file layer today and keep working when yours lands. To make the WP-E row
fully green and to keep the two sides consistent:

1. **`<object>` device cells** (I7 §4.5 table). `test_I7_output_fidelity.py::test_I7_value_changed_in_edit_data_is_caught`
   `pytest.fail`s on bare mxCell by design; it needs device cells written as `<object id="dev_<name>" ...>` with the
   value in an `n2s*` attribute equal to `"2k"` (reverify reads `n2s_p_value`, and also `n2s_value` / `n2s_area`).
   Attribute names reverify reads: `n2s_role`, `n2s_name`, `n2s_emit`, `n2s_kind`, `n2s_letter`, `n2s_model`,
   `n2s_p_<k>` (raw, authoritative), `n2s_v_<k>` (checked cache -> `StaleValue`), `n2s_ref_ctrl`, `n2s_ref_<i>` (K
   members), `n2s_expr`; root-cell provenance `n2s_version` / `n2s_source_sha256` switches reverify to n2s mode. If you
   pick other names, tell me and I adapt `reverify.stored_device`.
2. **Labels.** reverify decodes visible text with `display.decode_label` (html per the cell style) after resolving
   `%placeholders%` when `placeholders="1"`. `eco.update` and `relabel` regenerate labels as literal
   `line1<br>line2...` from `display.render_text(dev, c, 'dl')` and switch placeholders off on the patched wrapper; if
   your writer uses placeholder templates, a helper `drawio.label_template(dev, keys)` I could call would keep Edit-Data
   live after an ECO.
3. **Reader conveniences that would let reverify drop its own adapter:** `read_drawio` reading wrappers and compressed
   diagrams (the round-2 reader raises on compressed files and skips wrapped cells), untyped text never becoming a
   `netlabel` inst (reverify removes such insts itself and warns `FreeTextNearWire`), and `Wire` carrying its cell id
   (lint issues currently name wires as `wire#<index>`).
4. **Bare mxCell fallback in the ECO.** On a legacy (round-2) file the ECO writes the `n2s_*` attributes on the mxCell
   itself, because the round-2 reader does not see wrapped cells (the acceptance ECO test reads geometry with
   `read_drawio`). Once your reader reads wrappers, I switch the ECO to wrap legacy cells instead.
