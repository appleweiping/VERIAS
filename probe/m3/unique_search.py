"""Round3b bounded search with a budget of actual distinct routed candidates.

The historical METHOD_V3 runner is unchanged. Both arms have the same shared
refill grammar, gate, unique accounting, attempt cap and time boundary. Unique
outcomes require both a new (placement, effective-label-set) and a new drawing.
Constraint fingerprints are included in input deduplication before placement.
"""
from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass, replace
import hashlib
import json
import time

from . import hierarchy as H
from .agent import anchor_slots
from .drawing import normalize
from .place import apply_move, make_state, placement, placement_hash, proxy_score
from .roles import soft_edit
from .search import Cand, Evaluator, Pool, _row


@dataclass(frozen=True)
class UniqueBudget:
    target: int = 24
    max_attempts: int = 256
    max_seconds: float = 900
    proxy_candidates: int = 16

    def __post_init__(self):
        if self.target < 1 or self.max_attempts < self.target or self.max_seconds <= 0:
            raise ValueError('Invalid unique search budget')


def arrangement_input_key(arr, pairs, seed):
    # Include actual stage identities as well as the canonical name-free hash:
    # equal WL colours must not erase a different binding of fixed interfaces.
    return (arr.partition, arr.order, arr.top, arr.bottom, tuple(sorted(arr.mirror)),
            arr.satellites, arr.col_mode, pairs.hard_hash(), pairs.soft_hash(), seed)


class UniquePool(Pool):
    def __init__(self, ctx, cfg, evaluator, arm, budget, progress=None):
        from n2s.layout_contracts import required
        if required(ctx):
            from .designer_search import DesignerPool
            if (not isinstance(self, DesignerPool)
                    or type(self).admit_candidate is not DesignerPool.admit_candidate
                    or type(self).accepted_view is not DesignerPool.accepted_view):
                raise ValueError("required reference layout needs the supported DesignerPool mandatory admission")
        super().__init__(ctx, cfg, evaluator, arm)
        self.budget, self.progress = budget, progress
        self.attempts = []
        self.input_keys = set()
        self.actual_keys = set()
        self.draw_hashes = set()
        self.n_routed_requests = 0
        self.stop_reason = None
        self.reference_diagnostics = {}

    def can_attempt(self):
        if len(self.cands) >= self.budget.target:
            self.stop_reason = 'target_reached'
        elif len(self.attempts) >= self.budget.max_attempts:
            self.stop_reason = 'attempt_limit'
        elif time.perf_counter() - self.t0 >= self.budget.max_seconds:
            self.stop_reason = 'time_limit'
        return self.stop_reason is None

    def _emit(self, record):
        if self.progress is not None:
            self.progress(record)

    def admit_candidate(self, candidate, record):
        from n2s.layout_contracts import required, observation_passes, ReferenceCandidateRejected
        if required(self.ctx):
            proof = candidate.m.get("reference_layout")
            if not observation_passes(self.ctx.reference_contract, candidate.ev.text, proof):
                raise ReferenceCandidateRejected("raw_observer_failed", "saved", self.ctx.reference_contract.hash, proof)
            # An enabled runner must provide the A111 accepted-view hook too.
            if not hasattr(self, "accepted_view"):
                raise ReferenceCandidateRejected("unsupported_accepted_view_runner", "admission", self.ctx.reference_contract.hash)
        return True

    def propose(self, factory, key, labels=(), source='', stage='arr', parent=None, proxy=False, accept=None):
        # accept (round 7, cmp-place A): optional test of the evaluation; a routed outcome it rejects is recorded as
        # an attempt ('not_accepted') and never becomes a candidate (None: every outcome is accepted, as before)
        if not self.can_attempt():
            return None
        from n2s.layout_contracts import required, ReferenceCandidateRejected
        t0 = time.perf_counter()
        rec = {'attempt':len(self.attempts)+1, 'stage':stage, 'source':source, 'parent':parent,
               'input_key':repr(key), 'labels':sorted(labels), 'proxy_only':proxy}
        self.attempts.append(rec)
        self._emit(dict(rec, event='start'))
        if key in self.input_keys:
            rec.update(status='duplicate_input', elapsed=time.perf_counter()-t0)
            self._emit(dict(rec, event='finish'))
            return None
        self.input_keys.add(key)
        try:
            state = factory()
            self._charge_leaves(state)
            if state.arr is not None:
                self.keys.add(state.arr.key())
                self.arr_inputs.add(self._arr_input(state.arr,state.pairs))
            pl, _, block_of = placement(self.ctx, state, self.cfg)
            ph = placement_hash(pl)
            rec.update(placement_hash=ph, hard_hash=state.pairs.hard_hash(), soft_hash=state.pairs.soft_hash(),
                       pair_edits=list(state.pairs.edits), seed=state.seed)
            if proxy:
                rec.update(status='proxy_only', proxy_score=proxy_score(self.ctx,pl,block_of))
                return (state,rec['proxy_score'])
            # Only a previously evaluated identical request can be skipped here.
            # Actual fallback policy cannot be predicted from requested labels.
            if (ph,frozenset(labels)) in self.eval_keys:
                rec['status']='duplicate_geometry'
                return None
            if time.perf_counter()-self.t0 >= self.budget.max_seconds:
                self.stop_reason='time_limit';rec['status']='time_limit_before_route'
                return None
            e=self.ev(self.ctx,state,labels,self.cfg)
            self.n_routed_requests += 1
            if required(self.ctx):
                from n2s.layout_contracts import text_hash
                rec.update(raw_text_sha256=text_hash(e.text), reference_layout=e.m.get("reference_layout"))
                self.reference_diagnostics[rec["attempt"]] = {"raw": e.text}
            temp = Cand(len(self.cands),state,frozenset(labels),e,source,stage,parent,'unique')
            self.admit_candidate(temp, rec)
            requested_effective=frozenset(labels)-set(e.m.get('label_rollbacks',()))
            effective=frozenset(e.m.get('realization_label_nets',requested_effective))
            actual=(e.ph,frozenset(effective));dh=e.m['draw_hash']
            rec.update(draw_hash=dh,verified=e.m['verified'],J=e.m['J'],effective_labels=sorted(effective),
                       requested_effective_labels=sorted(requested_effective),
                       visual_severe=e.m.get('visual_severe'),visual_warnings=e.m.get('visual_warnings'))
            if accept is not None and not accept(e):     # round 7 (cmp-place A)
                rec['status']='not_accepted'
                return None
            if actual in self.actual_keys or dh in self.draw_hashes:
                rec['status']='duplicate_routed_output'
                return None
            self.actual_keys.add(actual);self.draw_hashes.add(dh);self.eval_keys.add((e.ph,e.labels))
            c=Cand(len(self.cands),state,frozenset(labels),e,source,stage,parent,'unique')
            self.cands.append(c);self.n_eval+=1;self.n_eval_stage[stage]+=1
            if self.t_first_verified is None and e.m['verified']:
                self.t_first_verified=round(time.perf_counter()-self.t0,3)
            rec.update(status='unique_evaluated',candidate=c.idx)
            return c
        except ReferenceCandidateRejected as exc:
            rec.update(exc.record())
            return None
        except Exception as exc:
            rec.update(status='candidate_error',error_type=type(exc).__name__,error=str(exc)[:300])
            return None
        finally:
            rec.setdefault('status','exception');rec['elapsed']=time.perf_counter()-t0
            self._emit(dict(rec,event='finish'))


