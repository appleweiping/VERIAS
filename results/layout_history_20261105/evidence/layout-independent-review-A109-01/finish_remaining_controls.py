from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET
from n2s.align_inputs import load_prepared,registry_for
from n2s.drawio import decode_diagrams,cell_index,read_drawio
from n2s.extract import extract
from n2s.pipeline import evaluate
from n2s.config import profile
from n2s.reverify import reverify
from verify_align_ngspice import verify_saved_drawing,verify_native_bundle,required_structural_checks_passed

OUT=Path(__file__).resolve().parent;MUT=OUT/'actual_file_controls'
PILOT=Path('/workspace/n2s-cloud/continuation/layout-executor-A109-pilot-01/output/cdb_tb_single_ended_ota_testbench_2s_ota')
DRAWING=PILOT/'schematic.drawio';original=DRAWING.read_bytes();saved=read_drawio(original.decode(),scene=True)
meta=json.loads((PILOT/'record.json').read_text())['source_preparation'];source=load_prepared(meta)
deck=Path(meta['normalized_path']).read_text();registry=registry_for(meta)
_,model=decode_diagrams(original.decode())[0]
def check(path,folder):return verify_saved_drawing(source,path,source_deck=deck,top=source.name,out_dir=folder,registry=registry)
def statuses(r):return {k:r.get(k,{}).get('status') for k in ['drawing','native','native_artifact','legacy_graph','structure','name_bound','pin_fidelity','ports']}
def observed(path):
 sch=read_drawio(path.read_text(),scene=True);c,_=extract(sch,naming='r3',ir='canon');return sch,{d.name:dict(d.pins) for d in c.devices}
positive=json.loads((MUT/'positive/report.json').read_text())
results=[{'name':'exact_final_positive','expected_native_pass':True,'actual_native_pass':required_structural_checks_passed(positive),'checks':statuses(positive)}]
for name in ['wrong_middle_endpoint','wrong_driver_endpoint','wrong_output_endpoint_v2']:
 r=json.loads((MUT/name/'report.json').read_text());_,actual=observed(MUT/(name+'.drawio'))
 results.append({'name':name,'expected_native_pass':False,'actual_native_pass':required_structural_checks_passed(r),'actual_path_pins':{d:actual[d] for d in ['c0','r0']},'checks':statuses(r)})
_,initial=observed(MUT/'physical_pn_swap.drawio')
(MUT/'PN_CONTROL_CONSTRUCTION_NOTE.json').write_text(json.dumps({
 'initial_control_preserved':'physical_pn_swap.drawio','initial_observed_c0_pins':initial['c0'],
 'cause':'Flipping a glyph also reflects draw.io relative wire attachments; the first attempt therefore moved attached wire endpoints and merged net3, rather than exchanging only actual p/n roles.',
 'correction':'Detach only the two wire source bindings to c0 while retaining their exact original absolute sourcePoints; reflect c0, then independently prove every world wire polyline unchanged and actual c0 p/n roles exchanged. No source or expected rejection changed.'},indent=2)+'\n')
for name in ['physical_pn_swap_v2','changed_value','changed_model']:
 root=deepcopy(model);idx=cell_index(root)
 if name=='physical_pn_swap_v2':
  _,cell=idx['dev_c0'];cell.set('style',cell.get('style','')+'flipH=1;')
  for holder,edge in idx.values():
   if edge.get('source')=='dev_c0':edge.attrib.pop('source')
   if edge.get('target')=='dev_c0':edge.attrib.pop('target')
 elif name=='changed_value':
  h,_=idx['dev_c0'];h.set('n2s_p_value','1p');h.set('n2s_v_value','0.000000000001');h.attrib.pop('n2s_x_value',None)
 else:
  h,_=idx['dev_m7'];h.set('n2s_model','wrong_model')
 path=MUT/(name+'.drawio');path.write_text(ET.tostring(root,encoding='unicode'));sch,actual=observed(path)
 if name=='physical_pn_swap_v2':
  assert actual['c0']=={'p':'net2','n':'net3'},actual['c0']
  assert sch.wires==saved.wires,'Physical PN role mutation must keep every actual wire polyline exact.'
 r=check(path,MUT/name)
 results.append({'name':name,'expected_native_pass':False,'actual_native_pass':required_structural_checks_passed(r),'actual_path_pins':{d:actual[d] for d in ['c0','r0']},'physical_wire_geometry_unchanged':sch.wires==saved.wires,'checks':statuses(r)})
bundle=MUT/'missing_formal_bundle';shutil.copytree(MUT/'positive'/'bundle',bundle)
sch=next(bundle.glob('*.sch'));lines=sch.read_text().splitlines()
hits=[i for i,line in enumerate(lines) if '{devices/iopin.sym}' in line and 'lab=vout ' in line];assert len(hits)==1
lines[hits[0]]=lines[hits[0]].replace('{devices/iopin.sym}','{devices/lab_pin.sym}');sch.write_text('\n'.join(lines)+'\n')
r=verify_native_bundle(source,bundle,source_deck=deck,top=source.name,out_dir=MUT/'missing_formal',boundary_drawing=DRAWING,registry=registry)
results.append({'name':'missing_native_formal','expected_native_pass':False,'actual_native_pass':required_structural_checks_passed(r),'checks':statuses(r)})
ev=evaluate(source,saved,via_drawio=False,cfg=profile('r3'));rv=reverify(original.decode(),source=source)
payload={'original_drawing':str(DRAWING),'original_sha256':sha256(original).hexdigest(),'results':results,
 'all_expected':all(x['actual_native_pass']==x['expected_native_pass'] for x in results),
 'actual_drawio_unchanged':DRAWING.read_bytes()==original,'positive_saved_certificate':ev['verified'],
 'positive_saved_visible':ev['visible_full'],'positive_visual_severe':ev.get('visual_severe'),
 'positive_visual_warnings':ev.get('visual_warnings'),'positive_reverified':rv.verified,
 'positive_issues':[{'code':i.code,'detail':i.detail} for i in rv.issues],
 'pin_fidelity':positive.get('pin_fidelity'),'ordered_ports':positive.get('ports'),
 'construction_notes':['OUTPUT_CONTROL_CONSTRUCTION_NOTE.json','PN_CONTROL_CONSTRUCTION_NOTE.json'],
 'reported_actual_reviewer_model':None,'review_independence':'same-family','acceptance_status':'provisional',
 'acceptance_limit':'Expected saved/native outcomes do not clear actualX1 versus frozenX0. Initial incorrectly constructed controls and their pre-verification semantic-check failures remain preserved.'}
(MUT/'SUMMARY.json').write_text(json.dumps(payload,indent=2)+'\n');print(json.dumps(payload,indent=2))
assert payload['all_expected'] and payload['actual_drawio_unchanged']
