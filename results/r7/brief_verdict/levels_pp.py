import json, sys
sys.path.insert(0, "/home/user/Netlist2Schematic/src")
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from claim_adherence import ARMS, RUN, load, official, scored, session_of
from n2s.studio.brief import brief_data
from n2s.studio.briefclaims import Geo, check, claims, counts
from scipy.stats import spearmanr
pairs = json.loads(open("/home/user/Netlist2Schematic/data/r7_bench/DEV_SUBSETS.json").read())["dev_probe30"]
recs = {k: load(RUN / f"{a}.jsonl") for k, a in ARMS.items()}
xs, ys, zs = [], [], []
for p in pairs:
    s = session_of(p)
    G = {"official": Geo(official(p))}
    for k, a in ARMS.items():
        G[k] = Geo(scored(a, p, recs[k][p])[0])
    for cl in claims(brief_data(s), s.circuit):
        if cl["kind"] != "levels":
            continue
        res = {k: check(cl, g).get("same_row") for k, g in G.items()}
        if any(v is None for v in res.values()):
            continue
        r = {k: counts(v)[0] / counts(v)[1] for k, v in res.items()}
        n = counts(res["official"])[1]
        dra = recs["brief2"][p]["df_named"]["row_ari"] - recs["nobrief"][p]["df_named"]["row_ari"]
        dd = recs["brief2"][p]["df_named"]["DF_X"] - recs["nobrief"][p]["df_named"]["DF_X"]
        xs.append(r["brief2"] - r["nobrief"]); ys.append(dra); zs.append(dd)
        print(p, n, {k: round(v, 3) for k, v in r.items()}, "d_row_ari", round(dra, 3), "dDFX", round(dd, 3))
print("n", len(xs), "pairs with b2>nb", sum(x > 1e-9 for x in xs), "b2<nb", sum(x < -1e-9 for x in xs))
print("spearman pull vs d_row_ari", spearmanr(xs, ys), "vs dDFX", spearmanr(xs, zs))
import statistics as S
print("mean per-pair pull", S.fmean(xs))
