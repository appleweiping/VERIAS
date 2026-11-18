"""Paired DF-X (v2 and v1) recomputed from the records; noise baseline from arm pairs without a brief difference."""
import json, sys, random, statistics as S, math
from pathlib import Path
sys.path.insert(0, '/home/user/Netlist2Schematic/scripts/r7'); sys.path.insert(0, '/home/user/Netlist2Schematic/src')
from analyze7 import boot_ci, wilcoxon_p, sign_p
from rv_claims import RUNS, jl, ROOT
pairs = json.loads((ROOT / 'data/r7_bench/DEV_SUBSETS.json').read_text())['dev_probe30']
man = {r['id']: r for r in json.loads((ROOT / 'data/r7_bench/manifest.json').read_text())['pairs']}
R = {a: jl(str(p) + '.jsonl') for a, p in RUNS.items()}
r5 = json.load(open(ROOT / 'results/r7/r5_knobs.json'))['knobs']['arms']
def v(a, p, ver):
    d = R[a][p]['df_named']
    if ver == 2:
        return d['DF_X'] if d.get('dfx_version') == 2 else None
    return d.get('DF_X_v1', d['DF_X']) if d.get('dfx_version') == 2 else d['DF_X']
def term(a, p, t):
    return R[a][p]['df_named'].get(t)
def stats(ds):
    lo, hi = boot_ci(ds)
    return dict(n=len(ds), mean=S.fmean(ds), sd=S.stdev(ds), ci=(lo, hi), w=sum(x > 1e-9 for x in ds), t=sum(abs(x) <= 1e-9 for x in ds),
                l=sum(x < -1e-9 for x in ds), wil=wilcoxon_p(ds), sign=sign_p(ds))
def show(name, ds):
    s = stats(ds)
    print(f"{name:55s} n={s['n']} mean {s['mean']:+.4f} CI [{s['ci'][0]:+.3f}, {s['ci'][1]:+.3f}] sd {s['sd']:.4f} W/T/L {s['w']}/{s['t']}/{s['l']} wil {s['wil'] and round(s['wil'],3)} sign {round(s['sign'],3)}")
    return s
print('== v2, same commit 594528a4 ==')
out = {}
for A, B in [('brief2', 'nobrief'), ('briefv1', 'nobrief'), ('brief2', 'briefv1')]:
    out[f'{A}-{B}_v2'] = show(f'{A} - {B} (v2)', [v(A, p, 2) - v(B, p, 2) for p in pairs])
print('== v2, b0577d19 (r5_knobs per-pair diffs vs old draft_only = v1 brief) ==')
for k in ['draft_only-noprior', 'draft_only-noex', 'draft_only-nobrief', 'draft_only-norules', 'llm_direct']:
    ds = [r5[k]['per_pair_v2'][p] for p in pairs]
    out[f'old {k}_v2'] = show(f'old {k} - old draft_only (v2)', ds)
print('== v1 DF-X (all records carry it) ==')
for A, B in [('brief2', 'nobrief'), ('old_noprior', 'old_v1'), ('old_nobrief', 'nobrief'), ('llmdirect', 'nobrief'), ('old_nobrief', 'llmdirect'), ('briefv1', 'old_v1'), ('old_noprior', 'old_noex')]:
    out[f'{A}-{B}_v1'] = show(f'{A} - {B} (v1)', [v(A, p, 1) - v(B, p, 1) for p in pairs])
# term decomposition of brief2 - nobrief (contribution to DF-X: per pair, term diff / number of defined terms)
TERMS = ["tau_x_abs", "tau_y_pos", "row_ari", "col_ari", "orient_inv", "pair_recall", "port_side", "label_f1"]
print('== term contributions to brief2 - nobrief DF-X v2 (per pair diff / n defined terms, averaged) ==')
for t in TERMS:
    cs, raw = [], []
    for p in pairs:
        a, b = R['brief2'][p]['df_named'], R['nobrief'][p]['df_named']
        na = sum(a.get(x) is not None for x in TERMS); nb = sum(b.get(x) is not None for x in TERMS)
        ca = (a.get(t) / na) if a.get(t) is not None else 0.0; cb = (b.get(t) / nb) if b.get(t) is not None else 0.0
        cs.append(ca - cb)
        if a.get(t) is not None and b.get(t) is not None: raw.append(a[t] - b[t])
    lo, hi = boot_ci(cs)
    print(f"  {t:12s} contribution {S.fmean(cs):+.4f} [{lo:+.4f}, {hi:+.4f}]  raw mean diff {S.fmean(raw):+.3f} over {len(raw)} pairs; pairs differing {sum(abs(x)>1e-9 for x in raw)}")
# label_f1 and port_side per pair
for t in ('label_f1', 'port_side'):
    rows = [(p, term('brief2', p, t), term('nobrief', p, t), term('briefv1', p, t)) for p in pairs if term('brief2', p, t) is not None]
    print(t, 'pairs where brief2 != nobrief:', [(p, round(a, 2), round(b, 2), round(c, 2) if c is not None else None) for p, a, b, c in rows if abs(a - b) > 1e-9])
# port_side across all arms (noise)
print('port_side means (pairs where defined):')
for a in RUNS:
    xs = [term(a, p, 'port_side') for p in pairs if term(a, p, 'port_side') is not None]
    print(f'  {a:12s} {S.fmean(xs):.3f} n={len(xs)}')
print('label_f1 v2 means (594528a4 arms) / v1 label_f1 all arms:')
for a in RUNS:
    xs = [R[a][p]['df_named'].get('v1', R[a][p]['df_named']).get('label_f1') if R[a][p]['df_named'].get('dfx_version') == 2 else R[a][p]['df_named'].get('label_f1') for p in pairs]
    xs = [x for x in xs if x is not None]
    print(f'  {a:12s} v1 label_f1 {S.fmean(xs):.3f} n={len(xs)}')
# by tier
print('== brief2 - nobrief by tier / source (v2) ==')
for key in ('complexity', 'source'):
    g = {}
    for p in pairs: g.setdefault(man[p][key], []).append(p)
    for k, ps in sorted(g.items()):
        ds = [v('brief2', p, 2) - v('nobrief', p, 2) for p in ps]
        print(f'  {key}={k:16s} n={len(ps):2d} mean {S.fmean(ds):+.4f}')
# MDE
sd = out['brief2-nobrief_v2']['sd']
for n in (30, 60, 90, 180):
    print(f'MDE (80% power, two-sided 5%) n={n}: {2.8 * sd / math.sqrt(n):.4f}')
json.dump(out, open('rv_dfx.json', 'w'), indent=1, default=str)
