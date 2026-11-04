"""Finite adopted gate-driver schema preserves source and actual physical evidence."""
from copy import deepcopy
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import shutil

import pytest

from n2s.align_inputs import (
    GATE_DRIVER_DESCRIPTOR, GATE_DRIVER_SUPPLEMENT, InputPreparationError,
    align_registry, load_prepared, prepare_all, prepare_gate_driver_supplement, registry_for,
)

ROOT = Path(__file__).resolve().parents[2]
PAIRS = ROOT / 'data/align_pairs'


@pytest.fixture(scope='module')
def supplement(tmp_path_factory):
    return prepare_gate_driver_supplement(PAIRS, tmp_path_factory.mktemp('gate-driver-prepared'))


def test_strict_55_and_original_unknown_master_contract_are_unchanged(tmp_path, supplement):
    strict = prepare_all(PAIRS, tmp_path / 'strict')
    assert strict['summary'] == {'parsed': 47, 'blocked': 8}
    assert strict['unexpected_failures'] == []
    original = next(r for r in strict['pairs'] if r['id'] == 'cdb_pm_gate_driver_dldo')
    assert original['input_status'] == supplement['pairs'][0]['strict_source_input_status'] == 'blocked'
    assert 'pch_hvt' in original['blocked_reason']
    assert align_registry('pch_hvt') is None


def test_adopted_schema_preserves_all_ten_devices_40_roles_and_source_semantics(supplement):
    assert supplement['summary'] == {'parsed': 1}
    row = supplement['pairs'][0]
    c = load_prepared(row)
    assert len(c.devices) == 10 and sum(len(d.pins) for d in c.devices) == 40
    assert sum(d.kind == 'pmos' for d in c.devices) == 4
    assert sum(d.kind == 'nmos' for d in c.devices) == 6
    assert c.models == {} and c.ports == c.interface.ports == []
    assert row['scope'] == 'whole_deck' and row['top'] is None
    assert not row['simulation_ready'] and row['simulation_status'] == 'not_simulatable'
    assert row['simulation_blocker'] == 'original_model_unavailable'
    assert row['preparation_profile'] == GATE_DRIVER_SUPPLEMENT
    assert c.meta['source_parse_context'] == {'dialect': 'spice', 'ground_aliases': False}
    assert c.interface.aliases == {} and 'gnd' in c.nets()
    assert '0' not in c.nets()  # Declared global0 has no source device incident on it.
    by_name = {d.name: d for d in c.devices}
    d = by_name['M5']
    assert d.kind == 'pmos' and str(d.model) == 'pch_hvt'
    assert d.pins == {'d': 'Dout', 'g': 'Din', 's': 'Vdd', 'b': 'Vdd'}
    assert d.params_raw == {'l': '60n', 'w': '120.0n', 'm': '5', 'nf': '1'}
    assert d.params['m'].value == Decimal('5')
    assert d.params['l'].value == Decimal('60e-9')
    for name in ['M4', 'M6']:
        assert by_name[name].params_raw == {'lr': '60n', 'wr': '600n', 'nr': '1'}
        assert 'l' not in by_name[name].params_raw and 'w' not in by_name[name].params_raw
    registry = registry_for(row)
    assert registry('pch_hvt') == ('pmos', ('d', 'g', 's', 'b'), 0)
    for model in ['pch_lvt', 'nch_hvt', 'pch_25', 'mimcap', 'pch_hvt_other']:
        assert registry(model) is None
    assert 'image_trace' not in repr(c.meta) and 'ordered_nodes' not in repr(c.meta)


@pytest.mark.parametrize('changed', ['source_hash', 'image_hash', 'declaration_hash', 'master',
                                      'arity', 'roles', 'case', 'defaults', 'bulk_set'])
