from copy import deepcopy
from dataclasses import replace

import pytest

from n2s.config import profile
from n2s.drawio import to_drawio, read_drawio
from n2s.layout_contracts import NoReferenceAdmissibleCandidate
from probe.m3 import place as P, search as S
from probe.m3.designer_search import DesignerPool
from probe.m3.unique_search import UniqueBudget
from test_reference_contract import context
from test_reference_layout import slots
from test_saved_reference_observer import saved


def pool_fixture(monkeypatch, bad=None):
    ctx,cfg,it,_=context();pl,g,b,state=slots(ctx)
    cfg=replace(cfg,body_final=False)
    if bad=='fixed':state.fixed=pl
    if bad=='row':pl.row[ctx.reference_contract.records[0].reference]=1
    monkeypatch.setattr(P,'compose',lambda *a,**kw:(deepcopy(pl),dict(g),dict(b)))
    pool=DesignerPool(ctx,cfg,S.Evaluator(),'unit',UniqueBudget(target=1,max_attempts=1),it,None,
                      direction_frame='resolved_actual',execution_config=profile('r3'))
    return pool,state


@pytest.mark.parametrize('bad',['fixed','row'])
@pytest.mark.parametrize('proxy',[True,False])
def test_preroute_failure_charges_once_and_never_routes_or_scores(monkeypatch,bad,proxy):
    pool,state=pool_fixture(monkeypatch,bad)
    monkeypatch.setattr(S,'draw',lambda *a,**kw:pytest.fail('draw reached'))
    import probe.m3.unique_search as U
    monkeypatch.setattr(U,'proxy_score',lambda *a:pytest.fail('proxy score reached'))
    start=pool.t0
    assert pool.propose(lambda:state,'one',proxy=proxy) is None
    assert len(pool.attempts)==1 and not pool.cands and pool.n_routed_requests==0
    assert pool.attempts[0]['status']=='reference_layout_rejected'
    assert not pool.can_attempt() and pool.stop_reason=='attempt_limit' and pool.t0==start


@pytest.mark.parametrize('raw_bad',[True,False])
def test_raw_or_actual_accepted_failure_counts_route_but_no_unique(monkeypatch,raw_bad):
    pool,state=pool_fixture(monkeypatch)
    sch=saved(pool.ctx)
    if raw_bad:sch.insts['dev_'+pool.ctx.reference_contract.records[0].reference].x=9999
    text=to_drawio(sch,cfg=profile('r3'))
    monkeypatch.setattr(S,'draw',lambda *a,**kw:(deepcopy(sch),0,True,text))
    assert pool.propose(lambda:state,'one',accept=lambda e:True) is None
    assert len(pool.attempts)==1 and pool.n_routed_requests==1 and pool.ev.n_computed==1
    assert not pool.cands and not pool.actual_keys and not pool.draw_hashes and not pool.n_eval
    assert pool.attempts[0]['status']=='reference_layout_rejected'
    assert pool.attempts[0]['failure_stage']==('saved' if raw_bad else 'accepted_view')
    assert 'raw_text_sha256' in pool.attempts[0] and pool.reference_diagnostics[1]['raw']==text
    with pytest.raises(NoReferenceAdmissibleCandidate) as exc:pool.select_designer()
    assert exc.value.evidence['n_routed_requests']==1 and exc.value.evidence['n_unique']==0


def test_historical_fixed_slot_and_standalone_unique_runner_rejected():
    from probe.m3.search import Pool
    from probe.m3.unique_search import UniquePool
    ctx,cfg,_,_=context()
    with pytest.raises(ValueError):Pool(ctx,cfg,S.Evaluator(),'bad')
    with pytest.raises(ValueError):UniquePool(ctx,cfg,S.Evaluator(),'bad',UniqueBudget(target=1))


def test_accepted_view_name_alone_cannot_enable_inherited_noop_admission():
    from probe.m3.unique_search import UniquePool
    class Unsupported(UniquePool):
        def accepted_view(self,c):
            raise AssertionError('must reject before any candidate')
    ctx,cfg,_,_=context()
    with pytest.raises(ValueError,match='mandatory admission'):
        Unsupported(ctx,cfg,S.Evaluator(),'bad',UniqueBudget(target=1))


def test_cached_raw_observer_hash_cannot_be_reused_for_changed_text(monkeypatch):
    pool,state=pool_fixture(monkeypatch)
    sch=saved(pool.ctx);text=to_drawio(sch,cfg=profile('r3'))
    monkeypatch.setattr(S,'draw',lambda *a,**kw:(deepcopy(sch),0,True,text))
    first=pool.ev(pool.ctx,state,(),pool.cfg)
    assert first.m['reference_layout']['status']=='passed'
    first.text += ' '
    from n2s.layout_contracts import ReferenceCandidateRejected
    with pytest.raises(ReferenceCandidateRejected,match='stale_cached_observer'):
        pool.ev(pool.ctx,state,(),pool.cfg)
    assert pool.ev.n_computed==1


def test_defensive_selector_rejects_stale_cached_accepted_observer(monkeypatch):
    from types import SimpleNamespace as NS
    from probe.m3.designer_search import AcceptedView
    from n2s.saved_layout_observer import observe_saved_reference
    from n2s.layout_contracts import text_hash
    pool,_=pool_fixture(monkeypatch)
    sch=saved(pool.ctx);text=to_drawio(sch,cfg=profile('r3'))
    m={'verified':True,'reference_layout':observe_saved_reference(pool.ctx.reference_contract,text)}
    view=AcceptedView(sch,text+' ',None,m,{},text_hash(text),text_hash(text+' '))
    monkeypatch.setattr(pool,'accepted_view',lambda c:view)
    pool.cands=[NS(source='template_cell',idx=0)]
    pool.conventions='r5'
    with pytest.raises(NoReferenceAdmissibleCandidate):pool.select_designer()


def test_valid_raw_and_accepted_view_are_admitted_once(monkeypatch):
    from test_saved_reference_observer import electrically_bound_fixture
    from n2s.pipeline import evaluate
    pool,state=pool_fixture(monkeypatch)
    # Keep the literal valid test orientation; this is not a proposal search.
    pool.direction=None;pool.conventions='r4'
    sch=electrically_bound_fixture(pool.ctx)
    text=to_drawio(sch,cfg=profile('r3'))
    verdict=evaluate(pool.ctx.c,read_drawio(text),via_drawio=False,cfg=profile('r3'))
    assert verdict['verified'],verdict
    monkeypatch.setattr(S,'draw',lambda *a,**kw:(deepcopy(sch),0,True,text))
    c=pool.propose(lambda:state,'one')
    assert c is not None,pool.attempts
    assert pool.n_routed_requests==1 and pool.n_eval==1 and len(pool.cands)==1
    assert len(pool.actual_keys)==1 and len(pool.draw_hashes)==1
    assert pool.direction_stats['resolved']==1 and pool.select_designer() is c
