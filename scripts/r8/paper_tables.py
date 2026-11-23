"""Paper tables (round 8) from the frozen test records, so every number in the paper is regenerated from runs.

    python3 scripts/r8/paper_tables.py            # writes paper/r7/tables/tab_main.tex

Main table: per arm, on B2 test_llm (573), B2 test_ablation (150) and B1 Core40 (40): DF-X_all (failures 0) and
the valid share (deliverable; for Weave its own round trip plus the geometric check), plus crossings, bends and calls
on test_ablation (150), which every arm ran on. Arms not run on a subset show a dash.
"""
from __future__ import annotations

import json
import statistics as S
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "r7"))
import analyze7 as A  # noqa: E402

RUN = ROOT / "runs/r8_freeze"
SUBSETS = json.loads((ROOT / "data/r7_bench/TEST_SUBSETS.json").read_text())
ARMS = [("Ours (draft--realise--guard)", "llm_draft"), ("LLM-direct", "llm_direct"),
        ("AMSchem~\\cite{amschem}", "amschem"), ("\\quad Direct-IR", "amschem_direct"),
        ("\\quad Direct-IR + few-shot", "amschem_direct_fewshot"),
        ("ELK~\\cite{elk}", "elk"), ("VB planner~\\cite{vbridge}", "vb_planner"),
        ("AC shelf~\\cite{analogcanvas}", "ac_shelf"), ("Weave~\\cite{weave}", "weave"),
        ("Rules (our engine, no model)", "rules"), ("Prior (learned, no model)", "prior"),
        ("Oracle arrangement (ceiling)", "oracle_pin")]


def load(split, arm):
    p = RUN / split / f"{arm}.jsonl"
    out = {}
    if p.exists():
        for line in p.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                out[r["pair"]] = r
    return out


def stats(recs, ids):
    rs = [recs[p] for p in ids if p in recs]
    if len(rs) < len(ids):
        return None
    df = [(A.df(r) or 0.0) if A.success(r) else 0.0 for r in rs]
    ok = [r for r in rs if A.success(r)]
    am = [r.get("amschem") or {} for r in ok]
    calls = [r.get("calls") for r in rs if r.get("calls") is not None]
    return {"df": S.mean(df), "valid": 100 * len(ok) / len(rs),
            "cross": S.mean([a.get("crossings", 0) for a in am]) if am else None,
            "bends": S.mean([a.get("bends", 0) for a in am]) if am else None,
            "calls": S.mean(calls) if calls else None}


def main():
    core40 = [json.loads(l)["pair"] for l in (RUN / "core40/llm_draft.jsonl").read_text().splitlines() if l.strip()]
    cols = [("test", SUBSETS["test_llm"]), ("test", SUBSETS["test_ablation"]), ("core40", sorted(set(core40)))]
    lines = [r"\begin{table}[t]", r"\centering", r"\caption{Main results at the frozen tag. DF-X$_\mathrm{all}$ (failures"
             r" count 0) and the share of valid (deliverable) drawings; crossings, bends and model calls per pair on"
             r" the 150-pair subset, which every arm ran on. --: not run on that subset (AMSchem's cost is 7 calls per pair).}",
             r"\label{tab:main}", r"\setlength{\tabcolsep}{2.6pt}", r"\scriptsize",
             r"\resizebox{\columnwidth}{!}{%", r"\begin{tabular}{@{}lrrrrrrrrr@{}}", r"\toprule",
             r" & \multicolumn{2}{c}{B2 test (573)} & \multicolumn{2}{c}{B2 abl.\ (150)} & \multicolumn{2}{c}{B1 Core40}"
             r" & & & \\", r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}",
             r"Method & DF-X & valid & DF-X & valid & DF-X & valid & cross. & bends & calls \\", r"\midrule"]
    for name, arm in ARMS:
        cells, extra = [], None
        for k, (split, ids) in enumerate(cols):
            st = stats(load(split, arm), ids)
            if st is None:
                cells += ["--", "--"]
            else:
                cells += [f"{st['df']:.3f}", f"{st['valid']:.0f}\\%"]
                if k == 1:                       # readability and cost on the subset every arm ran on
                    extra = st
        f = lambda v, d: "--" if v is None else f"{v:.{d}f}"  # noqa: E731
        cells += [f(extra and extra["cross"], 2), f(extra and extra["bends"], 1), f(extra and extra["calls"], 2)]
        if arm == "rules":
            lines.append(r"\midrule")
        bold = arm == "llm_draft"
        row = " & ".join([name] + [f"\\textbf{{{c}}}" if bold and k in (0, 2, 4) else c for k, c in enumerate(cells)])
        lines.append(row + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}}", r"\end{table}"]
    out = ROOT / "paper/r7/tables/tab_main.tex"
    out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
