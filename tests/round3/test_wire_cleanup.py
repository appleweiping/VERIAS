"""Real saved 5T geometry and conservative local-routing counterexamples."""
import copy
from pathlib import Path

import pytest

from n2s.config import profile
from n2s.drawio import read_drawio
from n2s.junctions import write_presentation
from n2s.pipeline import evaluate
from n2s.schematic import Inst, Wire
from n2s.symbols import Symbol
from n2s.wire_cleanup import cleanup_common_source_buses
from scripts.run_align_deepseek import load_item

FIXTURE = Path(__file__).parent / 'fixtures' / 'wire_cleanup'


def case():
    c = load_item(FIXTURE / 'five_transistor_ota.sp')['circuit']
    sch = read_drawio((FIXTURE / 'five_transistor_ota.drawio').read_text(), scene=True)
    return c, sch


def test_actual_5t_saved_file_has_flat_tail_and_keeps_full_contract(tmp_path):
    c, sch = case()
    assert evaluate(c, sch, cfg=profile('r3'))['verified']
    out, report = cleanup_common_source_buses(c, sch)
    assert report['n_changed'] == 1
    assert out.wires[16].pts == [(280, 390), (440, 390), (440, 300)]
    assert out.wires[:16] == sch.wires[:16]
    assert out.dots == sch.dots and out.insts == sch.insts
    assert sch.wires[16].pts == [(280, 390), (280, 380), (440, 380), (440, 300)]
    again, repeat = cleanup_common_source_buses(c, out)
    assert repeat['n_changed'] == 0 and again.wires == out.wires
    path = tmp_path / 'five_transistor_ota.display.drawio'
    saved = write_presentation(c, sch, path)
    assert saved['presentation_ok']
    assert saved['after']['verified'] and saved['after']['visible_full']
    assert saved['saved_junction_audit']['all_branches_marked']
    assert saved['after']['wirelength'] == saved['before']['wirelength']
    assert saved['after']['bends'] == saved['before']['bends'] - 1
    actual = read_drawio(path.read_text(), scene=True)
    assert actual.wires[16].pts == out.wires[16].pts
    assert {'tail', 'vop'} <= {i.label for i in actual.insts.values() if i.role == 'netlabel'}


@pytest.mark.parametrize('obstacle', ['foreign_wire', 'body', 'sidebranch', 'old_anchor', 'text', 'oblique'])
def test_occupied_or_ambiguous_bus_is_not_changed(obstacle):
    c, sch = case()
    if obstacle == 'foreign_wire':
        sch.wires.append(Wire('foreign', [(350, 385), (350, 395)]))
    elif obstacle == 'body':
        sch.add(Inst('obstacle', Symbol('obstacle', 8, 6, {}), 346, 387, role='annot'))
    elif obstacle == 'sidebranch':
        sch.wires.append(Wire('tail', [(350, 380), (350, 360)]))
    elif obstacle == 'old_anchor':
        sch.dots['extra'] = (350, 380, 'tail')
    elif obstacle == 'text':
        # The label anchor/body miss the bus, but actual visible text intersects it.
        sch.add(Inst('text', Symbol('netlabel_20', 20, 10, {'t': (0, 10)}),
                     330, 390, role='netlabel', label='occupied', net='occupied'))
    else:
        sch.wires.append(Wire('foreign', [(340, 385), (360, 395)]))
    before = copy.deepcopy(sch)
    out, report = cleanup_common_source_buses(c, sch)
    assert report['n_changed'] == 0 and report['skipped']
    assert out.wires == before.wires and out.insts == before.insts and out.dots == before.dots


def test_matching_wire_metadata_cannot_repair_disconnected_source():
    c, sch = case()
    sch.wires[16].pts[-1] = (440, 310)
    out, report = cleanup_common_source_buses(c, sch)
    assert report['n_changed'] == 0 and out.wires == sch.wires
