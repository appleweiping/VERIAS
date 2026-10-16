"""Actual writer geometry, preserved symmetry, and bounded quality selection."""
from types import SimpleNamespace
from pathlib import Path

import pytest

from n2s.display import LineCheck, scene_from_drawio, text_box, visual_diagnostics
from n2s.drawio import read_drawio, to_drawio
from n2s.place import Placement
from n2s.realize import _expand_for_text, _label_box, _rail_text_clear, _refine_device_text
from n2s.schematic import Inst, Schematic, Wire
from n2s.selection_quality import filter_candidates
from n2s.symbols import LIB


@pytest.mark.parametrize('symbol', ['res_v', 'cap_v', 'vsrc', 'isrc', 'vcvs', 'vccs', 'cccs', 'ccvs'])
@pytest.mark.parametrize('flip', [False, True])
def test_vertical_device_mirror_reflects_saved_text_box_and_keeps_text_upright(symbol, flip):
    from probe.m3.drawing import mirror_schematic
    i=Inst('d',LIB[symbol],120,200,flipH=flip,dev='d',label='d\nvalue=100p\nm=10',
           attrs={'n2s_label_dy':'-6'})
    sch=Schematic('mirror');sch.add(i)
    before=next(t for t in scene_from_drawio(to_drawio(sch,writer='object')).texts if t.id=='d')
    mirrored=mirror_schematic(sch)
    after=next(t for t in scene_from_drawio(to_drawio(mirrored,writer='object')).texts if t.id=='d')
    axis=2*i.x+i.sym.w
    a,b,c,d=text_box(before)
    assert text_box(after)==pytest.approx((axis-c,b,axis-a,d))
    assert after.lines==before.lines==['d','value=100p','m=10']
    assert text_box(after)==pytest.approx(_label_box(mirrored.insts['d']))
    for pin in i.sym.pins:
        x,y=i.pin_xy(pin)
        assert mirrored.insts['d'].pin_xy(pin)==pytest.approx((axis-x,y))


@pytest.fixture(scope='module')
def linear_mirror_case():
    from n2s.search import arrangement_context
    from scripts.run_align_deepseek import load_item
    from probe.m3.drawing import mirror_schematic, centres, needs_mirror
    root=Path(__file__).parent/'fixtures'/'readability'
    ctx=arrangement_context(load_item(root/'linear_equalizer.sp'),seed_block=100)
    old_xml=(root/'linear_equalizer_mirrored.drawio').read_text(encoding='utf-8')
    # This is the actual selected candidate after the faulty direction mirror.
    # Reflect geometry back to its pre-normalization orientation, without search.
    candidate=mirror_schematic(read_drawio(old_xml,scene=True))
    assert needs_mirror(centres(candidate),ctx.z.direction)
    return ctx,old_xml,candidate


def test_actual_linear_mirror_saved_file_preserves_readability(linear_mirror_case,tmp_path):
    from n2s.config import profile
    from n2s.pipeline import evaluate
    from probe.m3.drawing import normalize
    ctx,old_xml,candidate=linear_mirror_case
    old=evaluate(ctx.c,read_drawio(old_xml,scene=True),via_drawio=False,cfg=profile('r3'))
    assert old['verified'] and not old['visible_full'] and old['visual_severe']==3
    assert {(d['cell'],d['line']) for d in old['visual_details']}=={('dev_C4',1),('dev_C4',2),('dev_R3',1)}
    before=evaluate(ctx.c,candidate,cfg=profile('r3'))
    assert before['verified'] and before['visible_full'] and before['visual_severe']==0
    fixed,xml,mirrored,ok=normalize(ctx,candidate,ctx.z.direction,ctx.cfg)
    assert mirrored and ok
    path=tmp_path/'linear_equalizer_fixed.drawio';path.write_text(xml,encoding='utf-8')
    saved=read_drawio(path.read_text(encoding='utf-8'),scene=True)
    actual=evaluate(ctx.c,saved,via_drawio=False,cfg=profile('r3'))
    assert actual['verified'] and actual['visible_full'] and actual['visual_severe']==0
    assert actual['attr_preserved']==actual['attr_total']==56
    report=fixed.meta['direction_normalization_report']
    assert report['applied'] and report['reason']=='accepted' and not report['regressions']
    assert report['before']['visual_severe']==report['after']['visual_severe']==0
    # The fix changes only text placement, not the selected routed geometry.
    old_sch=read_drawio(old_xml)
    assert [w.pts for w in saved.wires]==[w.pts for w in old_sch.wires]
    assert saved.dots==old_sch.dots
    assert {k:i.bbox() for k,i in saved.insts.items()}=={k:i.bbox() for k,i in old_sch.insts.items()}


