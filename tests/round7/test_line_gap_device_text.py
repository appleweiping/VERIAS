"""Finite caption repair, tested on synthetic geometry rather than saved pilots."""
from copy import deepcopy
from dataclasses import replace
import xml.etree.ElementTree as ET

import pytest

from n2s import realize as R
from n2s.display import (Scene, TextCell, check_lines, rect_distance, scene_from_drawio,
                         text_box, visual_diagnostics)
from n2s.drawio import to_drawio, read_drawio
from n2s.font_ink import line_ink, font_provenance
from n2s.schematic import Inst, Schematic, Wire
from n2s.symbols import LIB, Symbol


def fixture(flip=False):
    s = Schematic('synthetic_caption',meta={'profile':'r3'})
    s.add(Inst('q',LIB['nmos4'],100,100,flipH=flip,dev='Q',
               label='Q\nlr=120n nr=1\nwr=600n',
               attrs={'n2s_name':'Q','n2s_kind':'nmos','n2s_p_lr':'120n',
                      'n2s_p_nr':'1','n2s_p_wr':'600n'}))
    x = 100 if flip else 140
    s.dots['d'] = (x,180,'a')
    s = read_drawio(to_drawio(s,writer='object'),scene=True)
    s.meta['profile']='r3'
    s.meta['text_refinement'] = {}
    return s


def xml(s):
    return to_drawio(s,writer='object')


def test_actual_font_and_anchor_extents_are_not_estimator_boxes():
    p = font_provenance()
    assert p['matched_sfnt_tables']>0 and p['font_path']
    start,end = line_ink('M10'),line_ink('M10',anchor='end')
    assert end[0]<start[0] and end[2]<start[2]
    assert start[2]-start[0]>21.6
    assert line_ink('wr=600n')[0]<0  # actual overhang, not assumed zero


@pytest.mark.parametrize('raw,want',[
    ('a=1 b={X + Y} c="Upper value"',['a=1','b={X + Y}','c="Upper value"']),
    ("x='a \\' b' y=(p + (q))",["x='a \\' b'",'y=(p + (q))']),
    ('a=[1 2] (+3)',['a=[1 2]','(+3)']),
    ('a={b)',None),('a="b',None),('a=(b',None)])
def test_expression_tokens_preserve_every_literal(raw,want):
    assert R._caption_tokens(raw)==want


def test_only_one_unpack_variant_with_original_case_order_and_hidden_count():
    i = fixture().insts['q']
    i.label = 'Q\nmodel=Nmod W=1u L=2u (+3)'
    layouts = R._caption_layouts(i,'spectre')
    assert layouts==[['Q','model=Nmod W=1u L=2u (+3)'],
                     ['Q','model=Nmod','W=1u','L=2u','(+3)']]
    i.label = 'Q\n'+' '.join(f'a{k}={k}' for k in range(8))
    assert len(R._caption_layouts(i))==1
    i.label='Q\nw={a + b} l=1u'
    # The existing parser cannot faithfully parse this expression. No parser
    # change or semantic repair is allowed just to create a new layout.
    assert len(R._caption_layouts(i))==1


@pytest.mark.parametrize('opts',[
    {'profile':None}, {'profile':'r2'}, {'profile':'r3','edge_fallback':True}])
def test_context_or_combined_options_rejected_before_mutation(opts):
    s=fixture()
    before=deepcopy(s)
    with pytest.raises(ValueError):
        R._refine_device_text(s,line_gap_fallback=True,caption_source_xml=xml(s),**opts)
    assert s==before


@pytest.mark.parametrize('extra',['fontFamily=Unknown;','rotation=90;','opacity=20;','fontStyle=1;',
                                 'align=unknown;','labelPosition=unknown;','strokeWidth=8;'])
def test_unknown_original_style_declines_before_legacy_mutation(extra):
    s=fixture()
    source=xml(s).replace('fontSize=12;','fontSize=12;'+extra)
    before=deepcopy(s)
    with pytest.raises(ValueError,match='unsupported'):
        R._refine_device_text(s,line_gap_fallback=True,profile='r3',caption_source_xml=source)
    assert s==before


def test_complex_html_and_missing_original_are_rejected():
    s=fixture()
    source=xml(s).replace('&lt;br&gt;','&lt;b&gt;',1)
    before=deepcopy(s)
    for raw in (source,None):
        with pytest.raises(ValueError):
            R._refine_device_text(s,line_gap_fallback=True,profile='r3',caption_source_xml=raw)
        assert s==before


