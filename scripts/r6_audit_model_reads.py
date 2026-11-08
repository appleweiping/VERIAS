"""Round 6: audit every Claude Code session the framework started (claude -p runs in a temporary working directory
n2s_cc_*; Claude Code keeps their transcripts under ~/.claude/projects/-tmp-n2s-cc-*): list every tool call and flag
any file the model opened outside its own request directory (e.g. a benchmark reference drawing or annotation).

  python scripts/r6_audit_model_reads.py [--out results/r6/model_read_audit.json]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
from collections import Counter
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.expanduser("~/.claude/projects"))
    ap.add_argument("--out", default="results/r6/model_read_audit.json")
    a = ap.parse_args()
    tools, reads, flagged, n = Counter(), Counter(), [], 0
    for f in glob.glob(os.path.join(a.root, "-tmp-n2s-cc-*", "*.jsonl")):
        n += 1
        cwd = None
        for ln in open(f, errors="replace"):
            try:
                e = json.loads(ln)
            except ValueError:
                continue
            cwd = cwd or e.get("cwd")
            content = (e.get("message") or {}).get("content")
            for c in content if isinstance(content, list) else []:
                if not (isinstance(c, dict) and c.get("type") == "tool_use"):
                    continue
                tools[c.get("name")] += 1
                inp = c.get("input") or {}
                path = str(inp.get("file_path") or inp.get("path") or "")
                inside = bool(cwd) and (path.startswith(cwd) or (not path and c.get("name") == "Glob"))
                reads["inside" if inside else "outside"] += 1
                if not inside or "r6_bench" in path or "reference" in path:
                    flagged.append({"session": f, "tool": c.get("name"), "input": inp})
    rep = {"sessions": n, "tool_uses": dict(tools), "inside_request_dir": reads["inside"],
           "outside_request_dir": reads["outside"], "flagged": flagged}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(rep, indent=1))
    print(json.dumps({k: v for k, v in rep.items() if k != "flagged"}), "flagged:", len(flagged))


if __name__ == "__main__":
    main()
