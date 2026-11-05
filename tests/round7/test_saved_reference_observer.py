from copy import deepcopy
from dataclasses import replace

import pytest

from n2s.config import profile
from n2s.drawio import to_drawio, read_drawio
from n2s.schematic import Inst, Schematic
from n2s.symbols import LIB
from n2s.saved_layout_observer import observe_saved_reference
from test_reference_contract import context


def saved(ctx, suffix='4', vertical_flip=False):
    sch=Schematic(name='reference_fixture')
    rec=ctx.reference_contract.records[0]
    for idx,d in enumerate(ctx.c.devices):
        sym=LIB[d.kind+suffix] if d.kind in ('nmos','pmos') else LIB[d.kind+'_h']
        x=0 if d.name==rec.reference else 200+idx*100
        y=0 if d.name in (rec.reference,*rec.outputs) else 200+idx*100
        inst=Inst('dev_'+d.name,sym,x,y,flipH=d.name==rec.reference,
                  flipV=vertical_flip,dev=d.name,label=d.name,role='device',pin_map={r:r for r in sym.pins})
        sch.insts[inst.id]=inst
    return sch


def electrically_bound_fixture(ctx):
    """Literal pin-label test fixture; no router or production generation."""
    from n2s.realize import device_attrs, text_plan, _device_text, _legend_lines, _directive_lines, _text_box_inst
    from n2s.symbols import Symbol
    sch=saved(ctx);done=set();plan=text_plan(ctx.c,profile('r3'))
    formal={p.name for p in ctx.c.interface.ports}
    for d in ctx.c.devices:
        inst=sch.insts['dev_'+d.name];inst.attrs=device_attrs(d,ctx.c)
        inst.label=_device_text(d,ctx.c,profile('r3'),plan)
        for role,net in d.pins.items():
            x,y=inst.pin_xy(role)
            label=Symbol('netlabel',10,10,{'t':(0,10)},[])
            is_port=net in formal and net not in done
            if is_port:
                label=LIB['port'];x-=10;y-=5
            else:y-=10
            obj=Inst('label_'+d.name+'_'+role,label,x,y,label=net,
                     role='port' if is_port else 'netlabel',net=net)
            sch.insts[obj.id]=obj;done.add(net)
    for idx,(role,lines) in enumerate((('legend',_legend_lines(ctx.c,plan)),('directives',_directive_lines(ctx.c)))):
        if lines:
            card=_text_box_inst(role,role,lines,0,3000+idx*400)
            sch.insts[card.id]=card
    return sch


@pytest.mark.parametrize('dual',[True,False])
@pytest.mark.parametrize('suffix',['3','4','_lt3'])
@pytest.mark.parametrize('vertical',[True,False])
def test_actual_supported_glyph_geometry(dual,suffix,vertical):
    ctx,_,_,_=context(dual);sch=saved(ctx,suffix,vertical)
    text=to_drawio(sch,cfg=profile('r3'))
    proof=observe_saved_reference(ctx.reference_contract,text)
    assert proof['status']=='passed',proof


@pytest.mark.parametrize('change',['wrong_side','gate_side','row','duplicate','role','subtolerance_pin','stencil_ink','subtolerance_dimension'])
def test_actual_saved_corruption_cannot_hide_behind_planner_report(change):
    ctx,_,_,_=context();sch=saved(ctx);r=ctx.reference_contract.records[0];i=sch.insts['dev_'+r.reference]
    if change=='wrong_side':i.x=9999
    elif change=='gate_side':i.flipH=False
    elif change=='row':i.y=100
    elif change=='duplicate':
        dup=deepcopy(i);dup.id='duplicate';sch.insts[dup.id]=dup
    elif change=='role':
        pins=dict(i.sym.pins);pins['g'],pins['d']=pins['d'],pins['g'];i.sym=replace(i.sym,pins=pins)
    elif change=='subtolerance_pin':
        pins=dict(i.sym.pins);pins['g']=(0.1,pins['g'][1]);i.sym=replace(i.sym,pins=pins)
    elif change=='subtolerance_dimension':i.sym=replace(i.sym,w=i.sym.w+0.1)
    else:i.sym=replace(i.sym,prims=i.sym.prims[:-1])
    sch.meta['reference_layout_report']={'applied':True,'status':'passed','coordinates':'fabricated'}
    text=to_drawio(sch,cfg=profile('r3'))
    if change=='subtolerance_pin':
        # Verify this is inside the legacy reader's LIB snap tolerance.
        assert read_drawio(text).insts[i.id].sym is LIB[i.sym.name]
    proof=observe_saved_reference(ctx.reference_contract,text)
    assert proof['status']=='failed',proof


