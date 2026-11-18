import json, statistics as St
from scipy.stats import spearmanr
B = '/home/user/Netlist2Schematic/runs/r7_594528a4/dev/'
arms = {'b2': 'draft_only', 'b1': 'draft_only-briefv1', 'nb': 'draft_only-nobrief'}
TERMS = ["tau_x_abs", "tau_y_pos", "row_ari", "col_ari", "orient_inv", "pair_recall", "port_side", "label_f1"]
R = {}
for k, a in arms.items():
    for l in open(B + a + '.jsonl'):
        r = json.loads(l); R.setdefault(r['pair'], {})[k] = r['df_named']
P = sorted(R)
def contrib(x, y):
    out = {}
    for t in TERMS:
        s = 0.0
        for p in P:
            dx, dy = R[p][x], R[p][y]
            kx, ky = len(dx['df_terms']), len(dy['df_terms'])
            s += (dx[t] / kx if t in dx['df_terms'] else 0) - (dy[t] / ky if t in dy['df_terms'] else 0)
        out[t] = s / len(P)
    return out
tot = St.fmean(R[p]['b2']['DF_X'] - R[p]['nb']['DF_X'] for p in P)
c = contrib('b2', 'nb'); c1 = contrib('b1', 'nb'); c21 = contrib('b2', 'b1')
print(f'DF-X diff b2-nb {tot:+.4f}; sum of contributions {sum(c.values()):+.4f}')
print('term          contrib(b2-nb) contrib(b1-nb) contrib(b2-b1) | mean b2 b1 nb (defined pairs)  w/t/l b2 vs nb')
for t in TERMS:
    vals = {k: [R[p][k][t] for p in P if R[p][k].get(t) is not None] for k in arms}
    d = [R[p]['b2'][t] - R[p]['nb'][t] for p in P if R[p]['b2'].get(t) is not None and R[p]['nb'].get(t) is not None]
    w = sum(x > 1e-9 for x in d); l = sum(x < -1e-9 for x in d)
    print(f"{t:12s} {c[t]:+.4f}        {c1[t]:+.4f}        {c21[t]:+.4f}        | {St.fmean(vals['b2']):.3f} {St.fmean(vals['b1']):.3f} {St.fmean(vals['nb']):.3f} (n={len(vals['b2'])},{len(vals['nb'])})  {w}/{len(d)-w-l}/{l}")
# leave-one-out on row_ari and on DF-X
for t in ('row_ari', 'port_side', 'label_f1', 'col_ari'):
    d = {p: R[p]['b2'][t] - R[p]['nb'][t] for p in P if R[p]['b2'].get(t) is not None and R[p]['nb'].get(t) is not None}
    top = sorted(d.items(), key=lambda kv: kv[1])
    print(t, 'mean diff', round(St.fmean(d.values()), 4), 'without largest |d|:', round(St.fmean([v for k, v in d.items() if k != max(d, key=lambda q: abs(d[q]))]), 4),
          'neg:', [(k, round(v, 2)) for k, v in top if v < -1e-9], 'pos:', [(k, round(v, 2)) for k, v in top[::-1] if v > 1e-9])
cr = {k: St.fmean(R[p][k]['crossings_cand'] for p in P) for k in arms}
print('crossings mean', cr, 'ref', St.fmean(R[p]['b2']['crossings_ref'] for p in P))
print('pairs with crossings diff b2-nb:', [(p, R[p]['b2']['crossings_cand'], R[p]['nb']['crossings_cand']) for p in P if R[p]['b2']['crossings_cand'] != R[p]['nb']['crossings_cand']])
