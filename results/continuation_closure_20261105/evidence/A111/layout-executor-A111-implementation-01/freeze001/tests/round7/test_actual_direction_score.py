"""A111 accepted physical direction; saved test fixtures only, no archive rescore."""
import copy
from dataclasses import replace
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from n2s.config import profile
from n2s.drawio import read_drawio, to_drawio
from n2s.pipeline import evaluate
from n2s.intent import rule_intent
from probe.m3 import designer_search as DS, drawing as DR
from probe.m3.search import Evaluator
from probe.m3.unique_search import UniqueBudget

ROOT = Path(__file__).resolve().parents[2]
FIX = ROOT / 'tests/round3/fixtures/readability'


@pytest.fixture
def case():
    from scripts.run_align_deepseek import load_item
    from n2s.search import arrangement_context
    ctx = arrangement_context(load_item(FIX / 'linear_equalizer.sp'))
    final = read_drawio((FIX / 'linear_equalizer_mirrored.drawio').read_text())
    raw = DR.mirror_schematic(final)
    cfg = replace(ctx.cfg, body_final=False)
    it = rule_intent(ctx)
    p = DS.DesignerPool(ctx, cfg, Evaluator(), 'test', UniqueBudget(target=1), it, ctx.z.direction,
                        direction_frame='resolved_actual', execution_config=profile('r3'))
    text = to_drawio(raw, cfg=profile('r3'))
    raw.meta['production_verdict'] = evaluate(ctx.c, raw, cfg=profile('r3'))
    m = DR.measure(ctx, raw, text, raw.meta['production_verdict']['verified'], 0, [], cfg)
    ev = NS(sch=raw, text=text, m=m, ph='saved', labels=frozenset(), t=0, pl=None, geom={}, block_of={})
    c = NS(idx=0, source='fixture', stage='arr', parent=None, labels=frozenset(), ev=ev, m=m,
           state=NS(arr=None, pairs=ctx.pairs0, leaves={}))
    p.cands.append(c)
    return ctx, cfg, it, p, c


@pytest.mark.parametrize('context', [None, profile('r2'), replace(profile('r3'), writer='r2'),
                                     replace(profile('r3'), gate='r2')])
def test_invalid_context_rejected_before_any_mutation(case, context, monkeypatch):
    ctx, cfg, it, _, _ = case
    before = copy.deepcopy(vars(ctx))
    monkeypatch.setattr(DS, 'compile_intent', lambda *a: pytest.fail('compile reached'))
    with pytest.raises(ValueError, match='explicit supported R3'):
        DS.run_designer_method(ctx, cfg, it, direction_frame='resolved_actual', execution_config=context)
    assert vars(ctx).keys() == before.keys()
    assert ctx.c.to_spice() == before['c'].to_spice()
    assert not hasattr(ctx, '_draw_deadline')


@pytest.mark.parametrize('corrupt', ['r2', 'string_param', 'string_model', 'no_canon_marker'])
def test_actual_source_must_be_canonical(case, corrupt):
    from n2s.netlist import parse_netlist
    ctx, cfg, _, _, _ = case
    c = copy.deepcopy(ctx.c)
    if corrupt == 'r2':
        c = parse_netlist('R1 a 0 1k', profile='r2')
    elif corrupt == 'no_canon_marker':
        c.meta.pop('value_types')
    elif corrupt == 'string_param':
        c.devices[0].params['bad'] = '1'
    else:
        c.devices[0].model = 'bad'
    with pytest.raises(ValueError, match='canonical'):
        DS.validate_direction_context(c, 'resolved_actual', profile('r3'), cfg)


