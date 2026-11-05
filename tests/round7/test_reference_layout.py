from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace as NS

import pytest

from n2s.place import Placement
from n2s.layout_contracts import ReferenceCandidateRejected
from probe.m3.reference_layout import plan_reference_layout, guard_reference_grid
from probe.m3.roles import PairSet
from test_reference_contract import context


def slots(ctx, prefix=False):
    r=ctx.reference_contract.records[0]; names=list(ctx.reference_contract.inventory)
    rows={n:i+2 for i,n in enumerate(names)}
    for n in (r.reference,*r.outputs):rows[n]=0
    cols={n:2 for n in names};cols[r.outputs[0]]=0 if prefix else 2;cols[r.outputs[1]]=4;cols[r.reference]=6
    pl=Placement(rows,cols,info=deepcopy(ctx.infos),n_rows=max(rows.values())+1,n_cols=7)
    pl.flipH={n:False for n in names};pl.flipH[r.reference]=True
    pl.flipV={n:False for n in names}
    state=NS(pairs=PairSet(frozenset(),frozenset()),fixed=None,arr=None,leaves={},seed=0,flips={})
    return pl,{},dict.fromkeys(names,0),state


@pytest.mark.parametrize('dual',[True,False])
@pytest.mark.parametrize('prefix',[True,False])
def test_atomic_existing_gap_and_prefix(dual,prefix):
    ctx,cfg,_,_=context(dual);pl,geom,groups,state=slots(ctx,prefix);before=deepcopy(pl)
    out,g,b=plan_reference_layout(ctx,state,pl,geom,groups,cfg)
    ref=ctx.reference_contract.records[0].reference
    assert pl==before and out.row==pl.row
    assert out.col[ref]==(0 if prefix else 1)
    for d in set(pl.col)-{ref}:assert out.col[d]-pl.col[d]==int(prefix)
    assert b==groups
    guard_reference_grid(ctx,state,out,g,b,cfg)
    assert plan_reference_layout(ctx,state,out,g,b,cfg)==(out,g,b)
    out.col[ref]+=1
    with pytest.raises(ReferenceCandidateRejected,match='stale_geometry'):
        plan_reference_layout(ctx,state,out,g,b,cfg)


@pytest.mark.parametrize('bad',['row','negative','fraction','bool','pair','align','unknown','horizontal'])
def test_candidate_errors_keep_required_and_original_unchanged(bad):
    ctx,cfg,_,_=context();pl,g,b,state=slots(ctx);r=ctx.reference_contract.records[0]
    if bad=='row':pl.row[r.reference]=1
    elif bad=='negative':pl.col[r.reference]=-1
    elif bad=='fraction':pl.col[r.reference]=1.2
    elif bad=='bool':pl.col[r.reference]=True
    elif bad=='pair':state.pairs=PairSet(frozenset({(r.reference,r.outputs[0])}),frozenset())
    elif bad=='align':pl.align=[('pin_to_pin',r.reference)]
    elif bad=='unknown':pl.row.pop(r.reference)
    else:pl.info[r.reference].vertical=False
    before=deepcopy(pl)
    with pytest.raises(ReferenceCandidateRejected):plan_reference_layout(ctx,state,pl,g,b,cfg)
    assert ctx.reference_contract.status=='required' and before==pl


def test_post_bridge_movement_and_facing_fail_closed():
    ctx,cfg,_,_=context();pl,g,b,state=slots(ctx)
    out,g,b=plan_reference_layout(ctx,state,pl,g,b,cfg)
    ref=ctx.reference_contract.records[0].reference
    out.flipH[ref]=False
    with pytest.raises(ReferenceCandidateRejected,match='orientation_conflict'):
        guard_reference_grid(ctx,state,out,g,b,cfg)
    out.flipH[ref]=True;out.col[ref]=99
    with pytest.raises(ReferenceCandidateRejected,match='reference_not_left'):
        guard_reference_grid(ctx,state,out,g,b,cfg)


def test_same_geometry_under_changed_configuration_cannot_reuse_binding():
    ctx,cfg,_,_=context();pl,g,b,state=slots(ctx)
    out,g,b=plan_reference_layout(ctx,state,pl,g,b,cfg)
    guard_reference_grid(ctx,state,out,g,b,cfg)
    with pytest.raises(ReferenceCandidateRejected,match='stale_geometry_binding'):
        plan_reference_layout(ctx,state,out,g,b,replace(cfg,bulk4=not cfg.bulk4))
