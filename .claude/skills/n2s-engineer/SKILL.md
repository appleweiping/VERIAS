---
name: n2s-engineer
description: Draw a SPICE netlist as a readable, verified xschem schematic like an analog engineer - understand the circuit, plan the floor plan, let the framework build it in xschem, look at the saved drawing, fix it (plan revisions or xschem editor scripts) and re-verify. Use when asked to draw / improve / review a schematic from a netlist with this repository.
---

# n2s engineer workflow (Claude Code operating the editor)

All commands run from the repository root after `source scripts/env_local.sh`. Every version is BUILT BY XSCHEM,
saved, re-opened, re-netlisted by xschem and checked against the input netlist (devices, connections, models,
parameters, ports; Netgen as a second opinion). The PNG you look at is rendered from that saved file.

1. Understand the circuit
   `python -m n2s.engineer brief DECK` - exact connections, current branches, drive graph, recognizer HINTS (may be
   wrong). Decide: function, blocks, signal path, matched pairs + one symmetry axis, bias branches, clocks, feedback.
2. Read the house rules and the floor-plan format
   `python -m n2s.engineer rules`
3. Start a session (optionally with the rule engine's draft as v0)
   `python -m n2s.engineer start DECK --out runs/my/CELL [--draft]`
4. Write a floor plan JSON (devices: col/row/gate[/orient/up]; labels; ports left/right/auto; port_dirs; groups;
   pairs; spacing) and draw it
   `python -m n2s.engineer plan runs/my/CELL plan.json`
   The command prints the picture path, the electrical check, the house-rule findings and the plan grid.
5. LOOK at the picture (Read the PNG). Name concrete problems with device/net names (grouping, device direction,
   broken symmetry, misplaced bias branch, hard-to-follow signal/feedback path, crossings, text collisions, ports
   inside the drawing). Fix them:
   - structural problems -> revise the plan and run step 4 again;
   - local problems the plan cannot express -> an xschem editor script using the helper procs
     (n2s_move/n2s_moveto/n2s_flip/n2s_wire/n2s_unwire/n2s_label/n2s_delete/n2s_setprop), then
     `python -m n2s.engineer edit runs/my/CELL edit.tcl [--base N]`
   A version that fails the electrical check is never delivered; fix it or go back to an earlier version.
6. `python -m n2s.engineer status runs/my/CELL` lists versions; `show DIR N` re-prints one.
   `python -m n2s.engineer finalize runs/my/CELL [--policy best|last|N]` writes runs/my/CELL/final/ (the .sch with
   its symbols, picture, xschem netlist, plan) - open the .sch in xschem to edit further.
Hierarchical decks: `python -m n2s.engineer run DECK --arm plan_loop --out DIR` draws each cell (children first) with
the same loop and netlists the design hierarchically. Automated loop with any configured model:
`python -m n2s.engineer run DECK --arm plan_loop --model claude-code-opus --out DIR` (profiles in configs/models.toml).
