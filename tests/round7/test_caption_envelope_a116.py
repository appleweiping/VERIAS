"""Analytic controls: expected geometry is literal, never produced by the guard."""
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
import hashlib
import xml.etree.ElementTree as ET

import pytest

from n2s.caption_envelope import (CaptionContent, CaptionContentContract, CaptionEnvelope,
    CaptionEnvelopeIndex, CaptionRealizationRejected, CaptionSourceBlocked,
    observe_saved_caption_envelopes, plan_caption_envelopes, refine_device_text_guarded,
    renderer_fingerprint, require_saved_caption_envelopes)
from n2s.route import Router, Terminal, RoutingRejection, connect_to_tree, _rip, _snapshot, _restore, route_all


def index(rect=(0,0,10,10)):
    return CaptionEnvelopeIndex((CaptionEnvelope('sample',rect,('sample','value')),))


@pytest.mark.parametrize('p,q,expected', [
    ((-5,-2),(15,-2),True), ((-5,-1.8),(15,-1.8),False),
    ((-5,-1.81),(15,-1.81),True), ((-1,5),(11,5),False),
    ((-5,12),(15,12),True), ((12,-5),(12,15),True),
    ((5,-5),(5,15),False), ((-5,-5),(15,15),False), ((-5,-1.3),(-1.3,-1.3),True),
    ((-5,-1.2),(-1.2,-1.2),False)])
def test_full_continuous_segments(p,q,expected):
    assert index().edge_clear(p,q) is expected


@pytest.mark.parametrize('point,degree,expected', [
    ((5,-2),2,True), ((5,-2),3,False), ((-3,-3),3,True),
    ((-2,-3),3,False), ((-4,5),3,False), ((-4.01,5),3,True)])
def test_circular_dot_distance(point,degree,expected):
    assert index().junction_clear(point,degree) is expected


def test_guard_is_frozen_and_style_fails_closed():
    with pytest.raises(FrozenInstanceError):
        index().margin=0
    with pytest.raises(ValueError):
        CaptionEnvelopeIndex((),dot_radius=0)


def state(rt,tree,deg,edges):
    return deepcopy((rt.hedge,rt.vedge,rt.node,rt.cells,rt.term_cells,rt._caption_edges,tree,deg,edges))


def test_atomic_commit_rejects_crossing_without_any_mutation():
    rt=Router((-5,-5,5,5),set(),caption_guard=index())
    tree=set();deg={};edges=set();before=state(rt,tree,deg,edges)
    with pytest.raises(RoutingRejection,match='edge_collision'):
        rt.commit('n',[(-1,0),(0,0),(1,0)],tree,deg,edges)
    assert state(rt,tree,deg,edges)==before


def near_dot_router():
    # Caption y=2..12, wire y=0. Gap=2 permits .8+1 stroke, forbids radius3+1 dot.
    rt=Router((-3,-3,3,3),set(),caption_guard=index((-5,2,5,12)))
    tree=set();deg={};edges=set()
    rt.commit('n',[(-1,0),(0,0),(1,0)],tree,deg,edges)
    return rt,tree,deg,edges


def test_duplicate_edge_does_not_create_dot_but_third_unique_edge_fails():
    rt,tree,deg,edges=near_dot_router()
    rt.commit('n',[(-1,0),(0,0)],tree,deg,edges)
    assert deg[(0,0)]==2 and len(edges)==2
    before=state(rt,tree,deg,edges)
    with pytest.raises(RoutingRejection,match='junction_collision'):
        rt.commit('n',[(0,-1),(0,0)],tree,deg,edges)
    assert state(rt,tree,deg,edges)==before


def test_both_join_shortcuts_reject_prospective_dot():
    rt,tree,deg,edges=near_dot_router()
    # Forced first step reaches the existing degree2 point.
    assert not rt._can_join('n',(0,0),'D',tree,deg,{},incoming=(0,-1))
    assert rt.search('n',Terminal('n',(0,-1),'D',()),{(0,0)},deg,{},max_expand=1) is None
    # Normal loop reaches it after one more unit segment.
    assert rt.search('n',Terminal('n',(0,-2),'D',()),{(0,0)},deg,{},max_expand=1) is None
    # Duplicate retained edge retains degree2, so the dot-specific guard permits it.
    assert rt._can_join('n',(0,0),'R',tree,deg,{},incoming=(-1,0))


