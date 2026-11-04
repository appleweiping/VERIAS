"""Actual simulation-mode evidence is independent of the LVS structural netlist."""
from pathlib import Path

import pytest

from scripts import verify_align_ngspice as H
from scripts import run_open_pdk_review as R


def test_simulation_boundary_adapter_changes_only_actual_markers():
    raw = '** sch_path: saved.sch\n**.subckt actual in out\nR1 out in 1k\n**.ends\n.end\n'
    actual, adapter = H._simulation_subcircuit(raw)
    assert actual == raw.replace('**.subckt', '.subckt').replace('**.ends', '.ends')
    assert adapter == 'activate_actual_xschem_commented_top_boundary_only'
    assert H._simulation_subcircuit(actual) == (actual, 'none')


@pytest.mark.parametrize('raw', (
    '**.subckt a p\nR1 p 0 1k\n',
    '**.ends\nR1 p 0 1k\n**.subckt a p\n',
    '**.subckt a p\n**.ends\n**.subckt b p\n**.ends\n',
    '.subckt a p\n.ends\n**.subckt b p\n**.ends\n',
    'R1 p 0 1k\n.end\n',
    '.subckt a p\nR1 p 0 1k\n.end\n',
    '**.subckt a p\nR1 p 0 1k\n**.ends b\n',
    '.subckt a p\nR1 p 0 1k\n.ends b\n',
))
def test_ambiguous_actual_simulation_boundaries_rejected(raw):
    with pytest.raises(ValueError, match='boundary'):
        H._simulation_subcircuit(raw)


def test_actual_simulation_mode_is_netlisted_and_checked_separately(tmp_path, monkeypatch):
    from n2s.netlist import parse_top
    from n2s.eda import xschem as X
    from n2s import simcheck
    deck, top, tb = H.diagnostic_fixture('divider')
    source = parse_top(deck, top, top=top, title=False, profile='r3')
    from n2s.config import profile
    from n2s.pipeline import generate
    sch, _, _ = generate(source, cfg=profile('r3'), time_limit=1)
    physical = X.write_bundle(sch, source, tmp_path / 'bundle')
    lvs = deck
    # An actual simulation-only defect is invisible in the good LVS text.
    raw_sim = deck.replace('.subckt', '**.subckt').replace('.ends', '**.ends').replace('1k', '9k')
    calls = []
    def netlist(*args, lvs=False, **kw):
        calls.append(lvs)
        return X.parse_xschem_netlist(deck if lvs else raw_sim)
    monkeypatch.setattr(X, 'renetlist', netlist)
    # Even a coincident numerical agreement cannot acquit the changed native
    # simulation structure. Full-vector diagnosis remains available for negatives.
    monkeypatch.setattr(simcheck, 'sim_agree', lambda *a, **k: {'agree': True})
    report = H.verify_native_bundle(source, physical.parent, source_deck=deck, top=top,
                                    out_dir=tmp_path / 'check', testbench=tb)
    assert calls == [True, False]
    assert H.required_structural_checks_passed(report)
    assert report['simulation']['status'] == 'failed'
    assert report['simulation']['native']['pin_fidelity']['status'] == 'failed'
    assert (tmp_path / 'check/xschem_simulation_actual.sp').read_text() == raw_sim


def test_full_vector_default_retained_for_real_pdk_fixture():
    from n2s.netlist import parse_top
    from n2s.pdk import lookup
    source = parse_top(R.SOURCE, R.TOP, top=R.TOP, title=False, profile='r3', registry=lookup)
    assert [(d.name, d.kind) for d in source.devices] == [('XN', 'nmos'), ('XP', 'pmos')]
    assert list(source.devices[0].pins) == ['d', 'g', 's', 'b']
    tb = R.bench(Path('/explicit/official_models.spice'))
    assert tb.analyses == ('op', 'ac', 'tran')
    assert 'DC 0.9 AC 1 PULSE(0 1.8' in tb.body
    assert '.temp 27' in tb.body
    assert H.asdict(tb).get('observables') is None


def test_raw_geometry_legend_declares_model_units_without_changing_default():
    from n2s.display import display_plan, legend_lines, LEGEND_FOOTER
    from n2s.netlist import parse_top
    from n2s.pdk import lookup
    c = parse_top(R.SOURCE, R.TOP, top=R.TOP, title=False, profile='r3', registry=lookup)
    default = legend_lines(c)
    raw = legend_lines(c, display_plan(c, size_text=True))
    assert default[-1] == LEGEND_FOOTER
    assert 'l=150m' in '\n'.join(default)
    assert 'l=0.15' in '\n'.join(raw)
    assert 'model-defined units' in raw[-1]
    assert 'micrometres' not in raw[-1]  # No automatic PDK-specific unit guess.


def test_existing_output_directory_is_never_overwritten(tmp_path):
    path = tmp_path / 'failure'
    path.mkdir()
    receipt = path / 'receipt'
    receipt.write_text('preserve failed attempt')
    with pytest.raises(FileExistsError):
        R.run(path)
    assert receipt.read_text() == 'preserve failed attempt'


def test_default_model_closure_is_repository_local_and_authenticated():
    assert R.DEFAULT_MODEL.is_relative_to(R.ROOT)
    receipt = R.verify_model_closure(R.DEFAULT_MODEL)
    assert receipt['files_checked'] == 10  # Seven original runtime files, two derived files, license.
    assert receipt['commit'] == 'f62031a1be9aefe902d6d54cddd6f59b57627436'


def test_tampered_vendored_model_cannot_reach_generation(tmp_path, monkeypatch):
    import hashlib
    import json
    model = tmp_path / 'entry.spice'
    model.write_text('* original bytes\n')
    manifest = {'files': [{'path': model.name, 'bytes': model.stat().st_size,
                           'sha256': hashlib.sha256(model.read_bytes()).hexdigest()}], 'commit': 'fixture'}
    (tmp_path / 'PROVENANCE.json').write_text(json.dumps(manifest))
    monkeypatch.setattr(R, 'DEFAULT_MODEL', model)
    model.write_text('* changed model\n')
    with pytest.raises(ValueError, match='vendored model closure differs'):
        R.verify_model_closure(model)
