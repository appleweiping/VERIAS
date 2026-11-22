# House rules: drawing an analog transistor-level schematic (n2s round 7)

Drawing defaults, not electrical facts: the netlist decides connectivity and its structures, these rules say how
designers draw them. Each rate is the share of cases that follow the rule in the official **development**
drawings (never validation or test; `scripts/r7/learn_conventions.py`): near 95% a strong default, near 50% a choice
to make from the circuit. Rows and columns: device centres within 0.35 pitch, the median distance between neighbouring
devices.

## H1 Function grouping and stage order

- H1.1 Keep each functional block (an input pair with its tail and load, a gain stage, a bias generator, a latch) in
  one compact region: no other device stands inside the box of a recognised structure in
  {{pct:rates.structure_no_intruder}} of dev cases.
- H1.2 Signal flows from left to right: devices on input nets sit left of the devices that drive output nets in
  {{pct:rates.inputs_left_of_outputs}} of {{n:rates.inputs_left_of_outputs}} dev drawings, and along a signal path the
  next device stands level with or right of the previous one in {{pct:rates.brief_signal_path_ltr_step}} of path steps.
  Multi-stage circuits read stage by stage, with wires along the main path.
- H1.4 Current flows down: a device whose lower channel net feeds another device's upper net is drawn above it in
  {{pct:rates.current_flows_down}} of {{n:rates.current_flows_down}} stacked pairs. A PMOS sits above an NMOS it
  connects to in {{pct:rates.pmos_above_nmos}} of {{n:rates.pmos_above_nmos}} connected pairs (PNP above NPN:
  {{pct:rates.pnp_above_npn}}).

## H2 Device orientation

- H2.1 Channels are vertical and follow the current: NMOS drain up ({{pct:rates.nmos_drain_up}}), PMOS source up
  ({{pct:rates.pmos_source_up}}), NPN collector up ({{pct:rates.npn_collector_up}}), PNP emitter up
  ({{pct:rates.pnp_emitter_up}}). A MOS with a rail on its channel has that rail pin on the rail's side (supply up,
  ground down) in {{pct:rates.mos_rail_consistent}}. Exception: a clocked pass switch (gate on a clock or phase,
  channel between two non-rail nets) lies horizontally in the line it interrupts, gate up or down
  ({{pct:rates.clocked_pass_horizontal}} of {{n:rates.clocked_pass_horizontal}}; such a MOS without a clock
  {{pct:rates.pass_mos_horizontal@not_clocked}}).
- H2.2 A gate (base) faces the other devices on its net: {{pct:rates.gate_faces_net}} of
  {{n:rates.gate_faces_net}} transistors whose gate net goes to one side. Flip a device horizontally rather than
  routing its gate wire around it.
- H2.3 A two-terminal part with one end on a rail stands vertical ({{pct:rates.vertical_twoterm@shunt}}) with that end
  toward its rail ({{pct:rates.twoterm_rail_end_outward}}); current and voltage sources stand vertical
  ({{pct:rates.vertical_isrc}}, {{pct:rates.vertical_vsrc}}). Between two signal nets there is no strong axis:
  capacitors lie horizontal in {{pct:rates.horizontal_cap@series}}, resistors in {{pct:rates.horizontal_res@series}}.

## H3 Mirror and differential structures

- H3.1 The two halves of a differential pair share one row and are mirror images of each other. When the names
  agree with the topology (e.g. the gates on INP / INN or IN+ / IN-) this holds in
  {{pct:rates.diffpair_level_mirrored@high}} of {{n:rates.diffpair_level_mirrored@high}} dev cases; for a pair found by
  topology only it holds in {{pct:rates.diffpair_level_mirrored@medium}}: check such a pair against the circuit before
  drawing it as one.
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
- H3.6 A cascode device on a series node (the node joins only it and the device it cascodes) stands directly above
  (NMOS) or below (PMOS) that device in its column ({{pct:rates.cascode_same_col@series}}). Where the node also feeds
  other devices (a folding or output node) it shares the column less often ({{pct:rates.cascode_same_col@shared}}):
  place it with the branch its current follows.
- H3.7 Mirror symmetric neighbours: two transistors of the same kind side by side in one row that share a gate net or
  a non-rail source or drain net are drawn as mirror images, not with both gates on one side
  ({{pct:rates.sym_mirrored@shared_gate}} and {{pct:rates.sym_mirrored@shared_channel}} of dev cases). A shared gate
  net (a mirror, a bias line): gates face each other ({{pct:rates.sym_inward@shared_gate}}; cross-coupled pairs
  {{pct:rates.sym_inward@cross_coupled}}). A shared source or drain net (a differential pair, one output node): gates
  face outward ({{pct:rates.sym_outward@shared_channel}}). Sharing only a rail: no preferred facing (outward
  {{pct:rates.sym_outward@rail_only}}); follow the gate nets (H2.2).

## H4 Bias branches

- H4.1 The devices of a bias mirror share one row ({{pct:rates.mirror_level@one_output}} with one output; a bias
  distribution whose outputs feed different blocks {{pct:rates.mirror_level@distribution}}). The diode-connected
  reference stands at an end of the row ({{pct:rates.mirror_ref_at_end}}), on the left in
  {{pct:rates.mirror_ref_left_given_end}} of those cases.
- H4.2 A bias leg (reference source or resistor plus its diode device) stands beside the devices it biases, outside
  them ({{pct:rates.bias_diode_at_end}}), on either side: left {{pct:categorical.bias_diode_position.rates.left}},
  right {{pct:categorical.bias_diode_position.rates.right}}.

## H5 Feedback and crossings

