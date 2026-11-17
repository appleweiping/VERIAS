"""Model providers (round 7, ported from round 6/6b). Each turns one ModelRequest into one model call; none knows
anything about circuits. Stdlib only.

  ClaudeCodeClient    the local Claude Code CLI, `claude -p --output-format json`, on the user's Claude subscription
                      (no API key; ANTHROPIC_API_KEY is removed from the child's environment by default so the CLI does
                      not silently switch to API billing). The prompt goes on stdin. Images are copied into a private
                      work directory and opened by the model with the Read tool. `run_agent` lets Claude Code drive the
                      tools of an MCP server in its own agent loop (--mcp-config / --strict-mcp-config /
                      --allowedTools). The process runs in its own process group: on timeout, or when the caller is
                      interrupted (Ctrl-C), the whole group gets SIGTERM, then SIGKILL after a grace period.
  AnthropicClient     Anthropic Messages API over HTTPS (urllib).
  OpenAICompatClient  any OpenAI-compatible /chat/completions endpoint (DeepSeek, OpenRouter, vLLM, a proxy).
  ScriptedClient      deterministic replies and tool calls for tests and dry runs.

Keys. The API clients read their key ONLY from the environment variable whose NAME is configured (`api_key_env`),
at call time. The key is never stored on the client, never put in a response, a ledger line or the cache, and is
redacted from error text. Wrappers (CachedClient, LedgerClient) and the profile factory live in client.py.

Failed calls stay failed. An HTTP 200 reply whose body is an error ({"error": ...}, Anthropic's {"type": "error"}),
that lacks `content` (Anthropic) or `choices` (OpenAI), or that the provider refused or filtered, is a failed call
(retried when the error is transient), never an empty success.

Flags of the installed CLI (checked with `claude --help`, Claude Code 2.1.326): -p/--print, --output-format json,
--model, --system-prompt / --append-system-prompt, --mcp-config <configs...>, --strict-mcp-config,
--allowedTools <tools...>, --disallowedTools <tools...>, --tools <tools...> ("" = no built-in tools), --effort,
--permission-mode, --no-session-persistence, --fallback-model, --max-budget-usd. `--max-turns <turns>` is accepted in
print mode but not listed by --help.
"""
from __future__ import annotations

import atexit
import base64
import http.client
import json
import os
import shutil
import signal
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from .base import ModelClient, ModelRequest, ModelResponse, ToolCall, extract_json, image_bytes, image_mime, \
    image_suffix

# USD per million tokens (input, output, cache read, cache write). Reporting estimates only; a profile may override
# them with `prices = [in, out, cache_read, cache_write]` in configs/models.toml.
PRICES = {
    "claude-opus-5-5": (5.0, 25.0, 0.5, 6.25),
    "claude-fable-5-1": (15.0, 75.0, 1.5, 18.75),
    "claude-haiku-4-5-20251001": (1.0, 5.0, 0.1, 1.25),
    "deepseek-chat": (0.28, 0.42, 0.028, 0.28),
    "deepseek-reasoner": (0.28, 0.42, 0.028, 0.28),
}


def price(model: str, usage: dict, table=None) -> float | None:
    """List-price estimate of one call; None when the model has no price. `table` is a price table like PRICES
    ({model: (in, out, cache_read, cache_write)}), or one profile's own [in, out, cache_read?, cache_write?]."""
    if isinstance(table, (list, tuple)):
        p = table
    else:
        p = (table or PRICES).get(model)
    if not p:
        return None
    i, o, cr, cw = (tuple(float(x) for x in p) + (0.0, 0.0, 0.0, 0.0))[:4]
    return round((usage.get("input_tokens", 0) * i + usage.get("output_tokens", 0) * o +
                  usage.get("cache_read", 0) * cr + usage.get("cache_write", 0) * cw) / 1e6, 6)


def _finish(resp: ModelResponse, req: ModelRequest) -> ModelResponse:
    if resp.error is None and req.json_output:
        resp.data = extract_json(resp.text)
        # a turn of a tool-using conversation need not carry JSON (data may stay None)
        if resp.data is None and not (req.tools or resp.tool_calls):
            resp.error = "no JSON object in the reply"
    return resp


def _fail(client: ModelClient, error: str, latency_s: float = 0.0) -> ModelResponse:
    return ModelResponse("", client.provider, client.model, error=error, latency_s=latency_s)


# ------------------------------------------------------------------------------------------------ processes
def _kill_group(proc: subprocess.Popen, sig) -> None:
    try:
        if os.name == "posix":
            os.killpg(proc.pid, sig)
        elif sig == getattr(signal, "SIGKILL", None):
            proc.kill()
        else:
            proc.terminate()
    except (ProcessLookupError, PermissionError, OSError):
        pass


_LIVE: set = set()                       # process groups of calls in flight (terminate_all)
_LIVE_LOCK = threading.Lock()
_SIGKILL = getattr(signal, "SIGKILL", signal.SIGTERM)


def _close_fd(fd: int) -> None:
    try:
        os.close(fd)
    except OSError:
        pass


