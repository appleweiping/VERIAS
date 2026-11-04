"""Source-bound charge-pump MIM/HVT context and exact model-only native passives."""
from copy import deepcopy
import json
from pathlib import Path
import pytest
from n2s.align_inputs import (CHARGE_PUMP_DESCRIPTOR, CHARGE_PUMP_SUPPLEMENT,
    InputPreparationError, align_registry, load_prepared, prepare_all,
    prepare_charge_pump_supplement, registry_for, source_parse_context)
from n2s.netlist import parse_netlist

ROOT=Path(__file__).resolve().parents[2]
PAIRS=ROOT/'data/align_pairs'


@pytest.fixture(scope='module')
def supplement(tmp_path_factory):
    return prepare_charge_pump_supplement(PAIRS,tmp_path_factory.mktemp('charge-prepared'))


def test_strict_source_contract_and_registry_remain_unchanged(tmp_path,supplement):
    m=prepare_all(PAIRS,tmp_path/'strict')
    assert m['summary']=={'parsed':47,'blocked':8} and not m['unexpected_failures']
    assert next(r for r in m['pairs'] if r['id']=='cdb_pm_charge_pump')['input_status']=='blocked'
    assert supplement['pairs'][0]['strict_source_input_status']=='blocked'
    for model in ['mimcap','pch_hvt','nch_hvt']:assert align_registry(model) is None


def test_full_source_35_130_and_all_original_cap_keys_without_capacitance(supplement):
    m=supplement['pairs'][0];c=load_prepared(m)
    assert supplement['summary']=={'parsed':1} and m['preparation_profile']==CHARGE_PUMP_SUPPLEMENT
    assert len(c.devices)==35 and sum(len(d.pins) for d in c.devices)==130
    assert sum(d.kind in ('nmos','pmos') for d in c.devices)==30
    assert c.models=={} and not c.ports and not c.interface.aliases
    assert source_parse_context(m)=={'dialect':'spice','ground_aliases':False}
    assert 'GND' in c.nets() and '0' not in c.nets()
    assert not m['simulation_ready'] and m['simulation_status']=='not_simulatable'
    caps={d.name:d for d in c.devices if d.kind=='cap'}
    assert set(caps)=={'C0','C1','C3','C4','C5'}
    for name,d in caps.items():
        size='40u' if name=='C0' else '5u'
        assert d.letter=='C' and str(d.model)=='mimcap' and tuple(d.pins)==('p','n')
        assert d.params_raw=={'lt':size,'wt':size,'mimflag':'3','mf':'1','mismatchflag':'0'}
        assert 'value' not in d.params and 'm' not in d.params_raw
    byname={d.name:d for d in c.devices}
    assert byname['M4'].pins=={'d':'VCTL','g':'VPULSEU','s':'net27','b':'VDD'}
    assert byname['M9'].pins=={'d':'VCTL','g':'VPULSED','s':'net026','b':'GND'}
    assert str(byname['M4'].model)=='pch_hvt' and str(byname['M9'].model)=='nch_hvt'
    assert 'nf' not in byname['M6'].params_raw
    assert 'review_only_evidence' not in repr(c.meta)


@pytest.mark.parametrize('changed',['source','image','upstream','master','arity','roles','defaults','unrelated_case'])
def test_descriptor_cannot_expand_signature_or_authority(tmp_path,changed):
    d=json.loads(CHARGE_PUMP_DESCRIPTOR.read_text())
    if changed=='source':d['approved_sources']['cdb_pm_charge_pump']='0'*64
    elif changed=='image':d['authority_image']['sha256']='0'*64
    elif changed=='upstream':d['authority_files'][0]['sha256']='0'*64
    elif changed=='master':d['primitives'][0]['master']='other_cap'
    elif changed=='arity':d['primitives'][0]['arity']=3
    elif changed=='roles':d['primitives'][0]['ordered_roles']=['p','n','b']
    elif changed=='defaults':d['primitives'][0]['defaults']={'value':'1p'}
    else:d['approved_sources']['cdb_rf_lna']=d['approved_sources'].pop('cdb_pm_charge_pump')
    with pytest.raises(InputPreparationError,match='immutable'):
        prepare_charge_pump_supplement(PAIRS,tmp_path/'out',descriptor=d)


