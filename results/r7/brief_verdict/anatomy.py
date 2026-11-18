"""Request anatomy and cost per arm and tier (dev_probe30, runs/r7_594528a4). Offline, no model calls."""
import json
import random
import statistics as S
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path("/home/user/Netlist2Schematic")
RUN = ROOT / "runs/r7_594528a4/dev"
OUT = Path(__file__).resolve().parent
ARMS = {"brief2": "draft_only", "briefv1": "draft_only-briefv1", "nobrief": "draft_only-nobrief"}
TIERS = ("simple", "medium", "complex")

man = {r["id"]: r for r in json.loads((ROOT / "data/r7_bench/manifest.json").read_text())["pairs"]}
pairs = json.loads((ROOT / "data/r7_bench/DEV_SUBSETS.json").read_text())["dev_probe30"]
tier = {p: man[p]["complexity"] for p in pairs}

MARKS = [("netlist", "Netlist (SPICE"), ("symbols", "House symbols ("), ("attributes", "Instance attributes to use"),
         ("format", "xschem .sch format"), ("rules", "House rules:\n"), ("note", "# Engineering context\n"),
         ("brief", "# Analysis brief\n"), ("hints", "# Hints: "),
         ("ex_transfer", "# Arrangement of a similar official drawing"),
         ("ex_other", "# Other similar official drawings"), ("ex_v1", "# Exemplars\n"), ("end", "Write the schematic.")]


def sections(text: str) -> dict:
    sysx, u = text.split("\n\n===== user =====\n\n", 1)
    pos, start = {}, 0
    for k, m in MARKS:
        i = u.find(m, start)
        if i >= 0:
            pos[k] = i
            start = i + 1
    order = sorted(pos.items(), key=lambda t: t[1])
    out = {"system": len(sysx), "user_total": len(u)}
    for (k, a), (_k2, b) in zip(order, order[1:] + [("_eof", len(u))]):
        out[k] = b - a
    return out


def load(path):
    rows = {}
    for line in path.read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            rows[r["pair"]] = r
    return rows


def ledger(path):
    rows = defaultdict(list)
    for line in path.read_text().splitlines():
        if line.strip():
            e = json.loads(line)
            step, pid = e["tag"].split(":", 1)
            rows[pid].append({**e, "step": step})
    return rows


def boot_ci(ds, n=2000, seed=0):
    rng = random.Random(seed)
    m = [S.fmean(rng.choice(ds) for _ in ds) for _ in range(n)]
    m.sort()
    return m[int(0.025 * n)], m[int(0.975 * n) - 1]


rec = {a: load(RUN / f"{arm}.jsonl") for a, arm in ARMS.items()}
led = {a: ledger(RUN / f"{arm}_ledger.jsonl") for a, arm in ARMS.items()}
secs = {a: {p: sections((RUN / arm / p / "draft_request.txt").read_text()) for p in pairs} for a, arm in ARMS.items()}

# ---- the request outside the brief is byte-identical across arms (strip the brief section)


def strip_brief(text):
    if "# Analysis brief\n" not in text:
        return text
    a, b = text.split("# Analysis brief\n", 1)
    nxt = min(i for i in (b.find("# Hints: "), b.find("# Arrangement of a similar"), b.find("# Other similar"),
                          b.find("# Exemplars\n"), b.find("Write the schematic.")) if i >= 0)
    return a + b[nxt:]


ident = {a: sum(strip_brief((RUN / arm / p / "draft_request.txt").read_text()) ==
                strip_brief((RUN / ARMS["nobrief"] / p / "draft_request.txt").read_text()) for p in pairs)
         for a, arm in ARMS.items()}

res = {"identical_outside_brief_vs_nobrief": ident}

