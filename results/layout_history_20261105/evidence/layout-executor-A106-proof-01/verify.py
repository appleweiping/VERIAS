from pathlib import Path
from copy import deepcopy
import json,hashlib
from n2s.align_inputs import load_prepared
from n2s.drawio import read_drawio
from n2s.reverify import reverify
from n2s.metrics import readability
from r4_run_designer import build_arm
from verify_align_ngspice import required_structural_checks_passed
ROOT=Path('/workspace/Netlist2Schematic');OUT=Path(__file__).parent
PILOT=Path('/workspace/n2s-cloud/continuation/layout-executor-A106-pilot-01');P=PILOT/'output/cdb_tb_single_ended_ota_testbench_2s_ota'
meta=json.loads((PILOT/'INPUTS.json').read_text())['pairs'][0];c=load_prepared(meta);before=deepcopy(c)
ctx,cfg,it,opts=build_arm({'id':meta['id'],'circuit':c},single_ended_gain_stage=True)
path=P/'schematic.drawio';s=read_drawio(path.read_text(),scene=True);native=json.loads((P/'native/report.json').read_text());record=json.loads((P/'record.json').read_text());row=json.loads((P/'row.json').read_text())
assert c==before and required_structural_checks_passed(native) and reverify(str(path),source=c).verified
protocol=json.loads((PILOT/'PROTOCOL.json').read_text());hashes={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in protocol['source_sha256']};assert hashes==protocol['source_sha256']
def bounds(names):
 bs=[s.insts['dev_'+d].bbox() for d in names];return [min(b[0]for b in bs),min(b[1]for b in bs),max(b[2]for b in bs),max(b[3]for b in bs)]
roles=ctx._r7_gain_stage_report['stages'];boxes={role:bounds(ctx.h.units[stage].devices)for role,stage in roles.items()};a,b=boxes['driver'],boxes['output']
circuitbox=bounds([d.name for d in c.devices]);allbox=s.bounds()
result={'artifact':str(path),'artifact_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'source_unchanged':True,'source_code_hashes_unchanged':True,'source_sha256':meta['source_sha256'],'normalized_sha256':hashlib.sha256(Path(meta['normalized_path']).read_bytes()).hexdigest(),'formal_ports':[p.name for p in c.interface.ports],'device_count':len(c.devices),'role_count':sum(len(d.pins)for d in c.devices),'native_required_gate':True,'stage_boxes':boxes,'output_strictly_right':b[0]>a[2],'vertical_overlap':min(a[3],b[3])>max(a[1],b[1]),'compensation_boxes':{d:bounds([d])for d in ['c0','r0']},'circuit_body_bbox':circuitbox,'circuit_body_aspect':(circuitbox[2]-circuitbox[0])/(circuitbox[3]-circuitbox[1]),'full_bbox':allbox,'full_aspect':(allbox[2]-allbox[0])/(allbox[3]-allbox[1]),'readability':readability(s),'actual_metrics':row['final_artifact_metrics'],'budget':{k:row.get(k)for k in ['n_unique','n_attempts','wall','budget_status','selected_idx']},'presentation':record['presentation'],'pixel_review':'pending'}
(OUT/'PROOF.json').write_text(json.dumps(result,indent=2,default=str)+'\n')
print(json.dumps({k:result[k]for k in ['stage_boxes','output_strictly_right','vertical_overlap','compensation_boxes','circuit_body_aspect','full_aspect','budget']},indent=2))
