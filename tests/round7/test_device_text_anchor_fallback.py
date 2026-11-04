"""Finite decorative anchors preserve the actual scene and electrical geometry."""
from copy import deepcopy
import xml.etree.ElementTree as ET

import pytest

from n2s import realize as R
from n2s.display import check_lines, scene_from_drawio, text_box, visual_diagnostics
from n2s.drawio import read_drawio, to_drawio
from n2s.render import to_svg
from n2s.schematic import Inst, Schematic, Wire
from n2s.symbols import LIB, Symbol


def crowded(h=False, v=False, profile='r3'):
    sch = Schematic('finite_caption', meta={'profile': profile})
    inst = Inst('m', LIB['pmos4'], 320, 280, flipH=h, flipV=v, dev='M6',
                label='M6\nlr=60n nr=1\nwr=600n', attrs={
                    'n2s_name': 'M6', 'n2s_kind': 'pmos', 'n2s_letter': 'M', 'n2s_bulk': 'Vdd',
                    'n2s_p_lr': '60n', 'n2s_p_wr': '600n', 'n2s_p_nr': '1'})
    sch.add(inst)
    channel = 320 if h else 360
    rail_x = 280 if h else 380
    sch.add(Inst('rail', LIB['vdd'], rail_x, 280, role='vdd', net='Vdd', label='Vdd'))
    sch.dots['dot4'] = (channel, 350, 'Dout')
    sch.wires = [Wire('Dout', [(channel, 340), (channel, 350), (channel, 370)]),
                 Wire('Dout', [(channel, 350), (channel + (80 if h else -80), 350)])]
    return sch


def check(sch):
    return check_lines(scene_from_drawio(to_drawio(sch, writer='object')))


def physical(sch):
    return ({iid: (i.bbox(), i.flipH, i.flipV, dict(i.sym.pins),
                   {r: i.pin_xy(r) for r in i.sym.pins}, i.pin_map, i.label,
                   {k: v for k, v in i.attrs.items() if k not in ('n2s_label_dx', 'n2s_label_dy')})
             for iid, i in sch.insts.items()}, deepcopy(sch.wires), dict(sch.dots))


@pytest.mark.parametrize('h,v', [(False, False), (True, False), (False, True), (True, True)])
def test_actual_multiline_junction_failure_gets_serialized_body_anchor_without_physical_changes(h, v):
    sch = crowded(h, v)
    before = physical(sch)
    assert all(any(reason.startswith('G4:') for reason in line.reasons) for line in check(sch)['m'])
    R._refine_device_text(sch)
    assert physical(sch) == before
    result = visual_diagnostics(check(sch))
    assert (result['visual_severe'], result['visual_warnings']) == (0, 0)
    meta = sch.meta['text_refinement']
    assert 'max_shift' not in meta and meta['local_max_shift'] == 12
    record = meta['body_relative_fallback']['cells'][0]
    assert record['accepted'] and record['actual_serialized_scene_checked']
    assert 1 <= record['proposals_checked'] <= 24
    if not h:
        assert record['anchor'] == 'above_right_2'
        assert (record['dx'], record['dy']) == pytest.approx((-81.2, -89.2))
    text = to_drawio(sch, writer='object')
    reread = read_drawio(text, scene=True)
    inst = reread.insts['m']
    assert inst.label == 'M6\nlr=60n nr=1\nwr=600n'
    assert inst.bbox() == sch.insts['m'].bbox()
    assert {r: inst.pin_xy(r) for r in inst.sym.pins} == {r: sch.insts['m'].pin_xy(r) for r in inst.sym.pins}
    cell = next(t for t in scene_from_drawio(text).texts if t.id == 'm')
    assert text_box(cell) == pytest.approx(R._label_box(inst))
    obj = next(o for o in ET.fromstring(text).iter('object') if o.get('id') == 'm')
    offset = obj.find('mxCell/mxGeometry/mxPoint')
    assert float(offset.get('x')) == pytest.approx(float(inst.attrs['n2s_label_dx']))
    assert float(offset.get('y')) == pytest.approx(R.label_style(inst)[1][1])
    svg = ET.fromstring(to_svg(reread))
    labels = {t.text: t for t in svg.iter('{http://www.w3.org/2000/svg}text')}
    for x, y, line, anchor in R.text_lines(inst):
        assert float(labels[line].get('x')) == pytest.approx(x, abs=.06)
        assert float(labels[line].get('y')) == pytest.approx(y, abs=.06)
    assert {'M6', 'lr=60n nr=1', 'wr=600n'}.issubset(labels)


