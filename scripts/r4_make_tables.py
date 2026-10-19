"""Round 4: paper tables from the evaluation outputs (no number is typed by hand).

Inputs: the r4_summarize.py JSON (main and ablation arms), the replayed R3b pools (<pools>/analysis/jobs.csv and
<pools>/reselect_rules.csv), the Reviewer summary (r4_score_review.py) and the native-check logs (lvs.jsonl).
Writes paper/r4/tables/{diag,main,abl,review}.tex and paper/r4/tables/numbers.tex (macros used in the text).
All means are over circuits after averaging seeds per circuit; paired comparisons use the same circuits.

usage: python scripts/r4_make_tables.py --summary S.json --pools RUN --review RUN/review
                                        --lvs RUN/lvs_designer/lvs.jsonl RUN/lvs_review/lvs.jsonl [--out paper/r4/tables]
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "src", ROOT / "scripts"):
    sys.path.insert(0, str(p))

from n2s.designer_fidelity import DEV, TEST  # noqa: E402
from r4_summarize import boot_ci, wilcoxon  # noqa: E402

ALL = DEV + TEST
FULL = "LLM intent + skills"
RULES = "Rule intent"


def f2(v, sign=False):
    if v is None:
        return "--"
    s = f"{v:+.2f}" if sign else f"{v:.2f}"
    return s.replace("-", "$-$")


def mean(v):
    v = [x for x in v if x is not None]
    return sum(v) / len(v) if v else None


def paired(a: dict, b: dict, names=ALL) -> dict:
    d = [a[c] - b[c] for c in names if c in a and c in b]
    return {"n": len(d), "mean": mean(d), "ci": boot_ci(d), "p": wilcoxon(d),
            "w": sum(x > 0.005 for x in d), "t": sum(abs(x) <= 0.005 for x in d), "l": sum(x < -0.005 for x in d)}


def delta_cell(p: dict) -> str:
    lo, hi = p["ci"]
    return f"{f2(p['mean'], True)} [{f2(lo, True)}, {f2(hi, True)}]"


def wtl(p: dict) -> str:
    return f"{p['w']}/{p['t']}/{p['l']}"


def pval(p: dict) -> str:
    return "--" if p["p"] is None else f"{p['p']:.2f}" if p["p"] >= 0.01 else f"{p['p']:.3f}"


def per_circuit(rows, key, seeds=None):
    acc = {}
    for r in rows:
        if seeds is not None and int(r["seed"]) not in seeds:
            continue
        v = r.get(key)
        if v in (None, "", "None"):
            continue
        acc.setdefault(r["cid"].removeprefix("al_"), []).append(float(v))
    return {c: sum(v) / len(v) for c, v in acc.items()}


def diag_table(pools: Path) -> tuple[str, dict]:
    jobs = list(csv.DictReader(open(pools / "analysis" / "jobs.csv", encoding="utf-8")))
    rs = list(csv.DictReader(open(pools / "reselect_rules.csv", encoding="utf-8"))) \
        if (pools / "reselect_rules.csv").exists() else []
    arms = [("R3b control (no model)", lambda a: a == "anchor_v3_twinE"),
            ("R3b DeepSeek plan", lambda a: a == "anchor_v3"),
            ("Random valid plans ($\\times$3)", lambda a: a.startswith("random_plan"))]
    seeds = {0, 100}  # the replay seeds every arm has
    lines, nums = [], {}
    for label, sel in arms:
        jr = [r for r in jobs if sel(r["arm"]) and r["cid"].removeprefix("al_") in ALL]
        rr = [r for r in rs if sel(r["arm"])]
        if not jr:
            continue
        cols = [per_circuit(jr, k, seeds) for k in ("sel_DF", "pool_mean_DF", "oracle_DF")]
        tau = [float(r["ktau_J_DF"]) for r in jr if r.get("ktau_J_DF") not in (None, "", "None")
               and int(r["seed"]) in seeds]
        dco = per_circuit(rr, "DCO_sel_DF", seeds)
        tau_d = [float(r["ktau_DCO_DF"]) for r in rr if r.get("ktau_DCO_DF") not in (None, "", "None")
                 and int(r["seed"]) in seeds]
        vals = [mean(c.get(x) for x in ALL) for c in cols]
        dv = mean(dco.get(x) for x in ALL) if dco else None
        lines.append(f"{label} & {f2(vals[0])} & {f2(vals[1])} & {f2(vals[2])} & "
                     f"{f2(statistics.median(tau) if tau else None, True)} & {f2(dv)} & "
                     f"{f2(statistics.median(tau_d) if tau_d else None, True)} \\\\")
        nums[label] = {"sel": vals[0], "pool": vals[1], "oracle": vals[2], "dco": dv, "n_circuits": len(cols[0])}
    tex = "\n".join([
        "\\begin{table}[t]", "\\centering",
        "\\caption{Replayed R3b search pools on ALIGN-Ref (nine circuits, seeds 0/100). DF of the $J$-selected drawing,",
        "the pool mean and the best drawing in the pool (oracle); median within-pool Kendall $\\tau$ of $J$ with DF",
        "(lower $J$ is better, so a useful selector has $\\tau<0$); the same pools reselected by the reference-free",
        "designer cost with rule intent.}", "\\label{tab:diag}", "\\footnotesize\\setlength{\\tabcolsep}{2.5pt}",
        "\\begin{tabular}{@{}lcccccc@{}}", "\\toprule",
        "Pool & $J$-sel. & mean & oracle & $\\tau(J)$ & DC-sel. & $\\tau(\\mathrm{DC})$ \\\\", "\\midrule",
        *lines, "\\bottomrule", "\\end{tabular}", "\\end{table}"])
    return tex, nums


def main_table(S: dict) -> tuple[str, dict]:
    rows = [("R3b control ($J$)", "R3b control (J)"), ("R3b DeepSeek ($J$)", "R3b DeepSeek (J)"),
            ("Rule intent", RULES), ("LLM intent (+ knowledge)", "LLM intent"), ("LLM intent + skills$^\\ast$", FULL),
            ("\\quad + experience", "LLM + skills + experience")]
    ref = S[RULES]["per_circuit"]
    lines, nums = [], {}
    for name, key in rows:
        if key not in S:
            continue
        r = S[key]
        pc = r["per_circuit"]
        if key == RULES:
            cmp = "reference & -- & --"
        else:
            p = paired(pc, ref)
            pt = paired(pc, ref, TEST)
            cmp = f"{delta_cell(p)} & {wtl(p)} & {pval(p)}"
            nums[key] = {"all": p, "test": pt}
        lines.append(f"{name} & {f2(r['DEV'])} & {f2(r['TEST'])} & {f2(r['ALL'])} & {cmp} \\\\")
    tex = "\n".join([
        "\\begin{table}[t]", "\\centering",
        "\\caption{Designer fidelity at equal solver budget (24 distinct routed drawings), seeds 0/100/200 averaged per",
        "circuit. $\\Delta$: paired difference to rule intent over the nine circuits with circuit-bootstrap 95\\% CI;",
        "W/T/L with $|\\Delta|\\le0.005$ as tie; Wilcoxon signed-rank $p$. $^\\ast$Primary arm, fixed before TEST",
        "scoring. Every selected drawing passes the certificate.}",
        "\\label{tab:main}", "\\footnotesize\\setlength{\\tabcolsep}{2.2pt}",
        "\\resizebox{\\columnwidth}{!}{%",
        "\\begin{tabular}{@{}lcccccc@{}}", "\\toprule",
        "Method & DEV & TEST & ALL & $\\Delta$ ALL [95\\% CI] & W/T/L & $p$ \\\\", "\\midrule",
        *lines, "\\bottomrule", "\\end{tabular}}", "\\end{table}"])
    return tex, nums


def abl_table(S: dict) -> tuple[str, dict]:
    rows = [("LLM intent + skills (full)", FULL),
            ("$-$ skills", "LLM intent"),
            ("$-$ knowledge text", "LLM + skills, no knowledge text"),
            ("$-$ intent proposals (objective only)", "- intent proposals (objective only)"),
            ("$-$ intent labels", "- intent labels"),
            ("$-$ control proposals", "- control proposals"),
            ("$-$ designer objective ($J$ selection)", "- designer objective (J selection)"),
            ("$+$ coaxial composition", "+ coaxial composition"),
            ("$+$ experience", "LLM + skills + experience"),
            ("names removed: rule intent", "H4 rule intent, names removed"),
            ("names removed: LLM + skills", "H4 LLM + skills, names removed")]
    full = S[FULL]["per_circuit"]
    lines, nums = [], {}
    for name, key in rows:
        if key not in S:
            continue
        r = S[key]
        if key == FULL:
            cmp = "-- & --"
        else:
            p = paired(r["per_circuit"], full)
            cmp = f"{delta_cell(p)} & {wtl(p)}"
            nums[key] = p
        if key.startswith("H4 rule"):
            lines.append("\\midrule")
        lines.append(f"{name} & {f2(r['ALL'])} & {cmp} \\\\")
    if "H4 LLM + skills, names removed" in S and "H4 rule intent, names removed" in S:
        nums["H4_llm_minus_rules"] = paired(S["H4 LLM + skills, names removed"]["per_circuit"],
                                            S["H4 rule intent, names removed"]["per_circuit"])
    tex = "\n".join([
        "\\begin{table}[t]", "\\centering",
        "\\caption{Component ablations of the full method (ALL nine circuits, seeds 0/100/200). $\\Delta$: paired",
        "difference to the full method with 95\\% CI. Lower block: device and net names replaced by neutral ones",
        "(rails kept); $\\Delta$ is still to the full method with names.}", "\\label{tab:abl}",
        "\\footnotesize\\setlength{\\tabcolsep}{3pt}",
        "\\begin{tabular}{@{}lccc@{}}", "\\toprule",
        "Variant & DF & $\\Delta$ [95\\% CI] & W/T/L \\\\", "\\midrule",
        *lines, "\\bottomrule", "\\end{tabular}", "\\end{table}"])
    return tex, nums


def review_table(R: dict) -> str:
    def g(k):
        return R.get(k)
    lines = []
    names = {"base": "primary arm (snapshot)", "review": "+ Reviewer edits", "random": "+ random legal edits",
             "more": "+ more search"}
    f3 = lambda v: "--" if v is None else f"{v:.3f}"  # noqa: E731 - DF differences here are thousandths
    for v in ("base", "review", "random", "more"):
        lines.append(f"{names[v]} & {f3(g(f'DF_ALL_{v}'))} & {f2(g(f'DCO_all12_{v}'))} \\\\")
    rr, rm = R.get("DF_review_minus_random", {}), R.get("DF_review_minus_more", {})
    tex = "\n".join([
        "\\begin{table}[t]", "\\centering",
        "\\caption{Reviewer against matched controls (seeds 0/100/200): the primary arm's snapshot gains the same number",
        f"of new routed candidates (mean {R.get('mean_new_candidates', 0):.1f}) from Reviewer edits, random legal edits or",
        "more search. DF over the nine references, designer cost (DC, lower is better) over all twelve circuits.",
        f"Reviewer $-$ random: DF W/L {rr.get('wins', 0)}/{rr.get('losses', 0)}; Reviewer $-$ more search: DF W/L",
        f"{rm.get('wins', 0)}/{rm.get('losses', 0)}.}}", "\\label{tab:review}", "\\footnotesize",
        "\\begin{tabular}{@{}lcc@{}}", "\\toprule", "Variant & DF & DC \\\\", "\\midrule",
        *lines, "\\bottomrule", "\\end{tabular}", "\\end{table}"])
    return tex


def lvs_counts(path: Path) -> dict:
    if not path.exists():
        return {}
    rows = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
    return {"n": len(rows), "match": sum(r.get("verdict_original_deck") == "MATCH" for r in rows),
            "name_bound": sum(bool(r.get("name_bound_ok")) for r in rows),
            "exceptions": sum(r.get("xschem") == "EXCEPTION" for r in rows)}


def selected_df(run: Path, cid: str, arm_suffix: str, seed: int):
    """DF of the selected drawing of one job (the qualitative figure's panels)."""
    for j in csv.DictReader(open(run / "analysis" / "jobs.csv", encoding="utf-8")):
        if j["cid"] == cid and j["arm"].endswith(arm_suffix) and int(j["seed"]) == seed and j.get("sel_DF"):
            return float(j["sel_DF"])
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", required=True)
    ap.add_argument("--pools", required=True)
    ap.add_argument("--designer", default="", help="designer run (qualitative-figure DF values)")
    ap.add_argument("--review", default="")
    ap.add_argument("--lvs", nargs="*", default=[])
    ap.add_argument("--out", default=str(ROOT / "paper/r4/tables"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    S = json.loads(Path(a.summary).read_text(encoding="utf-8"))
    diag, nd = diag_table(Path(a.pools))
    main_t, nm = main_table(S)
    abl, na = abl_table(S)
    (out / "diag.tex").write_text(diag + "\n", encoding="utf-8")
    (out / "main.tex").write_text(main_t + "\n", encoding="utf-8")
    (out / "abl.tex").write_text(abl + "\n", encoding="utf-8")
    R = {}
    if a.review and (Path(a.review) / "review_summary.json").exists():
        R = json.loads((Path(a.review) / "review_summary.json").read_text(encoding="utf-8"))
        (out / "review.tex").write_text(review_table(R) + "\n", encoding="utf-8")
    lvs = {Path(p).parent.name: lvs_counts(Path(p)) for p in a.lvs}
    full = nm.get(FULL, {})
    macros = {"GainAll": f2(full.get("all", {}).get("mean"), True),
              "GainTest": f2(full.get("test", {}).get("mean"), True),
              "GainAllCI": delta_cell(full["all"]) if full else "--",
              "GainWTL": wtl(full["all"]) if full else "--",
              "FullAll": f2(S.get(FULL, {}).get("ALL")), "RulesAll": f2(S.get(RULES, {}).get("ALL")),
              "FullTest": f2(S.get(FULL, {}).get("TEST")), "RulesTest": f2(S.get(RULES, {}).get("TEST")),
              "CtrlAll": f2(S.get("R3b control (J)", {}).get("ALL"))}
    if a.designer:
        q = "al_double_tail_sense_amplifier"
        macros["QualRthreeb"] = f2(selected_df(Path(a.pools), q, "anchor_v3_twinE", 0))
        macros["QualLLM"] = f2(selected_df(Path(a.designer), q, "intents_k+skills", 0))
    for k, v in lvs.items():
        tag = "".join(w.capitalize() for w in k.split("_") if not w.isdigit())
        tag = "".join(ch for ch in tag if not ch.isdigit())     # LaTeX macro names cannot hold digits
        macros[f"{tag}N"] = str(v.get("n", "--"))
        macros[f"{tag}Match"] = str(v.get("match", "--"))
        macros[f"{tag}NameBound"] = str(v.get("name_bound", "--"))
    (out / "numbers.tex").write_text("".join(f"\\newcommand{{\\r{k}}}{{{v}}}\n" for k, v in macros.items()),
                                     encoding="utf-8")
    dump = {"diag": nd, "main": nm, "abl": na, "review": R, "lvs": lvs, "macros": macros}
    (out / "tables_data.json").write_text(json.dumps(dump, indent=1, default=str), encoding="utf-8")
    print(json.dumps(macros, indent=1))
    print(json.dumps(lvs, indent=1))


if __name__ == "__main__":
    main()