def test_disabled_option_keeps_exact_legacy_bytes_and_metadata():
    a,b=fixture(),fixture()
    R._refine_device_text(a)
    R._refine_device_text(b,line_gap_fallback=False,profile='r3')
    assert xml(a)==xml(b) and a.meta==b.meta


@pytest.mark.parametrize('flip',[False,True])
def test_finite_synthetic_repair_has_positive_owner_and_dot_ink_clearance(flip):
    s=fixture(flip)
    before=deepcopy(s)
    R._refine_line_gap_captions(s)
    record=s.meta['text_refinement']['line_gap_fallback']['cells'][0]
    assert record['accepted'] and record['proposals_checked']<=64
    assert not any(l.reasons for l in check_lines(scene_from_drawio(xml(s)))['q'])
    i=s.insts['q']
    _,box,_,ink=R._caption_line_geometry(i)
    assert R._caption_ink_clear(box[0],box[1],ink,R._caption_ink_obstacles(s,'q'))
    actual=read_drawio(xml(s),scene=True).insts['q']
    assert actual.bbox()==before.insts['q'].bbox()
    assert actual.pin_map==before.insts['q'].pin_map
    assert {p:actual.pin_xy(p) for p in actual.sym.pins}=={
        p:before.insts['q'].pin_xy(p) for p in before.insts['q'].sym.pins}
    assert R._caption_tokens(actual.label)==R._caption_tokens(before.insts['q'].label)
    assert s.wires==before.wires and s.dots==before.dots


def test_crowded_scene_retains_text_and_offsets_without_hidden_tokens():
    s=fixture()
    s.add(Inst('wall',Symbol('wall',500,500,{}),-100,-100,dev='wall'))
    before=deepcopy(s.insts['q'])
    R._refine_line_gap_captions(s)
    assert s.insts['q']==before
    rec=s.meta['text_refinement']['line_gap_fallback']['cells'][0]
    assert not rec['accepted'] and rec['proposals_checked']<=64


def test_g4_intervals_satisfy_independent_original_distance_check():
    s=fixture()
    scene=scene_from_drawio(xml(s))
    i=s.insts['q']
    _,box,estimated,ink=R._caption_line_geometry(i)
    w,h=box[2]-box[0],box[3]-box[1]
    for side,x,g in R._caption_gap_xs(scene,scene.bodies['q'],box,ink):
        for lo,hi in R._caption_y_intervals(scene,'q',x,g,w,h,estimated,ink,[],box[1]):
            t=(lo+hi)/2
            whole=(x,t,x+w,t+h)
            own=rect_distance(whole,scene.bodies['q'])
            assert own==pytest.approx(g) and own<=40
            assert all(rect_distance(whole,b)-own>=4-1e-8 for k,b in scene.bodies.items() if k!='q')


def test_positive_ink_gate_includes_wire_width_and_owner():
    ink=[(0,0,10,9)]
    narrow=[(20-.8,0,20+.8,40)]
    assert not R._caption_ink_clear(9.3,0,ink,narrow)
    assert R._caption_ink_clear(8.2,0,ink,narrow)
    assert not R._caption_ink_clear(8.2,0,ink,[(20-1.6,0,20+1.6,40)])


def test_wire_gap_x_list_is_deterministic_and_capped_before_checks():
    s=fixture()
    s.wires=[Wire(str(k),[(0,y),(80,y),(80,y+1)]) for k,y in enumerate(range(80,240,4))]
    s.wires += [Wire('right',[(180,y),(400,y)]) for y in range(80,240,4)]
    scene=scene_from_drawio(xml(s))
    _,box,_,ink=R._caption_line_geometry(s.insts['q'])
    a=R._caption_gap_xs(scene,scene.bodies['q'],box,ink)
    assert a==R._caption_gap_xs(scene,scene.bodies['q'],box,ink) and len(a)<=16
    assert all(0<=g<=40 for side,x,g in a)


def test_two_layouts_sixteen_x_two_intervals_exhaust_exact_budget(monkeypatch):
    s=fixture()
    monkeypatch.setattr(R,'_caption_gap_xs',lambda *a:[('right',142+k/10,2+k/10) for k in range(16)])
    monkeypatch.setattr(R,'_caption_y_intervals',lambda *a:[(0,10),(20,30)])
    R._refine_line_gap_captions(s)
    rec=s.meta['text_refinement']['line_gap_fallback']['cells'][0]
    assert rec['layout_count']==2 and rec['proposals_checked']==64
    assert [p['index'] for p in rec['proposals']]==list(range(64))


