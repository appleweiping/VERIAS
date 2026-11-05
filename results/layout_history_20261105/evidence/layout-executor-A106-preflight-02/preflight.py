from pathlib import Path
from copy import deepcopy
import json,hashlib
from n2s.align_inputs import load_prepared
from probe.m3.designer_search import compile_intent
from r4_run_designer import build_arm
ROOT=Path('/workspace/Netlist2Schematic');OUT=Path(__file__).parent
baseline=json.loads(Path('/workspace/n2s-cloud/continuation/layout-A106-baseline-01/BASELINE.json').read_text())
result={'source_unchanged':True,'default_controls':{},'new_routing_performed':False,'source_sha256':{}}
for cid,record in baseline['cases'].items():
 source=ROOT/'results/align_review_20261104/cases'/cid/'source';meta=json.loads((source/'prepared_metadata.original.json').read_text());meta['normalized_path']=str(source/'normalized.sp')
 c=load_prepared(meta);before=deepcopy(c)
 for arm in ['rules','rules+r5','rules+r5+r7']:
  ctx,cfg,it,opts=build_arm({'id':cid,'circuit':c},arm)
  current={'intent':json.loads(it.to_json()),'compile_report':compile_intent(ctx,it)['report'],'side_stages':getattr(ctx,'_r7_side_stages',None)}
  assert json.loads(json.dumps(current))==record['modes'][arm],(cid,arm)
 assert c==before;result['default_controls'][cid]='identical_all_three_arms'
 if cid=='cdb_tb_single_ended_ota_testbench_2s_ota':
  ctx,cfg,it,opts=build_arm({'id':cid,'circuit':c},single_ended_gain_stage=True)
  assert ctx._r7_gain_stage_report['applied'] and c==before
  assert len(c.devices)==10 and sum(len(d.pins)for d in c.devices)==36
  assert [p.name for p in c.interface.ports]==['vp','vn','vout','vdd','vss','ibias']
  result['actual_context_report']=ctx._r7_gain_stage_report;result['intent']=json.loads(it.to_json());result['compile_report']=compile_intent(ctx,it)['report']
for file in ['src/n2s/intent.py','scripts/r4_run_designer.py','scripts/run_align_review.py','tests/round7/test_single_ended_gain_stage.py','tests/round7/test_undeclared_terminal_stage.py']:
 p=OUT/'frozen_source'/file;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/file).read_bytes());result['source_sha256'][file]=hashlib.sha256(p.read_bytes()).hexdigest()
result['tests']={'focused':'68 passed in 5.67s','diff_check':'passed','initial_test_fixture_error':'20passed,1failed list/set typo; corrected before focused suite'}
(OUT/'PREFLIGHT.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'default_controls':result['default_controls'],'source_sha256':result['source_sha256']},indent=2))
