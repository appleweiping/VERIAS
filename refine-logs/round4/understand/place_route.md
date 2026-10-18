# Round 4 understanding notes: placement, routing, realization and geometric cleanup

Scope: `src/n2s/place.py`, `placers.py`, `route.py`, `routers.py`, `realize.py`, `contacts.py`, `junctions.py`,
`wire_cleanup.py`, `display.py` (geometry), `symbols.py`, `schematic.py`, `probe/m3/place.py`, `probe/m3/_vendor/*`,
plus the parts of `probe/m3/{context,drawing,search,unique_search,hierarchy}.py`, `n2s/search.py`,
`n2s/selection_quality.py`, `n2s/metrics.py`, `n2s/config.py` needed to explain what actually runs.
Read-only analysis (2026-10-18). Evidence = code (file:line) + the frozen R3b `formal_v4` artifacts
(`results/round3b_final/formal_v4/primary/artifacts/*`). `ortools` is not installed on this Windows host, so no engine
re-run was done; drawings were re-read with `n2s.drawio.read_drawio` (scratch scripts only).

---------------------------------------------------------------------------------------------------------------------

## 0. Which code actually produces the R3b drawings (important)

The documentation (README §1 "Conventions as constraints", `n2s/place.py` docstring) describes the `n2s/place.py`
profile-r3 placer. **The frozen R3b comparison does not use it.** The call chain is:

`scripts/run_align_final.py:131-143` -> `n2s.search.run_arrangement` (`src/n2s/search.py:123-243`) ->
`probe.m3.context.build_ctx` (`probe/m3/context.py:84-136`) + `probe.m3.unique_search.run_unique_method`
(`probe/m3/unique_search.py:199-297`) -> placement by **`probe/m3/place.py`** (leaf CP-SAT, `compose`, `orient`) ->
realization/routing by `n2s.realize.realize` with `profile("r3").replace(containers="off")`
(`probe/m3/drawing.py:68-76`) -> `n2s.route.route_all` (router "anchor") -> metrics in `probe/m3/drawing.measure`
(`drawing.py:108-140`) -> selection `Pool.select` (`probe/m3/search.py:342-367`) with the R3b filter
`n2s/selection_quality.filter_candidates` -> direction mirror `probe/m3/drawing.normalize` / `mirror_schematic`
(`drawing.py:159-250`; `search.py:172`) -> display copy `n2s.junctions.write_presentation` (`junctions.py:137-175`).

So there are two copies of the block-wise placement engine:
* `probe/m3/place.py` (815 lines; hard-coded weights `W_ORDER, W_RAIL, W_STACK, W_SYM, W_HPWL, W_VSPAN, W_PORT,
  W_WIDTH, W_GND, W_PREC = 60, 12, 8, 40, 2, 3, 2, 1, 6, 50` at line 30; name-based rail tests) -> **production**;
* `src/n2s/place.py:1392-2280` (port with RoleMap rails and `cfg.conv`) -> used only by `place(...)` in profile r3
  mode 'H' (`_place_h_contract`, `place.py:1256-1307`) and `place_blockwise`; not by the R3b runner.
There is also `n2s/arrangement.py` (1109 lines) duplicating `probe/m3/hierarchy.py`. Divergence risk; the docs point
readers at the wrong module.

---------------------------------------------------------------------------------------------------------------------

## 1. Data model (`schematic.py`, `symbols.py`)

* `Inst(id, sym, x, y, flipH, flipV, label, role, net, dev, pin_map, attrs)` (`schematic.py:33-69`); roles: device,
  gnd/vdd/vneg/body (rail glyphs), port, netlabel, dot, text roles (legend, directives, alias, header, annot).
* `Wire(net, pts, a, b)` axis-aligned polyline; `Wire.net` is metadata only (never connectivity; `schematic.py:7-9`).
* `Schematic(insts, wires, dots, netlabels, meta, containers, hports, header)` (`schematic.py:112-145`).
* Symbols on a 10 px grid, **never rotated, only mirrored** (`symbols.py:11-12`). MOS 40x60, gate at (0,30), drain
  and source on the right column x=40 (`symbols.py:65-83`); NMOS drain on top, PMOS source on top. Two-terminal
  passives exist as vertical 20x60 and horizontal 60x20 variants (`symbols.py:99-116`). GND/VDD 20x20 glyphs,
  `port` 10x10 circle, direction ports `port_in/out/inout` 20x10 (`symbols.py:156-174`); generic N-pin boxes for
  opaque elements (`symbols.py:215-239`). Emitted as draw.io stencils with named connection constraints.
