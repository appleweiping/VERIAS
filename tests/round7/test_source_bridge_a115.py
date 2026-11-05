"""Pure source bridge executor tests; expectations are separately frozen data."""
import hashlib

from n2s.source_bridge import SourcePolicy, prepare_full
from n2s.source_contract import InterfaceFact, Origin, SourceFacts


def test_empty_typed_spine():
    origin = Origin("synthetic", hashlib.sha256(b"").hexdigest())
    facts = SourceFacts("spice_source", origin, "", (), (),
                        InterfaceFact(None, "not_declared", (), origin), case_policy="insensitive")
    prepared = prepare_full(facts, SourcePolicy())
    assert prepared.source_facts is facts
    assert prepared.circuit.devices == []
    assert prepared.circuit.globals == set()

from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
from decimal import Decimal
import json
from pathlib import Path

import pytest

from n2s import source_adapters as adapters
from n2s.netlist import Circuit, Device
from n2s.semantics import Canon
from n2s.source_bridge import (PreparedCase, PreparedLimited, SourceBlocked,
                               check_prepared, inspect_prepared, prepare_limited)
from n2s.source_contract import (DeviceFact, FieldFact, ParameterFact, StatementFact,
                                 TerminalFact)

FIXTURES = Path(__file__).with_name('source_bridge_oracle')
HISTORICAL_ROOT = Path('/workspace/n2s-cloud/continuation')
BASE = FIXTURES / 'source-bridge-independent-expectations-01'
ORACLE = FIXTURES / 'source-oracle-A113-01'
FULL = ('AG_DEV_01', 'AG_DEV_02', 'MICK_DEV_01', 'MICK_DEV_03', 'SG_DEV_01', 'SG_DEV_09')
LIMITED = ('CI2N_DEV_01', 'CI2N_DEV_08')


def checked(path, sha):
    location = Path(path)
    if location.is_relative_to(HISTORICAL_ROOT) and not location.is_relative_to(FIXTURES):
        location = FIXTURES / location.relative_to(HISTORICAL_ROOT)
    data = location.read_bytes()
    assert hashlib.sha256(data).hexdigest() == sha
    return data


@pytest.fixture(scope='module')
def frozen():
    checked(BASE / 'FREEZE.json', 'eac133b93be47de1faab1bba23cb2ca82d7f902c5b55f3cc3b865cc07ea641ee')
    freeze = json.loads((BASE / 'FREEZE.json').read_text())
    for name, info in freeze['artifacts'].items():
        checked(BASE / name, info['sha256'])
    for path, digest in json.loads((BASE / 'INPUT_HASHES.json').read_text())['goldens_and_producer_inputs'].items():
        checked(path, digest)
    return freeze


def source_input(cid):
    original = json.loads((ORACLE / 'EXPECTED_FREEZE.json').read_text())
    item = original['golden'][cid]['producer_fixture']
    raw = checked(item['path'], item['sha256'])
    kwargs = dict(source_name=item['path'], expected_sha256=item['sha256'])
    if cid.startswith('AG'):
        return adapters.adapt_spectre_fragment(raw, **kwargs)
    if cid.startswith('MICK'):
        return adapters.adapt_lt_manifest(raw, **kwargs)
    if cid.startswith('SG'):
        schema = json.loads(checked(original['schema_evidence'], original['schema_evidence_sha256']))
        schemas = tuple(adapters.TerminalSchema(k, {'capacitor': 'cap'}.get(v['kind'], v['kind']),
                            tuple(p['name'] for p in v['ordered_pins']), Origin(v['source_path'], v['sha256']))
                        for k, v in schema.items())
        return adapters.adapt_spice_source(raw, schemas=schemas, **kwargs)
    return adapters.adapt_limited_json(raw, **kwargs)


def canon_is(actual, expected):
    assert isinstance(actual, Canon)
    assert actual.kind == expected['kind']
    assert actual.text == expected['text']
    assert actual.scope == expected['scope']
    assert actual.dialect == expected['dialect']
    value = expected['value_decimal']
    assert actual.value is None if value is None else isinstance(actual.value, Decimal) and actual.value == Decimal(value)


