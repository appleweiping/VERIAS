"""Focused delivery-inventory contracts; no EDA or framework execution."""
import copy
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest

from delivery_manifest import generate_manifest, verify_manifest, write_manifest


class DeliveryManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'evidence.txt').write_text('actual evidence\n')

    def test_nested_historical_manifest_is_included_and_only_top_self_is_excluded(self):
        nested = self.root / 'history' / 'SHA256SUMS.json'
        nested.parent.mkdir()
        nested.write_text('{"historical":true}\n')
        manifest = write_manifest(self.root)
        self.assertEqual([r['path'] for r in manifest['files']], ['evidence.txt', 'history/SHA256SUMS.json'])
        verify_manifest(self.root)
        nested.write_text('{"historical":false}\n')
        with self.assertRaisesRegex(ValueError, 'hash mismatch: history/SHA256SUMS.json'):
            verify_manifest(self.root)

    def test_generated_manifest_is_identical_with_or_without_benign_runtime_caches(self):
        expected = write_manifest(self.root)
        for name in ['__pycache__/module.cpython-312.pyc', '.pytest_cache/v/cache/nodeids',
                     'nested/.mypy_cache/cache.json', '.ruff_cache/result', 'loose.pyc', 'loose.pyo']:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'benign runtime output')
        self.assertEqual(generate_manifest(self.root), expected)
        verify_manifest(self.root)

    def test_manifest_must_never_expect_runtime_cache_even_if_it_exists(self):
        manifest = write_manifest(self.root)
        path = self.root / '__pycache__/module.pyc'
        path.parent.mkdir()
        data = b'cache'
        path.write_bytes(data)
        manifest['files'].append({'path': '__pycache__/module.pyc', 'bytes': len(data),
                                  'sha256': hashlib.sha256(data).hexdigest()})
        with self.assertRaisesRegex(ValueError, 'manifest expects runtime cache'):
            verify_manifest(self.root, manifest)

    def test_unlisted_actual_evidence_fails(self):
        write_manifest(self.root)
        (self.root / 'unlisted.log').write_text('new actual evidence')
        with self.assertRaisesRegex(ValueError, "unlisted=\\['unlisted.log'\\]"):
            verify_manifest(self.root)

    def test_missing_actual_evidence_fails(self):
        write_manifest(self.root)
        (self.root / 'evidence.txt').unlink()
        with self.assertRaisesRegex(ValueError, "missing=\\['evidence.txt'\\]"):
            verify_manifest(self.root)

    def test_tampered_actual_evidence_fails(self):
        write_manifest(self.root)
        (self.root / 'evidence.txt').write_text('changed actual evidence')
        with self.assertRaisesRegex(ValueError, 'hash mismatch: evidence.txt'):
            verify_manifest(self.root)

    def test_duplicate_manifest_paths_fail(self):
        manifest = write_manifest(self.root)
        manifest['files'].append(copy.deepcopy(manifest['files'][0]))
        with self.assertRaisesRegex(ValueError, 'Duplicate delivery manifest path'):
            verify_manifest(self.root, manifest)

    def test_symlinks_fail_even_inside_excluded_cache_directory(self):
        write_manifest(self.root)
        cache = self.root / '__pycache__'
        cache.mkdir()
        (cache / 'alias.pyc').symlink_to(self.root / 'evidence.txt')
        with self.assertRaisesRegex(ValueError, 'Symlink delivery path'):
            generate_manifest(self.root)
        with self.assertRaisesRegex(ValueError, 'Symlink delivery path'):
            verify_manifest(self.root)

    @unittest.skipUnless(hasattr(os, 'mkfifo'), 'POSIX nonregular fixture')
    def test_nonregular_nodes_fail_without_opening_them(self):
        write_manifest(self.root)
        os.mkfifo(self.root / 'fifo')
        with self.assertRaisesRegex(ValueError, 'Nonregular delivery path'):
            generate_manifest(self.root)
        with self.assertRaisesRegex(ValueError, 'Nonregular delivery path'):
            verify_manifest(self.root)


if __name__ == '__main__':
    unittest.main(verbosity=2)
