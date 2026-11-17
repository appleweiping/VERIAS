"""Pre-register the test subset for model-in-the-loop arms BEFORE any test result is read.

Rule (fixed 2026-11-17, before any run): within each (source, complexity) stratum of the test split take
ceil(25% of the stratum) pairs, at least min(stratum, 8), ordered by sha256(id); then top up every circuit type
that has fewer than 10 selected pairs (if available) in the same order. Deterministic and blind to results.
Deterministic arms (engine variants, rule-based baselines) run on the full test split.
"""
import hashlib
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def key(i):
    return hashlib.sha256(i.encode()).hexdigest()


def main():
    man = json.loads((ROOT / "data/r7_bench/manifest.json").read_text())
    test = [r for r in man["pairs"] if r["split"] == "test"]
    by = defaultdict(list)
    for r in test:
        by[(r["source"], r["complexity"])].append(r)
    sel = set()
    for k, rs in by.items():
        rs.sort(key=lambda r: key(r["id"]))
        n = max(min(len(rs), 8), math.ceil(0.25 * len(rs)))
        sel.update(r["id"] for r in rs[:n])
    bytype = defaultdict(list)
    for r in sorted(test, key=lambda r: key(r["id"])):
        bytype[r["type"]].append(r)
    for t, rs in bytype.items():
        have = sum(1 for r in rs if r["id"] in sel)
        for r in rs:
            if have >= 10:
                break
            if r["id"] not in sel:
                sel.add(r["id"])
                have += 1
    out = {"rule": __doc__.strip(), "test_llm": sorted(sel), "n_test_llm": len(sel), "n_test": len(test)}
    (ROOT / "data/r7_bench/TEST_SUBSETS.json").write_text(json.dumps(out, indent=1))
    print(len(sel), "of", len(test))


if __name__ == "__main__":
    sys.exit(main())
