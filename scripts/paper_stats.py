"""Extra statistics quoted in the paper text (ladder use, runtime medians, ablation significance, strict exactness,
scaling slopes, preference score histogram). Run in ../runs on the server:
  python ../dev/scripts/paper_stats.py > ../results_tables/PAPER_STATS.txt
"""
import json
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

from scipy.stats import wilcoxon


def load(d):
    p = Path(d) / "results_rescored.jsonl"
    if not p.exists():
        p = Path(d) / "results.jsonl"
    best = {}
    for l in p.read_text().splitlines():
        if not l.strip():
            continue
        r = json.loads(l)
        k = (r["id"], r["method"], r.get("model"))
        if k not in best or "error" in best[k] or "error" not in r:
            best[k] = r
    return list(best.values())


A = load("A2_ag_main")
a0 = [x for x in A if x["method"] == "agent_vis"][0]
print("fields:", sorted(a0.keys()))
print("methods:", Counter((x["method"], x.get("model")) for x in A))
AL = load("A2_align")
LT = load("D_lt")
print("LT methods:", Counter(x["method"] for x in LT))
print("LT errors:", Counter(x["method"] for x in LT if "error" in x), [x.get("error", "")[:80] for x in LT if "error" in x][:4])
print("LT not exact:", [(x["id"], x["method"]) for x in LT if "error" not in x and not x.get("exact_nobulk")][:10])

# safe-mode ladder / pitch usage
for name, rows in (("AG", A), ("ALIGN", AL), ("LT", LT)):
    for m in ("agent_vis", "rules_bon", "rules"):
        rr = [x for x in rows if x["method"] == m and "error" not in x]
        keys = [k for k in ("pitch", "ladder", "ladder_step", "safe_mode", "pitch_level") if any(k in x for x in rr)]
        if keys:
            print(name, m, {k: Counter(str(x.get(k)) for x in rr) for k in keys})

# wall time per tier: mean/median
for m in ("agent_vis", "rules_bon", "rules", "weave", "elk"):
    by = defaultdict(list)
    for x in A:
        if x["method"] == m and "error" not in x and (x.get("model") in ("-", "claude-sonnet-5", None)):
            by[x.get("tier")].append(x.get("wall") or 0)
    print("wall", m, {t: (round(st.mean(v), 1), round(st.median(v), 1), round(max(v), 1), len(v)) for t, v in by.items()})
for m in ("agent_vis", "rules_bon", "weave", "elk"):
    v = [x.get("wall") or 0 for x in AL if x["method"] == m and "error" not in x]
    nd = [x["n_dev"] for x in AL if x["method"] == m and "error" not in x]
    print("ALIGN wall", m, round(st.mean(v), 1), round(st.median(v), 1), round(max(v), 1), "max dev", max(nd))

# EEschematic counts
F = load("F_eesch")
print("eesch", Counter((x.get("tier"), bool(x.get("exact_nobulk")), "error" in x) for x in F))
print("direct AG", Counter((x.get("tier"), bool(x.get("exact_nobulk"))) for x in A if x["method"] == "direct"))
print("direct ALIGN", Counter(bool(x.get("exact_nobulk")) for x in AL if x["method"] == "direct"))

# ablations: paired vs full on the 45-circuit subset
full = {x["id"]: x for x in load("C2_abl_sonnet") if x["method"] == "agent_vis"} or {}
B = load("B2_backbones")
if not full:
    full = {x["id"]: x for x in A if x["method"] == "agent_vis"}
abl_ids = set(x["id"] for x in load("C2_abl_nosym"))
fullA = {x["id"]: x for x in A if x["method"] == "agent_vis" and x["id"] in abl_ids}
print("ablation subset size", len(abl_ids), "full rows found", len(fullA))
variants = {"-critic(plan)": [x for x in A if x["method"] == "agent_plan" and x["id"] in abl_ids],
            "rules_bon": [x for x in A if x["method"] == "rules_bon" and x["id"] in abl_ids],
            "rules": [x for x in A if x["method"] == "rules" and x["id"] in abl_ids]}