def test_direction_guard_rejects_actual_saved_text_collision(linear_mirror_case,monkeypatch):
    import probe.m3.drawing as drawing
    from n2s.config import profile
    from n2s.pipeline import evaluate
    ctx,old_xml,candidate=linear_mirror_case
    broken=read_drawio(old_xml,scene=True)
    # Reproduce the old writer's right-side passive labels on the reflected
    # geometry. Vertical two-terminal pins do not change with flipH.
    broken.insts['dev_C4'].flipH=False
    broken.insts['dev_R3'].flipH=False
    ev=evaluate(ctx.c,broken,cfg=profile('r3'))
    assert ev['verified'] and ev['visual_severe']==3
    monkeypatch.setattr(drawing,'mirror_schematic',lambda _:broken)
    kept,text,mirrored,ok=drawing.normalize(ctx,candidate,ctx.z.direction,ctx.cfg)
    assert kept is candidate and text is None and not mirrored and not ok
    report=kept.meta['direction_normalization_report']
    assert report['reason']=='visibility_regression' and report['electrical_verified']
    assert report['before']['visual_severe']==0 and report['after']['visual_severe']==3
    assert {(d['cell'],d['line']) for d in report['regressions']}=={('dev_C4',1),('dev_C4',2),('dev_R3',1)}


def test_direction_guard_rejects_warning_upgraded_to_severe_without_new_reason():
    from probe.m3.drawing import _visibility_regressions
    def report(margin):
        return visual_diagnostics({'a':[LineCheck('a',0,'m=1',(0,0,1,1),
            [f'G4: nearer to another symbol (margin {margin} px < 4)'])]})
    assert not _visibility_regressions(report(2.8),report(1.8))
    upgraded=_visibility_regressions(report(2.8),report(-0.2))
    assert len(upgraded)==1 and upgraded[0]['severity_increased']
    assert upgraded[0]['severity_before']=='warning' and upgraded[0]['severity_after']=='severe'
    assert upgraded[0]['added_reasons']==[]


@pytest.mark.parametrize('symbol,flip', [('res_v',False), ('cap_h',False), ('nmos3',False),
                                        ('nmos4',True), ('vsrc',False)])
def test_router_text_obstacle_equals_actual_saved_text(symbol,flip):
    # Long lines and multi-line values reproduce the formerly mismatched vertical
    # passive writer. Check the actual file scene, not a shared helper twice.
    i=Inst('d',LIB[symbol],120,200,flipH=flip,dev='d',label='d\nvalue=100p\nm=10')
    sch=Schematic('text');sch.add(i)
    actual=scene_from_drawio(to_drawio(sch,writer='object'))
    t=next(t for t in actual.texts if t.id=='d')
    assert text_box(t)==pytest.approx(_label_box(i))


