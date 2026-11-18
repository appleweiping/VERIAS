"""Mechanism metrics per arm and pair (gate-only ports drawn inside, same-level row share), over the 594528a4 arms
and the b0577d19 / LLM-direct arms (noise baseline: arms that differ in no brief text). Read-only."""
import json, sys
from collections import defaultdict, Counter
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, '/home/user/Netlist2Schematic/src')
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rv_claims import RUNS, jl, drawing_of, official, ROOT, BENCH
from n2s import fidelity as F
from n2s.bench7 import load_design
from n2s.recognize import recognize
from n2s.studio.brief import brief_data
from n2s.studio.briefclaims import Geo, check, claims, counts
pairs = json.loads((ROOT / 'data/r7_bench/DEV_SUBSETS.json').read_text())['dev_probe30']
ARMS = ['brief2', 'nobrief', 'briefv1', 'old_v1', 'old_noprior', 'old_noex', 'old_nobrief', 'old_norules', 'llmdirect']
out = {}
for p in pairs:
    deck = (BENCH / p / 'input.sp').read_text()
    c = load_design(deck, p, flatten=False)
    s = SimpleNamespace(circuit=c, st=recognize(c), deck_text=deck, name=p)
    D = brief_data(s)
    gonly = [x['net'] for x in D['facts']['ports'] if 'drives gates only' in x['topology'] and 'rail' not in x['class']]
    lv = [cl for cl in claims(D, c) if cl['kind'] == 'levels']
    dr = {'off': F._Prep(*F._resolved(official(p)))}
    G = {'off': Geo(official(p))}
    for a in ARMS:
        d = drawing_of(a, p)
        if d is None:
            continue
        dr[a] = F._Prep(*F._resolved(d)); G[a] = Geo(d)
    ent = {'gonly': gonly, 'inside': {}, 'missing': {}, 'level_same': {}, 'level_n': None}
    # official side of each gate-only port: via record net_map of brief2 (official names may differ)
    for a, pp in dr.items():
        ins = mis = 0
        for n in gonly:
            if a == 'off':
                nm = jl(str(RUNS['brief2']) + '.jsonl')[p]['df_named'].get('net_map') or {}
                n2 = nm.get(n, n)
            else:
                n2 = n
            cs = pp.sides.get(n2) or pp.sides_any.get(n2) or set()
            if not cs:
                mis += 1
            elif cs == {'I'}:
                ins += 1
        ent['inside'][a] = ins; ent['missing'][a] = mis
    for cl in lv:
        for a, g in G.items():
            r = check(cl, g).get('same_row')
            if r is not None:
                k, n = counts(r)
                ent['level_same'][a] = (k, n)
    out[p] = ent
    print(p, len(gonly), ent['inside'], {a: v for a, v in ent['level_same'].items()})
json.dump(out, open('rv_mech.json', 'w'), indent=1)
