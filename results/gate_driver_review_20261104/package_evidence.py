"""Package the bounded gate-driver checkpoint; execute no circuit/test payload."""
from pathlib import Path
import argparse
import gzip
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import sys
import tarfile

REPO = Path('/workspace/Netlist2Schematic')
CLOUD = Path('/workspace/n2s-cloud')
BASE = CLOUD / 'continuation'
OUT = Path(__file__).parent
VALIDATION = REPO / 'results/continuation_validation_20261104'
CACHE_DIRS = {'__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache', '.git', '.venv'}
BLOCKED_SUFFIXES = {'.pyc', '.pyo', '.so', '.o', '.a', '.dll', '.exe'}


def sha(data): return hashlib.sha256(data).hexdigest()
def load(path): return json.loads(path.read_text())
def dump(path, value): path.write_text(json.dumps(value, indent=2) + '\n')


def archive(group, selections):
    entries, exclusions = {}, []

    def add(path, member, reason):
        if path.is_symlink():
            exclusions.append({'source': str(path), 'reason': 'symlink; not dereferenced'})
            return
        if not path.is_file(): raise ValueError('Missing/nonregular source: ' + str(path))
        if path.suffix.lower() in BLOCKED_SUFFIXES or path.name == '.env' or path.name.endswith('.env') or 'credentials' in path.name.lower():
            exclusions.append({'source': str(path), 'reason': 'runtime binary/cache or credential filename'})
            return
        data = path.read_bytes()
        row = {'source': str(path), 'member': str(member), 'group': group, 'bytes': len(data),
               'sha256': sha(data), 'selection_reason': reason}
        if row['member'] in entries and entries[row['member']] != row: raise ValueError('Conflicting member')
        entries[row['member']] = row

    for source, member, reason in selections:
        if source.is_symlink():
            exclusions.append({'source': str(source), 'reason': 'symlink; not dereferenced'})
            continue
        if source.is_file(): add(source, member, reason)
        elif source.is_dir():
            for directory, dirs, files in os.walk(source, followlinks=False):
                directory = Path(directory)
                for name in list(dirs):
                    p = directory / name
                    if p.is_symlink() or name in CACHE_DIRS:
                        dirs.remove(name)
                        exclusions.append({'source': str(p), 'reason': 'symlink/runtime cache directory'})
                for name in sorted(files): add(directory / name, Path(member) / (directory / name).relative_to(source), reason)
        else: raise FileNotFoundError(source)
    rows = sorted(entries.values(), key=lambda row: row['member'])
    spec = importlib.util.spec_from_file_location('audited_content_scan', VALIDATION / 'package_evidence.py')
    scanner = importlib.util.module_from_spec(spec); spec.loader.exec_module(scanner)
    findings = []
    for row in rows:
        data = Path(row['source']).read_bytes()
        for rule, pattern in scanner.SENSITIVE.items():
            for match in pattern.finditer(data):
                findings.append({'source': row['source'], 'rule': rule, 'line': data[:match.start()].count(b'\n') + 1})
    if findings:
        dump(OUT / 'SECRET_REVIEW_REQUIRED.json', findings)
        raise ValueError('Selected payload needs content review; see SECRET_REVIEW_REQUIRED.json')
    target = OUT / group
    if target.exists(): raise ValueError('Archive already exists; preserve earlier bytes: ' + group)
    with target.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as compressed:
        with tarfile.open(fileobj=compressed, mode='w|', format=tarfile.PAX_FORMAT) as tar:
            for row in rows:
                data = Path(row['source']).read_bytes()
                if sha(data) != row['sha256']: raise ValueError('Source changed during packaging')
                info = tarfile.TarInfo(row['member']); info.size = len(data); info.mode = 0o644
                info.mtime = info.uid = info.gid = 0; info.uname = info.gname = ''
                tar.addfile(info, io.BytesIO(data))
    if target.stat().st_size >= 100_000_000: raise ValueError('Archive exceeds 100 MB cap')
    with tarfile.open(target, 'r:gz') as tar:
        members = tar.getmembers(); expected = {r['member']: r for r in rows}
        if len(members) != len(expected): raise ValueError('Duplicate/missing archived member')
        for member in members:
            if not member.isfile() or member.name.startswith('/') or '..' in Path(member.name).parts: raise ValueError('Unsafe member')
            data = tar.extractfile(member).read()
            if sha(data) != expected[member.name]['sha256']: raise ValueError('Archived bytes differ')
    return rows, exclusions, {'path': group, 'files': len(rows), 'uncompressed_bytes': sum(r['bytes'] for r in rows),
                              'bytes': target.stat().st_size, 'sha256': sha(target.read_bytes())}


