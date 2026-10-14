# EVAL-A (WP-L) -> WP-B: explicit `'topo_nobulk'` mode in `graph.py`

**Request.** When `graph.py` gets the round-3 modes (I2 §4.8: `'topo' | 'topo_nobulk' | 'bound' | 'strict' |
'nobulk'`), expose the accepted mode names as a module constant

```python
MODES = ("topo", "topo_nobulk", "bound", "strict", "nobulk", ...)   # every mode equivalent() accepts
```

and make `equivalent`, `connection_f1` and `ged_similarity` accept `'topo_nobulk'` with exactly the round-2 `'nobulk'`
semantics (anonymous graphs, MOS bulk pins dropped).

**Why.** ROUND3_PLAN §3.2 WP-L asks `evals.py` to call the read-back's name-agnostic check with an *explicit*
`'topo_nobulk'`. In the round-2 `graph.py` any mode other than `'nobulk'` silently behaves like `'strict'` (bulk kept),
so passing `'topo_nobulk'` today would change the read-back verdicts. `evals.topo_mode()` (branch `r3/EVALA`) therefore
returns `'topo_nobulk'` only when `graph.MODES` lists it and the round-2 spelling `'nobulk'` otherwise; once `MODES`
exists the switch is automatic and needs no change in `evals.py`. Records carry the mode used (`score_readback(...)
['mode_iso']`).
