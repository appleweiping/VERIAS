from pathlib import Path
from copy import deepcopy
from dataclasses import asdict
import json,hashlib,difflib
from n2s.align_inputs import load_prepared
from n2s.netlist import parse_top
from probe.m3.designer_search import compile_intent
from r4_run_designer import build_arm
ROOT=Path('/workspace/Netlist2Schematic');OUT=Path(__file__).parent;BEFORE=Path('/workspace/n2s-cloud/continuation/layout-executor-A108-source-01/before')
files=['src/n2s/intent.py','probe/m3/context.py','probe/m3/hierarchy.py','scripts/r4_run_designer.py','scripts/run_align_review.py','tests/round7/test_complete_gain_stage.py','tests/round7/fixtures/a108_exposed_dual.cir']
result={'routing_performed':False,'tests':{'final_focused':'102 passed in14.57s','initial_new_suite':'17passed5failed: test requested nonexistent compile result key specs; replaced with stronger full actual compile-result equality; no production change'},'diff_check':'passed','source_sha256':{},'default_controls':{},'prior_A106_real_result_upgraded':False}
patch=''
for f in files:
 p=OUT/'frozen_source'/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/f).read_bytes());result['source_sha256'][f]=hashlib.sha256(p.read_bytes()).hexdigest()
 patch+=''.join(difflib.unified_diff((BEFORE/f).read_text().splitlines(True)if(BEFORE/f).exists()else[],(ROOT/f).read_text().splitlines(True),fromfile='before/'+f,tofile='after/'+f))
(OUT/'A108_ONLY.diff').write_text(patch)
result['unchanged_vendor_sha256']=hashlib.sha256((ROOT/'probe/m3/_vendor/common_I6r.py').read_bytes()).hexdigest()
result['frozen_A107_realize_sha256']=hashlib.sha256((ROOT/'src/n2s/realize.py').read_bytes()).hexdigest()
old=json.loads(Path('/workspace/n2s-cloud/continuation/layout-A106-baseline-01/BASELINE.json').read_text())
for cid,record in old['cases'].items():
 source=ROOT/'results/align_review_20261104/cases'/cid/'source';meta=json.loads((source/'prepared_metadata.original.json').read_text());meta['normalized_path']=str(source/'normalized.sp');c=load_prepared(meta);before=deepcopy(c)
 for mode in ['rules','rules+r5','rules+r5+r7']:
  ctx,cfg,it,opts=build_arm({'id':cid,'circuit':c},mode)
  current={'intent':json.loads(it.to_json()),'compile_report':compile_intent(ctx,it)['report'],'side_stages':getattr(ctx,'_r7_side_stages',None)}
  assert json.loads(json.dumps(current))==record['modes'][mode],(cid,mode)
 assert c==before;result['default_controls'][cid]='all3arms_identical_to_actual_pre_A106_capture'
 if cid=='cdb_tb_single_ended_ota_testbench_2s_ota':
  ctx,cfg,it,opts=build_arm({'id':cid,'circuit':c},single_ended_gain_stage=True,preserve_complete_gain_stage=True)
  a106=json.loads(Path('/workspace/n2s-cloud/continuation/layout-executor-A106-preflight-02/PREFLIGHT.json').read_text())
  assert json.loads(it.to_json())==a106['intent'];assert compile_intent(ctx,it)['report']==a106['compile_report']
  result['real_RC_preservation_report']=ctx._r7_complete_gain_stage_report
source=ROOT/'tests/round7/fixtures/a108_exposed_dual.cir';c=parse_top(source.read_text(),name='independent_dual',top='independent_dual',profile='r3',dialect='spice');before=deepcopy(c)
ctx,cfg,it,opts=build_arm({'id':'independent_dual','circuit':c},single_ended_gain_stage=True,preserve_complete_gain_stage=True)
assert c==before and ctx._r7_complete_gain_stage_report['applied']
result['exposed_development_control']={'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'preservation_report':ctx._r7_complete_gain_stage_report,'intent':json.loads(it.to_json()),'compile_report':compile_intent(ctx,it)['report'],'hierarchy':asdict(ctx.h),'z':asdict(ctx.z),'source_unchanged':True,'count_devices':len(c.devices),'count_roles':sum(len(d.pins)for d in c.devices),'formal_ports':[p.name for p in c.interface.ports]}
(OUT/'PREFLIGHT.json').write_text(json.dumps(result,indent=2,default=lambda x: sorted(x)if isinstance(x,(set,frozenset))else str(x))+'\n')
print(json.dumps({'source_sha256':result['source_sha256'],'default_controls':result['default_controls'],'applied':True},indent=2))
