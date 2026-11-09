# House rules for analog transistor-level schematics (n2s round 6)

These are the drawing rules our framework applies. Each rule has an id. The ids R1–R8 and the lessons L1, L3 and L4
are checked automatically on the saved drawing (`n2s.engineer.checks`), so you will see violations reported by id.
Sources:

- (a) textbook practice (Razavi; Johns & Martin; Gray–Hurst–Lewis–Meyer; Baker);
- (b) conventions read off the **development** designer drawings of the ALIGN benchmark (telescopic OTA, StrongARM-type
  high-speed comparator, double-tail sense amplifier, switched-capacitor filter);
- (c) lessons from earlier review rounds of this project.

No test-set drawing was used to write them.

## How the plan maps to the drawing

- You place devices on a slot grid: `col` grows left→right, `row` grows top→bottom. One device per slot.
- Empty rows are removed. The engine may size rows and columns to their contents (it draws uniform and compacted
  variants and keeps the better one). An empty column is kept as a (narrower) wire channel.
- `gate`: the side a transistor's gate/base faces ("left"/"right").
  - NMOS: drain on top, source at the bottom.
  - PMOS: source on top, drain at the bottom (the engine orients the channel so the net nearer the supply is on top;
    `up` overrides that).
- Two-terminal devices are vertical by default; `orient: "h"` draws them horizontally.
- Rails are local glyphs at each pin (no supply wires). Ports become pin glyphs on the side you request.
- Bulks are drawn by the engine (automatic): a bulk on the implied ground/supply rail (or on the declared bulk
  default 'nmos bulk = N') is not drawn; a bulk tied to its own source is drawn inside the symbol (body strapped to the
  source); a BJT substrate on node 0 (the SPICE default) is not drawn; other bulks keep a bulk pin (R7.4).
- `labels` draws a net by name labels: the engine wires its pins that sit on one device, in neighbouring slots or in
  one branch column, and puts ONE label on each wired piece. A non-port net whose pins form one piece is drawn as a
  plain wire. Clock nets keep a label at every pin. The engine also draws the label-at-every-pin form and keeps
  whichever form the house review scores better.

## R1 Supply on top, ground at the bottom; current flows down

- R1.1 Every current branch (supply → … → ground chain of channels) is drawn top to bottom. A device sits below every
  device feeding it current from the supply side, so PMOS loads are above the NMOS devices they load.
- R1.2 Give each current branch its own column (one current path per column). Cascoded devices of a branch share that
  column.
- R1.3 Rows encode the stacking level. Devices at the same stacking level of parallel branches share a row (e.g. all
  PMOS loads in row 0, all cascodes in row 1, the input pair in row 2, the tail in row 3).
- R1.4 In one column, a device whose source (emitter) goes to ground never sits directly above a device whose source
  goes to the supply: that puts back-to-back ground and supply symbols between two rows in the middle of the drawing.
  Give the supply-side device its own (outer) column or a higher row (e.g. double-tail loads outermost at mid-height;
  checked).
- R1.5 A rail glyph stands on the side of the pin it serves: ground below, supply above. A pin that faces away from
  its rail (the drain of a MOS capacitor or dummy on ground) is strapped to the glyph of the same device's other pin
  on that rail (automatic; checked).

## R2 Signal flow left to right; ports on the outer edge

- R2.1 Single-ended: inputs enter at the left, the output leaves at the right.
- R2.2 Fully differential: the two halves mirror each other, so `vinp` enters on one side and `vinn` on the other.
  Each output leaves on the same side as the half it belongs to.
- R2.3 Every port terminal is on the outer edge of the drawing, never inside it between devices or in a bay of the
  contour, and nothing (device, text, label, another net's wire) lies between it and the edge (checked).
  - A bias or clock net that cannot reach the edge with a straight wire is named on its wire (a gate bar at its
    middle) and its pin stands at the edge; a clock drawn by labels gets a label at EVERY pin - never a port on one
    switch and a label on its twin (checked).
  - Choose `ports` sides so that the port's wire does not cross the drawing; keep a feedback or divider device on the
    far side of, or under, the amplifier so that its net does not cross the input row.
- R2.4 Multi-stage circuits read left to right stage by stage; feedback (Miller capacitors, CMFB, resistive feedback)
  returns above or below the forward path, not across it.

## R3 Symmetry: one axis per differential core

- R3.1 Matched pairs share one row and are mirror images, with the gates facing each other or both facing outward.
  Matched pairs include differential pairs, load pairs, cascode pairs, cross-coupled pairs, and the reset/precharge
  pairs of the two halves.
- R3.2 All pairs of one differential core are symmetric about **one** vertical axis:
  - use columns symmetric about a center column;
  - put single devices of the core (tail, common-mode device) on the center column (checked; parallel copies of one
    device, e.g. two tails, may stand mirrored about it).
  - Exception: a fully differential circuit whose two halves are drawn one above the other (switched-capacitor
    filters) mirrors them about **one horizontal axis** through the amplifier: the half that drives the
    amplifier's + input is above (the amplifier symbol has its + input and its − output on top, so the top
    input-to-output path is the inverting one and each feedback capacitor stays in its own half), the other half
    below; each device of the upper half has its partner in the same column, at the mirrored row, drawn upside
    down (`up` swapped). Designers draw two identical channels stacked one above the other (e.g. two
    sample-and-hold channels) the same way, mirrored about the horizontal axis between them (the upper capacitor
    hangs above its node to an inverted ground); translated copies are accepted but are not the designers' form.
