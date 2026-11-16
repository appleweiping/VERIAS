"""Round 6b: LaTeX tables and number macros for paper/r6b from the evaluation records (no number is typed by hand).

  python scripts/r6b_make_tables.py --metrics results/r6b/final/metrics_test.jsonl \
         --eval results/r6b/final/eval_test.jsonl --bench data/r6_bench --split test \
         --out paper/r6b/tables --summary results/r6b/final/summary.json

The paper compares the framework with EXTERNAL methods only (ELK layered drawing, EEschematic, LLM editor
scripting with and without a check loop); its own variants appear only as component ablations (one component
removed each). Writes numbers.tex (macros), main.tex (methods), ablation.tex (components), groups.tex (dataset,
circuit type, complexity) and a summary JSON with every number (for the deck and the README).
Success = the delivered file re-opens identically, is name-bound identical to the input and passes Netgen, re-checked
on its SHA-bound bytes after the run; a missing or crashed job is a failure. DF is reported on the successful
drawings and, with a failure scored 0, over all pairs ("DF all").
"""
from __future__ import annotations

import argparse
import json
import math
import random
from collections import defaultdict
from pathlib import Path

EXTERNAL = ["elk", "eeschematic", "direct", "direct_loop"]
OURS = "plan_loop"
# component ablations: (arm, label, what the comparison isolates)
ABLATIONS = [
    ("plan", "w/o review loop (first plan)", "the review loop on the saved drawing"),
    ("plan_bo4", "loop $\\to$ 4 independent plans", "feedback vs the same number of independent model calls"),
    ("plan_loop_noimg", "w/o picture of the drawing", "the rendered picture"),
    ("plan_loop_plainimg", "w/o findings marked on picture", "the findings marked on the picture"),
    ("plan_loop_norules", "w/o house rules", "the house rules (text and checks)"),
    ("plan_loop_nobrief", "w/o analysis brief", "the analysis brief"),
    ("plan_loop_housesel", "w/o plan-anchored selection", "the delivery rule (house score instead)"),
    ("plan_loop_last", "deliver last version", "the delivery rule (last version instead)"),
    ("rules", "w/o LLM (engine alone)", "the model (rule-based engine alone)"),
    ("plan_loop_ex", "+ retrieved exemplars", "retrieved designer arrangements added (not in the method)"),
]
NAME = {"elk": "ELK layered~\\cite{elk}", "eeschematic": "EEschematic~\\cite{eeschematic}",
        "direct": "LLM editor scripting", "direct_loop": "\\quad + check-and-fix loop",
        "plan_loop": "\\textbf{\\sys{} (ours)}"}
SHORT = {"elk": "ELK", "eeschematic": "EESch.", "direct": "Script", "direct_loop": "Script+L", "plan_loop": "Ours"}
MAC = {"plan_loop": "Ours", "plan": "Plan", "plan_bo4": "BoFour", "plan_loop_noimg": "NoImg",
       "plan_loop_plainimg": "PlainImg", "plan_loop_norules": "NoRules", "plan_loop_nobrief": "NoBrief",
       "plan_loop_housesel": "HouseSel", "plan_loop_last": "Last", "plan_loop_ex": "Ex", "rules": "NoLLM",
       "eeschematic": "EESch", "direct": "Direct", "direct_loop": "DirectLoop", "elk": "ELK"}
