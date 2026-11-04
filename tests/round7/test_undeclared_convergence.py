"""Layout-only inference must be conservative and independent of identifiers."""
from copy import deepcopy
from types import SimpleNamespace as NS

import pytest

from n2s.intent import Intent, converging_paths


def fixture(rename=lambda x: x):
    def mos(name, kind, d, g, s):
        return NS(name=rename(name), kind=kind,
                  pins={r: rename(n) for r, n in dict(d=d, g=g, s=s, b=s).items()})
    ds = [mos('left', 'nmos', 'a', 'u', 'lo'), mos('right', 'nmos', 'b', 'v', 'lo'),
          mos('upper', 'pmos', 'out', 'a', 'hi'), mos('lower', 'nmos', 'out', 'b', 'lo')]
    units = {s: NS(devices=[d.name for d in members]) for s, members in
             [('A', ds[:1]), ('B', ds[1:2]), ('S', ds[2:])]}
    c = NS(devices=ds, interface=NS(source='inferred', ports=[]), subckts={})
    h = NS(stage_ids=list(units), units=units,
           stage_of={d: s for s, unit in units.items() for d in unit.devices})
    return NS(c=c, h=h), Intent(), {rename('hi'), rename('lo')}


@pytest.mark.parametrize('rename', [lambda x: x, lambda x: 'renamed_' + x[::-1]])
def test_inference_preserves_source_and_orders_by_output_polarity(rename):
    ctx, it, rails = fixture(rename)
    before = deepcopy(ctx.c)
    assert converging_paths(ctx, it, rails, infer_undeclared=True)
    assert ctx.c == before
    report = ctx._r7_convergence_report
    assert report['layout_only'] and report['applied']
    assert report['anchors']['inputs_left_to_right'] == [rename('u'), rename('v')]
    assert it.flow_rtl == ['B']
    assert it.relations == [['A', 'left_of', 'S'], ['S', 'left_of', 'B']]


def test_default_empty_interface_is_unchanged():
    ctx, it, rails = fixture()
    before = deepcopy(it)
    assert not converging_paths(ctx, it, rails)
    assert it == before and not hasattr(ctx, '_r7_convergence_report')


@pytest.mark.parametrize('change', ['third_input', 'second_output', 'unknown_input', 'clock',
                                    'bias', 'rail', 'both_outputs', 'intersect', 'declared_empty', 'unknown_output'])
def test_ambiguous_inference_declines_without_source_mutation(change):
    ctx, it, rails = fixture()
    ds = ctx.c.devices
    if change == 'third_input':
        ds.append(NS(name='third', kind='nmos', pins=dict(g='third_input', d='a', s='lo', b='lo')))
    elif change == 'second_output':
        ds.extend([NS(name='p2', kind='pmos', pins=dict(g='a', d='out2', s='hi', b='hi')),
                   NS(name='n2', kind='nmos', pins=dict(g='b', d='out2', s='lo', b='lo'))])
    elif change == 'unknown_input':
        ds.append(NS(name='unknown', kind='subckt', model='unknown', pins={'p0': 'u'}))
    elif change == 'unknown_output':
        ds.append(NS(name='unknown', kind='subckt', model='unknown', pins={'p0': 'out'}))
    elif change == 'rail':
        rails.add('u')
    elif change in ('clock', 'bias'):
        it.port_roles['u'] = change
    elif change == 'both_outputs':
        ds[3].pins['g'] = 'a'
    elif change == 'intersect':
        ctx.h.stage_of['right'] = 'A'
    else:
        ctx.c.interface.source = 'declared'
    before = deepcopy(ctx.c)
    assert not converging_paths(ctx, it, rails, infer_undeclared=True)
    assert ctx.c == before
    assert ctx._r7_convergence_report['decline_reason']
    assert not it.relations