def test_forced_pin_escape_cannot_cross_envelope_even_if_join_is_terminal():
    rt=Router((-2,-2,2,2),set(),caption_guard=index((-2,-2,2,2)))
    assert rt.search('n',Terminal('n',(-1,0),'R',()),{(0,0)},{},{(0,0):'L'}) is None


def test_ordinary_expansion_uses_full_segment():
    rt=Router((-2,-2,2,2),set(),caption_guard=index((4,-1,6,1)))
    assert not rt._can_enter('n',(0,0),(1,0),'R',set())


def test_rip_restore_same_guard_and_retained_degrees():
    rt,tree,deg,edges=near_dot_router(); guard=rt.caption_guard
    snap=_snapshot(rt,{'n':(edges,deg,[])})
    before=deepcopy((rt.hedge,rt.vedge,rt.node,rt.cells,rt._caption_edges))
    _rip(rt,'n',edges)
    assert 'n' not in rt._caption_edges
    _restore(rt,snap)
    assert rt.caption_guard is guard
    assert (rt.hedge,rt.vedge,rt.node,rt.cells,rt._caption_edges)==before
    forged=list(snap);forged[6]={'n':{((-1,0),(0,0)),((0,0),(1,0)),((0,-1),(0,0))}}
    with pytest.raises(RoutingRejection):
        _restore(rt,tuple(forged))
    assert (rt.hedge,rt.vedge,rt.node,rt.cells,rt._caption_edges)==before
    rt2=Router((-3,-3,3,3),set(),caption_guard=index((-5,2,5,12)))
    with pytest.raises(RoutingRejection,match='restore_mismatch'):
        _restore(rt2,snap)


def test_connect_to_tree_rejection_restores_terminal_state(monkeypatch):
    rt,tree,deg,edges=near_dot_router();old=deepcopy(rt.term_cells);before=set(edges)
    # An independently injected path exercises commit defense after search.
    monkeypatch.setattr(rt,'search',lambda *a,**kw:[(0,-1),(0,0)])
    assert not connect_to_tree(rt,'n',Terminal('n',(0,-1),'D',()),edges,[])
    assert rt.term_cells==old and edges==before


def test_route_all_rejects_guard_change():
    rt=Router((-2,-2,2,2),set(),caption_guard=index())
    with pytest.raises(ValueError,match='caption_guard'):
        route_all({},set(),(-2,-2,2,2),router=rt,caption_guard=index())


@pytest.mark.parametrize('name',['anchor','anchor_rrr0','blind0'])
def test_anchor_adapters_forward_same_guard(name,monkeypatch):
    from n2s.routers import ROUTERS
    import n2s.route as route
    guard=index();seen={}
    def capture(*args,**kw):
        seen.update(kw); return object()
    monkeypatch.setattr(route,'route_all',capture)
    ROUTERS[name]({},set(),(-2,-2,2,2),{},caption_guard=guard)
    assert seen['caption_guard'] is guard


@pytest.mark.parametrize('name',['libavoid','elk_ia','native'])
def test_unsupported_adapters_reject_without_invocation(name):
    from n2s.routers import ROUTERS
    args=(None,None) if name=='elk_ia' else ((None,) if name=='native' else ({},set(),(-2,-2,2,2),{}))
    with pytest.raises(ValueError,match='anchor'):
        ROUTERS[name](*args,caption_guard=index())


@pytest.fixture
def saved_fixture():
    from n2s.schematic import Schematic,Inst
    from n2s.symbols import LIB
    from n2s.drawio import to_drawio
    # Literal source/display fixture, no Circuit-derived truth or route invocation.
    sch=Schematic('analytic_caption',meta={'profile':'r3'})
    sch.add(Inst('dev_R1',LIB['res_v'],100,100,label='R1\n1k',role='device',dev='R1',pin_map={'p':'p','n':'n'}))
    contract=CaptionContentContract('a'*64,'b'*64,'frozen-source-display',renderer_fingerprint(),
        (CaptionContent('R1',('R1','1k'),(('R1','1k'),),('source.instance','source.value')),))
    return sch,contract,to_drawio(sch,writer='object')


