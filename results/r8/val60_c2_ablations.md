# Ablations of the method on val60 at C2 (1b8a23e4; all replays of the same cached drafts)

Each block: the ablation (b) against the method llm_draft (a), paired over the 60 val pairs (scripts/r8/paired_records.py). The DF-X family test with Holm is in results/r8/val60_c2.md.

## draft_only vs llm_draft (method) (60 common pairs)

- a: `runs/r8_c2_1b8a23e4_val/val/llm_draft.jsonl` (60 records, code ['1b8a23e4f5c7'])
- b: `runs/r8_c2_1b8a23e4_val/val/draft_only.jsonl` (60 records, code ['1b8a23e4f5c7'])
- deliverable: a 60/60, b 60/60

| metric | n | a | b | b − a | 95% CI | b > a / ties / b < a | Wilcoxon p | margin |
|---|---|---|---|---|---|---|---|---|
| DF_X | 60 | 0.6518 | 0.6488 | -0.0030 | [-0.0111, 0.0052] | 7 / 43 / 10 | 0.4307 |  |
| port_side | 60 | 0.7867 | 0.7684 | -0.0183 | [-0.0503, 0.0128] | 3 / 51 / 6 | 0.2734 |  |
| crossings | 60 | 0.2333 | 0.3333 | 0.1000 | [0.0000, 0.2333] | 3 / 57 / 0 | – | upper +0.5 met |
| bends | 60 | 10.1500 | 11.9833 | 1.8333 | [0.3333, 3.7000] | 13 / 37 / 10 | 0.0997 | upper +2.0 NOT met |
| util | 60 | 0.1848 | 0.1823 | -0.0026 | [-0.0165, 0.0089] | 15 / 36 / 9 | 0.6634 | lower -0.02 met |
| S_cross | 60 | 0.5279 | 0.5612 | 0.0333 | [0.0000, 0.0778] | 3 / 57 / 0 | – |  |
| S_bend | 60 | 0.5784 | 0.5658 | -0.0126 | [-0.0586, 0.0251] | 12 / 37 / 11 | 1.0000 |  |
| S_rel | 60 | 0.6722 | 0.6871 | 0.0149 | [0.0028, 0.0288] | 16 / 39 / 5 | 0.0261 |  |
| S_orient | 60 | 0.6523 | 0.6753 | 0.0231 | [0.0040, 0.0458] | 7 / 50 / 3 | 0.0488 |  |


## llm_draft-nosel vs llm_draft (method) (60 common pairs)

- a: `runs/r8_c2_1b8a23e4_val/val/llm_draft.jsonl` (60 records, code ['1b8a23e4f5c7'])
- b: `runs/r8_c2_1b8a23e4_val/val/llm_draft-nosel.jsonl` (60 records, code ['1b8a23e4f5c7'])
- deliverable: a 60/60, b 60/60

| metric | n | a | b | b − a | 95% CI | b > a / ties / b < a | Wilcoxon p | margin |
|---|---|---|---|---|---|---|---|---|
| DF_X | 60 | 0.6518 | 0.6586 | 0.0068 | [0.0004, 0.0143] | 17 / 35 / 8 | 0.0561 |  |
| port_side | 60 | 0.7867 | 0.8112 | 0.0245 | [0.0030, 0.0499] | 7 / 51 / 2 | 0.0312 |  |
| crossings | 60 | 0.2333 | 0.6833 | 0.4500 | [0.1667, 0.8500] | 14 / 44 / 2 | 0.0026 | upper +0.5 NOT met |
| bends | 60 | 10.1500 | 17.8667 | 7.7167 | [4.4833, 11.6833] | 33 / 24 / 3 | 0.0000 | upper +2.0 NOT met |
| util | 60 | 0.1848 | 0.1667 | -0.0181 | [-0.0301, -0.0076] | 9 / 24 / 27 | 0.0028 | lower -0.02 NOT met |
| S_cross | 60 | 0.5279 | 0.4844 | -0.0434 | [-0.1329, 0.0419] | 8 / 45 / 7 | 0.3899 |  |
| S_bend | 60 | 0.5784 | 0.5419 | -0.0365 | [-0.1082, 0.0391] | 16 / 24 / 20 | 0.3458 |  |
| S_rel | 60 | 0.6722 | 0.6586 | -0.0136 | [-0.0308, 0.0014] | 13 / 29 / 18 | 0.1525 |  |
| S_orient | 60 | 0.6523 | 0.6360 | -0.0163 | [-0.0375, 0.0052] | 4 / 47 / 9 | 0.0913 |  |


## llm_draft-nomirror vs llm_draft (method) (60 common pairs)

- a: `runs/r8_c2_1b8a23e4_val/val/llm_draft.jsonl` (60 records, code ['1b8a23e4f5c7'])
- b: `runs/r8_c2_1b8a23e4_val/val/llm_draft-nomirror.jsonl` (60 records, code ['1b8a23e4f5c7'])
- deliverable: a 60/60, b 60/60

