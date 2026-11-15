"""Prompts of the engineering loop (round 6). Plain text in, JSON out; provider-neutral (n2s.model)."""
from __future__ import annotations

from pathlib import Path

KNOW = Path(__file__).resolve().parent / "knowledge"

PLAN_SCHEMA = """## Floor plan format (JSON object "plan")
{
  "devices": {"<device>": {"col": int, "row": int, "gate": "left"|"right", "orient": "v"|"h", "up": "<net>",
                           "left": "<net>", "symbol": "switch"}, ...},
  "labels": ["<net>", ...],
  "ports": {"<port net>": "left"|"right"|"auto", ...},
  "port_dirs": {"<port net>": "in"|"out"|"inout", ...},
  "groups": [{"name": "<function>", "devices": ["<device>", ...]}, ...],
  "pairs": [["<device>", "<device>"], ...],
  "spacing": "compact"|"normal"|"wide",
  "notes": "<one paragraph: the layout idea>"
}
- every device of the netlist exactly once in "devices"; col/row are small non-negative integers; one device per slot;
- "gate" only for transistors (side the gate/base faces); "orient" for two-terminal devices and switch-drawn MOS;
  "up" (the net at the top end of a vertical device) and "left" (the net at the left end of a horizontal one) only
  where you need them;
- "symbol": "switch" draws a MOS used as a clocked switch (gate on a clock/phase net, channel between two signal
  nodes) as a switch glyph, as designers draw switched-capacitor circuits; netlist and connections are unchanged;
  with "orient": "h" the switch lies horizontally IN the signal path (channel left-right on the line of the
  horizontal capacitors of its row, phase gate below); without it, it hangs vertically (shunt switches);
- "labels": nets drawn by name labels instead of wires; the engine wires each local piece (pins of one device or
  neighbouring slots) and labels each piece once; a clock net keeps a label at every pin; never supply/ground rails;
  only named nets (clocks, ports, named reference/bias lines) - an anonymous internal node (net4) is always wired;
- "ports": "left"/"right" puts the port's pin glyph on that OUTER EDGE of the drawing at the height of the pin it
  connects to (good for inputs/outputs); "auto" lets the engine choose: the outer edge when a straight wire from the
  net's outermost pin reaches it, otherwise the pin glyph stands at the edge and the net carries its name on its wire
  (a bias bar between two devices is named at its middle). A port net in "labels" is labelled once per local piece
  (a clock at every pin) and its pin glyph stands alone at the edge;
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


def plan_semantics() -> str:
    """The part of house_rules.md that documents the floor-plan format (how a plan maps to the drawing): it is DSL
    documentation, not a convention, so the 'w/o house rules' ablation keeps it."""
    text = house_rules()
    start = text.index("## How the plan maps to the drawing")
    end = text.index("\n## ", start + 5)
    return text[start:end].strip()


def house_conventions() -> str:
    """house_rules.md without the floor-plan section (for the direct-drawing baseline, which has no plan)."""
    text = house_rules()
    start = text.index("## How the plan maps to the drawing")
    end = text.index("\n## ", start + 5)
    return (text[:start] + text[end + 1:]).strip()


ROLE = ("You are a senior analog IC designer. You turn a SPICE netlist into the transistor-level schematic an "
        "experienced analog designer would draw by hand: electrically identical to the netlist, readable, and "
        "organised by the usual conventions, so that a colleague recognises the circuit at a glance.")
FRAMEWORK = ("You work through a framework. You decide the FLOOR PLAN: where each device sits on a slot grid, which way "
             "it faces, which nets become name labels, which side each port is on. A placement/routing engine draws "
             "the wires exactly for that plan, the xschem schematic editor builds and saves the drawing, and the "
             "framework re-opens the saved file, re-netlists it with xschem and checks it against the input netlist "
             "(devices, connections, models, parameters, ports). You then look at the actual saved drawing and "
             "improve it.")
UNDERSTAND = ("First understand the circuit as an analog engineer would: its function; the functional blocks and their "
              "devices; the main signal path from the inputs to the outputs; the current branches; the matched pairs "
              "and their common symmetry axis; bias/reference branches; clocks; feedback. Check every recognizer hint "
              "against the connections. Then make the floor plan")
REVIEW_GUIDE = ("Review the drawing as a senior designer reviewing a colleague's schematic. Compare it with how this "
                "circuit is normally drawn (house rules). Name concrete problems with device and net names: wrong "
                "grouping, wrong device direction, broken symmetry or mirror structure, misplaced bias branch, signal "
                "path or feedback path that is hard to follow, a drawing much wider than tall or with large empty "
                "areas, long wires across the drawing, crossings, text collisions, ports inside the drawing.")
KEEP_STRUCTURE = ("The planned STRUCTURE (which block is above / left of which, stacks, the symmetry axis, where the "
                  "bias branch sits) is how a designer organises this circuit: keep it. Fix readability with the "
                  "smallest change (a gate side, a port side, a free column, a label, a device or block moved). "
                  "Restructure only if the structure itself breaks a convention, and say which.")
DELIVERY = ("A revision that rearranges the planned structure for a cosmetic gain (fewer bends or jogs) is not "
            "delivered: the framework delivers the best-scored electrically exact version among those that keep the "
            "plan's arrangement.")


def direct_system_prompt(lib_help: str, rules: bool = True) -> str:
    """System text of the direct-drawing baseline: the same designer role, house conventions and checks as our loop,
    but the model writes every symbol position, wire, label and port itself (no floor plan, no engine)."""
    s = ["You are a senior analog IC designer. You turn a SPICE netlist into the transistor-level schematic an "
         "experienced analog designer would draw by hand: electrically identical to the netlist, readable, and "
         "organised by the usual conventions, so that a colleague recognises the circuit at a glance.",
         "",
         "You draw the complete schematic yourself: the position and orientation of every symbol, every wire, label "
         "and port, in the drawing format below. There is no placement or routing engine. The xschem schematic "
         "editor builds exactly what you give and saves it; the framework re-opens the saved file, re-netlists it "
         "with xschem and checks it against the input netlist (devices, connections, models, parameters, ports). "
         "You then look at the actual saved drawing and fix it.",
         ""]
    if rules:
        s += [house_conventions(), ""]
    s += [lib_help, "", "Always answer with ONE JSON object and nothing after it."]
    return "\n".join(s)


def finish_system_prompt(lib_help: str, rules: bool = True) -> str:
    """Round 6b v4 (script finishing): the system text when the model finishes the framework's drawing as an editor
    script - the same designer role and conventions; the starting point is the engine's exact drawing of the
    model's own floor plan, and the model edits it directly in the drawing format (no plan, no engine)."""
    s = ["You are a senior analog IC designer. You turn a SPICE netlist into the transistor-level schematic an "
         "experienced analog designer would draw by hand: electrically identical to the netlist, readable, and "
         "organised by the usual conventions, so that a colleague recognises the circuit at a glance.",
         "",
         "You are FINISHING a drawing. The framework's placement engine has drawn the circuit from a floor plan that "
         "follows the designer conventions and how designers drew related circuits; the drawing is electrically "
         "exact. You now edit it directly, as an editor script in the drawing format below: move or mirror any "
         "symbol, redraw any wire, add, move or remove name labels, move ports. Keep the planned arrangement (which "
         "block and device sits above / left of which, mirrored pairs about their axis, rails, signal flow) unless "
         "it is clearly wrong; improve what a designer would rework by hand. Check the picture against this list "
         "and fix every item that applies:",
         "- no wire runs around or under the whole drawing or above the supply / below the ground symbols: route it "
         "in the channel between the rows, or join a long net by two name labels;",
         "- cross-coupled, differential and gate-bus nets are straight lines between the devices they join, not "
         "stair-steps or detours; no avoidable crossing;",
         "- compact: no large empty band or column - move whole groups together, keeping their order; a sensible "
         "aspect ratio, not a long strip;",
         "- every port sits at the edge where its signal enters or leaves (inputs left, outputs right, supplies top, "
         "ground bottom, bias at the side of the devices it biases), with a short wire - never inside the drawing;",
         "- no name or label touching a wire, a symbol or another text;",
         "- mirrored halves drawn about one axis, rails as straight rows.",
         "Revise unless nothing on the list is left; then accept. "
         "The xschem schematic editor builds exactly what you give and saves it; the framework re-opens the saved "
         "file, re-netlists it with xschem and checks it against the input netlist (devices, connections, models, "
         "parameters, ports). A revision that is not exact is discarded and the last exact drawing is kept.",
         ""]
    if rules:
        s += [house_conventions(), ""]
    s += [lib_help, "", "Always answer with ONE JSON object and nothing after it."]
    return "\n".join(s)