def test_stock_plan_and_saved_byte_proof(saved_fixture):
    sch,contract,xml=saved_fixture
    plan=plan_caption_envelopes(sch,contract)
    report=observe_saved_caption_envelopes(xml,contract)
    assert report['status']=='pass'
    assert report['artifact_hash']==hashlib.sha256(xml.encode()).hexdigest()==plan.artifact_hash
    assert report['contract_hash']==contract.fingerprint==plan.contract_hash
    assert plan.index.envelopes[0].rect==(122.0,115.6,137.09375,144.4)


def test_interline_wire_fails_even_though_literal_glyph_bounds_are_clear(saved_fixture):
    from n2s.drawio import to_drawio
    from n2s.schematic import Wire
    from n2s.realize import _caption_line_geometry
    sch,contract,_=saved_fixture
    # Actual line1 ink ends y=128, line2 begins y=135.4 in this pinned fixture.
    _,box,_,ink=_caption_line_geometry(sch.insts['dev_R1'])
    assert box[1]+ink[0][3]<131 and box[1]+ink[1][1]>132.8
    sch.wires.append(Wire('n',[(120,132),(145,132)]))
    report=observe_saved_caption_envelopes(to_drawio(sch,writer='object'),contract)
    assert report['status']=='fail'
    assert any(f['reason']=='caption_wire_collision' for f in report['failures'])


@pytest.mark.parametrize('change',['shorten','font','position','annotation','dot_radius','wire_style','contract'])
def test_actual_saved_mutations_cannot_inherit_pass(saved_fixture,change):
    from n2s.drawio import to_drawio
    from n2s.schematic import Inst,Wire
    from n2s.symbols import LIB,Symbol
    sch,contract,xml=saved_fixture
    assert observe_saved_caption_envelopes(xml,contract)['status']=='pass'
    if change=='shorten':
        sch.insts['dev_R1'].label='R1'
    elif change=='position':
        sch.wires.append(Wire('n',[(120,155),(145,155)]))
        sch.insts['dev_R1'].attrs['n2s_label_dy']='20'
    elif change=='annotation':
        # Another device-free visible card intersects the protected whitespace.
        sch.add(Inst('note',Symbol('annotation',30,14,{}),123,130,label='near',role='annot'))
    elif change=='contract':
        contract=replace(contract,captions=(replace(contract.captions[0],tokens=('R1','2k'),layouts=(('R1','2k'),)),))
    elif change=='dot_radius':
        sch.dots['dot1']=(250,250,'n')
    elif change=='wire_style':
        sch.wires.append(Wire('n',[(200,200),(220,200)]))
    xml=to_drawio(sch,writer='object')
    if change=='font':
        xml=xml.replace('fontSize=12','fontSize=11')
    elif change=='dot_radius':
        xml=xml.replace('width="6" height="6"','width="8" height="8"')
    elif change=='wire_style':
        xml=xml.replace('edgeStyle=none;strokeWidth=1.6','edgeStyle=none;strokeWidth=3')
    report=observe_saved_caption_envelopes(xml,contract)
    assert report['status']=='fail',report


def test_missing_contract_and_required_multiline_cannot_become_inapplicable(saved_fixture):
    sch,contract,xml=saved_fixture
    assert observe_saved_caption_envelopes(xml,None)['status']=='fail'
    with pytest.raises(CaptionSourceBlocked):
        CaptionContent('R1',('R1','1k'),(('R1','1k'),('R1 1k',)),('source',))
    with pytest.raises(CaptionSourceBlocked):
        CaptionContent('R1',('R1','1k'),(('R1',),),('source',))


def test_no_multiline_is_source_defined_not_applicable(saved_fixture):
    from n2s.drawio import to_drawio
    sch,contract,_=saved_fixture; sch.insts['dev_R1'].label='R1'
    contract=replace(contract,captions=(CaptionContent('R1',('R1',),(('R1',),),('source.instance',)),))
    assert observe_saved_caption_envelopes(to_drawio(sch,writer='object'),contract)['status']=='not_applicable'


