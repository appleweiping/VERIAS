"""Round 6c: offline selection-rule study on DEVELOPMENT data (no model calls): among the recorded plan samples of
each circuit, which reference-free rule picks the drawing that agrees best with the official one, and which carries
fewer warnings? Rules: house (lowest house score), consensus (MBR over the samples' arrangements), and hybrids that
apply consensus only among the samples whose house score is within a margin of the best.

  python scripts/r6c_selection_study.py runs/r6b_final plan_bo4 results/r6b/final/eval_test.jsonl \
         results/r6b/selection_study_dev.json

(runs/r6b_final is the frozen first version's run on the retired original test split, development data since.)"""
import json, sys, random
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src')); sys.path.insert(0, str(ROOT / 'scripts'))
import r6_reselect as RS
from n2s.engineer.consensus import consensus_pick, net_devices_of
from n2s.engineer.evaluate import layout_from_xsch

RUN = Path(sys.argv[1]); ARM = sys.argv[2]; EVAL = sys.argv[3]; OUT = sys.argv[4]
ev = {}
for l in open(EVAL):
    r = json.loads(l)
    if r.get('arm') == ARM:
        ev[r['pair']] = r
rows = []
for pid, r in sorted(ev.items()):
    sd = RUN / pid / ARM
    if not (sd / 'session.json').exists():
        continue                                    # hierarchical sessions: skipped in this study
    s = json.loads((sd / 'session.json').read_text())
    vdf = r.get('version_DF') or {}
    smp = [v for v in s.get('versions', []) if RS._is_sample(v) and RS._ok(v)]
    smp = [v for v in smp if str(v['idx']) in vdf or v['idx'] in vdf]
    if len(smp) < 2:
        continue
    def DF(v):
        return vdf.get(str(v['idx']), vdf.get(v['idx']))
    def W(v):
        return (v.get('metrics') or {}).get('warnings')
    try:
        c = RS._circuit(s, None, sd)
        lays = {}
        for v in smp:
            pth = sd / 'steps' / Path(v['sch']).parent.name / Path(v['sch']).name
            lays[v['idx']] = layout_from_xsch(pth, c)
        nd = net_devices_of(c)
    except Exception as e:
        print(pid, 'skip', type(e).__name__, str(e)[:80], flush=True); continue
    score = {v['idx']: (v.get('score') if v.get('score') is not None else 1e9) for v in smp}
    best_house = min(smp, key=lambda v: (score[v['idx']], v['idx']))
    cons, util = consensus_pick(lays, nd, tiebreak=score)
    pick = {'house': best_house['idx'], 'consensus': cons}
    smin = min(score.values())
    for name, rel in (('hyb_top2', None), ('hyb_m10', 0.10), ('hyb_m25', 0.25)):
        if rel is None:
            keep = sorted(smp, key=lambda v: (score[v['idx']], v['idx']))[:2]
        else:
            keep = [v for v in smp if score[v['idx']] <= smin * (1 + rel) + 0.5]
        ids = {v['idx'] for v in keep}
        if len(ids) == 1:
            pick[name] = next(iter(ids))
        else:
            pick[name] = max(ids, key=lambda i: (util.get(i, util.get(str(i), 0)), -score[i], -i))
    byidx = {v['idx']: v for v in smp}
    rows.append({'pair': pid, 'n': len(smp), 'oracle': max(DF(v) for v in smp),
                 **{f'DF_{k}': DF(byidx[i]) for k, i in pick.items()},
                 **{f'W_{k}': W(byidx[i]) for k, i in pick.items()}})
    print(json.dumps(rows[-1]), flush=True)
json.dump(rows, open(OUT, 'w'), indent=1)
random.seed(0)
def boot(d, n=4000):
    m = len(d); s = sorted(sum(random.choice(d) for _ in range(m)) / m for _ in range(n)); return round(s[int(.025*n)], 3), round(s[int(.975*n)], 3)
print('n circuits', len(rows))
for k in ('house', 'consensus', 'hyb_top2', 'hyb_m10', 'hyb_m25'):
    df = [r[f'DF_{k}'] for r in rows]; w = [r[f'W_{k}'] for r in rows if r[f'W_{k}'] is not None]
    d = [r[f'DF_{k}'] - r['DF_house'] for r in rows]
    print(f"{k:10s} DF {sum(df)/len(df):.3f}  vs house {sum(d)/len(d):+.3f} {boot(d)}  warnings {sum(w)/len(w):.2f}")
print('oracle', round(sum(r['oracle'] for r in rows)/len(rows), 3))
