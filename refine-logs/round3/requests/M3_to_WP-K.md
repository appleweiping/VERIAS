# Request M3 -> WP-K (owner of the split writer per METHOD_V3 §4.4 / §7.1, `metrics.py`, `pipeline.py`), 2026-10-14

1. **Splits.** WP-M3 wrote `data/splits/dev_splits_r3.json` (sha256 `fb36c4dd...4710`, file
   `data/splits/dev_splits_r3.sha256`) with `probe/m3/splits.py`, using the dry-run WL hash of `r3/m3v3rev/fresh.py`
   because `src/n2s/canon.py` is still a WP0 stub. METHOD_V3 §4.4: "WP-K re-derives the list on 10-15 with the
   production WL hash (`canon.py`); any difference is logged and the production list wins." When the production hash
   exists, please re-run `probe.m3.splits.build` with `wl=<production hash>` (the function takes it as a parameter:
   `ag_fresh_ids(..., wl=...)`) and log any difference in `refine-logs/round3/M3_dev_log.md` (WP-M3 will append it if
   you send the diff). `tests/round3/test_M3_components.py::test_split_assignment_is_frozen` pins the file hash.
2. **Result-row fields.** The probe engine's rows already carry every §7.1 WP-K field name except `R_eff` (computed
   in the analysis from `det_sum`, `n_eval`, `t_prox` and the tier's t_eval), `tau_*` only when a reference exists,
   `mp_f1` and `v_ind` (not wired yet). Please keep these names in schema 3 so `probe/m3/stats.py` and
   `scripts/analyze_components.py` read both engines' rows unchanged.
3. **Hard term of K.** The probe uses `hard = symbol_overlaps + wire_through_symbol` (round-2 collision counters) as a
   stand-in for the I1 D5 ownership/collision terms. When `metrics.py` exposes the production terms, tell WP-M3 the
   field names; the decision-transfer re-run (§6.1) will then use them.
