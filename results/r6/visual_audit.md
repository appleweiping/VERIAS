# Visual audit of the delivered drawings (round 6, test split)

Claude agents viewed BEFORE (rules), AFTER (plan_loop) and OFFICIAL drawings per test pair (10 batches); a second agent re-examined every regression / defect / 'worse' claim (claims it could not confirm are removed here and listed per pair).

Pairs: 91; re-check: 508 of 531 claims confirmed.

## AFTER (Claude plan + loop) versus BEFORE (rule engine)

| group | n | better | mixed | same | worse | acceptable without rework |
|---|---|---|---|---|---|---|
| all | 91 | 72 | 13 | 2 | 4 | 43 |
| complexity: complex | 15 | 13 | 1 | 0 | 1 | 0 |
| complexity: medium | 40 | 36 | 4 | 0 | 0 | 17 |
| complexity: simple | 36 | 23 | 8 | 2 | 3 | 26 |
| dataset: align | 23 | 21 | 2 | 0 | 0 | 15 |
| dataset: amsbench_topology | 8 | 6 | 1 | 1 | 0 | 5 |
| dataset: analoggenie | 46 | 31 | 10 | 1 | 4 | 18 |
| dataset: image2net | 14 | 14 | 0 | 0 | 0 | 5 |
| category: amplifier | 30 | 24 | 5 | 1 | 0 | 17 |
| category: comparator | 8 | 7 | 1 | 0 | 0 | 1 |
| category: current_mirror | 5 | 4 | 1 | 0 | 0 | 4 |
| category: differential_pair | 5 | 3 | 2 | 0 | 0 | 3 |
| category: digital_logic_like | 3 | 2 | 1 | 0 | 0 | 0 |
| category: filter | 4 | 2 | 1 | 0 | 1 | 2 |
| category: hierarchical | 6 | 5 | 0 | 0 | 1 | 2 |
| category: oscillator | 6 | 6 | 0 | 0 | 0 | 3 |
| category: other | 2 | 1 | 0 | 0 | 1 | 2 |
| category: power_management | 10 | 9 | 0 | 1 | 0 | 5 |
| category: rf | 6 | 4 | 1 | 0 | 1 | 2 |
| category: switched_capacitor | 6 | 5 | 1 | 0 | 0 | 2 |

## Remaining defects in AFTER (pairs with at least one confirmed defect of the class)

| class | pairs |
|---|---|
| sparse / over-wide layout | 66 |
| labels | 56 |
| jogs / bends | 52 |
| long wires / detours | 46 |
| port placement | 44 |
| crossings | 41 |
| text overlap | 30 |
| bulk wires | 19 |
| symmetry / mirror | 14 |
| orientation | 1 |

## Deviations from the official arrangement (pairs)

| class | pairs |
|---|---|
| long wires / detours | 43 |
| port placement | 31 |
| symmetry / mirror | 28 |
| labels | 27 |
| crossings | 23 |
| text overlap | 13 |
| bulk wires | 12 |
| jogs / bends | 9 |
| sparse / over-wide layout | 8 |
| orientation | 6 |

## Pairs where AFTER is worse or mixed

