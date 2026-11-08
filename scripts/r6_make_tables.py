"""Round 6: LaTeX tables and number macros for paper/r6 from the evaluation records (no number is typed by hand).

  python scripts/r6_make_tables.py --eval runs/r6_final/eval.jsonl --bench data/r6_bench --out paper/r6/tables
Writes numbers.tex (macros), main.tex (all arms on the test split), ablation.tex (subset), bytype.tex (category and
complexity), bench.tex (composition) and results/r6/summary.json (everything, for the deck and the README).
"""
from __future__ import annotations

import argparse
import json
import math
import random
from collections import defaultdict
from pathlib import Path

NAMES = {"elk": "ELK layered drawing", "direct": "Claude direct (one shot)", "direct_loop": "Claude direct + loop",
         "rules": "Rules: designer search (R4)", "rules_x2": "Rules, $2\\times$ search budget",
         "rules_fix": "Rules + rule-based repair", "review": "Rules + Claude review",
         "rules_redraw": "Rules, redrawn via plan path",
         "plan": "Claude floor plan", "plan_loop": "Claude plan + loop (ours)",
         "plan_loop_housesel": "\\quad house-score selection", "plan_loop_last": "\\quad last version",
         "plan_loop_noimg": "\\quad w/o picture", "plan_loop_norules": "\\quad w/o house rules",
         "plan_loop_nobrief": "\\quad w/o analysis brief", "plan_loop_tcl": "\\quad + editor scripts"}
SHORT = {"elk": "ELK", "rules": "Rules", "rules_fix": "+Fix", "review": "+Rev.", "plan": "Plan", "plan_loop": "Ours",
         "direct_loop": "Direct"}
MAIN = ["elk", "direct_loop", "rules", "rules_x2", "rules_redraw", "rules_fix", "review", "plan", "plan_loop"]
ABL = ["plan_loop", "plan", "plan_loop_housesel", "plan_loop_last", "plan_loop_noimg", "plan_loop_norules",
       "plan_loop_nobrief", "plan_loop_tcl", "direct", "direct_loop"]


def mean(xs):
    xs = [x for x in xs if isinstance(x, (int, float)) and not math.isnan(x)]
    return sum(xs) / len(xs) if xs else None


def f(v, d=2, pct=False):
    if v is None:
        return "--"
    if pct:
        return f"{100 * v:.0f}\\%"
    return f"{v:.{d}f}"


def macro(name, v):
    return f"\\newcommand{{\\{name}}}{{{v}}}"


def boot(diffs, n=4000, seed=0):
    if not diffs:
        return None, None
    r = random.Random(seed)
    ms = sorted(sum(r.choice(diffs) for _ in diffs) / len(diffs) for _ in range(n))
    return ms[int(0.025 * n)], ms[int(0.975 * n) - 1]


def wil(diffs):
    d = [x for x in diffs if abs(x) > 1e-12]
    if len(d) < 2:
        return None
    from scipy.stats import wilcoxon
    return float(wilcoxon(d).pvalue)


def summ(rows):
    n = len(rows)
    ok = [r for r in rows if r.get("electrical_ok")]
    return {"n": n, "ok": len(ok), "sr": len(ok) / n if n else None,
            "DF": mean([r.get("DF") for r in ok]), "DFpos": mean([r.get("DF_pos") for r in ok]),
            "port": mean([r.get("port_side") for r in ok]), "pair": mean([r.get("pair_recall") for r in ok]),
            "err": mean([r.get("errors") for r in ok]), "warn": mean([r.get("warnings") for r in ok]),
            "X": mean([r.get("crossings") for r in ok]), "B": mean([r.get("bends") for r in ok]),
            "lab": mean([r.get("labels") for r in ok]), "cost": mean([r.get("model_cost_usd") for r in rows]),
            "calls": mean([r.get("model_calls") for r in rows]),
            # standalone-equivalent wall time (a replayed model call counts with its original latency)
            "wall": mean([r.get("wall_equiv_s", r.get("wall_s")) for r in rows if not r.get("missing")]),
            "missing": sum(bool(r.get("missing")) for r in rows),
            "nDF": sum(r.get("DF") is not None for r in ok)}


FAMILY = {}          # pair -> family id (set in main from the manifest)


