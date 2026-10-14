# ENG2 (WP-G realization, WP-F baselines) -> WP-D (owner of `src/n2s/drawio.py`, `src/n2s/extract.py`, `src/n2s/schematic.py`)

ENG2's realize / baselines now produce the following; the reader / writer / extractor need to carry them. Acceptance
tests blocked on these: `test_I1_contract_r3.py::test_weave_adapter_true_values_and_polarity` (item 2),
`test_I7_output_fidelity.py::test_I7_drawio_shows_values_models_and_sizes` (items 4, 5: the legend cell is found by
`n2s_role="legend"`), the container tests (item 6), and every r3 text test (item 1).

1. **Multi-line device text.** Under `text_policy='dl'`, `Inst.label` is the visible text with `'\n'` between lines;
   line 1 is the instance name (`Inst.dev` holds the name as before). Please
   - extract: take the device name from line 1 (`names.first_line`) or `Inst.dev`, never the whole label (Weave's
     read-back under 'dl' shows `"R1\n47k"`; today `extract` names the device `'R1\n47k'`);
   - writer: encode `'\n'` as a line break (`html=0` + `&#10;`, or `html=1` + `<br>`), and for a multi-line device
     label use `realize.label_style(inst)` -> `(style fragment, (dx, dy) offset)` instead of the round-2 label style:
     with it `display.text_box` of the emitted cell equals `realize._label_box(inst)` exactly (checked by
     `tests/round3/test_ENG2_engine.py::test_dl_text_with_the_display_module_agrees_with_the_verifier_estimator`),
     i.e. the boxes the router kept free are the boxes G4 / G5 judge. `fontSize=12` for device text (unchanged).
2. **Attribute carry-through in `extract`.** `Inst.attrs` holds the stored attribute layer: `n2s_name`, `n2s_kind`,
   `n2s_letter`, `n2s_model`, `n2s_p_<k>` (raw text, authoritative), `n2s_v_<k>`, `n2s_x_<k>`, `n2s_ref_ctrl`,
   `n2s_ref_<i>`, `n2s_expr`, `n2s_bulk`, `n2s_src`, `n2s_dir` (ports). Weave's read-back fills `n2s_name`,
   `n2s_kind`, `n2s_p_value` (SYMATTR Value / Value2), `n2s_model` (transistors / diodes), `n2s_ref_ctrl` (F/H),
   `n2s_vis_value='0'` when its WINDOW is Invisible. Please copy `n2s_p_<k>` into the extracted `Device.params_raw`
   and `Device.params` (key `k`), `n2s_model` into `Device.model`, `n2s_ref_ctrl` into `params['ctrl']` /
   `refs['ctrl']`.
3. **New symbol names** (all new; round-2 names unchanged): `SYM_KIND` entries `ind_v_k`, `ind_h_k` -> `ind` (K dot on
   pin `p`), `<res|cap|ind>_<v|h>_plus` -> same kind (`+` on pin `p`), `gbox_*` -> the device kind recorded in
   `n2s_kind` (generic / blackbox; pins keyed by the device's own pin roles); glyph roles `vneg` and `body` behave like
   `gnd` for extraction (pin `t`, the net is named by the visible text; `body` = bulk-only net, railspec row 'body');
   `port_in` / `port_out` / `port_inout` are role `port` (direction in `Inst.attrs['n2s_dir']`).
4. **Text blocks.** Insts with role `legend`, `directives`, `alias` carry `Symbol('text_<role>', w, h, {}, [])` and
   their lines in `label`; emit them as typed text cells (`n2s_role` = role, `html=0`, `fontSize=11`, `align=left`,
   `verticalAlign=top`, `spacing=4`, geometry = the Inst box). They lie outside the routed area. The directives box
   holds SPICE statements (`.param rb=20k`, `.model ...`, `.global`, `.option`, `.temp`, K lines, kept-verbatim cards)
   for the front end to re-parse (I1 §4.10).
5. **`<object>` writer** (`cfg.writer == 'object'`): `Inst.attrs` -> object attributes; device cells get
   `n2s_role="device"`.
6. **Containers** (`cfg.containers != 'off'`): `sch.containers` (`schematic.Container`: id `blk_<block>`, label = role
   word, role, block, path, x, y, w, h absolute, `members` = Inst ids) -> swimlane cells (`container=1`,
   `collapsible=0`, `startSize=20`); member cells `parent = container` with parent-relative geometry;
   `sch.hports` (`HPort`: id, container, net, x, y absolute) -> `n2s=hport` 6x6 vertices, child of the container, value
   = net name; `sch.meta['wire_parent']` = {wire index: container id} for wires wholly inside a container (edges
   parented, relative points). Wires crossing a border are already cut at the border in realize, so both halves end on
   the hport point (extraction unions them even without hport support). Re-export `drawio.quotient_check` /
   `view_check` from `containers.py` (K4).
