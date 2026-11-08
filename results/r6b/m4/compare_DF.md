# Paired comparisons (DF; exact on both; tie band 0.01)

| A vs B | what | exact A/B (of n) | n | mean A | mean B | diff [95% CI] | W/T/L | warnings A/B | crossings A/B |
|---|---|---|---|---|---|---|---|---|---|
| plan_loop vs plan | the review loop (feedback on the saved drawing) over the first plan | 22/22 (22) | 22 | 0.743 | 0.7333 | +0.0097 [-0.0003, +0.0223] | 3/18/1 | 1.364/1.5 | 1.364/1.409 |
| plan_loop vs plan_loop_planonly | edit operations (vs whole-plan revisions only = round-6 loop) | 22/22 (22) | 22 | 0.743 | 0.7436 | -0.0006 [-0.0046, +0.0036] | 1/19/2 | 1.364/1.227 | 1.364/1.409 |
| plan_loop vs plan_bo4 | feedback vs the same number of independent model samples | 22/22 (22) | 22 | 0.743 | 0.7718 | -0.0288 [-0.054, -0.0064] | 2/12/8 | 1.364/0.682 | 1.364/1.091 |
| plan_bo4_ex vs plan_bo4 | exemplars (designers' arrangements of dev circuits of the same kind), four samples | 22/22 (22) | 22 | 0.7772 | 0.7718 | +0.0054 [-0.0263, +0.0405] | 6/9/7 | 0.682/0.682 | 1.318/1.091 |
| plan_loop_ex vs plan_loop | exemplars, review loop | 22/22 (22) | 22 | 0.757 | 0.743 | +0.014 [-0.0209, +0.0457] | 11/7/4 | 1.273/1.364 | 1.591/1.364 |
| plan_loop vs plan_loop_noimg | the picture of the saved drawing | 22/22 (22) | 22 | 0.743 | 0.7406 | +0.0024 [-0.005, +0.0139] | 1/18/3 | 1.364/1.273 | 1.364/1.318 |
| plan_loop vs plan_loop_norules | the house rules | 22/22 (22) | 22 | 0.743 | 0.7194 | +0.0236 [-0.0111, +0.0577] | 9/8/5 | 1.364/2 | 1.364/0.818 |
| plan_loop vs plan_loop_nobrief | the analysis brief | 22/22 (22) | 22 | 0.743 | 0.7446 | -0.0016 [-0.0286, +0.0303] | 5/12/5 | 1.364/1 | 1.364/1.727 |
| plan_loop vs plan_loop_housesel | structure-preserving delivery vs house score | 22/22 (22) | 22 | 0.743 | 0.743 | +0.0 [+0.0, +0.0] | 0/22/0 | 1.364/1.364 | 1.364/1.364 |
| plan_loop vs plan_loop_last | delivery rule vs the last version | 22/22 (22) | 22 | 0.743 | 0.7419 | +0.0011 [+0.0, +0.0033] | 1/21/0 | 1.364/1.409 | 1.364/1.318 |
| plan vs rules | the model's floor plan vs the rule-based search | 22/22 (22) | 22 | 0.7333 | 0.5926 | +0.1407 [+0.0816, +0.2045] | 16/2/4 | 1.5/3.545 | 1.409/2.045 |
| rules_x2 vs rules | twice the search budget | 22/22 (22) | 22 | 0.5831 | 0.5926 | -0.0095 [-0.0277, +0.0078] | 2/15/5 | 4.227/3.545 | 1.591/2.045 |
| rules_redraw vs rules | redrawing the rule draft through the plan path | 22/22 (22) | 22 | 0.5986 | 0.5926 | +0.006 [+0.0, +0.0138] | 3/19/0 | 3.136/3.545 | 2.591/2.045 |
| rules_fix vs rules_redraw | deterministic house-rule repair | 22/22 (22) | 22 | 0.5986 | 0.5986 | +0.0 [+0.0, +0.0] | 0/22/0 | 2.318/3.136 | 2.818/2.591 |
| review vs rules_redraw | model review of the rule drawing | 22/22 (22) | 22 | 0.6489 | 0.5986 | +0.0503 [+0.0157, +0.0885] | 8/10/4 | 1.545/3.136 | 1.455/2.591 |
| plan_loop vs rules | ours vs the rule-based engine | 22/22 (22) | 22 | 0.743 | 0.5926 | +0.1504 [+0.0959, +0.2105] | 18/2/2 | 1.364/3.545 | 1.364/2.045 |
| plan_loop vs elk | ours vs generic layered drawing | 22/22 (22) | 22 | 0.743 | 0.2167 | +0.5263 [+0.4425, +0.6132] | 22/0/0 | 1.364/24.045 | 1.364/38.091 |
