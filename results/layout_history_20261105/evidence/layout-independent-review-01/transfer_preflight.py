from copy import deepcopy
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path

from n2s.netlist import parse_netlist
from probe.m3.designer_search import compile_intent
from r4_run_designer import build_arm

OUT = Path(__file__).resolve().parent
freeze = json.loads((OUT / 'TRANSFER_FREEZE.json').read_text())
source = Path(freeze['source_path'])
assert sha256(source.read_bytes()).hexdigest() == freeze['source_sha256']
expect = json.loads(Path(freeze['expectations_path']).read_text())
assert sha256(Path(freeze['expectations_path']).read_bytes()).hexdigest() == freeze['expectations_sha256']
c = parse_netlist(source.read_text(), name='independent_transfer', profile='r3', dialect='spice', file=str(source))
before = deepcopy(c)
ctx, cfg, intent, options = build_arm({'id': 'independent_transfer', 'circuit': c},
                                     infer_undeclared_terminal_stage=True)
compiled = compile_intent(ctx, intent)
report = getattr(ctx, '_r7_terminal_stage_report', None)
regions = expect['expected_functional_regions']
core_regions = ['driver', 'latch', 'terminal_stage']
stage_by_region = {}
for label in core_regions:
    target = {n.casefold() for n in regions[label]}
    matches = [s for s in ctx.h.stage_ids if {n.casefold() for n in ctx.h.units[s].devices} == target]
    stage_by_region[label] = matches[0] if len(matches) == 1 else None
checks = {
    'source_unchanged': c == before,
    'interface_inferred_empty': c.interface.source == 'inferred' and not c.interface.ports and not c.ports,
    'device_count': len(c.devices) == expect['expected_device_count'],
    'pin_role_count': sum(len(d.pins) for d in c.devices) == expect['expected_pin_role_count'],
    'applied': bool(report and report['applied']),
    'unique_output': bool(report and report.get('output') == expect['expected_terminal_output']),
    'exact_core_memberships': all(stage_by_region.values()),
    'cuts': set(intent.split_nets) == set(expect['expected_cut_nets']),
    'no_dropped_relations': not compiled['report']['dropped_relations'],
    'one_compiled_arrangement': compiled['report']['arrangements'] == ['intent_flat'],
}
if all(stage_by_region.values()):
    d, l, t = [stage_by_region[x] for x in core_regions]
    checks['source_region_order'] = [l, 'right_of', d] in intent.relations and [t, 'right_of', l] in intent.relations
    checks['separate_core_axes'] = all([s] in intent.axis_groups for s in (d, l, t))
if report and report.get('cuts'):
    for net, expected in expect['expected_cut_incidence'].items():
        actual = {(r['device'].casefold(), r['role']) for r in report['cuts'].get(net, [])}
        checks['incidence_' + net] = actual == {(d.casefold(), r) for d, r in expected}
payload = {'checks': checks, 'passed': all(checks.values()), 'generation_performed': False,
           'source_sha256': freeze['source_sha256'], 'stage_by_region': stage_by_region,
           'stages': {s: {'role': ctx.h.units[s].role, 'devices': list(ctx.h.units[s].devices)} for s in ctx.h.stage_ids},
           'report': report, 'intent': json.loads(intent.to_json()), 'compile_report': compiled['report'],
           'circuit': asdict(c), 'cfg': asdict(cfg), 'options': options}
(OUT / 'TRANSFER_PREFLIGHT.json').write_text(json.dumps(payload, indent=2, default=str) + '\n')
print(json.dumps({'passed': payload['passed'], 'checks': checks, 'stages': payload['stages'],
                  'report': report, 'compile_report': compiled['report']}, indent=2))
assert payload['passed'], 'Preserve this source and failed control; do not tune or render it.'
