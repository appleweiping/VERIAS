from copy import deepcopy
from dataclasses import asdict
from hashlib import sha256
from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess

from n2s.align_inputs import load_prepared
from n2s.netlist import parse_top
from n2s.intent import axis_halves
from probe.m3.designer_search import compile_intent,vertical_stage_relations,_conv_wanted
from probe.m3.place import block_leaf_specs
from r4_run_designer import build_arm

OUT=Path(__file__).resolve().parent
REPO=Path('/workspace/Netlist2Schematic')
freeze=json.loads((OUT/'A106_DUAL_FREEZE.json').read_text())
source=Path(freeze['source_path']);expect=json.loads(Path(freeze['expectations_path']).read_text())
assert sha256(source.read_bytes()).hexdigest()==freeze['source_sha256']
frozen=Path('/workspace/n2s-cloud/continuation/layout-executor-A108-preflight-01')
receipt=json.loads((frozen/'PREFLIGHT.json').read_text())
capture=OUT/'a108_actual_source_capture';capture.mkdir(exist_ok=False)
for name in ['PREFLIGHT.json','A108_ONLY.diff','SCAN.json']:
 (capture/name).write_bytes((frozen/name).read_bytes())
hashes=dict(receipt['source_sha256'])
hashes['src/n2s/realize.py']=receipt['frozen_A107_realize_sha256']
hashes['probe/m3/_vendor/common_I6r.py']=receipt['unchanged_vendor_sha256']
for f,wanted in hashes.items():
 data=(REPO/f).read_bytes();assert sha256(data).hexdigest()==wanted
 p=capture/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
(capture/'CAPTURE.json').write_text(json.dumps({'captured_at_utc':datetime.now(timezone.utc).isoformat(),
 'source_sha256':hashes,'original_exposed_source_sha256':freeze['source_sha256'],
 'provenance':'Independent actual raw diff/source/receipt copies before this first control generation.'},indent=2)+'\n')

c=parse_top(source.read_text(),name=expect['top'],top=expect['top'],profile='r3',dialect='spice');before=deepcopy(c)
oldctx,oldcfg,old,oldopts=build_arm({'id':'exposed_dual','circuit':c},single_ended_gain_stage=True)
ctx,cfg,it,opts=build_arm({'id':'exposed_dual','circuit':c},single_ended_gain_stage=True,preserve_complete_gain_stage=True)
r=ctx._r7_gain_stage_report;keep=ctx._r7_complete_gain_stage_report;comp=compile_intent(ctx,it)
d=ctx.h.stage_of['M401'];o=ctx.h.stage_of['M407']
members=[n for s in ctx.h.stage_ids for n in ctx.h.units[s].devices]+list(ctx.h.relations)
checks={
 'source_unchanged':c==before,'source_hash_unchanged':sha256(source.read_bytes()).hexdigest()==freeze['source_sha256'],
 'declared_ordered_six_ports':[p.name for p in c.interface.ports]==expect['source_interface']['ports_in_order'] and c.interface.source=='declared',
 'device_count':len(c.devices)==9,'ordered_roles':sum(len(q.pins) for q in c.devices)==34,
 'raw_complete_proof_and_final_gain_applied':bool(keep['applied'] and r['applied']),
 'exact_raw_keep_core':keep['keep_core']==['M407','M408'],
 'raw_final_output_membership':set(keep['raw_output_members'])==set(ctx.h.units[o].devices)==set(expect['output_region']),
 'driver_five':set(ctx.h.units[d].devices)==set(expect['driver_region']),
 'bias_one':set(ctx.h.units[ctx.h.stage_of['M406']].devices)=={'M406'},
 'all_members_once':len(members)==len(set(members))==9 and set(members)=={q.name for q in c.devices},
 'single_C_parent_relation':ctx.h.relations==('C409',),
 'exact_gain_load_reference':(r['gain'],r['load'],r['reference'])==('M407','M408','M406'),
 'direct_single_C_source_endpoints':r['compensation']['intermediate'] is None and r['compensation']['devices'][0]['pins']=={'p':'n412','n':'vout'},
 'source_supported_side_relation':[o,'right_of',d] in it.relations and (o,d) in ctx._r7_side_stages,
 'no_new_named_wire_cuts':it.split_nets==old.split_nets==[],
 'no_dropped_relations':not comp['report']['dropped_relations'],
 'first_compiled_intent_available':bool(comp['arrangements']),
 'all_z_stage_references_current':all(s in ctx.h.units for part in ctx.z.ZS.partition for s in part),
 'hierarchy_dependent_cache_unpopulated':ctx.cache.ctx is ctx and ctx.cache.store=={} and ctx.cache.n_solves==0,
 'prior_A106_decline_retained':not oldctx._r7_gain_stage_report['applied'] and oldctx.h.stage_of['M407']==oldctx.h.stage_of['M401']
}

# Compare actual RC context, compiler and pure candidate leaf specifications.
case=REPO/'results/align_review_20261104/cases/cdb_tb_single_ended_ota_testbench_2s_ota/source'
meta=json.loads((case/'prepared_metadata.original.json').read_text());meta['normalized_path']=str(case/'normalized.sp')
rc=load_prepared(meta);rcbefore=deepcopy(rc)
rccontexts=[]
for enabled in [False,True]:
 x,y,z,w=build_arm({'id':'real_RC_unchanged','circuit':rc},single_ended_gain_stage=True,preserve_complete_gain_stage=enabled)
 co=compile_intent(x,z)
 if y.branch_cols:x._r7_vrel=vertical_stage_relations(x,z)
 if y.keep_halves:x._r7_halves=axis_halves(z,x.c)
 specs=[block_leaf_specs(x,a,co['pairs'],0,y,free=co['labels'],conv=_conv_wanted(y,x,co)) for a in co['arrangements']]
 rccontexts.append((x.h,x.z,y,z.to_json(),w,co,specs))
checks['real_RC_full_context_compiler_and_actual_leaf_specs_unchanged']=rccontexts[0]==rccontexts[1] and rc==rcbefore

test=subprocess.run(['python','-m','pytest','-q','tests/round7/test_complete_gain_stage.py'],cwd=REPO,capture_output=True,text=True)
(capture/'focused.log').write_text(test.stdout+test.stderr)
checks['independent_focused_tests_pass']=test.returncode==0
payload={'passed':all(checks.values()),'checks':checks,'source_sha256':freeze['source_sha256'],
 'code_sha256':hashes,'exposure_status':'development follow-up on already exposed source, not independent heldout generality',
 'source_expectations_unchanged':True,'original_A106_failure_preserved':True,'generation_performed':False,
 'complete_stage_report':keep,'gain_report':r,'compile_report':comp['report'],'intent':json.loads(it.to_json()),
 'focused_command':'python -m pytest -q tests/round7/test_complete_gain_stage.py','focused_output':test.stdout+test.stderr}
(OUT/'A108_PREFLIGHT.json').write_text(json.dumps(payload,indent=2,default=str)+'\n')
print(json.dumps({k:v for k,v in payload.items() if k not in ['complete_stage_report','gain_report','intent','code_sha256']},indent=2))
assert payload['passed'],'No rendering if source proof or frozen controls fail.'
