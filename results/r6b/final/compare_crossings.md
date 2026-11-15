# Paired comparisons (crossings; exact on both; tie band 0.5)

| A vs B | what | exact A/B (of n) | n | mean A | mean B | diff [95% CI] | W/T/L | warnings A/B | crossings A/B |
|---|---|---|---|---|---|---|---|---|---|
| plan_loop vs plan | the review loop (feedback on the saved drawing) over the first plan | 96/96 (96) | 96 | 1.9688 | 2.1979 | -0.2292 [-0.4896, +0] | 14/77/5 | 1.74/2.531 | 1.969/2.198 |
| plan_loop vs plan_bo4 | feedback vs the same number of independent model samples | 96/96 (96) | 96 | 1.9688 | 1.875 | +0.0938 [-0.2188, +0.4062] | 14/67/15 | 1.74/1.76 | 1.969/1.875 |
| plan_loop_ex vs plan_loop | exemplars, review loop | 96/96 (96) | 96 | 2.0417 | 1.9688 | +0.0729 [-0.2708, +0.4271] | 16/59/21 | 1.781/1.74 | 2.042/1.969 |
| plan_loop vs plan_loop_noimg | the picture of the saved drawing | 96/96 (96) | 96 | 1.9688 | 2.0312 | -0.0625 [-0.2917, +0.1562] | 14/71/11 | 1.74/1.76 | 1.969/2.031 |
| plan_loop vs plan_loop_norules | the house rules | 96/96 (96) | 96 | 1.9688 | 2.0208 | -0.0521 [-0.5104, +0.3854] | 20/60/16 | 1.74/2.562 | 1.969/2.021 |
| plan_loop vs plan_loop_nobrief | the analysis brief | 96/95 (96) | 95 | 1.8316 | 2.6526 | -0.8211 [-2.5684, +0.3053] | 20/62/13 | 1.347/2.253 | 1.832/2.653 |
| plan_loop vs plan_loop_housesel | structure-preserving delivery vs house score | 96/96 (96) | 96 | 1.9688 | 1.9167 | +0.0521 [+0, +0.1354] | 0/94/2 | 1.74/1.708 | 1.969/1.917 |
| plan_loop vs plan_loop_last | delivery rule vs the last version | 96/96 (96) | 96 | 1.9688 | 2.2396 | -0.2708 [-0.7292, +0.0417] | 8/85/3 | 1.74/1.677 | 1.969/2.24 |
| plan vs rules | the model's floor plan vs the rule-based search | 96/96 (96) | 96 | 2.1979 | 3.8854 | -1.6875 [-2.6458, -0.875] | 43/41/12 | 2.531/3.979 | 2.198/3.885 |
| plan_loop vs rules | ours vs the rule-based engine | 96/96 (96) | 96 | 1.9688 | 3.8854 | -1.9167 [-2.9062, -1.0625] | 49/36/11 | 1.74/3.979 | 1.969/3.885 |
| plan_loop vs direct_loop | ours vs the model drawing every wire itself (with loop) | 96/61 (96) | 61 | 1.9016 | 1.9016 | +0 [-0.6557, +0.6721] | 19/29/13 | 1.721/3.787 | 1.902/1.902 |
| direct_loop vs direct | the loop for the direct-drawing baseline | 61/60 (96) | 58 | 1.8793 | 1.4828 | +0.3966 [-0.1379, +1.3103] | 6/44/8 | 2.293/5.759 | 1.879/1.483 |
| plan_loop vs elk | ours vs generic layered drawing | 96/96 (96) | 96 | 1.9688 | 30.125 | -28.1562 [-38.3646, -19.2917] | 76/18/2 | 1.74/23.594 | 1.969/30.125 |
| plan_loop vs plan_loop_plainimg | findings marked on the picture vs the plain picture | 96/96 (96) | 96 | 1.9688 | 2.1354 | -0.1667 [-0.3542, +0.0104] | 14/75/7 | 1.74/1.812 | 1.969/2.135 |
| plan_loop_plainimg vs plan_loop_noimg | the plain picture vs no picture | 96/96 (96) | 96 | 2.1354 | 2.0312 | +0.1042 [-0.1146, +0.3229] | 7/80/9 | 1.812/1.76 | 2.135/2.031 |
| plan_loop vs eeschematic | ours vs EEschematic (ISCAS 2026) | 96/10 (96) | 10 | 0.4 | 3.9 | -3.5 [-6.6, -0.9] | 6/4/0 | 0/4.5 | 0.4/3.9 |
| plan_loop_ex vs eeschematic | ours (exemplars, loop) vs EEschematic | 96/10 (96) | 10 | 0.3 | 3.9 | -3.6 [-7, -0.9] | 6/4/0 | 0/4.5 | 0.3/3.9 |
| plan_loop_ex vs direct_loop | ours (exemplars, loop) vs the model drawing every wire itself (loop) | 96/61 (96) | 61 | 1.9836 | 1.9016 | +0.082 [-0.6885, +0.8197] | 17/29/15 | 1.869/3.787 | 1.984/1.902 |
| plan_loop_ex vs elk | ours (exemplars, loop) vs generic layered drawing | 96/96 (96) | 96 | 2.0417 | 30.125 | -28.0833 [-38.3438, -19.2708] | 77/18/1 | 1.781/23.594 | 2.042/30.125 |
| eeschematic vs direct_loop | EEschematic vs direct drawing with loop | 10/61 (96) | 10 | 3.9 | 0.2 | +3.7 [+1, +7] | 0/4/6 | 4.5/0.2 | 3.9/0.2 |
