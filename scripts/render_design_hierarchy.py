#!/usr/bin/env python3
"""Render and verify explicit cell/instance pages without changing flat benchmarks."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from n2s.design_hierarchy import parse_design
from n2s.hierarchy_render import page_svg, render_hierarchy, verify_hierarchy_drawio


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--top")
    ap.add_argument("--dialect", default="hspice")
    ap.add_argument("--time-limit", type=float, default=1.0)
    ap.add_argument("--max-pages", type=int, default=64)
    args = ap.parse_args()
    source = args.source.resolve()
    design = parse_design(source.read_text(encoding="utf-8"), source.stem, top=args.top,
                          dialect=args.dialect, file=str(source), base_dir=str(source.parent))
    bundle = render_hierarchy(design, time_limit=args.time_limit, max_pages=args.max_pages)
    document = bundle.write(args.out)
    for page in bundle.pages.values():
        (args.out / (page.key + ".svg")).write_text(page_svg(page), encoding="utf-8")
    report = verify_hierarchy_drawio(design, document.read_text(encoding="utf-8"))
    (args.out / "verification.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(json.dumps({"document": str(document), "stats": design.stats(), "pages": len(bundle.pages),
                      "verified": report["verified"], "composed_output_verified": report["composed_output_verified"],
                      "visible_full": report["visible_full"], "issues": report["issues"],
                      "failed_pages": {k: r["issues"] for k, r in report["pages"].items() if not r["verified"]}},
                     indent=2))
    return 0 if report["verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
