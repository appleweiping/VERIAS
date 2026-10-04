# Round-2 results (ALIGN core: 21 designs; duplicates removed: {'al_high_speed_comparator_charge_flow': 'al_high_speed_comparator', 'al_telescopic_ota_guard_ring': 'al_telescopic_ota'})

## T1 Main: exactness and readability (development benchmark; ALIGN core)

| method | Ex% AG | S(<=10) X | B | Lw | M(11-25) X | B | Lw | L(26-45) X | B | Lw | XL(>45) X | B | Lw | Ex% AL | AL X | B | Lw | AL X med |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Weave | 100 | 0.8 | 11 | 0.0 | 19.5 | 68 | 0.0 | 67.1 | 115 | 0.0 | 240.0 | 199 | 0.0 | 90 | 158.4 | 67 | 0.0 | 10 |
| ELK | 100 | 1.3 | 16 | 0.0 | 37.2 | 72 | 0.0 | 125.2 | 123 | 0.0 | 389.9 | 198 | 0.0 | 100 | 201.5 | 65 | 0.0 | 15 |
| LLM-direct | 4 | 0.2 | 6 | 0.0 | -- | -- | -- | -- | -- | -- | -- | -- | -- | 0 | -- | -- | -- | -- |
| EEschematic | 10 | 1.3 | 7 | 0.0 | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- |
| Rules | 100 | 0.3 | 9 | 0.3 | 7.6 | 49 | 0.7 | 17.8 | 90 | 0.4 | 52.6 | 181 | 0.5 | 100 | 9.5 | 53 | 4.0 | 4 |
| Rules-BoN | 100 | 0.3 | 9 | 0.3 | 5.6 | 45 | 0.7 | 13.4 | 77 | 0.4 | 45.1 | 168 | 0.2 | 100 | 8.5 | 51 | 4.0 | 3 |
| Rules-BoN+L | 100 | 0.3 | 9 | 0.4 | 6.0 | 45 | 1.2 | 12.4 | 74 | 4.7 | 44.4 | 166 | 2.6 | 100 | 7.4 | 48 | 6.4 | 2 |
| plan only (2 cand.) | 100 | 0.1 | 8 | 0.7 | 6.2 | 43 | 3.2 | 14.4 | 84 | 2.8 | -- | -- | -- | 100 | 5.8 | 38 | 14.6 | 2 |
| + critique (round 1) | 100 | 0.1 | 7 | 0.8 | 5.1 | 40 | 3.9 | 10.6 | 74 | 6.3 | -- | -- | -- | 100 | 4.8 | 36 | 14.9 | 1 |
| + full intent | 100 | 0.1 | 8 | 0.7 | 6.2 | 43 | 3.2 | 13.9 | 81 | 3.7 | -- | -- | -- | 100 | 5.0 | 34 | 15.8 | 2 |
| + roles | 100 | 0.1 | 9 | 0.6 | 4.9 | 44 | 3.2 | 11.7 | 77 | 5.7 | -- | -- | -- | 100 | 4.9 | 36 | 14.7 | 2 |
| ANCHOR | 100 | 0.1 | 9 | 0.6 | 4.4 | 40 | 4.4 | 11.0 | 70 | 5.8 | -- | -- | -- | 100 | 5.3 | 44 | 11.0 | 1 |

## T2 Matched budget and label controls (paired; Holm within each set x reference)


### AG dev S-L

