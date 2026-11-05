from pathlib import Path
import hashlib,json,xml.etree.ElementTree as ET,re,datetime
from PIL import Image
O=Path('/workspace/n2s-cloud/continuation/astra-A110-actual-review-01')
P=Path('/workspace/n2s-cloud/continuation/caption-A110-actual-01')
parent=Path('/workspace/n2s-cloud/continuation/layout-A105-pilot-01/output/cdb_lfa_comparator_not_clocked/schematic.drawio')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
a,b=ET.parse(parent).getroot(),ET.parse(P/'schematic.drawio').getroot()
assert sha(parent)=='4b9ff54b90f2c39cc164ecf14f536a0d39581ed77b5601fe21d1e16d0ce9d3bf'
assert sha(P/'schematic.drawio')=='bfb702a6a48e835511bdae902200272d8fe5a36d4262b8df347e43eeecc935d6'
def canon(e):return (e.tag,tuple(sorted(e.attrib.items())),(e.text or '').strip(),tuple(canon(c) for c in e))
def tokens(e):
 text=e.attrib['label']
 text=re.sub(r'%([^%]+)%',lambda m:e.attrib[m[1]],text)
 return re.sub(r'<br\s*/?>',' ',text).split()
changes=[]
for name in ['dev_M8','dev_M10']:
 x=next(e for e in a.iter() if e.get('id')==name);y=next(e for e in b.iter() if e.get('id')==name)
 row={'cell':name,'tokens_before':tokens(x),'tokens_after':tokens(y),'object_changes':{k:[x.get(k),y.get(k)] for k in set(x.attrib)|set(y.attrib) if x.get(k)!=y.get(k)}}
 assert row['tokens_before']==row['tokens_after']
 assert set(row['object_changes'])<=set(['label','n2s_label_dx','n2s_label_dy'])
 row['body_before']=x.find('./mxCell/mxGeometry').attrib.copy();row['body_after']=y.find('./mxCell/mxGeometry').attrib.copy();assert row['body_before']==row['body_after']
 for e in [x,y]:
  for k in ['label','n2s_label_dx','n2s_label_dy']:e.attrib.pop(k,None)
  for pt in e.findall('./mxCell/mxGeometry/mxPoint'):
   if pt.get('as')=='offset':
    if e is x:row['offset_before']=pt.attrib.copy()
    else:row['offset_after']=pt.attrib.copy()
    pt.attrib.pop('x',None);pt.attrib.pop('y',None)
 changes.append(row)
assert canon(a)==canon(b),'Nonallowlisted semantic XML change'
# Direct pixel evidence: every non-white antialias pixel counts as ink.
# These strips were chosen by inspecting the saved rasters, not solving a layout.
strips=[]
for name,kind,box,axis,white in [
 ('M8','native',(73,98,130,122),'rows',[108,111,112]),
 ('M8','enlarged',(292,395,520,488),'rows',list(range(430,436))+list(range(444,454))),
 ('M10','native',(89,33,94,58),'cols',[91]),
 ('M10','enlarged',(356,132,375,232),'cols',list(range(364,370)))]:
 path=P/f'dev_{name}_{kind}.png'; im=Image.open(path).convert('RGB'); x0,y0,x1,y1=box
 counts=[]
 for i in (range(y0,y1) if axis=='rows' else range(x0,x1)):
  px=[im.getpixel((x,i)) for x in range(x0,x1)] if axis=='rows' else [im.getpixel((i,y)) for y in range(y0,y1)]
  counts.append({'coordinate':i,'nonwhite':sum(p!=(255,255,255) for p in px)})
 assert all(next(r['nonwhite'] for r in counts if r['coordinate']==i)==0 for i in white)
 strips.append({'file':str(path),'sha256':sha(path),'image_size':list(im.size),'box_half_open':box,'axis':axis,'white_lines_verified':white,'counts':counts})
freeze=Path('/workspace/n2s-cloud/continuation/root-common-freeze-A110-A111-01/COMMON_SOURCE_FILES.json');fr=json.loads(freeze.read_text());bad=[item['path'] for item in fr if sha(Path(item['path']))!=item['sha256']];assert not bad
native=json.loads((P/'native/report.json').read_text()); npath=Path(native['native']['netlist']);assert sha(npath)==native['native_artifact']['actual_native_sha256']
report={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'method':'Independent XML parser + exact literal token expansion + direct saved PNG nonwhite pixel strips; no N2S producer/ink-helper imports, no rendering or layout generation. Existing native report inspected, not rerun.','parent':{'path':str(parent),'sha256':sha(parent)},'actual':{'path':str(P/'schematic.drawio'),'sha256':sha(P/'schematic.drawio')},'xml_allowlist_pass':True,'entire_other_semantic_xml_identical':True,'changes':changes,'pixel_strips':strips,'source_freeze':{'path':str(freeze),'sha256':sha(freeze),'files_checked':len(fr),'mismatches':bad},'native_existing_evidence':{'report_sha256':sha(P/'native/report.json'),'native_sha256':sha(npath),'structure':native['structure'],'pin_fidelity':native['pin_fidelity'],'ports':native['ports'],'inferred_native_boundary':native['inferred_native_boundary'],'simulation':native['simulation']}}
(O/'DIRECT_PROOF.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'xml_pass':True,'changed_cells':[x['cell'] for x in changes],'source_files_unchanged':len(fr),'native_hash':sha(npath),'proof_sha256':sha(O/'DIRECT_PROOF.json')},indent=2))