* Consequence: a transistor is always drawn vertical; a switch/pass gate/transmission gate cannot be drawn
  horizontally; no 90° rotation of any element.

---------------------------------------------------------------------------------------------------------------------

## 2. Device orientation analysis (`n2s/place.py:analyze_devices`, 163-197)

* `upper_lower(d)` from `recognize.py` gives the channel (upper, lower) nets of transistors / sources / diodes.
  For diode, sources, MOS: if the "upper" is ground or the "lower" is supply, swap (MOS drain/source swap is
  allowed because extraction matches 'ds' roles) (`place.py:175-176`). BJTs keep orientation.
* Net levels: longest path over oriented (upper -> lower) edges, cycles broken by deleting the last edge of each
  found cycle, supply nets level 0, ground nets level max (`_net_levels`, `place.py:135-160`).
* Passives: oriented by net levels if both ends known and different; else by rail adjacency; else
  `vertical=False` -> drawn horizontally (`place.py:183-194`). Subckt/controlled sources: vertical, no orientation.
* Row count `R = max(1, min(chain, n)) + 1 if any horizontal device` (`place.py:779`; probe `context.py:120-126`).

---------------------------------------------------------------------------------------------------------------------

## 3. CP-SAT models

### 3.1 Production leaf model (`probe/m3/place.py:_build`, 107-237; identical structure in `n2s/place.py:_build_leaf`, 1520-1650)

Variables per leaf (a block = union of I6 stages, plus attached satellites):
* `r[d] ∈ [0, R-1]` (R = **global** row count of the whole circuit), `x[d] ∈ [0, C-1]`, `C = max(2, n_leaf)`.
* `AddAllDifferent(r*C + x)` -> one device per slot.

Hard constraints:
* hard symmetric pair (a,b) (accepted diff / cross-coupled seed with margin >= 0.5, `probe/m3/roles.py:6,52,92`):
  `r_a == r_b`, `x_a + x_b == A_group`, `x_a != x_b` (one axis variable per (axis group, leaf)) (`place.py:155-162`).
* (n2s flat FC mode only: NoOverlap2D over block boxes, `n2s/place.py:975-996`.)

Soft objective (integer weights; Σ minimised):
| term | expression | weight | convention encoded |
|---|---|---|---|
| current flow | for net n, each device t with lower=n and b with upper=n: slack s, `r_t + 1 <= r_b + s` | 60·s | upper device above lower device |
| supply row | devices whose upper net is supply | 12·r | VDD-connected devices on top |
| ground row | devices whose lower net is ground (upper not supply) | 6·(R-1-r) | GND-connected devices at bottom |
| stack | pure 1:1 series net t–b | 8·|x_t - x_b| | series stacks column-aligned |
| soft pair | mirror loads, low-margin seeds | 40·|r_a-r_b| + 40·|x_a+x_b-A| | soft mirror symmetry |
| tail on axis | composite tails/extras | 40·|2x - A| | tail centred under the pair |
| HPWL | per non-rail net with ≥2 leaf devices | 4·(xhi-xlo) (≤4 devices) or 2·(…) (>4) + 3·(rhi-rlo) | short nets |
| width | max column | 3·width | compact |
| input port | devices on `ports_in` nets **that are not paired** | 2·x | inputs left |
| output port | devices on `ports_out` nets | 2·(width-x) | outputs right |
| satellite precedence | satellite block left/right of host | 50·slack | attached small block side |
| col_mode 'level' | Z-src BFS level precedence (ZLO arrangement only) | 4·slack | signal flow left→right inside leaf |

Observations:
* The port side term (2 per column) is tiny compared with order (60), symmetry (40), HPWL (4/col); and it excludes
  paired devices (`place.py:199-204`), i.e. the input transistors of a differential pair — the canonical input
  devices — are exempt from "inputs left".
* No term ties a device's row to its global current-flow level; "flow_level" row alignment across blocks
  (`compose(align_rows='flow_level')`) only emerges from the rail anchoring (12·r, 6·(R-1-r)) inside each leaf.
  Ground-connected devices are pushed to the global bottom row R-1 (6/row vs vspan 3/row), so short stages are
  stretched vertically.
* Single-device leaves: solved without hints (`probe/m3/place.py:295-304`); a non-rail single device has no row cost
  (row is whatever CP-SAT returns).
