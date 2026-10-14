# Request DATA (WP-I) -> WP-H (`tests/round3/test_I6_hierarchy_recognition.py`)

`::test_islands_invariant_to_net_renaming` compares the island partition of a circuit with the partition of
`D.anonymize(...)` **by device names**. `datasets.anonymize` is now the C-anon condition required by I8
(`test_I8_benchmark_protocol.py`, `test_I8_revised_acceptance.py`): it also renames devices to `<letter><k>` and shuffles
lines, and returns the maps. The test needs one line to stay meaningful:

```python
an = D.anonymize({"id": "ba", "circuit": c, "source": "t"}, 0)
anon, _ = island_split(an["circuit"])
back = an["dev_name_map"]                                    # new name -> original name
anon = [{back[d] for d in p} for p in anon]
```

(or call `D.anonymize_r2`, the round-2 net-only renaming, if the intent is nets only). The test fails on main and on
r3/DATA alike today, so this changes no status; without the mapping it can never pass. Also see `DATA_to_WP0.md` (K9).