def test_facing_text_expansion_preserves_pair_axis_and_rows():
    sch=Schematic('pair')
    sch.add(Inst('a',LIB['nmos3'],120,220,dev='a',label='a\nwidth=long_value'))
    sch.add(Inst('b',LIB['nmos3'],280,220,flipH=True,dev='b',label='b\nwidth=long_value'))
    sch.add(Inst('tail',LIB['nmos3'],200,360,dev='tail',label='tail\nm=1'))
    pl=Placement(row={'a':1,'b':1,'tail':2},col={'a':0,'b':2,'tail':1})
    _expand_for_text(sch,pl,80,140)
    a,b,t=(sch.insts[n] for n in ('a','b','tail'))
    assert _label_box(a)[2]+6<=_label_box(b)[0]
    assert a.y==b.y and a.x+b.x==2*t.x
    assert sch.meta['text_clearance']['extra_x_pitch']>0


def test_rail_glyph_moves_instead_of_weakening_ownership_margin():
    sch=Schematic('rail')
    d=Inst('m',LIB['nmos3'],650,760,dev='m',label='m\nw=12u\nm=1')
    sch.add(d)
    too_near=Inst('r',LIB['gnd'],680,830,role='gnd')
    farther=Inst('r',LIB['gnd'],680,850,role='gnd')
    assert not _rail_text_clear(too_near,sch)
    assert _rail_text_clear(farther,sch)


def test_margin_warning_does_not_erase_visibility_failure():
    warning=LineCheck('a',0,'m=1',(0,0,1,1),['G4: nearer to another symbol (margin 2.8 px < 4)'])
    ambiguous=LineCheck('b',0,'m=2',(0,0,1,1),['G4: nearer to another symbol (margin -0.2 px < 4)'])
    port=LineCheck('port',0,'out',(0,0,1,1),['G5: collides with wire'])
    result=visual_diagnostics({'a':[warning],'b':[ambiguous],'port':[port]})
    assert result['visual_severe']==2 and result['visual_warnings']==1
    assert not warning.ok


def test_bounded_text_repair_moves_text_without_touching_the_real_t_connection():
    from n2s.display import check_lines
    sch=Schematic('leaf')
    sch.add(Inst('m',LIB['pmos3'],250,250,dev='MP2',label='MP2\npmos_rvt\nnf=16'))
    sch.dots['dot5']=(290,320,'tail')
    sch.wires=[Wire('tail',[(290,310),(290,320),(330,320)]),Wire('tail',[(290,320),(250,320)])]
    original=[list(w.pts) for w in sch.wires];pins=dict(sch.insts['m'].sym.pins)
    before=check_lines(scene_from_drawio(to_drawio(sch,writer='object')))
    assert any(x.reasons for x in before['m'])
    _refine_device_text(sch)
    assert [w.pts for w in sch.wires]==original and sch.insts['m'].sym.pins==pins
    assert sch.dots['dot5']==(290,320,'tail') and sch.insts['m'].bbox()==(250,250,290,310)
    xml=to_drawio(sch,writer='object')
    assert all(x.ok for x in check_lines(scene_from_drawio(xml))['m'])
    reread=read_drawio(xml)
    assert abs(float(reread.insts['m'].attrs['n2s_label_dy']))<=12
    assert text_box(next(t for t in scene_from_drawio(xml).texts if t.id=='m'))==pytest.approx(_label_box(reread.insts['m']))


def test_quality_filter_rejects_large_label_or_area_tradeoffs_and_unverified():
    def c(idx,**kw):
        m=dict(verified=True,hard=0,J=10,Lw=2,area=1000,WL=500,B=10,K=10,S=12,
               visual_severe=3,visual_warnings=0);m.update(kw)
        return SimpleNamespace(idx=idx,m=m,KS=(m['K'],m['S'],idx))
    anchor=c(0)
    affordable=c(1,J=11,K=11,visual_severe=0)
    too_large=c(2,J=12,K=12,area=2100,visual_severe=0)
    too_labelled=c(3,Lw=5,visual_severe=0)
    corrupt=c(4,verified=False,J=0,K=0,visual_severe=0)
    chosen,record=filter_candidates([anchor,affordable,too_large,too_labelled,corrupt])
    assert chosen==[affordable]
    assert record['anchor']==0 and record['visual_severe']==0
