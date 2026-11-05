from pathlib import Path
from copy import deepcopy
import datetime,hashlib,json,re,sys,xml.etree.ElementTree as ET

ROOT=Path('/workspace/Netlist2Schematic');OUT=Path(__file__).parent
ACTUAL=Path('/workspace/n2s-cloud/continuation/caption-A110-actual-01')
REVIEW=Path('/workspace/n2s-cloud/continuation/caption-independent-review-A110-01')
COMMON=Path('/workspace/n2s-cloud/continuation/root-common-freeze-A110-A111-01/COMMON_SOURCE_FILES.json')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
frozen=json.loads(COMMON.read_text())
before_changes=[f['path']for f in frozen if sha(f['path'])!=f['sha256']]
assert len(frozen)==485 and not before_changes
expected=json.loads((REVIEW/'EXPECTATIONS.json').read_text())
assert sha(REVIEW/'EXPECTATIONS.json')=='c244a29abd47cbc616dba402f42c4016469e2bd773d1c0fed02508e8457a9e8e'
parent=Path(expected['unique_parent']['path']);result=ACTUAL/'schematic.drawio'
assert sha(parent)==expected['unique_parent']['sha256']
old=ET.parse(parent).getroot();new=ET.parse(result).getroot();targets={'dev_M8','dev_M10'}

def words(text):
    return re.findall(r"'[^']*'|\"[^\"]*\"|\S+",re.sub(r'<br\s*/?>',' ',text))

def xml_diff(a,b,owner=None,path=''):
    if a.tag!=b.tag or len(a)!=len(b) or a.text!=b.text or a.tail!=b.tail:
        raise AssertionError('XML shape/text changed outside attribute allowlist '+path)
    owner=a.get('id')or owner;changes=[]
    for key in set(a.attrib)|set(b.attrib):
        av,bv=a.get(key),b.get(key)
        if av==bv:continue
        permitted=(owner in targets and ((a.tag=='object'and key in ('label','n2s_label_dx','n2s_label_dy'))or
                   (a.tag=='mxPoint'and a.get('as')==b.get('as')=='offset'and key in ('x','y'))))
        if not permitted:raise AssertionError('forbidden XML change '+path+' '+key)
        if key=='label':assert words(av)==words(bv),(owner,av,bv)
        else:assert bv is not None and float(bv)==round(float(bv),3)
        changes.append({'owner':owner,'element':a.tag,'attribute':key,'before':av,'after':bv})
    for i,(x,y)in enumerate(zip(a,b,strict=True)):changes+=xml_diff(x,y,owner,path+'/'+a.tag+':'+str(i))
    return changes

diff=xml_diff(old,new);assert {c['owner']for c in diff}==targets and len(diff)==10
# Read-only negative probes of the allowlist, without writing a derivative.
negative=[]
for name,change in [('source_value',lambda t:t.find(".//object[@id='dev_M8']").set('n2s_p_wr','900n')),
                    ('font_size',lambda t:t.find(".//object[@id='dev_M10']/mxCell").set('style',t.find(".//object[@id='dev_M10']/mxCell").get('style')+'fontSize=9;')),
                    ('body_position',lambda t:t.find(".//object[@id='dev_M8']/mxCell/mxGeometry").set('x','1241'))]:
    mutant=deepcopy(new);change(mutant)
    try:xml_diff(old,mutant)
    except AssertionError:negative.append({'mutation':name,'rejected':True})
    else:raise AssertionError('allowlist accepted '+name)

def source_cards(text,paren=False):
    records={}
    for raw in text.splitlines():
        if not raw.startswith('M'):continue
        line=re.sub(r'[()]',' ',raw)if paren else raw
        ts=line.split();name=ts[0]
        assert name not in records
        attrs={}
        for token in ts[6:]:
            k,v=token.split('=',1);assert k not in attrs;attrs[k]=v
        records[name]={'nodes':ts[1:5],'model':ts[5],'parameters':attrs,'raw':raw}
    return records

source_path=ACTUAL/'native/source_dut.sp';native_path=ACTUAL/'native/xschem_actual.sp'
published=ROOT/'results/align_review_20261104/cases/cdb_lfa_comparator_not_clocked/source/normalized.sp'
assert sha(source_path)==sha(published)
source=source_cards(source_path.read_text(),True);native=source_cards(native_path.read_text())
assert len(source)==len(native)==22 and set(source)==set(native)
for name in source:
    assert source[name]['nodes']==native[name]['nodes'],name
    assert source[name]['model']==native[name]['model'],name
    assert source[name]['parameters']==native[name]['parameters'],name
assert not re.search(r'^\s*\.subckt\b',source_path.read_text(),re.I|re.M)
header=next(line.split()for line in native_path.read_text().splitlines()if line.lower().startswith('.subckt'))
assert header[2:]==['Vn','Von','Vop','Vout','Vp']
report=json.loads((ACTUAL/'native/report.json').read_text());physical=report['native_artifact']
assert physical['status']=='passed' and physical['count']==22 and physical['context_cells']==0
assert physical['schematic_sha256']==sha(physical['schematic']) and physical['actual_native_sha256']==sha(native_path)
native_symbols={}
for line in Path(physical['schematic']).read_text().splitlines():
    match=re.match(r'^C \{([^}]+)\} \S+ \S+ \S+ \S+ \{(.*)\}$',line)
    if not match or not re.search(r'(?:^|\s)name=M\d+(?:\s|$)',match[2]):continue
    name=re.search(r'(?:^|\s)name=(M\d+)(?:\s|$)',match[2])[1]
    assert name not in native_symbols
    native_symbols[name]={'symbol':match[1],'properties':match[2]}