def test_text_derivative_rejected_and_safe_parent_retained_once(saved_fixture,monkeypatch):
    import n2s.realize as realize
    from n2s.drawio import to_drawio
    from n2s.schematic import Wire
    sch,contract,_=saved_fixture
    sch.wires.append(Wire('n',[(120,155),(145,155)]))
    calls=[]
    def bad_derivative(obj,**kw):
        calls.append(kw); obj.insts['dev_R1'].attrs['n2s_label_dy']='20'
    monkeypatch.setattr(realize,'_refine_device_text',bad_derivative)
    result=refine_device_text_guarded(sch,contract)
    assert len(calls)==1 and result['status']=='pass'
    assert 'n2s_label_dy' not in sch.insts['dev_R1'].attrs
    assert sch.meta['caption_rejected_text_mutation']['derivative']['status']=='fail'
    assert observe_saved_caption_envelopes(to_drawio(sch,writer='object'),contract)['status']=='pass'


def test_invalid_parent_is_not_rescued_by_retention(saved_fixture,monkeypatch):
    import n2s.realize as realize
    from n2s.schematic import Wire
    sch,contract,_=saved_fixture; sch.wires.append(Wire('n',[(120,132),(145,132)]))
    calls=[];monkeypatch.setattr(realize,'_refine_device_text',lambda *a,**k:calls.append(1))
    with pytest.raises(CaptionRealizationRejected):
        refine_device_text_guarded(sch,contract)
    assert not calls


def test_report_must_bind_actual_bytes_and_contract(saved_fixture):
    from n2s.caption_envelope import caption_report_matches
    _,contract,xml=saved_fixture
    report=observe_saved_caption_envelopes(xml,contract)
    assert caption_report_matches(report,xml,contract)
    assert not caption_report_matches(None,xml,contract)
    assert not caption_report_matches(report,xml+' ',contract)
    assert not caption_report_matches(report,xml,replace(contract,source_fingerprint='c'*64))
    assert not caption_report_matches({**report,'status':'fail'},xml,contract)


def test_realizer_requires_source_contract_before_touching_candidate():
    from n2s.config import profile
    from n2s.realize import realize
    with pytest.raises(CaptionSourceBlocked,match='missing'):
        realize(None,None,None,cfg=profile('r3'),caption_block_clearance='preserve_envelope')


def synthetic_entry(monkeypatch,guard,*,bus_edges=None,failed=False):
    import n2s.caption_envelope as envelope
    import n2s.realize as realize
    from n2s.netlist import parse_top
    from n2s.config import profile
    from n2s.place import Placement,analyze_devices
    from n2s.recognize import recognize
    from n2s.route import RouteResult
    from n2s.routers import ROUTERS
    cfg=profile('r3').replace(containers='off')
    cfg=cfg.replace(representation=replace(cfg.representation,rail_bus=True))
    source=parse_top('R1 a vdd 1k\n','synthetic',profile='r3',title=False)
    pl=Placement(row={'R1':0},col={'R1':0},info=analyze_devices(source)[0],n_rows=1,n_cols=1)
    contract=CaptionContentContract('a'*64,'b'*64,'fixture',renderer_fingerprint(),())
    plan=envelope.CaptionEnvelopePlan(contract.fingerprint,'c'*64,contract.renderer_fingerprint,guard)
    monkeypatch.setattr(envelope,'plan_caption_envelopes',lambda *a:plan)
    if bus_edges is not None:
        def fake_bus(sch,jobs,rs,blocked,avoid,rail_text,k_rail,buses,nid,**kw):
            buses['bus']=(set(bus_edges),set())
            return jobs,nid
        monkeypatch.setattr(realize,'_rail_buses',fake_bus)
    called=[]
    class ReachedRouter(Exception):
        pass
    def fake_router(terms,blocked,bounds,reserved,rcfg,**ctx):
        called.append(ctx['caption_guard'])
        if not failed:
            raise ReachedRouter
        return RouteResult(failed={'a':list(next(iter(terms.values())))},
                           router=Router(bounds,blocked,caption_guard=ctx['caption_guard']))
    monkeypatch.setitem(ROUTERS,'anchor',fake_router)
    def invoke():
        return realize.realize(source,pl,recognize(source,cfg=cfg),cfg=cfg,
                               caption_block_clearance='preserve_envelope',caption_contract=contract)
    return invoke,called,ReachedRouter


@pytest.mark.parametrize('blocked',[False,True])
def test_realizer_prebuilt_bus_checked_before_router(monkeypatch,blocked):
    guard=index((1004,999,1006,1001) if blocked else (1100,1100,1110,1110))
    invoke,called,reached=synthetic_entry(monkeypatch,guard,bus_edges={((100,100),(101,100))})
    if blocked:
        with pytest.raises(CaptionRealizationRejected,match='fixed_bus') as caught:
            invoke()
        assert not caught.value.routed and not called
    else:
        with pytest.raises(reached):
            invoke()
        assert called==[guard]