@pytest.mark.parametrize('changed',['case','normalized_flag','invented_c','lost_m6_omission'])
def test_actual_context_rejects_changed_case_or_source_interpretation(supplement,tmp_path,changed):
    m=deepcopy(supplement['pairs'][0])
    if changed=='case':m['id']='cdb_rf_lna'
    else:
        text=Path(m['normalized_path']).read_text()
        if changed=='normalized_flag':text=text.replace('mimflag=3','mimflag=2')
        elif changed=='invented_c':text=text.replace('mimcap lt=5u','mimcap value=1p lt=5u')
        else:text=text.replace('M6 (net058 VSTEPU net21 VDD) pmos l=60n w=200n m=1',
                               'M6 (net058 VSTEPU net21 VDD) pmos l=60n w=200n m=1 nf=1')
        path=tmp_path/'changed.sp';path.write_text(text);m['normalized_path']=str(path)
    with pytest.raises(InputPreparationError):registry_for(m)


@pytest.mark.parametrize('letter,kind,key',[('R','res','r'),('C','cap','c'),('L','ind','l')])
def test_model_only_rcl_uses_only_explicit_exact_two_terminal_signature(letter,kind,key):
    registry=lambda model:(kind,('p','n'),0) if model=='custom' else None
    c=parse_netlist(f'{letter}1 a b custom lt=5u wt=5u flag=0\n',title=False,profile='r3',registry=registry)
    d=c.devices[0]
    assert d.letter==letter and d.kind==kind and str(d.model)=='custom' and d.kind_source=='registry'
    assert d.params_raw=={'lt':'5u','wt':'5u','flag':'0'} and 'value' not in d.params


@pytest.mark.parametrize('signature',[None,('res',('p','n'),0),('cap',('p','n','b'),0),
                                       ('cap',('p','n','b'),1),('cap',('n','p'),0)])
def test_model_only_c_rejects_unknown_wrongkind_extra_or_wrong_order(signature):
    registry=lambda model:signature
    with pytest.raises(ValueError):
        parse_netlist('C1 a b custom lt=5u\n',title=False,profile='r3',registry=registry)


@pytest.mark.parametrize('registry',[None,False])
def test_model_only_c_does_not_enable_implicit_registry_fallback(registry):
    with pytest.raises(ValueError):
        parse_netlist('C1 a b mimcap lt=5u\n',title=False,profile='r3',registry=registry)


@pytest.mark.parametrize('text',[
    '.param custom=2p\nC1 a b custom\n',
    '.model custom C\nC1 a b custom\n',
    'C1 a b custom c=2p\n',
    'C1 a b 2p\n'])
def test_existing_value_model_parameter_precedence_stays_unchanged(text):
    def forbidden_lookup(model):raise AssertionError('Existing recognized grammar must not consult registry')
    parse_netlist(text,title=False,profile='r3',registry=forbidden_lookup)


@pytest.mark.parametrize('nodes',['a','a b c'])
def test_source_same_named_rf_multiterminal_or_missingterminal_is_not_admitted(supplement,nodes):
    registry=registry_for(supplement['pairs'][0])
    with pytest.raises(ValueError):
        parse_netlist(f'C1 ({nodes}) mimcap lt=5u wt=5u\n',title=False,profile='r3',
                       dialect='spectre_inst',registry=registry,ground_aliases=False)


# Actual artifact checks are appended only after the layout owner freezes the final saved document.
from copy import deepcopy
import os
import shutil
import re
import xml.etree.ElementTree as ET

ARTIFACT=ROOT/'tests/round7/fixtures/charge_pump_hierarchy.drawio'
NATIVE_AVAILABLE=bool(os.environ.get('N2S_XSCHEM') or shutil.which('xschem'))
native=pytest.mark.skipif(not NATIVE_AVAILABLE,reason='actual xschem required')