- H5.2 A compensation or feedback element around one stage (a Miller capacitor, a resistor from a transistor's drain
  back to its gate) stands next to that transistor ({{pct:rates.bridge1_beside_stage}} within 1.5 pitches). Feedback
  across several stages lies above or below the whole forward path in only {{pct:rates.brief_feedback_outside}}: keep
  its wires short.
- H5.3 Keep crossings rare: the median dev drawing has {{num:distributions.crossings_per_device.p50}} crossings per
  device, and 90% have at most {{num:distributions.crossings_per_device.p90}}. Bends: median
  {{num:distributions.bends_per_device.p50}} per device.

## H6 Labels versus wires

- H6.1 Nets of the signal path stay wires. Labels in dev drawings by net class (net with at least two pins):
  internal (auto-named) nets {{pct:labels.by_class.internal}}, inputs {{pct:labels.by_class.in}}, outputs
  {{pct:labels.by_class.out}}, other named nets {{pct:labels.by_class.other}}, bias nets {{pct:labels.by_class.bias}},
  clocks {{pct:labels.by_class.clk}}.
- H6.2 An anonymous internal node is a wire, even when long. A named net
  (a bias line, a clock, a reference) becomes labels mainly when its devices stand far apart: at 4 or more rows plus
  columns apart, bias nets are labelled in {{pct:labels.by_class_span.bias|far}} and other named nets in
  {{pct:labels.by_class_span.other|far}}; nearer, in only {{pct:labels.by_class_span.bias|near}} and
  {{pct:labels.by_class_span.other|near}}: draw the short wire.
- H6.3 A clock or phase net is named at each switch or clocked device it drives rather than wired across the drawing
  ({{pct:labels.by_class.clk}} of dev clock nets).
- H6.4 Never leave a device connected only through labels: more than half of the devices reached only through labels
  occurs in {{n:rates.label_only_over_half.k}} of {{n:rates.label_only_over_half}} dev drawings.
- H6.5 Ground: a local ground symbol at each ground pin (ground nets in several pieces joined by markers in
  {{pct:labels.by_class.rail_ground}} of dev cases). Supply: one wired rail along the top with one supply symbol;
  supply nets come in pieces in only {{pct:labels.by_class_size.rail_supply|simple}} of drawings up to 10 devices,
  {{pct:labels.by_class_size.rail_supply|medium}} at 11-25 and {{pct:labels.by_class_size.rail_supply|complex}} above,
  where supply pins lie far apart. A supply-like net without a rail name (a regulator's VIN) is labelled in only
  {{pct:rates.brief_rail_like_labelled}}: wire it. Do not request labels for rails. A rail that is a declared port keeps
  its port pin (the check needs every declared port), beside its rail symbol.

## H7 Ports and supplies

- H7.1 Inputs enter at the left edge ({{pct:port_side.by_class.port_in.rates.L}} of {{n:port_side.by_class.port_in}}
  input ports), outputs leave at the right ({{pct:port_side.by_class.port_out.rates.R}} of
  {{n:port_side.by_class.port_out}}). Clock ports most often at the left ({{pct:port_side.by_class.port_clk.rates.L}}).
  A port that drives only gates (a bias or control input) has no strong side: most often the edge nearest the gates
  it drives ({{pct:rates.gate_port_nearest_edge}}), inside the drawing in {{pct:rates.gate_port_inside}}.
- H7.2 Differential port pairs have no strong side: the inputs on a recognised pair's gates enter from opposite
  sides in {{pct:categorical.diffpair_inputs_sides.rates.opposite_LR}}, from one side in
  {{pct:categorical.diffpair_inputs_sides.rates.same_side}}; outputs from opposite sides in
  {{pct:categorical.out_pair_sides.rates.opposite_LR}}, from one side in {{pct:categorical.out_pair_sides.rates.same_side}}.
- H7.3 Supply symbols at the top ({{pct:port_side.by_class.marker_supply.rates.T}} of supply markers), ground symbols
  at the bottom ({{pct:port_side.by_class.marker_ground.rates.B}} of ground markers). Keep the netlist's port and rail
  names exactly.

## H8 Compactness and text clearance

- H8.1 Pack the drawing like the designers do: utilisation U median {{num:distributions.util.p50}} (half of the dev
  drawings between {{num:distributions.util.p25}} and {{num:distributions.util.p75}}); median nearest-neighbour
  distance {{num1:distributions.nn_med_grid.p50}} grid units; strip ratio median {{num:distributions.strip.p50}} (90%
  at most {{num:distributions.strip.p90}}). Bring connected blocks together; leave no empty quadrant.
- H8.2 Typical steps: {{num1:distributions.row_step_grid.p50}} grid units between rows and
  {{num1:distributions.col_step_grid.p50}} between columns (medians); a dev drawing has a median of
  {{num1:distributions.n_rows.p50}} rows and {{num1:distributions.n_cols.p50}} columns.
- H8.4 Text clearance: names, labels and values keep clear of wires, symbols and other text; no overlapping symbols,
  no wire through a symbol, no two wires on one line (the checker reports each one).

## H9 Review checklist (look at the render)

- H9.1 Look at the picture of the saved file and at the checker's findings; a picture is not a verification, and the
  checker's structural errors are gates.
- H9.2 Check, in this order: overlaps and text on wires (H8.4); stage order and rail sides (H1.2, H7); mirror images
  and pair facing (H3); tails, cascodes and bias legs (H3.3, H3.6, H4); labels (H6); crossings and empty regions
  (H5.3, H8).
- H9.3 Fix what you see with plan edits or editor operations and look again: at most two fix rounds.
- H9.4 Report anything still wrong after two rounds as unresolved, with its finding id; never call a drawing finished
  while a gate finding remains.