def paired(one, a, b, key="DF"):
    d, fam = [], {}
    for p, r in one.get(a, {}).items():
        s = one.get(b, {}).get(p)
        if s and r.get("electrical_ok") and s.get("electrical_ok") and r.get(key) is not None and s.get(key) is not None:
            d.append(r[key] - s[key])
            fam.setdefault(FAMILY.get(p, p), []).append(r[key] - s[key])
    lo, hi = boot(d)
    # family-clustered view: same-circuit pairs (one family) are averaged first, then families are the samples
    fd = [sum(v) / len(v) for v in fam.values()]
    flo, fhi = boot(fd)
    return {"n": len(d), "mean": mean(d), "lo": lo, "hi": hi, "p": wil(d), "w": sum(x > 0.01 for x in d),
            "t": sum(abs(x) <= 0.01 for x in d), "l": sum(x < -0.01 for x in d),
            "n_fam": len(fd), "fam_mean": mean(fd), "fam_lo": flo, "fam_hi": fhi, "fam_p": wil(fd)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval", nargs="+", required=True)
    ap.add_argument("--bench", default="data/r6_bench")
    ap.add_argument("--out", default="paper/r6/tables")
    ap.add_argument("--subset", default="refine-logs/round6/ablation_subset.txt")
    ap.add_argument("--summary", default="results/r6/summary.json")
    ap.add_argument("--fidelity", default="results/r6/fidelity_audit.json", help="scripts/r6_fidelity_audit.py")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    man = json.loads((Path(a.bench) / "manifest.json").read_text())
    FAMILY.update({p["pair_id"]: p.get("family_id") or p["pair_id"] for p in man["pairs"]})
    recs = [json.loads(l) for fn in a.eval for l in Path(fn).read_text().splitlines() if l.strip()]
    recs = [r for r in recs if r.get("split") == "test"]
    one = defaultdict(dict)
    for r in recs:
        one[r["arm"]][r["pair"]] = r
    test = [p["pair_id"] for p in man["pairs"] if p["split"] == "test"]
    sub = set(Path(a.subset).read_text().strip().split(",")) if Path(a.subset).exists() else set()
    M = []
    # ---- benchmark composition
    pr = man["pairs"]
    cnt = lambda **kw: sum(all(p.get(k) == v for k, v in kw.items()) for p in pr)  # noqa: E731
    M += [macro("BenchN", len(pr)), macro("BenchAlign", cnt(dataset="align")), macro("BenchAG", cnt(dataset="analoggenie")),
          macro("BenchIn", cnt(dataset="image2net")), macro("BenchAMS", cnt(dataset="amsbench_topology")),
          macro("BenchSimple", cnt(complexity="simple")), macro("BenchMedium", cnt(complexity="medium")),
          macro("BenchComplex", cnt(complexity="complex")), macro("BenchDev", cnt(split="dev")),
          macro("BenchTest", cnt(split="test"))]
    # ---- main table (all test pairs; failures stay in the success denominator)
    S = {}
    rows = ["\\begin{tabular}{lrrrrrrrr}", "\\toprule",
            "Arm & succ. & DF & ports & pairs & err. & warn. & cross. & \\$/circ. \\\\", "\\midrule"]
    for arm in MAIN:
        if arm not in one:
            continue
        rs = [one[arm][p] for p in test if p in one[arm]]
        s = summ(rs)
        S[arm] = s
        bold = arm == "plan_loop"
        cells = [NAMES[arm], f"{s['ok']}/{s['n']}", f(s["DF"]), f(s["port"]), f(s["pair"]), f(s["err"]),
                 f(s["warn"], 1), f(s["X"], 1), f(s["cost"]) if s["cost"] else "0"]
        if bold:
            cells = [f"\\textbf{{{c}}}" for c in cells]
        rows.append(" & ".join(cells) + " \\\\")
        if arm in ("elk", "direct_loop", "review"):
            rows.append("\\addlinespace[1pt]")
    rows += ["\\bottomrule", "\\end{tabular}"]
    (out / "main.tex").write_text("\n".join(rows) + "\n")
    for arm in MAIN:                        # every macro exists even before an arm has run (draft builds)
        S.setdefault(arm, None)
    for arm, s in list(S.items()):
        tag = arm.replace("_", "").replace("x2", "two")
        if s is None:
            M += [macro(f"{k}{tag}", "--") for k in ("SR", "DF", "Cost", "Wall", "Err", "Warn", "Calls")]
            del S[arm]
            continue
        M += [macro(f"SR{tag}", f"{s['ok']}/{s['n']}"), macro(f"DF{tag}", f(s["DF"])), macro(f"Cost{tag}", f(s["cost"])),
              macro(f"Wall{tag}", f(s["wall"], 0)), macro(f"Err{tag}", f(s["err"])), macro(f"Warn{tag}", f(s["warn"], 1)),
              macro(f"Calls{tag}", f(s["calls"], 1))]
    # ---- paired comparisons
    P = {}
    for a1, b1 in [("rules_redraw", "rules"), ("rules_fix", "rules_redraw"), ("review", "rules_redraw"),
                   ("plan_loop", "rules"), ("plan", "rules"), ("plan_loop", "plan"), ("rules_x2", "rules"),
                   ("rules_fix", "rules"), ("review", "rules"), ("plan_loop", "direct_loop"), ("direct_loop", "rules"),
                   ("plan_loop", "plan_loop_housesel"), ("plan_loop", "elk")]:
        if not (a1 in one and b1 in one):
            tag = (a1 + "vs" + b1).replace("_", "").replace("x2", "two")
            M += [macro(f"{k}{tag}", "--") for k in ("D", "CI", "P", "WTL", "N", "FD", "FCI", "FP", "FN")]
            continue
        if True:
            P[f"{a1}-{b1}"] = paired(one, a1, b1)
            q = P[f"{a1}-{b1}"]
            tag = (a1 + "vs" + b1).replace("_", "").replace("x2", "two")
            M += [macro(f"D{tag}", f(q["mean"], 3)), macro(f"CI{tag}", f"[{f(q['lo'], 3)}, {f(q['hi'], 3)}]"),
                  macro(f"P{tag}", f(q["p"], 3) if q["p"] is not None else "--"),
                  macro(f"WTL{tag}", f"{q['w']}/{q['t']}/{q['l']}"), macro(f"N{tag}", q["n"]),
                  macro(f"FD{tag}", f(q["fam_mean"], 3)), macro(f"FCI{tag}", f"[{f(q['fam_lo'], 3)}, {f(q['fam_hi'], 3)}]"),
                  macro(f"FP{tag}", f(q["fam_p"], 3) if q["fam_p"] is not None else "--"), macro(f"FN{tag}", q["n_fam"])]
    # ---- ablations on the subset
    rows = ["\\begin{tabular}{lrrrrr}", "\\toprule", "Configuration (subset) & succ. & DF & warn. & cross. & "
            "\\$/circ. \\\\", "\\midrule"]
    AB = {}
    for arm in ABL:
        if arm not in one:
            continue
        rs = [one[arm][p] for p in test if p in one[arm] and p in sub]
        if not rs:
            continue
        s = summ(rs)
        AB[arm] = s
        rows.append(" & ".join([NAMES[arm], f"{s['ok']}/{s['n']}", f(s["DF"]), f(s["warn"], 1), f(s["X"], 1),
                                f(s["cost"]) if s["cost"] else "0"]) + " \\\\")
    rows += ["\\bottomrule", "\\end{tabular}"]
    (out / "ablation.tex").write_text("\n".join(rows) + "\n")
    # ---- by category / complexity (DF of exact drawings; success)
    cat = {p["pair_id"]: p for p in man["pairs"]}
    BY = {}
    rows = ["\\begin{tabular}{lrrrr}", "\\toprule", "Group (test) & $n$ & Rules & Direct+loop & Ours \\\\", "\\midrule"]
    for key, order in (("complexity", ["simple", "medium", "complex"]),
                       ("category", ["current_mirror", "differential_pair", "amplifier", "comparator",
                                     "switched_capacitor", "power_management", "oscillator", "rf", "filter",
                                     "digital_logic_like", "hierarchical", "other"]),
                       ("dataset", ["align", "analoggenie", "image2net", "amsbench_topology"])):
        for g in order:
            ps = [p for p in test if cat[p].get(key) == g]
            if not ps:
                continue
            cells = [g.replace("_", " "), str(len(ps))]
            BY[f"{key}:{g}"] = {}
            for arm in ("rules", "direct_loop", "plan_loop"):
                rs = [one[arm][p] for p in ps if p in one.get(arm, {})]
                s = summ(rs) if rs else None
                BY[f"{key}:{g}"][arm] = s
                cells.append(f"{f(s['DF'])} ({s['ok']}/{s['n']})" if s else "--")
            rows.append(" & ".join(cells) + " \\\\")
        rows.append("\\midrule")
    rows[-1] = "\\bottomrule"
    rows.append("\\end{tabular}")
    (out / "bytype.tex").write_text("\n".join(rows) + "\n")
    # ---- where the gain comes from: DF terms on the pairs every compared arm drew exactly
    TERMS = [("tau_x_inv", "L--R order"), ("tau_y", "T--B order"), ("ari_row", "rows"), ("ari_col", "columns"),
             ("pair_recall", "mirror pairs"), ("port_side", "port sides"), ("label_f1", "label nets"), ("DF", "DF")]
    TA = [x for x in ("elk", "rules", "rules_fix", "review", "plan", "plan_loop", "direct_loop") if x in one]
    common = [p for p in test if all(one[x].get(p, {}).get("electrical_ok") and one[x][p].get("DF") is not None
                                     for x in TA)]
    TT = {}
    if TA and common:
        rows = ["\\begin{tabular}{l" + "r" * len(TA) + "}", "\\toprule",
                f"Term ($n={len(common)}$) & " + " & ".join(SHORT.get(x, x) for x in TA) + " \\\\", "\\midrule"]
        for key, lab in TERMS:
            vals = {x: mean([one[x][p].get(key) for p in common]) for x in TA}
            TT[key] = vals
            best = max((v for v in vals.values() if v is not None), default=None)
            cells = [(f"\\textbf{{{f(v)}}}" if v is not None and best is not None and abs(v - best) < 5e-3 else f(v))
                     for v in (vals[x] for x in TA)]
            rows.append(lab + " & " + " & ".join(cells) + " \\\\")
        rows += ["\\bottomrule", "\\end{tabular}"]
        (out / "terms.tex").write_text("\n".join(rows) + "\n")
        M.append(macro("TermsN", len(common)))
    # ---- selection and loop activity (plan_loop, flat pairs with every version scored: eval --versions)
    SEL = {}
    pl = [one["plan_loop"][p] for p in test if p in one.get("plan_loop", {})]
    sv = [r for r in pl if r.get("electrical_ok") and r.get("version_DF") and r.get("DF") is not None]
    if sv:
        SEL = {"n": len(sv), "delivered": mean([r["DF"] for r in sv]), "first": mean([r.get("first_DF") for r in sv]),
               "oracle": mean([r.get("oracle_DF") for r in sv]),
               "at_oracle": sum(r["DF"] >= r["oracle_DF"] - 1e-9 for r in sv) / len(sv),
               "versions": mean([len(r["version_DF"]) for r in sv]),
               "changed": sum((r.get("selected_tag") or "plan") != "plan" for r in sv) / len(sv)}
        M += [macro("SelN", SEL["n"]), macro("SelDelivered", f(SEL["delivered"])), macro("SelFirst", f(SEL["first"])),
              macro("SelOracle", f(SEL["oracle"])), macro("SelAtOracle", f(SEL["at_oracle"], pct=True)),
              macro("SelVersions", f(SEL["versions"], 1)), macro("SelChanged", f(SEL["changed"], pct=True))]
    if not SEL:
        M += [macro(k, "--") for k in ("SelN", "SelDelivered", "SelFirst", "SelOracle", "SelAtOracle", "SelVersions",
                                         "SelChanged")]
    if Path(a.fidelity).exists():          # stricter offline audit of plan fidelity (first plan / delivered)
        fa = json.loads(Path(a.fidelity).read_text())["summary"]
        M += [macro("PlanHonouredStrict", f(fa["first_plan"]["strict_honoured"], pct=True)),
              macro("PlanHonouredEngine", f(fa["first_plan"]["engine_honoured"], pct=True)),
              macro("PlanEdgeMiss", fa["first_plan"]["with_port_edge_miss"]), macro("PlanAuditN", fa["first_plan"]["n"])]
    else:
        M += [macro(k, "--") for k in ("PlanHonouredStrict", "PlanHonouredEngine", "PlanEdgeMiss", "PlanAuditN")]
    hon = [r.get("fidelity_honoured") for r in pl if r.get("fidelity_honoured") is not None]
    if hon:
        M.append(macro("PlanHonoured", f(sum(bool(x) for x in hon) / len(hon), pct=True)))
    (out / "numbers.tex").write_text("% generated by scripts/r6_make_tables.py - do not edit\n" + "\n".join(M) + "\n")
    Path(a.summary).parent.mkdir(parents=True, exist_ok=True)
    Path(a.summary).write_text(json.dumps({"main": S, "paired": P, "ablation": AB, "by": BY, "selection": SEL, "terms": TT}, indent=1, default=str))
    print(json.dumps({k: {x: (round(y, 3) if isinstance(y, float) else y) for x, y in v.items()} for k, v in S.items()},
                     indent=1))
    print(json.dumps(P, indent=1, default=str)[:3000])


if __name__ == "__main__":
    main()
