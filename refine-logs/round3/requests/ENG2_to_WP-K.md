# ENG2 (WP-F / WP-G) -> WP-K (owner of `src/n2s/pipeline.py`, `src/n2s/metrics.py`, `scripts/run_bench.py`)

Three WP-F acceptance tests are joint with WP-K and stay red until these land; ENG2's side is on `r3/ENG2`.

1. **`pipeline.generate` composes placer x router x representation** (`test_I5_component_attribution.py::test_placement_routing_and_representation_are_composable`,
   I5 §5.6). Requested signature and body (round-2 call path unchanged when the defaults are used):
   ```python
   def generate(c, plan=None, time_limit=10.0, seed=0, use_symmetry=True, use_rows=True, label_nets=(), route_kw=None,
                *, placer="anchor", router=None, representation=None, labels=None, cfg=None):
       from .config import EngineConfig
       from .placers import PLACERS
       cfg = EngineConfig.active(cfg)
       st = recognize(c)
       if placer == "anchor" and cfg.profile == "r2":      # the round-2 call, byte-identical (R-3)
           pl = place(c, st, plan=plan, time_limit=time_limit, seed=seed, use_symmetry=use_symmetry, use_rows=use_rows)
       else:
           pl = PLACERS[placer](c, st, seed=seed, cfg=cfg) if placer != "anchor" else PLACERS["anchor"](c, st, seed=seed, cfg=cfg, plan=plan)
       lnets = set(label_nets) | set(labels or ()) | set((plan or {}).get("label_nets") or []) | set(getattr(pl, "auto_labels", set()))
       h = build_hierarchy(c, st) if cfg.containers != "off" else None      # WP-H; containers need it (I6 §4.13)
       sch = realize(c, pl, st, label_nets=lnets, route_kw=route_kw, router=router, representation=representation,
                     cfg=cfg, hierarchy=h)
       ...
   ```
   `realize` accepts `router=` (registry name, `routers.ROUTERS`), `representation=` (`config.Repr`), `cfg=`,
   `blocks=[{'id','role','label','devices'}]` or `hierarchy=` (containers), and returns `sch.meta['route_stats']`,
   `['router']`, `['g_nr']`, `['containers_skipped']` (when the boxes are not disjoint), `['wire_parent']`, `['n_hports']`.
   The containers tests (`test_I6_review2_contract.py::test_containers_*`, `::test_boundary_ports_*`,
   `test_I6_final_contract.py::test_emitted_containers_are_expanded_and_read_back`) call `generate(c, time_limit=...)`:
   under `cfg.containers != 'off'` generate must build the hierarchy and pass it (and WP-P's block-wise placement).

2. **`metrics` re-exports `contact_audit`** (plan §2.5 #20; `test_I5_final_contract.py::test_contact_audit_counts_contacts_between_different_nets`):
   `from .contacts import contact_audit  # noqa: F401` in `metrics.py` (and in `__all__` if it has one).
   `contacts.contact_audit(sch, c=None, origin=None)` returns `{t_contact, pin_touch, overlap, pin_coincide,
   netless_wires, by_origin}`.

3. **`readability()` crossing decomposition** (`test_I5_component_attribution.py::test_crossing_counter_decomposes_rail_crossings_and_resolves_netless_wires`,
   I5 §5.4.8): add `crossings_diffnet`, `crossings_same_net`, `crossings_rail`, `netless_wires` (nets resolved
   geometrically with WP-D's `extract.wire_nets`, so Weave's net-less wires count).

4. **Result rows / evaluate.** Please carry, when present, `sch.meta['route_stats']` (scalars as `route_*`),
   `sch.meta['router']`, `sch.meta['g_nr']` (METHOD_V3 J' = J + G_nr), `sch.meta['dir_mirrored']`
   (`realize.normalize`), `sch.meta['fidelity']` (slot mappings / elk_ia: tau_x, tau_y), and for external routers the
   contact audit (`contact_t`, `contact_pin`, `contact_overlap`). `scripts/run_factorial.py` (ENG2) already writes these
   per row; `analyze_factorial.py` reads them.

5. **Weave rows.** `baselines.weave.run(c, mode=...)` now defaults to `mode='polarity_safe'` (true values, NMOS/PMOS
   model names, no ground merging, never a fabricated controlling source). `run_bench`'s `weave` method keeps working;
   add `weave@true` (mode `'true'`) for E0 and record `info['survival']` (per-key attribute survival) and
   `info['safe_mode']`. The round-2 adapter is `mode='r2_adapted'` (reproduction only).
