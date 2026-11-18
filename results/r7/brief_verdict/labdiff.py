import sys
sys.path.insert(0, '/tmp/claude-0/-home-user-Netlist2Schematic/79ea34ed-bc07-53d1-bb6e-d92aa9db32d6/scratchpad/brief_verdict')
from diag import recs, prep, drawing, official, ARMS
R = recs()
for p in sys.argv[1:]:
    ref = prep(official(p)); rl = ref.label_nets
    out = {}
    for k, a in ARMS.items():
        pp = prep(drawing(a, p)); nm = R[p][k]['df_named'].get('net_map') or {}
        out[k] = {nm.get(n, '?' + n) for n in (pp.label_nets or set())}
    print(p, 'official', sorted(rl))
    for k in ARMS:
        print('   ', k, 'TP', sorted(out[k] & rl), 'FP', sorted(out[k] - rl), 'FN', sorted(rl - out[k]), 'f1', R[p][k]['df_named']['label_f1'])