@pytest.mark.parametrize('cid', FULL)
def test_six_full_exact_literal_expectations(frozen, cid):
    # Expected values are the preimplementation literal files, never generated
    # by the bridge, its snapshot/audit, a writer, or a normalizer.
    want = json.loads((BASE / f'{cid}.bridge.expected.json').read_text())
    facts = source_input(cid)
    result = prepare_full(facts, SourcePolicy())
    assert isinstance(result, PreparedCase), result
    assert result.source_facts is facts
    assert isinstance(result.circuit, Circuit)
    c = result.circuit
    assert len(c.devices) == want['device_count']
    assert sum(len(d.pins) for d in c.devices) == want['role_count']
    assert facts.origin.sha256 == want['sourcefacts_raw_source_sha256']
    for field in ('state', 'name', 'formals'):
        expected = want['root_boundary'][field]
        assert getattr(result.boundary.root, field) == (tuple(expected) if field == 'formals' else expected)
    assert c.ports == c.interface.ports == []
    assert c.globals == set() and c.interface.aliases == {}
    assert c.interface.ground == want['circuit']['interface_ground']
    assert c.ledger is None and c.subckts == {} and c.hierarchy == {}
    assert c.meta['value_types'] == 'canon'
    for actual, binding, presence, expected in zip(c.devices, result.bindings, result.presence_policy.devices,
                                                   want['circuit']['devices'], strict=True):
        assert isinstance(actual, Device)
        assert actual.name == expected['name']
        assert actual.path == tuple(expected['path'])
        assert actual.kind == expected['kind']
        assert actual.dialect == expected['dialect']
        assert actual.letter == expected['transport_letter']
        assert actual.spiceprefix == expected['spiceprefix']
        assert binding.source_invocation == expected['source_invocation']
        assert binding.source_scope == expected['source_scope']
        assert list(actual.pins.items()) == [(p['role'], p['net']) for p in expected['pins_ordered']]
        assert [(p.order, p.source_role, p.computation_role, p.source_net) for p in binding.roles] == [
            (p['order'], p['source_role'], p['role'], p['net']) for p in expected['pins_ordered']]
        if expected['model'] is None:
            assert actual.model is None
        else:
            canon_is(actual.model, expected['model'])
        assert presence.model.state == expected['model_presence']['state']
        assert presence.model.raw == expected['model_presence']['raw']
        assert presence.model_definition.state == expected['model_definition']['state']
        assert list(actual.params_raw.items()) == [tuple(p) for p in expected['params_raw_ordered']]
        assert list(actual.params) == [p[0] for p in expected['params_ordered']]
        for key, cv in expected['params_ordered']:
            canon_is(actual.params[key], cv)
        assert isinstance(actual.mult, Decimal) and actual.mult == Decimal(expected['mult_decimal'])
        assert binding.mult_source_key == expected['mult_provenance']['source_key']
        if binding.mult_source_key is None:
            assert any(s.field == 'mult' and s.value == '1' and s.never_emit_as_source for s in binding.sentinels)
    assert {(r.name, r.source_net, r.kind) for r in result.required_names if r.electrical_required} == {
        (r['name'], r['source_net'], r['kind']) for r in want['required_electrical_names']}
    assert result.support.native == 'not_run' and result.support.numerics == 'not_validated'
    assert check_prepared(result).ok
    assert inspect_prepared(result).sha256 == result.expected_snapshot_sha256
    with pytest.raises(FrozenInstanceError):
        facts.raw_source = 'changed'


@pytest.mark.parametrize('cid', LIMITED)
def test_limited_is_separate(frozen, cid):
    facts = source_input(cid)
    want = json.loads((BASE / f'{cid}.bridge.expected.json').read_text())
    reject = prepare_full(facts, SourcePolicy())
    assert isinstance(reject, SourceBlocked) and reject.code == 'LIMITED_SOURCE_NOT_FULL'
    assert not hasattr(reject, 'circuit')
    actual = prepare_limited(facts)
    assert isinstance(actual, PreparedLimited) and actual.source_facts is facts
    assert len(facts.components) == want['component_count']
    assert sum(len(c.terminals) for c in facts.components) == want['role_count']
    for attribute in ('circuit', 'to_spice', 'full_export'):
        assert not hasattr(actual, attribute)
    with pytest.raises(TypeError):
        inspect_prepared(actual)
    with pytest.raises(TypeError):
        prepare_limited(source_input('AG_DEV_01'))