def common_grammar(ctx):
    """Seeded whole-stage grouping/order/band/mirror/satellite grammar, shared by both arms.

    It expresses the validated model fields, rather than restricting the control
    to the former small template set. Bounded sampling is not exhaustive search.
    """
    rng=H._rng(ctx,'round3b-shared-grammar')
    stages=list(ctx.h.stage_ids)
    for idx in range(1024):
        todo=stages[:];rng.shuffle(todo);part=[]
        for stage in todo:
            options=[i for i,p in enumerate(part) if ctx.h.n_core(p+[stage])<=H.K_MAX]
            if options and rng.random()<.5:
                part[rng.choice(options)].append(stage)
            else:part.append([stage])
        if not part:
            return
        ids=list(range(len(part)));rng.shuffle(ids)
        small=[b for b in ids if ctx.h.n_core(part[b])<=2]
        hosts=[b for b in ids if ctx.h.n_core(part[b])>2]
        sats=[]
        for b in small:
            if hosts and rng.random()<.5:sats.append((b,rng.choice(hosts),rng.choice(('L','R'))))
        satset={b for b,_,_ in sats};band=[b for b in ids if b not in satset]
        order=[band[0]];top=[];bottom=[]
        for b in band[1:]:
            where=rng.randrange(3)
            (order if where==0 else top if where==1 else bottom).append(b)
        mirror=[b for b in band if rng.random()<.5]
        yield H.make_arr(ctx.h,part,order,top,bottom,mirror,sats,source=f'common{idx}')


