"""Round-2 analysis (code tag freeze-v2). Run on the server from the runs dir:

  python ../dev/scripts/analyze_v2.py --out ../results_v2

Conventions
* readability statistics are over each method's exact drawings; paired comparisons over circuits where both are exact
* paired tests: Wilcoxon signed-rank (zero differences dropped); Holm correction within each family of comparisons;
  effect size: Hodges-Lehmann estimate of the paired difference with a 95% bootstrap CI
* ALIGN 'core': the ALIGN example designs with >= 6 devices, one per isomorphism class (duplicates removed)
* labels: Lw = label symbols on nets drawn with label pairs instead of a wire (rail flags and single name tags excluded)
"""
import argparse
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

import numpy as np
from scipy.stats import binomtest, wilcoxon

DEV = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEV / "src"))
sys.path.insert(0, str(DEV / "scripts"))

TIERS = ["S(<=10)", "M(11-25)", "L(26-45)", "XL(>45)"]
NAMES = {"weave": "Weave", "elk": "ELK", "direct": "LLM-direct", "eeschematic": "EEschematic", "rules": "Rules",
         "rules_bon": "Rules-BoN", "rules_bonl": "Rules-BoN+L", "agent_plan": "plan only (2 cand.)", "agent_vis": "+ critique (round 1)",
         "agent_seeds": "+ full intent", "agent_roles": "+ roles", "agent_labels": "ANCHOR", "agent_novis": "ANCHOR (text critic)",
         "agent_nohint": "ANCHOR (no hints)", "human": "Human"}
FINAL = "agent_labels"          # chosen by the pre-registered rule on AG dev S-L (refine-logs/SELECTION.md)


def load(run, model=("-", "claude-sonnet-5")):
    p = Path(run) / "results_rescored.jsonl"
    if not p.exists():
        p = Path(run) / "results.jsonl"
    if not p.exists():
        return []
    best = {}
    for l in p.read_text().splitlines():
        if not l.strip():
            continue
        r = json.loads(l)
        if model and r.get("model") not in model:
            continue
        k = (r["id"], r["method"], r.get("model"), r.get("seed_offset", 0))
        if k not in best or "error" in best[k] or "error" not in r:
            best[k] = r
    return list(best.values())


def ok(r):
    return "error" not in r and bool(r.get("exact_nobulk"))


def m_(v):
    v = [x for x in v if x is not None and not (isinstance(x, float) and math.isnan(x))]
    return mean(v) if v else float("nan")


def f(v, d=1):
    return "--" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:.{d}f}"


def by_method(rows):
    out = defaultdict(dict)
    for r in rows:
        out[r["method"]][r["id"]] = r
    return out


def hl_ci(d, B=2000, seed=0):
    """Hodges-Lehmann estimate of a paired difference (median of Walsh averages) + bootstrap 95% CI."""
    d = np.asarray(d, float)
    if len(d) == 0:
        return float("nan"), float("nan"), float("nan")

    def hl(x):
        w = (x[:, None] + x[None, :]) / 2.0
        return float(np.median(w[np.triu_indices(len(x))]))
    est = hl(d)
    rng = np.random.default_rng(seed)
    bs = [hl(d[rng.integers(0, len(d), len(d))]) for _ in range(B)]
    return est, float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def paired(a, b, key):
    ids = sorted(i for i in set(a) & set(b) if ok(a[i]) and ok(b[i]) and a[i].get(key) is not None and b[i].get(key) is not None)
    d = [a[i][key] - b[i][key] for i in ids]
    nz = [x for x in d if abs(x) > 1e-12]
    p = wilcoxon(nz).pvalue if len(nz) >= 6 else float("nan")
    est, lo, hi = hl_ci(d) if d else (float("nan"),) * 3
    return {"n": len(ids), "a": m_([a[i][key] for i in ids]), "b": m_([b[i][key] for i in ids]),
            "lower": sum(x < 0 for x in d), "higher": sum(x > 0 for x in d), "p": p, "hl": est, "lo": lo, "hi": hi}


