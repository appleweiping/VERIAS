"""Round 6b: batches for the visual-audit workflow (scripts/workflows/r6b_visual_audit.js): per pair the BEFORE and
AFTER drawings (delivered version; hierarchical designs: the top cell), the official drawing and the netlist.

  python scripts/r6b_audit_batches.py --before runs/r6_dev_final:plan_loop --after runs/r6b_dev/m2:plan_loop \
         --split dev --out results/r6b/audit/m2/batches.json [--per-batch 6]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def delivered_png(arm_dir: Path):
    if (arm_dir / "design.json").exists():
        d = json.loads((arm_dir / "design.json").read_text(encoding="utf-8"))
        sd = arm_dir / "cells" / d["top"]
    else:
        sd = arm_dir
    sj = sd / "session.json"
    if not sj.exists():
        return None
    s = json.loads(sj.read_text(encoding="utf-8"))
    sel = s.get("selected")
    if sel is None:
        return None
    v = {x["idx"]: x for x in s["versions"]}[sel]
    p = sd / "steps" / Path(v["sch"]).parent.name / "drawing.png"
    return p if p.exists() else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", required=True, help="RUN:ARM")
    ap.add_argument("--after", required=True, help="RUN:ARM")
    ap.add_argument("--split", default="dev")
    ap.add_argument("--ids", default="")
    ap.add_argument("--per-batch", type=int, default=6)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    man = json.loads((ROOT / "data/r6_bench/manifest.json").read_text(encoding="utf-8"))
    pairs = man["pairs"] if isinstance(man, dict) else man
    want = set(a.ids.split(",")) if a.ids else None
    (br, ba), (ar, aa) = a.before.split(":"), a.after.split(":")
    items, missing = [], []
    for p in pairs:
        pid = p["pair_id"]
        if (want is not None and pid not in want) or (want is None and p.get("split") != a.split):
            continue
        b, af = delivered_png(ROOT / br / pid / ba), delivered_png(ROOT / ar / pid / aa)
        ref = ROOT / "data/r6_bench" / pid / "reference.png"
        if b is None or af is None or not ref.exists():
            missing.append(pid)
            continue
        items.append({"pair": pid, "dataset": p.get("dataset"), "category": p.get("category"),
                      "complexity": p.get("complexity"), "n_devices": p.get("n_devices_flat"),
                      "before": str(b.relative_to(ROOT)), "after": str(af.relative_to(ROOT)),
                      "official": str(ref.relative_to(ROOT)),
                      "netlist": str((ROOT / "data/r6_bench" / pid / "input.sp").relative_to(ROOT))})
    items.sort(key=lambda x: ({"complex": 0, "medium": 1, "simple": 2}.get(x["complexity"], 3), x["pair"]))
    batches = [items[i:i + a.per_batch] for i in range(0, len(items), a.per_batch)]
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(batches, indent=1), encoding="utf-8")
    print(f"{len(items)} pairs in {len(batches)} batches -> {out}" + (f"; missing {missing}" if missing else ""))


if __name__ == "__main__":
    main()