| method | n exact | X | B | Lw | X+Lw | score | ports named % |
|---|---|---|---|---|---|---|---|
| Rules | 90/90 | 8.54 | 49.2 | 0.44 | 8.99 | 27.45 | 100 |
| Rules-BoN | 90/90 | 6.44 | 43.9 | 0.44 | 6.89 | 23.88 | 100 |
| Rules-BoN+L | 90/90 | 6.23 | 42.5 | 2.10 | 8.33 | 23.67 | 100 |
| plan only (2 cand.) | 90/90 | 6.90 | 45.0 | 2.21 | 9.11 | 25.54 | 100 |
| + critique (round 1) | 90/90 | 5.26 | 40.6 | 3.68 | 8.93 | 23.98 | 100 |
| + full intent | 90/90 | 6.74 | 44.1 | 2.52 | 9.27 | 25.36 | 100 |
| + roles | 90/90 | 5.60 | 43.3 | 3.17 | 8.77 | 23.79 | 100 |
| ANCHOR | 90/90 | 5.19 | 39.5 | 3.58 | 8.77 | 22.48 | 100 |
- AG dev S-L: Rules vs Rules-BoN crossings: n=90 8.54 vs 6.44 lower/higher 4/34 p=7.1e-07 p_holm=1.1e-05 HL=1.00 [0.00, 1.50]
- AG dev S-L: Rules vs Rules-BoN bends: n=90 49.24 vs 43.89 lower/higher 4/42 p=4.2e-08 p_holm=7.1e-07 HL=3.50 [1.00, 5.50]
- AG dev S-L: Rules vs Rules-BoN sel_score: n=90 27.45 vs 23.88 lower/higher 0/47 p=1.4e-14 p_holm=2.6e-13 HL=2.55 [0.91, 3.32]
- AG dev S-L: plan only (2 cand.) vs Rules-BoN crossings: n=90 6.90 vs 6.44 lower/higher 20/27 p=0.071 p_holm=0.5 HL=0.00 [0.00, 0.50]
- AG dev S-L: plan only (2 cand.) vs Rules-BoN bends: n=90 44.99 vs 43.89 lower/higher 26/31 p=0.24 p_holm=1 HL=0.00 [0.00, 2.50]
- AG dev S-L: plan only (2 cand.) vs Rules-BoN sel_score: n=90 25.54 vs 23.88 lower/higher 22/39 p=0.00085 p_holm=0.01 HL=0.90 [0.00, 2.14]
- AG dev S-L: + critique (round 1) vs Rules-BoN crossings: n=90 5.26 vs 6.44 lower/higher 36/15 p=0.00039 p_holm=0.005 HL=-0.50 [-1.00, 0.00]
- AG dev S-L: + critique (round 1) vs Rules-BoN bends: n=90 40.60 vs 43.89 lower/higher 45/21 p=0.0062 p_holm=0.058 HL=-2.50 [-4.50, -0.50]
- AG dev S-L: + critique (round 1) vs Rules-BoN sel_score: n=90 23.98 vs 23.88 lower/higher 38/31 p=0.7 p_holm=1 HL=0.00 [-0.25, 0.57]
- AG dev S-L: + full intent vs Rules-BoN crossings: n=90 6.74 vs 6.44 lower/higher 21/27 p=0.27 p_holm=1 HL=0.00 [0.00, 0.50]
- AG dev S-L: + full intent vs Rules-BoN bends: n=90 44.08 vs 43.89 lower/higher 27/32 p=0.45 p_holm=1 HL=0.00 [-0.50, 2.00]
- AG dev S-L: + full intent vs Rules-BoN sel_score: n=90 25.36 vs 23.88 lower/higher 24/38 p=0.0058 p_holm=0.058 HL=0.63 [0.00, 1.78]
- AG dev S-L: + roles vs Rules-BoN crossings: n=90 5.60 vs 6.44 lower/higher 32/14 p=0.012 p_holm=0.096 HL=-0.50 [-1.00, 0.00]
- AG dev S-L: + roles vs Rules-BoN bends: n=90 43.28 vs 43.89 lower/higher 27/26 p=0.56 p_holm=1 HL=0.00 [-1.50, 0.50]
- AG dev S-L: + roles vs Rules-BoN sel_score: n=90 23.79 vs 23.88 lower/higher 27/30 p=0.99 p_holm=1 HL=0.00 [-0.34, 0.34]
- AG dev S-L: ANCHOR vs Rules-BoN crossings: n=90 5.19 vs 6.44 lower/higher 37/8 p=7.9e-05 p_holm=0.0011 HL=-1.00 [-1.00, 0.00]
- AG dev S-L: ANCHOR vs Rules-BoN bends: n=90 39.49 vs 43.89 lower/higher 46/8 p=1.2e-06 p_holm=1.9e-05 HL=-3.50 [-5.50, -1.50]
- AG dev S-L: ANCHOR vs Rules-BoN sel_score: n=90 22.48 vs 23.88 lower/higher 41/19 p=0.0012 p_holm=0.013 HL=-0.61 [-1.44, -0.02]
- AG dev S-L: Rules vs Rules-BoN+L crossings: n=90 8.54 vs 6.23 lower/higher 2/37 p=9.7e-08 p_holm=1.5e-06 HL=1.00 [0.50, 2.00]
- AG dev S-L: Rules vs Rules-BoN+L bends: n=90 49.24 vs 42.54 lower/higher 5/42 p=2.3e-08 p_holm=4e-07 HL=5.00 [2.50, 8.50]
- AG dev S-L: Rules vs Rules-BoN+L sel_score: n=90 27.45 vs 23.67 lower/higher 0/47 p=1.4e-14 p_holm=2.6e-13 HL=2.69 [0.64, 3.92]
- AG dev S-L: plan only (2 cand.) vs Rules-BoN+L crossings: n=90 6.90 vs 6.23 lower/higher 18/32 p=0.0053 p_holm=0.048 HL=0.50 [0.00, 1.00]
- AG dev S-L: plan only (2 cand.) vs Rules-BoN+L bends: n=90 44.99 vs 42.54 lower/higher 24/35 p=0.032 p_holm=0.22 HL=1.00 [0.00, 4.00]
- AG dev S-L: plan only (2 cand.) vs Rules-BoN+L sel_score: n=90 25.54 vs 23.67 lower/higher 20/41 p=0.00025 p_holm=0.0035 HL=1.06 [0.13, 2.49]
- AG dev S-L: + critique (round 1) vs Rules-BoN+L crossings: n=90 5.26 vs 6.23 lower/higher 39/13 p=0.00066 p_holm=0.0079 HL=-0.50 [-1.00, 0.00]
- AG dev S-L: + critique (round 1) vs Rules-BoN+L bends: n=90 40.60 vs 42.54 lower/higher 37/28 p=0.2 p_holm=0.81 HL=-0.50 [-2.50, 0.00]
- AG dev S-L: + critique (round 1) vs Rules-BoN+L sel_score: n=90 23.98 vs 23.67 lower/higher 36/33 p=0.5 p_holm=1 HL=0.00 [-0.18, 0.60]
- AG dev S-L: + full intent vs Rules-BoN+L crossings: n=90 6.74 vs 6.23 lower/higher 21/31 p=0.051 p_holm=0.3 HL=0.00 [0.00, 1.00]
- AG dev S-L: + full intent vs Rules-BoN+L bends: n=90 44.08 vs 42.54 lower/higher 25/35 p=0.079 p_holm=0.39 HL=1.00 [0.00, 3.00]
- AG dev S-L: + full intent vs Rules-BoN+L sel_score: n=90 25.36 vs 23.67 lower/higher 21/41 p=0.00079 p_holm=0.0087 HL=0.80 [0.08, 2.29]
- AG dev S-L: + roles vs Rules-BoN+L crossings: n=90 5.60 vs 6.23 lower/higher 28/15 p=0.024 p_holm=0.19 HL=0.00 [-0.50, 0.00]
- AG dev S-L: + roles vs Rules-BoN+L bends: n=90 43.28 vs 42.54 lower/higher 23/29 p=0.3 p_holm=0.9 HL=0.00 [0.00, 2.00]
- AG dev S-L: + roles vs Rules-BoN+L sel_score: n=90 23.79 vs 23.67 lower/higher 24/31 p=0.57 p_holm=1 HL=0.00 [0.00, 0.41]
- AG dev S-L: ANCHOR vs Rules-BoN+L crossings: n=90 5.19 vs 6.23 lower/higher 35/9 p=0.00019 p_holm=0.0028 HL=-0.50 [-1.00, 0.00]
- AG dev S-L: ANCHOR vs Rules-BoN+L bends: n=90 39.49 vs 42.54 lower/higher 40/14 p=0.00026 p_holm=0.0035 HL=-2.00 [-3.50, -0.50]
- AG dev S-L: ANCHOR vs Rules-BoN+L sel_score: n=90 22.48 vs 23.67 lower/higher 38/20 p=0.0026 p_holm=0.026 HL=-0.42 [-1.13, 0.00]

