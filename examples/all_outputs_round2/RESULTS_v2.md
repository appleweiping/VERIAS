# Round-2 results (ALIGN core: 21 designs; duplicates removed: {'al_high_speed_comparator_charge_flow': 'al_high_speed_comparator', 'al_telescopic_ota_guard_ring': 'al_telescopic_ota'})

## T1 Main: exactness and readability (development benchmark; ALIGN core)

| method | Ex% AG | S(<=10) X | B | Lw | M(11-25) X | B | Lw | L(26-45) X | B | Lw | XL(>45) X | B | Lw | Ex% AL | AL X | B | Lw | AL X med |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Weave | 100 | 0.8 | 11 | 0.0 | 19.5 | 68 | 0.0 | 67.1 | 115 | 0.0 | 234.6 | 198 | 0.0 | 90 | 158.4 | 67 | 0.0 | 10 |
| ELK | 100 | 1.3 | 16 | 0.0 | 37.2 | 72 | 0.0 | 125.2 | 123 | 0.0 | 381.1 | 201 | 0.0 | 100 | 323.4 | 89 | 0.0 | 18 |
| LLM-direct | 4 | 0.2 | 6 | 0.0 | -- | -- | -- | -- | -- | -- | -- | -- | -- | 0 | -- | -- | -- | -- |
| EEschematic | 10 | 1.3 | 7 | 0.0 | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- |
| Rules | 100 | 0.3 | 9 | 0.3 | 7.6 | 49 | 0.7 | 17.8 | 90 | 0.4 | 52.6 | 181 | 0.5 | 100 | 9.5 | 53 | 4.0 | 4 |
| Rules-BoN | 100 | 0.3 | 9 | 0.3 | 5.6 | 45 | 0.7 | 13.4 | 77 | 0.4 | 45.5 | 171 | 0.2 | 100 | 8.5 | 51 | 4.0 | 3 |
| Rules-BoN+L | 100 | 0.3 | 9 | 0.4 | 6.0 | 45 | 1.2 | 12.4 | 74 | 4.7 | 44.2 | 169 | 3.1 | 100 | 7.4 | 48 | 6.4 | 2 |
| plan only (2 cand.) | 100 | 0.1 | 8 | 0.7 | 6.2 | 43 | 3.2 | 14.4 | 84 | 2.8 | -- | -- | -- | 100 | 5.8 | 38 | 14.6 | 2 |
| + critique (round 1) | 100 | 0.1 | 7 | 0.8 | 5.1 | 40 | 3.9 | 10.6 | 74 | 6.3 | -- | -- | -- | 100 | 4.8 | 36 | 14.9 | 1 |
| + full intent | 100 | 0.1 | 8 | 0.7 | 6.2 | 43 | 3.2 | 13.9 | 81 | 3.7 | -- | -- | -- | 100 | 5.0 | 34 | 15.8 | 2 |
| + roles | 100 | 0.1 | 9 | 0.6 | 4.9 | 44 | 3.2 | 11.7 | 77 | 5.7 | 42.2 | 152 | 8.4 | 100 | 4.9 | 36 | 14.7 | 2 |
| ANCHOR | 100 | 0.1 | 9 | 0.6 | 4.4 | 40 | 4.4 | 11.0 | 70 | 5.8 | 35.6 | 150 | 9.8 | 100 | 5.3 | 44 | 11.0 | 1 |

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
| Rules-BoN | 17/17 | 45.47 | 171.1 | 0.18 | 45.65 | 115.69 | 100 |
| Rules-BoN+L | 17/17 | 44.24 | 169.3 | 3.12 | 47.35 | 112.94 | 100 |
| + roles | 17/17 | 42.18 | 151.9 | 8.41 | 50.59 | 108.17 | 100 |
| ANCHOR | 17/17 | 35.65 | 149.9 | 9.82 | 45.47 | 99.22 | 100 |
- AG dev XL: Rules vs Rules-BoN crossings: n=17 52.65 vs 45.47 lower/higher 1/13 p=0.0056 p_holm=0.045 HL=7.50 [4.00, 11.00]
- AG dev XL: Rules vs Rules-BoN bends: n=17 181.18 vs 171.12 lower/higher 3/11 p=0.01 p_holm=0.06 HL=9.00 [4.00, 16.00]
- AG dev XL: Rules vs Rules-BoN sel_score: n=17 125.10 vs 115.69 lower/higher 1/13 p=0.011 p_holm=0.06 HL=10.74 [5.86, 15.12]
- AG dev XL: + roles vs Rules-BoN crossings: n=17 42.18 vs 45.47 lower/higher 9/7 p=0.44 p_holm=0.75 HL=-3.00 [-10.50, 4.00]
- AG dev XL: + roles vs Rules-BoN bends: n=17 151.94 vs 171.12 lower/higher 11/5 p=0.034 p_holm=0.1 HL=-18.50 [-34.00, -3.00]
- AG dev XL: + roles vs Rules-BoN sel_score: n=17 108.17 vs 115.69 lower/higher 9/7 p=0.38 p_holm=0.75 HL=-5.77 [-19.32, 5.86]
- AG dev XL: ANCHOR vs Rules-BoN crossings: n=17 35.65 vs 45.47 lower/higher 11/4 p=0.017 p_holm=0.068 HL=-9.50 [-16.00, -3.00]
- AG dev XL: ANCHOR vs Rules-BoN bends: n=17 149.88 vs 171.12 lower/higher 14/2 p=0.0013 p_holm=0.012 HL=-16.50 [-32.01, -9.50]
- AG dev XL: ANCHOR vs Rules-BoN sel_score: n=17 99.22 vs 115.69 lower/higher 13/3 p=0.0063 p_holm=0.045 HL=-16.22 [-26.86, -4.87]
- AG dev XL: Rules vs Rules-BoN+L crossings: n=17 52.65 vs 44.24 lower/higher 1/11 p=0.002 p_holm=0.014 HL=8.00 [2.50, 13.50]
- AG dev XL: Rules vs Rules-BoN+L bends: n=17 181.18 vs 169.29 lower/higher 2/11 p=0.021 p_holm=0.083 HL=9.00 [3.50, 20.00]
- AG dev XL: Rules vs Rules-BoN+L sel_score: n=17 125.10 vs 112.94 lower/higher 1/12 p=0.00049 p_holm=0.0044 HL=11.17 [5.44, 17.29]
- AG dev XL: + roles vs Rules-BoN+L crossings: n=17 42.18 vs 44.24 lower/higher 9/7 p=0.42 p_holm=0.81 HL=-3.50 [-9.50, 3.50]
- AG dev XL: + roles vs Rules-BoN+L bends: n=17 151.94 vs 169.29 lower/higher 11/5 p=0.046 p_holm=0.14 HL=-17.50 [-31.50, -3.50]
- AG dev XL: + roles vs Rules-BoN+L sel_score: n=17 108.17 vs 112.94 lower/higher 11/5 p=0.4 p_holm=0.81 HL=-5.11 [-14.95, 4.32]
- AG dev XL: ANCHOR vs Rules-BoN+L crossings: n=17 35.65 vs 44.24 lower/higher 12/3 p=0.015 p_holm=0.073 HL=-8.00 [-14.50, -2.50]
- AG dev XL: ANCHOR vs Rules-BoN+L bends: n=17 149.88 vs 169.29 lower/higher 14/1 p=0.0015 p_holm=0.012 HL=-15.00 [-27.50, -7.50]
- AG dev XL: ANCHOR vs Rules-BoN+L sel_score: n=17 99.22 vs 112.94 lower/higher 12/3 p=0.0054 p_holm=0.032 HL=-11.83 [-22.39, -4.24]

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
| + critique (round 1) | 90/90 | 4.87 | 38.0 | 5.03 | 9.90 | 22.76 | 100 |
| + roles | 90/90 | 5.37 | 37.9 | 5.04 | 10.41 | 22.75 | 100 |
| ANCHOR | 90/90 | 4.73 | 37.9 | 4.14 | 8.88 | 21.57 | 100 |
- AG held-out: Rules vs Rules-BoN crossings: n=90 7.44 vs 5.62 lower/higher 4/32 p=2.3e-06 p_holm=2.1e-05 HL=1.00 [0.00, 1.50]
- AG held-out: Rules vs Rules-BoN bends: n=90 46.57 vs 41.61 lower/higher 3/39 p=2.7e-07 p_holm=3e-06 HL=2.50 [0.50, 4.00]
- AG held-out: Rules vs Rules-BoN sel_score: n=90 25.46 vs 22.25 lower/higher 0/43 p=2.3e-13 p_holm=2.7e-12 HL=2.07 [0.60, 2.96]
- AG held-out: + critique (round 1) vs Rules-BoN crossings: n=90 4.87 vs 5.62 lower/higher 25/16 p=0.053 p_holm=0.21 HL=0.00 [-0.50, 0.00]
- AG held-out: + critique (round 1) vs Rules-BoN bends: n=90 38.03 vs 41.61 lower/higher 38/19 p=0.017 p_holm=0.1 HL=-1.50 [-2.50, 0.00]
- AG held-out: + critique (round 1) vs Rules-BoN sel_score: n=90 22.76 vs 22.25 lower/higher 28/31 p=0.16 p_holm=0.49 HL=0.00 [-0.03, 0.97]
- AG held-out: + roles vs Rules-BoN crossings: n=90 5.37 vs 5.62 lower/higher 23/19 p=0.52 p_holm=0.6 HL=0.00 [-0.50, 0.00]
- AG held-out: + roles vs Rules-BoN bends: n=90 37.87 vs 41.61 lower/higher 34/19 p=0.011 p_holm=0.075 HL=-1.00 [-3.00, 0.00]
- AG held-out: + roles vs Rules-BoN sel_score: n=90 22.75 vs 22.25 lower/higher 25/30 p=0.3 p_holm=0.6 HL=0.00 [0.00, 0.38]
- AG held-out: ANCHOR vs Rules-BoN crossings: n=90 4.73 vs 5.62 lower/higher 34/8 p=0.00017 p_holm=0.0013 HL=-0.50 [-1.00, 0.00]
- AG held-out: ANCHOR vs Rules-BoN bends: n=90 37.86 vs 41.61 lower/higher 45/12 p=2.1e-06 p_holm=2.1e-05 HL=-3.00 [-5.00, -1.50]
- AG held-out: ANCHOR vs Rules-BoN sel_score: n=90 21.57 vs 22.25 lower/higher 38/22 p=0.025 p_holm=0.12 HL=-0.19 [-1.00, 0.00]
- AG held-out: Rules vs Rules-BoN+L crossings: n=90 7.44 vs 5.60 lower/higher 2/33 p=1.6e-06 p_holm=1.6e-05 HL=0.50 [0.00, 2.00]
- AG held-out: Rules vs Rules-BoN+L bends: n=90 46.57 vs 41.13 lower/higher 4/41 p=1e-07 p_holm=1.1e-06 HL=3.00 [1.00, 5.00]
- AG held-out: Rules vs Rules-BoN+L sel_score: n=90 25.46 vs 22.42 lower/higher 1/44 p=1.7e-13 p_holm=2e-12 HL=1.84 [0.84, 2.83]
- AG held-out: + critique (round 1) vs Rules-BoN+L crossings: n=90 4.87 vs 5.60 lower/higher 27/20 p=0.09 p_holm=0.54 HL=0.00 [-0.50, 0.00]
- AG held-out: + critique (round 1) vs Rules-BoN+L bends: n=90 38.03 vs 41.13 lower/higher 32/27 p=0.15 p_holm=0.64 HL=0.00 [-2.50, 0.00]
- AG held-out: + critique (round 1) vs Rules-BoN+L sel_score: n=90 22.76 vs 22.42 lower/higher 29/33 p=0.23 p_holm=0.7 HL=0.00 [-0.14, 0.85]
- AG held-out: + roles vs Rules-BoN+L crossings: n=90 5.37 vs 5.60 lower/higher 21/22 p=0.83 p_holm=0.83 HL=0.00 [0.00, 0.00]
- AG held-out: + roles vs Rules-BoN+L bends: n=90 37.87 vs 41.13 lower/higher 32/25 p=0.13 p_holm=0.64 HL=-0.50 [-2.00, 0.00]
- AG held-out: + roles vs Rules-BoN+L sel_score: n=90 22.75 vs 22.42 lower/higher 27/31 p=0.34 p_holm=0.7 HL=0.00 [-0.01, 0.44]
- AG held-out: ANCHOR vs Rules-BoN+L crossings: n=90 4.73 vs 5.60 lower/higher 33/5 p=2.3e-05 p_holm=0.00018 HL=-0.50 [-1.00, 0.00]
- AG held-out: ANCHOR vs Rules-BoN+L bends: n=90 37.86 vs 41.13 lower/higher 42/12 p=1.2e-05 p_holm=0.00011 HL=-2.50 [-4.00, -1.00]
- AG held-out: ANCHOR vs Rules-BoN+L sel_score: n=90 21.57 vs 22.42 lower/higher 41/18 p=0.00036 p_holm=0.0025 HL=-0.48 [-1.07, -0.02]

