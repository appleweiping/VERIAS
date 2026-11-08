"""Prompts of the engineering loop (round 6). Plain text in, JSON out; provider-neutral (n2s.model)."""
from __future__ import annotations

from pathlib import Path

KNOW = Path(__file__).resolve().parent / "knowledge"

PLAN_SCHEMA = """## Floor plan format (JSON object "plan")
{
  "devices": {"<device>": {"col": int, "row": int, "gate": "left"|"right", "orient": "v"|"h", "up": "<net>",
                           "symbol": "switch"}, ...},
  "labels": ["<net>", ...],
  "ports": {"<port net>": "left"|"right"|"auto", ...},
  "port_dirs": {"<port net>": "in"|"out"|"inout", ...},
  "groups": [{"name": "<function>", "devices": ["<device>", ...]}, ...],
  "pairs": [["<device>", "<device>"], ...],
  "spacing": "compact"|"normal"|"wide",
  "notes": "<one paragraph: the layout idea>"
}
- every device of the netlist exactly once in "devices"; col/row are small non-negative integers; one device per slot;
- "gate" only for transistors (side the gate/base faces); "orient"/"up" only where you need them;
- "symbol": "switch" draws a MOS used as a clocked switch (gate on a clock/phase net, channel between two signal
  nodes) as a switch glyph, as designers draw switched-capacitor circuits; netlist and connections are unchanged;
- "labels": only nets that should be drawn as name labels (clocks, far-travelling biases); never supply/ground rails;
- "ports": "left"/"right" puts the port's pin glyph on that OUTER EDGE of the drawing at the height of the pin it
  connects to (good for inputs/outputs); "auto" puts it beside its own net (good for a bias net that ends on a gate
  bar between two devices: the glyph sits just above the bar instead of a wire running around a device to the edge);
  "port_dirs": in for inputs/bias/clock, out for outputs; "spacing": slot pitch the engine tries first (compact =
  tighter rows/columns; the engine widens automatically when a plan cannot be routed at that pitch);
- "groups"/"pairs": your functional groups and the matched pairs you intend to draw symmetric (they are checked)."""

TCL_HELP = """## Editor script (optional, action "edit")
A Tcl script run by xschem on the saved drawing, then saved, re-netlisted and checked. Coordinates are xschem units
(y grows downward; devices are 40x60 boxes; grid 10). Helper procs:
  n2s_move NAME DX DY | n2s_moveto NAME X Y | n2s_flip NAME | n2s_delete NAME
  n2s_wire X1 Y1 X2 Y2 (axis-aligned) | n2s_unwire X1 Y1 X2 Y2 | n2s_label NET X Y ?FLIP? ?BELOW?
  n2s_setprop NAME KEY VALUE (never change electrical properties)
Moving a device does NOT move its wires: re-wire with n2s_unwire/n2s_wire in the same script. Use edits only for
local fixes the plan cannot express (a wire jog, a label position); use a revised plan for anything else."""


def house_rules() -> str:
    return (KNOW / "house_rules.md").read_text(encoding="utf-8")


def system_prompt(rules: bool = True, tcl: bool = False) -> str:
    s = ["You are a senior analog IC designer. You turn a SPICE netlist into the transistor-level schematic an "
         "experienced analog designer would draw by hand: electrically identical to the netlist, readable, and "
         "organised by the usual conventions, so that a colleague recognises the circuit at a glance.",
         "",
         "You work through a framework. You decide the FLOOR PLAN: where each device sits on a slot grid, which way it "
         "faces, which nets become name labels, which side each port is on. A placement/routing engine draws the "
         "wires exactly for that plan, the xschem schematic editor builds and saves the drawing, and the framework "
         "re-opens the saved file, re-netlists it with xschem and checks it against the input netlist (devices, "
         "connections, models, parameters, ports). You then look at the actual saved drawing and improve it.",
         ""]
    if rules:
        s += [house_rules(), ""]
    s += [PLAN_SCHEMA, ""]
    if tcl:
        s += [TCL_HELP, ""]
    s += ["Always answer with ONE JSON object and nothing after it."]
    return "\n".join(s)