* Name-based rail tests inside the leaf: `_build` calls `n2s.netlist.is_ground/is_supply` (`probe/m3/place.py:111,
  127, 139-141, 148, 178`). These honour the RoleMap only inside `rail_context`, which is active during
  `build_ctx` (`context.py:119-134`, where `ctx.infos` are computed) and during `draw` (`drawing.py:72`), but **not**
  when leaves are lazily solved via `make_state -> LeafCache.get -> solve_leaf` from `Pool._make_arr_state`
  (`search.py:165-168`) / `unique_search._arr_attempt` (`unique_search.py:168-171`). DevInfo orientation therefore
  uses RoleMap rails while the leaf objective uses name rails. Latent inconsistency (all 12 R3b circuits use
  name-recognisable rails: vdd/vcc*/vss/vgnd/agnd, so it did not bite there).
* Budget: `max(0.3, 0.05·n_b)` deterministic seconds; UNKNOWN -> retry at 4x with the witness hint -> otherwise the
  constructive witness (all on row 0, hard pair j at columns (j, n-1-j)) with status CONSTRUCTIVE; INFEASIBLE ->
  `PlacementBug` (`probe/m3/place.py:40-41, 91-104, 290-333`). Flat ablation: 10 det-s (`FLAT_BUDGET`).
* Symmetry-preserving compaction: an empty column inside a hard-group span is removed only with its mirror column
  (`probe/m3/place.py:240-287`).
* Deterministic: `N2S_CPSAT_WORKERS` (2), `interleave_search`, `max_deterministic_time`, 3600 s wall safety.

### 3.2 Round-2 / profile-r3 flat models in `n2s/place.py` (not used by R3b)

* `_place_single` (`place.py:246-460`): same convention terms (weights `ConvWeights`, `config.py:46-60`: order 60,
  rail 12, gnd 6, stack 8, sym 40, hpwl 2, vspan 3, port 2, width 1, plan 6, block 3, border 4) **plus LLM plan
  terms**: plan rows/cols 6·|Δ|, relations (left_of/right_of/above/below/same_row/same_col) 12·slack, LLM block
  compactness 3·(xhi-xlo), block order by centroid 4·slack (`place.py:368-427`). Infeasible -> re-solve without
  symmetry (`place.py:444-447`). Islands = connected components after removing rails and label nets, with name-based
  auto-bridge labels (`place.py:531-570`).
* `_build_model` (profile r3 flat/FC, `place.py:758-1008`): adds lemma-safe slack domains, soft groups, FC
  NoOverlap2D, cross-block coaxiality soft (40·|A_i - A_j|), col_levels, side_pref.
* **Mode H (`_place_h_contract`, `place.py:1256-1307`) takes no `plan` argument**: under profile r3
  (`place_mode="blockwise"`, `config.py:304`) the LLM plan's rows/cols/relations/blocks never reach any CP-SAT
  objective. In production (probe engine) likewise: the LLM only chooses arrangements (§5).

### 3.3 Composition (`probe/m3/place.py:compose`, 454-564; n2s copy 1891-1994)

* Main band: blocks of `a.order` left to right, each leaf's columns (mirrored if in `a.mirror`), gap of one empty
  column between blocks; rows = the leaf's global rows ('flow_level').
* Top/bottom bands: each band block placed at its x-centroid of the main-band blocks it shares nets with; rows are
  the leaf's **local** compacted rows stacked above `rmin` or below `rmax` (`rmax + 2 + lrows`, the empty row is
  then compacted away; `probe/m3/place.py:504-536`). There is no global row alignment for band blocks.
* Relation devices (I6 "loose" devices, e.g. capacitors bridging stages): put in the gap column to the right of the
  leftmost block they join, at the median row of their neighbours, nearest free cell (`place.py:538-563`).
* `_finish`: shift to column 0, remove empty rows (`place.py:567-578`).
* Orientation `orient` -> `n2s.place._choose_orientations` (`n2s/place.py:463-527`): each gate faces the columns of
  the other connections of its net (cost 0 same side, 0.25 same column, 1 other side; port/dangling gate defaults
  left); every pair (hard and soft) mirrored, gates outward unless inward is cheaper. The realize-level HPWL flip
  local search (`realize._optimize_flips`) is disabled in production (`drawing.py:22-42`; r3 gate_side 'heuristic').
* Moves (no CP-SAT): same-kind same-row device swap inside a leaf, pair swap within an axis group, gate flip of an
  unpaired transistor, adjacent block swap, band move, block mirror (`probe/m3/place.py:609-717`).
* Proxy score (no routing): straight-line crossings of per-net L-shaped Manhattan MSTs between pins, plus
  inter-block HPWL (`place.py:721-810`); used to rank the shared proxy lookahead.

### 3.4 Blocks/stages (`probe/m3/_vendor/proto_I6.py:stage_hierarchy`, 703-846; `common_I6r.refine_blocks`, 284-427; `probe/m3/hierarchy.py`)

