import json, sys
from collections import defaultdict
rows = json.load(open(sys.argv[1]))
A = ['off', 'b2', 'b1', 'nb']
agg = defaultdict(lambda: {a: [0, 0] for a in A})
for r in rows:
    if not all(a in r for a in A):
        continue
    key = (r['kind'], 'v2' if r['in_v2'] else 'v1only')
    for a in A:
        agg[key][a][0] += r[a][0]; agg[key][a][1] += r[a][1]
print(f"{'kind':28s} {'shown':6s} {'n':>5s} " + ' '.join(f'{a:>6s}' for a in A))
for (k, sh), v in sorted(agg.items(), key=lambda t: (t[0][1], t[0][0])):
    n = v['off'][1]
    print(f"{k:28s} {sh:6s} {n:5d} " + ' '.join(f"{v[a][0]/v[a][1]:6.2f}" if v[a][1] else '    --' for a in A))
