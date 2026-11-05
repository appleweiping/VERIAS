"""Read-only artifact consistency checks, never a bridge correctness test."""
from pathlib import Path
from decimal import Decimal
import hashlib
import json

ROOT = Path(__file__).resolve().parent

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def validate():
    counts = [0, 0, 0, 0]
    full_cases = limited_cases = 0
    frozen = json.loads((Path('/workspace/n2s-cloud/continuation/source-oracle-A113-01') / 'EXPECTED_FREEZE.json').read_text())
    model_count = parameter_count = expression_count = src_count = 0
    for path in sorted(ROOT.glob('*.bridge.expected.json')):
        record = json.loads(path.read_text())
        golden_path = Path(record['golden_path'])
        assert digest(golden_path) == record['golden_sha256'] == frozen['golden'][record['case_id']]['sha256']
        assert json.loads(golden_path.read_text()) == record['original_oracle_evidence']
        if 'circuit' not in record:
            limited_cases += 1
            components = record['expected_prepare_limited']['components']
            assert record['expected_prepare_full']['reason'] == 'LIMITED_SOURCE_NOT_FULL'
            assert not record['expected_prepare_limited']['has_circuit']
            counts[2] += len(components)
            counts[3] += sum(len(c['terminals']) for c in components)
            continue
        full_cases += 1
        c = record['circuit']
        assert c['ports'] == c['interface_ports'] == c['globals'] == []
        assert c['interface_aliases'] == {} and c['ledger'] is None
        assert record['root_boundary']['state'] == 'not_declared'
        devices = c['devices']
        counts[0] += len(devices)
        names = [d['name'] for d in devices]
        assert len(set(names)) == len(names)
        source = record['original_oracle_evidence']
        original_devices = source.get('devices', source.get('components'))
        for d, original in zip(devices, original_devices):
            assert d['path'] == [d['name']]
            terms = d['pins_ordered']
            assert [{k: t[k] for k in ('order', 'net')} for t in terms] == [{k: t[k] for k in ('order', 'net')} for t in original['terminals']]
            assert [t['source_role'] for t in terms] == [t['role'] for t in original['terminals']]
            counts[1] += len(terms)
            assert [p[0] for p in d['params_raw_ordered']] == [p[0] for p in d['params_ordered']]
            if d['model'] is not None:
                model_count += 1
                assert d['model']['kind'] == 'id' and d['model']['value_decimal'] is None
                assert d['model']['text'] == d['model_presence']['raw']
            for (key, raw), (same_key, cv) in zip(d['params_raw_ordered'], d['params_ordered']):
                parameter_count += 1
                assert key == same_key and cv['text'] == raw and cv['dialect'] == c['dialect']
                assert cv['scope'] is None and cv['runtime_class'] == 'n2s.semantics.Canon'
                if cv['kind'] == 'num':
                    assert cv['value_decimal'] is not None and Decimal(cv['value_decimal']).is_finite()
                if cv['kind'] == 'expr':
                    expression_count += 1
                    assert cv['value_decimal'] is None
                if cv['kind'] == 'src':
                    src_count += 1
                    if raw.upper().startswith(('PULSE', 'SIN', 'PWL', 'AC')):
                        assert cv['value_decimal'] is None
            if d['mult_provenance']['kind'] == 'computation_sentinel':
                assert d['mult_decimal'] == '1'
                assert any(s['field'] == 'mult' and s['never_emit_as_source'] for s in d['computation_sentinels'])
        literal_zero = any(t['net'] == '0' for d in devices for t in d['pins_ordered'])
        assert c['interface_ground'] == ('0' if literal_zero else None)
        assert record['ground_marker_policy']['provenance_tag_required']
    assert counts == [78, 252, 22, 60] and (full_cases, limited_cases) == (6, 2)
    controls = json.loads((ROOT / 'SYNTHETIC_CONTROLS.json').read_text())
    groups = [controls[k] for k in ('positive_controls', 'negative_input_controls', 'negative_computation_controls')]
    assert list(map(len, groups)) == [15, 12, 25]
    ids = [c['id'] for group in groups for c in group]
    assert len(ids) == len(set(ids)) == 52
    assert sum(c['id'] == 'neutral_mult_allowed' for c in groups[2]) == 1
    bindings = json.loads((ROOT / 'INPUT_HASHES.json').read_text())
    for section in bindings.values():
        for path, sha in section.items():
            assert digest(path) == sha, path
    receipt = ROOT / 'FREEZE.json'
    if receipt.exists():
        data = json.loads(receipt.read_text())
        for name, metadata in data['artifacts'].items():
            assert digest(ROOT / name) == metadata['sha256'], name
            assert (ROOT / name).stat().st_size == metadata['bytes'], name
    return {'status': 'pass', 'full_cases': full_cases, 'full_devices': counts[0], 'full_roles': counts[1],
        'limited_cases': limited_cases, 'limited_components': counts[2], 'limited_roles': counts[3],
        'supplied_models': model_count, 'supplied_parameters': parameter_count,
        'unevaluated_expressions': expression_count, 'source_specs': src_count,
        'positive_groups': 15, 'invalid_input_controls': 12,
        'negative_computation_mutations': 24, 'positive_sentinel_controls': 1,
        'total_top_level_controls': 52, 'bridge_runs': 0, 'production_imports': []}

if __name__ == '__main__':
    print(json.dumps(validate(), indent=2))
