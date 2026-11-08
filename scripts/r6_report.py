"""Round 6: aggregate evaluation records into tables (markdown + JSON).

  python scripts/r6_report.py --eval RUN1/eval.jsonl [RUN2/eval.jsonl ...] --out results/r6/report
         [--base rules] [--arms rules,plan_loop,...] [--split test]

Tables: per arm overall; by dataset / category / complexity; paired comparison of every arm against --base on the
pairs both completed (wins/ties/losses on DF with a 0.01 tie band, mean difference, circuit bootstrap 95% CI, exact
Wilcoxon signed-rank p), electrical success counted on ALL pairs (failures stay in the denominator); selection
analysis (delivered DF vs best-available version DF vs first version DF); cost per arm.
"""
from __future__ import annotations

import argparse
import json
import math
import random
from collections import defaultdict
from pathlib import Path

METRICS = ("DF", "DF_pos", "tau_x_inv", "tau_y", "pair_recall", "port_side", "house_score", "errors", "warnings",
           "crossings", "bends", "labels", "model_cost_usd", "model_calls", "wall_s")


def load(paths):
    recs = []
    for p in paths:
        for ln in Path(p).read_text(encoding="utf-8").splitlines():
            if ln.strip():
                recs.append(json.loads(ln))
    return recs


def mean(xs):
    xs = [x for x in xs if isinstance(x, (int, float)) and not (isinstance(x, float) and math.isnan(x))]
    return sum(xs) / len(xs) if xs else None


def fmt(v, d=3):
    if v is None:
        return "-"
    if isinstance(v, float):
        return f"{v:.{d}f}"
    return str(v)


def boot_ci(diffs, n=4000, seed=0):
    if not diffs:
        return None, None
    rnd = random.Random(seed)
    ms = sorted(sum(rnd.choice(diffs) for _ in diffs) / len(diffs) for _ in range(n))
    return ms[int(0.025 * n)], ms[int(0.975 * n) - 1]


def wilcoxon_p(diffs):
    d = [x for x in diffs if abs(x) > 1e-12]
    if not d:
        return None
    try:
        from scipy.stats import wilcoxon
        return float(wilcoxon(d, alternative="two-sided", method="exact" if len(d) <= 25 else "approx").pvalue)
    except Exception:  # noqa: BLE001
        return None


def summarize(rows):
    n = len(rows)
    ok = sum(bool(r.get("electrical_ok")) for r in rows)
    out = {"n": n, "electrical_ok": ok, "success_rate": ok / n if n else None}
    for m in METRICS:
        out[m] = mean([r.get(m) for r in rows if r.get("electrical_ok") or m in ("model_cost_usd", "model_calls",
                                                                                    "wall_s")])
    out["n_with_DF"] = sum(r.get("DF") is not None for r in rows)
    return out


