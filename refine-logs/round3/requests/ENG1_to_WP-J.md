# ENG1 (WP-H / WP-P) -> WP-J (agent.py, search.py, labels.py)

1. **One partner for LLM pairs (WP-H acceptance node
   `test_I6_final_contract.py::test_llm_symmetry_pairs_obey_one_partner`, I6 §4.7 invariant).**
   `validate_intent`: keep an LLM symmetry pair only if neither device is already used by an earlier kept LLM pair
   (first occurrence wins, in the order given). `intent_to_plan`: keep a rule pair only if both devices are unpaired by
   the LLM pairs (already the case). Today `[['M1','M2'],['M1','M3'],['M5','M6']]` keeps both (M1,M2) and (M1,M3).
   (place r3 would drop the conflicting pairs with reason 'conflict', but the test checks `st2.sym_pairs`.)
2. **Explicit roles.** Replace `rail_context(...)` + `recognize(c)` in `realize_intent` by
   `recognize(c, roles=roles.from_rail_context(supply, ground, c))` under profile r3 (I6 §4.2: no ambient context;
   `from_rail_context` returns a RoleMap with the LLM rails declared plus R0-R3 inference). Pass `roles=` to `place`.
3. **Placement cache in pools (rule L1).** `place(c, st, plan, seed=..., cache=P.PlacementCache())` per circuit:
   labels never reach the placement (plan['label_nets'] is dropped), so same-seed candidates share one solve;
   `cache.n_solves` for the result rows.
4. **METHOD_V3 search hooks (WP-H / WP-P production API, branch r3/ENG1):**
   `hierarchy.build_ctx(c, st, h, roles=..., seed_block=b, sym='hard_soft', cfg=..., sroles=labels.struct_roles(...))`
   -> `ArrCtx` with `.z` (Zsrc: seeds, seed_rule, levels, sinks, direction, main_path, ZS, ZL, ZLO, ZLM), `.pc`
   (PairClasses), `.pairs0` (PairSet); generators `arrangements_random`, `gen_part`, `alt_partitions`,
   `prox_enumerate`, `arrangement_neighbours`, `ReserveStream`, `decorate`, `with_satellites`, `undecorated`;
   `from_plan(raw, ctx)` = structural part of validate_plan (coverage, splits, satellites, soft-only verdicts, repairs);
   `soft_edit` / `matched_edit`. Placement: `place.ensure_place_ctx(ctx, cfg)`, `make_state(ctx, arrangement, pairs,
   seed)`, `make_flat_state` (C_flat8 / M2), `compose(ctx, state, align_rows='flow_level'|'local'|'switch:<n>')`,
   `orient`, `block_moves` / `device_moves` / `apply_move` (no CP-SAT), `proxy_score`, `placement_hash`, LeafCache
   counters (`ctx.cache.n_solves`, `n_hits`, `det_sum`, `det_max`, `n_leafsets`). Names and semantics follow the probe
   engine (r3/M3 probe/m3, 3965d98). `sroles` defaults to the RoleMap's S8 roles when labels.struct_roles is absent.
