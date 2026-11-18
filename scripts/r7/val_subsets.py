"""Pre-register the val go/no-go subset BEFORE any val run (fixed 2026-11-18; val split metadata only).

  val60   20 val pairs per complexity tier (simple, medium, complex), from the population the test subset is drawn
          from (reference "exact": gallery redraws; the test split has no other kind), picked round-robin over circuit
          types (types in name order, each ordered by sha256(id)), so every type with pairs in a tier is covered before
          any type gets a second pair - the same rule as dev_confirm90's extension (scripts/r7/dev_subsets.py).

Used for: the go/no-go of each accepted change, the cross-type regression check, and the val confirmation of the
dev-tuned constants (EXPERIMENT_PROTOCOL.md). Deterministic arms may also run on the whole val split.
"""
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PER_TIER = 20


def key(i):
    return hashlib.sha256(i.encode()).hexdigest()


def pick(pool):
    """Round-robin over types (name order), each type's pairs in sha256(id) order, until PER_TIER pairs."""
    by = defaultdict(list)
    for r in sorted(pool, key=lambda r: key(r["id"])):
        by[r["type"]].append(r)
    types = sorted(by)
    out, depth = [], 0
    while len(out) < PER_TIER and any(len(by[t]) > depth for t in types):
        for t in types:
            if len(out) >= PER_TIER:
                break
            if len(by[t]) > depth:
                out.append(by[t][depth]["id"])
        depth += 1
    return out


def main():
    man = json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]
    pool = [r for r in man if r["split"] == "val" and r["reference"] == "exact"]
    meta = {r["id"]: r for r in pool}
    sel = []
    for tier in ("simple", "medium", "complex"):
        sel += pick([r for r in pool if r["complexity"] == tier])
    out = {"rule": __doc__.strip(), "val60": sel, "n_val60": len(sel),
           "by_tier": dict(Counter(meta[i]["complexity"] for i in sel)),
           "by_source": dict(sorted(Counter(meta[i]["source"] for i in sel).items())),
           "by_type": dict(sorted(Counter(meta[i]["type"] for i in sel).items())),
           "hierarchical": sum(1 for i in sel if meta[i].get("hierarchical"))}
    (ROOT / "data/r7_bench/VAL_SUBSETS.json").write_text(json.dumps(out, indent=1) + "\n")
    print(len(sel), out["by_tier"], out["by_source"], out["by_type"], "hier", out["hierarchical"])


if __name__ == "__main__":
    sys.exit(main())
