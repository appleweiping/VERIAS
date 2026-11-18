"""Gate-only ports (brief Facts '[...; drives gates only]') that the official drawing shows on a side: how many
each arm draws inside (side I only), and port_side hits, on the verdict's basis (67 ports)."""
import json, sys
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, '/home/user/Netlist2Schematic/src'); sys.path.insert(0, str(Path(__file__).resolve().parent))
from rv_claims import RUNS, jl, drawing_of, official, ROOT, BENCH
from n2s import fidelity as F
from n2s.bench7 import load_design
from n2s.recognize import recognize
from n2s.studio.brief import brief_data
pairs = json.loads((ROOT / 'data/r7_bench/DEV_SUBSETS.json').read_text())['dev_probe30']
R = {a: jl(str(p) + '.jsonl') for a, p in RUNS.items()}
tot, ins, hit, per = 0, {a: 0 for a in RUNS}, {a: 0 for a in RUNS}, {}
for p in pairs:
    deck = (BENCH / p / 'input.sp').read_text()
    c = load_design(deck, p, flatten=False)
    D = brief_data(SimpleNamespace(circuit=c, st=recognize(c), deck_text=deck, name=p))
    gonly = {x['net'] for x in D['facts']['ports'] if 'drives gates only' in x['topology'] and 'rail' not in x['class']}
    ref = F._Prep(*F._resolved(official(p)))
    rs = {n: s - {'I'} for n, s in ref.sides.items() if s - {'I'}}
    preps = {a: F._Prep(*F._resolved(drawing_of(a, p))) for a in RUNS}
    per[p] = {a: 0 for a in RUNS}
    for n, sides in rs.items():
        # official net n -> candidate (deck) net through each arm's own net map
        for a in RUNS:
            nm = R[a][p]['df_named'].get('net_map') or {}
            inv = {r: cc for cc, r in nm.items()}
            cn = inv.get(n)
            if a == 'brief2':
                is_g = cn in gonly
                if is_g: tot += 1
            if not (inv.get(n) in gonly if 'brief2' else False):
                pass
        cn2 = {r: cc for cc, r in (R['brief2'][p]['df_named'].get('net_map') or {}).items()}.get(n)
        if cn2 not in gonly:
            continue
        for a in RUNS:
            nm = R[a][p]['df_named'].get('net_map') or {}
            cn = {r: cc for cc, r in nm.items()}.get(n)
            pp = preps[a]
            cs = (pp.sides.get(cn) or pp.sides_any.get(cn) or set()) if cn is not None else set()
            if cs and not (cs - {'I'}):
                ins[a] += 1; per[p][a] += 1
            hit[a] += bool((cs - {'I'}) & sides)
print('gate-only ports with an official side:', tot)
for a in RUNS:
    print(f'  {a:12s} inside {ins[a]:2d}/{tot}  side hit {hit[a]:2d}/{tot}')
json.dump({'tot': tot, 'inside': ins, 'hit': hit, 'per': per}, open('rv_ports.json', 'w'), indent=1)
