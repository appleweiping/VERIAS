"""Actual unique accounting and retry provenance are measurement contracts."""
from types import SimpleNamespace as NS
import io,json,urllib.error
import pytest
from probe.m3.unique_search import UniqueBudget,UniquePool,arrangement_input_key
import probe.m3.unique_search as U

class Pairs:
    edits=()
    def hard_hash(self):return 'hard'
    def soft_hash(self):return 'soft'

def pool(monkeypatch,tmp_path=None,budget=None):
    cfg=NS(tie='none');ctx=NS()
    monkeypatch.setattr(U.H,'ReserveStream',lambda ctx:None)
    monkeypatch.setattr(U,'placement',lambda ctx,s,cfg:(s.ph,{},{}))
    monkeypatch.setattr(U,'placement_hash',lambda p:p)
    def evaluator(ctx,s,labels,cfg):
        return NS(ph=s.ph,labels=frozenset(labels),m={'verified':True,'J':0,'K':0,'S':0,
             'draw_hash':s.dh,'label_rollbacks':list(labels) if getattr(s,'rollback',False) else []})
    return UniquePool(ctx,cfg,evaluator,'test',budget or UniqueBudget(target=2,max_attempts=4))

def state(ph,dh=None,rollback=False):
    return NS(ph=ph,dh=dh or ph,rollback=rollback,pairs=Pairs(),seed=0,arr=None,leaves={})

def test_unique_budget_never_fills_with_duplicate_geometries(monkeypatch):
    p=pool(monkeypatch)
    assert p.propose(lambda:state('A'),'first') is not None
    assert p.propose(lambda:state('A'),'second') is None
    assert p.propose(lambda:state('B'),'third') is not None
    assert p.propose(lambda:pytest.fail('called beyond cap'),'fourth') is None
    assert p.n_eval==2 and len(p.actual_keys)==2 and len(p.attempts)==3
    assert p.stop_reason=='target_reached'

def test_rolled_back_labels_do_not_buy_unique_budget(monkeypatch):
    p=pool(monkeypatch)
    p.propose(lambda:state('A'),'base')
    assert p.propose(lambda:state('A',rollback=True),'withlabel',{'net'}) is None
    assert p.n_eval==1 and p.n_routed_requests==2
    assert p.attempts[-1]['status']=='duplicate_routed_output'

def test_exhaustion_is_explicit(monkeypatch):
    p=pool(monkeypatch,budget=UniqueBudget(target=2,max_attempts=2))
    p.propose(lambda:state('A'),'base');p.propose(lambda:state('A'),'same')
    assert not p.can_attempt() and p.stop_reason=='attempt_limit' and p.n_eval==1
    q=pool(monkeypatch);q.t0=-1e9
    assert not q.can_attempt() and q.stop_reason=='time_limit'

def test_constraint_and_seed_input_fingerprints_are_distinct():
    a=NS(partition=(('S1',),),order=(0,),top=(),bottom=(),mirror=frozenset(),satellites=(),col_mode='free')
    base=Pairs();edited=Pairs();edited.soft_hash=lambda:'edited'
    assert arrangement_input_key(a,base,0)!=arrangement_input_key(a,edited,0)
    assert arrangement_input_key(a,base,0)!=arrangement_input_key(a,base,1)

def test_strong_control_never_consults_model_plan(monkeypatch):
    ctx=NS(pairs0=Pairs(),z=NS(direction=object(),order={'M1':0}))
    class ForbiddenPlan(dict):
        def __bool__(self):pytest.fail('Control inspected a model plan')
        def get(self,*a):pytest.fail('Control read a model field')
    monkeypatch.setattr(U,'anchor_slots',lambda *a,**kw:pytest.fail('Control invoked model validator'))
    out=U.planning_decisions(ctx,NS(),'anchor_v3_twinE',ForbiddenPlan())
    assert out['pairs'] is ctx.pairs0 and out['direction'] is ctx.z.direction and out['order'] is ctx.z.order
    assert out['slots'] is None and out['plan'] is None

def test_shared_soft_space_preserves_hard_pairs_and_can_drop_and_add(monkeypatch):
    from probe.m3.roles import PairSet,PairClasses
    hard=('M1','M2');soft=('M3','M4');unenforced=('M5','M6')
    ctx=NS(pairs0=PairSet(frozenset({hard}),frozenset({soft})),
           pc=PairClasses((hard,),(soft,),(unenforced,),{soft:0,unenforced:1},{}))
    stream=U.common_pairsets(ctx)
    base,drop,add=next(stream),next(stream),next(stream)
    assert all(p.hard==frozenset({hard}) for p in (base,drop,add))
    assert drop.soft==frozenset() and add.soft==frozenset({soft,unenforced})