- R3.3 Input-pair gates usually face OUTWARD, so the inputs enter from the two sides (ALIGN telescopic OTA, comparator,
  double-tail). Cascode and load pairs biased by one net face INWARD, so one short horizontal gate wire joins them on
  the axis.
- R3.4 A cross-coupled pair is drawn as two mirrored devices whose gate wires cross between them (the "X") on the
  axis. This crossing is expected (when the latch is interleaved, the X has two crossings: one per output).

## R4 Stacks

- R4.1 A cascode device sits directly above (NMOS) or below (PMOS) the device it cascodes, in the same column.
- R4.2 In a StrongARM / double-tail latch, the stack is drawn as follows:
  - the clocked tail is at the bottom, on the axis;
  - the input pair sits above it;
  - the cross-coupled NMOS pair sits above that;
  - the cross-coupled PMOS pair is at the top, in the same two columns.
- R4.3 A double-tail sense amplifier (a clocked preamplifier whose outputs drive a separate latch) is drawn as two
  STACKED stages on one vertical axis, the latch on top: its clkb PMOS tail at the very top on the axis, the
  cross-coupled pair below it, the latch's NMOS pull-down / input devices outermost at the latch's NMOS row; the
  preamplifier below the latch: its precharge PMOS loads outermost at mid-height (R1.4), the input pair below them,
  the clk tail at the bottom on the axis. The preamplifier's PMOS do not go up into the latch's top row - each stage
  has its own supply and ground glyphs (both designers' drawings of this circuit in the development data).

## R5 Mirrors and bias branches

- R5.1 The devices of a current mirror share one row. The diode-connected reference device is at the outer (usually
  left) end, and its gate wire joins the mirrored gates horizontally.
- R5.2 A bias / reference branch that does not carry signal current is drawn in its own column, to the left of the core
  it biases, or below it when it mirrors the tail. Example: the telescopic OTA's reference transistor m1 sits at the
  bottom left, next to the tail m2.
- R5.3 Precharge / reset devices (clocked PMOS to the supply) sit OUTBOARD of the node they reset (outside the two
  core columns), at the height of that node, with gates facing outward.

## R6 Wires versus labels

- R6.1 Clock nets (clk, phi1, phi2, en, and any net that drives only gates of devices drawn as switches, e.g. VCLK1)
  are drawn as name labels at each gate they drive.
- R6.2 A bias net shared by the devices of one block is a wire (a short gate bar on the axis, the diode-to-mirror
  wire). Only its connection to ANOTHER block may be a label. The engine wires the pins of a labelled net that sit on
  one device or in neighbouring slots and puts ONE label on each wired piece. Designers label by NAME: clock / phase
  nets (R6.1), a port that feeds two separated halves, and a named reference or bias line (vref2, vb1, vbiasn) that
  must travel far. An anonymous internal node (net4, net90, n12) is drawn as a wire even when it is long or crosses
  another wire - the designers' drawings never label one, and the engine wires it (a net the router cannot complete
  is still labelled and reported).
- R6.3 Nets of the forward signal path stay wires: input → internal stage nodes → output, and the drain → next-gate
  connections. Feedback and output nets (an amplifier output to the gates it controls, a compensation capacitor's
  nodes, a divider tap) are wires too. A signal net whose pins are in one row is a gate bus and stays a wire even when
  long; mirror / bias lines (a diode-connected device on the net) follow R6.2 instead. Never label signal nets away
  (checked: a labelled net that a drain, collector, passive or cell pin drives onto another device's gate;
  diode-connected lines and bias/clock nets are exempt).
- R6.4 Supply/ground use rail glyphs at each pin (automatic). Do not request labels for rails.
- R6.5 Never leave a device connected only by labels (an island; checked).
- R6.6 Never put labels of one net on neighbouring pins; draw the short wire (checked; clocks, R6.1, and bulk-only
  nets, R7.4, are exempt).

## R7 Legibility (checked as errors and warnings)

- R7.1 No overlapping symbols, no text on wires or symbols, no wire through a symbol body, no two wires overlapping
  on one line.
