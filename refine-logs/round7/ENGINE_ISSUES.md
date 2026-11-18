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
