# ENG1 (WP-H / WP-P) -> WP-D (drawio.py, extract.py, schematic.py)

Branch r3/ENG1 implements `containers.quotient_check` / `containers.view_check` (WP-H, plan §2.4 part Q). Four WP-H
acceptance nodes only need the reader / re-exports below (all other parts of those tests are green on r3/ENG1 under
`N2S_PROFILE=r3`).

1. **Re-export (conflict K4).** In `src/n2s/drawio.py`:
   `from .containers import quotient_check, view_check  # noqa: F401` (lazy import inside two thin wrappers is fine
   if an import cycle appears; containers.py imports only `extract.UF`, `extract._on_segment` and `netlist`).
   Needed by `test_I6_review2_contract.py::test_boundary_ports_bind_every_crossing_net` and
   `test_I6_final_contract.py::test_collapsed_container_is_a_view_with_ports`.
2. **Reader fills the round-3 schematic fields** (I6 §4.13 "Read"):
   - `sch.containers[id] = Container(id, label, role (n2s_role), block (n2s_block), path, x, y, w, h, parent, members,
     collapsed)` for every `container=1` / `swimlane` / `n2s=container` cell; `members` = ids of the cells whose parent
     chain reaches the container (devices, local rail glyphs, labels); `collapsed = (collapsed="1")`;
   - `sch.hports[id] = HPort(id, container, net=<visible value>, x, y)` for `n2s=hport` cells (x, y = centre);
   - `sch.meta["collapsed"] = [ids]`;
   - **absolute page coordinates** for Inst.x/y, Container.x/y/w/h, HPort.x/y and every wire point (vertices and edge
     `sourcePoint` / `targetPoint` / `Array` points resolved through the parent chain). `quotient_check` assumes
     absolute coordinates.
   Fixes `test_I6_hierarchy_recognition.py::test_grouped_drawio_reads_back_identically[False]` (today: crossings
   3 -> 12, wire_through_symbol 0 -> 7 because child geometry is read as absolute).
3. **Edges on containers** raise `ValueError` (`test_I6_final_contract.py::test_edge_on_container_is_rejected`).
4. **hports are junctions** for `extract` (a wire end on an hport connects to the other wire end on the same hport);
   they never union nets by name (quotient_check checks the name binding itself).

Contract of `containers.quotient_check(sch, c, h)`: `h` = `hierarchy.Hierarchy` (leaves), a list of device lists, or
any object with `.blocks` (e.g. `place.Placement.blocks = [{'id', 'role', 'devices', ...}]`); returns
`{'ok' (None without containers), 'issues', 'membership_ok', 'binding_ok', 'quotient_ok', 'unported',
'transit_crossings', 'missing_ports', 'misbound', ...}`. `view_check(sch, c)` returns `{'ok' (None without
containers), 'collapsed_containers', 'block_page', 'issues'}`; it reads `Container.collapsed` and
`sch.meta['collapsed']`, and accepts a generated block page when `sch.meta['block_page']` is set.
