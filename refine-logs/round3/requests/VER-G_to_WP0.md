# VER-G -> WP0 / integrator (owner of `tests/round3/ACCEPTANCE.md` and the shared test files)

1. **Superseded assertions S1** (`test_I1_param_equivalence.py:189`, `:202`, `test_I1_contract_r3.py:149`: read
   `evaluate(...)["exact_strict"]` as `evaluate(...)["exact_full"] is False`). ACCEPTANCE.md assigns the edit to WP-B,
   but VER-G owns only `src/n2s/graph.py` and `tests/round3/test_VERG_*.py`, and `exact_full` comes from
   `pipeline.evaluate` (WP-K). Please apply the S1 reading in the change that merges WP-K's schema-3 `evaluate`
   (the graph side is ready: `graph.verify` gives `exact_attr = False` for the value change of `:189`, for the
   swapped R1/R2 labels of `:202` (unsound: the anchored nets no longer fit) and for the `.param` change of `:149`).
2. **WP-B harness rows** ("WL-pruned verdicts identical on all saved drawings; al_test_vga verification < 10 s"):
   `tests/round3/test_VERG_saved_drawings.py` runs them; `python tests/round3/test_VERG_saved_drawings.py OUT.jsonl`
   is the full harness (18 runs, I2's re-verification set), the two pytest cases are the gate-sized version (server
   only; skipped elsewhere). Please add both node ids to the WP-B row.
3. **Round-2 call sites.** `graph.equivalent(..., 'strict'|'nobulk')` and `graph.iso_net_mapping` now implement the
   round-3 contract, except when called from `graph.LEGACY_CALLERS` (pipeline, agent, baselines.annotate, evals,
   round-2 scripts), which keep round-2 semantics so profile 'r2' stays bit-identical. Every other caller gets the
   new semantics, including tests: e.g. `tests/test_eeschematic_offline.py` (not a gate) calls
   `equivalent(c, ext, 'strict')` on EEschematic drawings and is now name-bound.
