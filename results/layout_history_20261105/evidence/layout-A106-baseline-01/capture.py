from pathlib import Path
from copy import deepcopy
from dataclasses import asdict
import json,hashlib
from n2s.align_inputs import load_prepared
from r4_run_designer import build_arm
from probe.m3.designer_search import compile_intent
ROOT=Path('/workspace/Netlist2Schematic'); OUT=Path(__file__).parent
result={'new_routing_performed':False,'cases':{},'current_source_sha256':{}}
for file in ['src/n2s/intent.py','scripts/r4_run_designer.py','scripts/run_align_review.py']:
    p=OUT/'current_source'/file;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/file).read_bytes())
    result['current_source_sha256'][file]=hashlib.sha256(p.read_bytes()).hexdigest()
for cid in ['cdb_tb_single_ended_ota_testbench_2s_ota','cdb_tb_single_ended_ota_testbench_5t_ota','cdb_lfa_comparator_not_clocked','cdb_wl_double_tail_sense_amplifier']:
    src=ROOT/'results/align_review_20261104/cases'/cid/'source'
    meta=json.loads((src/'prepared_metadata.original.json').read_text())
    c=load_prepared(meta); before=deepcopy(c)
    record={'interface':asdict(c.interface),'source_sha256':meta['source_sha256'],'normalized_sha256':hashlib.sha256(Path(meta['normalized_path']).read_bytes()).hexdigest(),'modes':{}}
    for arm in ['rules','rules+r5','rules+r5+r7']:
        ctx,cfg,it,options=build_arm({'id':cid,'circuit':c},arm)
        record['modes'][arm]={'intent':json.loads(it.to_json()),'compile_report':compile_intent(ctx,it)['report'],'side_stages':getattr(ctx,'_r7_side_stages',None)}
    assert c==before; result['cases'][cid]=record
(OUT/'BASELINE.json').write_text(json.dumps(result,indent=2)+'\n')
print('Captured4 source/default controls; no generation')
