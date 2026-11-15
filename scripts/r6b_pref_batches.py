"""Round 6b: blind pairwise-preference batches (scripts/workflows/r6b_pref_audit.js) - our delivered drawing vs one
external baseline's, next to the official drawing and the netlist. The judge sees two drawings named X and Y only:
the PNGs are copied to anonymous names outside the run tree (the run path names the method), each pair is shown to
two judges with X/Y swapped, and the key (which of X/Y is which method) stays in a separate file the judges never get.

  python scripts/r6b_pref_batches.py --run runs/r6b_final --a plan_loop --b direct_loop --split test \
         --img /tmp/.../pref_img --out results/r6b/pref/batches.json --key results/r6b/pref/key.json [--per-batch 6]

Only pairs where BOTH drawings are electrically exact are judged (a failed drawing is a loss in DF_all already).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _delivered(arm_dir: Path):
    """(png, electrical_ok) of an arm's delivered drawing (hierarchical: the top cell's)."""
    if (arm_dir / "design.json").exists():
        d = json.loads((arm_dir / "design.json").read_text(encoding="utf-8"))
        sd = arm_dir / "cells" / d["top"]
        ok = bool(d.get("electrical_ok"))
    else:
        sd, ok = arm_dir, None
    sj = sd / "session.json"
    if not sj.exists():
        return None, False
    s = json.loads(sj.read_text(encoding="utf-8"))
    if ok is None:
        ok = bool(s.get("electrical_ok"))
    sel = s.get("selected")
    if sel is None:
        return None, False
    v = {x["idx"]: x for x in s["versions"]}[sel]
    p = sd / "steps" / Path(v["sch"]).parent.name / "drawing.png"
    return (p if p.exists() else None), ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--a", default="plan_loop")
    ap.add_argument("--b", default="direct_loop")
    ap.add_argument("--split", default="test")
    ap.add_argument("--bench", default=str(ROOT / "data" / "r6_bench"))
    ap.add_argument("--img", required=True, help="directory for the anonymous PNG copies (outside the run tree)")
    ap.add_argument("--per-batch", type=int, default=6)
    ap.add_argument("--b-runs", default="", help="comma list of runs searched in order for arm b (default: --run)")
    ap.add_argument("--a-label", default="", help="name of a in the key (default: arm a)")
    ap.add_argument("--b-label", default="", help="name of b in the key (default: arm b)")
    ap.add_argument("--ids", default="", help="only these pairs (comma list)")
    ap.add_argument("--splits", default="", help="comma list of splits (default: --split)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--key", required=True)
    a = ap.parse_args()
    run, bench, img = Path(a.run), Path(a.bench), Path(a.img)
    man = json.loads((bench / "manifest.json").read_text(encoding="utf-8"))
    pairs = man["pairs"] if isinstance(man, dict) else man
    items, key, skipped = [], {}, []
    splits = set(a.splits.split(",")) if a.splits else {a.split}
    ids = set(a.ids.split(",")) if a.ids else None
    b_runs = [Path(x) for x in a.b_runs.split(",") if x] or [run]
    la, lb = a.a_label or a.a, a.b_label or a.b
    for p in pairs:
        pid = p["pair_id"]
        if p.get("split") not in splits or (ids is not None and pid not in ids):
            continue
        ref = bench / pid / "reference.png"
        pa, oka = _delivered(run / pid / a.a)
        pb, okb = None, False
        for br in b_runs:
            pb, okb = _delivered(br / pid / a.b)
            if pb is not None:
                break
        if not (ref.exists() and pa and pb and oka and okb):
            skipped.append({"pair": pid, "a_exact": bool(oka), "b_exact": bool(okb)})
            continue
        # deterministic orientation per pair; judge 2 sees it swapped
        a_is_x = int(hashlib.sha256(pid.encode()).hexdigest(), 16) % 2 == 0
        d = img / pid
        d.mkdir(parents=True, exist_ok=True)
        # file names that do not say which method drew them (a hash of pair and method)
        fa = d / (hashlib.sha256(f"n2s-pref:{pid}:{la}".encode()).hexdigest()[:10] + ".png")
        fb = d / (hashlib.sha256(f"n2s-pref:{pid}:{lb}".encode()).hexdigest()[:10] + ".png")
        shutil.copy(pa, fa)
        shutil.copy(pb, fb)
        x1, y1 = (fa, fb) if a_is_x else (fb, fa)
        items.append({"pair": pid, "netlist": str(bench / pid / "input.sp"), "official": str(ref),
                      "judge1": {"X": str(x1), "Y": str(y1)}, "judge2": {"X": str(y1), "Y": str(x1)},
                      "category": p.get("category"), "complexity": p.get("complexity"), "dataset": p.get("dataset")})
        key[pid] = {"judge1": {"X": la if a_is_x else lb, "Y": lb if a_is_x else la},
                    "judge2": {"X": lb if a_is_x else la, "Y": la if a_is_x else lb}}
    n = a.per_batch
    batches = [items[i:i + n] for i in range(0, len(items), n)]
    # the judge-facing batches carry no method names and no orientation key
    out = {"comparison": "X vs Y (two generated drawings of the same circuit)", "n_pairs": len(items),
           "batches": [[{k: it[k] for k in ("pair", "netlist", "official", "judge1", "judge2")} for it in b]
                       for b in batches]}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    Path(a.key).write_text(json.dumps({"a": la, "b": lb, "run": str(run), "key": key, "skipped": skipped,
                                       "meta": {it["pair"]: {k: it[k] for k in ("category", "complexity", "dataset")}
                                                for it in items}}, indent=1), encoding="utf-8")
    print(f"{len(items)} pairs in {len(batches)} batches; {len(skipped)} skipped (a drawing not exact or missing)")


if __name__ == "__main__":
    main()