def test_raw_geometry_change_inside_legacy_dimension_tolerance_is_rejected():
    import xml.etree.ElementTree as ET
    ctx,_,_,_=context();sch=saved(ctx)
    text=to_drawio(sch,cfg=profile('r3'));root=ET.fromstring(text)
    ref=ctx.reference_contract.records[0].reference
    obj=next(e for e in root.iter('object') if e.get('id')=='dev_'+ref)
    obj.find('mxCell/mxGeometry').set('width','40.1')
    altered=ET.tostring(root,encoding='unicode')
    assert read_drawio(altered).insts['dev_'+ref].sym is LIB['pmos4']
    assert observe_saved_reference(ctx.reference_contract,altered)['status']=='failed'


@pytest.mark.parametrize('style',['rotation=90','flipH=1','flipV=1','scale=2','skewX=1'])
def test_transformed_parent_cannot_be_flattened_as_translation(style):
    import xml.etree.ElementTree as ET
    ctx,_,_,_=context();root=ET.fromstring(to_drawio(saved(ctx),cfg=profile('r3')))
    cells=root.find('.//root')
    parent=ET.SubElement(cells,'mxCell',{'id':'parent','parent':'1','vertex':'1','style':style})
    ET.SubElement(parent,'mxGeometry',{'x':'0','y':'0','width':'2000','height':'2000','as':'geometry'})
    for obj in cells.findall('object'):
        if obj.get('id','').startswith('dev_'):obj.find('mxCell').set('parent','parent')
    proof=observe_saved_reference(ctx.reference_contract,ET.tostring(root,encoding='unicode'))
    assert proof['status']=='failed'


@pytest.mark.parametrize('attribute,value',[('visible','0'),('collapsed','1')])
def test_hidden_or_collapsed_reference_cannot_pass(attribute,value):
    import xml.etree.ElementTree as ET
    ctx,_,_,_=context();root=ET.fromstring(to_drawio(saved(ctx),cfg=profile('r3')))
    obj=next(e for e in root.iter('object') if e.get('id')=='dev_M406')
    obj.find('mxCell').set(attribute,value)
    assert observe_saved_reference(ctx.reference_contract,ET.tostring(root,encoding='unicode'))['status']=='failed'


@pytest.mark.parametrize('node',['layer','root_wrapper','root_cell'])
@pytest.mark.parametrize('change',['visible','collapsed','rotation'])
def test_root_and_layer_are_checked_even_without_geometry(node,change):
    import xml.etree.ElementTree as ET
    ctx,_,_,_=context();root=ET.fromstring(to_drawio(saved(ctx),cfg=profile('r3')))
    wrapper=next(e for e in root.iter('object') if e.get('id')=='0')
    target=(next(e for e in root.iter('mxCell') if e.get('id')=='1') if node=='layer'
            else wrapper if node=='root_wrapper' else wrapper.find('mxCell'))
    if change=='rotation':target.set('style','rotation=90')
    else:target.set(change,'0' if change=='visible' else '1')
    assert observe_saved_reference(ctx.reference_contract,ET.tostring(root,encoding='unicode'))['status']=='failed'


def test_spaced_opacity_key_cannot_hide_reference():
    import xml.etree.ElementTree as ET
    ctx,_,_,_=context();root=ET.fromstring(to_drawio(saved(ctx),cfg=profile('r3')))
    cell=next(e for e in root.iter('object') if e.get('id')=='dev_M406').find('mxCell')
    cell.set('style',cell.get('style')+' opacity =0;')
    assert observe_saved_reference(ctx.reference_contract,ET.tostring(root,encoding='unicode'))['status']=='failed'


@pytest.mark.parametrize('style',['strokeColor=none;fillColor=none;',
                                  ' strokeColor = transparent ;', 'strokeWidth=0;'])
def test_canonical_stencil_with_invisible_strokes_fails(style):
    import xml.etree.ElementTree as ET
    ctx,_,_,_=context();root=ET.fromstring(to_drawio(saved(ctx),cfg=profile('r3')))
    cell=next(e for e in root.iter('object') if e.get('id')=='dev_M406').find('mxCell')
    cell.set('style',cell.get('style')+style)
    assert observe_saved_reference(ctx.reference_contract,ET.tostring(root,encoding='unicode'))['status']=='failed'
