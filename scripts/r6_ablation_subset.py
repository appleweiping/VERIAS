"""Round 6: the ablation subset of the test split - stratified by dataset x complexity with proportional allocation,
one pair per family where possible, deterministic (seeded hash order). Uses only the manifest (never results).

  python scripts/r6_ablation_subset.py [--n 31] [--seed 6] [--out refine-logs/round6/ablation_subset.txt]
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=31)
    ap.add_argument("--seed", type=int, default=6)
    ap.add_argument("--bench", default="data/r6_bench")
    ap.add_argument("--out", default="refine-logs/round6/ablation_subset.txt")
    a = ap.parse_args()
    pairs = [p for p in json.loads((Path(a.bench) / "manifest.json").read_text())["pairs"] if p["split"] == "test"]
    strata = defaultdict(list)
    for p in pairs:
        strata[(p["dataset"], p["complexity"])].append(p)
    total = len(pairs)
    # largest-remainder proportional allocation, at least one pair per stratum while the budget lasts
    quota = {k: a.n * len(v) / total for k, v in strata.items()}
    alloc = {k: max(1, int(q)) for k, q in quota.items()}
    while sum(alloc.values()) > a.n:
        k = max(alloc, key=lambda k: (alloc[k] - quota[k], alloc[k]))
        alloc[k] -= 1
    while sum(alloc.values()) < a.n:
        k = max(quota, key=lambda k: (quota[k] - alloc[k], len(strata[k])))
        alloc[k] += 1

    def order(p):
        return hashlib.sha256(f"{a.seed}:{p['pair_id']}".encode()).hexdigest()
    chosen = []
    for k in sorted(strata):
        cand = sorted(strata[k], key=order)
        fams, pick = set(), []
        for p in cand:                                  # first pass: one per family
            if len(pick) < alloc[k] and p.get("family_id") not in fams:
                pick.append(p)
                fams.add(p.get("family_id"))
        for p in cand:                                  # fill if a stratum has fewer families than its quota
            if len(pick) < alloc[k] and p not in pick:
                pick.append(p)
        chosen += pick
    ids = sorted(p["pair_id"] for p in chosen)
    Path(a.out).write_text(",".join(ids) + "\n")
    rep = {f"{k[0]}/{k[1]}": (alloc[k], len(strata[k])) for k in sorted(strata)}
    print(len(ids), "pairs ->", a.out)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
