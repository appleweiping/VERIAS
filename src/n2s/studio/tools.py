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
version (tool, actor, base, ops, reasons) and <out>/proposal.json the learned prior's last proposal.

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

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PRIOR = ROOT / "models" / "r7" / "layout_prior.pkl"
TEXT_CAP = 12000                     # characters of one tool result (MCP; virtuoso-bridge convention)
DRAW_TOOLS = ("draw_plan", "apply_ops", "edit_tcl")
ALWAYS_TOOLS = ("show", "status", "finalize")      # available when the call budget is spent
REL_OPS = ("left_of", "right_of", "above", "below", "same_row", "same_col")
PLAN_KEYS = ("relations", "rows", "cols", "blocks", "block_order", "label_nets", "orient", "port_side")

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


PLAN_SCHEMA = _obj({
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
    "orient": {"type": "object", "description": "per device: gate side and vertical flip",
               "additionalProperties": _obj({"gate": {"type": "string", "enum": ["L", "R"]},
                                             "flip_v": {"type": "boolean"}})},
    "port_side": {"type": "object", "description": "per port net: the sheet edge of its pin",
                  "additionalProperties": {"type": "string", "enum": ["L", "R", "T", "B"]}},
})
OP_ITEM = {"type": "object", "required": ["op"],
           "properties": {"op": {"type": "string"}, "reason": {"type": "string"}}}   # op arguments vary per op

_RO = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
_ADD = {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False}

