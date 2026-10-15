# VER-G -> WP-C (owner of `src/n2s/binding.py`, `names.py`, `railspec.py`, `baselines/annotate.py`)

VER-G delivered the verification engine in `src/n2s/graph.py` (branch `r3/VERG`). `binding.verify_file` step 5
("run the engine with the anchors") is one call:

```python
from n2s import graph
v = graph.verify(ref, drawn_circuit, policy, binding)      # -> verdict.Verdict
```

| Argument | What graph.py reads |
|---|---|
| `ref` | the reference `Circuit` |
| `drawn_circuit` | the circuit extracted from the drawing (`extract_drawn` -> Circuit); device `name` = drawn device id, pins = drawn net ids |
| `binding` | duck-typed: `.devices` {drawn device id: reference device name} (empty dict = bind by canonical instance name), `.nets` {drawn net id: anchored reference net name, or None = free}, optional `.ref_names` (reference-side anchored names; default = the names that some drawn net claims). A plain dict with the same keys works too |
| `policy` (`verdict.VerifyPolicy`) | `mode` ('strict' / 'nobulk'), `attrs`, `cards`, `timeout_s`, `orbit_cap`, `force_path` ('fast' / 'vf2', tests) |

Filled in the returned `Verdict`: `sound` (T and B: device bijection by name, anchored nets, name-pinned
correspondence), `undecided`, `exact_attr` (A, R, C1/C2, expression provenance; None iff neither circuit carries
attributes or `policy.attrs` is False), `mapping` (drawn net -> reference net, canonical first orbit element),
`device_map` (drawn -> reference), `orbit`, `orbit_size`, `orbit_capped`, `issues` (DeviceUnknown / Missing /
Duplicate / Unnamed / KindMismatch, CaseCollision, NoCorrespondence with per-anchor diagnostics, VerifyUndecided,
AttrMismatch, ExprNotPreserved, CardMismatch, RefUnresolved / RefWrongKind), `stats` (`path` fast|vf2|pre|device,
`attr_path`, `t_ms`, `diagnostics`, and the schema-3 counters `attr_total attr_preserved ref_total ref_preserved
ctx_total ctx_preserved tb_total tb_preserved expr_total expr_preserved attr_mismatches attr_precision
attr_recall`). `complete`, `complete_native` are set equal to `sound` and `verified = sound and not undecided and
exact_attr is not False`: **verify_file must overwrite** `complete*`, add its own soundness issues (UnknownName,
AliasConflict, ImpliedBulkUnresolved, HiddenVisibleMismatch, ...) and recompute `verified` with completeness, S==D
and lint.

Requests:
1. `Binding.interface(a, b)` (I2 §4.8, two netlists): please return `graph.interface_binding(a, b)` (or build the same
   thing): the anchoring is SYMMETRIC (`ref_names` = the union of both interfaces), which a one-sided `nets` map
   cannot express. `graph.equivalent(a, b, mode)` with `binding=None` already uses it.
2. `names.canon(name, dialect)` is still a stub; graph.py uses its own `graph.canon_name` (case-folded unless the
   dialect is case-sensitive, `spice.numbers.CASE_SENSITIVE`). Please make `names.canon` give identical keys (or
   delegate), so the verifier and the reader never disagree on a name.
3. `test_I2_final_r3b.py` group E (`::test_orbit_is_reported_and_the_convention_score_is_its_minimum`,
   `::test_undecided_is_never_verified`, `::test_fast_path_and_anchored_vf2_agree_under_random_relabelings`) is green
   on the engine side (see `tests/round3/test_VERG_engine.py` D: fast path == VF2 under random relabelings incl. the
   swapped-label case, orbit 2 on ISLAND, timeout 0 + force_path 'vf2' -> undecided); it needs `verify_file` to pass
   `force_path`, `timeout_s` and `orbit_cap` through and `evaluate` (WP-K) to report `orbit_size`.
4. `baselines/annotate.py` (`_try_label`, `fair_render`) calls `graph.equivalent(..., 'nobulk')`. Called from
   `n2s.baselines.annotate` this keeps the round-2 anonymous semantics (`graph.LEGACY_CALLERS`, profile 'r2'
   bit-identity). When you switch annotate to `verify_file` (I2 §4.9), tell VER-G to drop `n2s.baselines.annotate`
   from `LEGACY_CALLERS`; until then do not rely on the bare 'strict' / 'nobulk' modes there for round-3 semantics
   (use 'attr' / 'attr_nobulk' / 'bound' / 'bound_nobulk', which are never routed to round 2).
5. Unbound drawings (no instance names): `graph.unbound_equivalent(ref, drawn, mode, attrs=False, binding=b)` is
   I2's `exact_bound_nets_only` (anonymous devices, anchored nets, VF2 only); `attrs=True` gives I1's
   `exact_attr_unbound`.