def system_prompt(rules: bool = True, tcl: bool = False, ops: bool = False) -> str:
    s = [ROLE, "", FRAMEWORK, ""]
    if rules:
        s += [house_rules(), ""]
    else:                                   # ablation 'w/o house rules': conventions removed, plan semantics kept
        s += [plan_semantics(), ""]
    s += [PLAN_SCHEMA, ""]
    if ops:                                 # round 6b: named edit operations (plan + saved drawing)
        from .ops import ops_help
        s += [ops_help(), ""]
    if tcl:
        s += [TCL_HELP, ""]
    s += ["Always answer with ONE JSON object and nothing after it."]
    return "\n".join(s)


def plan_request(cell: str, brief_text: str, draft_grid: str | None = None, with_brief: bool = True,
                 netlist_text: str = "", rules: bool = True, exemplars: str = "") -> str:
    L = [f"# Task: plan the schematic of cell `{cell}`", ""]
    L.append(brief_text if with_brief else "## Input netlist\n```\n" + netlist_text.strip() + "\n```")
    if exemplars:                           # round 6b: designers' arrangements of dev circuits of the same kind
        L += ["", exemplars]
    if draft_grid:
        L += ["", "## Draft from the rule-based engine (you may start from it or plan from scratch)", "```",
              draft_grid, "```", "The image shows that draft as saved by xschem."]
    L += ["", UNDERSTAND + (" following the house rules." if rules else "."),
          "",
          'Answer: {"understanding": {"function": str, "blocks": [{"name": str, "devices": [str], "role": str}], '
          '"signal_path": str, "pairs": [[str, str]], "bias": [str], "clocks": [str], "notes": str}, '
          '"plan": {...floor plan...}}']
    return "\n".join(L)