def common_pairsets(ctx):
    """Topology-only soft-constraint grammar, identical and model-independent in both arms."""
    yield ctx.pairs0
    choices=[(p,'do_not_mirror') for p in sorted(ctx.pc.soft,key=lambda p:(ctx.pc.score.get(p,0),p))]
    choices += [(p,'mirror') for p in sorted(ctx.pc.unenforced,key=lambda p:(-ctx.pc.score.get(p,0),p))]
    for choice in choices:
        yield soft_edit(ctx.pairs0,ctx.pc,[choice],source='rule-search')
    rng=H._rng(ctx,'round3b-shared-soft-space')
    while True:
        selected=[c for c in choices if rng.random()<.5]
        yield soft_edit(ctx.pairs0,ctx.pc,selected,source='rule-search')


def _arr_attempt(pool, arr, pairs, seed, source=None):
    k=arrangement_input_key(arr,pairs,seed)
    return pool.propose(lambda:make_state(pool.ctx,arr,pairs,seed,pool.ctx.cache,pool.cfg),
                        ('arr',k),source=source or arr.source,stage='arr')


def _common_proxy(pool, ctx, cfg):
    # The identical bounded lookahead is charged in both arms, before model slots.
    arrs=[H.decorate(ctx.z.ZS,ctx,ctx.side_fn),*H.gen_part(ctx,3)]
    arrs.extend(H.arrangement_neighbours(arrs[0],ctx))
    arrs.extend(a for _,a in zip(range(pool.budget.proxy_candidates),common_grammar(ctx)))
    scored=[];seen=set()
    for a in arrs:
        k=arrangement_input_key(a,ctx.pairs0,ctx.seed_block)
        if k in seen:continue
        seen.add(k)
        if len(scored)>=pool.budget.proxy_candidates or not pool.can_attempt():break
        r=pool.propose(lambda a=a:make_state(ctx,a,ctx.pairs0,ctx.seed_block,ctx.cache,cfg),
                       ('proxy',k),source='shared_proxy',proxy=True)
        if r is not None:scored.append((r[1],a))
    scored.sort(key=lambda x:(x[0],repr(x[1].key())))
    return [replace(a,source=f'proxy{i}') for i,(_,a) in enumerate(scored)]


def planning_decisions(ctx, cfg, method, plan=None):
    if method == 'anchor_v3':
        return anchor_slots(ctx,cfg,raw=plan or {})
    return {'slots':None,'pairs':ctx.pairs0,'direction':ctx.z.direction,
            'order':ctx.z.order,'status':'not_applicable','plan':None}


