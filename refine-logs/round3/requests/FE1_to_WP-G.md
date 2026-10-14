# FE1 -> WP-G (owner of `src/n2s/realize.py`, `src/n2s/symbols.py`, `src/n2s/render.py`)

For `text_policy == 'dl'` (profile r3; r2 keeps name-only labels):

1. **Text.** `Inst.label` = `"\n".join(display.render_text(dev, c, 'dl', plan))` with one
   `plan = display.display_plan(c, 'dl')` per circuit; the legend block = `display.legend_lines(c, plan)` (one
   `(kind, model)` line per group plus the footer `values: SPICE units (m = 1e-3, Meg = 1e6)`), placed as a text block
   outside the routing grid (I1 §4.9). Lines are already packed to <= 16 characters.
2. **Boxes.** Size multi-line label boxes with the same estimator the verifier uses, so G4/G5 agree with the layout:
   `display.line_boxes(display.TextCell(id, lines=..., geom=(x, y, w, h)), style_dict)` (width = chars x 0.6 x font
   size, height = lines x 1.2 x font size, draw.io label rules). Constants: `display.CHAR_W`, `display.LINE_H`,
   `display.DEFAULT_FONT_PX`, thresholds `OWN_MAX_PX = 40`, `OWN_MARGIN_PX = 4`, `COLLISION_TOL_PX = 1`.
3. **Evidence.** `tests/round3/test_FE1_display.py::test_round2_drawing_shows_no_values_and_patched_labels_verify_visibly`
   puts `render_text` labels into the round-2 rules drawings of the divider and the I7 divider+MOS deck: S==D holds and
   every attribute passes G1-G6 on the real geometry (server, 2026-10-14).