S = load("C2_abl_sonnet")
for m in ("agent_novis", "agent_nohint"):
    variants[m] = [x for x in S if x["method"] == m]
for f in ("norails", "noblocks"):
    variants[f] = load(f"C2_abl_{f}")
rules_ref = {x["id"]: x for x in variants["rules"]}
for f in ("nosym", "norrr", "noflip", "noislands"):
    variants["rules-" + f] = load(f"C2_abl_{f}")
for name, rows in variants.items():
    ref = rules_ref if name.startswith("rules-") else fullA
    rr = {x["id"]: x for x in rows if "error" not in x and x.get("exact_nobulk")}
    ids = sorted(set(rr) & {i for i, x in ref.items() if x.get("exact_nobulk")})
    for key in ("crossings", "bends", "convention_score"):
        d = [rr[i][key] - ref[i][key] for i in ids if rr[i].get(key) is not None and ref[i].get(key) is not None]
        nz = [v for v in d if abs(v) > 1e-9]
        p = wilcoxon(d).pvalue if nz else float("nan")
        print(f"abl {name:16s} {key:16s} n={len(d)} mean diff vs ref {st.mean(d):+.3f} worse/better {sum(v > 0 for v in nz)}/{sum(v < 0 for v in nz)} p={p:.3g}")

# anonymized progress
E = load("E2_anon")
print("E2_anon", Counter((x["method"], "error" in x) for x in E))

# critic acceptance: how often did refinement change the result
keys = [k for k in a0 if "crit" in k or "round" in k or "accept" in k or "cand" in k]
print("critic keys", keys)
for k in keys:
    print(k, Counter(str(x.get(k))[:30] for x in A if x["method"] == "agent_vis").most_common(8))
# labels
print("labels mean AG ours/rbon", st.mean([x.get("labels", 0) for x in A if x["method"] == "agent_vis" and x.get("exact_nobulk")]),
      st.mean([x.get("labels", 0) for x in A if x["method"] == "rules_bon" and x.get("exact_nobulk")]))


import numpy as np  # noqa: E402

for run in ("A2_ag_main", "A2_align", "D_lt", "E2_anon"):
    R = load(run)
    for m in ("agent_vis", "rules", "rules_bon", "weave", "elk"):
        rr = [r for r in R if r["method"] == m and r.get("model") in ("-", "claude-sonnet-5", None)]
        if rr:
            print(run, m, "n", len(rr), "nobulk", sum(bool(r.get("exact_nobulk")) for r in rr),
                  "strict", sum(bool(r.get("exact_strict")) for r in rr), "ndev", min(r["n_dev"] for r in rr), max(r["n_dev"] for r in rr))
# log-log slope of (crossings+1) vs devices on AG+ALIGN exact drawings
rows = load("A2_ag_main") + load("A2_align")
for m in ("agent_vis", "rules_bon", "weave", "elk"):
    pts = [(r["n_dev"], r["crossings"]) for r in rows if r["method"] == m and r.get("exact_nobulk") and r.get("model") in ("-", "claude-sonnet-5") and r["n_dev"] >= 5]
    x = np.log([p[0] for p in pts]); y = np.log([p[1] + 1 for p in pts])
    b, a = np.polyfit(x, y, 1)
    print("slope", m, round(b, 2), "n", len(pts))
# label counts by tier
for m in ("agent_vis", "rules_bon"):
    print(m, {t: round(np.mean([r.get("n_labels", 0) for r in load("A2_ag_main") if r["method"] == m and r.get("tier") == t and r.get("exact_nobulk") and r.get("model") in ("-", "claude-sonnet-5")]), 2) for t in ("S(<=10)", "M(11-25)", "L(26-45)", "XL(>45)")})
# grok ties
ev = {}
for l in open("A2_ag_main/evals.jsonl"):
    e = json.loads(l)
    if "error" not in e:
        ev[tuple(e["key"])] = e
c = Counter((e["pair"], e["judge"], e["score"]) for e in ev.values() if e["key"][0] == "pref")
for k in sorted(c):
    print(k, c[k])


