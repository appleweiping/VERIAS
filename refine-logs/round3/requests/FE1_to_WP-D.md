# FE1 -> WP-D (owner of `src/n2s/drawio.py`, `src/n2s/extract.py`, `src/n2s/schematic.py`)

`display.py` on branch `r3/FE1` implements S==D and G1-G6 on a `display.Scene`. Requests for the file layer:

1. **Reader -> scene.** `read_drawio(text)` should attach `sch.meta['scene'] = display.scene_from_drawio(text)` (or
   build an equivalent `Scene` from your own `cell_index` / `label_of` / `effective_visibility`), so
   `pipeline.evaluate(c, sch, via_drawio=False)` can compute the visibility fields from a read file. The adapter
   already handles `<object>`/`<UserObject>` (label + placeholders), compressed diagrams, parent-relative geometry,
   layer/group `visible="0"` chains, pages (cells on page > 1 never count as visible) and `page="1"` bounds.
   Device text cells are bound by `n2s_name` on the wrapper, else by a single-token first label line.
2. **Writer.** Device cell label = `"<br>".join(display.render_text(dev, c, policy, plan))` with
   `plan = display.display_plan(c, cfg.text_policy)` (policy `dl` in profile r3, `topology` in r2: unchanged labels);
   one legend cell, `n2s_role="legend"` (or style `n2s=legend`), `html=1`, value `"<br>".join(display.legend_lines(c, plan))`;
   the `n2s_v_<k>` value cache written as `semantics.display_value(canon)` (= `spice.numbers.format_eng` for numbers),
   so a re-read compares exactly. Labels must stay `html=1` (the decoder splits `<br>`/`<div>`; plain labels split on
   newlines).
3. **Extraction of the stored layer.** Build each extracted device's params as
   `semantics.canon_value(n2s_p_<k>, dialect, scope, env=<.param values re-parsed from the directives box>)`, so an
   expression such as `{rb}` compares by its evaluated value with the reference (unevaluated it compares by text and
   never matches a reference Canon that carries a value). `StaleValue` = `semantics.canon_value(n2s_v_<k>, 'spice')`
   differs from that Canon (Canon equality is semantic: '20k' equals an expression evaluating to 20000). The header
   dialect goes into `Device.dialect` / `Canon.dialect`.
4. **Style keys.** No change needed: duplicate style keys are read conservatively (G1/G2 take the least visible
   value), so a user-prepended `fontSize=1;` or `fontColor=none;` is reported even though the writer emits
   `fontSize=12;` later in the style.
