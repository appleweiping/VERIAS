"""Claims of the brief (v1 claim set + brief-v2 R8 items) checked on the official drawing and each arm's scored
drawing, all 30 probe pairs (adapted from scripts/r7/analyze_r5.py drafts_claims)."""
import json, sys
sys.path.insert(0, '/home/user/Netlist2Schematic/src'); sys.path.insert(0, '/home/user/Netlist2Schematic/scripts/r7')
sys.path.insert(0, '/tmp/claude-0/-home-user-Netlist2Schematic/79ea34ed-bc07-53d1-bb6e-d92aa9db32d6/scratchpad/brief_verdict')
from pathlib import Path
import analyze_r5 as A
from n2s.studio.brief import brief_data, conventions, _circuit
from n2s.studio import brief2 as B2
from n2s.studio.brief import brief as brief_v1
from n2s.studio.briefclaims import KIND_TESTS, Geo, check, claims, counts
from n2s.drawing import Drawing
from briefs import brief_text
ROOT = Path('/home/user/Netlist2Schematic'); RUN = ROOT / 'runs/r7_594528a4/dev'
ARMS = {'b2': 'draft_only', 'b1': 'draft_only-briefv1', 'nb': 'draft_only-nobrief'}
man = A.manifest()
pairs = sorted(p.name for p in (RUN / 'draft_only').iterdir() if p.is_dir())
conv = conventions()
V2_DROPPED = ("levels", "levels_order", "branch", "high_fanout", "bias_line", "port_dir")
rows, same2, same1 = [], 0, 0
for p in pairs:
    s = A.session_of(p)
    b2txt, b1txt = B2.brief(s, conv=conv), brief_v1(s)
    same2 += brief_text('draft_only', p).strip().endswith(b2txt.strip())
    same1 += brief_text('draft_only-briefv1', p).strip().endswith(b1txt.strip())
    data = brief_data(s)
    G = {'off': Geo(A.official(p))}
    for k, a in ARMS.items():
        G[k] = Geo(Drawing.from_json((RUN / a / p / 'final' / 'drawing.json').read_text()))
    cls = claims(data, s.circuit)
    # v2 shows at most 4 signal paths / 4 feedback lines; v1 6 / 6 (claims() takes 6)
    nsig = nfb = 0
    for cl in cls:
        k = cl['kind']
        in_v2 = k not in V2_DROPPED
        if k == 'signal_path':
            nsig += 1; in_v2 = nsig <= B2.MAX_SIGNAL
        if k == 'feedback':
            nfb += 1; in_v2 = nfb <= B2.MAX_FEEDBACK
        if k == 'function':
            r = B2._rate(conv, B2.FUNCTION_KEY, cl['qual']); in_v2 = bool(r and r[0] >= B2.FUNCTION_MIN_PRECISION)
        test = KIND_TESTS[k][0]
        res = {a: check(cl, g, circuit_type=man[p]['type']).get(test) for a, g in G.items()}
        res = {a: counts(v) for a, v in res.items() if v is not None}
        if 'off' not in res:
            continue
        what = {x: v for x, v in cl.items() if x in ('a', 'b', 't', 'ref', 'lo', 'up', 'net', 'dev', 'd', 'n', 'p', 'dir', 'outs', 'pair', 'users', 'devs')}
        rows.append({'pair': p, 'kind': k, 'qual': cl['qual'], 'test': test, 'in_v2': in_v2, 'in_v1': True, 'what': what, **{a: list(v) for a, v in res.items()}})
    # extra tests of v1 claims: mirrored halves for mirrors (R8 'as mirror images'), diff pair mirrored only
    for cl in cls:
        if cl['kind'] in ('mirror', 'mirror_load'):
            res = {}
            for a, g in G.items():
                outs = [o for o in cl['outs'] if o in g.c]
                if cl['ref'] in g.c and outs:
                    gr = g.o[cl['ref']].get('gate')
                    res[a] = (sum(bool(gr and g.o[o].get('gate') and g.o[o]['gate'] != gr) for o in outs), len(outs))
            if 'off' in res:
                rows.append({'pair': p, 'kind': cl['kind'] + '_mirrored', 'qual': cl['qual'], 'test': 'opposite_gates', 'in_v2': True, 'in_v1': False,
                             'what': {'ref': cl['ref'], 'outs': cl['outs']}, **{a: list(v) for a, v in res.items()}})
    # R8 items of v2
    c = _circuit(s)
    for it in B2.r8_items(c, data, conv):
        res = {}
        for a, g in G.items():
            if it['kind'] == 'common_gate_pair' and g.has(it['a'], it['b']):
                ga, gb = g.o[it['a']].get('gate'), g.o[it['b']].get('gate')
                res[a] = (int(g.level(it['a'], it['b']) and bool(ga and gb and ga != gb)), 1)
            elif it['kind'] == 'stage_bridge' and g.has(it['device'], it['stage']):
                dx = g.c[it['device']][0] - g.c[it['stage']][0]; dy = g.c[it['device']][1] - g.c[it['stage']][1]
                res[a] = (int((dx * dx + dy * dy) ** 0.5 <= 1.5), 1)
            elif it['kind'] == 'converter' and it['inductor'] in g.o:
                res[a] = (int(g.o[it['inductor']].get('axis') == 'H'), 1)
        if 'off' in res:
            rows.append({'pair': p, 'kind': 'r8_' + it['kind'], 'qual': '-', 'test': 'r8', 'in_v2': True, 'in_v1': False,
                         'what': {x: it[x] for x in ('a', 'b', 'device', 'stage', 'inductor') if x in it}, **{a: list(v) for a, v in res.items()}})
print('brief v2 rebuilt == saved:', same2, '/', len(pairs), '; v1:', same1)
json.dump(rows, open(sys.argv[1], 'w'), indent=0)
