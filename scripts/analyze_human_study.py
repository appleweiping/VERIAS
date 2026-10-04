"""Analyze returned human-study answers (human_study/responses/*.json) against the key and the VLM judges.

  python scripts/analyze_human_study.py --key human_study/study_key.json --responses human_study/responses \
      --evals ../runs/A3_test/evals.jsonl,../runs/A3_align/evals.jsonl

Reports per comparison: win/tie/loss of ANCHOR with a Wilson 95% CI on the decisive win rate; Krippendorff's alpha
(nominal, ours/tie/baseline) across raters; and Cohen's kappa between each VLM judge and the human majority per pair.
"""
import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path


def wilson(k, n, z=1.96):
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def kripp_alpha_nominal(units):
    """units: list of lists of category labels (one list per rated item, >= 2 ratings to count)."""
    pairs = Counter()
    n = 0
    for vals in units:
        m = len(vals)
        if m < 2:
            continue
        for i, a in enumerate(vals):
            for j, b in enumerate(vals):
                if i != j:
                    pairs[(a, b)] += 1 / (m - 1)
        n += m
    if n == 0:
        return float("nan")
    tot = Counter()
    for (a, b), w in pairs.items():
        tot[a] += w
    do = sum(w for (a, b), w in pairs.items() if a != b) / n
    de = sum(tot[a] * tot[b] for a in tot for b in tot if a != b) / (n * (n - 1))
    return 1 - do / de if de else float("nan")


def kappa(x, y):
    n = len(x)
    if n == 0:
        return float("nan")
    po = sum(a == b for a, b in zip(x, y)) / n
    cats = set(x) | set(y)
    pe = sum((x.count(c) / n) * (y.count(c) / n) for c in cats)
    return (po - pe) / (1 - pe) if pe < 1 else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", default="human_study/study_key.json")
    ap.add_argument("--responses", default="human_study/responses")
    ap.add_argument("--evals", default="")
    a = ap.parse_args()
    key = json.loads(Path(a.key).read_text())
    votes = defaultdict(list)            # pair id -> ['ours'|'tie'|'base']
    raters = []
    for f in sorted(Path(a.responses).glob("*.json")):
        r = json.loads(f.read_text())
        raters.append((r.get("alias"), r.get("experience")))
        for ans in r["answers"]:
            pick = ans["preferred"]
            votes[ans["pair"]].append("tie" if pick == "tie" else ("ours" if pick == "x" else "base"))
    print(f"{len(raters)} raters: {Counter(e for _, e in raters)}")
    by_cmp = defaultdict(Counter)
    for pid, vs in votes.items():
        for v in vs:
            by_cmp[key[pid]["y"]][v] += 1
    for cmp_, c in sorted(by_cmp.items()):
        w, t, l = c["ours"], c["tie"], c["base"]
        lo, hi = wilson(w, w + l)
        print(f"ANCHOR vs {cmp_:11s}: win {w} tie {t} loss {l}; decisive win rate {w / max(1, w + l):.2f} [{lo:.2f}, {hi:.2f}]")
    print(f"Krippendorff alpha (nominal): {kripp_alpha_nominal(list(votes.values())):.3f}")
    if a.evals:
        judge = defaultdict(dict)
        for p in a.evals.split(","):
            for line in Path(p).read_text().splitlines():
                e = json.loads(line)
                if e["key"][0] == "pref":
                    judge[e["judge"]][(e["id"], e["pair"].split(">")[1])] = "ours" if e["score"] > 0.5 else "base" if e["score"] < 0.5 else "tie"
        for j, d in judge.items():
            xs, ys = [], []
            for pid, vs in votes.items():
                k = (key[pid]["circuit"], key[pid]["y"])
                if k in d and vs:
                    xs.append(Counter(vs).most_common(1)[0][0])
                    ys.append(d[k])
            print(f"kappa(human majority, {j}) = {kappa(xs, ys):.3f} over {len(xs)} pairs")


if __name__ == "__main__":
    main()
