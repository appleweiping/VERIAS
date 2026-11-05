from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from n2s.netlist import parse_top
from r4_run_designer import build_arm
from probe.m3.designer_search import compile_intent

out=Path(__file__).resolve().parent
freeze=json.loads((out/'A106_DUAL_FREEZE.json').read_text())
source=Path(freeze['source_path'])
expect=json.loads(Path(freeze['expectations_path']).read_text())
assert sha256(source.read_bytes()).hexdigest()==freeze['source_sha256']
c=parse_top(source.read_text(),name=expect['top'],top=expect['top'],profile='r3',dialect='spice')
before=deepcopy(c)
oldctx,_,old,_=build_arm({'id':'independent_dual','circuit':c})
ctx,_,it,_=build_arm({'id':'independent_dual','circuit':c},single_ended_gain_stage=True)
r=ctx._r7_gain_stage_report
driver=ctx.h.stage_of['M401'];output=ctx.h.stage_of['M407']
comp=compile_intent(ctx,it)
checks={
 'source_and_interface_unchanged':c==before,
 'declared_ordered_boundary':c.interface.source=='declared' and [p.name for p in c.interface.ports]==expect['source_interface']['ports_in_order'],
 'device_count':len(c.devices)==9,'ordered_role_count':sum(len(d.pins) for d in c.devices)==34,
 'applied':bool(r['applied']),
 'distinct_existing_output_stage':output!=driver,
 'exact_driver_membership':set(ctx.h.units[driver].devices)==set(expect['driver_region']),
 'exact_output_membership':set(ctx.h.units[output].devices)==set(expect['output_region']),
 'requested_gain_load_reference':(r.get('gain'),r.get('load'),r.get('reference'))==('M407','M408','M406'),
 'single_C_relation':ctx.h.relations==('C409',),
 'side_stage':(output,driver) in getattr(ctx,'_r7_side_stages',[]),
 'no_new_named_wire_cuts':it.split_nets==old.split_nets==[],
 'default_intent_preserved_on_decline':it.to_json()==old.to_json(),
 'no_dropped_relations':not comp['report']['dropped_relations']
}
payload={'passed':all(checks.values()),'checks':checks,'report':r,
 'stages':{s:{'role':ctx.h.units[s].role,'devices':list(ctx.h.units[s].devices)} for s in ctx.h.stage_ids},
 'compile_report':comp['report'],'source_sha256':freeze['source_sha256'],
 'no_generation_performed':True,'no_source_expectation_or_oracle_change':True,
 'harness_correction':'Initial script accessed absent side-stage attribute after a correctly declined inference; this defensive report writer preserves the original frozen oracle and records its actual unmet checks.'}
(out/'A106_DUAL_PREFLIGHT.json').write_text(json.dumps(payload,indent=2)+'\n')
print(json.dumps(payload,indent=2))
