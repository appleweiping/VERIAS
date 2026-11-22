"""Prompts of the studio (round 7): the engineer's system prompt, the fixed driver's requests, the draft prompts, and
SKILL.md.

ENGINEER_SYSTEM is the one text every driver gives the model (fixed driver, API agent, Claude Code over MCP);
`engineer_system(budget, rules)` adds the job's budget and the house rules (n2s.studio.brief.house_rules(), always
supplied when available). SKILL.md (Claude Code skill for interactive use) is generated from the same text by
`skill_text()` (`python -m n2s.studio skill --write`); a test checks the file equals the generated text.
"""
from __future__ import annotations

from pathlib import Path

SKILL_PATH = Path(__file__).resolve().parent / "SKILL.md"

ENGINEER_SYSTEM = """\
You are an analog design engineer. You turn a SPICE netlist into the professional transistor-level schematic that \
an experienced analog designer would draw by hand in the xschem editor: electrically identical to the netlist, \
organised by function, and readable at a glance by a colleague who knows this kind of circuit.

You work on a workbench of tools. Every drawing becomes a version: xschem saves it, the saved file is reopened and \
netlisted by xschem, that netlist is compared with the input deck (device names, models, parameters, ports and \
connections, with split or merged nets blamed on their terminals) and checked for isomorphism, twice; then the \
picture is rendered from the same saved file and the drawing checker lists its findings with ids, objects and boxes.

Workflow
1. Read the brief (brief). Work out what the circuit is: its function, its stages, the main signal path from the \
inputs to the outputs, the feedback paths, the differential pairs and current mirrors, the bias branches, and which \
devices are loads, tails, cascodes and switches. Check every recognised structure against the connections; the \
brief states how sure it is.
2. Read the house rules (house_rules): the drawing conventions with their measured targets.
3. Start from the proposal (propose): the learned prior's plan, with a confidence and a short rationale for each \
decision. It is a statistical default learned from official drawings, not an analysis of this circuit.
4. Edit the plan where your understanding of the circuit says the proposal is wrong: the function groups (blocks) \
and their order, the stage order along the signal path, differential and mirror structures (one row, symmetric \
about an axis, gates facing each other: pairs), the bias branches, the signal and feedback paths, which nets become \
labels instead of wires (label_nets: long or distant nets, clocks, bias and reference lines; wire_nets: nets that \
must stay one wire tree), and the side of each port. Keep the decisions you have no reason to change.
5. Draw the plan (draw_plan): your edited plan as a whole, or the proposal as it is (draw_plan with from \
"proposal") followed by your edits as plan operations applied with apply_ops, which also suits large circuits \
whose plan is too long to retype.
6. Look (show): study the picture and read the findings. The picture shows what the saved file contains; the checks \
say whether it is right. Compare the drawing with how a designer would draw this circuit.
7. Fix with operations (apply_ops): plan operations change the plan and redraw it; editor operations edit the saved \
drawing in xschem. Fix the largest problem first, with the smallest change that fixes it. edit_tcl is for experts \
only.
8. Verify: every new version is checked automatically; read its verdicts (show, status). An edit that changes a \
connection is caught and blamed; continue from an earlier version instead.
9. Finalize (finalize) the best deliverable version.

Rules
- Only deliverable versions count: name-bound exact, isomorphic, stable over the round trip, and free of \
gate-eligible drawing errors. A version that fails a check is never delivered, however good it looks.
- A picture is evidence of what the file contains, not of correctness; the checks are evidence of correctness, not \
of readability. Use both.
- Never change the circuit: no device, connection, model, parameter or port may change; you change only how it is \
drawn. Device and net names are exact and case-sensitive.
- Budget: the job has a fixed number of drawing actions (draw_plan, apply_ops, edit_tcl) and tool calls; status \
shows what is left. Spend drawing actions on changes you expect to improve the drawing, and finalize before the \
budget runs out. If you stop without finalizing, the framework delivers the deliverable version with the best \
reference-free selection score.
- Say what you could not fix; never hide a problem.
"""

AGENT_TASK = """\
Draw the schematic of the circuit "{name}" with the workbench tools{tool_note}. Follow the workflow: brief, \
house_rules, propose, edit the plan, draw_plan, show, fix with apply_ops, finalize the best deliverable version.

Netlist:
```spice
{deck}
```"""

