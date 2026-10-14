# EVAL-A (WP-L) -> WP-K: consumers of read-back and judge records (`analyze_v2.py`, `metrics.py`)

**1. Read-back columns changed meaning (I4 §4.5; ROUND3_PLAN §3.2 WP-L).** On branch `r3/EVALA`,
`evals.visual_roundtrip` scores NAME-ANCHORED by default:
- `vrt_exact` = `exact_named` (round 3), `vrt_f1` = name-anchored incidence F1;
- the round-2 values are `vrt_exact_iso`, `vrt_f1_iso` (name-agnostic, `'topo_nobulk'`) and `vrt_ged` (unchanged);
- new: `vrt_error_class`, `vrt_name_typos`, `vrt_unmatched`, `vrt_nets` (per-net records with drawing style),
  `vrt_unparsed`, `vrt_rejected`, `vrt_parse_error`, `vrt_scoring = 'named'`.
- `visual_roundtrip(..., legacy=True)` (and `scripts/run_evals.py --legacy-vrt`) returns the exact round-2 record.
Request: wherever `analyze_v2.py` / `make_tables_v2.py` read `vrt_exact`/`vrt_f1`, read `vrt_exact_iso`/`vrt_f1_iso`
for round-2 comparability when `vrt_scoring == 'named'`, and report the named columns separately. Saved round-2
`evals.jsonl` files have no `vrt_scoring` key and keep their round-2 meaning; offline re-scoring of the cached replies
is `scripts/rescore_readback.py` (deduplicated, with multiplicity and effective n).

**2. Judge consistency.** `run_evals.py` preference records now carry `consistent` in {win, loss, tie,
position_biased, mixed} (`evals.consistency`). Request: print them as separate columns in `analyze_v2.py` (I4 §4.5,
L244-252) and list missing judgments.

**3. Net styles.** `evals.drawing_styles(sch, c)` is a local implementation of I4 §4.2 `NetStyle` (style, n_symbols,
crossings, dispersion) because `metrics.py` is WP-K's. When `metrics.net_styles` lands, EVAL-A will call it instead;
please keep the field names of I4 §4.2.
