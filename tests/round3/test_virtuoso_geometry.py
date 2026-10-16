"""Offline adaptation contracts; synthetic masters are never PDK/native evidence."""
from copy import deepcopy
import json

import pytest

from test_virtuoso_backend import fixture
from n2s.eda.virtuoso import MappingError, compare_native_dump, compile_skill, fit_master, write_package
from n2s.eda.virtuoso_geometry import adapt_design, audit_geometry
from n2s.eda.virtuoso_mapping import apply_measurements, audit_netlist, measurement_script


def nonrigid_fixture():
    design, mapping = fixture()
    spec = next(iter(mapping['masters'].values()))
    # This horizontal native master has 0.8 spacing; source symbol has 0.6.
    spec['bbox'] = [-.1, -.2, .9, .2]
    spec['pins'] = {'p': dict(terminal='PLUS', xy=[0, 0], access_index=0),
                    'n': dict(terminal='MINUS', xy=[.8, 0], access_index=0)}
    return design, mapping


def test_nonrigid_master_adapts_and_routes_without_mutating_semantics():
    design, mapping = nonrigid_fixture(); before = deepcopy(design)
    dev = design['cells']['divider']['devices'][0]
    with pytest.raises(MappingError, match='cannot fit'):
        fit_master({'p': [0, 0], 'n': [.8, 0]}, {r: [x*.01, -y*.01] for r, (x, y) in dev['pin_positions'].items()})
    adapted, report = adapt_design(design, mapping)
    assert report['audit']['offline_geometry_verified'] and report['audit']['pins_checked'] == 4
    assert report['audit']['native_execution'] == 'not_run'
    assert design == before
    for old, new in zip(design['cells']['divider']['devices'], adapted['cells']['divider']['devices']):
        assert old['pin_positions'] != new['pin_positions']
        for field in ('name', 'model', 'params', 'source_params', 'refs', 'pins', 'path'):
            assert old[field] == new[field]
    assert adapted['cells']['divider']['native_adaptation']['label_fallback_nets'] == []


def test_large_master_expands_spacing_preserving_functional_order():
    design, mapping = nonrigid_fixture()
    next(iter(mapping['masters'].values()))['bbox'] = [-.8, -.7, 1.6, .7]
    adapted, report = adapt_design(design, mapping)
    assert report['cells']['divider']['expansion'] > 1
    old = design['cells']['divider']['devices']; new = adapted['cells']['divider']['devices']
    centroid = lambda d: sum(p[1] for p in d['pin_positions'].values()) / len(d['pins'])
    assert centroid(old[0]) < centroid(old[1]) and centroid(new[0]) < centroid(new[1])
    assert report['audit']['offline_geometry_verified']


@pytest.mark.parametrize('change', ['missing_role', 'duplicate_terminal', 'outside_bbox', 'off_grid'])
def test_bad_measurements_fail_closed(change):
    design, mapping = nonrigid_fixture(); spec = next(iter(mapping['masters'].values()))
    if change == 'missing_role': del spec['pins']['p']
    if change == 'duplicate_terminal': spec['pins']['n']['terminal'] = 'PLUS'
    if change == 'outside_bbox': spec['pins']['n']['xy'] = [2, 0]
    if change == 'off_grid': spec['pins']['n']['xy'] = [.85, 0]
    with pytest.raises(MappingError): adapt_design(design, mapping)


@pytest.mark.parametrize('change', ['pin_move', 'wrong_net', 'short', 'missing_connection'])
def test_actual_adapted_geometry_corruption_is_rejected(change):
    design, mapping = nonrigid_fixture(); actual, _ = adapt_design(design, mapping)
    cell = actual['cells']['divider']
    if change == 'pin_move': cell['devices'][0]['pin_positions']['p'][0] += 10
    if change == 'wrong_net': cell['wires'][0]['net'] = 'BAD'
    if change == 'short': cell['wires'].append(dict(cell['wires'][0], net='SHORT'))
    if change == 'missing_connection': cell['wires'] = [w for w in cell['wires'] if w['net'] != 'vout']
    result = audit_geometry(actual, mapping)
    assert not result['offline_geometry_verified'] and result['errors']


def test_repeated_child_adapts_different_parent_pin_spans():
    design, mapping = nonrigid_fixture(); child = deepcopy(design['cells']['divider'])
    parent = deepcopy(child); parent['devices'] = []; parent['wires'] = []; parent['labels'] = []
    for i, span in enumerate((80, 150)):
        parent['devices'].append(dict(name=f'X{i}', kind='subckt', model='divider', child_cell='child',
            pins={'vin': 'vin', 'vout': f'out{i}', 'vss': 'vss'},
            pin_positions={'vin': [100+i*300, 100], 'vout': [100+i*300+span, 100], 'vss': [100+i*300+span, 200]},
            params={}, refs={}, path=[f'X{i}'], source_params={}, visible_text=f'X{i}'))
    parent['ports'] = [p for p in parent['ports'] if p['name'] != 'vout']
    design['cells'] = {'divider': parent, 'child': child}
    adapted, report = adapt_design(design, mapping)
    assert report['audit']['offline_geometry_verified']
    assert len(adapted['cells']['divider']['devices']) == 2
    assert list(adapted['native_symbols']['child']['pins']) == ['vin', 'vout', 'vss']
    compile_skill(design, mapping)
    parent['devices'][0]['pins'] = {'vout': 'out0', 'vin': 'vin', 'vss': 'vss'}
    with pytest.raises(MappingError, match='ordered'): adapt_design(design, mapping)