def _drain(fd: int, sink: list) -> None:
    """Reader thread: collect everything written to the pipe `fd` until EOF; the thread owns and closes `fd`."""
    try:
        while True:
            try:
                b = os.read(fd, 65536)
            except OSError:
                break
            if not b:
                break
            sink.append(b)
    finally:
        _close_fd(fd)


def _feed(fd: int, data: bytes) -> None:
    """Writer thread: send `data` to the pipe `fd`, then close it (a child that exits early just ends the write)."""
    try:
        view = memoryview(data)
        while view:
            view = view[os.write(fd, view):]
    except OSError:
        pass
    finally:
        _close_fd(fd)


def _join(threads, limit: float) -> bool:
    t_end = time.monotonic() + max(0.0, limit)
    for t in threads:
        t.join(max(0.0, t_end - time.monotonic()))
    return not any(t.is_alive() for t in threads)


def _wait(proc: subprocess.Popen, limit: float) -> bool:
    try:
        proc.wait(timeout=limit)
        return True
    except subprocess.TimeoutExpired:
        return False


def _stop(proc: subprocess.Popen, grace: float) -> None:
    """SIGTERM the group, give the leader `grace` seconds, then SIGKILL the group (the leader if it ignored SIGTERM,
    and every descendant still in the group) and reap the leader."""
    try:
        _kill_group(proc, signal.SIGTERM)
        _wait(proc, grace)
    finally:                                  # even when a second Ctrl-C interrupts the grace period
        _kill_group(proc, _SIGKILL)
    _wait(proc, grace)


def terminate_all(grace: float = 1.0) -> int:
    """Stop the process group of every `claude -p` call still in flight (SIGTERM, then SIGKILL after `grace`).
    Registered with atexit; a batch harness that handles SIGTERM or Ctrl-C in its main thread while calls run in
    worker threads should call it too. Returns the number of groups signalled."""
    with _LIVE_LOCK:
        procs = list(_LIVE)
    for proc in procs:
        _kill_group(proc, signal.SIGTERM)
    t_end = time.monotonic() + grace
    for proc in procs:
        _wait(proc, max(0.0, t_end - time.monotonic()))
        _kill_group(proc, _SIGKILL)
    return len(procs)


atexit.register(terminate_all)