assert set(native_symbols)==set(source)
for inst in physical['instances']:
    name=inst['name'];assert name in source and inst['actual_nodes']==source[name]['nodes']
    assert inst['actual_letter']=='M' and inst['physical_pins']==['d','g','s','b']
    assert inst['terminal_order']==['d','g','s','b']
    assert inst['symbol_sha256']==sha(inst['symbol_path'])
    assert native_symbols[name]['symbol']==inst['symbol']
    assert '@pinlist'in inst['effective_format']
    assert Path(inst['symbol']).name==source[name]['model']+'4.sym'
assert report['ports']['status']=='not_declared'and report['ports']['expected']is None
assert report['inferred_native_boundary']['status']=='passed'and report['inferred_native_boundary']['actual']==header[2:]

# Fresh checks read the exact final saved file. None invokes a native process.
from n2s.align_inputs import load_prepared
from n2s.drawio import read_drawio
from n2s.pipeline import evaluate
from n2s.config import profile
from n2s.reverify import reverify
from n2s.metrics import readability
from verify_align_ngspice import required_structural_checks_passed
meta=json.loads((published.parent/'prepared_metadata.original.json').read_text());meta['normalized_path']=str(published)
c=load_prepared(meta);assert len(c.devices)==22 and sum(len(d.pins)for d in c.devices)==88
assert c.interface.source=='inferred'and not c.interface.ports and not c.ports
before=read_drawio(parent.read_text(),scene=True);after=read_drawio(result.read_text(),scene=True)
assert set(before.insts)==set(after.insts)and before.wires==after.wires and before.dots==after.dots
for name,inst in before.insts.items():
    newinst=after.insts[name]
    assert inst.bbox()==newinst.bbox()and inst.sym.pins==newinst.sym.pins
    allowed_offsets={'n2s_label_dx','n2s_label_dy'}if name in targets else set()
    assert {k:v for k,v in inst.attrs.items()if k not in allowed_offsets}=={k:v for k,v in newinst.attrs.items()if k not in allowed_offsets}
    assert inst.pin_map==newinst.pin_map
    assert {p:inst.pin_xy(p)for p in inst.sym.pins}=={p:newinst.pin_xy(p)for p in newinst.sym.pins}
    if name not in targets:assert inst==newinst,name
    else:assert words(inst.label)==words(newinst.label)
typed=[i for i in after.insts.values()if i.role=='port']
assert len(typed)==5 and sorted(i.net or i.label for i in typed)==header[2:]
rv=reverify(str(result),source=c);ev=evaluate(c,after,via_drawio=False,cfg=profile('r3'))
assert rv.verified and ev['verified']and not rv.issues
assert ev['visual_severe']==ev['visual_warnings']==0 and ev['visible_full']
assert required_structural_checks_passed(report)
assert report['pin_fidelity']['devices_compared']==22 and report['pin_fidelity']['pins_compared']==88
assert report['pin_fidelity']['attributes_status']=='passed'
annotation_count=sum(e.get('n2s_annot')=='net'for e in new.iter())
annotation_lint=rv.lint.get('net_annotations',{})
assert annotation_lint.get('n',0)==annotation_lint.get('checked',0)==annotation_count
annotation_evidence={'actual_typed_annotations':annotation_count,'checked':annotation_lint.get('checked',0),
                     'status':'checked'if annotation_count else'none_present; ordinary netlabel guards remain active'}
rd=readability(after);assert rd['crossings']==22
after_changes=[f['path']for f in frozen if sha(f['path'])!=f['sha256']];assert not after_changes
r={'verdict':'PASS_actual_XML_source_and_existing_native_evidence','review_independence':'same-family','acceptance_status':'provisional',
   'reviewed_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
   'artifact':str(result),'artifact_sha256':sha(result),'parent_sha256':sha(parent),
   'expected_freeze_sha256':sha(REVIEW/'EXPECTATIONS.json'),'common_source_manifest_sha256':sha(COMMON),
   'common_source_files':len(frozen),'source_hash_changes_before':before_changes,'source_hash_changes_after':after_changes,
   'exact_allowed_XML_changes':diff,'allowlist_negative_controls':negative,
   'body_pin_wire_dot_port_model_attribute_and_nontarget_text_unchanged':True,
   'source_and_raw_native_devices':22,'source_and_raw_native_ordered_roles':88,'raw_card_parameters_all_equal':True,
   'native_schematic_physical_devices':len(native_symbols),'native_schematic_sha256':sha(physical['schematic']),
   'native_raw_sha256':sha(native_path),'source_interface':'NOT_DECLARED','observed_typed_boundary':header[2:],
   'fresh_actual_reverify':rv.verified,'fresh_actual_evaluate':{k:ev.get(k)for k in ('verified','visible_full','visual_severe','visual_warnings')},
   'annotation_lint':annotation_evidence,'actual_crossings':rd['crossings'],
   'new_native_invocations':0,'new_solve_or_routing_calls':0,'new_delivered_derivatives':0,
   'audit_correction':'Initial comparison included permitted target label-offset fields in generic attrs equality; corrected for those two targets only. Second script assumed a net_annotations lint entry despite actual XML containing zero typed annotations; now explicitly compares actual count with checked count (0/0) while retaining ordinary netlabel checks. Original script failures retained in review.log and review-02.log.',
   'pixel_review':'owned separately by Astra; this is XML/source/native review only',
   'limits':'Original A10522 crossings and source model limitations retained; no numerical or full-layout pass claimed.'}
(OUT/'ACTUAL_SOURCE_NATIVE_REVIEW.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps({k:r[k]for k in ('verdict','artifact_sha256','common_source_files','source_and_raw_native_devices','source_and_raw_native_ordered_roles','observed_typed_boundary','fresh_actual_reverify','annotation_lint','new_native_invocations')},indent=2))
