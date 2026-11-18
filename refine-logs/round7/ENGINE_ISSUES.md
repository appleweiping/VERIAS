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
