"""Aggregate all runs into paper tables (markdown record + LaTeX snippets).

  python scripts/analyze.py --runs ../runs --out ../results_tables
Readability statistics are computed only over circuits where the method's drawing is exact (bulk-agnostic),
and paired comparisons only over circuits where BOTH methods are exact.
"""
import argparse
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

from scipy.stats import binomtest, wilcoxon

TIERS = ["S(<=10)", "M(11-25)", "L(26-45)", "XL(>45)"]
NAMES = {"weave": "Weave", "elk": "ELK", "direct": "LLM-direct", "eeschematic": "EEschematic", "rules": "Rules",
         "rules_bon": "Rules-BoN", "agent_plan": "ANCHOR (plan)", "agent_vis": "ANCHOR", "agent_novis": "ANCHOR (text critic)",
         "agent_nohint": "ANCHOR (no hints)", "human": "Human"}


FINAL = {"A_ag_main": "A2_ag_main", "A_align": "A2_align", "B_backbones": "B2_backbones", "E_anon": "E2_anon"}


def load(run):
    run = Path(run)
    alt = FINAL.get(run.name) or (("C2_" + run.name[2:]) if run.name.startswith("C_abl") else None)
    if alt and (run.parent / alt / "results.jsonl").exists():
        run = run.parent / alt
    p = Path(run) / "results_rescored.jsonl"
    if not p.exists():
        p = Path(run) / "results.jsonl"
    if not p.exists():
        return []
    rows = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
    best = {}
    for r in rows:     # one row per (id, method, model): last error-free row wins
        k = (r["id"], r["method"], r.get("model"))
        if k not in best or "error" in best[k] or "error" not in r:
            best[k] = r
    return list(best.values())


def ok(r):
    return "error" not in r and r.get("exact_nobulk")


def m_(vals):
    vals = [v for v in vals if v is not None]
    return mean(vals) if vals else float("nan")


def fmt(v, d=1):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "--"
    return f"{v:.{d}f}"


def agg(rows, key):
    return m_([r.get(key) for r in rows if ok(r)])


def exact_rate(rows, strict=False):
    rows = [r for r in rows if "error" not in r or True]
    if not rows:
        return float("nan")
    k = "exact_strict" if strict else "exact_nobulk"
    return 100.0 * sum(bool(r.get(k)) for r in rows) / len(rows)


