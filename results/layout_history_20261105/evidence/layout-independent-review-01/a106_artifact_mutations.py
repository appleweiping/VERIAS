from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

from n2s.align_inputs import load_prepared, registry_for
from n2s.drawio import decode_diagrams, cell_index
from verify_align_ngspice import verify_saved_drawing, verify_native_bundle, required_structural_checks_passed

OUT = Path(__file__).resolve().parent / 'a106_real_mutations'
OUT.mkdir(exist_ok=False)
PILOT = Path('/workspace/n2s-cloud/continuation/layout-executor-A106-pilot-01/output/cdb_tb_single_ended_ota_testbench_2s_ota')
DRAWING = PILOT / 'schematic.drawio'
meta = json.loads((PILOT / 'record.json').read_text())['source_preparation']
c = load_prepared(meta)
deck = Path(meta['normalized_path']).read_text()
original = DRAWING.read_bytes()
_, model = decode_diagrams(original.decode())[0]

def check(drawing, directory):
    return verify_saved_drawing(c, drawing, source_deck=deck, top=c.name, out_dir=directory,
                                registry=registry_for(meta))

def brief(report):
    return {k: report.get(k, {}).get('status') for k in ['drawing','native','native_artifact',
             'legacy_graph','structure','name_bound','ports','pin_fidelity','inferred_native_boundary']}

positive = check(DRAWING, OUT/'positive')
results = [{'name':'unchanged_positive','expected':True,'actual':required_structural_checks_passed(positive),
             'checks':brief(positive)}]
for name in ['wrong_physical_gain_gate','wrong_physical_RC_endpoint','changed_parameter','changed_model']:
    root = deepcopy(model)
    idx = cell_index(root)
    if name.startswith('wrong_physical'):
        wanted = 'net3' if name.endswith('gain_gate') else 'net2'
        rt = root.find('root')
        found = None
        for edge in rt:
            if edge.tag != 'mxCell' or f'n2snet={wanted};' not in edge.get('style',''):
                continue
            pts = [(float(x.get('x',0)),float(x.get('y',0))) for x in edge.findall('.//mxPoint')]
            if wanted=='net2' or (560,110) in pts:
                found=edge
                break
        assert found is not None
        geom=found.find('mxGeometry')
        for child in list(geom): geom.remove(child)
        if wanted=='net3':
            coords=[(170,110),(170,40),(530,40),(530,110),(560,110)]
            found.set('style',found.get('style').replace('n2snet=net3;','n2snet=net1;'))
        else:
            # Replace the actual R0.p-to-C0.n connection by R0.p-to-Vout.
            coords=[(570,470),(570,500),(650,500),(650,470)]
            found.set('style',found.get('style').replace('n2snet=net2;','n2snet=vout;'))
        ET.SubElement(geom,'mxPoint',{'x':str(coords[0][0]),'y':str(coords[0][1]),'as':'sourcePoint'})
        ET.SubElement(geom,'mxPoint',{'x':str(coords[-1][0]),'y':str(coords[-1][1]),'as':'targetPoint'})
        arr=ET.SubElement(geom,'Array',{'as':'points'})
        for x,y in coords[1:-1]: ET.SubElement(arr,'mxPoint',{'x':str(x),'y':str(y)})
    elif name=='changed_parameter':
        holder,_=idx['dev_r0'];holder.set('n2s_p_value','3k');holder.set('n2s_v_value','3000')
        holder.attrib.pop('n2s_x_value',None)
    else:
        holder,_=idx['dev_m7'];holder.set('n2s_model','wrong_model')
    path=OUT/(name+'.drawio');path.write_text(ET.tostring(root,encoding='unicode'))
    report=check(path,OUT/name)
    results.append({'name':name,'expected':False,'actual':required_structural_checks_passed(report),
                    'checks':brief(report),'sha256':sha256(path.read_bytes()).hexdigest()})
bundle=OUT/'missing_formal_bundle'
shutil.copytree(OUT/'positive'/'bundle',bundle)
sch=next(bundle.glob('*.sch'));lines=sch.read_text().splitlines()
hits=[i for i,line in enumerate(lines) if '{devices/iopin.sym}' in line and 'lab=vout ' in line]
assert len(hits)==1
lines[hits[0]]=lines[hits[0]].replace('{devices/iopin.sym}','{devices/lab_pin.sym}')
sch.write_text('\n'.join(lines)+'\n')
report=verify_native_bundle(c,bundle,source_deck=deck,top=c.name,out_dir=OUT/'missing_formal',
                           boundary_drawing=DRAWING,registry=registry_for(meta))
results.append({'name':'missing_native_formal','expected':False,
                'actual':required_structural_checks_passed(report),'checks':brief(report)})
payload={'original_drawing':str(DRAWING),'original_sha256':sha256(original).hexdigest(),
         'original_bytes_unchanged':DRAWING.read_bytes()==original,'results':results,
         'all_expected':all(x['actual']==x['expected'] for x in results),
         'reported_actual_reviewer_model':None,'review_independence':'same-family','acceptance_status':'provisional'}
(OUT/'SUMMARY.json').write_text(json.dumps(payload,indent=2)+'\n')
print(json.dumps(payload,indent=2))
assert payload['all_expected'] and payload['original_bytes_unchanged']