def synthetic(*, dialect='spectre', params=(), identity='Cell', kind='nmos', invocation=None,
              nets=('d', 'g', 's', 'b'), roles=('D', 'G', 'S', 'B'), model='nmos4'):
    raw = 'synthetic input with explicit typed facts\n'
    origin = Origin('synthetic', hashlib.sha256(raw.encode()).hexdigest())
    supplied = lambda value: FieldFact('supplied', value, origin, value_kind=(
        'expression' if value.startswith(('{', "'", '"')) else 'text'))
    missing = FieldFact('unspecified', None, origin, 'not present in source')
    device = DeviceFact(identity, kind, kind, invocation or ('spectre_instance' if dialect == 'spectre' else 'M'),
                        tuple(TerminalFact(i, role, net, origin) for i, (role, net) in enumerate(zip(roles, nets), 1)),
                        supplied(model) if model is not None else missing,
                        FieldFact('unresolved', model, origin, 'model definition unavailable') if model else missing,
                        tuple(ParameterFact(k, supplied(v)) for k, v in params), origin,
                        schema_origin=origin, case_policy='sensitive' if dialect == 'spectre' else 'insensitive')
    return SourceFacts('spectre_fragment' if dialect == 'spectre' else 'spice_source', origin, raw, (device,), (),
                       InterfaceFact(None, 'not_declared', (), origin), case_policy=device.case_policy)


def prepare(facts):
    result = prepare_full(facts, SourcePolicy())
    assert isinstance(result, PreparedCase), result
    assert check_prepared(result).ok
    return result


@pytest.mark.parametrize('dialect,expected', [('spectre', '2000000'), ('spice', '0.002')])
def test_numeric_source_dialect(dialect, expected):
    p = prepare(synthetic(dialect=dialect, params=(('W', '2M'),)))
    assert p.circuit.devices[0].params['W'].value == Decimal(expected)


def test_exact_parameter_case_and_independent_multiplicity():
    params = (('m', '2'), ('M', '3'), ('Foo', '4'), ('foo', '5'), ('W', '6'), ('w', '7'))
    p = prepare(synthetic(params=params))
    assert list(p.circuit.devices[0].params_raw.items()) == list(params)
    assert p.circuit.devices[0].mult == Decimal(2)
    p = prepare(synthetic(dialect='spice', invocation='X', params=(('m', '2'), ('MF', '3'), ('mult', '5'), ('nf', '7'))))
    assert p.circuit.devices[0].mult == Decimal(2)
    assert p.circuit.devices[0].letter == p.circuit.devices[0].spiceprefix == 'X'


@pytest.mark.parametrize('key', ['m', 'area'])
def test_explicit_one_is_distinct_from_absence(key):
    present = prepare(synthetic(params=((key, '1'),)))
    absent = prepare(synthetic())
    assert key in present.circuit.devices[0].params and key not in absent.circuit.devices[0].params
    assert present.source_fingerprint != absent.source_fingerprint
    if key == 'm':
        assert present.bindings[0].mult_origin == 'explicit_literal_m'
        assert absent.bindings[0].sentinels[0].never_emit_as_source


def test_symbolic_m_cannot_supply_numeric_count():
    p = prepare(synthetic(params=(('m', '{count}'),)))
    m = p.circuit.devices[0].params['m']
    assert (m.kind, m.text, m.value) == ('expr', '{count}', None)
    assert p.support.numeric_count_unavailable == ('Cell',)
    assert p.bindings[0].numeric_count == 'unavailable'
    assert p.bindings[0].sentinels[0].never_emit_as_source


@pytest.mark.parametrize('value', ['PULSE(0 1 0 1n 1n 1u 2u)', 'AC 1', 'SIN(0 1m 1k)', None])
def test_source_spec_is_not_defaulted(value):
    p = prepare(synthetic(dialect='spice', kind='vsrc', invocation='V', roles=('+', '-'), nets=('v', '0'),
                          params=() if value is None else (('value', value),), model=None))
    d = p.circuit.devices[0]
    if value is None:
        assert d.params == d.params_raw == {}
    else:
        assert list(d.params) == ['value']
        assert (d.params['value'].kind, d.params['value'].text, d.params['value'].value) == ('src', value, None)
        assert d.params_raw == {'value': value}