def test_realizer_failed_route_cannot_create_new_emergency_label_cuts(monkeypatch):
    invoke,called,_=synthetic_entry(monkeypatch,index((1100,1100,1110,1110)),failed=True)
    with pytest.raises(CaptionRealizationRejected,match='unconnected') as caught:
        invoke()
    assert caught.value.routed and len(called)==1


def test_realizer_mandatory_pin_escape_rejected_before_router(monkeypatch):
    # Every possible pin escape is inside this intentionally enclosing fixture.
    invoke,called,_=synthetic_entry(monkeypatch,index((-1000,-1000,1000,1000)))
    with pytest.raises(CaptionRealizationRejected,match='pin_escape') as caught:
        invoke()
    assert not caught.value.routed and not called


def test_guarded_tree_join_negative_has_unguarded_positive_control():
    rt=Router((-3,-3,3,3),set())
    tree={(0,0)};degree={(0,0):2}
    for src in ((0,-1),(0,-2)):
        path=rt.search('n',Terminal('n',src,'D',()),tree,degree,{},max_expand=1)
        assert path is not None and path[-1]==(0,0)


@pytest.mark.parametrize('mutation',['stencil_foreground','stencil_width','root_hidden','layer_hidden',
    'layer_rotation','layer_opacity','layer_opacity_space','wrapper_transform','root_style','size'])
def test_raw_foreground_and_ancestor_controls(saved_fixture,mutation):
    import base64
    import urllib.parse
    import zlib
    from n2s.symbols import decode_stencil
    _,contract,xml=saved_fixture
    root=ET.fromstring(xml)
    model=root.find('.//mxGraphModel')
    device=root.find('.//object[@id="dev_R1"]/mxCell')
    layer=root.find('.//mxCell[@id="1"]')
    if mutation.startswith('stencil'):
        style=device.get('style');start=style.index('stencil(')+8;end=style.index(')',start)
        raw=decode_stencil(style[start:end])
        if mutation=='stencil_foreground':
            # Same name, size and pin constraints, but an actual stroke through
            # the caption's whitespace: LIB fallback must not erase this fact.
            raw=raw.replace('</foreground>','<path><move x="20" y="32"/><line x="45" y="32"/></path><stroke/></foreground>')
        else:
            raw=raw.replace('<foreground>','<foreground><strokewidth width="9"/>')
        encoded=urllib.parse.quote(raw,safe="-_.!~*'()")
        compressor=zlib.compressobj(9,zlib.DEFLATED,-15)
        payload=base64.b64encode(compressor.compress(encoded.encode())+compressor.flush()).decode()
        device.set('style',style[:start]+payload+style[end:])
    elif mutation=='root_hidden':
        root.find('.//object[@id="0"]').set('visible','0')
    elif mutation=='layer_hidden':
        layer.set('visible','0')
    elif mutation=='layer_rotation':
        layer.set('style','rotation=90;')
    elif mutation=='layer_opacity':
        layer.set('style','opacity=0;')
    elif mutation=='layer_opacity_space':
        layer.set('style',' opacity = 0 ;')
    elif mutation=='wrapper_transform':
        root.find('.//object[@id="dev_R1"]').set('transform','translate(0,10)')
    elif mutation=='root_style':
        model.set('style','opacity=0;')
    elif mutation=='size':
        device.find('mxGeometry').set('width','20.2')
    changed=ET.tostring(root,encoding='unicode')
    result=observe_saved_caption_envelopes(changed,contract)
    assert result['status']=='fail',result


def test_malformed_saved_bytes_fail_closed(saved_fixture):
    _,contract,_=saved_fixture
    assert observe_saved_caption_envelopes('<mxfile>',contract)['status']=='fail'


def test_guard_reference_and_empty_commit_fail_without_mutation():
    rt=Router((-2,-2,2,2),set(),caption_guard=index())
    with pytest.raises(AttributeError):
        rt.caption_guard=index()
    tree=set();degree={};edges=set();before=state(rt,tree,degree,edges)
    with pytest.raises(RoutingRejection,match='empty_path'):
        rt.commit('n',[],tree,degree,edges)
    assert state(rt,tree,degree,edges)==before


