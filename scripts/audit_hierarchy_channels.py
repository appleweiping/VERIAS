#!/usr/bin/env python3
"""Audit saved hierarchy signal channels and retain actual electrical edits."""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from n2s.design_hierarchy import parse_design
from n2s.hierarchy_render import _read_page, page_key, verify_hierarchy_drawio
from n2s.railspec import rail_class
from n2s.recognize import classify_port
from n2s.wire_cleanup import _geometry


def audit(design, document, out):
    original = document.read_text()
    root = ET.fromstring(original)
    rows, cut, crossing = [], None, None
    for path in design.instances:
        circuit = design.view(path).circuit
        if not circuit.devices or not all(d.kind == 'subckt' for d in circuit.devices):
            continue
        key = page_key(path)
        diagram = next(d for d in root.findall('diagram') if d.get('id') == key)
        single = ET.Element('mxfile')
        single.append(deepcopy(diagram))
        sch = _read_page(ET.tostring(single, encoding='unicode'))
        uf = _geometry(sch)[0]  # Pins, actual segments and dots only; no name unions.
        local = {n for n in circuit.nets() if rail_class(n, circuit.interface) is not None
                 or classify_port(n) in ('bias', 'clock')}
        terminals = {}
        for dev in circuit.devices:
            for role, net in dev.pins.items():
                if net not in local:
                    terminals.setdefault(net, []).append(('pin', 'dev_' + dev.name, role))
        physical = {net: len({uf.find(p) for p in pins}) == 1 for net, pins in terminals.items()}
        rows.append({'page': key, 'path': list(path), 'physical_signal_nets': physical,
                     'named_supply_bias_clock_nets': sorted(local),
                     'signal_terminals': sum(map(len, terminals.values()))})
        if cut is None:
            net, pins = next((n, ps) for n, ps in terminals.items() if len(ps) > 1)
            _, iid, role = pins[0]
            point = sch.insts[iid].pin_xy(role)
            wi = next(i for i, w in enumerate(sch.wires) if point in (w.pts[0], w.pts[-1]))
            cut = (key, sch.meta['wire_ids'][wi], net)
        if crossing is None:
            for a in sch.wires:
                for b in sch.wires:
                    if a.net == b.net:
                        continue
                    for p, q in zip(a.pts, a.pts[1:]):
                        for r, s in zip(b.pts, b.pts[1:]):
                            if p[1] == q[1] and r[0] == s[0] and min(p[0], q[0]) < r[0] < max(p[0], q[0]) and min(r[1], s[1]) < p[1] < max(r[1], s[1]):
                                crossing = (key, r[0], p[1], a.net, b.net)
                                break
                        if crossing:
                            break
                    if crossing:
                        break
                if crossing:
                    break
    edits = {}
    for name in ('cut_signal_branch', 'short_foreign_crossing'):
        changed = ET.fromstring(original)
        key = cut[0] if name == 'cut_signal_branch' else crossing[0]
        diagram = next(d for d in changed.findall('diagram') if d.get('id') == key)
        cells = diagram.find('mxGraphModel/root')
        if name == 'cut_signal_branch':
            cell = next(c for c in cells if c.get('id') == cut[1])
            cells.remove(cell)
            detail = {'page': key, 'deleted_wire': cut[1], 'source_net': cut[2]}
        else:
            _, x, y, a, b = crossing
            dot = ET.SubElement(cells, 'mxCell', id='negative_foreign_short', value='',
                                style='ellipse;html=1;fillColor=#000000;strokeColor=none;n2s=dot;',
                                vertex='1', parent='1')
            ET.SubElement(dot, 'mxGeometry', x=str(x - 3), y=str(y - 3), width='6', height='6', **{'as': 'geometry'})
            detail = {'page': key, 'point': [x, y], 'distinct_nets': [a, b]}
        xml = ET.tostring(changed, encoding='unicode')
        (out / (name + '.drawio')).write_text(xml)
        certificate = verify_hierarchy_drawio(design, xml)
        (out / (name + '.certificate.json')).write_text(json.dumps(certificate, indent=2, default=str))
        edits[name] = {**detail, 'verified': certificate['verified'],
                       'composed_output_verified': certificate['composed_output_verified']}
    positive = verify_hierarchy_drawio(design, original)
    report = {'verified': positive['verified'], 'composed_output_verified': positive['composed_output_verified'],
              'pages': len(positive['pages']), 'visible_pages': sum(r.get('visible_full') is True for r in positive['pages'].values()),
              'macro_pages': rows, 'negative_edits': edits}
    (out / 'channel_audit.json').write_text(json.dumps(report, indent=2))
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source', type=Path)
    ap.add_argument('document', type=Path)
    ap.add_argument('--top')
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    design = parse_design(args.source.read_text(), args.source.stem, top=args.top, dialect='hspice')
    result = audit(design, args.document, args.out)
    print(json.dumps(result, indent=2))
    return 0 if (result['verified'] and all(all(r['physical_signal_nets'].values()) for r in result['macro_pages'])
                 and all(not r['verified'] for r in result['negative_edits'].values())) else 1


if __name__ == '__main__':
    raise SystemExit(main())