def review_request(cell: str, round_no: int, rounds: int, state_text: str, image: bool = True, ops: bool = True,
                   tcl: bool = False, geometry: str = "", brief_text: str = "", rules: bool = True, note: str = "",
                   structure_rule: bool = True, picture_text: str = "") -> str:
    """Round 6b: the state of the drawing is the shared feedback text (n2s.engineer.feedback.version_text: electrical
    check with its issues, what the engine did not honour, plan repairs, house findings, plan, history), the same
    text every driver shows."""
    L = [f"# Review round {round_no} of {rounds}: cell `{cell}`", ""]
    if brief_text:
        L += [brief_text, ""]
    if image:
        L += ["The image is the CURRENT drawing exactly as saved by xschem (rendered from the saved file)."]
        if picture_text:                    # round 6b: large drawings come with readable tiles (n2s.xs.tiles)
            L += [picture_text]
    else:
        L += ["(No image in this configuration: judge the drawing from the plan grid and the checks below.)"]
    if note:                                # the last revision or edit could not be built (shown: last good drawing)
        L += ["", f"## Note\n{note}"]
    L += ["", state_text]
    if tcl and geometry:
        L += ["", "## Saved drawing geometry", "```", geometry, "```"]
    if rules:
        L += ["", REVIEW_GUIDE]
    else:
        L += ["", "Review the drawing as a senior designer reviewing a colleague's schematic. Name concrete problems "
              "with device and net names."]
    # round-6b review: no sentence about the delivery rule here - the review prompt must not depend on an arm's
    # selection policy, so that plan_loop_housesel / plan_loop_last are exact re-selections of plan_loop's versions
    L += [KEEP_STRUCTURE]
    L += ["Then choose ONE action:"]
    if ops:
        L.append('- "ops": a list of edit operations (see "Edit operations") for local fixes: move/swap/shift devices, '
                 'gate or port sides, labels, an empty column or row, label or text positions in the saved drawing;')
    L.append('- "revise": give a complete revised plan (for larger changes);')
    if tcl:
        L.append('- "edit": give an editor script (Tcl, helper procs) for a local fix the plan cannot express;')
    L += ['- "accept": the drawing is as good as it gets; stop.',
          "Every version is kept, so a change that turns out worse is not lost.",
          "",
          'Answer: {"problems": [str], "action": ' + ('"ops"|' if ops else "") + '"revise"|' + ('"edit"|' if tcl else "")
          + '"accept", ' + ('"ops": [...] or null, ' if ops else "") + '"plan": {...} or null'
          + (', "tcl": str or null' if tcl else "") + ', "expected_effect": str}']
    return "\n".join(L)


