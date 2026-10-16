"""Reproduce verified draw.io -> synthetic measured-master native handoff packages.

The fixture masters deliberately differ from drawing symbols. This never runs
Cadence, and synthetic measurement records must not be mistaken for PDK evidence.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
from html import escape
import json
from pathlib import Path

from n2s.eda.virtuoso import mapping_template, write_package
from n2s.eda.virtuoso_geometry import audit_geometry
from n2s.eda.virtuoso_mapping import apply_measurements, audit_netlist, measurement_script


CASES = {
    'flat': (False, 'divider', '''* Offline fixture; not a PDK example
.subckt divider vin vout vss
V1 vin vss 1.8
R1 vin vout 1k
R2 vout vss 2k
.ends divider
'''),
    'hierarchy': (True, 'top', '''* Repeated and nested explicit source hierarchy
.subckt divider vin vout vss
R1 vin vout 1k
R2 vout vss 2k
.ends divider
.subckt middle a b vss
Xstage a b vss divider
.ends middle
.subckt top vin out1 out2 vss
Xleft vin out1 vss middle
Xright vin out2 vss middle
.ends top
''')}


def save(path, value):
    path.write_text(json.dumps(value, indent=2, default=str) + '\n', encoding='utf-8')


def synthetic_mapping(design):
    mapping = mapping_template(design)
    mapping.update(confirmed=True, target_library='OFFLINE_TEST_ONLY', coordinate_scale=.01, snap_grid=.1,
                   measurement_origin='synthetic regression fixture; NOT measured in Cadence',
                   pin_master=dict(library='LAB_MUST_CONFIGURE', cell='iopin', view='symbol'),
                   symbol_pin_master=dict(library='LAB_MUST_CONFIGURE', cell='sympin', view='symbol'))
    rows = []
    for key, spec in mapping['masters'].items():
        spec.update(confirmed=True, library='OFFLINE_FIXTURE', cell=key.split(':')[0]+'_wide', view='symbol')
        spec['pins'] = {'p': dict(terminal='PLUS', xy=None, access_index=0),
                        'n': dict(terminal='MINUS', xy=None, access_index=0)}
        for name, prop in spec['properties'].items():
            prop['name'] = 'value' if name == 'value' else name
        rows.extend([f'MASTER\t{key}\tOFFLINE_FIXTURE\t{spec["cell"]}\tsymbol',
                     f'BBOX\t{key}\t-.1\t-.2\t.9\t.2',
                     f'PIN\t{key}\tPLUS\t0\t0\t0', f'PIN\t{key}\tMINUS\t0\t.8\t0'])
    text = '\n'.join(rows) + '\n'
    return apply_measurements(mapping, text), text


def preview_svg(cell, mapping):
    """Portable geometry view: measured bounds and electrical access points only."""
    scale = mapping['coordinate_scale']
    boxes = {d['name']: [v/scale for v in d['native_placement']['bbox']] for d in cell['devices']}
    points = [p for d in cell['devices'] for p in d['pin_positions'].values()]
    points += [p for w in cell['wires'] for p in w['points']]
    points += [(b[0], -b[1]) for b in boxes.values()] + [(b[2], -b[3]) for b in boxes.values()]
    x0 = min(p[0] for p in points)-60; y0 = min(p[1] for p in points)-70
    width = max(p[0] for p in points)-x0+60; height = max(p[1] for p in points)-y0+60
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {y0} {width} {height}" width="1000">',
           f'<rect x="{x0}" y="{y0}" width="{width}" height="{height}" fill="white"/>',
           f'<text x="{x0+10}" y="{y0+20}" font-size="12">Offline measured bbox/pin preview — NOT Cadence</text>']
    for w in cell['wires']:
        rgb = '#'+hashlib.sha256(w['net'].encode()).hexdigest()[:6]
        pts = ' '.join(f'{x},{y}' for x, y in w['points'])
        out.append(f'<polyline points="{pts}" fill="none" stroke="{rgb}" stroke-width="1.5"/>')
    for d in cell['devices']:
        box = boxes[d['name']]
        out.append(f'<rect x="{box[0]}" y="{-box[3]}" width="{box[2]-box[0]}" height="{box[3]-box[1]}" fill="#eff6ff" fill-opacity=".7" stroke="#334155"/>')
        out.append(f'<text x="{box[0]}" y="{-box[3]-6}" font-size="11">{escape(d["name"])} {escape(str(d["params"]))}</text>')
        for role, (x, y) in d['pin_positions'].items():
            out.append(f'<circle cx="{x}" cy="{y}" r="2.5" fill="#111"/><text x="{x+4}" y="{y-4}" font-size="9">{escape(role)}:{escape(d["pins"][role])}</text>')
    out.append('</svg>')
    return '\n'.join(out)


def main():
    from export_virtuoso import export
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); out = args.output
    if out.exists() and any(out.iterdir()): raise ValueError('Choose a fresh result directory')
    out.mkdir(parents=True, exist_ok=True)
    reports = {}
    for name, (hierarchical, top, text) in CASES.items():
        source = out/(name+'.sp'); source.write_text(text, encoding='utf-8')
        directory = out/name
        exported = export(source, directory, top=top, hierarchical=hierarchical, time_limit=3)
        design = json.loads((directory/'native/design.json').read_text())
        mapping, measured = synthetic_mapping(design)
        # Hierarchy may use explicit same-name native wire stubs when a planar
        # route would conflict with the retained functional/port arrangement.
        # This opt-in is recorded per affected net; flat fixture remains off.
        mapping['allow_label_fallback'] = hierarchical
        (directory/'synthetic_measurements.tsv').write_text(measured, encoding='utf-8')
        save(directory/'synthetic_mapping.json', mapping)
        (directory/'measure.il').write_text(measurement_script(mapping, '/LAB/NEW/measurements.tsv', '/LAB/PACKAGE/n2s_native_support.il'), encoding='utf-8')
        compiled = directory/'compiled'
        status = write_package(design, compiled, mapping)
        adapted = json.loads((compiled/'adapted_design.json').read_text())
        for key, cell in adapted['cells'].items():
            (compiled/(key+'.svg')).write_text(preview_svg(cell, mapping), encoding='utf-8')
        corrupt = deepcopy(adapted)
        cell = next(c for c in corrupt['cells'].values() if c['devices'])
        cell['wires'].append(dict(cell['wires'][0], net='INJECTED_SHORT'))
        rejected = audit_geometry(corrupt, mapping)
        assert not rejected['offline_geometry_verified']
        save(directory/'negative_short.json', rejected)
        contract = audit_netlist(text, text, reference_top=top, actual_top=top)
        assert contract['netlist_contract_ok']
        save(directory/'source_selfcheck_not_native.json', contract)
        reports[name] = dict(drawing_verified=exported['drawing_verified'], visible_full=exported['visible_full'],
                             cells=len(design['cells']), instances=sum(len(c['devices']) for c in design['cells'].values()),
                             geometry=adapted['native_geometry'], status=status,
                             injected_short_rejected=not rejected['offline_geometry_verified'])
        print(name, json.dumps(reports[name]), flush=True)
    files = [Path(__file__), Path(__file__).with_name('export_virtuoso.py')]
    files += list(Path('src/n2s/eda').glob('virtuoso*.py')) + [Path('src/n2s/eda/n2s_native_support.il')]
    save(out/'code_sha256.json', {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    save(out/'summary.json', dict(cases=reports, native_execution='not_run', native_netlist_verified=False,
                                measurement_origin='synthetic offline fixtures; no Cadence or PDK environment'))


if __name__ == '__main__': main()