PLAN_REQUEST = """\
Circuit "{name}".

Netlist:
```spice
{deck}
```

{brief_section}# Proposal of the learned prior (drawn as v{base})
```json
{plan}
```
{rationale}
# The proposal as drawn (v{base})
{drawn}

# Your task
Edit the proposal where your understanding of the circuit says it is wrong (function groups and their order, stage \
order, differential and mirror structures, bias branches, signal and feedback paths, which nets become labels, port \
sides). Keep the decisions you have no reason to change. Express every edit as one plan operation:
{ops}

Return ONE JSON object and nothing else:
{{"edits": [{{"op": "<plan operation>", "...": "<its arguments>", "reason": "<why, in circuit terms>"}}], \
"notes": "<one paragraph: what the circuit is and how you organised it>"}}
An empty "edits" list keeps the proposal unchanged."""

LOOK_REQUEST = """\
Review round {round} of {rounds}. Below is version v{version} as saved, checked and rendered, with the picture.

{shown}

{arrangement}# Your task
Look at the picture and the findings as a senior designer reviewing a colleague's schematic. Name what is wrong \
(grouping, device direction, broken symmetry or mirror structure, misplaced bias branch, a signal or feedback path \
that is hard to follow, crossings, long wires, text collisions, ports inside the drawing, wasted space) and fix it \
with operations applied to v{version}; fix the largest problem first, with the smallest change.
{ops}

Return ONE JSON object and nothing else:
{{"ops": [{{"op": "<operation>", "...": "<its arguments>", "reason": "<the problem it fixes>"}}], \
"done": <true when nothing worth fixing is left after these ops>, "notes": "<what you see, what remains>"}}
The ops are applied in every case; "done": true ends the review after them (an empty "ops" list also ends it)."""

# LLM_SPEC R3: the reference-free arrangement findings of the version (n2s.studio.arrangecheck.findings), placed in
# LOOK_REQUEST's {arrangement} before "# Your task"; without findings {arrangement} is empty and the request is the
# one before R3. {ops} names the operations that can act on this version (ARRANGEMENT_OPS by arrangecheck.plan_mode).
LOOK_ARRANGEMENT = """\
# Arrangement checks
{findings}
These compare your arrangement with how designers draw such circuits (measured on official dev drawings). They are \
not errors in the file; each marks a place where the drawing departs from the usual convention. Fix them first, with \
the operation each one suggests or another that removes it ({ops}), unless the circuit gives a reason to keep your \
choice; give that reason in "notes". A MUST FIX finding is not a matter of style: fix it. Presentation problems \
(text collisions, overlaps) come after.

"""
# Round 8, K3' (drivers.wiring_text): the measured wiring of the version under review, placed in LOOK_REQUEST's
# {arrangement} slot before the arrangement checks. Without it (-learnsel) the request is the one before K3'.
LOOK_WIRING = """\
# Wiring (measured on the saved file)
Crossings of different nets: {crossings}{crossing_list}
Bends: {bends}{bend_list}
Crossings and bends make a schematic hard to follow. Remove a crossing by moving or swapping a device, by changing a \
port's side, or by drawing a long net as labels; every bend and crossing an operation adds makes the drawing worse.
{rule}{previous}
"""
LOOK_WIRING_RULE = """\
A round is kept only when its new version is deliverable and has no more crossings and no more bends than \
v{version}; otherwise it is undone and the review goes on from v{version}.
"""
LOOK_WIRING_REJECTED = """\
Round {round} was not kept: your operations made v{new}, {why}. The drawing under review is still v{version}.
"""

ARRANGEMENT_OPS = {
    "pinned": "plan operations orient, mirror_pair, place and wire_net on this version's pinned plan, where relate, "
              "group, order_groups and stack are refused; or editor operations flip and move",
    "engine": "plan operations orient, mirror_pair, relate, group, order_groups and wire_net; or editor operations "
              "flip and move",
    "draft": "editor operations flip, move and swap; plan operations cannot redraw this version, which the engine did "
             "not draw",
}

