"""Pure exact-target regression controls; no generator or native imports."""
import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
module = ast.parse((ROOT / 'native_matrix_once.py').read_text())
node = next(n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == 'intended_axis_detected')
namespace = {}
exec(compile(ast.Module(body=[node], type_ignores=[]), str(ROOT / 'native_matrix_once.py'), 'exec'), namespace)
check = namespace['intended_axis_detected']
base = {'native': {'status': 'passed'}, 'ports': {'status': 'passed'},
        'pin_fidelity': {'status': 'passed', 'pins_status': 'passed', 'attributes_status': 'passed', 'issues': []},
        'structure': {'status': 'passed'}, 'name_bound': {'status': 'passed'}, 'native_artifact': {'status': 'passed'}}
records = []
def expect(label, name, result, observed, config, expected):
    actual = check(name, result, observed, config)
    records.append({'label': label, 'expected': expected, 'actual': actual})
    assert actual is expected, (label, actual, expected)

for config in ({'reference': 'm4', 'outputs': ['m5', 'm6']}, {'reference': 'M406', 'outputs': ['M403', 'M408']}):
    literals = (
        ('gate_disconnect', 'pins_status', 'OrderedPinMismatch', config['outputs'][0], 'pins.g'),
        ('bulk_disconnect', 'pins_status', 'OrderedPinMismatch', config['reference'], 'pins.b'),
        ('changed_model', 'attributes_status', 'AttributeMismatch', config['reference'], 'model'),
        ('changed_width', 'attributes_status', 'AttributeMismatch', config['reference'], 'params.w'),
    )
    for category, subaxis, code, target, field in literals:
        prefix = target + '/' + category
        expect(prefix + '/positive_no_failure', category, base, {'status': 'passed'}, config, False)
        good = deepcopy(base)
        good['pin_fidelity'].update(status='failed', **{subaxis: 'failed'}, issues=[{'code': code, 'ref': target, 'field': field}])
        expect(prefix + '/target_mismatch', category, good, {'status': 'passed'}, config, True)
        for key, wrong in [('code', 'UnrelatedIssue'), ('ref', 'unrelated_device'), ('field', 'unrelated.field')]:
            trial = deepcopy(good); trial['pin_fidelity']['issues'][0][key] = wrong
            expect(prefix + '/wrong_' + key, category, trial, {'status': 'failed'}, config, False)
        trial = deepcopy(good); trial['pin_fidelity']['status'] = 'passed'
        expect(prefix + '/aggregate_inconsistent', category, trial, {'status': 'failed'}, config, False)
        trial = deepcopy(good); trial['pin_fidelity'][subaxis] = 'passed'
        expect(prefix + '/subaxis_passed', category, trial, {'status': 'failed'}, config, False)
        trial = deepcopy(good); trial['pin_fidelity']['issues'] = []
        expect(prefix + '/no_concrete_issue', category, trial, {'status': 'failed'}, config, False)
        trial = deepcopy(good); trial['pin_fidelity']['issues'][0]['ref'] = target.swapcase()
        expect(prefix + '/spice_case_policy', category, trial, {'status': 'passed'}, config, True)
        for status in ('failed', 'unavailable', 'not_run'):
            trial = deepcopy(good); trial['native']['status'] = status
            expect(prefix + '/native_' + status, category, trial, {'status': 'failed'}, config, False)
        for axis in ('native_artifact', 'structure', 'name_bound', 'pin_fidelity', 'ports'):
            trial = deepcopy(base); trial[axis]['status'] = 'failed'
            expect(prefix + '/unrelated_' + axis, category, trial, {'status': 'failed'}, config, False)
    trial = deepcopy(base); trial['ports']['status'] = 'failed'
    expect('formal/target', 'missing_formal', trial, {'status': 'passed'}, config, True)
    expect('formal/no_failure', 'missing_formal', base, {'status': 'failed'}, config, False)
    trial['native']['status'] = 'failed'
    expect('formal/native_failed', 'missing_formal', trial, {'status': 'passed'}, config, False)
    expect('reflection/layout_failure', 'whole_scene_reflection', base, {'status': 'failed'}, config, True)
    expect('reflection/no_failure', 'whole_scene_reflection', base, {'status': 'passed'}, config, False)
    expect('reflection/native_failed', 'whole_scene_reflection', trial, {'status': 'failed'}, config, False)
    expect('unknown', 'unknown_category', base, {'status': 'failed'}, config, False)

out = Path(__file__).with_name('AXIS_CONTROLS.json')
out.write_text(json.dumps({'module_sha256': hashlib.sha256((ROOT / 'native_matrix_once.py').read_bytes()).hexdigest(),
                           'passed': len(records), 'failed': 0, 'production_imports': 0,
                           'native': 0, 'generation': 0, 'checks': records}, indent=2) + '\n')
print(f'{len(records)} pure target-axis controls passed')