* Stage = channel-connected component over drain/source (or both pins of passives) on non-rail nets, plus edges
  between accepted pairs; capacitors excluded (`proto_I6.py:706-727`).
* Bias-only stages (not signal-reachable, contain a diode-connected device or an isrc, drive gates) merged into
  'bias' blocks (`proto_I6.py:759-776`). Capacitors to a rail join the stage of the other node; capacitors bridging
  two blocks become parent-level relations (`proto_I6.py:779-796`). Signal roles input/gain/output/other from a
  BFS over a stage DAG (net driven by A gates B) (`proto_I6.py:798-842`).
* `refine_blocks`: merge tiny blocks (≤2 non-cap devices, not a complete pair/mirror/cascode) into a consumer/driver/
  neighbour; split blocks >16 devices by Kernighan–Lin on a macro graph (`common_I6r.py:284-427`).
* Arrangement = (partition into stage unions, titles, main order, top, bottom, mirror set, satellites, col_mode)
  (`hierarchy.py:86-111`). ZS = stages ordered by mean Z-src BFS level (`hierarchy.py:324-328`); `decorate`:
  blocks with ≤2 non-cap devices become satellites of the host sharing most nets, and blocks whose stages are all
  role bias/reference go to the **bottom band** (`hierarchy.py:438-471`).
* `common_I6r.solve_model` (`common_I6r.py:105-270`) is a vendored copy of the round-2 flat model (used by probes,
  not the R3b path); `constructive` (83-102) is the lemma witness.

---------------------------------------------------------------------------------------------------------------------

## 4. Realization and routing (`realize.py`, `route.py`, `routers.py`)

### 4.1 Geometry of devices (`realize.py:306-424`)

* Slot pitch `PX, PY = 160, 140` px, origin `OX, OY = 120, 80` (`realize.py:41-43`); under text policy 'dl' the
  pitch rises to `max(160, 40+6+p90 text width+20)` x `140+12·(p90 lines-1)` (`text_pitch`, 130-144).
  `_expand_for_text` stretches the whole grid by an affine factor (≤ one pitch) when two device text boxes collide
  (`realize.py:742-777`).
* MOS: slot x is the channel axis; `x0 = xc` if flipped else `xc - w` (`realize.py:381-383`). Vertical passives and
  sources centred, `flipV` to put `info.upper` on top (384-389). `vcvs/vccs` are not in that list (fall to the
  generic branch, no flipV) although `_label_box` treats them as vertical two-terminals (minor inconsistency).
* Horizontal passives: pin `p` faces the side of its other connections (406-413).
* Bulk: profile r3 `implied_bulk` — a MOS is 3-terminal iff its bulk equals the implied rail of the planned glyphs
  and the bulk net is used on a non-bulk pin elsewhere (`realize.py:64-69, 159-183`); otherwise a 4-terminal symbol
  with a bulk pin (e.g. all 12 SC-filter switches with bulk `vss` while `agnd` is also a ground).

### 4.2 Terminals, rails, ports, labels (`realize.py:427-565`)

* Every pin is a `Terminal(net, cell, escape, owner)`; escape = side of the symbol box the pin lies on
  (`_escape`, 204-218). The first two cells outside each pin are reserved for that net (437-449).
* **Rails ("stub" representation)**: each rail pin gets its *own* glyph (`rail_jobs`, 450-451, 462-489): (1) glyph on
  a straight stub 10/20/30/40/60 px along the escape (`_place_rail`, 963-1009); (2) else a rail-name **label** at
  the pin; (3) else a glyph on a ring up to 8 cells away (routed); (4) else the pin is routed as an ordinary net.
  There is no horizontal VDD/GND bus. Each glyph is a 2-terminal routing key `RouteKey(net,'rail',nid)`.
  Measured: 2–12 rail glyphs per drawing (e.g. cascode current-mirror OTA: 5 vdd + 5 vss glyphs; high-speed
  comparator 8 vcc + 3 vss). SC filter: 12 glyphs **plus 18 'vss' rail-name labels** on bulk pins.
* `representation.rails = 'routed'` (one labelled glyph per rail net, routed as a multi-pin net) exists
  (`_place_routed_rails`, 672-706) but is not used in production.
