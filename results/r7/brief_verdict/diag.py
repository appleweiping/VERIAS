"""Per-pair geometry diagnostic: rows, columns, orientation, port sides and label nets of the official drawing and
each arm's scored drawing (name-bound; net map from the record's df_named)."""
import json, sys
sys.path.insert(0, '/home/user/Netlist2Schematic/src')
from pathlib import Path
from n2s import fidelity as F
from n2s.drawing import Drawing
ROOT = Path('/home/user/Netlist2Schematic')
RUN = ROOT / 'runs/r7_594528a4/dev'
BENCH = ROOT / 'data/external/r7_bench'
ARMS = {'b2': 'draft_only', 'b1': 'draft_only-briefv1', 'nb': 'draft_only-nobrief'}

def recs():
    R = {}
    for k, a in ARMS.items():
        for l in open(RUN / f'{a}.jsonl'):
            r = json.loads(l); R.setdefault(r['pair'], {})[k] = r
    return R

def prep(dr):
    return F._Prep(*F._resolved(dr))

def drawing(arm, p):
    return Drawing.from_json((RUN / arm / p / 'final' / 'drawing.json').read_text())

def official(p):
    return Drawing.from_json((BENCH / p / 'reference.json').read_text())

def grid(pp, names):
    rr = F.cluster_ranks({k: pp.centers[k][1] / pp.pitch for k in names}, F.TIE)
    cc = F.cluster_ranks({k: pp.centers[k][0] / pp.pitch for k in names}, F.TIE)
    return rr, cc

def short(desc):
    if 'gate' in desc: return f"g{desc['gate'] or '-'}{desc['drain'] or ''}"
    if 'axis' in desc: return f"{desc['axis']}{(desc.get('first') or '')[:1]}"
    return '?'

def show(p, R):
    ref = prep(official(p))
    names = sorted(ref.d.devices)
    P = {'off': ref}
    for k, a in ARMS.items():
        P[k] = prep(drawing(a, p))
    print(f'################ {p}  DF-X b2 {R[p]["b2"]["df_named"]["DF_X"]:.3f} b1 {R[p]["b1"]["df_named"]["DF_X"]:.3f} nb {R[p]["nb"]["df_named"]["DF_X"]:.3f}')
    TERMS = F.DF_TERMS
    for k in ('b2', 'b1', 'nb'):
        d = R[p][k]['df_named']
        print(f'  {k}: ' + ' '.join(f"{t[:7]}={d[t]:.2f}" if d.get(t) is not None else f"{t[:7]}=--" for t in TERMS)
              + f" | lab tp/fp/fn {d.get('label_tp')}/{d.get('label_fp')}/{d.get('label_fn')} cross {d.get('crossings_cand')}/{d.get('crossings_ref')}")
    for k, pp in P.items():
        common = [n for n in names if n in pp.centers]
        rr, cc = grid(pp, common)
        rows = {}
        for n in common:
            rows.setdefault(rr[n], []).append(n)
        desc = pp.desc
        line = ' / '.join(' '.join(f"{n}[c{cc[n]}{short(desc[n])}]" for n in sorted(v, key=lambda n: cc[n])) for _, v in sorted(rows.items()))
        print(f'  {k:3s} rows: {line}')
    # port sides and labels
    for k, pp in P.items():
        nm = {} if k == 'off' else R[p][k]['df_named'].get('net_map') or {}
        sides = {nm.get(n, n): ''.join(sorted(s)) for n, s in pp.sides.items()}
        labs = sorted(nm.get(n, n) for n in (pp.label_nets or set()))
        print(f'  {k:3s} sides: {dict(sorted(sides.items()))}  labelnets: {labs}  netlabels={pp.labels} markers={pp.markers}')

if __name__ == '__main__':
    R = recs()
    for p in sys.argv[1:]:
        show(p, R)
