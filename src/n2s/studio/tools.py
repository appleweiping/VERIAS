"""The workbench (round 7): ONE tool registry over one design session, for every way of driving the studio.

    fixed driver      n2s.studio.drivers.run_fixed            the framework calls the model at fixed steps
    API agent         n2s.studio.drivers.run_agent_api        a model with native tool calling calls the tools
    Claude Code       n2s.studio.mcp_server (stdio MCP)       Claude Code calls the tools (headless `claude -p` through
                      n2s.studio.drivers.run_agent_claude_code, or interactively through .mcp.json)
    command line      python -m n2s.studio <tool> ...         a person or a Claude Code session calls them as commands

    wb = Workbench(session, Budget(max_actions=6, max_calls=60))
    wb.call("draw_plan", {"plan": {...}})   -> ToolOutput(text, images, version, is_error, data)

The tool list is constant (TOOL_NAMES): brief, house_rules, propose, exemplars, draw_plan, apply_ops, edit_tcl, show,
status, finalize. Every input schema is closed (additionalProperties false) and every call is checked against it
before anything runs; every call is logged to <out>/tools.jsonl (tool, args, result summary, version, time).
Drawing actions (draw_plan, apply_ops, edit_tcl) count against Budget.max_actions; all calls against
Budget.max_calls (show, status and finalize stay available when the call budget is spent, so a driver can always
deliver).

Every result says what it is evidence of: a picture shows what the saved file contains; the checks are the name-bound
comparison and the isomorphism of xschem's own netlist of that file against the input deck. A non-deliverable version
is a normal result (is_error is False); is_error means the operation itself failed or was refused.

Who decided what is recorded for the decision ledger (n2s.studio.ledger): <out>/provenance.jsonl has one line per new
version (tool, actor, base = the version's parent, the version's own applied ops, their reasons and results, and for
apply_ops the call's base and all its op results), <out>/proposal.json the learned prior's last proposal and
<out>/proposal_plan.json its plan; <out>/plans/v<k>.json holds every version's whole plan.

Plans: draw_plan takes a whole plan, or `from`: "proposal" / "v<k>" to draw a plan by reference (a large circuit's
plan does not fit in a 12k-character tool result: propose shows it inline only when it is short and names its file
otherwise). The plan keys are the engine's: relations, rows, cols, blocks, block_order, label_nets, wire_nets, pairs,
orient, port_side, islands, axis, first, axis_policy, label_policy, port_policy, compact, text_clear, rails,
route_tree (MODEL_PLAN_KEYS; PLAN_KEYS
adds the pin-only keys of plans read from drawings); every one is validated against the circuit before anything is
drawn.

The learned prior is loaded once per process (load_prior) and wrapped in MemoPrior, so the proposal and the
selection score's prior log-likelihood share one prediction per circuit.

Modules of other builders (brief, ops) are imported lazily inside the tools, so the registry, the MCP tool list and
the command line work without them; a tool whose module is missing returns an error result naming it.
"""
from __future__ import annotations

import copy
import difflib
import importlib
import json
import time
from dataclasses import dataclass, field
from pathlib import Path

from ..axispolicy import SCHEMA as AXIS_POLICY_SCHEMA
from ..compact import SCHEMA as COMPACT_SCHEMA
from ..labelpolicy import SCHEMA as LABEL_POLICY_SCHEMA
from ..portpolicy import SCHEMA as PORT_POLICY_SCHEMA
from ..labelpitch import MODES as LABEL_PITCH_MODES, SCHEMA as LABEL_PITCH_SCHEMA
from ..route import TREE_MODES, TREE_SCHEMA as ROUTE_TREE_SCHEMA
from ..railpolicy import SCHEMA as RAILS_SCHEMA
from ..pinplace import PIN_DEVICE_KEYS, PIN_KEYS, PIN_SCHEMA, SOFT_KEYS

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PRIOR = ROOT / "models" / "r7" / "layout_prior.pkl"
TEXT_CAP = 12000                     # characters of one tool result (MCP; virtuoso-bridge convention)
DRAW_TOOLS = ("draw_plan", "apply_ops", "edit_tcl")
ALWAYS_TOOLS = ("show", "status", "finalize")      # available when the call budget is spent
REL_OPS = ("left_of", "right_of", "above", "below", "same_row", "same_col")
# model-facing keys (draw_plan's schema) + the pinned-placement keys a plan read from a drawing carries
# (draft.plan_from_drawing(..., pin=True); pinplace.py). Pin keys are accepted by plan_problems and reach the engine
# through draw_plan {"from": "v<k>"}; the pin-only ones (pinplace.PIN_ONLY_KEYS) are not in the schema the model
# writes. axis / first (pinplace.SOFT_KEYS) are both: the soft placer honours them too (readability step s2), so they
# are model-facing and keep their pinned meaning; PLAN_KEYS lists each key once. label_policy (n2s.labelpolicy,
# readability step s3) is the engine's label policy after placement; port_policy (n2s.portpolicy, step s4) how
# port_side is honoured (tail cap, placement pull); compact (n2s.compact, steps s5 / s6) the compaction after routing;
# text_clear (n2s.realize, step s5) whether the routing grid reserves every text xschem draws; rails (n2s.railpolicy,
# step s7) the nets drawn as supply / ground rails besides those named as such; axis_policy (n2s.axispolicy, step s8)
# the axis and top net of the two-terminal parts axis / first do not name; route_tree (n2s.route, step s8) where
# each net's wire tree starts; label_pitch (n2s.labelpitch, review fix) whether a wider pitch keeps the plan's label
# nets as labels.
MODEL_PLAN_KEYS = ("relations", "rows", "cols", "blocks", "block_order", "label_nets", "wire_nets", "pairs", "orient",
                   "port_side", "islands") + SOFT_KEYS + ("axis_policy", "label_policy", "port_policy", "compact",
                                                          "text_clear", "rails", "route_tree", "label_pitch")
PLAN_KEYS = MODEL_PLAN_KEYS + tuple(k for k in PIN_KEYS if k not in MODEL_PLAN_KEYS)
PLAN_INLINE = 6000                   # characters of plan JSON shown inline (longer plans: a file + draw_plan "from")

EVIDENCE = ("Evidence: the picture shows what the saved file contains (rendered from that file); the checks are the "
            "name-bound comparison and the isomorphism of xschem's own netlist of that file against the input deck "
            "(save, reopen and netlist run twice; both passes must agree), and the drawing checker on the file read "
            "back. A picture is not a check: only the checks decide whether a version is deliverable.")


# ===================================================================================================== data classes
@dataclass
class Budget:
    max_actions: int = 6        # drawing actions: draw_plan / apply_ops / edit_tcl
    max_calls: int = 60         # tool calls of any kind

    @classmethod
    def open(cls) -> Budget:
        return cls(10 ** 6, 10 ** 6)

    def to_dict(self) -> dict:
        return {"max_actions": self.max_actions, "max_calls": self.max_calls}


@dataclass
class ToolOutput:
    text: str
    images: list = field(default_factory=list)       # PNG paths (the render of the saved file)
    version: int | None = None
    is_error: bool = False
    data: dict = field(default_factory=dict)


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict
    annotations: dict
    fn: object = None


class ModuleUnavailable(RuntimeError):
    pass


def _mod(name: str):
    """A studio module of another builder (brief, ops), imported at call time (sys.modules first, so tests can
    substitute a fake)."""
    try:
        return importlib.import_module(f"{__package__}.{name}")
    except ImportError as e:
        raise ModuleUnavailable(f"module n2s.studio.{name} is not available: {e}") from e


# ===================================================================================================== JSON schemas
def _obj(props: dict, required=()) -> dict:
    s = {"type": "object", "properties": props, "additionalProperties": False}
    if required:
        s["required"] = list(required)
    return s


