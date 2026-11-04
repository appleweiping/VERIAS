"""Actual native BJT terminals: structural evidence, without numerical PDK claims."""
from __future__ import annotations

import copy
import os
from pathlib import Path
import re
import shutil

import pytest

from n2s.eda import xschem as X
from n2s.config import profile
from n2s.drawio import read_drawio, to_drawio
from n2s.netlist import parse_top
from n2s.pipeline import generate
from n2s.symbols import LIB
from scripts import verify_align_ngspice as H

native = pytest.mark.skipif(not (os.environ.get('N2S_XSCHEM') or shutil.which('xschem')),
                            reason='actual xschem required')


def source_fixture(kind='npn', substrate='substrate', called='Q'):
    ports = ['collector', 'base', 'emitter']
    if substrate not in ('emitter', '0'):
        ports.append(substrate)
    master = 'explicit_external_bjt4' if called == 'X' else 'literal_bjt_model'
    declaration = '' if called == 'X' else f'.model {master} {kind}\n'
    deck = ('* Explicit BJT structural fixture; no numerical PDK claim\n'
            f'.subckt bjt4 {" ".join(ports)}\n'
            f'{called}1 collector base emitter {substrate} {master} area=2 m=3\n'
            f'.ends bjt4\n{declaration}.end\n')
    registry = (lambda model: (kind, ('c', 'b', 'e', 's'))
                if model == master else None) if called == 'X' else None
    source = parse_top(deck, 'bjt4', top='bjt4', title=False, profile='r3', registry=registry)
    return deck, source, registry


def save_fixture(tmp_path, kind='npn', substrate='substrate', called='Q', mirrored=False):
    deck, source, registry = source_fixture(kind, substrate, called)
    sch, _, _ = generate(source, cfg=profile('r3'), time_limit=1, seed=0)
    if mirrored:
        from probe.m3.drawing import mirror_schematic
        sch = mirror_schematic(sch)
    path = tmp_path / 'saved.drawio'
    path.write_text(to_drawio(sch))
    return deck, source, registry, path


@native
@pytest.mark.parametrize('kind', ('npn', 'pnp'))
@pytest.mark.parametrize('substrate', ('substrate', 'emitter', '0', 'vee'))
def test_actual_saved_q4_both_native_modes_preserve_every_terminal(tmp_path, kind, substrate):
    deck, source, registry, drawing = save_fixture(tmp_path, kind, substrate,
                                                  mirrored=substrate in ('substrate', 'vee'))
    report = H.verify_saved_drawing(source, drawing, source_deck=deck, top='bjt4',
                                    out_dir=tmp_path / 'verify')
    assert report['drawing']['status'] == 'passed', report['drawing']
    assert H.required_structural_checks_passed(report), report
    bundle = tmp_path / 'verify/bundle'
    generated = bundle / f'n2s_{kind}4.sym'
    assert generated.is_file()
    assert re.findall(r'\{name=(\w+) dir=inout\}', generated.read_text()) == ['c', 'b', 'e', 's']
    for lvs in (True, False):
        actual = X.renetlist(bundle, lvs=lvs)
        (bundle.parent / ('actual_lvs.sp' if lvs else 'actual_simulation.sp')).write_text(
            actual.meta['xschem_netlist'])
        assert H.compare_pin_fidelity(source, actual)['status'] == 'passed'
        assert list(actual.devices[0].pins) == ['c', 'b', 'e', 's']
        assert actual.devices[0].pins['s'] == substrate
        line = next(l for l in actual.meta['xschem_netlist'].splitlines() if l.upper().startswith('Q1 '))
        assert line.split()[1:6] == ['collector', 'base', 'emitter', substrate, 'literal_bjt_model']