* **Ports**: one port glyph per port net, placed 40–180 px horizontally (±60 px vertically) from an anchor pin
  (`_place_port`, 1023-1038); anchor = leftmost pin preferring L escape for inputs, rightmost preferring R escape for
  outputs, but the side follows the anchor's escape if it is L/R (496-534). Ports therefore sit next to a pin, often
  inside the drawing (5T OTA output `von` at x=160 between rows; `realize.py` never pushes ports to the page edge).
  If no room: a single-pin net gets a name label; a multi-pin net gets a label hung off a straight run after routing
  (`post_name`, 617-629).
* **Port nets chosen as label nets lose their port glyph**: `for net in sorted(port_nets): if ... or net in
  label_nets: continue` (`realize.py:537-540`); the net is then drawn only as per-pin labels (VGA control arm:
  `vin1`/`vin2` as 4 labels each, no input-port symbol).
* **Label nets** (chosen by the label stage): every pin gets its own label at the end of a 10–80 px stub along its
  escape, all-or-nothing per net with rollback (`_place_label`, 1044-1074; 544-565). Net label symbol = text width
  box, pin at its anchor.

### 4.3 Router (`route.py`)

* Grid 10 px; nets keyed by `RouteKey(net, kind, index)` (tuple keys in r3, `config.py:316`).
* Rules (`route.py:2-7, 203-254`): no entry into blocked cells (symbol bodies and text boxes) or foreign pin cells;
  reserved pin exits; no shared edge with another net; no bend on a cell another net uses; a crossing only where the
  other net passes straight on the perpendicular axis and has no node there; joining own tree only as a T
  (`tree_deg <= 2`, never 4-way) and a pin only along its escape axis from outside.
* A* cost per step: 1 + bend 4 + crossing 10 + near-symbol 0.6 + parallel-adjacent-foreign 0.8 + history
  (`route.py:182-194`, `RouterConfig` `config.py:64-75`); heuristic = Manhattan distance to the tree bbox; 200 000
  expansions cap.
* Steiner growth: start at terminal closest to the centroid; attach remaining terminals nearest-first
  (`_route_net`, 276-296). Net order = ascending HPWL.
* Negotiated rip-up-and-reroute, 4 rounds: history +2.0 per crossing cell per round, crossing cost ×(1+0.5k), victims
  = top third (≥2) crossing nets + failed nets; best state by (failed terminals, crossing cells, wirelength)
  (`route.py:340-409`).
* Bounds = all terminal and blocked cells ± 8 grid cells (`realize.py:578-581`).
* Failed terminals: each disconnected piece gets a name label (connectivity stays exact) (`realize.py:591-631`).
* Dots at every cell with degree ≥ 3 (`realize.py:634-649`).
* Pitch ladder in `probe/m3/drawing.draw` (`drawing.py:19, 60-94`): (160,140) -> (200,170) -> (240,200) ->
  (300,240) until the saved file verifies, then rung 4 = every signal net as labels, rung 5 = also rail pins as
  labels. R3b selected rows were rung 0 except linear_equalizer (rung 1).
* Other routers (`routers.py`): `anchor_rrr0`, `blind0` (cross_cost 0), `libavoid` (external Node process, connectors
  snapped to the grid and checked against extraction semantics; dropped connectors become labels; `routers.py:286-411`),
  `elk_ia` (drawing-level ELK interactive), `native`. Production uses `anchor`.

### 4.4 Containers (blocks as swimlanes) — off in production

`_container_plan`/`_emit_containers` (`realize.py:1286-1424`) draw a titled box per block of ≥3 devices and cut
wires into hports; but `probe/m3/drawing.py:70` forces `containers="off"`, so no R3b drawing has block boxes or titles.

### 4.5 Text blocks and text repair

* Legend, alias and directives boxes stacked **below** the drawing (`_text_blocks`, 1220-1248). No title block, no
  functional annotation.
* `_refine_device_text` (`realize.py:794-840`): per device text, try vertical offsets ±2..±12 px, accept only a strict
  improvement of (visual_severe, severe+warnings) that adds no new failure elsewhere.

### 4.6 Direction normalization

* `probe/m3/drawing.normalize` (216-250): mirror the whole drawing horizontally iff the mean x of the direction's
  seed devices > mean x of the sink devices; re-verified; production rejects any per-line visibility regression.
  `mirror_schematic` (159-185) toggles flipH on **every** inst including text blocks; `n2s.realize.normalize`
  (1428-1469) skips text roles and also reflects containers/hports — two different normalizers.
* Mirroring cannot change X, Lw, J, B, WL or area (geometric invariants), so the LLM's direction field can never
  move the primary score.

---------------------------------------------------------------------------------------------------------------------

## 5. Selection scores