### AG dev XL

| method | n exact | X | B | Lw | X+Lw | score | ports named % |
|---|---|---|---|---|---|---|---|
| Rules | 17/17 | 52.65 | 181.2 | 0.47 | 53.12 | 125.10 | 100 |
| Rules-BoN | 16/16 | 45.06 | 167.8 | 0.19 | 45.25 | 112.91 | 100 |
| Rules-BoN+L | 16/16 | 44.44 | 166.3 | 2.56 | 47.00 | 111.65 | 100 |
- AG dev XL: Rules vs Rules-BoN crossings: n=16 53.38 vs 45.06 lower/higher 0/13 p=0.00024 p_holm=0.00073 HL=8.00 [5.00, 11.50]
- AG dev XL: Rules vs Rules-BoN bends: n=16 178.62 vs 167.81 lower/higher 2/11 p=0.0068 p_holm=0.0068 HL=10.75 [5.00, 17.25]
- AG dev XL: Rules vs Rules-BoN sel_score: n=16 124.31 vs 112.91 lower/higher 0/13 p=0.00024 p_holm=0.00073 HL=11.44 [6.95, 15.57]
- AG dev XL: Rules vs Rules-BoN+L crossings: n=16 53.38 vs 44.44 lower/higher 1/11 p=0.002 p_holm=0.0039 HL=8.00 [3.00, 14.00]
- AG dev XL: Rules vs Rules-BoN+L bends: n=16 178.62 vs 166.31 lower/higher 2/10 p=0.026 p_holm=0.026 HL=10.25 [2.75, 21.50]
- AG dev XL: Rules vs Rules-BoN+L sel_score: n=16 124.31 vs 111.65 lower/higher 1/11 p=0.00098 p_holm=0.0029 HL=11.72 [6.11, 18.43]

