"""Dev evaluation subsets (fixed 2026-11-18; dev split only, metadata only).

  dev_probe30     the 30-pair development probe (10 per complexity tier; the pairs of runs/r7/dev/llm_direct.jsonl,
                  chosen by run_direct.py's rule: exact references, per tier the first 10 by sha256(id)).
  dev_confirm90   the probe plus 60 more: per tier 20 further exact-reference dev pairs, picked round-robin over
                  circuit types (types in name order, each ordered by sha256(id)), so types the probe misses are
                  covered first. Method and ablation decisions are confirmed here.
  holdout_families  the topology families of dev_confirm90: anything fitted on dev official drawings for use in dev
                  evaluations (the learned prior; models/r7/layout_prior_devholdout.pkl) excludes these families, so a
                  dev evaluation never sees a model fitted on its own official drawing.
"""
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def key(i):
    return hashlib.sha256(i.encode()).hexdigest()


def main():
    man = json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]
    pool = [r for r in man if r["split"] == "dev" and r["reference"].startswith("exact")]
    probe = []
    for tier in ("simple", "medium", "complex"):
        probe += [r["id"] for r in sorted([r for r in pool if r["complexity"] == tier], key=lambda r: key(r["id"]))[:10]]
    have = set(probe)
    logged = ROOT / "runs/r7/dev/llm_direct.jsonl"
    if logged.exists():
        ran = {json.loads(l)["pair"] for l in logged.read_text().splitlines() if l.strip()}
        assert ran == have, f"probe rule does not reproduce the logged probe: {sorted(ran ^ have)}"
    confirm = list(probe)
    for tier in ("simple", "medium", "complex"):
        groups = defaultdict(list)
        for r in pool:
            if r["complexity"] == tier and r["id"] not in have:
                groups[r["type"]].append(r["id"])
        queues = [sorted(groups[t], key=key) for t in sorted(groups)]
        picked = []
        while len(picked) < 20 and any(queues):
            for q in queues:
                if q and len(picked) < 20:
                    picked.append(q.pop(0))
        confirm += picked
    fam = {r["id"]: r["family"] for r in man}
    out = {"rule": __doc__.strip(), "dev_probe30": sorted(probe), "dev_confirm90": sorted(confirm),
           "holdout_families": sorted({fam[i] for i in confirm})}
    (ROOT / "data/r7_bench/DEV_SUBSETS.json").write_text(json.dumps(out, indent=1))
    print(len(probe), len(confirm), len(out["holdout_families"]), "families")
    return 0


if __name__ == "__main__":
    sys.exit(main())