def selected(relative, reason):
    return BASE / relative, Path('continuation') / relative, reason


def initial_groups():
    failed = [selected(name, 'Unchanged initial failed/withdrawn attempt; not acceptance') for name in (
        'gate-driver-supplement-01', 'gate-driver-layout-pilot-01', 'gate-driver-layout-pilot-01-export-01',
        'gate-driver-layout-pilot-01-process', 'gate-driver-controls-initial-01')]
    failed += [selected(name, 'Exact bounded driver/initial result, no execution by packager') for name in (
        'run-gate-driver-layout-pilot.py', 'resume-gate-driver-export.py', 'gate-driver-controls-initial-01.log')]
    failed += [(CLOUD / name, Path('design') / name, 'A096/A097 approved source-only bounded design') for name in (
        'GATE_DRIVER_SUPPLEMENTAL_DESIGN.md', 'DEVICE_TEXT_ANCHOR_FALLBACK_DESIGN.md')]
    for name in ('Netlist.txt', 'Schematic.PNG', 'Circuit_diagram_gate_driver.PNG'):
        failed.append((REPO / 'data/align_pairs/cdb_pm_gate_driver_dldo' / name,
                       Path('repository/data/align_pairs/cdb_pm_gate_driver_dldo') / name, 'Original source/reference bytes; primary ten-MOS image and auxiliary abstraction remain distinct'))
    for relative in ('data/align_pairs/context/gate_driver_official_schema_v1.json',
                     'data/align_pairs/context/gate_driver_official_schema_v1',
                     'src/n2s/align_inputs.py', 'scripts/verify_align_supplement.py',
                     'tests/round7/test_gate_driver_supplement.py', 'tests/round7/fixtures/gate_driver_bulk4.drawio'):
        failed.append((REPO / relative, Path('repository') / relative, 'Pinned public schema/license or exact current supplemental source/fixture snapshot'))
    final = [selected(name, 'Accepted actual artifact/producer evidence, exact recorded bytes') for name in (
        'gate-driver-layout-pilot-02', 'gate-driver-layout-pilot-02-process', 'run-gate-driver-layout-pilot-02.py',
        'device-text-anchor-fallback-01')]
    owner = BASE / 'gate-driver-final-delivery-01'
    for path in sorted(owner.iterdir()):
        if path.name != 'pytest-tmp': final.append(selected(str(path.relative_to(BASE)), 'Owner actual final native/315-test receipt or exact inputs'))
    controls = load(owner / 'ACTUAL_CONTROL_INDEX.json')
    roots = sorted({Path(r['report']).relative_to(owner / 'pytest-tmp').parts[0] for r in controls['raw_reports']})
    for name in roots:
        final.append(selected('gate-driver-final-delivery-01/pytest-tmp/' + name, 'Exactly indexed gate-driver actual positive/rejection control, including raw saved/native files'))
    independent = [selected('gate-driver-independent-final-01', 'Independent final source/pixel/actual-native controls; same-family provisional')]
    prior = BASE / 'gate-driver-independent-source-01'
    for p in sorted(prior.iterdir()):
        if p.name != 'pytest-tmp': independent.append(selected(str(p.relative_to(BASE)), 'Earlier source-only independent review; artifact acceptance was pending then'))
    return [('source_context_and_failed_attempt.tar.gz', failed),
            ('accepted_and_native_controls.tar.gz', final), ('independent_review.tar.gz', independent)]