def test_exact_ground_and_explicit_globals_only():
    f = synthetic(nets=('0', 'GND', 'VSS', 'VGND'))
    p = prepare(f)
    assert p.circuit.nets() == ['0', 'GND', 'VSS', 'VGND']
    assert p.circuit.globals == set() and p.circuit.interface.aliases == {}
    assert p.circuit.interface.ground == '0'
    f = replace(f, statements=(StatementFact(0, 'global', '.global VSS GND', f.origin),))
    p = prepare(f)
    assert p.boundary.explicit_globals == ('VSS', 'GND')
    assert p.circuit.globals == {'VSS', 'GND'}
    assert {r.name for r in p.required_names} == {'VSS', 'GND'}
    assert prepare(synthetic()).circuit.interface.ground is None


def test_case_sensitive_flat_paths():
    f = synthetic()
    names = ('Cell', 'cell', 'A/B', 'A_B')
    p = prepare(replace(f, devices=tuple(replace(f.devices[0], identity=n) for n in names)))
    assert [d.path for d in p.circuit.devices] == [(n,) for n in names]


@pytest.mark.parametrize('change,code', [
    ('role', 'UNKNOWN_ROLE_SCHEMA'), ('schema', 'UNPROVED_SCHEMA'),
    ('scope', 'HIERARCHY_NOT_PREPARED'), ('collision', 'IDENTITY_COLLISION'),
    ('param_collision', 'PARAMETER_COLLISION'), ('ambiguous_m', 'AMBIGUOUS_NUMERIC_M'),
    ('raw_sha', 'SOURCE_INTEGRITY'), ('alias', 'ALIAS_POLICY_NOT_PREPARED'),
    ('root_empty', 'HIERARCHY_NOT_PREPARED'), ('root_formals', 'HIERARCHY_NOT_PREPARED'),
    ('child', 'HIERARCHY_NOT_PREPARED'), ('statement', 'UNSUPPORTED_STATEMENT'),
])
def test_invalid_source_fails_closed(change, code):
    f = synthetic(dialect='spice', invocation='X')
    d = f.devices[0]
    if change == 'role': f = replace(f, devices=(replace(d, terminals=d.terminals[:-1] + (replace(d.terminals[-1], role='UNKNOWN'),)),))
    elif change == 'schema': f = replace(f, devices=(replace(d, schema_origin=None),))
    elif change == 'scope': f = replace(f, devices=(replace(d, scope='child'),))
    elif change == 'collision': f = replace(f, devices=(d, replace(d, identity='cell')))
    elif change == 'param_collision': f = synthetic(dialect='spice', params=(('m', '2'), ('M', '3')))
    elif change == 'ambiguous_m': f = synthetic(params=(('m', '1Meg'),))
    elif change == 'raw_sha': f = replace(f, raw_source='changed')
    elif change == 'alias': f = replace(f, explicit_aliases=(('0', 'GND'),))
    elif change in ('root_empty', 'root_formals'): f = replace(f, root_interface=InterfaceFact('DUT', 'declared', () if change == 'root_empty' else ('z', 'a'), f.origin))
    elif change == 'child': f = replace(f, interfaces=(InterfaceFact('child', 'declared', ('z', 'a', 'mid'), f.origin),))
    elif change == 'statement': f = replace(f, statements=(StatementFact(0, 'unknown_semantics', 'unsupported', f.origin),))
    result = prepare_full(f, SourcePolicy())
    assert isinstance(result, SourceBlocked) and result.code == code, result


@pytest.mark.parametrize('bad', ['path', {}, Circuit('wrong', [])])
def test_wrong_input_type(bad):
    assert prepare_full(bad, SourcePolicy()).code == 'INVALID_SOURCE_TYPE'


