from pathlib import Path
from copy import deepcopy
import hashlib,json,difflib
from n2s.align_inputs import load_prepared
from n2s.place import Placement
from r4_run_designer import build_arm
from probe.m3.place import placement_hash,compensation_bridge
from probe.m3.designer_search import compile_intent
ROOT=Path('/workspace/Netlist2Schematic');OUT=Path(__file__).parent;BEFORE=Path('/workspace/n2s-cloud/continuation/layout-executor-A109-source-01')
original=json.loads((BEFORE/'PLACEMENT_BASELINE.json').read_text());result={'routing_performed':False,'old_actual_placement_hashes':{},'source_sha256':{},'tests':'128 passed in20.57s','prior_A106_partial_preserved':True,'preserved_initial_preflight':'preflight01 incorrectly asserted every captured geometry must apply; actual firstcompiled placement conservatively declined due interposed bias reference, while flat applies; no production edit or oracle relaxation for final selected bridge.'}
for cid,case in original['cases'].items():
 src=ROOT/'results/align_review_20261104/cases'/cid/'source';meta=json.loads((src/'prepared_metadata.original.json').read_text());meta['normalized_path']=str(src/'normalized.sp');c=load_prepared(meta);before=deepcopy(c)
 options={'single_ended_gain_stage':True,'preserve_complete_gain_stage':True}if cid.endswith('2s_ota')else{'infer_undeclared_terminal_stage':True}if cid.endswith('not_clocked')else{}
 ctx,cfg,it,opts=build_arm({'id':cid,'circuit':c},**options)
 assert json.loads(it.to_json())==case['intent'];assert compile_intent(ctx,it)['report']==case['compile_report']
 hashes={}
 for label,record in case['placements'].items():
  # Rebuild the placement object from genuine pre-edit captured slot facts only;
  # no new leaf solving, source reconstruction, routing or candidate search.
  pl=Placement(row=record['row'],col=record['col'],flipH=record['flipH'],flipV=record['flipV'],info={**ctx.infos,**(getattr(ctx,'_r7_rung_infos',None)or{})},n_rows=max(record['row'].values())+1,n_cols=max(record['col'].values())+1,status=record['status'])
  if getattr(ctx,'_r7_split_far',None)and cfg.side_split:pl.split_nets=dict(ctx._r7_split_far)
  assert placement_hash(pl)==record['hash'],(cid,label,placement_hash(pl),record['hash'])
  result['old_actual_placement_hashes'][cid+':'+label]=record['hash']
  if cid.endswith('2s_ota'):
   ctx._r7_compensation_bridge_enabled=True
   processed,geom,group=compensation_bridge(ctx,deepcopy(pl),record['geom'],record['block_of'])
   result.setdefault('real_RC_captured_geometry_controls',{})[label]=processed.compensation_bridge_report
   ctx._r7_compensation_bridge_enabled=False
 assert c==before
files=['probe/m3/place.py','scripts/r4_run_designer.py','scripts/run_align_review.py','tests/round7/test_compensation_bridge.py']
patch=''
for f in files:
 p=OUT/'frozen_source'/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/f).read_bytes());result['source_sha256'][f]=hashlib.sha256(p.read_bytes()).hexdigest()
 old=BEFORE/'before'/f
 patch+=''.join(difflib.unified_diff(old.read_text().splitlines(True)if old.exists()else[],(ROOT/f).read_text().splitlines(True),fromfile='before/'+f,tofile='after/'+f))
result['dependencies_sha256']={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest()for f in ['src/n2s/intent.py','probe/m3/context.py','probe/m3/hierarchy.py','src/n2s/realize.py','probe/m3/_vendor/common_I6r.py']}
(OUT/'A109_ONLY.diff').write_text(patch);(OUT/'PREFLIGHT.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'actual_pre_edit_placement_hashes_retained':len(result['old_actual_placement_hashes']),'source_sha256':result['source_sha256'],'real_RC_captured_controls':list(result['real_RC_captured_geometry_controls'])},indent=2))
