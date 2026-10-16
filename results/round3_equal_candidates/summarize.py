import hashlib
import json
import statistics
import sys
from pathlib import Path

root = Path(sys.argv[1])
primary = Path(sys.argv[2])
protocol = json.loads((root / 'protocol.json').read_text())
rows = []
for s in protocol['scope']:
    path = root / 'pairs' / f"{s['id']}__s{s['seed_block']}" / 'pair.json'
    if path.exists():
        rows.append(json.loads(path.read_text()))
main = {(r['id'], r['method'], r['seed_block']): r for line in primary.read_text().splitlines()
        if (r := json.loads(line)).get('method') in protocol['methods'] and 'error' not in r}
summary = {'completed_pairs': len(rows), 'expected_pairs': 8, 'pairs': [], 'arms': {},
           'original_search_reproduction': [], 'artifact_integrity': [],
           'count_protocol_checks': [],
           'primary_snapshot_sha256': hashlib.sha256(primary.read_bytes()).hexdigest()}
keys = ('J', 'X', 'Lw', 'B', 'WL', 'area', 'n_eval', 'n_eval_arr', 'n_eval_move', 'n_eval_label',
        'pl_hash', 'labels', 'dir_mirrored')
for pair in rows:
    a, b = pair['arms']
    assert a['method'] == 'anchor_v3' and b['method'] == 'anchor_v3_twinE'
    summary['pairs'].append({'id': pair['id'], 'seed_block': pair['seed_block'], 'N': pair['N'],
                            'unique_anchor': a['n_unique'], 'unique_twinE': b['n_unique'],
                            'J_anchor': a['J'], 'J_twinE': b['J'], 'delta_J': a['J'] - b['J'],
                            'X_anchor': a['X'], 'X_twinE': b['X'],
                            'Lw_anchor': a['Lw'], 'Lw_twinE': b['Lw']})
    for arm in pair['arms']:
        old = main.get((pair['id'], arm['method'], pair['seed_block']))
        mismatches = {k: [old.get(k), arm['original_search_row'].get(k)] for k in keys
                      if old is not None and old.get(k) != arm['original_search_row'].get(k)}
        summary['original_search_reproduction'].append({'id': pair['id'], 'method': arm['method'],
                    'seed_block': pair['seed_block'], 'primary_row_available': old is not None,
                    'matches': not mismatches if old is not None else None, 'mismatches': mismatches})
        folder = root / 'pairs' / f"{pair['id']}__s{pair['seed_block']}"
        trace = json.loads((folder / (arm['method'] + '.candidates.json')).read_text())
        first, seen = [], set()
        for candidate in trace:
            key = candidate['placement_hash'], tuple(candidate['labels'])
            if key not in seen:
                first.append(candidate['index'])
                seen.add(key)
        expected_n = min(r['n_unique'] for r in pair['arms'])
        summary['count_protocol_checks'].append({'id': pair['id'], 'method': arm['method'],
                    'seed_block': pair['seed_block'],
                    'matches': arm['N'] == expected_n
                    and arm['n_unique'] == len(first)
                    and arm['candidate_indices'] == first[:expected_n]
                    and arm['selected_index'] in first[:expected_n]
                    and len(trace) == arm['n_evaluated']})
        for suffix, key in (('.drawio', 'drawing_sha256'), ('.candidates.pkl.gz', 'objects_sha256')):
            file = folder / (arm['method'] + suffix)
            summary['artifact_integrity'].append({'path': str(file.relative_to(root)),
                    'matches': hashlib.sha256(file.read_bytes()).hexdigest() == arm[key]})
for method in protocol['methods']:
    arms = [r for pair in rows for r in pair['arms'] if r['method'] == method]
    summary['arms'][method] = {'n': len(arms), 'verified': sum(r['verified'] is True for r in arms),
                              'visible_full': sum(r['visible_full'] is True for r in arms),
                              'object_selection_replay': sum(r['object_selection_replay'] is True for r in arms),
                              'means': {k: statistics.mean(r[k] for r in arms)
                                        for k in ('J', 'X', 'Lw', 'B', 'WL', 'area', 'wall_full_search')},
                              'total_unique': sum(r['n_unique'] for r in arms),
                              'total_included': sum(r['N'] for r in arms)}
deltas = [p['delta_J'] for p in summary['pairs']]
summary['J_anchor_vs_twinE'] = {'wins': sum(d < 0 for d in deltas), 'ties': sum(d == 0 for d in deltas),
                               'losses': sum(d > 0 for d in deltas),
                               'mean_delta': statistics.mean(deltas)}
(root / 'SUMMARY.json').write_text(json.dumps(summary, indent=2, sort_keys=True) + '\n')
print(json.dumps({k: summary[k] for k in ('completed_pairs', 'arms', 'J_anchor_vs_twinE')}, indent=2))
print('original rows', len(summary['original_search_reproduction']), 'mismatches',
      sum(bool(r['mismatches']) for r in summary['original_search_reproduction']))
print('artifact hashes', all(r['matches'] for r in summary['artifact_integrity']))
print('count protocol', all(r['matches'] for r in summary['count_protocol_checks']))