### Circuits-LTSpice

| method | n exact | X | B | Lw | X+Lw | score | ports named % |
|---|---|---|---|---|---|---|---|
| Rules | 52/52 | 0.50 | 15.3 | 0.00 | 0.50 | 5.93 | 100 |
| Rules-BoN | 52/52 | 0.35 | 15.1 | 0.00 | 0.35 | 5.64 | 100 |
| Rules-BoN+L | 52/52 | 0.35 | 15.1 | 0.00 | 0.35 | 5.64 | 100 |
| + critique (round 1) | 52/52 | 0.19 | 12.9 | 0.65 | 0.85 | 5.24 | 100 |
| ANCHOR | 52/52 | 0.23 | 14.0 | 0.87 | 1.10 | 5.46 | 100 |
- Circuits-LTSpice: Rules vs Rules-BoN crossings: n=52 0.50 vs 0.35 lower/higher 0/6 p=0.031 p_holm=0.19 HL=0.00 [0.00, 0.00]
- Circuits-LTSpice: Rules vs Rules-BoN bends: n=52 15.35 vs 15.13 lower/higher 5/9 p=0.55 p_holm=0.55 HL=0.00 [0.00, 0.00]
- Circuits-LTSpice: Rules vs Rules-BoN sel_score: n=52 5.93 vs 5.64 lower/higher 0/14 p=0.00012 p_holm=0.00098 HL=0.00 [0.00, 0.18]
- Circuits-LTSpice: + critique (round 1) vs Rules-BoN crossings: n=52 0.19 vs 0.35 lower/higher 6/2 p=0.24 p_holm=0.49 HL=0.00 [0.00, 0.00]
- Circuits-LTSpice: + critique (round 1) vs Rules-BoN bends: n=52 12.87 vs 15.13 lower/higher 25/5 p=6e-05 p_holm=0.00054 HL=-2.00 [-2.50, -0.50]
- Circuits-LTSpice: + critique (round 1) vs Rules-BoN sel_score: n=52 5.24 vs 5.64 lower/higher 23/7 p=0.015 p_holm=0.1 HL=-0.23 [-0.54, 0.00]
- Circuits-LTSpice: ANCHOR vs Rules-BoN crossings: n=52 0.23 vs 0.35 lower/higher 5/1 p=0.16 p_holm=0.49 HL=0.00 [0.00, 0.00]
- Circuits-LTSpice: ANCHOR vs Rules-BoN bends: n=52 14.00 vs 15.13 lower/higher 8/2 p=0.049 p_holm=0.24 HL=0.00 [0.00, 0.00]
- Circuits-LTSpice: ANCHOR vs Rules-BoN sel_score: n=52 5.46 vs 5.64 lower/higher 7/4 p=0.12 p_holm=0.49 HL=0.00 [0.00, 0.00]
- Circuits-LTSpice: Rules vs Rules-BoN+L crossings: n=52 0.50 vs 0.35 lower/higher 0/6 p=0.031 p_holm=0.19 HL=0.00 [0.00, 0.00]
- Circuits-LTSpice: Rules vs Rules-BoN+L bends: n=52 15.35 vs 15.12 lower/higher 4/9 p=0.5 p_holm=0.5 HL=0.00 [0.00, 0.00]
- Circuits-LTSpice: Rules vs Rules-BoN+L sel_score: n=52 5.93 vs 5.64 lower/higher 0/13 p=0.00024 p_holm=0.002 HL=0.00 [0.00, 0.18]
- Circuits-LTSpice: + critique (round 1) vs Rules-BoN+L crossings: n=52 0.19 vs 0.35 lower/higher 6/2 p=0.24 p_holm=0.49 HL=0.00 [0.00, 0.00]
- Circuits-LTSpice: + critique (round 1) vs Rules-BoN+L bends: n=52 12.87 vs 15.12 lower/higher 25/5 p=6.8e-05 p_holm=0.00061 HL=-2.00 [-2.50, -0.50]
- Circuits-LTSpice: + critique (round 1) vs Rules-BoN+L sel_score: n=52 5.24 vs 5.64 lower/higher 23/7 p=0.015 p_holm=0.1 HL=-0.23 [-0.54, 0.00]
- Circuits-LTSpice: ANCHOR vs Rules-BoN+L crossings: n=52 0.23 vs 0.35 lower/higher 5/1 p=0.16 p_holm=0.49 HL=0.00 [0.00, 0.00]
- Circuits-LTSpice: ANCHOR vs Rules-BoN+L bends: n=52 14.00 vs 15.12 lower/higher 8/2 p=0.049 p_holm=0.24 HL=0.00 [0.00, 0.00]
- Circuits-LTSpice: ANCHOR vs Rules-BoN+L sel_score: n=52 5.46 vs 5.64 lower/higher 7/4 p=0.12 p_holm=0.49 HL=0.00 [0.00, 0.00]

