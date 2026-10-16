"""Audit saved primary drawings and emit separately verified presentation copies."""
import argparse
import hashlib
import json
from pathlib import Path

from n2s.config import profile
from n2s.drawio import read_drawio, to_drawio
from n2s.junctions import annotate_junctions, junction_report
from n2s.netlist import parse_top
from n2s.pipeline import evaluate
from n2s.render import to_png, to_svg

p = argparse.ArgumentParser()
p.add_argument('experiment', type=Path)
p.add_argument('output', type=Path)
a = p.parse_args()
a.output.mkdir(parents=True, exist_ok=True)
audits = []
for path in sorted((a.experiment / 'artifacts').glob('*.drawio')):
    sch = read_drawio(path.read_text(), scene=True)
    audits.append({'file': path.name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                   **junction_report(sch)})
(a.output / 'original_audit.json').write_text(json.dumps(audits, indent=2))
rows = []
for path in sorted((a.experiment / 'artifacts').glob('*__anchor_v3__s0.drawio')):
    name = path.name.split('__')[0].removeprefix('al_')
    source = a.experiment / 'inputs' / (name + '.sp')
    c = parse_top(source.read_text(), name, profile='r3', title=False, file=str(source), base_dir=source.parent)
    sch = read_drawio(path.read_text(), scene=True)
    before = evaluate(c, sch, via_drawio=False, cfg=profile('r3'))
    if not before['verified']:
        rows.append({'id': name, 'status': 'unverified_source', 'before': before})
        continue
    out, detail = annotate_junctions(c, sch)
    dest = a.output / (name + '.drawio')
    dest.write_text(to_drawio(out, cfg=profile('r3')))
    saved = read_drawio(dest.read_text(), scene=True)
    after = evaluate(c, saved, via_drawio=False, cfg=profile('r3'))
    dest.with_suffix('.svg').write_text(to_svg(saved))
    if name in ('five_transistor_ota', 'telescopic_ota', 'high_speed_comparator'):
        dest.with_suffix('.png').write_bytes(to_png(saved))
    record = {'id': name, 'status': 'saved_and_reextracted', 'before': before, 'after': after,
              'detail': detail, 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
              'original_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
              'output_sha256': hashlib.sha256(dest.read_bytes()).hexdigest(),
              'wires_unchanged': out.wires == sch.wires}
    dest.with_suffix('.json').write_text(json.dumps(record, indent=2))
    rows.append({'id': name, 'verified': after['verified'], 'visible_full': after['visible_full'],
                 'branches_marked': detail['after']['all_branches_marked'],
                 'dots_added': len(detail['added_dots']), 'names_added': detail['added_names'],
                 'names_skipped': detail['skipped_names'], 'wires_unchanged': out.wires == sch.wires,
                 'visibility_not_degraded': not (before['visible_full'] is True and after['visible_full'] is not True),
                 'X_before_after': [before['crossings'], after['crossings']],
                 'Lw_before_after': [before['label_wire_syms'], after['label_wire_syms']]})
summary = {'original_files': len(audits), 'original_missing_dots': sum(len(r['missing']) for r in audits),
           'original_conflicting_contacts': sum(len(r['conflicting_contacts']) for r in audits),
           'original_branch_points': sum(r['n_branches'] for r in audits), 'presentations': rows}
(a.output / 'summary.json').write_text(json.dumps(summary, indent=2))
print(json.dumps(summary))
assert all(r.get('verified') and r.get('branches_marked') and r.get('wires_unchanged')
           and r.get('visibility_not_degraded') for r in rows)
