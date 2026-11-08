"""MCP server of the workbench (round 6b): Claude Code - interactive, or headless through `claude -p` - calls the
framework's tools natively, the same tools the batch loop and the API agent use (n2s.engineer.workbench).

    python -m n2s.engineer mcp JOB_DIR          (stdio; the job is created with `python -m n2s.engineer start`)
    .mcp.json registers it as server "n2s" for interactive sessions; n2s.model ClaudeCodeClient.run_agent uses it
    headless (n2s.engineer.agent.run_claude_code).

The protocol is the Model Context Protocol over stdio (newline-delimited JSON-RPC 2.0): initialize, tools/list,
tools/call, ping. It is implemented here directly (a few dozen lines) rather than through an SDK whose API changed
between releases. Tool results carry the text (the shared feedback) and the picture of the saved drawing as an
image block; the picture path is in the text as well.
"""
from __future__ import annotations

import base64
import json
import sys
from pathlib import Path

PROTOCOL = "2025-06-18"


class JobServer:
    """The tools of one job's current cell; finalize delivers the cell and moves to the next (hierarchical jobs)."""

    def __init__(self, job_dir=None, budget=None):
        from .workbench import Budget, Job
        self.job = Job(job_dir) if job_dir else None      # interactive use: a job is created / opened by 'start'
        self.allow_start = job_dir is None                # a server bound to a job (headless agent) stays on it
        self.budget = budget or Budget()
        self.wb = None

    START = {"name": "start", "description": "Create a drawing job for a SPICE deck (or open an existing job "
             "directory): deck = path of the netlist, out = job directory. A hierarchical deck is drawn cell by cell, "
             "children first.", "inputSchema": {"type": "object", "properties": {"deck": {"type": "string"},
                                                                                 "out": {"type": "string"},
                                                                                 "cid": {"type": "string"}},
                                                "required": ["out"]}}

    def _wb(self):
        if self.wb is None or self.wb.finalized is not None:
            self.wb = self.job.workbench(budget=self.budget)
        return self.wb

    def tools(self) -> list:
        if self.job is None:
            return [self.START]
        wb = self._wb()
        out = [{"name": t.name, "description": t.description, "inputSchema": t.input_schema or
                {"type": "object", "properties": {}}} for t in wb.tools.values()]
        if self.allow_start:
            out.append(self.START)
        out.append({"name": "cells", "description": "The cells of a hierarchical design (children first) and which "
                    "one you are drawing now; finalize delivers the current cell and moves to the next.",
                    "inputSchema": {"type": "object", "properties": {}}})
        return out

    def call(self, name: str, args: dict) -> dict:
        from .workbench import Job, ToolOutput
        if name == "start" and not self.allow_start:
            o = ToolOutput("this server is bound to its job; start is not available", is_error=True)
        elif name == "start":
            out = Path(args.get("out", ""))
            if (out / "job.json").exists():
                self.job = Job(out)
            elif args.get("deck"):
                self.job = Job.create(args["deck"], out, cid=args.get("cid"))
            else:
                return {"content": [{"type": "text", "text": "start needs deck (new job) or an existing job dir"}],
                        "isError": True}
            self.wb = None
            o = ToolOutput(f"job {out}: {self.job.cells_text()}")
        elif self.job is None:
            o = ToolOutput("no job yet: call start first", is_error=True)
        elif name == "cells":
            o = ToolOutput(self.job.cells_text())
        elif name == "finalize":
            wb = self._wb()
            try:
                rec = self.job.finalize(wb, (args or {}).get("policy"), (args or {}).get("version"),
                                        extra={"driver": "agent_cc"})
                nxt = self.job.current_cell()
                o = ToolOutput(f"delivered v{rec.get('selected')} (electrical "
                               f"{'exact' if rec.get('electrical_ok') else 'FAIL'}, score {rec.get('score')})"
                               + (f"; next cell: {nxt} - draw its plan" if nxt else "; the job is complete"))
            except ValueError as e:
                o = ToolOutput(str(e), is_error=True)
        else:
            wb = self._wb()
            o = wb.call(name, args)
            wb.s.persist()
        content = [{"type": "text", "text": o.text + "".join(f"\npicture: {p}" for p in o.images)}]
        for p in o.images:
            try:
                content.append({"type": "image", "mimeType": "image/png",
                                "data": base64.b64encode(Path(p).read_bytes()).decode("ascii")})
            except OSError:
                pass
        return {"content": content, "isError": bool(o.is_error)}


def handle(server: JobServer, msg: dict):
    """One JSON-RPC message -> the response dict (None for notifications)."""
    mid, method = msg.get("id"), msg.get("method")
    if mid is None:                                  # notification (e.g. notifications/initialized)
        return None
    try:
        if method == "initialize":
            ver = ((msg.get("params") or {}).get("protocolVersion")) or PROTOCOL
            res = {"protocolVersion": ver, "capabilities": {"tools": {"listChanged": False}},
                   "serverInfo": {"name": "n2s", "version": "6b"},
                   "instructions": "Netlist-to-schematic workbench: brief, rules, draw_plan, apply_ops, show, status, "
                                   "finalize, cells. Every drawing is built by xschem, saved, re-opened, re-netlisted "
                                   "and checked against the netlist."}
        elif method == "ping":
            res = {}
        elif method == "tools/list":
            res = {"tools": server.tools()}
        elif method == "tools/call":
            p = msg.get("params") or {}
            res = server.call(p.get("name", ""), p.get("arguments") or {})
        else:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"unknown method {method}"}}
        return {"jsonrpc": "2.0", "id": mid, "result": res}
    except Exception as e:  # noqa: BLE001 - reported to the client, the server keeps running
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32603, "message": f"{type(e).__name__}: {e}"}}


def serve(job_dir, stdin=None, stdout=None, budget=None):
    import contextlib
    import io
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    server = JobServer(job_dir, budget=budget)
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        with contextlib.redirect_stdout(io.StringIO()):   # framework prints never corrupt the protocol stream
            resp = handle(server, msg)
        if resp is not None:
            stdout.write(json.dumps(resp) + "\n")
            stdout.flush()


__all__ = ["serve", "handle", "JobServer"]