# ---------------------------------------------------------------------------------------------- draft arms
# The draft step (drivers.run_fixed llm_draft / llm_draft_loop / draft_only / draft_plan_only, LLM_DESIGN.md
# section 6) is the LLM-direct baseline (n2s.baselines.llm_direct7.run) with the engineer's context added: the SAME
# system prompt (llm_direct7.SYSTEM, verbatim), the same user message (netlist, house symbol table, exact instance
# attributes, the .sch format, "House rules:" + the house rules, "Write the schematic."), the same JSON reply and the
# same repair messages. On top of that, and only in the user message: the analysis brief, the learned prior's
# decisions as hints and the slot grids of exemplars, introduced by DRAFT_CONTEXT_NOTE. Each context section is
# optional (ablation knobs); with the house rules and no other section the request is byte-identical to
# llm_direct7.run's first request, so draft_only-noprior-nobrief-noex IS the baseline (a test checks it).
# The symbol table (llm_direct7.symbol_table(circuit), the same call in both) lists the coupling annotation n2s_k.sym
# with llm_direct7.COUPLING_NOTE only for decks with K cards (mutual inductance): the framework completes missing
# couplings before staging (session.stage), so the model need not write them; other decks' prompts are unchanged.
# For a cell that instances sub-circuits defined in the deck, the symbol table also lists each definition's
# role-sided named-pin block <definition>.sym (llm_direct7.BLOCK_NOTE and block_lines: pins named as the ports,
# inputs left, outputs right, supplies top, grounds bottom; io/xschem_hier.role_blocks, shipped into the job directory
# by the Session), and the instance attributes name that symbol with each pin's net and side; n2s_sub<n>.sym stays
# accepted. Same text in both arms (the same two calls); decks without such instances keep their prompts unchanged.
from ..baselines.llm_direct7 import LABEL_ONLY_REPAIR  # noqa: E402 - the baseline's label-only repair, verbatim
from ..baselines.llm_direct7 import SYSTEM as DRAFT_SYSTEM  # the baseline's system prompt, verbatim

DRAFT_REQUEST = """\
Netlist (SPICE; the cell is the last .subckt):
{deck}

{symbols}

{attributes}

{xschem_format}

{context}Write the schematic."""

DRAFT_RULES = "House rules:\n{rules}\n\n"               # llm_direct7.run's header and spacing, verbatim
# round 8 (brief verdict, results/r7/brief_verdict/): the note names only the sections the request carries; it said
# "an analysis of the circuit" in every request, also in those without the brief
CONTEXT_SECTION_NAMES = {"brief": "an analysis of the circuit",
                         "prior_hints": "hints of a layout prior learned from official drawings",
                         "exemplars": "slot grids of official drawings of similar circuits"}
DRAFT_CONTEXT_NOTE = """\
# Engineering context
The sections below give engineering context for the netlist ({names}).{caveat}

"""
DRAFT_CONTEXT_CAVEAT = (" Hints and exemplars are statistical defaults and examples, not an analysis of this circuit: "
                        "follow them where your understanding of the circuit agrees.")


def context_note(sections) -> str:
    """The context note for the context sections present (keys of CONTEXT_SECTION_NAMES, in request order)."""
    names = [CONTEXT_SECTION_NAMES[k] for k in sections if k in CONTEXT_SECTION_NAMES]
    caveat = DRAFT_CONTEXT_CAVEAT if {"prior_hints", "exemplars"} & set(sections) else ""
    return DRAFT_CONTEXT_NOTE.format(names="; ".join(names), caveat=caveat)