- R7.2 Minimize crossings and bends.
  - Leave an empty column between the two halves of a differential core when cross-coupling or gate wires must pass
    between them, or when the core has a single device (tail, common-mode device) that R3.2 puts on the centre
    column; a simple mirror whose gates or bases join on one bar and that has no such device has adjacent halves.
    Leave one next to a device whose gate wire must pass.
  - Keep devices that share a net adjacent.
  - Routing findings (checked; each named, each adds to the house score): every crossing names its two nets (the
    cross-coupled X of R3.4 is marked expected); a jog (a run of 30 or less between two bends: a U or Z bump); two
    junction dots of one net 20 or less apart on one wire (they read as one blob); a crossing within 20 of a junction
    dot or 10 of a bend (it reads as a connection); a wire above every supply symbol and device body or below every
    ground symbol and device body (a loop around the drawing); a wire much longer than its pins need (detour); the
    port terminals of mirror nets (voutn / voutp) at different heights.
  - A drafter's fixes: put a port level with the lead it joins (the engine does this); give a gate bar room or face
    the gates toward each other instead of wrapping the bar around devices that face one way; draw a far-travelling
    bias line as labels (R6.2) rather than over the supply symbols. Two crossings of a latch X are better than one
    crossing plus a loop over the drawing.
- R7.3 Keep the drawing compact: no empty rows or columns except deliberate routing gaps, and no empty quadrant: a
  block placed below another spans the same columns or sits beside it (checked: the largest empty region and the
  aspect ratio). Prefer more rows over more than about 12 columns.
- R7.4 Bulks (automatic; checked): a bulk wire leaves its pin by a short stub and turns; it never runs along the gate
  line, where it would read as the gate wire continuing through the transistor (and join the facing bulk of a
  mirrored twin). A net that only ties bulks (a floating well) is named by labels at its bulk pins, not wired across
  the drawing. When two rails of one class are drawn (e.g. vss and agnd) and every NMOS (PMOS) bulk is on one of
  them, a visible line 'nmos bulk = vss' declares it and the transistors are drawn without bulk pins; bulk pins drawn
  on every transistor of a polarity whose bulks are all one rail are reported (info).
- R7.5 One ground style and no repeated text (checked): no unnamed node-0 grounds beside named grounds of another net;
  the model name of a polarity with one model is stated once by the legend line, not written on every device.

## R8 Blocks and abstraction

- R8.1 Inverters, buffers and output stages sit beside the core near the output they drive, at the outer sides of a
  differential circuit (ALIGN comparator: one output inverter on each side).
- R8.2 An op-amp / OTA instance inside a larger circuit (switched-capacitor filter, LDO) is one symbol in the
  middle, with the switch/capacitor networks to its left (inputs) and feedback capacitors above/below it.
- R8.3 Switches and capacitors of a switched-capacitor branch lie in the signal path, between the nodes they connect.
  The sampling capacitor is horizontal (`orient: "h"`) in the path, and so are the series switches
  (`"symbol": "switch", "orient": "h"`): input switch, capacitor, transfer switch on ONE row. Switches to the
  common-mode/ground hang vertically from the path nodes (switch glyph without `orient`), inward - into an existing
  row on the side of the core - not into a new outermost row.
- R8.4 A MOS transistor used as a clocked switch is drawn as a switch glyph (`"symbol": "switch"`). This applies when
  its gate is a clock or phase net and its channel joins two signal or common-mode nodes. Its phase name is the
  label at its gate.
- R8.5 Keep each functional block TOGETHER in one compact region (its devices in neighbouring columns and rows;
  never one block split across the drawing), and arrange the blocks the way the circuit reads: stages left to right
  in signal order; a bias / start-up / control block beside or below the core it serves (dev drawings: a bandgap
  reads core | start-up | error amplifier from left to right; a three-stage comparator stacks its stages vertically).
  Keep the drawing's aspect ratio moderate (not much beyond 2.5:1): many blocks on one long row of columns, with
  their devices interleaved, give a very wide, sparse drawing with long wires.

## Lessons from earlier reviews (c)

- L1 A port terminal must not sit on a gate bar (the horizontal wire joining two gates); attach it at the end of the
  bar.
- L2 Every internal node is named in the drawing (node-name text). Port names and rail names must stay exactly the
  netlist names.
- L3 The engine falls back to labelling every signal net when a plan cannot be routed. That fallback is a failure of
  the plan; give more room (an empty column/row) instead.
- L4 A plan that puts a current branch's devices in different columns produces long horizontal jogs. Keep stacks
  vertical.
- L5 Do not rely on the recognizer's hints blindly. They miss cross-coupled latches and mislabel internal nodes as
  ports. Verify each hint against the connections.