| metric | n | a | b | b − a | 95% CI | b > a / ties / b < a | Wilcoxon p | margin |
|---|---|---|---|---|---|---|---|---|
| DF_X | 60 | 0.6518 | 0.6491 | -0.0027 | [-0.0067, 0.0006] | 3 / 52 / 5 | 0.1953 |  |
| port_side | 60 | 0.7867 | 0.7846 | -0.0021 | [-0.0063, 0.0000] | 0 / 59 / 1 | – |  |
| crossings | 60 | 0.2333 | 0.2500 | 0.0167 | [0.0000, 0.0500] | 1 / 59 / 0 | – | upper +0.5 met |
| bends | 60 | 10.1500 | 10.7667 | 0.6167 | [0.0500, 1.4333] | 5 / 54 / 1 | 0.0625 | upper +2.0 met |
| util | 60 | 0.1848 | 0.1848 | -0.0000 | [-0.0054, 0.0045] | 5 / 51 / 4 | 1.0000 | lower -0.02 met |
| S_cross | 60 | 0.5279 | 0.5306 | 0.0028 | [0.0000, 0.0083] | 1 / 59 / 0 | – |  |
| S_bend | 60 | 0.5784 | 0.5705 | -0.0079 | [-0.0307, 0.0113] | 2 / 54 / 4 | 0.5625 |  |
| S_rel | 60 | 0.6722 | 0.6694 | -0.0029 | [-0.0072, 0.0004] | 2 / 52 / 6 | 0.1484 |  |
| S_orient | 60 | 0.6523 | 0.6653 | 0.0130 | [-0.0015, 0.0320] | 5 / 52 / 3 | 0.2500 |  |


## llm_draft-lpfirst vs llm_draft (method) (60 common pairs)

- a: `runs/r8_c2_1b8a23e4_val/val/llm_draft.jsonl` (60 records, code ['1b8a23e4f5c7'])
- b: `runs/r8_c2_1b8a23e4_val/val/llm_draft-lpfirst.jsonl` (60 records, code ['1b8a23e4f5c7'])
- deliverable: a 60/60, b 60/60

| metric | n | a | b | b − a | 95% CI | b > a / ties / b < a | Wilcoxon p | margin |
|---|---|---|---|---|---|---|---|---|
| DF_X | 60 | 0.6518 | 0.6507 | -0.0012 | [-0.0041, 0.0007] | 2 / 56 / 2 | – |  |
| port_side | 60 | 0.7867 | 0.7826 | -0.0042 | [-0.0125, 0.0000] | 0 / 59 / 1 | – |  |
| crossings | 60 | 0.2333 | 0.2667 | 0.0333 | [0.0000, 0.1000] | 1 / 59 / 0 | – | upper +0.5 met |
| bends | 60 | 10.1500 | 11.1000 | 0.9500 | [0.1500, 2.0167] | 4 / 56 / 0 | – | upper +2.0 NOT met |
| util | 60 | 0.1848 | 0.1868 | 0.0020 | [0.0001, 0.0056] | 4 / 56 / 0 | – | lower -0.02 met |
| S_cross | 60 | 0.5279 | 0.5334 | 0.0056 | [0.0000, 0.0167] | 1 / 59 / 0 | – |  |
| S_bend | 60 | 0.5784 | 0.5846 | 0.0062 | [-0.0037, 0.0235] | 2 / 56 / 2 | – |  |
| S_rel | 60 | 0.6722 | 0.6735 | 0.0013 | [-0.0002, 0.0037] | 2 / 56 / 2 | – |  |
| S_orient | 60 | 0.6523 | 0.6518 | -0.0005 | [-0.0014, 0.0000] | 0 / 59 / 1 | – |  |


## llm_draft-learnsel vs llm_draft (method) (60 common pairs)

- a: `runs/r8_c2_1b8a23e4_val/val/llm_draft.jsonl` (60 records, code ['1b8a23e4f5c7'])
- b: `runs/r8_c2_1b8a23e4_val/val/llm_draft-learnsel.jsonl` (60 records, code ['1b8a23e4f5c7'])
- deliverable: a 60/60, b 60/60

| metric | n | a | b | b − a | 95% CI | b > a / ties / b < a | Wilcoxon p | margin |
|---|---|---|---|---|---|---|---|---|
| DF_X | 60 | 0.6518 | 0.6540 | 0.0021 | [-0.0048, 0.0100] | 8 / 42 / 10 | 0.6951 |  |
| port_side | 60 | 0.7867 | 0.7751 | -0.0117 | [-0.0444, 0.0167] | 3 / 53 / 4 | 0.5625 |  |
| crossings | 60 | 0.2333 | 0.3667 | 0.1333 | [0.0333, 0.2500] | 6 / 54 / 0 | 0.0312 | upper +0.5 met |
| bends | 60 | 10.1500 | 13.4833 | 3.3333 | [1.5167, 5.3333] | 18 / 36 / 6 | 0.0011 | upper +2.0 NOT met |
| util | 60 | 0.1848 | 0.1654 | -0.0195 | [-0.0324, -0.0080] | 7 / 36 / 17 | 0.0039 | lower -0.02 NOT met |
| S_cross | 60 | 0.5279 | 0.5765 | 0.0486 | [0.0111, 0.0944] | 6 / 54 / 0 | 0.0312 |  |
| S_bend | 60 | 0.5784 | 0.5756 | -0.0028 | [-0.0518, 0.0480] | 14 / 36 / 10 | 0.8996 |  |
| S_rel | 60 | 0.6722 | 0.6696 | -0.0026 | [-0.0119, 0.0076] | 10 / 40 / 10 | 0.5217 |  |
| S_orient | 60 | 0.6523 | 0.6573 | 0.0051 | [-0.0088, 0.0212] | 5 / 52 / 3 | 0.7422 |  |


