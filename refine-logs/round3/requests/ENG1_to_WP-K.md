# ENG1 (WP-H / WP-P) -> WP-K (pipeline.py, metrics.py, run_bench.py)

1. **generate() under profile r3 with containers** (needed by the WP-G/WP-H nodes
   `test_I6_review2_contract.py::test_containers_are_disjoint_and_hold_only_their_members`,
   `::test_boundary_ports_bind_every_crossing_net`, `test_I6_hierarchy_recognition.py::test_drawio_output_carries_functional_containers`,
   `test_I6_final_contract.py::test_emitted_containers_are_expanded_and_read_back`):
   ```python
   cfg = cfg or EngineConfig.from_env()
   st = recognize(c, cfg=cfg)
   h = build_hierarchy(c, st) if cfg.containers != "off" and cfg.recognizer == "r3" else None
   pl = place(c, st, plan=plan, time_limit=..., seed=..., cfg=cfg, hierarchy=h, cache=cache)
   sch = realize(c, pl, st, ..., blocks=pl.blocks or None, hierarchy=h, roles=st.roles)
   ```
   (`place(..., hierarchy=h)` returns contiguous blocks, `pl.blocks` / `pl.block_boxes`. With WP-F's
   `EngineConfig.place_mode == 'blockwise'` (R3 on r3/ENG2) `place(c, st, cfg=cfg)` is block-wise even without
   `hierarchy` (it builds the hierarchy itself); `place_mode 'flat'` keeps the I6 flat placer.)
2. **evaluate**: `quotient_ok = containers.quotient_check(sch_read, c, pl or h)['ok']`, `view_ok =
   containers.view_check(sch_read, c)['ok']`, `transit_crossings`, plus the Placement record fields
   (`sym_relaxed = pl.relaxed`, `budget_exhausted`, `place_det = pl.det_time`, `n_solves`, `fallbacks`,
   `len(symmetry_enforced / softened / dropped)`, `time_capped`, `n_blocks = len(pl.blocks)`) and the recognizer fields
   (`banks = len(st.banks)`, `uncertain_pairing = sum(x['uncertain_pairing'] for x in st.composites)`,
   `ambiguous_rails = sum(1 for r in st.net_roles.values() if r.alternatives)`, `roles_mode = st.roles.mode`).
3. **classify_port** takes `(net, c=None, cfg=None)`; pass the circuit where available so flattened / generated nets
   (`c.net_origin`) are excluded under r3. Profile r2 keeps the round-2 regex (byte-identical rows).
4. **Profile gate.** The WP-H / WP-P acceptance rows are green under `N2S_PROFILE=r3` (profile r2, the default until
   the 10-27 flip, keeps round 2 bit-identical: r2 smoke 36/36 artifacts + 24/24 rows identical on r3/ENG1).