# ---- per-pair cost rows
rows = []
for a in ARMS:
    for p in pairs:
        r = rec[a][p]
        L = led[a][p]
        fail = [e for e in L if not e["ok"]]
        dr = [e for e in L if e["step"] == "draft" and e["ok"]]
        rep = [e for e in L if e["step"] != "draft" and e["ok"]]
        d0 = dr[0]
        rows.append({
            "arm": a, "pair": p, "tier": tier[p], "n_dev": man[p]["n_dev"],
            "dfx": r["df_named"]["DF_X"], "calls": r["calls"], "n_repairs": len(rep),
            "repair_steps": [e["step"] for e in rep],
            "draft_in": d0["input_tokens"] + d0["cache_read"] + d0["cache_write"],
            "draft_out": d0["output_tokens"], "draft_lat": d0["latency_s"], "draft_api": d0.get("duration_api_s"),
            "draft_stop": d0.get("stop_reason"),
            "rep_in": sum(e["input_tokens"] + e["cache_read"] + e["cache_write"] for e in rep),
            "rep_out": sum(e["output_tokens"] for e in rep), "rep_lat": sum(e["latency_s"] for e in rep),
            "out": r["out_tokens"], "lat": r["model_latency_s"], "time": r["time_s"], "cost": r["cost_usd_notional"],
            "n_failed": len(fail), "failed_lat": sum(e["latency_s"] for e in fail),
            "time_x": r["time_s"] - sum(e["latency_s"] for e in fail),
            "lat_x": r["model_latency_s"] - sum(e["latency_s"] for e in fail),
            "calls_x": r["calls"] - len(fail),
            "cached": r["calls_cached"], "infra": r["calls_infra_failed"], "n_ledger": len(L),
            "sch0": (r["draft"]["rounds"][0] or {}).get("sch_chars"),
            "rounds": [(x["step"], x.get("deliverable"), x.get("label_only"), x.get("n_diffs"), x.get("unreadable"))
                       for x in r["draft"]["rounds"]],
            "deliverable": r["deliverable"], "scored_version": r["scored_version"],
            "sec": secs[a][p], "prompt_chars": r["config"]["prompt_chars"],
            "sections": r["config"]["prompt_sections"],
        })
res["rows"] = rows
R = {(x["arm"], x["pair"]): x for x in rows}


def mean(xs):
    xs = [x for x in xs if x is not None]
    return S.fmean(xs) if xs else None


def med(xs):
    xs = [x for x in xs if x is not None]
    return S.median(xs) if xs else None


# ---- section chars by arm x tier
SEC = ["system", "netlist", "symbols", "attributes", "format", "rules", "note", "brief", "hints", "ex_transfer",
       "ex_other", "end", "user_total"]
anat = {}
for a in ARMS:
    for t in TIERS + ("all",):
        ps = [p for p in pairs if t == "all" or tier[p] == t]
        anat[f"{a}|{t}"] = {k: mean([secs[a][p].get(k, 0) for p in ps]) for k in SEC}
        anat[f"{a}|{t}"]["n_dev_med"] = med([man[p]["n_dev"] for p in ps])
        anat[f"{a}|{t}"]["brief_share"] = mean([secs[a][p].get("brief", 0) / secs[a][p]["user_total"] for p in ps])
        anat[f"{a}|{t}"]["n_with_transfer"] = sum("ex_transfer" in secs[a][p] for p in ps)
        anat[f"{a}|{t}"]["n_with_other"] = sum("ex_other" in secs[a][p] for p in ps)
res["anatomy_chars"] = anat

# ---- tokens of the brief: draft input tokens brief arm - nobrief arm (same pair, rest byte-identical)
btok = {}
for a in ("brief2", "briefv1"):
    per = {p: R[(a, p)]["draft_in"] - R[("nobrief", p)]["draft_in"] for p in pairs}
    perc = {p: secs[a][p].get("brief", 0) for p in pairs}
    ent = {}
    for t in TIERS + ("all",):
        ps = [p for p in pairs if t == "all" or tier[p] == t]
        ent[t] = {"brief_tokens_mean": mean([per[p] for p in ps]), "brief_tokens_min": min(per[p] for p in ps),
                  "brief_tokens_max": max(per[p] for p in ps), "brief_chars_mean": mean([perc[p] for p in ps]),
                  "draft_in_tokens_mean": mean([R[(a, p)]["draft_in"] for p in ps]),
                  "draft_in_nobrief_mean": mean([R[("nobrief", p)]["draft_in"] for p in ps]),
                  "brief_token_share": mean([per[p] / R[(a, p)]["draft_in"] for p in ps]),
                  "chars_per_token": sum(perc[p] for p in ps) / sum(per[p] for p in ps)}
    btok[a] = {"by_tier": ent, "per_pair": per}
res["brief_tokens"] = btok

# ---- cost per arm x tier
cost = {}
for a in ARMS:
    for t in TIERS + ("all",):
        X = [R[(a, p)] for p in pairs if t == "all" or tier[p] == t]
        cost[f"{a}|{t}"] = {
            "n": len(X), "calls_mean": mean([x["calls"] for x in X]), "pairs_with_repair": sum(x["n_repairs"] > 0 for x in X),
            "repairs_total": sum(x["n_repairs"] for x in X),
            "draft_in_mean": mean([x["draft_in"] for x in X]),
            "draft_out_mean": mean([x["draft_out"] for x in X]), "draft_out_median": med([x["draft_out"] for x in X]),
            "draft_lat_mean": mean([x["draft_lat"] for x in X]), "draft_lat_median": med([x["draft_lat"] for x in X]),
            "rep_out_sum": sum(x["rep_out"] for x in X), "rep_lat_sum": sum(x["rep_lat"] for x in X),
            "rep_in_sum": sum(x["rep_in"] for x in X),
            "out_mean": mean([x["out"] for x in X]), "lat_mean": mean([x["lat"] for x in X]),
            "time_mean": mean([x["time"] for x in X]),
            "time_x_mean": mean([x["time_x"] for x in X]), "time_x_median": med([x["time_x"] for x in X]),
            "lat_x_mean": mean([x["lat_x"] for x in X]), "calls_x_mean": mean([x["calls_x"] for x in X]),
            "failed_calls": sum(x["n_failed"] for x in X), "failed_lat": sum(x["failed_lat"] for x in X), "time_median": med([x["time"] for x in X]),
            "cost_mean": mean([x["cost"] for x in X]), "cost_sum": sum(x["cost"] for x in X),
            "sch0_mean": mean([x["sch0"] for x in X]),
            "out_per_s": sum(x["out"] for x in X) / sum(x["lat_x"] for x in X),
            "cached": sum(x["cached"] for x in X), "infra": sum(x["infra"] for x in X),
            "dfx": mean([x["dfx"] for x in X]),
        }
