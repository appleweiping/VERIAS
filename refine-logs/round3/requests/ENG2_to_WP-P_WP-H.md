# ENG2 (WP-F placers / WP-G containers) -> WP-P (`src/n2s/place.py`) and WP-H (`hierarchy.py`, `containers.py`)

**WP-P.**
1. `placers.anchor` calls `place.place(c, st, plan=plan, time_limit=cfg.det_time, seed=seed, workers=cfg.workers,
   islands=cfg.islands)` and adds `cfg=cfg` as soon as `place.place` accepts it (detected with `inspect`). Please read
   `cfg.conv`, `cfg.symmetry`, `cfg.gate_side` (`none` / `mirror_only` / `heuristic` / `heuristic+local`),
   `cfg.wall_cap_factor`, `cfg.place_mode` (`flat` / `blockwise`, METHOD_V3 M2), `cfg.align_rows` (M3) from it.
2. Orientation levels for slot placements are implemented in `placers.orient(c, pl, st, level, src_flips)` (none,
   mirror_only, native, heuristic / heuristic+local via `place._choose_orientations` with the row-consistent symmetry
   groups); place.py may reuse it for `gate_side`.
3. Placers set `pl.placer`, and slot mappings `pl.fidelity` / `pl.src_flips` as attributes; if `Placement` gains these
   fields (I5 §5.3), keep the names. `placers.cfree` runs its own CP-SAT model (R = ceil(sqrt(n)) + 1, no stack term)
   and honours `cfg.wall_cap_factor` / `cfg.deterministic`.
4. Containers need disjoint block boxes: realize emits containers only when the member boxes (devices + their local
   rail glyphs and pin labels + 20 px margin + 20 px title band) do not intersect; otherwise it records
   `sch.meta['containers_skipped'] = 'overlap:<a>,<b>'` and emits none (block-wise placement must leave >= ~60 px
   between blocks at the base pitch).

**WP-H.** `realize(..., hierarchy=h)` uses `h.leaves()` (HNode `.role`, `.devices`, `.id`, `.path`): one container per
leaf with >= 3 devices, titled `'<role> stage'` (role word only), `Container.block = HNode.id`; or explicit
`blocks=[{'id','role','label','devices'}]` (the selected Arrangement's blocks, METHOD_V3 §2.8). The emitted
`sch.containers` / `sch.hports` (hports cut into every wire that crosses a border, value = net name) are what
`containers.quotient_check(sch, c, h)` reads; `RouterConfig.region_cost` charges foreign container interiors
(net -> block iff all its device pins belong to that block).
