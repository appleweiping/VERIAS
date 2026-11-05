"""Explicit final-caption repair uses actual obstacle edges and unchanged visibility."""
from copy import deepcopy
import xml.etree.ElementTree as ET

import pytest

from n2s import realize as R
from n2s.display import check_lines, scene_from_drawio, text_box, visual_diagnostics
from n2s.drawio import read_drawio, to_drawio
from n2s.schematic import Inst, Schematic, Wire
from n2s.symbols import LIB, Symbol


def corridor(h=True, v=False):
    sch = Schematic('edge_corridor', meta={'profile': 'r3'})
    sch.add(Inst('q', LIB['pmos4'], 320, 280, flipH=h, flipV=v, dev='Q',
                 label='Q\nlr=120n nr=1\nwr=600n', attrs={'n2s_name': 'Q', 'n2s_p_lr': '120n'}))
    channel = 320 if h else 360
    sch.dots['junction'] = (channel, 360, 'signal')
    # A narrow caption corridor remains between the gate wire and junction.
    # The upper/lower wires block all old body-relative placements.
    sch.wires = [Wire('fence', [(180, y), (500, y)]) for y in (255, 310, 380)]
    sch.wires.append(Wire('signal', [(channel, 340), (channel, 360)]))
    sch.add(Inst('opposite', Symbol('obstacle', 120, 60, {}), 361 if h else 199, 280,
                 role='device', dev='obstacle'))
    return sch


def checks(sch):
    return check_lines(scene_from_drawio(to_drawio(sch, writer='object')))


def physical(sch):
    return ({iid: (i.bbox(), i.flipH, i.flipV, dict(i.sym.pins),
                   {p: i.pin_xy(p) for p in i.sym.pins}, i.pin_map, i.label,
                   {k: v for k, v in i.attrs.items() if k not in ('n2s_label_dx', 'n2s_label_dy')})
             for iid, i in sch.insts.items()}, deepcopy(sch.wires), dict(sch.dots))


@pytest.mark.parametrize('h,v', [(True, False), (False, False), (True, True), (False, True)])
def test_mirrored_corridor_only_clears_after_old_24_and_actual_serialization(h, v):
    sch = corridor(h, v)
    original = physical(sch)
    R._refine_device_text(sch)
    legacy = sch.meta['text_refinement']['body_relative_fallback']['cells'][0]
    assert not legacy['accepted'] and legacy['proposals_checked'] == 24
    assert any(line.reasons for line in checks(sch)['q'])
    R._refine_device_text(sch, edge_fallback=True, profile='r3')
    assert physical(sch) == original
    assert all(line.ok for lines in checks(sch).values() for line in lines)
    record = sch.meta['text_refinement']['obstacle_edge_fallback']['cells'][0]
    assert record['accepted'] and record['actual_serialized_scene_checked']
    assert record['formula'] == f'owner_{"left" if h else "right"}_blocker_above'
    assert (record['dx'], record['dy']) == pytest.approx((2 if h else -2, -14.2))
    assert record['considered_blockers'] == 1 and not record['blockers_capped']
    assert 1 <= record['proposals_checked'] <= 8
    xml = to_drawio(sch, writer='object')
    actual = read_drawio(xml, scene=True)
    assert actual.insts['q'].label == sch.insts['q'].label
    assert actual.insts['q'].bbox() == sch.insts['q'].bbox()
    assert {p: actual.insts['q'].pin_xy(p) for p in actual.insts['q'].sym.pins} == {
        p: sch.insts['q'].pin_xy(p) for p in sch.insts['q'].sym.pins}
    cell = next(t for t in scene_from_drawio(xml).texts if t.id == 'q')
    assert text_box(cell) == pytest.approx(R._label_box(actual.insts['q']))
    obj = next(o for o in ET.fromstring(xml).iter('object') if o.get('id') == 'q')
    offset = obj.find('mxCell/mxGeometry/mxPoint')
    assert tuple(float(offset.get(k)) for k in ('x', 'y')) == pytest.approx(R.label_style(sch.insts['q'])[1])
    # Removing just the accepted offsets restores the visible failure.
    actual.insts['q'].attrs.pop('n2s_label_dx')
    actual.insts['q'].attrs.pop('n2s_label_dy')
    assert any(line.reasons for line in checks(actual)['q'])


def test_disabled_option_preserves_exact_old_result_and_metadata():
    old, disabled = corridor(), corridor()
    R._refine_device_text(old)
    R._refine_device_text(disabled, edge_fallback=False, profile='r3')
    assert to_drawio(old, writer='object') == to_drawio(disabled, writer='object')
    assert old.meta['text_refinement'] == disabled.meta['text_refinement']
    assert 'obstacle_edge_fallback' not in old.meta['text_refinement']


@pytest.mark.parametrize('profile,stored', [(None, 'r3'), ('r2', 'r3'), ('r3', 'r2')])
def test_explicit_R3_context_is_required_before_any_mutation(profile, stored):
    sch = corridor()
    sch.meta['profile'] = stored
    before = deepcopy(sch)
    with pytest.raises(ValueError, match='explicit R3'):
        R._refine_device_text(sch, edge_fallback=True, profile=profile)
    assert sch == before


def test_saved_readback_with_no_profile_uses_explicit_context():
    sch = read_drawio(to_drawio(corridor(), writer='object'), scene=True)
    assert 'profile' not in sch.meta
    R._refine_device_text(sch, edge_fallback=True, profile='r3')
    assert visual_diagnostics(checks(sch))['visual_severe'] == 0