## T3 vs prior tools (paired over circuits where both are exact)

- AG dev: ANCHOR vs Weave crossings: n=107 10.03 vs 61.79 lower/higher 84/1 p=1.3e-15 p_holm=2.6e-15 HL=-29.50 [-54.50, -20.50]
- AG dev: ANCHOR vs Weave bends: n=107 57.03 vs 85.74 lower/higher 90/17 p=1.8e-15 p_holm=2.6e-15 HL=-27.25 [-33.00, -22.00]
- AG dev: ANCHOR vs Weave wirelength_per_dev: n=107 314.88 vs 717.53 lower/higher 95/12 p=5.9e-18 p_holm=2.4e-17 HL=-406.52 [-461.52, -348.07]
- AG dev: ANCHOR vs ELK crossings: n=107 10.03 vs 106.45 lower/higher 90/1 p=1.3e-16 p_holm=3.9e-16 HL=-61.00 [-96.00, -42.00]
- AG dev: ANCHOR vs ELK bends: n=107 57.03 vs 91.07 lower/higher 103/3 p=1.2e-18 p_holm=6.1e-18 HL=-33.00 [-38.00, -28.50]
- AG dev: ANCHOR vs ELK wirelength_per_dev: n=107 314.88 vs 840.04 lower/higher 104/3 p=3.8e-19 p_holm=2.3e-18 HL=-486.61 [-564.70, -412.62]
- AG dev: Weave exact 107/107, crossings mean 61.79 median 25.0
- AG dev: ELK exact 107/107, crossings mean 106.45 median 51.0
- AG dev: ANCHOR exact 107/107, crossings mean 10.03 median 5.0
- ALIGN core: ANCHOR vs Weave crossings: n=19 2.89 vs 158.37 lower/higher 15/1 p=0.00053 p_holm=0.00053 HL=-13.75 [-33.00, -3.75]
- ALIGN core: ANCHOR vs Weave bends: n=19 28.00 vs 67.26 lower/higher 19/0 p=0.00013 p_holm=0.00039 HL=-21.00 [-74.00, -15.00]
- ALIGN core: ANCHOR vs Weave wirelength_per_dev: n=19 275.75 vs 986.40 lower/higher 19/0 p=3.8e-06 p_holm=1.9e-05 HL=-448.95 [-618.69, -314.21]
- ALIGN core: ANCHOR vs ELK crossings: n=21 5.33 vs 323.43 lower/higher 18/0 p=0.0002 p_holm=0.00039 HL=-31.50 [-74.50, -7.50]
- ALIGN core: ANCHOR vs ELK bends: n=21 44.10 vs 89.29 lower/higher 20/1 p=7.4e-05 p_holm=0.0003 HL=-28.00 [-55.51, -16.00]
- ALIGN core: ANCHOR vs ELK wirelength_per_dev: n=21 291.44 vs 1242.59 lower/higher 21/0 p=9.5e-07 p_holm=5.7e-06 HL=-439.05 [-674.00, -318.96]
- ALIGN core: Weave exact 19/21, crossings mean 158.37 median 10.0
- ALIGN core: ELK exact 21/21, crossings mean 323.43 median 18.0
- ALIGN core: ANCHOR exact 21/21, crossings mean 5.33 median 1.0
- AG held-out: ANCHOR vs Weave crossings: n=90 4.73 vs 29.06 lower/higher 66/5 p=1e-12 p_holm=1e-12 HL=-21.50 [-27.00, -15.50]
- AG held-out: ANCHOR vs Weave bends: n=90 37.86 vs 65.58 lower/higher 81/7 p=6.8e-15 p_holm=2e-14 HL=-27.00 [-32.00, -22.50]
- AG held-out: ANCHOR vs Weave wirelength_per_dev: n=90 268.58 vs 681.79 lower/higher 84/6 p=6e-16 p_holm=2.4e-15 HL=-420.04 [-473.81, -366.30]
- AG held-out: ANCHOR vs ELK crossings: n=90 4.73 vs 52.23 lower/higher 79/0 p=1.1e-14 p_holm=2.3e-14 HL=-42.00 [-51.00, -30.00]
- AG held-out: ANCHOR vs ELK bends: n=90 37.86 vs 72.47 lower/higher 90/0 p=1.7e-16 p_holm=1e-15 HL=-34.00 [-39.50, -29.00]
- AG held-out: ANCHOR vs ELK wirelength_per_dev: n=90 268.58 vs 734.43 lower/higher 89/1 p=1.9e-16 p_holm=1e-15 HL=-456.61 [-514.48, -399.45]
- AG held-out: Weave exact 90/90, crossings mean 29.06 median 20.0
- AG held-out: ELK exact 90/90, crossings mean 52.23 median 41.0
- AG held-out: ANCHOR exact 90/90, crossings mean 4.73 median 4.0
- Circuits-LTSpice: ANCHOR vs Weave crossings: n=52 0.23 vs 0.10 lower/higher 2/7 p=0.11 p_holm=0.11 HL=0.00 [0.00, 0.00]
- Circuits-LTSpice: ANCHOR vs Weave bends: n=52 14.00 vs 6.15 lower/higher 3/48 p=8.6e-08 p_holm=3.4e-07 HL=7.00 [6.00, 9.00]
- Circuits-LTSpice: ANCHOR vs Weave wirelength_per_dev: n=52 170.87 vs 83.57 lower/higher 5/47 p=1.2e-08 p_holm=7e-08 HL=91.25 [75.84, 108.33]
- Circuits-LTSpice: ANCHOR vs ELK crossings: n=52 0.23 vs 3.56 lower/higher 23/0 p=2.5e-05 p_holm=5e-05 HL=-1.00 [-2.00, -0.50]
- Circuits-LTSpice: ANCHOR vs ELK bends: n=52 14.00 vs 24.15 lower/higher 45/6 p=1.2e-08 p_holm=7e-08 HL=-7.00 [-10.50, -5.50]
- Circuits-LTSpice: ANCHOR vs ELK wirelength_per_dev: n=52 170.87 vs 249.97 lower/higher 45/7 p=7.4e-07 p_holm=2.2e-06 HL=-67.33 [-94.36, -52.50]
- Circuits-LTSpice: Weave exact 52/52, crossings mean 0.10 median 0.0
- Circuits-LTSpice: ELK exact 52/52, crossings mean 3.56 median 0.0
- Circuits-LTSpice: ANCHOR exact 52/52, crossings mean 0.23 median 0.0

