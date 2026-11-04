"""Prepare strict ALIGN inputs without editing originals or Claude recipe metadata."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from n2s.align_inputs import prepare_all


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", type=Path, default=ROOT / "data/align_pairs")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--metadata", type=Path, default=ROOT / "data/align_pairs/strict_inputs.json")
    parser.add_argument("--context-dir", type=Path, help="Pinned official OTA parameter context, with sources.json")
    parser.add_argument("--original-manifest", type=Path,
                        help="Optional archived manifest, e.g. data/align_pairs/manifest_r5.json for original-39 replay")
    args = parser.parse_args()
    result = prepare_all(args.pairs, args.output, context_dir=args.context_dir,
                         manifest_path=args.original_manifest)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "manifest.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    args.metadata.parent.mkdir(parents=True, exist_ok=True)
    args.metadata.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"summary": result["summary"], "metadata": str(args.metadata),
                      "unexpected_failures": result["unexpected_failures"]}))
    return bool(result["unexpected_failures"])


if __name__ == "__main__":
    raise SystemExit(main())
