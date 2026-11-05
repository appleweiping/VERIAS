from pathlib import Path
from copy import deepcopy
from collections import Counter
import json,hashlib
from n2s.align_inputs import load_prepared,registry_for
from n2s.drawio import read_drawio
from n2s.metrics import readability
from n2s.reverify import reverify
from r4_run_designer import build_arm
from verify_align_ngspice import verify_saved_drawing,required_structural_checks_passed
ROOT=Path('/workspace/Netlist2Schematic'); OUT=Path(__file__).parent
PILOT=Path('/workspace/n2s-cloud/continuation/layout-A105-pilot-01/output/cdb_lfa_comparator_not_clocked')
meta=json.loads((ROOT/'results/align_review_20261104/cases/cdb_lfa_comparator_not_clocked/source/prepared_metadata.original.json').read_text())
c=load_prepared(meta); before=deepcopy(c)
ctx,cfg,it,_=build_arm({'id':meta['id'],'circuit':c},infer_undeclared_terminal_stage=True)
assert ctx._r7_terminal_stage_report['applied'] and c==before
path=PILOT/'schematic.drawio'; text=path.read_text(); s=read_drawio(text,scene=True)
native=verify_saved_drawing(c,path,source_deck=Path(meta['normalized_path']).read_text(),top=c.name,out_dir=OUT/'native',registry=registry_for(meta))
assert required_structural_checks_passed(native)
bounds={}
for role,stage in ctx._r7_terminal_stage_report['stages'].items():
    boxes=[s.insts['dev_'+d].bbox() for d in ctx.h.units[stage].devices]
    bounds[role]=[min(b[0]for b in boxes),min(b[1]for b in boxes),max(b[2]for b in boxes),max(b[3]for b in boxes)]
def adjacent(a,b):
    aa,bb=bounds[a],bounds[b]
    return {'strict_left':aa[2]<bb[0],'vertical_overlap':min(aa[3],bb[3])>max(aa[1],bb[1])}
rd=readability(s);bbox=s.bounds(); row=json.loads((PILOT/'row.json').read_text())
result={'artifact':str(path),'artifact_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
        'source_unchanged':c==before,'current_guard_applies':True,'structural_profile_passed':True,
        'new_search_performed':False,'native_report':str(OUT/'native/report.json'),
        'stage_bbox':bounds,'adjacent_layout':[adjacent('driver','latch'),adjacent('latch','terminal')],
        'actual_drawing_metrics':rd,'aspect':(bbox[2]-bbox[0])/(bbox[3]-bbox[1]),
        'typed_terminals':[i.net for i in s.insts.values() if i.role=='port'],
        'netlabels':dict(Counter(i.net for i in s.insts.values() if i.role=='netlabel')),
        'pilot':{k:row.get(k)for k in ['n_unique','n_attempts','wall','budget_status','selected_idx']},
        'adoption_status':'failed_visibility_original_delivery_retained'}
(OUT/'ACTUAL_ARTIFACT_PROOF.json').write_text(json.dumps(result,indent=2,default=str)+'\n')
print(json.dumps({k:result[k]for k in ['source_unchanged','current_guard_applies','structural_profile_passed','stage_bbox','adjacent_layout','aspect','pilot','adoption_status']},indent=2))