## T4 Independent readability (A3_align)

| method | reader | n | exact read-back % | conn. F1 | GED sim |
|---|---|---|---|---|---|
| ANCHOR | claude-opus-5-5 | 18 | 6 | 0.274 | 56.9 |
| ANCHOR | gpt-6-astra | 18 | 17 | 0.368 | 64.0 |
| ELK | claude-opus-5-5 | 18 | 0 | 0.174 | 50.4 |
| ELK | gpt-6-astra | 18 | 0 | 0.244 | 55.2 |
| Rules-BoN | claude-opus-5-5 | 18 | 6 | 0.259 | 55.6 |
| Rules-BoN | gpt-6-astra | 18 | 28 | 0.442 | 68.2 |
| Rules-BoN+L | claude-opus-5-5 | 18 | 6 | 0.262 | 55.3 |
| Rules-BoN+L | gpt-6-astra | 18 | 28 | 0.419 | 66.7 |
| Weave | claude-opus-5-5 | 18 | 0 | 0.199 | 53.1 |
| Weave | gpt-6-astra | 18 | 6 | 0.270 | 55.3 |
- VRT claude-opus-5-5: ours vs Weave F1 n=18 0.274 vs 0.199 better/worse 9/6 p=0.23
- VRT claude-opus-5-5: ours vs ELK F1 n=18 0.274 vs 0.174 better/worse 12/4 p=0.058
- VRT claude-opus-5-5: ours vs Rules-BoN F1 n=18 0.274 vs 0.259 better/worse 5/4 p=0.3
- VRT claude-opus-5-5: ours vs Rules-BoN+L F1 n=18 0.274 vs 0.262 better/worse 5/3 p=0.31
- VRT gpt-6-astra: ours vs Weave F1 n=18 0.368 vs 0.270 better/worse 10/4 p=0.049
- VRT gpt-6-astra: ours vs ELK F1 n=18 0.368 vs 0.244 better/worse 11/4 p=0.048
- VRT gpt-6-astra: ours vs Rules-BoN F1 n=18 0.368 vs 0.442 better/worse 3/7 p=0.064
- VRT gpt-6-astra: ours vs Rules-BoN+L F1 n=18 0.368 vs 0.419 better/worse 5/4 p=0.73