def holm(ps):
    idx = sorted(range(len(ps)), key=lambda i: (math.isnan(ps[i]), ps[i]))
    out = [float("nan")] * len(ps)
    run = 0.0
    m = sum(1 for p in ps if not math.isnan(p))
    for rank, i in enumerate(idx):
        if math.isnan(ps[i]):
            continue
        run = max(run, min(1.0, (m - rank) * ps[i]))
        out[i] = run
    return out


def align_core(runs):
    """ALIGN designs with >= 6 devices, one per isomorphism class (bulk-agnostic)."""
    from n2s.graph import equivalent
    from run_bench import load_set
    items = sorted(load_set("align_main", 15, 0), key=lambda it: it["id"])
    keep, dup = [], {}
    for it in items:
        if len(it["circuit"].devices) < 6:
            continue
        twin = next((k for k in keep if equivalent(k["circuit"], it["circuit"], "nobulk")), None)
        if twin is not None:
            dup[it["id"]] = twin["id"]
            continue
        keep.append(it)
    return [it["id"] for it in keep], dup


def table_main(md, tex, AG, AL, core, methods):
    md.append("## T1 Main: exactness and readability (development benchmark; ALIGN core)\n")
    md.append("| method | Ex% AG | " + " | ".join(f"{t} X | B | Lw" for t in TIERS) + " | Ex% AL | AL X | B | Lw | AL X med |")
    md.append("|---" * (3 + 3 * len(TIERS) + 4) + "|")
    ag, al = by_method(AG), by_method([r for r in AL if r["id"] in core])
    for m in methods:
        rows = list(ag.get(m, {}).values())
        if not rows and m not in al:
            continue
        cells, tcells = [], []
        exag = 100 * m_([float(ok(r)) for r in rows]) if rows else float("nan")
        for t in TIERS:
            tr = [r for r in rows if r.get("tier") == t and ok(r)]
            cells += [f(m_([r["crossings"] for r in tr])), f(m_([r["bends"] for r in tr]), 0), f(m_([r.get("label_wire_syms") for r in tr]))]
            tcells += [f(m_([r["crossings"] for r in tr])), f(m_([r["bends"] for r in tr]), 0)]
        alr = list(al.get(m, {}).values())
        exal = 100 * m_([float(ok(r)) for r in alr]) if alr else float("nan")
        alok = [r for r in alr if ok(r)]
        xs = [r["crossings"] for r in alok]
        md.append(f"| {NAMES.get(m, m)} | {f(exag, 0)} | " + " | ".join(cells) + f" | {f(exal, 0)} | {f(m_(xs))} | "
                  f"{f(m_([r['bends'] for r in alok]), 0)} | {f(m_([r.get('label_wire_syms') for r in alok]))} | {f(median(xs) if xs else None, 0)} |")
        tex.append(f"{NAMES.get(m, m)} & {f(exag, 0)} & " + " & ".join(tcells) + f" & {f(exal, 0)} & {f(m_(xs))} & {f(m_([r['bends'] for r in alok]), 0)} \\\\")


