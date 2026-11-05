from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import pytest

from n2s.config import profile
from n2s.netlist import parse_top
from n2s.layout_contracts import (bind_reference_source, derive_reference_contract,
    reference_intent, validate_reference_context, ReferenceBindingError)
from r4_run_designer import build_arm

ROOT = Path(__file__).resolve().parents[2]


def source(dual=True):
    p = (ROOT/'tests/round7/fixtures/a108_exposed_dual.cir' if dual else
         ROOT/'data/align_pairs/cdb_tb_single_ended_ota_testbench_2s_ota/2s_ota.sp')
    text=p.read_text()
    if dual:
        return parse_top(text,name='fixture',top='independent_dual',profile='r3'),text
    # Source-only typed fixture: preserve the two literal symbolic passive
    # values that the strict parser cannot resolve without the missing author
    # parameter context. This is not a strict preparation/native/Q success.
    from n2s.netlist import Device
    from n2s.semantics import Canon
    c=parse_top(text,name='fixture',top='DUT',profile='r3',strict=False)
    assert len(c.devices)==8
    for line in text.splitlines():
        tokens=line.split()
        if tokens and tokens[0] in ('c0','r0'):
            name,p,n,value=tokens
            c.devices.append(Device(name,'cap' if name=='c0' else 'res',{'p':p,'n':n},
                model=None,params={'value':Canon('expr',value)},params_raw={'value':value},
                letter=name[0].upper(),dialect='spice'))
    return c,text


def context(dual=True, mutate=None):
    c,text=source(dual)
    if mutate: mutate(c)
    return build_arm({'id':'reference-source-unit','circuit':c}, single_ended_gain_stage=True,
        preserve_complete_gain_stage=True, direction_frame='resolved_actual',execution_config=profile('r3'),
        reference_layout_mode='external_core_left',source_binding=bind_reference_source(c,text,'literal fixture'))


@pytest.mark.parametrize('dual',[True,False])
def test_literal_reference_and_complete_hosts(dual):
    ctx,cfg,it,_=context(dual)
    r,=ctx.reference_contract.records
    assert ctx.reference_contract.status=='required'
    assert r.reference==('M406' if dual else 'm4')
    assert set(r.outputs)==({'M403','M408'} if dual else {'m5','m6'})
    assert {frozenset(h) for h in r.hosts}==({frozenset({'M401','M402','M403','M404','M405'}),frozenset({'M407','M408'})}
        if dual else {frozenset({'m0','m1','m2','m3','m5'}),frozenset({'m6','m7'})})
    validate_reference_context(ctx,it)
    assert ctx.reference_intent_binding.original_digest != ctx.reference_intent_binding.adjusted_digest


@pytest.mark.parametrize('mutation',['source','adjusted','original','binding'])
def test_bound_original_and_adjusted_are_distinct(mutation):
    ctx,_,it,_=context()
    if mutation=='source':ctx.c.devices[0].pins['g']='bad'
    elif mutation=='adjusted':it.relations.append(['bad','left_of','bad2'])
    elif mutation=='original':ctx.reference_contract=replace(ctx.reference_contract,original_intent='{}')
    else:ctx.reference_intent_binding=replace(ctx.reference_intent_binding,contract_hash='bad')
    with pytest.raises((ReferenceBindingError,TypeError,KeyError)):
        validate_reference_context(ctx,it)


@pytest.mark.parametrize('field,value',[('kind','text'),('value',999),('scope','other'),('dialect','spectre')])
@pytest.mark.parametrize('slot',['model','param'])
def test_same_spelling_different_canonical_semantics_invalidates_binding(field,value,slot):
    ctx,_,it,_=context()
    d=ctx.c.devices[0]
    if slot=='model':
        old=d.model; d.model=replace(old,**{field:value})
        assert str(d.model)==str(old)
    else:
        key=next(iter(d.params));old=d.params[key];d.params[key]=replace(old,**{field:value})
        assert str(d.params[key])==str(old)
    with pytest.raises(ReferenceBindingError,match='stale reference source'):
        validate_reference_context(ctx,it)


def test_circuit_ports_cannot_drift_behind_unchanged_interface():
    ctx,_,it,_=context();ctx.c.ports.append('invented')
    with pytest.raises(ReferenceBindingError):validate_reference_context(ctx,it)


@pytest.mark.parametrize('field',['stage_of','rail','rank','pairs','by','infos'])
def test_all_authoritative_execution_views_are_bound(field):
    ctx,_,it,_=context()
    if field=='stage_of':ctx.h.stage_of['M406']=ctx.h.stage_of['M403']
    elif field=='rail':ctx.rm=replace(ctx.rm,supply=ctx.rm.supply|{'ibias'})
    elif field=='rank':ctx.rank['M406']=999
    elif field=='pairs':
        from probe.m3.roles import PairSet
        ctx.pairs0=PairSet(frozenset({('M406','M403')}),frozenset())
    elif field=='by':
        ctx.by=dict(ctx.by);ctx.by['M406']=deepcopy(ctx.by['M406']);ctx.by['M406'].pins['g']='bad'
    else:
        ctx.infos=dict(ctx.infos);ctx.infos['M406']=replace(ctx.infos['M406'],vertical=False)
    with pytest.raises(ReferenceBindingError):validate_reference_context(ctx,it)