def test_measurement_import_uses_explicit_identity_and_access_selection():
    design, mapping = nonrigid_fixture(); key, spec = next(iter(mapping['masters'].items()))
    mapping['confirmed'] = False; spec['confirmed'] = False
    spec['pins']['p']['access_index'] = 1
    rows = [f'MASTER\t{key}\tOFFLINE_FIXTURE\tres\tsymbol', f'BBOX\t{key}\t-.1\t-.2\t.9\t.2',
            f'PIN\t{key}\tPLUS\t0\t.1\t0', f'PIN\t{key}\tPLUS\t1\t0\t0', f'PIN\t{key}\tMINUS\t0\t.8\t0']
    text = '\n'.join(rows); result = apply_measurements(mapping, text)
    assert result['masters'][key]['pins']['p']['xy'] == [0, 0]
    assert not result['confirmed'] and not result['masters'][key]['confirmed']
    assert 'n2sMeasureMaster' in measurement_script(mapping, '/lab/new.tsv', '/lab/support.il')
    for wrong in (text.replace('OFFLINE_FIXTURE', 'OTHER'), text.replace('PLUS\t1', 'PLUS\t2'), text+'\n'+rows[0]):
        with pytest.raises(MappingError): apply_measurements(mapping, wrong)


def test_hierarchy_label_fallback_is_explicit_and_recorded():
    design, mapping = nonrigid_fixture(); child = deepcopy(design['cells']['divider'])
    parent = deepcopy(child); parent['devices'] = []; parent['wires'] = []; parent['labels'] = []
    for i in range(2):
        offset = 340*i
        parent['devices'].append(dict(name=f'X{i}', kind='subckt', model='divider', child_cell='child',
            pins={'vin': 'vin', 'vout': f'out{i+1}', 'vss': 'vss'},
            pin_positions={'vin': [320+offset, 156], 'vout': [380+offset, 156], 'vss': [260+offset, 106]},
            params={}, refs={}, path=[f'X{i}'], source_params={}, visible_text=f'X{i}'))
    parent['ports'] = [dict(name=n, index=i, direction='inout', point=p) for i, (n, p) in enumerate(
        [('vin', [200, 226]), ('out1', [200, 256]), ('out2', [200, 286]), ('vss', [220, 106])])]
    design['cells'] = {'divider': parent, 'child': child}
    with pytest.raises(MappingError, match='fallback is disabled'): adapt_design(design, mapping)
    mapping['allow_label_fallback'] = True
    adapted, report = adapt_design(design, mapping)
    assert report['audit']['offline_geometry_verified']
    assert report['cells']['divider']['label_fallback_nets']
    mapping['allow_label_fallback'] = False
    assert not audit_geometry(adapted, mapping)['offline_geometry_verified']


def test_db_audit_checks_actual_master_and_pin_position():
    design, mapping = nonrigid_fixture(); _, expected, _ = compile_skill(design, mapping)
    for kind, index, value in [('PINXY', 4, '99'), ('MASTER', 3, 'OTHER_LIBRARY')]:
        wrong = deepcopy(expected); next(r for r in wrong if r[1] == kind)[index] = value
        actual = '\n'.join('\t'.join(row) for row in wrong)
        assert not compare_native_dump(expected, actual)['db_contract_ok']


def test_context_preserved_requires_explicit_lab_adapter(tmp_path):
    design, mapping = nonrigid_fixture()
    design['cells']['divider']['source_context']['models'] = {'nch': '.model nch nmos level=1'}
    with pytest.raises(MappingError, match='context adapter'): compile_skill(design, mapping)
    mapping['context_procedure'] = 'labApplyContext'
    mapping['netlist_procedure'] = 'labNetlist'
    status = write_package(design, tmp_path, mapping)
    assert status['native_execution'] == 'not_run' and not status['native_netlist_verified']
    assert json.loads((tmp_path/'source_context.json').read_text())['divider']['models']['nch'].endswith('level=1')
    assert json.loads((tmp_path/'netlist_request.json').read_text())['cells']['divider']['ordered_ports'] == ['vin', 'vout', 'vss']
    assert 'labApplyContext(cv ' in (tmp_path/'import.il').read_text()


@pytest.mark.parametrize('change', ['value', 'ports', 'model', 'input_drop'])
def test_netlist_interface_rejects_semantic_corruption(change):
    source = '.model nch nmos level=1\n.subckt top vin out vss\nM1 out vin vss vss nch w=1u l=1u\nR1 out vss 1k\n.ends\n'
    good = audit_netlist(source, source, reference_top='top', actual_top='top')
    assert good['netlist_contract_ok'] and not good['native_netlist_verified']
    actual = source
    if change == 'value': actual = actual.replace('1k', '2k')
    if change == 'ports': actual = actual.replace('top vin out vss', 'top out vin vss')
    if change == 'model': actual = actual.replace('level=1', 'level=2')
    if change == 'input_drop': actual = actual.replace('R1 out vss 1k\n', '')
    assert not audit_netlist(source, actual, reference_top='top', actual_top='top')['netlist_contract_ok']
