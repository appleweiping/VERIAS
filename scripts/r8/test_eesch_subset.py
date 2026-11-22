"""Pre-register the test subset for EEschematic (fixed 2026-11-22, before any test result is read; uses manifest
metadata only).

Rule: from TEST_SUBSETS.json:test_ablation, 10 pairs per complexity tier (simple / medium / complex). Within a tier
the pairs are grouped by circuit type, each group ordered by sha256(id), and picked round-robin over the types (types
in name order) until 10, as test_ablation itself. The list is stored in run order: the tiers interleaved (simple,
medium, complex, simple, ...), each tier in its pick order. EEschematic costs about 71 calls and 182k output tokens
per pair on dev_probe30 (results in refine-logs/round7/BASELINES.md), so it runs last; if the budget ends first, the
reported subset is the longest completed prefix of this order, and at least the first 15 pairs (5 per tier).
Deterministic and blind to results.
"""
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PER_TIER = 10
TIERS = ("simple", "medium", "complex")


def key(i):
    return hashlib.sha256(i.encode()).hexdigest()


def main():
    man = {r["id"]: r for r in json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]}
    path = ROOT / "data/r7_bench/TEST_SUBSETS.json"
    subsets = json.loads(path.read_text())
    if "test_eesch" in subsets:
        print("test_eesch already registered:", len(subsets["test_eesch"]))
        return 0
    pool = [man[i] for i in subsets["test_ablation"]]
    assert all(r["split"] == "test" for r in pool)
    per_tier = {}
    for tier in TIERS:
        groups = defaultdict(list)
        for r in pool:
            if r["complexity"] == tier:
                groups[r["type"]].append(r["id"])
        queues = [sorted(groups[t], key=key) for t in sorted(groups)]
        picked = []
        while len(picked) < PER_TIER and any(queues):
            for q in queues:
                if q and len(picked) < PER_TIER:
                    picked.append(q.pop(0))
        per_tier[tier] = picked
    order = [per_tier[t][k] for k in range(PER_TIER) for t in TIERS if k < len(per_tier[t])]
    subsets["test_eesch"] = order
    subsets["n_test_eesch"] = len(order)
    subsets["rule_eesch"] = __doc__.strip()
    path.write_text(json.dumps(subsets, indent=1))
    print(len(order), "pairs", {t: len(v) for t, v in per_tier.items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
