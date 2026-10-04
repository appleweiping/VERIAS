"""Generate the LaTeX table bodies of the paper from the round-2 result files (no hand-typed numbers).

  python ../dev/scripts/make_tables_v2.py --out ../results_v2/tex      (from the runs dir)

  tab_main.tex   Table I   exactness + X/B per AG-dev tier, AG-test, ALIGN core (all methods)
  tab_llm.tex    Table II  what the LLM decides: variants vs controls on AG-dev S-L and AG-test (X, B, Lw; Holm marks)
  tab_indep.tex  Table III independent readability (round-trip F1, preference w/t/l, LTspice reference agreement)
  tab_robust.tex Table IV  anonymized arms, backbones, repeats (filled from whatever runs exist)
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_v2 as A  # noqa: E402

FINAL = A.FINAL


def fx(v, d=1):
    return A.f(v, d)


def ex_rate(d):
    return 100 * A.m_([float(A.ok(r)) for r in d.values()]) if d else float("nan")


def block(d, ids=None, key="crossings", agg=A.m_):
    rr = [r for i, r in d.items() if A.ok(r) and (ids is None or i in ids)]
    return agg([r[key] for r in rr]) if rr else float("nan")


def stars(p):
    return "$^{**}$" if p < 0.01 else "$^{*}$" if p < 0.05 else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default=".")
    ap.add_argument("--out", default="../results_v2/tex")
    a = ap.parse_args()
    R, out = Path(a.runs), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    core = set(json.loads(Path("../results_v2/align_core.json").read_text())["core"]) if Path("../results_v2/align_core.json").exists() else set(A.align_core(R)[0])
    AG = A.load(R / "A3_dev") + A.load(R / "A3_devxl") + A.load(R / "A3_devxl_final") + \
        [r for r in A.load(R / "F_eesch", model=None) if r["method"] == "eeschematic"]
    TE, AL, LT = A.load(R / "A3_test"), A.load(R / "A3_align"), A.load(R / "D3_lt")
    ag, te, al = A.by_method(AG), A.by_method(TE), A.by_method([r for r in AL if r["id"] in core])
    tiers = defaultdict(set)
    for r in AG:
        tiers[r.get("tier")].add(r["id"])

    # ---------------------------------------------------------------- Table I
    rows = []
    for m in ("weave", "elk", "direct", "eeschematic", None, "rules", "rules_bon", "rules_bonl", None, FINAL):
        if m is None:
            rows.append(r"\midrule")
            continue
        d = ag.get(m, {})
        cells = [fx(ex_rate(d), 0)]
        for t in A.TIERS:
            cells += [fx(block(d, tiers[t])), fx(block(d, tiers[t], "bends"), 0)]
        dt = te.get(m, {})
        cells += [fx(block(dt)), fx(block(dt, key="bends"), 0)] if dt else ["--", "--"]
        da = al.get(m, {})
        cells += [fx(block(da, agg=median), 0), fx(block(da)), fx(block(da, key="bends"), 0)] if da else ["--", "--", "--"]
        name = r"\textbf{\sys{}}" if m == FINAL else A.NAMES.get(m, m)
        rows.append(name + " & " + " & ".join(cells) + r" \\")
    (out / "tab_main.tex").write_text("\n".join(rows) + "\n")

    # ---------------------------------------------------------------- Table II
    dev_sl = A.by_method([r for r in AG if r.get("tier") != "XL(>45)"])
    rows = []
    variants = [("rules", "Rules (1 cand.)"), ("rules_bon", "Rules-BoN"), ("rules_bonl", "Rules-BoN+L (name heuristic)"),
                ("agent_plan", "plan only (2 cand.)"), ("agent_vis", "plan + VLM critique"), ("agent_seeds", "full intent"),
                ("agent_roles", "roles + labels + symmetry"), (FINAL, r"\textbf{labels only (\sys{})}")]
    holm_p = {}
    for k, dd in enumerate((dev_sl, te)):         # vs Rules-BoN+L, Holm over the LLM variants of each set and metric
        ms = [m for m, _ in variants if m.startswith("agent") and m in dd]
        for key in ("crossings", "bends"):
            ss = [A.paired(dd[m], dd.get("rules_bonl", {}), key) for m in ms]
            for m, s, p in zip(ms, ss, A.holm([s["p"] for s in ss])):
                holm_p[(k, m, key)] = (p, s["a"] - s["b"])

    def mark(k, m, key):
        v = holm_p.get((k, m, key))
        if v is None or not (v[0] < 0.05):
            return ""
        return r"$^{\downarrow}$" if v[1] < 0 else r"$^{\uparrow}$"
    for m, lab in variants:
        cells = []
        for k, dd in enumerate((dev_sl, te)):
            d = dd.get(m, {})
            if not d:
                cells += ["--"] * 3
                continue
            cells += [fx(block(d), 2) + mark(k, m, "crossings"), fx(block(d, key="bends"), 1) + mark(k, m, "bends"),
                      fx(block(d, key="label_wire_syms"), 1)]
        rows.append(lab + " & " + " & ".join(cells) + r" \\")
        if m == "rules_bonl":
            rows.append(r"\midrule")
    (out / "tab_llm.tex").write_text("\n".join(rows) + "\n")

    # ---------------------------------------------------------------- Table III (independent readability)
    ev = []
    for run in ("A3_test", "A3_align"):
        p = R / run / "evals.jsonl"
        if p.exists():
            seen = {}
            for line in p.read_text().splitlines():
                e = json.loads(line)
                if "error" not in e:
                    seen[tuple(e["key"])] = dict(e, run=run)
            ev += list(seen.values())
    rows = []
    for m, lab in (("weave", "Weave"), ("elk", "ELK"), ("rules_bon", "Rules-BoN"), ("rules_bonl", "Rules-BoN+L"), (FINAL, r"\textbf{\sys{}}")):
        cells = []
        for reader in ("gpt-6-astra", "claude-opus-5-5"):
            v = [e["vrt_f1"] for e in ev if e["key"][0] == "vrt" and e["run"] == "A3_test" and e["method"] == m and e["vrt_model"] == reader]
            cells.append(fx(A.m_(v), 2) if v else "--")
        for judge in ("gpt-6-astra", "grok-4.6"):
            if m == FINAL:
                cells.append("--")
                continue
            sc = [e["score"] for e in ev if e["key"][0] == "pref" and e["run"] == "A3_test" and e["pair"] == f"{FINAL}>{m}" and e["judge"] == judge]
            w, l_ = sum(s > 0.5 for s in sc), sum(s < 0.5 for s in sc)
            cells.append(f"{w}/{len(sc) - w - l_}/{l_}" if sc else "--")
        dl = A.by_method(LT).get(m, {})
        cells.append(fx(block(dl, key="ref_agree"), 2) if dl else "--")
        rows.append(lab + " & " + " & ".join(cells) + r" \\")
    (out / "tab_indep.tex").write_text("\n".join(rows) + "\n")
    print("wrote", sorted(p.name for p in out.glob("*.tex")))


if __name__ == "__main__":
    main()
