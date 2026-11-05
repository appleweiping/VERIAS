from pathlib import Path
import json
from n2s.align_inputs import load_prepared
from r4_run_designer import build_arm
from probe.m3.designer_search import compile_intent
from probe.m3.place import make_state,make_flat_state,placement,placement_hash
ROOT=Path('/workspace/Netlist2Schematic');OUT=Path(__file__).parent
rows={}
for cid in ['cdb_tb_single_ended_ota_testbench_2s_ota','cdb_tb_single_ended_ota_testbench_5t_ota','cdb_lfa_comparator_not_clocked']:
 source=ROOT/'results/align_review_20261104/cases'/cid/'source';meta=json.loads((source/'prepared_metadata.original.json').read_text());meta['normalized_path']=str(source/'normalized.sp');c=load_prepared(meta)
 options={'single_ended_gain_stage':True,'preserve_complete_gain_stage':True} if cid.endswith('2s_ota') else {'infer_undeclared_terminal_stage':True}if cid.endswith('not_clocked')else{}
 ctx,cfg,it,opts=build_arm({'id':cid,'circuit':c},**options);comp=compile_intent(ctx,it)
 states={'compiled_first':make_state(ctx,comp['arrangements'][0],comp['pairs'],0,ctx.cache,cfg=cfg,conv=True),'flat':make_flat_state(ctx,ctx.pairs0,0,ctx.cache,cfg=cfg)}
 rows[cid]={'intent':json.loads(it.to_json()),'compile_report':comp['report'],'placements':{}}
 for name,state in states.items():
  pl,geom,block=placement(ctx,state,cfg);rows[cid]['placements'][name]={'hash':placement_hash(pl),'row':pl.row,'col':pl.col,'flipH':pl.flipH,'flipV':pl.flipV,'status':pl.status,'geom':geom,'block_of':block}
(OUT/'PLACEMENT_BASELINE.json').write_text(json.dumps({'routing_performed':False,'cases':rows},indent=2)+'\n')
print('Captured3 actual contexts, firstcompiled andflat placements; no routing')
