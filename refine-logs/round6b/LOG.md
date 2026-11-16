# Round 6b log (dev-only readability, open defects, one framework)

Request (2026-11-08, user): fix complex-drawing readability and the known defects on the DEV split first; PPT and
paper wait until framework and experiments are complete; no subscription-vs-API comparison; make the no-API and the
API paths one framework. Plan: `/root/.claude/plans/nifty-popping-globe.md` (copied into HANDOFF when written).

Protocol: engine-only stages re-draw the round-6 dev model replies (replay cache `runs/r6_dev_final/model_cache`,
read-only, no model call) with `runs/r6b_dev/run_stage.sh STAGE ARMS`; every stage and the baseline are re-scored by
the CURRENT checker (`scripts/r6b_metrics.py`) and compared with `scripts/r6b_gate.py`. Test split untouched.

## 2026-11-08
- Checker v2 (`checks.review_doc`): R7 text findings once per (owner, other) pair with kinds and boxes; R3 accepts a
  horizontal mirror axis (SC-filter halves); L1 (port on a gate bar), L3 (all-label fallback, from the version's
  engine rung), L4 (series stack split over columns) checked; metrics area/device, fill, port-edge misses, R7 kinds.
  Score: sparseness term 0.3 per 10k units^2/device above 30k (round 6: 1e-6 tie-breaker only).
- Baseline re-scored (results/r6b/base_dev.jsonl): plan DF .729 W 7.73 R7 5.0; plan_loop .732 W 5.91 R7 3.55;
  rules .593 W 9.09 R7 5.27. Median area/device: plan 56k, plan_loop 63k, rules 33k.
- Cause 1 (all engine arms): the draw.io reader rebuilt net labels without flipH/flipV, so every saved label ran
  right/up from its anchor, over the device the engine had kept it away from (ag_1049: 36/36 labels unflipped).
  Fixed in `drawio.read_drawio` (orientation from the text alignment; anchor unchanged). Test fails before / passes.
- Cause 2: house device text at a fixed 4-line anchor (`_text_anchor(sym, 4)`), lines > 3 merged, label font larger
  than the engine's reserved box. Now `house.engine_text_anchor`: text records at the engine's `_label_box` (real
  line count, n2s_label_dy), one record per line at the engine line pitch; net labels at 12 units.
- Stage s1_text (plan arm, both fixes): R7 5.0 -> 0.09, warnings 7.73 -> 2.82, DF/exactness/crossings unchanged
  (geometry identical). Comparators W 6.0 -> 1.4; SC filters 22 -> 9.7; complex 23.5 -> 9.0.
- Environment slip caught: a stage launched without `scripts/env_local.sh` had Netgen UNAVAILABLE (fails closed);
  r6_run_bench.py now refuses to start without N2S_NETGEN / PYTHONHASHSEED=0.
- Compact columns (`realize._compact_columns`, Repr.compact): columns spaced by their own body+text extents plus a
  wire channel, empty plan columns become channels, gaps palindromic across mirrored pairs. Alone (s2): area -16%
  but ex_high_speed_comparator lost its clk labels (rollback, +4 crossings, DF .976 -> .833) and i2n_039 +4 crossings.
- Variant choice (`Engine.draw_plan(scorer=...)`, `Session.score_draft`): uniform and compact variants of the same
  slots, kept = certified, no fallback, fewest fidelity problems (rollbacks ...), then lowest house score from an
  in-memory house review (`xs.read.parse_sch(symbols=...)`, `checks.review_doc`). s3 vs s1: DF equal, warnings equal,
  crossings 1.5 -> 1.45, median area/device 56k -> 46.6k (-17%). All 22 exact.
- Regression check: tests/round3 + round4 give the identical 136 failing/erroring tests before and after (pre-existing,
  environmental); tests/round6 + round6b 33 passed.
- Ports: a labelled port net's terminal now honours the plan's edge (`_place_port_edge` before the anchor-near
  placement); the edge is beyond bodies, text, rail glyphs and labels; wider search; `fidelity.port_not_at_edge`
  (honoured requires it). s4 vs s3: dev port-edge misses 9 -> 5 (comparators 4 -> 0), DF/warnings unchanged.
- Checker R3 fix: transistor pairs are aligned on their channel line (pins d/s), not the body centre (gate-left vs
  gate-right bodies differ by 38 px); a recognizer hint pairing a device the plan pairs differently is superseded by
  the plan (L5). SC-filter R3 7.7 -> 6.3 (remaining: genuine placement asymmetry).
- Cause 3 (i2n_007 all-label fallback, every rung): a dummy NMOS (d = s = b = 0) has an upward drain pin; its ground
  stub cannot face it, so it took a '0' name label; the certificate reads an explicit '0' beside text-less ground
  glyphs as a second net named '0' (binding._build, deliberately conservative) -> NoCorrespondence. Now
  (Repr.rail_glyph_first) a text-less glyph nearby is tried first at each rung, the round-6 rule second. i2n_007:
  rung 101 -> 0, warnings 8 -> 2 (crossings 0 -> 3: nets are wires again). Regression test with the pinned plan
  (fails before, passes after).
- Diagnostics: draft.info.rung_failures (certificate issues, route-failed nets, rollbacks per rung). New partial
  fallback before the all-label one: label only the nets the router could not complete (rung 50/51,
  fidelity.engine_labels). Remaining all-label case: cdb_lfa SC filter top cell - net vbiasp1 cannot reach its pin on
  the OTA cell symbol even as a label (cell-symbol pin access; open).
- s6 vs round-6 baseline (plan arm, 22 dev pairs, current checker): DF .729 = .729, warnings 7.73 -> 2.36,
  R7 5.0 -> 0.09, port-edge misses 10 -> 5, all-label fallbacks 2 -> 1, median area/device 56k -> 45.5k,
  crossings 1.50 -> 1.64 (i2n_007 un-labelled). 22/22 exact.
- Visual look at the complex dev drawings (ag_1049, SC filter) against the official ones. Remaining issues are
  mostly ARRANGEMENT (model plan): ag_1049 is one flat 21-column grid with label islands, where the designer stacks
  three functional blocks; long input wire VIN1 (port at the global left edge, nothing at its height).
- Capability gap found and closed ("a correct plan the engine cannot draw"): the SC-filter plan notes say series
  switches lie in the path (designer convention, R8.3), but a switch-drawn MOS was always vertical and `orient` was
  ignored for transistors. New glyphs sw_n3_h/sw_p3_h/sw_n4_h/sw_p4_h (channel horizontal on the passives' line,
  gate below, 4-terminal bulk on the bottom edge), plan `orient: "h"` accepted for symbol "switch", extractor
  kinds, checker treats them as centred bodies. Redrawing the SC filter's own plan with its six series switches
  horizontal: certified at rung 0, exact (name-bound + Netgen MATCH); the lower half reads like the reference
  (vinn -> m6 -> c0 -> m7 -> c3 in one line). The plan language/house rules must tell the model (prompt batch).
