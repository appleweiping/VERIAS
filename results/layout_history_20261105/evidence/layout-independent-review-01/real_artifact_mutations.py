from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

from n2s.align_inputs import load_prepared, registry_for
from n2s.drawio import decode_diagrams, cell_index
from verify_align_ngspice import verify_saved_drawing, verify_native_bundle, required_structural_checks_passed

OUT = Path(__file__).resolve().parent / 'real_mutations'
OUT.mkdir(exist_ok=True)
PILOT = Path('/workspace/n2s-cloud/continuation/layout-A105-pilot-01/output/cdb_lfa_comparator_not_clocked')
DRAWING = PILOT / 'schematic.drawio'
meta = json.loads((PILOT / 'record.json').read_text())['source_preparation']
c = load_prepared(meta)
deck = Path(meta['normalized_path']).read_text()
original = DRAWING.read_bytes()
_, model = decode_diagrams(original.decode())[0]

def check(drawing, directory):
    return verify_saved_drawing(c, drawing, source_deck=deck, top=c.name, out_dir=directory,
                                registry=registry_for(meta))

def brief(report):
    keys = ['drawing', 'native', 'native_artifact', 'legacy_graph', 'structure', 'name_bound',
            'ports', 'pin_fidelity', 'inferred_native_boundary']
    return {k: report.get(k, {}).get('status') for k in keys}

results = []
positive = check(DRAWING, OUT / 'positive')
results.append({'name': 'unchanged_positive', 'expected': True,
                'actual': required_structural_checks_passed(positive), 'checks': brief(positive)})
for name in ['wrong_far_Von', 'wrong_far_Vop', 'deleted_far_wire', 'swapped_physical_DS',
             'changed_source_value', 'changed_source_model']:
    root = deepcopy(model)
    idx = cell_index(root)
    if name.startswith('wrong_far'):
        holder, _ = idx['lab1' if name.endswith('Von') else 'lab2']
        wrong = 'Vop' if name.endswith('Von') else 'Von'
        holder.set('label', wrong)
        holder.set('n2s_net', wrong)
    elif name == 'deleted_far_wire':
        rt = root.find('root')
        # Exact actual gate connection M12.g to the far Von named piece.
        removed = False
        for edge in list(rt):
            if edge.tag != 'mxCell' or 'n2snet=Von;' not in edge.get('style', ''):
                continue
            points = [(float(x.get('x', 0)), float(x.get('y', 0)))
                      for x in edge.findall('.//mxPoint')]
            if points == [(1840, 450), (1830, 290), (1830, 450)]:
                rt.remove(edge)
                removed = True
                break
            if (1840, 450) in points and (1830, 290) in points:
                rt.remove(edge)
                removed = True
                break
        assert removed, 'Must delete the demonstrated actual far-piece gate wire.'
    elif name == 'swapped_physical_DS':
        _, cell = idx['dev_M16']
        cell.set('style', cell.get('style', '') + 'flipV=1;')
    elif name == 'changed_source_value':
        holder, _ = idx['dev_M12']
        holder.set('n2s_p_wr', '1.2u')
        holder.set('n2s_v_wr', '0.0000012')
    else:
        holder, _ = idx['dev_M12']
        holder.set('n2s_model', 'wrong_model')
    path = OUT / (name + '.drawio')
    path.write_text(ET.tostring(root, encoding='unicode'))
    report = check(path, OUT / name)
    results.append({'name': name, 'expected': False,
                    'actual': required_structural_checks_passed(report), 'checks': brief(report),
                    'drawing_sha256': sha256(path.read_bytes()).hexdigest()})

# Native terminal mutation retains all source/saved wires and label identity.
# The actual typed boundary of the original drawing is the independent oracle.
bundle = OUT / 'missing_typed_terminal_bundle'
shutil.copytree(OUT / 'positive' / 'bundle', bundle)
sch = next(bundle.glob('*.sch'))
lines = sch.read_text().splitlines()
hits = [i for i, line in enumerate(lines) if '{devices/iopin.sym}' in line and 'lab=Vout ' in line]
assert len(hits) == 1
lines[hits[0]] = lines[hits[0]].replace('{devices/iopin.sym}', '{devices/lab_pin.sym}')
sch.write_text('\n'.join(lines) + '\n')
report = verify_native_bundle(c, bundle, source_deck=deck, top=c.name,
                             out_dir=OUT / 'missing_typed_terminal', boundary_drawing=DRAWING,
                             registry=registry_for(meta))
results.append({'name': 'missing_native_typed_terminal', 'expected': False,
                'actual': required_structural_checks_passed(report), 'checks': brief(report)})
payload = {'original_drawing': str(DRAWING), 'original_sha256': sha256(original).hexdigest(),
           'original_bytes_unchanged': DRAWING.read_bytes() == original,
           'source_interface': {'source': c.interface.source, 'ports': list(c.ports)},
           'results': results, 'all_expected': all(x['actual'] == x['expected'] for x in results),
           'reported_actual_reviewer_model': None, 'review_independence': 'same-family',
           'acceptance_status': 'provisional'}
(OUT / 'SUMMARY.json').write_text(json.dumps(payload, indent=2) + '\n')
print(json.dumps(payload, indent=2))
assert payload['all_expected'] and payload['original_bytes_unchanged']
