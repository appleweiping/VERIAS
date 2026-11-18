"""Claim-level discordance between pairs of drafts of the same pair: brief2 vs nobrief against comparisons where
the brief text does not differ (noise baseline). Reads rv_claims_all.json."""
import json, collections, itertools, random, statistics as S
R = json.load(open('rv_claims_all.json'))['rows']
def comp(A, B, rows=R):
    rr = [r for r in rows if r['f'].get(A) is not None and r['f'].get(B) is not None]
    a_only = [r for r in rr if r['f'][A] and not r['f'][B]]
    b_only = [r for r in rr if r['f'][B] and not r['f'][A]]
    ah = sum(r['f']['off'] for r in a_only); bh = sum(r['f']['off'] for r in b_only)
    net = ah + (len(b_only) - bh) - (len(a_only) - ah) - bh
    return dict(n=len(rr), disc=len(a_only) + len(b_only), a_only=len(a_only), b_only=len(b_only),
                a_only_off=ah, b_only_off=bh, net=net,
                fol_a=sum(r['f'][A] for r in rr), fol_b=sum(r['f'][B] for r in rr),
                agree_off_a=sum(r['f'][A] == r['f']['off'] for r in rr), agree_off_b=sum(r['f'][B] == r['f']['off'] for r in rr),
                pairs_cov=len({r['pair'] for r in rr}))
C = [('brief2', 'nobrief', 'brief text differs (v2 vs none), same commit'),
     ('briefv1', 'nobrief', 'brief text differs (v1 vs none), same commit'),
     ('brief2', 'briefv1', 'brief v2 vs v1, same commit'),
     ('old_v1', 'old_noprior', 'b0577d19: same v1 brief, hints differ (no effect measured)'),
     ('old_v1', 'old_noex', 'b0577d19: same v1 brief, exemplars differ'),
     ('old_noprior', 'old_noex', 'b0577d19: same v1 brief, hints vs exemplars'),
     ('old_v1', 'old_norules', 'b0577d19: same v1 brief, house rules differ'),
     ('old_nobrief', 'nobrief', 'no brief in both, b0577d19 vs 594528a4 (hints/ex/rules changed)'),
     ('llmdirect', 'nobrief', 'no brief in both; LLM-direct vs draft_only-nobrief'),
     ('old_nobrief', 'llmdirect', 'no brief in both; b0577d19 nobrief vs LLM-direct'),
     ('briefv1', 'old_v1', 'v1 brief in both, 594528a4 vs b0577d19')]
out = {}
for a, b, why in C:
    c = comp(a, b); out[f'{a}|{b}'] = {**c, 'why': why}
    print(f"{a:12s} {b:12s} n={c['n']:3d} pairs={c['pairs_cov']:2d} disc={c['disc']:3d} ({c['disc']/c['n']:.3f})  A-only {c['a_only']:2d} (off {c['a_only_off']:2d})  B-only {c['b_only']:2d} (off {c['b_only_off']:2d})  net(A-B vs off) {c['net']:+3d}  agree_off {c['agree_off_a']}/{c['agree_off_b']}  | {why}")
# bootstrap over pairs of the brief2 - nobrief net and of agreement-with-official difference
pairs = sorted({r['pair'] for r in R})
by = collections.defaultdict(list)
for r in R: by[r['pair']].append(r)
def net_of(rows, A, B):
    return comp(A, B, rows)['net']
rng = random.Random(0); nets = []
for _ in range(2000):
    smp = [r for p in (rng.choice(pairs) for _ in pairs) for r in by[p]]
    nets.append(net_of(smp, 'brief2', 'nobrief'))
nets.sort(); print('brief2-nobrief net bootstrap over pairs 95%:', nets[50], nets[1949])
# per tier
for t in ('simple', 'medium', 'complex'):
    rr = [r for r in R if r['tier'] == t]
    c = comp('brief2', 'nobrief', rr); print(t, 'claims', c['n'], 'net', c['net'], 'disc', c['disc'])
json.dump(out, open('rv_noise_claims.json', 'w'), indent=1)
