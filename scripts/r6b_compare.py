"""Round 6b: paired comparisons of named arm pairs (attribution): wins/ties/losses on a metric (tie band), mean
difference with a circuit bootstrap 95% CI, on the pairs both arms delivered electrically exact; exactness counted on
all pairs. Input: scripts/r6_evaluate.py records (or r6b_metrics records).

  python scripts/r6b_compare.py --eval results/r6b/m2/eval_dev.jsonl --out results/r6b/m2/compare [--metric DF]
"""
from __future__ import annotations

import argparse
import json
import random
import statistics as st
from pathlib import Path

PAIRS = [
    ("plan_loop", "plan", "the review loop (feedback on the saved drawing) over the first plan"),
    ("plan_loop_ops", "plan_loop", "edit operations offered in the loop (vs whole-plan revisions; M6 onward)"),
    ("plan_loop", "plan_bo4", "feedback vs the same number of independent model samples"),
    ("plan_bo4_ex", "plan_bo4", "exemplars (designers' arrangements of dev circuits of the same kind), four samples"),
    ("plan_loop_ex", "plan_loop", "exemplars, review loop"),
    ("plan_bo4_judge", "plan_bo4", "the model picks among the samples from their pictures vs the house score"),
    ("plan_bo2_loop2", "plan_bo4", "two samples + two review rounds vs four samples (same four model calls)"),
    ("plan_bo2_loop2", "plan_loop", "two samples before the review vs one (loop budget minus one round)"),
    ("plan_bo4", "rules_redraw", "four model plans vs the rule arrangement, both through the plan path"),
    ("plan", "rules_redraw", "the model's floor plan vs the rule arrangement through the same plan path"),
    ("plan_loop", "plan_loop_noimg", "the picture of the saved drawing"),
    ("plan_loop", "plan_loop_norules", "the house rules"),
    ("plan_loop", "plan_loop_nobrief", "the analysis brief"),
    ("plan_loop", "plan_loop_housesel", "structure-preserving delivery vs house score"),
    ("plan_loop", "plan_loop_last", "delivery rule vs the last version"),
    ("plan", "rules", "the model's floor plan vs the rule-based search"),
    ("rules_x2", "rules", "twice the search budget"),
    ("rules_redraw", "rules", "redrawing the rule draft through the plan path"),
    ("rules_fix", "rules_redraw", "deterministic house-rule repair"),
    ("review", "rules_redraw", "model review of the rule drawing"),
    ("plan_loop", "rules", "ours vs the rule-based engine"),
    ("plan_loop", "direct_loop", "ours vs the model drawing every wire itself (with loop)"),
    ("direct_loop", "direct", "the loop for the direct-drawing baseline"),
    ("plan_loop", "elk", "ours vs generic layered drawing"),
    # round 6b (M7): the components toward the official drawing and the external baselines
    ("plan_loop", "plan_loop_nolabelpol", "the designer label convention (anonymous internal nodes wired)"),
    ("plan_loop", "plan_loop_plainimg", "findings marked on the picture vs the plain picture"),
    ("plan_loop_plainimg", "plan_loop_noimg", "the plain picture vs no picture"),
    ("plan_loop_ex", "plan_bo4_ex", "review loop vs four samples, both with exemplars"),
    ("plan_loop", "eeschematic", "ours vs EEschematic (ISCAS 2026)"),
    ("plan_loop_ex", "eeschematic", "ours (exemplars, loop) vs EEschematic"),
    ("plan_bo4_ex", "eeschematic", "ours (exemplars, four samples) vs EEschematic"),
    ("plan_loop_ex", "direct_loop", "ours (exemplars, loop) vs the model drawing every wire itself (loop)"),
    ("plan_bo4_ex", "direct_loop", "ours (exemplars, four samples) vs direct drawing with loop"),
    ("plan_loop_ex", "elk", "ours (exemplars, loop) vs generic layered drawing"),
    ("eeschematic", "direct_loop", "EEschematic vs direct drawing with loop"),
]


LOWER_BETTER = {"warnings", "warnings_common", "crossings", "errors", "bends", "labels", "area_per_device",
                "model_cost_usd", "wall_s", "house_score", "n_port_edge_miss"}


def load(path):
    out = {}
    for ln in Path(path).read_text(encoding="utf-8").splitlines():
        if ln.strip():
            r = json.loads(ln)
            out[(r["pair"], r["arm"])] = r
    return out


def boot(d, n=4000, seed=6):
    rnd = random.Random(seed)
    m = [st.mean(rnd.choices(d, k=len(d))) for _ in range(n)]
    m.sort()
    return m[int(0.025 * n)], m[int(0.975 * n) - 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--metric", default="DF")
    ap.add_argument("--tie", type=float, default=0.01)
    a = ap.parse_args()
    R = load(a.eval)
    pairs = sorted({p for p, _ in R})
    rows = []
    for x, y, what in PAIRS:
        have = [p for p in pairs if (p, x) in R and (p, y) in R]
        if not have:
            continue
        ex = {arm: sum(bool(R[(p, arm)].get("electrical_ok")) for p in have) for arm in (x, y)}
        both = [p for p in have if R[(p, x)].get("electrical_ok") and R[(p, y)].get("electrical_ok")
                and R[(p, x)].get(a.metric) is not None and R[(p, y)].get(a.metric) is not None]
        d = [R[(p, x)][a.metric] - R[(p, y)][a.metric] for p in both]
        row = {"a": x, "b": y, "what": what, "n_pairs": len(have), "exact_a": ex[x], "exact_b": ex[y], "n": len(both)}
        if d:
            lo, hi = boot(d)
            sign = -1 if a.metric in LOWER_BETTER else 1     # wins = A better than B (round-6b review: was inverted)
            row.update(mean_a=round(st.mean(R[(p, x)][a.metric] for p in both), 4),
                       mean_b=round(st.mean(R[(p, y)][a.metric] for p in both), 4), diff=round(st.mean(d), 4),
                       ci=[round(lo, 4), round(hi, 4)], wins=sum(sign * v > a.tie for v in d),
                       ties=sum(abs(v) <= a.tie for v in d), losses=sum(sign * v < -a.tie for v in d))
            for k in ("warnings", "crossings", "model_cost_usd"):
                va = [R[(p, x)].get(k) for p in both if R[(p, x)].get(k) is not None]
                vb = [R[(p, y)].get(k) for p in both if R[(p, y)].get(k) is not None]
                if va and vb:
                    row[f"{k}_a"], row[f"{k}_b"] = round(st.mean(va), 3), round(st.mean(vb), 3)
        rows.append(row)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    L = [f"# Paired comparisons ({a.metric}; exact on both; tie band {a.tie})", "",
         "| A vs B | what | exact A/B (of n) | n | mean A | mean B | diff [95% CI] | W/T/L | warnings A/B | crossings A/B |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if "diff" not in r:
            L.append(f"| {r['a']} vs {r['b']} | {r['what']} | {r['exact_a']}/{r['exact_b']} ({r['n_pairs']}) | 0 | | | | | | |")
            continue
        L.append(f"| {r['a']} vs {r['b']} | {r['what']} | {r['exact_a']}/{r['exact_b']} ({r['n_pairs']}) | {r['n']} | "
                 f"{r['mean_a']} | {r['mean_b']} | {r['diff']:+} [{r['ci'][0]:+}, {r['ci'][1]:+}] | "
                 f"{r['wins']}/{r['ties']}/{r['losses']} | {r.get('warnings_a', '')}/{r.get('warnings_b', '')} | "
                 f"{r.get('crossings_a', '')}/{r.get('crossings_b', '')} |")
    out.with_suffix(".md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