- Ports on the OUTER CONTOUR at their own height (realize._place_port_edge band +-60; engine.ports_not_at_edge and
  checks R2/port_edge_miss use the same definition; R2 'inside' = device bodies on both sides in its row). ag_1049
  VIN1 now beside M22 instead of a ~750 px wire from the global left edge.
- s8 (engine-only, all of the above incl. horizontal switches) vs round-6 baseline, plan arm, 22 dev pairs, one
  checker: exact 22/22; DF .729 -> .728 (complex .431 -> .445; ag_389 .619 -> .530 because the cached model plan
  had asked for horizontal switches and clock labels, which round 6 silently ignored - now honoured, and the
  reference wires the clock); warnings 7.36 -> 2.18; R7 5.0 -> 0.09; port-edge misses 2 -> 0; all-label fallbacks
  2 -> 1; median area/device 56.0k -> 45.5k; crossings 1.5 -> 1.5. Gate G1 fails only on cx:simple (ag_389, above).
- One framework, part 1 (W3.1/W2.3/W2.4/W2.5): `engineer/workbench.py` (tools brief, rules, draw_plan, apply_ops,
  show, status, finalize, expert edit_tcl; budget; tools.jsonl), `engineer/ops.py` (plan operations move / swap /
  shift / gate / orient / up / switch / label / wire / port / pair / insert_col / insert_row / spacing, re-drawn
  exactly; drawing operations label_flip / label_below / text_shift compiled to xschem Tcl, connectivity-neutral
  by construction, then the full check), `engineer/feedback.py` (one version text for every driver: electrical
  check WITH the name-bound issues, honest fidelity, plan repairs, rejected operations, findings, plan, history).
  The batch loop now drives the workbench; review action "ops" (arm flag ops; plan_loop_planonly = round-6 loop);
  the first-plan prompt excludes tcl/ops so all loop arms share the first plan; the "not delivered" paragraph only
  for arms that select by structure (integrity #32); structure anchor = the model's first plan (integrity #5/#31);
  Session.deliver refuses a non-exact named version (CLI bug). House rules: horizontal mirror axis (R3.2),
  in-line series switches (R8.3), 2-D tiling of multi-block circuits (R8.5); plan format documents orient h for
  switches. tests/round6b/test_workbench.py.
- One framework, part 2: the command line is the workbench's tools as commands (`start`, `cells`, `plan`, `ops`,
  expert `edit`, `show`, `status`, `finalize --policy/--version`, `run --driver fixed|agent`, `mcp`, `skill`);
  `workbench.Job` keeps a job on disk (flat: one session; hierarchical: cells children-first, delivered children
  registered as symbols for their parents) - the CLI no longer flattens hierarchical decks; `start --draft` exports
  the rules draft's ports as 'auto' like the loop; Session.load restores events / model calls / elapsed time.
  `design.prepare_cell` / `register_cell` are shared by run_design (fixed loop), the Job (CLI, MCP) and the agent
  drivers (cell_runner). MCP server (`engineer/mcp_server.py`, stdio JSON-RPC written to the protocol; tools =
  workbench tools + start + cells; results = shared feedback text + the picture as an image block) and `.mcp.json`
  (server "n2s"). SKILL.md is generated from the prompt texts (`python -m n2s.engineer skill --write`; a test keeps
  it in sync). Budget counts drawing actions (first plan + 3 rounds) for agent drivers; CLI/fixed loop unbudgeted
  (the loop counts its rounds).
- Parallel work merged (worktree agents): (A) native tool calling in the model layer (ToolSpec/ToolCall/ToolResult;
  Anthropic tool_use/tool_result with images; OpenAI-compatible function tools with tool messages and images in a
  following user turn; ScriptedClient tool replies; cache/ledger carry tool calls; plain-request fingerprints
  unchanged, pinned by a test; ClaudeCodeClient.run_agent = headless `claude -p` with an MCP config and only the
  allowed tools). (B) fair direct baseline: per-circuit symbol library (cells, black boxes, npn4/pnp4, switches)
  and explicit DirectDrawingError instead of silent drops; plus (here) the direct loop now shows the model why a
  first drawing did not build and lets it fix it.
- Agent drivers (`engineer/agent.py`): run_api_agent (tool loop over the workbench; only the latest picture is
  sent), cell_runner for run_design (API agent per cell), run_claude_code_job (Claude Code headless over the MCP
  server for a whole job). Workbench default tags = the fixed loop's round tags. Parity test: the fixed loop and the
  API agent, given the same plan and operations, produce identical versions (sha256), plans, scores, selection and
  delivered file. CLI `run --driver agent`.
- Provenance: every session.json carries code_version (git HEAD + hash of uncommitted src/probe changes); the
  runner draws plan_loop first per pair; r6b_metrics warns on mixed code versions.
- Live smoke test of the Claude Code headless driver over MCP (ag_605, subscription): brief -> draw_plan -> looked at
  the picture -> apply_ops shift [Q0, R1] one column left (drawing 460x230 -> 280x220, one bend fewer) -> finalize;
  exact (name-bound + Netgen MATCH); 7 turns, list price $0.46, 28 s.
- plan validation rejects 'up' the engine cannot honour (BJTs, cells/black boxes, horizontal two-terminals, MOS nets
  other than drain/source) with a repair note (strict fidelity audit finding).
- New arm plan_bo4 (comparable-budget control): 4 independent first plans (sample marker in the request), best house
  score delivered; separates more model samples from feedback.
