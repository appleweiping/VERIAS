# VER-G -> WP-K (owner of `src/n2s/pipeline.py`, `metrics.py`, `schema.py` behaviour, `scripts/run_bench.py`, `rescore.py`, `analyze_v2.py`)

VER-G delivered the graph engine (`src/n2s/graph.py`, branch `r3/VERG`). For the schema-3 row of `evaluate`:

| Field | Call |
|---|---|
| `exact_topo`, `exact_topo_nobulk` | `tm = graph.topo_match(c, ext, 'strict', timeout_s)`; `tm.equivalent` (None on timeout). If strict is True, nobulk is True as well (an isomorphism with bulks restricts to one without), so call `topo_match(c, ext, 'nobulk')` only when strict is False. WL-pruned VF2: identical verdicts to round 2 (harness on the saved drawings, see `tests/round3/test_VERG_saved_drawings.py`) and `al_test_vga` in seconds instead of ~15 min |
| net map for the round-2-style conventions | `tm.mapping` ({ext net: c net}), the ONE mapping shared with the verdict (I6 §4.12) -- replaces the second VF2 of `iso_net_mapping` |
| `exact_attr`, attribute counters | `binding.verify_file` (WP-C) on top of `graph.verify`: `Verdict.exact_attr`; `Verdict.stats` carries `attr_total attr_preserved ref_total ref_preserved ctx_total ctx_preserved tb_total tb_preserved expr_total expr_preserved attr_mismatches attr_precision attr_recall` under the schema-3 names |
| `orbit_size`, `orbit_capped`, `convention_score` (min) / `convention_score_max` | `Verdict.orbit` (list of {drawn net: reference net}), `orbit_size`, `orbit_capped` |
| `verify_path`, `verify_ms`, `verify_undecided` | `Verdict.stats['path']`, `stats['t_ms']`, `Verdict.undecided` |

Requests:
1. **Round-2 call sites.** `pipeline.evaluate` calls `equivalent(c, ext, 'strict'|'nobulk')` and `iso_net_mapping`.
   Called from `n2s.pipeline` (and from the round-2 scripts `run_bench`, `rescore`, `analyze_v2`, i.e. `__main__`)
   these keep the round-2 anonymous semantics (`graph.LEGACY_CALLERS`), so profile 'r2' stays bit-identical. In the
   round-3 code path of `pipeline.py` do NOT use the bare 'strict' / 'nobulk' modes expecting the round-3 contract:
   use `topo_match` / `equivalent(..., 'topo'|'topo_nobulk')` for the topology fields and `binding.verify_file` /
   `graph.verify` (or the explicit modes 'attr', 'attr_nobulk', 'bound', 'bound_nobulk') for the contract. When
   `pipeline.py` no longer needs round-2 semantics from the bare modes (profile 'r2' rows produced by a separate code
   path), ask VER-G to drop `n2s.pipeline` from `LEGACY_CALLERS`.
2. `scripts/analyze_v2.py:122` (AG-dev/AG-test twin detection) should name `'topo_nobulk'` explicitly (I2 §4.9):
   duplicate detection is a topology question.
3. `ged_similarity` / `connection_f1` stay topology metrics in every mode (unchanged numbers; the GUARD part of
   `test_I1_final_contract.py::test_secondary_metrics_stay_topological` holds); attribute agreement is
   `attr_precision` / `attr_recall` from the verdict.
4. N/A rule: graph.verify returns `exact_attr = None` iff NEITHER circuit carries attributes, references or cards
   (I1 §3.2 rule applied to both sides, plus C2 testbench text): a reference with values against a drawing without
   them is `exact_attr = False`, never N/A.
