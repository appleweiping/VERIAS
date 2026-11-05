from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET
from n2s.align_inputs import load_prepared,registry_for
from n2s.drawio import decode_diagrams,cell_index
from verify_align_ngspice import verify_saved_drawing,verify_native_bundle,required_structural_checks_passed

BASE=Path(__file__).resolve().parent/'a107_actual_replay'
OUT=BASE/'electrical_mutations';OUT.mkdir(exist_ok=False)
PILOT=Path('/workspace/n2s-cloud/continuation/layout-A105-pilot-01/output/cdb_lfa_comparator_not_clocked')
DRAWING=Path('/workspace/n2s-cloud/continuation/caption-executor-A107-artifact-01/schematic.drawio')
original=DRAWING.read_bytes()
meta=json.loads((PILOT/'record.json').read_text())['source_preparation'];source=load_prepared(meta)
deck=Path(meta['normalized_path']).read_text();registry=registry_for(meta)
_,model=decode_diagrams(original.decode())[0]
results=[]
for name in ['value','model','physical_pin']:
 root=deepcopy(model);idx=cell_index(root)
 if name=='value':
  h,_=idx['dev_M12'];h.set('n2s_p_wr','1.2u');h.set('n2s_v_wr','0.0000012')
 elif name=='model':
  h,_=idx['dev_M12'];h.set('n2s_model','wrong_model')
 else:
  _,cell=idx['dev_M16'];cell.set('style',cell.get('style')+'flipV=1;')
 path=OUT/(name+'.drawio');path.write_text(ET.tostring(root,encoding='unicode'))
 r=verify_saved_drawing(source,path,source_deck=deck,top=source.name,out_dir=OUT/name,registry=registry)
 results.append({'mutation':name,'rejected':not required_structural_checks_passed(r),
                  'checks':{k:r.get(k,{}).get('status') for k in ['drawing','structure','name_bound','ports','pin_fidelity']}})
bundle=OUT/'typed_port_bundle';shutil.copytree(BASE/'native'/'bundle',bundle)
sch=next(bundle.glob('*.sch'));lines=sch.read_text().splitlines()
hits=[i for i,s in enumerate(lines) if '{devices/iopin.sym}' in s and 'lab=Vout ' in s];assert len(hits)==1
lines[hits[0]]=lines[hits[0]].replace('{devices/iopin.sym}','{devices/lab_pin.sym}')
sch.write_text('\n'.join(lines)+'\n')
r=verify_native_bundle(source,bundle,source_deck=deck,top=source.name,out_dir=OUT/'typed_port',
                       boundary_drawing=DRAWING,registry=registry)
results.append({'mutation':'typed_port','rejected':not required_structural_checks_passed(r),
 'checks':{k:r.get(k,{}).get('status') for k in ['structure','name_bound','ports','pin_fidelity','inferred_native_boundary']}})
payload={'derivative_sha256':sha256(original).hexdigest(),'results':results,'all_rejected':all(r['rejected'] for r in results),
 'derivative_unchanged':DRAWING.read_bytes()==original,'reported_actual_reviewer_model':None,
 'review_independence':'same-family','acceptance_status':'provisional'}
(OUT/'SUMMARY.json').write_text(json.dumps(payload,indent=2)+'\n');print(json.dumps(payload,indent=2))
assert payload['all_rejected'] and payload['derivative_unchanged']
