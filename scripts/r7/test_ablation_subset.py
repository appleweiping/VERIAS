"""Pre-register the test subset for the component ablations and matched-budget controls (fixed 2026-11-18, before
any test result is read; uses manifest metadata only).

Rule: from TEST_SUBSETS.json:test_llm, 50 pairs per complexity tier (simple / medium / complex). Within a tier the
pairs are grouped by circuit type, each group ordered by sha256(id), and picked round-robin over the types (types in
name order) until 50, so every type present in the tier is covered before any type gets a second pair. test_llm is
left unchanged. Deterministic and blind to results.
"""
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PER_TIER = 50


def key(i):
    return hashlib.sha256(i.encode()).hexdigest()


def main():
    man = {r["id"]: r for r in json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]}
    path = ROOT / "data/r7_bench/TEST_SUBSETS.json"
    subsets = json.loads(path.read_text())
    if "test_ablation" in subsets:
        print("test_ablation already registered:", len(subsets["test_ablation"]))
        return 0
    llm = [man[i] for i in subsets["test_llm"]]
    assert all(r["split"] == "test" for r in llm)
    sel = []
    for tier in ("simple", "medium", "complex"):
        groups = defaultdict(list)
        for r in llm:
            if r["complexity"] == tier:
                groups[r["type"]].append(r["id"])
        queues = [sorted(groups[t], key=key) for t in sorted(groups)]
        picked = []
        while len(picked) < PER_TIER and any(queues):
            for q in queues:
                if q and len(picked) < PER_TIER:
                    picked.append(q.pop(0))
        sel += picked
    subsets["test_ablation"] = sorted(sel)
    subsets["n_test_ablation"] = len(sel)
    subsets["rule_ablation"] = __doc__.strip()
    path.write_text(json.dumps(subsets, indent=1))
    print(len(sel), "pairs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
