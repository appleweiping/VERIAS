# Request DATA (WP-I) -> WP-K (`src/n2s/metrics.py`, `src/n2s/pipeline.py`, `scripts/run_bench.py`)

Branch `r3/DATA`. All items are additive; none changes `profile='r2'` output.

## 1. Re-export the designer metrics from `metrics.py` (plan §2.5 #20) — blocks 5 WP-I acceptance tests

Append to `src/n2s/metrics.py`:

```python
# designer agreement (WP-I, plan §2.5 #20): implemented in designer_metrics.py, re-exported here
from .designer_metrics import (grouping_ari, label_decisions, label_f1, mirror_pairs_from_pins,  # noqa: E402,F401
                               order_agreement, pin_coords, ref_agree_kappa, terminal_order_agreement)
```

Do **not** re-export `conventions` under that name: `designer_metrics.conventions(..., gt=None)` delegates to the
legacy `metrics.conventions` (or `metrics.conventions_r2` if you rename it). For `evaluate(..., gt=)` call
`designer_metrics.conventions(sch, c, gt=gt)`; it calls no generator component.

Verified in the DATA sandbox with exactly this shim (never committed by DATA): these turn green —
`test_I8_final_contract.py::test_reported_order_agreement_has_zero_expectation_under_own_slot_permutation[*]` (×2),
`::test_mirrored_pairs_are_defined_by_pin_geometry_not_flip_flags`, `::test_terminal_order_agreement_uses_pin_identity_only`,
`test_I8_revised_acceptance.py::test_order_agreement_metric_is_chance_corrected`
(log: pw-server `r3/wp/DATA/scratch/run_shim.sh`, "5 passed").

## 2. `scripts/run_bench.py: load_set` entries (I8 §4.12)

| name | body |
|---|---|
| `newsrc_locked` | `D.nsx_locked(<repo>/data/locked/nsx_v1/manifest.json)` (raises until the post-freeze draw; that is the protocol: `test_locked_new_source_test_set_is_available_and_hash_frozen` stays red until then) |
| `newsrc_dev` / `nsx_dev` | `D.nsx_dev()` (P0 now, + NSX-dev-B once `nsx_dev_b.json` exists) |
| `anon_raw` | `D.anon_set(per_tier, seed)` (now C-anon: no caption, typed rails, type-only device names) |
| `anon_test_raw` | the current `anon_test` body (it already calls `D.anonymize`, which is now C-anon) |
| `anon_keepdesc`, `anon_test_keepdesc` | round-2 continuity: `D.anon_set_r2(...)` and `D.anonymize_r2(it, 0)` over the same items |
| `align_hier` | ALIGN items with hierarchy through `D.make_condition(it, "hier")` (needs WP-A's flatten for a non-empty `Circuit.hierarchy`) |

Note: `anon` / `anon_test` now return C-anon items (required by `test_I8_benchmark_protocol.py`); the keys
`orig_circuit` and `rename` (orig net -> new net, `0` kept) keep their round-2 meaning, so the convention-scoring block
in `run_one` still works. Round-2 T5 numbers are reproduced with the `*_keepdesc` sets.

## 3. `--condition {raw,anon,desc,title,hier}`

`item = D.make_condition(item, args.condition, seed)` before `run_one`. The item keeps `id` (`_anon` suffix for anon),
adds `condition`, `top_ports` (list of `PortDecl`), `net_rename`, `dev_rename`, `dev_name_map` (generated name ->
original name: pass it as `name_map` to every `designer_metrics` call), `order_seed`, `orig_circuit`.
`C-title` puts the title in `item['title_line']` / `circuit.meta['prompt_title']` (WP-J renders it); the circuit name
is always `top`.

## 4. Result-row fields for designer agreement (METHOD_V3 §7.1 WP-K: `tau_x`, `tau_y`, `tau`, `mp_f1`)

`scripts/analyze_v3.py:agreement_row(sch, ref, c, gold_pairs, name_map)` returns them (plus own-slot null mean and
p-value, ARI rows/cols, terminal order and its default-orientation baseline, legacy `ref_agree` + chance + kappa);
call it when `item['ref_schematic']` is set. MP gold per item: `D.align_gold_pairs(item)` (ALIGN) or
`D.designer_pairs(item)` (LTspice, NSX accepted references).

## 5. Split ids for the MP-only exception (METHOD_V3 §4.4)

`analyze_v3.py gold` applies `sha256("m3-split|" + id)` to the **item id** (`al_<stem>`, `lt_<stem>`, P0 cell id
`c_<hash>`). If `data/dev_splits_r3.json` uses other ids (opaque `al007`...), tell DATA and the gold inventory follows.