| comparison | judge | n | win | tie | loss | win rate (ties 1/2) | sign test p (decisive) |
|---|---|---|---|---|---|---|---|
| agent_labels>elk | gpt-6-astra | 21 | 20 | 0 | 1 | 95.2% | 2.1e-05 |
| agent_labels>elk | grok-4.6 | 19 | 5 | 10 | 4 | 52.6% | 1 |
| agent_labels>rules_bon | gpt-6-astra | 21 | 6 | 12 | 3 | 57.1% | 0.51 |
| agent_labels>rules_bon | grok-4.6 | 19 | 4 | 12 | 3 | 52.6% | 1 |
| agent_labels>rules_bonl | gpt-6-astra | 21 | 7 | 11 | 3 | 59.5% | 0.34 |
| agent_labels>rules_bonl | grok-4.6 | 20 | 3 | 16 | 1 | 55.0% | 0.62 |
| agent_labels>weave | gpt-6-astra | 21 | 21 | 0 | 0 | 100.0% | 9.5e-07 |
| agent_labels>weave | grok-4.6 | 19 | 6 | 11 | 2 | 60.5% | 0.29 |

## T4 Independent readability (A3_test)

| method | reader | n | exact read-back % | conn. F1 | GED sim |
|---|---|---|---|---|---|
| ANCHOR | claude-opus-5-5 | 60 | 7 | 0.390 | 65.2 |
| ANCHOR | gpt-6-astra | 60 | 32 | 0.533 | 72.3 |
| ELK | claude-opus-5-5 | 60 | 3 | 0.336 | 60.4 |
| ELK | gpt-6-astra | 60 | 27 | 0.494 | 68.7 |
| Rules-BoN | claude-opus-5-5 | 60 | 3 | 0.368 | 64.2 |
| Rules-BoN | gpt-6-astra | 60 | 35 | 0.540 | 72.2 |
| Rules-BoN+L | claude-opus-5-5 | 60 | 5 | 0.384 | 65.0 |
| Rules-BoN+L | gpt-6-astra | 60 | 33 | 0.536 | 71.9 |
| Weave | claude-opus-5-5 | 60 | 0 | 0.369 | 63.7 |
| Weave | gpt-6-astra | 60 | 18 | 0.451 | 67.3 |
- VRT claude-opus-5-5: ours vs Weave F1 n=60 0.390 vs 0.369 better/worse 28/31 p=0.96
- VRT claude-opus-5-5: ours vs ELK F1 n=60 0.390 vs 0.336 better/worse 36/22 p=0.019
- VRT claude-opus-5-5: ours vs Rules-BoN F1 n=60 0.390 vs 0.368 better/worse 18/12 p=0.18
- VRT claude-opus-5-5: ours vs Rules-BoN+L F1 n=60 0.390 vs 0.384 better/worse 12/17 p=0.83
- VRT gpt-6-astra: ours vs Weave F1 n=60 0.533 vs 0.451 better/worse 34/17 p=0.013
- VRT gpt-6-astra: ours vs ELK F1 n=60 0.533 vs 0.494 better/worse 31/15 p=0.035
- VRT gpt-6-astra: ours vs Rules-BoN F1 n=60 0.533 vs 0.540 better/worse 12/13 p=0.85
- VRT gpt-6-astra: ours vs Rules-BoN+L F1 n=60 0.533 vs 0.536 better/worse 11/14 p=0.94