- Live mini-run M1 (plan_loop, 4 dev pairs, new loop with ops; subscription): all exact; the model used "ops" in
  round 1 on every pair (gate, spacing compact, wire/label a net, 'up' on horizontal caps) and accepted by round
  2-3. vs round-6 plan_loop: ex_switched_capacitor_filter DF .342 -> .646 (W 12 -> 6, X 8 -> 5), ag_1049
  .392 -> .559 (W 20 -> 7, area 69k -> 39k), ex_telescopic_ota .919 = .919, i2n_039 .569 -> .377 (the model split the
  bandgap core around the op-amp and put start-up/bias below - following the new R8.5 wording "never string blocks
  along one row", too absolute; the designer's figure reads core | start-up | error amp left to right). R8.5
  reworded around both dev references (blocks together, in reading order, moderate aspect).
- Found by M1: (1) plan spacing 'compact' did nothing (text_pitch floored at (160,140)) - the floor is now the
  requested pitch; (2) the compact-column variant could be WIDER than the uniform pitch (extents + 60 px channel) -
  gaps now only ever shrink (cap = pitch, channel 20 px); (3) the model wanted to choose which end of a horizontal
  capacitor faces left ('up' on horizontal caps, dropped) - new plan field / operation `left` for horizontal
  two-terminals and switches.
- Cache: mode replay_tag (engine-only stages after a prompt change replay the first plan by tag kind + circuit,
  marked pinned); in-flight lock (concurrent identical requests -> one live call). Operational slip: killing the
  runner left a job subprocess that later overwrote one pair of the re-launched stage (ag_1049); re-run; kill
  process groups in future.
- s9 (pinned plans, all engine changes) vs round-6 baseline, plan arm, one checker: exact 22/22, DF .729 -> .728
  (complex .431 -> .445; ag_389 explained above), warnings 7.36 -> 2.18, R7 5.0 -> 0.09, port-edge misses 2 -> 0,
  all-label fallbacks 2 -> 1, median area/device 56.0k -> 43.1k (-23%), crossings 1.5 = 1.5.
- Checker: compactness findings are R7.3 (info), consistent with the house rules (their R8 = blocks).
- M2 (all arms, dev, live, code eaac935) finished: every arm 22/22 electrically exact except one-shot direct 17/22
  (direct_loop 22/22).
- Integrity review workflow of the round-6b code (5 reviewers + one skeptic per finding): 43 findings, 41 confirmed
  (0 critical, 15 major); results/r6b/integrity_review.json. Fixed by cause (src + scripts):
  direct baseline offered 3-terminal MOS glyphs for any bulk (writer filled the bulk in silently -> exactness
  inflated; now only when binding.three_terminal_ok under the circuit's rails); checker R3 horizontal-axis pairs
  needed a vertically flipped transistor symbol the engine never draws (alignment only now), R1 checked non-physical
  paths (now only branches entered drain->source / source->drain / c->e / e->c), L3 missed rules-draft fallbacks
  (engine_info.fallback: rules rung >= 4, plan >= 100; message names the unroutable nets), R2 exempted every
  gate-only port incl. main inputs (now bias/clock roles only); replay_tag disambiguates same-named cells by the
  devices the reply plans and prefers plan_loop's reply; stale cache locks are not waited on; finalize policies are
  validated and 'version:N' refuses non-exact versions; tool budget never blocks finalize/show/status; Job marks a
  cell done only when something was delivered; re-opening a delivered child restores ITS delivered drawing in the
  shared editor dir; Session.load resolves files in the session dir; edit versions use their base's sidecar and
  fidelity; an ops action's intermediate redraw is not a selection candidate; label-instance drawing ops after a
  redraw in the same action are rejected; insert_row removed (empty rows are dropped by design), insert_col must
  open room; code version stamped at session start; CLI `run --driver agent` uses the Claude Code MCP driver for
  Claude Code profiles; the bound MCP server has no `start`; agent cwd outside the repo, timeout scaled, cost
  recorded; review prompts no longer depend on the selection rule (derived housesel/last arms exact again);
  r6_evaluate subset restriction only with --subset (round 6), r6_reselect keeps model_failed and treats a rules
  fallback as no plan, r6b_compare wins/losses for lower-is-better metrics, r6b_metrics honours re-verification and
  the version's engine_info and reports warnings_common (one pair set for every arm), the strict fidelity audit uses
  the outer-contour edge. tests/round6b/test_review_fixes.py.
- Consequence for M2: its drawings were made and selected with the pre-fix checker (spurious R3/R1 warnings in
  feedback/selection on stacked pairs) and the direct arms with the over-permissive library. M2 stays a dev
  milestone; its direct / direct_loop arms are re-run after the fix; the final test run uses the fixed code.
- M2 results (dev, 22 pairs, all arms exact except one-shot direct; re-scored with the fixed checker;
  results/r6b/m2/metrics_pre.jsonl, compare_*_pre.md). DF: rules .593, rules_x2 .583, rules_fix .599,
  rules_redraw .599, review .649, plan .733, plan_loop .743, planonly .744, noimg .741, norules .719, nobrief .745,
  housesel .743, last .742, plan_bo4 .772, elk .217. Warnings (one pair set): rules 3.5, plan 1.9, plan_loop 1.7,
  plan_bo4 1.1, elk 24. Paired (95% CI): plan - rules +.141 [.082, .205] 16/2/4; review - rules_redraw +.050
  [.016, .089]; plan_loop - plan +.010 [-.000, .022]; plan_bo4 - plan_loop +.029 [.006, .054]; rules_x2 - rules
  -.010 (n.s.); fix - redraw 0 DF (warnings -0.8); norules -.024 DF (n.s.), +0.5 warnings; picture, brief, edit
  operations, structure-preserving delivery: no measurable effect.
- Direct baseline re-run with the fixed library (bulk rule): direct 16/22 exact (DF .760 on its exact ones),
  direct_loop 22/22 (DF .700, warnings 4.8, area/device 25k vs ours 38k: denser). plan_loop - direct_loop +.043
  (n.s.), warnings 1.7 vs 4.8 (-3.0 [-6.6, -0.1]); plan_bo4 - direct_loop +.072 [.027, .127].
- M3 (judge arms, code r6b-dev 73c8f6a; the 4 samples replayed from M2's cache): plan_bo4_judge (model picks among
  the 4 sample drawings from their pictures) DF .762 vs plan_bo4 (house-score pick) .772: -.010 [-.046, .022];
  judge with vs without pictures: -.001. The picture adds nothing measurable even as a judge of whole drawings.
- Reading: the model's contribution is the floor plan (+.14 DF over the rule search at no loss of exactness); several
  independent plans selected by the automatic house checks add +.04 DF and halve the warnings at the loop's budget;
  feedback on the saved drawing (loop, picture, judge) adds no measurable DF on dev. Next: visual audit of the dev
  drawings (what the metrics miss), then decide the method configuration (plan_bo4 as 'ours'?) before the test run.
- M4 (exemplar arms, dev, live; src identical across the run - the HEAD moved only by result/script commits, so the
  metrics script's "mixed code versions" warning is a false alarm of the HEAD-based stamp, fixed to tree hashes):
  plan_bo4_ex DF .777 vs plan_bo4 .772: +.005 [-.026, +.041] 6/9/7, warnings_common 1.14 = 1.14; plan_loop_ex .757
  vs plan_loop .743: +.014 [-.021, +.046] 11/7/4, warnings_common 1.45 vs 1.73 (n.s.). By group: no consistent
  sign (comparators +.027 for the loop, 5/5 small gains; amplifiers -.034; complex -.005 / -.015). Reading:
  designers' arrangements of OTHER dev families (leave-family-out, 22 dev pairs) do not transfer measurably; the
  exemplar component is not part of the method; kept as an arm and reported. results/r6b/m4/.
- Why the loop adds little (M2 transcripts): the model accepted at once in 9/19 cells and, when it named problems,
  argued them away ("one crossing is hard to avoid without breaking the rows", "the empty column is the deliberate
  gap", "cosmetic") - KEEP_STRUCTURE plus a picture it could not read: complex drawings are 4000-6500 px at scale 2
  and reach the model at about 1568 px (a quarter), so text, jogs, junctions and crossings were invisible. Fix:
  overview + readable tiles of the same saved file for every driver (n2s.xs.tiles). New arm plan_bo2_loop2 (two
  plans, review of the better one, two rounds = the same four calls).
- Defect diagnosis workflow (6 themes from the confirmed M2 audit defects; one agent per theme, read-only, with
  in-process redraws of the saved plans to test each hypothesis; scratch prototypes). Results so far:
  - Ports (14/22 audited drawings): the R2 checker exempted gate-only bias/clock ports, its "inside" test needed
    device bodies on both sides within +-40, port_edge_miss only covered plan left/right ports with the placer's own
    +-60 band, nothing looked at wires; a labelled port net was drawn as a port wired to ONE pin and labels at the
    others (port on one switch, label on its twin); 'auto' ports stood beside their anchor pin between columns;
    unused subckt pins were parked in the top-left corner. Fixes: labelled port nets get a label at every pin and a
    standalone pin at the edge; 'auto' ports go to the edge on a side with a clear straight run (no other net
    predicted to cross), else a standalone edge pin + the name on the routed net (bar midpoint), and if no name fits,
    the edge pin is wired into the tree (found by the hierarchical CLI test: cdb_wl top cell lost three pins);
    L/R ports use a contour band of one row pitch unless a crossing is predicted; straight taps into the trunk first;
    unused pins in the interface column with a 'not connected' note; checker R2 = outer contour (blocked / bay /
    mixed / parked) for every port, the same definition for the metric. Prototype over 19 flat dev pairs: blocked
    21 -> 1 (i2n_096, a plan cause), mixed 8 -> 0, bay 9 -> 0, exact 19/19.
  - Text (5 pairs with parameter text on leads, names against jogs, cell pin names on stubs): the reserved box IS
    what xschem draws, but it sat 2 units from the drain/source line (1 unit of white after the stroke); lattice
    blocking let wires run 1 unit from text; one-line vertical passives reserved the right side while the writer
    mirrored the text left; cell instance text was reserved beside the body but drawn above the corner (wires through
    'OPAMP_SE'); pin names at 0.16 on the stubs; R7 shrank text boxes and skipped the owner's own symbol. Fixes:
    TEXT_GAP 6 for side and above text (engine boxes, drawio styles), mirrored one-line boxes, cell text box where it
    is drawn, a 3-unit router halo, pin names 0.2 inside the body (none on +/- inputs and the tip output), value-less
    legend lines dropped; checker v3 adds device-text clearance (3 units from any wire or symbol line).
- Defect fixes, engine-only dev stages (replayed round-6 first plans; metrics with the CURRENT checker v3 for both;
  baseline runs/r6b_dev/s10_base = r6b-dev code):
  - Regressions found and fixed on the way: (1) the rule baseline's search re-selected worse arrangements once the
    port policy changed (designer objective 18.5 -> 23.5 on ex_high_speed_comparator; DF .848 -> .513) and once the
    cell-name box moved (i2n_016). Fix: Engine.rules_draft selects under realize.round6_text_geometry() with every
    round-6b switch off (port_edge_auto, label_port_edge, port_band_pitch, label_pieces), then redraws the chosen
    arrangement with the current engine - the baseline's selection is exactly round 6 (idx/objective identical on the
    three probe pairs). (2) Standalone edge pins whose post-route name could not be placed were disconnected (CLI
    hierarchical test): the pin is then wired into the tree; single-pin nets get the edge pin only when their name
    fits (dry run). (3) A 3-unit router halo around text split nets in dense rows: removed (the 6-unit gap suffices;
    the checker still flags wires within 3 units). (4) A two-line cell-name box beside box cells blocked the first
    side pin's escape: names beside the body only when no pin on that side lies in those rows, else above the corner.
    (5) Two runners wrote to s11 (a launch I took for failed was running): s11 discarded, s12 run cleanly.
  - s12 (ports + text + labels + checker v3): plan DF .729 -> .736, warnings 13.1 -> 1.1, port-edge misses
    1.5 -> 0.1, all exact; crossings 1.68 -> 2.05 (label pieces add wires; SC filters).
  - s13 (+ rows variant, label-piece variants arbitrated by the house review, area tie-break, pitch ladder stops on
    pitch-independent failures, all-label fallback at the small pitch first): plan DF .729 -> .759 (medium .774 ->
    .816), warnings 13.5 -> 1.5, area/device median -10% (extent of everything visible), exact 22/22; crossings
    1.68 -> 1.96 (open; routing work in progress). Rule baseline (same selection as round 6, drawn by the current
    engine): DF .597 -> .619, warnings 19.5 -> 4.5; crossings 2.2 -> 3.0 and area +13% (no variants on that path).
  - Certificate false alarms fixed: declared pins with no device pin (sc_cmfb vdd/vss) are drawn by the engine in
    the interface column (was RailMissing at every pitch -> uncertified at the widest pitch; now certified at rung 0,
    exact); a cell's view marks every drawn cell's definition as drawn (cdb_wl top cell: cards mismatch at every pitch
    -> certified at rung 0; all four cells exact through xschem + Netgen).
- Routing branch merged (agent report: port taps on the lead level + mirror-consistent anchors, junction spacing with
  a fallback, rip-up trade-off pick drawn as a variant for the compact layouts, vertical passives hanging below their
  switch line, checker routing findings as cost-bearing info findings: named crossings / expected latch X, jogs,
  junction spacing, crossing beside a node, wires beyond the rails, detour, tap symmetry; R6/R3 false positives;
  on its own branch: all 22 dev drawings exact, jogs 48 -> 12, close junctions 10 -> 1, tap asymmetries 8 -> 0, bends
  511 -> 429). Merge conflicts resolved: variants = uniform / compact / compact rows x label pieces + the trade-off
  pick on compact; score = errors, warnings, routing cost, bends, labels, area, aspect. Rule search still selects as
  round 6 (probe idx/objective identical).
- s14 (all fixes except bulk): plan DF .729 -> .754, warnings 13.3 -> 1.3, bends 31.2 -> 27.0, area/device median
  54.1k -> 48.0k (-11%), exact 22/22; crossings 1.68 -> 2.09 (complex 3.3 -> 6.0: i2n_039 4 -> 8 where the trade-off
  pick runs net5 straight across instead of looping it under the ground symbols, cdb_lfa SC filter 4 -> 8 with label
  pieces). G5's raw crossing count is too crude once loops and detours are scored; the visual audit arbitrates.
- Bulk branch merged (agent report: strap symbols nmos_bs3/pmos_bs3 for source-tied bulks with the bulk netlisted as
  the source by construction, BJT substrate on node 0 drawn 3-terminal under one canon on generator and verifier,
  model token stated once by the legend, bulk-only nets named at their bulk pins, bulk exit lanes, rail pin join,
  declared bulk default 'nmos bulk = N' with its reader, bulk findings B1-B7; on its branch all 22 dev drawings exact,
  bulk wires on gate rows 37 -> 0, rail glyphs e.g. i2n_039 32 -> 22, SC filters 22 -> 10 / 17 -> 11; the one score
  rise is ex_double_tail's new R1.4 'ground above supply' finding, a plan cause). 116 tests pass; rule-search
  selection unchanged. Stage s15 (everything) running; an independent review workflow (5 dimensions, a skeptic per
  finding) runs over the whole defect-fix diff before anything is merged into the branch.
- s15 (all defect fixes incl. bulk and routing; engine-only, replayed first plans; same checker v3 for baseline and
  fix): plan DF .729 -> .754 (amplifier .905 -> .972, comparator .692 -> .717, medium .774 -> .807, complex .454 ->
  .470; no type down), warnings 15.8 -> 1.3, R7 12.3 -> 0.3, bends 31.2 -> 23.6, area/device median 54.1k -> 47.9k,
  port-edge misses 1.5 -> 0.1, exact 22/22; crossings 1.68 -> 1.86 (loops and detours traded for crossings where the
  checker's routing findings prefer it). Rule baseline (round-6 selection, drawn by the current engine without variant
  arbitration): DF .597 -> .622, warnings 21.9 -> 2.1, all-label fallbacks 3 -> 0; crossings 2.2 -> 3.6 (power
  management 0.7 -> 2.8: label pieces wired without arbitration) - the same-engine comparison for the floor plan is
  plan vs rules_redraw (the rule arrangement through the plan path, with variants). results/r6b/s15.
- Independent review of the whole defect-fix diff (43f81de..aa4b865; 5 reviewers - electrical soundness, selection
  and scoring integrity, checker false positives, geometry robustness, prompts/protocol - and one skeptic per
  finding): 39 findings, 32 confirmed after verification (none critical after verification; 2 major: the pitch-ladder
  stop could skip the all-label fallback - three reviewers found it - and labels hung on a loop hid beyond_rails).
  Main themes: (1) the rule search is not bit-exact round 6 in three corners (draw.io vertical text mirroring and the
  middle-first label ordering ignore the round-6 context; the engine-drawn unconnected pins have no switch; cell views
  let two hierarchical rule drafts certify - a verifier fix kept for every arm and documented); (2) checker false
  positives (beyond_rails frame from an op-amp's mid-height supply glyph, clocks like VCLK1 outside the checker's clock
  set, cell pin names written 2.98 units from the line, nets named by symbol role on reversed switches, empty-region
  search returning a thin band); (3) fairness - ELK and the direct baseline lacked the new symbol rules (strap, 3T BJT,
  declared bulk default) that the v3 checks reward; (4) model-facing texts contradicting each other or the engine
  (R7.2 vs R3.2, R6.3, labels at every pin, the norules ablation receiving R6 conventions through PLAN_SCHEMA, wire
  advice on clock rollbacks); (5) 'honoured' silently redefined; r2 profile not bit-identical; record metrics of the
  rules redraw; selection-key drift between Session.select and r6_reselect. Fixes in four groups: text (done), engine,
  checker/house writer, baselines (three agents in worktrees rvA/rvB/rvC). results/r6b/review_defect_fixes/.
- Review fixes merged into r6b-fix2 (text group by me; engine group rvA; checker / house-writer group rvB; one clock
  predicate recognize.clock_like now shared by realize._label_pieces, the checker, the variant ranking, fidelity and
  the feedback): 150 tests pass. Corrections to earlier log lines: (a) "rule-search selection unchanged" holds for the
  probe pairs and every flat pair, but NOT for hierarchical top cells whose round-6 candidates were all uncertified
  because of the cards false alarm - the cell-view fix (kept: it fixes the verifier for every arm) lets the cdb_wl top
  cell's rule search certify a different candidate (idx 0 -> 23); sc_cmfb is back to the round-6 selection (idx 0)
  since the engine-drawn unconnected pins now have a switch (declared_pins) that the search turns off, and its
  redraw certifies at rung 0. (b) fidelity 'honoured' in the s12-s15 engine.json records used the relaxed view
  (only clock rollbacks); it is restored to the round-6 meaning and recomputable offline from label_rollbacks;
  the relaxed view is now 'honoured_wires_ok'. (c) Profile r2 is byte-identical again (golden hashes of 43f81de).
- s16 (everything incl. review fixes; replayed first plans; checker v3 final for both sides): plan DF .729 -> .754
  (medium .774 -> .807, complex .454 -> .470, simple = .849), warnings 15.8 -> 1.1, R7 12.3 -> 0.2, bends 31.2 ->
  23.5, area/device median 54.1k -> 47.9k, port-edge misses 1.5 -> 0.1, exact 22/22; crossings 1.68 -> 1.86. Rule
  baseline (round-6 selection, current drawing): DF .597 -> .624, warnings 22.0 -> 2.0, all-label fallbacks 3 -> 0;
  crossings 2.2 -> 3.6. ELK baseline (now the engine's symbol rules): exact 22/22, warnings 33.7 -> 23.9, crossings
  38.1 -> 29.7, DF .217 -> .219. The ELK failure on cdb_rf_oscillator reported by the baseline agent does not
  reproduce through the bench runner on the merged code (exact). r6b-fix2 merged into the branch; 163 tests pass.
- M5 (all arms, dev, live, one code version 270dc22 + scripts; results/r6b/m5): every arm 22/22 exact except
  direct 20/22 and direct_loop 21/22. DF: rules .624, rules_redraw .624, review .704, plan .757, plan_loop (ops)
  .757, planonly .773, noimg .759, norules .722, nobrief .803, housesel .756, last .756, plan_bo4 .770,
  plan_bo2_loop2 .751, direct .722, direct_loop .722, elk .219. Paired (95% CI): plan - rules_redraw +.133 [.062,
  .200] (the model's floor plan, same drawing path), crossings -1.6; review - rules_redraw +.080 [.041, .122];
  plan_loop - plan: DF +.000, crossings -0.45 [-0.91, -0.05]; planonly - plan: warnings -0.64 [-1.23, -0.18];
  bo4 - plan: warnings -0.41 [-0.77, -0.09]; planonly - bo4: DF +.003, warnings -0.23, crossings -0.18 (n.s.);
  norules: warnings +0.68 [+0.18, +1.27] (house rules useful); noimg: no consistent effect; housesel / last: none;
  plan_loop - direct_loop: DF +.031 (n.s.), warnings -0.95 [-1.76, -0.24].
  Two components were harmful and are redesigned by cause:
  (1) Edit operations: offered ops, the model never revised (26 ops actions, 0 revisions); a revision gained more
      (house score -1.38 vs -0.82 per action) and the revise-only loop ended with fewer warnings than the ops loop
      (+0.41 [+0.09, +0.91] for ops). The method's loop now revises whole plans; the ops loop is the ablation
      plan_loop_ops; ops stay a tool of the CLI / MCP / agents, whose texts now steer structural fixes to revisions.
  (2) The brief: nobrief - plan_loop DF +.046 [-.001, +.103], concentrated in both SC filters (.465 -> .732, .454 ->
      .707), where the recognizer hints were wrong (a phi1 and a phi2 switch sharing a node as 'differential pair'
      and 'symmetric pair'). Fix in the analysis layer (the rule search's recognizer is untouched): clocked switches
      (recognize.clock_like on the gate) are never differential pairs, and symmetric pairs come from the mirror
      symmetry about the differential ports (vinp<->vinn, voutp<->voutn propagated through same-kind/model/size
      devices): the SC filter now reads m0<->m14, m3<->m11, m7<->m10, m6<->m12, m4<->m8, m5<->m9 and the capacitor
      pairs. i2n_096's gap is sampling variance (its hints were empty; the revise-only loop reached the nobrief DF).
  Next: M6 = the redesigned loop and its ablations on dev, live (plan_loop, noimg, nobrief, norules, ops, bo4).
- 2026-11-08 (user direction: reproduce the official drawing, SOTA against external frameworks only). DF loss on
  M5 by term (plan_loop, 22 pairs): position terms .17 (tau_y .046, ari_col .049, ari_row .040, tau_x .036), label_f1
  .035, pair_recall .024, port_side .012. Findings and components (worktree branch r6b-sota, not yet merged; M6 runs
  from the main checkout):
  (1) Fully differential amplifier polarity (cells._fd_polarity_order): both dev SC filters were drawn upside down
      (tau_y -0.85..-0.89 in every plan arm; +0.82/+0.89 without the brief). Cause: the OTA cell symbol listed vinn
      above vinp (declared order) with voutn above voutp, so the input half on top was the net64 half while its
      feedback capacitor ended at the bottom output; the brief told the model that order and it followed. The
      designer's symbol has + input and - output on top (the top path inverts). Now: + input above -, - output
      above +, for fully differential amplifiers only; the named pair keeps +/- marks beside a bias input.
  (2) Designer label convention (engine.policy_labels, Repr/ProbeConfig.label_policy, ablation arm
      plan_loop_nolabelpol): the 22 dev references label clocks/phases (5 pairs), one named reference (vref2) and
      split input ports, never an anonymous internal node; our plans labelled net4/net9 (i2n_007), net1/net8/net9
      (i2n_039), net11/net43/net90 (ag_1049) -> label_f1 = 0 on pairs whose reference has no label net. Anonymous
      planned labels are now wired (the router still labels a net it cannot complete); house rule R6.2 and the plan
      schema say so. Engine replay of the M5 first plans (stage s17): DF i2n_039 .600 -> .720, i2n_007 (bo4) .573 ->
      .655, ag_1049 .531 -> .555; crossings rise on those pairs (ag_1049 2 -> 9 for the replayed plan, which was
      made for labels); a live run decides the trade-off.
  (3) Convention-score selection (PMOS above NMOS, supply side up, inputs left of outputs, mirrored recognised
      pairs, no anonymous labels) tested offline on the M5 version pools: bo4 .829 vs house .829, 7-plan pool .804 vs
      .808 (oracle .857/.870): no gain, not adopted. Medoid selection earlier: +.008 on the 7-plan pool, not adopted.
  (4) Structure-aware exemplar retrieval (exemplars.signature/similarity/pair_of): by category alone 29 of 96 test
      pairs (kinds absent from dev), the dev current mirror and oscillator and every hierarchical cell got none.
      Now: the pair's category first, ranked by structure x size, the rest by structure; cells by structure.
  (5) Cell rail pins by connectivity (cells.classify_ports): the cdb_wl latch cell drew vps on the right edge as an
      output; PMOS / NMOS well ties and children's rail pins now classify supply / ground.
  (6) Rail inference R3 (vendored I6 + n2s.roles): ag_642's net42 (fed through R2 from net8) was a supply rail and
      the brief said so; a net with a resistor / inductor to a non-rail node is internal. Dev: only ag_642 changes.
  (7) EEschematic merged as arm 'eeschematic' (agent branch r6b-eesch): dev live check ex_telescopic_ota exact, DF
      .836; ag_605 exact, DF 1.0. Calls are now keyed by circuit (no reply shared across circuits).
  Partial M6 (15 common pairs): plan_loop .799, nobrief .828, noimg .796, norules .734, ops .802, bo4 .800, direct_loop
  .752, rules .629, review .726, elk .201. The brief still loses on cdb_wl (stage framing: preamp beside the latch;
  the designer stacks the latch above it), cdb SC (polarity, fixed) and ag_642 (net42, fixed); a diagnosis workflow
  on the remaining cases runs.
- Brief diagnosis workflow (wf_09bf7ec4-0f8; 7 dev pairs, one diagnosing and one refuting agent each):
  misleads - i2n_007 (hint pairs in name order read as left/right: 7 of 8 with-brief first plans put the net17 half
  left, the designer the mirror's diode half; adversarial check: holds), cdb_wl (box latch, missing latch branch,
  no port twins in1/in2 - out1/out2, stage hint + drive graph -> stages left to right; the designer stacks them),
  ag_642 (only the false net42 rail and what was derived from it); helps - ag_378 (branches, drive graph and
  symmetric pairs bring the first plan to the designer's arrangement: .876 vs .592); variance - ex_double_tail
  (identical first plans, the loop diverges), ex_SC (which half on top; R3.2 '+ half above' was undefined).
  i2n_039: the brief hurts there beyond variance (first-plan column-order tau .07-.58 with the brief over 9 plans,
  higher without), but the attribution to capacitor paths in the branches is NOT supported by the check; the
  capacitor exclusion stays as a correctness fix (no DC path through a capacitor), not as the explanation.
  Changes: DC branches, capacitors no drivers, numbered port twins, cell supply-to-ground channel, diode-first
  mirrors, a note that hint order is not a placement, stage hint removed, R3.2 polarity wording. Direct test: s18
  (plan_bo4, four first plans with the new brief, on i2n_007, i2n_039, cdb_wl, ag_642 and both SC filters).
- Brief diagnosis, adversarial checks (one refuting agent per diagnosis): confirmed - ex_double_tail (variance),
  ex_SC (variance in which half is on top; settled by the polarity convention), ag_642 (net42 rail; a redraw with
  only M7/M8/M11/M12 under M9/M10 gives DF .627), i2n_007 (the brief flips which half goes left: 13 of 14 with-brief
  first plans put M1 left vs 3 of 3 without; but across the dev set the first-listed pair member lands left equally
  often with and without the brief, 114/186 vs 110/183, so hint order is NOT a general cause); not confirmed -
  i2n_039 (systematic harm, first-plan column-order tau .07-.58 with vs .60-.70 without, but not the capacitor
  lines), cdb_wl (not systematic: 2 of 4 m6 bo4 samples with the brief drew the designer's stacked arrangement),
  ag_378 (the brief's help is real at the arm level, the attribution to particular sections is not isolated).
  Reading: the brief's net DF effect is partly sampling variance and partly content not isolated by whole-brief
  ablation; the changes made are correctness fixes (false rail, no-DC branches, missed port twins, cell channel,
  hint order note, wrong stage hint), and M7's nobrief arm measures their net effect live.
- s18 (merged code, plan_bo4, live): every SC-filter sample upright (tau_y +.71..+.94; was -.85..-.89 with the
  brief), DF ex_SC .683/.712/.724/.699 (M5 .454, M6 .502), cdb SC .615/.702/.714/.691 (M5 .465, M6 .414).
- M6 final (results/r6b/m6): plan_loop .750 vs nobrief .799 (-.049 [-.107, +.005]), noimg .746 (+.005, warnings
  1.18 vs .86), norules .725 (+.025, warnings 1.18 vs 2.36), plan .756 (loop -.006, warnings 1.18 vs 1.59), ops
  .754, bo4 .761 (warnings .41), direct_loop .722 (+.029 [-.026, +.080]), review .710, rules .624, elk .219.
- M7 launched (merged code 4ab1cc5): runs/r6b_dev/m7.sh.
- s18 complete (merged code, plan_bo4 = four independent first plans with the new brief, live), mean first-plan DF
  per pair, new brief / M6 old brief / M5 old brief / M5+M6 no brief: i2n_007 .692/.681/.607/.750, i2n_039
  .665/.532/.545/.637, cdb_wl .425/.366/.268/.540, ag_642 .591/.545/.549/.617, ex_SC .705/.580/.509/.580, cdb SC
  .680/.515/.463/.704; mean .626 vs .537 (old brief) vs .638 (no brief, old code): on the six pairs where the brief
  had hurt most, the gap to no brief shrinks from -.10 to -.01. cdb_wl stays the exception (samples .472/.379:
  the preamp beside the latch box). M7 measures brief vs no brief on the same new code over all 22 pairs.
- Convention mining workflow (wf_71a54399-6b7; 13 mining agents on the dev pairs below DF .95, one synthesis, 51
  candidates, one adversarial check per candidate against ALL 22 dev drawings): adopted into the house rules (post-M7
  branch) - C27 anonymous / forward / stage-output nets are wires (16 support / 0 contra; R6.2, R6.3), C10 a
  differential signal keeps its side through every block (13/1; R2.5), C18 single devices of a core inside it on the
  axis (13/1; R3.2), C1 stacking level from the branch's own rail, one ground baseline per block (12/2; R1.3), C11
  separately drawn port nets named at every piece (11/2; R2.3, kept consistent with the engine's one pin glyph per
  port), C46 input and feedback networks of an amplifier share rows (9/0; R8.2), C35 output / conversion branches
  beside the core in its band (8/0; R8.1), C2 pair / mirror row sharing over stacking level (8/1; R1.3), C25 bias leg
  directly left of the block it biases (8/1; R5.1, R5.2), C28 named nets at each use, no wire fallback across the
  drawing (7/1; R6.1), C6 series passives vertical in their branch (8/2; R1.6), C38 bandgap output branch and start-up
  block (4/0; R8.6), C48 series switches horizontal, phase above (4/0; R8.7), C40 feedback elements over the
  amplifier (3/0; R8.2), C16 stacked-channel ports in one column (3/0; R3.2), C22 double-tail second-stage pair
  outboard (2/0; R4.3). Not adopted: candidates with many contradictions (C19 12/5, C13 5/8, C30 11/7, C33 14/7,
  C9 10/5, ...) or single-drawing support (C5, C7, C8, C14, C20, C21, C31, C32, C49, C50, C51). These rules come
  from the dev drawings, so a dev run with them is an in-sample sanity / regression check; the test split measures
  them.
- M7 final (results/r6b/m7): plan_loop .822 vs direct_loop .775 (+.047 [+.018, +.077], W/T/L 13/4/5), EEschematic
  exact 8/22 (+.198 on those 8), ELK +.604; house rules +.074 [+.025, +.125], brief +.019, marks +.017 over the plain
  picture, loop +.014 (crossings 1.32 vs 2.0, warnings .73 vs 1.0), exemplars -.018 (left out of the method), the
  label-convention engine guard idle (rule text already prevents anonymous labels).
- M8 (post-M7 house rules with the mined conventions, in-sample on dev): plan .835, plan_loop .833 (warnings .77,
  crossings 1.45), norules .734 (house rules +.099), plan_bo4 .839 (warnings .68); 22/22 exact everywhere. Method
  for the test run: plan_loop (Claude plans, reviews the saved drawing, revises, re-verifies); plan_bo4 is the
  comparable-budget control. Frozen at tag r6b-final.
- 2026-11-15 frozen test run (runs/r6b_final), interim on 48 complete pairs (scripts/r6b_metrics.py): plan_loop DF .699
  (48/48 exact), direct .731 (45/48), direct_loop .723 (47/48), plan_bo4 .724, plan_loop_ex .725, norules .725,
  noimg .713, plainimg .714, nobrief .713, rules .618, elk .226, EEschematic 9/48 exact. First plans (44 flat
  pairs): full .725, norules .746, nobrief .732, ex .745, bo4 samples 2-4 ~.748, direct_loop .748; loop: marked
  -.011, plain +.005, noimg +.001 (warnings 2.36 -> ~1.55). Structure-selection theta sweep: no effect.
- Offline consensus (MBR) among bo4 samples: dev m8 .866 vs house .864 (oracle .883); frozen-test bo4 .748 vs .738
  (oracle .782).
- Router outer-band cost (wires beyond the rails pay per step) as an extra variant: every band variant scored worse
  by the house checker on the 4 complex dev pairs (loops traded for crossings); dropped.
- Protocol change (HANDOFF section 4): original test split -> development data; fresh locked test2 (48 pairs).
- E1 (runs/r6b_v2dev/e1, v2 code; first plans only, 102 development pairs = 19 dev + 83 original-test; exemplar pool =
  117 development drawings, leave-family-out): full prompt (rules, no exemplars; frozen-run first plans) .748,
  no rules .732, rules + exemplars (plan_ex) .751, exemplars without rules .745. Original-test pairs: .722 / .728 /
  .728 / .730 (all within .01); dev pairs: .858 / .753 / .849 / .812 (rules in-sample). Paired: plan_ex - full
  +.003 [-.015, +.023] (W/T/L 32/46/24), plan_ex - norules +.018 [-.007, +.044]. Single first plans are noisy
  (per-pair spread up to .2); v2 keeps rules + exemplars and reduces variance with 4 samples + consensus.
- test2 locked: 48 pairs (amplifier 12, comparator 5, oscillator 5, rf 5, power 5, SC 4, hierarchical 4, mirror 3,
  filter 3, diff pair 2; complex 10 / medium 26 / simple 12; AnalogGenie 41 / Image2Net 7); 10 candidates rejected
  by the drawing review (broken source netlists, reasons in TEST2_SELECTION.json); every annotation checked by a
  second Claude verifier (6 pairs with small fixes, no name-mapping error; TEST2_VERIFICATION.json).
- M9 (runs/r6b_v2dev/m9): v2 end-to-end check on 12 varied development pairs (complex, hierarchical, black box).
- M9 (12 hard development pairs, v2 end to end): all 24 jobs exact; v2 .635 vs frozen v1 .619 (n small).
- v2 frozen at be248da; test2 run 16:08-21:00 UTC (usage limit 18:32-19:00: 14 jobs moved to _ratelimited and
  re-run; one job raced by two restarted runners re-run alone; runner lock made atomic). Final numbers: HANDOFF s.4.

## 2026-11-16 (v3 / v4 development checks, test3)
- v3 dev replay (runs/r6b_v3dev/p; 118 development pairs, pinned plan_ex first plans; plan_ex_p2 = v2 engine,
  plan_ex_p3 = v3 engine): all exact; DF .7303 / .7294; warnings 3.61 / 2.08; labels 1.87 / 1.12; crossings
  2.48 / 2.91; bends 22.7 / 24.1. Blind audits on 24 of them (results/r6b/v3dev): v3 vs v2 official 17/3/4,
  readable 17/3/4, acceptable 17 vs 8 (complex 6/1/1); v3 vs direct_loop official 8/2/14, readable 5/3/16,
  acceptable 8 vs 15 (complex official 5/0/3, readable 2/0/6; medium 3/2/11, 3/3/10).
- v4 component (script finishing) implemented: llm_direct.from_schematic / restore_text / finish_annotate,
  Workbench get_drawing / set_drawing, loop Arm.finish, CLI drawing / setdrawing, cache mode replay_plan; round trip
  of the 24 audit pairs' engine drawings exact (scratchpad check); i2n_016 live: 2 revisions, both exact, house score
  6.3 -> 1.8, the op-amp moved between the PMOS row and the resistor bridge as in the official figure.
- test3 complete: 47 pairs; 18 rejections (broken source netlists: missing supply / centre taps, merged nodes,
  floating gates, shorted devices, different circuits); 11 annotation fixes by the verifier in 8 pairs.
- v3 branch merged into the session branch (9fe4ba1).

## 2026-11-16 (v4 dev decision, freeze, test3 run)
- Dev (24 audit pairs): plain finishing vs unfinished 14/8/2, 18/5/1; vs direct_loop 11/3/10, 8/5/11. Checklist
  finishing (3 rounds) vs plain finishing 12/5/7, 12/7/5 (accepted 16 vs 13) -> adopted; vs direct_loop 8/5/11,
  9/5/10. v4 end-to-end plumbing on 4 dev pairs (incl. hierarchical) exact.
- v4 frozen d46757d; test3 run 00:25-05:10 UTC (4+3 model workers, 3+2 external, 1 CPU; usage limit 02:58, reset
  04:30, 15 jobs re-run). Finalize: 188 derived jobs, 658 delivered drawings re-verified (48 not exact: external
  methods), 940 evaluation records.
- test3 numbers: see HANDOFF s.4; tables via `scripts/r6b_make_tables.py --method v4 --split test3 --pref ...`.
- v4 on the validation split test2 (runs/r6b_test2 arm v4, 05:33-06:31 UTC; derived v4_nofinish): 48/48 exact; DF
  .688 vs Script+L .652 (+.037 [+.006, +.070]), complex .61 vs .54; finishing +.006 DF; audit vs Script+L 12/7/29
  official, 14/7/27 readable, accepted 25 vs 27. Paper results section, abstract, intro and conclusion rewritten
  for test3 (final) + test2 (validation); 6 pages + references.

## 2026-11-16 (round 6c start; weekly limit)
- Judges' main complaint on test3/test2 (ours vs Script+L): spacing (21 of 25 readability losses mention empty areas
  / stretch). Measured: area per device ours 33k vs Script+L 26k (test3 mean), bends 12.4 vs 9.0.
- Band compaction (n2s.compact) + area target in the finishing prompt; dev arm plan_ex_p3f3c.
- test4 selected (47; amplifier 18, oscillator 9, comparator 7, RF 7, hierarchical 2, power/mirror/SC/diff 1 each;
  AnalogGenie 40, Image2Net 7; no complex candidates left).
- 07:11 UTC 5-hour limit, then the WEEKLY limit (resets 2026-11-21 21:00 UTC): dev run f3c 11/24, test4 annotation
  agents stopped before writing anything.
- Pooled component analysis (test2 v2 ablations + test3 v4 ablations, 95 circuits): plan +.166 [+.126, +.206];
  loop warnings -.58 [-.99, -.25]; house rules warnings -.72 [-1.21, -.23]; samples +.014 [-.004, +.035]; exemplars
  +.010, brief +.004, picture +.001 (ns); consensus vs house pick .000 [-.016, +.016], warnings +1.11 [+.59, +1.69].
- Offline selection study on development data (runs/r6b_final plan_bo4, 87 flat circuits with >=2 exact samples):
  house .725, consensus .729 (+.005 [-.02, +.03], warnings 2.26 vs 1.71), hybrids no better, oracle .780.
  Decision: v5 = house-score pick + band compaction (arms v5*); paper ablation paragraph rewritten with the pooled
  evidence.