@native
@pytest.mark.parametrize('kind', ('npn', 'pnp'))
def test_registered_x4_preserves_invocation_master_and_attributes(tmp_path, kind):
    deck, source, registry, drawing = save_fixture(tmp_path, kind, called='X', mirrored=True)
    report = H.verify_saved_drawing(source, drawing, source_deck=deck, top='bjt4',
                                    out_dir=tmp_path / 'verify', registry=registry)
    assert report['drawing']['status'] == 'passed', report['drawing']
    assert H.required_structural_checks_passed(report), report
    for lvs in (True, False):
        actual = X.renetlist(tmp_path / 'verify/bundle', lvs=lvs, registry=registry)
        (tmp_path / 'verify' / ('actual_lvs.sp' if lvs else 'actual_simulation.sp')).write_text(
            actual.meta['xschem_netlist'])
        assert H.compare_pin_fidelity(source, actual)['status'] == 'passed'
        line = next(l for l in actual.meta['xschem_netlist'].splitlines() if l.upper().startswith('X1 '))
        assert line.split()[1:6] == ['collector', 'base', 'emitter', 'substrate', 'explicit_external_bjt4']
        assert 'sky130' not in actual.meta['xschem_netlist']


@native
@pytest.mark.parametrize('change', ('delete_native_s', 'wrong_native_s', 'replace_drawn_q4_with_q3'))
def test_actual_saved_substrate_mutations_cannot_be_repaired_from_source(tmp_path, change):
    deck, source, _, drawing = save_fixture(tmp_path)
    if change == 'wrong_native_s':
        # Give E an existing explicitly named low rail. The mutation below
        # changes only S to that rail, while all literal C/B/E nets stay fixed.
        deck = deck.replace('emitter', 'vss')
        source = parse_top(deck, 'bjt4', top='bjt4', title=False, profile='r3')
        sch, _, _ = generate(source, cfg=profile('r3'), time_limit=1, seed=0)
        drawing.write_text(to_drawio(sch))
    positive = H.verify_saved_drawing(source, drawing, source_deck=deck, top='bjt4',
                                      out_dir=tmp_path / 'positive')
    assert H.required_structural_checks_passed(positive)
    if change == 'replace_drawn_q4_with_q3':
        sch = read_drawio(drawing.read_text(), source.name)
        inst = next(i for i in sch.insts.values() if i.role == 'device')
        inst.sym = LIB['npn']  # Hidden source/device hints still say four terminals.
        changed = tmp_path / 'three_pin.drawio'
        changed.write_text(to_drawio(sch))
        report = H.verify_saved_drawing(source, changed, source_deck=deck, top='bjt4',
                                        out_dir=tmp_path / 'negative')
        assert report['drawing']['status'] == 'failed'
    else:
        bundle = tmp_path / 'changed_bundle'
        shutil.copytree(tmp_path / 'positive/bundle', bundle)
        symbol = bundle / 'n2s_npn4.sym'
        lines = symbol.read_text().splitlines()
        idx = next(i for i, line in enumerate(lines) if '{name=s dir=inout}' in line)
        if change == 'delete_native_s':
            del lines[idx]
        else:
            # Move the real S connection constraint onto E/vss. C/B/E do
            # not move, and the unchanged S wire cannot supply a hidden pin.
            emitter = next(line for line in lines if '{name=e dir=inout}' in line)
            lines[idx] = emitter.replace('name=e ', 'name=s ')
        symbol.write_text('\n'.join(lines) + '\n')
        report = H.verify_native_bundle(source, bundle, source_deck=deck, top='bjt4',
                                        out_dir=tmp_path / 'negative')
    assert not H.required_structural_checks_passed(report)
    assert report['pin_fidelity']['status'] == 'failed'
    issues = report['pin_fidelity']['issues']
    assert any(i.get('field') == 'pins.s' for i in issues), issues
    assert not any(i.get('field') in ('pins.c', 'pins.b', 'pins.e') for i in issues), issues


def test_four_pin_writer_uses_canonical_order_and_distinct_symbol_key(tmp_path):
    from n2s.schematic import Inst, Schematic
    _, source, _ = source_fixture()
    dev = source.devices[0]
    dev.pins = {r: dev.pins[r] for r in ('s', 'e', 'b', 'c')}
    inst = Inst('q', LIB['npn4'], 100, 100, role='device', dev=dev.name)
    sch = Schematic('bjt4')
    sch.add(inst)
    X.write_bundle(sch, source, tmp_path / 'bundle')
    text = (tmp_path / 'bundle/n2s_npn4.sym').read_text()
    assert re.findall(r'\{name=(\w+) dir=inout\}', text) == ['c', 'b', 'e', 's']


