import json, sys
rows = json.load(open(sys.argv[1]))
pp = json.load(open(sys.argv[2]))
M = 0.05
def fr(v): return v[0] / v[1]
for p in sys.argv[3:]:
    d = pp[p]['b2']['DF_X'] - pp[p]['nb']['DF_X']
    print(f'=== {p} b2-nb {d:+.3f}  (statement off/b2/b1/nb; * = shown in v2)')
    for r in rows:
        if r['pair'] != p or not all(a in r for a in ('off', 'b2', 'b1', 'nb')):
            continue
        o, x, z, y = fr(r['off']), fr(r['b2']), fr(r['b1']), fr(r['nb'])
        if abs(x - y) <= M:
            continue
        tag = 'b2>nb' if x > y else 'nb>b2'
        good = (abs(x - o) < abs(y - o))
        w = r['what']; ws = ','.join(f"{k}={v}" for k, v in w.items() if k not in ('devs',)) if w else ''
        if 'devs' in w and r['kind'] in ('signal_path', 'branch'): ws = '>'.join(w['devs'])
        print(f"  {'*' if r['in_v2'] else ' '} {r['kind']}[{r['qual']}] {ws[:90]}: {o:.2f}/{x:.2f}/{z:.2f}/{y:.2f} n={r['off'][1]} {tag} {'b2 closer' if good else 'nb closer'}")
