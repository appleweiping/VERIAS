"""v1-only statements (dropped in v2): follow rates (counted instances) on official / brief2 / nobrief / briefv1."""
import json, sys
from collections import defaultdict
sys.path.insert(0, "/home/user/Netlist2Schematic/src")
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from claim_adherence import ARMS, RUN, load, official, scored, session_of
from n2s.studio.brief import brief_data
from n2s.studio.briefclaims import KIND_TESTS, Geo, check, claims, counts
DROP = ("levels", "levels_order", "branch", "high_fanout", "bias_line", "port_dir")
pairs = json.loads(open("/home/user/Netlist2Schematic/data/r7_bench/DEV_SUBSETS.json").read())["dev_probe30"]
recs = {k: load(RUN / f"{a}.jsonl") for k, a in ARMS.items()}
agg = defaultdict(lambda: defaultdict(lambda: [0, 0]))
for p in pairs:
    s = session_of(p)
    G = {"official": Geo(official(p))}
    for k, a in ARMS.items():
        G[k] = Geo(scored(a, p, recs[k][p])[0])
    for cl in claims(brief_data(s), s.circuit):
        if cl["kind"] not in DROP:
            continue
        t = KIND_TESTS[cl["kind"]][0]
        res = {k: check(cl, g).get(t) for k, g in G.items()}
        if any(v is None for v in res.values()):
            continue
        for k, v in res.items():
            kk, nn = counts(v)
            agg[cl["kind"]][k][0] += kk
            agg[cl["kind"]][k][1] += nn
for kind, d in agg.items():
    print(kind, {k: f"{v[0]}/{v[1]}={v[0]/v[1]:.3f}" for k, v in d.items()})
