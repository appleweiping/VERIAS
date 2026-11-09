# Paired comparisons (warnings_common; exact on both; tie band 0.5)

| A vs B | what | exact A/B (of n) | n | mean A | mean B | diff [95% CI] | W/T/L | warnings A/B | crossings A/B |
|---|---|---|---|---|---|---|---|---|---|
| plan_loop vs plan | the review loop (feedback on the saved drawing) over the first plan | 22/22 (22) | 22 | 1.1364 | 1.4545 | -0.3182 [-0.6818, +0] | 3/19/0 | 1.182/1.591 | 1.818/1.909 |
| plan_loop_ops vs plan_loop | edit operations offered in the loop (vs whole-plan revisions; M6 onward) | 22/22 (22) | 22 | 1.0909 | 1.1364 | -0.0455 [-0.2727, +0.1364] | 1/20/1 | 1.136/1.182 | 1.727/1.818 |
| plan_loop vs plan_bo4 | feedback vs the same number of independent model samples | 22/22 (22) | 22 | 1.1364 | 0.5 | +0.6364 [+0, +1.4545] | 2/15/5 | 1.182/0.409 | 1.818/1.773 |
| plan_bo4 vs rules_redraw | four model plans vs the rule arrangement, both through the plan path | 22/22 (22) | 22 | 0.5 | 2.7727 | -2.2727 [-3.7727, -1.0455] | 11/11/0 | 0.409/2.773 | 1.773/3.318 |
| plan vs rules_redraw | the model's floor plan vs the rule arrangement through the same plan path | 22/22 (22) | 22 | 1.4545 | 2.7727 | -1.3182 [-2.4545, -0.2727] | 9/11/2 | 1.591/2.773 | 1.909/3.318 |
| plan_loop vs plan_loop_noimg | the picture of the saved drawing | 22/22 (22) | 22 | 1.1364 | 0.8182 | +0.3182 [+0.0909, +0.5909] | 0/17/5 | 1.182/0.864 | 1.818/1.636 |
| plan_loop vs plan_loop_norules | the house rules | 22/22 (22) | 22 | 1.1364 | 2.1818 | -1.0455 [-1.8636, -0.3636] | 9/12/1 | 1.182/2.364 | 1.818/1.227 |
| plan_loop vs plan_loop_nobrief | the analysis brief | 22/22 (22) | 22 | 1.1364 | 0.9545 | +0.1818 [-0.4091, +0.7727] | 2/14/6 | 1.182/1 | 1.818/1.636 |
| plan_loop vs plan_loop_housesel | structure-preserving delivery vs house score | 22/22 (22) | 22 | 1.1364 | 1 | +0.1364 [+0, +0.4091] | 0/21/1 | 1.182/1 | 1.818/1.955 |
| plan_loop vs plan_loop_last | delivery rule vs the last version | 22/22 (22) | 22 | 1.1364 | 1.1818 | -0.0455 [-0.5455, +0.4091] | 2/18/2 | 1.182/1.273 | 1.818/2.045 |
| plan vs rules | the model's floor plan vs the rule-based search | 22/22 (22) | 22 | 1.4545 | 2.8636 | -1.4091 [-2.5455, -0.3636] | 10/10/2 | 1.591/2.864 | 1.909/3.591 |
| rules_x2 vs rules | twice the search budget | 0/22 (22) | 0 | | | | | | |
| rules_redraw vs rules | redrawing the rule draft through the plan path | 22/22 (22) | 22 | 2.7727 | 2.8636 | -0.0909 [-0.2727, +0] | 1/21/0 | 2.773/2.864 | 3.318/3.591 |
| rules_fix vs rules_redraw | deterministic house-rule repair | 22/22 (22) | 22 | 2.7727 | 2.7727 | +0 [+0, +0] | 0/22/0 | 2.773/2.773 | 3.273/3.318 |
| review vs rules_redraw | model review of the rule drawing | 22/22 (22) | 22 | 0.9091 | 2.7727 | -1.8636 [-3.1818, -0.7727] | 9/13/0 | 0.909/2.773 | 1.818/3.318 |
| plan_loop vs rules | ours vs the rule-based engine | 22/22 (22) | 22 | 1.1364 | 2.8636 | -1.7273 [-2.9545, -0.5909] | 10/11/1 | 1.182/2.864 | 1.818/3.591 |
| plan_loop vs direct_loop | ours vs the model drawing every wire itself (with loop) | 22/22 (22) | 22 | 1.1364 | 1.8182 | -0.6818 [-2.2273, +0.6364] | 5/12/5 | 1.182/1.818 | 1.818/1.091 |
| direct_loop vs direct | the loop for the direct-drawing baseline | 22/0 (22) | 0 | | | | | | |
| plan_loop vs elk | ours vs generic layered drawing | 22/22 (22) | 22 | 1.1364 | 24.4545 | -23.3182 [-30.3182, -16.7727] | 22/0/0 | 1.182/24.455 | 1.818/29.682 |
