# Analog transistor-level schematic style (designer knowledge for the intent author)

Generic drawing conventions of analog IC schematics as taught in standard textbooks (Razavi, *Design of Analog CMOS
Integrated Circuits*; Johns & Martin / Carusone, *Analog Integrated Circuit Design*; Gray, Hurst, Lewis & Meyer;
Baker, *CMOS Circuit Design, Layout, and Simulation*) and common industry practice. Written for this project; it
contains no drawing of any benchmark circuit. A constraint solver places and routes; these rules say what to ask for.

## Global organisation
1. Supply at the top, ground at the bottom; current flows downward. A device is drawn below every device that feeds
   current into it from the supply side.
2. Signal flows left to right: inputs enter at the left, outputs leave at the right. In a fully differential circuit
   the two halves are mirror images about one vertical axis, so the positive and negative inputs (and outputs) enter
   and leave on opposite sides; an input and the output it drives most directly usually sit on the same side.
3. One symmetry axis per differential circuit. Everything that belongs to the differential signal path (input pair,
   loads, cascodes, latches, reset/precharge devices, output buffers of the two halves) is drawn symmetric about that
   single axis. Tail and other single devices of the path sit on the axis.
4. Stages of one differential path are stacked vertically on the shared axis when they carry the same currents or
   regenerate together (e.g. a latch drawn directly above or below the pre-amplifier that drives it). Stages connected
   in cascade without sharing a current path are drawn left to right.
5. Bias generators, reference branches and start-up circuits are drawn to the left of (or below) the core they bias,
   in their own column; their output nets reach the core by net name.

## Matched devices and stacks
6. Matched pairs (differential pairs, mirror loads, cross-coupled pairs, cascode pairs) are drawn as mirror images
   facing each other at the same height; the gates of a pair driven by one bias net are joined by one horizontal wire
   on the axis.
7. A cascode device is drawn directly above (NMOS) or below (PMOS) the device it cascodes, in the same column.
8. A current mirror: the diode-connected reference device is drawn next to the devices that mirror it, gates joined
   by one horizontal wire; the reference current enters from the side.
9. Cross-coupled pairs are drawn as an X between two mirrored devices; regenerative latches sit on the main axis.
10. Switches in switched-capacitor and dynamic circuits are drawn in the signal path between the nodes they connect;
    clocked precharge/reset devices sit outboard (on the outer side) of the node they reset.

## Wires and labels
11. Clock nets (clk, phases, enables) are drawn as short name labels at every gate they drive, not as long wires.
12. Bias nets that travel far (from a bias generator to the core) are drawn as name labels; a bias net shared by the
    two devices of one pair is a short horizontal wire between their gates.
13. Signal nets of the main path are drawn as wires; do not label them away.
14. Supply and ground use rail symbols or labels at each device; avoid long supply wires across the drawing.
15. Avoid crossings between signal wires; if one is unavoidable, prefer a crossing of a cross-coupling or a feedback
    wire over a crossing of the forward path.

## Blocks
16. A functional block drawn by itself (an op-amp inside a switched-capacitor filter, an inverter driving an output)
    keeps its internal symmetry and is placed where its signals connect: buffers/inverters next to the outputs they
    drive, at the outer sides of a differential core.
17. Output stages and buffers are placed beside the core near the output side, not stacked above the whole circuit,
    unless they share the core's current path.
