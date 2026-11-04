# Round 7 handoff: layout fixes by cause, then a generality test on unseen circuits (read this first)

Continues round 6 (`refine-logs/round6/HANDOFF.md`; same environment: cloud container, `/tmp/claude-0/env.sh`).
Keep §4 and §5 current after every step.

## 1. The user's request (verbatim, 2026-11-01; governs round 7)

> 为啥小电路里，我绿色圈里标的这个线，他是该有的吗，但是我看到大电路里就没这个线，我不确定，问下你。我采纳你的建议，改好布局方面的问题，然后再验证通用性，需要一批没见过的电路测试。最后仍然我们的framework要好，确认足够好才行，开始吧

(The question before it: "既然都可以用我们的图在逆转成netlist，在ngspice里等价了，你觉得还需要再改我们的framework吗，他是不是已经足够好了其实，还是说可能也有瑕疵" - answered: electrically the drawings are right; the layout still differs from the official drawings on about a third of the pairs.)

In plain terms:
1. The green-circled line in the small primitive drawings is the body-to-source tie inside the `nmos_lt3` / `pmos_lt3`
   symbol (bulk = own source). In the large drawings a MOS whose bulk is its own source at a non-rail node is drawn as a
   4-terminal symbol with a separate bulk wire (e.g. the 5T OTA input pair: one wire from m0's body to m2's body across
   the gate line). Make this consistent.
2. Fix the layout problems (by cause, general rules, the no-regression rule over all 55 pairs).
3. Then test generality on a batch of circuits the framework has never seen.
4. Confirm that the framework is good enough.

## 2. Plan

- Phase A (layout, ALIGN pairs only): body-tied glyph everywhere (flag `bodysource`), latch pairs innermost (flag
  `xcinner`), load beside the stack, bias reference placement, the far pairs by cause (diagnosis workflows
  r7-layout-diagnose / -b; per-family findings in `refine-logs/round7/`). Gate: every pair certified, re-verified,
  name-bound, ngspice-equivalent, DF not lower than round 6 beyond 0.02 unless justified and recorded.
