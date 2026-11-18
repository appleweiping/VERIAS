import json, sys, re
from collections import Counter, defaultdict
sys.path.insert(0, '/home/user/Netlist2Schematic/src'); sys.path.insert(0, '/home/user/Netlist2Schematic/scripts/r7')
sys.path.insert(0, '/tmp/claude-0/-home-user-Netlist2Schematic/79ea34ed-bc07-53d1-bb6e-d92aa9db32d6/scratchpad/brief_verdict')
import analyze_r5 as A
from diag import recs, prep, drawing, official, ARMS
from n2s.studio.brief import brief_data
R = recs()
pairs = sorted(R)
port_rows, lab = [], defaultdict(Counter)
for p in pairs:
    s = A.session_of(p); D = brief_data(s)
    pcls = {x['net']: (x['class'], x['topology']) for x in D['facts']['ports']}
    rails = set(D['facts']['rails']['supply']) | set(D['facts']['rails']['ground'])
    rl = set(D['facts'].get('rail_like') or [])
    ref = prep(official(p))
    P = {k: prep(drawing(a, p)) for k, a in ARMS.items()}
    rs = {n: s_ - {'I'} for n, s_ in ref.sides.items() if s_ - {'I'}}
    for n, sides in rs.items():
        row = {'pair': p, 'net': n, 'cls': pcls.get(n, ('rail?' if n in rails else 'notport', ''))[0], 'topo': pcls.get(n, ('', ''))[1], 'off': ''.join(sorted(sides))}
        for k, pp in P.items():
            nm = R[p][k]['df_named'].get('net_map') or {}
            inv = {r: c for c, r in nm.items()}
            cn = inv.get(n)
            cs = ((pp.sides.get(cn) or pp.sides_any.get(cn) or set()) - {'I'}) if cn is not None else set()
            row[k] = ''.join(sorted(cs)); row[k + '_hit'] = bool(cs & sides)
        port_rows.append(row)
    # labels by class
    rl_ref = ref.label_nets or set()
    for k, pp in P.items():
        nm = R[p][k]['df_named'].get('net_map') or {}
        if pp.label_nets is None: continue
        g = {nm.get(n, '?' + n) for n in pp.label_nets}
        for n in g | rl_ref:
            c = 'rail' if n in rails or n in ('0', 'GND', 'gnd') else 'rail_like' if n in rl else 'port' if n in pcls else 'auto' if re.fullmatch(r'n\d+', n) else 'named'
            if n in g and n in rl_ref: lab[(k, c)]['tp'] += 1
            elif n in g: lab[(k, c)]['fp'] += 1
            else: lab[(k, c)]['fn'] += 1
json.dump(port_rows, open(sys.argv[1], 'w'), indent=0)
print('PORT SIDES: hits by class (b2 / b1 / nb / n)')
by = defaultdict(lambda: Counter())
for r in port_rows:
    key = r['cls'] + ('|gates-only' if 'drives gates only' in r['topo'] else '')
    by[key]['n'] += 1
    for k in ARMS: by[key][k] += r[k + '_hit']
for k, c in sorted(by.items()):
    print(f"  {k:28s} n={c['n']:3d}  b2 {c['b2']/c['n']:.2f}  b1 {c['b1']/c['n']:.2f}  nb {c['nb']/c['n']:.2f}")
print('nets where b2 misses and nb hits:')
for r in port_rows:
    if r['nb_hit'] and not r['b2_hit']: print('  ', r['pair'], r['net'], r['cls'], r['topo'][:30], 'off', r['off'], 'b2', r['b2'] or '-', 'b1', r['b1'] or '-', 'nb', r['nb'])
print('nets where b2 hits and nb misses:')
for r in port_rows:
    if r['b2_hit'] and not r['nb_hit']: print('  ', r['pair'], r['net'], r['cls'], r['topo'][:30], 'off', r['off'], 'b2', r['b2'], 'b1', r['b1'] or '-', 'nb', r['nb'] or '-')
print('LABEL NETS by class (tp/fp/fn):')
for c in ('rail', 'rail_like', 'port', 'named', 'auto'):
    print('  ', c, '  '.join(f"{k}: {lab[(k, c)]['tp']}/{lab[(k, c)]['fp']}/{lab[(k, c)]['fn']}" for k in ARMS))
