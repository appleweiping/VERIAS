# Paired comparisons (warnings_common; exact on both; tie band 0.01)

| A vs B | what | exact A/B (of n) | n | mean A | mean B | diff [95% CI] | W/T/L | warnings A/B | crossings A/B |
|---|---|---|---|---|---|---|---|---|---|
| plan_loop vs plan | the review loop (feedback on the saved drawing) over the first plan | 22/22 (22) | 22 | 1.7273 | 1.8636 | -0.1364 [-0.3636, +0] | 2/20/0 | 1.364/1.5 | 1.364/1.409 |
| plan_loop vs plan_loop_planonly | edit operations (vs whole-plan revisions only = round-6 loop) | 22/22 (22) | 22 | 1.7273 | 1.5909 | +0.1364 [+0, +0.3182] | 0/19/3 | 1.364/1.227 | 1.364/1.409 |
| plan_loop vs plan_bo4 | feedback vs the same number of independent model samples | 22/22 (22) | 22 | 1.7273 | 1.1364 | +0.5909 [-0.0455, +1.5455] | 1/18/3 | 1.364/0.682 | 1.364/1.091 |
| plan_bo4_ex vs plan_bo4 | exemplars (designers' arrangements of dev circuits of the same kind), four samples | 22/22 (22) | 22 | 1.1364 | 1.1364 | +0 [-0.1364, +0.1364] | 1/20/1 | 0.682/0.682 | 1.318/1.091 |
| plan_loop_ex vs plan_loop | exemplars, review loop | 22/22 (22) | 22 | 1.4545 | 1.7273 | -0.2727 [-0.9545, +0.3182] | 5/13/4 | 1.273/1.364 | 1.591/1.364 |
| plan_loop vs plan_loop_noimg | the picture of the saved drawing | 22/22 (22) | 22 | 1.7273 | 1.6364 | +0.0909 [+0, +0.2273] | 0/20/2 | 1.364/1.273 | 1.364/1.318 |
| plan_loop vs plan_loop_norules | the house rules | 22/22 (22) | 22 | 1.7273 | 2.2273 | -0.5 [-1.5909, +0.5455] | 5/14/3 | 1.364/2 | 1.364/0.818 |
| plan_loop vs plan_loop_nobrief | the analysis brief | 22/22 (22) | 22 | 1.7273 | 1.2273 | +0.5 [-0.0455, +1.1818] | 2/15/5 | 1.364/1 | 1.364/1.727 |
| plan_loop vs plan_loop_housesel | structure-preserving delivery vs house score | 22/22 (22) | 22 | 1.7273 | 1.7273 | +0 [+0, +0] | 0/22/0 | 1.364/1.364 | 1.364/1.364 |
| plan_loop vs plan_loop_last | delivery rule vs the last version | 22/22 (22) | 22 | 1.7273 | 1.7727 | -0.0455 [-0.1364, +0] | 1/21/0 | 1.364/1.409 | 1.364/1.318 |
| plan vs rules | the model's floor plan vs the rule-based search | 22/22 (22) | 22 | 1.8636 | 3.5455 | -1.6818 [-3.1818, -0.4091] | 15/4/3 | 1.5/3.545 | 1.409/2.045 |
| rules_x2 vs rules | twice the search budget | 22/22 (22) | 22 | 4.2273 | 3.5455 | +0.6818 [+0, +1.5] | 1/16/5 | 4.227/3.545 | 1.591/2.045 |
| rules_redraw vs rules | redrawing the rule draft through the plan path | 22/22 (22) | 22 | 3.1364 | 3.5455 | -0.4091 [-1, -0.0455] | 4/18/0 | 3.136/3.545 | 2.591/2.045 |
| rules_fix vs rules_redraw | deterministic house-rule repair | 22/22 (22) | 22 | 2.3182 | 3.1364 | -0.8182 [-1.6364, -0.1818] | 6/16/0 | 2.318/3.136 | 2.818/2.591 |
| review vs rules_redraw | model review of the rule drawing | 22/22 (22) | 22 | 1.7273 | 3.1364 | -1.4091 [-2.1818, -0.6818] | 11/11/0 | 1.545/3.136 | 1.455/2.591 |
| plan_loop vs rules | ours vs the rule-based engine | 22/22 (22) | 22 | 1.7273 | 3.5455 | -1.8182 [-3.3182, -0.5455] | 15/4/3 | 1.364/3.545 | 1.364/2.045 |
| plan_loop vs elk | ours vs generic layered drawing | 22/22 (22) | 22 | 1.7273 | 24.0455 | -22.3182 [-29.6364, -15.6364] | 22/0/0 | 1.364/24.045 | 1.364/38.091 |
