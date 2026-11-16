# Human readability study (round 2)

`study.html` (about 18 MB, self-contained, not in git) shows each rater 30 blinded pairs of drawings of the same
circuit: ANCHOR vs. Weave (10), ELK (5), Rules-BoN (10) and Rules-BoN+L (5). The circuits are held-out AnalogGenie
circuits (M and L tiers) and the 21 ALIGN core designs. The left/right order and pair order are randomized per rater.

## Running it
1. Send `study.html` to **at least 5 people with analog design experience**. Do **not** send `study_key.json`.
2. Each rater opens the file in a browser, enters an alias and their experience level, rates 30 pairs (10-15 min) and
   clicks "Download answers". Nothing is uploaded anywhere.
3. Put the returned `study_<alias>.json` files into `human_study/responses/`.
4. Analyze (from the repo root):

```
python scripts/analyze_human_study.py --key human_study/study_key.json --responses human_study/responses --evals ../runs/A3_test/evals.jsonl,../runs/A3_align/evals.jsonl
```

This reports ANCHOR's win/tie/loss per comparison with Wilson 95% intervals, Krippendorff's alpha across raters, and
Cohen's kappa between each VLM judge and the human majority. Regenerate the page with
`python scripts/make_human_study.py --out <path>/study.html` (on the server, from the dev dir).
