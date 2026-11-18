# House rules: drawing an analog transistor-level schematic (n2s round 7)

These are drawing defaults, not electrical facts. The netlist decides connectivity; the brief says which structures
are present and how sure we are; these rules say how designers usually draw them. Every number below was measured on
the **development** split of the official drawings (exact references only; never validation or test) by
`scripts/r7/learn_conventions.py`. A rate is "the share of dev cases that follow the rule": a rule at 95% is a strong
default, a rule near 50% is a choice you have to make from the circuit. Rows and columns are counted with a tolerance
of 0.35 device pitch; the pitch is the median distance between neighbouring device centres.

## H1 Function grouping and stage order

- H1.1 Keep each functional block (input pair with its tail and load, a gain stage, a bias generator, a CMFB circuit,
  a latch) in one compact region; never interleave the devices of two blocks.
- H1.2 Signal flows from left to right: devices on input nets sit left of the devices that drive output nets in
  {{pct:rates.inputs_left_of_outputs}} of {{n:rates.inputs_left_of_outputs}} dev drawings with named inputs and
  outputs. Multi-stage circuits read stage by stage in signal order.
- H1.3 A bias generator stands beside the block it biases (usually to its left or below it), not between two stages.
- H1.4 Current flows down: a device whose lower channel net feeds another device's upper net is drawn above it in
  {{pct:rates.current_flows_down}} of {{n:rates.current_flows_down}} stacked pairs. A PMOS sits above an NMOS it
  connects to in {{pct:rates.pmos_above_nmos}} of {{n:rates.pmos_above_nmos}} connected pairs (PNP above NPN:
  {{pct:rates.pnp_above_npn}}).

## H2 Device orientation

- H2.1 Channels are vertical and follow the current: NMOS drain up ({{pct:rates.nmos_drain_up}}), PMOS source up
  ({{pct:rates.pmos_source_up}}), NPN collector up ({{pct:rates.npn_collector_up}}), PNP emitter up
  ({{pct:rates.pnp_emitter_up}}). A MOS with a rail on its channel has that rail pin on the rail's side (supply up,
  ground down) in {{pct:rates.mos_rail_consistent}}.
- H2.2 A gate (base) faces the other devices on its net: {{pct:rates.gate_faces_net}} of
  {{n:rates.gate_faces_net}} transistors whose gate net goes to one side. Flip a device horizontally rather than
  routing its gate wire around it.
- H2.3 Two-terminal parts stand vertically in the branch they belong to: resistors {{pct:rates.vertical_res}},
  current sources {{pct:rates.vertical_isrc}}, voltage sources {{pct:rates.vertical_vsrc}}, capacitors
  {{pct:rates.vertical_cap}}. A capacitor or resistor that bridges two columns (Miller capacitor, feedback resistor,
  series coupling) lies horizontally between them.

## H3 Mirror and differential structures

- H3.1 The two halves of a differential pair share one row and are mirror images of each other. When the brief
  rates the pair high (topology and names agree) this holds in {{pct:rates.diffpair_level_mirrored@high}} of
  {{n:rates.diffpair_level_mirrored@high}} dev cases; for a pair found by topology only it holds in
  {{pct:rates.diffpair_level_mirrored@medium}}: check such a pair against the circuit before drawing it as one.
- H3.2 Input-pair gates usually face outward, so each input enters from its own side (outward
  {{pct:categorical.diffpair_gates@high.rates.outward}}, inward {{pct:categorical.diffpair_gates@high.rates.inward}},
  same side {{pct:categorical.diffpair_gates@high.rates.same_side}} of level high-confidence pairs). The halves stand
  about {{num1:distributions.diffpair_sep_pitch.p50}} pitches apart (median).
- H3.3 The tail sits on the rail side of its pair (below an NMOS pair, above a PMOS pair):
  {{pct:rates.tail_outside_pair@high}} for high-confidence tails, centred on the pair's axis in
  {{pct:rates.tail_centred@high}}.
- H3.4 A cross-coupled pair is level and mirrored ({{pct:rates.xcoupled_level_mirrored}}); its crossing gate wires
  between the halves are expected.
- H3.5 An active-load mirror shares one row ({{pct:rates.mirror_load_level}}) with its reference at one end of the row
  ({{pct:rates.mirror_load_ref_at_end}}), directly above the pair half whose drain it carries.
- H3.6 A cascode device stands directly above (NMOS) or below (PMOS) the device it cascodes, in the same column
  ({{pct:rates.cascode_same_col}} of recognised cascodes; the rest are mostly bias stacks drawn side by side).

## H4 Bias branches

- H4.1 The devices of a bias mirror share one row ({{pct:rates.mirror_level}}). The diode-connected reference stands
  at an end of the row ({{pct:rates.mirror_ref_at_end}}), on the left in {{pct:rates.mirror_ref_left_given_end}} of
  those cases; its gate line then runs as one straight bar to the mirrored gates.
- H4.2 A bias leg (reference source or resistor plus its diode device) stands outside the devices it biases
  ({{pct:rates.bias_diode_at_end}}), most often to their left ({{pct:categorical.bias_diode_position.rates.left}}).
- H4.3 Do not stack a bias leg into a signal branch; give it its own column next to the block it serves.

## H5 Main signal and feedback paths

