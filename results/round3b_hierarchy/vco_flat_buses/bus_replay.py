import json
from pathlib import Path
from n2s.hierarchy_render import _read_page

base = Path(__file__).resolve().parent.parent
out = base / 'vco_flat_buses'
manifest = json.loads((out / 'manifest.json').read_text())
rows = {}
for page in manifest['pages']:
    report = page.get('wire_cleanup') or {}
    if not report.get('n_changed'):
        continue
    key = page['key']
    before = _read_page((out / 'before_cleanup' / (key + '.drawio')).read_text())
    after = _read_page((out / (key + '.drawio')).read_text())
    flat = []
    for change in report['changed']:
        ys = {p[1] for k in change['wire_indices'] for p, q in zip(after.wires[k].pts, after.wires[k].pts[1:]) if p[1] == q[1]}
        flat.append(ys == {change['junction'][1]})
    rows[key] = {'accepted': report['accepted'], 'n_changed': report['n_changed'],
                 'literal_horizontal_buses': all(flat), 'dots_unchanged': before.dots == after.dots,
                 'instances_unchanged': before.insts == after.insts,
                 'before_matches_previous_file': (out / 'before_cleanup' / (key + '.drawio')).read_bytes() == (base / 'vco_text_refine' / (key + '.drawio')).read_bytes(),
                 'before_metrics': report['before_metrics'], 'after_metrics': report['after_metrics']}
certificate = json.loads((out / 'verification.json').read_text())
result = {'changed_pages': len(rows), 'literal_flat_buses': sum(r['n_changed'] for r in rows.values()),
          'verified': certificate['verified'], 'visible_full': certificate['visible_full'],
          'composed_output_verified': certificate['composed_output_verified'], 'pages': rows}
(out / 'bus_acceptance.json').write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))
assert len(rows) == 8
assert result['verified'] and result['visible_full'] and result['composed_output_verified']
assert all(r['accepted'] and r['literal_horizontal_buses'] and r['dots_unchanged'] and r['instances_unchanged'] and r['before_matches_previous_file'] for r in rows.values())
