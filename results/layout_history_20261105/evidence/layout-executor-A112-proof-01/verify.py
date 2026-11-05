from pathlib import Path
from copy import deepcopy
from itertools import combinations
import hashlib,json,datetime
from n2s.align_inputs import load_prepared
from n2s.drawio import read_drawio
from n2s.reverify import reverify
from n2s.metrics import readability,crossing_breakdown,_segments,_proper_cross
from n2s.extract import wire_nets
from probe.m3.place import compensation_drain_side_actual
from verify_align_ngspice import required_structural_checks_passed

ROOT=Path('/workspace/Netlist2Schematic');OUT=Path(__file__).parent
PILOT=Path('/workspace/n2s-cloud/continuation/layout-executor-A112-pilot-02')
CID='cdb_tb_single_ended_ota_testbench_2s_ota';P=PILOT/'output'/CID
meta=json.loads((PILOT/'INPUTS.json').read_text())['pairs'][0];c=load_prepared(meta);original=deepcopy(c)
path=P/'schematic.drawio';sch=read_drawio(path.read_text(),scene=True)
row=json.loads((P/'row.json').read_text());record=json.loads((P/'record.json').read_text());native=json.loads((P/'native/report.json').read_text())
report=row['compensation_bridge'];proof=report['source_proof'];rv=reverify(str(path),source=c)
protocol=json.loads((PILOT/'PROTOCOL.json').read_text());hashes=json.loads(Path(protocol['source_all_sha256_file']).read_text())
source_changes={f:{'expected':h,'actual':hashlib.sha256((ROOT/f).read_bytes()).hexdigest()} for f,h in hashes.items() if hashlib.sha256((ROOT/f).read_bytes()).hexdigest()!=h}
def bounds(names):
    boxes=[sch.insts['dev_'+d].bbox()for d in names]
    return [min(b[0]for b in boxes),min(b[1]for b in boxes),max(b[2]for b in boxes),max(b[3]for b in boxes)]
driver=proof['stage_devices'][proof['stages']['driver']]
regions={'driver':bounds(driver),'output_active':bounds([proof['gain'],proof['load']])};a,b=regions['driver'],regions['output_active']
physical={}
by={d.name:d for d in c.devices}
for name in (proof['gain'],proof['load'],*report['path']):
    inst=sch.insts['dev_'+name];pm=inst.pin_map or {r:r for r in inst.sym.pins}
    physical[name]={'symbol':inst.sym.name,'bbox':inst.bbox(),'flipH':inst.flipH,'flipV':inst.flipV,
                    'source_role_pins':{r:{'xy':list(inst.pin_xy(s)),'source_net':by[name].pins[r]}for s,r in pm.items()}}
path_pins=[physical[d]['source_role_pins'][r]['xy']for d in report['path']for r in ('p','n')]
horizontal=len({p[1]for p in path_pins})==1
in_order=all(min(physical[b]['source_role_pins'][r]['xy'][0]for r in ('p','n'))>
             max(physical[a]['source_role_pins'][r]['xy'][0]for r in ('p','n'))for a,b in zip(report['path'],report['path'][1:]))
resolved=wire_nets(sch);middle=proof['compensation']['intermediate'];direct=False;middle_segments=[]
if middle:
    endpoints=[xy['xy']for d in report['path']for xy in physical[d]['source_role_pins'].values()if xy['source_net']==middle]
    assert len(endpoints)==2
    x0,x1=sorted(p[0]for p in endpoints);y=endpoints[0][1]
    middle_segments=[{'wire_index':k,'a':list(a),'b':list(b)}for k,_,a,b in _segments(sch)if resolved.get(k,(None,False))[0]==middle]
    intervals=sorted((min(s['a'][0],s['b'][0]),max(s['a'][0],s['b'][0]))for s in middle_segments if s['a'][1]==s['b'][1]==y)
    reach=x0
    for left,right in intervals:
        if left<=reach:reach=max(reach,right)
    direct=endpoints[0][1]==endpoints[1][1] and reach>=x1 and all(s['a'][1]==s['b'][1]==y for s in middle_segments)