def test_immutable_descriptor_rejects_changed_authority_signature_and_scope(tmp_path, changed):
    desc = json.loads(GATE_DRIVER_DESCRIPTOR.read_text())
    if changed == 'source_hash':
        desc['approved_sources']['cdb_pm_gate_driver_dldo'] = '0' * 64
    elif changed == 'image_hash':
        desc['authority_image']['sha256'] = '0' * 64
    elif changed == 'declaration_hash':
        desc['authority_files'][0]['sha256'] = '0' * 64
    elif changed == 'master':
        desc['primitive']['master'] = 'pch_lvt'
    elif changed == 'arity':
        desc['primitive']['arity'] = 3
    elif changed == 'roles':
        desc['primitive']['ordered_roles'] = ['s', 'g', 'd', 'b']
    elif changed == 'case':
        desc['approved_sources']['cdb_pm_charge_pump'] = desc['approved_sources'].pop('cdb_pm_gate_driver_dldo')
    elif changed == 'defaults':
        desc['primitive']['defaults'] = {'l': '1', 'w': '1'}
    else:
        desc['physical_bulk_instances'] = ['M5']
    with pytest.raises(InputPreparationError, match='immutable'):
        prepare_gate_driver_supplement(PAIRS, tmp_path / 'out', descriptor=desc)


@pytest.mark.parametrize('changed', ['source', 'image', 'declaration', 'unrelated_case',
                                      'normalized_m', 'normalized_lr', 'formal_scope', 'profile'])