@pytest.mark.parametrize('cid,identity,mutation', [
    ('AG_DEV_01', 'Q0', 'model_none'), ('AG_DEV_02', 'M12', 'model_none'),
    ('AG_DEV_01', 'Q0', 'model_string'), ('MICK_DEV_03', 'R1', 'parameter_string'),
    ('AG_DEV_02', 'M12', 'ds_exchange'), ('AG_DEV_01', 'Q0', 'remove_fourth'),
    ('MICK_DEV_01', 'Q1', 'add_fourth'), ('SG_DEV_01', 'XCIN_P', 'transport'),
    ('MICK_DEV_01', 'Q1', 'source_invocation'), ('AG_DEV_01', 'Q0', 'area'),
    ('AG_DEV_01', 'Q0', 'm'), ('SG_DEV_09', 'V3', 'pulse_dc'),
    ('MICK_DEV_03', 'Pot', 'expression_value'), ('SG_DEV_01', 'XCIN_P', 'fold_key'),
    ('SG_DEV_01', 'XCIN_P', 'mult'), ('SG_DEV_01', 'XCIN_P', 'delete_param'),
    ('SG_DEV_01', 'XCIN_P', 'fold_name'), ('SG_DEV_09', 'V3', 'globals'),
    ('SG_DEV_09', 'V3', 'alias'), ('AG_DEV_01', 'Q0', 'ports'),
    ('SG_DEV_09', 'V3', 'control'), ('MICK_DEV_03', 'Pot', 'pin_net'),
    ('AG_DEV_01', 'Q0', 'model_value'), ('MICK_DEV_03', 'Pot', 'dialect'),
])
def test_frozen_negative_computation_controls(frozen, cid, identity, mutation):
    f = source_input(cid)
    before = f.to_json()
    p = prepare(f)
    d = p.circuit.device(identity)
    if mutation == 'model_none': d.model = None
    elif mutation == 'model_string': d.model = 'npn'
    elif mutation == 'parameter_string': d.params['value'] = '47'
    elif mutation == 'ds_exchange': d.pins['d'], d.pins['s'] = d.pins['s'], d.pins['d']
    elif mutation == 'remove_fourth': del d.pins['s']
    elif mutation == 'add_fourth': d.pins['s'] = '0'
    elif mutation == 'transport': d.letter = d.spiceprefix = 'C'
    elif mutation == 'source_invocation':
        p = replace(p, bindings=tuple(replace(b, source_invocation='Q') if b.source_identity == identity else b for b in p.bindings))
    elif mutation in ('area', 'm'):
        d.params[mutation] = Canon('num', '1', Decimal(1), None, d.dialect); d.params_raw[mutation] = '1'
    elif mutation == 'pulse_dc':
        text = 'DC 0 ' + d.params_raw['value']; d.params_raw['value'] = text; d.params['value'] = Canon('src', text, None, None, d.dialect)
    elif mutation == 'expression_value': d.params['value'] = replace(d.params['value'], value=Decimal(10000))
    elif mutation == 'fold_key': d.params['mf'] = d.params.pop('MF'); d.params_raw['mf'] = d.params_raw.pop('MF')
    elif mutation == 'mult': d.mult = Decimal(1)
    elif mutation == 'delete_param': del d.params['MF']; del d.params_raw['MF']
    elif mutation == 'fold_name': d.name = identity.lower(); d.path = (d.name,)
    elif mutation == 'globals': p.circuit.globals = {'0'}
    elif mutation == 'alias': p.circuit.interface.aliases = {'GND': '0'}
    elif mutation == 'ports': p.circuit.ports = ['VIN1']; p.circuit.interface.ports = ['VIN1']
    elif mutation == 'control':
        p = replace(p, source_facts=replace(f, statements=tuple(s for s in f.statements if s.kind != 'control')))
    elif mutation == 'pin_net': d.pins[next(iter(d.pins))] = 'unconnected'
    elif mutation == 'model_value': d.model = replace(d.model, value=Decimal(1))
    elif mutation == 'dialect': d.params['value'] = replace(d.params['value'], dialect='spice')
    assert not check_prepared(p).ok
    assert f.to_json() == before


def test_stale_fingerprints_and_neutral_sentinel(frozen):
    p = prepare(source_input('AG_DEV_01'))
    assert p.bindings[0].mult_origin == 'computation_sentinel' and check_prepared(p).ok
    assert not check_prepared(replace(p, source_fingerprint='0' * 64)).ok
    assert not check_prepared(replace(p, policy=SourcePolicy('stale'))).ok
    assert not check_prepared(replace(p, expected_snapshot_sha256='0' * 64)).ok
    # Updating a producer snapshot hash cannot conceal a changed source field.
    p.circuit.devices[0].model = None
    p = replace(p, expected_snapshot_sha256=inspect_prepared(p).sha256)
    assert not check_prepared(p).ok


