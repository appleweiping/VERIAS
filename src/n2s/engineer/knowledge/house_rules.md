# House rules for analog transistor-level schematics (n2s round 6)

These are the drawing rules our framework applies. Each rule has an id. The ids R1–R8 and the lessons L1, L3 and L4
are checked automatically on the saved drawing (`n2s.engineer.checks`), so you will see violations reported by id.
Sources:

- (a) textbook practice (Razavi; Johns & Martin; Gray–Hurst–Lewis–Meyer; Baker);
- (b) conventions read off the **development** designer drawings of the ALIGN benchmark (telescopic OTA, StrongARM-type
  high-speed comparator, double-tail sense amplifier, switched-capacitor filter);
- (c) lessons from earlier review rounds of this project;
- (d) round 6b: conventions mined from where our drawings still differed from the development designer drawings, each
  checked against ALL 22 development drawings (kept only with broad support and stated exceptions).

No test-set drawing was used to write them.

## How the plan maps to the drawing

- You place devices on a slot grid: `col` grows left→right, `row` grows top→bottom. One device per slot.
- Empty rows are removed. The engine may size rows and columns to their contents (it draws uniform and compacted
  variants and keeps the better one). An empty column is kept as a (narrower) wire channel.
- `gate`: the side a transistor's gate/base faces ("left"/"right").
  - NMOS: drain on top, source at the bottom.
  - PMOS: source on top, drain at the bottom (the engine orients the channel so the net nearer the supply is on top;
    `up` overrides that).
- Two-terminal devices are vertical by default; `orient: "h"` draws them horizontally. `up` (the net at the top)
  implies vertical; only the plan (`orient: "h"`, or `left`) lays a passive down (R1.6).
- Rails are local glyphs at each pin (no supply wires). Ports become pin glyphs on the side you request.
- Bulks are drawn by the engine (automatic): a bulk on the implied ground/supply rail (or on the declared bulk
  default 'nmos bulk = N') is not drawn; a bulk tied to its own source is drawn inside the symbol (body strapped to the
  source); a BJT substrate on node 0 (the SPICE default) is not drawn; other bulks keep a bulk pin (R7.4).
- `labels` draws a net by name labels: the engine wires its pins that sit on one device, in neighbouring slots or in
  one branch column, and puts ONE label on each wired piece. A non-port net whose pins form one piece is drawn as a
  plain wire. Clock nets keep a label at every separate piece; a labelled port net keeps ONE pin glyph wired to one
  of its pieces (R2.3). The engine also draws the label-at-every-pin form and keeps
  whichever form the house review scores better.

## R1 Supply on top, ground at the bottom; current flows down

- R1.1 Every current branch (supply → … → ground chain of channels and series passives) is drawn top to bottom. A device sits below every
  device feeding it current from the supply side, so PMOS loads are above the NMOS devices they load.
- R1.2 Give each current branch its own column (one current path per column). Cascoded devices of a branch share that
  column.
