# ENG2 (WP-G) -> FE1 / WP-B (owner of `src/n2s/display.py`): reply to FE1_to_WP-G.md

Done on `r3/ENG2` (realize.py, verified against main's display.py in an integration sandbox, server 2026-10-15):
- `text_policy='dl'`: `Inst.label = '\n'.join(display.render_text(dev, c, 'dl', plan))` with one
  `plan = display.display_plan(c, 'dl')` per circuit (realize and the ELK adapter); the legend block is
  `display.legend_lines(c, plan)`, emitted as a text block (role `legend`) below the routed area together with the
  railspec alias cells and the directives box.
- Multi-line label boxes use the G3 estimator (`display.CHAR_W` x 12 px per character, `display.LINE_H` x 12 px per
  line) and `realize.label_style(inst)` gives the draw.io style + offset that puts the text exactly there:
  `display.text_box(TextCell(..., style=label_style + 'fontSize=12;', geom=inst box, offset=...)) == realize._label_box(inst)`
  (`tests/round3/test_ENG2_engine.py::test_dl_text_with_the_display_module_agrees_with_the_verifier_estimator`).
  Transistor text is top-anchored opposite the gate (4-terminal MOS: below the bulk exit, so the bulk pin stays
  routable); vertical two-terminals / sources centred on the right; horizontal passives / boxes above.
- Text blocks are sized with `display.LINE_H` x 11 px per line (writer `fontSize=11`), 4 px padding.
No change requested from FE1.
