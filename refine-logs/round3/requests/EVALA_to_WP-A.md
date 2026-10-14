# EVAL-A (WP-L / WP-V) -> WP-A: parser options used by the read-back and the input audit

1. **Lenient read-back parse (I7 §4.2 call-site table, §4.13).** `evals.parse_reading` calls
   `parse_netlist(body, name='read', strict=False, title=False)` as soon as the signature has `strict` / `title`
   (detected with `inspect.signature`), else the round-2 call. Please keep those keyword names. `parse_reading` counts
   element statements that produced no device itself (`vrt_unparsed`, `vrt_rejected`); if the lenient mode exposes
   its own rejected-statement list (ledger), a stable attribute name (e.g. `Circuit.ledger.statements[*].disposition`)
   would let `parse_reading` report the parser's own reasons. `scripts/audit_inputs.py` already reads
   `getattr(c.ledger, 'statements')[*].disposition` when present.
2. **Flattened instance names.** `scripts/audit_inputs.py --ngspice` compares our flattened IR with ngspice's expanded
   listing by name (`x1.m1` in ngspice vs our flatten separator); it normalizes `.`/`_`. If WP-A changes the flatten
   separator to `/` (I7 §4.3 identity = path), nothing is needed from WP-A, EVAL-A will adapt the normalization.