def table_budget(md, sets, methods, ref_methods=("rules_bon", "rules_bonl")):
    md.append("\n## T2 Matched budget and label controls (paired; Holm within each set x reference)\n")
    for name, rows in sets:
        bm = by_method(rows)
        md.append(f"\n### {name}\n")
        md.append("| method | n exact | X | B | Lw | X+Lw | score | ports named % |")
        md.append("|---|---|---|---|---|---|---|---|")
        for m in methods:
            rr = [r for r in bm.get(m, {}).values() if ok(r)]
            if not rr:
                continue
            pn = [r["ports_named"] / r["ports_total"] for r in rr if r.get("ports_total")]
            md.append(f"| {NAMES.get(m, m)} | {len(rr)}/{len(bm.get(m, {}))} | {f(m_([r['crossings'] for r in rr]), 2)} | "
                      f"{f(m_([r['bends'] for r in rr]))} | {f(m_([r.get('label_wire_syms') for r in rr]), 2)} | "
                      f"{f(m_([r['crossings'] + (r.get('label_wire_syms') or 0) for r in rr]), 2)} | "
                      f"{f(m_([r.get('sel_score') for r in rr]), 2)} | {f(100 * m_(pn), 0)} |")
        for ref in ref_methods:
            if ref not in bm:
                continue
            fam, lines = [], []
            for m in methods:
                if m == ref or m not in bm or m.startswith("rules") and m != "rules":
                    continue
                for key in ("crossings", "bends", "sel_score"):
                    s = paired(bm[m], bm[ref], key)
                    fam.append(s["p"])
                    lines.append((m, key, s))
            adj = holm(fam)
            for (m, key, s), pa in zip(lines, adj):
                md.append(f"- {name}: {NAMES.get(m, m)} vs {NAMES[ref]} {key}: n={s['n']} {f(s['a'], 2)} vs {f(s['b'], 2)} "
                          f"lower/higher {s['lower']}/{s['higher']} p={s['p']:.2g} p_holm={pa:.2g} HL={f(s['hl'], 2)} [{f(s['lo'], 2)}, {f(s['hi'], 2)}]")


def table_vs_tools(md, sets, ours):
    md.append("\n## T3 vs prior tools (paired over circuits where both are exact)\n")
    for name, rows in sets:
        bm = by_method(rows)
        fam, lines = [], []
        for other in ("weave", "elk"):
            if other not in bm or ours not in bm:
                continue
            for key in ("crossings", "bends", "wirelength_per_dev"):
                s = paired(bm[ours], bm[other], key)
                fam.append(s["p"])
                lines.append((other, key, s))
        for (other, key, s), pa in zip(lines, holm(fam)):
            md.append(f"- {name}: {NAMES[ours]} vs {NAMES[other]} {key}: n={s['n']} {f(s['a'], 2)} vs {f(s['b'], 2)} "
                      f"lower/higher {s['lower']}/{s['higher']} p={s['p']:.2g} p_holm={pa:.2g} "
                      f"HL={f(s['hl'], 2)} [{f(s['lo'], 2)}, {f(s['hi'], 2)}]")
        for m in ("weave", "elk", ours):
            rr = [r for r in bm.get(m, {}).values() if ok(r)]
            if rr:
                md.append(f"- {name}: {NAMES[m]} exact {len(rr)}/{len(bm[m])}, crossings mean {f(m_([r['crossings'] for r in rr]), 2)} "
                          f"median {f(median([r['crossings'] for r in rr]), 1)}")


def table_evals(md, evp):
    if not evp.exists():
        return
    ev = {}
    for l in evp.read_text().splitlines():
        if l.strip():
            e = json.loads(l)
            if "error" not in e:
                ev[tuple(e["key"])] = e
    ev = list(ev.values())
    md.append(f"\n## T4 Independent readability ({evp.parent.name})\n")
    vr = defaultdict(dict)
    for e in ev:
        if e["key"][0] == "vrt":
            vr[(e["method"], e["vrt_model"])][e["id"]] = e
    md.append("| method | reader | n | exact read-back % | conn. F1 | GED sim |")
    md.append("|---|---|---|---|---|---|")
    for (m, rd), d in sorted(vr.items()):
        rows = list(d.values())
        md.append(f"| {NAMES.get(m, m)} | {rd} | {len(rows)} | {f(100 * m_([float(r['vrt_exact']) for r in rows]), 0)} | "
                  f"{f(m_([r['vrt_f1'] for r in rows]), 3)} | {f(m_([r['vrt_ged'] for r in rows]), 1)} |")
    for rd in sorted({k[1] for k in vr}):
        ours = vr.get((FINAL, rd)) or vr.get(("agent_vis", rd), {})
        for m in ("weave", "elk", "rules_bon", "rules_bonl"):
            th = vr.get((m, rd), {})
            ids = sorted(set(ours) & set(th))
            if len(ids) >= 6:
                d = [ours[i]["vrt_f1"] - th[i]["vrt_f1"] for i in ids]
                nz = [x for x in d if abs(x) > 1e-9]
                p = wilcoxon(nz).pvalue if len(nz) >= 6 else float("nan")
                md.append(f"- VRT {rd}: ours vs {NAMES[m]} F1 n={len(ids)} {f(m_([ours[i]['vrt_f1'] for i in ids]), 3)} vs "
                          f"{f(m_([th[i]['vrt_f1'] for i in ids]), 3)} better/worse {sum(x > 0 for x in d)}/{sum(x < 0 for x in d)} p={p:.2g}")
    md.append("\n| comparison | judge | n | win | tie | loss | win rate (ties 1/2) | sign test p (decisive) |")
    md.append("|---|---|---|---|---|---|---|---|")
    pr = defaultdict(list)
    for e in ev:
        if e["key"][0] == "pref":
            pr[(e["pair"], e["judge"])].append(e["score"])
    for (pair, j), sc in sorted(pr.items()):
        w, l_ = sum(s > 0.5 for s in sc), sum(s < 0.5 for s in sc)
        t = len(sc) - w - l_
        p = binomtest(w, w + l_).pvalue if w + l_ else float("nan")
        md.append(f"| {pair} | {j} | {len(sc)} | {w} | {t} | {l_} | {f(100 * m_(sc), 1)}% | {p:.2g} |")


