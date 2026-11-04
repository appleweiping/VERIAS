"""Decorative captions stay distinct while every electrical endpoint stays fixed."""
from copy import deepcopy

import pytest

from n2s.drawio import read_drawio, to_drawio
from n2s.realize import _clear_adjacent_pin_captions, _g3
from n2s.render import to_svg
from n2s.schematic import Inst, Schematic
from n2s.symbols import cell_glyph


def ota(h=False, v=False, collision=True):
    names = ['D1', 'vdd', 'vinn', 'vinp', 'vss', 'vbiasn', 'vbiasnd', 'vbiasp1', 'vbiasp2', 'voutn', 'voutp']
    fn = {'kind': 'ota', 'in': ['vinn', 'vinp'], 'out': ['voutn', 'voutp'],
          'top': ['vdd', 'vbiasp1', 'vbiasp2'], 'bottom': ['vss', 'D1', 'vbiasn', 'vbiasnd']}
    if not collision:
        names.remove('vbiasnd')
        fn['bottom'].remove('vbiasnd')
    sym = cell_glyph('telescopic_ota', fn, len(names), names)
    return Inst('dev_xi0', sym, 500, 100, flipH=h, flipV=v, label='xi0\ntelescopic_ota', dev='xi0',
                pin_map={r: r for r in sym.pins}, attrs={'n2s_name': 'xi0', 'n2s_kind': 'subckt',
                    'n2s_model': 'telescopic_ota', 'n2s_letter': 'X'})


def caption_intervals(inst):
    cw, _ = _g3()
    return {data[2]: (data[0] - cw * data[3] * len(data[2]) / 2,
                     data[0] + cw * data[3] * len(data[2]) / 2)
            for kind, data in inst.sym.prims if kind == 'text' and data[3] == 7}


@pytest.mark.parametrize('h,v', [(False, False), (True, False), (False, True), (True, True)])
def test_actual_adjacent_captions_separate_and_serialize_without_geometry_or_identity_changes(h, v):
    inst = ota(h, v)
    old = deepcopy(inst)
    before = caption_intervals(inst)
    assert before['vbiasn'][1] > before['vbiasnd'][0]
    result = _clear_adjacent_pin_captions(inst, profile='r3')
    assert [c['caption'] for c in result] == ['vbiasn']
    after = caption_intervals(inst)
    assert after['vbiasn'][1] + 2 <= after['vbiasnd'][0]
    assert inst.sym.pins == old.sym.pins and inst.bbox() == old.bbox()
    assert all(inst.pin_xy(r) == old.pin_xy(r) for r in inst.sym.pins)
    assert [(k, d) for k, d in inst.sym.prims if k != 'text'] == [(k, d) for k, d in old.sym.prims if k != 'text']
    assert inst.label == old.label and inst.attrs == old.attrs and inst.pin_map == old.pin_map
    schematic = Schematic('ota')
    schematic.add(inst)
    saved = read_drawio(to_drawio(schematic, writer='object'), scene=True)
    observed = saved.insts[inst.id]
    assert all(observed.pin_xy(r) == pytest.approx(inst.pin_xy(r), abs=.0001) for r in inst.sym.pins)
    observed_intervals = caption_intervals(observed)
    # The reader resolves the actual H transform into stencil primitives.
    a, b = observed_intervals['vbiasn'], observed_intervals['vbiasnd']
    assert a[1] + 2 <= b[0] or b[1] + 2 <= a[0]
    assert 'vbiasn' in to_svg(saved) and 'vbiasnd' in to_svg(saved)
    assert _clear_adjacent_pin_captions(inst, profile='r3') == []  # Idempotent derivative.


@pytest.mark.parametrize('profile,collision', [('r2', True), ('r3', False)])
def test_R2_and_noncolliding_captions_keep_exact_bytes(profile, collision):
    inst = ota(collision=collision)
    old = deepcopy(inst)
    schematic = Schematic('unchanged')
    schematic.add(inst)
    before = to_drawio(schematic, writer='object')
    assert _clear_adjacent_pin_captions(inst, profile=profile) == []
    assert inst == old and to_drawio(schematic, writer='object') == before