def test_actual_accepts_mirror_serializes_and_keeps_raw(case):
    ctx, _, _, p, c = case
    before = copy.deepcopy(c.ev)
    v = p.accepted_view(c)
    assert v.error is None, v.error
    assert v.metrics['verified'] and v.decision['applied'] and v.decision['mirrored']
    assert v.sha256 == hashlib.sha256(v.text.encode()).hexdigest()
    assert DR.centres(v.sch) != DR.centres(c.ev.sch)
    assert c.ev.sch == before.sch and c.ev.m == before.m and c.ev.text == before.text
    assert evaluate(ctx.c, read_drawio(v.text), cfg=profile('r3'))['verified']
    assert to_drawio(v.sch, cfg=profile('r3')) == v.text
    assert p.accepted_view(c) is v and p.direction_stats['resolved'] == 1
    assert p.key(c)[0] == 0
    assert p.dco(c) == p.cost_actual(v.sch, v.layout, v.metrics, c.source)


@pytest.mark.parametrize('ambient', ['r2', 'r3'])
def test_explicit_context_is_independent_of_environment(case, monkeypatch, ambient):
    _, _, _, p, c = case
    monkeypatch.setenv('N2S_PROFILE', ambient)
    v = p.accepted_view(c)
    assert v.error is None and v.decision['mirrored'] and v.metrics['verified']
    assert 'n2s_writer="object"' in v.text


@pytest.mark.parametrize('change', ['geometry', 'text', 'intent', 'direction'])
def test_cache_follows_actual_payload_and_context(case, change):
    _, _, _, p, c = case
    first = p.accepted_view(c)
    if change == 'geometry':
        next(iter(c.ev.sch.insts.values())).x += 10
    elif change == 'text':
        next(i for i in c.ev.sch.insts.values() if i.role == 'device').label += '\nextra=1'
    elif change == 'intent':
        p.intent.port_sides = dict(p.intent.port_sides, new_signal='left')
    else:
        p.direction = None
    assert p.accepted_view(c) is not first
    assert p.direction_stats['resolved'] == 2


def test_shared_eval_and_invalid_raw_never_promoted(case):
    _, _, _, p, c = case
    other = copy.copy(c)
    other.idx = 1
    before = copy.deepcopy(c.ev)
    p.accepted_view(c)
    p.accepted_view(other)
    assert c.ev is other.ev and c.ev.sch == before.sch and c.m == before.m
    c.m['verified'] = False
    assert not p.accepted_view(c).metrics['verified']
    assert p.key(c)[0] == 1


def test_real_visibility_regression_keeps_raw_direction(case, monkeypatch):
    _, _, _, p, c = case
    # The reverse of the existing saved-mirror positive has passive captions
    # whose unchanged physical alignment regresses on a real global reflection.
    proposed = read_drawio((FIX / 'linear_equalizer_mirrored.drawio').read_text())
    for name in ('dev_C4', 'dev_R3'):
        proposed.insts[name].flipH = False
    # Force the existing geometric normalizer toward that actual reflected view.
    p.direction = NS(seeds=['xI0.MN0'], sinks=['xI1.MN0'])
    p.conventions = 'r5'
    p.intent.port_sides = {'vout_ctle1': 'left', 'vout_ctle2': 'left'}
    # Use the real normalizer with force=True through its unchanged vote contract.
    monkeypatch.setattr(DR, 'mirror_schematic', lambda _: copy.deepcopy(proposed))
    with pytest.MonkeyPatch.context() as m:
        m.setattr(DS, 'side_mirror_vote', lambda *a: 1)
        before = to_drawio(c.ev.sch, cfg=profile('r3'))
        v = p.accepted_view(c)
    assert v.error is None
    assert not v.decision['applied'] and not v.decision['norm_ok']
    assert v.decision['reason'] in ('visibility_regression', 'electrical_verification_failed')
    assert v.text == before
    assert p.dco(c) == p.cost_actual(v.sch, v.layout, v.metrics, c.source)


def test_normalizer_exception_fails_closed(case, monkeypatch):
    _, _, _, p, c = case
    monkeypatch.setattr(DS, 'normalize', lambda *a, **k: (_ for _ in ()).throw(ValueError('failed')))
    v = p.accepted_view(c)
    assert v.error and not v.metrics['verified']
    assert p.key(c)[0] == 1 and p.dco(c)['DCO'] == float('inf')