@pytest.mark.parametrize('mutation',['horizontal','rtl','split','conflict'])
def test_original_intent_static_declines(mutation):
    ctx,_,_,_=context();from n2s.intent import Intent
    import json
    it=Intent(**json.loads(ctx.reference_contract.original_intent))
    if mutation=='horizontal':it.pair_axis='horizontal'
    elif mutation=='rtl':it.flow_rtl=['S1']
    elif mutation=='split':it.bias_nets=['ibias']
    else:it.relations.append([ctx.h.stage_of['M406'],'right_of',ctx.h.stage_of['M403']])
    c=derive_reference_contract(ctx,it,ctx.reference_contract.source,
                                convention_origins=ctx.reference_contract.convention_origins)
    assert c.status=='not_applicable'


def test_adjustment_does_not_mutate_original_and_repeated_application_is_identical():
    ctx,_,_,_=context();from n2s.intent import Intent
    import json
    original=Intent(**json.loads(ctx.reference_contract.original_intent));before=original.to_json()
    a,ba=reference_intent(ctx.reference_contract,original,ctx)
    b,bb=reference_intent(ctx.reference_contract,original,ctx)
    assert original.to_json()==before and a.to_json()==b.to_json() and ba==bb


def test_identical_looking_rule_edge_cannot_supply_its_own_provenance():
    from n2s.intent import Intent
    import json
    ctx,_,_,_=context()
    apparent=Intent(**json.loads(ctx.reference_contract.original_intent))
    assert apparent.source=='rules'
    with pytest.raises(ReferenceBindingError,match='explicit rule convention provenance'):
        derive_reference_contract(ctx,apparent,ctx.reference_contract.source)


def test_original_rule_origin_is_immutable_and_stale_origin_is_rejected():
    from n2s.intent import Intent
    import json
    ctx,_,_,_=context()
    original=Intent(**json.loads(ctx.reference_contract.original_intent))
    origins=ctx.reference_contract.convention_origins
    with pytest.raises(ReferenceBindingError,match='explicit rule convention provenance'):
        derive_reference_contract(ctx,original,ctx.reference_contract.source,
                                  convention_origins=tuple(replace(o,semantics='changed') for o in origins))


def test_name_bijection_and_source_order_do_not_change_host_proof():
    def change(c):
        for i,d in enumerate(c.devices):d.name='x'+str(i)
        c.devices.reverse()
    ctx,_,_,_=context(mutate=change)
    assert ctx.reference_contract.status=='required'
    assert sorted(map(len,ctx.reference_contract.records[0].hosts))==[2,5]


def test_other_drain_on_reference_net_prevents_external_reference():
    def change(c):next(d for d in c.devices if d.name=='M401').pins['d']='ibias'
    ctx,_,_,_=context(mutate=change)
    assert ctx.reference_contract.status=='not_applicable'


def test_inferred_boundary_does_not_prove_excitation():
    def change(c):
        c.interface.ports=[replace(p,source='inferred') if p.name=='ibias' else p for p in c.interface.ports]
    ctx,_,_,_=context(mutate=change)
    assert ctx.reference_contract.status=='not_applicable'
    assert ctx.reference_contract.reason=='unproved_reference_excitation'


@pytest.mark.parametrize('kind',['res','isrc'])
@pytest.mark.parametrize('value',['0','-1','1'])
def test_literal_external_excitation_has_distinct_endpoint_without_sign_assumptions(kind,value):
    from n2s.netlist import Device
    from n2s.semantics import Canon
    from n2s.layout_contracts import literal_external_feed
    from decimal import Decimal
    d=Device('feed',kind,{'p':'bias','n':'external'},params={'value':Canon('num' if kind=='res' else 'src',value,Decimal(value))})
    assert literal_external_feed(d,'bias')
    d.pins['n']='bias'
    assert not literal_external_feed(d,'bias')


@pytest.mark.parametrize('value',['NaN','Infinity','-Infinity'])
def test_nonfinite_literal_is_never_external_excitation(value):
    from n2s.netlist import Device
    from n2s.semantics import Canon
    from n2s.layout_contracts import literal_external_feed
    from decimal import Decimal
    d=Device('feed','res',{'p':'bias','n':'external'},params={'value':Canon('num',value,Decimal(value))})
    assert not literal_external_feed(d,'bias')


def test_legacy_build_does_not_gain_reference_state():
    c,_=source()
    ctx,_,it,_=build_arm({'id':'legacy','circuit':c})
    assert ctx.reference_contract is None


@pytest.mark.parametrize('frame,ecfg',[('legacy_anticipated',None),('resolved_actual',profile('r2'))])
def test_invalid_optin_fails_before_context(frame,ecfg):
    c,t=source()
    with pytest.raises(ValueError):
        build_arm({'id':'bad','circuit':c},reference_layout_mode='external_core_left',
                  source_binding=bind_reference_source(c,t,'fixture'),direction_frame=frame,execution_config=ecfg)