def test_context_cannot_rebind_actual_source_image_declaration_or_normalization(tmp_path, supplement, changed):
    row = deepcopy(supplement['pairs'][0])
    if changed == 'source':
        path = tmp_path / 'source.sp'
        path.write_bytes(Path(row['source_path']).read_bytes() + b'\n// changed source\n')
        row['source_path'] = str(path)
        row['source_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
    elif changed == 'image':
        path = tmp_path / 'other.png';path.write_bytes(b'other pixels')
        row['registry_context']['authority_image_path'] = str(path)
    elif changed == 'declaration':
        desc = json.loads(GATE_DRIVER_DESCRIPTOR.read_text())
        for entry in desc['authority_files']:
            path = tmp_path / entry['relative_path'];path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(PAIRS / entry['relative_path'], path)
        path = tmp_path / desc['authority_files'][0]['relative_path']
        path.write_bytes(path.read_bytes().replace(b'PCH_HVT pmos', b'PCH_HVT nmos'))
        row['registry_context']['authority_root'] = str(tmp_path)
    elif changed == 'unrelated_case':
        row['id'] = 'cdb_pm_charge_pump'
    elif changed.startswith('normalized_'):
        path = tmp_path / 'wrong.sp'
        old, new = ('m=5', 'm=1') if changed == 'normalized_m' else ('lr=60n', 'l=60n')
        path.write_text(Path(row['normalized_path']).read_text().replace(old, new))
        row['normalized_path'] = str(path)
    elif changed == 'formal_scope':
        row['top'], row['scope'] = 'invented_interface', 'declared_dut'
    else:
        row['registry_context']['profile'] = 'unapproved_pch_context'
    with pytest.raises(InputPreparationError):
        registry_for(row)


@pytest.mark.parametrize('nodes', ['d g s', 'd g s b extra'])
def test_actual_native_custom_master_cannot_omit_or_add_terminal(supplement, nodes):
    from n2s.eda.xschem import parse_xschem_netlist
    text = f'.subckt actual d g s b extra\nX5 {nodes} pch_hvt l=60n w=120n m=5 nf=1\n.ends actual\n'
    with pytest.raises(ValueError):
        parse_xschem_netlist(text, registry=registry_for(supplement['pairs'][0]))


ARTIFACT = ROOT / 'tests/round7/fixtures/gate_driver_bulk4.drawio'
XSCHEM = __import__('os').environ.get('N2S_XSCHEM') or shutil.which('xschem')
native = pytest.mark.skipif(not XSCHEM, reason='actual xschem is required')


@pytest.fixture(scope='module')
def final_native(supplement, tmp_path_factory):
    if not XSCHEM:
        pytest.skip('actual xschem is required')
    from scripts.verify_align_supplement import verify_supplemental_artifact
    row = supplement['pairs'][0]
    report = verify_supplemental_artifact(row, ARTIFACT,
                                         out_dir=tmp_path_factory.mktemp('gate-final-positive'))
    assert report['status'] == 'passed', report
    return row, report


@native
def test_actual_saved_final_all_ten_bulks_native_40_roles_and_full_attributes(final_native):
    _, report = final_native
    assert report['explicit_bulk']['status'] == 'passed'
    assert len(report['explicit_bulk']['instances']) == 10
    assert all(row['physical_bulk_role'] and (row['wire_contacts'] or row['named_terminal_contacts'])
               for row in report['explicit_bulk']['instances'])
    assert report['native_required_profile'] and report['saved_drawing_passed']
    native_report = report['native_report']
    assert native_report['pin_fidelity']['devices_compared'] == 10
    assert native_report['pin_fidelity']['pins_compared'] == 40
    assert native_report['pin_fidelity']['attributes_status'] == 'passed'
    assert native_report['native_artifact']['status'] == 'passed'
    assert native_report['ports']['status'] == 'not_declared'
    assert native_report['inferred_native_boundary']['status'] == 'passed'
    assert report['simulation'] == {'status': 'not_simulatable', 'blockers': ['original_model_unavailable']}
    actual = Path(native_report['native']['netlist']).read_text()
    assert '__n2s_node_gnd' in actual  # Actual reversible emitted spelling, not a source patch.
    assert 'pch_hvt' in actual and 'lr=' in actual and 'wr=' in actual and 'nr=' in actual


def _mutate_saved_scene(mutation):
    from n2s.drawio import read_drawio
    from n2s.extract import _near, _on_segment
    from n2s.schematic import NAME_ROLES
    from n2s.symbols import LIB
    drawing = read_drawio(ARTIFACT.read_text(), scene=True)
    target = next(i for i in drawing.insts.values() if i.role == 'device' and i.dev == 'M5')
    if mutation.startswith('rf_'):
        target = next(i for i in drawing.insts.values() if i.role == 'device' and i.dev == 'M4')
    if mutation == 'bare_bulk_removed':
        target = next(i for i in drawing.insts.values() if i.role == 'device' and i.dev == 'M14')
    bp = target.pin_xy('b')
    body_wires = [w for w in drawing.wires if any(_on_segment(bp, a, b) for a, b in zip(w.pts, w.pts[1:]))]
    body_labels = [i for i in drawing.insts.values() if i.role in NAME_ROLES and 't' in i.sym.pins
                   and any(_near(i.pin_xy('t'), p) for w in body_wires for p in w.pts)]
    if mutation == 'gate':
        gp = target.pin_xy('g')
        drawing.wires = [w for w in drawing.wires
                         if not any(_on_segment(gp, a, b) for a, b in zip(w.pts, w.pts[1:]))]
        label = deepcopy(body_labels[0]);label.id = 'mutation_M5_gate'
        delta = (gp[0] - label.pin_xy('t')[0], gp[1] - label.pin_xy('t')[1])
        label.x += delta[0];label.y += delta[1]
        label.label = label.net = 'Vb';label.attrs['n2s_net'] = 'Vb'
        drawing.insts[label.id] = label
    elif mutation == 'ds':
        target.flipV = not target.flipV
    elif mutation == 'bulk_wrong_rail':
        assert len(body_labels) == 1
        body_labels[0].label = body_labels[0].net = 'gnd'
        body_labels[0].attrs['n2s_net'] = 'gnd'
        for wire in body_wires:
            wire.net = 'gnd'
        target.attrs['n2s_bulk'] = 'gnd'
    elif mutation in ['bulk_disconnect_hidden', 'bulk_removed', 'bare_bulk_removed']:
        assert body_wires
        drawing.wires = [w for w in drawing.wires if all(w is not other for other in body_wires)]
        for label in body_labels:
            del drawing.insts[label.id]
        target.attrs['n2s_b'] = target.attrs['n2s_bulk']
        if mutation != 'bulk_disconnect_hidden':
            target.sym = LIB['nmos3' if mutation == 'bare_bulk_removed' else 'pmos3']
    elif mutation == 'model':
        target.label = target.label.replace('pch_hvt', 'pch_lvt')
        target.attrs['n2s_model'] = 'pch_lvt'
    elif mutation == 'gnd_short':
        for inst in drawing.insts.values():
            if inst.role in NAME_ROLES and inst.net == 'gnd':
                inst.label = inst.net = '0';inst.attrs['n2s_net'] = '0'
        for wire in drawing.wires:
            if wire.net == 'gnd':wire.net = '0'
    else:
        key = mutation.removeprefix('rf_')
        old, value = {'m': ('5', '6'), 'w': ('120n', '240n'), 'l': ('60n', '120n'),
                      'lr': ('60n', '120n'), 'wr': ('600n', '1200n'), 'nr': ('1', '2'),
                      'omit_nr': ('1', '')}[key]
        if key == 'omit_nr':
            target.attrs.pop('n2s_p_nr');target.attrs.pop('n2s_v_nr')
            target.label = target.label.replace('nr=1', '')
        else:
            target.attrs['n2s_p_' + key] = value
            target.attrs['n2s_v_' + key] = {'240n': '2.4e-7', '120n': '1.2e-7',
                                          '1200n': '1.2e-6'}.get(value, value)
            target.label = target.label.replace(key + '=' + old, key + '=' + value)
    return drawing


DRAWING_MUTATIONS = ['gate', 'ds', 'bulk_wrong_rail', 'bulk_disconnect_hidden', 'bulk_removed',
                     'bare_bulk_removed', 'model', 'm', 'w', 'l', 'rf_lr', 'rf_wr', 'rf_nr',
                     'rf_omit_nr', 'gnd_short']


@native
@pytest.mark.parametrize('mutation', DRAWING_MUTATIONS)
def test_actual_saved_mutations_do_not_receive_source_repairs(final_native, tmp_path, mutation):
    from n2s.drawio import to_drawio
    from scripts.verify_align_supplement import verify_supplemental_artifact
    row, _ = final_native
    path = tmp_path / (mutation + '.drawio');path.write_text(to_drawio(_mutate_saved_scene(mutation)))
    report = verify_supplemental_artifact(row, path, out_dir=tmp_path / 'check')
    assert report['status'] == 'failed', report
    if 'bulk' in mutation:
        assert report['explicit_bulk']['status'] == 'failed', report
    else:
        assert not report['native_required_profile'], report
    if mutation == 'gate':
        issues = report['drawing_pin_fidelity']['issues']
        assert any(i.get('ref') == 'M5' and i.get('field') == 'pins.g' for i in issues), issues


@native
def test_stale_positive_cannot_authorize_changed_actual_saved_bytes(final_native, tmp_path):
    from n2s.drawio import to_drawio
    from scripts.verify_align_supplement import verify_supplemental_artifact
    row, positive = final_native
    path = tmp_path / 'changed.drawio';path.write_text(to_drawio(_mutate_saved_scene('m')))
    report = verify_supplemental_artifact(row, path, out_dir=tmp_path / 'check',
                                         native_report=positive['native_report'])
    assert report['status'] == 'failed' and 'bound' in report['error'], report


@native
@pytest.mark.parametrize('mutation', ['deleted_port', 'plain_label', 'wrong_port', 'model', 'm', 'lr'])
def test_actual_saved_native_mutations_reject_without_regenerating_bundle(final_native, tmp_path, mutation):
    from scripts.verify_align_supplement import verify_supplemental_artifact
    row, positive = final_native
    native_report = deepcopy(positive['native_report'])
    bundle = Path(native_report['native']['bundle'])
    changed = tmp_path / 'bundle';shutil.copytree(bundle, changed)
    schematic = next(changed.glob('*.sch'));text = schematic.read_text();lines = text.splitlines()
    if mutation in ['deleted_port', 'plain_label', 'wrong_port']:
        index = next(i for i, line in enumerate(lines) if 'devices/iopin.sym' in line and 'lab=Dout' in line)
        if mutation == 'deleted_port':
            del lines[index]
        elif mutation == 'plain_label':
            lines[index] = lines[index].replace('devices/iopin.sym', 'devices/lab_pin.sym')
        else:
            lines[index] = lines[index].replace('lab=Dout', 'lab=Vb')
    else:
        name = 'M4' if mutation == 'lr' else 'M5'
        index = next(i for i, line in enumerate(lines) if 'name=' + name + ' ' in line)
        old, new = {'model': ('model=pch_hvt', 'model=pch_lvt'), 'm': ('m=5', 'm=6'),
                    'lr': ('lr=60n', 'lr=120n')}[mutation]
        assert old in lines[index];lines[index] = lines[index].replace(old, new)
    schematic.write_text('\n'.join(lines) + '\n')
    native_report['native']['bundle'] = str(changed)
    report = verify_supplemental_artifact(row, ARTIFACT, out_dir=tmp_path / 'check', native_report=native_report)
    assert report['status'] == 'failed' and not report['native_required_profile'], report
    assert report['drawing_pin_fidelity']['status'] == 'passed'
    if mutation in ['deleted_port', 'plain_label', 'wrong_port']:
        assert report['native_report']['inferred_native_boundary']['status'] == 'failed'
