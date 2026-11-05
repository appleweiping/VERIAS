from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
import hashlib,json,subprocess
from n2s.align_inputs import load_prepared
from r4_run_designer import build_arm
from probe.m3.designer_search import compile_intent
ROOT=Path('/workspace/Netlist2Schematic'); OUT=Path(__file__).parent
baseline=json.loads(Path('/workspace/n2s-cloud/continuation/layout-A105-baseline-01/BASELINE.json').read_text())
result={'generation_performed':False,'default_controls':{},'source_unchanged':True}
for cid,case in baseline['cases'].items():
    meta=json.loads((ROOT/'results/align_review_20261104/cases'/cid/'source/prepared_metadata.original.json').read_text())
    c=load_prepared(meta); before=deepcopy(c)
    assert hashlib.sha256(Path(meta['source_path']).read_bytes()).hexdigest()==case['source_sha256']
    assert hashlib.sha256(Path(meta['normalized_path']).read_bytes()).hexdigest()==case['normalized_sha256']
    assert asdict(c.interface)==case['interface'] and c.ports==case['ports']
    for arm,old in case['modes'].items():
        ctx,cfg,it,options=build_arm({'id':cid,'circuit':c},arm)
        comp=compile_intent(ctx,it)
        assert json.loads(it.to_json())==old['intent'] and comp['report']==old['compile_report']
    result['default_controls'][cid]='identical_to_pre_edit_baseline'
    ctx,cfg,it,options=build_arm({'id':cid,'circuit':c},infer_undeclared_terminal_stage=True)
    assert c==before
    if cid.endswith('not_clocked'):
        assert it.relations==[['S4','right_of','S2'],['S1','left_of','S2'],['S3','right_of','S4']]
        assert it.split_nets==['Von','Vop'] and compile_intent(ctx,it)['report']['arrangements']==['intent_flat']
        result['armed']={'intent':json.loads(it.to_json()),'report':ctx._r7_terminal_stage_report,'compiler':compile_intent(ctx,it)['report']}
    else:
        assert not ctx._r7_terminal_stage_report['applied']
sourcefiles=['src/n2s/intent.py','scripts/r4_run_designer.py','scripts/run_align_review.py','tests/round7/test_undeclared_terminal_stage.py']
result['patch_source_sha256']={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sourcefiles}
(OUT/'PREFLIGHT.json').write_text(json.dumps(result,indent=2,default=str)+'\n')
(OUT/'PATCH.diff').write_text(subprocess.check_output(['git','diff','--','src/n2s/intent.py','scripts/r4_run_designer.py','scripts/run_align_review.py'],text=True))
print(json.dumps({'default_controls':result['default_controls'],'source_unchanged':True,'applied':result['armed']['report']['applied'],'compiler':result['armed']['compiler']},indent=2))
