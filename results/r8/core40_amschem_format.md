# Core40 (B1) in AMSchem's Table II format, at r8-freeze

Our runs: every arm with Claude Opus 5.5 where a model is used, behind the common xschem gate; metrics computed on our drawing IR by n2s.amschem_metrics (invalid outputs score 0). Reported rows: quoted from AMSchem (arXiv:2611.12333v1, Table II; results/r8/amschem_reported.md), measured by its authors with other backbones and their own renderer and validator, so they are context, not a paired comparison. E / M / H = Easy (≤ 9 devices, 13) / Medium (10–19, 20) / Hard (≥ 20, 7).

| Method | Valid E | Valid M | Valid H | S_cross E | S_cross M | S_cross H | S_bend E | S_bend M | S_bend H | S_rel E | S_rel M | S_rel H | S_orient E | S_orient M | S_orient H |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ours (draft-realise-guard) | 100.0 | 100.0 | 100.0 | 0.3846 | 0.4000 | 0.2024 | 0.6045 | 0.5595 | 0.7077 | 0.7283 | 0.7482 | 0.8032 | 0.8497 | 0.7607 | 0.7971 |
| LLM-direct | 100.0 | 100.0 | 100.0 | 0.3846 | 0.5018 | 0.2633 | 0.6779 | 0.5590 | 0.6025 | 0.7799 | 0.7476 | 0.7535 | 0.8237 | 0.7664 | 0.7406 |
| AMSchem (re-implemented) | 92.3 | 100.0 | 85.7 | 0.3077 | 0.3438 | 0.3483 | 0.6412 | 0.5429 | 0.6779 | 0.6529 | 0.7174 | 0.6914 | 0.7629 | 0.6877 | 0.6886 |
| Direct-IR (re-implemented) | 100.0 | 65.0 | 71.4 | 0.3846 | 0.2500 | 0.1429 | 0.5935 | 0.2664 | 0.1111 | 0.7496 | 0.4721 | 0.4235 | 0.7893 | 0.4564 | 0.4821 |
| Direct-IR + Few-shot (re-implemented) | 61.5 | 30.0 | 57.1 | 0.2308 | 0.1000 | 0.1429 | 0.3852 | 0.1927 | 0.0068 | 0.4462 | 0.2411 | 0.2873 | 0.5184 | 0.2552 | 0.3828 |
| Weave (official CLI) | 61.5 | 85.0 | 28.6 | 0.3077 | 0.3124 | 0.1423 | 0.3137 | 0.2928 | 0.0934 | 0.2234 | 0.1946 | 0.0413 | 0.2802 | 0.3406 | 0.0733 |
| ELK | 100.0 | 80.0 | 85.7 | 0.3006 | 0.0802 | 0.0879 | 0.3377 | 0.2307 | 0.2024 | 0.3670 | 0.2270 | 0.2052 | 0.6002 | 0.5403 | 0.5473 |

Reported by AMSchem (their backbones):

| Backbone | Method | Valid E | Valid M | Valid H | S_cross E | S_cross M | S_cross H | S_bend E | S_bend M | S_bend H | S_rel E | S_rel M | S_rel H | S_orient E | S_orient M | S_orient H | MOS |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| – | Weave | 69.2 | 60.0 | 28.6 | 0.3333 | 0.3007 | 0.1905 | 0.2200 | 0.1248 | 0.0347 | 0.2374 | 0.1741 | 0.0611 | 0.3370 | 0.2237 | 0.0986 | 1.150 |
| gpt-5.5 | AMSchem | 92.3 | 95.0 | 42.9 | 0.4308 | 0.3732 | 0.1111 | 0.3721 | 0.3476 | 0.1911 | 0.6557 | 0.6112 | 0.3031 | 0.7496 | 0.6557 | 0.3070 | 3.075 |
| gemini-3.1-pro | AMSchem | 100.0 | 90.0 | 71.4 | 0.3654 | 0.4414 | 0.3616 | 0.6129 | 0.4658 | 0.2689 | 0.7162 | 0.6152 | 0.5000 | 0.8521 | 0.6582 | 0.5025 | 4.128 |
| claude-opus-4-8 | AMSchem | 76.9 | 30.0 | 14.3 | 0.2949 | 0.1268 | 0.0435 | 0.3586 | 0.1269 | 0.0476 | 0.4545 | 0.1723 | 0.0444 | 0.5825 | 0.2138 | 0.1143 | 3.432 |