* Production per-candidate metrics on the read-back file (`probe/m3/drawing.py:108-140`):
  * `X` = proper crossings of segments of different wire objects, excluding points within 2 px of a dot
    (`metrics.readability`, `metrics.py:121-171`).
  * `Lw` = Σ over netlabel texts with ≥2 symbols, excluding nets that are ground/supply **by name**
    (`drawing.py:119-122`). Single labels and rail-name labels are free.
  * `J = X + Lw` ("λ = 1: a label symbol costs one crossing", `probe/m3/config.py:5`).
  * `hard` = symbol body overlaps (>2 px) + wires through a body shrunk by 3 px.
  * `K = J + 5·hard` (∞ if not verified); `S = K + 0.2·B + 0.001·WL + 1e-6·area`.
  * `G_nr` (glyphs on non-supply rail nets) is recorded (`Jp`), not selected on.
* Acceptance in moves/labels: child replaces parent iff ΔK < 0 or (ΔK = 0 and ΔS < 0) (`search.py:82-87`). Label
  stage: greedily label the eligible net with most crossings (eligible = non-rail nets with ≥2 pin incidences minus
  Z-src main-path nets, `probe/m3/labels.py:139-154`, `context.py:131-133`); a k-pin net costs k labels, so it is
  accepted when its crossings > k, or = k with lower bends/WL.
* R3b final selection (`selection_quality.py:12-38` then `search.py:342-367`): verified only; min `hard`; anchor =
  min (K,S); keep candidates with J ≤ J_a + max(2, ⌈0.2 J_a⌉), Lw ≤ Lw_a + 2, area ≤ 2·area_a, WL ≤ 1.5·WL_a + 200,
  B ≤ 1.5·B_a + 4; then min `visual_severe`; min K; min `visual_warnings`; then min (K,S); tie set = same K and
  B ≤ B* + 2; pick max Kendall τ between device x-centres and the semantic order (LLM primary order or Z-src levels),
  then S, then index.
* Round-2 score for comparison (`agent.py:181-188`): X + 0.2B + 0.001WL + 10(1−C) + 5H + 0.3L + 2e-6·area/dev·n,
  where C = mean of the convention metrics. **R3b dropped the convention term**: `metrics.conventions`
  (flow_down, pmos_above_nmos, rail_orientation, symmetry, stack_aligned, signal_flow; `metrics.py:189-316`) and the
  designer metrics (`designer_metrics.py`) are not part of selection.

---------------------------------------------------------------------------------------------------------------------

## 6. Visibility geometry (`display.py`)

Per text line (`check_lines`, 681-748; thresholds 59-67): G1 hidden (visible chain, noLabel, transparency, page 1);
G2 font ≥ 6 px and contrast ≥ 3:1; G3 box estimator width = chars·0.6·font, height = lines·1.2·font, draw.io label
position rules, rotations 0/90/180/270 only; G4 ownership: device text ≤ 40 px from its own body and (nearest other
body − own) ≥ 4 px; G5 no collision of the 1 px-shrunk line box with wires, other bodies, other text; G6 inside the
page. `visual_diagnostics` (759-781): a G4 margin in [0,4) is a warning, everything else severe. These are text
legibility checks; none measures structure, flow, symmetry or clutter.

---------------------------------------------------------------------------------------------------------------------

## 7. Geometric cleanup (`contacts.py`, `junctions.py`, `wire_cleanup.py`)

* `contact_audit` (`contacts.py:87-154`): counts different-net T-contacts, pin touches, collinear overlaps (>2 px),
  coincident pins — shorts under extraction semantics; used for external routers.
* `junction_report` (`junctions.py:18-49`): branch points (≥2 arms, degree ≥3), missing dots, multi-net conflicts.
  `annotate_junctions` (68-134): add dots at unmarked single-net branches; add one name label per unnamed net with
  ≥3 pins at an existing junction if a text quadrant is free. `write_presentation` (137-175): bus cleanup +
  annotation into a separate `.display.drawio`, re-verified from saved bytes; never feeds selection.
* `cleanup_common_source_buses` (`wire_cleanup.py:93-201`): only for exactly two MOS sharing a source net with equal
  model/bulk/effective params, sources on one row, existing 3–4-point pin-to-T polylines, jog ≤ 10 px, no collision
  and unchanged geometric connectivity -> make the bus horizontal. A narrow patch for one mentor complaint (5T tail).

---------------------------------------------------------------------------------------------------------------------

## 8. Placer registry (`placers.py`)