@pytest.fixture(scope='module')
def final_artifact(supplement,tmp_path_factory):
    if not NATIVE_AVAILABLE:pytest.skip('actual xschem required')
    from n2s.design_hierarchy import parse_design
    from n2s.hierarchy_render import (HierarchyBundle,HierarchyPage,extract_saved_hierarchy_pages,page_key)
    from n2s.eda.hierarchy_xschem import write_hierarchy_bundle
    from scripts.verify_align_ngspice import compare_pin_fidelity
    from scripts.verify_charge_pump_supplement import verify_charge_pump_artifact
    meta=supplement['pairs'][0]
    design=parse_design(Path(meta['normalized_path']).read_text(),meta['id'],top=None,title=False,
                        registry=registry_for(meta),**source_parse_context(meta))
    saved=extract_saved_hierarchy_pages(design,ARTIFACT.read_text());pages={}
    for path,(actual,scene) in saved.items():
        key=page_key(path);node=design.instances[path]
        pages[key]=HierarchyPage(key,path,node.cell,actual,scene,
                    {name:page_key(child) for name,child in design.view(path).visible_instances.items()}, {})
    out=tmp_path_factory.mktemp('charge-actual-positive')
    top,_=write_hierarchy_bundle(HierarchyBundle(design,pages),out/'native',saved_document=ARTIFACT,
                                  fidelity_checker=compare_pin_fidelity)
    report=verify_charge_pump_artifact(meta,ARTIFACT,out_dir=out/'check',native_top=top)
    assert report['status']=='passed',report
    return meta,design,top,report


@native
def test_actual_fivepages_35_130_all30bulk_ten_cap_contacts_and_native(final_artifact):
    _,_,_,report=final_artifact
    assert report['saved_hierarchy']['verified'] and report['saved_hierarchy']['visible_full']
    assert report['physical_inventory']['mos_bulk_endpoints']==30
    assert report['physical_inventory']['capacitor_endpoints']==10
    assert report['native']['pin_fidelity']['devices_compared']==35
    assert report['native']['pin_fidelity']['pins_compared']==130
    assert report['native']['source_interface']['status']=='not_declared'
    assert report['native']['inferred_native_boundary']['status']=='passed'
    assert report['simulation']['status']=='not_simulatable'


def _scene_document(edit):
    """Edit actual root geometry/attributes, preserving only actual page metadata/links."""
    from n2s.hierarchy_render import _read_page
    from n2s.drawio import to_drawio
    root=ET.fromstring(ARTIFACT.read_text());page=next(p for p in root.findall('diagram') if p.get('id')=='top')
    single=ET.Element('mxfile');single.append(deepcopy(page))
    scene=_read_page(ET.tostring(single,encoding='unicode'))
    original_links={o.get('n2s_name'):o.get('link') for o in page.iter('object') if o.get('link')}
    edit(scene)
    replacement=ET.fromstring(to_drawio(scene)).find('diagram')
    replacement.attrib.clear();replacement.attrib.update(page.attrib)
    for obj in replacement.iter('object'):
        if obj.get('n2s_name') in original_links:obj.set('link',original_links[obj.get('n2s_name')])
    index=list(root).index(page);root.remove(page);root.insert(index,replacement)
    return ET.tostring(root,encoding='unicode')


@native
def test_mutation_serializer_identity_preserves_actual_document_contract(final_artifact,tmp_path):
    from scripts.verify_charge_pump_supplement import verify_charge_pump_artifact
    meta,_,top,_=final_artifact;p=tmp_path/'identity.drawio';p.write_text(_scene_document(lambda s:None))
    report=verify_charge_pump_artifact(meta,p,out_dir=tmp_path/'check',native_top=top)
    assert report['status']=='passed',report


