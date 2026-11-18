# Engine issues found by the oracle arm (fix after the ops builder releases place.py/realize.py)
1. ag-1355 oracle plan: port VCONT1/VCONT2 end on a different drawn net than their pins when the net is both a declared
   port and in label_nets (name-bound: "port VCONT1 should be on drawn net net3 but is on VCONT1").
2. Block geometry must be identical for all instances of a model (hierarchy symbols): realize labels blocks with
   "<name>:<model>" so the box width depends on the instance name -> use the model only.
3. (refines 1) ag-1355 with the oracle plan: the engine places ports VCONT1/VCONT2 itself and its own exactness
   check (draw.io extraction) passes at rung 0, but xschem's netlist of the saved file leaves the ports
   unattached to the comparator block (net3/net4). The two connectivity paths disagree, probably on block pin
   geometry when the plan sets port sides. The session gate (xschem netlist) catches it; the engine's internal
   ladder should check through the same xschem path, or at least the block geometry must match the house symbol.
4. Fixed (engine7.ensure_ports): a declared port whose net has no name on the sheet was listed as a name-joined pin
   and started a separate net in xschem (seen with ELK drawings). Such ports now go on a stub from a device pin.
5. Fixed (engine7, 2026-11-18): the engine's own exactness check compared anonymous topology only, so an unrouted
   port passed (a gate on its own net is isomorphic to a gate wired to a one-pin port net); ag-1355 (oracle) had
   route failures on VB1/VB2/VCONT1-3. The ladder now also checks every declared port by name
   (`engine7.unbound_ports`) and, at the same pitch, retries with the unroutable port nets drawn as labels
   (`info['port_labelled']`). ag-1355 oracle: deliverable at rung 2.
6. Fixed (engine7): 9 of 10 complex dev pairs failed the gate on the cell interface, not on the layout (iso true):
   (a) internal nets named like pins (VB1, VBN, VO1) were drawn as ports because port nets were name-classified even
   when the deck declares its ports - now only declared ports are drawn as ports when a declaration exists;
   (b) a declared port reaching only implied bulks (VDD of an LDO whose sources sit on VIN; 3-terminal symbols carry
   it as the body attribute) got no port symbol - `ensure_ports` now gives such nets a name-joined pin.
7. Fixed (io/xschem_hier, 2026-11-18): all 3 LLM-direct dev failures (ar-510, ag-1446, ag-1758; hierarchical decks)
   were ours: the model drew the sub-circuit as the generic block n2s_sub<n>.sym (pins p0..p<n-1> in the definition's
   port order, as the prompt states), but the hierarchical writer looked pins up by port name and raised
   GeometryMismatch. p<i> now maps to port i; the three first drafts re-staged as-is are deliverable. The dev probe's
   llm_direct numbers (27/30) are therefore a lower bound; llm_direct is re-run with the round-7 house rules anyway.
8. Fixed (realize, 2026-11-18; issue 2): a block's box was sized from its own "<name>:<model>" text, so two instances
   of one cell had different geometry (hierarchical writer: GeometryMismatch). Sizing from the model alone made the
   text of a long instance name overflow the box and cover its own pin, so the route and the label at that pin
   were rolled back: a two-inverter chain X1 -> XLONGNAME12 failed even at the all-label rung, with the old engine too.
   Now every instance of a model is sized from the longest instance name of that model in the circuit
   (`realize.block_name_widths`), so the geometry is shared and the text fits. The ELK baseline uses the same rule.
9. Fixed (2026-11-18): engine (rules) on 60 hierarchical dev pairs was deliverable on 42/60. Causes and fixes:
   - 14 pairs: a behavioural cell (B sources) flattened to nothing on the source side, while xschem keeps it as an
     opaque block -> "X1 is in the drawing but not in the source". The parser now marks definitions with B cards
     opaque; `netlist.expandable` (non-empty, not opaque, sub-instances expandable) decides what is inlined, and
     verify compares only expandable definitions, so both sides use the hierarchical writer's rule.
   - 1 pair (ar-1876): an empty definition (`.subckt Device P N` with no body), now also an opaque block.
   - 1 pair (ar-5011): `.model qp PNP` inside a cell; xschem's netlist carries the model name only, so the drawn
     side parsed qp as NPN. The gate now parses xschem's netlist with the deck's `.model` cards
     (`netlist.model_cards`, `Session.models`; ops' blame path too).
   - ar-510: a block's top-side VDD pin tied to ground had no rail marker at any pitch (rung 5, all labels, even for
     the oracle plan); a block pin whose rail faces the wrong side now gets the upside-down marker (rung 0).