- R1.3 Rows encode the stacking level, counted from the rail the branch ends on. Within one block, devices at equal
  levels of parallel branches share a row; supply-end devices stand in the block's top row and the ground-end device
  of EVERY branch on the block's common bottom row, so the block's ground glyphs form one baseline. A branch shorter
  than the block's tallest stack is stretched by a plain wire in its middle - its ground device is neither left at
  mid-height nor dropped below the bottom row (the telescopic OTA's reference diode stands beside the tail).
  - Exception: a ground device whose gate is driven from a node of another branch or stage (an output driver, a
    start-up device, the reset NMOS of a double-tail latch) may stand at that node's height so its gate wire stays
    straight; its source wire still runs down to the baseline (no ground glyph at mid-height).
  - Bandgap / PTAT core: the diode-connected BJTs own the bottom row; resistors to ground and the delta-VBE resistor
    standing on a BJT share the row above; the core amplifier's or start-up's ground-source NMOS stand on the bottom
    row beside the BJTs (one row up only when the amplifier sits between the BJT columns).
  - Row sharing of pairs and mirrors (R3.1, R5.1) overrides the stacking level: the two members of a matched or
    cross-coupled pair share one row even when their stacks differ in depth (the shorter stack takes the longer
    wire); the 1:n BJT pair of a delta-VBE core counts as a matched pair (both may keep one orientation).
- R1.4 In one column, a device whose source (emitter) goes to ground never sits directly above a device whose source
  goes to the supply: that puts back-to-back ground and supply symbols between two rows in the middle of the drawing.
  Give the supply-side device its own (outer) column or a higher row (e.g. double-tail loads outermost at mid-height;
  checked).
- R1.5 A rail glyph stands on the side of the pin it serves: ground below, supply above. A pin that faces away from
  its rail (the drain of a MOS capacitor or dummy on ground) is strapped to the glyph of the same device's other pin
  on that rail (automatic; checked).
- R1.6 A resistor, capacitor or diode in series in a current branch (degeneration, a tail resistor, a bandgap or
  divider string, the R and C of an RC bias node) stands vertically in that branch's column, its top terminal on the
  net of the device above; a capacitor joining a wire above to a wire below stands vertically between them. Exception:
  a passive joining two side-by-side columns lies horizontally between them (`orient: "h"`): the resistor bridge
  between a bandgap's two branch nodes, a feedback R or C from an amplifier output back to its input, the series
  capacitors of a switched-capacitor path (R8.3).

## R2 Signal flow left to right; ports on the outer edge

- R2.1 Single-ended: inputs enter at the left, the output leaves at the right.
- R2.2 Fully differential: the two halves mirror each other, so `vinp` enters on one side and `vinn` on the other.
  Each output leaves on the same side as the half it belongs to - across all stages (R2.5).
- R2.3 Every port terminal is WIRED to its net: at the outer edge of the drawing on a straight run when one is free,
  otherwise beside the pin it feeds, joined by a short wire - never a pin standing alone and reaching its net only
  through a name label (a "floating" port: checked, warning). Prefer the edge; a wired port inside the drawing beats
  a floating one at the edge.
  - A port net drawn in separate pieces is named at EVERY piece; its one pin glyph (the cell's port) stands at the
    edge beside one piece, not as an extra standalone terminal far from all of them. A clock / phase on switches on both sides, or a reference used in two blocks, gets a pin stub or
    label beside each pin it drives, in the same form at every use (never a pin on one switch and a label on its
    twin; checked). An input that feeds several branches enters again at the left edge on each branch's own row
    (an SC filter's vinp and vinn each enter twice). Pins joined by one short straight wire are one piece with one
    name (a facing pair's gate bar; switch gates on one line). A bias port drawn as a gate bar is named at the bar's
    middle. Split a port net only where one wire would cross the drawing; a port used at one place keeps one edge
    terminal.
  - Choose `ports` sides so that the port's wire does not cross the drawing; keep a feedback or divider device on the
    far side of, or under, the amplifier so that its net does not cross the input row.
- R2.4 Multi-stage circuits read left to right stage by stage; feedback (Miller capacitors, CMFB, resistive feedback)
  returns above or below the forward path, not across it.
- R2.5 A differential signal keeps its side through every block it passes (preamp → latch → output inverters, SC
  network → OTA → feedback, first stage → coupling caps → second stage): the half fed by the left input (the upper
  input under the R3.2 horizontal-axis exception) keeps its internal nodes, coupling / reset devices, coupling
  capacitors, feedback and output on that side up to its output.
  - A block that drives only ONE input of a pair (a core branch sensed by an error amplifier, a reference branch that
    sets one input's gate, an RC / SC network on one input) stands beside the pair on that input's side; orient the
    amplifier (+/- order) or mirror the pair so that each input faces the branch that drives it and the two input
    wires do not cross.
  - Exception: a source block drawn as its own block beside the amplifier (a bandgap drawn core | start-up | error
    amplifier) keeps the ORDER instead of the side.

## R3 Symmetry: one axis per differential core

- R3.1 Matched pairs share one row and are mirror images, with the gates facing each other or both facing outward.
  Matched pairs include differential pairs, load pairs, cascode pairs, cross-coupled pairs, and the reset/precharge
  pairs of the two halves.
- R3.2 All pairs of one differential core are symmetric about **one** vertical axis:
  - use columns symmetric about a center column;
  - put the single devices of a core on its centre column, INSIDE the core: the tail (directly below the pair it
    feeds), the header (directly above the devices it feeds, e.g. the clocked PMOS header over a latch), a cascode of
    the tail or header, a common-mode device, and a follower that biases the input pair's body / well (with its
    current source directly below it). A device belongs to a core through its channel node (it sinks or sources the
    core's common, header or body node); sharing the tail's gate-bias line does not make it part of the core. Never
    draw these devices as a separate group in a corner or beside the core (checked; parallel copies of one device,
    e.g. two tails, may stand mirrored about the axis). Not core devices: the diode reference of a tail or header
    mirror (R5.2) and a header switch that supplies several blocks.
  - Exception: a fully differential circuit whose two halves are drawn one above the other (switched-capacitor
    filters) mirrors them about **one horizontal axis** through the amplifier: the half that drives the
    amplifier's + input is above (the amplifier symbol has its + input and its − output on top, so the top
    input-to-output path is the inverting one and each feedback capacitor stays in its own half), the other half
    below; each device of the upper half has its partner in the same column, at the mirrored row, drawn upside
    down (`up` swapped). Designers draw two identical channels stacked one above the other (e.g. two
    sample-and-hold channels) the same way, mirrored about the horizontal axis between them (the upper capacitor
    hangs above its node to an inverted ground); translated copies are accepted but are not the designers' form.
    The port terminals of such stacked channels or halves on one edge stand in ONE column (Vin1/Vin2 at the left,
    Vout1/Vout2 at the right): the common outer contour, so a shorter channel's terminal is not pulled in.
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
  The second-stage input (reset / coupling) pair, gated by the first-stage outputs and draining onto the latch
  outputs, stands OUTBOARD of the latch NMOS pair, in the latch NMOS row or one row below, mirrored about the axis,
  gates facing OUTWARD and drains toward the latch; the first-stage outputs stay wires and climb to those gates on
  vertical trunks outside the pair.

## R5 Mirrors and bias branches

- R5.1 The devices of a current mirror share one row (also when their stacks differ in depth: a supply diode moves
  down into the row of the cascodes it biases; a ground diode sits beside the tail it mirrors). In a bias / reference
  mirror the diode-connected device is the outer-left device of its row and every mirrored gate faces toward it, so
  one straight gate bar runs from the diode across the mirrored gates (the load mirror of a differential pair follows
  R3 instead). Exception: a diode that is also the load of a pair device in a row of loads stays in that row.
- R5.2 A bias / reference leg that carries no signal current (a reference source or resistor plus its diode device)
  stands in its own column(s) directly beside the block it biases - to its left, or bottom-left when it mirrors a
  tail - with no other block between them (the telescopic OTA's reference transistor m1 at the bottom left, next to
  the tail m2). In a multi-block circuit each amplifier's own bias leg stands immediately left of that amplifier. A
  branch that biases a core's own body / well is part of the core (R3.2). Exception: a bias block that is itself an
  amplifier (its own input pair: a bias-control or replica loop) is a block of its own placed by R8.5 (e.g. stacked
  below the signal stages), its output wired to the tail it controls. A bandgap's output copy branch is part of the
  core (R8.6).
- R5.3 Precharge / reset devices (clocked PMOS to the supply) sit OUTBOARD of the node they reset (outside the two
  core columns), at the height of that node, with gates facing outward.

## R6 Wires versus labels

- R6.1 Clock nets (clk, phi1, phi2, en, and any net that drives only gates of switches, precharge devices or clocked
  tails, e.g. VCLK1) are drawn as name labels at each separate gate or gate bar they drive, as is a port that feeds
  two separated halves and a named reference used in separate blocks (vref2). Leave free room on the gate side of
  each use (precharge PMOS outboard facing out, a switch's phase name in empty space). Exceptions: parallel clocked
  copies next to each other (two tails facing each other, two switches on one gate line) share one short wired gate
  bar with one label or pin; a named bias line whose uses all sit at one outer edge may run as one wire along that
  margin. If a label cannot be placed, move devices or open a column or row - never fall back to a wire crossing
  the drawing.
- R6.2 A bias net shared by the devices of one block is a wire (a short gate bar on the axis, the diode-to-mirror
  wire). Only a NAMED net may become labels where it reaches ANOTHER block or a separated half: a port or a designer
  name (vref2, vbiasn). The engine wires the pins of a labelled net that sit on one device or in neighbouring slots
  and puts ONE label on each wired piece. An anonymous internal node (net4, net90, n12) is drawn as a wire even when
  it is long, leaves its block or crosses another wire, whether or not a diode-connected device is on it - none of
  the 22 development drawings labels one (e.g. a bias amplifier's output runs up the side to another stage's tail).
  The engine wires it; a net the router cannot complete is still labelled and reported.
- R6.3 Nets of the forward signal path stay wires: input → internal stage nodes → output, and the drain → next-gate
  connections, and a stage output into a cell pin. Feedback and output nets (an amplifier output to the gates it
  controls, a compensation capacitor's nodes, a divider tap) are wires too. A signal net whose pins are in one row is
  a gate bus and stays a wire even when long. NAMED mirror / bias lines follow R6.2; an anonymous diode-connected
  line stays a wire. Never label signal nets away (checked: a labelled net that a drain, collector, passive or cell
  pin drives onto another device's gate; diode-connected lines and bias/clock nets are exempt).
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
    NAMED bias line as labels (R6.2) rather than over the supply symbols; route an anonymous one at the side. Two crossings of a latch X are better than one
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

- R8.1 Output and conversion branches (inverters and buffers after a core, output drivers, mirror copies that turn a
  differential core single-ended, reference-output copies) stand BESIDE the core in its own band, at its outer sides
  (one per side when differential), near the node they read: their supply-side device in the core's supply row,
  their ground-side device in its ground row - never a separate band below the core (ALIGN comparator: one output
  inverter on each side). Exception: a following stage that is itself a core (a latch after a preamplifier) is a
  stage, stacked by R8.5 / R4.3.
- R8.2 An op-amp / OTA instance inside a larger circuit (switched-capacitor filter, S/H, LDO) is one symbol in the
  middle, the switch / capacitor input networks to its left. Every element of its feedback branch stands above or
  below the symbol between the summing-node vertical and the output vertical: the integrating capacitor in the
  amplifier's own column on the row next to it, a switched-feedback branch's capacitor and phase switch on the row
  outside it, in path order. Never move a feedback element over the input network or left of the summing node to
  shorten its return wire. In each half the input network and the feedback network stand side by side in the SAME
  rows (no separate row bands, which leave an empty quadrant); the shorter block packs toward the amplifier. In a
  fully differential circuit each half's feedback stays in its own half.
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
- R8.6 Bandgap / reference with an output branch and a start-up circuit: the output branch (an extra mirror copy of
  the core current into a resistor, or resistor + BJT; its node is the reference output) belongs to the CORE - draw it
  in the column directly beside the core on the output side, its mirror device on the core's supply row(s), its
  resistor / BJT on the core's rows; the reference port leaves from its node at the right edge. The start-up circuit
  is ONE block (its sense branch plus every device gated by the start-up node) beside the core, outboard of the output
  branch; an injector is never stacked into the branch it feeds (supply -> injector -> core node -> BJT is not a
  current branch for R1.2 / L4). Left to right: core (+ output branch) | start-up | error amplifier.
- R8.7 A clocked switch in series between two signal nodes (SC input or transfer switch, S/H or pass switch,
  auto-zero switch) lies horizontally in the wire it interrupts (`"symbol": "switch", "orient": "h"`) with its phase
  ABOVE; in the lower half of a drawing mirrored about a horizontal axis it is flipped, phase below, away from the
  axis. Exception: switches of stacked channels whose gates share one wired clock line keep their gates up. A shunt
  switch to a rail or common mode hangs vertically (R8.3).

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
