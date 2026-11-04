# Active I5/I6 test-contract migration

Final five-file run: **95 passed, 1 skipped, 0 failures**. The only skip is the explicitly retired collapsed=True hidden-content invariance case, identified by ACCEPTANCE S10 and its replacement tests. Its active replacement now collapses an actual member-bearing container after a successful expanded positive and proves the view gate rejects while source graph remains equivalent.

Four existing test files changed; test_I5_final_contract.py remained byte-identical. Production agent.py, metrics.py and pipeline.py match the prior frozen API closure hashes. No production source was edited.

The migration preserves meaningful assertions: R3 heuristic default under METHOD_V3; full identity paths and typed instance metadata under K1; explicit device/net rename bijections and three nontrivial hierarchy leaves; object-aware cells; exact absolute geometry for expanded grouping and parent changes; final-stage-union partition proof; and wrong-partition, visible-hport-name and missing-old-origin negatives after successful source positives.

Original failure inventory, 33 current/parent failures, classification and diagnosis artifacts remain intact. See MIGRATION_RECEIPT.json for exact file hashes, original backups, XML counts and actual saved draw.io artifact hashes. This is an authored execution receipt requiring independent review.