`anchor` (place.place), `reduced` (no rows/symmetry/ports), `cfree` (HPWL+vspan+width only, R = ⌈√n⌉+1), `template`
(diff pair at columns 0/2 with tail centred below, mirror load above, cascodes above, blocks packed left→right by
BFS distance from inputs with bias blocks first; `placers.py:340-460`), `from_drawing`/`elk`/`weave` (slot mapping
of an existing drawing with Kendall-τ fidelity). Only `template` encodes familiar-topology shapes; it is an ablation
placer, not used in R3b.

---------------------------------------------------------------------------------------------------------------------

## 9. Evidence from the frozen R3b drawings (formal_v4, 48 raw primary files)

* **11 of 24 LLM/control pairs have byte-identical final drawings** (SHA-256 of the raw `.drawio`): current-mirror
  OTA s0/s100, double-tail SA s0/s100, high-speed comparator s0/s100, SC filter s0/s100, telescopic-with-bias
  s0/s100, ring oscillator s100.
* J = 0 in all arms for 5T, telescopic and current-mirror OTA (6 of 24 pairs): the metric has no room to rank.
  5T OTA: one I6 stage (`n_stages=1`), the LLM proposal is a duplicate input of ZS (`model_source_attempts` status
  `duplicate_input`); the only model effect is a horizontal mirror (LLM sinks `mp4, mn2` vs Z-src sinks
  `mp4, mn3, mn2, mp5`). Both drawings: PMOS loads top, pair middle, tail bottom centred, inputs on the outer gates,
  output port inside the drawing.
* Selected `arr_source` (row.json): control rows `zsrc` 10, `part0` 8, `common0` 3, `proxy0` 3 (i.e. 10/24 control
  winners are the rule-default ZS arrangement or its moves/labels); LLM rows `llm*` in 8/24 (cascode CM OTA ×2,
  linear eq. s0, ring s0, SC DC-DC ×2, VGA ×2), the rest from shared streams.
* Telescopic OTA with bias (36 devices, 2480 px tall x 1410 px): selected arrangement `common0` (random shared
  grammar) with partition {S2,S4},{S1 bias},{S3}, order [2,0], bias block in the bottom band. The bias generator's
  PMOS m16s/m14s (y=1440) sit **below** the main amplifier's grounded NMOS m4s (y=1270); the PMOS load pair
  m1/m2 (x=1250/1050) is far from the NMOS input pair m0/m3 (x=50/570) — no common symmetry axis across blocks.
  ZS (the rule default) scored J=11; random sampling found J=3. Both arms selected the same `common0` candidate.
* VGA control: 2890 x 640 px, 3 rows x 17 columns (4 slices side by side), load resistors R5/R6 stacked at the far
  right, `vin1`/`vin2` drawn as 4 labels each (Lw=8, X=3, J=11). LLM s100: X=0, Lw=9 (net3/net4/net5 labelled) J=9.
* SC filter: J=28 in both arms (X=8, Lw=20 or X=13, Lw=15), plus 18 free `vss` rail labels (72 rail-name labels over
  the four SC-filter files) and 4-terminal vertical switches.
* Sizes span 470x700 (SC DC-DC, 9 devices) to 2040x1420 (SC filter) and 1410x2480 (telescopic with bias).

---------------------------------------------------------------------------------------------------------------------

## 10. Designer conventions: representable vs not

Encoded (soft unless stated): current flow downward (60/row), supply devices top (12/row), ground devices bottom
(6/row), series stacks aligned (8/col), hard mirror pairs for accepted diff/cross-coupled seeds, soft mirror loads
(40), tails on the axis (40), short nets (HPWL), compactness (width), weak in-leaf input-left/output-right (2/col),
satellites next to their host, block order/bands/mirror via arrangements, gate-side heuristic, junction dots,
no 4-way joins, straight crossings only, global horizontal mirror for signal direction.

Not representable / not enforced:
1. Signal flow left→right across stages at device level: only block order (ZS mean BFS level, or random grammar
   order) plus one global mirror; J selection can override any order.
2. Inputs at the left edge / outputs at the right edge / supplies at the top edge: port glyphs are placed 40–180 px
   from an anchor pin; diff-pair inputs exempt from the port term; port nets turned into labels lose the port glyph.
3. VDD/GND rail lines: rails are per-pin local glyphs (or free rail-name labels); no bus.
4. Bias-branch placement: bias/reference stages go to the bottom band with local rows, below the main circuit's
   ground row; no "bias on the left sharing the rails" option.
5. A whole-circuit symmetry axis: axes are per (group, leaf); no cross-block coaxiality in the H/probe path (soft only
   in the unused FC model); compose concatenates blocks left to right.