| comparison | judge | n | win | tie | loss | win rate (ties 1/2) | sign test p (decisive) |
|---|---|---|---|---|---|---|---|
| agent_labels>elk | gpt-6-astra | 90 | 87 | 2 | 1 | 97.8% | 5.8e-25 |
| agent_labels>elk | grok-4.6 | 86 | 16 | 62 | 8 | 54.7% | 0.15 |
| agent_labels>rules_bon | gpt-6-astra | 90 | 20 | 60 | 10 | 55.3% | 0.099 |
| agent_labels>rules_bon | grok-4.6 | 85 | 10 | 65 | 10 | 50.3% | 1 |
| agent_labels>rules_bonl | gpt-6-astra | 90 | 18 | 61 | 11 | 53.6% | 0.26 |
| agent_labels>rules_bonl | grok-4.6 | 85 | 9 | 67 | 9 | 50.6% | 1 |
| agent_labels>weave | gpt-6-astra | 90 | 88 | 1 | 1 | 98.3% | 2.9e-25 |
| agent_labels>weave | grok-4.6 | 85 | 30 | 47 | 8 | 62.9% | 0.00047 |

## T4 Independent readability (D3_lt)

| method | reader | n | exact read-back % | conn. F1 | GED sim |
|---|---|---|---|---|---|

| comparison | judge | n | win | tie | loss | win rate (ties 1/2) | sign test p (decisive) |
|---|---|---|---|---|---|---|---|
| human>agent_labels | gpt-6-astra | 52 | 41 | 10 | 1 | 88.5% | 2e-11 |
| human>agent_labels | grok-4.6 | 50 | 21 | 19 | 10 | 61.0% | 0.071 |
| human>elk | gpt-6-astra | 52 | 47 | 5 | 0 | 95.2% | 1.4e-14 |
| human>elk | grok-4.6 | 51 | 33 | 16 | 2 | 79.9% | 3.7e-08 |
| human>weave | gpt-6-astra | 52 | 49 | 3 | 0 | 97.1% | 3.6e-15 |
| human>weave | grok-4.6 | 49 | 31 | 16 | 2 | 79.6% | 1.3e-07 |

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
| + roles | XL(>45) | 1.0 | 1845 | 1429 | 19.7 | 100 | 393.2 | 954.3 | 9243.5 |
| ANCHOR | S(<=10) | 1.0 | 881 | 496 | 9.7 | 100 | 1.0 | 2.5 | 21.4 |
| ANCHOR | M(11-25) | 1.0 | 1201 | 1215 | 19.0 | 100 | 124.1 | 120.7 | 264.6 |
| ANCHOR | L(26-45) | 1.0 | 1442 | 1388 | 19.9 | 100 | 289.1 | 282.7 | 445.6 |
| ANCHOR | XL(>45) | 1.0 | 1845 | 1429 | 19.7 | 100 | 376.1 | 934.5 | 9254.4 |

## T5 Anonymized netlists (nets renamed n1.., captions kept)


### AG-dev anonymized

| method | n exact | X | B | Lw | conv | signal flow |
|---|---|---|---|---|---|---|
| Rules | 45/45 | 9.47 | 57.8 | 0.00 | 0.865 | 0.55 |
| Rules-BoN | 45/45 | 7.60 | 53.1 | 0.00 | 0.855 | 0.48 |
| ANCHOR (default label rule) | 45/45 | 7.84 | 54.3 | 0.00 | 0.858 | 0.55 |
| ANCHOR (declared-port labels) | 45/45 | 6.33 | 51.3 | 2.13 | 0.854 | 0.55 |
| ANCHOR, original names | 45/45 | 5.09 | 40.8 | 3.71 | 0.940 | 0.92 |
- AG-dev anonymized: ANCHOR (default) vs Rules-BoN crossings: n=45 7.844 vs 7.600 lower/higher 0/7 p=0.016 p_holm=0.031
- AG-dev anonymized: ANCHOR (default) vs Rules-BoN bends: n=45 54.311 vs 53.111 lower/higher 1/9 p=0.0039 p_holm=0.016
- AG-dev anonymized: ANCHOR (default) vs Rules-BoN conv_signal_flow: n=36 0.545 vs 0.476 lower/higher 1/4 p=nan p_holm=nan
- AG-dev anonymized: ANCHOR (declared) vs Rules-BoN crossings: n=45 6.333 vs 7.600 lower/higher 14/4 p=0.01 p_holm=0.031
- AG-dev anonymized: ANCHOR (declared) vs Rules-BoN bends: n=45 51.267 vs 53.111 lower/higher 12/7 p=0.23 p_holm=0.23
- AG-dev anonymized: ANCHOR (declared) vs Rules-BoN conv_signal_flow: n=36 0.545 vs 0.476 lower/higher 1/4 p=nan p_holm=nan
- AG-dev anonymized: ANCHOR (default) selected candidate: {'plan0': 45}
- AG-dev anonymized: ANCHOR (declared) selected candidate: {'plan0': 33, 'default': 12}