def test_quality_hook_selects_only_from_verified_scope(monkeypatch):
    p=pool(monkeypatch)
    a=p.propose(lambda:state('A'),'a');b=p.propose(lambda:state('B'),'b')
    p.selection_filter=lambda cs:([b],{'policy':'test'})
    chosen,_=p.select({},None)
    assert chosen is b and p.selection_meta['policy']=='test'
    p.selection_filter=lambda cs:([],{})
    with pytest.raises(ValueError,match='nonempty'):p.select({},None)

def test_http_retry_attempts_are_complete_and_sanitized(monkeypatch,tmp_path):
    import n2s.llm as L
    monkeypatch.setattr(L,'ATTEMPT_LEDGER',tmp_path/'attempts.jsonl')
    monkeypatch.setattr(L,'LEDGER',tmp_path/'ledger.jsonl')
    monkeypatch.setattr(L,'CACHE_DIR',tmp_path/'cache')
    monkeypatch.setattr(L,'_endpoint',lambda model:('https://example.invalid/chat','SECRET_TEST_KEY'))
    monkeypatch.setattr(L.time,'sleep',lambda _:None)
    calls=[]
    def urlopen(req,timeout):
        calls.append(1)
        if len(calls)==1:raise urllib.error.HTTPError(req.full_url,429,'limit',{},None)
        return io.StringIO(json.dumps({'id':'response1','model':'deepseek-flash','choices':[{'message':{'content':'{}','reasoning_content':'PRIVATE_REASONING'},'finish_reason':'stop'}],'usage':{'prompt_tokens':10,'completion_tokens':3}}))
    monkeypatch.setattr(L.urllib.request,'urlopen',urlopen)
    r=L.chat('deepseek-flash',[{'role':'user','content':'example'}],use_cache=False,retries=2)
    events=[json.loads(x) for x in (tmp_path/'attempts.jsonl').read_text().splitlines()]
    assert [e['event'] for e in events]==['start','finish','start','finish']
    assert [e['success'] for e in events if e['event']=='finish']==[False,True]
    assert len(r['attempts'])==2 and r['usage']=={'in':10,'out':3}
    text=(tmp_path/'attempts.jsonl').read_text()
    assert 'SECRET_TEST_KEY' not in text and 'PRIVATE_REASONING' not in text
    assert json.loads((tmp_path/'ledger.jsonl').read_text())['usd_est'] is None

def test_permanent_http_failure_has_one_attempt(monkeypatch,tmp_path):
    import n2s.llm as L
    monkeypatch.setattr(L,'ATTEMPT_LEDGER',tmp_path/'attempts.jsonl')
    monkeypatch.setattr(L,'CACHE_DIR',tmp_path/'cache')
    monkeypatch.setattr(L,'_endpoint',lambda model:('https://example.invalid/chat','secret'))
    def fail(*a,**kw):raise urllib.error.HTTPError('https://example.invalid/chat',401,'bad',{},None)
    monkeypatch.setattr(L.urllib.request,'urlopen',fail)
    with pytest.raises(L.LLMCallError) as error:L.chat('deepseek-flash',[],use_cache=False,retries=2)
    assert len(error.value.attempts)==1
    assert len((tmp_path/'attempts.jsonl').read_text().splitlines())==2


def test_timeout_keeps_completed_unique_and_unfinished_attempt(tmp_path):
    from scripts.run_align_final import partial_accounting
    stem=tmp_path/'timed_job'
    records=[{'event':'start','attempt':1},
             {'event':'finish','attempt':1,'status':'unique_evaluated','draw_hash':'A','elapsed':3.5},
             {'event':'start','attempt':2}]
    stem.with_suffix('.attempts.jsonl').write_text('\n'.join(map(json.dumps,records))+'\n{"event":')
    out=partial_accounting(stem)
    assert out['n_unique']==out['n_unique_drawings']==1
    assert out['n_attempts']==2 and out['n_finished_attempts']==1
    assert out['completed_attempt_seconds']==3.5 and out['unfinished_attempts']==[records[-1]]
    assert out['accounting_incomplete'] is True