- Phase B (generality): the round-3 locked new-source frame NSX-v1 (`data/locked/nsx_v1/`, 274 human-drawn open-PDK
  xschem cells from 55 repositories, hash `d2f8706f...` committed 2026-10-14, never opened by the method developers).
  Protocol in `refine-logs/round7/GENERALITY_PROTOCOL.md` (method frozen and pushed BEFORE the sample is computed;
  one-shot run; fixes after it reported as separate re-runs and confirmed on a second fresh sample). Pipeline
  `scripts/r7_nsx/` (PDK symbols, mirroring at pinned SHAs with hash checks, xschem netlisting as stage 2, C-raw
  inputs, reference annotations from the designer's .sch geometry, designer drawing renders), developed on the NSX-dev
  pool P0 only.

## 3. State

(see §5)

## 4. Open decisions for the user

- Website-repository OTA screenshots (exact, but no licence) - from round 6.
- The 2021 testbench drawings - from round 6.

## 5. Log (newest last)

- 2026-11-01: body-tied glyph trial (flag bodysource, 15 affected pairs): drawings right (5T OTA input pair: no bulk
  wire across the gate line), but the objective then picks other arrangements on 4 pairs (LNA 0.49 -> 0.36, oscillator
  0.37 -> 0.31, cascode CM OTA 0.47 -> 0.43; cascode OTA testbench 0.66 -> 0.77). Latch-innermost trial (flag xcinner,
  8 latch pairs): HSC x2 +0.05, clocked comparators +0.00 / +0.03, unclocked comparator -0.13, cdb DTSA -0.11 (latch
  halves swapped: HPWL cannot tell a cross-coupled pair's two orders apart), oscillator -0.11. Neither kept yet.
- 2026-11-01: record-only fixes from the round-6 review: a primitive-cell candidate's designer cost is never computed
  on its mirror image (`DesignerPool.dco`), block candidates record their base candidate as parent.
- 2026-11-01: diagnosis workflow, telescopic family (findings `/tmp/claude-0/r7/diag_telescopic.json`, to be copied
  into `refine-logs/round7/`): R1 port side judged against the drawing centre (moved by a bias block) wraps the bias
  pins and makes the official bias-left candidates lose; R4 a later flip move undoes the facing current mirror; R3 split
  transistors (Mx/Mxs) not one stack; R2 relation-free blocks put into the top band by compile_intent's stack branch.
- 2026-11-01: implemented behind flags: `facelock` (R4: faced mirrors are not flipped by moves), `portaxis` (R1: port
  side by the pins' own mirror axis; a bias gate bar keeps its pin between the gates), `splitstack` (R3). Trial
  facelock+portaxis on 18 OTA-family pairs: no pair lower; a2019 visio 0.71 -> 0.93, cdb FD telescopic x2 0.71 / 0.72
  -> 0.93, stacked SE telescopic 0.54 -> 0.61, tb 5T +0.06, tb lv-cascode +0.04, tb cascode +0.04, ex telescopic
  +0.03; 18/18 certified, ngspice-equivalent.
- 2026-11-01: diagnosis, OTA / bias family (`refine-logs/round7/diag_ota_bias.json`): reference mirror placement (13
  of 13 official reference mirrors: in the outputs' row, left of them, facing), mirror pairs missed when every device
  has its own size parameters (the five cdb_tb netlists), current flow down series stacks, load-mirror-linked stages
  interleaved not stacked, axis excess per pair, bias diode chains as complete blocks, in-netlist bias voltages joined
  by name, load capacitor at its output node.
- 2026-11-01: implemented and tried: `refmirror` (intent.references from `n2s.intent.reference_mirrors`; objective
  terms ref_miss 1.0 / face_miss 0.5), `pairsizes` (`mirror_pairs.detect(r7=True)`: sizes compared with the device's
  own name masked; partners across kinds on private drain nodes). Trials with facelock+portaxis: refmirror 13 pairs,
  none lower, 5T OTA 0.55 -> 0.82; +pairsizes 7 pairs, none lower, tb cascode 0.66 -> 0.81, tb lv-cascode 0.78 ->
  0.86, tb CM 0.70 -> 0.71. `splitstack` (W_SYM row/column terms): VGA +0.03, VGA-4 +0.04, equalisers +0.01/+0.02 but
  stacked SE telescopic 0.61 -> 0.50 (the whole arrangement turns tall and narrow) - not kept as is.
- 2026-11-01: implemented and tried `loadmirror` (stages joined by a load current mirror get no above/below relation),
  `flowmiss` (objective: the upper device of a private series stack above the lower; templates exempt), `axispair`
  (objective: axis_excess per pair off the main axis). With facelock+portaxis+refmirror+pairsizes on 12 pairs:
  current-mirror OTA 0.70 -> 0.81, tb CM OTA 0.71 -> 0.88; unclocked comparator 0.47 -> 0.44 (its stack proposals
  go away with loadmirror) - to be resolved with the comparator family.
- 2026-11-01: `outnotrail` (an output-named port is never inferred as a rail; DC-DC vout). Diagnoses saved:
  `diag_power_logic.json` (glyph cells as gates in the recognizer, converging input paths for the charge pump, the
  clock generator's latch-with-delay-chains diagram, a ladder template for SC converters), `diag_comparators.json`
  (clock label nets carry no wire length in the leaf, mirror pairs keep their halves, rails redrawn before the
  all-label fallback, the unclocked comparator's latch beside the preamplifier, bridges on the axis).
- 2026-11-01: full gate g1 (55 pairs, BASE = rules+r5+facelock+portaxis+refmirror+pairsizes+loadmirror+flowmiss+
  axispair; snapshot /tmp/claude-0/wt_g1, outputs /tmp/claude-0/r7/gate_g1/) running; workflow r7-implement-rules:
  six work packages in their own worktrees (cmp-place, rails-fallback, logic, ladder, latch-side, bias), each behind
  new flags with trials on its pairs and at-risk pairs.
- 2026-11-01: gate g1 (BASE, 55 pairs, /tmp/claude-0/r7/gate_g1/): 55/55 certified, re-verified, name-bound;
  ngspice 55/55 equivalent, 973/973 mutants as expected; mean DF 0.697 -> 0.723, 11 better, 2 worse: unclocked
  comparator 0.47 -> 0.43 (package latch-side), LNA 0.49 -> 0.21 (bisected to portaxis: a small port change on the
  first candidates sends the search to another arrangement; both far from the official sketch, which draws 10 of the
  30 devices; the RF package's passive-chain rule targets it).
- 2026-11-01: `railaware` (leaf solved in the role map's rail context: vps is a rail), metric fix (a two-terminal
  passive pair reflected with swapped ends is a mirror image; DF always, objective with `endsfree`; only S2D's
  round-6 score changes, 0.55 -> 0.75), port-axis narrowed to pairs drawn as mirror images. RF and wireline
  diagnoses saved; workflow r7-implement-rules-b2: packages rf, wireline (worktrees reset to afa2adc first - the
  isolation created them from main).
- 2026-11-01: NSX pipeline built and reviewed (workflow r7-nsx-tooling; `scripts/r7_nsx/README.md`): pinned PDK
  symbols fetched and verified, closure files verified against the locked hashes (23/23), xschem netlists equal the
  locked stage-2 hashes once the local path in line 1 is normalised (7/7 sim, 7/7 LVS), C-raw inputs, references from
  the designers' .sch (frozen reader, accept screen), designer pictures, an independent C-raw check
  (`check_craw.py`). On 6 NSX-dev P0 cells (development data): 6/6 certified and re-verified, but framework defects:
  P1 PDK passives rejected at ingest (76/274 frame cells have one), P2 a port named gnd merged into node 0 (dropped
  from the drawing), P3 IHP name binding (MM1 vs M1), P4 a MOS with drain = source on a rail breaks routing (all-label
  fallback, 900 s), P7 sky130 sizes shown as 'w=515m', P8 model cards / empty legend lines as clutter, P5 checker gaps
  (patch prepared). DF on the dev cells 0.56 (ALIGN 0.70). Blinding: one P0 cell is also the partner of a ceiling pair
  listed in candidates.json; the guard now refuses every listed id, the cell's outputs are quarantined (not a frame or
  sample cell; disclosed in GENERALITY_RESULTS.md). Workflow r7-generality-fixes: P1-P5, P7, P8 in the framework.
- 2026-11-01: package cmp-place merged (commits a587f9a, e8d3ebc; flags `labelfree` - clock / phase label nets
  carry no wire length in intent proposals' leaves, `halves` - mirror pairs keep their halves, `bridgeaxis` - no
  effect yet): HSC x2 0.754 -> 0.874, unclocked comparator 0.435 -> 0.483 (above round 6's 0.467); 24 other touched
  pairs byte-identical. Applied to every proposal (the diagnosis' variant) the rules broke the clocked comparator
  (0.71 -> 0.57) and the bandpass (0.63 -> 0.41): kept only for intent proposals with a fallback. R7_FLAGS now holds
  the g1 set + labelfree + halves; railaware, outnotrail, endsfree in trial.
- 2026-11-01: packages rails-fallback (flags railtee + railintent: the pitch ladder retried with a local rail glyph per
  pin before the all-label fallback, for intent arrangements; HSC +0.02, charge pump 0.30 -> 0.43; railrun alone not
  kept) and wireline (replicas + chainrows: VGA gain cells side by side; invcolumn + biastee: an inverter-like column
  about its horizontal line, feedback left, load right, bias tees vertical; aspectglyph: the aspect term ignores gate
  flips / wires; TIA 0.50 -> 1.00, adder 0.66 -> 0.87, VGA 0.78 -> 0.94, VGA-4 0.59 -> 0.95) merged. Trial endsfree +
  outnotrail: DC-DC 0.38 -> 0.50 (outnotrail), bandpass 0.63 -> 0.41 (endsfree in the objective) - endsfree NOT kept
  (the metric fix stays). Gate g2 = rules+r5+r7 with R7_FLAGS = the g1 set + labelfree, halves, outnotrail, railtee,
  railintent, railaware, chainrows, replicas, invcolumn, biastee, aspectglyph.
- 2026-11-01: package rf merged (08ea85e; flags stagerow - same-kind pairs on one differential drain pair in one row,
  re-solved only when violated; quad - the Gilbert cell's two source-coupled pairs side by side with nested axes;
  chains - supply-to-node passive chains as one column; splitlabels - cross-half gate nets (LO phases, injection
  gates) by labels; gatenet - gate coupling / bias passives with their transistor's stage, inert devices in a bottom
  block): mixer 0.34 -> 0.66, oscillator 0.37 -> 0.69, LNA 0.21 -> 0.45, bandpass unchanged, 10 other touched pairs
  byte-identical, unclocked comparator -0.007. Gate g2 (running) was snapshotted before this merge.
- 2026-11-01: package ladder merged (flag scladder: a switch / capacitor network without an amplifier drawn as a
  two-rail ladder template; needs outnotrail): DC-DC 0.50 -> 1.00; SC filters byte-identical. R7_FLAGS += the rf
  flags and scladder (gate g3 after the remaining packages).
- 2026-11-01: gate g2 (rules+r5+r7 before the rf / ladder merges; /tmp/claude-0/r7/gate_g2/): 55/55 certified,
  re-verified, name-bound; ngspice 55/55, 973/973 mutants; mean DF 0.701 -> 0.762 (round 6 re-scored with the passive
  metric fix), 21 better, 2 worse: LNA (fixed by the rf merge: chains) and 2-switch equaliser 0.54 -> 0.45 (a label on
  n2 after railaware; the real gap is the switched-degeneration rungs - package rungs launched).
- 2026-11-01: metric fix 2: label_f1 scores only nets that touch a device the reference draws (an official drawing
  that omits part of the netlist has nothing to compare a label on an undrawn net with; positions were already
  compared on common devices only). No round-6 / g1 / g2 drawing changes score; the rf trial's LNA scores 0.53 (was
  0.45 because of a label on net063, which touches only undrawn source-follower devices).
- 2026-11-01: package logic merged (c4c9e85 + merge fixes; flags glyphio - gate glyph cells are gates in the
  recognizer (inputs read, output drives, top / bottom pins rails), logicloop - a latch with delay chains drawn as the
  official logic diagram (anchors in one column, chains running back between them, mirrored gate glyphs), converge -
  two input paths converging on one output stage from opposite edges): clock generator 0.49 -> 0.89, charge pump
  0.30 -> 0.64 (package trial, before the rails-fallback merge), clocked comparators unchanged. Merge fixes: the
  leaf_spec call's indentation in block_leaf_specs, the gatenet aux-block loop over the converge arrangement's
  6-tuples. 127 round-5/6/7 tests pass. R7_FLAGS += glyphio, logicloop, converge.
- 2026-11-01: package generality merged (fixes of the defects found on the NSX-dev cells): P1 PDK passive .model
  cards written by the converter (no flag: a valid netlist was rejected), P2 a declared top-cell port spelled gnd /
  GND keeps its name and direction, node 0 joins it (no flag: a port was dropped), P3 IHP LVS instance names (no flag),
  P4 dsrail (a MOS with drain = source on one rail tied to one rail glyph, as a repair after a failed rung only), P5
  the ngspice checker patch (sky130 simulation-only parameters, gnd = node 0, zero-valued mutants moved off zero), P7
  sizetext (plain-number w / l shown as written), P8 quietcards (type-only model cards carried by their devices, no
  card box; legend lines without keys lose the colon). Dev cells: ingest 6/6, certified 6/6, name-bound 1/6 -> 6/6,
  Netgen 5 MATCH + 1 MATCH_PROPERTY_ERRORS (sky130: simulation vs LVS parameter sets), ngspice 6/6 (108/108
  mutants), all-label fallback 2/6 -> 0/6, runtime 928 / 951 s -> 86 / 835 s; DF 0.56 -> 0.55. ALIGN: byte-identical
  under BASE; patched checker 55/55, 973/973. P6 (PDK symbols / X-form in the drawing's own netlist) not done.
  R7_FLAGS += dsrail, sizetext, quietcards. 140 round-5/6/7 tests pass.
- 2026-11-01: independent review of the generality fixes: P1, P3, P5, P7, P8 ok; P2 ok as code (gnd drawn as a named
  ground glyph; its direction is not drawn - the "ports map back" check takes directions from the input deck; the
  c_e55725e64f16 DF drop 0.61 -> 0.45 is a P2 effect: the gnd glyphs need room for their text); P4 dsrail defect: a
  tie glyph the router could not reach stays in the drawing unattached (c_e93952bb6c34; the ALIGN mixer's round-5 tie
  has the same failure in two unselected candidates); the 2/6 -> 0/6 fallback gain is one cell from P2 and one from
  P4; the dev cells' ngspice gain comes from the checker patch. Workflow r7-generality-followup: remove unrouted tie
  glyphs, a general check that makes a drawing with an unattached rail glyph lose, P2 edge cases (.GLOBAL GND, two
  alias ports), sky130 Netgen simulation-only properties, check_craw alias, README corrections.
- 2026-11-01: gate g3 (rules+r5+r7 at 321ed7c: g1 set + cmp-place, rails-fallback, wireline, rf, ladder, logic;
  /tmp/claude-0/r7/gate_g3/): 55/55 certified, re-verified, name-bound; ngspice 55/55, 973/973 mutants; mean DF 0.701
  -> 0.801 (both scored with the current metric), 25 better, 2 worse: 2-switch equaliser 0.54 -> 0.45 (rungs package),
  unclocked comparator 0.47 -> 0.38 (latch-side package). Largest gains: DC-DC +0.62, TIA +0.50, clock generator
  +0.40, VGA-4 +0.37, charge pump +0.34, oscillator +0.31, 5T OTA +0.26, mixer +0.25, a2019 visio / cdb FD telescopic
  x2 / adder +0.21-0.22.
- 2026-11-01: package latch-side merged (21c91f1; flags latchside - a latch fed through mirror copies of the
  preamplifier's diode loads drawn right of it on its own axis, the beside drawing selected when as sound as the best;
  sidesplit - the side output stage joined to its driver by name, one label per block; sevstep - when every verified
  candidate has severe text, counts within one device text count as equal): unclocked comparator 0.385 -> 0.660 on
  the r7 set (round 6: 0.467); the four other touched pairs byte-identical. R7_FLAGS += latchside, sidesplit, sevstep.
  155 round-5/6/7 tests pass.
- 2026-11-01: the body-tie line (the user's question). bodysource in the candidate drawings changes the objective's
  view and thereby the selected arrangement (on the full r7 set: cdb DTSA -0.22, lv-cascode -0.04, cascode CM OTA
  -0.05, unclocked comparator +0.23): the glyph is a symbol choice, not a layout choice. New flag bodyfinal: the
  CHOSEN placement is redrawn with the body-tied glyph for every MOS whose bulk is its own source (mirrored as the
  selected drawing), kept only if it verifies at no higher rung with no more hard / severe defects
  (`designer_search._body_tie_final`, row['body_tie_final']). Trial on 5 pairs: applied 5/5 (18 devices), DF identical,
  certified 5/5, ngspice 5/5 (60/60 mutants). R7_FLAGS += bodyfinal. bias, rungs and the generality follow-up were cut
  off by the usage limit (partial work committed as WIP in their worktrees) and resumed (workflow r7-resume-packages).
- 2026-11-01: package bias merged (e7ef467; flags biaschain - a diode-connected bias chain stays its own block;
  bandfix - compile_intent's stack branch keeps a relation-free block in the main band, merge keeps the other blocks'
  vertical relations; branchcols + branchrows - the intent's stacked halves of one core, each branch over its series
  partner; biasnames - an in-netlist bias voltage joined by name, generator below the core; biascopy - a bias mirror's
  copy feeding a core diode generator joins the bias block): cascode CM OTA 0.47 -> 0.82, stacked telescopic 0.61 ->
  0.89; only 4 pairs touchable (scan of all 55), the two DTSAs byte-identical. R7_FLAGS += the six.
- 2026-11-01: package rungs merged (28da6c7, 46ae92f; flags rungs - a device or series chain joining two mirror-image
  nodes (switched degeneration R - switch - R, equalising switch, tank inductor, varactor pair, capacitor-bank cell)
  drawn horizontally across the axis, one row each; blockside - a core drawn beside a gate-glyph block is mirrored to
  the intent's port sides; no flag: the horizontal 3-terminal switch glyph's implied bulk in the xschem export):
  2-switch equaliser 0.45 -> 0.95, 4-switch 0.45 -> 0.97, bandpass 0.77 -> 1.00, oscillator 0.69 -> 0.74, clocked
  comparators 0.71 -> 0.77 / 0.59 -> 0.70; the seven at-risk pairs byte-identical. R7_FLAGS += rungs, blockside.
  186 round-5/6/7 tests pass. Gate g4 (all packages but the generality follow-up) launched.
- 2026-11-02: gate g4 (rules+r5+r7 at 6eab278: every package but the generality follow-up; /tmp/claude-0/r7/gate_g4/):
  55/55 certified, re-verified, independently name-bound; ngspice 55/55 equivalent, 973/973 mutants as expected;
  mean DF 0.701 -> 0.849 (round 6 and round 7 scored with the same metric), 30 pairs better, 0 worse, no gate
  failure. No pair below 0.50 (round 6: 13), 3 below 0.60, 36 at or above 0.80 (round 6: 15).
- 2026-11-02: generality follow-up merged (3823bae; railprune - a rail glyph the router could not join is removed and
  the pins named by a label; floatrail - a floating rail glyph makes a candidate lose; no flag: .GLOBAL GND and two
  ground spellings with a kept gnd port, Netgen ignores one-sided simulation-only MOS properties (sky130 dev cell now
  MATCH), check_craw flags a port renamed to node 0, the dsrail test asserts a wired, verified tie; README
  corrections). No delivered drawing changed on the 6 dev cells and the 55 ALIGN pairs (railprune acted only in
  undelivered candidates; 8 base candidates had a floating glyph, 0 with the flags). R7_FLAGS += railprune,
  floatrail. 196 round-5/6/7 tests pass. Final gate g5 on the complete round-7 code next.
- 2026-11-02: final gate g5 (rules+r5+r7 at 246b68a, the complete round-7 code; /tmp/claude-0/r7/gate_g5/, copied to
  results/round7/): 55/55 certified, re-verified, independently name-bound; ngspice 55/55, 973/973 mutants; mean DF
  0.701 -> 0.849 (median 0.874), 30 better, 0 worse, 0 gate failures; below 0.50: 9 -> 0 (the g4 entry's "round 6:
  13" counted the pairs below 0.55), below 0.60: 16 -> 3, at or above 0.80: 15 -> 36. Deliverables byte-identical to
  g4. Deck results/round7/ALIGN_review_round7.pptx (59 slides, DF with the round-6 value in brackets). REVIEW_4 §5.
- 2026-11-02: generality-test tooling finished on NSX-dev P0 cells only: one-shot driver scripts/r7_nsx/run_sample.sh
  (refuses another solver environment; protocol timeout 1800 s per cell enforced by `timeout` on one runner per cell,
  exit codes in logs/run_rc.txt, the summary marks TIMEOUT), review_tiles.py (visual-review images), NSX deck netlist
  panel with the PDK layout-geometry parameters shown as one marked "..." (display only). Dry runs: 2 flat cells every
  step rc 0, certified, Netgen MATCH, ngspice 18/18 each, DF 0.74 / 0.79; timeout path tested at 40 s; 2 hierarchical
  cells (bootstrap switch, inverter_top): ingest ok (flattened 21 / 16 devices), references accepted (sub-block
  symbols scored against the centroid of their flattened devices); bootstrap switch verified in 117 s.
- 2026-11-02: hierarchical cells (before the freeze; NSX-dev P0 only). The dry run on two hierarchical dev cells
  (bootstrap switch, inverter_top) was certified by the framework, but independent name binding failed, ngspice
  DIFFERENT, C-raw check failed, DF undefined on inverter_top. Causes and fixes (commits 3788988, 1294768):
  (1) reader: _flatten_r3's leaf reset a pragma-restored path to one element ('x1/M2',) -> the run's IR spelled
  'Mx1/M2', the deck and the drawing 'M.x1.M2'; (2) spice_ports read the pin comments of sub-cell definitions as
  top ports (switch array 23 for 17; inverter_top drew the inverter's vin / vout as two dangling port pins);
  (3) grammar: a defined subcircuit named like an expression ('ota-5t', 'res-13k') was rejected (bandgap: ingest
  failure); (4) flatten: a PDK passive's body net n2s_b=<net> was not mapped through the instance's pins;
  evaluation: check_craw flattens the designer's hierarchy (a sub-cell's XM5 overwrote the top's XM5), applies the
  deck's name pragmas, reads BJT lines; make_inputs names flattened devices by the converter's leaf map; the
  annotator names a sub-cell symbol by its devices' instance path (was '?x1'); the ngspice check matches a
  flattened name spelled with its letter on both sides. Bootstrap switch after (1) and the evaluation fixes:
  name-bound, ngspice 21/21 devices, 18/18 mutants, C-raw ok, DF 0.38 (sub-cells drawn at transistor level; the
  designer draws them as symbols - a layout limitation, not fixed before the freeze). Flat dev cells unchanged.
  Gate g6 (reader fix only) stopped; gate g7 (all fixes, 1294768) and a six-cell dev run (4 hierarchical, 2 flat)
  running.
- 2026-11-02: gate g7 (all hierarchical fixes, 1294768): 55/55 certified / re-verified / name-bound, ngspice
  55/55, 973/973, deliverables byte-identical to g5. Six-cell dev run (4 hierarchical + 2 flat): bootstrap switch,
  inverter_top, flat cells certified and equivalent; bandgap (56 devices, BJTs) certified but ngspice UNSUPPORTED
  and C-raw drawing check NO (BJT emitter read as a passive body); switch array (42 MOS, 21 sub-cell instances)
  TIMEOUT at 1800 s (profile: ~100% in the router; one candidate's ten failing routed rungs; the 900 s budget is
  checked only between attempts). Fixes (a429bad, 9401683, ac82903): BJT and diode primitives in the ngspice check
  (generic models by polarity; ALIGN re-check 55/55, 973/973), BJT pins by position in check_craw, and the search
  budget now bounds a drawing in progress (ctx._draw_deadline: remaining routed rungs and rip-up rounds skipped,
  all-label fallback; also the body-tie redraw). Re-run on the final code (3 workers): switch array 956 s (rung 5,
  all-label), bandgap 912 s (rung 0), inverter_top 781 s; all three certified, name-bound, Netgen MATCH, ngspice
  equivalent 18/18, C-raw ok; DF 0.20 / 0.64 / 0.16 (sub-cells drawn at transistor level vs the designer's symbols).
  Input-side check of all 101 usable P0 cells: mirror 101, netlist 99 (gf180 not attempted, one Tcl hook), ingest
  97 (2 IHP testbench cells: duplicate instance names, RF-port sources), C-raw 97/97 (after the XX-name fixes),
  references accepted 95/97. Gate g8 (ac82903, the code to be frozen) running.
- 2026-11-02: gate g8 (ac82903 = the code to be frozen): 55/55 certified / re-verified / name-bound, ngspice 55/55,
  973/973 mutants, deliverables byte-identical to g5 (results/round7/ stays the round-7 ALIGN result), slowest job
  507 s. Next: freeze (tag r7-generality-freeze), draw after push + 600 s, one-shot run.
- 2026-11-02: FREEZE and draw. Tag pushes are refused by the session's git proxy (deviation 5, recorded before the
  draw): the freeze is commit dae82b5 on the working branch with marker data/locked/nsx_v1/r7_freeze.json and the
  local annotated tag r7-generality-freeze; T_push 2026-11-02T04:46:59Z (origin head checked); R_test 33597352
  (04:57:00Z); sample data/locked/nsx_v1/r7_sample.json: 51 cells (sky130 S10 M11 L7 H4, sg13g2 S6 M6 L3 H4; 39
  projects, 34 authors; 4-53 devices). One-shot run started 04:57 (scripts/r7_nsx/run_sample.sh, 3 workers,
  /tmp/claude-0/r7/nsx_test). GENERALITY_RESULTS.md §1-2 written.
- 2026-11-02: ONE-SHOT RESULT (frozen dae82b5, attempt 3 after two harness restarts recorded in GENERALITY_RESULTS
  §3): 44/51 ingested, 35/51 certified + name-bound + ngspice equivalent (629/630 mutants), DF 0.438 on 35 cells
  (ALIGN 0.849), no timeout. The hard requirement FAILS. Causes and fixes (db7e8ed, 7c469e5, 69d598d): F1 D/S swap
  keeps per-terminal params (6 cells), F2 unresolved m (1), F3 bus pin lists + name_bound continuation lines (2), F4
  repeated ports (2), F5 IHP rfnmos/rfcmim (2), F6 check_craw (expressions, port rule, xschem spelling). Each cell
  re-run after its fix: certified, name-bound, ngspice equivalent, C-raw ok. Not fixable: 3 Tcl-hook cells, 1
  incomplete netlist, 1 malformed netlist. Gate g9 (7c469e5): byte-identical to g8, 55/55, 973/973. Results in
  results/round7/nsx_test/, deck results/round7/NSX_generality_oneshot.pptx. Running: the sample-1 re-run after
  fixes (/tmp/claude-0/r7/nsx_test_after), the two visual reviewers (workflows whyaf0bym, whkxozjbg), a layout-gap
  diagnosis on the 13 lowest-DF cells (w16xg6415). Next: freeze 2 (r7-generality-freeze-2, marker r7_freeze2.json),
  draw sample 2 with --exclude-sample, one-shot run on it.
- 2026-11-02: SAMPLE-1 RE-RUN after F1-F6 (a68c19e; /tmp/claude-0/r7/nsx_test_after -> results/round7/nsx_test_after/):
  46/51 ingested, 46 certified + re-verified + name-bound, ngspice 44/46 as run -> 46/46 and 827/827 mutants with
  the F7 checker (two dummies drawn D/S-exchanged compared by key; two multistable controls), Netgen MATCH 44 (bus
  pin spelling, F8), C-raw 45 (joined bus port, F3b), DF 0.432 on 42 cells (0.439 on the 35 cells of the one-shot,
  unchanged), median 46.5 s, 7 cells at the 900 s budget. Visual review of the one-shot drawings (two reviewers +
  verifier): 13 distinct confirmed severe defects, all net labels drawn into devices by the preview renderer (V1
  fix). Layout-gap diagnosis (w16xg6415, 15 cells): ~20 small causes (+0.002..+0.011 each on the mean) plus metric
  artefacts (hierarchical references, identical dummies matched by name, pin-list drawings); taken: L1 (TG /
  channel-free MOS never inverter-column halves or seeds), L2 (LC-tank supply). Gate g10 (3abe62b: V1 V4 V5 F3b F7
  F8) FAILED on 2 pairs through V4 / V5 (DTSA 0.53 -> 0.37, SC filter 0.83 -> 0.30): both reverted (8958a10).
  Gate g11 (8958a10): drawio byte-identical to g9 on all 55, 55/55 certified, ngspice 55/55, 973/973, DF 0.849,
  0 worse (previews differ on 27: renderer fix). FREEZE 2 = the commit adding data/locked/nsx_v1/r7_freeze2.json
  (protocol §8); next: push, T_push, draw sample 2 at R_test, run sample 2, then sample 1 again on the same code.
- 2026-11-02: FREEZE 2 pushed: commit c5f16e7 (marker data/locked/nsx_v1/r7_freeze2.json, local annotated tag
  r7-generality-freeze-2), origin head checked equal, T_push 2026-11-02T09:21:18Z. Drawn at 09:31:44Z: R_test
  33602838 (randomness 8dd2f703...), manifest data/locked/nsx_v1/r7_sample2.json (sha256 6d181fb8...): 49 cells, none
  of the first sample's (sky130 S15 M19 L1 H4, sg13g2 S4 M1 L1 H4; the L strata are nearly exhausted after sample 1,
  so the locked moves fill 7 sky130 L slots from M). Run started 09:31:52Z (/tmp/claude-0/r7/nsx_test2, 3 workers),
  then sample 1 on the same code (/tmp/claude-0/r7/nsx_test_after2). ALIGN previews and deck re-rendered with the
  fixed renderer (drawio byte-identical to g9/g11; deck texts identical, 59 slides).
