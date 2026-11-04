"""Finite post-legacy annotation positions preserve the selected electrical drawing."""
from copy import deepcopy
import hashlib
from pathlib import Path

import pytest

from n2s.drawio import read_drawio, to_drawio
from n2s.net_annotations import annotate_net_names, is_net_annotation
from n2s.schematic import Inst, Schematic, Wire
from n2s.symbols import Symbol

FIXTURE=Path(__file__).parent/'fixtures/annotation_pilot03_selected.drawio'


def counterexample():
    s=Schematic('counterexample')
    s.wires=[Wire('RENAMED',[(1610,510),(1520,510)]),Wire('ALIEN',[(1550,460),(1550,560)])]
    s.add(Inst('obstacle',Symbol('obstacle',40,60,{},[]),1610,480,role='legend'))
    return s


def annotation_geometry(s):
    return {k:(i.bbox(),i.label,dict(i.attrs)) for k,i in s.insts.items() if is_net_annotation(i)}


def test_actual_selected_root_preserves_legacy18_and_electrical_geometry():
    raw=FIXTURE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='4ddbf025aa4fe910f320a980a6bff705e8d352df63c5eb6c83aeafbcfffd2738'
    original=read_drawio(raw.decode(),'actual03')
    legacy=deepcopy(original)
    old=annotate_net_names(legacy)
    assert old['unplaced']==['VPULSED'] and len(old['placed'])==18
    s=deepcopy(original)
    before=deepcopy(s)
    rec=annotate_net_names(s,position_fallback='thirds')
    assert not rec['unplaced'] and len(rec['placed'])==19
    assert rec['position_fallback']['legacy_result']==old
    assert {k:annotation_geometry(s)[k] for k in old['placed'].values()}==annotation_geometry(legacy)
    new=rec['position_fallback']['placed']['VPULSED']
    assert new['fraction']==1/3 and new['side']=='above'
    assert new['bbox']==(1558,495,1602,507)
    assert s.wires==before.wires and s.dots==before.dots
    assert {k:i for k,i in s.insts.items() if not is_net_annotation(i)}==before.insts
    saved=read_drawio(to_drawio(s),'saved')
    assert saved.insts[new['cell_id']].bbox()==new['bbox']
    first=annotation_geometry(saved)
    annotate_net_names(saved,position_fallback='thirds')
    assert annotation_geometry(saved)==first


def test_renamed_90px_counterexample():
    s=counterexample()
    assert annotate_net_names(s,nets={'RENAMED'})['unplaced']==['RENAMED']
    rec=annotate_net_names(s,nets={'RENAMED'},position_fallback='thirds')
    assert not rec['unplaced']
    assert rec['position_fallback']['placed']['RENAMED']['bbox']==(1558,495,1602,507)


@pytest.mark.parametrize('mode',['blocked','alien','short'])
def test_thirds_never_waive_existing_collision_rules(mode):
    s=counterexample()
    if mode=='blocked':s.add(Inst('cover',Symbol('cover',120,100,{},[]),1500,460,role='legend'))
    elif mode=='alien':s.wires.append(Wire('ALIEN2',[(1580,480),(1580,540)]))
    else:s.wires=[Wire('RENAMED',[(0,0),(1,0)]),Wire('ALIEN',[(0,4),(1,4)])]
    rec=annotate_net_names(s,nets={'RENAMED'},position_fallback='thirds')
    assert rec['unplaced']==['RENAMED']
    f=rec['position_fallback']
    assert f['attempted']==['RENAMED'] and not f['placed'] and f['still_unplaced']==['RENAMED']
    assert all(not a['accepted'] for a in f['attempts'])


def test_vertical_candidates_keep_original_side_order(monkeypatch):
    # Restrict legal space to one known thirds-right position, independently of legacy positions.
    import n2s.net_annotations as annotations
    s=Schematic('vertical');s.wires=[Wire('vertical',[(0,90),(0,0)])]
    s.add(Inst('frame_extent',Symbol('extent',1,1,{},[]),100,100,role='helper'))
    monkeypatch.setattr(annotations,'_obstacles',lambda _:[(-100,-100,1,200),(1,-100,100,50),(1,70,100,200)])
    rec=annotate_net_names(s,position_fallback='thirds')
    chosen=rec['position_fallback']['placed']['vertical']
    assert chosen['fraction']==1/3 and chosen['side']=='right'
    assert chosen['bbox']==(3,54,53,66)


def test_saved_rounding_is_checked_before_acceptance(monkeypatch):
    import n2s.net_annotations as annotations
    s=Schematic('rounding');s.wires=[Wire('X',[(0,0),(90,0)])]
    # Make every legacy position unavailable. Raw x=24.4 would have >7 clearance,
    # but its actual saved x=24 lies only7px from the alien wire and must fail.
    def candidates(seg,w,h,fracs=annotations.FRACS):
        if fracs==annotations.FRACS:
            yield (-1000,-1000,-992,-988)
        else:
            yield (24.4,-15,32.4,-3)
    monkeypatch.setattr(annotations,'_candidates',candidates)
    s.wires.append(Wire('ALIEN',[(17,-30),(17,20)]))
    rec=annotate_net_names(s,nets={'X'},position_fallback='thirds')
    assert rec['unplaced']==['X']
    attempt=rec['position_fallback']['attempts'][0]
    assert attempt['bbox']==(24,-15,32,-3) and attempt['rejection']=='other_wire'


def test_default_explicit_off_unknown_option_and_id_slot_stability():
    original=counterexample()
    a,b=deepcopy(original),deepcopy(original)
    assert annotate_net_names(a)==annotate_net_names(b,position_fallback=None)
    assert to_drawio(a)==to_drawio(b)
    with pytest.raises(ValueError,match='position_fallback'):
        annotate_net_names(b,position_fallback='dense')
    s=counterexample()
    s.add(Inst('netname_0',Symbol('existing',1,1,{},[]),1700,600,role='legend'))
    rec=annotate_net_names(s,nets={'RENAMED'},position_fallback='thirds')
    assert rec['placed']['RENAMED']=='netname_0_fallback_1'
    assert s.insts['netname_0'].role=='legend'


def test_fallback_cannot_preempt_a_later_segments_legacy_success():
    original=counterexample()
    original.wires.append(Wire('RENAMED',[(2000,510),(2080,510)]))
    a,b=deepcopy(original),deepcopy(original)
    old=annotate_net_names(a,nets={'RENAMED'})
    rec=annotate_net_names(b,nets={'RENAMED'},position_fallback='thirds')
    assert not old['unplaced']
    assert annotation_geometry(a)==annotation_geometry(b)
    assert b.insts[rec['placed']['RENAMED']].bbox()==(2018,495,2062,507)
    assert rec['position_fallback']['attempted']==[]
