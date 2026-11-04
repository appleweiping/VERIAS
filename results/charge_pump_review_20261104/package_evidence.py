"""Collect the charge-pump checkpoint in append-only evidence phases."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import re
import xml.etree.ElementTree as ET
import shutil
import sys

REPO = Path('/workspace/Netlist2Schematic')
CLOUD = Path('/workspace/n2s-cloud')
BASE = CLOUD / 'continuation'
OUT = Path(__file__).parent
PREP = BASE / 'charge-pump-package-preparation-01'
VALIDATION = REPO / 'results/continuation_validation_20261104'


def load(path): return json.loads(path.read_text())
def dump(path, value): path.write_text(json.dumps(value, indent=2) + '\n')
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def captured(relative, reason): return BASE / relative, Path('continuation') / relative, reason


def archiver(group, selections):
    # Reuse the frozen gate packager's regular-file/tar/content-scan machinery;
    # only this in-memory module's destination changes. Gate bytes are untouched.
    path = REPO / 'results/gate_driver_review_20261104/package_evidence.py'
    spec = importlib.util.spec_from_file_location('frozen_gate_archive_support', path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    module.OUT = OUT
    return module.archive(group, selections)


def history():
    rows = []
    for part in ('design', 'feasibility', 'source-only-phase'):
        rows.append((PREP / part, Path('earlier_source_preparation') / part,
                     'Exact historical source-only preparation; thirty new cap/model checks are not charge native acceptance'))
    for name in ('CHARGE_PUMP_SUPPLEMENTAL_DESIGN.md', 'CHARGE_PUMP_CONVERGENCE_DESIGN.md',
                 'CHARGE_PUMP_GATE_SIDE_DESIGN.md', 'NET_ANNOTATION_THIRDS_FALLBACK_DESIGN.md'):
        rows.append((CLOUD / name, Path('design') / name, 'Actual approved finite source/layout/annotation design'))
    for name in ('charge-pump-source-hierarchy-pilot-01', 'charge-pump-source-hierarchy-pilot-01-process',
                 'charge-pump-source-hierarchy-pilot-02', 'charge-pump-source-hierarchy-pilot-02-process',
                 'charge-pump-source-hierarchy-pilot-03', 'charge-pump-source-hierarchy-pilot-03-process',
                 'charge-pump-native-positive-01', 'charge-pump-diagnostic-controls-01',
                 'charge-pump-layout-inputs-01', 'charge-pump-supplement-01',
                 'convergence-implementation-01', 'convergence-gate-side-01', 'net-annotation-thirds-01'):
        rows.append(captured(name, 'Unchanged earlier preparation or failed/pending-layout diagnostic; never relabelled final acceptance'))
    for name in ('Netlist', 'Schematic.PNG'):
        rows.append((REPO / 'data/align_pairs/cdb_pm_charge_pump' / name,
                     Path('repository/data/align_pairs/cdb_pm_charge_pump') / name, 'Immutable original source/image bytes'))
    for name in ('data/align_pairs/context/charge_pump_official_schema_v1.json',
                 'data/align_pairs/context/gate_driver_official_schema_v1'):
        rows.append((REPO / name, Path('repository') / name, 'Pinned explicit cap/HVT structural descriptor and public declarations/LICENSE; not numerical models'))
    return rows


def accepted():
    names = ('charge-pump-source-hierarchy-pilot-03-annotation-01',
             'charge-pump-source-hierarchy-pilot-03-annotation-01-process',
             'charge-pump-final-delivery-01', 'charge-pump-final-controls-01',
             'charge-pump-final-controls-02', 'charge-pump-final-controls-03',
             'charge-pump-final-controls-04', 'charge-pump-final-controls-05',
             'charge-pump-pdk-default-regression-01')
    rows = [captured(n, 'Actual accepted artifact or chronological owner control phase; earlier failures retain their dispositions') for n in names]
    rows += [captured('charge-pump-final-controls-01.log', 'Initial setup failure, not circuit acceptance')]
    rows += [(PREP / 'A102_A103_declared_freeze', Path('historical_A102_A103_source_freeze'), 'Exact pre-case-closure ten-file snapshot; never relabelled A104')]
    return rows


def invocation():
    names = ('charge-letter-counter-01', 'charge-letter-regression-01', 'charge-letter-closure-01',
             'finite-invocation-closure-01', 'gate-invocation-counter-01',
             'gate-saved-prefix-reuse-counter-01')
    rows = [captured(n, 'A102 actual historical category/cache falsepass, original bytes, or bounded closure') for n in names]
    for name in ('finite-invocation-final-tests-01.log', 'finite-invocation-final-tests-01.xml',
                 'finite-invocation-tests-01.log', 'finite-invocation-tests-01.xml'):
        rows.append(captured(name, 'Actual invocation regression log/XML; 144 final passes overlap other scopes'))
    for i in range(3):
        rows.append(captured(f'finite-invocation-final-tests-01/invocation-original-profile{i}',
                             'Exactly indexed original-profile actual positive and invocation mutations; no unrelated pytest trees'))
    rows.append((PREP / 'remaining-authority-asap7-r1p3', Path('remaining_authority/asap7-r1p3'),
                 'Public historical candidate/model/license audit; no authorized original r1p3 binding recovered'))
    return rows


def source_closure():
    names = ('charge-annotation-a103-01', 'charge-annotation-a103-positive-01',
             'hierarchy-annotation-contract-01', 'annotation-source-case-closure-01',
             'annotation-case-diagnostic-01', 'annotation-case-diagnostic-02', 'annotation-case-diagnostic-03',
             'spectre-reverify-context-01', 'reverify-source-dialect-contract-01',
             'charge-pump-independent-final-01')
    rows = [captured(n, 'Exact A103/A104 chronological actual controls, before-source bytes, current closure, or latest independent review; historical pending receipts preserved') for n in names]
    rows.append((CLOUD / 'SPECTRE_REVERIFY_IDENTITY_DESIGN.md', Path('design/SPECTRE_REVERIFY_IDENTITY_DESIGN.md'), 'A104 approved bounded source-context design'))
    review = load(BASE / 'charge-pump-independent-final-01/INDEPENDENT_FINAL_REVIEW.json')
    assert review['verdict'] == 'accepted_provisionally' and not review['unresolved_findings']
    hashes = dict(review['reviewed_hashes'])
    hashes.update(load(BASE / 'spectre-reverify-context-01/FINAL_FREEZE.json')['files'])
    for name, expected in sorted(hashes.items()):
        path = REPO / name
        assert sha(path) == expected, ('Source no longer matches final freeze', name)
        rows.append((path, Path('repository_final_A104') / name, 'Exact hash-bound latest production/test/fixture source; not retroactive old-phase source'))
    return rows


def regression():
    directory = BASE / 'final-regression-07'
    final = load(directory / 'FINAL.json')
    # Accept only the explicit completed success receipt, never partial logs.
    assert final.get('status') == 'passed', final
    assert final.get('same_source_snapshot') is True, final
    assert final.get('source_changes_during_run') == {}, final
    assert len(final.get('stages', [])) == 2 and all(r['returncode'] == 0 for r in final['stages']), final
    rows = [(CLOUD / 'HIERARCHY_ANNOTATION_SEMANTICS_DESIGN.md', Path('design/HIERARCHY_ANNOTATION_SEMANTICS_DESIGN.md'), 'A103 full actual saved-page semantic and geometry contract with source-case addendum'),
            captured('run-final-regression.py', 'Exact Final07 bounded driver; captures706Python source identities and actual core/extended commands'),
            captured('gate-driver-final-delivery-01/positive/native/bundle', 'Exact unchanged genuine native bundle referenced by historical cached-native gate falsepass; provenance dependency only, gate package unchanged')]
    for path in sorted(directory.iterdir()):
        if path.name != 'pytest-tmp':
            rows.append(captured(str(path.relative_to(BASE)), 'Fresh Final07 actual logs/XML/frozen source-input identity; not a relabelled older campaign'))
    reports = []
    roots = set()
    for path in sorted((directory / 'pytest-tmp').rglob('supplemental_report.json')):
        report = load(path)
        if report.get('profile') == 'align_charge_pump_official_schema_v1':
            roots.add(path.relative_to(directory / 'pytest-tmp').parts[0])
            reports.append({'path': str(path), 'sha256': sha(path), 'status': report.get('status'),
                            'document_sha256': report.get('document_sha256')})
    assert reports, 'No actual fresh CP reports in Final07'
    for root in sorted(roots):
        rows.append(captured('final-regression-07/pytest-tmp/' + root,
                             'Fresh Final07 actual charge profile positive/rejection raw saved/native artifacts'))
    cases = [x for x in ET.parse(directory / 'extended.xml').findall('.//testcase') if x.get('classname') == 'tests.round7.test_charge_pump_supplement']
    assert len(cases) == 66 and all(x.find('failure') is None and x.find('error') is None and x.find('skipped') is None for x in cases)
    dump(OUT / 'FINAL07_CHARGE_REPORT_INDEX.json', {'fresh_unit_tests':66, 'fresh_unit_failures':0, 'fresh_unit_skips':0, 'scope': 'Actual reports discovered by exact CP profile in fresh Final07 pytest-tmp; separate from historical owner 66', 'counts': {status: sum(r['status'] == status for r in reports) for status in ('passed','failed')}, 'reports': reports})
    return rows


def metadata():
    members = load(OUT / 'MEMBERS.json')['files']; archives = load(OUT / 'ARCHIVES.json')['archives']
    completed = {r['path'] for r in archives}
    sealed = 'final_regression07.tar.gz' in completed
    index = {'schema': 'n2s.charge-pump-checkpoint.v1',
             'status': 'complete' if sealed else 'source_and_actual_evidence_complete_Final07_pending',
             'case_id': 'cdb_pm_charge_pump', 'archives': archives,
             'source_authority': {'profile':'align_charge_pump_official_schema_v1',
                                  'raw_source_sha256':'8320abfea2feb2574c29c19a07ddbf72083c73025f79c512ad67f5670bad0dc7',
                                  'official_image_sha256':'b0f0abbfc19e65e0c20e51d62ce5aa04199f2b710513aff2a1866fbd8d00e132',
                                  'descriptor_sha256':'49a5fa1427f88250b2ac5f49f5b650ca6c9849503ab4f5aa1efeef61b7bb240b',
                                  'strict_default':'47 admitted / 8 blocked unchanged; explicit supplement only',
                                  'ground_policy':'original_source_ground_v1; original Spectre GND is distinct from0'},
             'payload_files': len(members), 'payload_bytes': sum(row['bytes'] for row in members),
             'correct_candidate_sha256': '16242136f57dadc2f387490bf1491d2710a548a63683ce4c2ee098b0782b5e14',
             'manual_layout_verdict': 'Astra/root accepted structural supplement with disclosed mirror-distance/crossing/overview limits; complete unstitched PU/PD detail views retained',
             'source_contract': {'actual_pages': 5, 'root_instances': 27, 'composed_devices': 35, 'MOS': 30,
                                 'caps': 5, 'ordered_roles': 130, 'physical_MOS_B': 30, 'physical_cap_contacts': 10,
                                 'cap_value': 'absent', 'cap_roles': 'ordered source positions p/n; no electrode-polarity claim',
                                 'M6_nf': 'absent', 'mf_is_not_m': True, 'source_interface': 'not_declared'},
             'root_lineage': 'Final root reuses exact actual selected 03; annotation continuation adds zero root searches/reroutes; four children first 1/1; failed01/02/03 retained',
             'test_scopes_overlap_do_not_sum': {'initial_source': '30 new cap/model source-only tests within133 protected tests; not CP actual-native acceptance',
                                              'A102': '144 owner regression passes; three genuine older-profile actual closures',
                                              'historical_owner_A103': '66 passes,40 actual reports=2 genuine positive+38 intentional rejections, before source-case/A104',
                                              'A104': '19 new passes; before modules5fail14pass;30 A103 passes;96 default passes+1 intentional R2 server skip; four saved hierarchies unchanged',
                                              'independent': 'Latest same-family/provisional main receipt includes original 45 focused/7 actual, A103 closure, source-case phase,19 A104 tests/8 actual R2-R3 case controls and current CP positive'},
             'A102': 'Parsed invocation-category comparison closes CP and genuine-gate cached-correct-native falsepasses; gate historical package unchanged',
             'A103': 'Actual wrong VPULSED label and invalid typed annotation geometry rejected by shared actual-page public gate; initial ChangesRequested retained',
             'A104': 'Supported trueSpectre R/r public reverify context preserved; wrong identities/case rejected; no universal Spectre proof',
             'independent_review': {'verdict': 'accepted_provisionally', 'review_independence': 'same-family', 'unresolved_findings': []},
             'final07': load(BASE / 'final-regression-07/FINAL.json') if sealed else {'status': 'pending; partial core pass is not overall acceptance'},
             'fresh_final07_CP_reports': load(OUT / 'FINAL07_CHARGE_REPORT_INDEX.json') if sealed else {'status':'pending final receipt; no old report relabelling'},
             'final07_counts_from_process_logs': {stage: {label: int(re.findall(r'(\d+) '+word+r'\b', (BASE / 'final-regression-07' / (stage+'-process.log')).read_text().lower())[-1]) if re.findall(r'(\d+) '+word+r'\b', (BASE / 'final-regression-07' / (stage+'-process.log')).read_text().lower()) else 0 for label,word in (('passed','passed'),('skipped','skipped'),('xpassed','xpassed'))} for stage in ('core','extended')} if sealed else None,
             'numeric_status': 'not_simulatable/original_model_unavailable; no surrogate ngspice or geometric capacitance',
             'remaining_authority': 'Four RF roles and original ASAP7r1p3 include binding remain separate obligations; public candidates do not authorize substitution',
             'integrity': {'mapping': 'MEMBERS maps original absolute path to archive/member; raw receipt paths unchanged',
                           'delivery_manifest': 'SHA256SUMS.json', 'archive_cap_bytes': 100_000_000,
                           'runtime_caches_excluded': True, 'symlinks_dereferenced': False},
             'gate_package_modified': False, 'git_actions': False}
    dump(OUT / 'INDEX.json', index)
    state = 'Final07 complete; its fresh CP raw reports are separately indexed.' if sealed else 'Final07 remains pending; completed source/actual/independent phases are sealed without preclaiming broad regression.'
    (OUT / 'README.md').write_text(f"""# Charge-pump structural evidence — 2026-11-04

