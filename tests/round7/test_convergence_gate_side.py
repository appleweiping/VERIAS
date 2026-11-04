"""A100 changes only explicitly armed, source-validated sink gate precedences."""
from copy import deepcopy
from dataclasses import asdict
from types import SimpleNamespace as NS

import pytest

from n2s.intent import Intent, converging_paths
from probe.m3 import place


def fixture(monkeypatch, extra=None, rename=lambda x: x):
    def device(name, kind, **pins):
        return NS(name=rename(name), kind=kind, model='gate' if kind == 'subckt' else kind,
                  pin_names=[], pins={r: rename(n) for r, n in pins.items()})
    ds = [device('pa','nmos',g='u',d='a',s='lo',b='lo'),
          device('pb','nmos',g='v',d='b',s='lo',b='lo'),
          device('ga','subckt',i='a',o='oa',vdd='hi',gnd='lo'),
          device('gb','subckt',i='b',o='ob',vdd='hi',gnd='lo'),
          device('upper','pmos',g='oa',d='out',s='hi',b='hi'),
          device('lower','nmos',g='ob',d='out',s='lo',b='lo')]
    gio = {rename(g): (('i',), ('o',), ('vdd','gnd')) for g in ('ga','gb')}
    members = {'A':[rename('pa')], 'B':[rename('pb')], 'S':[d.name for d in ds[2:]]}
    if extra:
        d, stage = extra(device)
        ds.append(d)
        members.setdefault(stage, []).append(d.name)
    c = NS(devices=ds, interface=NS(source='inferred',ports=[]), subckts={})
    h = NS(units={s:NS(devices=xs) for s,xs in members.items()},stage_ids=list(members),
           stage_of={x:s for s,xs in members.items() for x in xs},
           devices_of=lambda stages:[x for s in stages for x in members[s]])
    ctx = NS(c=c,h=h,by={d.name:d for d in ds},rank={d.name:i for i,d in enumerate(ds)},
             rm=NS(supply={rename('hi')},ground={rename('lo')}))
    monkeypatch.setattr('n2s.cell_symbols.gate_pins',lambda _:gio)
    assert converging_paths(ctx,Intent(),{rename('hi'),rename('lo')},infer_undeclared=True)
    # Preserve actual LeafSpec.prec, but bypass unrelated solver configuration in this focused fixture.
    monkeypatch.setattr(place,'leaf_spec',lambda ctx,devs,pairs,seed,mode,**kw:
                        place.LeafSpec(members=tuple(devs),prec=kw['prec']))
    a = NS(source='intent_converge',satellites=(),partition=(('A',),('S',),('B',)),
           mirror=set(),col_mode='level',blocks_in_band=lambda:range(3))
    return ctx,a,gio


def specs(ctx,a):
    return place.block_leaf_specs(ctx,a,None,0)


@pytest.mark.parametrize('mirrored',[False,True])
def test_a_b_world_order_converts_to_local_exactly_once(monkeypatch,mirrored):
    ctx,a,_=fixture(monkeypatch)
    before=deepcopy(ctx.c)
    assert place.arm_inferred_convergence_gate_side(ctx)
    if mirrored:a.mirror.add(1)
    p=specs(ctx,a)[1].prec
    aworld=(('ga',),('upper',)); bworld=(('lower',),('gb',))
    assert (aworld[::-1] if mirrored else aworld) in p
    assert (bworld[::-1] if mirrored else bworld) in p
    assert ctx.c==before
    report=ctx._r7_convergence_gate_side_report
    assert report['gates']['ga']['side']=='A' and report['gates']['gb']['side']=='B'
    assert report['gates']['gb']['world_order']==bworld
    # Existing orientation follows actual placed readers, rather than a forced flip.
    pl=NS(col={'ga':0,'upper':1,'gb':3,'lower':2},flipH={})
    place._face_glyphs(ctx,pl)
    assert pl.flipH['ga'] is False and pl.flipH['gb'] is True


@pytest.mark.parametrize('kind',['passive','unknown','second_driver','external'])
def test_all_output_incidences_and_external_readers_are_checked(monkeypatch,kind):
    def extra(d):
        if kind=='passive':return d('extra','cap',p='ob',n='lo'),'S'
        if kind=='unknown':return d('extra','subckt',p0='ob'),'S'
        if kind=='second_driver':return d('extra','nmos',g='b',d='ob',s='lo',b='lo'),'S'
        return d('extra','nmos',g='ob',d='other',s='lo',b='lo'),'S'
    ctx,a,_=fixture(monkeypatch,extra=extra)
    if kind=='external':
        # Deliberately incomplete block: classification must inspect every circuit reader.
        complete=ctx.h.devices_of
        ctx.h.devices_of=lambda stages:[x for x in complete(stages) if x!='extra']
    old=specs(ctx,a)
    assert place.arm_inferred_convergence_gate_side(ctx)
    assert specs(ctx,a)==old
    record=ctx._r7_convergence_gate_side_report['gates']['gb']
    assert not record['applied']
    assert record['decline_reason']==('external_reader' if kind=='external' else 'unsupported_output_incidence')


