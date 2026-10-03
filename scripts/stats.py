"""Paired statistics between methods on a results.jsonl (per-circuit pairing).

  python scripts/stats.py runs/A_ag_main/results.jsonl --ref agent_vis --others rules,rules_bon,weave,elk,direct \
      --metrics crossings,bends,wirelength_per_dev,area_per_dev --by-tier

Reports, for each (ref vs other, metric): n pairs, median difference, ref-better / worse / tie counts, Wilcoxon
signed-rank p-value (two-sided, zero-differences dropped), and exactness rates. Only circuits where BOTH methods are
exact (bulk-agnostic) are paired for readability metrics, so readability is never credited to a wrong drawing.
"""
import argparse
import json
from collections import defaultdict
from statistics import median

from scipy.stats import wilcoxon


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("results")
    ap.add_argument("--ref", required=True)
    ap.add_argument("--others", required=True)
    ap.add_argument("--metrics", default="crossings,bends,wirelength_per_dev,area_per_dev")
    ap.add_argument("--model", default=None, help="restrict LLM methods to this model")
    ap.add_argument("--by-tier", action="store_true")
    ap.add_argument("--json-out", default=None)
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(a.results)]
    rows = [r for r in rows if "error" not in r and (a.model is None or r.get("model") in ("-", a.model))]
    by = defaultdict(dict)
    for r in rows:
        by[r["id"]][r["method"]] = r
    out = []
    tiers = sorted({r["tier"] for r in rows}) + ["ALL"] if a.by_tier else ["ALL"]
    for other in a.others.split(","):
        for tier in tiers:
            ids = [i for i, d in by.items() if a.ref in d and other in d and (tier == "ALL" or d[a.ref]["tier"] == tier)]
            if not ids:
                continue
            ex_ref = sum(bool(by[i][a.ref].get("exact_nobulk")) for i in ids) / len(ids)
            ex_oth = sum(bool(by[i][other].get("exact_nobulk")) for i in ids) / len(ids)
            both = [i for i in ids if by[i][a.ref].get("exact_nobulk") and by[i][other].get("exact_nobulk")]
            for m in a.metrics.split(","):
                diffs = [by[i][a.ref][m] - by[i][other][m] for i in both
                         if by[i][a.ref].get(m) is not None and by[i][other].get(m) is not None]
                better = sum(d < 0 for d in diffs)
                worse = sum(d > 0 for d in diffs)
                nz = [d for d in diffs if d != 0]
                p = wilcoxon(nz).pvalue if len(nz) >= 6 else float("nan")
                rec = {"ref": a.ref, "other": other, "tier": tier, "metric": m, "n_circuits": len(ids),
                       "exact_ref": ex_ref, "exact_other": ex_oth, "n_paired": len(diffs),
                       "median_diff": median(diffs) if diffs else float("nan"),
                       "ref_better": better, "ref_worse": worse, "ties": len(diffs) - better - worse, "p_wilcoxon": p}
                out.append(rec)
                print(f"{a.ref} vs {other:10s} {tier:9s} {m:20s} n={len(diffs):3d} exact {ex_ref:.0%}/{ex_oth:.0%} "
                      f"med.diff={rec['median_diff']:+.2f} better/worse/tie={better}/{worse}/{rec['ties']} p={p:.2g}")
    if a.json_out:
        json.dump(out, open(a.json_out, "w"), indent=1)


if __name__ == "__main__":
    main()
