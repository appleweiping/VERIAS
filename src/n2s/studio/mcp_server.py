"""MCP server of the studio (round 7): the Workbench of ONE job over stdio (newline-delimited JSON-RPC 2.0).

    python -m n2s.studio.mcp_server --deck DECK --out DIR [--budget N] [--max-calls M] [--name NAME] [--no-render]

Claude Code uses it headless (`claude -p --mcp-config <cfg> --strict-mcp-config --allowedTools "mcp__n2s__*"`,
built by n2s.studio.drivers.run_agent_claude_code) or interactively through .mcp.json at the repository root
(server "n2s"; deck and job directory from $N2S_DECK / $N2S_OUT).

Methods: initialize (protocol 2025-06-18 or newer; an unknown version is answered with the newest this server
speaks), notifications/* (no reply), ping, tools/list, tools/call. Conventions (after virtuoso-bridge-lite's MCP
adapter):
  * a constant tool list, sorted by name, with closed input schemas and annotations (read-only / additive);
  * every result labels its evidence (a picture is not a check); text is capped at 12,000 characters;
  * pictures go out as MCP image content when at most 2 MB, otherwise only their path (always in the text);
  * stdout carries JSON-RPC only: the real stdout is kept on a private descriptor and descriptor 1 is pointed at
    stderr, so prints and child processes can never corrupt the protocol stream (stdin likewise: children read
    /dev/null); logs go to stderr;
  * no silent replay: a call is executed once; a restarted server re-opens the job from its saved versions and
    never re-runs logged calls; a failed call is reported, never retried behind the caller's back.
The job (n2s.studio.tools.open_job) is opened on the first tools/call, so tools/list works without a deck.

Portions adapted from virtuoso-bridge-lite (https://github.com/Arcadia-1/virtuoso-bridge-lite), mcp_server.py, MIT
License, Copyright (c) 2025-2026 Zhishuai Zhang, Xintian Li, Nan Sun, Lu Jie. (Adapted: the sorted constant tool
table with title and annotations, the 12k text cap with a truncation marker, the "ERROR:" prefix of tool errors,
version negotiation that answers an unknown version with a supported one, the notification list without replies,
and stdout redirection around tool execution.)
"""
from __future__ import annotations

import argparse
import base64
import contextlib
import json
import os
import sys
import traceback
from pathlib import Path

PROTOCOL = "2025-06-18"
SUPPORTED = ("2025-11-25", "2025-06-18")            # newest first; 2025-06-18 is the oldest accepted
SERVER_INFO = {"name": "n2s", "title": "n2s studio: SPICE netlist to verified xschem schematic", "version": "7.0"}
TEXT_LIMIT = 12000
IMAGE_LIMIT = 2_000_000                             # bytes of one inlined picture
NOTIFICATIONS = ("notifications/initialized", "notifications/cancelled", "notifications/progress",
                 "notifications/message", "notifications/roots/list_changed")
INSTRUCTIONS = ("n2s studio: draw the SPICE netlist of this job as a professional schematic in xschem. Workflow: "
                "brief, house_rules, propose, edit the plan, draw_plan, show, fix with apply_ops, finalize the best "
                "deliverable version. Every drawing is saved by xschem, reopened, netlisted by xschem and compared "
                "with the deck twice; the picture is rendered from the saved file. A picture is not a check.")


def negotiate(requested) -> str:
    """The protocol version to answer: the requested one when supported, else the newest supported."""
    return requested if requested in SUPPORTED else SUPPORTED[0]


class StudioServer:
    """The tools of one job; the Workbench is created on first use."""

    def __init__(self, deck=None, out=None, budget=None, name: str | None = None, render: bool = True,
                 prior_path=None):
        self.deck = deck or None
        self.out = out
        self.budget = budget
        self.name = name
        self.render = render
        self.prior_path = prior_path
        self.wb = None

    def workbench(self):
        if self.wb is None:
            from .tools import Budget, Workbench, open_job

            if not self.out:
                raise ValueError("no job directory: start the server with --out DIR (or set N2S_OUT)")
            s = open_job(self.out, self.deck, name=self.name, render=self.render)
            self.wb = Workbench(s, self.budget or Budget(), prior_path=self.prior_path, actor="llm", resume=True)
        return self.wb

    def tools(self) -> list[dict]:
        from .tools import ops_help_text, tool_defs

        return tool_defs(ops_help_text())

    def call(self, name: str, args) -> dict:
        from .tools import TOOL_NAMES

        if name not in TOOL_NAMES:
            raise KeyError(name)
        try:
            wb = self.workbench()
        except Exception as e:  # noqa: BLE001
            return tool_error(f"the job could not be opened: {type(e).__name__}: {e}")
        with contextlib.redirect_stdout(sys.stderr):
            o = wb.call(name, args)
        return tool_result(o)


def _cap(text: str) -> str:
    return text if len(text) <= TEXT_LIMIT else text[:TEXT_LIMIT] + f"\n...[truncated at {TEXT_LIMIT} characters]"


def tool_error(text: str) -> dict:
    return {"content": [{"type": "text", "text": "ERROR: " + _cap(text)}], "isError": True}