10. Re-measured after 9: 60/60 hierarchical dev pairs deliverable (48 at rung 0). The last all-label case (ag-1131, a
    centre-tapped inductor block n1 n2 n3): pins without side information all went to the left edge 20 units apart,
    and the VDD marker on one blocked the middle pin's escape at every pitch. Three or more such pins are now split
    left/right like a generic block -> rung 0.
11. Fixed (io/xschem_hier, 2026-11-18): an instance parameter inside a drawn cell (ag-748: cell `Preamp` instances
    `X1 ... opamp_differential gain=1e6`) was dropped by the hierarchical writer, which rewrote the instance's
    properties to name/disp and used the cell symbol's parameter-free format. Every arm failed the pair with
    "[Preamp] X1: parameter gain=1e6 is missing in the drawing" (it was LLM-direct's only dev90 failure; the rules
    arm failed it too). Instance parameters now travel as instance attributes with an instance format, as for every
    other device. Scan: 1 of the 359 dev pairs with drawable cells is affected, no val/test_llm pair.
    Re-staged under the fixed gate, Claude's first ag-748 drawing is deliverable (DF-X 0.849).
12. Fixed (2026-11-18, branch r7-kblocks): mutual inductance (SPICE `K<name> L1 L2 [...] <k>`) was dropped by
    `netlist.parse_netlist` on both sides of the gate, so every drawing passed while losing every coupling.
    Scan: 85 K cards in 53 benchmark decks (dev 26, val 8, test 19; decks only); all K cards have two inductors
    and the value `1` or `{k}`; in dev, 17 pairs have K cards only inside a `.subckt` definition (ct_inductor,
    xfmr cells), 6 only in the top cell, 3 in both; every definition with a K card is a drawable cell.
    Design:
    - Parsing (`netlist.Coupling`, `Circuit.couplings`, `parse_coupling`): per scope (top and each definition),
      name, inductor names as written (2 or more), coefficient text verbatim. `flatten_circuit` renames an inlined
      definition's couplings like its devices (`X1.K1` couples `X1.LP` `X1.LS`, references respelled like the
      devices, case-insensitive). `bench7.load_design`, `verify._aligned/cell`, `xschem_hier.cell_circuit` and
      `Circuit.to_spice` carry them. 85 of 85 K cards parse.
    - Drawing IR: `drawing.DCoupling` (name, inductors, value, annotation point) in `Drawing.couplings`; not a
      device, no connectivity, not in `bounds()`; serialised only when present (other drawing.json files are
      unchanged); `to_circuit` returns them.
    - xschem: house symbol `n2s_k.sym` (type `coupler`, no pins, two bars and the text `@name @inductors
      k=@value`, format `@name @inductors @value`, attribute `inductors="L1 L2 ..."`). `drawing_to_records`
      writes the drawing's couplings, then every coupling of the written scope's circuit the drawing lacks
      (`completed_couplings`, by name, case-insensitive), in a column at the left edge of the drawing's bounds,
      50 units below its lowest point, 30 units apart, on the grid (`coupling_slots`). A drawn coupling of the
      same name is never overwritten, even when it contradicts the deck: the comparison reports it. The engine is
      untouched (completion at the IR -> .sch stage), so the engine, the hierarchical writer (each cell .sch gets
      its definition's K cards, netlisted inside `.subckt`), the baselines and imported drafts all get them.
      `read_xschem` reads `n2s_k.sym` and xschem's stock `devices/k.sym` (`L1 L2 K`) into `Drawing.couplings`.
      Checked with the real xschem 3.4.4: the netlist line is exact (`K12 L1 L2 {k}`, braces kept; 3 inductors
      `K123 L1 L2 L3 0.9`), and a load + saveas is byte-identical.
    - Verification: `compare_named` compares couplings per scope (flattened top and each compared definition) by
      name (case-insensitive, missing K letter tolerated), coupled inductor set (the source inductors' matched
      drawn devices, case-insensitive) and value (`values_equal`): `missing_coupling` ("K12 is missing in the
      drawing (couples L1 L2, k={k})"), `extra_coupling`, `coupling_mismatch` (inductors or coefficient). `iso`
      adds a node per coupling (colour K, an edge per coupled inductor; a reference to no device is its own
      node), so a lost or re-attached coupling is not isomorphic; the coefficient is name-bound only.
    - Session: `stage` records what the writer completed in `checks['couplings_added']` (cells as
      `cell/K`) and the note "couplings added by the framework: ...".
    - Brief: facts list the K cards and the coupled windings ("transformer: Lp1a, Lp1b, Lp2 share winding Ls
      (KTF3, KTF4, KTF5; k=1)", per cell too); one `transformer` structure per group, appended after the other
      structures (their ids are unchanged; propose ignores the type).
    Measured (dev, rules arm through the xschem gate, `run7.py --root <scratch> --split dev --arm rules`; code
    before = b62c609e, after = this change):
    | | before | after |
    |---|---|---|
    | 26 dev K pairs deliverable | 26/26 | 26/26 |
    | K lines in xschem's netlist of the delivered files (deck: 42 K cards) | 0 | 42, text-identical to the deck cards |
    | before-files re-checked with the new gate | - | 26/26 fail name-bound and iso (the couplings are missing) |
    | rung / DF-X (identity map) | - | identical on 26/26 |
    | 10 non-K dev_probe30 pairs: deliverable | 10/10 | 10/10; all 44 .sch/.sym files byte-identical, same sha, DF-X and diffs, drawing.json identical apart from its absolute path |
    Claude's saved LLM-direct drafts of the 4 dev K pairs in dev_confirm90 (ag-1103, ag-1157, ag-591, i2n-2188),
    re-staged as llm_direct7.run staged them (drafts in order, stop at the first deliverable): before and after,
    every draft has the same verdicts and diffs (the 4 failing drafts, ag-1103 d0, ag-591 d0, i2n-2188 d0/d1,
    fail on split nets, unrelated to K),
    4/4 deliverable, DF-X identical (0.339, 0.507, 0.602, 0.707, equal to the live run). No draft wrote a
    coupling; after the change every version carries them, completed by the framework (ag-1103: KTF1-5 and
    ct_inductor/K12; ag-1157: k; ag-591: xfmr/K1; i2n-2188: ct_inductor/K12). Before, the delivered files had no
    coupling at all and the gate could not see it.
    Limits: the annotation column is placed once, below the drawing; an editor edit that later moves devices
    over it is not checked (drawcheck sees no couplings). Netgen LVS export (`verify.lvs_spice`) does not emit K
    cards. `ops.precheck` on hierarchical designs already compared a block-level drawing with the flattened deck
    (pre-existing; unchanged).
13. Added (2026-11-18, branch r7-kblocks): role-sided named block symbols for sub-circuit instances in Claude's
    drafts. Problem (layout-judgement diagnosis, 90 dev pairs): editor-scripting drafts (LLM-direct, the draft arms)
    could only use the generic `n2s_sub<n>.sym` (pins p0..p<n-1> in port order, first half left, rest right), so an
    op-amp's inputs could land on the right and its supplies on the sides; 21 of the 90 dev_confirm90 pairs have
    sub-circuit instances and their DF-X is 0.078 below the others. The engine already draws named-pin blocks with
    sides by role; the drafts had no such symbol.
    Design:
    - One function, `io/xschem_hier.role_blocks(circuit) -> {model: HouseSym}`: per sub-circuit definition the drawn
      cell instances, the engine's own block symbol of its first instance (`realize.choose_symbol` ->
      `symbols.subckt_symbol(model, n, roles, label="<longest instance>:<model>")`, the box sized by
      `realize.block_name_widths` as for every instance of the model in an engine drawing), so the side rule is the
      engine's (`symbols.block_pin_side`: supplies top, grounds bottom, outputs right, inputs / bias / clocks /
      anything else left; 3+ pins without side information split left/right), not a second one.
      `xschem.role_block` renames the pins to the definition's ports exactly as written, in port order (`@pinlist` =
      the instance card's terminal order); type subcircuit, format `@name @pinlist @symname`, file `<model>.sym`
      (`role_block_file`: `n2s_cell_<model>.sym` when the name is not a plain file name or is a house name).
      Written without `n2s_kind` (`xschem.symbol_text(kind_tag=False)`, house_symbol_text's body, house library
      unchanged), so `read_xschem` gives its pins the instance roles (`_port_roles`: lower case, repeated names
      suffixed _2) and the gate stages an instance like an engine block: a drawn cell gets its `<model>.sym` cell
      symbol and `<model>.sch`, an opaque (behavioural) cell an `n2s_blk_*` block. No triangle op-amp style: the
      gate redraws every block from its pin geometry as the engine's box (block_house, _subcircuit_symbol), so a
      triangle would not survive to the delivered file without carrying graphics through the IR; not simple, left out.
    - Shipping: `studio.session.Session` computes `self.blocks` and writes the symbols into the job directory
      (`xschem_hier.ship_role_blocks`); `Session.from_sch` reads a draft with the job directory in the symbol path
      (after the draft's own directory, so a version directory's gate-written cell symbol still wins for editor
      edits). Drafts in `<job>/drafts/` (draft arms) and `<job>/` (LLM-direct) find them.
    - Gate fix (`xschem_hier._subcircuit_symbol`): block pins are matched to ports by instance role
      (`_port_roles` on both sides). Before, a repeated port whose name has an underscore was looked up by
      `split("_")[0]` (GeometryMismatch), and a read-back cell symbol with two ports differing only in case collapsed
      in the lower-case map (both pins got the last spelling). Scan: no benchmark deck has a case-insensitively
      repeated port (0 of 6295), so no benchmark output changes.
    - Prompts (LLM_DESIGN 8): the symbol table and the instance attributes name the symbol, its pins and their sides,
      only for decks whose cell instances defined sub-circuits; `n2s_sub<n>.sym` stays listed and accepted.
      Side effect: the old instance hint for a defined sub-circuit carried `format="@name  @model"` (empty pin list:
      `_device_record` found no p<i> role in the role-to-pin map), and Claude copied it into 30 of the 31 dev drafts
      of the 21 pairs; harmless (the gate keeps only a draft's parameters from `format`), now gone.
    - Engine: unchanged. It has one side rule for block pins (`block_pin_side`), reused here. Observation, not
      unified (a different object): the cell's own port terminals are placed by `recognize.classify_port` (net
      classes), which disagrees with `block_pin_side` on some names: `VP`/`VN` are inputs for classify_port but
      supply/ground (top/bottom) on the block, `IOUT` / `voc` are outputs but left on the block. Benchmark decks with
      such a block pin: dev 8 (input on top/bottom) and 11 (output left), val 6 / 3, test 11 / 13; none in
      dev_confirm90. Changing `block_pin_side` would change engine drawings and needs its own dev measurement.
    Scan (decks only): prompts change for exactly the decks whose drawn cell instances a defined sub-circuit, dev
    559 / 2681, val 268 / 1418, test 488 / 2196 (sha of symbol table + instance attributes for all 6295 decks before
    and after; every other deck byte-identical; dev_confirm90 21 changed / 69 identical; dev_probe30 5 changed).
    Definitions offered (pair x model): dev 599, val 296, test 542; sides of their pins: left 3615, right 1347,
    top 1304, bottom 1346. No unsafe model names; one model name (crystal, 11 instances) equals a stock xschem
    symbol, shadowed by the job directory, which is searched first.
    Measured (dev_confirm90, the 21 block pairs: 15 with drawn cells, 6 with opaque cells; no model calls; code
    before = 68e633c0, after = this change):
    | | before | after |
    |---|---|---|
    | Claude's saved LLM-direct drafts re-staged as llm_direct7.run staged them (29 drafts, stop at the first deliverable) | 21/21 deliverable | 21/21; verdicts, diffs, version shas and DF-X identical on 21/21 |
    | ... equal to the live run's delivered version and DF-X | 20/21 | 20/21 (ag-748: the live run failed on the gate defect fixed in issue 11; re-staged 0.849 both) |
    | mean DF-X of the re-staged deliverables | 0.571 | 0.571 |
    | engine rules arm (run7.py --arm rules), 21 pairs | 21/21 deliverable | records identical 21/21 (sha, rung, verdicts, DF-X, compactness); every .sch/.sym in the version and final dirs byte-identical; drawing.json identical apart from its absolute path; new: 23 role-block symbols in the job dirs |
    | shipped symbol vs the engine's block of the same model in the engine's drawing | - | pin names and offsets equal 23/23 |
    Hand-converted drafts (the end-to-end proof through xschem): in the draft the live run delivered (else its last
    draft), each `n2s_sub<n>.sym` instance swapped for the definition's `<model>.sym` at the same origin, rot and flip
    (shifted by 10 units for 14 of the 28 instances, where a new pin point would have landed on another wire or
    pin), its parameter attributes kept with the hint's format, and each pin joined to its net by a net label at the
    new pin and at the old pin point (where a wire or pin ends). The five designated pairs: ag-3030 (drawn opamp),
    ag-787 (drawn opamp_differential), ag-748 (drawn Preamp with in+/in-/out+/out- ports, nested cell), ar-2010 (two
    opaque opamp instances, gain=1e6) deliverable; ar-5191 (opaque comparators, two parameters) exact (name-bound and
    iso) but fails the drawcheck gate: its named box is 220 units wide (sized, as the engine sizes it, for the text
    "X2:icm_ideal_comparator_vdd") and at the kept origin overlaps R4. Extended to all 21 pairs: 19/21 deliverable
    (drawn 14/15, opaque 5/6); ag-1103 fails the same way (the 140-unit ct_inductor box overlaps LBW4). In every
    delivered file xschem netlists the instance in port order with its parameters (`X1 0 VSS Vout n4 n3 opamp
    gain=1e6`), a drawn cell through its `<model>.sym` / `<model>.sch` (finalized with them), an opaque one
    through an `n2s_blk_*` block. DF-X of the 19 converted files 0.562 vs 0.594 for the same pairs' originals: the
    mechanical conversion adds a label per pin and keeps the old layout around a different box, so this is not a
    measure of what Claude would draw with the new symbols (that needs a live run).
    Limits: a named box is wider than the generic 60-unit block when the model name is long (the engine's label
    sizing; up to 220 units in dev), so a layout made for `n2s_sub<n>` does not always fit it; the effect on Claude's
    layouts is unmeasured until the next live run. Tests: tests/round7/test_role_blocks.py.
14. Fixed (2026-11-18, branch r7-kblocks, review of items 12-13): K cards that the parser did not recognise were
    dropped silently, on the drawing's side and on the deck's side. Reproduced first, through the real xschem gate
    (Session.from_sch of the engine version plus one `n2s_k.sym` annotation): on a deck without K cards,
    `{name=K9 inductors="L1 R1" value=0.5}`, `inductors="L1"`, `value=""` and `inductors=L1,L2` were all
    deliverable although xschem netlisted `K9 L1 R1 0.5`, `K9 L1 0.5`, `K9 L1 L2`, `K9 L1,L2 1` into the delivered
    file (only the well-formed `K9 L1 L2 0.5` failed, extra_coupling); on a deck with `K1 L1 L2 0.9`, a second,
    contradicting `{name=K1 inductors="L1 R1"}` was deliverable with both cards in the netlist; on a hierarchical
    deck a top-level `X1.Ktri inductors="X1.La X1.Lb X1.LC"` was deliverable (`KX1.Ktri X1.La ...`). Cause:
    `parse_coupling` returned None unless two or more leading tokens started with L and a value followed, and
    `parse_netlist` skipped the line; xschem's netlist of the drawing is read with the same parser. The deck side had
    the same hole: `Kx Lt X1.La 0.3`, `K1 L1 L2 Lk` (a bare parameter), `K1 L1 L2` and Spectre's
    `K1 mutual_inductor coupling=0.9 ind1=L1 ind2=L2` vanished from deck and drawing alike.
    Fix, by cause (netlist.py, verify.py):
    - `parse_coupling` returns a Coupling for every K card (None only for a line that is not one): references are
      the tokens after the name up to the coefficient, the coefficient is the rest of the line verbatim from the
      first token that is a number, an expression (`{`, quotes) or has `=`, else the last token (a bare
      parameter); the Spectre `mutual_inductor` form gives `ind1, ind2, ...` and `coupling`. `check_couplings`
      settles each parsed scope against its devices: a "coefficient" that names an inductor of the scope is a
      reference (`K1 L1 L2` = no coefficient), and `Coupling.problem` (not part of equality) says what is wrong
      (`coupling_problem`: fewer than 2 references, a reference that is no inductor of the scope, no coefficient).
      Benchmark: all 85 K cards of the 53 K decks (6295 decks scanned) parse exactly as before (name, references,
      value), none with a problem.
    - `_compare_couplings` accounts for every drawn card: among drawn cards of a source name the one equal to the
      source card is matched first; a second card of a source name is `extra_coupling` with "K1 is drawn more than
      once: this one (couples L1 R1, k=1) is not in the source"; an unmatched card with a problem is the new typed
      diff `malformed_coupling` ("K9 in the drawing is not a valid coupling (R1 is a res device, not an inductor):
      `K9 L1 R1 0.5`"); a name-matched card with another inductor set or no coefficient is `coupling_mismatch`
      ("K1: coefficient 0.9 in the source is drawn without a coefficient"), no longer "missing in the drawing".
      iso_graph already had a node per coupling (dangling references as their own nodes); with the cards kept, the
      extra node makes every one of these cases non-isomorphic too.
    - Deck side: an unusual card is kept, completed into the drawing verbatim by the writer and compared on both
      sides like any other (`Kx Lt X1.La 0.3` is netlisted at the top and the version is deliverable with it; a
      draft that leaves it out gets it completed). Refusing such decks was not needed.
    - `Circuit.to_spice` spells each coupling reference like the emitted device (`KX1.K1 LX1.LP LX1.LS 1` for a
      flattened cell; before `X1.LP`, which re-parsed as a coupling of nothing). Re-parsed text is name-bound equal
      and isomorphic to the flattened circuit.
    - Coefficients compare with `coupling_values_equal`: numbers by value (a plain number inside braces or quotes
      is that number), anything else as text without blanks, case-insensitive, delimiters kept. A drawn `kk` for the
      deck's `{kk}` now fails ("K1: coefficient {kk} in the source is drawn as kk"; ngspice substitutes a parameter
      only inside braces), `'k*0.5'` vs `{k*0.5}` too; `{ k * 0.5 }` == `{K*0.5}`, `500m` == `0.5`. Device
      parameters keep values_equal (unchanged).
    Measured (dev, rules arm through the xschem gate, the 26 dev K pairs, `run7.py --root <scratch>`; before =
    88849e99, after = this change): records identical 26/26 (deliverable 26/26, sha, rung, verdicts, DF-X,
    compactness, findings), every final .sch/.sym byte-identical. None of the 117 saved LLM-direct drafts and none
    of the 661 saved draft-arm drafts on dev contains a coupling annotation (grep for n2s_k.sym, k.sym,
    type=coupler), so no saved draft's verdict can change. Tests: test_couplings.py (5 drawn malformed forms, the
    duplicate / contradicting / value-less cases, the deck-side forms, check_couplings, to_spice, delimiters).