def table_cost(md, AG, methods):
    md.append("\n## T6 Cost (LLM time includes calls replayed from the response cache) and wall time\n")
    md.append("| method | tier | LLM calls | tok in | tok out | LLM s | cached % | wall median s | wall mean s | wall max s |")
    md.append("|---|---|---|---|---|---|---|---|---|---|")
    bm = by_method(AG)
    for m in methods:
        for t in TIERS:
            rr = [r for r in bm.get(m, {}).values() if r.get("tier") == t and "error" not in r]
            if not rr:
                continue
            calls = sum(r.get("llm_calls") or 0 for r in rr)
            cached = sum(r.get("llm_cached") or 0 for r in rr)
            walls = [r.get("wall") or 0 for r in rr]
            md.append(f"| {NAMES.get(m, m)} | {t} | {f(m_([r.get('llm_calls') for r in rr]))} | {f(m_([r.get('llm_in') for r in rr]), 0)} | "
                      f"{f(m_([r.get('llm_out') for r in rr]), 0)} | {f(m_([r.get('llm_latency') for r in rr]), 1)} | "
                      f"{f(100 * cached / calls if calls else float('nan'), 0)} | {f(median(walls), 1)} | {f(mean(walls), 1)} | {f(max(walls), 1)} |")


def table_anon(md, R):
    md.append("\n## T5 Anonymized netlists (nets renamed n1.., captions kept)\n")
    for name, run, decl, orig_run in (("AG-dev anonymized", "E3_anon", "E3_anon_decl", "A3_dev"),
                                      ("AG-test anonymized", "E3_anon_test", "E3_anon_test_decl", "A3_test")):
        bm = by_method(load(R / run))
        dec = {r["id"]: r for r in load(R / decl) if r["method"] == FINAL}
        orig = by_method([dict(r, id=r["id"] + "_anon") for r in load(R / orig_run)])
        md.append(f"\n### {name}\n")
        md.append("| method | n exact | X | B | Lw | conv | signal flow |")
        md.append("|---|---|---|---|---|---|---|")
        anon_ids = set(bm.get(FINAL, {}))
        for lab, d in (("Rules", bm.get("rules", {})), ("Rules-BoN", bm.get("rules_bon", {})),
                       ("ANCHOR (default label rule)", bm.get(FINAL, {})), ("ANCHOR (declared-port labels)", dec),
                       ("ANCHOR, original names", {i: r for i, r in orig.get(FINAL, {}).items() if i in anon_ids})):
            rr = [r for r in d.values() if ok(r)]
            if rr:
                md.append(f"| {lab} | {len(rr)}/{len(d)} | {f(m_([r['crossings'] for r in rr]), 2)} | {f(m_([r['bends'] for r in rr]))} | "
                          f"{f(m_([r.get('label_wire_syms') for r in rr]), 2)} | {f(m_([r.get('convention_score') for r in rr]), 3)} | "
                          f"{f(m_([r.get('conv_signal_flow') for r in rr]), 2)} |")
        fam, lines = [], []
        for lab, d in (("default", bm.get(FINAL, {})), ("declared", dec)):
            for key in ("crossings", "bends", "conv_signal_flow"):
                s = paired(d, bm.get("rules_bon", {}), key)
                fam.append(s["p"])
                lines.append((lab, key, s))
        for (lab, key, s), pa in zip(lines, holm(fam)):
            md.append(f"- {name}: ANCHOR ({lab}) vs Rules-BoN {key}: n={s['n']} {f(s['a'], 3)} vs {f(s['b'], 3)} "
                      f"lower/higher {s['lower']}/{s['higher']} p={s['p']:.2g} p_holm={pa:.2g}")
        for lab, d in (("default", bm.get(FINAL, {})), ("declared", dec)):
            sel = [r.get("selected") for r in d.values() if "error" not in r]
            md.append(f"- {name}: ANCHOR ({lab}) selected candidate: {dict(Counter(sel))}")


