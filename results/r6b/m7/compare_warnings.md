# Paired comparisons (warnings_common; exact on both; tie band 0.5)

| A vs B | what | exact A/B (of n) | n | mean A | mean B | diff [95% CI] | W/T/L | warnings A/B | crossings A/B |
|---|---|---|---|---|---|---|---|---|---|
| plan_loop vs plan | the review loop (feedback on the saved drawing) over the first plan | 22/22 (22) | 22 | 1.1364 | 1.3636 | -0.2273 [-0.4545, -0.0455] | 4/18/0 | 0.727/1 | 1.318/2 |
| plan_loop_ex vs plan_loop | exemplars, review loop | 22/22 (22) | 22 | 1.2273 | 1.1364 | +0.0909 [-0.3636, +0.5909] | 2/17/3 | 1.091/0.727 | 1.591/1.318 |
| plan_loop vs plan_loop_noimg | the picture of the saved drawing | 22/22 (22) | 22 | 1.1364 | 1.0455 | +0.0909 [-0.1818, +0.4545] | 2/18/2 | 0.727/0.636 | 1.318/1.682 |
| plan_loop vs plan_loop_norules | the house rules | 22/22 (22) | 22 | 1.1364 | 1.7727 | -0.6364 [-1.4545, -0.0455] | 5/16/1 | 0.727/1.455 | 1.318/1.636 |
| plan_loop vs plan_loop_nobrief | the analysis brief | 22/22 (22) | 22 | 1.1364 | 1.1364 | +0 [-0.6364, +0.5909] | 2/16/4 | 0.727/0.727 | 1.318/1.909 |
| plan_loop vs plan_loop_housesel | structure-preserving delivery vs house score | 22/22 (22) | 22 | 1.1364 | 1.0909 | +0.0455 [+0, +0.1364] | 0/21/1 | 0.727/0.682 | 1.318/1.318 |
| plan_loop vs plan_loop_last | delivery rule vs the last version | 22/22 (22) | 22 | 1.1364 | 1.0909 | +0.0455 [+0, +0.1364] | 0/21/1 | 0.727/0.682 | 1.318/1.318 |
| plan vs rules | the model's floor plan vs the rule-based search | 22/22 (22) | 22 | 1.3636 | 3.2727 | -1.9091 [-3.1818, -0.7727] | 10/10/2 | 1/3.273 | 2/4 |
| plan_loop vs rules | ours vs the rule-based engine | 22/22 (22) | 22 | 1.1364 | 3.2727 | -2.1364 [-3.5455, -0.9091] | 10/10/2 | 0.727/3.273 | 1.318/4 |
| plan_loop vs direct_loop | ours vs the model drawing every wire itself (with loop) | 22/22 (22) | 22 | 1.1364 | 2.3182 | -1.1818 [-2.5909, -0.0909] | 6/14/2 | 0.727/2.318 | 1.318/1.727 |
| direct_loop vs direct | the loop for the direct-drawing baseline | 22/20 (22) | 20 | 2.5 | 8.7 | -6.2 [-9.9, -2.95] | 16/4/0 | 2.5/8.7 | 1.8/1.55 |
| plan_loop vs elk | ours vs generic layered drawing | 22/22 (22) | 22 | 1.1364 | 24.4545 | -23.3182 [-30, -16.9091] | 22/0/0 | 0.727/24.455 | 1.318/29.136 |
| plan_loop vs plan_loop_nolabelpol | the designer label convention (anonymous internal nodes wired) | 22/22 (22) | 22 | 1.1364 | 1.1364 | +0 [+0, +0] | 0/22/0 | 0.727/0.727 | 1.318/1.318 |
| plan_loop vs plan_loop_plainimg | findings marked on the picture vs the plain picture | 22/22 (22) | 22 | 1.1364 | 1 | +0.1364 [-0.0909, +0.4091] | 1/18/3 | 0.727/0.636 | 1.318/1.773 |
| plan_loop_plainimg vs plan_loop_noimg | the plain picture vs no picture | 22/22 (22) | 22 | 1 | 1.0455 | -0.0455 [-0.2273, +0.1364] | 3/17/2 | 0.636/0.636 | 1.773/1.682 |
| plan_loop_ex vs plan_bo4_ex | review loop vs four samples, both with exemplars | 22/22 (22) | 22 | 1.2273 | 0.9091 | +0.3182 [-0.1364, +1.0455] | 2/17/3 | 1.091/0.591 | 1.591/1.955 |
| plan_loop vs eeschematic | ours vs EEschematic (ISCAS 2026) | 22/8 (22) | 8 | 0.125 | 8.25 | -8.125 [-11.375, -4.75] | 8/0/0 | 0.125/8.25 | 0.125/11.625 |
| plan_loop_ex vs eeschematic | ours (exemplars, loop) vs EEschematic | 22/8 (22) | 8 | 0 | 8.25 | -8.25 [-11.5, -4.875] | 8/0/0 | 0/8.25 | 0.25/11.625 |
| plan_bo4_ex vs eeschematic | ours (exemplars, four samples) vs EEschematic | 22/8 (22) | 8 | 0.125 | 8.25 | -8.125 [-11.375, -4.75] | 8/0/0 | 0.125/8.25 | 0.125/11.625 |
| plan_loop_ex vs direct_loop | ours (exemplars, loop) vs the model drawing every wire itself (loop) | 22/22 (22) | 22 | 1.2273 | 2.3182 | -1.0909 [-2.5909, +0.1818] | 8/11/3 | 1.091/2.318 | 1.591/1.727 |
| plan_bo4_ex vs direct_loop | ours (exemplars, four samples) vs direct drawing with loop | 22/22 (22) | 22 | 0.9091 | 2.3182 | -1.4091 [-2.7273, -0.3182] | 9/11/2 | 0.591/2.318 | 1.955/1.727 |
| plan_loop_ex vs elk | ours (exemplars, loop) vs generic layered drawing | 22/22 (22) | 22 | 1.2273 | 24.4545 | -23.2273 [-29.7727, -16.9091] | 22/0/0 | 1.091/24.455 | 1.591/29.136 |
| eeschematic vs direct_loop | EEschematic vs direct drawing with loop | 8/22 (22) | 8 | 8.25 | 0.25 | +8 [+4.5, +11.375] | 0/0/8 | 8.25/0.25 | 11.625/0.5 |