### ALIGN core

| method | n exact | X | B | Lw | X+Lw | score | ports named % |
|---|---|---|---|---|---|---|---|
| Rules | 21/21 | 9.52 | 53.2 | 4.05 | 13.57 | 33.95 | 100 |
| Rules-BoN | 21/21 | 8.52 | 50.7 | 4.05 | 12.57 | 32.37 | 100 |
| Rules-BoN+L | 21/21 | 7.38 | 47.6 | 6.38 | 13.76 | 31.17 | 100 |
| plan only (2 cand.) | 21/21 | 5.81 | 38.1 | 14.57 | 20.38 | 28.92 | 100 |
| + critique (round 1) | 21/21 | 4.76 | 36.2 | 14.86 | 19.62 | 27.59 | 100 |
| + full intent | 21/21 | 5.05 | 34.3 | 15.76 | 20.81 | 27.54 | 100 |
| + roles | 21/21 | 4.86 | 36.1 | 14.67 | 19.52 | 27.22 | 100 |
| ANCHOR | 21/21 | 5.33 | 44.1 | 11.00 | 16.33 | 28.76 | 100 |
- ALIGN core: Rules vs Rules-BoN crossings: n=21 9.52 vs 8.52 lower/higher 0/7 p=0.016 p_holm=0.094 HL=0.50 [0.00, 2.00]
- ALIGN core: Rules vs Rules-BoN bends: n=21 53.19 vs 50.71 lower/higher 1/7 p=0.031 p_holm=0.12 HL=0.50 [0.00, 5.00]
- ALIGN core: Rules vs Rules-BoN sel_score: n=21 33.95 vs 32.37 lower/higher 0/9 p=0.0039 p_holm=0.047 HL=0.74 [0.00, 2.06]
- ALIGN core: plan only (2 cand.) vs Rules-BoN crossings: n=21 5.81 vs 8.52 lower/higher 7/1 p=0.062 p_holm=0.13 HL=-1.00 [-3.00, 0.00]
- ALIGN core: plan only (2 cand.) vs Rules-BoN bends: n=21 38.10 vs 50.71 lower/higher 10/2 p=0.0068 p_holm=0.075 HL=-4.00 [-11.50, 0.00]
- ALIGN core: plan only (2 cand.) vs Rules-BoN sel_score: n=21 28.92 vs 32.37 lower/higher 10/4 p=0.042 p_holm=0.13 HL=-1.45 [-3.78, 0.00]
- ALIGN core: + critique (round 1) vs Rules-BoN crossings: n=21 4.76 vs 8.52 lower/higher 10/0 p=0.002 p_holm=0.027 HL=-1.50 [-5.50, 0.00]
- ALIGN core: + critique (round 1) vs Rules-BoN bends: n=21 36.24 vs 50.71 lower/higher 12/1 p=0.00049 p_holm=0.0088 HL=-6.50 [-13.00, -2.00]
- ALIGN core: + critique (round 1) vs Rules-BoN sel_score: n=21 27.59 vs 32.37 lower/higher 12/3 p=0.0015 p_holm=0.023 HL=-2.29 [-5.39, -0.60]
- ALIGN core: + full intent vs Rules-BoN crossings: n=21 5.05 vs 8.52 lower/higher 8/0 p=0.0078 p_holm=0.078 HL=-1.50 [-4.50, 0.00]
- ALIGN core: + full intent vs Rules-BoN bends: n=21 34.33 vs 50.71 lower/higher 11/1 p=0.00098 p_holm=0.016 HL=-6.00 [-20.50, 0.00]
- ALIGN core: + full intent vs Rules-BoN sel_score: n=21 27.54 vs 32.37 lower/higher 11/3 p=0.0031 p_holm=0.04 HL=-2.28 [-4.72, 0.00]
- ALIGN core: + roles vs Rules-BoN crossings: n=21 4.86 vs 8.52 lower/higher 8/0 p=0.0078 p_holm=0.078 HL=-1.00 [-1.50, 0.00]
- ALIGN core: + roles vs Rules-BoN bends: n=21 36.10 vs 50.71 lower/higher 8/3 p=0.018 p_holm=0.094 HL=-3.50 [-32.01, 0.00]
- ALIGN core: + roles vs Rules-BoN sel_score: n=21 27.22 vs 32.37 lower/higher 8/4 p=0.042 p_holm=0.13 HL=-0.65 [-3.01, 0.00]
- ALIGN core: ANCHOR vs Rules-BoN crossings: n=21 5.33 vs 8.52 lower/higher 9/1 p=0.0098 p_holm=0.078 HL=-0.50 [-3.50, 0.00]
- ALIGN core: ANCHOR vs Rules-BoN bends: n=21 44.10 vs 50.71 lower/higher 12/0 p=0.00049 p_holm=0.0088 HL=-4.00 [-10.00, -1.00]
- ALIGN core: ANCHOR vs Rules-BoN sel_score: n=21 28.76 vs 32.37 lower/higher 10/4 p=0.013 p_holm=0.094 HL=-0.75 [-3.27, 0.00]
- ALIGN core: Rules vs Rules-BoN+L crossings: n=21 9.52 vs 7.38 lower/higher 0/9 p=0.0039 p_holm=0.066 HL=1.00 [0.00, 3.00]
- ALIGN core: Rules vs Rules-BoN+L bends: n=21 53.19 vs 47.57 lower/higher 1/9 p=0.0059 p_holm=0.094 HL=3.50 [0.00, 9.50]
- ALIGN core: Rules vs Rules-BoN+L sel_score: n=21 33.95 vs 31.17 lower/higher 0/11 p=0.00098 p_holm=0.018 HL=1.31 [0.01, 2.97]
- ALIGN core: plan only (2 cand.) vs Rules-BoN+L crossings: n=21 5.81 vs 7.38 lower/higher 7/3 p=0.31 p_holm=1 HL=0.00 [-1.50, 0.00]
- ALIGN core: plan only (2 cand.) vs Rules-BoN+L bends: n=21 38.10 vs 47.57 lower/higher 9/5 p=0.22 p_holm=1 HL=-2.50 [-11.00, 0.50]
- ALIGN core: plan only (2 cand.) vs Rules-BoN+L sel_score: n=21 28.92 vs 31.17 lower/higher 10/6 p=0.1 p_holm=1 HL=-0.84 [-3.08, 0.01]
- ALIGN core: + critique (round 1) vs Rules-BoN+L crossings: n=21 4.76 vs 7.38 lower/higher 10/2 p=0.042 p_holm=0.59 HL=-1.00 [-2.00, 0.00]
- ALIGN core: + critique (round 1) vs Rules-BoN+L bends: n=21 36.24 vs 47.57 lower/higher 10/5 p=0.099 p_holm=1 HL=-3.50 [-11.50, 0.00]
- ALIGN core: + critique (round 1) vs Rules-BoN+L sel_score: n=21 27.59 vs 31.17 lower/higher 11/6 p=0.035 p_holm=0.52 HL=-1.42 [-3.68, 0.00]
- ALIGN core: + full intent vs Rules-BoN+L crossings: n=21 5.05 vs 7.38 lower/higher 7/3 p=0.26 p_holm=1 HL=-0.50 [-1.50, 0.00]
- ALIGN core: + full intent vs Rules-BoN+L bends: n=21 34.33 vs 47.57 lower/higher 10/4 p=0.055 p_holm=0.72 HL=-3.50 [-11.50, 0.00]
- ALIGN core: + full intent vs Rules-BoN+L sel_score: n=21 27.54 vs 31.17 lower/higher 10/6 p=0.093 p_holm=1 HL=-1.03 [-3.13, 0.01]
- ALIGN core: + roles vs Rules-BoN+L crossings: n=21 4.86 vs 7.38 lower/higher 6/3 p=0.2 p_holm=1 HL=0.00 [-1.50, 0.00]
- ALIGN core: + roles vs Rules-BoN+L bends: n=21 36.10 vs 47.57 lower/higher 7/6 p=0.28 p_holm=1 HL=-1.50 [-17.00, 1.50]
- ALIGN core: + roles vs Rules-BoN+L sel_score: n=21 27.22 vs 31.17 lower/higher 7/7 p=0.22 p_holm=1 HL=-0.61 [-2.92, 0.41]
- ALIGN core: ANCHOR vs Rules-BoN+L crossings: n=21 5.33 vs 7.38 lower/higher 6/2 p=0.25 p_holm=1 HL=0.00 [-1.01, 0.00]
- ALIGN core: ANCHOR vs Rules-BoN+L bends: n=21 44.10 vs 47.57 lower/higher 9/2 p=0.084 p_holm=1 HL=-2.00 [-5.50, 0.00]
- ALIGN core: ANCHOR vs Rules-BoN+L sel_score: n=21 28.76 vs 31.17 lower/higher 8/5 p=0.094 p_holm=1 HL=-0.47 [-2.28, 0.01]

