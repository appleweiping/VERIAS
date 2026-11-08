"""Agent drivers (round 6b): the MODEL drives the workbench's tools - the same tools, feedback, budget and delivery
rule as the fixed loop (n2s.engineer.loop), which is the driver of record for the experiments (equal budgets, replay).

    run_api_agent(wb, client, ...)       any model with native tool calling (n2s.model: Anthropic, OpenAI-compatible,
                                         scripted): tool calls are executed by the workbench, results go back as
                                         tool results with the picture of the saved drawing
    cell_runner(cd, arm, client, log)    n2s.engineer.design.run_design(cell_runner=...) - one cell, API agent
    run_claude_code_job(deck, out, cc)   Claude Code (subscription) headless: `claude -p` with the n2s MCP server
                                         (n2s.engineer.mcp_server) over a job; it draws every cell of the design
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path


def run_api_agent(wb, client, system: str, task: str, max_turns: int = 24, log=print) -> dict:
    """Tool-calling loop. Only the LATEST picture is sent (older tool results keep their text with the picture path),
    so the context does not grow by one image per version."""
    from ..model.base import Message, ModelRequest, ToolResult
    from .loop import _call
    s = wb.s
    msgs = [Message("user", task)]
    tools = wb.specs([n for n in ("brief", "rules", "draw_plan", "apply_ops", "show", "status", "finalize")
                      if n in wb.tools])
    from dataclasses import replace

    def view(ms):
        """The conversation as sent: a snapshot, every picture but the latest tool result's replaced by its path
        (which is in the result text)."""
        last = max((i for i, m in enumerate(ms) if m.tool_results), default=-1)
        return [m if i == last or not m.tool_results else
                replace(m, tool_results=[replace(tr, images=[]) for tr in m.tool_results]) for i, m in enumerate(ms)]
    for turn in range(max_turns):
        req = ModelRequest(system=system, messages=view(msgs), tools=tools, json_output=False,
                           tag=f"agent{turn}:{s.cid}:{s.arm}")
        r = _call(s, client, req, f"agent{turn}")
        if not r.ok:
            log(f"[{s.cid}/agent] model call failed: {r.error}")
            break
        msgs.append(Message("assistant", r.text or "", tool_calls=list(r.tool_calls)))
        if not r.tool_calls:
            break
        results, done = [], False
        for tc in r.tool_calls:
            o = wb.call(tc.name, tc.input or {})
            results.append(ToolResult(tc.id, o.text, list(o.images), o.is_error))
            if tc.name == "finalize" and not o.is_error:
                done = True
        msgs.append(Message("user", "", tool_results=results))
        if done:
            break
    s.events.append({"agent_turns": turn + 1})
    return wb.finalized


def cell_runner(cd, arm, client, log=print) -> dict:
    """One cell (or a flat deck) drawn by the API agent: n2s.engineer.design.run_design(..., cell_runner=cell_runner).
    `arm` only names the run; the agent has the plan_loop's capabilities (rules, picture, operations)."""
    from .prompts import agent_system_prompt, agent_task
    from .session import Session
    from .workbench import Budget, Workbench
    if cd.get("cell") is None:                           # flat deck
        s = Session(cd["deck"], cd["dir"], cd["cid"], f"{arm}_agent", engine=cd["engine"])
    else:
        s = Session(cd["deck"], cd["dir"], cd["cid"], f"{arm}_agent", engine=cd["engine"], workdir=cd["workdir"],
                    c_ref=cd["flat"], cell=cd["cell"])
    wb = Workbench(s, Budget())
    try:
        run_api_agent(wb, client, agent_system_prompt(), agent_task(s.cid, s.brief_text), log=log)
        rec = wb.finalized or wb.finalize(extra={"driver": "agent_api"})
        rec["driver"] = "agent_api"
        return rec
    finally:
        s.persist()
        s.close()


def run_claude_code_job(deck, out, client, cid: str | None = None, max_turns: int = 80, log=print) -> dict:
    """Claude Code (subscription) draws a whole job through the MCP server: one headless `claude -p` run whose only
    tools are the n2s workbench tools (and reading the job's pictures). The job's state on disk is the record."""
    from .prompts import AGENT_TOOLS, agent_system_prompt
    from .workbench import Job
    out = Path(out).resolve()
    job = Job.create(deck, out, cid=cid, arm="plan_loop_agent_cc")
    root = Path(__file__).resolve().parents[3]
    env = {"PYTHONPATH": f"{root / 'src'}:{root}:{root / 'scripts'}"}
    import os
    for k in ("N2S_NETGEN", "N2S_XSCHEM", "N2S_NGSPICE", "N2S_NETGEN_LVS", "XSCHEM_SHAREDIR", "N2S_PROFILE",
              "PYTHONHASHSEED", "N2S_CPSAT_DET", "N2S_CPSAT_WORKERS", "N2S_ROOT", "N2S_REPO"):
        if os.environ.get(k):
            env[k] = os.environ[k]
    cfg = {"mcpServers": {"n2s": {"command": sys.executable, "args": ["-m", "n2s.engineer", "mcp", str(out)],
                                  "env": env}}}
    task = (f"Draw the schematic of the netlist {Path(deck).name} with the n2s tools. "
            + ("It is a hierarchical design: call cells, draw each cell in that order (children first) and finalize "
               "each; a delivered child becomes a symbol of its parent. " if job.hierarchical else "")
            + "For each cell: call brief, make the floor plan, draw_plan, look at the picture, improve, finalize. "
            + AGENT_TOOLS)
    t0 = time.perf_counter()
    import tempfile
    # cwd outside the repository: no project CLAUDE.md in the agent's context (round-6b review); the job's pictures
    # are readable by absolute path; the whole run may take max_turns x 2 minutes
    with tempfile.TemporaryDirectory(prefix="n2s_agent_") as cwd:
        r = client.run_agent(task, agent_system_prompt(), cfg, ["mcp__n2s__*", f"Read({out}/**)"], cwd=cwd,
                             max_turns=max_turns, timeout=max(900, 120 * max_turns))
    rec = {"driver": "agent_cc", "ok": r.ok, "error": r.error, "usage": r.usage, "cost_usd": r.cost_usd,
           "wall_s": round(time.perf_counter() - t0, 1), "result": (r.text or "")[:2000]}
    (out / "agent_run.json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    job = Job(out)
    if job.current_cell() is not None or not ((out / "session.json").exists() or (out / "design.json").exists()):
        # the agent stopped early: deliver what the delivery rule picks for the remaining cells
        while True:
            try:
                wb = job.workbench()
            except ValueError:
                break
            if not wb.s.versions:
                rec.setdefault("undrawn", []).append(getattr(wb, "cell", None) or "flat")
                break
            job.finalize(wb, extra={"driver": "agent_cc", "finalized_by": "driver"})
            wb.s.close()
            if not job.hierarchical:
                break
    d = out / ("design.json" if job.hierarchical else "session.json")
    if d.exists():
        dd = json.loads(d.read_text(encoding="utf-8"))
        # the agent's model cost belongs to the job (the MCP server's sessions make no model calls themselves)
        dd["agent_run"] = {k: rec[k] for k in ("usage", "cost_usd", "wall_s", "ok", "error")}
        dd["model_cost_usd"] = round((dd.get("model_cost_usd") or 0) + (r.cost_usd or 0), 4)
        d.write_text(json.dumps(dd, indent=1, default=str), encoding="utf-8")
        rec.update({k: v for k, v in dd.items() if k in ("electrical_ok", "selected", "lvs", "score", "cells")})
    return rec


__all__ = ["run_api_agent", "cell_runner", "run_claude_code_job"]