def plan_request(cell: str, brief_text: str, draft_grid: str | None = None, with_brief: bool = True,
                 netlist_text: str = "") -> str:
    L = [f"# Task: plan the schematic of cell `{cell}`", ""]
    L.append(brief_text if with_brief else "## Input netlist\n```\n" + netlist_text.strip() + "\n```")
    if draft_grid:
        L += ["", "## Draft from the rule-based engine (you may start from it or plan from scratch)", "```",
              draft_grid, "```", "The image shows that draft as saved by xschem."]
    L += ["", "First understand the circuit as an analog engineer would: its function; the functional blocks and their "
          "devices; the main signal path from the inputs to the outputs; the current branches; the matched pairs and "
          "their common symmetry axis; bias/reference branches; clocks; feedback. Check every recognizer hint against "
          "the connections. Then make the floor plan following the house rules.",
          "",
          'Answer: {"understanding": {"function": str, "blocks": [{"name": str, "devices": [str], "role": str}], '
          '"signal_path": str, "pairs": [[str, str]], "bias": [str], "clocks": [str], "notes": str}, '
          '"plan": {...floor plan...}}']
    return "\n".join(L)


def review_request(cell: str, round_no: int, rounds: int, lvs_summary: str, findings: str, grid: str, plan_json: str,
                   fidelity: dict, history: list, image: bool = True, tcl: bool = False, geometry: str = "",
                   brief_text: str = "") -> str:
    L = [f"# Review round {round_no} of {rounds}: cell `{cell}`", ""]
    if brief_text:
        L += [brief_text, ""]
    if image:
        L += ["The image is the CURRENT drawing exactly as saved by xschem (rendered from the saved file)."]
    else:
        L += ["(No image in this configuration: judge the drawing from the plan grid and the checks below.)"]
    L += ["", f"## Electrical check of the saved file\n{lvs_summary}", "", f"## House-rule checks (automatic)\n{findings}",
          "", "## What the engine did not honour from the plan", str({k: v for k, v in fidelity.items() if v}) or "-",
          "", "## Current plan (grid)", "```", grid, "```", "## Current plan (JSON)", "```json", plan_json, "```",
          "", "## Versions so far (index: house score, electrical)", "\n".join(history)]
    if tcl and geometry:
        L += ["", "## Saved drawing geometry", "```", geometry, "```"]
    L += ["", "Review the drawing as a senior designer reviewing a colleague's schematic. Compare it with how this "
          "circuit is normally drawn (house rules). Name concrete problems with device and net names: wrong "
          "grouping, wrong device direction, broken symmetry or mirror structure, misplaced bias branch, signal path "
          "or feedback path that is hard to follow, crossings, text collisions, ports inside the drawing.",
          "The planned STRUCTURE (which block is above / left of which, stacks, the symmetry axis, where the bias "
          "branch sits) is how a designer organises this circuit: keep it. Fix readability with the smallest change "
          "(a gate side, a port side, a free column, a label, a device moved within its block). Restructure only if "
          "the structure itself breaks a convention, and say which. A revision that rearranges the planned structure "
          "for a cosmetic gain (fewer bends or jogs) is not delivered: the framework delivers the best-scored "
          "electrically exact version among those that keep the plan's arrangement.",
          "Then choose ONE action:",
          '- "revise": give a complete revised plan that fixes the problems;']
    if tcl:
        L.append('- "edit": give an editor script (Tcl, helper procs) for a local fix the plan cannot express;')
    L += ['- "accept": the drawing is as good as it gets; stop.',
          "Every version is kept, so a revision that turns out worse is not lost.",
          "",
          'Answer: {"problems": [str], "action": "revise"|' + ('"edit"|' if tcl else "") + '"accept", '
          '"plan": {...} or null' + (', "tcl": str or null' if tcl else "") + ', "expected_effect": str}']
    return "\n".join(L)


__all__ = ["system_prompt", "plan_request", "review_request", "house_rules", "PLAN_SCHEMA", "TCL_HELP"]