@pytest.mark.parametrize('roles', (('c', 'b', 'e', 's', 't'), ('c', 'b', 'e', 'thermal')))
def test_native_extra_bjt_terminals_are_explicitly_unsupported(tmp_path, roles):
    from n2s.netlist import Circuit, Device
    from n2s.schematic import Inst, Schematic
    from n2s.symbols import Symbol
    device = Device('X1', 'npn', {r: r for r in roles}, 'external_thermal_bjt')
    source = Circuit(name='extra', devices=[device])
    sch = Schematic('extra')
    sym = Symbol('extra', 100, 100, {r: (0, i * 10) for i, r in enumerate(roles)})
    sch.add(Inst('extra', sym, 100, 100, role='device', dev='X1'))
    with pytest.raises(ValueError, match='unsupported BJT terminal roles'):
        X.write_bundle(sch, source, tmp_path / 'bundle')


def test_source_required_substrate_missing_from_actual_symbol_is_unsupported(tmp_path):
    from n2s.schematic import Inst, Schematic
    _, source, _ = source_fixture()
    sch = Schematic('missing')
    sch.add(Inst('missing', LIB['npn'], 100, 100, role='device', dev='Q1'))
    with pytest.raises(ValueError, match='actual drawn BJT terminal roles'):
        X.write_bundle(sch, source, tmp_path / 'bundle')


@native
def test_mixed_generated_q3_q4_saved_bundle_has_distinct_actual_symbols(tmp_path, monkeypatch):
    from n2s.schematic import Inst, Schematic
    from n2s.realize import _netlabel_symbol, _text_box_inst, device_attrs
    from n2s.display import render_text, legend_lines
    deck = ('* Explicit mixed structural fixture\n'
            'Q3 collect3 base3 emit3 literal_bjt_model area=1\n'
            'Q4 collect4 base4 emit4 sub4 literal_bjt_model area=2 m=3\n'
            '.model literal_bjt_model npn\n.end\n')
    source = parse_top(deck, 'mixed', title=False, profile='r3')
    sch = Schematic('mixed')
    for i, dev in enumerate(source.devices):
        inst = Inst(dev.name, LIB['npn4' if 's' in dev.pins else 'npn'], 100 + i * 200, 100,
                    role='device', dev=dev.name, attrs=device_attrs(dev, source),
                    label='\n'.join(render_text(dev, source)))
        sch.add(inst)
        for role, net in dev.pins.items():
            x, y = inst.pin_xy(role)
            sym = _netlabel_symbol(net)
            sch.add(Inst(f'{dev.name}_{role}', sym, x, y - sym.h,
                         role='netlabel', label=net, net=net))
    sch.add(_text_box_inst('legend', 'legend', legend_lines(source), 100, 250))
    sch.add(_text_box_inst('cards', 'directives', ['.model literal_bjt_model npn'], 100, 350))
    drawing = tmp_path / 'mixed.drawio'
    drawing.write_text(to_drawio(sch))
    # Force the existing generated Q3 path too, so a shared filename cannot
    # accidentally replace its three real pins with Q4's four real pins.
    monkeypatch.setitem(X.STOCK, 'npn', None)
    report = H.verify_saved_drawing(source, drawing, source_deck=deck, top='mixed',
                                    out_dir=tmp_path / 'verify')
    assert report['drawing']['status'] == 'passed', report['drawing']
    assert H.required_structural_checks_passed(report), report
    bundle = tmp_path / 'verify/bundle'
    assert (bundle / 'n2s_npn.sym').is_file() and (bundle / 'n2s_npn4.sym').is_file()
    for lvs in (True, False):
        actual = X.renetlist(bundle, lvs=lvs)
        (bundle.parent / ('actual_lvs.sp' if lvs else 'actual_simulation.sp')).write_text(
            actual.meta['xschem_netlist'])
        assert H.compare_pin_fidelity(source, actual)['status'] == 'passed'
        assert {d.name: len(d.pins) for d in actual.devices} == {'Q3': 3, 'Q4': 4}