res["cost"] = cost

# ---- paired brief2 - nobrief (and briefv1 - nobrief): draft out tokens, latency, total time, calls


def paired(a, b, key, ps):
    ds = [R[(a, p)][key] - R[(b, p)][key] for p in ps]
    lo, hi = boot_ci(ds)
    return {"n": len(ds), "mean_diff": S.fmean(ds), "ci": [lo, hi], "median_diff": S.median(ds),
            "w": sum(d > 0 for d in ds), "l": sum(d < 0 for d in ds),
            "ratio_of_means": S.fmean(R[(a, p)][key] for p in ps) / S.fmean(R[(b, p)][key] for p in ps)}


pr = {}
for a in ("brief2", "briefv1"):
    for key in ("draft_out", "draft_lat", "out", "lat", "time", "calls", "cost", "sch0", "draft_in", "time_x", "lat_x", "calls_x"):
        for t in TIERS + ("all",):
            ps = [p for p in pairs if t == "all" or tier[p] == t]
            pr[f"{a}-nobrief|{key}|{t}"] = paired(a, "nobrief", key, ps)
res["paired"] = pr

# ---- does brief length predict extra draft output tokens? (Spearman on per-pair differences)
try:
    from scipy.stats import spearmanr
    xs = [btok["brief2"]["per_pair"][p] for p in pairs]
    ys = [R[("brief2", p)]["draft_out"] - R[("nobrief", p)]["draft_out"] for p in pairs]
    zs = [R[("brief2", p)]["dfx"] - R[("nobrief", p)]["dfx"] for p in pairs]
    s1, s2, s3 = spearmanr(xs, ys), spearmanr(xs, zs), spearmanr(ys, zs)
    res["spearman"] = {"brief_tokens_vs_d_draft_out": [float(s1.statistic), float(s1.pvalue)],
                       "brief_tokens_vs_d_dfx": [float(s2.statistic), float(s2.pvalue)],
                       "d_draft_out_vs_d_dfx": [float(s3.statistic), float(s3.pvalue)]}
except Exception as e:  # noqa
    res["spearman"] = str(e)

# ---- repairs: which pairs, why, in which arm
rep = {}
for a in ARMS:
    rep[a] = {p: R[(a, p)]["rounds"] for p in pairs if R[(a, p)]["n_repairs"]}
res["repairs"] = rep
# time decomposition: time - model latency (framework time)
fw = {}
for a in ARMS:
    fw[a] = {"framework_s_mean": mean([R[(a, p)]["time"] - R[(a, p)]["lat"] for p in pairs]),
             "lat_share_of_time": sum(R[(a, p)]["lat"] for p in pairs) / sum(R[(a, p)]["time"] for p in pairs)}
res["framework_time"] = fw
# top time contributors brief2 - nobrief
dd = sorted(((R[("brief2", p)]["time"] - R[("nobrief", p)]["time"], p) for p in pairs), reverse=True)
res["time_diff_top"] = [{"pair": p, "tier": tier[p], "d_time": round(d, 1),
                         "brief2": [R[("brief2", p)]["calls"], R[("brief2", p)]["draft_out"], R[("brief2", p)]["rep_out"],
                                    round(R[("brief2", p)]["draft_lat"], 1), round(R[("brief2", p)]["rep_lat"], 1)],
                         "nobrief": [R[("nobrief", p)]["calls"], R[("nobrief", p)]["draft_out"], R[("nobrief", p)]["rep_out"],
                                     round(R[("nobrief", p)]["draft_lat"], 1), round(R[("nobrief", p)]["rep_lat"], 1)]}
                        for d, p in dd[:8]]
res["sum_time_diff"] = sum(d for d, _ in dd)
(OUT / "anatomy.json").write_text(json.dumps(res, indent=1, default=str))
print("written")
