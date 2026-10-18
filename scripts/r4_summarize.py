"""Round 4: aggregate designer-fidelity results of several runs into paper tables.

Config (JSON): {"reference": "<label>", "arms": [{"label", "run", "arm_suffix", "seeds": [0, 100]}, ...]}
`arm_suffix` matches the end of the `arm` column of <run>/analysis/jobs.csv (written by r4_analyze_pools.py --split all).
Per arm: per-circuit DF (mean over seeds), DEV / TEST / ALL means, verified and fully-visible rates of the selected
drawings, mean J and bends. Paired comparison of every arm with the reference arm on per-circuit means (seeds averaged
first: seeds of one circuit are not independent): mean difference, circuit-bootstrap 95% CI (10,000 resamples, seed 0),
Wilcoxon signed-rank p (exact, two-sided), wins/ties/losses (|d| <= 0.005 is a tie).
Writes <out>.json and <out>.md.

usage: python scripts/r4_summarize.py --config CFG.json --out results/round4_eval/summary
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from n2s.designer_fidelity import DEV, TEST  # noqa: E402


def load(arm):
    run = Path(arm["run"])
    jobs = list(csv.DictReader(open(run / "analysis" / "jobs.csv", encoding="utf-8")))
    cands = list(csv.DictReader(open(run / "analysis" / "candidates.csv", encoding="utf-8")))
    sel = {(c["cid"], c["arm"], c["seed"]): c for c in cands if c["selected"] == "True"}
    seeds = {str(s) for s in arm.get("seeds", [0, 100])}
    out = []
    for j in jobs:
        if not j["arm"].endswith(arm["arm_suffix"]) or j["seed"] not in seeds:
            continue
        s = sel.get((j["cid"], j["arm"], j["seed"]), {})
        f = lambda k: float(s[k]) if s.get(k) not in (None, "", "None") else None  # noqa: E731
        out.append({"cid": j["cid"].removeprefix("al_"), "seed": int(j["seed"]),
                    "DF": float(j["sel_DF"]) if j.get("sel_DF") else None,
                    "verified": s.get("verified") == "True", "visible": s.get("visible_full") == "True",
                    "J": f("J"), "B": f("B")})
    return out


def per_circuit(rows, key="DF"):
    acc = {}
    for r in rows:
        if r.get(key) is not None:
            acc.setdefault(r["cid"], []).append(r[key])
    return {c: sum(v) / len(v) for c, v in acc.items()}


def mean(v):
    v = list(v)
    return sum(v) / len(v) if v else None


def wilcoxon(d):
    try:
        from scipy.stats import wilcoxon as w
        nz = [x for x in d if abs(x) > 1e-12]
        return float(w(nz).pvalue) if len(nz) >= 2 else None
    except Exception:  # noqa: BLE001
        return None


def boot_ci(d, n=10000, seed=0):
    if not d:
        return (None, None)
    rng = random.Random(seed)
    ms = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(n))
    return (ms[int(0.025 * n)], ms[int(0.975 * n) - 1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    data = {arm["label"]: load(arm) for arm in cfg["arms"]}
    ref = cfg.get("reference")
    res = {}
    for label, rows in data.items():
        pc = per_circuit(rows)
        r = {"n_jobs": len(rows), "per_circuit": pc,
             "DEV": mean(pc[c] for c in DEV if c in pc), "TEST": mean(pc[c] for c in TEST if c in pc),
             "ALL": mean(pc[c] for c in DEV + TEST if c in pc),
             "verified": mean(1.0 * x["verified"] for x in rows), "visible": mean(1.0 * x["visible"] for x in rows),
             "J": mean(x["J"] for x in rows if x["J"] is not None), "B": mean(x["B"] for x in rows if x["B"] is not None)}
        if ref and label != ref and ref in data:
            pr = per_circuit(data[ref])
            for split, names in (("DEV", DEV), ("TEST", TEST), ("ALL", DEV + TEST)):
                d = [pc[c] - pr[c] for c in names if c in pc and c in pr]
                r[f"vs_ref_{split}"] = {"n": len(d), "mean_diff": mean(d), "ci95": boot_ci(d), "wilcoxon_p": wilcoxon(d),
                                        "wins": sum(x > 0.005 for x in d), "ties": sum(abs(x) <= 0.005 for x in d),
                                        "losses": sum(x < -0.005 for x in d)}
        res[label] = r
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out + ".json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    fmt = lambda v: "-" if v is None else f"{v:.3f}"  # noqa: E731
    lines = ["| arm | DF DEV | DF TEST | DF ALL | verified | visible | J | bends | vs ref (ALL): mean diff [95% CI], W/T/L, p |",
             "|---|---|---|---|---|---|---|---|---|"]
    for label, r in res.items():
        v = r.get("vs_ref_ALL")
        cmp = "reference" if label == ref else (f"{fmt(v['mean_diff'])} [{fmt(v['ci95'][0])}, {fmt(v['ci95'][1])}], "
                                                f"{v['wins']}/{v['ties']}/{v['losses']}, p={fmt(v['wilcoxon_p'])}"
                                                if v else "-")
        lines.append(f"| {label} | {fmt(r['DEV'])} | {fmt(r['TEST'])} | {fmt(r['ALL'])} | {fmt(r['verified'])} | "
                     f"{fmt(r['visible'])} | {fmt(r['J'])} | {fmt(r['B'])} | {cmp} |")
    circuits = DEV + TEST
    lines += ["", "| arm | " + " | ".join(circuits) + " |", "|---|" + "---|" * len(circuits)]
    for label, r in res.items():
        lines.append(f"| {label} | " + " | ".join(fmt(r["per_circuit"].get(c)) for c in circuits) + " |")
    Path(a.out + ".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
