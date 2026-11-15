# Paired comparisons (warnings_common; exact on both; tie band 0.5)

| A vs B | what | exact A/B (of n) | n | mean A | mean B | diff [95% CI] | W/T/L | warnings A/B | crossings A/B |
|---|---|---|---|---|---|---|---|---|---|
| plan_loop vs plan | the review loop (feedback on the saved drawing) over the first plan | 96/96 (96) | 96 | 2.1875 | 2.7604 | -0.5729 [-0.8542, -0.3333] | 27/69/0 | 1.74/2.531 | 1.969/2.198 |
| plan_loop vs plan_bo4 | feedback vs the same number of independent model samples | 96/96 (96) | 96 | 2.1875 | 2.4062 | -0.2188 [-0.4792, +0.0104] | 16/75/5 | 1.74/1.76 | 1.969/1.875 |
| plan_loop_ex vs plan_loop | exemplars, review loop | 96/96 (96) | 96 | 2.3021 | 2.1875 | +0.1146 [-0.2292, +0.4271] | 10/74/12 | 1.781/1.74 | 2.042/1.969 |
| plan_loop vs plan_loop_noimg | the picture of the saved drawing | 96/96 (96) | 96 | 2.1875 | 2.1042 | +0.0833 [-0.1354, +0.375] | 7/81/8 | 1.74/1.76 | 1.969/2.031 |
| plan_loop vs plan_loop_norules | the house rules | 96/96 (96) | 96 | 2.1875 | 2.9896 | -0.8021 [-1.4271, -0.2396] | 27/66/3 | 1.74/2.562 | 1.969/2.021 |
| plan_loop vs plan_loop_nobrief | the analysis brief | 96/95 (96) | 95 | 1.8 | 2.7895 | -0.9895 [-2, -0.2316] | 17/70/8 | 1.347/2.253 | 1.832/2.653 |
| plan_loop vs plan_loop_housesel | structure-preserving delivery vs house score | 96/96 (96) | 96 | 2.1875 | 2.0938 | +0.0938 [-0.0104, +0.2292] | 1/92/3 | 1.74/1.708 | 1.969/1.917 |
| plan_loop vs plan_loop_last | delivery rule vs the last version | 96/96 (96) | 96 | 2.1875 | 2.0833 | +0.1042 [-0.0833, +0.3229] | 2/91/3 | 1.74/1.677 | 1.969/2.24 |
| plan vs rules | the model's floor plan vs the rule-based search | 96/96 (96) | 96 | 2.7604 | 3.9792 | -1.2188 [-2.1771, -0.3854] | 37/36/23 | 2.531/3.979 | 2.198/3.885 |
| plan_loop vs rules | ours vs the rule-based engine | 96/96 (96) | 96 | 2.1875 | 3.9792 | -1.7917 [-2.7604, -0.9583] | 48/36/12 | 1.74/3.979 | 1.969/3.885 |
| plan_loop vs direct_loop | ours vs the model drawing every wire itself (with loop) | 96/61 (96) | 61 | 2.1311 | 3.7869 | -1.6557 [-3.8361, -0.377] | 18/37/6 | 1.721/3.787 | 1.902/1.902 |
| direct_loop vs direct | the loop for the direct-drawing baseline | 61/60 (96) | 58 | 2.2931 | 5.7586 | -3.4655 [-5.7931, -1.7414] | 38/20/0 | 2.293/5.759 | 1.879/1.483 |
| plan_loop vs elk | ours vs generic layered drawing | 96/96 (96) | 96 | 2.1875 | 23.5938 | -21.4062 [-25.8229, -17.5521] | 95/0/1 | 1.74/23.594 | 1.969/30.125 |
| plan_loop vs plan_loop_plainimg | findings marked on the picture vs the plain picture | 96/96 (96) | 96 | 2.1875 | 2.2083 | -0.0208 [-0.125, +0.0729] | 8/80/8 | 1.74/1.812 | 1.969/2.135 |
| plan_loop_plainimg vs plan_loop_noimg | the plain picture vs no picture | 96/96 (96) | 96 | 2.2083 | 2.1042 | +0.1042 [-0.1042, +0.3854] | 5/82/9 | 1.812/1.76 | 2.135/2.031 |
| plan_loop vs eeschematic | ours vs EEschematic (ISCAS 2026) | 96/10 (96) | 10 | 0 | 4.5 | -4.5 [-6.4, -2.9] | 9/1/0 | 0/4.5 | 0.4/3.9 |
| plan_loop_ex vs eeschematic | ours (exemplars, loop) vs EEschematic | 96/10 (96) | 10 | 0 | 4.5 | -4.5 [-6.4, -2.9] | 9/1/0 | 0/4.5 | 0.3/3.9 |
| plan_loop_ex vs direct_loop | ours (exemplars, loop) vs the model drawing every wire itself (loop) | 96/61 (96) | 61 | 2.3443 | 3.7869 | -1.4426 [-3.4754, -0.2459] | 18/35/8 | 1.869/3.787 | 1.984/1.902 |
| plan_loop_ex vs elk | ours (exemplars, loop) vs generic layered drawing | 96/96 (96) | 96 | 2.3021 | 23.5938 | -21.2917 [-25.6875, -17.4062] | 95/0/1 | 1.781/23.594 | 2.042/30.125 |
| eeschematic vs direct_loop | EEschematic vs direct drawing with loop | 10/61 (96) | 10 | 4.5 | 0.2 | +4.3 [+2.6, +6.2] | 0/1/9 | 4.5/0.2 | 3.9/0.2 |