def run_process(cmd: list, stdin_text: str, cwd=None, env=None, timeout: float | None = None,
                kill_grace: float = 10.0, drain_grace: float = 2.0) -> tuple:
    """Run `cmd` in its own process group (POSIX: a new session) with `stdin_text` on stdin.
    Returns (returncode, stdout, stderr, timed_out).

    The call waits for the LEADER, not for EOF on its pipes: reader threads drain stdout and stderr meanwhile, so a
    descendant that inherited a pipe and outlives the leader (e.g. a server a tool started) cannot hold the call open.
    * Normal exit before the deadline: what is left of the group gets SIGTERM (SIGKILL if the pipes are still held
      after `drain_grace` seconds), the pipes get `drain_grace` seconds to reach EOF, and the output is returned.
    * Deadline (`timeout`): the group gets SIGTERM, and SIGKILL after `kill_grace` seconds; the output produced so
      far is returned with timed_out=True.
    * Any exception in the caller while waiting (KeyboardInterrupt from Ctrl-C, which does not reach the child's own
      session; SystemExit; ...): the group is stopped the same way, then the exception propagates.
    A pipe still held after that (by a process that left the group) is abandoned to its daemon reader thread, which
    closes it at EOF. A missing executable raises FileNotFoundError."""
    kw = {"start_new_session": True} if os.name == "posix" else \
        {"creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)}
    in_r, in_w = os.pipe()
    out_r, out_w = os.pipe()
    err_r, err_w = os.pipe()
    try:
        proc = subprocess.Popen(cmd, stdin=in_r, stdout=out_w, stderr=err_w,
                                cwd=None if cwd is None else str(cwd), env=env, **kw)
    except BaseException:
        for fd in (in_r, in_w, out_r, out_w, err_r, err_w):
            _close_fd(fd)
        raise
    out_chunks, err_chunks = [], []
    timed_out = False
    with _LIVE_LOCK:
        _LIVE.add(proc)
    try:
        for fd in (in_r, out_w, err_w):     # the child holds its own copies; ours would keep the pipes open
            _close_fd(fd)
        readers = [threading.Thread(target=_drain, args=(out_r, out_chunks), daemon=True),
                   threading.Thread(target=_drain, args=(err_r, err_chunks), daemon=True)]
        writer = threading.Thread(target=_feed, args=(in_w, (stdin_text or "").encode("utf-8")), daemon=True)
        for t in (*readers, writer):
            t.start()
        if not _wait(proc, timeout):
            timed_out = True
            _stop(proc, kill_grace)
        elif os.name == "posix":
            _kill_group(proc, signal.SIGTERM)     # leftovers only: the leader has exited and been reaped
        if not _join(readers, drain_grace) and os.name == "posix":
            _kill_group(proc, _SIGKILL)           # leftovers that ignored SIGTERM and still hold a pipe
            _join(readers, min(drain_grace, 1.0))
    except BaseException:
        try:
            _stop(proc, kill_grace)
        finally:
            _kill_group(proc, _SIGKILL)
        raise
    finally:
        with _LIVE_LOCK:
            _LIVE.discard(proc)
    out = b"".join(out_chunks).decode("utf-8", "replace")
    err = b"".join(err_chunks).decode("utf-8", "replace")
    return proc.returncode, out, err, timed_out


# ------------------------------------------------------------------------------------------------ Claude Code
# Built-in tools a headless call never gets when the CLI is not restricted with --tools (round-6 deny list).
CC_DENIED = ("Bash", "Edit", "Write", "WebFetch", "WebSearch", "Task", "Agent", "Glob", "Grep", "NotebookEdit")


def _parse_cli_json(stdout: str):
    """The result object of `claude -p --output-format json`: one JSON object, or (with --verbose) a JSON array of
    events whose last 'result' event is the answer; stray lines before the JSON are tolerated."""
    s = (stdout or "").strip()
    cands = [s] + [ln for ln in reversed(s.splitlines()) if ln.strip().startswith(("{", "["))]
    for c in cands:
        try:
            v = json.loads(c)
        except (json.JSONDecodeError, ValueError):
            continue
        if isinstance(v, list):
            res = [e for e in v if isinstance(e, dict) and e.get("type") == "result"]
            if res:
                return res[-1]
        elif isinstance(v, dict):
            return v
    return None


class ClaudeCodeClient(ModelClient):
    """One `claude -p` process per request on the user's subscription.

    complete(req): the request's system text replaces Claude Code's system prompt (--system-prompt; or is appended to
    it with system_mode="append"); the messages become one prompt on stdin; image files are copied into a private
    work directory (the process's cwd) and listed in the prompt for the Read tool. Built-in tools are restricted with
    --tools (Read when there are images, none otherwise); with restrict_tools=False the round-6 deny list is sent
    instead. Requests that carry tools or tool turns are refused: tools go through run_agent (an MCP server).

    run_agent(...): Claude Code's own agent loop over the tools of the MCP server(s) in `mcp_config`."""
    provider = "claude_code"

    def __init__(self, model: str = "claude-opus-5-5", cli: str | None = None, timeout: float = 900,
                 max_turns: int | None = None, effort: str | None = None, extra_args=(),
                 mcp_config=None, strict_mcp_config: bool = False, allowed_tools=None, disallowed_tools=None,
                 restrict_tools: bool = True, permission_mode: str | None = None, system_mode: str = "replace",
                 persist_session: bool = False, kill_grace: float = 10.0, env_unset=("ANTHROPIC_API_KEY",),
                 cwd=None):
        self.model = model
        self.cli = cli or os.environ.get("N2S_CLAUDE_CLI") or shutil.which("claude") or "claude"
        self.timeout = timeout
        self.max_turns = max_turns
        self.effort = effort
        self.extra_args = [str(a) for a in extra_args]
        self.mcp_config = mcp_config                  # dict {"mcpServers": {...}} or a path to such a JSON file
        self.strict_mcp_config = bool(strict_mcp_config)
        self.allowed_tools = list(allowed_tools) if allowed_tools else []
        self.disallowed_tools = list(disallowed_tools) if disallowed_tools else []
        self.restrict_tools = bool(restrict_tools)
        self.permission_mode = permission_mode
        if system_mode not in ("replace", "append"):
            raise ValueError("system_mode must be 'replace' or 'append'")
        self.system_mode = system_mode
        self.persist_session = bool(persist_session)
        self.kill_grace = float(kill_grace)
        self.env_unset = tuple(env_unset or ())
        self.cwd = cwd

    def describe(self) -> dict:
        return {"provider": self.provider, "model": self.model, "cli": self.cli}

    # ---------------------------------------------------------------- command line
    def build_command(self, system: str = "", *, max_turns: int | None = None, mcp_config_path=None,
                      strict_mcp_config: bool | None = None, allowed_tools=None, disallowed_tools=None,
                      tools=None) -> list:
        """The argv of one call (the prompt goes on stdin, never on the command line)."""
        cmd = [self.cli, "-p", "--output-format", "json", "--model", self.model]
        if system:
            cmd += ["--system-prompt" if self.system_mode == "replace" else "--append-system-prompt", system]
        turns = self.max_turns if max_turns is None else max_turns
        if turns:
            cmd += ["--max-turns", str(int(turns))]
        if self.effort:
            cmd += ["--effort", str(self.effort)]
        if mcp_config_path:
            cmd += ["--mcp-config", str(mcp_config_path)]
        if self.strict_mcp_config if strict_mcp_config is None else strict_mcp_config:
            cmd += ["--strict-mcp-config"]
        if tools is not None:
            cmd += ["--tools", ",".join(tools)]
        allowed = self.allowed_tools if allowed_tools is None else list(allowed_tools)
        if allowed:
            cmd += ["--allowedTools", *[str(t) for t in allowed]]
        denied = self.disallowed_tools if disallowed_tools is None else list(disallowed_tools)
        if denied:
            cmd += ["--disallowedTools", ",".join(str(t) for t in denied)]
        if self.permission_mode:
            cmd += ["--permission-mode", str(self.permission_mode)]
        if not self.persist_session:
            cmd += ["--no-session-persistence"]
        return cmd + self.extra_args

    def _mcp_file(self, mcp_config, td: Path):
        if not mcp_config:
            return None
        if isinstance(mcp_config, dict):
            p = td / "mcp_config.json"
            p.write_text(json.dumps(mcp_config, indent=1), encoding="utf-8")
            return p
        return Path(mcp_config)

    # ---------------------------------------------------------------- calls
    def complete(self, req: ModelRequest) -> ModelResponse:
        if req.tools or any(m.tool_calls or m.tool_results for m in req.messages):   # fail, never drop
            return _fail(self, "claude_code takes tools only through run_agent (an MCP server), not complete()")
        wd = Path(tempfile.mkdtemp(prefix="n2s_cc_"))
        try:
            parts, n_img = [], 0

            def copy(img) -> Path:
                nonlocal n_img
                n_img += 1
                dst = (wd / f"img_{n_img:02d}").with_suffix(image_suffix(img))
                dst.write_bytes(image_bytes(img))
                return dst

            for m in req.messages:
                try:
                    if m.parts:                          # ordered: each image is named where it stands
                        txt = "\n".join(v if k == "text" else
                                        f"[Image: {copy(v)} - open it with the Read tool before answering]"
                                        for k, v in m.parts)
                    else:
                        txt = m.text
                        if m.images:
                            paths = [copy(img) for img in m.images]
                            txt += ("\n\n[Images for this message - open each with the Read tool before answering:\n"
                                    + "\n".join(f"  {p}" for p in paths) + "]")
                except OSError as e:                     # a failed call, never a crashed job
                    return _fail(self, f"image not readable: {e.filename or '<bytes>'}")
                parts.append(txt if m.role == "user" else f"[previous assistant reply]\n{txt}")
            prompt = "\n\n".join(parts)
            if req.json_output:
                prompt += "\n\nReturn your final answer as ONE JSON object (you may wrap it in ```json fences)."
            # the model opens the images one Read per turn: n images need n + 2 turns (every Read, the answer, a spare)
            turns = max(int(self.max_turns), n_img + 2) if self.max_turns else None
            if self.restrict_tools:
                tools = ["Read"] if n_img else []
                allowed = (["Read(./**)"] if n_img else []) + self.allowed_tools
                denied = self.disallowed_tools
            else:
                tools = None
                allowed = ["Read(./**)"] + self.allowed_tools
                denied = list(CC_DENIED) + [t for t in self.disallowed_tools if t not in CC_DENIED]
            mcp = self._mcp_file(self.mcp_config, wd)
            cmd = self.build_command(req.system, max_turns=turns, mcp_config_path=mcp, allowed_tools=allowed,
                                     disallowed_tools=denied, tools=tools)
            return _finish(self._run(cmd, prompt, wd, self.timeout), req)
        finally:
            shutil.rmtree(wd, ignore_errors=True)

    def run_agent(self, prompt: str, system: str, mcp_config, allowed_tools, cwd=None, max_turns: int | None = 40,
                  timeout: float | None = None, tools=None) -> ModelResponse:
        """One headless Claude Code agent run over the tools of the MCP server(s) in `mcp_config` ({"mcpServers":
        {...}}, written to a private temp file; or a path to such a file). --strict-mcp-config ignores every other MCP
        configuration. Only `allowed_tools` run without a prompt (e.g. "mcp__n2s__render", "mcp__n2s__*"); built-in
        tools are switched off with --tools unless `tools` names some (e.g. ["Read"]); with restrict_tools=False the
        round-6 deny list (plus Read unless allowed) is sent instead. Returns the final result text; data is its JSON
        object or None (a missing JSON object is not an error)."""
        allowed = [str(t) for t in allowed_tools or []]
        if self.restrict_tools:
            builtin = list(tools) if tools is not None else \
                sorted({a.split("(")[0] for a in allowed if not a.startswith("mcp__")})
            denied = self.disallowed_tools
        else:
            builtin = None
            denied = [t for t in CC_DENIED + ("Read",) if not any(a == t or a.startswith(t + "(") for a in allowed)]
        td = Path(tempfile.mkdtemp(prefix="n2s_cc_mcp_"))
        try:
            cfg = self._mcp_file(mcp_config, td)
            cmd = self.build_command(system, max_turns=max_turns, mcp_config_path=cfg, strict_mcp_config=True,
                                     allowed_tools=allowed, disallowed_tools=denied, tools=builtin)
            resp = self._run(cmd, prompt, cwd if cwd is not None else self.cwd, timeout or self.timeout)
            if resp.ok:
                resp.data = extract_json(resp.text)
            return resp
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def _env(self) -> dict:
        env = dict(os.environ)
        for k in self.env_unset:
            env.pop(k, None)
        return env

    def _run(self, cmd: list, prompt: str, cwd, timeout) -> ModelResponse:
        """One `claude -p` process (prompt on stdin) and its JSON result: text, usage, turns, durations, cost,
        CLI errors. Shared by complete() and run_agent()."""
        t0 = time.perf_counter()
        try:
            rc, out, err, timed_out = run_process(cmd, prompt, cwd=cwd, env=self._env(), timeout=timeout,
                                                  kill_grace=self.kill_grace)
        except FileNotFoundError:
            return _fail(self, f"claude CLI not found: {self.cli}")
        except OSError as e:
            return _fail(self, f"claude CLI could not start: {e}")
        dt = time.perf_counter() - t0
        if timed_out:
            return ModelResponse(out[-2000:], self.provider, self.model, latency_s=dt,
                                 error=f"timeout after {timeout}s (process group terminated)",
                                 raw={"returncode": rc, "timed_out": True})
        res = _parse_cli_json(out)
        if res is None:
            return ModelResponse(out[-2000:], self.provider, self.model, latency_s=dt,
                                 error=f"claude CLI rc={rc}: {(err or out)[-500:]}", raw={"returncode": rc})
        return self.parse_result(res, latency_s=dt, returncode=rc)

    def parse_result(self, out: dict, latency_s: float = 0.0, returncode: int = 0) -> ModelResponse:
        """ModelResponse from the CLI's result object (type 'result')."""
        u = out.get("usage") or {}
        usage = {"input_tokens": int(u.get("input_tokens") or 0), "output_tokens": int(u.get("output_tokens") or 0),
                 "cache_read": int(u.get("cache_read_input_tokens") or 0),
                 "cache_write": int(u.get("cache_creation_input_tokens") or 0),
                 "turns": out.get("num_turns")}
        text = out.get("result") or ""
        if not isinstance(text, str):
            text = json.dumps(text)
        err = None
        if out.get("is_error") or out.get("subtype") not in (None, "success") or returncode not in (0, None):
            err = f"claude CLI: {out.get('subtype') or 'error'} rc={returncode} {str(out.get('result') or '')[:300]}"
        raw = {k: out.get(k) for k in ("session_id", "num_turns", "duration_ms", "duration_api_ms", "modelUsage",
                                       "stop_reason", "permission_denials", "subtype") if k in out}
        cost = out.get("total_cost_usd", out.get("cost_usd"))
        return ModelResponse(text, self.provider, self.model, usage=usage,
                             cost_usd=None if cost is None else float(cost), latency_s=latency_s, error=err,
                             stop_reason=str(out.get("stop_reason") or ""), raw=raw)


# ------------------------------------------------------------------------------------------------ HTTP helpers
RETRY_CODES = (408, 409, 425, 429, 500, 502, 503, 504, 529)


def _post(url: str, body: dict, headers: dict, timeout: float) -> dict:
    data = json.dumps(body).encode("utf-8")
    rq = urllib.request.Request(url, data=data, headers={"content-type": "application/json", **headers},
                                method="POST")
    with urllib.request.urlopen(rq, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _redact(text: str, secret: str | None) -> str:
    return text.replace(secret, "***") if secret and text else text


_TRANSIENT_WORDS = ("rate limit", "rate_limit", "ratelimit", "too many requests", "overload", "timeout",
                    "timed out", "unavailable", "server_error", "api_error", "internal", "busy", "capacity",
                    "try again", "temporar")


def _is_transient(etype, code, message) -> bool:
    """Whether an error reported in a reply body is worth retrying (rate limits, overload, server errors)."""
    for c in (code, etype):
        if isinstance(c, int) or (isinstance(c, str) and c.strip().isdigit()):
            if int(c) in RETRY_CODES:
                return True
    s = " ".join(str(x) for x in (etype, code, message) if x not in (None, "")).lower()
    return any(w in s for w in _TRANSIENT_WORDS)


def _error_body(err) -> tuple:
    """(error text, transient) of an error object found in a reply body."""
    if isinstance(err, dict):
        etype, code, msg = err.get("type") or "", err.get("code"), err.get("message") or ""
    else:
        etype, code, msg = "", None, str(err or "")
    label = ", ".join(str(x) for x in (etype, code) if x not in (None, ""))
    text = f"API error in the reply body{f' ({label})' if label else ''}: {msg}"
    return text[:500], _is_transient(etype, code, msg)


def _anthropic_problem(out) -> tuple | None:
    """None for a usable Messages API reply, else (error text, transient)."""
    if not isinstance(out, dict):
        return "bad reply: not a JSON object", False
    if out.get("type") == "error" or out.get("error"):
        return _error_body(out.get("error"))
    if not isinstance(out.get("content"), list):
        return "bad reply: no 'content' list", False
    if out.get("stop_reason") == "refusal":
        cat = (out.get("stop_details") or {}).get("category") if isinstance(out.get("stop_details"), dict) else None
        return f"the model refused the request (category: {cat})", False
    return None


def _openai_problem(out) -> tuple | None:
    """None for a usable /chat/completions reply, else (error text, transient)."""
    if not isinstance(out, dict):
        return "bad reply: not a JSON object", False
    if out.get("error"):
        return _error_body(out["error"])
    ch = out.get("choices")
    if not isinstance(ch, list) or not ch or not isinstance(ch[0], dict):
        return "bad reply: no 'choices'", False
    if ch[0].get("error"):                       # some routers report upstream failures inside the choice
        return _error_body(ch[0]["error"])
    if not isinstance(ch[0].get("message"), dict):
        return "bad reply: no 'message' in choices[0]", False
    if ch[0].get("finish_reason") == "content_filter":
        return "the reply was blocked by the provider's content filter", False
    return None


class _HTTPClient(ModelClient):
    """Shared key handling, retries and error redaction of the API providers."""
    api_key_env = ""

    def __init__(self, timeout: float = 600, retries: int = 2, backoff: float = 2.0):
        self.timeout, self.retries, self.backoff = timeout, int(retries), float(backoff)
        self._sleep = time.sleep

    def describe(self) -> dict:
        return {"provider": self.provider, "model": self.model, "api_key_env": self.api_key_env,
                "base_url": getattr(self, "base_url", "")}

    def _key(self) -> str | None:
        return os.environ.get(self.api_key_env) if self.api_key_env else None

    def _call(self, url: str, body: dict, headers: dict, key: str, check=None):
        """(reply dict or None, error text or None, latency). `check(reply)` returns None for a usable reply, else
        (error text, transient): an HTTP 200 reply can still be a failure. Transient failures (network, retryable
        HTTP codes, transient errors in a reply body) are retried with backoff; error text is redacted."""
        t0 = time.perf_counter()
        last = "no attempt"
        for attempt in range(self.retries + 1):
            retry = True
            try:
                out = _post(url, body, headers, self.timeout)
            except urllib.error.HTTPError as e:
                try:
                    detail = e.read().decode("utf-8", "replace")[:500]
                except Exception:  # noqa: BLE001 - a body that cannot be read is no reason to crash
                    detail = ""
                last = f"HTTP {e.code}: {detail}"
                retry = e.code in RETRY_CODES
            except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException) as e:
                last = f"network: {getattr(e, 'reason', e)}"
            except (json.JSONDecodeError, UnicodeDecodeError) as e:
                last = f"bad reply: {e}"
                retry = False
            else:
                problem = check(out) if check is not None else \
                    (None if isinstance(out, dict) else ("bad reply: not a JSON object", False))
                if problem is None:
                    return out, None, time.perf_counter() - t0
                last, retry = problem
            if not retry:
                break
            if attempt < self.retries:
                self._sleep(min(60.0, self.backoff * (2 ** attempt)))
        return None, _redact(last, key), time.perf_counter() - t0


def _b64(img) -> tuple:
    return image_mime(img), base64.b64encode(image_bytes(img)).decode()


def _anthropic_images(imgs) -> list:
    return [{"type": "image", "source": {"type": "base64", "media_type": mt, "data": d}}
            for mt, d in (_b64(p) for p in imgs)]


def _anthropic_message(m) -> dict:
    """One Message as Anthropic content blocks: ordered parts in their order; a plain turn is images then text; a tool
    turn has its tool_result blocks first (user) or its text then tool_use blocks (assistant). Empty text blocks are
    left out (the API refuses them) unless the message would otherwise be empty."""
    if m.parts:
        content = []
        for kind, v in m.parts:
            if kind == "image":
                content += _anthropic_images([v])
            elif v:
                content.append({"type": "text", "text": v})
        return {"role": m.role, "content": content or [{"type": "text", "text": ""}]}
    if not (m.tool_calls or m.tool_results):
        content = _anthropic_images(m.images)
        if m.text or not content:
            content.append({"type": "text", "text": m.text})
        return {"role": m.role, "content": content}
    content = []
    for r in m.tool_results:
        blk = {"type": "tool_result", "tool_use_id": r.call_id}
        inner = ([{"type": "text", "text": r.content}] if r.content else []) + _anthropic_images(r.images)
        if inner:                                   # the API refuses empty text blocks
            blk["content"] = inner
        blk["is_error"] = bool(r.is_error)
        content.append(blk)
    content += _anthropic_images(m.images)
    if m.text:
        content.append({"type": "text", "text": m.text})
    content += [{"type": "tool_use", "id": c.id, "name": c.name, "input": c.input} for c in m.tool_calls]
    return {"role": m.role, "content": content}


class AnthropicClient(_HTTPClient):
    """Anthropic Messages API (POST {base_url}/v1/messages); key from the environment variable `api_key_env`."""
    provider = "anthropic"

    def __init__(self, model: str = "claude-opus-5-5", api_key_env: str = "ANTHROPIC_API_KEY",
                 base_url: str = "https://api.anthropic.com", timeout: float = 600, prices=None, retries: int = 2,
                 backoff: float = 2.0, anthropic_version: str = "2023-06-01", extra_body=None):
        super().__init__(timeout, retries, backoff)
        self.model, self.api_key_env, self.base_url = model, api_key_env, base_url.rstrip("/")
        self.prices, self.anthropic_version, self.extra_body = prices, anthropic_version, dict(extra_body or {})

    def build_body(self, req: ModelRequest) -> dict:
        body = {"model": self.model, "max_tokens": req.max_tokens, "messages": [_anthropic_message(m)
                                                                                for m in req.messages]}
        if req.system:
            body["system"] = req.system
        if req.temperature is not None:
            body["temperature"] = req.temperature
        if req.tools:
            body["tools"] = [{"name": t.name, "description": t.description, "input_schema": t.input_schema}
                             for t in req.tools]
        body.update(self.extra_body)
        return body

    def complete(self, req: ModelRequest) -> ModelResponse:
        key = self._key()
        if not key:
            return _fail(self, f"environment variable {self.api_key_env} not set")
        try:
            body = self.build_body(req)
        except OSError as e:
            return _fail(self, f"image not readable: {e.filename}")
        out, err, dt = self._call(f"{self.base_url}/v1/messages", body,
                                  {"x-api-key": key, "anthropic-version": self.anthropic_version}, key,
                                  check=_anthropic_problem)
        if err is not None:
            return _fail(self, err, dt)
        blocks = [b for b in out["content"] if isinstance(b, dict)]
        text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
        calls = [ToolCall(b.get("id") or f"call_{k}", b.get("name", ""), b.get("input") or {})
                 for k, b in enumerate(blocks, 1) if b.get("type") == "tool_use"]
        u = out.get("usage") or {}
        usage = {"input_tokens": int(u.get("input_tokens") or 0), "output_tokens": int(u.get("output_tokens") or 0),
                 "cache_read": int(u.get("cache_read_input_tokens") or 0),
                 "cache_write": int(u.get("cache_creation_input_tokens") or 0), "turns": 1}
        stop = out.get("stop_reason") or ""
        resp = ModelResponse(text, self.provider, self.model, usage=usage,
                             cost_usd=price(self.model, usage, self.prices), latency_s=dt,
                             raw={"stop_reason": stop, "id": out.get("id")}, tool_calls=calls, stop_reason=stop)
        return _finish(resp, req)


class OpenAICompatClient(_HTTPClient):
    """Any OpenAI-compatible endpoint (POST {base_url}/chat/completions, `Authorization: Bearer <key>`).
    base_url comes from the profile, or from the environment variable named by `base_url_env` (a private proxy URL
    need not be committed); the key from the environment variable `api_key_env`."""
    provider = "openai_compat"

    def __init__(self, model: str, base_url: str | None = None, api_key_env: str = "OPENAI_API_KEY",
                 timeout: float = 600, vision: bool = True, prices=None, extra_body=None, base_url_env=None,
                 retries: int = 2, backoff: float = 2.0, max_tokens_key: str = "max_tokens"):
        super().__init__(timeout, retries, backoff)
        self.model, self.api_key_env = model, api_key_env
        self.base_url_env = base_url_env
        self._base_url = base_url.rstrip("/") if base_url else None
        if self._base_url is None and not base_url_env:
            raise ValueError("openai_compat needs base_url or base_url_env")
        self.vision, self.prices, self.extra_body = vision, prices, dict(extra_body or {})
        self.max_tokens_key = max_tokens_key

    @property
    def base_url(self) -> str:
        if self._base_url:
            return self._base_url
        return (os.environ.get(self.base_url_env) or "").rstrip("/")

    def build_body(self, req: ModelRequest) -> dict:
        msgs = [{"role": "system", "content": req.system}] if req.system else []
        for m in req.messages:
            msgs += self._messages(m)
        body = {"model": self.model, "messages": msgs, self.max_tokens_key: req.max_tokens}
        if req.temperature is not None:
            body["temperature"] = req.temperature
        if req.tools:
            body["tools"] = [{"type": "function", "function": {"name": t.name, "description": t.description,
                                                               "parameters": t.input_schema}} for t in req.tools]
        body.update(self.extra_body)
        return body

    def complete(self, req: ModelRequest) -> ModelResponse:
        key = self._key()
        if not key:
            return _fail(self, f"environment variable {self.api_key_env} not set")
        base = self.base_url
        if not base:
            return _fail(self, f"environment variable {self.base_url_env} (base URL) not set")
        try:
            body = self.build_body(req)
        except OSError as e:
            return _fail(self, f"image not readable: {e.filename}")
        out, err, dt = self._call(f"{base}/chat/completions", body, {"authorization": f"Bearer {key}"}, key,
                                  check=_openai_problem)
        if err is not None:
            return _fail(self, err, dt)
        ch = out["choices"][0]
        msg = ch["message"]
        text = msg.get("content") or ""
        if isinstance(text, list):                  # some proxies return content parts
            text = "".join(p.get("text", "") for p in text if isinstance(p, dict))
        calls = [_openai_call(tc, k) for k, tc in enumerate(msg.get("tool_calls") or [], 1)]
        u = out.get("usage") or {}
        usage = {"input_tokens": int(u.get("prompt_tokens") or u.get("input_tokens") or 0),
                 "output_tokens": int(u.get("completion_tokens") or u.get("output_tokens") or 0),
                 "cache_read": int((u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0),
                 "cache_write": 0, "turns": 1}
        stop = ch.get("finish_reason") or ""
        resp = ModelResponse(text, self.provider, self.model, usage=usage,
                             cost_usd=price(self.model, usage, self.prices), latency_s=dt,
                             raw={"finish_reason": stop, "id": out.get("id")}, tool_calls=calls, stop_reason=stop)
        return _finish(resp, req)

    def _content(self, text: str, images, parts=None):
        """Message content: ordered parts in their order (empty text parts left out), else text then images; a
        text-only model gets the text and a note that images were left out."""
        if images and self.vision:
            if parts:
                return [{"type": "text", "text": v} if k == "text" else _openai_image(v) for k, v in parts
                        if k == "image" or v]
            return [{"type": "text", "text": text}] + [_openai_image(p) for p in images]
        return text + ("\n[images omitted: text-only model]" if images else "")

    def _messages(self, m) -> list:
        """One Message as chat messages. An assistant tool turn carries its tool_calls; each tool result becomes a
        'tool' message, and their images (with the turn's own text and images) follow in ONE user message, since a
        'tool' message holds text only."""
        if not (m.tool_calls or m.tool_results):
            return [{"role": m.role, "content": self._content(m.text, m.images, m.parts)}]
        if m.role == "assistant":
            return [{"role": "assistant", "content": m.text or None,
                     "tool_calls": [{"id": c.id, "type": "function",
                                     "function": {"name": c.name, "arguments": _openai_args(c.input)}}
                                    for c in m.tool_calls]}]
        out = [{"role": "tool", "tool_call_id": r.call_id,
                "content": ("[tool error] " if r.is_error else "") + r.content} for r in m.tool_results]
        imgs = [p for r in m.tool_results for p in r.images] + list(m.images)
        if m.text or imgs:
            out.append({"role": "user",
                        "content": self._content(m.text or "Images returned by the tool calls above.", imgs)})
        return out


def _openai_image(img) -> dict:
    mt, d = _b64(img)
    return {"type": "image_url", "image_url": {"url": f"data:{mt};base64,{d}"}}


def _openai_args(inp: dict) -> str:
    """Tool-call input as the 'arguments' JSON string; a call whose arguments did not parse goes back verbatim."""
    if set(inp) == {"_raw"} and isinstance(inp["_raw"], str):
        return inp["_raw"]
    return json.dumps(inp)


def _openai_call(tc: dict, k: int) -> ToolCall:
    """choices[0].message.tool_calls[k-1] -> ToolCall; arguments that are not a JSON object -> {"_raw": text}."""
    fn = tc.get("function") or {}
    args = fn.get("arguments")
    if isinstance(args, dict):
        inp = args
    elif not args:
        inp = {}
    else:
        try:
            v = json.loads(args)
        except (json.JSONDecodeError, TypeError):
            v = None
        inp = v if isinstance(v, dict) else {"_raw": str(args)}
    return ToolCall(tc.get("id") or f"call_{k}", fn.get("name") or "", inp)


# ------------------------------------------------------------------------------------------------ scripted
def _is_tool_reply(reply) -> bool:
    return isinstance(reply, dict) and isinstance(reply.get("tool_calls"), list) and \
        set(reply) <= {"text", "tool_calls", "stop_reason"}


class ScriptedClient(ModelClient):
    """Deterministic replies from a list (consumed in order) or from a function of the request: tests, dry runs and
    rule-based stand-ins. A reply may be
      * a string (the reply text),
      * {"text": str, "tool_calls": [{"name", "input"?, "id"?}], "stop_reason"?} - tool calls; a missing id becomes
        "call_<n>", n counting this client's tool calls,
      * {"error": str} alone - a failed call,
      * any other value - sent as its JSON text.
    When the list runs out the client answers `default` ("{}")."""
    provider = "scripted"

    def __init__(self, replies=None, fn=None, model: str = "scripted", default="{}"):
        self.replies, self.fn, self.model, self.default = list(replies or []), fn, model, default
        self.calls = []
        self.n_tool_calls = 0

    def complete(self, req: ModelRequest) -> ModelResponse:
        self.calls.append(req)
        if self.fn is not None:
            reply = self.fn(req)
        elif self.replies:
            reply = self.replies.pop(0)
        else:
            reply = self.default
        if isinstance(reply, dict) and set(reply) == {"error"}:
            return _fail(self, str(reply["error"]))
        calls, stop = [], ""
        if _is_tool_reply(reply):
            for c in reply["tool_calls"]:
                self.n_tool_calls += 1
                calls.append(ToolCall(str(c.get("id") or f"call_{self.n_tool_calls}"), c["name"],
                                      dict(c.get("input") or {})))
            stop = reply.get("stop_reason") or ("tool_use" if calls else "end_turn")
            text = reply.get("text") or ""
        elif isinstance(reply, str):
            text = reply
        else:
            text = json.dumps(reply)
        usage = {"input_tokens": 0, "output_tokens": 0, "cache_read": 0, "cache_write": 0, "turns": 1}
        return _finish(ModelResponse(text, self.provider, self.model, usage=usage, cost_usd=0.0, tool_calls=calls,
                                     stop_reason=stop), req)


__all__ = ["ClaudeCodeClient", "AnthropicClient", "OpenAICompatClient", "ScriptedClient", "PRICES", "price",
           "run_process", "terminate_all", "CC_DENIED", "RETRY_CODES"]