# round 6b v2 (the revised method, measured on the fresh locked split test2): its components, one removed each
ABLATIONS_V2 = [
    ("v2_noloop", "w/o review loop", "the review loop on the saved drawing"),
    ("v2_house", "house-score pick, no loop", "consensus selection among the samples (+ loop)"),
    ("v2_first", "one plan, no loop", "sampling, consensus and the loop together"),
    ("v2_noimg", "w/o picture", "the rendered picture in the review"),
    ("v2_noex", "w/o exemplars", "the retrieved designer arrangements"),
    ("v2_norules", "w/o house rules", "the house rules (text and checks)"),
    ("v2_nobrief", "w/o brief", "the analysis brief"),
    ("rules", "w/o LLM (engine)", "the model (rule-based engine alone)"),
]
# within-method contrasts of v2 that isolate one component between two derived / ablation arms
CONTRASTS_V2 = [("v2_noloop", "v2_house", "Consensus", "consensus vs the best house score among the same samples"),
                ("v2_noloop", "v2_first", "Sampling", "4 samples + consensus vs the first sample"),
                ("v2", "v2_noloop", "Loop", "the review loop on the consensus sample"),
                ("v2_first", "rules", "Plan", "one model plan vs the rule-based engine")]
MAC.update({"v2": "Ours", "v2_noloop": "NoLoop", "v2_house": "HouseSel", "v2_first": "First", "v2_noimg": "NoImg",
            "v2_noex": "NoEx", "v2_norules": "NoRules", "v2_nobrief": "NoBrief"})
NAME["v2"] = "\\textbf{\\sys{} (ours)}"
SHORT["v2"] = "Ours"
# round 6b v3 (presentation revision after the test2 audit; measured on the fresh split test3): the same components
ABLATIONS_V3 = [(a.replace("v2_", "v3_"), lab, what) for a, lab, what in ABLATIONS_V2]
ABLATIONS_V3[5] = ("v3_norules", "w/o house rules", "the house rules (text, checks and the house choice among the "
                   "engine's drawing variants)")
CONTRASTS_V3 = [(x.replace("v2", "v3"), y.replace("v2", "v3"), n, w) for x, y, n, w in CONTRASTS_V2]
MAC.update({k.replace("v2", "v3"): v for k, v in list(MAC.items()) if k.startswith("v2")})
NAME["v3"] = NAME["v2"]
SHORT["v3"] = "Ours"
# round 6b v4 (v3 + script finishing; measured on test3): the finishing step is one more component
ABLATIONS_V4 = [("v4_nofinish", "w/o script finishing", "the model finishing the drawing as an editor script")] + \
    [(a.replace("v3_", "v4_"), {"v3_noloop": "w/o loop (unfinished)", "v3_house": "house pick (unfinished)",
                                 "v3_first": "one plan (unfinished)"}.get(a, lab), what)
     for a, lab, what in ABLATIONS_V3]
CONTRASTS_V4 = [("v4", "v4_nofinish", "Finishing", "script finishing on the delivered drawing"),
                ("v4_nofinish", "v4_noloop", "Loop", "the review loop on the consensus sample"),
                ("v4_noloop", "v4_house", "Consensus", "consensus vs the best house score among the same samples"),
                ("v4_noloop", "v4_first", "Sampling", "4 samples + consensus vs the first sample"),
                ("v4_first", "rules", "Plan", "one model plan vs the rule-based engine")]
MAC.update({k.replace("v2", "v4"): v for k, v in list(MAC.items()) if k.startswith("v2")})
MAC["v4_nofinish"] = "NoFinish"
NAME["v4"] = NAME["v2"]
SHORT["v4"] = "Ours"


def use_method(method: str):
    """Select the method whose tables are written: 'v2' (default; test2) or 'plan_loop' (the frozen round-6b run)."""
    global OURS, ABLATIONS
    if method == "v2":
        OURS, ABLATIONS = "v2", ABLATIONS_V2
    elif method == "v3":
        OURS, ABLATIONS = "v3", ABLATIONS_V3
    elif method == "v4":
        OURS, ABLATIONS = "v4", ABLATIONS_V4
    else:
        OURS = "plan_loop"


DS_NAME = {"align": "ALIGN", "analoggenie": "AnalogGenie", "image2net": "Image2Net", "amsbench_topology": "AMSbench"}
DS_ORDER = ["align", "analoggenie", "image2net", "amsbench_topology"]
CAT_NAME = {"current_mirror": "Current mirror", "differential_pair": "Differential pair", "amplifier": "Amplifier",
            "comparator": "Comparator", "switched_capacitor": "Switched capacitor",
            "power_management": "Power management", "oscillator": "Oscillator", "rf": "RF", "filter": "Filter",
            "digital_logic_like": "Logic-like", "hierarchical": "Hierarchical", "other": "Other"}