@pytest.mark.parametrize('cid', FULL)
def test_real_a111_canonical_type_guard(frozen, cid):
    from n2s.config import EngineConfig
    from probe.m3.designer_search import validate_direction_context
    p = prepare(source_input(cid))
    config = EngineConfig(profile='r3', writer='object', gate='cert', port_policy='interface')
    validate_direction_context(p.circuit, 'resolved_actual', config)
    # Canon metadata cannot cover a raw model/parameter string.
    p.circuit.devices[0].model = 'forged'
    with pytest.raises(ValueError, match='canonical model/parameter'):
        validate_direction_context(p.circuit, 'resolved_actual', config)


@pytest.mark.parametrize('part', ['origin', 'ledger'])
def test_provenance_and_statement_accounting(frozen, part):
    f = source_input('AG_DEV_01')
    if part == 'origin':
        d = f.devices[0]
        f = replace(f, devices=(replace(d, origin=replace(d.origin, sha256='0' * 64)),) + f.devices[1:])
    else:
        f = replace(f, statements=f.statements[1:])
    p = prepare_full(f, SourcePolicy())
    assert isinstance(p, SourceBlocked)
    assert p.code == ('SOURCE_PROVENANCE' if part == 'origin' else 'SOURCE_LEDGER')


@pytest.mark.parametrize('raw,expected', [
    ('.global VDD ; source comment\n', ('VDD',)),
    ('.global VDD $ source comment\n', ('VDD',)),
    ('.global VDD\n+ VSS\n', ('VDD', 'VSS')),
    ('.gLoBaL VDD! bus[3] bias.1 ; ignored\n+ VSS/aux $ ignored\n',
     ('VDD!', 'bus[3]', 'bias.1', 'VSS/aux')),
    ('.global VDD \\\nVSS\n', ('VDD', 'VSS')),
])
def test_global_record_comments_and_continuations(raw, expected):
    # Accepted source adapter supplies the input only; expected names are literal.
    f = adapters.adapt_spice_source(raw, source_name='global projection control')
    before = f.to_json()
    p = prepare(f)
    assert p.boundary.explicit_globals == expected
    assert p.circuit.globals == set(expected)
    assert tuple(r.name for r in p.required_names) == expected
    assert tuple(r.source_net for r in p.required_names) == expected
    assert all(r.kind == 'explicit_global' and r.origin == f.statements[0].origin for r in p.required_names)
    assert f.to_json() == before
    # The audit must also reject a restored v1-style leaked token.
    p.circuit.globals.add('source')
    assert not check_prepared(p).ok


def global_record(raw, *, dialect='spice', record_raw=None):
    origin = Origin('typed global control', hashlib.sha256(raw.encode()).hexdigest())
    return SourceFacts('spectre_fragment' if dialect == 'spectre' else 'spice_source',
                       origin, raw, (),
                       (StatementFact(0, 'global', raw if record_raw is None else record_raw, origin),),
                       InterfaceFact(None, 'not_declared', (), origin),
                       case_policy='sensitive' if dialect == 'spectre' else 'insensitive')


@pytest.mark.parametrize('raw', [
    '', ' ', '.global', '.global ; comment only', '.global $ comment only',
    '.globalish VDD', 'global VDD', '.control\n.global VDD\n.endc',
    '.global VDD\n.global VSS', '.global VDD\nR1 a b 1',
    '.global VDD\n.control\n.endc', '.global VDD\n+ .control',
    '+ .global VDD', '.global VDD \\', '.global VDD\n+ VSS \\',
    '.global VDD\n+ ; comment without continuation node',
    '.global VDD\n; separately owned comment\n+ VSS',
    '; separately owned comment\n.global VDD', '.global VDD\n\n+ VSS',
    '.global VDD\n+ VSS\n; unrelated owned comment',
    '.global VDD=x', '.global {VDD}', '.global "VDD"', '.global VDD$ambiguous',
    '.global VDD + VSS', '.global VDD (VSS)', '.global VDD\n+ .global VSS',
])
def test_malformed_global_record_blocks_without_exception(raw):
    p = prepare_full(global_record(raw), SourcePolicy())
    assert isinstance(p, SourceBlocked) and p.code == 'GLOBAL_SCHEMA', p