def paired(rows_a, rows_b, key):
    a = {r["id"]: r for r in rows_a if ok(r)}
    b = {r["id"]: r for r in rows_b if ok(r)}
    ids = sorted(set(a) & set(b))
    d = [a[i][key] - b[i][key] for i in ids if a[i].get(key) is not None and b[i].get(key) is not None]
    nz = [x for x in d if x != 0]
    p = wilcoxon(nz).pvalue if len(nz) >= 6 else float("nan")
    return {"n": len(d), "better": sum(x < 0 for x in d), "worse": sum(x > 0 for x in d), "p": p,
            "mean_a": m_([a[i][key] for i in ids]), "mean_b": m_([b[i][key] for i in ids])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default="../runs")
    ap.add_argument("--out", default="../results_tables")
    a = ap.parse_args()
    R = Path(a.runs)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    md = []

    # ------------------------------------------------------------------ main AG table
    A = load(R / "A_ag_main")
    F = load(R / "F_eesch")
    by = defaultdict(list)
    for r in A + F:
        if r["method"] in ("direct", "agent_plan", "agent_vis", "eeschematic") and r.get("model") != "claude-sonnet-5":
            continue
        by[(r["method"], r["tier"])].append(r)
    methods = ["weave", "elk", "direct", "eeschematic", "rules", "rules_bon", "agent_plan", "agent_vis"]
    md.append("## Table 1 — AnalogGenie tiers (exact %, crossings, bends, wirelength/dev, labels; readability over exact drawings)\n")
    md.append("| method | " + " | ".join(f"{t} ex% | x | bends | WL/dev | lab" for t in TIERS) + " |")
    md.append("|---" * (1 + 5 * len(TIERS)) + "|")
    tex = []
    for m in methods:
        cells = []
        texcells = []
        for t in TIERS:
            rows = by.get((m, t), [])
            if not rows:
                cells += ["--"] * 5
                texcells += ["--", "--", "--"]
                continue
            ex = exact_rate(rows)
            cells += [fmt(ex, 0), fmt(agg(rows, "crossings")), fmt(agg(rows, "bends")), fmt(agg(rows, "wirelength_per_dev"), 0),
                      fmt(agg(rows, "n_labels"))]
            texcells += [fmt(ex, 0), fmt(agg(rows, "crossings")), fmt(agg(rows, "bends"), 0)]
        md.append(f"| {NAMES[m]} | " + " | ".join(cells) + " |")
        tex.append(f"{NAMES[m]} & " + " & ".join(texcells) + r" \\")
    (out / "tab_main_rows.tex").write_text("\n".join(tex))

    # paired stats ANCHOR vs others (all tiers)
    md.append("\n### Paired (both exact): ANCHOR vs baselines, all AG tiers\n")
    allm = defaultdict(list)
    for (m, t), rows in by.items():
        allm[m] += rows
    for other in ["weave", "elk", "eeschematic", "rules", "rules_bon", "agent_plan"]:
        for key in ("crossings", "bends", "wirelength_per_dev", "area_per_dev"):
            s = paired(allm["agent_vis"], allm[other], key)
            md.append(f"- vs {NAMES[other]:14s} {key:20s} n={s['n']:3d} ours {fmt(s['mean_a'],2)} vs {fmt(s['mean_b'],2)} "
                      f"better/worse {s['better']}/{s['worse']} p={s['p']:.2g}")

    # ------------------------------------------------------------------ real designs (ALIGN)
    AL = load(R / "A_align")
    md.append("\n## Table 2 — ALIGN real designs\n")
    md.append("| method | n | exact% (strict) | exact% (no bulk) | crossings mean | crossings median | bends | WL/dev | conv |")
    md.append("|---|---|---|---|---|---|---|---|---|")
    alb = defaultdict(list)
    for r in AL:
        if r["method"] in ("direct", "agent_plan", "agent_vis") and r.get("model") != "claude-sonnet-5":
            continue
        alb[r["method"]].append(r)
    for m in methods:
        rows = alb.get(m, [])
        if not rows:
            continue
        xs = [r["crossings"] for r in rows if ok(r)]
        md.append(f"| {NAMES[m]} | {len(rows)} | {fmt(exact_rate(rows, True), 0)} | {fmt(exact_rate(rows), 0)} | "
                  f"{fmt(m_(xs))} | {fmt(median(xs) if xs else None)} | {fmt(agg(rows, 'bends'))} | "
                  f"{fmt(agg(rows, 'wirelength_per_dev'), 0)} | {fmt(agg(rows, 'convention_score'), 2)} |")
    for other in ["weave", "elk", "rules_bon"]:
        s = paired(alb["agent_vis"], alb[other], "crossings")
        md.append(f"- ALIGN vs {NAMES[other]}: crossings n={s['n']} better/worse {s['better']}/{s['worse']} p={s['p']:.2g}")

    # ------------------------------------------------------------------ generic LTspice with human references
    D = load(R / "D_lt")
    md.append("\n## Table 3 — Circuits-LTSpice (generic, human references)\n")
    md.append("| method | n | exact% | crossings | bends | WL/dev | area/dev | labels | ref-agree |")
    md.append("|---|---|---|---|---|---|---|---|---|")
    dlb = defaultdict(list)
    for r in D:
        dlb[r["method"]].append(r)
    for m in ["human", "weave", "elk", "rules", "rules_bon", "agent_vis"]:
        rows = dlb.get(m, [])
        if rows:
            md.append(f"| {NAMES[m]} | {len(rows)} | {fmt(exact_rate(rows), 0)} | {fmt(agg(rows, 'crossings'), 2)} | "
                      f"{fmt(agg(rows, 'bends'))} | {fmt(agg(rows, 'wirelength_per_dev'), 0)} | {fmt(agg(rows, 'area_per_dev'), 0)} | "
                      f"{fmt(agg(rows, 'n_labels'))} | {fmt(agg(rows, 'ref_agree'), 3)} |")
    for other in ["weave", "elk", "rules_bon"]:
        for key in ("crossings", "bends", "ref_agree"):
            s = paired(dlb["agent_vis"], dlb[other], key)
            md.append(f"- LT ANCHOR vs {NAMES[other]} {key}: n={s['n']} ours {fmt(s['mean_a'], 3)} vs {fmt(s['mean_b'], 3)} "
                      f"ours lower/higher {s['better']}/{s['worse']} p={s['p']:.2g}")

    # ------------------------------------------------------------------ ablations on ag_abl subset
    B = load(R / "B_backbones")
    abl_ids = {r["id"] for r in B}
    sub = lambda rows: [r for r in rows if r["id"] in abl_ids]  # noqa: E731
    full = sub(allm["agent_vis"])
    variants = [("ANCHOR (full)", full), ("- critic (plan only)", sub(allm["agent_plan"]))]
    CS = load(R / "C_abl_sonnet")
    variants += [("- visual (text critic)", [r for r in CS if r["method"] == "agent_novis"]),
                 ("- structure hints", [r for r in CS if r["method"] == "agent_nohint"]),
                 ("- rail roles", load(R / "C_abl_norails")), ("- block constraints", load(R / "C_abl_noblocks")),
                 ("Rules-BoN (matched budget)", sub(allm["rules_bon"])), ("Rules", sub(allm["rules"])),
                 ("Rules - symmetry", load(R / "C_abl_nosym")), ("Rules - rip-up&reroute", load(R / "C_abl_norrr")),
                 ("Rules - gate-side search", load(R / "C_abl_noflip")), ("Rules - islands", load(R / "C_abl_noislands"))]
    md.append("\n## Table 4 — Ablations (AG subset, 15 S/M/L each)\n")
    md.append("| variant | n | exact% | crossings | bends | WL/dev | conv | labels |")
    md.append("|---|---|---|---|---|---|---|---|")
    for name, rows in variants:
        if rows:
            md.append(f"| {name} | {len(rows)} | {fmt(exact_rate(rows), 0)} | {fmt(agg(rows, 'crossings'), 2)} | {fmt(agg(rows, 'bends'))} | "
                      f"{fmt(agg(rows, 'wirelength_per_dev'), 0)} | {fmt(agg(rows, 'convention_score'), 3)} | {fmt(agg(rows, 'n_labels'))} |")

    # ------------------------------------------------------------------ backbones
    md.append("\n## Table 5 — LLM backbones (AG subset)\n")
    md.append("| backbone | method | n | exact% | crossings | bends | calls | tokens in | tokens out | LLM s |")
    md.append("|---|---|---|---|---|---|---|---|---|---|")
    bb = defaultdict(list)
    for r in B + sub(A):
        bb[(r.get("model"), r["method"])].append(r)
    for (model, meth), rows in sorted(bb.items(), key=lambda kv: (str(kv[0][0]), kv[0][1])):
        if meth not in ("agent_vis", "agent_novis", "agent_plan", "direct", "agent_nohint"):
            continue
        md.append(f"| {model} | {NAMES.get(meth, meth)} | {len(rows)} | {fmt(exact_rate(rows), 0)} | {fmt(agg(rows, 'crossings'), 2)} | "
                  f"{fmt(agg(rows, 'bends'))} | {fmt(m_([r.get('llm_calls') for r in rows]))} | {fmt(m_([r.get('llm_in') for r in rows]), 0)} | "
                  f"{fmt(m_([r.get('llm_out') for r in rows]), 0)} | {fmt(m_([r.get('llm_latency') for r in rows]), 1)} |")

    # ------------------------------------------------------------------ anonymized
    E = load(R / "E_anon")
    md.append("\n## Table 6 — Name robustness (anonymized nets) vs original names, same circuits\n")
    md.append("| method | names | n | exact% | crossings | bends | conv | signal flow | rail orient. |")
    md.append("|---|---|---|---|---|---|---|---|---|")
    anon_ids = {r["id"].replace("_anon", "") for r in E}
    for m in ["rules", "rules_bon", "agent_vis"]:
        ra = [r for r in E if r["method"] == m]
        ro = [r for r in allm[m] if r["id"] in anon_ids]
        for lab, rows in (("original", ro), ("anonymized", ra)):
            if rows:
                md.append(f"| {NAMES[m]} | {lab} | {len(rows)} | {fmt(exact_rate(rows), 0)} | {fmt(agg(rows, 'crossings'), 2)} | "
                          f"{fmt(agg(rows, 'bends'))} | {fmt(agg(rows, 'convention_score'), 3)} | {fmt(agg(rows, 'conv_signal_flow'), 2)} | "
                          f"{fmt(agg(rows, 'conv_rail_orientation'), 2)} |")
    an = {m: [dict(r, id=r["id"].replace("_anon", "")) for r in E if r["method"] == m] for m in ("rules", "rules_bon", "agent_vis")}
    for other in ("rules_bon", "rules"):
        for key in ("crossings", "bends", "convention_score", "conv_signal_flow"):
            s = paired(an["agent_vis"], an[other], key)
            md.append(f"- anon ANCHOR vs {NAMES[other]} {key}: n={s['n']} ours {fmt(s['mean_a'], 3)} vs {fmt(s['mean_b'], 3)} "
                      f"ours lower/higher {s['better']}/{s['worse']} p={s['p']:.2g}")
    for m in ("agent_vis", "rules_bon"):
        for key in ("crossings", "conv_signal_flow"):
            s = paired(an[m], [r for r in allm[m] if r["id"] in anon_ids], key)
            md.append(f"- {NAMES[m]} anonymized vs original {key}: n={s['n']} anon {fmt(s['mean_a'], 3)} vs orig {fmt(s['mean_b'], 3)} "
                      f"anon lower/higher {s['better']}/{s['worse']} p={s['p']:.2g}")

    # ------------------------------------------------------------------ independent evaluations
    evp = R / "A2_ag_main" / "evals.jsonl"
    if not evp.exists():
        evp = R / "A_ag_main" / "evals.jsonl"
    ev = list({tuple(e["key"]): e for e in (json.loads(l) for l in evp.read_text().splitlines() if l.strip())
               if "error" not in e}.values()) if evp.exists() else []
    md.append("\n## Table 7 — Visual round-trip (VLM reads only the image; bulk-agnostic)\n")
    md.append("| method | reader | n | exact% | conn. F1 | GED sim |")
    md.append("|---|---|---|---|---|---|")
    vr = defaultdict(list)
    for e in ev:
        if e["key"][0] == "vrt":
            vr[(e["method"], e["vrt_model"])].append(e)
    for (m, rd), rows in sorted(vr.items()):
        md.append(f"| {NAMES.get(m, m)} | {rd} | {len(rows)} | {fmt(100 * m_([float(r['vrt_exact']) for r in rows]), 0)} | "
                  f"{fmt(m_([r['vrt_f1'] for r in rows]), 3)} | {fmt(m_([r['vrt_ged'] for r in rows]), 1)} |")
    for rd in sorted({k[1] for k in vr}):
        ours = {r["id"]: r for r in vr.get(("agent_vis", rd), [])}
        for m in ("weave", "elk", "rules_bon"):
            th = {r["id"]: r for r in vr.get((m, rd), [])}
            ids = sorted(set(ours) & set(th))
            if len(ids) < 5:
                continue
            for key in ("vrt_f1", "vrt_ged"):
                d = [ours[i][key] - th[i][key] for i in ids]
                w, l_ = sum(x > 1e-9 for x in d), sum(x < -1e-9 for x in d)
                p = wilcoxon(d).pvalue if any(abs(x) > 1e-9 for x in d) else float("nan")
                md.append(f"- VRT {rd} ANCHOR vs {NAMES[m]} {key}: n={len(ids)} ours {m_([ours[i][key] for i in ids]):.3f} "
                          f"vs {m_([th[i][key] for i in ids]):.3f} better/worse {w}/{l_} p={p:.2g}")
    md.append("\n## Table 8 — Blind pairwise preference (ANCHOR win rate; ties count 0.5; both orders)\n")
    md.append("| comparison | judge | n | win rate | 95% CI (sign test on decisive) |")
    md.append("|---|---|---|---|---|")
    pr = defaultdict(list)
    for e in ev:
        if e["key"][0] == "pref":
            pr[(e["pair"], e["judge"])].append(e["score"])
    for (pair, j), sc in sorted(pr.items()):
        wins = sum(1 for s in sc if s > 0.5)
        losses = sum(1 for s in sc if s < 0.5)
        ci = binomtest(wins, wins + losses).proportion_ci() if wins + losses else None
        md.append(f"| {pair} | {j} | {len(sc)} | {fmt(100 * m_(sc), 1)}% | "
                  + (f"[{100 * ci.low:.0f}, {100 * ci.high:.0f}]% (w/l {wins}/{losses})" if ci else "--") + " |")

    # ------------------------------------------------------------------ cost
    md.append("\n## Table 9 — Cost per schematic (ANCHOR, Sonnet 5) and runtime\n")
    md.append("| tier | LLM calls | tokens in | tokens out | LLM latency s | total wall s (ours) | Weave s | Rules s |")
    md.append("|---|---|---|---|---|---|---|---|")
    for t in TIERS:
        rows = by.get(("agent_vis", t), [])
        if rows:
            md.append(f"| {t} | {fmt(m_([r.get('llm_calls') for r in rows]))} | {fmt(m_([r.get('llm_in') for r in rows]), 0)} | "
                      f"{fmt(m_([r.get('llm_out') for r in rows]), 0)} | {fmt(m_([r.get('llm_latency') for r in rows]), 1)} | "
                      f"{fmt(m_([r.get('wall') for r in rows]), 1)} | {fmt(m_([r.get('wall') for r in by.get(('weave', t), [])]), 1)} | "
                      f"{fmt(m_([r.get('wall') for r in by.get(('rules', t), [])]), 1)} |")
    (out / "RESULTS.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))





# ====================================================================== LaTeX tables for the paper
def latex_tables(R: Path, outdir: Path):
    outdir.mkdir(parents=True, exist_ok=True)
    A = load(R / "A_ag_main")
    F = load(R / "F_eesch")
    AL = load(R / "A_align")
    def sel(rows, m):
        return [r for r in rows if r["method"] == m and (r.get("model") in ("-", "claude-sonnet-5"))]
    meths = ["weave", "elk", "direct", "eeschematic", "rules", "rules_bon", "agent_plan", "agent_vis"]
    lines = []
    for m in meths:
        cells = []
        src = A + (F if m == "eeschematic" else [])
        for t in TIERS:
            rows = [r for r in sel(src, m) if r["tier"] == t]
            if not rows:
                cells += ["--", "--", "--"]
                continue
            cells += [fmt(exact_rate(rows), 0), fmt(agg(rows, "crossings")), fmt(agg(rows, "bends"), 0)]
        rows = sel(AL, m)
        cells += ([fmt(exact_rate(rows), 0), fmt(agg(rows, "crossings")), fmt(agg(rows, "bends"), 0)] if rows else ["--"] * 3)
        name = NAMES[m].replace("ANCHOR", r"\sys{}")
        if m == "agent_vis":
            name = r"\textbf{" + name + "}"
        lines.append(f"{name} & " + " & ".join(cells) + r" \\")
        if m in ("eeschematic",):
            lines.append(r"\midrule")
    (outdir / "main_rows.tex").write_text("\n".join(lines))

    # ablation rows (AG subset)
    B = load(R / "B_backbones")
    ids = {r["id"] for r in B}
    full = [r for r in sel(A, "agent_vis") if r["id"] in ids]
    base_x, base_b = agg(full, "crossings"), agg(full, "bends")
    CS = load(R / "C_abl_sonnet")
    rb = [r for r in sel(A, "rules") if r["id"] in ids]
    rbx, rbb = agg(rb, "crossings"), agg(rb, "bends")
    var = [(r"\sys{} (full)", full, base_x, base_b),
           (r"\quad -- critique", [r for r in sel(A, "agent_plan") if r["id"] in ids], base_x, base_b),
           (r"\quad -- visual (text-only critic)", [r for r in CS if r["method"] == "agent_novis"], base_x, base_b),
           (r"\quad -- structure hints", [r for r in CS if r["method"] == "agent_nohint"], base_x, base_b),
           (r"\quad -- rail roles", load(R / "C_abl_norails"), base_x, base_b),
           (r"\quad -- block constraints", load(R / "C_abl_noblocks"), base_x, base_b),
           (r"\quad -- LLM (Rules-BoN, same budget)", [r for r in sel(A, "rules_bon") if r["id"] in ids], base_x, base_b),
           ("Rules (no LLM)", rb, rbx, rbb),
           (r"\quad -- symmetry constraints", load(R / "C_abl_nosym"), rbx, rbb),
           (r"\quad -- rip-up \& reroute", load(R / "C_abl_norrr"), rbx, rbb),
           (r"\quad -- gate-side search", load(R / "C_abl_noflip"), rbx, rbb),
           (r"\quad -- islands", load(R / "C_abl_noislands"), rbx, rbb)]
    out = []
    for name, rows, bx, bb in var:
        if not rows:
            continue
        x, b = agg(rows, "crossings"), agg(rows, "bends")
        dx = "" if rows is full or rows is rb else f" ({100 * (x - bx) / bx:+.0f}\\%)"
        db = "" if rows is full or rows is rb else f" ({100 * (b - bb) / bb:+.0f}\\%)"
        out.append(f"{name} & {fmt(x, 2)}{dx} & {fmt(b, 1)}{db} & {fmt(agg(rows, 'convention_score'), 2)} \\\\")
    (outdir / "ablation_rows.tex").write_text("\n".join(out))
    print("wrote LaTeX rows to", outdir)


if __name__ == "__main__":
    import sys as _s
    if "--latex" in _s.argv:
        i = _s.argv.index("--latex")
        latex_tables(Path(_s.argv[i + 1]), Path(_s.argv[i + 2]))
    else:
        main()