def test_finite_proposals_use_only_body_and_whole_caption_dimensions():
    proposals = list(R._body_text_anchors((320, 280, 360, 340), (362, 324, 441.2, 367.2)))
    assert len(proposals) == 24
    assert [p[0] for p in proposals[:6]] == ['above_left_2', 'below_left_2', 'above_center_2',
                                             'below_center_2', 'above_right_2', 'below_right_2']
    assert proposals[4][1:] == pytest.approx((-81.2, -89.2))
    assert proposals[16][0] == 'above_right_6'


def test_annotation_blocks_a_plausible_anchor_without_transferring_failure():
    sch = crowded()
    sch.add(Inst('note', Symbol('annotation', 50, 14, {}), 300, 248, role='annot', label='NODE'))
    assert all(line.ok for line in check(sch)['note'])
    original = physical(sch)
    R._refine_device_text(sch)
    assert physical(sch) == original
    assert all(line.ok for line in check(sch)['note'])
    record = sch.meta['text_refinement']['body_relative_fallback']['cells'][0]
    assert not record['accepted'] or record['anchor'] != 'above_right_2'


def test_exhausted_blocked_scene_retains_actual_failure_and_adds_no_offsets():
    sch = crowded()
    sch.add(Inst('blocking', Symbol('blocking', 600, 600, {}), 100, 100, label='', dev='blocking'))
    before = physical(sch)
    R._refine_device_text(sch)
    assert physical(sch) == before
    record = sch.meta['text_refinement']['body_relative_fallback']['cells'][0]
    assert not record['accepted'] and record['proposals_checked'] == 24
    assert any(line.reasons for line in check(sch)['m'])
    assert not {'n2s_label_dx', 'n2s_label_dy'} & sch.insts['m'].attrs.keys()


def test_actual_serialization_failure_cannot_accept_a_scene_only_anchor(monkeypatch):
    import n2s.drawio as D
    original = D.to_drawio
    broken_trials = []
    def writer(schematic, *args, **kwargs):
        text = original(schematic, *args, **kwargs)
        if 'n2s_label_dx' not in schematic.insts['m'].attrs:
            return text
        root = ET.fromstring(text)
        obj = next(o for o in root.iter('object') if o.get('id') == 'm')
        offset = obj.find('mxCell/mxGeometry/mxPoint')
        offset.set('x', '0')
        offset.set('y', '44')
        broken_trials.append(True)
        return ET.tostring(root, encoding='unicode')
    monkeypatch.setattr(D, 'to_drawio', writer)
    sch = crowded()
    R._refine_device_text(sch)
    assert broken_trials
    assert not sch.meta['text_refinement']['body_relative_fallback']['cells'][0]['accepted']
    assert 'n2s_label_dx' not in sch.insts['m'].attrs
    assert any(line.reasons for line in check_lines(scene_from_drawio(original(sch, writer='object')))['m'])


def test_readable_R3_bytes_and_legacy_diagnostics_are_unchanged():
    sch = Schematic('readable', meta={'profile': 'r3'})
    sch.add(Inst('m', LIB['pmos4'], 320, 280, dev='M6', label='M6\nlr=60n nr=1\nwr=600n'))
    before = to_drawio(sch, writer='object')
    R._refine_device_text(sch)
    assert to_drawio(sch, writer='object') == before
    assert sch.meta['text_refinement'] == {'max_shift': 12, 'changes': [], 'final_score': (0, 0),
                                           'wire_geometry_changed': False}
    assert 'n2s_label_dx' not in sch.insts['m'].attrs


def test_R2_never_enters_body_fallback_and_retains_legacy_writer_bytes(monkeypatch):
    sch = crowded(profile='r2')
    monkeypatch.setattr(R, '_body_text_anchors', lambda *args: (_ for _ in ()).throw(AssertionError('R2 fallback')))
    before = to_drawio(sch, writer='r2')
    R._refine_device_text(sch)
    assert to_drawio(sch, writer='r2') == before
    assert 'body_relative_fallback' not in sch.meta['text_refinement']
