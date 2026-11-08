# Interactive mode demo: Claude Code operating xschem through the project commands

Circuit: `data/r6_bench/ex_double_tail_sense_amplifier` (development split). Operator: Claude Code (Opus 5.5) in
the round-6 session, following `.claude/skills/n2s-engineer/SKILL.md`. Every version below was built and saved by
xschem, re-opened, re-netlisted by xschem and checked against the input netlist (name-bound + Netgen).

| version | how | result |
|---|---|---|
| v0 `plan_v1` | `python -m n2s.engineer plan DIR plan_v1.json`: own floor plan (latch above the pre-amp on one axis, reset and precharge devices outboard, inputs from the sides, clocks as labels) | exact; house score 5.01 (CLK label on MTAIL_2's symbol) |
| v1 `clk_label` | `python -m n2s.engineer edit DIR edit_v2.tcl --base 0` with the first version of the wire helper (off-by-one wire index) | **rejected**: name-bound FAIL (CLK_B stub deleted) + overlapping wires; the helper was fixed (`n2s.xs.tcl_lib`: `wire_coord`/`select wire` are 0-based) |
| v2 `clk_label` | the same editor script after the fix: longer gate stub, label text facing away | exact; house score 3.01 - **delivered** |
| v3 `plan_v3` | plan revision (DIP/DIN pins beside their nets) | exact but worse (DIN pin inside the drawing, 7.06) - not delivered |

Final: `double_tail/final/double_tail.sch` (+ symbols, xschemrc; opens in xschem), `final/drawing.png`,
`final/xschem_netlist.spice`. The failed v1 shows the safety net: an editor script that breaks a connection never
reaches the delivered file.