{state}

The accepted drawing (`16242136…`) preserves35 leaves / 130 ordered roles over5 actual pages:30 MOS devices with 30 physical B endpoints and 5 MIM cap instances with 10 physical contacts. Cap value is absent; all source model/lt/wt/mimflag/mf/mismatchflag fields remain, mf is not m and M6 nf is absent. MIM p/n denote ordered source positions only. Root formals remain not_declared; actual observed typed native boundary is checked separately. Source GND remains distinct from 0. This is an explicit source/image/schema structural supplement, with no original PDK/HVT/cap numerical binding or numerical-simulation claim.

The final root is exact selected 03 reused with zero new root searches/reroutes in the annotation continuation; four actual child instances each use first 1/1. Failed 01/02 functional layouts and 03 annotation failure remain unchanged. Astra accepted readable functional grouping with disclosed long mirror distances, crossings and small overview text, rather than exact official geometry or full named official-pin proof. Complete root plus unstitched PU/PD detail views preserve full mirror wires and endpoints; all four children remain distinct.

Archive order follows the recorded phases. Source/failed-layout history is immutable. Accepted artifact/native/owner66 history retains 40 actual reports (2 positive, 38 intentional rejections) at its actual pre-case-closure / pre-A104 source. A102 invocation closure preserves old CP and genuine-gate cached-correct-native falsepasses and original before-source bytes; the committed gate package is unchanged. A103/A104 source-closure archive preserves the original wrong-visible-label falsepass, intermediate zero-width/source-case results, final source snapshots, latest independent accepted same-family/provisional receipt, and all superseded pending/ChangesRequested checkpoints. The supported trueSpectre R/r public context repair is bounded; it is not proof of arbitrary Spectre features.