MODEL_PLAN_SCHEMA = _obj({
    "relations": {"type": "array", "description": "[a, op, b] or [a, op, b, weight]; op: " + ", ".join(REL_OPS),
                  "items": {"type": "array", "minItems": 3, "maxItems": 4,
                            "items": {"type": ["string", "number"]}}},
    "rows": {"type": "object", "description": "soft row target per device", "additionalProperties": {"type": "integer"}},
    "cols": {"type": "object", "description": "soft column target per device",
             "additionalProperties": {"type": "integer"}},
    "blocks": {"type": "array", "items": _obj({"name": {"type": "string"},
                                               "devices": {"type": "array", "items": {"type": "string"}}},
                                              ("name", "devices"))},
    "block_order": {"type": "array", "description": "block names left to right", "items": {"type": "string"}},
    "label_nets": {"type": "array", "description": "nets drawn as name labels instead of one wire tree",
                   "items": {"type": "string"}},
    "wire_nets": {"type": "array", "description": "nets drawn as one wire tree (never labelled automatically)",
                  "items": {"type": "string"}},
    "pairs": {"type": "array", "description": "mirror pairs [[a, b]]: same row, one symmetry axis, opposite gate sides",
              "items": {"type": "array", "minItems": 2, "maxItems": 2, "items": {"type": "string"}}},
    "orient": {"type": "object", "description": "per device: gate side and vertical flip",
               "additionalProperties": _obj({"gate": {"type": "string", "enum": ["L", "R"]},
                                             "flip_v": {"type": "boolean"}})},
    "port_side": {"type": "object", "description": "per port net: the sheet edge of its pin",
                  "additionalProperties": {"type": "string", "enum": ["L", "R", "T", "B"]}},
    "islands": {"type": "boolean",
                "description": "true: the label nets (and automatic bridge labels on in/bias/clk nets) cut the circuit "
                               "into islands placed side by side; false: one placement of every device (label nets "
                               "are still drawn as labels). Default: false when the plan has rows or cols, else true"},
    **{k: PIN_SCHEMA[k] for k in SOFT_KEYS},           # axis, first: one definition (n2s.pinplace.PIN_SCHEMA)
    "axis_policy": AXIS_POLICY_SCHEMA,                  # one definition (n2s.axispolicy.SCHEMA)
    "label_policy": LABEL_POLICY_SCHEMA,                # one definition (n2s.labelpolicy.SCHEMA)
    "port_policy": PORT_POLICY_SCHEMA,                  # one definition (n2s.portpolicy.SCHEMA)
    "compact": COMPACT_SCHEMA,                          # one definition (n2s.compact.SCHEMA)
    "text_clear": {"type": "boolean",
                   "description": "true: wires keep off every text xschem draws (device names and values, marker and "
                                  "port names, port glyphs); false (default): the round-2 name boxes"},
    "rails": RAILS_SCHEMA,                              # one definition (n2s.railpolicy.SCHEMA)
    "route_tree": ROUTE_TREE_SCHEMA,                    # one definition (n2s.route.TREE_SCHEMA)
    "label_pitch": LABEL_PITCH_SCHEMA,                  # one definition (n2s.labelpitch.SCHEMA)
})
PLAN_SCHEMA = _obj({**MODEL_PLAN_SCHEMA["properties"], **PIN_SCHEMA})       # what plan_problems accepts
OP_ITEM = {"type": "object", "required": ["op"],
           "properties": {"op": {"type": "string"}, "reason": {"type": "string"}}}   # op arguments vary per op

_RO = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
_ADD = {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False}

# (name, description, schema, annotations); descriptions <= 900 characters (analog-canvas MCP ergonomics)
TOOL_DOCS = [
    ("brief",
     ("The netlist analysis, evidence-ordered: exact facts (ports with name class and topological direction, rails "
      "and rail-like nets, name pairs, cells and their instances, parameters, coupled windings of K cards), "
      "recognised structures with their evidence and confidence (differential pairs, mirrors, cascodes, tails, loads, "
      "bias branches, switches, transformers), how often designers drew such structures that way in official dev "
      "drawings (a statistic, not a fact of this circuit), the input and output nets, the main signal paths and "
      "feedback elements, and weak function hypotheses (only those right in most dev cases). No device list: devices "
      "and pins are in the netlist. Read it first. Evidence: analysis of the netlist, not of any drawing."),
     _obj({}), _RO),
    ("house_rules",
     ("The professional drawing conventions (function groups, orientation, mirror and differential structures, bias "
      "branches, signal and feedback paths, labels vs wires, ports, supplies, compactness, text clearance), each with "
      "its numeric target calibrated on official dev drawings."),
     _obj({}), _RO),
    ("propose",
     ("The learned prior's plan for this circuit (pairwise relations with confidences, orientation, label nets, port "
      "sides) with a short rationale per decision. Start from it (draw_plan with from \"proposal\") and edit what "
      "your understanding of the circuit says is wrong. A plan too long to show is written to a file named in the "
      "result. Evidence: a statistical default from official dev drawings, not a check."),
     _obj({}), _RO),
    ("exemplars",
     ("The k official dev drawings closest in topology, as compact slot grids (device -> row, column, orientation) "
      "with their label nets. Evidence: how designers drew similar circuits; device names differ."),
     _obj({"k": {"type": "integer", "minimum": 1, "maximum": 8},
           "min_sim": {"type": "number", "minimum": 0, "maximum": 1}}), _RO),
    ("draw_plan",
     ("Draw an engine plan as a new version: placed and routed by the engine; xschem saves, reopens and netlists "
      "it against the deck (twice). Returns checks, findings, picture. Give `plan` or "
      "`from`: \"proposal\" or \"v<k>\". Plan keys: relations [[a, op, b(, w)]], op "
      "left_of/right_of/above/below/same_row/same_col; rows/cols {dev: n}; blocks [{name, devices}]; "
      "block_order; label_nets; wire_nets; pairs [[a, b]] (mirrored); orient {dev: {gate: L|R, flip_v}}; "
      "port_side {net: L|R|T|B}; islands true|false; axis {dev: V|H}, "
      "first {dev: pin role or net on top/left} (two-terminals); axis_policy {min_devices, levels, bridge} | "
      "\"none\"; label_policy {rate, span} | \"none\"; port_policy {tail, pull, free} | \"none\"; "
      "compact \"full\" | \"lines\" | \"off\"; text_clear (wires avoid texts); rails {supply, ground} | "
      "\"auto\"; route_tree \"centroid\" | \"extreme\" | \"cheapest\"; label_pitch \"keep\" | \"first\". One action."),
     _obj({"plan": MODEL_PLAN_SCHEMA,
           "from": {"type": "string", "description": "\"proposal\" (the last propose result) or \"v<k>\" (the plan "
                                                     "of version k): draw that plan instead of typing it"},
           "tag": {"type": "string"}, "seed": {"type": "integer", "minimum": 0},
           "parent": {"type": "integer", "minimum": 0}}), _ADD),
    ("apply_ops",
     ("Apply operations to version `base` as one new version. Plan operations edit the base version's plan and "
      "redraw it; editor operations script xschem on the base version's saved file. The result goes through the same "
      "gate as every version; an edit that changes connectivity is caught and blamed (split/merged nets with their "
      "terminals). Operations that cannot be applied are reported, never dropped. Uses one drawing action."),
     _obj({"base": {"type": "integer", "minimum": 0}, "ops": {"type": "array", "minItems": 1, "items": OP_ITEM}},
          ("base", "ops")), _ADD),
    ("edit_tcl",
     ("Expert: an xschem Tcl script (the n2s_* editing procs and a restricted xschem command) run on a copy of "
      "version `base`'s saved file; the saved result is staged as a new version through the same gate (connectivity "
      "changes are caught and blamed). Prefer apply_ops. Uses one drawing action."),
     _obj({"base": {"type": "integer", "minimum": 0}, "script": {"type": "string", "minLength": 1}},
          ("base", "script")), _ADD),
    ("show",
     ("One version (default: the latest): the picture rendered from its saved file, the checks (name-bound, "
      "isomorphism, round-trip stability, deliverable), the drawing-checker findings with ids, objects and boxes, the "
      "compactness metrics and its plan."),
     _obj({"version": {"type": "integer", "minimum": 0}}), _RO),
    ("status",
     ("Every version so far (tag, parent, deliverable, findings, selection score), the version that would be "
      "delivered now, and the budget used."),
     _obj({}), _RO),
    ("finalize",
     ("Deliver a version: `version`, or the best deliverable version by the reference-free selection score. Only "
      "deliverable versions (name-bound exact, isomorphic, stable, no gate error) can be delivered; the saved file is "
      "copied to final/ with its sha checked. Ends the session."),
     _obj({"version": {"type": "integer", "minimum": 0}}),
     {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False}),
]
TOOL_NAMES = tuple(sorted(n for n, *_ in TOOL_DOCS))


