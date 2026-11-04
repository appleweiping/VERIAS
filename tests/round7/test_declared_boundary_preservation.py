"""Late R3 rail-label recovery must retain actual declared native terminals."""
import copy
from dataclasses import replace
import shutil

import pytest

from n2s.config import profile
from n2s.drawio import read_drawio, to_drawio
from n2s.extract import extract
from n2s.netlist import parse_top
from n2s.place import place
from n2s.realize import _unconnected_interface_ports, realize
from n2s.recognize import recognize

DECK = """.model nch nmos level=1
.model pch pmos level=1
.subckt DUT a y vdd vss
mn y a vss vss nch w=1u l=1u
mp y a vdd vdd pch w=2u l=1u
.ends DUT
"""


def labelled_rails(*, override=None, declared=True):
    text = DECK if declared else DECK.replace('.subckt DUT a y vdd vss\n', '').replace('.ends DUT\n', '')
    c = parse_top(text, 'boundary', top='DUT' if declared else None, profile='r3', title=False)
    cfg = profile('r3').replace(containers='off', representation={'rail_prune': True, 'label_port': 'keep'})
    st = recognize(c, cfg=cfg)
    pl = place(c, st, cfg=cfg, time_limit=.3, seed=0)
    kw = {} if override is None else {'port_nets': override}
    sch = realize(c, pl, st, cfg=cfg, rail_labels=True, **kw)
    return c, sch, cfg


def test_labelled_used_formals_get_real_port_stub_and_keep_other_carriers():
    c, sch, cfg = labelled_rails()
    assert set(sch.meta['preserved_interface_ports']) == {'vdd', 'vss'}
    saved = read_drawio(to_drawio(sch))
    for net in ('vdd', 'vss'):
        port = saved.insts[f'port_{net}']
        assert port.role == 'port' and port.net == net
        assert any(port.pin_xy('t') in w.pts for w in saved.wires)
        assert saved.insts[f'boundary_label_{net}'].label == net
    ids = set(sch.insts)
    _unconnected_interface_ports(sch, c, include_used=True)
    assert set(sch.insts) == ids  # repeated producer postpass never duplicates carriers


def test_explicit_anonymous_override_is_preserved_and_recorded():
    _, sch, _ = labelled_rails(override=set())
    assert sch.meta['explicit_port_nets_override'] == []
    assert not sch.meta.get('preserved_interface_ports')
    assert not any(i.role == 'port' and i.net in ('vdd', 'vss') for i in sch.insts.values())


def test_whole_deck_does_not_invent_declared_boundaries():
    c, sch, _ = labelled_rails(declared=False)
    assert not c.ports and not c.interface.ports
    assert not sch.meta.get('preserved_interface_ports')


def test_missing_visible_net_cannot_be_backfilled_from_source_fields():
    c, sch, _ = labelled_rails(override=set())
    sch.insts = {k: i for k, i in sch.insts.items() if not (i.role == 'netlabel' and i.net == 'vss')}
    _unconnected_interface_ports(sch, c, include_used=True)
    assert 'vss' in sch.meta['interface_boundary_unresolved']
    assert not any(i.role == 'port' and i.net == 'vss' for i in sch.insts.values())


@pytest.mark.skipif(not shutil.which('xschem'), reason='actual xschem is required')
def test_native_boundary_comes_from_actual_port_and_delete_is_detected(tmp_path):
    from scripts.verify_align_ngspice import verify_saved_drawing
    c, sch, _ = labelled_rails()
    path = tmp_path / 'saved.drawio'
    path.write_text(to_drawio(sch))
    report = verify_saved_drawing(c, path, source_deck=DECK, top='DUT', out_dir=tmp_path/'positive')
    for key in ('structure', 'name_bound', 'ports', 'pin_fidelity'):
        assert report[key]['status'] == 'passed', report
    bad = copy.deepcopy(sch)
    del bad.insts['port_vss']
    changed = tmp_path/'deleted.drawio'
    changed.write_text(to_drawio(bad))
    report = verify_saved_drawing(c, changed, source_deck=DECK, top='DUT', out_dir=tmp_path/'negative')
    assert report['pin_fidelity']['status'] == 'passed'
    assert report['ports']['status'] == report['name_bound']['status'] == 'failed'
    assert 'vss' not in report['ports']['actual']
