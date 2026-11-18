"""Summaries of claims_rows.json (claim_adherence.py)."""
import json
import random
import statistics as S
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent
d = json.loads((OUT / "claims_rows.json").read_text())
R, PP = d["rows"], d["per_pair"]
CATS = ["redundant", "helped", "hurt", "ignored", "other"]


def bucket(r):
    x = r["rate"]
    if x is None:
        return "no_rate"
    return ">=0.80" if x >= 0.8 else "0.70-0.80" if x >= 0.7 else "0.50-0.70" if x >= 0.5 else "<0.50"


def table(key, rows, title):
    g = defaultdict(list)
    for r in rows:
        g[key(r)].append(r)
    print(f"\n### {title}")
    print("| group | n | redundant | helped | hurt | ignored | other (nb-only&off / nb-only&!off / none) | "
          "follow off / b2 / nb / v1 | agree-with-off b2 / nb / v1 |")
    print("|---|---|---|---|---|---|---|---|---|")
    for k in sorted(g, key=lambda x: (-len(g[x]), str(x))):
        rs = g[k]
        c = Counter(r["cat"] for r in rs)
        sub = Counter(r["sub"] for r in rs if r["cat"] == "other")
        n = len(rs)
        f = {a: sum(r[f"f_{a}"] for r in rs) / n for a in ("official", "brief2", "nobrief", "briefv1")}
        ag = {a: sum(r[f"f_{a}"] == r["f_official"] for r in rs) / n for a in ("brief2", "nobrief", "briefv1")}
        print(f"| {k} | {n} | " + " | ".join(str(c[x]) for x in CATS[:4]) +
              f" | {c['other']} ({sub['nobrief_only_off']}/{sub['nobrief_only_notoff']}/{sub['none_follow']}) | "
              f"{f['official']:.2f} / {f['brief2']:.2f} / {f['nobrief']:.2f} / {f['briefv1']:.2f} | "
              f"{ag['brief2']:.2f} / {ag['nobrief']:.2f} / {ag['briefv1']:.2f} |")


