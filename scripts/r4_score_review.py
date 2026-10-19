"""Round 4 / E4 (v)-(vi): score the Reviewer phase (scripts/r4_run_review.py).

Per job: designer fidelity of base / review / random / more (ALIGN-Ref circuits) and designer cost (all circuits),
the number of unique candidates the Reviewer added (matched in the controls), Reviewer calls and tokens.
Per-circuit means over seeds; paired comparisons review vs random, review vs more, review vs base.
Writes <run>/review_scores.csv and <run>/review_summary.json.

usage: python scripts/r4_score_review.py --run RUN [--split all]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from n2s.designer_fidelity import DEV, TEST, layout_from_drawio, load_reference, reference_paths, score  # noqa: E402

VARIANTS = ("base", "review", "random", "more")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--split", default="all", choices=("dev", "test", "all"))
    ap.add_argument("--refs", default=str(ROOT / "data/raw/align_reference_schematics/annotations"))
    a = ap.parse_args()
    refs = {c: load_reference(p) for c, p in reference_paths(a.refs, a.split).items()}
    rows = []
    for jd in sorted(p for p in Path(a.run).iterdir() if (p / "row.json").exists()):
        r = json.loads((jd / "row.json").read_text(encoding="utf-8"))
        cid = r["cid"].removeprefix("al_")
        rec = {"circuit": cid, "seed": r["seed"], "n_review": r["review_log"]["n_evals"],
               "calls": r["review_log"]["calls"], "tok_in": r["review_log"]["usage"]["in"],
               "tok_out": r["review_log"]["usage"]["out"]}
        for v in VARIANTS:
            rec[f"DCO_{v}"] = r["results"][v]["DCO"]
            rec[f"verified_{v}"] = r["results"][v]["verified"]
            if cid in refs and (jd / f"{v}.drawio").exists():
                rec[f"DF_{v}"] = score(layout_from_drawio(jd / f"{v}.drawio"), refs[cid]).get("DF")
        rows.append(rec)
    keys = sorted({k for r in rows for k in r})
    with open(Path(a.run) / "review_scores.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)

    def pc(key):
        acc = {}
        for r in rows:
            if r.get(key) is not None:
                acc.setdefault(r["circuit"], []).append(r[key])
        return {c: sum(v) / len(v) for c, v in acc.items()}
    out = {"n_jobs": len(rows), "reviewer_calls": sum(r["calls"] for r in rows),
           "tokens_in": sum(r["tok_in"] for r in rows), "tokens_out": sum(r["tok_out"] for r in rows),
           "mean_new_candidates": sum(r["n_review"] for r in rows) / max(1, len(rows)),
           "verified_all": all(r[f"verified_{v}"] for r in rows for v in VARIANTS)}
    for metric in ("DF", "DCO"):
        m = {v: pc(f"{metric}_{v}") for v in VARIANTS}
        for split, names in (("DEV", DEV), ("TEST", TEST), ("ALL", DEV + TEST), ("all12", None)):
            for v in VARIANTS:
                vals = [x for c, x in m[v].items() if names is None or c in names]
                out[f"{metric}_{split}_{v}"] = sum(vals) / len(vals) if vals else None
        for other in ("random", "more", "base"):
            d = [m["review"][c] - m[other][c] for c in m["review"] if c in m[other]]
            better = (lambda x: x > 0.005) if metric == "DF" else (lambda x: x < -0.005)
            worse = (lambda x: x < -0.005) if metric == "DF" else (lambda x: x > 0.005)
            out[f"{metric}_review_minus_{other}"] = {"n": len(d), "mean": sum(d) / len(d) if d else None,
                                                     "wins": sum(map(better, d)), "losses": sum(map(worse, d))}
    (Path(a.run) / "review_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