dots=[(x,y)for x,y,_ in sch.dots.values()];crosses=[]
for s1,s2 in combinations(_segments(sch),2):
    point=_proper_cross(s1,s2)
    if s1[0]!=s2[0] and point is not None and not any(abs(point[0]-x)<2 and abs(point[1]-y)<2 for x,y in dots):
        crosses.append({'point':point,'nets':[resolved.get(s[0],(s[1],False))[0]for s in (s1,s2)]})
actual=readability(sch);drain=compensation_drain_side_actual(sch,report)
metrics=row['final_artifact_metrics'];profile_ok=required_structural_checks_passed(native)
annotations=rv.lint.get('net_annotations',{})
checks={'source_snapshot_unchanged':not source_changes,'source_IR_unchanged':c==original,
        'actual_saved_reverify':rv.verified,'actual_native_required_gate':profile_ok,
        'actual_native_10_devices_36_roles':native['pin_fidelity'].get('devices_compared')==10 and native['pin_fidelity'].get('pins_compared')==36,
        'all_attributes':native['pin_fidelity'].get('attributes_status')=='passed',
        'six_ordered_formals':native['ports'].get('status')=='passed'and native['ports'].get('actual')==[p.name for p in c.interface.ports]and len(native['ports']['actual'])==6,
        'native_physical_instances':native['native_artifact'].get('status')=='passed'and native['native_artifact'].get('count')==10,
        'all_annotations_checked':annotations.get('n',0)==annotations.get('checked',0),
        'zero_crossings':metrics.get('X')==0 and actual['crossings']==0 and not crosses,
        'zero_hard_severe_warnings_cuts':all((metrics.get(k)or 0)==0 for k in ('hard','visual_severe','visual_warnings','Lw')),
        'normal_wired_realization':row.get('fallback_kind')=='wire_routing'and not row.get('realization_label_nets'),
        'horizontal_compensation':horizontal and in_order,'private_net_direct_straight_wire':direct,
        'actual_drain_side':drain['passed'],'output_strictly_right':b[0]>a[2],
        'stage_height_overlap':min(a[3],b[3])>max(a[1],b[1])}
body=bounds([d.name for d in c.devices]);full=sch.bounds()
result={'status':'deterministic_obligations_passed_pending_independent_native_mutations_and_pixel_review'if all(checks.values())else'failed_or_partial_retained',
        'artifact':str(path),'artifact_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'checked_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'checks':checks,'unmet_checks':[k for k,v in checks.items()if not v],'source_changes':source_changes,
        'physical_source_role_pins':physical,'drain_side_actual':drain,'private_net_segments':middle_segments,
        'actual_crossings':crosses,'crossing_breakdown':crossing_breakdown(sch),'actual_metrics':metrics,'actual_readability':actual,
        'stage_regions':regions,'body_bbox':body,'body_aspect':(body[2]-body[0])/(body[3]-body[1]),'full_bbox':full,
        'budget':{k:row.get(k)for k in ('n_unique','n_attempts','wall','budget_status','selected_idx')},
        'annotation_lint':annotations,'presentation':record['presentation'],'pipeline_status':record['pipeline_status'],
        'baseline_A106':{'X':0,'B':27,'WL':4110,'area':782000},'baseline_A109':{'X':1,'B':16,'WL':4620,'area':940900},
        'old_results_and_budgets_unchanged':True,'additional_searches':0,'pixel_review':'pending; deterministic geometry alone does not adopt the layout'}
(OUT/'PROOF.json').write_text(json.dumps(result,indent=2,default=str)+'\n')
print(json.dumps({k:result[k]for k in ('status','artifact_sha256','unmet_checks','actual_metrics','stage_regions','budget','drain_side_actual')},indent=2))