- H5.1 The main path from the inputs to the outputs is drawn with wires and reads left to right (H1.2); the
  drain-to-next-gate connections of a gain chain stay short.
- H5.2 Feedback and compensation elements (Miller capacitors, feedback resistors, CMFB returns) run above or below
  the forward path, outside it, never across the input row.
- H5.3 Keep crossings rare: the median dev drawing has {{num:distributions.crossings_per_device.p50}} crossings per
  device, and 90% have at most {{num:distributions.crossings_per_device.p90}}. Bends: median
  {{num:distributions.bends_per_device.p50}} per device.

## H6 Labels versus wires

- H6.1 Nets of the signal path stay wires. Labels in dev drawings by net class (net with at least two pins):
  internal (auto-named) nets {{pct:labels.by_class.internal}}, inputs {{pct:labels.by_class.in}}, outputs
  {{pct:labels.by_class.out}}, other named nets {{pct:labels.by_class.other}}, bias nets {{pct:labels.by_class.bias}},
  clocks {{pct:labels.by_class.clk}}.
- H6.2 An anonymous internal node is a wire, even when long ({{pct:labels.by_class.internal}} labelled). Only a named
  net (a bias line, a clock, a reference) becomes labels, and mainly where it reaches several separated places: bias
  nets with 2 pins are labelled in {{pct:labels.by_class_fanout.bias|2}}, with 6 or more in
  {{pct:labels.by_class_fanout.bias|6+}}.
- H6.3 A clock or phase net is named at each switch or clocked device it drives rather than wired across the drawing.
- H6.4 Never leave a device connected only through labels, and never put two labels of one net on neighbouring pins:
  draw the short wire.
- H6.5 Rails use local supply and ground symbols at each pin rather than one long rail wire (ground nets are drawn as
  several pieces joined by markers in {{pct:labels.by_class.rail_ground}} of dev cases, supply nets in
  {{pct:labels.by_class.rail_supply}}); do not request labels for rails.

## H7 Ports and supplies

- H7.1 Inputs enter at the left edge ({{pct:port_side.by_class.port_in.rates.L}} of {{n:port_side.by_class.port_in}}
  input ports), outputs leave at the right ({{pct:port_side.by_class.port_out.rates.R}} of
  {{n:port_side.by_class.port_out}}). Clock ports most often at the left ({{pct:port_side.by_class.port_clk.rates.L}});
  bias ports have no strong side (left {{pct:port_side.by_class.port_bias.rates.L}}): put them next to the gates they
  drive.
- H7.2 The two inputs on the gates of a recognised differential pair most often enter from opposite sides, each
  beside the half it drives (left and right {{pct:categorical.diffpair_inputs_sides.rates.opposite_LR}}, one side
  {{pct:categorical.diffpair_inputs_sides.rates.same_side}}, otherwise
  {{pct:categorical.diffpair_inputs_sides.rates.other}} of {{n:categorical.diffpair_inputs_sides}} dev cases).
  Differential outputs: opposite sides {{pct:categorical.out_pair_sides.rates.opposite_LR}}, one side
  {{pct:categorical.out_pair_sides.rates.same_side}}.
- H7.3 Supply symbols at the top ({{pct:port_side.by_class.marker_supply.rates.T}} of supply markers), ground symbols
  at the bottom ({{pct:port_side.by_class.marker_ground.rates.B}} of ground markers).
- H7.4 Every port is wired to its net by a short straight lead; a port placed level with the lead it joins needs no
  bend. Keep the netlist's port and rail names exactly.

## H8 Compactness and text clearance

- H8.1 Pack the drawing like the designers do: utilisation U median {{num:distributions.util.p50}} (half of the dev
  drawings between {{num:distributions.util.p25}} and {{num:distributions.util.p75}}); median nearest-neighbour
  distance {{num1:distributions.nn_med_grid.p50}} grid units; strip ratio median
  {{num:distributions.strip.p50}} (90% at most {{num:distributions.strip.p90}}).
- H8.2 Typical steps: {{num1:distributions.row_step_grid.p50}} grid units between rows and
  {{num1:distributions.col_step_grid.p50}} between columns (medians); a dev drawing has a median of
  {{num1:distributions.n_rows.p50}} rows and {{num1:distributions.n_cols.p50}} columns.
- H8.3 No empty quadrant, no device parked far away, no wire across empty sheet: bring connected blocks together
  instead.
- H8.4 Text clearance: every name, label and value keeps clear of wires, symbols and other text; widen the local gap
  for a label rather than overlapping it. No overlapping symbols, no wire through a symbol, no two wires on one line.

## H9 Review checklist (look at the render)

- H9.1 Look at the picture of the saved file and at the checker's findings; a picture is not a verification, and the
  checker's structural errors are gates.
- H9.2 Check, in this order: overlaps and wires through symbols; text on wires or symbols; inputs left and outputs
  right; supply up and ground down; pairs level and mirrored about one axis; mirrors in one row with a straight gate
  bar; tails and cascodes in their column; bias legs beside their block; signal nets as wires and labels only for
  named distant nets; crossings and detours; empty regions and stretched wires.
- H9.3 Fix what you see with plan edits or editor operations and look again: at most two fix rounds.
- H9.4 Report anything still wrong after two rounds as unresolved, with its finding id; never call a drawing finished
  while a gate finding remains.
