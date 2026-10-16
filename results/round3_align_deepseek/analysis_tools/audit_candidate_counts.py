import json
from pathlib import Path

out = Path('/media/lenovo/data2/netlist2schematic/r3/codex_20261015/align_deepseek_v2')
rows = [json.loads(x) for x in (out / 'results.jsonl').read_text().splitlines()]
by = {(r['id'], r['method'], r['seed_block']): r for r in rows}
report = []
for (cid, method, seed), llm in sorted(by.items()):
    if method != 'anchor_v3':
        continue
    twin = by.get((cid, 'anchor_v3_twinE', seed))
    if twin is None:
        continue
    rec = {'id': cid, 'seed': seed}
    for name, r in [('llm', llm), ('twin', twin)]:
        p = out / 'artifacts' / f'{cid}__{r["method"]}__s{seed}.candidates.json'
        cs = json.loads(p.read_text())
        rec[name] = {k: r.get(k) for k in ('n_eval', 'n_eval_arr', 'n_eval_move', 'n_eval_label')}
        rec[name]['unique'] = len({(c['placement_hash'], tuple(c['labels'])) for c in cs})
    rec['equal_total_and_unique'] = all(rec['llm'][k] == rec['twin'][k] for k in ('n_eval', 'unique'))
    rec['equal_all_stage_counts'] = rec['llm'] == rec['twin']
    rec['delta_counts'] = {k: rec['llm'][k] - rec['twin'][k] for k in rec['llm']}
    report.append(rec)
(out / 'candidate_count_audit.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
