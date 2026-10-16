import hashlib
import json
from pathlib import Path
from n2s.design_hierarchy import parse_design
from n2s.eda.hierarchy_xschem import verify_native_hierarchy
from n2s.hierarchy_render import verify_hierarchy_drawio
from run_hierarchy_native_smoke import SOURCE

base = Path(__file__).resolve().parent.parent
old, new = base / 'vco_text_refine', base / 'vco_guard_final'
rows = {p.name: {'unchanged': p.read_bytes() == (new / p.name).read_bytes(),
                 'sha256': hashlib.sha256((new / p.name).read_bytes()).hexdigest()}
        for p in old.glob('*.drawio')}
design = parse_design((old / 'source.sp').read_text(), 'vco_dtype_12_hierarchical',
                      top='vco_dtype_12_hierarchical', dialect='hspice')
certificate = verify_hierarchy_drawio(design, (new / 'hierarchy.drawio').read_text())
native_design = parse_design(SOURCE, 'top', top='top', dialect='spice')
native = {}
for name in ('native', 'negative_resistor', 'negative_remove_port'):
    _, _, native[name] = verify_native_hierarchy(base / 'native_text_refine' / name / 'top.sch', native_design)
report = {'vco_all_bytes_unchanged': all(r['unchanged'] for r in rows.values()),
          'vco_files': rows, 'vco_verified': certificate['verified'],
          'vco_composed_output_verified': certificate['composed_output_verified'],
          'vco_visible_full': certificate['visible_full'], 'native': native}
(base / 'final_compatibility.json').write_text(json.dumps(report, indent=2, default=str))
print(json.dumps(report, indent=2, default=str))
raise SystemExit(0 if (report['vco_all_bytes_unchanged'] and report['vco_verified'] and report['vco_visible_full']
                      and native['native']['verified'] and not native['negative_resistor']['verified']
                      and not native['negative_remove_port']['verified']) else 1)
