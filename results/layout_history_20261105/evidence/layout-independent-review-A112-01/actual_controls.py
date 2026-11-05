"""A112 actual final saved-file controls only; no candidate generation."""
from copy import deepcopy
from pathlib import Path
from hashlib import sha256
import json,shutil,xml.etree.ElementTree as ET
from n2s.align_inputs import load_prepared,registry_for
from n2s.drawio import decode_diagrams,cell_index,read_drawio
from n2s.extract import extract
from n2s.pipeline import evaluate
from n2s.config import profile
from n2s.reverify import reverify
from verify_align_ngspice import verify_saved_drawing,verify_native_bundle,required_structural_checks_passed

OUT=Path(__file__).resolve().parent
MUT=OUT/'actual_file_controls';MUT.mkdir(exist_ok=False)
PILOT=Path('/workspace/n2s-cloud/continuation/layout-executor-A112-pilot-02/output/cdb_tb_single_ended_ota_testbench_2s_ota')
DRAWING=PILOT/'schematic.drawio';original=DRAWING.read_bytes(); saved=read_drawio(original.decode(),scene=True)
meta=json.loads((PILOT/'record.json').read_text())['source_preparation'];source=load_prepared(meta)
deck=Path(meta['normalized_path']).read_text();registry=registry_for(meta)
_,model=decode_diagrams(original.decode())[0]
def check(path,folder):return verify_saved_drawing(source,path,source_deck=deck,top=source.name,out_dir=folder,registry=registry)
def statuses(r):return {k:r.get(k,{}).get('status') for k in ['drawing','native','native_artifact','legacy_graph','structure','name_bound','pin_fidelity','ports']}
def observed(path):
 sch=read_drawio(path.read_text(),scene=True);c,_=extract(sch,naming='r3',ir='canon');return sch,{d.name:dict(d.pins) for d in c.devices}
def writecoords(edge,coords):
 edge.attrib.pop('source',None);edge.attrib.pop('target',None)
 geom=edge.find('mxGeometry')
 for child in list(geom):geom.remove(child)
 ET.SubElement(geom,'mxPoint',{'x':str(coords[0][0]),'y':str(coords[0][1]),'as':'sourcePoint'})
 ET.SubElement(geom,'mxPoint',{'x':str(coords[-1][0]),'y':str(coords[-1][1]),'as':'targetPoint'})
 arr=ET.SubElement(geom,'Array',{'as':'points'})
 for x,y in coords[1:-1]:ET.SubElement(arr,'mxPoint',{'x':str(x),'y':str(y)})

