"""Read already-created saved/native mutation artifacts; no evaluator or native tool."""
import base64,hashlib,json,re,zlib,urllib.parse
from fractions import Fraction as Q
from pathlib import Path
import xml.etree.ElementTree as ET
HERE=Path(__file__).resolve().parent

def physical(path):
 root=ET.fromstring(path.read_text());out={}
 for w in root.iter('object'):
  if w.get('n2s_role')!='device':continue
  c=w.find('mxCell');g=c.find('mxGeometry');assert c.get('parent')=='1'
  x,y,width,height=[Q(g.get(k)) for k in ('x','y','width','height')];style=dict(s.split('=',1) for s in c.get('style').split(';') if '=' in s)
  data=re.search(r'shape=stencil\(([^)]*)\)',c.get('style'))[1];shape=ET.fromstring(urllib.parse.unquote(zlib.decompress(base64.b64decode(data),-15).decode()))
  pins={}
  for p in shape.findall('connections/constraint'):
   px,py=Q(p.get('x'))*width,Q(p.get('y'))*height
   pins[p.get('name')]=(x+(width-px if style.get('flipH')=='1' else px),y+(height-py if style.get('flipV')=='1' else py))
  out[w.get('n2s_name')]={'pins':pins,'body':(x,y,x+width,y+height),'shape':shape.get('name'),'attrs':dict(w.attrib)}
 return out
rows=[]
for kind,cid,ref in [('ota','cdb_tb_single_ended_ota_testbench_2s_ota','m4'),('dual','a108_exposed_dual','M406')]:
 run=Path('/workspace/n2s-cloud/continuation/layout-A114-'+kind+'-pilot-01');case=run/'output'/cid
 for c in json.loads((case/'candidates.json').read_text()):
  before=physical(case/c['accepted_file']);branch=run/'native_matrix'/f"candidate_{c['idx']:03d}"
  mirror=physical(branch/'whole_scene_reflection/mutant.drawio');bulk=physical(branch/'bulk_disconnect/mutant.drawio')
  constants={before[n]['body'][0]+mirror[n]['body'][2] for n in before};assert len(constants)==1
  assert all(before[n]['body'][1:4:2]==mirror[n]['body'][1:4:2] for n in before)
  for n in before:
   for role,point in before[n]['pins'].items():assert mirror[n]['pins'][role]==(next(iter(constants))-point[0],point[1])
  assert {k:bulk[ref]['pins'][k] for k in ('d','g','s')}=={k:before[ref]['pins'][k] for k in ('d','g','s')}
  assert 'b' in bulk[ref]['pins'];assert before[ref]['shape'].endswith(('3','_lt3')) and bulk[ref]['shape'].endswith('4')
  for category in ('gate_disconnect','changed_model','changed_width'):
   changed=physical(branch/category/'mutant.drawio')
   assert all(changed[n]['pins']==before[n]['pins'] for n in before)
  model=physical(branch/'changed_model/mutant.drawio')[ref]['attrs'];width=physical(branch/'changed_width/mutant.drawio')[ref]['attrs']
  assert model['n2s_model']=='A114_WRONG_MODEL';assert width['n2s_p_w']=='123.456u' and width['n2s_v_w']=='0.000123456' and 'n2s_x_w' not in width
  posfile=next((branch/'positive/bundle').glob('*.sch'));mutfile=next((branch/'missing_formal/bundle').glob('*.sch'))
  old=posfile.read_text().splitlines();new=mutfile.read_text().splitlines();assert len(old)==len(new)
  diffs=[(a,b) for a,b in zip(old,new) if a!=b];assert len(diffs)==1 and 'lab=vout' in diffs[0][0] and diffs[0][0].replace('{devices/iopin.sym}','{devices/lab_pin.sym}')==diffs[0][1]
  rows.append({'case':kind,'candidate':c['idx'],'mirror_constant':str(next(iter(constants))),'reflection_all_device_pins':True,'bulk_dgs_unchanged':True,'bulk_shape_before':before[ref]['shape'],'bulk_shape_after':bulk[ref]['shape'],'model_width_geometry_unchanged':True,'formal_unique_actual_line_change':list(diffs[0]),'all_checks':'passed'})
print(json.dumps(rows,indent=2));(HERE/'MUTATION_EFFECTS.json').write_text(json.dumps(rows,indent=2))