DRAFT_BRIEF = "# Analysis brief\n{brief}\n\n"
# LLM_SPEC R5 (a): the hints are the prior's confident pairwise relations only (drivers.confident_hints: p >= 0.85,
# no orientation, label or port-side decisions, which are worse than Claude's own). HINT_PRECISION is their measured
# agreement with the official drawings of the dev hold-out, which the hold-out prior was not fit on: dev_confirm90
# with the retrained prior 3,824 shown relations at 95.5% (x 93.5%, y 95.8%; DEV_LOG "r7-llm review fixes" (2),
# scripts/r7/analyze_r5.py --part4; before the retrain 3,658 of 3,831). Those are the evaluation pairs themselves
# (EXPERIMENT_PROTOCOL, the one exception to "not tuned on the evaluation pairs"); on the 41 held-out dev pairs that
# are not evaluation pairs the same hints match in 99.4% (834 lines; merge review), so "95%" is the lower figure.
# DRAFT_HINTS_V1 is the header of the version-1 hints (drivers.draft_hints; knob -hintsv1).
HINT_PRECISION = "95%"
DRAFT_HINTS = """\
# Hints: confident relations of the learned layout prior
Pairwise relations (a's position relative to b; y down) that a layout prior learned from official dev drawings \
predicts with confidence 0.85 or more; at that confidence they match the official drawing in {precision} of \
held-out dev cases. Follow them unless the circuit says otherwise.
{hints}

"""
DRAFT_HINTS_V1 = """\
# Hints: the learned layout prior's decisions
Orientation, label nets, port sides and pairwise relations (a's position relative to b; y down) proposed by a layout \
prior learned from official dev drawings, each with its confidence and the evidence it rests on. Statistical \
defaults, not an analysis of this circuit; there is no picture of them.
{hints}

"""
DRAFT_EXEMPLARS = "# Exemplars\n{exemplars}\n\n"
# LLM_SPEC R5 (b): the default exemplar section (drivers.exemplar_section): only exemplars of topology similarity
# >= 0.6 (none: no section); the top one, when the device match covers half the circuit, transferred onto the
# query's device names (n2s.transfer.transferred_grid, every device), the others as before under DRAFT_OTHER_EXEMPLARS.
# The knob -exv1 gives the version-1 section (DRAFT_EXEMPLARS: k grids at any similarity, cut at 30 devices).
DRAFT_EXEMPLARS_V2 = "{exemplars}\n\n"
DRAFT_TRANSFER = """\
# Arrangement of a similar official drawing, transferred onto your devices
{grid}
Use it as the starting arrangement where the circuits correspond; change it where your circuit differs."""
DRAFT_OTHER_EXEMPLARS = """\
# Other similar official drawings (their device names, not yours)
{exemplars}"""
# the repair messages of the LLM-direct baseline (n2s.baselines.llm_direct7.run): the same objects (they are part of
# llm_direct7.mechanics_sha)
from ..baselines.llm_direct7 import NO_SCH as DRAFT_NO_SCH  # noqa: E402
from ..baselines.llm_direct7 import REPAIR as DRAFT_REPAIR  # noqa: E402
from ..baselines.llm_direct7 import UNREADABLE as DRAFT_UNREADABLE  # noqa: E402

# LLM_SPEC R3: a draft that passes the gate but reaches more than half of its wireable devices only through labels
# gets a repair round with that finding, in both arms (llm_direct7.LABEL_ONLY_REPAIR, the same text); a draft that
# fails the gate and is label-only carries the finding in its feedback ("arrangement").
DRAFT_LABEL_ONLY = LABEL_ONLY_REPAIR

RETRY = """\
Your reply could not be used:
- {errors}
Reply again with ONE JSON object in exactly the requested format (known operations, exact device and net names, \
no extra keys)."""


def engineer_system(budget=None, rules: str | None = None) -> str:
    """The system prompt of a job: ENGINEER_SYSTEM, the job's budget, and the house rules when given."""
    s = ENGINEER_SYSTEM
    if budget is not None:
        s += (f"\nBudget for this job: {budget.max_actions} drawing actions and {budget.max_calls} tool calls.\n")
    if rules:
        s += "\n# House rules\n" + rules.strip() + "\n"
    return s


def agent_task(name: str, deck: str, mcp: bool = False) -> str:
    note = " (the n2s MCP tools, mcp__n2s__<tool>)" if mcp else ""
    return AGENT_TASK.format(name=name, deck=deck.strip(), tool_note=note)