### AG held-out

| method | n exact | X | B | Lw | X+Lw | score | ports named % |
|---|---|---|---|---|---|---|---|
| Rules | 90/90 | 7.44 | 46.6 | 0.54 | 7.99 | 25.46 | 100 |
| Rules-BoN | 90/90 | 5.62 | 41.6 | 0.54 | 6.17 | 22.25 | 100 |
| Rules-BoN+L | 90/90 | 5.60 | 41.1 | 1.58 | 7.18 | 22.42 | 100 |
- AG held-out: Rules vs Rules-BoN crossings: n=90 7.44 vs 5.62 lower/higher 4/32 p=2.3e-06 p_holm=2.3e-06 HL=1.00 [0.00, 1.50]
- AG held-out: Rules vs Rules-BoN bends: n=90 46.57 vs 41.61 lower/higher 3/39 p=2.7e-07 p_holm=5.4e-07 HL=2.50 [0.50, 4.00]
- AG held-out: Rules vs Rules-BoN sel_score: n=90 25.46 vs 22.25 lower/higher 0/43 p=2.3e-13 p_holm=6.8e-13 HL=2.07 [0.60, 2.96]
- AG held-out: Rules vs Rules-BoN+L crossings: n=90 7.44 vs 5.60 lower/higher 2/33 p=1.6e-06 p_holm=1.6e-06 HL=0.50 [0.00, 2.00]
- AG held-out: Rules vs Rules-BoN+L bends: n=90 46.57 vs 41.13 lower/higher 4/41 p=1e-07 p_holm=2.1e-07 HL=3.00 [1.00, 5.00]
- AG held-out: Rules vs Rules-BoN+L sel_score: n=90 25.46 vs 22.42 lower/higher 1/44 p=1.7e-13 p_holm=5.1e-13 HL=1.84 [0.84, 2.83]