def summarize(final06, direction):
    owner = load(BASE / 'gate-driver-final-delivery-01/DELIVERY.json')
    pilot = load(BASE / 'gate-driver-layout-pilot-02/REPORT.json')
    review = load(BASE / 'gate-driver-independent-final-01/INDEPENDENT_FINAL_REVIEW.json')
    manifest = load(OUT / 'MEMBERS.json')['files']; archives = load(OUT / 'ARCHIVES.json')['archives']
    regression_rows = ''
    if final06:
        counts = {}
        for stage in ('core', 'extended'):
            text = (BASE / 'final-regression-06' / (stage + '-process.log')).read_text()
            counts[stage] = {name: int(re.findall(r'(\d+) ' + word + r'\b', text)[-1])
                             if re.findall(r'(\d+) ' + word + r'\b', text) else 0
                             for name, word in (('passed','passed'),('skipped','skipped'),('xpassed','xpassed'))}
        final06 = {'raw_final': final06, 'archive': 'final_regression06.tar.gz', 'counts_from_actual_process_logs': counts,
                   'scopes_overlap_do_not_add': True}
        regression_rows = '\n'.join(f"| Final06 {name} |{r['passed']}passed,{r['skipped']}skipped,{r['xpassed']}XPASS |Fresh recorded stable source snapshot; separate overlapping scope |"
                                    for name, r in counts.items())
    index = {'schema': 'n2s.gate-driver-checkpoint.v1', 'status': 'complete' if final06 and direction else 'final06_or_direction_pending',
      'case_id': 'cdb_pm_gate_driver_dldo', 'meaning': owner['meaning'], 'source_commit_scope': 'A096/A097 gate-driver checkpoint before future charge-pump work',
      'strict_source': 'Default47admitted/8blocked unchanged; gate-driver admitted only by explicit structural supplemental profile',
      'oracle': {'raw_source_sha256': owner['source_parse_policy']['source_sha256'], 'source_parse_policy': owner['source_parse_policy'],
                 'artifact_sha256': owner['artifact_sha256'], 'devices': 10, 'ordered_roles': 40, 'physical_B': 10,
                 'ports': 'source formals not_declared; actual observed typed native boundary checked'},
      'budget': {'requested': pilot['budget'], 'search': {k: pilot['search'][k] for k in ('n_attempts','n_unique','selected_idx','budget_status','wall')},
                 'normal_wired_rung': 2, 'first_failed_attempt_preserved': True},
      'checks': {'owner': {'passed': 315, 'skipped': 0, 'scope': 'Owner shared supplemental/native/source guard group; includes other case contracts'},
                 'producer': {'groups_passed': [40,51], 'scope': '91 bounded text/serialization/native checks; overlaps owner scope'},
                 'independent': {'passed': 84, 'scope': '40text+44gate; overlaps producer/owner', 'review_independence': review['review_independence'],
                                 'acceptance_status': review['acceptance_status'], 'verdict': review['verdict']},
                 'totals_are_not_unique_and_must_not_be_added': True},
      'final06': final06 or {'status': 'pending; no acceptance inferred from current output'}, 'direction_review': direction or {'status': 'pending'},
      'archives': archives, 'selected_payload': {'files': len(manifest), 'bytes': sum(r['bytes'] for r in manifest)},
      'mapping': 'MEMBERS.json maps original absolute source paths to archive/member paths; raw receipt paths are preserved',
      'integrity': {'delivery_manifest': 'SHA256SUMS.json', 'helper_reused_from': 'results/continuation_validation_20261104/delivery_manifest.py',
                    'runtime_caches_excluded': True, 'symlinks_dereferenced': False, 'archive_member_bytes_verified': True},
      'limits': ['No original PDK/HVT model binding, voltage/technology or numerical-simulation claim.',
                 'Official unlabelled lower-stack instance assignment is ambiguous; no full named-image pin proof.',
                 'Five no-drawing cases at this gate checkpoint are not all proved externally unavailable; future charge-pump admission is a separate design.',
                 'Historical failed/withdrawn controls and soft/hard budget scopes remain separate from accepted pilot02.']}
    dump(OUT / 'INDEX.json', index)
    state = 'Final06/direction review pending; do not call this checkpoint finalized.' if not (final06 and direction) else 'Final06 and direction receipts are included at their actual recorded scope.'
    (OUT / 'README.md').write_text(f'''# Gate-driver structural checkpoint — 2026-11-04

{state}

This is the explicit A096/A097 gate-driver structural supplement, not original PDK restoration. The original Spectre source remains unchanged and strict default preparation stays47admitted/8blocked. Pinned public official-MockPDK declarations plus the actual ten-MOS image support this single structural profile. Raw `gnd` remains distinct from global0. M5`m=5`/model/W/L/nf and M4/M6`lr/wr/nr` survive. No model/default cards or numeric substitutions are injected.

The accepted actual saved artifact is bound by SHA256`{owner['artifact_sha256']}`. Saved/native checks preserve10named devices,40ordered roles, all attributes and10actual physicalB endpoints. Source formal ports are not declared; the actual observed typed boundary is checked separately. The final drawing has complete visibility with severe/warnings0/0. The source image is unlabelled in the lower stack: pixels do not prove full named official-image pin correspondence.

The first failed4-candidate pilot/export, exact M6dot/rail text diagnostic, interrupted/withdrawn initial controls and original actual files remain in `source_context_and_failed_attempt.tar.gz`. The generic R3 producer repair runs only after legacy±12 leaves multilineG4: at most24body-relative anchors under unchanged whole-scene thresholds, no new issue transferred, and actual serialized-output checks before acceptance. Physical/source geometry and text content remain fixed. Fresh pilot02 used the same4unique/64attempt/180s contract (separate600s outer cap):4unique,9attempts,5.791ssearch, selectedidx2/normalrung2; this is not best-of24 or a rewritten failed run.

| Evidence group | Recorded result | Scope |
| --- | --- | --- |
| Owner final |315passed,0skipped |Shared source/supplement/native guards;1actualpositive+22rejections indexed |
| Producer |40passed +51passed |91bounded text/serialization/native checks |
| Independent final |84passed,0skipped |40text+44gate, actual old/new physical delta and1positive+22rejections |
{regression_rows}

These groups overlap and **must not be added as unique tests**. Independent review is same-family/provisional. Final06 core/extended is a separate later source-snapshot run, not a relabelling of historical Final05; exact status/counts and raw archive are in INDEX when available.

`accepted_and_native_controls.tar.gz` preserves selectedpilot02, actual ownerpositive/native bundle, exactly23indexed gate-driver raw control trees (omitting unrelated old PDK/BJT/comparator pytest work), producer source/diff/checks and exact inputs/schema. `independent_review.tar.gz` preserves the full final independent review and earlier source-only receipts. MEMBERS maps every original absolute prefix to its portable archive/member; raw receipts themselves are unchanged. Public source/schema/LICENSE and exact implementation/fixture snapshots are included. Each archive is under100MB and every member is reopened/hash checked. Caches, links and credentials are not included.

Verification needs only Python's standard library and executes no archived code:

```bash
python -B verify_package.py
```

The exact regular-file delivery manifest excludes explicit runtime caches and only its top self; nested checksum evidence remains included. Unlisted/missing/tampered actual evidence, links/nonregular nodes and manifests expecting caches fail. Use the audited helper only to deliberately regenerate a reviewed delivery (`python -B delivery_manifest.py --write`). Archive verification is portable; reproducing the circuit/tests still needs the recorded checkout and documented EDA environment, with fresh output paths. No new native/numerical campaign is run by this packager.

The five cases without a delivered drawing at this gate checkpoint are a delivery-state count, not proof that all five are externally unavailable. Future charge-pump structural-admission design is outside this frozen checkpoint; four RF roles remain unbound. No original-PDK/HVT numerical result is claimed here.
''')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--finish', action='store_true')
    parser.add_argument('--direction-root', type=Path)
    args = parser.parse_args()
    if args.finish:
        if (OUT / 'final_regression06.tar.gz').exists(): raise ValueError('Already finalized')
        finalpath = BASE / 'final-regression-06/FINAL.json'
        if not finalpath.is_file() or args.direction_root is None: raise ValueError('Require completed Final06 and explicit final direction-review root')
        final = load(finalpath)
        if final.get('status') != 'passed' or final.get('source_changes_during_run') != {}: raise ValueError('Final06 not stable/passed; preserve pending state')
        roots = [(p, Path('continuation/final-regression-06') / p.relative_to(finalpath.parent), 'Actual completed Final06 logs/XML/source snapshots/commands; not pytest work products')
                 for p in sorted(finalpath.parent.iterdir()) if p.is_file() or p.name == 'core']
        roots.append(selected('run-final-regression.py', 'Exact broad-run driver'))
        for name in ('FINAL_DIRECTION_REVIEW.json', 'FINAL_DIRECTION_REVIEW.md'):
            p = args.direction_root / name
            if not p.is_file(): raise FileNotFoundError(p)
            roots.append((p, Path('independent_direction') / name, 'Actual final direction/blocker review at gate checkpoint'))
        snapshot = args.direction_root.parent / 'DIRECTION_SNAPSHOT.json'
        if snapshot.is_file():
            roots.append((snapshot, Path('independent_direction/SOURCE_SNAPSHOT.json'), 'Original cloud review prefix and exact frozen review-copy hashes'))
        groups = [('final_regression06.tar.gz', roots)]
        existing = load(OUT / 'MEMBERS.json')['files']; ars = load(OUT / 'ARCHIVES.json')['archives']; exclusions = load(OUT / 'SOURCE_SELECTION.json')['excluded']
        final06 = final
        direction = {'archive': 'final_regression06.tar.gz', 'json_member': 'independent_direction/FINAL_DIRECTION_REVIEW.json'}
    else:
        if (OUT / 'MEMBERS.json').exists(): raise ValueError('Initial package exists; use --finish when pending evidence is ready')
        groups = initial_groups(); existing, ars, exclusions = [], [], []; final06 = direction = None
        for name in ('delivery_manifest.py', 'verify_package.py'):
            shutil.copyfile(VALIDATION / name, OUT / name)
    for group, choices in groups:
        rows, omitted, ar = archive(group, choices); existing.extend(rows); exclusions.extend(omitted); ars.append(ar)
    dump(OUT / 'MEMBERS.json', {'files': sorted(existing, key=lambda r: (r['group'], r['member']))})
    dump(OUT / 'ARCHIVES.json', {'archives': ars})
    dump(OUT / 'SOURCE_SELECTION.json', {'scope': 'Explicit source/design, failed/accepted bounded case, indexed controls and review roots only', 'excluded': exclusions,
         'unselected': ['Unrelated owner315-test pytest work products', 'Whole 55-case generated campaign', 'EDA prefixes/home/environment/credentials', 'Future charge-pump work']})
    dump(OUT / 'SECRET_SCAN.json', {'scope': 'Selected archive payload scanned with existing validation-package sensitive-field rules',
         'files': len(existing), 'findings': [], 'unresolved_findings': 0})
    summarize(final06, direction)
    sys.path.insert(0, str(OUT))
    from delivery_manifest import write_manifest
    write_manifest(OUT)
    print(json.dumps({'status': load(OUT / 'INDEX.json')['status'], 'files': len(existing), 'archives': ars}, indent=2))


if __name__ == '__main__': main()