def run_unique_method(ctx, method, cfg, *, budget=None, plan=None, keep_pool=False,
                      selection_filter=None, progress=None):
    """Fixed unique budget for model/strong control, or target=1 rule diagnostic."""
    from n2s.layout_contracts import required
    if required(ctx):
        raise ValueError("required reference layout needs DesignerPool accepted-view admission")
    budget=budget or UniqueBudget()
    if method not in ('anchor_v3','anchor_v3_twinE','rule_default'):
        raise ValueError(method)
    pool=UniquePool(ctx,cfg,Evaluator(),'llm' if method=='anchor_v3' else 'twin',budget,progress)
    pool.selection_filter=selection_filter
    # The fixed strong control must not condition any decision on a model record.
    slots=planning_decisions(ctx,cfg,method,plan)
    pairs=slots['pairs'] if method=='anchor_v3' else ctx.pairs0
    direction=slots['direction'] if method=='anchor_v3' else ctx.z.direction
    order=slots['order'] if method=='anchor_v3' else ctx.z.order
    zs=H.decorate(ctx.z.ZS,ctx,ctx.side_fn)
    _arr_attempt(pool,zs,ctx.pairs0,ctx.seed_block,'zsrc')
    if method!='rule_default' and pool.can_attempt():
        _arr_attempt(pool,zs,ctx.pairs0,ctx.seed_block+1,'zsrc')
        prox=_common_proxy(pool,ctx,cfg)
        parts=H.gen_part(ctx,3)
        control_proposals=([prox[0]] if prox else [])+parts[:1]+prox[1:2]
        proposals=(slots['slots'] or control_proposals) if method=='anchor_v3' else control_proposals
        for a in proposals[:3]:
            for seed in (ctx.seed_block,ctx.seed_block+1):
                if not pool.can_attempt():break
                _arr_attempt(pool,a,pairs,seed)
        grammar=iter(common_grammar(ctx));pair_stream=common_pairsets(ctx);arr_pending=deque()
        move_queues={};label_queues={};round_no=0;empty=0
        while pool.can_attempt():
            kind=('move','label','arr')[round_no%3];round_no+=1
            proposal=None
            if kind=='arr':
                if not arr_pending:
                    a=next(grammar,None)
                    if a is not None:
                        pp=next(pair_stream)
                        arr_pending.extend((a,s,pp) for s in (ctx.seed_block,ctx.seed_block+1))
                if arr_pending:
                    a,seed,pp=arr_pending.popleft()
                    proposal=lambda a=a,seed=seed,pp=pp:_arr_attempt(pool,a,pp,seed)
            else:
                for c in sorted(pool.cands,key=lambda c:c.KS):
                    if kind=='move':
                        queue=move_queues.setdefault(c.idx,deque(pool._move_queue(c)))
                        if not queue:continue
                        mv=queue.popleft()
                        key=('move',c.ev.ph,tuple(sorted(c.labels)),c.state.pairs.hard_hash(),
                             c.state.pairs.soft_hash(),repr(mv))
                        proposal=lambda c=c,mv=mv,key=key:pool.propose(lambda:apply_move(ctx,c.state,mv),key,
                            c.labels,'move:'+mv[0],'move',c.idx)
                    else:
                        if c.idx not in label_queues:
                            label_queues[c.idx]=deque(sorted((n for n in ctx.eligible if n not in c.labels and c.ev.cross.get(n,0)>0),
                               key=lambda n:(-c.ev.cross.get(n,0),ctx.net_rank.get(n,0))))
                        queue=label_queues[c.idx]
                        if not queue:continue
                        n=queue.popleft();labels=c.labels|{n}
                        key=('label',c.ev.ph,tuple(sorted(labels)),c.state.pairs.hard_hash(),c.state.pairs.soft_hash())
                        proposal=lambda c=c,labels=labels,key=key:pool.propose(lambda:c.state,key,labels,'label','label',c.idx)
                    break
            if proposal is None:
                empty+=1
                if empty>=3:pool.stop_reason='space_exhausted';break
            else:
                empty=0;proposal()
    if not pool.cands:
        raise RuntimeError('Unique search produced no routed candidates: '+str(pool.stop_reason))
    if method=='rule_default':pool.stop_reason='target_reached'
    pool.can_attempt()
    chosen,tie=pool.select(order,direction)
    sch=chosen.ev.sch;mirrored=False;norm_ok=True
    if cfg.direction:sch,_,mirrored,norm_ok=normalize(ctx,sch,direction,cfg)
    row=_row(ctx,cfg,pool,chosen,sch,method,'round3b-fixed','llm' if method=='anchor_v3' else 'twin',tie,mirrored,norm_ok)
    row.update(unique_target=budget.target,n_unique=len(pool.cands),budget_complete=len(pool.cands)==budget.target,
               budget_status=pool.stop_reason or 'space_exhausted',max_attempts=budget.max_attempts,
               max_seconds=budget.max_seconds,n_attempts=len(pool.attempts),n_routed_requests=pool.n_routed_requests,
               n_eval_unique=len(pool.actual_keys),n_unique_drawings=len(pool.draw_hashes),
               n_eval_arr=pool.n_eval_stage['arr'],n_eval_move=pool.n_eval_stage['move'],n_eval_label=pool.n_eval_stage['label'],
               selected_idx=chosen.idx,wall=round(time.perf_counter()-pool.t0,3),selection_quality=pool.selection_meta,
               llm_status=slots['status'] if method=='anchor_v3' else None,
               actual_eval_seconds=sum(e.t for e in pool.ev.store.values()),
               raw_proposals=len(slots['slots'] or []),validation_repairs=slots['plan'].repairs if slots['plan'] else {},
               geometry_duplicate_attempts=sum(a['status'].startswith('duplicate') for a in pool.attempts),
               budget_definition='distinct placement/effective-label-set AND distinct routed drawing; invalid outcomes count')
    row['planning_audit'] = {
        'model_plan_consulted': method == 'anchor_v3',
        'validated_proposals': [dict(asdict(a),mirror=sorted(a.mirror)) for a in slots['slots'] or []],
        'initial_pairs_hard_hash': pairs.hard_hash(), 'initial_pairs_soft_hash': pairs.soft_hash(),
        'initial_pair_edits': list(pairs.edits),
        'direction': asdict(direction) if direction is not None else None,
        'semantic_order': order,
        'direction_mirror_applied': mirrored,
        'selected_source': chosen.source,
        'selected_pair_edits': list(chosen.state.pairs.edits),
        'model_source_unique_candidates': sum(c.source.startswith('llm') for c in pool.cands),
        'model_source_attempts': [a for a in pool.attempts if a['source'].startswith('llm')],
        'interpretation': 'Validated fields and actual candidate survival; validation alone is not evidence of geometric influence.',
    }
    if keep_pool:row['_pool']=pool
    return row