### Circuits-LTSpice

| method | n exact | X | B | Lw | X+Lw | score | ports named % |
|---|---|---|---|---|---|---|---|
| Rules | 52/52 | 0.50 | 15.3 | 0.00 | 0.50 | 5.93 | 100 |
| Rules-BoN | 52/52 | 0.35 | 15.1 | 0.00 | 0.35 | 5.64 | 100 |
| Rules-BoN+L | 52/52 | 0.35 | 15.1 | 0.00 | 0.35 | 5.64 | 100 |
- Circuits-LTSpice: Rules vs Rules-BoN crossings: n=52 0.50 vs 0.35 lower/higher 0/6 p=0.031 p_holm=0.062 HL=0.00 [0.00, 0.00]
- Circuits-LTSpice: Rules vs Rules-BoN bends: n=52 15.35 vs 15.13 lower/higher 5/9 p=0.55 p_holm=0.55 HL=0.00 [0.00, 0.00]
- Circuits-LTSpice: Rules vs Rules-BoN sel_score: n=52 5.93 vs 5.64 lower/higher 0/14 p=0.00012 p_holm=0.00037 HL=0.00 [0.00, 0.18]
- Circuits-LTSpice: Rules vs Rules-BoN+L crossings: n=52 0.50 vs 0.35 lower/higher 0/6 p=0.031 p_holm=0.062 HL=0.00 [0.00, 0.00]
- Circuits-LTSpice: Rules vs Rules-BoN+L bends: n=52 15.35 vs 15.12 lower/higher 4/9 p=0.5 p_holm=0.5 HL=0.00 [0.00, 0.00]
- Circuits-LTSpice: Rules vs Rules-BoN+L sel_score: n=52 5.93 vs 5.64 lower/higher 0/13 p=0.00024 p_holm=0.00073 HL=0.00 [0.00, 0.18]