def test_eight_formulas_include_top_bottom_contacts_and_deduplicate():
    body, box = (100, 200, 140, 260), (142, 244, 228.4, 287.2)
    blockers = [(0, (137, 277, 143, 283), 'a'), (0, (137, 277, 143, 283), 'b')]
    proposals = list(R._obstacle_edge_text_anchors(body, box, blockers))
    assert len(proposals) == 8
    assert [p[0] for p in proposals] == [
        'owner_left_blocker_above', 'owner_left_blocker_below',
        'owner_right_blocker_above', 'owner_right_blocker_below',
        'owner_above_blocker_left', 'owner_above_blocker_right',
        'owner_below_blocker_left', 'owner_below_blocker_right']
    assert all(p[1] == 'a' for p in proposals)
    for formula, _, dx, dy in proposals:
        moved = (box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy)
        if formula.startswith('owner_above'):
            assert moved[3] == pytest.approx(body[1])
        if formula.startswith('owner_below'):
            assert moved[1] == pytest.approx(body[3])
        if formula.endswith('blocker_left'):
            assert moved[2] == pytest.approx(133)
        if formula.endswith('blocker_right'):
            assert moved[0] == pytest.approx(147)


def test_blocker_cap_is_recorded_and_proposals_are_bounded():
    sch = corridor()
    for n in range(6):
        sch.dots[f'additional{n}'] = sch.dots['junction']
    R._refine_device_text(sch, edge_fallback=True, profile='r3')
    record = sch.meta['text_refinement']['obstacle_edge_fallback']['cells'][0]
    assert len(record['blockers']) == 7
    assert record['considered_blockers'] == 4 and record['blockers_capped']
    assert record['proposals_checked'] <= 32


def test_unobstructed_and_single_line_calls_keep_old_bytes_and_metadata():
    for label in ('Q', 'Q\nlr=120n nr=1\nwr=600n'):
        sch = Schematic('clear', meta={'profile': 'r3'})
        sch.add(Inst('q', LIB['pmos4'], 320, 280, dev='Q', label=label))
        old = deepcopy(sch)
        R._refine_device_text(old)
        R._refine_device_text(sch, edge_fallback=True, profile='r3')
        assert to_drawio(sch, writer='object') == to_drawio(old, writer='object')
        assert sch.meta['text_refinement'] == old.meta['text_refinement']


def test_successful_old_body_anchor_is_not_replaced():
    sch = corridor()
    sch.wires = sch.wires[-1:]
    old = deepcopy(sch)
    R._refine_device_text(old)
    assert old.meta['text_refinement']['body_relative_fallback']['cells'][0]['accepted']
    R._refine_device_text(sch, edge_fallback=True, profile='r3')
    assert to_drawio(sch, writer='object') == to_drawio(old, writer='object')
    assert sch.meta['text_refinement'] == old.meta['text_refinement']


def test_dense_blocker_retains_failure_and_all_physical_geometry():
    sch = corridor()
    sch.add(Inst('blocked', Symbol('blocked', 600, 600, {}), 100, 100, dev='blocked'))
    before = physical(sch)
    R._refine_device_text(sch, edge_fallback=True, profile='r3')
    record = sch.meta['text_refinement']['obstacle_edge_fallback']['cells'][0]
    assert not record['accepted'] and record['proposals_checked'] <= 32
    assert any(line.reasons for line in checks(sch)['q'])
    assert physical(sch) == before
    assert not {'n2s_label_dx', 'n2s_label_dy'} & sch.insts['q'].attrs.keys()


def test_new_caption_issue_cannot_be_transferred_to_readable_annotation():
    sch = corridor()
    sch.add(Inst('note', Symbol('annotation', 1, 14, {}), 307, 306, role='annot', label='B'))
    assert all(line.ok for line in checks(sch)['note'])
    before = physical(sch)
    R._refine_device_text(sch, edge_fallback=True, profile='r3')
    assert all(line.ok for line in checks(sch)['note'])
    assert physical(sch) == before
    record = sch.meta['text_refinement']['obstacle_edge_fallback']['cells'][0]
    assert not record['accepted']


def test_actual_writer_offset_loss_cannot_accept_scene_only_proposal(monkeypatch):
    import n2s.drawio as D
    writer = D.to_drawio
    tried = []
    def broken(sch, *args, **kwargs):
        xml = writer(sch, *args, **kwargs)
        if 'n2s_label_dx' not in sch.insts['q'].attrs:
            return xml
        root = ET.fromstring(xml)
        obj = next(o for o in root.iter('object') if o.get('id') == 'q')
        offset = obj.find('mxCell/mxGeometry/mxPoint')
        offset.set('x', '0')
        offset.set('y', '44')
        tried.append(True)
        return ET.tostring(root, encoding='unicode')
    monkeypatch.setattr(D, 'to_drawio', broken)
    sch = corridor()
    before = physical(sch)
    R._refine_device_text(sch, edge_fallback=True, profile='r3')
    assert tried and physical(sch) == before
    assert not sch.meta['text_refinement']['obstacle_edge_fallback']['cells'][0]['accepted']
    assert not {'n2s_label_dx', 'n2s_label_dy'} & sch.insts['q'].attrs.keys()
