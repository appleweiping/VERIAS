"""Offline component check on the merged engine (round 8; no model calls): candidate B (realisation), B' (mirror
post-pass) and R4 (internal nets wired), re-staged from saved drafts by scripts/r7/mirror_offline.py.

Paired over the pairs of a mirror_offline run: DF-X v2 (and pair_recall, label_f1) with a 95% bootstrap CI (2,000
resamples, seed 0), wins / losses, Wilcoxon p; readability with the pre-registered non-inferiority margins
(EXPERIMENT_PROTOCOL: upper CI end of crossings <= +0.5 and bends <= +2.0 per drawing, lower CI end of util >= -0.02).

Usage: python3 scripts/r8/components_offline.py runs/r8_offline/noctx/mirror_offline.jsonl > results/r8/components_offline.md
"""
import json
import random
import statistics as S
import sys

from scipy.stats import wilcoxon

MARGINS = {"crossings": ("upper", 0.5), "bends": ("upper", 2.0), "util": ("lower", -0.02)}
CMP = (("A", "B", "realisation: the draft's intent drawn by the engine"), ("B", "Bm", "B': mirror post-pass"),
       ("B", "B4", "R4: internal nets wired"), ("B", "Bm4", "B' + R4"), ("Bm", "Bm4", "R4 on top of B'"))


def ci(d):
    random.seed(0)
    bs = sorted(S.mean(random.choices(d, k=len(d))) for _ in range(2000))
    return bs[50], bs[1949]


def main(path):
    rows = [json.loads(x) for x in open(path)]

    def g(r, v, k):
        return (r["variants"].get(v) or {}).get(k)

    print(f"# Components on the merged engine, offline ({len(rows)} pairs of {path})\n")
    print("| comparison | metric | n | mean | 95% CI | W/L | Wilcoxon p | non-inferior |")
    print("|---|---|---|---|---|---|---|---|")
    for a, b, what in CMP:
        for k in ("v2", "pair_recall", "label_f1", "crossings", "bends", "util"):
            d = [(g(r, b, k) or 0) - (g(r, a, k) or 0) for r in rows if g(r, a, k) is not None and g(r, b, k) is not None]
            if not d:
                continue
            lo, hi = ci(d)
            nz = [x for x in d if abs(x) > 1e-9]
            p = wilcoxon(nz).pvalue if len(nz) > 1 else 1.0
            ni = ""
            if k in MARGINS:
                side, m = MARGINS[k]
                ni = "yes" if (hi <= m if side == "upper" else lo >= m) else "NO"
            print(f"| {a} -> {b} ({what}) | {'DF-X v2' if k == 'v2' else k} | {len(d)} | {S.mean(d):+.4f} | "
                  f"[{lo:+.4f}, {hi:+.4f}] | {sum(x > 1e-9 for x in d)}/{sum(x < -1e-9 for x in d)} | {p:.3g} | {ni} |")


if __name__ == "__main__":
    main(sys.argv[1])
