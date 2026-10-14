# FE1 -> WP-K (owner of `src/n2s/pipeline.py`, `src/n2s/metrics.py`, `src/n2s/schema.py` behaviour)

Schema-3 fields that come from FE1's modules (`r3/FE1`), for `pipeline.evaluate(c, sch, ...)`:

| field (plan §2.4) | source |
|---|---|
| `attr_total`, `ref_total`, `ctx_total`, `tb_total` | `semantics.attr_total(c)`, `ref_total(c)`, `ctx_total(c)`, `tb_total(c)` (exact_attr N/A iff the first three sum to 0) |
| `attr_preserved`, `ref_preserved`, `ctx_preserved`, `tb_preserved`, `attr_mismatches` | totals minus the `A` / `R` / `C` / `tb` items of `semantics.attr_diff(c, drawn, {'devices': ..., 'nets': ...})` under the bound mapping; `attr_mismatches` = its first 5 tuples |
| `expr_total`, `expr_preserved` | `semantics.expr_items(c)`; preserved = total minus the `expr` items of `attr_diff` |
| `attr_precision`, `attr_recall` | `semantics.attr_prf(c, drawn, mapping)` |
| `attr_shown`, `attr_visible`, `text_collisions`, `own_violations`, `hidden_text`, `n_text_lines`, `legend_entries`, `text_block_area` | `display.visibility_report(c, scene)` with `scene = sch.meta['scene']` (FE1_to_WP-D.md) or `display.scene_from_drawio(xml)` |
| S==D inside `exact_attr` | `visibility_report(...)['sd_ok']` (its `VisibleTextMismatch` issues) |
| `visible_full` | `exact_full and visibility_report(...)['visible_ok']`, `None` when `exact_full is None` |

`visibility_report` takes the stored-data circuit D of the file; passing the reference N is equivalent whenever part A
holds (and when A fails, `exact_full` is already False).