AGENT_TOOLS = ("You operate the framework through its tools: draw_plan (a complete floor plan -> a new version), "
               "apply_ops (edit operations on a version -> a new version), show, status, finalize. After every "
               "drawing you get the electrical check, what the engine did not honour, the house-rule findings, the "
               "plan and the picture of the SAVED drawing. Fix what the checks and the picture show with a REVISED "
               "complete plan (draw_plan): a revision may move blocks, re-pair devices, change labels, ports and gate "
               "sides at once, and revisions improved drawings more than small edits on the development set; use "
               "apply_ops only for a single local fix. Budget: the first plan plus at most three changes "
               "(draw_plan or apply_ops calls). Then call finalize (the delivery rule picks the version).")


def agent_system_prompt(rules: bool = True) -> str:
    """System text of the agent drivers (API tool calling, Claude Code over MCP): the loop's system prompt with the
    edit operations, plus how the tools are used."""
    return system_prompt(rules=rules, ops=True).replace("Always answer with ONE JSON object and nothing after it.",
                                                        AGENT_TOOLS)


def agent_task(cell: str, brief_text: str, rules: bool = True) -> str:
    return "\n".join([f"# Task: draw the schematic of cell `{cell}`", "", brief_text, "",
                       UNDERSTAND + (" following the house rules." if rules else ".") +
                       " Call draw_plan with it (put your understanding of the circuit in the plan's notes), look at "
                       "the result, improve it with a revised plan (apply_ops for a single local fix), and finalize."])