@pytest.mark.parametrize('height,clear',[(28.2,False),(28.20000001,False),(28.19999999,True)])
def test_v2_strict_decimal_contact_without_geometry_snapping(height,clear):
    assert index((20,30,40,50)).edge_clear((0,height),(60,height)) is clear


@pytest.mark.parametrize('sx,sy',[(1,1),(-1,1),(1,-1),(-1,-1)])
def test_v2_actual_miter_join_all_quadrants_and_positive_control(sx,sy):
    # The outer miter corner is (sx*.8,sy*.8). E begins .6px
    # from that corner in each axis, so actual stroke clearance sqrt(.72)<1.
    near=tuple((min(sx*1.4,sx*2.4),min(sy*1.4,sy*2.4),
                max(sx*1.4,sx*2.4),max(sy*1.4,sy*2.4)))
    guard=index(near);point=(0,0);neighbours=((-sx*10,0),(0,-sy*10))
    assert guard.edge_clear(neighbours[0],point)
    assert guard.edge_clear(point,neighbours[1])
    assert not guard.join_clear(point,neighbours)
    # .8px in each axis from the miter gives sqrt(1.28)>1.
    farther=(min(sx*1.6,sx*2.6),min(sy*1.6,sy*2.6),
             max(sx*1.6,sx*2.6),max(sy*1.6,sy*2.6))
    assert index(farther).join_clear(point,neighbours)


def test_v2_miter_endpoint_straight_duplicate_dot_contexts():
    guard=index((1.4,-2.4,2.4,-1.4));p=(0,0)
    assert guard.join_clear(p,((-10,0),))
    assert guard.join_clear(p,((-10,0),(-10,0)))
    assert guard.join_clear(p,((-10,0),(10,0)))
    assert not guard.join_clear(p,((-10,0),(0,10)))
    assert not guard.join_clear(p,((-10,0),(0,10),(10,0)))
    # Exact 1px from the miter patch fails, a strictly greater gap passes.
    assert not index((1.8,-1.8,2.8,-.8)).join_clear(p,((-10,0),(0,10)))
    assert index((1.80000001,-1.8,2.8,-.8)).join_clear(p,((-10,0),(0,10)))


def test_v2_prospective_path_bend_is_checked_before_atomic_commit():
    guard=index((1.4,-2.4,2.4,-1.4))
    blocked={(-2,1),(-2,2),(-1,1),(-1,2)}
    term=Terminal('n',(-2,0),'R',())
    for guarded in (False,True):
        rt=Router((-2,0,0,2),blocked,caption_guard=guard if guarded else None)
        path=rt.search('n',term,{(0,1)},{},{},max_expand=20)
        assert (path is None) is guarded


def test_v2_perpendicular_merged_edges_and_restore_are_atomic():
    guard=index((1.4,-2.4,2.4,-1.4))
    rt=Router((-3,-3,3,3),set(),caption_guard=guard)
    tree=set();degree={};edges=set()
    rt.commit('n',[(-1,0),(0,0)],tree,degree,edges)
    before=state(rt,tree,degree,edges)
    assert not rt._can_join('n',(0,0),'U',tree,degree,{},incoming=(0,1))
    with pytest.raises(RoutingRejection,match='miter'):
        rt.commit('n',[(0,1),(0,0)],tree,degree,edges)
    assert state(rt,tree,degree,edges)==before
    snap=list(_snapshot(rt,{'n':(edges,degree,[])}))
    snap[6]={'n':set(edges)|{((0,0),(0,1))}}
    with pytest.raises(RoutingRejection,match='miter'):
        _restore(rt,tuple(snap))
    assert state(rt,tree,degree,edges)==before


def test_v2_geometry_report_rejects_stale_v1_without_changing_content_version(saved_fixture):
    from n2s.caption_envelope import caption_report_matches,VERSION,OBSERVER_VERSION
    _,contract,xml=saved_fixture
    report=observe_saved_caption_envelopes(xml,contract)
    assert contract.version==VERSION=='whole_caption_envelope_v1'
    assert report['version']==OBSERVER_VERSION=='whole_caption_envelope_v2'
    assert caption_report_matches(report,xml,contract)
    assert not caption_report_matches({**report,'version':VERSION},xml,contract)