def _cap_mutation(scene,mutation):
    from n2s.extract import _on_segment,_near
    from n2s.schematic import NAME_ROLES
    target=next(i for i in scene.insts.values() if i.role=='device' and i.dev=='C3')
    if mutation in ['model_removed','model_changed']:
        value='' if mutation=='model_removed' else 'other_mimcap'
        target.attrs['n2s_model']=value
        target.label=target.label.replace('model=mimcap','') if mutation=='model_removed' else target.label.replace('mimcap',value)
    elif mutation=='invented_value':
        target.attrs['n2s_p_value']='1p';target.attrs['n2s_v_value']='1e-12';target.label+=' value=1p'
    elif mutation=='pin_swap':
        p,n=target.pin_xy('p'),target.pin_xy('n')
        if abs(p[1]-n[1])>abs(p[0]-n[0]):target.flipV=not target.flipV
        else:target.flipH=not target.flipH
        assert _near(target.pin_xy('p'),n) and _near(target.pin_xy('n'),p)
    elif mutation=='pin_detach':
        target.x+=37;target.y+=17
        assert not any(_on_segment(target.pin_xy(r),a,b) for r in ('p','n') for w in scene.wires
                       for a,b in zip(w.pts,w.pts[1:]))
    elif mutation=='omit_flag':
        target.attrs.pop('n2s_p_mismatchflag');target.attrs.pop('n2s_v_mismatchflag')
        target.label=target.label.replace('mismatchflag=0','')
    elif mutation=='bulk_hidden':
        target=next(i for i in scene.insts.values() if i.role=='device' and i.dev=='M4')
        bp=target.pin_xy('b')
        wires=[w for w in scene.wires if any(_on_segment(bp,a,b) for a,b in zip(w.pts,w.pts[1:]))]
        labels=[i for i in scene.insts.values() if i.role in NAME_ROLES and 't' in i.sym.pins and
                any(_near(i.pin_xy('t'),p) for w in wires for p in w.pts)]
        assert wires
        scene.wires=[w for w in scene.wires if all(w is not old for old in wires)]
        for i in labels:del scene.insts[i.id]
        target.attrs['n2s_b']=target.attrs['n2s_bulk']
    elif mutation=='ground_short':
        for i in scene.insts.values():
            if i.role in NAME_ROLES and i.net=='GND':i.label=i.net='0';i.attrs['n2s_net']='0'
            if i.attrs.get('n2s_bulk')=='GND':i.attrs['n2s_bulk']='0'
        for w in scene.wires:
            if w.net=='GND':w.net='0'
    else:
        key=mutation;old,new={'lt':('5u','6u'),'wt':('5u','6u'),'mimflag':('3','4'),
                             'mf':('1','2'),'mismatchflag':('0','1')}[key]
        target.attrs['n2s_p_'+key]=new;target.attrs['n2s_v_'+key]='6e-6' if new=='6u' else new
        assert key+'='+old in target.label,target.label
        target.label=target.label.replace(key+'='+old,key+'='+new)


DRAWING_MUTATIONS=['lt','wt','mimflag','mf','mismatchflag','omit_flag','invented_value',
                   'model_removed','model_changed','pin_swap','pin_detach','bulk_hidden','ground_short']


@native
@pytest.mark.parametrize('mutation',DRAWING_MUTATIONS)
def test_final_actual_drawing_changes_are_rejected(final_artifact,tmp_path,mutation):
    from n2s.hierarchy_render import extract_saved_hierarchy_pages
    from scripts.verify_charge_pump_supplement import verify_charge_pump_artifact
    meta,design,top,_=final_artifact
    text=_scene_document(lambda s:_cap_mutation(s,mutation));p=tmp_path/(mutation+'.drawio');p.write_text(text)
    actual=extract_saved_hierarchy_pages(design,text)[()][0]
    cap=next(d for d in actual.devices if d.name=='C3')
    if mutation=='pin_swap':assert cap.pins=={'p':'VSTEPD','n':'VDD'}
    elif mutation=='invented_value':assert 'value' in cap.params
    elif mutation=='omit_flag':assert 'mismatchflag' not in cap.params_raw
    elif mutation=='model_removed':assert str(cap.model) in ('','None')
    elif mutation=='model_changed':assert str(cap.model)=='other_mimcap'
    elif mutation in ['lt','wt','mimflag','mf','mismatchflag']:
        assert cap.params_raw[mutation]!=next(d for d in load_prepared(meta).devices if d.name=='C3').params_raw[mutation]
    elif mutation=='ground_short':assert next(d for d in actual.devices if d.name=='C1').pins['p']=='0'
    report=verify_charge_pump_artifact(meta,p,out_dir=tmp_path/'check',native_top=top)
    assert report['status']=='failed',report


