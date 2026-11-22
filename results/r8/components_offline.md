# Components on the merged engine, offline (90 pairs of runs/r8_offline/noctx/mirror_offline.jsonl)

| comparison | metric | n | mean | 95% CI | W/L | Wilcoxon p | non-inferior |
|---|---|---|---|---|---|---|---|
| A -> B (realisation: the draft's intent drawn by the engine) | DF-X v2 | 90 | +0.0111 | [+0.0044, +0.0186] | 39/16 | 0.00213 |  |
| A -> B (realisation: the draft's intent drawn by the engine) | pair_recall | 58 | +0.0000 | [+0.0000, +0.0000] | 0/0 | 1 |  |
| A -> B (realisation: the draft's intent drawn by the engine) | label_f1 | 75 | +0.0067 | [-0.0251, +0.0434] | 11/8 | 1 |  |
| A -> B (realisation: the draft's intent drawn by the engine) | crossings | 90 | +0.6000 | [+0.2667, +1.0333] | 25/5 | 0.000348 | NO |
| A -> B (realisation: the draft's intent drawn by the engine) | bends | 90 | +6.0444 | [+3.8778, +8.2000] | 72/16 | 5.6e-10 | NO |
| A -> B (realisation: the draft's intent drawn by the engine) | util | 90 | -0.0142 | [-0.0273, -0.0011] | 37/53 | 0.0189 | NO |
| B -> Bm (B': mirror post-pass) | DF-X v2 | 90 | +0.0068 | [+0.0027, +0.0118] | 23/10 | 0.00593 |  |
| B -> Bm (B': mirror post-pass) | pair_recall | 58 | +0.1082 | [+0.0630, +0.1575] | 24/2 | 4.55e-05 |  |
| B -> Bm (B': mirror post-pass) | label_f1 | 75 | -0.0167 | [-0.0343, -0.0029] | 2/9 | 0.042 |  |
| B -> Bm (B': mirror post-pass) | crossings | 90 | +0.2111 | [+0.0444, +0.4111] | 11/1 | 0.019 | yes |
| B -> Bm (B': mirror post-pass) | bends | 90 | +0.5889 | [-0.0556, +1.3333] | 15/9 | 0.132 | yes |
| B -> Bm (B': mirror post-pass) | util | 90 | -0.0061 | [-0.0119, -0.0015] | 9/21 | 0.00664 | yes |
| B -> B4 (R4: internal nets wired) | DF-X v2 | 90 | +0.0037 | [+0.0017, +0.0062] | 16/2 | 0.00159 |  |
| B -> B4 (R4: internal nets wired) | pair_recall | 58 | +0.0000 | [+0.0000, +0.0000] | 0/0 | 1 |  |
| B -> B4 (R4: internal nets wired) | label_f1 | 75 | +0.0349 | [+0.0161, +0.0556] | 16/2 | 0.00159 |  |
| B -> B4 (R4: internal nets wired) | crossings | 90 | +0.3889 | [+0.1111, +0.7444] | 11/1 | 0.00342 | NO |
| B -> B4 (R4: internal nets wired) | bends | 90 | +4.0667 | [+1.7444, +7.3444] | 20/0 | 8.76e-05 | NO |
| B -> B4 (R4: internal nets wired) | util | 90 | +0.0001 | [-0.0012, +0.0015] | 6/11 | 0.747 | yes |
| B -> Bm4 (B' + R4) | DF-X v2 | 90 | +0.0105 | [+0.0053, +0.0170] | 29/8 | 0.000452 |  |
| B -> Bm4 (B' + R4) | pair_recall | 58 | +0.1082 | [+0.0630, +0.1575] | 24/2 | 4.55e-05 |  |
| B -> Bm4 (B' + R4) | label_f1 | 75 | +0.0174 | [-0.0094, +0.0430] | 14/9 | 0.153 |  |
| B -> Bm4 (B' + R4) | crossings | 90 | +0.6889 | [+0.3222, +1.1444] | 20/1 | 0.000249 | NO |
| B -> Bm4 (B' + R4) | bends | 90 | +4.0778 | [+1.8000, +7.2556] | 24/7 | 0.000116 | NO |
| B -> Bm4 (B' + R4) | util | 90 | -0.0057 | [-0.0117, -0.0009] | 11/24 | 0.0275 | yes |
| Bm -> Bm4 (R4 on top of B') | DF-X v2 | 90 | +0.0037 | [+0.0017, +0.0061] | 16/2 | 0.00214 |  |
| Bm -> Bm4 (R4 on top of B') | pair_recall | 58 | +0.0000 | [+0.0000, +0.0000] | 0/0 | 1 |  |
| Bm -> Bm4 (R4 on top of B') | label_f1 | 75 | +0.0341 | [+0.0153, +0.0548] | 16/2 | 0.00214 |  |
| Bm -> Bm4 (R4 on top of B') | crossings | 90 | +0.4778 | [+0.2000, +0.8222] | 14/0 | 0.000912 | NO |
| Bm -> Bm4 (R4 on top of B') | bends | 90 | +3.4889 | [+1.4889, +6.5000] | 20/0 | 8.76e-05 | NO |
| Bm -> Bm4 (R4 on top of B') | util | 90 | +0.0004 | [-0.0009, +0.0018] | 8/8 | 0.821 | yes |
