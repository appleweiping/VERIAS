# Paired comparisons (DF; exact on both; tie band 0.01)

| A vs B | what | exact A/B (of n) | n | mean A | mean B | diff [95% CI] | W/T/L | warnings A/B | crossings A/B |
|---|---|---|---|---|---|---|---|---|---|
| plan_loop vs plan | the review loop (feedback on the saved drawing) over the first plan | 96/96 (96) | 96 | 0.6923 | 0.697 | -0.0046 [-0.0143, +0.0052] | 9/74/13 | 1.74/2.531 | 1.969/2.198 |
| plan_loop vs plan_bo4 | feedback vs the same number of independent model samples | 96/96 (96) | 96 | 0.6923 | 0.6991 | -0.0068 [-0.0301, +0.0163] | 23/48/25 | 1.74/1.76 | 1.969/1.875 |
| plan_loop_ex vs plan_loop | exemplars, review loop | 96/96 (96) | 96 | 0.7136 | 0.6923 | +0.0213 [+0.005, +0.0377] | 34/42/20 | 1.781/1.74 | 2.042/1.969 |
| plan_loop vs plan_loop_noimg | the picture of the saved drawing | 96/96 (96) | 96 | 0.6923 | 0.6995 | -0.0072 [-0.0167, +0.002] | 11/70/15 | 1.74/1.76 | 1.969/2.031 |
| plan_loop vs plan_loop_norules | the house rules | 96/96 (96) | 96 | 0.6923 | 0.703 | -0.0106 [-0.0346, +0.0123] | 26/36/34 | 1.74/2.562 | 1.969/2.021 |
| plan_loop vs plan_loop_nobrief | the analysis brief | 96/95 (96) | 95 | 0.694 | 0.697 | -0.0029 [-0.028, +0.0213] | 27/40/28 | 1.347/2.253 | 1.832/2.653 |
| plan_loop vs plan_loop_housesel | structure-preserving delivery vs house score | 96/96 (96) | 96 | 0.6923 | 0.6805 | +0.0118 [-0.0003, +0.0287] | 4/91/1 | 1.74/1.708 | 1.969/1.917 |
| plan_loop vs plan_loop_last | delivery rule vs the last version | 96/96 (96) | 96 | 0.6923 | 0.6806 | +0.0117 [-0.0018, +0.0289] | 10/81/5 | 1.74/1.677 | 1.969/2.24 |
| plan vs rules | the model's floor plan vs the rule-based search | 96/96 (96) | 96 | 0.697 | 0.5509 | +0.146 [+0.1041, +0.1898] | 75/9/12 | 2.531/3.979 | 2.198/3.885 |
| plan_loop vs rules | ours vs the rule-based engine | 96/96 (96) | 96 | 0.6923 | 0.5509 | +0.1414 [+0.0992, +0.1842] | 71/10/15 | 1.74/3.979 | 1.969/3.885 |
| plan_loop vs direct_loop | ours vs the model drawing every wire itself (with loop) | 96/61 (96) | 61 | 0.7022 | 0.7108 | -0.0086 [-0.0424, +0.0202] | 25/14/22 | 1.721/3.787 | 1.902/1.902 |
| direct_loop vs direct | the loop for the direct-drawing baseline | 61/60 (96) | 58 | 0.7194 | 0.721 | -0.0016 [-0.0146, +0.0109] | 9/38/11 | 2.293/5.759 | 1.879/1.483 |
| plan_loop vs elk | ours vs generic layered drawing | 96/96 (96) | 96 | 0.6923 | 0.2195 | +0.4728 [+0.4309, +0.5138] | 93/1/2 | 1.74/23.594 | 1.969/30.125 |
| plan_loop vs plan_loop_plainimg | findings marked on the picture vs the plain picture | 96/96 (96) | 96 | 0.6923 | 0.7006 | -0.0083 [-0.0186, +0.0013] | 10/70/16 | 1.74/1.812 | 1.969/2.135 |
| plan_loop_plainimg vs plan_loop_noimg | the plain picture vs no picture | 96/96 (96) | 96 | 0.7006 | 0.6995 | +0.0011 [-0.0103, +0.0122] | 13/72/11 | 1.812/1.76 | 2.135/2.031 |
| plan_loop vs eeschematic | ours vs EEschematic (ISCAS 2026) | 96/10 (96) | 10 | 0.8215 | 0.8421 | -0.0206 [-0.1204, +0.0547] | 5/2/3 | 0/4.5 | 0.4/3.9 |
| plan_loop_ex vs eeschematic | ours (exemplars, loop) vs EEschematic | 96/10 (96) | 10 | 0.822 | 0.8421 | -0.0201 [-0.1195, +0.0582] | 5/2/3 | 0/4.5 | 0.3/3.9 |
| plan_loop_ex vs direct_loop | ours (exemplars, loop) vs the model drawing every wire itself (loop) | 96/61 (96) | 61 | 0.7179 | 0.7108 | +0.0071 [-0.0289, +0.0384] | 26/16/19 | 1.869/3.787 | 1.984/1.902 |
| plan_loop_ex vs elk | ours (exemplars, loop) vs generic layered drawing | 96/96 (96) | 96 | 0.7136 | 0.2195 | +0.4941 [+0.4522, +0.5351] | 93/1/2 | 1.781/23.594 | 2.042/30.125 |
| eeschematic vs direct_loop | EEschematic vs direct drawing with loop | 10/61 (96) | 10 | 0.8421 | 0.8455 | -0.0034 [-0.0802, +0.0997] | 2/3/5 | 4.5/0.2 | 3.9/0.2 |
