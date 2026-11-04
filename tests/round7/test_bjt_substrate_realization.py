"""Explicit R3 BJT substrates remain actual saved terminals, never inferred hints."""
import copy

import pytest

from n2s.config import profile
from n2s.drawio import read_drawio, to_drawio
from n2s.extract import extract
from n2s.netlist import parse_netlist
from n2s.pipeline import evaluate, generate
from n2s.realize import realize
from n2s.reverify import reverify
from n2s.symbols import LIB, _bjt


def drawing(kind='npn', substrate='substrate', flip=False, *, profile_name='r3', bulk_rule='implied_bulk'):
    source = (f'.model qmodel {kind} is=1e-14\n'
              f'Q1 vout vin tail {substrate} qmodel area=2 m=3\n')
    c = parse_netlist(source, 'bjt_substrate', profile='r3', title=False)
    cfg = profile(profile_name).replace(containers='off', gate_side='none', bulk_rule=bulk_rule)
    _, st, pl = generate(c, cfg=cfg, time_limit=.2, seed=0)
    pl.flipH['Q1'] = flip
    return c, realize(c, pl, st, cfg=cfg), cfg


@pytest.mark.parametrize('kind', ['npn', 'pnp'])
@pytest.mark.parametrize('substrate', ['substrate', 'tail', '0', 'vee'])
@pytest.mark.parametrize('flip', [False, True])
def test_four_terminal_bjt_survives_saved_binding_and_attributes(kind, substrate, flip):
    c, sch, cfg = drawing(kind, substrate, flip)
    inst = sch.insts['dev_Q1']
    assert inst.sym.name == kind+'4'
    assert inst.flipH == flip and inst.pin_map == {'c':'c', 'b':'b', 'e':'e', 's':'s'}
    text = to_drawio(sch)
    saved = read_drawio(text)
    actual, stats = extract(saved, naming='r3', ir='canon')
    assert not stats['unattached_pins'] and not stats['dangling_ends']
    assert actual.devices[0].pins == c.devices[0].pins
    ev = evaluate(c, saved, cfg=cfg)
    assert ev['verified'] and ev['exact_attr'], ev['issue_details']
    assert reverify(text, source=c).verified


def test_explicit_r3_keeps_substrate_even_with_legacy_mos_bulk_rule():
    c, sch, cfg = drawing(bulk_rule='r2')
    assert set(sch.insts['dev_Q1'].sym.pins) == {'c','b','e','s'}
    assert evaluate(c, sch, cfg=cfg)['verified']


@pytest.mark.parametrize('kind', ['npn', 'pnp'])
def test_legacy_three_pin_symbols_and_r2_selection_are_unchanged(kind):
    original = _bjt(kind)
    assert LIB[kind] == original
    assert LIB[kind+'4'].pins == {**original.pins, 's': (40,30)}
    assert LIB[kind+'4'].prims[:len(original.prims)] == original.prims
    _, old, _ = drawing(kind, profile_name='r2', bulk_rule='r2')
    assert old.insts['dev_Q1'].sym.name == kind
    assert set(old.insts['dev_Q1'].pin_map) == {'c','b','e'}
    c = parse_netlist(f'.model qb {kind}\nQ1 vout vin tail qb\n', 'three', profile='r3', title=False)
    sch, _, _ = generate(c, cfg=profile('r3').replace(containers='off'), time_limit=.2, seed=0)
    assert sch.insts['dev_Q1'].sym.name == kind
    assert set(sch.insts['dev_Q1'].sym.pins) == {'c','b','e'}


def test_substrate_disconnect_wrong_connection_and_three_pin_replacement_fail():
    c, sch, cfg = drawing()
    saved = read_drawio(to_drawio(sch))
    point = saved.insts['dev_Q1'].pin_xy('s')
    bad = copy.deepcopy(saved)
    bad.wires = [w for w in bad.wires if point not in w.pts]
    assert not evaluate(c, bad, cfg=cfg)['verified']
    assert not reverify(to_drawio(bad), source=c).verified
    from n2s.schematic import Wire
    wrong = copy.deepcopy(bad)
    target = wrong.insts['dev_Q1'].pin_xy('e')
    wrong.wires.append(Wire('tail', [point, (point[0], target[1]), target]))
    assert not evaluate(c, wrong, cfg=cfg)['verified']
    replaced = copy.deepcopy(saved)
    replaced.insts['dev_Q1'].sym = LIB['npn']
    replaced.insts['dev_Q1'].pin_map = {'c':'c','b':'b','e':'e'}
    replaced.insts['dev_Q1'].attrs['n2s_s'] = 'substrate'  # hidden hints are not terminals
    assert not evaluate(c, replaced, cfg=cfg)['verified']
    assert not reverify(to_drawio(replaced), source=c).verified


def test_unsupported_fifth_role_is_not_truncated():
    c, sch, cfg = drawing()
    _, st, pl = generate(c, cfg=cfg, time_limit=.2, seed=0)
    c.devices[0].pins['t'] = 'thermal'
    with pytest.raises(NotImplementedError, match='unsupported pin.*t'):
        realize(c, pl, st, cfg=cfg)
    assert c.devices[0].pins['t'] == 'thermal'


@pytest.mark.parametrize('field', ['area', 'model'])
def test_actual_changed_bjt_parameter_or_model_is_rejected(field):
    c, sch, cfg = drawing()
    saved = read_drawio(to_drawio(sch))
    inst = saved.insts['dev_Q1']
    if field == 'area':
        inst.label = inst.label.replace('area=2', 'area=5')
        inst.attrs['n2s_p_area'] = inst.attrs['n2s_v_area'] = '5'
    else:
        inst.label = inst.label.replace('qmodel', 'changed_model')
        inst.attrs['n2s_model'] = 'changed_model'
    actual, _ = extract(saved, naming='r3', ir='canon')
    if field == 'area':
        assert actual.devices[0].params['area'].value == 5
    else:
        assert actual.devices[0].model.text == 'changed_model'
    assert not evaluate(c, saved, cfg=cfg)['verified']
