# Paired comparisons (DF; exact on both; tie band 0.01)

| A vs B | what | exact A/B (of n) | n | mean A | mean B | diff [95% CI] | W/T/L | warnings A/B | crossings A/B |
|---|---|---|---|---|---|---|---|---|---|
| plan_loop vs plan | the review loop (feedback on the saved drawing) over the first plan | 22/22 (22) | 22 | 0.8222 | 0.808 | +0.0142 [-0.0037, +0.0409] | 4/16/2 | 0.727/1 | 1.318/2 |
| plan_loop_ex vs plan_loop | exemplars, review loop | 22/22 (22) | 22 | 0.8045 | 0.8222 | -0.0176 [-0.0622, +0.0118] | 5/10/7 | 1.091/0.727 | 1.591/1.318 |
| plan_loop vs plan_loop_noimg | the picture of the saved drawing | 22/22 (22) | 22 | 0.8222 | 0.8127 | +0.0095 [-0.0045, +0.0272] | 5/15/2 | 0.727/0.636 | 1.318/1.682 |
| plan_loop vs plan_loop_norules | the house rules | 22/22 (22) | 22 | 0.8222 | 0.7485 | +0.0737 [+0.0254, +0.1254] | 12/7/3 | 0.727/1.455 | 1.318/1.636 |
| plan_loop vs plan_loop_nobrief | the analysis brief | 22/22 (22) | 22 | 0.8222 | 0.8035 | +0.0186 [-0.002, +0.0445] | 9/11/2 | 0.727/0.727 | 1.318/1.909 |
| plan_loop vs plan_loop_housesel | structure-preserving delivery vs house score | 22/22 (22) | 22 | 0.8222 | 0.8026 | +0.0195 [+0.0, +0.0586] | 1/21/0 | 0.727/0.682 | 1.318/1.318 |
| plan_loop vs plan_loop_last | delivery rule vs the last version | 22/22 (22) | 22 | 0.8222 | 0.8026 | +0.0195 [+0.0, +0.0586] | 1/21/0 | 0.727/0.682 | 1.318/1.318 |
| plan vs rules | the model's floor plan vs the rule-based search | 22/22 (22) | 22 | 0.808 | 0.6206 | +0.1874 [+0.1194, +0.264] | 17/4/1 | 1/3.273 | 2/4 |
| plan_loop vs rules | ours vs the rule-based engine | 22/22 (22) | 22 | 0.8222 | 0.6206 | +0.2016 [+0.1367, +0.274] | 19/3/0 | 0.727/3.273 | 1.318/4 |
| plan_loop vs direct_loop | ours vs the model drawing every wire itself (with loop) | 22/22 (22) | 22 | 0.8222 | 0.7748 | +0.0473 [+0.0179, +0.0767] | 13/4/5 | 0.727/2.318 | 1.318/1.727 |
| direct_loop vs direct | the loop for the direct-drawing baseline | 22/20 (22) | 20 | 0.7895 | 0.7663 | +0.0232 [+0.003, +0.0455] | 6/12/2 | 2.5/8.7 | 1.8/1.55 |
| plan_loop vs elk | ours vs generic layered drawing | 22/22 (22) | 22 | 0.8222 | 0.2182 | +0.604 [+0.5219, +0.6829] | 22/0/0 | 0.727/24.455 | 1.318/29.136 |
| plan_loop vs plan_loop_nolabelpol | the designer label convention (anonymous internal nodes wired) | 22/22 (22) | 22 | 0.8222 | 0.8222 | +0.0 [+0.0, +0.0] | 0/22/0 | 0.727/0.727 | 1.318/1.318 |
| plan_loop vs plan_loop_plainimg | findings marked on the picture vs the plain picture | 22/22 (22) | 22 | 0.8222 | 0.8057 | +0.0165 [-0.0017, +0.0434] | 4/17/1 | 0.727/0.636 | 1.318/1.773 |
| plan_loop_plainimg vs plan_loop_noimg | the plain picture vs no picture | 22/22 (22) | 22 | 0.8057 | 0.8127 | -0.007 [-0.0187, +0.0024] | 2/15/5 | 0.636/0.636 | 1.773/1.682 |
| plan_loop_ex vs plan_bo4_ex | review loop vs four samples, both with exemplars | 22/22 (22) | 22 | 0.8045 | 0.8142 | -0.0097 [-0.0545, +0.0193] | 7/10/5 | 1.091/0.591 | 1.591/1.955 |
| plan_loop vs eeschematic | ours vs EEschematic (ISCAS 2026) | 22/8 (22) | 8 | 0.9498 | 0.7521 | +0.1977 [+0.0703, +0.3597] | 6/2/0 | 0.125/8.25 | 0.125/11.625 |
| plan_loop_ex vs eeschematic | ours (exemplars, loop) vs EEschematic | 22/8 (22) | 8 | 0.9433 | 0.7521 | +0.1912 [+0.0672, +0.3522] | 6/2/0 | 0/8.25 | 0.25/11.625 |
| plan_bo4_ex vs eeschematic | ours (exemplars, four samples) vs EEschematic | 22/8 (22) | 8 | 0.9436 | 0.7521 | +0.1915 [+0.0619, +0.3561] | 6/2/0 | 0.125/8.25 | 0.125/11.625 |
| plan_loop_ex vs direct_loop | ours (exemplars, loop) vs the model drawing every wire itself (loop) | 22/22 (22) | 22 | 0.8045 | 0.7748 | +0.0297 [-0.0123, +0.0649] | 12/5/5 | 1.091/2.318 | 1.591/1.727 |
| plan_bo4_ex vs direct_loop | ours (exemplars, four samples) vs direct drawing with loop | 22/22 (22) | 22 | 0.8142 | 0.7748 | +0.0394 [+0.0065, +0.0735] | 13/4/5 | 0.591/2.318 | 1.955/1.727 |
| plan_loop_ex vs elk | ours (exemplars, loop) vs generic layered drawing | 22/22 (22) | 22 | 0.8045 | 0.2182 | +0.5863 [+0.4929, +0.6742] | 22/0/0 | 1.091/24.455 | 1.591/29.136 |
| eeschematic vs direct_loop | EEschematic vs direct drawing with loop | 8/22 (22) | 8 | 0.7521 | 0.9277 | -0.1755 [-0.3732, -0.0377] | 0/2/6 | 8.25/0.25 | 11.625/0.5 |