@pytest.mark.parametrize('raw_value', [1, None, b'.global VDD', ('.global', 'VDD')])
def test_global_record_requires_scalar_text(raw_value):
    f = global_record('.global VDD')
    f = replace(f, statements=(replace(f.statements[0], raw=raw_value),))
    p = prepare_full(f, SourcePolicy())
    assert isinstance(p, SourceBlocked) and p.code == 'GLOBAL_SCHEMA', p


def test_global_source_case_policy_and_exact_raw_tokens():
    raw = '.GLOBAL Vdd vDD 0 VGND\n'
    # Sensitive source identities retain their original spelling/order.
    p = prepare(global_record(raw, dialect='spectre'))
    assert p.boundary.explicit_globals == ('Vdd', 'vDD', '0', 'VGND')
    assert p.source_facts.raw_source == raw
    assert p.circuit.globals == {'Vdd', 'vDD', '0', 'VGND'}
    assert p.circuit.interface.aliases == {}
    # The same spellings collide in an insensitive source; never case-fold them
    # into a silently repaired declaration or two different computation nets.
    reject = prepare_full(global_record(raw), SourcePolicy())
    assert isinstance(reject, SourceBlocked) and reject.code == 'GLOBAL_SCHEMA'
    f = global_record('.global VDD\n')
    f = replace(f, statements=f.statements + (StatementFact(1, 'global', '.global vdd', f.origin),))
    reject = prepare_full(f, SourcePolicy())
    assert isinstance(reject, SourceBlocked) and reject.code == 'GLOBAL_SCHEMA'


@pytest.mark.parametrize('owned', [1, None, ('1',), (True,), (0,), (-1,), (1, 1)])
def test_global_physical_line_ownership_requires_typed_unique_indices(owned):
    f = global_record('.global VDD')
    f = replace(f, statements=(replace(f.statements[0], owned_lines=owned),))
    p = prepare_full(f, SourcePolicy())
    assert isinstance(p, SourceBlocked) and p.code == 'GLOBAL_SCHEMA', p


@pytest.mark.parametrize('raw,globals_expected', [
    ('.global VDD\nV1 VDD 0 1\n', ('VDD',)),
    ('.global Vdd\nV1 Vdd 0 1\n', ('Vdd',)),
    ('.global 0\nV1 VDD 0 1\n', ('0',)),
])
def test_global_and_terminal_exact_spelling_share_source_identity(raw, globals_expected):
    f = adapters.adapt_spice_source(raw, source_name='global terminal exact spelling')
    original = f.to_json()
    p = prepare(f)
    assert p.boundary.explicit_globals == globals_expected
    assert p.circuit.globals == set(globals_expected)
    assert set(globals_expected).issubset(p.circuit.nets())
    assert p.circuit.interface.aliases == {} and p.boundary.explicit_aliases == ()
    assert tuple(r.name for r in p.required_names) == globals_expected
    assert f.to_json() == original and f.raw_source == raw


@pytest.mark.parametrize('raw', [
    '.global VDD\nV1 vdd 0 1\n',
    '.global vdd\nV1 VDD 0 1\n',
    '.global VDD\nV1 signal vdd 1\n',
    '.global VDD\nV1 signal 0 1\nV2 vdd 0 2\n',
])
def test_insensitive_global_and_every_terminal_share_collision_inventory(raw):
    f = adapters.adapt_spice_source(raw, source_name='global terminal case collision')
    original = f.to_json()
    p = prepare_full(f, SourcePolicy())
    assert isinstance(p, SourceBlocked) and p.code == 'NET_IDENTITY_COLLISION', p
    assert p.source_facts is f and not hasattr(p, 'circuit')
    assert f.to_json() == original and f.raw_source == raw


@pytest.mark.parametrize('global_name', ['VDD', 'vdd'])
def test_sensitive_global_and_terminal_case_distinctions_are_preserved(global_name):
    f = synthetic(nets=('VDD', 'vdd', 'signal', 'body'))
    f = replace(f, statements=(StatementFact(0, 'global', '.global ' + global_name, f.origin),))
    original = f.to_json()
    p = prepare(f)
    assert p.circuit.nets() == ['VDD', 'vdd', 'signal', 'body']
    assert p.boundary.explicit_globals == (global_name,)
    assert p.circuit.globals == {global_name}
    assert p.circuit.interface.aliases == {} and p.boundary.explicit_aliases == ()
    assert f.to_json() == original