def table(title, groups, arms, cols=("n", "success_rate", "DF", "DF_pos", "house_score", "crossings", "bends",
                                     "errors", "warnings", "labels", "model_cost_usd", "wall_s")):
    L = [f"### {title}", "", "| group | arm | " + " | ".join(cols) + " |", "|" + "---|" * (len(cols) + 2)]
    for g in sorted(groups):
        for a in arms:
            rows = groups[g].get(a, [])
            if not rows:
                continue
            s = summarize(rows)
            L.append(f"| {g} | {a} | " + " | ".join(fmt(s.get(c), 3 if c not in ("n",) else 0) for c in cols) + " |")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--base", default="rules")
    ap.add_argument("--arms", default="")
    ap.add_argument("--split", default="")
    a = ap.parse_args()
    recs = load(a.eval)
    if a.split:
        recs = [r for r in recs if r.get("split") == a.split]
    arms = a.arms.split(",") if a.arms else sorted({r["arm"] for r in recs})
    by = defaultdict(lambda: defaultdict(list))
    for r in recs:
        by[r["arm"]][r["pair"]].append(r)
    pairs = sorted({r["pair"] for r in recs})
    one = {arm: {p: rs[-1] for p, rs in by[arm].items()} for arm in arms}
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    L = [f"# Round-6 results ({len(pairs)} pairs{', split ' + a.split if a.split else ''})", ""]
    allg = {"all": {arm: list(one[arm].values()) for arm in arms}}
    L.append(table("Overall", allg, arms))
    for key in ("dataset", "complexity", "category"):
        g = defaultdict(lambda: defaultdict(list))
        for arm in arms:
            for r in one[arm].values():
                g[r.get(key) or "?"][arm].append(r)
        L.append(table(f"By {key}", g, arms))
    # paired comparisons against the base arm
    L += [f"### Paired comparison against `{a.base}` (DF; tie band 0.01; pairs where both are electrically exact and "
          "have a reference score)", "", "| arm | n | wins | ties | losses | mean dDF | 95% CI | Wilcoxon p | "
          "success (arm / base, all pairs) |", "|---|---|---|---|---|---|---|---|---|"]
    paired = {}
    base = one.get(a.base, {})
    for arm in arms:
        if arm == a.base:
            continue
        diffs, w, t, l_ = [], 0, 0, 0
        for p, r in one[arm].items():
            b = base.get(p)
            if not b or r.get("DF") is None or b.get("DF") is None or not (r.get("electrical_ok") and b.get("electrical_ok")):
                continue
            d = r["DF"] - b["DF"]
            diffs.append(d)
            w += d > 0.01
            l_ += d < -0.01
            t += abs(d) <= 0.01
        lo, hi = boot_ci(diffs)
        pval = wilcoxon_p(diffs)
        common = [p for p in one[arm] if p in base]
        sa = sum(bool(one[arm][p].get("electrical_ok")) for p in common)
        sb = sum(bool(base[p].get("electrical_ok")) for p in common)
        paired[arm] = {"n": len(diffs), "wins": w, "ties": t, "losses": l_, "mean": mean(diffs), "ci": [lo, hi],
                       "p": pval, "success": [sa, sb, len(common)]}
        L.append(f"| {arm} | {len(diffs)} | {w} | {t} | {l_} | {fmt(mean(diffs))} | [{fmt(lo)}, {fmt(hi)}] | "
                 f"{fmt(pval)} | {sa}/{sb} of {len(common)} |")
    L.append("")
    # selection analysis
    L += ["### Selection analysis (flat designs with a reference: DF of the delivered version vs the best and the "
          "first electrically exact version)", "", "| arm | n | delivered | best available | first | "
          "delivered = best | regret (best - delivered) |", "|---|---|---|---|---|---|---|"]
    sel = {}
    for arm in arms:
        rs = [r for r in one[arm].values() if r.get("oracle_DF") is not None and r.get("DF") is not None]
        if not rs:
            continue
        eq = sum(abs(r["oracle_DF"] - r["DF"]) <= 1e-6 for r in rs)
        reg = mean([r["oracle_DF"] - r["DF"] for r in rs])
        sel[arm] = {"n": len(rs), "delivered": mean([r["DF"] for r in rs]), "oracle": mean([r["oracle_DF"] for r in rs]),
                    "first": mean([r.get("first_DF") for r in rs]), "eq": eq, "regret": reg}
        L.append(f"| {arm} | {len(rs)} | {fmt(sel[arm]['delivered'])} | {fmt(sel[arm]['oracle'])} | "
                 f"{fmt(sel[arm]['first'])} | {eq} | {fmt(reg)} |")
    L.append("")
    # failures kept visible
    L += ["### Electrical failures (kept in every denominator)", ""]
    for arm in arms:
        bad = sorted(p for p, r in one[arm].items() if not r.get("electrical_ok"))
        if bad:
            L.append(f"- {arm}: {len(bad)} - " + ", ".join(bad))
    out.with_suffix(".md").write_text("\n".join(L) + "\n", encoding="utf-8")
    js = {"arms": arms, "pairs": pairs, "overall": {arm: summarize(list(one[arm].values())) for arm in arms},
          "paired_vs_base": paired, "selection": sel, "base": a.base}
    out.with_suffix(".json").write_text(json.dumps(js, indent=1, default=str), encoding="utf-8")
    print("\n".join(L[:40]))


if __name__ == "__main__":
    main()
