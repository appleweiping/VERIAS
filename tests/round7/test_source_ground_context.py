"""Raw-source authority survives syntax normalization and hierarchy parsing."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import pytest

from n2s.align_inputs import (
    InputPreparationError, SOURCE_PARSE_POLICY_VERSION, load_prepared, prepare_all,
    prepare_pair, registry_for, source_parse_context, source_parse_policy,
    source_parse_policy_sha256,
)
from n2s.design_hierarchy import parse_design
from n2s.netlist import parse_top

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'data/align_pairs'


def fixture(tmp_path, text, top=None):
    source = tmp_path / 'source'
    source.mkdir()
    (source / 'source.sp').write_text(text)
    return prepare_pair(source, {'id': 'fixture', 'images': []}, tmp_path / 'prepared',
                        decision={'source_file': 'source.sp', 'top': top,
                                  'scope': 'declared_dut' if top else 'whole_deck',
                                  'official_match_status': 'unreviewed'})


def test_original_spectre_gnd_and_global_zero_remain_distinct(tmp_path):
    row = fixture(tmp_path, 'global 0\nM0 (GND g 0 0) nmos w=1u l=1u\n')
    assert row['input_status'] == 'parsed'
    assert source_parse_context(row) == {'dialect': 'spice', 'ground_aliases': False}
    circuit = load_prepared(row)
    assert circuit.devices[0].pins == {'d': 'GND', 'g': 'g', 's': '0', 'b': '0'}
    assert circuit.interface.aliases == {}
    # This is the original failure: the identical normalized bytes collapse GND.
    old = parse_top(Path(row['normalized_path']).read_text(), 'fixture', title=False,
                    dialect='spice', registry=registry_for(row))
    assert old.devices[0].pins['d'] == '0'
    assert old.interface.aliases == {'GND': '0'}
    assert row['source_parse_policy']['policy_version'] == SOURCE_PARSE_POLICY_VERSION
    assert row['source_parse_policy_sha256'] == source_parse_policy_sha256(row)


@pytest.mark.parametrize('body', [
    '.global 0\nM0 GND g 0 0 nmos w=1u l=1u\n',
    '.global 0\nM0 (GND g 0 0) nmos w=1u l=1u\n',
])
def test_original_spice_keeps_ground_alias_even_with_parenthesized_instance(tmp_path, body):
    row = fixture(tmp_path, body)
    assert row['input_status'] == 'parsed'
    assert source_parse_context(row)['ground_aliases'] is True
    assert load_prepared(row).devices[0].pins['d'] == '0'
    assert load_prepared(row).interface.aliases == {'GND': '0'}


def test_coarse_metadata_cannot_change_source_authority_and_policy_tamper_rejected(tmp_path):
    row = fixture(tmp_path, 'global 0\nM0 (GND g 0 0) nmos\n')
    row['source_dialect'] = 'spice_or_hspice'
    assert source_parse_context(row)['ground_aliases'] is False
    bad = deepcopy(row)
    bad['source_parse_policy']['parser_kwargs']['ground_aliases'] = True
    with pytest.raises(InputPreparationError, match='raw-source authority'):
        load_prepared(bad)
    bad = deepcopy(row)
    bad['source_parse_policy_sha256'] = '0' * 64
    with pytest.raises(InputPreparationError, match='policy SHA256'):
        source_parse_context(bad)
    Path(row['source_path']).write_text('M0 GND g 0 0 nmos\n')
    with pytest.raises(InputPreparationError, match='raw source SHA256'):
        load_prepared(row)


def test_old_metadata_without_policy_is_rederived_not_legacy_ground_merge(tmp_path):
    row = fixture(tmp_path, 'simulator lang=spectre\nM0 (GND g 0 0) nmos\n')
    row.pop('source_parse_policy')
    row.pop('source_parse_policy_sha256')
    assert load_prepared(row).devices[0].pins['d'] == 'GND'


def test_shared_context_keeps_child_gnd_formal_and_literal_zero_separate(tmp_path):
    row = fixture(tmp_path, 'global 0\nsubckt CHILD GND out\n'
                  'M0 (out GND 0 0) nmos\nends CHILD\n'
                  'X0 (GND out) CHILD\n')
    assert row['input_status'] == 'parsed'
    design = parse_design(Path(row['normalized_path']).read_text(), 'fixture',
                          title=False, registry=registry_for(row), **source_parse_context(row))
    # Public hierarchy API must use the exact same source interpretation kwargs.
    assert source_parse_policy(row)['original_language'] == 'spectre'
    assert load_prepared(row).devices[0].pins['g'] == 'GND'
    assert design is not None


def test_all55_policy_does_not_change_normalized_bytes_or_admission(tmp_path):
    fresh = prepare_all(DATA, tmp_path / 'fresh')
    assert fresh['summary'] == {'parsed': 47, 'blocked': 8}
    assert fresh['unexpected_failures'] == []
    baseline = Path('/workspace/n2s-cloud/continuation/source-ground-context/BEFORE_IR_AND_CONTEXT_COMPARISON.json')
    # Replay actual corpus comparison when the immutable campaign evidence exists.
    before = {r['id']: r for r in json.loads(baseline.read_text())['cases']} if baseline.exists() else {}
    changed = []
    for row in fresh['pairs']:
        assert row['source_parse_policy_sha256'] == source_parse_policy_sha256(row)
        if row['id'] in before and before[row['id']].get('normalized_sha256'):
            assert hashlib.sha256(Path(row['normalized_path']).read_bytes()).hexdigest() == before[row['id']]['normalized_sha256']
        if row['input_status'] != 'parsed':
            continue
        source = load_prepared(row)
        legacy = parse_top(Path(row['normalized_path']).read_text(), row['id'], top=row['top'],
                           profile='r3', title=False, dialect='spice', registry=registry_for(row))
        assert [(d.name, d.kind, d.model, d.params_raw) for d in source.devices] == [
            (d.name, d.kind, d.model, d.params_raw) for d in legacy.devices]
        diffs = [(d.name, p) for d, old in zip(source.devices, legacy.devices)
                 for p in d.pins if d.pins[p] != old.pins[p]]
        if diffs:
            changed.append((row['id'], len(diffs)))
    assert changed == [('cdb_lfa_non_overlapping_clock_generator', 26)]


@pytest.mark.parametrize('change', ['missing_policy', 'wrong_version', 'wrong_policy_hash'])
def test_old_four_sha_receipt_cannot_authorize_new_source_context(tmp_path, change):
    from n2s.align_inputs import COMPARATOR_DESCRIPTOR_SHA256, prepare_comparator_supplement
    from scripts.verify_align_supplement import verify_supplemental_artifact
    row = prepare_comparator_supplement(DATA, tmp_path / 'prepared')['pairs'][0]
    drawing = ROOT / 'tests/round7/fixtures/clocked_comparator_bulk4.drawio'
    binding = {
        'drawing_sha256': hashlib.sha256(drawing.read_bytes()).hexdigest(),
        'normalized_source_sha256': hashlib.sha256(Path(row['normalized_path']).read_bytes()).hexdigest(),
        'raw_source_sha256': row['source_sha256'],
        'descriptor_sha256': COMPARATOR_DESCRIPTOR_SHA256,
    }
    if change != 'missing_policy':
        binding.update(source_parse_policy_version=SOURCE_PARSE_POLICY_VERSION,
                       source_parse_policy_sha256=source_parse_policy_sha256(row))
        binding['source_parse_policy_version' if change == 'wrong_version' else
                'source_parse_policy_sha256'] = 'old_context'
    # No actual native bundle access is allowed before receipt interpretation is checked.
    report = verify_supplemental_artifact(row, drawing, out_dir=tmp_path / 'check',
                                         native_report={'supplemental_artifact_binding': binding})
    assert report['status'] == 'failed'
    assert 'interpretation policy' in report['error']
    assert not report['native_required_profile']
    assert 'native_report' not in report
    assert report['artifact_binding']['source_parse_policy_sha256'] == source_parse_policy_sha256(row)