def table_lt(md, R):
    md.append("\n## T7 Circuits-LTSpice (human references)\n")
    bm = by_method(load(R / "D3_lt"))
    md.append("| method | n exact | X | B | Lw | ref. agreement | ports named % |")
    md.append("|---|---|---|---|---|---|---|")
    for m in ("human", "weave", "elk", "rules_bon", "rules_bonl", "agent_vis", FINAL):
        rr = [r for r in bm.get(m, {}).values() if ok(r)]
        if rr:
            pn = [r["ports_named"] / r["ports_total"] for r in rr if r.get("ports_total")]
            md.append(f"| {NAMES.get(m, m)} | {len(rr)}/{len(bm[m])} | {f(m_([r['crossings'] for r in rr]), 2)} | "
                      f"{f(m_([r['bends'] for r in rr]))} | {f(m_([r.get('label_wire_syms') for r in rr]), 2)} | "
                      f"{f(m_([r.get('ref_agree') for r in rr]), 3)} | {f(100 * m_(pn), 0) if pn else '--'} |")
    fam, lines = [], []
    for other in ("weave", "elk", "rules_bon"):
        for key in ("crossings", "bends", "ref_agree"):
            s = paired(bm.get(FINAL, {}), bm.get(other, {}), key)
            fam.append(s["p"])
            lines.append((other, key, s))
    for (other, key, s), pa in zip(lines, holm(fam)):
        md.append(f"- LT: ANCHOR vs {NAMES[other]} {key}: n={s['n']} {f(s['a'], 3)} vs {f(s['b'], 3)} lower/higher {s['lower']}/{s['higher']} "
                  f"p={s['p']:.2g} p_holm={pa:.2g}")


def table_ablations(md, R, AG):
    md.append("\n## T8 Ablations on the 45-circuit subset (paired vs the full configuration on the same circuits)\n")
    base = by_method(AG)
    md.append("| variant | n | X | B | Lw | conv | dX vs full (lower/higher, p) | dB vs full | dconv vs full |")
    md.append("|---|---|---|---|---|---|---|---|---|")
    for m, flags in (("rules", ("nosym", "norrr", "noflip", "noislands")),
                     (FINAL, ("nosym", "norrr", "noflip", "noislands", "nocap", "nohint"))):
        for flag in flags:
            d = {r["id"]: r for r in load(R / f"C3_abl_{flag}") if r["method"] == m}
            if not d:
                continue
            ref = {i: base[m][i] for i in d if i in base.get(m, {})}
            rr = [r for r in d.values() if ok(r)]
            cells = []
            for key in ("crossings", "bends", "convention_score"):
                s = paired(d, ref, key)
                cells.append(f"{f(s['a'] - s['b'], 2)} ({s['lower']}/{s['higher']}, p={s['p']:.2g})")
            md.append(f"| {NAMES.get(m, m)} - {flag} | {len(rr)} | {f(m_([r['crossings'] for r in rr]), 2)} | "
                      f"{f(m_([r['bends'] for r in rr]))} | {f(m_([r.get('label_wire_syms') for r in rr]), 2)} | "
                      f"{f(m_([r.get('convention_score') for r in rr]), 3)} | " + " | ".join(cells) + " |")


