"""The workbench (round 6b): ONE set of tools over one drawing session, for every way of driving the framework.

Round 6 had one engine and one model layer but two control paths: the batch loop (n2s.engineer.loop: the framework
asks the model for a plan and for review actions) and an interactive Claude Code session that called the CLI
(SKILL.md) - with different prompts, different feedback, a different selection default and no accounting. Here every
step is a tool of the workbench, and every driver uses the same tools, the same feedback text
(n2s.engineer.feedback) and the same delivery rule:

    fixed driver      n2s.engineer.loop.run            the framework calls the model; arms and budgets fixed
    agent drivers     n2s.engineer.agent.run_agent     an API model calls the tools (native tool calling)
                      n2s.engineer.mcp_server          Claude Code calls the tools over MCP (headless or interactive)
    command line      python -m n2s.engineer ...       a person or a Claude Code session calls them as commands

    wb = Workbench(session, budget=Budget(max_actions=4))
    wb.call("draw_plan", {"plan": {...}})      -> ToolOutput(text, images, version, is_error)
    wb.call("apply_ops", {"ops": [...]})
    wb.call("show"); wb.call("status"); wb.call("finalize", {"policy": "structure"})
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_POLICY = "structure"     # the delivery rule of every driver (Session.select)


@dataclass
class Budget:
    max_actions: int = 4             # drawing actions (draw_plan / apply_ops / edit_tcl): first plan + 3 rounds of
    #                                  changes, as the batch loop (an ops action may record two versions: redraw + edit)
    max_calls: int = 60              # tool calls (agent drivers)

    @classmethod
    def open(cls) -> "Budget":
        return cls(10 ** 6, 10 ** 6)


@dataclass
class ToolOutput:
    text: str
    images: list = field(default_factory=list)
    version: int | None = None
    is_error: bool = False
    data: dict = field(default_factory=dict)


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict
    fn: object


class BudgetExceeded(RuntimeError):
    pass


class Workbench:
    def __init__(self, session, budget: Budget | None = None, rules: bool = True, image: bool = True,
                 tcl: bool = False, marks: bool = True):
        self.s = session
        self.budget = budget or Budget()
        self.rules, self.image, self.tcl = rules, image, tcl
        self.marks = marks                         # round 6b: findings marked on the picture (tiles.marked_svg)
        self.calls = 0
        # drawing actions already taken (a session re-opened by the command line continues its count)
        import re as _re
        self.actions = sum(1 for v in session.versions
                           if _re.fullmatch(r"(plan|rev\d+|ops\d+|fix\d+|edit\d*)", v.tag or ""))
        self.finalized = None
        self.log_path = Path(session.out) / "tools.jsonl"
        self.tools = {}
        self._register()

    # ------------------------------------------------------------------------------------------ registry
    def _register(self):
        from .ops import ops_help
        from .prompts import PLAN_SCHEMA
        T = self._tool
        T("brief", "The analysis brief of the circuit: devices, nets, ports, rails, recognised structures (pairs, "
          "mirrors, cascodes, current branches), the drive graph. Read it before planning.", {}, self._brief)
        T("rules", "The house rules (drawing conventions with ids R1-R8, lessons L1-L5), the floor-plan format and "
          "the edit operations.", {}, self._rules)
        T("draw_plan", "Draw a complete floor plan as a new version: the engine places every device in its slot, "
          "routes, the xschem editor builds and saves the drawing, the saved file is re-opened, re-netlisted and "
          "checked against the netlist and the house rules. Returns the checks and the picture.\n" + PLAN_SCHEMA,
          {"type": "object", "properties": {"plan": {"type": "object"}, "tag": {"type": "string"}},
           "required": ["plan"]}, self._draw_plan)
        T("apply_ops", "Apply edit operations to a version (default: the latest drawn one) and record the result as "
          "a new version.\n" + ops_help(),
          {"type": "object", "properties": {"ops": {"type": "array", "items": {"type": "object"}},
                                            "base": {"type": "integer"}, "tag": {"type": "string"}},
           "required": ["ops"]}, self._apply_ops)
        T("show", "The checks, the plan and the picture of one version (default: the latest).",
          {"type": "object", "properties": {"version": {"type": "integer"}}}, self._show)
        T("status", "All versions so far with their house score and electrical verdict, and which one would be "
          "delivered now.", {}, self._status)
        T("finalize", "Deliver: the version chosen by the delivery rule (default: the best-scored electrically exact "
          "version that keeps the first plan's structure), or the given version if it is electrically exact. Ends "
          "the session.", {"type": "object", "properties": {"policy": {"type": "string"},
                                                             "version": {"type": "integer"}}}, self._finalize)
        T("get_drawing", "Script finishing: one version's drawing (default: the one the delivery rule picks) in the "
          "editor drawing format - every symbol with its position and mirroring, every wire, label, port and "
          "junction - to edit directly and submit with set_drawing. The format and the circuit's symbol library are "
          "part of the answer.", {"type": "object", "properties": {"version": {"type": "integer"}}},
          self._get_drawing)
        T("set_drawing", "Script finishing: submit a complete drawing in the editor drawing format (get_drawing) as a "
          "new version: xschem builds exactly this drawing and saves it, the saved file is re-opened, re-netlisted "
          "and checked against the netlist and the house rules. A finished version is delivered only by naming it "
          "(finalize with version).", {"type": "object", "properties": {"drawing": {"type": "object"},
                                                                       "base": {"type": "integer"},
                                                                       "tag": {"type": "string"}},
                                        "required": ["drawing"]}, self._set_drawing)
        T("compact", "Close the empty bands of a version's drawing (default: the one the delivery rule picks): every band "
          "that only perpendicular wires cross is shrunk, everything beyond it moves rigidly, so connectivity is "
          "unchanged; the result is built, re-opened, re-netlisted and checked as a new version (delivered by name).",
          {"type": "object", "properties": {"version": {"type": "integer"}, "gap": {"type": "integer"}}},
          self._compact)
        if self.tcl:
            from .prompts import TCL_HELP
            T("edit_tcl", "Expert: run a raw xschem editor script on a version's saved drawing (" + TCL_HELP + ")",
              {"type": "object", "properties": {"tcl": {"type": "string"}, "base": {"type": "integer"}},
               "required": ["tcl"]}, self._edit_tcl)

    def _tool(self, name, desc, schema, fn):
        self.tools[name] = Tool(name, desc, schema or {"type": "object", "properties": {}}, fn)

    def specs(self, names=None):
        """Tool descriptions for a model (n2s.model ToolSpec) - the same for the MCP server and the API drivers."""
        from ..model.base import ToolSpec
        return [ToolSpec(t.name, t.description, t.input_schema) for n, t in self.tools.items()
                if names is None or n in names]

    def call(self, name: str, args: dict | None = None) -> ToolOutput:
        args = dict(args or {})
        t0 = time.perf_counter()
        self.calls += 1
        if name not in self.tools:
            out = ToolOutput(f"unknown tool {name!r}; tools: {', '.join(self.tools)}", is_error=True)
        elif self.calls > self.budget.max_calls and name not in ("finalize", "show", "status"):
            out = ToolOutput(f"tool-call budget exhausted ({self.budget.max_calls}); call finalize", is_error=True)
        else:
            try:
                out = self.tools[name].fn(**args)
            except BudgetExceeded as e:
                out = ToolOutput(str(e), is_error=True)
            except TypeError as e:
                out = ToolOutput(f"bad arguments for {name}: {e}", is_error=True)
        with open(self.log_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"t": round(time.perf_counter() - self.s.t0, 2), "tool": name,
                                 "args": {k: (v if k != "plan" else "<plan>") for k, v in args.items()},
                                 "version": out.version, "error": out.is_error,
                                 "s": round(time.perf_counter() - t0, 2)}, default=str) + "\n")
        return out

    # ------------------------------------------------------------------------------------------ helpers
    def _drawn(self):
        return len([v for v in self.s.versions if v.origin in ("engine", "tcl", "ops")])

    def _check_budget(self):
        if self.finalized is not None:
            raise BudgetExceeded("the session is finalized")
        if self.actions >= self.budget.max_actions:
            raise BudgetExceeded(f"drawing budget exhausted ({self.budget.max_actions} drawing actions); call finalize")
        self.actions += 1

    def version_output(self, v, header: str = "") -> ToolOutput:
        from .feedback import version_text
        from ..xs.tiles import picture_set
        marks = None
        if self.marks and self.rules and getattr(v, "review", None):
            from .checks import ordered_findings
            marks = ordered_findings(v.review)
        pics = picture_set(v.png, findings=marks) if self.image and v.png.exists() else {"images": [], "text": ""}
        txt = (header + "\n\n" if header else "") + version_text(self.s, v, rules=self.rules)
        if pics["text"]:
            txt += "\n\n" + pics["text"]
        imgs = pics["images"]
        return ToolOutput(txt, imgs, v.idx, is_error=not v.png.exists(),
                          data={"electrical_ok": v.electrical_ok, "score": v.score})

    def _base(self, base):
        vs = {v.idx: v for v in self.s.versions}
        if base is not None:
            if base not in vs:
                raise ValueError(f"no version {base}")
            return vs[base]
        good = [v for v in self.s.versions if v.png.exists()]
        if not good:
            raise ValueError("no drawn version yet: draw a plan first")
        return good[-1]

    # ------------------------------------------------------------------------------------------ tools
    def _brief(self):
        return ToolOutput(self.s.brief_text)

    def _rules(self):
        from .ops import ops_help
        from .prompts import PLAN_SCHEMA, house_rules
        return ToolOutput("\n\n".join([house_rules() if self.rules else "", PLAN_SCHEMA, ops_help()]).strip())

    def draw_plan(self, plan, tag: str = "plan", parent=None, source: str = "model"):
        """Validate + draw + record a plan (dict or Plan). The step every driver uses for a whole plan."""
        from .plan import Plan, validate
        self._check_budget()
        rails = self.s.facts.get("supply", []) + self.s.facts.get("ground", [])
        p = plan if isinstance(plan, Plan) else validate(plan, self.s.eng.c, rails=rails, source=source)
        d = self.s.draw_plan(p)
        return self.s.from_draft(d, tag, plan=p, parent=parent)

    def apply_ops(self, ops, base=None, tag: str = "ops"):
        """Plan operations -> one redraw of the patched plan; drawing operations -> an editor script on the result
        (or on the base drawing when there are no plan operations). Returns the new version."""
        from .ops import apply_plan_ops, compile_drawing_ops, split_ops
        from .plan import validate
        self._check_budget()
        b = self._base(base)
        pops, dops, unknown = split_ops(ops)
        rejected = [(o, "unknown operation") for o in unknown]
        cur = b
        if pops:
            if b.plan is None:
                rejected += [(o, "this version has no plan (draw a plan first)") for o in pops]
            else:
                newd, ok, rj = apply_plan_ops(b.plan.to_dict(), pops, self.s.eng.c)
                rejected += rj
                if ok:
                    rails = self.s.facts.get("supply", []) + self.s.facts.get("ground", [])
                    p = validate(newd, self.s.eng.c, rails=rails, source="ops")
                    d = self.s.draw_plan(p)
                    cur = self.s.from_draft(d, tag, plan=p, parent=b.idx)
        if dops and cur is not b:
            # label instance names are renumbered by the redraw: only net names can address labels here
            keep = []
            for o in dops:
                if str(o.get("label", "")).startswith("n2s_"):
                    rejected.append((o, "label instance names change when the same action redraws the plan; "
                                        "address the label by its net name, or send the drawing operation alone"))
                else:
                    keep.append(o)
            dops = keep
        if dops:
            if not cur.sch.exists():
                rejected += [(o, "the drawing to edit was not built") for o in dops]
            else:
                tcl, ok, rj = compile_drawing_ops(cur.sch, dops, self.s.ed.dir)
                rejected += rj
                if ok and tcl:
                    redraw = cur if cur is not b else None
                    cur = self.s.from_tcl(tcl, tag if cur is b else f"{tag}_edit", base=cur)
                    cur.origin = "ops"
                    if redraw is not None and cur.electrical_ok:      # the redraw is an intermediate step
                        redraw.engine_info = {**(redraw.engine_info or {}), "intermediate": True}
                        self.s._save_version_json(redraw)
        if cur is b:
            raise ValueError("no operation could be applied: " + "; ".join(f"{o}: {w}" for o, w in rejected[:8]))
        cur.engine_info = {**(cur.engine_info or {}), "ops_rejected": [(json.dumps(o), w) for o, w in rejected]}
        self.s._save_version_json(cur)
        return cur

    def _auto_tag(self, kind: str) -> str:
        """Version tags of every driver: the first drawing action 'plan', then '<kind><n>' for the n-th change - the
        fixed loop's round-n tags (rev<n>, ops<n>)."""
        return "plan" if self.actions == 0 and kind == "rev" else f"{kind}{self.actions}"

    def _draw_plan(self, plan, tag: str | None = None):
        try:
            v = self.draw_plan(plan, tag=tag or self._auto_tag("rev"))
        except BudgetExceeded:
            raise
        except Exception as e:  # noqa: BLE001 - a bad plan is reported to the caller, never a crashed session
            return ToolOutput(f"the plan could not be drawn: {type(e).__name__}: {e}", is_error=True)
        return self.version_output(v)

    def _apply_ops(self, ops, base=None, tag: str | None = None):
        try:
            v = self.apply_ops(ops, base=base, tag=tag or self._auto_tag("ops"))
        except BudgetExceeded:
            raise
        except Exception as e:  # noqa: BLE001
            return ToolOutput(f"the operations could not be applied: {type(e).__name__}: {e}", is_error=True)
        return self.version_output(v)

    # ------------------------------------------------------------------ round 6b v4: script finishing (one format)
    def _direct_ctx(self):
        from .loop import baseline_cfg
        return baseline_cfg(self.s.eng)

    def drawing_json(self, v) -> tuple:
        """(drawing JSON, library text, generated text) of an engine-drawn or finished version: from the drawing in
        memory (llm_direct.from_schematic) or the version's drawing.json (a later process); raises ValueError when
        neither exists (e.g. a raw-Tcl edit) or the drawing holds something the format cannot express."""
        from ..baselines.llm_direct import direct_library, from_schematic, generated_text
        bcfg = self._direct_ctx()
        with self.s.eng.ctx.rails_ctx():
            lib = direct_library(self.s.eng.c, cfg=bcfg)
            if getattr(v, "ir", None) is not None:
                return from_schematic(v.ir, self.s.eng.c, cfg=bcfg, lib=lib), lib.doc(), generated_text(v.ir)
        f = v.dir / "drawing.json"
        if not f.exists():
            raise ValueError(f"v{v.idx} has no drawing in the editor format (only versions drawn by the engine or "
                             "submitted with set_drawing have one)")
        d = json.loads(f.read_text(encoding="utf-8"))
        return d["drawing"], lib.doc(), d.get("generated_text") or {}

    def set_drawing(self, drawing: dict, base=None, tag: str = "fin"):
        """A complete drawing in the direct format -> a new version (origin 'finish'), built and verified; the base
        version's generated text cells (legend, bulk-default declaration) are re-added below it."""
        from ..baselines.llm_direct import finish_annotate, restore_text
        from .loop import _direct_draft
        self._check_budget()
        b = self._base(base) if base is not None else None
        bcfg = self._direct_ctx()
        try:
            gen = self.drawing_json(b)[2] if b is not None else {}
        except ValueError:
            gen = {}
        try:
            with self.s.eng.ctx.rails_ctx():
                dr = _direct_draft(drawing, self.s.eng.c, bcfg)
            restore_text(dr.sch, gen, self.s.eng.c, bcfg)
            finish_annotate(dr.sch, self.s.eng.c)
            v = self.s.from_draft(dr, tag, plan=getattr(b, "plan", None), present=False,
                                  parent=b.idx if b is not None else None, origin="finish")
        except Exception as e:  # noqa: BLE001 - a malformed drawing is a failed version, not a crashed session
            v = self.s._record(tag, "finish", build={"ok": False, "error": f"malformed drawing: "
                                                                         f"{type(e).__name__}: {str(e)[:800]}"})
        return v

    def compact(self, base, gap: int = 20, tag: str = "compact"):
        """Round 6c: band compaction (n2s.compact) of a version's drawing as a new version (origin 'finish'), built and
        verified; None when the version's drawing is not available in the editor format."""
        from ..baselines.llm_direct import finish_annotate, restore_text
        from ..compact import compact
        from .engine import Draft
        from .loop import _direct_draft
        self._check_budget()
        sch = getattr(base, "ir", None)
        if sch is None:
            try:
                obj, _doc, gen = self.drawing_json(base)
            except ValueError:
                return None
            bcfg = self._direct_ctx()
            with self.s.eng.ctx.rails_ctx():
                sch = _direct_draft(obj, self.s.eng.c, bcfg).sch
            restore_text(sch, gen, self.s.eng.c, bcfg)
            finish_annotate(sch, self.s.eng.c)
        sch2, info = compact(sch, gap=gap)
        if not (info.get("removed_x") or info.get("removed_y")):
            return None
        d = Draft(sch=sch2, pl=None, labels=frozenset(), port_sides={}, verified=True, rung=0, source="compact")
        v = self.s.from_draft(d, tag, plan=getattr(base, "plan", None), present=False, parent=base.idx, origin="finish")
        self.s.events.append({"compact": {"base": base.idx, "version": v.idx, **info}})
        return v

    def _compact(self, version=None, gap: int = 20):
        try:
            b = self._base(version) if version is not None else self.s.select(DEFAULT_POLICY)
            if b is None:
                return ToolOutput("nothing deliverable yet: draw a plan first", is_error=True)
            v = self.compact(b, gap=gap, tag=self._auto_tag("compact"))
        except BudgetExceeded:
            raise
        if v is None:
            return ToolOutput("nothing to compact: no empty band, or the drawing is not in the editor format")
        return self.version_output(v)

    def _get_drawing(self, version=None):
        try:
            v = self._base(version) if version is not None else self.s.select(DEFAULT_POLICY)
            if v is None:
                return ToolOutput("nothing deliverable yet: draw a plan first", is_error=True)
            obj, lib_doc, _gen = self.drawing_json(v)
        except Exception as e:  # noqa: BLE001
            return ToolOutput(f"the drawing cannot be given in the editor format: {type(e).__name__}: {e}",
                              is_error=True)
        from .loop import DIRECT_HELP, FINISH_FORMAT
        return ToolOutput(f"Drawing of v{v.idx} ({v.tag}).\n\n{DIRECT_HELP.format(lib=lib_doc)}\n{FINISH_FORMAT}\n\n"
                          f"```json\n{json.dumps(obj)}\n```", version=v.idx)

    def _set_drawing(self, drawing, base=None, tag: str | None = None):
        try:
            v = self.set_drawing(drawing, base=base, tag=tag or self._auto_tag("fin"))
        except BudgetExceeded:
            raise
        return self.version_output(v)

    def _edit_tcl(self, tcl, base=None):
        self._check_budget()
        v = self.s.from_tcl(tcl, "edit", base=self._base(base))
        return self.version_output(v)

    def _show(self, version=None):
        try:
            v = self._base(version)
        except ValueError as e:
            return ToolOutput(str(e), is_error=True)
        return self.version_output(v)

    def _status(self):
        L = [f"v{v.idx} {v.tag} (from v{v.parent}): score {v.score}, electrical "
             f"{'exact' if v.electrical_ok else 'FAIL'}" for v in self.s.versions] or ["no versions yet"]
        try:
            sel = self.s.select(DEFAULT_POLICY)
            L.append(f"delivered now ({DEFAULT_POLICY}): v{sel.idx}" if sel else "nothing deliverable yet")
        except Exception:  # noqa: BLE001
            pass
        L.append(f"budget: {self.actions}/{self.budget.max_actions} drawing actions, {self.calls}/{self.budget.max_calls}"
                 " tool calls")
        return ToolOutput("\n".join(L))

    def finalize(self, policy: str | None = None, version: int | None = None, extra: dict | None = None) -> dict:
        if version is not None:
            rec = self.s.deliver(int(version), extra=extra)
        else:
            rec = self.s.finalize(policy or DEFAULT_POLICY, extra=extra)
        self.finalized = rec
        return rec

    def _finalize(self, policy=None, version=None):
        try:
            rec = self.finalize(policy, version)
        except ValueError as e:
            return ToolOutput(str(e), is_error=True)
        return ToolOutput(f"delivered v{rec.get('selected')} (electrical {'exact' if rec.get('electrical_ok') else 'FAIL'}"
                          f", score {rec.get('score')})", data=rec)


