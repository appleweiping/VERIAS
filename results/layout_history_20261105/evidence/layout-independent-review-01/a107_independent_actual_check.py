from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from n2s.align_inputs import load_prepared,registry_for
from n2s.drawio import decode_diagrams,cell_index,read_drawio
from n2s.display import check_lines,scene_from_drawio,visual_diagnostics,text_box
from n2s.config import profile
from n2s.pipeline import evaluate
from n2s.reverify import reverify
from verify_align_ngspice import verify_saved_drawing,required_structural_checks_passed

OUT=Path(__file__).resolve().parent/'a107_actual_replay'
OUT.mkdir(exist_ok=False)
ROOT=Path('/workspace/n2s-cloud/continuation')
PILOT=ROOT/'layout-A105-pilot-01/output/cdb_lfa_comparator_not_clocked'
PARENT=PILOT/'schematic.drawio'
FINAL=ROOT/'caption-executor-A107-artifact-01/schematic.drawio'
before=PARENT.read_bytes();after=FINAL.read_bytes()
assert sha256(before).hexdigest()=='4b9ff54b90f2c39cc164ecf14f536a0d39581ed77b5601fe21d1e16d0ce9d3bf'
assert sha256(after).hexdigest()=='1d59da39ef36553c0387474c6c12a3742e222391430d5cf635e6f6e55142df17'
_,oldroot=decode_diagrams(before.decode())[0]
_,newroot=decode_diagrams(after.decode())[0]
normalized=deepcopy(newroot)
oldidx,newidx,normidx=[cell_index(x) for x in (oldroot,newroot,normalized)]
assert list(oldidx)==list(newidx)
changes=[]
for key in oldidx:
    oh,oc=oldidx[key];nh,nc=newidx[key];zh,zc=normidx[key]
    if ET.tostring(oh)==ET.tostring(nh): continue
    assert key in ['dev_M8','dev_M10'],key
    attr_changes={a:[oh.get(a),nh.get(a)] for a in set(oh.attrib)|set(nh.attrib) if oh.get(a)!=nh.get(a)}
    assert set(attr_changes)<= {'n2s_label_dx','n2s_label_dy'}
    for a in attr_changes:
        if a in oh.attrib:zh.set(a,oh.get(a))
        else:zh.attrib.pop(a,None)
    oldoffset=oc.find('mxGeometry/mxPoint[@as="offset"]')
    newoffset=nc.find('mxGeometry/mxPoint[@as="offset"]')
    normalized_offset=zc.find('mxGeometry/mxPoint[@as="offset"]')
    offset_changes={a:[oldoffset.get(a),newoffset.get(a)] for a in set(oldoffset.attrib)|set(newoffset.attrib)
                    if oldoffset.get(a)!=newoffset.get(a)}
    assert set(offset_changes)<= {'x','y'}
    normalized_offset.attrib.clear();normalized_offset.attrib.update(oldoffset.attrib)
    changes.append({'cell':key,'offset_attributes':attr_changes,'actual_writer_offset':offset_changes})
assert {x['cell'] for x in changes}=={'dev_M8','dev_M10'}
offset_only=ET.tostring(normalized)==ET.tostring(oldroot)
assert offset_only,'Every other XML node/attribute/string/context/geometry must be exact.'
meta=json.loads((PILOT/'record.json').read_text())['source_preparation'];source=load_prepared(meta)
sch=read_drawio(after.decode(),scene=True)
ev=evaluate(source,sch,via_drawio=False,cfg=profile('r3'))
rv=reverify(after.decode(),source=source)
cs=check_lines(scene_from_drawio(after.decode()));diag=visual_diagnostics(cs)
native=verify_saved_drawing(source,FINAL,source_deck=Path(meta['normalized_path']).read_text(),top=source.name,
                           out_dir=OUT/'native',registry=registry_for(meta))

# An actual offset edit entering the owner body must still fail visible checking.
bad=deepcopy(newroot);bh,bc=cell_index(bad)['dev_M8']
bh.set('n2s_label_dx','42')
bc.find('mxGeometry/mxPoint[@as="offset"]').set('x','42')
badpath=OUT/'colliding_caption_offset.drawio';badpath.write_text(ET.tostring(bad,encoding='unicode'))
badsch=read_drawio(badpath.read_text(),scene=True)
badev=evaluate(source,badsch,via_drawio=False,cfg=profile('r3'))
badrv=reverify(badpath.read_text(),source=source)
badchecks=visual_diagnostics(check_lines(scene_from_drawio(badpath.read_text())))
assert not badev['visible_full'] and badchecks['visual_severe']>0
payload={'parent_sha256':sha256(before).hexdigest(),'derivative_sha256':sha256(after).hexdigest(),
 'exact_xml_change_is_only_two_device_offsets':offset_only,'changes':changes,
 'saved_reverified':rv.verified,'saved_issues':[{'code':x.code,'detail':x.detail} for x in rv.issues],
 'saved_certificate_verified':ev['verified'],'saved_visible_full':ev['visible_full'],'scene':diag,
 'native_required_passed':required_structural_checks_passed(native),
 'native_summary':{k:native.get(k,{}).get('status') for k in ['native','native_artifact','structure','name_bound','ports','pin_fidelity','inferred_native_boundary']},
 'native_pin_fidelity':native.get('pin_fidelity'),
 'caption_collision_control':{'visible_full':badev['visible_full'],'scene':badchecks,'issues':[{'code':x.code,'detail':x.detail} for x in badrv.issues]},
 'parent_bytes_unchanged':PARENT.read_bytes()==before,'derivative_bytes_unchanged':FINAL.read_bytes()==after,
 'pixel_verdict':'failed','pixel_findings':['Actual M8 attribute ink touches owner vertical source/channel stroke at x1240.','Actual M10 attribute ink touches owner vertical source/channel stroke at x1400.'],
 'images_opened':['dev_M8_native.png','dev_M8_enlarged.png','dev_M10_native.png','dev_M10_enlarged.png','schematic_review.png'],
 'reported_actual_reviewer_model':None,'review_independence':'same-family','acceptance_status':'provisional',
 'adoption':'Do not adopt; automatic box-scene and native passes do not clear observed ink contact.'}
(OUT/'REVIEW.json').write_text(json.dumps(payload,indent=2,default=str)+'\n')
print(json.dumps({k:v for k,v in payload.items() if k not in ['native_pin_fidelity','caption_collision_control']},indent=2,default=str))
assert payload['native_required_passed'] and payload['parent_bytes_unchanged'] and payload['derivative_bytes_unchanged']