def table_backbones(md, R, AG):
    md.append("\n## T9 LLM backbones (45-circuit subset; same configuration)\n")
    md.append("| backbone | n exact | X | B | Lw | LLM calls | tok in | tok out | LLM s | LLM intent selected % | direct exact % |")
    md.append("|---|---|---|---|---|---|---|---|---|---|---|")
    runs = (("B3_backbones", "gpt-6-astra"), ("B3_backbones_haiku", "claude-haiku-4-5-20251001"), ("B3_backbones_ds", "deepseek-chat"))
    ids = set()
    for run, model in runs:
        ids |= {r["id"] for r in load(R / run, model=(model,))}
    son = {r["id"]: r for r in AG if r["method"] == FINAL and r["id"] in ids}
    son_direct = {r["id"]: r for r in AG if r["method"] == "direct" and r["id"] in ids}
    sets = [("claude-sonnet-5", son, son_direct)]
    for run, model in runs:
        rows = load(R / run, model=(model,))
        sets.append((model, {r["id"]: r for r in rows if r["method"] == FINAL}, {r["id"]: r for r in rows if r["method"] == "direct"}))
    for model, d, dd in sets:
        rr = [r for r in d.values() if ok(r)]
        if not rr:
            continue
        sel = [r.get("selected", "") for r in d.values()]
        md.append(f"| {model} | {len(rr)}/{len(d)} | {f(m_([r['crossings'] for r in rr]), 2)} | {f(m_([r['bends'] for r in rr]))} | "
                  f"{f(m_([r.get('label_wire_syms') for r in rr]), 2)} | {f(m_([r.get('llm_calls') for r in rr]))} | "
                  f"{f(m_([r.get('llm_in') for r in rr]), 0)} | {f(m_([r.get('llm_out') for r in rr]), 0)} | "
                  f"{f(m_([r.get('llm_latency') for r in rr]), 1)} | {f(100 * sum(str(s).startswith('plan') for s in sel) / max(1, len(sel)), 0)} | "
                  f"{f(100 * m_([float(ok(r)) for r in dd.values()]), 0) if dd else '--'} |")
        if model != "claude-sonnet-5":
            s = paired(d, son, "crossings")
            md.append(f"- {model} vs Sonnet 5 crossings: n={s['n']} {f(s['a'], 2)} vs {f(s['b'], 2)} lower/higher {s['lower']}/{s['higher']} p={s['p']:.2g}")


def table_repeats(md, R, AG, AL, core):
    md.append("\n## T10 Independent repeats (disjoint seed/sample blocks 0, 1, 2)\n")
    for name, base_rows, runs, filt in (("45-circuit subset", AG, ("R3_abl_s1", "R3_abl_s2"), None),
                                        ("ALIGN core", AL, ("R3_align_s1", "R3_align_s2"), set(core))):
        sub = {r["id"] for r in load(R / runs[0])}
        if filt is not None:
            sub &= filt
        if not sub:
            continue
        md.append(f"\n### {name} (n={len(sub)})\n")
        md.append("| block | Rules-BoN X | ANCHOR X | diff | ANCHOR lower/higher | p | Rules-BoN B | ANCHOR B |")
        md.append("|---|---|---|---|---|---|---|---|")
        diffs = []
        for k, rows in enumerate([base_rows] + [load(R / x) for x in runs]):
            bm = by_method(rows)
            a = {i: r for i, r in bm.get(FINAL, {}).items() if i in sub}
            b = {i: r for i, r in bm.get("rules_bon", {}).items() if i in sub}
            s, sb = paired(a, b, "crossings"), paired(a, b, "bends")
            if not s["n"]:
                continue
            diffs.append(s["a"] - s["b"])
            md.append(f"| {k} | {f(s['b'], 2)} | {f(s['a'], 2)} | {f(s['a'] - s['b'], 2)} | {s['lower']}/{s['higher']} | {s['p']:.2g} | "
                      f"{f(sb['b'], 1)} | {f(sb['a'], 1)} |")
        if len(diffs) > 1:
            md.append(f"- crossing difference across blocks: mean {f(mean(diffs), 2)}, sd {f(float(np.std(diffs, ddof=1)), 2)}")