def test_interval_midpoint_is_quantized_before_actual_checks(monkeypatch):
    s=fixture()
    monkeypatch.setattr(R,'_caption_gap_xs',lambda *a:[('right',142.123,2.123)])
    monkeypatch.setattr(R,'_caption_y_intervals',lambda *a:[(1.2341,1.2351)])
    R._refine_line_gap_captions(s)
    props=s.meta['text_refinement']['line_gap_fallback']['cells'][0]['proposals']
    assert props and all(p['top']==1.235 for p in props)


def test_explicit_r3_cannot_override_stored_r2():
    s=fixture()
    s.meta['profile']='r2'
    before=deepcopy(s)
    with pytest.raises(ValueError,match='explicit R3'):
        R._refine_device_text(s,line_gap_fallback=True,profile='r3',caption_source_xml=xml(s))
    assert s==before


@pytest.mark.parametrize('version',['2','unknown'])
def test_explicit_r3_cannot_promote_noncanonical_source(version):
    s=fixture()
    raw=xml(s).replace('n2s_version="3"',f'n2s_version="{version}"')
    before=deepcopy(s)
    with pytest.raises(ValueError,match='canonical R3'):
        R._refine_device_text(s,line_gap_fallback=True,profile='r3',caption_source_xml=raw)
    assert s==before


@pytest.mark.parametrize('field',['geometry','label','attrs','wire'])
def test_original_xml_must_bind_actual_object_before_mutation(field):
    s=fixture()
    raw=xml(s)
    if field=='geometry': s.insts['q'].x+=1
    elif field=='label': s.insts['q'].label+='0'
    elif field=='attrs': s.insts['q'].attrs['n2s_p_wr']='700n'
    else: s.wires.append(Wire('a',[(0,0),(20,0)]))
    before=deepcopy(s)
    with pytest.raises(ValueError,match='does not match'):
        R._refine_device_text(s,line_gap_fallback=True,profile='r3',caption_source_xml=raw)
    assert s==before


def test_noncanonical_original_wire_width_is_rejected():
    s=fixture()
    s.wires=[Wire('x',[(0,0),(20,0)])]
    raw=xml(s).replace('edgeStyle=none;strokeWidth=1.6;','edgeStyle=none;strokeWidth=3.2;')
    before=deepcopy(s)
    with pytest.raises(ValueError,match='wire stroke'):
        R._refine_device_text(s,line_gap_fallback=True,profile='r3',caption_source_xml=raw)
    assert s==before


def test_italic_obstacle_font_failure_precedes_legacy_mutation(monkeypatch):
    from n2s import font_ink
    s=fixture()
    s.add(Inst('note',Symbol('annotation',10,10,{}),10,10,role='annot',
               label='unique_italic_annotation_preflight',attrs={'n2s_annot':'net'}))
    s=read_drawio(xml(s),scene=True)
    s.meta['profile']='r3'
    source=xml(s)
    before=deepcopy(s)
    original=font_ink.font_provenance
    def unavailable(italic=False):
        if italic:
            raise ValueError('italic font resolution unavailable')
        return original(italic)
    monkeypatch.setattr(font_ink,'font_provenance',unavailable)
    font_ink.line_ink.cache_clear()
    with pytest.raises(ValueError,match='scene glyph/font'):
        R._refine_device_text(s,line_gap_fallback=True,profile='r3',caption_source_xml=source)
    assert s==before


def test_full_scene_primitive_validation_precedes_legacy_mutation(monkeypatch):
    s=fixture()
    source=xml(s)
    before=deepcopy(s)
    construct=R._caption_ink_obstacles
    seen=[]
    def unsupported_obstacle(scene,target):
        seen.append(target)
        copy=deepcopy(scene)
        copy.insts['q'].sym.prims.append(('unsupported_primitive',()))
        return construct(copy,target)
    monkeypatch.setattr(R,'_caption_ink_obstacles',unsupported_obstacle)
    with pytest.raises(ValueError,match='scene glyph/font'):
        R._refine_device_text(s,line_gap_fallback=True,profile='r3',caption_source_xml=source)
    assert seen==[None] and s==before


def test_transparent_text_card_border_is_an_actual_ink_obstacle():
    s=Schematic('card')
    s.add(Inst('card',Symbol('card',40,30,{}),100,200,role='legend',label=''))
    obstacles=R._caption_ink_obstacles(s,None)
    assert (99.6,199.6,140.4,200.4) in obstacles
    # Crossing the actual top border fails; an empty transparent interior does
    # not become a fictitious filled rectangle.
    assert not R._caption_ink_clear(110,200,[(0,0,10,2)],obstacles)
    assert R._caption_ink_clear(110,210,[(0,0,10,2)],obstacles)