# (name, description, schema, annotations); descriptions <= 900 characters (analog-canvas MCP ergonomics)
TOOL_DOCS = [
    ("brief",
     ("The netlist analysis, evidence-ordered: facts (ports, rails, devices, models, parameters, hierarchy), "
      "recognised structures with their evidence and confidence (differential pairs, mirrors, cascodes, tails, loads, "
      "bias branches, switches), the main signal path and feedback paths, and weak inferences as hypotheses. Read it "
      "first. Evidence: analysis of the netlist, not of any drawing."),
     _obj({}), _RO),
    ("house_rules",
     ("The professional drawing conventions (function groups, orientation, mirror and differential structures, bias "
      "branches, signal and feedback paths, labels vs wires, ports, supplies, compactness, text clearance), each with "
      "its numeric target calibrated on official dev drawings."),
     _obj({}), _RO),
    ("propose",
     ("The learned prior's plan for this circuit (pairwise relations with confidences, orientation, label nets, port "
      "sides) with a short rationale per decision. Start from it and edit what your understanding of the circuit says "
      "is wrong. Evidence: a statistical default from official dev drawings, not a check."),
     _obj({}), _RO),
    ("exemplars",
     ("The k official dev drawings closest in topology, as compact slot grids (device -> row, column, orientation) "
      "with their label nets. Evidence: how designers drew similar circuits; device names differ."),
     _obj({"k": {"type": "integer", "minimum": 1, "maximum": 8}}), _RO),
    ("draw_plan",
     ("Draw a complete engine plan as a new version: the engine places and routes it, xschem saves the drawing, the "
      "saved file is reopened, netlisted by xschem and compared with the input deck (twice), rendered and checked. "
      "Returns the checks, the findings and the picture. Plan keys: relations [[a, op, b(, w)]] with op "
      "left_of/right_of/above/below/same_row/same_col; rows/cols {dev: n}; blocks [{name, devices}]; block_order; "
      "label_nets; orient {dev: {gate: L|R, flip_v}}; port_side {net: L|R|T|B}. Uses one drawing action."),
     _obj({"plan": PLAN_SCHEMA, "tag": {"type": "string"}, "seed": {"type": "integer", "minimum": 0},
           "parent": {"type": "integer", "minimum": 0}}, ("plan",)), _ADD),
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
    additionalProperties, items, minItems/maxItems, enum, minimum/maximum, minLength). [] = valid."""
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
    for key in ("rows", "cols", "orient"):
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
    for n in plan.get("port_side") or {}:
        net(n, "plan.port_side")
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


# ===================================================================================================== workbench
class Workbench:
    """The tools of one session. `actor` names who is calling (recorded with every new version for the ledger):
    'llm' (a model: agent, MCP, fixed-driver edits), 'prior', 'rules', 'random', 'cli', ..."""

    def __init__(self, session, budget: Budget | None = None, *, prior=None, prior_path=None, actor: str = "llm",
                 resume: bool = True):
        self.s = session
        self.budget = budget or Budget()
        self.actor = actor
        self._prior = prior
        self.prior_path = Path(prior_path) if prior_path else DEFAULT_PRIOR
        self.prior_note = ""
        self.proposal = None
        self.calls = 0
        self.actions = 0
        self.out = Path(session.out)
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
                from ..prior import LayoutPrior

                self._prior = LayoutPrior.load(self.prior_path)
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

    def _record(self, v, tool: str, base=None, ops=None, reasons=None, results=None):
        """Provenance of a new version (for the ledger and for re-opening the job)."""
        rec = {"version": v.idx, "tool": tool, "actor": self.actor, "base": base, "ops": ops or [],
               "reasons": reasons or [], "results": results or [],
               "record": {**v.summary(), "plan": v.plan, "ops": v.ops}}
        with (self.out / "provenance.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, default=str) + "\n")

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

    def version_text(self, v, header: str = "", plan: bool = True) -> str:
        c = v.checks or {}
        L = [header] if header else []
        L.append(f"v{v.idx} '{v.tag}' (from {'v' + str(v.parent) if v.parent is not None else 'scratch'}, "
                 f"{v.source}): {'DELIVERABLE' if v.deliverable else 'NOT deliverable'}")
        L.append(EVIDENCE)
        L.append(f"saved file: {v.sch or '-'} (sha256 {v.sha[:16] or '-'})")
        if v.png:
            L.append(f"picture: {v.png} (rendered from that file)")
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
            parts = [f"{k}={m[k]:.3g}" if isinstance(m.get(k), float) else f"{k}={m.get(k)}"
                     for k in ("n", "util", "nn_med", "strip", "gen_time") if k in m]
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
            L.append("plan: " + (pj if len(pj) <= 3000 else pj[:3000] + " ...[plan truncated]"))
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
        txt = _mod("brief").brief(self.s)
        return ToolOutput("Evidence: analysis of the netlist (facts first, then recognised structures with their "
                          "confidence, then hypotheses); not a check of any drawing.\n\n" + str(txt))

    def _t_house_rules(self) -> ToolOutput:
        return ToolOutput(str(_mod("brief").house_rules()))

    def _t_propose(self) -> ToolOutput:
        p = _mod("brief").propose(self.s, self.prior)
        self.proposal = p
        (self.out / "proposal.json").write_text(json.dumps(p, indent=1, default=str), encoding="utf-8")
        plan = proposal_plan(p)
        txt = ["Evidence: the learned prior's proposal - a statistical default from official dev drawings, not a "
               "check. Draw it with draw_plan as it is or edited where your understanding of the circuit says it is "
               "wrong." + (f" ({self.prior_note})" if self.prior_note else ""),
               "plan:", "```json", json.dumps(plan, indent=None), "```"]
        why = proposal_rationale(p)
        if why:
            txt += ["rationale and confidences:", why]
        return ToolOutput("\n".join(txt), data={"plan": plan, "proposal": p})

    def _t_exemplars(self, k: int = 3) -> ToolOutput:
        ex = _mod("brief").exemplars(self.s, k)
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
    def draw_plan(self, plan: dict, tag: str | None = None, seed: int = 0, parent: int | None = None):
        """Draw a plan as a new version (the step every driver uses for a whole plan); raises ValueError with every
        problem of an invalid plan. Does not touch the budget (call() does)."""
        errs = plan_problems(self.s, plan)
        if errs:
            raise ValueError("the plan is invalid, nothing was drawn:\n- " + "\n- ".join(errs))
        if parent is not None:
            self._version(parent)
        n = len(self.s.versions)
        v = self.s.from_plan(copy.deepcopy(plan), tag or f"plan{n}", parent=parent, seed=seed)
        self._record(v, "draw_plan", base=parent)
        return v

    def _t_draw_plan(self, plan: dict, tag: str | None = None, seed: int = 0, parent: int | None = None):
        errs = plan_problems(self.s, plan)
        if errs:
            return ToolOutput("draw_plan: the plan is invalid, nothing was drawn:\n- " + "\n- ".join(errs),
                              is_error=True)
        v = self.draw_plan(plan, tag, seed, parent)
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

    def apply_ops(self, base: int, ops: list, reasons=None):
        """Apply operations through n2s.studio.ops.apply_ops -> (the newest new Version, or None when no new
        version was made; op results as dicts). The ops (with their reasons) go to the ops module as given; the
        provenance keeps them without reasons plus the reasons separately."""
        self._version(base)
        clean = [{k: v for k, v in o.items() if k != "reason"} for o in ops]
        reasons = reasons if reasons is not None else [o.get("reason", "") for o in ops]
        n0 = len(self.s.versions)
        v, results = _mod("ops").apply_ops(self.s, base, [dict(o) for o in ops])
        res = [_result_dict(r) for r in (results or [])]
        new = self.s.versions[n0:]
        for x in new:
            self._record(x, "apply_ops", base=base, ops=clean, reasons=reasons, results=res)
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
        v, res = self.apply_ops(base, [{"op": "tcl", arg: script}], reasons=[""])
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
    "PLAN_SCHEMA",
    "TEXT_CAP",
    "TOOL_DOCS",
    "TOOL_NAMES",
    "Budget",
    "ModuleUnavailable",
    "Tool",
    "ToolOutput",
    "Workbench",
    "engine_plan",
    "open_job",
    "ops_help_text",
    "plan_problems",
    "proposal_plan",
    "proposal_rationale",
    "tool_defs",
    "validate",
]