Test scopes overlap and must not be summed: source-only 30 within 133 protected; A102 144; historical owner 66/40reports; A103 30; A104 19 (before modules 5 fail / 14 pass), default 96 + 1 intentional R2 skip, four unchanged hierarchy replays; independent original 45 plus later closure groups. Final07, when present, records a fresh run including CP controls; FINAL07_CHARGE_REPORT_INDEX maps its new actual reports, not relabelled historical controls. Four RF roles and original ASAP7 r1p3 binding remain separate authority gaps; the public ASAP audit is candidate provenance only.

Run integrity and portable rejection controls with Python, without installing EDA tools:

```bash
python -B verify_package.py
python -B check_portable_export.py --out /tmp/charge-portable-check-new
```

SHA256SUMS checks the exact regular-file set (runtime caches excluded), each archive and every mapped member. MEMBERS maps original absolute source paths to archive/member paths; raw receipt paths are intentionally unchanged. All archives are under 100 MB; symlinks are skipped explicitly. Recollection via package_evidence.py requires the recorded original checkout/cloud paths and cannot overwrite an existing archive. Integrity success verifies bytes; it does not enlarge the recorded scientific scope. Root owns Git staging and actual staged-Git-export preflight.
""")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', choices=('accepted', 'invocation', 'closure', 'regression', 'metadata'), required=True)
    args = parser.parse_args()
    phases = {'accepted': ('accepted_artifacts_and_A103_controls.tar.gz', accepted),
              'invocation': ('invocation_closure_and_remaining_authority.tar.gz', invocation),
              'closure': ('source_annotation_A104_and_independent_review.tar.gz', source_closure),
              'regression': ('final_regression07.tar.gz', regression)}
    if args.phase != 'metadata':
        group, select = phases[args.phase]
        rows, excluded, archive = archiver(group, select())
        members = load(OUT / 'MEMBERS.json'); members['files'].extend(rows); dump(OUT / 'MEMBERS.json', members)
        archives = load(OUT / 'ARCHIVES.json'); archives['archives'].append(archive); dump(OUT / 'ARCHIVES.json', archives)
        selection = load(OUT / 'SOURCE_SELECTION.json'); selection.setdefault('append_phases', []).append({'phase':args.phase,'excluded':excluded}); dump(OUT / 'SOURCE_SELECTION.json', selection)
        dump(OUT / 'SECRET_SCAN.json', {'scope':'All explicitly selected raw payload; audited sensitive-field rules', 'files':len(members['files']), 'findings':[]})
        print(json.dumps(archive, indent=2))
    metadata()
    sys.path.insert(0, str(OUT))
    from delivery_manifest import write_manifest
    write_manifest(OUT)


if __name__ == '__main__': main()
