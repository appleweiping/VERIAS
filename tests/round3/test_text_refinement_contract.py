"""Actual saved-file negative for bounded post-route text refinement."""
from n2s.display import check_lines, scene_from_drawio
from n2s.drawio import to_drawio
from n2s.realize import _refine_device_text
from n2s.schematic import Inst, Schematic
from n2s.symbols import LIB, Symbol


def test_text_refinement_cannot_trade_device_failures_for_a_new_annotation_collision():
    sch = Schematic('no_transferred_collision')
    sch.add(Inst('m', LIB['pmos3'], 250, 250, dev='MP2', label='MP2\npmos_rvt\nnf=16'))
    sch.add(Inst('rail', LIB['gnd'], 310, 307, role='gnd'))
    sch.add(Inst('note', Symbol('annotation', 55, 14, {}), 288, 251, role='annot', label='NODE'))
    before = check_lines(scene_from_drawio(to_drawio(sch, writer='object')))
    assert all(line.ok for line in before['note'])
    assert sum(not line.ok for line in before['m']) == 3
    original_geometry = {i.id: (i.bbox(), dict(i.sym.pins)) for i in sch.insts.values()}
    _refine_device_text(sch)
    after = check_lines(scene_from_drawio(to_drawio(sch, writer='object')))
    # Previously accepted dy=-12 reduced severe lines 3 -> 2, but made NODE
    # collide with MP2 and increased the number of failing lines 3 -> 4.
    assert all(line.ok for line in after['note'])
    assert {i.id: (i.bbox(), dict(i.sym.pins)) for i in sch.insts.values()} == original_geometry