# ---- net labels vs crossings: does the crossing reduction come from drawing nets as labels?
from scipy.stats import wilcoxon  # noqa: E402,F811
print('--- labels analysis')
for run in ("A2_ag_main", "A2_align", "D_lt"):
    R = load(run)
    by = {}
    for r in R:
        if r.get("exact_nobulk") and r.get("model") in ("-", "claude-sonnet-5"):
            by.setdefault(r["method"], {})[r["id"]] = r
    for m in ("weave", "elk", "rules", "rules_bon", "agent_plan", "agent_vis"):
        if m in by:
            v = list(by[m].values())
            print(run, m, "labels", round(np.mean([r.get("n_labels", 0) for r in v]), 2),
                  "x+labels", round(np.mean([r["crossings"] + r.get("n_labels", 0) for r in v]), 2),
                  "nets", round(np.mean([r.get("n_net", 0) for r in v]), 1))
    a, b = by.get("agent_vis", {}), by.get("rules_bon", {})
    ids = sorted(set(a) & set(b))
    for key in ("x+l",):
        d = [(a[i]["crossings"] + a[i].get("n_labels", 0)) - (b[i]["crossings"] + b[i].get("n_labels", 0)) for i in ids]
        nz = [x for x in d if x]
        print(run, "ANCHOR-RBoN crossings+labels diff mean", round(np.mean(d), 2), "better/worse", sum(x < 0 for x in d), sum(x > 0 for x in d),
              "p", wilcoxon(nz).pvalue if len(nz) > 5 else None)
    # crossings among circuits where ANCHOR uses no more labels than RBoN
    sub = [i for i in ids if a[i].get("n_labels", 0) <= b[i].get("n_labels", 0)]
    if sub:
        d = [a[i]["crossings"] - b[i]["crossings"] for i in sub]
        nz = [x for x in d if x]
        print(run, "subset ANCHOR labels<=RBoN n", len(sub), "crossings", round(np.mean([a[i]["crossings"] for i in sub]), 2), "vs",
              round(np.mean([b[i]["crossings"] for i in sub]), 2), "better/worse", sum(x < 0 for x in d), sum(x > 0 for x in d),
              "p", wilcoxon(nz).pvalue if len(nz) > 5 else None)


# ---- how often the LLM intent wins the candidate selection, and how often critic revisions are accepted
print('--- intent usage')
for run in ("A2_ag_main", "A2_align", "D_lt", "E2_anon", "B2_backbones", "C2_abl_sonnet"):
    files = sorted(Path(run, "artifacts").glob("*__agent_vis__*.intent.json")) + sorted(Path(run, "artifacts").glob("*__agent_novis__*.intent.json"))
    if not files:
        continue
    by_model = {}
    for f in files:
        model = f.name.split("__")[2].replace(".intent.json", "")
        d = json.loads(f.read_text())
        it = d.get("intent") or {}
        rounds = d.get("log", {}).get("rounds", [])
        acc = sum(1 for r in rounds if r.get("accepted"))
        crit = sum(1 for r in rounds if "accepted" in r)
        cached = sum(1 for c in d.get("log", {}).get("calls", []) if c.get("cached"))
        ncalls = len(d.get("log", {}).get("calls", []))
        s = by_model.setdefault(model, Counter())
        s["n"] += 1
        s["llm_intent_used"] += bool(it)
        s["critic_rounds"] += crit
        s["critic_accepted"] += acc
        s["circuits_with_accept"] += acc > 0
        s["cached_calls"] += cached
        s["calls"] += ncalls
        for k in ("rails", "ports", "blocks", "label_nets", "relations", "sym_pairs", "sketch"):
            if it.get(k):
                s["has_" + k] += 1
    for model, s in by_model.items():
        print(run, model, dict(s))
# example of a non-empty intent
for f in sorted(Path("A2_align", "artifacts").glob("*__agent_vis__*.intent.json")):
    d = json.loads(f.read_text())
    if d.get("intent"):
        print(f.name, json.dumps(d["intent"])[:1500])
        break
