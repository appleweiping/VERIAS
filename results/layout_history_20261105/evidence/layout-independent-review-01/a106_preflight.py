from copy import deepcopy
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
from datetime import datetime, timezone

from n2s.netlist import parse_top
from probe.m3.designer_search import compile_intent
from r4_run_designer import build_arm

OUT = Path(__file__).resolve().parent
freeze = json.loads((OUT / 'A106_DUAL_FREEZE.json').read_text())
source = Path(freeze['source_path'])
assert sha256(source.read_bytes()).hexdigest() == freeze['source_sha256']
expect = json.loads(Path(freeze['expectations_path']).read_text())
frozen = Path('/workspace/n2s-cloud/continuation/layout-executor-A106-preflight-02')
receipt = json.loads((frozen / 'PREFLIGHT.json').read_text())
captured = OUT / 'a106_actual_source_capture'
captured.mkdir(exist_ok=False)
for path in ['A106_ONLY.diff', 'PREFLIGHT.json']:
    (captured / path).write_bytes((frozen / path).read_bytes())
for rel, digest in receipt['source_sha256'].items():
    src = Path('/workspace/Netlist2Schematic') / rel
    actual = src.read_bytes()
    assert sha256(actual).hexdigest() == digest
    dst = captured / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(actual)
(captured / 'CAPTURE.json').write_text(json.dumps({'captured_at_utc': datetime.now(timezone.utc).isoformat(),
  'source_sha256': receipt['source_sha256'], 'raw_diff_sha256': sha256((captured / 'A106_ONLY.diff').read_bytes()).hexdigest(),
  'provenance': 'Actual independent copies read directly from current frozen source and original executor diff/receipt before control rendering.'}, indent=2)+'\n')
c = parse_top(source.read_text(), name=expect['top'], top=expect['top'], profile='r3', dialect='spice')
before = deepcopy(c)
oldctx, oldcfg, old, oldopts = build_arm({'id':'independent_dual','circuit':c})
ctx, cfg, intent, opts = build_arm({'id':'independent_dual','circuit':c}, single_ended_gain_stage=True)
r = ctx._r7_gain_stage_report
comp = compile_intent(ctx,intent)
driver = ctx.h.stage_of[expect['driver_region'][0]]
output = ctx.h.stage_of[expect['output_region'][0]]
checks = {
  'source_and_interface_unchanged': c == before,
  'declared_ordered_boundary': c.interface.source == 'declared' and [p.name for p in c.interface.ports] == expect['source_interface']['ports_in_order'],
  'device_count': len(c.devices)==expect['device_count'],
  'ordered_role_count': sum(len(d.pins) for d in c.devices)==expect['ordered_role_count'],
  'applied': bool(r['applied']),
  'dual_gain_load_reference': (r.get('gain'),r.get('load'),r.get('reference'))==(expect['gain_device'],expect['bias_load'],expect['diode_reference']),
  'driver_node': r.get('driver_node')==expect['driver_output'],
  'exact_driver_membership': set(ctx.h.units[driver].devices)==set(expect['driver_region']),
  'exact_output_membership': set(ctx.h.units[output].devices)==set(expect['output_region']),
  'exact_single_capacitor': [x['device'] for x in r.get('compensation',{}).get('devices',[])]==['C409'] and r['compensation']['intermediate'] is None,
  'capacitor_remains_relation': 'C409' in ctx.h.relations and 'C409' not in ctx.h.stage_of,
  'no_new_named_wire_cuts': intent.split_nets==old.split_nets and not intent.split_nets,
  'same_roles_and_boundary_hints': intent.port_roles==old.port_roles and intent.port_sides==old.port_sides,
  'only_source_supported_relation': intent.relations==old.relations+[[output,'right_of',driver]],
  'side_stage': (output,driver) in ctx._r7_side_stages,
  'no_dropped_relations': comp['report']['dropped_relations']==[],
  'nonempty_compiled_stream': bool(comp['arrangements'])
}
payload={'passed':all(checks.values()),'checks':checks,'report':r,'intent':json.loads(intent.to_json()),
  'baseline_intent':json.loads(old.to_json()),'compile_report':comp['report'],
  'source_sha256':freeze['source_sha256'],'implementation_sha256':receipt['source_sha256'],
  'generation_performed':False,'circuit':asdict(c)}
(OUT/'A106_DUAL_PREFLIGHT.json').write_text(json.dumps(payload,indent=2,default=str)+'\n')
print(json.dumps({k:v for k,v in payload.items() if k not in ['circuit','intent','baseline_intent']},indent=2))
assert payload['passed'], 'Preserve the frozen source and failed control; no tuning retry.'