def table_runtime(md, R):
    rows = load(R / "T3_time", model=None)
    if not rows:
        return
    md.append("\n## T11 Isolated runtime (one job at a time, no PNG; seconds; LLM time includes replayed cache latency)\n")
    md.append("| method | tier | n | median total s | mean total s | max total s | median tool-only s |")
    md.append("|---|---|---|---|---|---|---|")
    for m in ("weave", "elk", "rules", "rules_bon", FINAL):
        for t in TIERS[:3]:
            rr = [r for r in rows if r["method"] == m and r.get("tier") == t and "error" not in r]
            if not rr:
                continue
            tot = [(r.get("wall") or 0) - (r.get("llm_latency_live") or 0) + (r.get("llm_latency") or 0) for r in rr]
            gen = [r.get("gen_time") for r in rr if r.get("gen_time") is not None]
            md.append(f"| {NAMES.get(m, m)} | {t} | {len(rr)} | {f(median(tot), 2)} | {f(mean(tot), 2)} | {f(max(tot), 2)} | "
                      f"{f(median(gen), 2) if gen else '--'} |")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default=".")
    ap.add_argument("--out", default="../results_v2")
    a = ap.parse_args()
    R, out = Path(a.runs), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    core, dup = align_core(R)
    (out / "align_core.json").write_text(json.dumps({"core": core, "duplicates": dup}, indent=1))
    AG = load(R / "A3_dev") + load(R / "A3_devxl") + load(R / "A3_devxl_final") + [r for r in load(R / "F_eesch", model=None) if r["method"] == "eeschematic"]
    AL = load(R / "A3_align")
    TE = load(R / "A3_test")
    LT = load(R / "D3_lt")
    methods = ["weave", "elk", "direct", "eeschematic", "rules", "rules_bon", "rules_bonl", "agent_plan", "agent_vis",
               "agent_seeds", "agent_roles", "agent_labels"]
    md, tex = [f"# Round-2 results (ALIGN core: {len(core)} designs; duplicates removed: {dup})\n"], []
    table_main(md, tex, AG, AL, set(core), methods)
    (out / "main_rows.tex").write_text("\n".join(tex))
    ours_m = ["rules", "rules_bon", "rules_bonl", "agent_plan", "agent_vis", "agent_seeds", "agent_roles", "agent_labels"]
    table_budget(md, [("AG dev S-L", [r for r in AG if r.get("tier") != "XL(>45)"]), ("AG dev XL", [r for r in AG if r.get("tier") == "XL(>45)"]),
                      ("ALIGN core", [r for r in AL if r["id"] in core]), ("AG held-out", TE), ("Circuits-LTSpice", LT)], ours_m)
    table_vs_tools(md, [("AG dev", AG), ("ALIGN core", [r for r in AL if r["id"] in core]), ("AG held-out", TE), ("Circuits-LTSpice", LT)], FINAL)
    for run in ("A3_dev", "A3_align", "A3_test", "D3_lt"):
        table_evals(md, R / run / "evals.jsonl")
    table_cost(md, AG, ["direct", "agent_plan", "agent_vis", "agent_seeds", "agent_roles", "agent_labels"])
    for fn in (lambda: table_anon(md, R), lambda: table_lt(md, R), lambda: table_ablations(md, R, AG),
               lambda: table_backbones(md, R, AG), lambda: table_repeats(md, R, AG, AL, core), lambda: table_runtime(md, R)):
        try:
            fn()
        except Exception as e:  # noqa: BLE001  (partial data while runs are in progress)
            md.append(f"\n(table skipped: {e!r})\n")
    (out / "RESULTS_v2.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
