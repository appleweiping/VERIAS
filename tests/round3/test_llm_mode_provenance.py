"""Explicit model/mode request provenance; no live API calls in this module."""
import hashlib
import io
import json
from types import SimpleNamespace
import pytest
from n2s import agent,llm
from probe.m3.agent import PARAMS

def test_cache_separates_model_and_mode_without_changing_legacy_key():
    messages=[{'role':'user','content':'same netlist'}]
    base=agent.plan_request_params()
    assert base==PARAMS
    old=llm._key('deepseek-chat',messages,PARAMS,0)
    assert old==llm._key('deepseek-chat',messages,base,0)
    keys={old,llm._key('deepseek-flash',messages,base,0),
          llm._key('deepseek-flash',messages,agent.plan_request_params('enabled','high'),0),
          llm._key('deepseek-flash',messages,agent.plan_request_params('disabled','none'),0)}
    assert len(keys)==4

@pytest.mark.parametrize('thinking,effort',[('disabled','high'),('enabled','none')])
def test_conflicting_modes_rejected(thinking,effort):
    with pytest.raises(ValueError,match='conflict'):agent.plan_request_params(thinking,effort)

def test_semantic_plan_passes_frozen_effective_params(monkeypatch):
    import probe.m3.agent as planner
    messages=[{'role':'user','content':'a circuit'}];calls=[]
    monkeypatch.setattr(planner,'render_plan_v3',lambda ctx:messages)
    monkeypatch.setattr(planner,'validate_plan',lambda raw,ctx:SimpleNamespace(status='ok',repairs=[],arrangements=[1]))
    def fake_chat(model,messages,**kw):
        calls.append((model,messages,kw))
        return {'text':'{"version":3}','usage':{'in':7,'out':9},'latency':.1,'cached':False,
                'model':model,'response_model':'deepseek-flash','response_id':'r1',
                'request_metadata':{'params':params},'response_metadata':{'has_reasoning_content':True,'reasoning_content_length':12}}
    monkeypatch.setattr(agent,'chat',fake_chat)
    params=agent.plan_request_params('enabled','high')
    rec=agent.semantic_plan(None,model='deepseek-flash',request_params=params)
    assert calls[0][2]['extra']=={'thinking':{'type':'enabled'},'reasoning_effort':'high'}
    assert rec['params']==params and rec['prompt_sha256']==llm._key('deepseek-flash',messages,params,0)
    assert rec['response_model']=='deepseek-flash' and rec['response_id']=='r1'
    assert rec['response_metadata']['reasoning_content_length']==12

def test_fresh_response_retains_provenance_but_not_reasoning_text(monkeypatch,tmp_path):
    secret='PRIVATE REASONING MUST NOT BE STORED'
    payload={'id':'r7','model':'deepseek-flash','created':123,'system_fingerprint':'fp_test',
             'choices':[{'finish_reason':'stop','message':{'content':'{"ok":true}','reasoning_content':secret}}],
             'usage':{'prompt_tokens':11,'completion_tokens':22,'completion_tokens_details':{'reasoning_tokens':19}}}
    monkeypatch.setattr(llm,'_endpoint',lambda m:('https://example.invalid/chat/completions','test-key'))
    monkeypatch.setattr(llm.urllib.request,'urlopen',lambda *a,**kw:io.BytesIO(json.dumps(payload).encode()))
    monkeypatch.setattr(llm,'LEDGER',tmp_path/'ledger.jsonl')
    cp=tmp_path/'cache.json';params=agent.plan_request_params('enabled','high')
    result=llm._call('deepseek-flash',[],params,cp,'test',1,1)
    assert result['response_metadata']['usage']['completion_tokens_details']['reasoning_tokens']==19
    assert result['response_metadata']['reasoning_content_length']==len(secret)
    assert result['response_metadata']['has_reasoning_content'] is True
    assert result['response_metadata']['system_fingerprint']=='fp_test'
    assert result['request_metadata']['params']==params
    assert secret not in cp.read_text() and secret not in llm.LEDGER.read_text()
    ledger = json.loads(llm.LEDGER.read_text())
    assert ledger['usd_est'] is None and ledger['price_source'] is None
    assert llm.cost_usd('deepseek-flash',result['usage']) is None

def test_prepare_freezes_request_mode(monkeypatch,tmp_path):
    from scripts import run_align_deepseek as runner
    data=tmp_path/'data';data.mkdir();p=data/'five_transistor_ota.sp';p.write_text('fixture')
    monkeypatch.setattr(runner,'load_item',lambda path:{'id':'al_five_transistor_ota','sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'circuit':SimpleNamespace(devices=[1],interface=SimpleNamespace(ports=[]))})
    args=SimpleNamespace(out=str(tmp_path/'out'),data=str(data),ids='five_transistor_ota',model='deepseek-flash',methods='anchor_v3',seeds='0',thinking='enabled',reasoning_effort='high')
    runner.prepare(args)
    m=runner.manifest_at(args.out)
    assert m['request_params']==agent.plan_request_params('enabled','high')
    args.thinking='disabled';args.reasoning_effort='none'
    with pytest.raises(ValueError,match='manifest differs'):runner.prepare(args)
