# Human readability study (round 2) -- RETIRED in round 3

**Status (2026-10-14): retired by `refine-logs/ROUND3_DECISIONS.md` U2.** The human comprehension study is not run,
there is no OSF study, no recruitment and no study page, and the paper makes no human-comprehension claim. Reader
evidence in round 3 is the VLM task battery (T1 trace, T2 net membership, T3 signal path, T5 differential pair, T6
locate error; answers from `src/n2s/comprehension.py`), name-anchored read-back (`src/n2s/evals.py`,
`scripts/rescore_readback.py`) and VLM preference with explicit consistency classes. The tests of the human-study
instrument (`tests/round3/test_I4_human_study_instrument.py`, `test_I4_study_design_v2.py`, `test_I4_study_design_v3.py`)
are skip-marked "retired: ROUND3_DECISIONS U2"; their battery-relevant assertions moved to
`tests/round3/test_EVALA_vlm_battery.py`. The files below are kept only as the record of the round-2 instrument; nothing
here is sent to anyone.

## Round-2 instrument (historical record)

`study.html` (about 18 MB, self-contained, not in git) shows each rater 30 blinded pairs of drawings of the same
circuit: ANCHOR vs. Weave (10), ELK (5), Rules-BoN (10) and Rules-BoN+L (5). The circuits are held-out AnalogGenie
circuits (M and L tiers) and the 21 ALIGN core designs. The left/right order and pair order are randomized per rater.
`study_key.json` maps the pairs to methods. `scripts/analyze_human_study.py` (round 2) reports win/tie/loss with Wilson
intervals, Krippendorff's alpha and judge kappa for such responses; no responses were ever collected.