def tool_defs(ops_help: str | None = None) -> list[dict]:
    """The constant tool list (sorted by name) as MCP tool definitions. `ops_help` (the operation catalogue of
    n2s.studio.ops) is appended to apply_ops' description when given."""
    out = []
    for name, desc, schema, ann in sorted(TOOL_DOCS, key=lambda t: t[0]):
        if name == "apply_ops" and ops_help:
            desc = desc + "\n" + ops_help
        out.append({"name": name, "title": name.replace("_", " "), "description": desc,
                    "inputSchema": copy.deepcopy(schema), "annotations": dict(ann)})
    return out


def ops_help_text() -> str:
    """The operation catalogue from n2s.studio.ops (OPS registry), or '' when that module is not available."""
    try:
        O = _mod("ops")
        specs = getattr(O, "OPS", {}) or {}
        if callable(getattr(O, "ops_help", None)):
            return "Operations ({\"op\": name, ...named arguments, \"reason\": why}):\n" + str(O.ops_help())
    except Exception:  # noqa: BLE001 - the catalogue is optional text
        return ""
    lines = ["Operations ({op: name, ...arguments}; optional reason):"]
    for kind in ("plan", "edit"):
        names = [n for n, s in specs.items() if _spec_get(s, "kind") == kind]
        if names:
            lines.append(f"{kind} operations:")
            for n in sorted(names):
                lines.append(f"  {n}: {_spec_get(specs[n], 'help') or ''}".rstrip())
    return "\n".join(lines) if len(lines) > 1 else ""


def _spec_get(spec, key):
    return spec.get(key) if isinstance(spec, dict) else getattr(spec, key, None)


# ===================================================================================================== validation
_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool}


def _is_type(v, t: str) -> bool:
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    if t == "null":
        return v is None
    return isinstance(v, _TYPES.get(t, object))