@pytest.mark.parametrize('source,glyph', [('template_cell', False), ('fixture', True)])
def test_no_mirror_exceptions_stay_as_drawn(case, source, glyph, monkeypatch):
    _, _, _, p, c = case
    p.conventions = 'r5'
    c.source = source
    monkeypatch.setattr(DS, 'side_mirror_vote', lambda *a: 1)
    monkeypatch.setattr(DS, 'has_directional_glyphs', lambda *a: glyph)
    monkeypatch.setattr(DS, 'normalize', lambda *a, **k: pytest.fail('unexpected normalize'))
    v = p.accepted_view(c)
    assert not v.decision['requested'] and not v.decision['applied']
    assert v.text == to_drawio(c.ev.sch, cfg=profile('r3'))


def test_severity_text_and_convention_filters_use_views(case, monkeypatch):
    ctx, cfg, _, p, c = case
    d = copy.copy(c); d.idx = 1; d.source = 'other'
    p.cands = [c, d]
    p.cfg = NS(**dict(vars(cfg), severe_steps=True))
    v = p.accepted_view(c)
    views = {0: replace(v, metrics=dict(v.metrics, visual_severe=6)),
             1: replace(v, metrics=dict(v.metrics, visual_severe=9))}
    monkeypatch.setattr(p, 'accepted_view', lambda x: views[x.idx])
    assert p.device_text_lines(p.cands) == 2
    assert p.severe_step(8) == 0 and p.severe_step(9) == 1
    views[1].metrics['verified'] = False
    p.conventions = 'r5'; ctx._r7_replica_devs = ['device']
    seen = []
    monkeypatch.setattr(p, 'replicas_in_order', lambda x, _: seen.append(x.idx) or True)
    p.select_designer()
    assert seen == [0]


def test_legacy_default_retains_observations(case):
    _, _, _, p, c = case
    p.direction_frame = 'legacy_anticipated'
    before = copy.deepcopy(c.ev)
    p.dco(c); p.key(c)
    assert p.metrics(c) is c.m and p.schematic(c) is c.ev.sch
    assert c.ev.sch == before.sch and c.ev.m == before.m
    assert p.direction_stats['resolved'] == 0


def _saved_only_run(case, monkeypatch):
    ctx, cfg, it, _, c = case
    before = copy.deepcopy(c.ev)
    def inject(pool, *args, **kwargs):
        if not pool.cands:
            pool.cands.append(c)
    monkeypatch.setattr(DS, '_arr_attempt', inject)
    monkeypatch.setattr(DS, 'refill', lambda *a: None)
    result = DS.run_designer_method(
        ctx, cfg, it, budget=UniqueBudget(target=1), control_proposals=False,
        intent_proposals=False, selection='review_wired', direction_frame='resolved_actual',
        execution_config=profile('r3'))
    assert c.ev.sch == before.sch and c.ev.m == before.m and c.ev.text == before.text
    return result


def test_saved_only_selection_and_persistence_share_exact_accepted_view(case, monkeypatch, tmp_path):
    from scripts.r4_run_designer import persist_selection
    row = _saved_only_run(case, monkeypatch)
    p = row['_pool']; c = p.cands[0]
    v = p.accepted_view(c)
    assert row['selection_DCO'] == row['DCO'] == p.dco(c)
    assert row['selection_metrics'] == v.metrics
    assert row['DCO_artifact_sha256'] == v.sha256
    assert row['final_artifact_sha256'] == v.sha256
    # The view was resolved during selection and is not mirrored again at export.
    assert p.direction_stats['resolved'] == 1
    raw = to_drawio(c.ev.sch, cfg=profile('r3'))
    out, cands = persist_selection(row, tmp_path)
    assert (tmp_path / 'cand_000.drawio').read_text() == raw
    assert (tmp_path / 'selected_normalized.drawio').read_text() == v.text
    assert (tmp_path / 'cand_000.accepted.drawio').read_text() == v.text
    assert hashlib.sha256((tmp_path / 'selected.drawio').read_bytes()).hexdigest() == v.sha256
    assert cands[0]['DCO_artifact_sha256'] == v.sha256
    assert out['selected_artifact']['normalized_sha256'] == v.sha256
    assert p.direction_stats['resolved'] == 1