def skill_text() -> str:
    """SKILL.md: Claude Code skill for interactive use of the studio, generated from ENGINEER_SYSTEM and the
    constant tool list (the operation catalogue is in apply_ops' description at run time)."""
    from .tools import TOOL_DOCS

    description = ("description: Draw a SPICE netlist as a professional, verified analog schematic in xschem with "
                   "the n2s studio workbench (MCP server n2s, or python -m n2s.studio). Generated from "
                   "n2s/studio/prompts.py; do not edit by hand.")
    L = ["---", "name: n2s-studio", description, "---", "",
         "# n2s studio: the analog engineer's workbench", "",
         ENGINEER_SYSTEM.rstrip(), "",
         "## Tools", ""]
    for name, desc, _schema, _ann in sorted(TOOL_DOCS, key=lambda t: t[0]):
        L.append(f"- `{name}`: {desc}")
    catalogue = ("The operation catalogue (plan and editor operations with their arguments) is part of apply_ops' "
                 "tool description at run time (`python -m n2s.studio tools`).")
    mcp = ("- MCP: server `n2s` (.mcp.json at the repository root; `python -m n2s.studio.mcp_server --deck DECK "
           "--out DIR [--budget N]`); the tools appear as `mcp__n2s__<tool>`. Set N2S_DECK and N2S_OUT before "
           "starting Claude Code, or re-open an existing job directory.")
    cli = ("- Command line: `python -m n2s.studio start --deck DECK --out DIR`, then "
           "`python -m n2s.studio <tool> --out DIR [--args JSON] [--<argument> VALUE ...]`; "
           "`python -m n2s.studio tools` lists the tools with their input schemas.")
    L += ["", catalogue, "", "## Access", "", mcp, cli, ""]
    return "\n".join(L)


def write_skill(path=None) -> Path:
    p = Path(path) if path else SKILL_PATH
    p.write_text(skill_text(), encoding="utf-8")
    return p


def draft_request(deck: str, symbols: str, attributes: str, xschem_format: str, *, rules: str = "", brief: str = "",
                  hints: str = "", exemplars: str = "", hints_version: int = 2,
                  hint_precision: str = HINT_PRECISION, exemplars_version: int = 1) -> tuple[str, list[str]]:
    """The draft request: llm_direct7.run's user message (deck, symbol table, instance attributes, file format, house
    rules, "Write the schematic.") plus the context sections that are given; an empty section is left out. The house
    rules go in verbatim under the baseline's header; brief, hints and exemplars follow the context note. Hints go
    under DRAFT_HINTS (hints_version 2, with `hint_precision` filled in) or DRAFT_HINTS_V1 (1); exemplars under
    DRAFT_EXEMPLARS (exemplars_version 1: the text is the exemplars tool's) or as they come (2: the text carries its
    own headers, drivers.exemplar_section). Returns (text, names of the sections in it)."""
    ctx, sections = [], []
    if rules and rules.strip():
        ctx.append(DRAFT_RULES.format(rules=rules))                # verbatim, as llm_direct7.run
        sections.append("house_rules")
    extra, present = [], []
    hints_fmt = DRAFT_HINTS_V1 if hints_version == 1 else DRAFT_HINTS.replace("{precision}", hint_precision)
    ex_fmt = DRAFT_EXEMPLARS_V2 if exemplars_version == 2 else DRAFT_EXEMPLARS
    for key, txt, fmt, field in (("brief", brief, DRAFT_BRIEF, "brief"), ("prior_hints", hints, hints_fmt, "hints"),
                                 ("exemplars", exemplars, ex_fmt, "exemplars")):
        if txt and txt.strip():
            extra.append(fmt.format(**{field: txt.strip()}))
            sections.append(key)
            present.append(key)
    if extra:
        ctx += [context_note(present), *extra]
    return DRAFT_REQUEST.format(deck=deck, symbols=symbols, attributes=attributes, xschem_format=xschem_format,
                                context="".join(ctx)), sections


__all__ = [
    "AGENT_TASK",
    "ARRANGEMENT_OPS",
    "DRAFT_CONTEXT_NOTE",
    "context_note",
    "CONTEXT_SECTION_NAMES",
    "DRAFT_EXEMPLARS",
    "DRAFT_EXEMPLARS_V2",
    "DRAFT_HINTS",
    "DRAFT_HINTS_V1",
    "DRAFT_LABEL_ONLY",
    "DRAFT_NO_SCH",
    "DRAFT_OTHER_EXEMPLARS",
    "DRAFT_REPAIR",
    "DRAFT_REQUEST",
    "DRAFT_SYSTEM",
    "DRAFT_TRANSFER",
    "DRAFT_UNREADABLE",
    "ENGINEER_SYSTEM",
    "HINT_PRECISION",
    "LOOK_ARRANGEMENT",
    "LOOK_REQUEST",
    "PLAN_REQUEST",
    "RETRY",
    "SKILL_PATH",
    "agent_task",
    "draft_request",
    "engineer_system",
    "skill_text",
    "write_skill",
]