def validate(value, schema: dict, path: str = "$") -> list[str]:
    """The problems of `value` under a JSON schema (the subset the studio uses: type, properties, required,
    additionalProperties, items, minItems/maxItems, enum, minimum/maximum, exclusiveMinimum, minLength). [] = valid."""
    errs: list[str] = []
    t = schema.get("type")
    if t is not None:
        ts = t if isinstance(t, list) else [t]
        if not any(_is_type(value, x) for x in ts):
            return [f"{path}: expected {'/'.join(ts)}, got {type(value).__name__}"]
    if "enum" in schema and value not in schema["enum"]:
        errs.append(f"{path}: {value!r} is not one of {schema['enum']}")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        for k in schema.get("required", []):
            if k not in value:
                errs.append(f"{path}: missing required '{k}'")
        extra = schema.get("additionalProperties", True)
        for k, v in value.items():
            if k in props:
                errs += validate(v, props[k], f"{path}.{k}")
            elif extra is False:
                close = difflib.get_close_matches(k, list(props), n=1)
                errs.append(f"{path}: unknown key '{k}'" + (f" (did you mean '{close[0]}'?)" if close else "")
                            + (f"; allowed: {sorted(props)}" if not close else ""))
            elif isinstance(extra, dict):
                errs += validate(v, extra, f"{path}.{k}")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            errs.append(f"{path}: at least {schema['minItems']} items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errs.append(f"{path}: at most {schema['maxItems']} items")
        if isinstance(schema.get("items"), dict):
            for i, v in enumerate(value):
                errs += validate(v, schema["items"], f"{path}[{i}]")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errs.append(f"{path}: must be >= {schema['minimum']}")
        if "exclusiveMinimum" in schema and value <= schema["exclusiveMinimum"]:
            errs.append(f"{path}: must be > {schema['exclusiveMinimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errs.append(f"{path}: must be <= {schema['maximum']}")
    if isinstance(value, str) and "minLength" in schema and len(value) < schema["minLength"]:
        errs.append(f"{path}: must not be empty")
    return errs


def _suggest(name: str, pool) -> str:
    pool = list(pool)
    low = {str(p).lower(): p for p in pool}
    if str(name).lower() in low:
        return f" (did you mean '{low[str(name).lower()]}'? names are case-sensitive)"
    close = difflib.get_close_matches(str(name), [str(p) for p in pool], n=2)
    return f" (did you mean {' or '.join(repr(c) for c in close)}?)" if close else ""


def plan_problems(session, plan) -> list[str]:
    """Every problem of an engine plan for this circuit: schema, unknown devices / nets (with suggestions),
    relation ops. All problems are listed, never just the first."""
    errs = validate(plan, PLAN_SCHEMA, "plan")
    if errs:
        return errs
    devs = {d.name for d in session.circuit.devices}
    nets = set(session.circuit.nets())

    def dev(n, where):
        if n not in devs:
            errs.append(f"{where}: unknown device '{n}'{_suggest(n, devs)}")

    def net(n, where):
        if n not in nets:
            errs.append(f"{where}: unknown net '{n}'{_suggest(n, nets)}")
    for i, r in enumerate(plan.get("relations") or []):
        if not isinstance(r[0], str) or not isinstance(r[1], str) or not isinstance(r[2], str):
            errs.append(f"plan.relations[{i}]: [a, op, b] must be names")
            continue
        dev(r[0], f"plan.relations[{i}]")
        dev(r[2], f"plan.relations[{i}]")
        if r[1] not in REL_OPS:
            errs.append(f"plan.relations[{i}]: op '{r[1]}' is not one of {list(REL_OPS)}")
        if r[0] == r[2]:
            errs.append(f"plan.relations[{i}]: a device cannot relate to itself")
        if len(r) == 4 and not isinstance(r[3], (int, float)):
            errs.append(f"plan.relations[{i}]: the weight must be a number")
    for key in ("rows", "cols", "orient") + PIN_DEVICE_KEYS:
        for d in plan.get(key) or {}:
            dev(d, f"plan.{key}")
    blocks = set()
    for i, b in enumerate(plan.get("blocks") or []):
        blocks.add(b["name"])
        for d in b["devices"]:
            dev(d, f"plan.blocks[{i}]")
    for b in plan.get("block_order") or []:
        if blocks and b not in blocks:
            errs.append(f"plan.block_order: unknown block '{b}'{_suggest(b, blocks)}")
    for n in plan.get("label_nets") or []:
        net(n, "plan.label_nets")
    for n in plan.get("wire_nets") or []:
        net(n, "plan.wire_nets")
    both = sorted(set(plan.get("label_nets") or []) & set(plan.get("wire_nets") or []))
    if both:
        errs.append(f"plan: net(s) {both} are in both label_nets and wire_nets; choose one")
    kinds = {d.name: d.kind for d in session.circuit.devices}
    paired: dict = {}
    for i, pr in enumerate(plan.get("pairs") or []):
        a, b = pr
        dev(a, f"plan.pairs[{i}]")
        dev(b, f"plan.pairs[{i}]")
        if a == b:
            errs.append(f"plan.pairs[{i}]: a mirror pair needs two different devices")
        elif a in kinds and b in kinds and kinds[a] != kinds[b]:
            errs.append(f"plan.pairs[{i}]: a mirror pair needs two devices of one kind ({a}: {kinds[a]}, "
                        f"{b}: {kinds[b]})")
        for d in (a, b):
            if d in paired and paired[d] != i:
                errs.append(f"plan.pairs[{i}]: {d} is already in pairs[{paired[d]}] (one pair per device)")
            paired.setdefault(d, i)
    for n in plan.get("port_side") or {}:
        net(n, "plan.port_side")
    rt = plan.get("route_tree")
    if rt is not None and rt not in TREE_MODES:
        errs.append(f"plan.route_tree: {rt!r} is not one of {', '.join(TREE_MODES)}")
    lpi = plan.get("label_pitch")
    if lpi is not None and lpi not in LABEL_PITCH_MODES:
        errs.append(f"plan.label_pitch: {lpi!r} is not one of {', '.join(LABEL_PITCH_MODES)}")
    ap = plan.get("axis_policy")
    if isinstance(ap, str) and ap != "none":
        errs.append(f"plan.axis_policy: {ap!r} is not \"none\" (or give {{min_devices, levels, bridge}})")
    lp = plan.get("label_policy")
    if isinstance(lp, str) and lp != "none":
        errs.append(f"plan.label_policy: {lp!r} is not \"none\" (or give {{rate, span}})")
    pp = plan.get("port_policy")
    if isinstance(pp, str) and pp != "none":
        errs.append(f"plan.port_policy: {pp!r} is not \"none\" (or give {{tail, pull, free}})")
    rl = plan.get("rails")
    if isinstance(rl, str) and rl != "auto":
        errs.append(f"plan.rails: {rl!r} is not \"auto\" (or give {{supply, ground}})")
    errs += _rails_problems(rl, net, plan)
    errs += _pose_problems(session.circuit, plan)
    return errs


def _rails_problems(rails, net, plan=None) -> list[str]:
    """plan.rails (n2s.railpolicy): unknown nets, a net in both roles or listed twice, a net named as a rail of the
    other role (a ground by its name cannot be a supply), a rail that the plan also lists in wire_nets, label_nets or
    port_side (the engine draws it as a rail and drops the other decision silently; draft.sanitize_plan drops that
    entry and the `rail` op removes it). A net already a rail of the same role by its name is accepted (no change;
    draft.sanitize_plan drops it)."""
    from ..netlist import is_ground_by_name, is_supply_by_name
    if not isinstance(rails, dict):
        return []
    plan = plan or {}
    errs, seen = [], {}
    for role in ("supply", "ground"):
        for n in rails.get(role) or []:
            net(n, f"plan.rails.{role}")
            other = is_ground_by_name(n) if role == "supply" else is_supply_by_name(n)
            if other:
                errs.append(f"plan.rails.{role}: '{n}' is a {'ground' if role == 'supply' else 'supply'} rail by "
                            f"its name")
            if n in seen:
                errs.append(f"plan.rails.{role}: '{n}' is " + ("listed twice" if seen[n] == role else
                                                                f"also in plan.rails.{seen[n]}"))
            seen.setdefault(n, role)
            for key in ("wire_nets", "label_nets", "port_side"):
                if isinstance(n, str) and n in (plan.get(key) or ()):
                    errs.append(f"plan.rails.{role}: '{n}' is also in plan.{key}; a rail is drawn with its markers "
                                f"(its port pin joined by name): choose one")
    return errs


def _pose_problems(c, plan) -> list[str]:
    """plan.axis / plan.first entries of known devices that no placer can honour (n2s.pinplace.two_terminal_pose): a
    kind without the key, a horizontal axis for a kind without a horizontal symbol, a `first` that is neither a pin
    role of the part nor the net of one of its pins (draft.sanitize_plan drops the same entries)."""
    from ..pinplace import (
        FIRST_KINDS,
        HORIZONTAL_OK,
        TWO_TERMINAL,
        first_role,
        two_roles,
    )

    by = {d.name: d for d in c.devices}
    errs = []
    for d, v in (plan.get("axis") or {}).items():
        dev = by.get(d)
        if dev is None:
            continue
        if dev.kind not in TWO_TERMINAL:
            errs.append(f"plan.axis: {d} is a {dev.kind}, not a two-terminal part (R, C, L, diode, source)")
        elif v == "H" and dev.kind not in HORIZONTAL_OK:
            errs.append(f"plan.axis: {d} is a {dev.kind}; sources are drawn vertical (no horizontal symbol)")
    for d, v in (plan.get("first") or {}).items():
        dev = by.get(d)
        if dev is None:
            continue
        if dev.kind not in FIRST_KINDS:
            errs.append(f"plan.first: {d} is a {dev.kind}, not a two-terminal part or a switch")
        elif first_role(dev, v)[0] is None:
            errs.append(f"plan.first: {first_role(dev, v)[1]}; e.g. {d}: \"{two_roles(dev.kind)[0]}\"")
    return errs


def proposal_rationale(p, limit: int = 8000) -> str:
    """The proposal's rationale: its own listing ('text') when it has one, else its non-plan entries as JSON."""
    if not isinstance(p, dict):
        return ""
    if isinstance(p.get("text"), str) and p["text"].strip():
        t = p["text"]
    else:
        rest = {k: v for k, v in p.items() if k != "plan" and k not in PLAN_KEYS}
        t = json.dumps(rest, default=str) if rest else ""
    return t if len(t) <= limit else t[:limit] + " ...[truncated]"


def engine_plan(d) -> dict:
    """Only the engine-plan keys of a dict (e.g. n2s.studio.draft.plan_from_drawing adds 'source')."""
    return {k: copy.deepcopy(d[k]) for k in PLAN_KEYS if isinstance(d, dict) and k in d}


def proposal_plan(p) -> dict:
    """The engine plan inside a proposal (n2s.studio.brief.propose): its 'plan' entry, else its plan keys.
    Relations given as dicts ({a, op|rel, b, w|weight}) become lists."""
    if not isinstance(p, dict):
        return {}
    src = p["plan"] if isinstance(p.get("plan"), dict) else p
    plan = {k: copy.deepcopy(src[k]) for k in PLAN_KEYS if k in src}
    rels = []
    for r in plan.get("relations") or []:
        if isinstance(r, dict):
            w = r.get("w", r.get("weight"))
            rr = [r.get("a"), r.get("op") or r.get("rel"), r.get("b")]
            rels.append(rr + ([w] if isinstance(w, (int, float)) and not isinstance(w, bool) else []))
        else:
            rels.append(list(r)[:4])
    if "relations" in plan:
        plan["relations"] = rels
    return plan


# ===================================================================================================== jobs on disk
JOB_FILE = "studio.json"


def open_job(out, deck=None, name: str | None = None, render: bool = True, time_limit: float = 5.0):
    """The Session of a studio job directory: a new job from `deck` (a path), or the existing job in `out` re-opened
    from its own records (versions.jsonl, provenance.jsonl, final/record.json). Re-opening never re-runs anything:
    the versions and their saved files are what they were (no silent replay)."""
    from .session import Session, Version

    out = Path(out)
    job = out / JOB_FILE
    if job.exists():
        meta = json.loads(job.read_text(encoding="utf-8"))
        deck_text = (out / "input.sp").read_text(encoding="utf-8")
        if deck is not None and Path(deck).read_text(encoding="utf-8", errors="replace") != deck_text:
            raise ValueError(f"{out} holds a job for another deck ({meta.get('deck')}); use a new --out")
        s = Session(deck_text, out, meta.get("name") or name or "design", render=render, time_limit=time_limit)
        recs: dict[int, dict] = {}
        # the session's own log first; the workbench's provenance (written after a tool finished with the version,
        # e.g. after the ops module recorded its operations on it) completes it
        for fn in ("versions.jsonl", "provenance.jsonl"):
            p = out / fn
            if not p.exists():
                continue
            for line in p.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                r = json.loads(line)
                r = r.get("record", r) if fn == "provenance.jsonl" else r
                if isinstance(r, dict) and isinstance(r.get("idx"), int):
                    recs[r["idx"]] = r
        fields = set(Version.__dataclass_fields__)
        for k in range(len(recs)):
            if k not in recs:
                raise ValueError(f"{out}: version v{k} has no record; the job cannot be re-opened")
            s.versions.append(Version(**{f: v for f, v in recs[k].items() if f in fields}))
        rec = out / "final" / "record.json"
        if rec.exists():
            idx = json.loads(rec.read_text(encoding="utf-8")).get("version", {}).get("idx")
            if isinstance(idx, int) and idx < len(s.versions):
                s.final = s.versions[idx]
        return s
    if deck is None:
        raise ValueError(f"{out} is not a studio job and no deck was given")
    deck = Path(deck)
    text = deck.read_text(encoding="utf-8", errors="replace")
    s = Session(text, out, name or deck.parent.name if deck.name == "input.sp" else (name or deck.stem),
                render=render, time_limit=time_limit)
    job.write_text(json.dumps({"deck": str(deck.resolve()), "name": s.name, "created": time.time()}, indent=1),
                   encoding="utf-8")
    return s


# ===================================================================================================== prior
def circuit_key(c, st=None) -> str:
    """A content key of a circuit (device names, kinds, connections, models, parameters, ports)."""
    devs = [(d.name, d.kind, list((getattr(d, "pins", None) or {}).items()), getattr(d, "model", ""),
             sorted((getattr(d, "params", None) or {}).items())) for d in c.devices]
    return json.dumps([getattr(c, "name", ""), devs, list(getattr(c, "ports", None) or []), st is None], default=str)


class MemoPrior:
    """The layout prior with predict_pairs memoised per circuit content: the proposal (brief.propose) and the
    selection score's prior log-likelihood ask for the same prediction, and the arms of one deck share it. Every
    other attribute is the wrapped prior's own."""

    def __init__(self, prior):
        self.inner = prior
        self._memo: dict = {}

    def __getattr__(self, k):
        if k in ("inner", "_memo"):
            raise AttributeError(k)
        return getattr(self.inner, k)

    def predict_pairs(self, c, st=None):
        key = circuit_key(c, st)
        if key not in self._memo:
            self._memo[key] = self.inner.predict_pairs(c, st)
        return self._memo[key]


def memo_prior(prior):
    """`prior` wrapped in MemoPrior (unchanged when it is None, has no predict_pairs or is wrapped already)."""
    if prior is None or isinstance(prior, MemoPrior) or not callable(getattr(prior, "predict_pairs", None)):
        return prior
    return MemoPrior(prior)


_PRIOR_CACHE: dict = {}


def load_prior(path):
    """LayoutPrior.load(path) once per process and file version, memoised (MemoPrior)."""
    from ..prior import LayoutPrior

    p = Path(path)
    key = (str(p.resolve()), p.stat().st_mtime)
    if key not in _PRIOR_CACHE:
        _PRIOR_CACHE[key] = memo_prior(LayoutPrior.load(p))
    return _PRIOR_CACHE[key]


# ===================================================================================================== workbench
class Workbench:
    """The tools of one session. `actor` names who is calling (recorded with every new version for the ledger):
    'llm' (a model: agent, MCP, fixed-driver edits), 'prior', 'rules', 'random', 'cli', ..."""

    def __init__(self, session, budget: Budget | None = None, *, prior=None, prior_path=None, actor: str = "llm",
                 resume: bool = True):
        self.s = session
        self.budget = budget or Budget()
        self.actor = actor
        self._prior = memo_prior(prior)
        self.prior_path = Path(prior_path) if prior_path else DEFAULT_PRIOR
        self.prior_note = ""
        # LLM_SPEC R5: the analysis brief the brief tool gives: 2 = n2s.studio.brief2 (the default since R5),
        # 1 = n2s.studio.brief.brief (the draft arms' knob -briefv1)
        self.brief_version = 2
        self.proposal = None
        self.calls = 0
        self.actions = 0
        self.out = Path(session.out)
        # model-facing text: as is (an agent reads the pictures and plans by their absolute paths), or stable (the
        # fixed driver's prompts): paths relative to the job directory and no wall-clock figures (gen_time), so no
        # out-root, split or arm name reaches the model and identical requests of different arms or runs are
        # byte-identical and share the replay cache
        self.stable_text = False
        self.log_path = self.out / "tools.jsonl"
        self.finalized = session.final
        # a re-opened job (its versions restored by open_job) continues its counts; a new session starts at zero
        if resume and session.versions and self.log_path.exists():
            for line in self.log_path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    r = json.loads(line)
                    self.calls += 1
                    self.actions += 1 if r.get("action") else 0
        pp = self.out / "proposal.json"
        if pp.exists():
            try:
                self.proposal = json.loads(pp.read_text(encoding="utf-8"))
            except ValueError:
                self.proposal = None
        self.tools: dict[str, Tool] = {}
        for name, desc, schema, ann in TOOL_DOCS:
            self.tools[name] = Tool(name, desc, schema, ann, getattr(self, f"_t_{name}"))

    # ------------------------------------------------------------------------------------------ registry
    def specs(self, names=None):
        """The tools as n2s.model ToolSpecs (sorted; the same list the MCP server serves)."""
        from ..model.base import ToolSpec

        return [ToolSpec(d["name"], d["description"], d["inputSchema"]) for d in tool_defs(ops_help_text())
                if names is None or d["name"] in names]

    @property
    def prior(self):
        """The learned layout prior (loaded on first use; None when it cannot be loaded, with prior_note saying why)."""
        if self._prior is None and not self.prior_note:
            try:
                self._prior = load_prior(self.prior_path)
            except Exception as e:  # noqa: BLE001
                self.prior_note = f"prior not loaded ({type(e).__name__}: {str(e)[:160]})"
        return self._prior

    def loaded_prior(self):
        """The prior if it is already loaded (selection never forces a load)."""
        return self._prior

    def call(self, name: str, args: dict | None = None) -> ToolOutput:
        t0 = time.time()
        args = dict(args or {}) if isinstance(args, dict) or args is None else args
        action = False
        self.calls += 1
        if name not in self.tools:
            out = ToolOutput(f"unknown tool '{name}'{_suggest(name, self.tools)}; tools: {', '.join(TOOL_NAMES)}",
                             is_error=True)
        elif not isinstance(args, dict):
            out = ToolOutput(f"{name}: arguments must be a JSON object", is_error=True)
        elif self.calls > self.budget.max_calls and name not in ALWAYS_TOOLS:
            out = ToolOutput(f"tool-call budget spent ({self.budget.max_calls} calls); show, status and finalize "
                             "remain: finalize the best deliverable version", is_error=True)
        else:
            errs = validate(args, self.tools[name].input_schema, name)
            if errs:
                out = ToolOutput(f"{name}: invalid arguments, nothing was run:\n- " + "\n- ".join(errs),
                                 is_error=True)
            elif name in DRAW_TOOLS and self.finalized is not None:
                out = ToolOutput(f"the session is finalized (v{self.finalized.idx} delivered); no more drawing",
                                 is_error=True)
            elif name in DRAW_TOOLS and self.actions >= self.budget.max_actions:
                out = ToolOutput(f"drawing budget spent ({self.budget.max_actions} drawing actions); finalize the "
                                 "best deliverable version", is_error=True)
            else:
                try:
                    out = self.tools[name].fn(**args)
                    action = bool(out.data.pop("_action", False)) if isinstance(out.data, dict) else False
                except ModuleUnavailable as e:
                    out = ToolOutput(f"{name}: {e}", is_error=True)
                except Exception as e:  # noqa: BLE001 - reported to the caller, never a crashed session
                    out = ToolOutput(f"{name} failed: {type(e).__name__}: {str(e)[:600]}", is_error=True)
                    action = name in DRAW_TOOLS          # the engine or the editor ran: the attempt is spent
        if action:
            self.actions += 1
        self._log(name, args, out, action, time.time() - t0)
        return out

    def _log(self, name, args, out: ToolOutput, action: bool, dt: float):
        rec = {"n": self.calls, "time": round(time.time(), 3), "tool": name, "args": args, "actor": self.actor,
               "version": out.version, "is_error": out.is_error, "action": action,
               "result": out.text[:400], "images": [str(p) for p in out.images], "s": round(dt, 3),
               "budget": {"actions": self.actions, "calls": self.calls, **self.budget.to_dict()}}
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, default=str) + "\n")

    def _record(self, v, tool: str, base=None, ops=None, reasons=None, results=None, **extra):
        """Provenance of a new version (for the ledger and for re-opening the job): the tool, the actor, the base
        version (= the version's parent), the version's OWN operations (without reasons), their reasons and op
        results. The version's whole plan is also written to <out>/plans/v<k>.json (readable when the text that
        shows it is truncated)."""
        rec = {"version": v.idx, "tool": tool, "actor": self.actor, "base": base, "ops": ops or [],
               "reasons": reasons or [], "results": results or [], **extra,
               "record": {**v.summary(), "plan": v.plan, "ops": v.ops}}
        with (self.out / "provenance.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, default=str) + "\n")
        if v.plan is not None:
            try:
                (self.out / "plans").mkdir(exist_ok=True)
                self.plan_path(v.idx).write_text(json.dumps(v.plan, indent=1, default=str), encoding="utf-8")
            except OSError:
                pass

    def plan_path(self, idx: int) -> Path:
        return self.out / "plans" / f"v{idx}.json"

    def _version(self, idx):
        if not isinstance(idx, int) or not 0 <= idx < len(self.s.versions):
            raise ValueError(f"no version v{idx}; versions: v0..v{len(self.s.versions) - 1}" if self.s.versions
                             else "no version yet: draw a plan first (draw_plan)")
        return self.s.versions[idx]

    # ------------------------------------------------------------------------------------------ text of a version
    def findings(self, v) -> list[dict]:
        p = Path(v.dir) / "findings.json"
        if not p.exists():
            return []
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            return []

    def shown_path(self, path) -> str:
        """A path as the model sees it: absolute, or relative to the job directory when stable_text is set."""
        if not path or not self.stable_text:
            return str(path)
        import os

        p = Path(path)
        for a, b in ((p, self.out), (p.resolve(), self.out.resolve())):
            try:
                return str(a.relative_to(b))
            except ValueError:
                continue
        return os.path.relpath(p.resolve(), self.out.resolve())

    def version_text(self, v, header: str = "", plan: bool = True) -> str:
        c = v.checks or {}
        L = [header] if header else []
        L.append(f"v{v.idx} '{v.tag}' (from {'v' + str(v.parent) if v.parent is not None else 'scratch'}, "
                 f"{v.source}): {'DELIVERABLE' if v.deliverable else 'NOT deliverable'}")
        L.append(EVIDENCE)
        L.append(f"saved file: {self.shown_path(v.sch) if v.sch else '-'} (sha256 {v.sha[:16] or '-'})")
        if v.png:
            L.append(f"picture: {self.shown_path(v.png)} (rendered from that file)")
        else:
            L.append("picture: none" + (f" ({v.note.strip()})" if v.note else ""))
        if "error" in c:
            L.append(f"the gate could not run: {c['error']}")
        else:
            L.append(f"checks: name-bound {'exact' if c.get('named_ok') else 'FAIL'}; isomorphism "
                     f"{'exact' if c.get('iso') else 'FAIL'} ({c.get('iso_mode')}); round trip "
                     f"{'stable' if c.get('stable') else 'UNSTABLE'}; drawing-checker gate "
                     f"{'FAILED' if c.get('gate_failed') else 'passed'}")
            for d in c.get("diffs") or []:
                L.append(f"  diff: {d}")
        if not v.deliverable:
            why = [w for w, bad in (("name-bound", not c.get("named_ok")), ("isomorphism", not c.get("iso")),
                                    ("round trip", not c.get("stable")), ("checker gate", c.get("gate_failed")),
                                    ("gate error", "error" in c)) if bad]
            L.append("not deliverable because: " + (", ".join(why) or "unknown"))
        fs = self.findings(v)
        if fs:
            L.append(f"findings ({len(fs)}; ids f1..f{len(fs)}; boxes x0,y0,x1,y1 in drawing units, y down):")
            for k, f in enumerate(fs, 1):
                box = ",".join(f"{float(x):g}" for x in (f.get("box") or ()))
                L.append(f"  f{k} [{f.get('severity')}{' GATE' if f.get('gate') else ''}] {f.get('code')} "
                         f"objects={','.join(map(str, f.get('objects') or []))} box=({box}) {f.get('message', '')}")
        elif "error" not in c:
            L.append("findings: none")
        m = v.metrics or {}
        if m:
            keys = ("n", "util", "nn_med", "strip") + (() if self.stable_text else ("gen_time",))
            parts = [f"{k}={m[k]:.3g}" if isinstance(m.get(k), float) else f"{k}={m.get(k)}" for k in keys if k in m]
            L.append("metrics: " + ", ".join(parts) + (f"; engine rung {v.rung}" if v.rung is not None else "")
                     + (f"; unrouted {m['route_failed']}" if m.get("route_failed") else ""))
            pa = m.get("plan_adherence")
            if isinstance(pa, dict) and pa.get("decisions"):
                L.append(f"plan adherence (read back from the saved file): {pa.get('honoured')}/{pa['decisions']} "
                         "decisions honoured")
                for u in (m.get("plan_unhonoured") or [])[:20]:
                    L.append(f"  not honoured: {u.get('id')} ({u.get('detail')})")
        if plan and v.plan is not None:
            pj = json.dumps(v.plan, separators=(",", ":"))
            if len(pj) <= 3000:
                L.append("plan: " + pj)
            else:
                if not self.plan_path(v.idx).exists():       # a version made outside the workbench
                    try:
                        self.plan_path(v.idx).parent.mkdir(exist_ok=True)
                        self.plan_path(v.idx).write_text(json.dumps(v.plan, indent=1, default=str), encoding="utf-8")
                    except OSError:
                        pass
                L.append(f"plan ({len(pj)} characters; the whole plan is in {self.shown_path(self.plan_path(v.idx))}; "
                         "redraw it with "
                         f"draw_plan {{\"from\": \"v{v.idx}\"}} or edit it with apply_ops on base {v.idx}): "
                         + pj[:3000] + " ...[plan truncated]")
        if v.ops:
            L.append("ops: " + json.dumps(v.ops, separators=(",", ":"))[:1500])
        return "\n".join(L)

    def version_output(self, v, header: str = "", action: bool = False) -> ToolOutput:
        imgs = [v.png] if v.png and Path(v.png).exists() else []
        data = {"version": v.idx, "tag": v.tag, "parent": v.parent, "deliverable": v.deliverable, "sha": v.sha,
                "sch": v.sch, "png": v.png, "checks": {k: (v.checks or {}).get(k) for k in
                                                       ("named_ok", "iso", "stable", "gate_failed", "findings")},
                "findings": [{"id": f"f{k}", **f} for k, f in enumerate(self.findings(v), 1)],
                "metrics": v.metrics}
        if action:
            data["_action"] = True
        return ToolOutput(self.version_text(v, header), imgs, v.idx, False, data)

    # ------------------------------------------------------------------------------------------ analysis tools
    def _t_brief(self) -> ToolOutput:
        txt = (_mod("brief2") if self.brief_version == 2 else _mod("brief")).brief(self.s)
        return ToolOutput("Evidence: analysis of the netlist (facts first, then recognised structures with their "
                          "confidence, then hypotheses); not a check of any drawing.\n\n" + str(txt))

    def _t_house_rules(self) -> ToolOutput:
        return ToolOutput(str(_mod("brief").house_rules()))

    def _t_propose(self) -> ToolOutput:
        p = _mod("brief").propose(self.s, self.prior)
        self.proposal = p
        (self.out / "proposal.json").write_text(json.dumps(p, indent=1, default=str), encoding="utf-8")
        plan = proposal_plan(p)
        pp = self.out / "proposal_plan.json"
        pp.write_text(json.dumps(plan, indent=1, default=str), encoding="utf-8")
        pj = json.dumps(plan, indent=None)
        txt = ["Evidence: the learned prior's proposal - a statistical default from official dev drawings, not a "
               "check. Draw it as it is with draw_plan {\"from\": \"proposal\"} and edit it with apply_ops plan "
               "operations, or draw your own edited plan with draw_plan {\"plan\": ...}."
               + (f" ({self.prior_note})" if self.prior_note else "")]
        if len(pj) <= PLAN_INLINE:
            txt += ["plan:", "```json", pj, "```"]
        else:
            counts = ", ".join(f"{k} {len(v)}" for k, v in plan.items() if isinstance(v, (list, dict)))
            txt += [(f"plan: {len(pj)} characters ({counts}), too long to show here; the whole plan is in "
                     f"{self.shown_path(pp)} (read it there). Draw it with draw_plan {{\"from\": \"proposal\"}}; "
                     "change single decisions with apply_ops.")]
        why = proposal_rationale(p, limit=10 ** 9)
        if why:
            room = TEXT_CAP - 300 - sum(len(x) + 1 for x in txt)
            if len(why) > room:
                why = why[:max(0, room)] + (f" ...[truncated; the whole proposal is in "
                                            f"{self.shown_path(self.out / 'proposal.json')}]")
            txt += ["rationale and confidences:", why]
        return ToolOutput("\n".join(txt), data={"plan": plan, "proposal": p, "plan_path": str(pp)})

    def _t_exemplars(self, k: int = 3, min_sim: float | None = None) -> ToolOutput:
        # LLM_SPEC R5 (b): min_sim leaves out exemplars below that topology similarity (the draft arms pass 0.6)
        ex = _mod("brief").exemplars(self.s, k) if min_sim is None else \
            _mod("brief").exemplars(self.s, k, min_sim=float(min_sim))
        if min_sim is not None and isinstance(ex, list) and not ex:
            return ToolOutput(f"No close exemplar: no official dev drawing has a topology similarity of "
                              f"{float(min_sim):.2f} or more to this circuit.", data={"exemplars": []})
        if isinstance(ex, str):
            txt = ex
        elif isinstance(ex, list) and ex and all(isinstance(e, dict) and isinstance(e.get("text"), str) for e in ex):
            txt = "\n\n".join(e["text"] for e in ex)          # each exemplar's own compact listing
        else:
            txt = json.dumps(ex, indent=None, default=str)
        return ToolOutput("Evidence: official dev drawings of the closest topologies (device names differ from "
                          "this circuit); how designers drew similar circuits, not a rule.\n\n" + txt,
                          data={"exemplars": ex if not isinstance(ex, str) else None})

    # ------------------------------------------------------------------------------------------ drawing tools
    def draw_plan(self, plan: dict, tag: str | None = None, seed: int = 0, parent: int | None = None,
                  src: str | None = None):
        """Draw a plan as a new version (the step every driver uses for a whole plan); raises ValueError with every
        problem of an invalid plan. Does not touch the budget (call() does). `src` records where the plan came from
        (draw_plan's `from`)."""
        errs = plan_problems(self.s, plan)
        if errs:
            raise ValueError("the plan is invalid, nothing was drawn:\n- " + "\n- ".join(errs))
        if parent is not None:
            self._version(parent)
        n = len(self.s.versions)
        v = self.s.from_plan(copy.deepcopy(plan), tag or f"plan{n}", parent=parent, seed=seed)
        self._record(v, "draw_plan", base=parent, **({"from": src} if src else {}))
        return v

    def plan_from(self, src: str):
        """(plan, default parent) of draw_plan's `from`: "proposal" (the last proposal) or "v<k>" (version k's
        plan). Raises ValueError when there is no such plan."""
        src = str(src).strip()
        if src == "proposal":
            if self.proposal is None:
                raise ValueError("no proposal yet: call propose first")
            return proposal_plan(self.proposal), None
        if src[:1] in ("v", "V") and src[1:].isdigit():
            v = self._version(int(src[1:]))
            if v.plan is None:
                raise ValueError(f"v{v.idx} has no plan (it was not drawn by the engine)")
            return engine_plan(v.plan), v.idx
        raise ValueError(f"from must be \"proposal\" or \"v<k>\" (e.g. \"v0\"), got {src!r}")

    def _t_draw_plan(self, plan: dict | None = None, tag: str | None = None, seed: int = 0, parent: int | None = None,
                     **kw):
        src = kw.pop("from", None)
        if (plan is None) == (src is None):
            return ToolOutput("draw_plan: give exactly one of `plan` (a whole plan) and `from` (\"proposal\" or "
                              "\"v<k>\"); nothing was drawn", is_error=True)
        if src is not None:
            try:
                plan, p0 = self.plan_from(src)
            except ValueError as e:
                return ToolOutput(f"draw_plan: {e}; nothing was drawn", is_error=True)
            parent = p0 if parent is None else parent
        errs = plan_problems(self.s, plan)
        if errs:
            return ToolOutput("draw_plan: the plan is invalid, nothing was drawn:\n- " + "\n- ".join(errs),
                              is_error=True)
        v = self.draw_plan(plan, tag, seed, parent, src=src)
        return self.version_output(v, action=True)

    def import_sch(self, path, tag: str, parent: int | None = None, source: str = "llm", note: str = ""):
        """Stage an externally written .sch (e.g. a model's direct draft) as a version through the same gate, with
        provenance (tool 'import_sch', the current actor). A driver-level step, not a tool: the tool list stays
        constant. Does not touch the budget."""
        if parent is not None:
            self._version(parent)
        v = self.s.from_sch(path, tag, parent=parent, ops=[], source=source)
        if note:
            v.note += note
        self._record(v, "import_sch", base=parent)
        return v

    def op_problems(self, ops: list, kinds=("plan", "edit")) -> list[str]:
        """Unknown operations and invalid arguments (against n2s.studio.ops.OPS schemas, which describe the
        arguments without the 'op' key), all listed. Positional arguments ({"op", "args": [...]}) are read in the
        operation's parameter order."""
        specs = getattr(_mod("ops"), "OPS", {}) or {}
        errs = []
        for i, o in enumerate(ops):
            if not isinstance(o, dict) or not isinstance(o.get("op"), str):
                errs.append(f"ops[{i}]: an operation is an object with 'op'")
                continue
            sp = specs.get(o["op"])
            if sp is None:
                errs.append(f"ops[{i}]: unknown operation '{o['op']}'{_suggest(o['op'], specs)}; "
                            f"operations: {', '.join(sorted(specs))}")
                continue
            if _spec_get(sp, "kind") not in kinds:
                errs.append(f"ops[{i}]: '{o['op']}' is a {_spec_get(sp, 'kind')} operation; allowed here: "
                            f"{', '.join(kinds)}")
            try:
                o2 = named_op(o, sp)
            except ValueError as e:
                errs.append(f"ops[{i}]: {e}")
                continue
            if "reason" in o2 and not isinstance(o2["reason"], str):
                errs.append(f"ops[{i}].reason must be a string")
            schema = _spec_get(sp, "schema")
            if isinstance(schema, dict) and schema:
                props = schema.get("properties") or {}
                args = {k: v for k, v in o2.items()
                        if (k != "op" or "op" in props) and (k != "reason" or "reason" in props)}
                errs += validate(args, schema, f"ops[{i}]")
        return errs

    def normalize_ops(self, ops: list) -> list[dict]:
        """The operations with named arguments (positional 'args' resolved); call after op_problems() is empty."""
        specs = getattr(_mod("ops"), "OPS", {}) or {}
        return [named_op(o, specs[o["op"]]) if o.get("op") in specs else dict(o) for o in ops]

    def apply_ops(self, base: int, ops: list, reasons=None, tool: str = "apply_ops"):
        """Apply operations through n2s.studio.ops.apply_ops -> (the newest new Version, or None when no new
        version was made; op results as dicts). The ops (with their reasons) go to the ops module as given.

        Provenance, per new version: only the operations that version carries (its own applied ops, v.ops; plan ops
        on the plan version, editor ops on the edit version of a mixed call), without reasons, plus their reasons
        and results; base = the version's parent (the intermediate plan version for the edit version of a mixed
        call); the call's base and every op result of the call are kept as call_base / call_results."""
        self._version(base)
        reasons = reasons if reasons is not None else [o.get("reason", "") for o in ops]
        given = [dict(o) for o in ops]
        n0 = len(self.s.versions)
        v, results = _mod("ops").apply_ops(self.s, base, given)
        res = [_result_dict(r) for r in (results or [])]
        new = self.s.versions[n0:]
        for x in new:
            own = [o for o in (x.ops or []) if isinstance(o, dict)]
            if not own:                           # an ops module that does not set v.ops: the applied ops
                own = [r["op"] for r in res if r.get("status") == "applied" and isinstance(r.get("op"), dict)]
            own_res = [r for r in res if r.get("op") in own]
            why = []
            for o in own:
                k = next((i for i, g in enumerate(given) if g == o), None)
                why.append(o.get("reason") or (reasons[k] if k is not None and k < len(reasons) else "") or "")
            self._record(x, tool, base=x.parent, ops=[{k: val for k, val in o.items() if k != "reason"} for o in own],
                         reasons=why, results=own_res, call_base=base, call_results=res)
        if not new:
            return None, res                      # the ops module returns the base version when nothing was made
        return (v if v is not None and v.idx >= n0 else new[-1]), res

    def _t_apply_ops(self, base: int, ops: list):
        self._version(base)
        errs = self.op_problems(ops)
        if errs:
            return ToolOutput("apply_ops: nothing was run:\n- " + "\n- ".join(errs), is_error=True)
        ops = self.normalize_ops(ops)
        try:
            v, res = self.apply_ops(base, ops)
        except ModuleUnavailable:
            raise
        except Exception as e:  # noqa: BLE001
            return ToolOutput(f"apply_ops failed: {type(e).__name__}: {str(e)[:600]}", is_error=True,
                              data={"_action": True})
        lines = ["operation results:"] + [f"  {_result_line(r)}" for r in res]
        if v is None:
            return ToolOutput("\n".join(lines + ["no operation could be applied; no new version"]), is_error=True,
                              data={"results": res, "_action": True})
        out = self.version_output(v, "\n".join(lines), action=True)
        out.data["results"] = res
        return out

    def _t_edit_tcl(self, base: int, script: str):
        """The ops module's `tcl` operation (it runs the script in its restricted interpreter on a copy of the saved
        file). There is deliberately no fallback that runs a raw script unrestricted."""
        self._version(base)
        specs = getattr(_mod("ops"), "OPS", {}) or {}
        if "tcl" not in specs:
            return ToolOutput("edit_tcl: the editor operations module offers no 'tcl' operation", is_error=True)
        sch = _spec_get(specs["tcl"], "schema") or {}
        req = [p for p in (sch.get("required") or []) if p != "op"] if isinstance(sch, dict) else []
        arg = req[0] if len(req) == 1 else "script"
        v, res = self.apply_ops(base, [{"op": "tcl", arg: script}], reasons=[""], tool="edit_tcl")
        if v is None:
            return ToolOutput("edit_tcl: the script could not be applied:\n" +
                              "\n".join(_result_line(r) for r in res), is_error=True, data={"_action": True})
        out = self.version_output(v, "operation results:\n" + "\n".join(f"  {_result_line(r)}" for r in res),
                                  action=True)
        out.data["results"] = res
        return out

    # ------------------------------------------------------------------------------------------ looking and delivery
    def _t_show(self, version: int | None = None):
        if not self.s.versions:
            return ToolOutput("no version yet: draw a plan first (draw_plan)", is_error=True)
        v = self._version(len(self.s.versions) - 1 if version is None else version)
        return self.version_output(v)

    def scores(self) -> list[dict]:
        from .drivers import score_versions

        return score_versions(self.s, prior=self.loaded_prior())

    def select(self, record: bool = True):
        """The version the reference-free selection score picks among the deliverable ones (None if none)."""
        from .drivers import select_version

        return select_version(self.s, prior=self.loaded_prior(), record=record)

    def _t_status(self):
        L = [f"job {self.s.name}: {len(self.s.versions)} versions"]
        sc = {r["version"]: r for r in self.scores()} if self.s.versions else {}
        for v in self.s.versions:
            f = (v.checks or {}).get("findings") or {}
            r = sc.get(v.idx, {})
            L.append(f"  v{v.idx} '{v.tag}' from {'v' + str(v.parent) if v.parent is not None else '-'} "
                     f"({v.source}): {'deliverable' if v.deliverable else 'NOT deliverable'}; findings "
                     f"{f.get('errors', '?')}E/{f.get('warnings', '?')}W; sha {v.sha[:12] or '-'}; score "
                     f"{r.get('score') if r.get('score') is not None else '-'}")
        if self.finalized is not None:
            L.append(f"delivered: v{self.finalized.idx}")
        else:
            sel = self.select(record=False) if self.s.versions else None
            L.append(f"would be delivered now: v{sel.idx}" if sel is not None else "nothing deliverable yet")
        L.append(f"budget: {self.actions}/{self.budget.max_actions} drawing actions, "
                 f"{self.calls}/{self.budget.max_calls} tool calls")
        return ToolOutput("\n".join(L), data={"versions": [v.summary() for v in self.s.versions],
                                              "scores": list(sc.values()), "actions": self.actions,
                                              "calls": self.calls, "budget": self.budget.to_dict()})

    def finalize(self, version: int | None = None, by: str | None = None):
        """Deliver `version` (or the selected one). Raises ValueError when it is not deliverable."""
        if self.finalized is not None:
            raise ValueError(f"already finalized: v{self.finalized.idx} was delivered")
        named = version is not None
        if version is None:
            v = self.select(record=False)
            if v is None:
                raise ValueError("nothing deliverable to finalize: every version fails a check (see status)")
            version = v.idx
        v = self._version(version)
        if not v.deliverable:
            c = v.checks or {}
            raise ValueError(f"v{version} is not deliverable (name-bound {c.get('named_ok')}, iso {c.get('iso')}, "
                             f"stable {c.get('stable')}, checker gate failed {c.get('gate_failed')}"
                             f"{', ' + c['error'] if c.get('error') else ''}); only deliverable versions count")
        fv = self.s.finalize(version)
        self.finalized = fv
        from .drivers import record_selection

        scores = self.scores()
        record_selection(self.s, scores, fv.idx, how="named" if named else "selection")
        rec_p = self.out / "final" / "record.json"
        if rec_p.exists():
            rec = json.loads(rec_p.read_text(encoding="utf-8"))
            rec.update({"finalized_by": by or self.actor, "scores": scores,
                        "budget_used": {"actions": self.actions, "calls": self.calls}})
            rec_p.write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
        return fv

    def _t_finalize(self, version: int | None = None):
        try:
            v = self.finalize(version)
        except ValueError as e:
            return ToolOutput(f"finalize refused: {e}", is_error=True)
        return ToolOutput(f"delivered v{v.idx} '{v.tag}': {self.out / 'final' / 'design.sch'} (sha256 {v.sha}); the "
                          "session is finalized", version=v.idx,
                          data={"version": v.idx, "sha": v.sha, "path": str(self.out / "final" / "design.sch")})


def named_op(o: dict, spec) -> dict:
    """An operation with its positional arguments ({"op": name, "args": [...]}) turned into named ones, in the
    operation's parameter order (OpSpec.params); other operations are returned as a copy."""
    if "args" not in o:
        return dict(o)
    params = tuple(_spec_get(spec, "params") or ())
    pos = o["args"]
    if not isinstance(pos, list) or len(pos) > len(params):
        raise ValueError(f"'args' must be a list of at most {len(params)} values {list(params)}")
    out = {k: v for k, v in o.items() if k != "args"}
    for k, v in zip(params, pos):
        out.setdefault(k, v)
    return out


def _result_dict(r) -> dict:
    if isinstance(r, dict):
        return dict(r)
    if hasattr(r, "__dataclass_fields__"):
        from dataclasses import asdict

        return asdict(r)
    return {k: getattr(r, k, None) for k in ("op", "status", "reason", "blame")}


def _result_line(r: dict) -> str:
    op = r.get("op")
    ops = json.dumps(op, separators=(",", ":"), default=str) if not isinstance(op, str) else op
    s = f"{r.get('status')}: {ops}"
    if r.get("reason"):
        s += f" - {r['reason']}"
    if r.get("blame"):
        s += f" [blame: {json.dumps(r['blame'], default=str)[:400]}]"
    return s


__all__ = [
    "EVIDENCE",
    "PLAN_INLINE",
    "PLAN_KEYS",
    "PLAN_SCHEMA",
    "MODEL_PLAN_SCHEMA",
    "MODEL_PLAN_KEYS",
    "TEXT_CAP",
    "TOOL_DOCS",
    "TOOL_NAMES",
    "Budget",
    "MemoPrior",
    "ModuleUnavailable",
    "Tool",
    "ToolOutput",
    "Workbench",
    "circuit_key",
    "engine_plan",
    "load_prior",
    "memo_prior",
    "open_job",
    "ops_help_text",
    "plan_problems",
    "proposal_plan",
    "proposal_rationale",
    "tool_defs",
    "validate",
]
