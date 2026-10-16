import json
from pathlib import Path
from n2s.hierarchy_render import _read_page

base = Path(__file__).resolve().parent.parent

def signature(path):
    sch = _read_page(path.read_text())
    return {'devices': {i.id: (i.x, i.y, i.flipH, i.flipV, i.sym.pins)
                        for i in sch.insts.values() if i.role == 'device'},
            'wires': [(w.pts, w.a, w.b) for w in sch.wires], 'dots': sch.dots}

rows = {}
for p in (base / 'vco_text_refine').glob('*.drawio'):
    if p.name == 'hierarchy.drawio':
        continue
    a, b = signature(base / 'vco_release' / p.name), signature(p)
    rows[p.name] = {k: a[k] == b[k] for k in a}
report = {'all_unchanged': all(all(r.values()) for r in rows.values()), 'pages': rows}
(base / 'vco_text_refine/geometry_comparison.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
