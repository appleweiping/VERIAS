from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
import hashlib,json,subprocess
from n2s.align_inputs import load_prepared
from n2s.intent import rule_intent
from n2s.search import arrangement_context
from r4_run_designer import build_arm
from probe.m3.designer_search import compile_intent
ROOT=Path('/workspace/Netlist2Schematic')
OUT=Path(__file__).parent
result={'revision':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'generation_performed':False,'cases':{}}
for cid in ['cdb_lfa_comparator_not_clocked','cdb_tb_single_ended_ota_testbench_2s_ota']:
    meta=json.loads((ROOT/'results/align_review_20261104/cases'/cid/'source/prepared_metadata.original.json').read_text())
    c=load_prepared(meta)
    before=deepcopy(c)
    case={'source_sha256':meta['source_sha256'],'normalized_sha256':hashlib.sha256(Path(meta['normalized_path']).read_bytes()).hexdigest(),'interface':asdict(c.interface),'ports':c.ports,'modes':{}}
    for arm in ['rules','rules+r5','rules+r5+r7','rules+r5+r7+nolatchside+nosidesplit']:
        ctx,cfg,it,options=build_arm({'id':cid,'circuit':c},arm)
        comp=compile_intent(ctx,it)
        case['modes'][arm]={'intent':json.loads(it.to_json()),'compile_report':comp['report'],'stage_devices':{s:list(ctx.h.units[s].devices) for s in ctx.h.stage_ids},'side_stages':getattr(ctx,'_r7_side_stages',None),'split_far':getattr(ctx,'_r7_split_far',None)}
    assert c==before
    result['cases'][cid]=case
(OUT/'BASELINE.json').write_text(json.dumps(result,indent=2,default=sorted)+'\n')
print(json.dumps({cid:{'source':c['interface']['source'],'ports':c['ports'],'r7_splits':c['modes']['rules+r5+r7']['intent']['split_nets'],'r7_relations':c['modes']['rules+r5+r7']['intent']['relations']}for cid,c in result['cases'].items()},indent=2))