### AG-test anonymized

| method | n exact | X | B | Lw | conv | signal flow |
|---|---|---|---|---|---|---|
| Rules | 45/45 | 8.38 | 57.2 | 0.00 | 0.860 | 0.53 |
| Rules-BoN | 45/45 | 6.80 | 53.1 | 0.00 | 0.871 | 0.48 |
| ANCHOR (default label rule) | 45/45 | 6.67 | 52.8 | 0.00 | 0.862 | 0.42 |
| ANCHOR (declared-port labels) | 45/45 | 6.16 | 51.2 | 1.89 | 0.860 | 0.45 |
| ANCHOR, original names | 45/45 | 4.96 | 36.9 | 4.11 | 0.942 | 0.90 |
- AG-test anonymized: ANCHOR (default) vs Rules-BoN crossings: n=45 6.667 vs 6.800 lower/higher 2/3 p=nan p_holm=nan
- AG-test anonymized: ANCHOR (default) vs Rules-BoN bends: n=45 52.756 vs 53.133 lower/higher 2/5 p=0.89 p_holm=1
- AG-test anonymized: ANCHOR (default) vs Rules-BoN conv_signal_flow: n=31 0.419 vs 0.484 lower/higher 2/0 p=nan p_holm=nan
- AG-test anonymized: ANCHOR (declared) vs Rules-BoN crossings: n=45 6.156 vs 6.800 lower/higher 14/4 p=0.0078 p_holm=0.031
- AG-test anonymized: ANCHOR (declared) vs Rules-BoN bends: n=45 51.244 vs 53.133 lower/higher 16/4 p=0.017 p_holm=0.05
- AG-test anonymized: ANCHOR (declared) vs Rules-BoN conv_signal_flow: n=31 0.452 vs 0.484 lower/higher 4/3 p=1 p_holm=1
- AG-test anonymized: ANCHOR (default) selected candidate: {'plan0': 45}
- AG-test anonymized: ANCHOR (declared) selected candidate: {'plan0': 40, 'default': 5}

## T7 Circuits-LTSpice (human references)

| method | n exact | X | B | Lw | ref. agreement | ports named % |
|---|---|---|---|---|---|---|
| Human | 52/52 | 0.35 | 4.8 | 0.71 | 1.000 | 100 |
| Weave | 52/52 | 0.10 | 6.2 | 3.40 | 0.468 | 96 |
| ELK | 52/52 | 3.56 | 24.2 | 0.00 | 0.500 | 100 |
| Rules-BoN | 52/52 | 0.35 | 15.1 | 0.00 | 0.603 | 100 |
| Rules-BoN+L | 52/52 | 0.35 | 15.1 | 0.00 | 0.604 | 100 |
| + critique (round 1) | 52/52 | 0.19 | 12.9 | 0.65 | 0.603 | 100 |
| ANCHOR | 52/52 | 0.23 | 14.0 | 0.87 | 0.595 | 100 |
- LT: ANCHOR vs Weave crossings: n=52 0.231 vs 0.096 lower/higher 2/7 p=0.11 p_holm=0.34
- LT: ANCHOR vs Weave bends: n=52 14.000 vs 6.154 lower/higher 3/48 p=8.6e-08 p_holm=6.9e-07
- LT: ANCHOR vs Weave ref_agree: n=52 0.595 vs 0.468 lower/higher 22/29 p=0.0049 p_holm=0.029
- LT: ANCHOR vs ELK crossings: n=52 0.231 vs 3.558 lower/higher 23/0 p=2.5e-05 p_holm=0.00017
- LT: ANCHOR vs ELK bends: n=52 14.000 vs 24.154 lower/higher 45/6 p=1.2e-08 p_holm=1.1e-07
- LT: ANCHOR vs ELK ref_agree: n=52 0.595 vs 0.500 lower/higher 18/32 p=0.0054 p_holm=0.029
- LT: ANCHOR vs Rules-BoN crossings: n=52 0.231 vs 0.346 lower/higher 5/1 p=0.16 p_holm=0.34
- LT: ANCHOR vs Rules-BoN bends: n=52 14.000 vs 15.135 lower/higher 8/2 p=0.049 p_holm=0.2
- LT: ANCHOR vs Rules-BoN ref_agree: n=52 0.595 vs 0.603 lower/higher 6/3 p=0.2 p_holm=0.34

## T8 Ablations on the 45-circuit subset (paired vs the full configuration on the same circuits)