@native
@pytest.mark.parametrize('mutation',['missing_page','child_actual_port_missing','child_actual_port_order'])
def test_actual_child_pages_and_physical_formals_are_required(final_artifact,tmp_path,mutation):
    from n2s.hierarchy_render import page_key
    from scripts.verify_charge_pump_supplement import verify_charge_pump_artifact
    meta,design,top,_=final_artifact;root=ET.fromstring(ARTIFACT.read_text())
    page=next(p for p in root.findall('diagram') if p.get('id')==page_key(('I0',)))
    if mutation=='missing_page':root.remove(page)
    else:
        ports=[o for o in page.iter('object') if o.get('n2s_role')=='port']
        assert {p.get('n2s_net') for p in ports}=={'VIN1','VIN2','VOUT'}
        if mutation=='child_actual_port_missing':
            # Remove an actual typed glyph, preserving original page n2s_ports metadata.
            parent=next(o for o in page.iter() if ports[0] in list(o));parent.remove(ports[0])
        else:
            # Rebind the two visible physical terminals. Moving a connected glyph
            # also moves its attached edge endpoint and preserves its net.
            first,second=ports[:2];a,b=first.get('label'),second.get('label')
            first.set('label',b);first.set('n2s_net',b)
            second.set('label',a);second.set('n2s_net',a)
            assert first.get('label')==b and second.get('label')==a and a!=b
    path=tmp_path/(mutation+'.drawio');path.write_text(ET.tostring(root,encoding='unicode'))
    report=verify_charge_pump_artifact(meta,path,out_dir=tmp_path/'check',native_top=top)
    assert report['status']=='failed',report


NATIVE_MUTATIONS=['cap_model','cap_flag','cap_omit_flag','mf_to_m','invented_value','cap_pin_swap',
                  'mos_gate','mos_bulk','mos_width','mos_nf_added','missing_child','child_port_order','root_extra_port',
                  'hardcoded_format','code_body']