@pytest.mark.parametrize('kind',['mixed','absent'])
def test_mixed_or_absent_sink_sides_keep_legacy_order(monkeypatch,kind):
    ctx,a,_=fixture(monkeypatch)
    members,left,right=ctx._r7_converge_sink
    right=tuple(x for x in right if x!='lower')
    if kind=='mixed':left=left+('lower',)
    ctx._r7_converge_sink=(members,left,right)
    old=specs(ctx,a)
    assert place.arm_inferred_convergence_gate_side(ctx)
    assert specs(ctx,a)==old
    assert ctx._r7_convergence_gate_side_report['gates']['gb']['decline_reason']=='mixed_or_absent_sink_side'


@pytest.mark.parametrize('change',['missing','stale_pins','stale_roles','stale_report','stale_sink',
                                    'declared_empty','declared_nonempty'])
def test_missing_or_stale_authority_declines(monkeypatch,change):
    ctx,a,gio=fixture(monkeypatch)
    if change=='missing':
        del ctx._r7_convergence_report
        assert not place.arm_inferred_convergence_gate_side(ctx)
        return
    if change.startswith('declared'):
        ctx.c.interface.source='declared'
        if change=='declared_nonempty':ctx.c.interface.ports=[NS(name='u')]
        assert not place.arm_inferred_convergence_gate_side(ctx)
        return
    assert place.arm_inferred_convergence_gate_side(ctx)
    if change=='stale_pins':ctx.by['lower'].pins['g']='different'
    elif change=='stale_roles':gio['gb']=(('i','o'),('o',),('vdd','gnd'))
    elif change=='stale_report':ctx._r7_convergence_report['reachability']['u'].remove('upper')
    else:ctx._r7_converge_sink=(ctx._r7_converge_sink[0],('ga',),('gb',))
    specs(ctx,a)
    assert not ctx._r7_convergence_gate_side_report['effective']
    assert ctx._r7_convergence_gate_side_report['decline_reason'].startswith('stale_inferred_evidence')


def test_default_off_and_non_sink_keys_and_metadata_unchanged(monkeypatch):
    ctx,a,_=fixture(monkeypatch)
    original={b:asdict(s) for b,s in specs(ctx,a).items()}
    assert not hasattr(ctx,'_r7_convergence_gate_side_report')
    assert not place.arm_inferred_convergence_gate_side(ctx,enabled=False)
    assert {b:asdict(s) for b,s in specs(ctx,a).items()}==original
    assert not hasattr(ctx,'_r7_convergence_gate_side_report')
    assert place.arm_inferred_convergence_gate_side(ctx)
    a.source='intent_flat'
    with_arm=specs(ctx,a)
    del ctx._r7_convergence_gate_side_arm
    assert specs(ctx,a)==with_arm


def test_renaming_preserves_side_convention(monkeypatch):
    rename=lambda x:'renamed_'+x[::-1]
    ctx,a,_=fixture(monkeypatch,rename=rename)
    assert place.arm_inferred_convergence_gate_side(ctx)
    p=specs(ctx,a)[1].prec
    assert ((rename('lower'),),(rename('gb'),)) in p


@pytest.mark.parametrize('field',['anchors','incidences','reachability','cones','sink'])
def test_incomplete_inferred_report_cannot_arm(monkeypatch,field):
    ctx,_,_=fixture(monkeypatch)
    del ctx._r7_convergence_report[field]
    assert not place.arm_inferred_convergence_gate_side(ctx)


def test_preexisting_internal_topology_change_cannot_arm_stale_report(monkeypatch):
    ctx,_,_=fixture(monkeypatch)
    # Anchor incidences remain identical; full reachability still detects the stale report.
    ctx.by['lower'].pins['g']='a'
    assert not place.arm_inferred_convergence_gate_side(ctx)
    assert ctx._r7_convergence_gate_side_report['decline_reason']=='stale_reachability_or_cones'


def test_gate_without_readers_keeps_old_spec(monkeypatch):
    ctx,a,_=fixture(monkeypatch)
    ctx.by['lower'].pins['g']='b'
    assert converging_paths(ctx,Intent(),{'hi','lo'},infer_undeclared=True)
    original=specs(ctx,a)
    assert place.arm_inferred_convergence_gate_side(ctx)
    assert specs(ctx,a)==original
    assert ctx._r7_convergence_gate_side_report['gates']['gb']['decline_reason']=='no_actual_readers'


def test_non_sink_gate_retains_legacy_precedence(monkeypatch):
    ctx,a,_=fixture(monkeypatch)
    ctx.h.units['S'].devices.remove('ga')
    ctx.h.units['A'].devices.append('ga')
    ctx.h.stage_of['ga']='A'
    assert converging_paths(ctx,Intent(),{'hi','lo'},infer_undeclared=True)
    old=specs(ctx,a)[0]
    assert place.arm_inferred_convergence_gate_side(ctx)
    assert specs(ctx,a)[0]==old
    assert 'ga' not in ctx._r7_convergence_gate_side_report['gates']
