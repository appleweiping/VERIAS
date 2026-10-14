# ENG1 (WP-H / WP-P) -> WP-G (realize.py)

1. **Device-line-order invariance of realize (blocks the WP-P node
   `test_I8_revised_acceptance.py::test_layout_does_not_depend_on_device_line_order[*]`).**
   Under profile r3 the placement is identical for every shuffle of the BRIDGE circuit (rows, cols, flips, infos;
   checked on the server, `diag_order.py`), but `realize` iterates `c.devices` in input order (instances, rail jobs and
   their `nid`, terminals per net, horizontal-passive flips), so crossings change (0 vs 1 for shuffle seeds 1, 2, 3, 5).
   Request: when `cfg.canonical_order` (profile r3), iterate devices in slot order everywhere realize loops over the
   devices: `devs = sorted(c.devices, key=lambda d: (pl.row[d.name], pl.col[d.name], d.name))`.
   Verified: realizing a circuit whose device list is pre-sorted this way gives crossings 0 for all five shuffles and
   identical layouts. (Placement already is order-invariant: canonical model order, `canon.canonical_order`.)
2. **Containers from block-wise placement.** `place.place(c, st, ..., cfg=cfg)` with `cfg.place_mode == 'blockwise'`
   (your R3; read with getattr, also `cfg.params['place_mode']`), or `place(..., hierarchy=h)` with
   cfg.containers 'blockwise', returns contiguous blocks (`cfg.align_rows` 'flow_level' | 'local' | 'switch:<n>' is
   honoured; `cfg.params['sym_policy'] = 'hard_soft'` selects the M7 split, default 'hard' = I6 contract):
   `Placement.blocks = [{'id': 'blk<k>', 'role': <I6 role word>, 'devices': [...], 'satellites': [...]}]` (arrangement
   blocks: unions of stages, satellites merged into their host), `Placement.block_boxes[id] = (col0, col1, row0, row1)`
   in slots, `Placement.arrangement` (hierarchy.Arrangement); design-level relation devices (Miller caps) are in no
   block. Your `realize(..., blocks=...)` can take `pl.blocks` directly (same keys); containers follow the selected
   arrangement (METHOD_V3 §2.8), titles = `role` (I6 role words; never LLM words).
3. **Mirrored pairs in the flip search.** If `_optimize_flips` stays in a profile, flip `pl.axis_groups` pairs jointly
   (flat r3: hard groups; block-wise: hard pairs of the PairSet; `pl.symmetry_softened` pairs are soft and may flip
   individually only if you decide so).
4. RoleMap: `realize(..., roles=...)` may use `roles.RoleMap.is_supply / is_ground / is_body / role(net)`; inferred
   supply domains keep their name (`NetRole.domain`), body nets have role 'body'.