## T3 vs prior tools (paired over circuits where both are exact)

- AG dev: ANCHOR vs Weave crossings: n=90 5.19 vs 29.14 lower/higher 67/1 p=8.6e-13 p_holm=8.6e-13 HL=-17.50 [-23.50, -11.50]
- AG dev: ANCHOR vs Weave bends: n=90 39.49 vs 64.48 lower/higher 75/15 p=1.7e-13 p_holm=3.4e-13 HL=-24.00 [-28.50, -19.00]
- AG dev: ANCHOR vs Weave wirelength_per_dev: n=90 281.04 vs 631.86 lower/higher 78/12 p=6.6e-15 p_holm=2.6e-14 HL=-349.74 [-410.98, -295.00]
- AG dev: ANCHOR vs ELK crossings: n=90 5.19 vs 54.58 lower/higher 73/1 p=8.7e-14 p_holm=2.6e-13 HL=-36.00 [-51.00, -26.50]
- AG dev: ANCHOR vs ELK bends: n=90 39.49 vs 70.38 lower/higher 87/2 p=3.4e-16 p_holm=1.7e-15 HL=-30.00 [-35.00, -25.50]
- AG dev: ANCHOR vs ELK wirelength_per_dev: n=90 281.04 vs 704.28 lower/higher 87/3 p=2.6e-16 p_holm=1.6e-15 HL=-390.08 [-454.82, -331.35]
- AG dev: Weave exact 106/106, crossings mean 60.97 median 25.0
- AG dev: ELK exact 106/106, crossings mean 105.19 median 50.5
- AG dev: ANCHOR exact 90/90, crossings mean 5.19 median 4.0
- ALIGN core: ANCHOR vs Weave crossings: n=19 2.89 vs 158.37 lower/higher 15/1 p=0.00053 p_holm=0.00058 HL=-13.75 [-33.00, -3.75]
- ALIGN core: ANCHOR vs Weave bends: n=19 28.00 vs 67.26 lower/higher 19/0 p=0.00013 p_holm=0.00044 HL=-21.00 [-74.00, -15.00]
- ALIGN core: ANCHOR vs Weave wirelength_per_dev: n=19 275.75 vs 986.40 lower/higher 19/0 p=3.8e-06 p_holm=1.9e-05 HL=-448.95 [-618.69, -314.21]
- ALIGN core: ANCHOR vs ELK crossings: n=20 4.05 vs 201.50 lower/higher 17/0 p=0.00029 p_holm=0.00058 HL=-22.75 [-65.00, -6.00]
- ALIGN core: ANCHOR vs ELK bends: n=20 32.05 vs 65.15 lower/higher 19/1 p=0.00011 p_holm=0.00044 HL=-24.25 [-41.50, -15.00]
- ALIGN core: ANCHOR vs ELK wirelength_per_dev: n=20 288.32 vs 1151.01 lower/higher 20/0 p=1.9e-06 p_holm=1.1e-05 HL=-422.61 [-602.01, -305.09]
- ALIGN core: Weave exact 19/21, crossings mean 158.37 median 10.0
- ALIGN core: ELK exact 20/20, crossings mean 201.50 median 15.0
- ALIGN core: ANCHOR exact 21/21, crossings mean 5.33 median 1.0
- AG held-out: Weave exact 90/90, crossings mean 29.06 median 20.0
- AG held-out: ELK exact 90/90, crossings mean 52.23 median 41.0
- Circuits-LTSpice: Weave exact 52/52, crossings mean 0.10 median 0.0
- Circuits-LTSpice: ELK exact 52/52, crossings mean 3.56 median 0.0

