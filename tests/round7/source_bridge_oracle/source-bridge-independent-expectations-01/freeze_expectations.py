"""One-time reviewer derivation. Standard library only; never imports production.

Frozen JSON, not this script, is the future comparison oracle. No source parsing,
writer, canonicalizer, future bridge, or production snapshot routine is called.
"""
from pathlib import Path
from decimal import Decimal
import hashlib
import json
import re

HERE = Path(__file__).resolve().parent
REPO = Path('/workspace/Netlist2Schematic')
GOLD = Path('/workspace/n2s-cloud/continuation/source-oracle-A113-01')
FREEZE = json.loads((GOLD / 'EXPECTED_FREEZE.json').read_text())

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def write(name, value):
    (HERE / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')

def decimal_text(value):
    text = format(value, 'f')
    return text.rstrip('0').rstrip('.') if '.' in text else text

# These are the only scaled bare-value literals in the six source goldens.
# Their values were specified directly; no production scale classifier is used.
SCALED_LITERALS = {'4.7k': '4700', '10k': '10000', '4.2k': '4200'}

def literal_value(raw):
    if raw in SCALED_LITERALS:
        return SCALED_LITERALS[raw]
    if re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?', raw):
        return decimal_text(Decimal(raw))
    return None

def canon(kind, raw, dialect, value=None):
    return {'runtime_class': 'n2s.semantics.Canon', 'kind': kind, 'text': raw,
            'value_decimal': value, 'scope': None, 'dialect': dialect}

def parameter_canon(kind, raw, dialect):
    value = literal_value(raw)
    if kind in ('vsrc', 'isrc'):
        return canon('src', raw, dialect, value)
    if value is not None:
        return canon('num', raw, dialect, value)
    # All nonnumeric parameter values in these six goldens are expressions.
    assert raw.startswith(("'", '{')), raw
    return canon('expr', raw, dialect)

ROLE_MAPS = {
    ('D', 'G', 'S', 'B'): ('d', 'g', 's', 'b'),
    ('C', 'B', 'E', 'S'): ('c', 'b', 'e', 's'),
    ('C', 'B', 'E'): ('c', 'b', 'e'),
    ('A', 'B'): ('p', 'n'),
    ('+', '-'): ('p', 'n'),
    ('c0', 'c1'): ('p', 'n'),
}
KIND_NAMES = {'capacitor': 'cap', 'voltage': 'vsrc'}
FAMILY = {'npn': 'Q', 'pnp': 'Q', 'nmos': 'M', 'pmos': 'M',
          'res': 'R', 'cap': 'C', 'vsrc': 'V', 'isrc': 'I'}
inputs = {}
results = []
full_devices = full_roles = limited_components = limited_roles = 0
for case_id, rec in FREEZE['golden'].items():
    gp = Path(rec['path'])
    assert sha(gp) == rec['sha256'], case_id
    for key in ('raw_source', 'producer_fixture'):
        assert sha(rec[key]['path']) == rec[key]['sha256'], (case_id, key)
    inputs[str(gp)] = sha(gp)
    inputs[rec['producer_fixture']['path']] = rec['producer_fixture']['sha256']
    source = json.loads(gp.read_text())
    assert source['source_sha256'] == rec['raw_source']['sha256']
    common = {'case_id': case_id, 'golden_path': str(gp), 'golden_sha256': rec['sha256'],
              'original_source_sha256': source['source_sha256'],
              'sourcefacts_raw_source_sha256': rec['producer_fixture']['sha256'],
              'root_boundary': {'state': 'not_declared', 'name': None, 'formals': [],
                                'scope': None},
              'explicit_aliases': [], 'explicit_globals': [],
              'original_oracle_evidence': source}
    assert source['root_interface'] == 'not_declared'
    if case_id.startswith('CI2N'):
        comps = source['components']
        roles = sum(len(c['terminals']) for c in comps)
        common.update({'expected_prepare_full': {'status': 'blocked', 'reason': 'LIMITED_SOURCE_NOT_FULL'},
                       'expected_prepare_limited': {'status': 'prepared_limited',
                           'runtime_source_type': 'n2s.source_contract.LimitedSourceFacts',
                           'has_circuit': False, 'has_spice_method': False,
                           'full_export_capability': False,
                           'components': comps},
                       'component_count': len(comps), 'role_count': roles})
        limited_components += len(comps)
        limited_roles += roles
    else:
        mick = case_id.startswith('MICK')
        dialect = 'ltspice' if mick else 'spectre' if case_id.startswith('AG') else 'spice'
        case_policy = 'sensitive' if dialect == 'spectre' else 'insensitive'
        devices = []
        for original in source.get('devices', source.get('components', [])):
            if mick:
                attrs = {a['name']: a['value'] for a in original['source_attributes']}
                name = original['instance']
                kind = {'voltage': 'vsrc', 'npn': 'npn', 'res': 'res'}[original['source_symbol']]
                raw_model = attrs.get('Value') if kind == 'npn' else None
                model_state = 'supplied' if raw_model is not None else 'unspecified'
                source_invocation = original['stock_symbol_attributes']['Prefix']
                params = [] if kind == 'npn' or 'Value' not in attrs else [{'name': 'value', 'raw': attrs['Value']}]
                model_definition = {'state': 'unresolved' if kind == 'npn' else 'not_applicable', 'raw': raw_model}
            else:
                name = original['identity']
                kind = KIND_NAMES.get(original['kind'], original['kind'])
                raw_model = original['model']['raw']
                model_state = original['model']['state']
                source_invocation = 'spectre_instance' if dialect == 'spectre' else original['invocation']
                params = original['parameters']
                model_definition = original['model_definition']
            transport = 'X' if source_invocation == 'X' else FAMILY[kind]
            terms = original['terminals']
            mapped = ROLE_MAPS[tuple(t['role'] for t in terms)]
            supplied_m = [p for p in params if (p['name'] if case_policy == 'sensitive' else p['name'].casefold()) == 'm']
            assert len(supplied_m) <= 1
            mult = literal_value(supplied_m[0]['raw']) if supplied_m else '1'
            assert mult is not None
            sentinels = [] if supplied_m else [{'field': 'mult', 'value_decimal': '1',
                'source_state': 'unspecified', 'source_parameter': 'm',
                'reason': 'existing Device requires a neutral computation count', 'never_emit_as_source': True}]
            if raw_model is None:
                sentinels.append({'field': 'model', 'value': None, 'source_state': model_state,
                                  'reason': 'source supplies no model token', 'never_emit_as_source': True})
            devices.append({'name': name, 'path': [name], 'kind': kind, 'dialect': dialect,
                'source_scope': None, 'source_invocation': source_invocation,
                'transport_letter': transport, 'spiceprefix': transport,
                'pins_ordered': [{'order': t['order'], 'source_role': t['role'],
                                  'role': role, 'net': t['net']} for t, role in zip(terms, mapped)],
                'model': None if raw_model is None else canon('id', raw_model, dialect),
                'model_presence': {'state': model_state, 'raw': raw_model},
                'model_definition': model_definition,
                'params_raw_ordered': [[p['name'], p['raw']] for p in params],
                'params_ordered': [[p['name'], parameter_canon(kind, p['raw'], dialect)] for p in params],
                'mult_decimal': mult,
                'mult_provenance': {'kind': 'explicit_literal_m' if supplied_m else 'computation_sentinel',
                                    'source_key': supplied_m[0]['name'] if supplied_m else None,
                                    'source_raw': supplied_m[0]['raw'] if supplied_m else None,
                                    'does_not_multiply_MF_MULT_NF': True},
                'computation_sentinels': sentinels})
        role_count = sum(len(d['pins_ordered']) for d in devices)
        all_nets = list(dict.fromkeys(t['net'] for d in devices for t in d['pins_ordered']))
        required_names = []
        if mick:
            manifest = json.loads(Path(rec['producer_fixture']['path']).read_text())
            expected_contacts = {(c['instance'], t['order']): t['net'] for c in source['components'] for t in c['terminals']}
            for net in manifest['nets']:
                assert all(expected_contacts[(c['instance'], c['order'])] == net['name'] for c in net['terminals'])
                for label in net['source_labels']:
                    required_names.append({'scope': None, 'name': label, 'kind': 'author_electrical_label',
                        'source_net': net['name'], 'electrical_required': True,
                        'origin': {'sha256': rec['producer_fixture']['sha256'], 'field': 'nets.source_labels'}})
        hints = source.get('dataset_port_hint', {}).get('ports', [])
        common.update({'expected_prepare_full': {'status': 'prepared', 'structural_only': True},
            'expected_prepare_limited': {'status': 'reject_full_type'},
            'runtime_source_type': 'n2s.source_contract.SourceFacts',
            'case_policy': case_policy, 'device_count': len(devices), 'role_count': role_count,
            'circuit': {'runtime_class': 'n2s.netlist.Circuit', 'dialect': dialect,
                'ports': [], 'interface_ports': [], 'globals': [], 'interface_aliases': {},
                'interface_ground': '0' if '0' in all_nets else None,
                'interface_ground_empty_equivalent_allowed': '0' not in all_nets,
                'subckts': {}, 'hierarchy': {}, 'ledger': None,
                'meta_value_types': 'canon', 'devices': devices},
            'required_electrical_names': required_names,
            'dataset_hints_not_formals': hints,
            'internal_names_preserved_without_forced_anchor': [n for n in all_nets if n not in {r['source_net'] for r in required_names}],
            'ground_marker_policy': {'computation_only': True, 'provenance_tag_required': True,
                'must_not_create_source_alias_global_port_or_net': True},
            'source_ledger_reference': {'golden_sha256': rec['sha256'],
                'golden_fields': ['source_text', 'components'] if mick else ['statements', 'physical_lines', 'directives', 'dependencies'],
                'producer_raw_sha256': rec['producer_fixture']['sha256'],
                'retain_exact_raw_source_and_statement_ownership': True},
            'support': {'structural_model_definition_absence_blocks': False,
                'output_glyph': 'not_checked', 'native': 'not_run', 'presentation': 'not_checked',
                'numerics': 'not_validated'}})
        full_devices += len(devices)
        full_roles += role_count
    write(case_id + '.bridge.expected.json', common)
    results.append({'case_id': case_id, 'file': case_id + '.bridge.expected.json',
                    'devices_or_components': common.get('device_count', common.get('component_count')),
                    'roles': common['role_count']})
assert (full_devices, full_roles, limited_components, limited_roles) == (78, 252, 22, 60)
write('COUNTS.json', {'full': {'cases': 6, 'devices': full_devices, 'roles': full_roles},
                      'limited': {'cases': 2, 'components': limited_components, 'roles': limited_roles},
                      'cases': results})
write('INPUT_HASHES.json', {'goldens_and_producer_inputs': inputs,
    'design_and_source_read_receipts': {str(p): sha(p) for p in [
        GOLD / 'EXPECTED_FREEZE.json', GOLD / 'SCHEMAS.json',
        Path('/workspace/n2s-cloud/continuation/source-bridge-A115-prep-01/BRIDGE_PREPARATION.md'),
        Path('/workspace/n2s-cloud/continuation/source-bridge-A115-fixture-inventory-01/INVENTORY.json'),
        REPO / 'AGENTS.md', REPO / 'refine-logs/continuation-20261104/SUPPORTED_V1_INTEGRATION_DESIGN.md',
        REPO / 'src/n2s/source_contract.py', REPO / 'src/n2s/source_adapters.py',
        REPO / 'src/n2s/netlist.py', REPO / 'src/n2s/semantics.py', REPO / 'src/n2s/spice/numbers.py']}})
print(json.dumps({'full_devices': full_devices, 'full_roles': full_roles,
                  'limited_components': limited_components, 'limited_roles': limited_roles,
                  'production_imports': [], 'bridge_runs': 0}))
