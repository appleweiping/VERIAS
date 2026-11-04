"""Cache-free package-copy and rejection controls; mutate copied fixtures only."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--package', type=Path, default=Path(__file__).parent)
parser.add_argument('--out', type=Path, required=True)
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=False)
sys.path.insert(0, str(args.package))
from delivery_manifest import RUNTIME_CACHE_DIRS, RUNTIME_CACHE_SUFFIXES, verify_manifest
verify_manifest(args.package)

def ignore(directory, names):
    return [n for n in names if n in RUNTIME_CACHE_DIRS or Path(n).suffix.lower() in RUNTIME_CACHE_SUFFIXES]

clone = args.out / 'cache-free-export'
shutil.copytree(args.package, clone, ignore=ignore)
assert not any(p.suffix.lower() in RUNTIME_CACHE_SUFFIXES or '__pycache__' in p.parts for p in clone.rglob('*'))
cases = []
def run(name, success, error=None):
    command = [sys.executable, '-B', str(clone / 'verify_package.py')]
    result = subprocess.run(command, capture_output=True, text=True)
    text = '$ ' + ' '.join(command) + '\n' + result.stdout + result.stderr + '\nreturncode=' + str(result.returncode) + '\n'
    (args.out / (name + '.log')).write_text(text)
    assert (result.returncode == 0) == success, (name, text)
    assert error is None or error in text, (name, error, text)
    cases.append({'case': name, 'command': command, 'returncode': result.returncode,
                  'expected_success': success, 'expected_error': error})

run('clean_export', True)
cache = clone / '__pycache__/benign.cpython-312.pyc'
cache.parent.mkdir(); cache.write_bytes(b'benign runtime cache')
run('benign_cache', True)
extra = clone / 'unlisted-evidence.json'; extra.write_text('{"evidence":"unlisted"}\n')
run('unlisted_evidence', False, 'unlisted-evidence.json'); extra.unlink()
archive = clone / 'accepted_artifacts_and_A103_controls.tar.gz'; original = archive.read_bytes()
archive.write_bytes(original + b'tampered')
run('tampered_actual_archive', False, 'Delivery hash mismatch: accepted_artifacts_and_A103_controls.tar.gz')
archive.write_bytes(original); archive.unlink()
run('missing_actual_archive', False, 'accepted_artifacts_and_A103_controls.tar.gz')
archive.write_bytes(original)
manifest = clone / 'SHA256SUMS.json'; original_manifest = manifest.read_bytes(); data = json.loads(original_manifest)
payload = cache.read_bytes()
data['files'].append({'path': str(cache.relative_to(clone)), 'bytes': len(payload), 'sha256': hashlib.sha256(payload).hexdigest()})
manifest.write_text(json.dumps(data))
run('manifest_expects_cache', False, 'Delivery manifest expects runtime cache')
manifest.write_bytes(original_manifest)
link = clone / 'evidence-alias'; link.symlink_to(archive)
run('symlink', False, 'Symlink delivery path'); link.unlink()
run('restored_export', True)
report = {'scope': 'Exact cache-free regular-file package copy; actual staged Git-export inclusion is root preflight',
          'original_package_unchanged': True, 'package': str(args.package),
          'manifest_sha256': hashlib.sha256((args.package / 'SHA256SUMS.json').read_bytes()).hexdigest(),
          'cases': cases, 'all_expected_outcomes_observed': True}
(args.out / 'RESULTS.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
