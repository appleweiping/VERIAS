import sys, json
sys.path.insert(0, '/home/user/Netlist2Schematic/src')
sys.path.insert(0, '/tmp/claude-0/-home-user-Netlist2Schematic/79ea34ed-bc07-53d1-bb6e-d92aa9db32d6/scratchpad/brief_verdict')
from n2s import fidelity as F
from diag import drawing, ARMS, recs
R = recs(); out = {}
pp = json.load(open('/tmp/claude-0/-home-user-Netlist2Schematic/79ea34ed-bc07-53d1-bb6e-d92aa9db32d6/scratchpad/brief_verdict/perpair.json'))
for p in pp:
    D = {k: drawing(a, p) for k, a in ARMS.items()}
    s = {}
    for x, y in (('b2', 'nb'), ('b1', 'nb'), ('b2', 'b1')):
        dm = {n: n for n in D[x].devices if n in D[y].devices}
        try:
            s[f'{x}~{y}'] = F.score(D[x], D[y], dm)['DF_X']
        except Exception as e:
            s[f'{x}~{y}'] = None
    out[p] = s
    d = pp[p]['b2']['DF_X'] - pp[p]['nb']['DF_X']
    best = max(s, key=lambda k: s[k] if s[k] is not None else -9)
    print(f"{p:28s} b2-nb {d:+.3f}  " + '  '.join(f"{k} {v:.3f}" if v is not None else f"{k} --" for k, v in s.items()) + f"  closest: {best}")
json.dump(out, open(sys.argv[1], 'w'), indent=1)