6. Block grouping boxes and titles: containers disabled in production; block titles are not drawn.
7. Title/annotation: only legend/directives boxes below the drawing.
8. Standard orientation of familiar topologies (5T OTA, folded/telescopic cascode, current-mirror reference left of
   its outputs, cross-coupled latch as an X, ring oscillator as a loop, SC switches horizontal, Miller cap across
   stages, CMFB below/right): no templates in production; symbols are never rotated.
9. Feedback paths drawn as return wires above/below; label semantics (label clock phases/bias nets, never the main
   signal); consistent spacing/area discipline (only 3·width and 1e-6·area tie terms).

---------------------------------------------------------------------------------------------------------------------

## 11. Bugs / design smells (ranked)

1. **Selection is blind to most designer quality**: J = X + Lw counts crossings and wire-replacement labels only;
   convention scores were dropped from the R3b score; rail labels, single labels, port placement, flow, symmetry,
   block structure, aspect ratio are all free or tie-break only.
2. **Shared random grammar decides many outcomes**: `common_grammar` (`unique_search.py:123-152`) samples random
   partitions, random band membership (1/3 top, 1/3 bottom, 1/3 main) and random mirrors with an arm-independent
   RNG seed `sha256(cid|seed_block|tag)` (`hierarchy.py:480-482`), and J picks the winner — so both arms converge
   on the same random candidates (e.g. telescopic-with-bias `common0`).
3. Bias bottom band violates global vertical conventions (§9).
4. No cross-leaf symmetry axis (§9).
5. Leaf rail tests outside `rail_context` (§3.1) — latent inconsistency with RoleMap rails.
6. `_place_h_contract` drops the plan; LLM plan geometry fields have no consumer in r3/production placement.
7. Port-as-label path removes port glyphs; output ports float inside the drawing.
8. M6 ablation incompatible with production: `_patched` replaces `choose_symbol` with `choose4(dev, info, rails)`
   (`drawing.py:31-38`) but the r3 realize calls `choose_symbol(..., bulk_rule=..., planned=..., bulk_on_pin=...)`
   (`realize.py:375-376`) -> TypeError when `bulk4=True` with `production=True`. Also monkey-patching module globals is
   not thread-safe.
9. Two placement engines and two arrangement modules (probe vs n2s) and two mirror normalizers (§0, §4.6).
10. Rail-name labels free in Lw (SC filter 18 `vss` labels); λ = 1 makes a k-pin label net acceptable whenever it
    removes ≥ k crossings, regardless of what the net means (VGA: inputs `vin1/vin2` labelled in the control arm).
11. Minor: `vcvs/vccs` placement vs label-box mismatch; proxy uses fixed PX/PY and r2 bulk symbols, not the real
    text pitch/implied-bulk symbols; single-device leaves have no hint.

---------------------------------------------------------------------------------------------------------------------

## 12. (a) Why LLM-free ≈ LLM-intent — mechanism-level answer

* The LLM never touches a CP-SAT objective, the router, the label stage or the move set in production
  (`run_arrangement` plan_field_consumption, `n2s/search.py:187-193`). Its only levers: ≤3 arrangements (stage unions
  + order/bands/mirror/satellites), soft pair verdicts (all empty in formal_v4), direction (a global mirror, J
  invariant), semantic order (tie-break only among K-tied candidates).
* Budget structure: per arm 24 unique outcomes; model slots ≤ 3 proposals × 2 seeds = 6; the rest (ZS×2, proxy
  lookahead, shared common grammar with shared RNG, moves and labels on the current best) is common to both arms.
* The arrangement vocabulary is the same space the control samples; small circuits have 1–3 stages so proposals
  duplicate ZS/part (formal_v4: 92 model attempts -> 54 unique, 30 geometry duplicates, 8 input duplicates).
* J has a floor (0 on 3/12 circuits) and ties are resolved by bends/WL, not by intent; 19/24 J ties, 11/24 identical
  files.

## 13. (b) Do the metrics capture designer quality? — No, mostly not

Evidence: identical J for mirror-image or structurally different drawings (5T); J=3 selected for a telescopic OTA
whose bias network is under the ground row and whose load pair is not co-axial with its input pair; VGA 2890×640 with
inputs as labels gets J=11 vs a compact layout with internal tail nets labelled J=9–10; 72 free rail labels; visibility
G1–G6 only certify text legibility. Metrics that would move with designer quality exist but are unused in selection:
`metrics.conventions` (flow_down, pmos_above_nmos, rail_orientation, symmetry, stack_aligned, signal_flow),
`designer_metrics` (Kendall τ vs reference drawings, grouping ARI, mirror-pair F1, label F1) — the latter need human
reference drawings, which the ALIGN examples do not ship.