positive=check(DRAWING,MUT/'positive')
ev=evaluate(source,saved,via_drawio=False,cfg=profile('r3'));rv=reverify(original.decode(),source=source)
results=[{'name':'exact_final_positive','expected_native_pass':True,'actual_native_pass':required_structural_checks_passed(positive),'checks':statuses(positive)}]
(MUT/'PROGRESS.json').write_text(json.dumps(results,indent=2)+'\n')
for name in ['wrong_middle_endpoint','wrong_driver_endpoint','wrong_output_endpoint','wrong_gain_gate','physical_pn_swap','changed_value','changed_model']:
 root=deepcopy(model);idx=cell_index(root)
 if name.startswith('wrong_'):
  spec={
   'wrong_middle_endpoint':('r0','p','net2','vss',[(600,520),(700,520),(700,290),(730,290)]),
   'wrong_driver_endpoint':('c0','p','net3','vn',[(40,290),(40,20),(550,20),(550,290),(570,290)]),
   'wrong_output_endpoint':('r0','n','vout','vp',[(520,270),(540,270),(540,20),(810,20),(810,290),(790,290)]),
   'wrong_gain_gate':('m7','g','net3','vss',[(600,520),(800,520),(800,110),(880,110)])}
  device,role,oldnet,newnet,coords=spec[name];target=saved.insts['dev_'+device].pin_xy(role)
  assert target==coords[-1]
  edges=[e for _,e in idx.values() if e.get('edge')=='1' and f'n2snet={oldnet};' in e.get('style','') and target in [(float(pt.get('x',0)),float(pt.get('y',0))) for pt in e.findall('.//mxPoint')]]
  assert len(edges)==1,(name,len(edges))
  edge=edges[0];edge.set('style',edge.get('style').replace(f'n2snet={oldnet};',f'n2snet={newnet};'));writecoords(edge,coords)
 elif name=='physical_pn_swap':
  _,cell=idx['dev_c0'];assert 'flipH=1;' not in cell.get('style','');cell.set('style',cell.get('style','')+'flipH=1;')
  for holder,edge in idx.values():
   if edge.get('source')=='dev_c0':edge.attrib.pop('source')
   if edge.get('target')=='dev_c0':edge.attrib.pop('target')
 elif name=='changed_value':
  h,_=idx['dev_c0'];h.set('n2s_p_value','1p');h.set('n2s_v_value','0.000000000001');h.attrib.pop('n2s_x_value',None)
 else:
  h,_=idx['dev_m7'];h.set('n2s_model','wrong_model')
 path=MUT/(name+'.drawio');path.write_text(ET.tostring(root,encoding='unicode'))
 sch,actual=observed(path)
 if name.startswith('wrong_'):assert actual[device][role]==newnet,(name,actual[device])
 if name=='physical_pn_swap':
  assert actual['c0']=={'p':'net2','n':'net3'},actual['c0']
  assert sch.wires==saved.wires,'Physical PN swap must preserve all world wire polylines.'
 r=check(path,MUT/name)
 results.append({'name':name,'expected_native_pass':False,'actual_native_pass':required_structural_checks_passed(r),'actual_pin_nets':{d:actual[d] for d in ['m7','c0','r0']},'checks':statuses(r),'physical_wire_geometry_unchanged':sch.wires==saved.wires,'sha256':sha256(path.read_bytes()).hexdigest()})
 (MUT/'PROGRESS.json').write_text(json.dumps(results,indent=2)+'\n')
bundle=MUT/'missing_formal_bundle';shutil.copytree(MUT/'positive'/'bundle',bundle)
sch=next(bundle.glob('*.sch'));lines=sch.read_text().splitlines()
hits=[i for i,line in enumerate(lines) if '{devices/iopin.sym}' in line and 'lab=vout ' in line];assert len(hits)==1
lines[hits[0]]=lines[hits[0]].replace('{devices/iopin.sym}','{devices/lab_pin.sym}');sch.write_text('\n'.join(lines)+'\n')
r=verify_native_bundle(source,bundle,source_deck=deck,top=source.name,out_dir=MUT/'missing_formal',boundary_drawing=DRAWING,registry=registry)
results.append({'name':'missing_native_formal','expected_native_pass':False,'actual_native_pass':required_structural_checks_passed(r),'checks':statuses(r)})
payload={'original_drawing':str(DRAWING),'original_sha256':sha256(original).hexdigest(),'results':results,
 'all_expected':all(x['actual_native_pass']==x['expected_native_pass'] for x in results),'actual_drawio_unchanged':DRAWING.read_bytes()==original,
 'positive_saved_certificate':ev['verified'],'positive_saved_visible':ev['visible_full'],'positive_visual_severe':ev.get('visual_severe'),'positive_visual_warnings':ev.get('visual_warnings'),
 'positive_reverified':rv.verified,'positive_issues':[{'code':i.code,'detail':i.detail} for i in rv.issues],
 'pin_fidelity':positive.get('pin_fidelity'),'ordered_ports':positive.get('ports'),
 'reported_actual_reviewer_model':None,'review_independence':'same-family','acceptance_status':'provisional',
 'scope':'actual final saved positive plus eight actual-file negative controls; no search or generation'}
(MUT/'SUMMARY.json').write_text(json.dumps(payload,indent=2)+'\n');print(json.dumps(payload,indent=2))
assert payload['all_expected'] and payload['actual_drawio_unchanged']