- **cdb_lfa_current_mirror_ota** (align, amplifier, medium): mixed. Regressions: The vinn wire now crosses the m20s-to-m11 (vbiasnd) column, and the vinp wire crosses the m18s-to-m10 (voutp) column. Both crossings are long and unmarked.; The canvas is about 55% wider, with a large empty area between the top mirrors and the input pair (m17/m15 sit far below m21/m19).
- **cdb_lfa_five_transistor_ota** (align, amplifier, simple): mixed. Regressions: The vss_ota port moved from the lower left, near Mxn3, to the right edge next to vinn_ota and vout_ota. A supply now sits among the signal ports, with a long wire back to the bulk node.; vout_ota now leaves through a jog, and the canvas is wider.
- **amsb_easy_274** (amsbench_topology, amplifier, simple): mixed. Regressions: M3 moves far right (x~957 vs ~637 in BEFORE), leaving a large empty centre and a long net5 gate wire across the top.; RF is drawn in a U-shaped dip below the net1/VOUT level (down to y~760 and back up), and its 'RF' label floats about 115 px above it in empty space.; The VOUT node now has two adjacent junction dots (x~957 and ~977), a small jog from M3's drain, and another jog on the VOUT port wire.
- **ag_1008** (analoggenie, amplifier, complex): mixed. Regressions: The bias generators (M4/M5/M6/R0, R1/M17/M23, M22) are moved to a disconnected island at the lower-left and connected only by net38/net46 stub labels. About half of the canvas (lower right) is empty.; M20/M21 are detached below M12/M15 and joined by net19/net33 labels. The diode connections of M12 and M15 are shown as gate and drain labels instead of a wire.; Labels overlap symbols: net33 on the M14 gate, net38 on the M18 gate, net46 on the M19 gate, net33 on the M15 gate, net34 on the M2 gate, and VB1 on the M22 gate.
- **ag_129** (analoggenie, amplifier, simple): mixed. Regressions: R0 is drawn in a loop, so the net30 vertical crosses the IB1 horizontal without a dot. It reads like a 4-way junction.; R1 is drawn as a U-shaped hook extending left of net02 and returning under it, instead of BEFORE's direct horizontal between net02 and the output node.; The canvas is larger (1280x1252 vs 1062x972) and has more empty area.
- **ag_1051** (analoggenie, comparator, medium): mixed. Regressions: Preamp and latch are placed side by side, giving a 5096x1560 drawing with a ~1300 px empty gap. BEFORE stacked the preamp above the latch, as the official does.; Very long routes: net41 to the M12 gate goes over the top of the whole drawing, net38 to the M11 gate crosses the empty gap, and VCLK2 loops under the preamp to M7 and then under the latch to M13/M16.; More crossings. The net41-to-M4-gate wire crosses net38, and the net38-to-latch wire crosses the net41 vertical at M3. Under the latch, the VOUT1/VOUT2/VCLK2 return loops cross the M10-gate vertical and the M16 gate wire.
- **ag_933** (analoggenie, current_mirror, simple): mixed. Regressions: The compact two-row arrangement, which nearly matched the official one (diodes on the left, output stack on the right), became a diagonal staircase. M0 is top-left, M1/M2 in the middle and M3 bottom-right, which leaves the bottom-left and top-right quadrants empty.; The IREF2 bias branch moved to the far right, so the reference current IREF2 enters from the right edge, against the inputs-on-the-left convention.; The drawing is almost twice as wide (1296x652 against 682x692) for 4 devices.
- **ag_142** (analoggenie, differential_pair, medium): mixed. Regressions: The drawing grew to about 1956x1812 with a large empty centre (between M5 and M4, below M2), and the second-stage pair M5/M4 is spread across the full width.; net37 is routed in a large loop from R0/M0 out to the far left edge (x≈68), down, and back to M5's gate, so the VIN1 and VB1 ports end up enclosed by that wire.; net39 runs from R1/M1 right and down to M4's gate and crosses the VIN2 wire with no junction, a crossing BEFORE did not have.
- **ag_71** (analoggenie, differential_pair, simple): mixed. Regressions: Symmetry is broken at the outputs: VOUT1 taps just below R0 (y≈280), while VOUT2 taps much lower on M1's drain (y≈380), with a jog down to y≈420.; The drawing is wider (1336 against 990 px), with a large empty centre between the two halves.
- **ag_602** (analoggenie, digital_logic_like, medium): mixed. Regressions: The canvas grew to 5488x2260 (BEFORE 2560x1720), so at page scale the devices and text are tiny, with large empty areas between columns and in the bottom-left and bottom-right.; The inverter XI4 is placed alone at the bottom middle, far from both its input (VOUT1, at the right) and its output (net028, at the far left), so it needs two long loops along the bottom.; More clock labels overlap symbols. 'VCLK1' labels sit on top of M17, M10, M4, M7 and M3. In BEFORE, only M13 and M7 had this.
- **ag_651** (analoggenie, filter, simple): worse. Regressions: BEFORE drew the textbook arrangement (VIN1, then R0, then the node, then VOUT1 on one straight line, with C0 hanging down to VSS). AFTER bends the signal path: after R0 the wire turns down about 200 px to the C0 node, and VOUT1 leaves from that lower node with an extra jog, so input and output are at different heights.; The 'C0' label now sits right under the VOUT1 jog wire and is crowded.
- **ag_774** (analoggenie, filter, simple): mixed. Regressions: The inner order is M3 then M1. The official order has M1 (VIN1) next to M0 and M3 (VIN2) next to M2. So both inputs need long detours: VIN1 loops under the IB1 tail to reach M1, and VIN2 goes over the entire top of the drawing to reach M3.; The VIN2 detour drops vertically through the 'IOUT2' label text and wraps around the VIN2 port label.; The VIN1 and VIN2 detour wires run side by side about 20 px apart near x≈790-810.
- **ag_1044** (analoggenie, hierarchical, simple): worse. Regressions: The four switches sit in one horizontal row 2352 px wide (about 3.6:1), with a large empty gap between M0 and M3. BEFORE was a compact 2x2 grid (M3/M2 above M1/M0).; Gate labels collide with symbols: 'VCONT1' is written over M1's gate and runs into the name 'M1', and 'net7' is drawn over M3's gate.; The VCLK3 and VCLK4 output trunks run as two long parallel wires above the row and cross each other near M0: the VCLK3 jog crosses the VCLK4 riser at about x=887.
- **ag_666** (analoggenie, other, simple): worse. Regressions: VOUT1 no longer sits on the VIN1-R0 line: R0 runs into a long wire to a corner at the far right, drops to the D0 junction, and VOUT1 leaves from there with a small step in the wire. BEFORE had VIN1-R0-junction-VOUT1 in one straight row with D0 hanging below, which is the official arrangement; The canvas is wider (980 vs 640 px) only because of that long detour wire; The D0 label now sits right under the step in the VOUT1 wire
- **ag_1096** (analoggenie, rf, complex): worse. Regressions: Almost all connectivity is now through net-name labels instead of wires. Resistors R0-R7 float, with labels at both ends (for example net58/net35), and the whole bottom row (Q4-Q9, C0-C3) is separate symbols with pin labels. BEFORE drew every connection as a wire; Overlapping text everywhere: 'VSS' over '0' at Q6/Q4/Q8, 'net59' over '0' at Q0, the same at Q12 (net54), Q10 (net56) and Q2 (net61), 'VLO2'/'VLO1' printed on the base wires of Q1/Q11/Q13/Q3, 'VRF1' on the C3 lead, and 'net39'/'net29' on the C1/C2 plates; A stray VSS port floats at the top-left corner, apparently attached to nothing
- **ag_511** (analoggenie, rf, simple): mixed. Regressions: The layout is a 5:1 strip (1976x400) with a large empty gap between the M7 and M8 halves. BEFORE was a compact 2x2.; VOUT1 is now a port on the far left, so the outputs are split across both edges and one output sits on the input side.; The VBB1 port sits inside the drawing between M7 and M8, not on an edge.
- **ag_388** (analoggenie, switched_capacitor, simple): mixed. Regressions: M3 and M4 are drawn as ideal switch symbols, not NMOS transistors. The device type is lost, and the dummy M4 reads as a switch shorted by a rectangular wire loop, which is less clear than BEFORE's transistor with a shorted drain/source.; The new wiring has small jogs: VIN1 steps up to the M3 top terminal; the M3 bottom at y=220 and the node at y=240 are offset; VOUT1 jogs up to its port.
