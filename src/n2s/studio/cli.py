"""Command line of the studio (round 7): the workbench's tools as commands, over the same registry as the MCP
server and the drivers (n2s.studio.tools).

  python -m n2s.studio start --deck DECK --out DIR [--name N] [--budget N] [--max-calls M]   new job
  python -m n2s.studio tools [--json]                          the constant tool list with input schemas
  python -m n2s.studio <tool> --out DIR [--args JSON | --args-file F] [--<argument> VALUE ...] [--json]
        tools: brief house_rules propose exemplars draw_plan apply_ops edit_tcl show status finalize
        object / array arguments are JSON (e.g. --plan '{"label_nets": ["vb"]}', --ops '[{"op": "flip", ...}]');
        --plan-file / --ops-file / --script-file read them from a file
  python -m n2s.studio run --deck DECK --out DIR --arm ARM [--driver fixed|api|claude_code] [--model PROFILE]
        [--budget N] [--max-calls M] [--seed S] [--n-edits N] [--dry-run]
  python -m n2s.studio mcp --deck DECK --out DIR [--budget N]   the MCP server (stdio)
  python -m n2s.studio skill [--write]                          SKILL.md (generated from n2s/studio/prompts.py)
  python -m n2s.studio ledger --out DIR [--reference REF.json] [--scope all|lineage]
                                                                decisions of the job (all: also those of versions
                                                                not delivered) (+ 2x2 with a reference: evaluation
                                                                only, dev / val references)

A job directory keeps its versions on disk; every command re-opens it (no re-execution of earlier calls). The budget
given at `start` applies to all later commands of the job. Exit status 2 when the tool reports an error.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .tools import JOB_FILE, TOOL_DOCS, TOOL_NAMES, Budget, Workbench, open_job, tool_defs

FILE_ARGS = {"plan": "plan_file", "ops": "ops_file", "script": "script_file"}


def _budget_of(out: Path, a=None) -> Budget:
    b = Budget()
    p = out / JOB_FILE
    if p.exists():
        meta = json.loads(p.read_text(encoding="utf-8"))
        for k, v in (meta.get("budget") or {}).items():
            setattr(b, k, int(v))
    if a is not None:
        if getattr(a, "budget", None) is not None:
            b.max_actions = a.budget
        if getattr(a, "max_calls", None) is not None:
            b.max_calls = a.max_calls
    return b


def _print(o, as_json: bool) -> int:
    if as_json:
        print(json.dumps({"text": o.text, "images": [str(p) for p in o.images], "version": o.version,
                          "is_error": o.is_error, "data": o.data}, default=str, indent=1))
    else:
        print(o.text)
        for p in o.images:
            if str(p) not in o.text:
                print(f"picture: {p}")
    return 2 if o.is_error else 0


def _tool_parser(sub, name: str, desc: str, schema: dict):
    p = sub.add_parser(name, help=desc.split(". ")[0][:100], description=desc)
    p.add_argument("--out", required=True, help="job directory (created by start)")
    p.add_argument("--args", default=None, help="the tool's arguments as one JSON object")
    p.add_argument("--args-file", default=None, help="a JSON file with the tool's arguments")
    p.add_argument("--json", action="store_true", help="print the result as JSON")
    p.add_argument("--actor", default="cli", help="who is deciding (recorded for the decision ledger)")
    for prop, ps in (schema.get("properties") or {}).items():
        t = ps.get("type")
        flag = "--" + prop.replace("_", "-")
        if t == "integer":
            p.add_argument(flag, dest=f"a_{prop}", type=int)
        elif t == "boolean":
            p.add_argument(flag, dest=f"a_{prop}", choices=("true", "false"))
        elif t in ("object", "array"):
            p.add_argument(flag, dest=f"a_{prop}", help="JSON")
        else:
            p.add_argument(flag, dest=f"a_{prop}")
        if prop in FILE_ARGS:
            p.add_argument("--" + FILE_ARGS[prop].replace("_", "-"), dest=f"f_{prop}",
                           help=f"read {prop} from a file" + (" (JSON)" if prop != "script" else ""))
    return p


def _tool_args(a, schema: dict) -> dict:
    args: dict = {}
    if a.args_file:
        args.update(json.loads(Path(a.args_file).read_text(encoding="utf-8")))
    if a.args:
        args.update(json.loads(a.args))
    for prop, ps in (schema.get("properties") or {}).items():
        f = getattr(a, f"f_{prop}", None)
        if f:
            txt = Path(f).read_text(encoding="utf-8")
            if prop == "script":
                args[prop] = txt
            else:
                v = json.loads(txt)
                # a file may hold {"plan": {...}} / {"ops": [...]} or the bare value
                args[prop] = v[prop] if isinstance(v, dict) and prop in v and len(v) == 1 else v
        v = getattr(a, f"a_{prop}", None)
        if v is None:
            continue
        t = ps.get("type")
        if t in ("object", "array"):
            args[prop] = json.loads(v)
        elif t == "boolean":
            args[prop] = v == "true"
        else:
            args[prop] = v
    return args


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["mcp"]:                       # the MCP server parses its own options
        from .mcp_server import main as mcp_main

        return mcp_main(argv[1:])
    ap = argparse.ArgumentParser(prog="python -m n2s.studio", description="n2s studio: the engineer's workbench")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("start", help="create a job for a deck")
    p.add_argument("--deck", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--name")
    p.add_argument("--budget", type=int, help="drawing actions")
    p.add_argument("--max-calls", type=int)
    p.add_argument("--no-render", action="store_true")
    p = sub.add_parser("tools", help="the tool list with input schemas")
    p.add_argument("--json", action="store_true")
    for name, desc, schema, _ann in TOOL_DOCS:
        _tool_parser(sub, name, desc, schema)
    p = sub.add_parser("run", help="run a driver on a deck")
    p.add_argument("--deck", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--arm", default="prior")
    p.add_argument("--driver", default="fixed", choices=("fixed", "api", "claude_code"))
    p.add_argument("--model", default=None, help="n2s.model profile")
    p.add_argument("--budget", type=int)
    p.add_argument("--max-calls", type=int)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--n-edits", type=int, default=None)
    p.add_argument("--cache", default=None)
    p.add_argument("--dry-run", action="store_true", help="claude_code: print the command, run nothing")
    sub.add_parser("mcp", help="serve the tools over MCP (stdio): mcp --deck DECK --out DIR [--budget N] ...")
    p = sub.add_parser("skill", help="SKILL.md text")
    p.add_argument("--write", action="store_true")
    p = sub.add_parser("ledger", help="decision ledger of the delivered version")
    p.add_argument("--out", required=True)
    p.add_argument("--version", type=int, default=None)
    p.add_argument("--scope", default="all", choices=("all", "lineage"),
                   help="all (default): also the decisions of versions that were not delivered; lineage: only the "
                        "decisions in effect in the delivered version")
    p.add_argument("--reference", default=None, help="official drawing (Drawing JSON): evaluation only")
    a = ap.parse_args(argv)

    if a.cmd == "tools":
        from .tools import ops_help_text

        defs = tool_defs(ops_help_text())
        if a.json:
            print(json.dumps(defs, indent=1))
        else:
            for d in defs:
                print(f"{d['name']}: {d['description']}\n  input: {json.dumps(d['inputSchema'])}\n")
        return 0
    if a.cmd == "skill":
        from .prompts import skill_text, write_skill

        if a.write:
            print(f"written {write_skill()}")
        else:
            print(skill_text(), end="")
        return 0
    if a.cmd == "start":
        out = Path(a.out)
        if (out / JOB_FILE).exists():
            print(f"{out} already holds a job; use the tool commands on it or choose a new --out", file=sys.stderr)
            return 2
        s = open_job(out, a.deck, name=a.name, render=not a.no_render)
        meta = json.loads((out / JOB_FILE).read_text(encoding="utf-8"))
        meta["budget"] = _budget_of(out, a).to_dict()
        meta["render"] = not a.no_render
        (out / JOB_FILE).write_text(json.dumps(meta, indent=1), encoding="utf-8")
        print(f"job {s.name} in {out}: {len(s.circuit.devices)} devices; budget {meta['budget']}")
        print(f"next: python -m n2s.studio brief --out {out}")
        return 0
    if a.cmd == "run":
        return _run(a)
    if a.cmd == "ledger":
        return _ledger(a)
    if a.cmd in TOOL_NAMES:
        out = Path(a.out)
        if not (out / JOB_FILE).exists():
            print(f"{out} is not a studio job: python -m n2s.studio start --deck DECK --out {out}", file=sys.stderr)
            return 2
        meta = json.loads((out / JOB_FILE).read_text(encoding="utf-8"))
        s = open_job(out, render=meta.get("render", True))
        wb = Workbench(s, _budget_of(out), actor=a.actor, resume=True)
        schema = next(sc for n, _d, sc, _an in TOOL_DOCS if n == a.cmd)
        try:
            args = _tool_args(a, schema)
        except (ValueError, OSError) as e:
            print(f"bad arguments: {e}", file=sys.stderr)
            return 2
        return _print(wb.call(a.cmd, args), a.json)
    return 2


def _run(a) -> int:
    from .drivers import MODEL_ARMS, _parse_arm, run_agent_api, run_agent_claude_code, run_fixed

    out = Path(a.out)
    b = _budget_of(out, a)
    if a.driver == "claude_code":
        rec = run_agent_claude_code(a.deck, out, b, a.model or "claude-code-agent", dry_run=a.dry_run)
        if a.dry_run:
            print(json.dumps({"cmd": rec["cmd"], "mcp_config": rec["mcp_config"]}, indent=1))
            return 0
    else:
        if (out / JOB_FILE).exists():
            print(f"{out} already holds a job; drivers start from a new directory", file=sys.stderr)
            return 2
        s = open_job(out, a.deck)
        client = None
        if a.driver == "api" or _parse_arm(a.arm)[0] in MODEL_ARMS:
            from ..model import get_client

            client = get_client(a.model, cache_dir=a.cache, ledger=str(out / "model_ledger.jsonl"))
        if a.driver == "api":
            rec = run_agent_api(s, client, b)
        else:
            rec = run_fixed(s, client, a.arm, b, seed=a.seed, n_edits=a.n_edits)
    print(json.dumps({k: rec.get(k) for k in ("name", "arm", "driver", "selected", "sha", "deliverable",
                                              "budget_used", "usage", "fallbacks", "error", "wall_s")},
                     indent=1, default=str))
    return 0 if rec.get("deliverable") else 1


def _ledger(a) -> int:
    from ..drawing import Drawing
    from .ledger import evaluate_ledger, record_decisions

    out = Path(a.out)
    s = open_job(out)
    idx = a.version if a.version is not None else (s.final.idx if s.final is not None else None)
    if idx is None:
        print("no delivered version: give --version", file=sys.stderr)
        return 2
    dec = record_decisions(s, idx, scope=a.scope)
    if not a.reference:
        print(json.dumps(dec, indent=1, default=str))
        return 0
    ref = Drawing.from_json(Path(a.reference).read_text(encoding="utf-8"))
    res = evaluate_ledger(dec, s.drawing(idx), ref)
    print(json.dumps({k: res[k] for k in ("by_source", "by_actor", "overrides")}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
