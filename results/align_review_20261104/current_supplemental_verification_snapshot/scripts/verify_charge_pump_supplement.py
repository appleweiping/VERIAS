"""Verify the finite charge-pump profile from actual saved instance pages/native files."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / 'src', ROOT / 'scripts'):
    sys.path.insert(0, str(path))


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _native_inputs(top):
    root = Path(top).parent
    return {str(p.relative_to(root)): _sha(p) for p in sorted(root.rglob('*'))
            if p.is_file() and (p.suffix in ('.sch', '.sym') or p.name.endswith('.n2s.json')
                               or p.name in ('xschemrc', 'hierarchy.json'))}



def _physical_caps(source, actual, drawing, *, expected_names):
    """Both ordered source-position roles must be real, contacted geometry."""
    from n2s.extract import _near, _on_segment
    from n2s.schematic import NAME_ROLES
    wanted = [d for d in source.devices if d.kind == 'cap']
    rows, issues = [], []
    if {d.name for d in wanted} != set(expected_names) or len(wanted) != len(expected_names):
        issues.append({'code': 'ChargeCapSourceIdentity'})
    for device in wanted:
        visible = [i for i in drawing.insts.values() if i.role == 'device' and i.dev == device.name]
        observed = [d for d in actual.devices if d.name == device.name]
        row = {'source_instance': device.name, 'source_pins': dict(device.pins), 'terminals': []}
        rows.append(row)
        if len(visible) != 1 or len(observed) != 1:
            issues.append({'code': 'ChargeCapIdentity', 'device': device.name});continue
        inst, got = visible[0], observed[0]
        if got.kind != 'cap' or str(got.model) != 'mimcap' or 'value' in got.params:
            issues.append({'code': 'ChargeCapLiteralModelOrInventedValue', 'device': device.name})
        if set(inst.sym.pins) != {'p', 'n'} or any(inst.pin_map.get(r, r) != r for r in ('p', 'n')):
            issues.append({'code': 'ChargeCapPhysicalRoles', 'device': device.name});continue
        for role in ('p', 'n'):
            point = inst.pin_xy(role)
            wires = [n for n, w in enumerate(drawing.wires)
                     if any(not _near(a, b) and _on_segment(point, a, b) for a, b in zip(w.pts, w.pts[1:]))]
            labels = [i.id for i in drawing.insts.values() if i.id != inst.id and i.role in NAME_ROLES
                      and 't' in i.sym.pins and _near(point, i.pin_xy('t'))]
            row['terminals'].append({'role': role, 'actual_net': got.pins.get(role),
                                     'wire_contacts': wires, 'named_terminal_contacts': labels})
            if not wires and not labels:
                issues.append({'code': 'ChargeCapUnattached', 'device': device.name, 'role': role})
            if got.pins.get(role) != device.pins[role]:
                issues.append({'code': 'ChargeCapOrderedNet', 'device': device.name, 'role': role})
    return {'status': 'passed' if not issues else 'failed', 'instances': rows, 'issues': issues,
            'meaning': 'p/n are source positions0/1, not physical-electrode polarity.'}


def verify_charge_pump_artifact(metadata, document_path, *, out_dir, native_top):
    """Freshly reread saved pages and an existing native bundle; never regenerate them."""
    from n2s.align_inputs import (CHARGE_PUMP_SUPPLEMENT, CHARGE_PUMP_DESCRIPTOR_SHA256,
                                  load_prepared, registry_for, source_parse_context, source_parse_policy_sha256)
    from n2s.design_hierarchy import parse_design
    from n2s.hierarchy_render import verify_hierarchy_drawio, extract_saved_hierarchy_pages, _page_circuit, _compose_saved_pages, page_key
    from n2s.eda.hierarchy_xschem import verify_native_hierarchy
    from n2s.eda.source_invocation import compare_source_invocations
    from scripts.verify_align_ngspice import compare_pin_fidelity
    from scripts.verify_align_supplement import _physical_bulk
    out = Path(out_dir);out.mkdir(parents=True, exist_ok=True)
    document_path, native_top = Path(document_path), Path(native_top)
    result = {'profile': metadata.get('preparation_profile'), 'status': 'failed',
              'strict_source_status': metadata.get('strict_source_input_status'),
              'document': str(document_path), 'native_top': str(native_top),
              'physical_inventory': {'status': 'not_run'},
              'simulation': {'status': 'not_simulatable', 'blockers': ['original_model_unavailable']},
              'meaning': 'Image-adjudicated two-terminal MIM and explicitly adopted HVT signatures only; original library/model not recovered.'}
    try:
        if metadata.get('preparation_profile') != CHARGE_PUMP_SUPPLEMENT:
            raise ValueError('requires the exact approved charge-pump supplemental profile')
        registry = registry_for(metadata);source = load_prepared(metadata)
        descriptor = json.loads(Path(metadata['registry_context']['descriptor_path']).read_text())
        design = parse_design(Path(metadata['normalized_path']).read_text(), metadata['id'], top=metadata['top'],
                              title=False, registry=registry, **source_parse_context(metadata))
        composition = compare_pin_fidelity(source, design.flatten());result['source_composition'] = composition
        if (composition['status'] != 'passed' or len(design.instances) != 5 or len(source.devices) != 35 or
                sum(len(d.pins) for d in source.devices) != 130):
            raise ValueError('source hierarchy must preserve exact fivepages/35leaves/130orderedroles')
        text = document_path.read_text();initial_native = _native_inputs(native_top)
        result['artifact_binding'] = {'document_sha256': _sha(document_path),
            'raw_source_sha256': metadata['source_sha256'], 'normalized_source_sha256': _sha(metadata['normalized_path']),
            'descriptor_sha256': CHARGE_PUMP_DESCRIPTOR_SHA256,
            'source_parse_policy_sha256': source_parse_policy_sha256(metadata), 'native_input_sha256': initial_native}
        saved = verify_hierarchy_drawio(design, text, fidelity_checker=compare_pin_fidelity)
        result['saved_hierarchy'] = saved
        actual_pages = extract_saved_hierarchy_pages(design, text)
        saved_composed = _compose_saved_pages(design, {p: c for p, (c, _) in actual_pages.items()})
        result['saved_source_letters'] = compare_source_invocations(source, saved_composed)
        physical, issues, mos_count, cap_terminals = {}, [], 0, 0
        local_letters = {}
        for path, (actual, drawing) in actual_pages.items():
            local = _page_circuit(design.view(path));key = page_key(path)
            local_letters[key] = compare_source_invocations(local, actual)
            names = [d.name for d in local.devices if d.kind in ('nmos', 'pmos')]
            bulks = _physical_bulk(local, drawing, 'unused-all-MOS', expected_instances=names)
            caps = _physical_caps(local, actual, drawing,
                                  expected_names=descriptor['typed_instances']['mimcap'] if not path else ())
            physical[key] = {'bulk': bulks, 'capacitors': caps}
            mos_count += len(bulks['instances']);cap_terminals += sum(len(r['terminals']) for r in caps['instances'])
            if bulks['status'] != 'passed' or caps['status'] != 'passed':issues.append(key)
        result['saved_local_source_letters'] = {
            'status': 'passed' if all(r['status'] == 'passed' for r in local_letters.values()) else 'failed',
            'pages': local_letters, 'meaning': 'Actual local primitive and source-defined X invocation letters.'}
        if mos_count != 30 or cap_terminals != 10:issues.append('PhysicalInventoryCardinality')
        result['physical_inventory'] = {'status': 'passed' if not issues else 'failed',
            'mos_bulk_endpoints': mos_count, 'capacitor_endpoints': cap_terminals, 'pages': physical, 'issues': issues}
        actual_native, native_text, native = verify_native_hierarchy(native_top, design, fidelity_checker=compare_pin_fidelity,
                                                          registry=registry, boundary_drawing=document_path)
        (out/'actual_native.sp').write_text(native_text)
        result['native'] = native
        result['native_source_letters'] = compare_source_invocations(source, actual_native)
        unchanged = text == document_path.read_text() and initial_native == _native_inputs(native_top)
        result['actual_input_files_unchanged_during_check'] = unchanged
        if (unchanged and saved['verified'] and saved['visible_full'] is True and native['verified'] and
                result['physical_inventory']['status'] == 'passed' and
                result['saved_local_source_letters']['status'] ==
                result['saved_source_letters']['status'] == result['native_source_letters']['status'] == 'passed'):
            result['status'] = 'passed'
    except Exception as exc:
        result['error'] = f'{type(exc).__name__}: {exc}'
    (out/'supplemental_report.json').write_text(json.dumps(result, indent=2, default=str)+'\n')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--metadata',type=Path,required=True)
    p.add_argument('--document',type=Path,required=True);p.add_argument('--native-top',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    row=json.loads(a.metadata.read_text())['pairs'][0]
    report=verify_charge_pump_artifact(row,a.document,out_dir=a.out,native_top=a.native_top)
    print(json.dumps({'status':report['status'],'error':report.get('error')}));return int(report['status']!='passed')


if __name__=='__main__':raise SystemExit(main())