## T6 Cost (LLM time includes calls replayed from the response cache) and wall time

| method | tier | LLM calls | tok in | tok out | LLM s | cached % | wall median s | wall mean s | wall max s |
|---|---|---|---|---|---|---|---|---|---|
| LLM-direct | S(<=10) | 1.0 | 1275 | 806 | 11.1 | 100 | 0.1 | 0.2 | 0.9 |
| LLM-direct | M(11-25) | 1.0 | 1467 | 2324 | 26.8 | 100 | 0.6 | 0.7 | 1.9 |
| LLM-direct | L(26-45) | 1.0 | 1621 | 3344 | 36.9 | 100 | 1.1 | 1.2 | 2.4 |
| LLM-direct | XL(>45) | 1.0 | 1975 | 4466 | 46.7 | 100 | 1.5 | 1.6 | 3.5 |
| plan only (2 cand.) | S(<=10) | 1.0 | 881 | 496 | 9.7 | 100 | 0.7 | 1.9 | 13.1 |
| plan only (2 cand.) | M(11-25) | 1.0 | 1201 | 1215 | 19.0 | 100 | 58.4 | 56.0 | 143.9 |
| plan only (2 cand.) | L(26-45) | 1.0 | 1442 | 1388 | 19.9 | 100 | 159.2 | 159.0 | 345.7 |
| + critique (round 1) | S(<=10) | 3.0 | 4753 | 1485 | 26.7 | 57 | 13.5 | 14.2 | 37.8 |
| + critique (round 1) | M(11-25) | 3.0 | 8461 | 3626 | 51.6 | 42 | 127.1 | 136.0 | 304.6 |
| + critique (round 1) | L(26-45) | 3.0 | 9152 | 4698 | 68.0 | 39 | 306.1 | 334.5 | 912.8 |
| + full intent | S(<=10) | 1.0 | 881 | 496 | 9.7 | 100 | 1.2 | 3.7 | 28.6 |
| + full intent | M(11-25) | 1.0 | 1201 | 1215 | 19.0 | 100 | 88.2 | 103.6 | 310.7 |
| + full intent | L(26-45) | 1.0 | 1442 | 1388 | 19.9 | 100 | 311.9 | 297.4 | 711.9 |
| + roles | S(<=10) | 1.0 | 881 | 496 | 9.7 | 100 | 0.9 | 2.0 | 11.7 |
| + roles | M(11-25) | 1.0 | 1201 | 1215 | 19.0 | 100 | 163.3 | 124.9 | 288.5 |
| + roles | L(26-45) | 1.0 | 1442 | 1388 | 19.9 | 100 | 320.7 | 318.5 | 1007.8 |
| ANCHOR | S(<=10) | 1.0 | 881 | 496 | 9.7 | 100 | 1.0 | 2.5 | 21.4 |
| ANCHOR | M(11-25) | 1.0 | 1201 | 1215 | 19.0 | 100 | 124.1 | 120.7 | 264.6 |
| ANCHOR | L(26-45) | 1.0 | 1442 | 1388 | 19.9 | 100 | 289.1 | 282.7 | 445.6 |