def main():
    n = len(R)
    print("rows", n, "pairs with claims", len({r["pair"] for r in R}))
    print("checks", {k: v for k, v in d["checks"].items() if k != "functions"})
    fn = d["checks"]["functions"]
    print("function hypotheses kept in v2:", len(fn), "type_ok", sum(f["type_ok"] for f in fn))
    table(lambda r: "ALL", R, "all claim instances")
    core = [r for r in R if r["kind"] != "io_side"]
    table(lambda r: "ALL (briefclaims kinds + R8, no io_side)", core, "without the io_side extension")
    table(lambda r: r["group"], R, "by group")
    table(lambda r: r["kind"], R, "by kind")
    table(lambda r: f"{r['kind']}@{r['conf']}", R, "by kind and confidence (structures: brief confidence; "
                                                    "signal path: basis; io: dir)")
    table(bucket, R, "by the dev rate the v2 text states for the claim")
    table(lambda r: r["tier"], R, "by tier")

    # share followed without any brief
    print("\n### shares")
    for name, rs in (("all", R), ("no io_side", core), ("stated rate >= 0.70", [r for r in R if (r["rate"] or 0) >= 0.7])):
        m = len(rs)
        nb = sum(r["f_nobrief"] for r in rs)
        b2 = sum(r["f_brief2"] for r in rs)
        off = [r for r in rs if r["f_official"]]
        b2f = [r for r in rs if r["f_brief2"]]
        nbf = [r for r in rs if r["f_nobrief"]]
        print(f"{name}: n={m}; nobrief follows {nb} ({nb / m:.3f}); brief2 follows {b2} ({b2 / m:.3f}); "
              f"redundant share of brief2-followed {sum(r['f_nobrief'] for r in b2f) / len(b2f):.3f}; "
              f"official follows {len(off)} ({len(off) / m:.3f}); "
              f"recall of official-followed: nobrief {sum(r['f_nobrief'] for r in off) / len(off):.3f}, "
              f"brief2 {sum(r['f_brief2'] for r in off) / len(off):.3f}, "
              f"briefv1 {sum(r['f_briefv1'] for r in off) / len(off):.3f}; "
              f"precision vs official: brief2 {sum(r['f_official'] for r in b2f) / len(b2f):.3f}, "
              f"nobrief {sum(r['f_official'] for r in nbf) / len(nbf):.3f}")

    # paired cluster bootstrap over pairs: agreement-with-official difference brief2 - nobrief, and b2 - nb follow
    pairs = sorted({r["pair"] for r in R})
    by = defaultdict(list)
    for r in R:
        by[r["pair"]].append(r)

    def stat(ps, a, b, fn):
        rs = [r for p in ps for r in by[p]]
        return (sum(fn(r, a) for r in rs) - sum(fn(r, b) for r in rs)) / len(rs)

    agree = lambda r, a: r[f"f_{a}"] == r["f_official"]
    follow = lambda r, a: r[f"f_{a}"]
    rng = random.Random(0)
    print("\n### paired (cluster bootstrap over pairs, 2000 resamples, seed 0)")
    for a, b in (("brief2", "nobrief"), ("briefv1", "nobrief"), ("brief2", "briefv1")):
        for nm, fn_ in (("agree_with_official", agree), ("follow", follow)):
            obs = stat(pairs, a, b, fn_)
            bs = sorted(stat([rng.choice(pairs) for _ in pairs], a, b, fn_) for _ in range(2000))
            print(f"{a}-{b} {nm}: {obs:+.3f} [{bs[50]:+.3f}, {bs[1949]:+.3f}]")

    # per pair net (helped - hurt, and agreement difference) vs DF-X difference
    print("\n### per pair: helped, hurt, ignored, nb-only&off, nb-only&!off; agreement diff; DF-X diff (b2-nb)")
    xs, ys = [], []
    for p in pairs:
        c = Counter(r["cat"] for r in by[p])
        sub = Counter(r["sub"] for r in by[p] if r["cat"] == "other")
        ag = sum(agree(r, "brief2") for r in by[p]) - sum(agree(r, "nobrief") for r in by[p])
        dd = PP[p]["dfx"]["brief2"] - PP[p]["dfx"]["nobrief"]
        xs.append(ag / len(by[p]))
        ys.append(dd)
        print(f"{p}: n={len(by[p])} red={c['redundant']} help={c['helped']} hurt={c['hurt']} ign={c['ignored']} "
              f"nbo+={sub['nobrief_only_off']} nbo-={sub['nobrief_only_notoff']} none={sub['none_follow']} "
              f"agree_diff={ag:+d} dDFX={dd:+.3f}")
    from scipy.stats import spearmanr
    sp = spearmanr(xs, ys)
    print(f"Spearman(agreement diff share, DF-X diff) = {sp.statistic:.3f} p={sp.pvalue:.3f} n={len(xs)}")

    # arrangecheck coverage
    print("\n### arrangement checks (mode draft, hold-out prior): claims whose draft breaks them, flagged?")
    for arm in ("brief2", "nobrief", "briefv1"):
        broken = [r for r in R if not r[f"f_{arm}"]]
        print(f"\n{arm}: draft breaks {len(broken)} claim instances")
        for nm, rs in (("all broken", broken),
                       ("broken & official follows", [r for r in broken if r["f_official"]]),
                       ("broken & official breaks", [r for r in broken if not r["f_official"]]),
                       ("ignored (cat)", [r for r in broken if r["cat"] == "ignored"])):
            if not rs:
                continue
            t = sum(r[f"ac_touch_{arm}"] > 0 for r in rs)
            a = sum(r[f"ac_aligned_{arm}"] > 0 for r in rs)
            codes = Counter(c for r in rs for c in r[f"ac_codes_{arm}"])
            print(f"  {nm}: n={len(rs)} touched {t} ({t / len(rs):.3f}) aligned {a} ({a / len(rs):.3f}) {dict(codes)}")
        kinds = Counter(r["kind"] for r in broken if r["cat"] == "ignored")
        al = Counter(r["kind"] for r in broken if r["cat"] == "ignored" and r[f"ac_aligned_{arm}"] > 0)
        print("  ignored by kind (aligned/n):", {k: f"{al[k]}/{v}" for k, v in kinds.most_common()})
    # coverable kinds only
    cov_kinds = {"diff_pair", "cross_coupled", "common_gate_pair", "mirror", "mirror_load", "load", "cm_sense",
                 "cascode", "stack", "inverter", "tail", "tail_centred", "mirror_ref_end", "bias_branch",
                 "signal_path", "feedback", "stage_bridge", "mirror_mirrored", "mirror_load_mirrored"}
    ign = [r for r in R if r["cat"] == "ignored"]
    ignc = [r for r in ign if r["kind"] in cov_kinds]
    print(f"\nignored: {len(ign)}; of a kind arrangecheck could address: {len(ignc)}; aligned flag on brief2 "
          f"{sum(r['ac_aligned_brief2'] > 0 for r in ignc)}, on nobrief {sum(r['ac_aligned_nobrief'] > 0 for r in ignc)}, "
          f"on either {sum(r['ac_aligned_brief2'] > 0 or r['ac_aligned_nobrief'] > 0 for r in ignc)}")
    # flags on helped / hurt claims: would the loop's check have produced the brief's effect anyway?
    for cat in ("helped", "hurt"):
        rs = [r for r in R if r["cat"] == cat]
        print(f"{cat}: {len(rs)}; nobrief draft breaks them; arrangecheck aligned flag on nobrief draft "
              f"{sum(r['ac_aligned_nobrief'] > 0 for r in rs)}; touched {sum(r['ac_touch_nobrief'] > 0 for r in rs)}")
    # precision of aligned flags against official
    for arm in ("brief2", "nobrief"):
        fl = [r for r in R if r[f"ac_aligned_{arm}"] > 0]
        print(f"aligned flags on {arm}: {len(fl)} claims; official follows {sum(r['f_official'] for r in fl)}")

    print("\n### arrangecheck summaries (sum over pairs)")
    for arm in ("brief2", "nobrief", "briefv1", "official"):
        sm = [PP[p]["ac_summary"][arm] for p in pairs]
        print(arm, {k: sum(x[k] for x in sm) for k in ("mirror", "ruled", "prior_conflicts", "prior_confident")},
              "strip", sum(x["strip"] for x in sm), "must_fix", sum(x["must_fix"] for x in sm))

    print("\n### ignored instances")
    for r in ign:
        print(r["pair"], r["kind"], r["conf"], r["rate"] and round(r["rate"], 3), r["what"],
              "| v1", r["f_briefv1"], "| ac b2", r["ac_codes_brief2"], "nb", r["ac_codes_nobrief"])
    print("\n### hurt instances")
    for r in R:
        if r["cat"] == "hurt":
            print(r["pair"], r["kind"], r["conf"], r["rate"] and round(r["rate"], 3), r["what"], "| v1", r["f_briefv1"])
    print("\n### helped instances")
    for r in R:
        if r["cat"] == "helped":
            print(r["pair"], r["kind"], r["conf"], r["rate"] and round(r["rate"], 3), r["what"], "| v1", r["f_briefv1"])


main()
