"""Long source master names cannot seal a logic gate's real power exits."""
from copy import deepcopy

import pytest

from n2s.drawio import read_drawio, to_drawio
from n2s.realize import _block_box, _cell, _clear_logic_label_pins, _escape, _label_box
from n2s.render import to_svg
from n2s.schematic import Inst, Schematic
from n2s.symbols import cell_glyph


def gate(kind, h=False, v=False, long=True):
    inputs = ['a'] if kind == 'inv' else ['a', 'b']
    ports = [*inputs, 'z', 'vdd', 'vss']
    model = 'DC_converter_2018_11_09_NAND_gate_schematic' if long else 'INV'
    fn = {'kind': kind, 'in': inputs, 'out': ['z'], 'top': ['vdd'], 'bottom': ['vss']}
    sym = cell_glyph(model, fn, len(ports), ports)
    roles = {p: f'p{i}' for i, p in enumerate(ports)}
    inst = Inst('dev_xi3', sym, 500, 100, flipH=h, flipV=v, label=f'xi3\n{model}', dev='xi3',
                pin_map={p: p for p in sym.pins}, attrs={
                    'n2s_name': 'xi3', 'n2s_kind': 'subckt', 'n2s_letter': 'X', 'n2s_model': model})
    return inst, roles


def exits_clear(inst):
    occupied = set()
    _block_box(_label_box(inst), occupied, lattice=True)
    return all((_cell(inst.pin_xy(r))[0], _cell(inst.pin_xy(r))[1] - step) not in occupied
               for r in inst.sym.pins if _escape(inst, r) == 'U' for step in (1, 2))


@pytest.mark.parametrize('kind', ['inv', 'nand', 'nor'])
@pytest.mark.parametrize('h,v', [(False, False), (True, False), (False, True), (True, True)])
def test_full_text_clearance_preserves_body_and_nonoutput_world_pins_in_saved_geometry(kind, h, v):
    inst, roles = gate(kind, h, v)
    old = deepcopy(inst)
    old_pins = {r: old.pin_xy(r) for r in old.sym.pins}
    assert not exits_clear(inst)  # Actual source-name obstruction, including reflected ground pins.
    report = _clear_logic_label_pins(inst)
    assert report and report['new_width'] > report['old_width']
    assert exits_clear(inst)
    output = roles['z']
    assert all(inst.pin_xy(r) == p for r, p in old_pins.items() if r != output)
    delta = inst.sym.w - old.sym.w
    assert inst.pin_xy(output) == (old_pins[output][0] + (-delta if h else delta), old_pins[output][1])
    # Only the existing output line's endpoint changes; its body/bubble start stays fixed.
    changed = [(before, after) for before, after in zip(old.sym.prims, inst.sym.prims) if before != after]
    assert len(changed) == 1
    assert changed[0][0][0] == changed[0][1][0] == 'line'
    assert changed[0][0][1][0] == changed[0][1][1][0]
    assert inst.label == old.label and inst.attrs == old.attrs and inst.pin_map == old.pin_map
    schematic = Schematic('clearance')
    schematic.add(inst)
    text = to_drawio(schematic, writer='object')
    saved = read_drawio(text, scene=True)
    observed = saved.insts[inst.id]
    assert observed.label == inst.label and observed.attrs['n2s_model'] == inst.attrs['n2s_model']
    # Existing draw.io normalized constraints retain six decimal places.
    assert all(observed.pin_xy(r) == pytest.approx(inst.pin_xy(r), abs=.00005) for r in inst.sym.pins)
    assert exits_clear(observed)
    svg = to_svg(saved)
    assert inst.attrs['n2s_model'] in svg
    assert f'{inst.sym.w}' in text  # Actual stencil geometry carries the extension.


@pytest.mark.parametrize('kind', ['inv', 'nand', 'nor'])
def test_unobstructed_short_gate_is_exactly_unchanged(kind):
    inst, _ = gate(kind, long=False)
    old = deepcopy(inst)
    schematic = Schematic('short')
    schematic.add(inst)
    before = to_drawio(schematic, writer='object')
    assert exits_clear(inst)
    assert _clear_logic_label_pins(inst) is None
    assert inst == old
    assert to_drawio(schematic, writer='object') == before
