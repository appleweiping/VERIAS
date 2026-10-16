"""Inspect explicit hierarchy and verify each scope/expansion level without an LLM or a layout run."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from n2s.design_hierarchy import parse_design, verify_view


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--top")
    p.add_argument("--dialect", default="hspice")
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    design = parse_design(args.source.read_text(), args.source.stem, top=args.top, dialect=args.dialect,
                          file=str(args.source), base_dir=args.source.parent)
    report = design.to_dict()
    report["source"] = str(args.source)
    report["source_sha256"] = hashlib.sha256(args.source.read_bytes()).hexdigest()
    checks = []
    cases = [((), depth) for depth in range(report["stats"]["max_instance_depth"] + 1)]
    cases += [(path, 0) for path in design.instances if path]
    for path, depth in cases:
        view = design.view(path, depth=depth)
        verdict = verify_view(view)
        checks.append({"instance_path": list(path), "depth": depth, "elements": len(view.circuit.devices),
                       "opaque_instances": len(view.visible_instances), "verified": verdict.verified,
                       "exact_attr": verdict.exact_attr, "issues": [i.code for i in verdict.issues]})
    report["checks"] = checks
    report["all_expansions_verified"] = all(c["verified"] for c in checks)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({**report["stats"], "checks": len(checks),
                      "all_expansions_verified": report["all_expansions_verified"]}, indent=2))
    return 0 if report["all_expansions_verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
