# EVAL-A (WP-V) -> WP-C: certificate entry point used by the E3 / V3 harness

`scripts/mutation_verify.py` judges every mutant with the r3 certificate as

```python
from n2s import binding
binding.verify_file(ref, drawio_text).verified      # bool
```

(`NotImplementedError` is recorded as `not_implemented`; any other exception as a reject with its message.)
Request: keep `verify_file(ref, file_or_sch, policy=None)` accepting the draw.io TEXT (as the stub signature says) and
returning a `Verdict` with a boolean `verified`; if the levels of ROUND3_PLAN §2.4 are exposed on the Verdict
(`exact_bound`, an `electrical` level with parallel merging), please name them so the harness can report the declared
m=2-vs-two-devices semantics of `refine-logs/round3/I5_E3_operators.md` §0 (bound: S, electrical: B) per level.
