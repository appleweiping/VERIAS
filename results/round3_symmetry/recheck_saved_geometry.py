import json
from pathlib import Path
from scripts.replay_matched_symmetry import sha, symmetry_geometry
from scripts.run_align_deepseek import load_item
from n2s.search import arrangement_context
from n2s.drawio import read_drawio

base = Path('../align_deepseek_v2')
out = Path('results/round3_symmetry/replay')
rows, changes = [], []
for path in sorted((out / 'artifacts').glob('*.json')):
    if path.name.endswith(('.constraints.json', '.certificate.json', '.candidates.json', '.symmetry.json')):
        continue
    row = json.loads(path.read_text())
    name = row['id'].removeprefix('al_')
    ctx = arrangement_context(load_item(base / 'inputs' / (name + '.sp')))
    drawing = path.with_suffix('.drawio')
    before = sha(drawing)
    result = symmetry_geometry(ctx, read_drawio(drawing.read_text()))
    path.with_suffix('.symmetry.json').write_text(json.dumps(result, indent=2))
    changes.append({'file': drawing.name, 'draw_hash_before': before, 'draw_hash_after': sha(drawing),
                    'old_symmetry_verified': row['symmetry_verified'], 'symmetry_verified': result['verified']})
    row['symmetry_verified'] = result['verified']
    row['symmetry_audit'] = 'Assigned axis groups; saved drawing unchanged, no generation/search rerun'
    path.write_text(json.dumps(row, indent=2))
    rows.append(row)
    print(row['id'], row['method'], row['verified'], row['symmetry_verified'], row['J'])
(out / 'results.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
(out / 'geometry_recheck.json').write_text(json.dumps(changes, indent=2))