def test_changed_normalized_geometry_cannot_be_blessed_by_flags(case, monkeypatch, tmp_path):
    from scripts.r4_run_designer import persist_selection
    row = _saved_only_run(case, monkeypatch)
    row['_normalized_sch'].insts[next(iter(row['_normalized_sch'].insts))].x += 10
    row['dir_mirrored'] = True; row['dir_ok'] = True
    with pytest.raises(ValueError, match='normalized bytes differ'):
        persist_selection(row, tmp_path)
    assert not (tmp_path / 'selected_normalized.drawio').exists()


def test_changed_raw_candidate_after_selection_is_rejected(case, monkeypatch, tmp_path):
    from scripts.r4_run_designer import persist_selection
    row = _saved_only_run(case, monkeypatch)
    raw = row['_pool'].cands[0].ev.sch
    next(iter(raw.insts.values())).x += 10
    with pytest.raises(ValueError, match='raw selected candidate changed'):
        persist_selection(row, tmp_path)
    assert not (tmp_path / 'selected_normalized.drawio').exists()


@pytest.mark.parametrize('reject', [False, True])
def test_body_final_accepted_and_rejected_frames(reject, monkeypatch, tmp_path):
    # A normal small unit-test DUT, not one of the four archived A105 candidates.
    from n2s.netlist import parse_top
    from probe.m3.context import build_ctx
    from probe.m3.config import ProbeConfig
    from scripts.r4_run_designer import persist_selection
    deck = '.subckt cell in out vdd\nM1 out in tail tail nmos w=2u l=1u\nR1 tail 0 1k\nR2 vdd out 1k\n.ends cell\n'
    c = parse_top(deck, 'cell', top='cell', profile='r3', title=False)
    cfg = ProbeConfig(production=True, gate='verified', label_port='keep', body_final=True)
    ctx = build_ctx({'id': 'body', 'circuit': c, 'caption': None, 'source': 'unit fixture'}, cfg)
    if reject:
        monkeypatch.setattr(DS, 'validate_body_transform',
                            lambda *a: (_ for _ in ()).throw(ValueError('reject actual body change')))
    row = DS.run_designer_method(ctx, cfg, rule_intent(ctx), budget=UniqueBudget(target=1),
                                selection='review_wired', direction_frame='resolved_actual',
                                execution_config=profile('r3'))
    assert row['body_tie_final']['applied'] is not reject
    if reject:
        assert row['final_artifact_sha256'] == row['selection_artifact_sha256']
    else:
        assert row['final_artifact_sha256'] != row['selection_artifact_sha256']
    assert row['DCO_frame'] == 'selection_accepted'
    assert row['final_artifact_DCO_frame'] == 'final_saved_readback'
    final = read_drawio(to_drawio(row['_sch'], cfg=profile('r3')))
    final.meta['production_verdict'] = evaluate(c, final, cfg=profile('r3'))
    assert final.meta['production_verdict']['verified']
    assert row['final_artifact_DCO'] == row['_pool'].cost_actual(
        final, __import__('n2s.designer_fidelity', fromlist=['layout_from_schematic']).layout_from_schematic(final),
        row['final_artifact_metrics'], row['selected_source'])
    persist_selection(row, tmp_path)


def test_build_arm_declines_before_mutating_item(case, monkeypatch):
    from scripts.r4_run_designer import build_arm
    ctx, _, _, _, _ = case
    item = {'id': 'fixture', 'circuit': ctx.c}
    before = copy.deepcopy(item)
    with pytest.raises(ValueError, match='explicit supported R3'):
        build_arm(item, direction_frame='resolved_actual', execution_config=profile('r2'))
    assert item == before


