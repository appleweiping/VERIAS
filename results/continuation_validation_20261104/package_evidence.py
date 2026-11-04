"""Build the explicitly selected continuation validation evidence; no test execution."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import tarfile
import xml.etree.ElementTree as ET

REPO = Path('/workspace/Netlist2Schematic')
BASE = Path('/workspace/n2s-cloud/continuation')
BLOCKED_DIRS = {'.git', '.venv', '__pycache__', '.pytest_cache', 'node_modules', 'cache', '.cache'}
BLOCKED_SUFFIXES = {'.pyc', '.pyo', '.so', '.a', '.o', '.dll', '.exe', '.png', '.jpg', '.jpeg', '.pdf',
                    '.pptx', '.zip', '.gz', '.tgz', '.tar'}
SENSITIVE = {
    'private_key': re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----'),
    'github_token': re.compile(rb'(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})'),
    'service_key': re.compile(rb'\bsk-(?:proj-)?[A-Za-z0-9_-]{25,}\b'),
    'aws_access_id': re.compile(rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'),
    'slack_token': re.compile(rb'\bxox[baprs]-[A-Za-z0-9-]{20,}\b'),
    'credential_assignment': re.compile(
        rb'(?i)\b(api[_-]?key|access[_-]?token|auth[_-]?token|authorization|client[_-]?secret|'
        rb'aws[_-]?secret[_-]?access[_-]?key|password|passwd)[\"\x27]?\s*[:=]\s*[\"\x27]?([^\s\"\x27,;}]+)'),
}
REVIEWED_NONSECRETS = {
    ('/workspace/n2s-cloud/continuation/i5-i6-triage/CLOSURE_RECEIPT.json', 5, 'credential_assignment'):
        ('862e34d3ab04494bb1d73473d09858c9a75c8c7f9bd12cc0d5a31436b2f1465f',
         'The authorization JSON field is prose about parent authorization, not an authentication value.'),
    ('/workspace/n2s-cloud/continuation/integration-review/sc-hierarchy/frozen-runtime/src/n2s/llm.py',
     149, 'credential_assignment'):
        ('e95f362d0bec2c2513819910619bd871e5046d80af7e165178b8013a1fff85fb',
         'AST review: Authorization header is the literal Bearer prefix plus variable key; no key value is stored.'),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--include-post05', action='store_true', help='Require the separate caption closure and independent review')
    args = parser.parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    entries, exclusions, selections = {}, [], []

    def add(path, member, group, reason):
        path = Path(path)
        if path.is_symlink():
            exclusions.append({'source': str(path), 'reason': 'symlink; never dereferenced'})
            return
        if not path.is_file():
            raise FileNotFoundError(path)
        caption_crops = {BASE / 'sc-bench-source-hierarchy-pilot-03-caption-01/caption-detail.png',
                         BASE / 'post05-caption-independent/page-108-before.png'}
        if path.suffix.lower() in BLOCKED_SUFFIXES and path not in caption_crops:
            exclusions.append({'source': str(path), 'reason': 'cache/binary/raster or existing archive excluded'})
            return
        member = str(member)
        if member.startswith('/') or '..' in Path(member).parts:
            raise ValueError(member)
        key = (group, member)
        data = path.read_bytes()
        row = {'source': str(path), 'member': member, 'group': group, 'bytes': len(data),
               'sha256': digest(data), 'selection_reason': reason}
        if key in entries and entries[key] != row:
            raise ValueError('Conflicting archive member: ' + member)
        entries[key] = row

    def tree(relative, group, reason, *, omit=()):
        root = BASE / relative
        if not root.is_dir():
            raise FileNotFoundError(root)
        selections.append({'type': 'directory', 'source': str(root), 'group': group,
                           'reason': reason, 'omit_relative_roots': list(omit)})
        for directory, dirs, files in os.walk(root, followlinks=False):
            directory = Path(directory)
            for name in list(dirs):
                child = directory / name
                rel = str(child.relative_to(root))
                if child.is_symlink() or name in BLOCKED_DIRS or any(rel == x or rel.startswith(x + '/') for x in omit):
                    dirs.remove(name)
                    exclusions.append({'source': str(child), 'reason': 'symlink/cache or explicit redundant subtree'})
            for name in sorted(files):
                path = directory / name
                add(path, Path('continuation') / path.relative_to(BASE), group, reason)

    def single(relative, group, reason):
        path = BASE / relative
        selections.append({'type': 'file', 'source': str(path), 'group': group, 'reason': reason})
        add(path, Path('continuation') / relative, group, reason)

    # Broad suites: retain raw logs/XML/receipts, not their thousands of redundant
    # pytest work products. The two actual failed alias witnesses are below.
    for name in ('final-regression-05', 'final-regression-04', 'final-regression-03', 'unified-regression-02'):
        root = BASE / name
        for path in sorted(root.iterdir()):
            if path.is_file() and not path.is_symlink():
                single(str(path.relative_to(BASE)), 'loose', 'Unchanged original broad-suite result/log/snapshot')
        if (root / 'core').is_dir():
            for path in sorted((root / 'core').iterdir()):
                if path.is_file():
                    single(str(path.relative_to(BASE)), 'loose', 'Unchanged original core acceptance log/XML')
    single('run-final-regression.py', 'loose', 'Exact original two-stage capture driver, with recorded hardcoded paths')
    add(REPO / 'scripts/server/verify_round3b.sh', 'capture/verify_round3b.sh', 'loose',
        'Core command driver used by the final run; byte copy only')
    for name in ('REGRESSION04_DISPOSITION.json', 'INDEPENDENT_NEGATIVE_RAIL_EVIDENCE.json',
                 'INDEPENDENT_PORT_WRAPPER_REVIEW.json', 'FINAL_SOURCE_PRESERVATION.json'):
        add(REPO / 'refine-logs/continuation-20261104' / name, 'dispositions/' + name, 'loose',
            'Documented disposition, original source preservation, or independent bounded closure')
    single('startup-final-check-02.log', 'loose', 'Actual startup/tool-version and ten-symbol check, without environment dumps')

    native = 'bounded_native_source_evidence.tar.gz'
    tree('review-ground-context-api-01', native, 'Actual original physical-format/ground witnesses and independent replays',
         omit=('focused-v2',))
    tree('native-authorized-alias-delivery-01', native, 'Latest alias receipt and precise ASAP7 availability/binding note')
    for name in ('native-authorized-alias-final-01.xml', 'native-authorized-alias-final-01.log'):
        single(name, native, 'Owner targeted validation result, no whole pytest tree')
    alias_root = BASE / 'native-authorized-alias-final-01'
    prefixes = ('test_actual_native_and_numeric', 'test_native_writer_uses_record', 'test_native_alias_emission',
                'test_actual_saved_lvs_simulati', 'test_shorted_vsource_exit_zero',
                'test_actual_native_ground_shor', 'test_actual_unused_ground_form')
    for path in sorted(alias_root.iterdir()):
        if path.is_dir() and not path.is_symlink() and path.name.startswith(prefixes):
            tree(str(path.relative_to(BASE)), native, 'Bounded actual alias/distinct-ground/returncode-zero/deleted-port witness')
    for n in (0, 1):
        tree(f'final-regression-04/pytest-tmp/test_actual_native_and_numeric{n}', native,
             'Unchanged actual failing pre-fix alias witness, retained alongside the corrected run')

    ground = BASE / 'source-ground-context'
    for path in sorted(ground.iterdir()):
        if path.is_file() and not path.is_symlink():
            single(str(path.relative_to(BASE)), native, 'Ground-authority matrices, pre/post comparisons and policy receipts')
    for relative in ('prepared-55-v2/manifest.json', 'supplement-v2/schema.json', 'supplement-v2/manifest.json'):
        single('source-ground-context/' + relative, native, 'Admitted input/policy manifest; full generated 49-case campaign excluded')
    affected = ('cdb_lfa_non_overlapping_clock_generator', 'cdb_lfa_comparator_clocked', 'cdb_lfa_comparator_clocked_alt')
    for cid in affected:
        for parent in ('old-sources', 'old-normalized'):
            tree('source-ground-context/' + parent + '/' + cid, native,
                 'Exactly the three source-ground interpretation counterexamples, not all source copies')
        for suffix in ('.sp', '.trace.json'):
            single('source-ground-context/prepared-55-v2/' + cid + suffix, native,
                   'Affected normalized source and exact preparation trace')
    tree('source-ground-context/supplement-final-context', native, 'Compact source-policy supplemental closure reports')
    for name in ('test_original_spectre_gnd_and_0', 'test_original_spice_keeps_grou0',
                 'test_original_spice_keeps_grou1', 'test_shared_context_keeps_chil0', 'test_old_four_sha_receipt_cann0'):
        tree('source-ground-context/new-contract-freeze/' + name, native,
             'Selected bounded language/authority/old-receipt negative fixture')
    for name in ('INTEGRATION_REVIEW_AUTHORIZED_ALIAS_FOLLOWUP.json', 'INTEGRATION_REVIEW_KEYED_PRIMARY_FOLLOWUP.json',
                 'INTEGRATION_REVIEW_SOURCE_NATIVE_API.json'):
        single(name, native, 'Independent same-family native/alias review closure with exact hashes')

    hierarchy = 'hierarchy_controls_and_contracts.tar.gz'
    for relative, why in (
        ('integration-review/sc-hierarchy', 'Original saved hierarchy/code-body counterexamples and independent replay/runtime evidence'),
        ('hierarchy-geometry-fixes-04', 'Bounded hierarchy geometry repair, exact before-source/diff and focused result'),
        ('sc-bench-source-hierarchy-pilot-03-controls', 'Actual SC bench drawing/native controls, not the final campaign outputs'),
        ('i5-i6-triage/test-migration', 'Documented current-contract test migration with actual file controls'),
        ('i8-current-contract-01', 'Documented current I8 contract and independent review')):
        tree(relative, hierarchy, why)
    for name in ('INTEGRATION_REVIEW_HIERARCHY_FINAL_CLOSURE.json', 'INTEGRATION_REVIEW_SC_HIERARCHY.json',
                 'run-sc-bench-pilot-03.py', 'sc-bench-controls.py', 'sc-bench-source-helper-receipt.json'):
        single(name, hierarchy, 'Independent hierarchy closure or exact bounded control driver')
    for name in ('CLASSIFICATION.json', 'REPORT.md', 'FAILURES.json', 'SOURCE_RECEIPT.json',
                 'CLOSURE.md', 'CLOSURE_RECEIPT.json', 'selectors.json', 'current.xml', 'gpt.xml', 'claude.xml'):
        single('i5-i6-triage/' + name, hierarchy, 'Original triage/failures and actual parent comparisons, not parent checkout copies')

    if args.include_post05:
        post05 = 'post05_caption_followup.tar.gz'
        tree('sc-bench-source-hierarchy-pilot-03-caption-01', post05,
             'Separate post05 caption-only derivative: all saved/native/source/patch evidence and one bounded 26KB crop')
        single('post05-caption-derivative.py', post05, 'Exact captured caption replay driver; no source routing/search campaign')
        for name in ('REPORT.json', 'strict_source.sp', 'native_actual.sp'):
            single('sc-bench-source-hierarchy-pilot-03/' + name, post05,
                   'One bounded original SCbench parent, retained to audit the caption-only derivative')
        pages = BASE / 'sc-bench-source-hierarchy-pilot-03/pages'
        for path in sorted(pages.iterdir()):
            if path.is_file() and (path.suffix == '.drawio' or path.name in ('manifest.json', 'top.svg')):
                single(str(path.relative_to(BASE)), post05,
                       'Exactly one original 14-page parent; no final49-wide artifact duplication')
        review = REPO / 'refine-logs/continuation-20261104/POST05_CAPTION_INDEPENDENT_REVIEW.json'
        add(review, 'independent/POST05_CAPTION_INDEPENDENT_REVIEW.json', post05,
            'Independent same-family bounded post05 review; does not relabel the earlier broad run')
        add(review.with_suffix('.md'), 'independent/POST05_CAPTION_INDEPENDENT_REVIEW.md', post05,
            'Human-readable independent bounded caption review')
        tree('post05-caption-independent', post05, 'Exact independent semantic delta/diff and bounded before-view crop')
        single('post05-caption-independent.xml', post05, 'Eight independent post05 checks; no broad-suite relabeling')

    rows = sorted(entries.values(), key=lambda row: (row['group'], row['member']))
    findings, reviewed = [], []
    for row in rows:
        data = Path(row['source']).read_bytes()
        for label, pattern in SENSITIVE.items():
            for match in pattern.finditer(data):
                line = data[:match.start()].count(b'\n') + 1
                known = REVIEWED_NONSECRETS.get((row['source'], line, label))
                finding = {'file': row['source'], 'rule': label, 'line': line}
                if known and digest(data) == known[0]:
                    reviewed.append(dict(finding, sha256=known[0], reason=known[1]))
                else:
                    findings.append(finding)
    scan = {'scope': 'Selected payload only; no credential values are printed or copied in this report',
            'files': len(rows), 'bytes_scanned': sum(row['bytes'] for row in rows),
            'rules': list(SENSITIVE), 'findings': findings,
            'reviewed_nonsecrets': reviewed,
            'symlinks_dereferenced': False, 'cache_binary_raster_exclusion': sorted(BLOCKED_DIRS | BLOCKED_SUFFIXES)}
    (out / 'SECRET_SCAN.json').write_text(json.dumps(scan, indent=2) + '\n')
    (out / 'SOURCE_SELECTION.json').write_text(json.dumps({'selected': selections, 'excluded': exclusions}, indent=2) + '\n')
    if findings:
        raise RuntimeError(f'{len(findings)} potential sensitive fields need review; no payload copied')

    archives = []
    for group in sorted({row['group'] for row in rows}):
        selected = [row for row in rows if row['group'] == group]
        if group == 'loose':
            for row in selected:
                target = out / row['member']; target.parent.mkdir(parents=True, exist_ok=True)
                data = Path(row['source']).read_bytes()
                if digest(data) != row['sha256']:
                    raise RuntimeError('Loose source changed while packaging: ' + row['source'])
                target.write_bytes(data)
            continue
        archive = out / group
        with archive.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode='w|', format=tarfile.PAX_FORMAT) as tar:
                for row in selected:
                    data = Path(row['source']).read_bytes()
                    if digest(data) != row['sha256']:
                        raise RuntimeError('Source changed while packaging: ' + row['source'])
                    info = tarfile.TarInfo(row['member']); info.size = len(data)
                    info.mode, info.mtime, info.uid, info.gid = 0o644, 0, 0, 0
                    info.uname = info.gname = ''
                    tar.addfile(info, io.BytesIO(data))
        if archive.stat().st_size >= 100_000_000:
            raise RuntimeError('Archive exceeds 100 MB: ' + group)
        with tarfile.open(archive, 'r:gz') as tar:
            members = tar.getmembers()
            expected = {row['member']: row for row in selected}
            if len(members) != len(expected): raise RuntimeError('Duplicate/missing archive member')
            for member in members:
                if not member.isfile() or member.name.startswith('/') or '..' in Path(member.name).parts:
                    raise RuntimeError('Unsafe archive member: ' + member.name)
                data = tar.extractfile(member).read()
                if digest(data) != expected[member.name]['sha256']:
                    raise RuntimeError('Archive member hash mismatch: ' + member.name)
        archives.append({'path': group, 'bytes': archive.stat().st_size, 'sha256': digest(archive.read_bytes()),
                         'files': len(selected), 'uncompressed_bytes': sum(row['bytes'] for row in selected),
                         'verification': 'Every member reopened/hash checked; regular files only; no links/absolute/parent paths'})
    (out / 'MEMBERS.json').write_text(json.dumps({'files': rows}, indent=2) + '\n')
    (out / 'ARCHIVES.json').write_text(json.dumps({'archives': archives}, indent=2) + '\n')
    if args.include_post05:
        recorded = json.loads((BASE / 'final-regression-05/START_SNAPSHOT.json').read_text())['sha256']
        current = {str(p.relative_to(REPO)): digest(p.read_bytes())
                   for name in ('src', 'probe', 'scripts', 'tests') for p in sorted((REPO / name).rglob('*.py'))}
        changed = {p: {'recorded05': recorded.get(p), 'post05': current.get(p)}
                   for p in sorted(recorded.keys() | current.keys()) if recorded.get(p) != current.get(p)}
        if set(changed) != {'src/n2s/realize.py', 'tests/round7/test_ota_pin_caption_clearance.py'}:
            raise RuntimeError('Unexpected post05 source boundary: ' + repr(changed))
        if current['src/n2s/realize.py'] != '0b868a30ae175e06fa399f2f61bba3aa65574afd16e708d0c31d9fc60e4e319b':
            raise RuntimeError('Caption producer differs from the declared freeze')
        (out / 'POST05_SOURCE_BOUNDARY.json').write_text(json.dumps({
            'scope': 'Same Python-file scope as the original capture driver: src/probe/scripts/tests only',
            'recorded05_python_files': len(recorded), 'post05_python_files': len(current),
            'changes_since05': changed, 'all_other_recorded_python_files_unchanged': True,
            'broad05_repeated_after_caption': False,
            'followup': 'post05_caption_followup.tar.gz: 64 targeted cases plus actual same-geometry saved/native closure',
        }, indent=2) + '\n')
    shutil.copyfile(__file__, out / 'package_evidence.py')
    print(json.dumps({'files_selected': len(rows), 'uncompressed_bytes': sum(row['bytes'] for row in rows),
                      'archives': archives, 'excluded_paths': len(exclusions), 'secret_findings': len(findings)}, indent=2))


if __name__ == '__main__':
    main()
