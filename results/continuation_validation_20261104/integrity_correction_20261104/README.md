# Published checksum-manifest correction

The published top `SHA256SUMS.json` included an ignored runtime file, `__pycache__/package_evidence.cpython-312.pyc` (24698bytes; SHA256e30b918eff52ec49f38b40cf29806cb06b7bef07f08defda8826d0c734e9f5dc). The cache was absent from a clean checkout. Actual original verifier exit1 is retained in `published_failure.log`; exact published checksum/index and original generator/verifier source snapshots are in `published/`. Those snapshots remain historical evidence, not runnable standalone packages.

The reusable package-local `delivery_manifest.py` now generates and verifies the same exact delivery-file set, excluding only explicit runtime caches and the top self-manifest. Nested historical checksum manifests are included as data. Links and nonregular nodes are rejected even in excluded cache directories; a current manifest that expects a cache is explicitly invalid. Unlisted, missing or changed actual evidence fails rather than being silently skipped. Both finalization and presentation append use this helper.

Nine standalone contract tests pass. Actual cache-free exported copy and the same copy with benign caches pass. Unlisted evidence, changed actual Final05JSON, a manifest expecting a cache and an evidence symlink all fail; restoring the copy passes. Actual commands, return codes and raw logs are under `checks/`, with preservation/source hashes in `CORRECTION.json`. A final documented-copy rerun and latest top-manifest hash are recorded in the external audit receipt; the top manifest cannot hash itself.

All three original evidence archives, selected raw logs/native/circuit bytes and historical counts remain unchanged. No framework regression, EDA generation or simulation was run for this packaging-only correction.
