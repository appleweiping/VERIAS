"""Reverify saved final outputs with only the post-freeze reader patch substituted."""
import argparse
import hashlib
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path


def check(job):
    engine, out, file, original = job
    sys.path[:0] = [str(Path(engine) / 'src'), str(engine)]
    from scripts.run_align_deepseek import load_item
    from n2s.config import profile
    from n2s.drawio import read_drawio
    from n2s.pipeline import evaluate
    from n2s.metrics import readability
    from n2s.netlist import is_ground_by_name, is_supply_by_name
    from collections import Counter
    path = Path(file)
    cid = original.get('id') or path.name.split('__')[0]
    c = load_item(Path(out) / 'inputs' / (cid.removeprefix('al_') + '.sp'))['circuit']
    text = path.read_text()
    sch = read_drawio(text, name=c.name, scene=True)
    v = evaluate(c, sch, via_drawio=False, cfg=profile('r3'))
    sr = read_drawio(text, name=c.name)
    rd = readability(sr)
    labs = Counter((i.label or '').strip().lower() for i in sr.insts.values() if i.role == 'netlabel')
    lw = sum(k for n, k in labs.items() if k >= 2 and n and n != '0'
             and not (is_ground_by_name(n) or is_supply_by_name(n)))
    x0, y0, x1, y1 = sr.bounds()
    metrics = {'X': rd['crossings'], 'Lw': lw, 'J': rd['crossings'] + lw, 'B': rd['bends'],
               'WL': round(rd['wirelength'], 1), 'area': round(max(1.0, (x1-x0)*(y1-y0)))}
    certificate = {k: v.get(k) for k in ('verified', 'visible_full', 'exact_bound', 'exact_attr',
                   'input_complete', 'interface_complete', 'issues', 'attr_total', 'attr_preserved',
                   'ctx_total', 'ctx_preserved')}
    changes = {}
    for k, new in {**certificate, **metrics}.items():
        if k not in original:
            continue
        old = original[k]
        same = math.isclose(old, new, abs_tol=0.11) if (type(old) in (int, float) and type(new) in (int, float)) else old == new
        if not same:
            changes[k] = {'frozen': old, 'new_reader': new}
    return {'file': path.name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'certificate': certificate, 'metrics': metrics, 'changes': changes,
            'original_row_found': bool(original)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('engine')
    ap.add_argument('out')
    ap.add_argument('--result-file', default='postfreeze_reader_replay.json')
    a = ap.parse_args()
    out = Path(a.out)
    originals = {}
    for filename, kind in (('results.jsonl', 'main'), ('latency_results.jsonl', 'extra'), ('rule_default.jsonl', 'rule')):
        p = out / filename
        if not p.exists():
            continue
        for line in p.read_text().splitlines():
            r = json.loads(line)
            if kind == 'main':
                key = f"{r['id']}__{r['method']}__s{r['seed_block']}.drawio"
            elif kind == 'extra':
                key = f"{r['id']}__twin_latency__s{r['seed_block']}.drawio"
            else:
                key = f"{r['id']}__rule_default.drawio"
            originals[key] = r
    jobs = [(a.engine, a.out, str(p), originals.get(p.name, {})) for p in sorted((out / 'artifacts').glob('*.drawio'))]
    with ProcessPoolExecutor(max_workers=4) as ex:
        rows = list(ex.map(check_safe, jobs))
    reader = Path(a.engine) / 'src/n2s/drawio.py'
    record = {'scope': 'Saved final main/default-rule/latency artifacts; only drawio.py differs from frozen runtime',
              'frozen_reader_sha256': json.loads((out / 'engine_sources.json').read_text())['src/n2s/drawio.py'],
              'replay_reader_sha256': hashlib.sha256(reader.read_bytes()).hexdigest(),
              'artifacts': len(rows), 'unchanged': sum(not r.get('changes') and r.get('original_row_found', False) and not r.get('error') for r in rows),
              'rows': rows}
    (out / a.result_file).write_text(json.dumps(record, indent=2))
    print(json.dumps({k: v for k, v in record.items() if k != 'rows'}, indent=2))


def check_safe(job):
    try:
        return check(job)
    except Exception as exc:
        return {'file': Path(job[2]).name, 'error': str(exc)}


if __name__ == '__main__':
    main()

