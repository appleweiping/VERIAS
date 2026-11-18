import sys, re, json
sys.path.insert(0, '/tmp/claude-0/-home-user-Netlist2Schematic/79ea34ed-bc07-53d1-bb6e-d92aa9db32d6/scratchpad/brief_verdict')
from diag import recs, prep, drawing, official, ARMS
R = recs()
tot = {k: 0 for k in ARMS}; totl = {k: 0 for k in ARMS}
for p in sorted(R):
    ref = prep(official(p)); rl = ref.label_nets or set()
    row = {}
    for k, a in ARMS.items():
        pp = prep(drawing(a, p)); nm = R[p][k]['df_named'].get('net_map') or {}
        g = {nm.get(n, n) for n in (pp.label_nets or set())}
        row[k] = sorted(n for n in g - rl if re.fullmatch(r'n\d+', n))
        tot[k] += len(row[k]); totl[k] += pp.labels
    if any(row.values()):
        print(p, {k: v for k, v in row.items()})
print('auto-net FP labels', tot, 'net label symbols total', totl)