@native
@pytest.mark.parametrize('mutation',NATIVE_MUTATIONS)
def test_actual_native_components_formats_and_child_interfaces_are_required(final_artifact,tmp_path,mutation):
    from n2s.eda.xschem import run_xschem
    from n2s.hierarchy_render import page_key
    from scripts.verify_charge_pump_supplement import verify_charge_pump_artifact
    meta,_,top,positive=final_artifact
    changed=tmp_path/'native';shutil.copytree(Path(top).parent,changed)
    p=changed/'top.sch';lines=p.read_text().splitlines()
    cap_index=next(i for i,line in enumerate(lines) if 'name=C3 ' in line)
    if mutation in ['cap_model','cap_flag','cap_omit_flag','mf_to_m','invented_value','hardcoded_format']:
        old,new={'cap_model':('model=mimcap','model=other_mimcap'),
                 'cap_flag':('mismatchflag=0','mismatchflag=1'),
                 'cap_omit_flag':(' mismatchflag=0',''),
                 'mf_to_m':(' mf=1',' m=1'),
                 'invented_value':('value=""','value="1p"'),
                 'hardcoded_format':('@pinlist','VDD VSTEPD')}[mutation]
        assert old in lines[cap_index];lines[cap_index]=lines[cap_index].replace(old,new)
        if mutation=='cap_omit_flag':lines[cap_index]=lines[cap_index].replace(' mismatchflag=@mismatchflag','')
        if mutation=='mf_to_m':lines[cap_index]=lines[cap_index].replace(' mf=@mf',' m=@m')
        if mutation=='invented_value':lines[cap_index]=lines[cap_index].replace('@pinlist @model','@pinlist @value @model')
    elif mutation=='cap_pin_swap':
        line=lines[cap_index];m=re.match(r'(C \{[^}]+\} \S+ \S+) ([0-3]) ([01]) (.*)',line)
        assert m;lines[cap_index]=f'{m[1]} {(int(m[2])+2)%4} {m[3]} {m[4]}'
    elif mutation in ['mos_gate','mos_bulk']:
        # Retarget one actual four-pin endpoint; no hardcoded netlist pin fields.
        line=next(x for x in lines if 'name=M4 ' in x)
        m=re.match(r'C \{[^}]+\} (\S+) (\S+) ([0-3]) ([01]) ',line);assert m
        from n2s.eda.xschem import STOCK, _xf
        x,y=float(m[1]),float(m[2]);role='g' if mutation=='mos_gate' else 'b'
        dx,dy=_xf(STOCK['pmos']['pins'][role],int(m[3]),int(m[4]));point=(x+dx,y+dy)
        def touches(raw):
            if not raw.startswith('N '):return False
            a,b,c,d=map(float,raw.split()[1:5]);px,py=point
            return min(a,c)<=px<=max(a,c) and min(b,d)<=py<=max(b,d) and (a==c==px or b==d==py)
        before=len(lines);lines=[line for line in lines if not touches(line)];assert len(lines)<before
        # Remove any actual name glyph at that endpoint before attaching a different existing net.
        def old_label(raw):
            m=re.match(r'C \{devices/lab_pin.sym\} (\S+) (\S+) ',raw)
            return m and (float(m[1]),float(m[2]))==point
        lines=[line for line in lines if not old_label(line)]
        net='VPULSED' if mutation=='mos_gate' else '__n2s_node_gnd'
        lines.append(f'C {{devices/lab_pin.sym}} {point[0]:g} {point[1]:g} 0 0 {{name=mutation_pin lab={net}}}')
    elif mutation in ['mos_width','mos_nf_added']:
        name='M4' if mutation=='mos_width' else 'M6'
        index=next(i for i,line in enumerate(lines) if 'name='+name+' ' in line)
        if mutation=='mos_width':
            assert 'w=400n' in lines[index];lines[index]=lines[index].replace('w=400n','w=800n')
        else:
            assert 'extra=' not in lines[index] and 'nf=' not in lines[index]
            lines[index]=lines[index][:-1]+' extra=nf=1}'
    elif mutation in ['missing_child','child_port_order']:
        child=changed/(page_key(('I0',))+'.sch');assert child.is_file()
        if mutation=='missing_child':child.unlink()
        else:
            # The actual generated symbol's ordered physical B pins determine
            # this xschem cell header; sim_pinnumber alone has no effect here.
            symbol=child.with_suffix('.sym');body=symbol.read_text()
            assert 'name=VIN1 dir=' in body and 'name=VIN2 dir=' in body
            body=body.replace('name=VIN1 dir=','name=mutation_tmp dir=')
            body=body.replace('name=VIN2 dir=','name=VIN1 dir=')
            body=body.replace('name=mutation_tmp dir=','name=VIN2 dir=')
            symbol.write_text(body)
    elif mutation=='root_extra_port':
        lines.append('C {devices/iopin.sym} 0 0 0 0 {name=mutation_port lab=PU sim_pinnumber=1}')
    elif mutation=='code_body':
        raw=run_xschem(top,lvs=True)
        card=next(line for line in raw.splitlines() if line.startswith('C3 '))
        del lines[cap_index]
        lines.append('C {devices/code_shown.sym} 0 0 0 0 {name=mutation_code only_toplevel=false value="'+card+'"}')
    else:raise AssertionError(mutation)
    p.write_text('\n'.join(lines)+'\n')
    # Check the actual emitted target before claiming rejection; this never substitutes source cards.
    try:
        raw=run_xschem(changed/'top.sch',lvs=True)
    except Exception as exc:
        if mutation!='missing_child':raise
        assert not (changed/(page_key(('I0',))+'.sch')).exists()
        raw='';(tmp_path/'mutated_actual_error.txt').write_text(str(exc))
    (tmp_path/'mutated_actual.sp').write_text(raw)
    cap=next((line for line in raw.splitlines() if line.startswith('C3 ')),None)
    mos=next((line for line in raw.splitlines() if line.startswith('M4 ')),None)
    if mutation=='cap_pin_swap':assert cap.split()[1:3]==['VSTEPD','VDD'],cap
    elif mutation=='cap_model':assert 'other_mimcap' in cap
    elif mutation=='cap_flag':assert 'mismatchflag=1' in cap
    elif mutation=='cap_omit_flag':assert 'mismatchflag=' not in cap
    elif mutation=='mf_to_m':assert ' mf=' not in cap and ' m=1' in cap
    elif mutation=='invented_value':assert '1p' in cap
    elif mutation=='mos_gate':assert mos.split()[2]=='VPULSED',mos
    elif mutation=='mos_bulk':assert mos.split()[4]=='__n2s_node_gnd',mos
    elif mutation=='mos_width':assert 'w=800n' in mos
    elif mutation=='mos_nf_added':assert 'nf=1' in next(l for l in raw.splitlines() if l.startswith('M6 '))
    elif mutation=='root_extra_port':
        assert next(l for l in raw.splitlines() if l.startswith('.subckt top')).split()[2:]==['PU']
    elif mutation=='child_port_order':
        header=next(l for l in raw.splitlines() if l.lower().startswith('.subckt '+page_key(('I0',)).lower()+' '))
        assert header.split()[4:6]==['VIN2','VIN1'],header
    report=verify_charge_pump_artifact(meta,ARTIFACT,out_dir=tmp_path/'check',native_top=changed/'top.sch')
    assert report['status']=='failed',report
    assert report.get('saved_hierarchy',{}).get('verified'),report
    if mutation=='hardcoded_format':assert 'NativePhysicalPinReferencesUnavailable' in report.get('error','')
    if mutation=='code_body':assert 'NativeElementBodyInCode' in report.get('error','')


