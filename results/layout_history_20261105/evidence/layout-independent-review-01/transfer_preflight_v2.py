from copy import deepcopy
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path

from n2s.align_inputs import load_prepared
from n2s.netlist import parse_netlist
from probe.m3.designer_search import compile_intent
from r4_run_designer import build_arm

OUT = Path(__file__).resolve().parent
freeze = json.loads((OUT / 'TRANSFER_FREEZE.json').read_text())
source = Path(freeze['source_path'])
assert sha256(source.read_bytes()).hexdigest() == freeze['source_sha256']
expect = json.loads((OUT / 'transfer_expectations_v2.json').read_text())
c = parse_netlist(source.read_text(), name='independent_transfer', profile='r3', dialect='spice', file=str(source))
before = deepcopy(c)
oldctx, oldcfg, old, oldopts = build_arm({'id': 'independent_transfer', 'circuit': c})
ctx, cfg, intent, options = build_arm({'id': 'independent_transfer', 'circuit': c},
                                     infer_undeclared_terminal_stage=True)
compiled = compile_intent(ctx, intent)
report = ctx._r7_terminal_stage_report
regions = expect['expected_functional_regions']
core_regions = ['driver', 'latch', 'terminal_stage']
stage_by_region = {}
for label in core_regions:
    target = {n.casefold() for n in regions[label]}
    matches = [s for s in ctx.h.stage_ids if {n.casefold() for n in ctx.h.units[s].devices} == target]
    stage_by_region[label] = matches[0] if len(matches) == 1 else None
reference_devices = set(regions['reference'])
reference_stages = {ctx.h.stage_of[n] for n in reference_devices}
bias_relations = [r for r in old.relations if r[0] in reference_stages or r[2] in reference_stages]
cuts = set(expect['expected_cut_nets'])
checks = {
    'source_unchanged': c == before,
    'interface_inferred_empty': c.interface.source == 'inferred' and not c.interface.ports and not c.ports,
    'device_count': len(c.devices) == expect['expected_device_count'],
    'pin_role_count': sum(len(d.pins) for d in c.devices) == expect['expected_pin_role_count'],
    'applied': bool(report['applied']),
    'unique_output': report.get('output') == expect['expected_terminal_output'],
    'exact_core_memberships': all(stage_by_region.values()),
    'authorized_cut_report': set(report.get('cuts', {})) == cuts,
    'authorized_far_map': set(getattr(ctx, '_r7_split_far', {})) == cuts,
    'exact_added_cuts': set(intent.split_nets) - set(old.split_nets) == cuts,
    'preserve_baseline_splits': set(old.split_nets) <= set(intent.split_nets),
    'preserve_bias_map': getattr(ctx, '_r7_bias_split', None) == getattr(oldctx, '_r7_bias_split', None),
    'preserve_bias_relations': all(r in intent.relations for r in bias_relations),
    'no_dropped_relations': not compiled['report']['dropped_relations'],
    'nonempty_compiled_stream': bool(compiled['arrangements']),
    'first_registered_candidate': compiled['arrangements'][0].source == 'intent_stack',
}
if all(stage_by_region.values()):
    d, l, t = [stage_by_region[x] for x in core_regions]
    checks['source_region_order'] = [l, 'right_of', d] in intent.relations and [t, 'right_of', l] in intent.relations
    checks['separate_core_axes'] = all([s] in intent.axis_groups for s in (d, l, t))
    checks['far_map_complete_membership'] = all(set(v) == set(regions['terminal_stage'])
                                               for v in ctx._r7_split_far.values())
for net, expected in expect['expected_cut_incidence'].items():
    actual = {(r['device'].casefold(), r['role']) for r in report.get('cuts', {}).get(net, [])}
    checks['incidence_' + net] = actual == {(d.casefold(), r) for d, r in expected}
payload = {'checks': checks, 'passed': all(checks.values()), 'generation_performed': False,
           'source_sha256': freeze['source_sha256'], 'stage_by_region': stage_by_region,
           'report': report, 'intent': json.loads(intent.to_json()), 'compile_report': compiled['report'],
           'baseline_intent': json.loads(old.to_json()), 'baseline_bias_map': getattr(oldctx, '_r7_bias_split', None),
           'circuit': asdict(c), 'cfg': asdict(cfg), 'options': options}
(OUT / 'TRANSFER_PREFLIGHT_v2.json').write_text(json.dumps(payload, indent=2, default=str) + '\n')
print(json.dumps({'passed': payload['passed'], 'checks': checks, 'compile_report': compiled['report']}, indent=2))
assert payload['passed']

case = Path('/workspace/Netlist2Schematic/results/align_review_20261104/cases/cdb_lfa_comparator_not_clocked/source')
meta = json.loads((case / 'prepared_metadata.original.json').read_text())
meta['normalized_path'] = str(case / 'normalized.sp')
mutated = load_prepared(meta)
extra = parse_netlist('Cextra a b 1p', profile='r3').devices[0]
extra.pins = {'p': 'net13', 'n': 'net5'}
mutated.devices.append(extra)
mx, _, mi, _ = build_arm({'id': 'independent_extra_interstage_passive', 'circuit': mutated},
                          infer_undeclared_terminal_stage=True)
closure = {'mutation': 'Same independently built Cextra net13 net5 1p counterexample, rebuilt after guard02.',
           'report': mx._r7_terminal_stage_report, 'relation_devices': list(mx.h.relations),
           'intent': json.loads(mi.to_json()), 'generation_performed': False,
           'closed': not mx._r7_terminal_stage_report['applied']}
(OUT / 'EXTRA_INTERSTAGE_PASSIVE_CLOSURE.json').write_text(json.dumps(closure, indent=2, default=str) + '\n')
assert closure['closed']
print('Independent relation-device counterexample now declines:', closure['report']['decline_reason'])
