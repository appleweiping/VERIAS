"""Command line of the engineering framework (round 6b): the workbench's tools as commands, for a person or a Claude
Code session operating the editor. The same tools, feedback text and delivery rule as the batch loop
(n2s.engineer.loop), the API agent (n2s.engineer.agent) and the MCP server (n2s.engineer.mcp_server).

  python -m n2s.engineer brief  DECK                          analysis brief (facts + recognizer hints)
  python -m n2s.engineer rules                                house rules + floor-plan format + edit operations
  python -m n2s.engineer start  DECK --out DIR [--cid ID] [--draft]   new job (hierarchical decks: cell by cell)
  python -m n2s.engineer cells  DIR                           cells of a hierarchical job and which one is current
  python -m n2s.engineer plan   DIR PLAN.json [--tag T]       draw a floor plan -> new version (built, saved, checked)
  python -m n2s.engineer ops    DIR OPS.json [--base N]       edit operations (plan + saved drawing) -> new version
  python -m n2s.engineer edit   DIR EDIT.tcl [--base N]       expert: raw xschem editor script -> new version
  python -m n2s.engineer show   DIR [N]                       checks, plan and picture path of a version
  python -m n2s.engineer status DIR                           all versions and the one that would be delivered
  python -m n2s.engineer finalize DIR [--policy P | --version N]   deliver (next cell of a hierarchical job)
  python -m n2s.engineer run    DECK --out DIR [--arm ARM] [--model PROFILE] [--driver fixed|agent]
  python -m n2s.engineer mcp    [DIR]                         serve the workbench tools over MCP (stdio)
  python -m n2s.engineer skill  [--write]                     the Claude Code skill text (generated from the prompts)
plan / ops / edit / show / status / finalize take --cell C to work on a cell other than the current one.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _out(o):
    print(o.text)
    for p in o.images:
        print(f"picture: {p}")
    if o.is_error:
        sys.exit(2)


def _load_json(path):
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return raw


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m n2s.engineer")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("brief"); a.add_argument("deck")
    sub.add_parser("rules")
    a = sub.add_parser("start"); a.add_argument("deck"); a.add_argument("--out", required=True)
    a.add_argument("--cid"); a.add_argument("--draft", action="store_true")
    a = sub.add_parser("cells"); a.add_argument("dir")
    for name in ("plan", "ops", "edit"):
        a = sub.add_parser(name); a.add_argument("dir"); a.add_argument("file")
        a.add_argument("--tag", default=None if name != "edit" else "edit")
        a.add_argument("--base", type=int); a.add_argument("--cell")
    a = sub.add_parser("show"); a.add_argument("dir"); a.add_argument("n", nargs="?", type=int); a.add_argument("--cell")
    # round 6b v4: script finishing (the workbench tools get_drawing / set_drawing)
    a = sub.add_parser("drawing"); a.add_argument("dir"); a.add_argument("n", nargs="?", type=int); a.add_argument("--cell")
    a = sub.add_parser("setdrawing"); a.add_argument("dir"); a.add_argument("file"); a.add_argument("--base", type=int)
    a.add_argument("--tag", default=None); a.add_argument("--cell")
    a = sub.add_parser("status"); a.add_argument("dir"); a.add_argument("--cell")
    a = sub.add_parser("finalize"); a.add_argument("dir"); a.add_argument("--policy"); a.add_argument("--version", type=int)
    a.add_argument("--cell")
    a = sub.add_parser("run"); a.add_argument("deck"); a.add_argument("--arm", default="plan_loop")
    a.add_argument("--out", required=True); a.add_argument("--model", default=None); a.add_argument("--cid")
    a.add_argument("--cache", default=None); a.add_argument("--ledger", default=None)
    a.add_argument("--driver", default="fixed", choices=("fixed", "agent"))
    a = sub.add_parser("mcp"); a.add_argument("dir", nargs="?")
    a = sub.add_parser("skill"); a.add_argument("--write", action="store_true")
    x = ap.parse_args(argv)

    if x.cmd == "brief":
        from .analysis import brief
        from .engine import Engine
        e = Engine(x.deck)
        print(brief(e, Path(x.deck).read_text(encoding="utf-8", errors="replace"))["text"])
        return
    if x.cmd == "rules":
        from .ops import ops_help
        from .prompts import PLAN_SCHEMA, house_rules
        print(house_rules() + "\n" + PLAN_SCHEMA + "\n\n" + ops_help())
        return
    if x.cmd == "skill":
        from .prompts import skill_text
        txt = skill_text()
        if x.write:
            p = Path(__file__).resolve().parents[3] / ".claude" / "skills" / "n2s-engineer" / "SKILL.md"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(txt, encoding="utf-8")
            print(f"written {p}")
        else:
            print(txt)
        return
    if x.cmd == "run":
        from ..model import get_client
        from .design import run_design
        from .loop import ARMS
        arm = ARMS[x.arm]
        client = None
        if x.driver == "agent" or arm.needs_model:
            client = get_client(x.model, cache_dir=x.cache, ledger=x.ledger or str(Path(x.out) / "ledger.jsonl"))
        runner = None
        if x.driver == "agent":
            from ..model.providers import ClaudeCodeClient
            inner = client
            while hasattr(inner, "inner"):                  # cache / ledger wrappers
                inner = inner.inner
            if isinstance(inner, ClaudeCodeClient):          # Claude Code drives the tools itself, over MCP
                from .agent import run_claude_code_job
                rec = run_claude_code_job(x.deck, x.out, inner, cid=x.cid)
                print(json.dumps({k: rec.get(k) for k in ("driver", "electrical_ok", "selected", "lvs", "cost_usd",
                                                          "wall_s", "undrawn")}, indent=1))
                return
            from .agent import cell_runner
            runner = cell_runner
        rec = run_design(x.deck, x.out, x.arm, client=client, cid=x.cid, cell_runner=runner)
        print(json.dumps({k: rec.get(k) for k in ("cid", "arm", "selected", "electrical_ok", "score", "lvs",
                                                  "model_cost_usd", "wall_s", "driver")}, indent=1))
        return
    if x.cmd == "mcp":
        from .mcp_server import serve
        serve(x.dir)
        return
    from .workbench import Job
    if x.cmd == "start":
        job = Job.create(x.deck, x.out, cid=x.cid)
        print(f"job {x.out}: {job.cells_text()}")
        wb = job.workbench()
        print(f"brief: {wb.s.out / 'brief.md'}")
        if x.draft:
            from .loop import _plan_of_draft
            d = wb.s.eng.rules_draft()
            v = wb.s.from_draft(d, "rules", plan=_plan_of_draft(d))      # ports 'auto', as the batch loop exports them
            _out(wb.version_output(v, "rule-engine draft (v0)"))
        wb.s.persist()
        wb.s.close()
        return
    job = Job(x.dir)
    if x.cmd == "cells":
        print(job.cells_text())
        return
    wb = job.workbench(getattr(x, "cell", None))
    try:
        if x.cmd == "plan":
            raw = _load_json(x.file)
            o = wb.call("draw_plan", {"plan": raw.get("plan", raw), "tag": x.tag})
        elif x.cmd == "ops":
            raw = _load_json(x.file)
            ops = raw.get("ops", raw) if isinstance(raw, dict) else raw
            o = wb.call("apply_ops", {"ops": ops, "base": x.base, "tag": x.tag})
        elif x.cmd == "edit":
            from .workbench import ToolOutput
            v = wb.s.from_tcl(Path(x.file).read_text(encoding="utf-8"), x.tag, base=wb._base(x.base))
            o = wb.version_output(v)
            if isinstance(o, ToolOutput) and not v.png.exists():
                o.is_error = True
        elif x.cmd == "show":
            o = wb.call("show", {"version": x.n})
        elif x.cmd == "drawing":
            o = wb.call("get_drawing", {"version": x.n})
        elif x.cmd == "setdrawing":
            raw = _load_json(x.file)
            o = wb.call("set_drawing", {"drawing": raw.get("drawing", raw), "base": x.base, "tag": x.tag})
        elif x.cmd == "status":
            o = wb.call("status")
        elif x.cmd == "finalize":
            try:
                rec = job.finalize(wb, x.policy, x.version)
            except ValueError as e:
                print(str(e))
                sys.exit(2)
            print(json.dumps({k: rec.get(k) for k in ("selected", "electrical_ok", "score", "lvs")}, indent=1))
            if job.hierarchical:
                print(job.cells_text())
            return
        _out(o)
    finally:
        wb.s.persist()
        wb.s.close()


if __name__ == "__main__":
    main(sys.argv[1:])