def tool_result(o) -> dict:
    """A ToolOutput as an MCP tools/call result: text (capped), then each picture as image content (or its path
    when it is larger than IMAGE_LIMIT)."""
    from ..model.base import image_mime

    text = o.text
    for p in o.images:
        if str(p) not in text:
            text += f"\npicture: {p}"
    content = [{"type": "text", "text": ("ERROR: " if o.is_error else "") + _cap(text)}]
    for p in o.images:
        try:
            size = Path(p).stat().st_size
            if size > IMAGE_LIMIT:
                content.append({"type": "text", "text": f"(picture {p} is {size} bytes, above the {IMAGE_LIMIT}-byte "
                                                        "inline limit: open the file)"})
                continue
            content.append({"type": "image", "mimeType": image_mime(p),
                            "data": base64.b64encode(Path(p).read_bytes()).decode("ascii")})
        except OSError as e:
            content.append({"type": "text", "text": f"(picture {p} not readable: {e})"})
    return {"content": content, "isError": bool(o.is_error)}


def _error(mid, code: int, message: str, data=None) -> dict:
    e = {"code": code, "message": message}
    if data is not None:
        e["data"] = data
    return {"jsonrpc": "2.0", "id": mid, "error": e}


def handle(server: StudioServer, msg):
    """One JSON-RPC message -> its response (None for notifications)."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return _error(msg.get("id") if isinstance(msg, dict) else None, -32600, "invalid request")
    mid, method, params = msg.get("id"), msg["method"], msg.get("params") or {}
    if "id" not in msg:                              # a notification: never answered
        return None
    try:
        if method == "initialize":
            res = {"protocolVersion": negotiate(params.get("protocolVersion")),
                   "capabilities": {"tools": {"listChanged": False}},
                   "serverInfo": SERVER_INFO, "instructions": INSTRUCTIONS}
        elif method == "ping":
            res = {}
        elif method == "tools/list":
            res = {"tools": server.tools()}
        elif method == "tools/call":
            name = params.get("name")
            if not isinstance(name, str):
                return _error(mid, -32602, "tools/call needs a tool name")
            try:
                res = server.call(name, params.get("arguments") or {})
            except KeyError:
                from .tools import TOOL_NAMES

                return _error(mid, -32602, f"unknown tool: {name}", {"tools": list(TOOL_NAMES)})
        elif method in NOTIFICATIONS:
            return None
        else:
            return _error(mid, -32601, f"method not found: {method}")
        return {"jsonrpc": "2.0", "id": mid, "result": res}
    except Exception as e:  # noqa: BLE001 - reported to the client; the server keeps running
        print(f"[n2s mcp] {method} failed: {traceback.format_exc(limit=4)}", file=sys.stderr)
        return _error(mid, -32603, f"{type(e).__name__}: {str(e)[:500]}")


def serve(server: StudioServer, stdin, stdout) -> None:
    """Read requests line by line until EOF; write one response line per request."""
    while True:
        line = stdin.readline()
        if not line:
            break
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            resp = _error(None, -32700, "parse error")
        else:
            if isinstance(msg, list):
                resp = [r for r in (handle(server, m) for m in msg) if r is not None] or None
            else:
                resp = handle(server, msg)
        if resp is not None:
            stdout.write(json.dumps(resp, default=str) + "\n")
            stdout.flush()


def _protect_stdio():
    """Keep the protocol stream private: returns (protocol_in, protocol_out); afterwards descriptor 1 is stderr and
    descriptor 0 is /dev/null for everything else in this process and its children."""
    pin = os.fdopen(os.dup(0), "r", encoding="utf-8", newline="\n")
    pout = os.fdopen(os.dup(1), "w", encoding="utf-8", newline="\n")
    os.dup2(2, 1)
    null = os.open(os.devnull, os.O_RDONLY)
    os.dup2(null, 0)
    os.close(null)
    sys.stdout = sys.stderr
    return pin, pout


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m n2s.studio.mcp_server",
                                 description="n2s studio MCP server (stdio) for one job")
    ap.add_argument("--deck", default=os.environ.get("N2S_DECK") or None, help="SPICE deck of a new job")
    ap.add_argument("--out", default=os.environ.get("N2S_OUT") or None, help="job directory (new or existing)")
    ap.add_argument("--budget", type=int, default=None, help="drawing actions (draw_plan / apply_ops / edit_tcl)")
    ap.add_argument("--max-calls", type=int, default=None, help="tool calls")
    ap.add_argument("--name", default=None)
    ap.add_argument("--no-render", action="store_true", help="no pictures (faster; checks unchanged)")
    ap.add_argument("--prior", default=None, help="layout prior pickle (default models/r7/layout_prior.pkl)")
    a = ap.parse_args(argv)
    from .tools import Budget

    b = Budget()
    if a.budget is not None:
        b.max_actions = a.budget
    if a.max_calls is not None:
        b.max_calls = a.max_calls
    server = StudioServer(a.deck or None, a.out, b, name=a.name, render=not a.no_render, prior_path=a.prior)
    pin, pout = _protect_stdio()
    serve(server, pin, pout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