def _native_from_actual_document(design,document,out):
    from n2s.hierarchy_render import HierarchyBundle,HierarchyPage,extract_saved_hierarchy_pages,page_key
    from n2s.eda.hierarchy_xschem import write_hierarchy_bundle
    from scripts.verify_align_ngspice import compare_pin_fidelity
    pages={}
    for path,(actual,scene) in extract_saved_hierarchy_pages(design,Path(document).read_text()).items():
        key=page_key(path);node=design.instances[path]
        pages[key]=HierarchyPage(key,path,node.cell,actual,scene,
                    {name:page_key(child) for name,child in design.view(path).visible_instances.items()}, {})
    return write_hierarchy_bundle(HierarchyBundle(design,pages),out,saved_document=document,
                                    fidelity_checker=compare_pin_fidelity)[0]


@native
@pytest.mark.parametrize('name,expected',[('C3','C'),('M4','M')])
def test_source_invocation_letter_cannot_be_substituted_by_registered_x(final_artifact,tmp_path,name,expected):
    from n2s.hierarchy_render import extract_saved_hierarchy_pages
    from n2s.eda.xschem import run_xschem
    from scripts.verify_charge_pump_supplement import verify_charge_pump_artifact
    meta,design,original_top,_=final_artifact
    def change(scene):next(i for i in scene.insts.values() if i.dev==name).attrs['n2s_letter']='X'
    text=_scene_document(change);document=tmp_path/'wrong-letter.drawio';document.write_text(text)
    actual=extract_saved_hierarchy_pages(design,text)[()][0]
    assert next(d for d in actual.devices if d.name==name).letter=='X'
    native_top=_native_from_actual_document(design,document,tmp_path/'native')
    raw=run_xschem(native_top,lvs=True);(tmp_path/'mutated_actual.sp').write_text(raw)
    assert any(line.startswith('X'+name+' ') for line in raw.splitlines()),raw
    # Both inputs actually carry the changed invocation, despite a valid actual name bijection.
    both=verify_charge_pump_artifact(meta,document,out_dir=tmp_path/'both',native_top=native_top)
    assert both['status']=='failed' and both['saved_source_letters']['status']=='failed'
    assert both['native_source_letters']['status']=='failed'
    assert both['native']['verified']  # Typed graph/pin equivalence alone is intentionally insufficient.
    assert {'device':name,'source_letter':expected,'actual_letter':'X'} in both['native_source_letters']['issues']
    # Independently protect actual-native letters with the unchanged correct drawing.
    native_only=verify_charge_pump_artifact(meta,ARTIFACT,out_dir=tmp_path/'native-only',native_top=native_top)
    assert native_only['status']=='failed' and native_only['saved_source_letters']['status']=='passed'
    assert native_only['native_source_letters']['status']=='failed'
    # An older correct native bundle cannot repair the changed actual saved invocation.
    saved_only=verify_charge_pump_artifact(meta,document,out_dir=tmp_path/'saved-only',native_top=original_top)
    assert saved_only['status']=='failed' and saved_only['saved_source_letters']['status']=='failed'
    assert saved_only['native_source_letters']['status']=='passed'


@native
def test_actual_source_defined_child_call_retains_x_invocation(final_artifact,tmp_path):
    from scripts.verify_charge_pump_supplement import verify_charge_pump_artifact
    meta,_,top,_=final_artifact
    def change(scene):next(i for i in scene.insts.values() if i.dev=='I0').attrs['n2s_letter']='C'
    document=tmp_path/'wrong-child-invocation.drawio';document.write_text(_scene_document(change))
    report=verify_charge_pump_artifact(meta,document,out_dir=tmp_path/'check',native_top=top)
    assert report['status']=='failed' and report['saved_local_source_letters']['status']=='failed'
    assert report['saved_source_letters']['status']=='passed'  # Child leaves still match; the local call changed.