def skill_text() -> str:
    """The Claude Code skill (.claude/skills/n2s-engineer/SKILL.md), generated from the SAME texts as the batch loop's
    prompts (round 6b: one framework; the round-6 skill paraphrased them). `python -m n2s.engineer skill --write`."""
    head = ("---\nname: n2s-engineer\ndescription: Draw a SPICE netlist as a readable, verified xschem schematic like "
            "an analog engineer - understand the circuit, plan the floor plan, let the framework build it in xschem, "
            "look at the saved drawing, fix it with edit operations or a revised plan, and re-verify. Use when asked "
            "to draw / improve / review a schematic from a netlist with this repository.\n---\n")
    L = [head, "# n2s engineer workflow (Claude Code operating the editor)", "",
         "<!-- generated by `python -m n2s.engineer skill --write` from n2s/engineer/prompts.py; do not edit -->", "",
         ROLE, "", FRAMEWORK, "",
         "All commands run from the repository root after `source scripts/env_local.sh`. They are the framework's "
         "tools - the same steps, checks, feedback text and delivery rule as the automated loop "
         "(`python -m n2s.engineer run`), the API agent and the MCP server (`python -m n2s.engineer mcp DIR`, "
         "registered in .mcp.json as server `n2s`). Every version is BUILT BY XSCHEM, saved, re-opened, "
         "re-netlisted by xschem and checked against the input netlist (name-bound check and Netgen); the PNG you "
         "look at is rendered from that saved file.", "",
         "1. `python -m n2s.engineer start DECK --out runs/my/JOB` - a new job. A hierarchical deck is drawn cell by "
         "cell, children first (`cells runs/my/JOB`); each delivered cell becomes a symbol of its parents.",
         "2. `python -m n2s.engineer brief DECK` and `python -m n2s.engineer rules` - the analysis brief (exact "
         "connections, current branches, drive graph, recognizer HINTS that may be wrong), the house rules, the "
         "floor-plan format and the edit operations.",
         "3. " + UNDERSTAND + " following the house rules. Write it as plan.json and draw it: "
         "`python -m n2s.engineer plan runs/my/JOB plan.json`. The command prints the electrical check, what the "
         "engine did not honour, the house-rule findings, the plan and the picture path.",
         "4. LOOK at the picture (Read the PNG). " + REVIEW_GUIDE + " " + KEEP_STRUCTURE,
         "   - fix what you see with a revised complete plan -> step 3 again (on the development set, revisions improved "
         "drawings more than small edits);",
         "   - a single local fix: edit operations (ops.json, a list) -> `python -m n2s.engineer ops runs/my/JOB ops.json`.",
         "   Use at most three rounds of changes after the first plan (the budget of the automated loop).",
         "4b. Script finishing (after the plan rounds): `python -m n2s.engineer drawing runs/my/JOB [N]` prints the "
         "drawing the delivery rule picks (or version N) in the editor drawing format - every symbol position and "
         "mirroring, wire, label and port. Edit it as a designer finishes a drawing by hand (spacing, detours, "
         "crossings, port positions, colliding text; keep the planned arrangement), save it as drawing.json and "
         "submit it: `python -m n2s.engineer setdrawing runs/my/JOB drawing.json --base N`. It is built, saved, "
         "re-opened, re-netlisted and checked like every version; deliver a finished version by naming it "
         "(`finalize --version N`).",
         "5. `python -m n2s.engineer status runs/my/JOB` lists the versions and the one the delivery rule picks; "
         "`show DIR N` re-prints one. " + DELIVERY + " `python -m n2s.engineer finalize runs/my/JOB` delivers it "
         "(or `--version N`, refused if N is not electrically exact) into runs/my/JOB/final/ - open the .sch in "
         "xschem to edit further. A version that fails the electrical check is never delivered.", "",
         "Expert only: `python -m n2s.engineer edit DIR EDIT.tcl` runs a raw xschem editor script (helper procs "
         "n2s_move / n2s_flip_at / n2s_setsym / n2s_wire / n2s_label ...) on a version, with the same checks.",
         "Automated loop with any configured model (profiles in configs/models.toml): "
         "`python -m n2s.engineer run DECK --out DIR --model PROFILE [--driver agent]`."]
    return "\n".join(L) + "\n"


__all__ = ["system_prompt", "direct_system_prompt", "plan_request", "review_request", "house_rules", "house_conventions",
           "plan_semantics", "PLAN_SCHEMA", "TCL_HELP", "skill_text", "agent_system_prompt", "agent_task", "AGENT_TOOLS", "ROLE", "FRAMEWORK", "UNDERSTAND", "REVIEW_GUIDE",
           "KEEP_STRUCTURE", "DELIVERY"]