CAT_ORDER = list(CAT_NAME)
CX_ORDER = ["simple", "medium", "complex"]
CX_NAME = {"simple": "Simple ($\\le$8 dev.)", "medium": "Medium (9--25)", "complex": "Complex ($>$25)"}


def mean(xs):
    xs = [x for x in xs if isinstance(x, (int, float)) and not math.isnan(x)]
    return sum(xs) / len(xs) if xs else None


def fmt(v, d=2):
    return "--" if v is None else f"{v:.{d}f}"


def sgn(v, d=3):
    return "--" if v is None else f"{v:+.{d}f}"


def boot_ci(diffs, reps=4000, seed=7):
    if not diffs:
        return None, None
    rng = random.Random(seed)
    n = len(diffs)
    ms = sorted(sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(reps))
    return ms[int(0.025 * reps)], ms[int(0.975 * reps) - 1]


def load(path):
    return [json.loads(ln) for ln in Path(path).read_text(encoding="utf-8").splitlines() if ln.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--metrics", required=True)
    ap.add_argument("--eval", default="")
    ap.add_argument("--bench", default="data/r6_bench")
    ap.add_argument("--split", default="test")
    ap.add_argument("--out", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--audit", default="", help="visual-audit aggregate JSON (optional)")
    ap.add_argument("--method", default="v2", choices=("v4", "v3", "v2", "plan_loop"))
    ap.add_argument("--pref", default="", help="blind pairwise audit summary (scripts/r6b_pref_aggregate.py)")
    a = ap.parse_args()
    use_method(a.method)

    man = json.loads((Path(a.bench) / "manifest.json").read_text(encoding="utf-8"))
    pairs = man["pairs"] if isinstance(man, dict) else man
    split = [p for p in pairs if p.get("split") == a.split]
    pid = {p["pair_id"]: p for p in split}
    rec = {}
    for r in load(a.metrics):
        if r["pair"] in pid:
            rec[(r["pair"], r["arm"])] = r
    ev = {}
    if a.eval:
        for r in load(a.eval):
            if r.get("pair") in pid:
                ev[(r["pair"], r["arm"])] = r
    arms = sorted({k[1] for k in rec})

    def ok(p, arm):
        r = rec.get((p, arm))
        return bool(r and r.get("electrical_ok") and r.get("DF") is not None)

    def df_all(p, arm):
        r = rec.get((p, arm))
        return r["DF"] if ok(p, arm) else 0.0

    def stats(arm, ids):
        ids = list(ids)
        rs = [rec.get((p, arm)) for p in ids]
        good = [r for p, r in zip(ids, rs) if ok(p, arm)]
        es = [ev.get((p, arm)) or {} for p in ids]
        fam = defaultdict(list)
        for p in ids:
            if ok(p, arm):
                fam[pid[p].get("family_id") or p].append(rec[(p, arm)]["DF"])
        toks = [sum((e.get(k) or 0) for k in ("tok_input_tokens", "tok_output_tokens", "tok_cache_read",
                                               "tok_cache_write")) for e in es if e]
        return {
            "n": len(ids), "exact": len(good), "sr": len(good) / len(ids) if ids else None,
            "DF": mean([r["DF"] for r in good]), "DF_all": mean([df_all(p, arm) for p in ids]),
            "DF_family": mean([mean(v) for v in fam.values()]),
            "errors": mean([r.get("errors") for r in good]), "warnings": mean([r.get("warnings") for r in good]),
            "crossings": mean([r.get("crossings") for r in good]), "bends": mean([r.get("bends") for r in good]),
            "cost": mean([(r or {}).get("model_cost_usd") or 0.0 for r in rs]),
            "calls": mean([(r or {}).get("model_calls") or 0 for r in rs]),
            "wall": mean([(r or {}).get("wall_equiv_s") for r in rs if r]),
            "tokens_k": mean([t / 1000 for t in toks]) if toks else None,
            "terms": {t: mean([r.get(t) for r in good]) for t in ("tau_x_inv", "tau_y", "ari_row", "ari_col",
                                                                 "pair_recall", "port_side", "label_f1")},
        }

    def paired(arm_a, arm_b, ids, metric="DF_all"):
        ids = list(ids)
        if metric == "DF_all":
            use = ids
            d = [df_all(p, arm_a) - df_all(p, arm_b) for p in use]
        else:                                           # both exact
            use = [p for p in ids if ok(p, arm_a) and ok(p, arm_b)]
            d = [rec[(p, arm_a)]["DF"] - rec[(p, arm_b)]["DF"] for p in use]
        lo, hi = boot_ci(d)
        return {"n": len(use), "diff": mean(d), "ci": [lo, hi], "wins": sum(x > 0.01 for x in d),
                "ties": sum(abs(x) <= 0.01 for x in d), "losses": sum(x < -0.01 for x in d)}

    ids_all = sorted(pid)
    S = {"split": a.split, "n_pairs": len(ids_all), "arms": {}, "groups": {}, "vs_external": {}, "ablations": {}}
    for arm in arms:
        S["arms"][arm] = stats(arm, ids_all)
    for ext in EXTERNAL:
        if ext in arms and OURS in arms:
            S["vs_external"][ext] = {"all": paired(OURS, ext, ids_all), "both_exact": paired(OURS, ext, ids_all, "x")}
    for arm, lab, what in ABLATIONS:
        if arm in arms and OURS in arms:
            S["ablations"][arm] = {"label": lab, "what": what, "all": paired(OURS, arm, ids_all),
                                   "both_exact": paired(OURS, arm, ids_all, "x")}
    if OURS in ("v2", "v3", "v4"):
        S["contrasts"] = {name: dict(paired(x, y, ids_all), a=x, b=y, what=what)
                          for x, y, name, what in {"v2": CONTRASTS_V2, "v3": CONTRASTS_V3, "v4": CONTRASTS_V4}[OURS]
                          if x in arms and y in arms}
    groups = []
    for key, order, names in (("dataset", DS_ORDER, DS_NAME), ("category", CAT_ORDER, CAT_NAME),
                              ("complexity", CX_ORDER, CX_NAME)):
        for g in order:
            ids = [p for p in ids_all if pid[p].get(key) == g]
            if not ids:
                continue
            groups.append((key, g, names[g], ids))
            S["groups"][f"{key}:{g}"] = {arm: stats(arm, ids) for arm in arms}
            if OURS in arms:
                S["groups"][f"{key}:{g}"]["_vs"] = {ext: paired(OURS, ext, ids) for ext in EXTERNAL if ext in arms}
    # where ours is weakest (for the text): groups by DF_all margin over the best external method
    margins = {}
    for key, g, _, ids in groups:
        if OURS not in arms:
            break
        best = max((S["groups"][f"{key}:{g}"][e]["DF_all"] or 0, e) for e in EXTERNAL if e in arms)
        margins[f"{key}:{g}"] = {"ours": S["groups"][f"{key}:{g}"][OURS]["DF_all"], "best_external": best[1],
                                 "best_external_DF_all": best[0],
                                 "margin": (S["groups"][f"{key}:{g}"][OURS]["DF_all"] or 0) - best[0], "n": len(ids)}
    S["margins"] = margins
    if a.audit and Path(a.audit).exists():
        S["audit"] = json.loads(Path(a.audit).read_text(encoding="utf-8"))

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    # ---- macros
    L = ["% generated by scripts/r6b_make_tables.py - do not edit"]

    def mac(name, val):
        L.append(f"\\newcommand{{\\{name}}}{{{val}}}")
    allp = [p for p in pairs]
    mac("BenchN", len(allp))
    for ds, m in (("align", "Align"), ("analoggenie", "AG"), ("image2net", "In"), ("amsbench_topology", "AMS")):
        mac(f"Bench{m}", sum(p.get("dataset") == ds for p in allp))
        mac(f"Test{m}", sum(p.get("dataset") == ds for p in split))
    for cx, m in (("simple", "Simple"), ("medium", "Medium"), ("complex", "Complex")):
        mac(f"Bench{m}", sum(p.get("complexity") == cx for p in allp))
        mac(f"Test{m}", sum(p.get("complexity") == cx for p in split))
    # round 6b v2: development data = the dev split and the original test split; the test is the evaluated split
    # (v3: test2 has been seen as well - its audit drove the v3 revision - so it is validation data for test3)
    dev_splits = ("dev", "test") if a.split in ("test2", "test3") else ("dev",)
    mac("BenchDev", sum(p.get("split") in dev_splits for p in allp))
    mac("BenchDevOrig", sum(p.get("split") == "dev" for p in allp))
    mac("BenchTest", sum(p.get("split") == a.split for p in allp))
    mac("BenchRetired", sum(p.get("split") == "test" for p in allp))
    mac("BenchValidation", sum(p.get("split") == "test2" for p in allp))
    mac("TestFamilies", len({pid[p].get("family_id") or p for p in ids_all}))
    mac("TestCategories", len({pid[p].get("category") for p in ids_all}))
    for arm, s in S["arms"].items():
        m = MAC.get(arm)
        if not m:
            continue
        mac(f"SR{m}", f"{s['exact']}/{s['n']}")
        mac(f"SRpct{m}", f"{100 * s['sr']:.0f}\\%")
        mac(f"DF{m}", fmt(s["DF"]))
        mac(f"DFall{m}", fmt(s["DF_all"]))
        mac(f"DFfam{m}", fmt(s["DF_family"]))
        mac(f"Warn{m}", fmt(s["warnings"], 1))
        mac(f"Err{m}", fmt(s["errors"], 1))
        mac(f"Cross{m}", fmt(s["crossings"], 1))
        mac(f"Cost{m}", fmt(s["cost"]))
        mac(f"Calls{m}", fmt(s["calls"], 1))
        mac(f"Wall{m}", f"{s['wall']:.0f}" if s["wall"] is not None else "--")
        mac(f"Tok{m}", f"{s['tokens_k']:.0f}k" if s["tokens_k"] is not None else "--")
    for ext, v in S["vs_external"].items():
        m = MAC[ext]
        mac(f"Dall{m}", sgn(v["all"]["diff"], 3))
        mac(f"CIall{m}", f"[{sgn(v['all']['ci'][0], 3)}, {sgn(v['all']['ci'][1], 3)}]")
        mac(f"WTLall{m}", f"{v['all']['wins']}/{v['all']['ties']}/{v['all']['losses']}")
        mac(f"Dx{m}", sgn(v["both_exact"]["diff"], 3))
        mac(f"CIx{m}", f"[{sgn(v['both_exact']['ci'][0], 3)}, {sgn(v['both_exact']['ci'][1], 3)}]")
        mac(f"Nx{m}", str(v["both_exact"]["n"]))
    for arm, v in S["ablations"].items():
        m = MAC[arm]
        mac(f"Dab{m}", sgn(v["all"]["diff"], 3))
        mac(f"CIab{m}", f"[{sgn(v['all']['ci'][0], 3)}, {sgn(v['all']['ci'][1], 3)}]")
        mac(f"WTLab{m}", f"{v['all']['wins']}/{v['all']['ties']}/{v['all']['losses']}")
    for name, v in S.get("contrasts", {}).items():
        mac(f"Dcmp{name}", sgn(v["diff"], 3))
        mac(f"CIcmp{name}", f"[{sgn(v['ci'][0], 3)}, {sgn(v['ci'][1], 3)}]")
        mac(f"WTLcmp{name}", f"{v['wins']}/{v['ties']}/{v['losses']}")
    if a.pref and Path(a.pref).exists():           # blind pairwise audit: ours (a) vs the strongest external (b)
        P = json.loads(Path(a.pref).read_text(encoding="utf-8"))
        t = P["all"]
        mac("PrefN", str(t["n"]))
        for crit, m in (("official", "Off"), ("readable", "Read")):
            mac(f"Pref{m}W", str(t[crit]["a_wins"]))
            mac(f"Pref{m}T", str(t[crit]["ties"]))
            mac(f"Pref{m}L", str(t[crit]["b_wins"]))
            mac(f"Pref{m}Agree", f"{100 * t[crit]['judges_agree']:.0f}\\%")
        mac("PrefAccOurs", str(t[f"acceptable_both:{P['a']}"]))
        mac("PrefAccExt", str(t[f"acceptable_both:{P['b']}"]))
        S["pref"] = {k: P[k] for k in ("a", "b", "all", "by_category", "by_complexity", "by_dataset")}
    (out / "numbers.tex").write_text("\n".join(L) + "\n", encoding="utf-8")

    # ---- main table: external methods and ours
    T = ["% generated by scripts/r6b_make_tables.py - do not edit",
         "\\begin{table}[t]\\centering\\footnotesize\\setlength{\\tabcolsep}{2.6pt}",
         f"\\caption{{External methods and ours on the {len(ids_all)} test circuits (same netlists, checks and "
         "metrics). Exact: electrically exact drawings (re-open, name-bound netlist and Netgen). DF: agreement with "
         "the official drawing on exact drawings; DF$_\\text{all}$ scores a failure 0. Err./Warn./Cross.: house-rule "
         "errors, warnings and wire crossings per exact drawing. Cost: list-price US\\$ per circuit; time in s.}",
         "\\label{tab:main}",
         "\\begin{tabular}{@{}lrrrrrrrr@{}}\\toprule",
         "Method & Exact & DF & DF$_\\text{all}$ & Err. & Warn. & Cross. & \\$ & s\\\\\\midrule"]
    for arm in EXTERNAL + [OURS]:
        if arm not in S["arms"]:
            continue
        s = S["arms"][arm]
        if arm == OURS:
            T.append("\\midrule")
        T.append(f"{NAME[arm]} & {s['exact']}/{s['n']} & {fmt(s['DF'])} & {fmt(s['DF_all'])} & "
                 f"{fmt(s['errors'], 1)} & {fmt(s['warnings'], 1)} & {fmt(s['crossings'], 1)} & "
                 f"{fmt(s['cost'])} & {s['wall']:.0f}\\\\")
    T += ["\\bottomrule\\end{tabular}", "\\end{table}"]
    (out / "main.tex").write_text("\n".join(T) + "\n", encoding="utf-8")

    # ---- ablation table: one component removed each, paired against ours on all pairs (failure = 0)
    if OURS in S["arms"]:
        o = S["arms"][OURS]
        T = ["% generated by scripts/r6b_make_tables.py - do not edit",
             "\\begin{table}[t]\\centering\\scriptsize\\setlength{\\tabcolsep}{2.2pt}",
             "\\caption{Component ablations on the test split: each row changes one component of \\sys{}. "
             "$\\Delta$: DF$_\\text{all}$ of \\sys{} minus the variant, paired over all circuits, with a circuit "
             "bootstrap 95\\% CI; W/T/L: circuits where \\sys{} is better / within 0.01 / worse.}",
             "\\label{tab:ablation}",
             "\\begin{tabular}{@{}lrrrrrr@{}}\\toprule",
             "Variant & Exact & DF$_\\text{all}$ & $\\Delta$ [95\\% CI] & W/T/L & Warn. & \\$\\\\\\midrule",
             f"\\sys{{}} (ours) & {o['exact']}/{o['n']} & {fmt(o['DF_all'], 3)} & & & {fmt(o['warnings'], 1)} & "
             f"{fmt(o['cost'])}\\\\\\midrule"]
        for arm, lab, _ in ABLATIONS:
            if arm not in S["ablations"]:
                continue
            s, v = S["arms"][arm], S["ablations"][arm]["all"]
            T.append(f"{lab} & {s['exact']}/{s['n']} & {fmt(s['DF_all'], 3)} & {sgn(v['diff'])} "
                     f"[{sgn(v['ci'][0], 2)}, {sgn(v['ci'][1], 2)}] & {v['wins']}/{v['ties']}/{v['losses']} & "
                     f"{fmt(s['warnings'], 1)} & {fmt(s['cost'])}\\\\")
        T += ["\\bottomrule\\end{tabular}", "\\end{table}"]
        (out / "ablation.tex").write_text("\n".join(T) + "\n", encoding="utf-8")

    # ---- groups: dataset, circuit type, complexity (wide table)
    cols = [e for e in EXTERNAL if e in arms] + ([OURS] if OURS in arms else [])
    T = ["% generated by scripts/r6b_make_tables.py - do not edit",
         "\\begin{table*}[t]\\centering\\footnotesize\\setlength{\\tabcolsep}{3.2pt}",
         "\\caption{By dataset, circuit type and complexity (test split): exact drawings and DF$_\\text{all}$ "
         "(agreement with the official drawing, failure = 0). Bold: best DF$_\\text{all}$ in the row.}",
         "\\label{tab:groups}",
         "\\begin{tabular}{@{}lr" + "rr" * len(cols) + "@{}}\\toprule",
         " & & " + " & ".join(f"\\multicolumn{{2}}{{c}}{{{SHORT[c]}}}" for c in cols) + "\\\\",
         "".join(f"\\cmidrule(lr){{{3 + 2 * k}-{4 + 2 * k}}}" for k in range(len(cols))),
         "Group & $n$ & " + " & ".join("Exact & DF$_\\text{all}$" for _ in cols) + "\\\\\\midrule"]
    last = None
    for key, g, name, ids in groups:
        if last is not None and key != last:
            T.append("\\midrule")
        last = key
        gs = S["groups"][f"{key}:{g}"]
        best = max(gs[c]["DF_all"] or 0 for c in cols)
        cells = []
        for c in cols:
            s = gs[c]
            v = fmt(s["DF_all"])
            if s["DF_all"] is not None and abs(s["DF_all"] - best) < 1e-9:
                v = f"\\textbf{{{v}}}"
            cells.append(f"{s['exact']} & {v}")
        T.append(f"{name} & {len(ids)} & " + " & ".join(cells) + "\\\\")
    T += ["\\bottomrule\\end{tabular}", "\\end{table*}"]
    (out / "groups.tex").write_text("\n".join(T) + "\n", encoding="utf-8")

    Path(a.summary).parent.mkdir(parents=True, exist_ok=True)
    Path(a.summary).write_text(json.dumps(S, indent=1, default=str), encoding="utf-8")
    # console digest
    for arm in cols + [x[0] for x in ABLATIONS if x[0] in arms]:
        s = S["arms"][arm]
        print(f"{arm:20s} exact {s['exact']:3d}/{s['n']} DF {fmt(s['DF'], 3)} DFall {fmt(s['DF_all'], 3)} "
              f"fam {fmt(s['DF_family'], 3)} warn {fmt(s['warnings'], 2)} cross {fmt(s['crossings'], 2)} "
              f"$ {fmt(s['cost'])} s {fmt(s['wall'], 0)}")
    for gk, mg in sorted(margins.items(), key=lambda kv: kv[1]["margin"]):
        print(f"  {gk:32s} n={mg['n']:2d} ours {fmt(mg['ours'])} best ext {mg['best_external']} "
              f"{fmt(mg['best_external_DF_all'])} margin {sgn(mg['margin'], 2)}")


if __name__ == "__main__":
    main()
