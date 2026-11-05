from pathlib import Path
from copy import deepcopy
from itertools import combinations
import json,hashlib
from n2s.align_inputs import load_prepared
from n2s.drawio import read_drawio
from n2s.reverify import reverify
from n2s.metrics import readability,crossing_breakdown,_segments,_proper_cross
from n2s.extract import wire_nets
from n2s.designer_fidelity import load_reference,layout_from_drawio,score
from r4_run_designer import build_arm
from verify_align_ngspice import required_structural_checks_passed
ROOT=Path('/workspace/Netlist2Schematic');OUT=Path(__file__).parent;PILOT=Path('/workspace/n2s-cloud/continuation/layout-executor-A109-pilot-01');CID='cdb_tb_single_ended_ota_testbench_2s_ota';P=PILOT/'output'/CID
meta=json.loads((PILOT/'INPUTS.json').read_text())['pairs'][0];c=load_prepared(meta);before=deepcopy(c)
ctx,cfg,it,opts=build_arm({'id':CID,'circuit':c},single_ended_gain_stage=True,preserve_complete_gain_stage=True,compensation_bridge=True)
path=P/'schematic.drawio';s=read_drawio(path.read_text(),scene=True);row=json.loads((P/'row.json').read_text());record=json.loads((P/'record.json').read_text());native=json.loads((P/'native/report.json').read_text())
assert c==before and required_structural_checks_passed(native) and reverify(str(path),source=c).verified
protocol=json.loads((PILOT/'PROTOCOL.json').read_text());bindings={**protocol['source_sha256'],**protocol['dependencies_sha256']};assert all(hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==v for f,v in bindings.items())
def bounds(names):
 bs=[s.insts['dev_'+d].bbox()for d in names];return [min(b[0]for b in bs),min(b[1]for b in bs),max(b[2]for b in bs),max(b[3]for b in bs)]
proof=row['compensation_bridge']['source_proof'];driver=proof['stage_devices'][proof['stages']['driver']];output=[proof['gain'],proof['load']]
regions={'driver':bounds(driver),'output_active':bounds(output)};a,b=regions['driver'],regions['output_active']
physical={}
for name in row['compensation_bridge']['path']:
 inst=s.insts['dev_'+name];physical[name]={'symbol':inst.sym.name,'bbox':inst.bbox(),'flipH':inst.flipH,'flipV':inst.flipV,'pins':{role:{'xy':inst.pin_xy(role),'source_role':devrole,'net':ctx.by[name].pins[devrole]}for role,devrole in (inst.pin_map or {r:r for r in inst.sym.pins}).items()}}
endpoint={name:{v['source_role']:v['xy']for v in data['pins'].values()}for name,data in physical.items()};cp,rp=endpoint['c0'],endpoint['r0'];bridge_horizontal=cp['p'][1]==cp['n'][1]==rp['p'][1]==rp['n'][1] and cp['p'][0]<cp['n'][0]<rp['p'][0]<rp['n'][0]
assert row['compensation_bridge']['applied'] and bridge_horizontal
resolved=wire_nets(s);dots=[(x,y)for x,y,_ in s.dots.values()];crosses=[]
for x,y in combinations(_segments(s),2):
 point=_proper_cross(x,y)
 if x[0]!=y[0]and point is not None and not any(abs(point[0]-a)<2 and abs(point[1]-b)<2 for a,b in dots):crosses.append({'point':point,'nets':[resolved.get(q[0],(q[1],False))[0]for q in [x,y]],'junction_dot_present':False})
body=bounds([d.name for d in c.devices]);full=s.bounds()
result={'status':'qualified_development_result_pending_independent_review','artifact':str(path),'artifact_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'source_and_code_unchanged':True,'device_count':len(c.devices),'role_count':sum(len(d.pins)for d in c.devices),'formal_ports':[p.name for p in c.interface.ports],'native_required_gate':True,'stage_regions':regions,'output_strictly_right':b[0]>a[2],'vertical_overlap':min(a[3],b[3])>max(a[1],b[1]),'physical_compensation_devices':physical,'horizontal_source_order_and_direct_net2':bridge_horizontal,'actual_crossings':crosses,'crossing_breakdown':crossing_breakdown(s),'actual_metrics':row['final_artifact_metrics'],'actual_readability':readability(s),'body_bbox':body,'body_aspect':(body[2]-body[0])/(body[3]-body[1]),'full_bbox':full,'full_aspect':(full[2]-full[0])/(full[3]-full[1]),'budget':{k:row.get(k)for k in ['n_unique','n_attempts','wall','budget_status','selected_idx']},'source_hash':meta['source_sha256'],'normalized_sha256':hashlib.sha256(Path(meta['normalized_path']).read_bytes()).hexdigest(),'presentation':record['presentation'],'receipt_correction':'proof01 assumed readback Inst.pin_map populated; canonical cap/res roles are identity when empty. Fresh proof02 uses actual saved symbol p/n pins and physical coordinates, no artifact or production edits.','audit_timing':'independent source audit finishing concurrently with registered pilot, not a completed pre-run audit','baseline_tradeoff':{'A106':{'X':0,'B':27,'WL':4110,'area':782000},'A109':{k:row['final_artifact_metrics'][k]for k in ['X','B','WL','area']},'qualification':'one new non-junction signal crossing and greater width/wire length; horizontal bridge and lower bends do not erase this tradeoff'},'historical_delivery_replaced':False}
(OUT/'PROOF.json').write_text(json.dumps(result,indent=2,default=str)+'\n')
ref=load_reference(ROOT/'data/align_pairs/annotations'/f'{CID}.json',netlist=ROOT/'data/align_pairs/inputs'/f'{CID}.sp')
df={'purpose':'post-selection diagnostic only; no generation or selection use','scores':{label:score(layout_from_drawio(p,rails=ref.rails),ref)for label,p in {'A109':path,'A106':Path('/workspace/n2s-cloud/continuation/layout-executor-A106-pilot-01/output')/CID/'schematic.drawio','accepted_original':ROOT/'results/align_review_20261104/cases'/CID/'generated/schematic.drawio'}.items()}}
(OUT/'DF_DIAGNOSTIC.json').write_text(json.dumps(df,indent=2)+'\n')
print(json.dumps({k:result[k]for k in ['stage_regions','output_strictly_right','vertical_overlap','physical_compensation_devices','horizontal_source_order_and_direct_net2','actual_crossings','body_aspect','full_aspect','budget']},indent=2))
print({k:v['DF']for k,v in df['scores'].items()})