class Job:
    """A drawing job on disk, shared by the command line and the MCP server (round 6b): a flat deck is one session in
    the job directory; a hierarchical deck is drawn cell by cell, children first, every cell its own session under
    cells/<cell>, all cells sharing one xschem directory (as n2s.engineer.design.run_design). Delivering a cell
    registers its symbol for its parents and moves on to the next cell; delivering the top cell writes the design.

        job = Job.create(deck, out)  /  Job(out)
        wb = job.workbench()             the current cell's workbench (loads or creates its session)
        job.finalize(wb, policy=None, version=None)
    """

    def __init__(self, out):
        self.out = Path(out)
        self.state = json.loads((self.out / "job.json").read_text(encoding="utf-8"))

    @classmethod
    def create(cls, deck, out, cid: str | None = None, arm: str = "interactive", seed: int = 0) -> "Job":
        from .design import cells_of
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
        deck = Path(deck).resolve()
        D, order, _ = cells_of(deck.read_text(encoding="utf-8", errors="replace"), deck.stem)
        st = {"deck": str(deck), "cid": cid, "arm": arm, "seed": seed, "cells": order if D is not None else None,
              "done": []}
        (out / "job.json").write_text(json.dumps(st, indent=1), encoding="utf-8")
        return cls(out)

    def _save(self):
        (self.out / "job.json").write_text(json.dumps(self.state, indent=1), encoding="utf-8")

    @property
    def hierarchical(self) -> bool:
        return bool(self.state.get("cells"))

    def current_cell(self):
        if not self.hierarchical:
            return None
        rest = [c for c in self.state["cells"] if c not in self.state["done"]]
        return rest[0] if rest else None

    def cells_text(self) -> str:
        if not self.hierarchical:
            return "flat deck: one cell"
        cur = self.current_cell()
        return "cells (children first): " + ", ".join(
            f"{c}{' [delivered]' if c in self.state['done'] else ' [current]' if c == cur else ''}"
            for c in self.state["cells"])

    def workbench(self, cell: str | None = None, budget: Budget | None = None, **kw) -> Workbench:
        budget = budget or Budget.open()                 # the command line is not budgeted (a person decides)
        from .session import Session
        deck = Path(self.state["deck"])
        if not self.hierarchical:
            meta = self.out / "session_meta.json"
            s = Session.load(self.out) if meta.exists() and (self.out / "steps").exists() and \
                any((self.out / "steps").iterdir()) else Session(deck, self.out, self.state.get("cid"),
                                                                 self.state.get("arm", ""), seed=self.state["seed"])
            return Workbench(s, budget, **kw)
        from .design import cells_of, prepare_cell, register_cell
        text = deck.read_text(encoding="utf-8", errors="replace")
        D, order, first = cells_of(text, deck.stem)
        for c in self.state["done"]:                     # delivered children: their symbols for the parents
            register_cell(c, prepare_cell(D, first, text, deck, self.out, c, c == order[-1],
                                          cid=self.state.get("cid"), seed=self.state["seed"])["view"])
        cell = cell or self.current_cell()
        if cell is None:
            raise ValueError("every cell of the design is delivered")
        cd = prepare_cell(D, first, text, deck, self.out, cell, cell == order[-1], cid=self.state.get("cid"),
                          seed=self.state["seed"])
        kws = {"engine": cd["engine"], "workdir": cd["workdir"], "c_ref": cd["flat"], "cell": cell}
        if (cd["dir"] / "session_meta.json").exists() and (cd["dir"] / "steps").exists() and \
                any((cd["dir"] / "steps").iterdir()):
            s = Session.load(cd["dir"], **kws)
        else:
            s = Session(cd["deck"], cd["dir"], cd["cid"], self.state.get("arm", ""), seed=self.state["seed"], **kws)
        wb = Workbench(s, budget, **kw)
        wb.cell = cell
        return wb

    def finalize(self, wb: Workbench, policy: str | None = None, version: int | None = None,
                 extra: dict | None = None) -> dict:
        rec = wb.finalize(policy, version, extra=extra)
        wb.s.persist()
        if not self.hierarchical:
            return rec
        cell = getattr(wb, "cell", None)
        if rec.get("selected") is None:                  # nothing deliverable: the cell stays current
            rec["note"] = "nothing electrically exact to deliver: the cell is not done"
            return rec
        if cell and cell not in self.state["done"]:
            self.state["done"].append(cell)
            self._save()
        if self.current_cell() is None:                  # the top cell is delivered: the design
            import shutil
            work = self.out / "work"
            fin = self.out / "final"
            if fin.exists():
                shutil.rmtree(fin)
            shutil.copytree(work, fin, ignore=shutil.ignore_patterns("runs", "lvs", "*.png", "*.svg"))
            recs = {}
            for c in self.state["cells"]:
                sj = self.out / "cells" / c / "session.json"
                recs[c] = json.loads(sj.read_text(encoding="utf-8")) if sj.exists() else {}
            top = recs.get(self.state["cells"][-1], {})
            drec = {"cid": self.state.get("cid") or Path(self.state["deck"]).stem, "arm": self.state.get("arm"),
                    "hierarchical": True, "cells": self.state["cells"], "top": self.state["cells"][-1],
                    "electrical_ok": all(r.get("electrical_ok") for r in recs.values()),
                    "lvs": top.get("lvs"), "selected": top.get("selected"),
                    "cell_records": {k: {x: v.get(x) for x in ("selected", "electrical_ok", "score", "lvs")}
                                     for k, v in recs.items()}}
            (self.out / "design.json").write_text(json.dumps(drec, indent=1, default=str), encoding="utf-8")
            rec = {**rec, "design": drec}
        return rec


__all__ = ["Workbench", "Budget", "ToolOutput", "Tool", "DEFAULT_POLICY", "BudgetExceeded", "Job"]
