# Paired comparisons (crossings; exact on both; tie band 0.5)

| A vs B | what | exact A/B (of n) | n | mean A | mean B | diff [95% CI] | W/T/L | warnings A/B | crossings A/B |
|---|---|---|---|---|---|---|---|---|---|
| plan_loop vs plan | the review loop (feedback on the saved drawing) over the first plan | 22/22 (22) | 22 | 1.3182 | 2 | -0.6818 [-1.2727, -0.1818] | 7/14/1 | 0.727/1 | 1.318/2 |
| plan_loop_ex vs plan_loop | exemplars, review loop | 22/22 (22) | 22 | 1.5909 | 1.3182 | +0.2727 [+0, +0.5909] | 1/16/5 | 1.091/0.727 | 1.591/1.318 |
| plan_loop vs plan_loop_noimg | the picture of the saved drawing | 22/22 (22) | 22 | 1.3182 | 1.6818 | -0.3636 [-0.7727, +0] | 6/14/2 | 0.727/0.636 | 1.318/1.682 |
| plan_loop vs plan_loop_norules | the house rules | 22/22 (22) | 22 | 1.3182 | 1.6364 | -0.3182 [-0.8636, +0.0455] | 3/18/1 | 0.727/1.455 | 1.318/1.636 |
| plan_loop vs plan_loop_nobrief | the analysis brief | 22/22 (22) | 22 | 1.3182 | 1.9091 | -0.5909 [-0.9545, -0.2727] | 10/11/1 | 0.727/0.727 | 1.318/1.909 |
| plan_loop vs plan_loop_housesel | structure-preserving delivery vs house score | 22/22 (22) | 22 | 1.3182 | 1.3182 | +0 [+0, +0] | 0/22/0 | 0.727/0.682 | 1.318/1.318 |
| plan_loop vs plan_loop_last | delivery rule vs the last version | 22/22 (22) | 22 | 1.3182 | 1.3182 | +0 [+0, +0] | 0/22/0 | 0.727/0.682 | 1.318/1.318 |
| plan vs rules | the model's floor plan vs the rule-based search | 22/22 (22) | 22 | 2 | 4 | -2 [-3.4545, -0.6364] | 12/7/3 | 1/3.273 | 2/4 |
| plan_loop vs rules | ours vs the rule-based engine | 22/22 (22) | 22 | 1.3182 | 4 | -2.6818 [-4.3182, -1.1818] | 12/9/1 | 0.727/3.273 | 1.318/4 |
| plan_loop vs direct_loop | ours vs the model drawing every wire itself (with loop) | 22/22 (22) | 22 | 1.3182 | 1.7273 | -0.4091 [-0.9091, +0.1364] | 9/10/3 | 0.727/2.318 | 1.318/1.727 |
| direct_loop vs direct | the loop for the direct-drawing baseline | 22/20 (22) | 20 | 1.8 | 1.55 | +0.25 [+0, +0.55] | 0/17/3 | 2.5/8.7 | 1.8/1.55 |
| plan_loop vs elk | ours vs generic layered drawing | 22/22 (22) | 22 | 1.3182 | 29.1364 | -27.8182 [-47.3636, -13.7273] | 18/4/0 | 0.727/24.455 | 1.318/29.136 |
| plan_loop vs plan_loop_nolabelpol | the designer label convention (anonymous internal nodes wired) | 22/22 (22) | 22 | 1.3182 | 1.3182 | +0 [+0, +0] | 0/22/0 | 0.727/0.727 | 1.318/1.318 |
| plan_loop vs plan_loop_plainimg | findings marked on the picture vs the plain picture | 22/22 (22) | 22 | 1.3182 | 1.7727 | -0.4545 [-1, +0.0455] | 5/16/1 | 0.727/0.636 | 1.318/1.773 |
| plan_loop_plainimg vs plan_loop_noimg | the plain picture vs no picture | 22/22 (22) | 22 | 1.7727 | 1.6818 | +0.0909 [-0.3182, +0.5] | 3/16/3 | 0.636/0.636 | 1.773/1.682 |
| plan_loop_ex vs plan_bo4_ex | review loop vs four samples, both with exemplars | 22/22 (22) | 22 | 1.5909 | 1.9545 | -0.3636 [-1.1818, +0.2273] | 5/13/4 | 1.091/0.591 | 1.591/1.955 |
| plan_loop vs eeschematic | ours vs EEschematic (ISCAS 2026) | 22/8 (22) | 8 | 0.125 | 11.625 | -11.5 [-27.125, -1.75] | 5/3/0 | 0.125/8.25 | 0.125/11.625 |
| plan_loop_ex vs eeschematic | ours (exemplars, loop) vs EEschematic | 22/8 (22) | 8 | 0.25 | 11.625 | -11.375 [-26.75, -1.75] | 5/3/0 | 0/8.25 | 0.25/11.625 |
| plan_bo4_ex vs eeschematic | ours (exemplars, four samples) vs EEschematic | 22/8 (22) | 8 | 0.125 | 11.625 | -11.5 [-27.125, -1.75] | 5/3/0 | 0.125/8.25 | 0.125/11.625 |
| plan_loop_ex vs direct_loop | ours (exemplars, loop) vs the model drawing every wire itself (loop) | 22/22 (22) | 22 | 1.5909 | 1.7273 | -0.1364 [-0.5455, +0.3182] | 6/13/3 | 1.091/2.318 | 1.591/1.727 |
| plan_bo4_ex vs direct_loop | ours (exemplars, four samples) vs direct drawing with loop | 22/22 (22) | 22 | 1.9545 | 1.7273 | +0.2273 [-0.4545, +1] | 8/10/4 | 0.591/2.318 | 1.955/1.727 |
| plan_loop_ex vs elk | ours (exemplars, loop) vs generic layered drawing | 22/22 (22) | 22 | 1.5909 | 29.1364 | -27.5455 [-46.9545, -13.5] | 18/4/0 | 1.091/24.455 | 1.591/29.136 |
| eeschematic vs direct_loop | EEschematic vs direct drawing with loop | 8/22 (22) | 8 | 11.625 | 0.5 | +11.125 [+1.625, +26.5] | 0/3/5 | 8.25/0.25 | 11.625/0.5 |