def search_fixture(monkeypatch):
    from probe.m3 import designer_search as search
    from probe.m3.config import ProbeConfig
    from probe.m3.testing import ctx_of
    from n2s.intent import rule_intent
    cfg = ProbeConfig(production=True, gate='verified', label_port='keep')
    ctx = ctx_of('fx_ota5', cfg)
    it = rule_intent(ctx)
    comp = search.compile_intent(ctx, it)
    # A real arrangement and real UniquePool, with convergence eligibility supplied
    # separately: this isolates proposal dispatch from the topology tests above.
    from dataclasses import replace
    arr = replace(comp['arrangements'][0], source='intent_converge')
    comp['arrangements'] = [arr]
    monkeypatch.setattr(search, 'compile_intent', lambda *_: comp)
    ctx._r7_glyph_face = True
    it.flow_rtl = ['layout-test']
    return search, ctx, cfg, it


@pytest.mark.parametrize('order,expected', [('legacy', 'zsrc'), ('converge_first', 'intent_converge')])
def test_first_actual_proposal_and_one_unique_budget(monkeypatch, order, expected):
    from probe.m3.unique_search import UniqueBudget
    search, ctx, cfg, it = search_fixture(monkeypatch)
    calls = []
    original = search.make_state
    def recorded(*args, **kwargs):
        calls.append(kwargs)
        return original(*args, **kwargs)
    monkeypatch.setattr(search, 'make_state', recorded)
    row = search.run_designer_method(ctx, cfg, it, budget=UniqueBudget(target=1, max_attempts=8),
                                     initial_proposal_order=order)
    assert row['_pool'].attempts[0]['source'] == expected
    assert row['n_unique'] == 1 and row['n_attempts'] == 1
    if order == 'converge_first':
        assert calls[0]['conv'] is True
        assert row['initial_proposal_order']['effective'] == order
    else:
        assert 'initial_proposal_order' not in row


@pytest.mark.parametrize('mode', ['failure', 'duplicate'])
def test_failed_or_duplicate_first_attempt_spends_existing_budget(monkeypatch, mode):
    from probe.m3.unique_search import UniqueBudget, arrangement_input_key
    search, ctx, cfg, it = search_fixture(monkeypatch)
    pools = []
    original_pool = search.DesignerPool
    def pool(*args, **kwargs):
        result = original_pool(*args, **kwargs)
        pools.append(result)
        if mode == 'duplicate':
            comp = search.compile_intent(ctx, it)
            k = arrangement_input_key(comp['arrangements'][0], comp['pairs'], ctx.seed_block)
            result.input_keys.add(('arr', k, tuple(sorted(comp['labels'])), 'r7conv'))
        return result
    monkeypatch.setattr(search, 'DesignerPool', pool)
    def fail(*args, **kwargs):
        raise ValueError('deliberate candidate failure')
    monkeypatch.setattr(search, 'make_state', fail)
    with pytest.raises(RuntimeError, match='no routed candidates'):
        search.run_designer_method(ctx, cfg, it, budget=UniqueBudget(target=1, max_attempts=1),
                                  initial_proposal_order='converge_first')
    p = pools[0]
    assert len(p.attempts) == 1 and not p.cands
    assert p.attempts[0]['status'] == ('candidate_error' if mode == 'failure' else 'duplicate_input')
    assert p.stop_reason == 'attempt_limit'
    assert ctx._initial_proposal_order_report['first_actual_source'] == 'intent_converge'
    assert ctx._initial_proposal_order_report['n_attempts'] == 1
    assert ctx._initial_proposal_order_report['fallback_reason']


def test_unavailable_convergence_reports_legacy_fallback(monkeypatch):
    from probe.m3.unique_search import UniqueBudget
    search, ctx, cfg, it = search_fixture(monkeypatch)
    ctx._r7_glyph_face = False
    row = search.run_designer_method(ctx, cfg, it, budget=UniqueBudget(target=1),
                                     initial_proposal_order='converge_first')
    report = row['initial_proposal_order']
    assert report['effective'] == 'legacy' and report['first_actual_source'] == 'zsrc'
    assert report['fallback_reason'] == 'validated_convergence_unavailable'
