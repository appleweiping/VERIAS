"""Exact delivery inventory, ignoring runtime caches but never following links."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat

MANIFEST = 'SHA256SUMS.json'
RUNTIME_CACHE_DIRS = frozenset({'__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache'})
RUNTIME_CACHE_SUFFIXES = frozenset({'.pyc', '.pyo'})


def delivery_path(value):
    """Require one canonical, relative portable inventory path."""
    if not isinstance(value, str):
        raise ValueError('Delivery path must be a string')
    path = PurePosixPath(value)
    if not value or path.is_absolute() or '..' in path.parts or str(path) != value or value == '.':
        raise ValueError('Unsafe/noncanonical delivery path: ' + repr(value))
    return path


def runtime_cache(relative):
    path = delivery_path(relative)
    return bool(set(path.parts[:-1]) & RUNTIME_CACHE_DIRS or path.suffix.lower() in RUNTIME_CACHE_SUFFIXES)


def inventory(root):
    """Return all regular delivery files except runtime caches and the top self.

    Even ignored cache directories are inspected for links/nonregular nodes.
    Nested historical SHA256SUMS.json files are ordinary evidence and included.
    """
    root = Path(root)
    if not stat.S_ISDIR(root.lstat().st_mode):
        raise ValueError('Delivery root must be a real directory')
    files = {}

    def walk(directory, parts=()):
        with os.scandir(directory) as entries:
            entries = sorted(entries, key=lambda entry: entry.name)
        for entry in entries:
            relative = PurePosixPath(*parts, entry.name).as_posix()
            mode = entry.stat(follow_symlinks=False).st_mode
            if stat.S_ISLNK(mode):
                raise ValueError('Symlink delivery path: ' + relative)
            if stat.S_ISDIR(mode):
                walk(Path(entry.path), (*parts, entry.name))
            elif stat.S_ISREG(mode):
                if relative != MANIFEST and not runtime_cache(relative):
                    files[relative] = Path(entry.path)
            else:
                raise ValueError('Nonregular delivery path: ' + relative)

    walk(root)
    return dict(sorted(files.items()))


def generate_manifest(root):
    rows = []
    for relative, path in inventory(root).items():
        data = path.read_bytes()
        rows.append({'path': relative, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
    return {'schema': 'n2s.delivery-manifest.v2',
            'scope': 'Every delivered regular file except the top-level SHA256SUMS.json and explicit runtime caches',
            'runtime_exclusions': {'directory_names': sorted(RUNTIME_CACHE_DIRS),
                                   'suffixes': sorted(RUNTIME_CACHE_SUFFIXES)},
            'symlinks_or_nonregular_nodes': 'rejected, including inside runtime cache directories',
            'files': rows}


def write_manifest(root):
    result = generate_manifest(root)
    (Path(root) / MANIFEST).write_text(json.dumps(result, indent=2) + '\n')
    return result


def verify_manifest(root, manifest=None):
    root = Path(root)
    actual = inventory(root)
    if manifest is None:
        manifest = json.loads((root / MANIFEST).read_text())
    if not isinstance(manifest.get('files'), list):
        raise ValueError('Delivery manifest files must be a list')
    expected = {}
    for row in manifest['files']:
        relative = str(delivery_path(row['path']))
        if relative == MANIFEST:
            raise ValueError('Delivery manifest cannot inventory its top-level self')
        if runtime_cache(relative):
            raise ValueError('Delivery manifest expects runtime cache: ' + relative)
        if relative in expected:
            raise ValueError('Duplicate delivery manifest path: ' + relative)
        expected[relative] = row
    missing, unlisted = sorted(expected.keys() - actual.keys()), sorted(actual.keys() - expected.keys())
    if missing or unlisted:
        raise ValueError(f'Delivery file-set mismatch: missing={missing}; unlisted={unlisted}')
    for relative, row in expected.items():
        data = actual[relative].read_bytes()
        if len(data) != row['bytes'] or hashlib.sha256(data).hexdigest() != row['sha256']:
            raise ValueError('Delivery hash mismatch: ' + relative)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).parent)
    parser.add_argument('--write', action='store_true', help='Explicitly regenerate the top delivery manifest')
    args = parser.parse_args()
    result = write_manifest(args.root) if args.write else verify_manifest(args.root)
    print(json.dumps({'delivery_files': len(result['files']), 'action': 'generated' if args.write else 'verified'}))


if __name__ == '__main__':
    main()