| variant | n | X | B | Lw | conv | dX vs full (lower/higher, p) | dB vs full | dconv vs full |
|---|---|---|---|---|---|---|---|---|
| Rules - nosym | 45 | 7.62 | 47.2 | 0.31 | 0.886 | -1.40 (14/6, p=0.033) | -3.64 (22/6, p=0.002) | -0.06 (20/4, p=0.00039) |
| Rules - norrr | 45 | 13.24 | 46.8 | 0.31 | 0.942 | 4.22 (0/27, p=5.5e-06) | -4.07 (25/3, p=1.1e-05) | 0.00 (0/1, p=nan) |
| Rules - noflip | 45 | 8.98 | 51.0 | 0.31 | 0.943 | -0.04 (4/3, p=0.64) | 0.20 (4/5, p=0.45) | 0.00 (0/2, p=nan) |
| Rules - noislands | 45 | 9.16 | 51.1 | 0.00 | 0.947 | 0.13 (2/4, p=0.5) | 0.31 (2/5, p=0.47) | 0.01 (0/5, p=nan) |
| ANCHOR - nosym | 45 | 5.09 | 38.7 | 3.24 | 0.904 | 0.00 (11/11, p=1) | -2.04 (16/7, p=0.0096) | -0.04 (16/5, p=0.0018) |
| ANCHOR - norrr | 45 | 7.49 | 39.4 | 3.93 | 0.939 | 2.40 (0/26, p=7.9e-06) | -1.38 (20/7, p=0.006) | -0.00 (3/1, p=nan) |
| ANCHOR - noflip | 45 | 5.13 | 40.9 | 3.76 | 0.937 | 0.04 (3/3, p=1) | 0.13 (5/4, p=0.85) | -0.00 (1/1, p=nan) |
| ANCHOR - noislands | 45 | 5.13 | 39.7 | 3.36 | 0.961 | 0.04 (8/11, p=0.75) | -1.09 (15/7, p=0.069) | 0.02 (5/19, p=0.0059) |
| ANCHOR - nocap | 45 | 5.76 | 40.5 | 3.62 | 0.943 | 0.67 (1/7, p=0.031) | -0.24 (7/4, p=0.46) | 0.00 (0/4, p=nan) |
| ANCHOR - nohint | 45 | 5.47 | 41.5 | 3.64 | 0.942 | 0.38 (5/5, p=0.38) | 0.78 (5/9, p=0.16) | 0.00 (2/5, p=0.69) |

## T9 LLM backbones (45-circuit subset; same configuration)

| backbone | n exact | X | B | Lw | LLM calls | tok in | tok out | LLM s | LLM intent selected % | direct exact % |
|---|---|---|---|---|---|---|---|---|---|---|
| claude-sonnet-5 | 45/45 | 5.09 | 40.8 | 3.71 | 1.0 | 1193 | 1018 | 16.5 | 67 | 4 |
| gpt-6-astra | 45/45 | 4.89 | 36.7 | 6.73 | 1.0 | 5682 | 2312 | 109.7 | 71 | 13 |
- gpt-6-astra vs Sonnet 5 crossings: n=45 4.89 vs 5.09 lower/higher 16/5 p=0.13
| claude-haiku-4-5-20251001 | 45/45 | 5.49 | 40.6 | 3.71 | 1.0 | 1193 | 974 | 7.5 | 64 | -- |
- claude-haiku-4-5-20251001 vs Sonnet 5 crossings: n=45 5.49 vs 5.09 lower/higher 3/5 p=0.27
| deepseek-chat | 45/45 | 4.82 | 36.2 | 6.58 | 1.0 | 1120 | 992 | 3.5 | 69 | -- |
- deepseek-chat vs Sonnet 5 crossings: n=45 4.82 vs 5.09 lower/higher 18/5 p=0.11

## T10 Independent repeats (disjoint seed/sample blocks 0, 1, 2)


### 45-circuit subset (n=45)

| block | Rules-BoN X | ANCHOR X | diff | ANCHOR lower/higher | p | Rules-BoN B | ANCHOR B |
|---|---|---|---|---|---|---|---|
| 0 | 6.76 | 5.09 | -1.67 | 20/4 | 0.0037 | 45.4 | 40.8 |
| 1 | 6.58 | 5.87 | -0.71 | 15/4 | 0.035 | 44.7 | 40.8 |
| 2 | 6.71 | 4.96 | -1.76 | 20/4 | 0.00086 | 45.4 | 40.8 |
- crossing difference across blocks: mean -1.38, sd 0.58

### ALIGN core (n=21)

| block | Rules-BoN X | ANCHOR X | diff | ANCHOR lower/higher | p | Rules-BoN B | ANCHOR B |
|---|---|---|---|---|---|---|---|
| 0 | 8.52 | 5.33 | -3.19 | 9/1 | 0.0098 | 50.7 | 44.1 |
| 1 | 8.81 | 4.57 | -4.24 | 10/1 | 0.0059 | 50.2 | 40.6 |
| 2 | 9.24 | 4.62 | -4.62 | 12/1 | 0.0068 | 50.9 | 42.5 |
- crossing difference across blocks: mean -4.02, sd 0.74

## T11 Isolated runtime (one job at a time, no PNG; seconds; LLM time includes replayed cache latency)

| method | tier | n | median total s | mean total s | max total s | median tool-only s |
|---|---|---|---|---|---|---|
| Weave | S(<=10) | 10 | 0.47 | 0.54 | 0.93 | 0.45 |
| Weave | M(11-25) | 10 | 1.54 | 1.83 | 3.15 | 1.02 |
| Weave | L(26-45) | 10 | 3.32 | 3.94 | 6.96 | 1.67 |
| ELK | S(<=10) | 10 | 0.41 | 0.43 | 0.55 | 0.39 |
| ELK | M(11-25) | 10 | 0.95 | 0.96 | 1.27 | 0.67 |
| ELK | L(26-45) | 10 | 1.46 | 1.67 | 3.03 | 0.78 |
| Rules | S(<=10) | 10 | 0.12 | 0.66 | 3.19 | -- |
| Rules | M(11-25) | 10 | 15.19 | 15.15 | 27.31 | -- |
| Rules | L(26-45) | 10 | 27.57 | 28.84 | 34.62 | -- |
| Rules-BoN | S(<=10) | 10 | 0.51 | 2.54 | 11.92 | -- |
| Rules-BoN | M(11-25) | 10 | 65.61 | 61.07 | 107.34 | -- |
| Rules-BoN | L(26-45) | 10 | 114.41 | 114.24 | 138.48 | -- |
| ANCHOR | S(<=10) | 10 | 9.70 | 11.24 | 22.79 | -- |
| ANCHOR | M(11-25) | 10 | 82.33 | 76.19 | 121.52 | -- |
| ANCHOR | L(26-45) | 10 | 130.58 | 132.11 | 159.06 | -- |