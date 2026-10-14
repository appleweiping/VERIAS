# VER-G -> WP-J (`agent.py`), WP-L (`evals.py`), WP-D (`extract.py`, `drawio.py`)

The graph engine (`src/n2s/graph.py`, branch `r3/VERG`) changed the meaning of `graph.equivalent(a, b, 'strict')`
to the round-3 contract (I2 §4.8: devices bound by instance name, interface names anchored, attributes, relations,
oriented passives, cards). To keep profile 'r2' bit-identical, calls from the round-2 modules that still use the
bare modes are routed to the round-2 anonymous check: `graph.LEGACY_CALLERS` = {`n2s.pipeline`, `n2s.agent`,
`n2s.baselines.annotate`, `n2s.evals`, the round-2 scripts run as `__main__` / `run_bench` / `rescore` /
`analyze_v2`}. The explicit modes 'topo', 'topo_nobulk', 'bound', 'bound_nobulk', 'attr', 'attr_nobulk' and the
functions `topo_match`, `topo_equivalent`, `correspond`, `verify` are never routed.

**WP-J (`agent.py`).** The ladder (`agent.py:218, 225`) and `score` keep `equivalent(c, ext, 'strict')` = round 2
under `EngineConfig.gate == 'r2'`. For `gate == 'cert'` use `binding.verify_file` (or `graph.verify`); never rely on
the bare 'strict' mode inside `agent.py` for round-3 semantics. When agent.py no longer needs round-2 semantics from
the bare mode, ask VER-G to drop `n2s.agent` from `LEGACY_CALLERS`.

**WP-L (`evals.py`).** `visual_roundtrip` (`evals.py:39-41`) calls `equivalent(c, rc, 'nobulk')`; I2 §4.9 asks for the
explicit `'topo_nobulk'` (the published read-back metric keeps its meaning; WL-pruned, identical verdicts). Please
switch to `'topo_nobulk'` and then ask VER-G to drop `n2s.evals` from `LEGACY_CALLERS`.

**WP-D (`extract.py`).** For the attribute level of `graph.verify`, the extracted circuit must carry what the file
stores: `Device.name` = visible instance name (line 1), `model`, `params` / `params_raw` (from `n2s_p_<k>`),
`pin_params`, `refs` (`n2s_ref_*`), `dialect`, and the directives-box cards in `Circuit.params` / `.models` /
`.directives` (parsed by the WP-A front end). `graph.equivalent(c, ext, 'strict')` compares attributes only when BOTH
circuits carry some, so the round-2 extraction (params `{'inst': id}`, model '') is compared at the bound level
(this keeps `test_I1_contract_r3.py::test_GUARD_drawio_resave_still_verifies` green); `graph.verify` is stricter
(a reference with values against an extraction without them gives `exact_attr = False`).
