from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET
from n2s.drawio import decode_diagrams,cell_index,read_drawio
from n2s.extract import extract
from n2s.netlist import parse_top
from verify_align_ngspice import verify_saved_drawing,verify_native_bundle,required_structural_checks_passed

OUT=Path(__file__).resolve().parent/'a108_dual_first_candidate'
MUT=OUT/'mutations';MUT.mkdir(exist_ok=False)
DRAWING=OUT/'schematic.drawio';original=DRAWING.read_bytes()
SOURCE=Path(__file__).resolve().parent/'a106_dual_source.cir'
source=parse_top(SOURCE.read_text(),name='independent_dual',top='independent_dual',profile='r3',dialect='spice')
_,model=decode_diagrams(original.decode())[0]
saved=read_drawio(original.decode(),scene=True)

def pin(inst):
 return inst.pin_xy(next(iter(inst.sym.pins)))

results=[]
for name in ['wrong_gain_gate','wrong_C_endpoint','changed_parameter','changed_model']:
 root=deepcopy(model);idx=cell_index(root)
 if name in ['wrong_gain_gate','wrong_C_endpoint']:
  rt=root.find('root');wanted='n412' if name=='wrong_gain_gate' else 'vout'
  target= saved.insts['dev_M407'].pin_xy('g') if name=='wrong_gain_gate' else saved.insts['dev_C409'].pin_xy('n')
  source_xy=pin(saved.insts['port_ibias']) if name=='wrong_gain_gate' else pin(saved.insts['rail2'])
  edges=[edge for edge in rt if edge.tag=='mxCell' and f'n2snet={wanted};' in edge.get('style','')
         and target in [(float(p.get('x',0)),float(p.get('y',0))) for p in edge.findall('.//mxPoint')]]
  assert len(edges)==1,(name,len(edges))
  edge=edges[0];edge.attrib.pop('source',None);edge.attrib.pop('target',None)
  net='ibias' if name=='wrong_gain_gate' else 'vss'
  edge.set('style',edge.get('style').replace(f'n2snet={wanted};',f'n2snet={net};'))
  geom=edge.find('mxGeometry')
  for child in list(geom):geom.remove(child)
  if name=='wrong_gain_gate':coords=[source_xy,(source_xy[0],20),(980,20),(980,target[1]),target]
  else:coords=[source_xy,(900,source_xy[1]),(900,target[1]),target]
  ET.SubElement(geom,'mxPoint',{'x':str(coords[0][0]),'y':str(coords[0][1]),'as':'sourcePoint'})
  ET.SubElement(geom,'mxPoint',{'x':str(coords[-1][0]),'y':str(coords[-1][1]),'as':'targetPoint'})
  arr=ET.SubElement(geom,'Array',{'as':'points'})
  for x,y in coords[1:-1]:ET.SubElement(arr,'mxPoint',{'x':str(x),'y':str(y)})
 elif name=='changed_parameter':
  h,_=idx['dev_C409'];h.set('n2s_p_value','1.6p');h.set('n2s_v_value','0.0000000000016')
 else:
  h,_=idx['dev_M407'];h.set('n2s_model','wrong_model')
 path=MUT/(name+'.drawio');path.write_text(ET.tostring(root,encoding='unicode'))
 observed,stats=extract(read_drawio(path.read_text()),naming='r3',ir='canon')
 pins={d.name:dict(d.pins) for d in observed.devices}
 if name=='wrong_gain_gate':assert pins['M407']['g']=='ibias',pins['M407']
 if name=='wrong_C_endpoint':assert pins['C409']['n']=='vss',pins['C409']
 r=verify_saved_drawing(source,path,source_deck=SOURCE.read_text(),top=source.name,out_dir=MUT/name)
 results.append({'mutation':name,'rejected':not required_structural_checks_passed(r),
  'actual_extracted_pins':pins['M407' if name=='wrong_gain_gate' else 'C409'] if name in ['wrong_gain_gate','wrong_C_endpoint'] else None,
  'checks':{k:r.get(k,{}).get('status') for k in ['drawing','native','structure','name_bound','pin_fidelity','ports']}})
bundle=MUT/'missing_formal_bundle';shutil.copytree(OUT/'native'/'bundle',bundle)
sch=next(bundle.glob('*.sch'));lines=sch.read_text().splitlines()
hits=[i for i,line in enumerate(lines) if '{devices/iopin.sym}' in line and 'lab=vout ' in line];assert len(hits)==1
lines[hits[0]]=lines[hits[0]].replace('{devices/iopin.sym}','{devices/lab_pin.sym}');sch.write_text('\n'.join(lines)+'\n')
r=verify_native_bundle(source,bundle,source_deck=SOURCE.read_text(),top=source.name,
                      out_dir=MUT/'missing_formal',boundary_drawing=DRAWING)
results.append({'mutation':'missing_formal','rejected':not required_structural_checks_passed(r),
 'checks':{k:r.get(k,{}).get('status') for k in ['native','structure','name_bound','pin_fidelity','ports']}})
payload={'original_drawio_sha256':sha256(original).hexdigest(),'results':results,
 'all_rejected':all(q['rejected'] for q in results),'actual_final_bytes_unchanged':DRAWING.read_bytes()==original,
 'source_sha256':sha256(SOURCE.read_bytes()).hexdigest(),'reported_actual_reviewer_model':None,
 'review_independence':'same-family','acceptance_status':'provisional'}
(MUT/'SUMMARY.json').write_text(json.dumps(payload,indent=2)+'\n');print(json.dumps(payload,indent=2))
assert payload['all_rejected'] and payload['actual_final_bytes_unchanged']