@pytest.mark.parametrize('site', ['serialize', 'binding', 'readback', 'layout', 'cost'])
def test_all_accepted_view_failures_are_cached_unverified(case, monkeypatch, site):
    import n2s.drawio
    import n2s.designer_fidelity
    _, _, _, p, c = case
    def fail(*args, **kwargs):
        raise ValueError('broken ' + site)
    if site == 'serialize':
        monkeypatch.setattr(n2s.drawio, 'to_drawio', fail)
    elif site == 'binding':
        monkeypatch.setattr(p.intent, 'to_json', fail)
    elif site == 'readback':
        monkeypatch.setattr(n2s.drawio, 'read_drawio', fail)
    elif site == 'layout':
        monkeypatch.setattr(n2s.designer_fidelity, 'layout_from_schematic', fail)
    else:
        monkeypatch.setattr(p, 'cost_actual', fail)
    v = p.accepted_view(c)
    assert not v.metrics['verified'] and v.error and v.layout is None
    assert p.key(c)[0] == 1 and p.dco(c)['DCO'] == float('inf')
    assert p.accepted_view(c) is v
    assert p.direction_stats['resolved'] == p.direction_stats['errors'] == 1
    assert p.direction_stats['seconds'] >= 0


def test_stage_and_replica_geometry_read_accepted_view(case):
    ctx, _, _, p, c = case
    p.intent.relations = []
    v = p.accepted_view(c)
    points = v.layout.centers
    row = next([d for d in points if points[d][1] == y] for y in sorted({a[1] for a in points.values()})
               if len({points[d][0] for d in points if points[d][1] == y}) > 1)
    left, right = min(row, key=lambda d: points[d][0]), max(row, key=lambda d: points[d][0])
    ctx.h = NS(units={'left': NS(devices=[left]), 'right': NS(devices=[right])})
    assert p.stages_beside(c, [('right', 'left')])
    assert not p.stages_beside(c, [('left', 'right')])
    assert p.replicas_in_order(c, [[left], [right]])
    assert not p.replicas_in_order(c, [[right], [left]])
    assert v.layout.centers[left][0] < v.layout.centers[right][0]
    raw = __import__('n2s.designer_fidelity', fromlist=['layout_from_schematic']).layout_from_schematic(c.ev.sch)
    assert raw.centers[left][0] > raw.centers[right][0]


def test_legacy_helper_matches_original_on_r2_bytes(case):
    ctx, cfg, _, _, c = case
    left, right = copy.deepcopy(c.ev.sch), copy.deepcopy(c.ev.sch)
    expected = DR.normalize(ctx, left, ctx.z.direction, cfg)
    got = DR.resolve_direction(ctx, right, ctx.z.direction, cfg)
    assert expected[2:] == got[2:]
    assert to_drawio(expected[0], cfg=profile('r2')) == to_drawio(got[0], cfg=profile('r2'))
    assert to_drawio(expected[0], cfg=profile('r3')) == to_drawio(got[0], cfg=profile('r3'))


@pytest.mark.parametrize('selection', ['designer', 'j', 'review_wired'])
def test_actual_block_final_does_not_reset_budget_or_deadline(case, selection, monkeypatch):
    import n2s.logic_template
    ctx, _, _, p, _ = case
    p.selection = selection
    ctx._draw_deadline = p.t0 + p.budget.max_seconds
    before = (p.t0, p.budget, list(p.attempts), ctx._draw_deadline)
    monkeypatch.setattr(n2s.logic_template, 'glyph_gates', lambda _: ['glyph'])
    monkeypatch.setattr(DS, '_block_attempts', lambda *a, **k: pytest.fail('exhausted budget'))
    DS._block_final(p, ctx)
    assert (p.t0, p.budget, p.attempts, ctx._draw_deadline) == before
    assert p.block_report[-1]['profile'] == selection
    assert p.block_report[-1]['direction_frame'] == 'resolved_actual'
    assert p.block_report[-1]['added'] == 0
