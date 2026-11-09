# Paired comparisons (DF; exact on both; tie band 0.01)

| A vs B | what | exact A/B (of n) | n | mean A | mean B | diff [95% CI] | W/T/L | warnings A/B | crossings A/B |
|---|---|---|---|---|---|---|---|---|---|
| plan_loop vs plan | the review loop (feedback on the saved drawing) over the first plan | 22/22 (22) | 22 | 0.7502 | 0.756 | -0.0058 [-0.0173, +0.0016] | 1/19/2 | 1.182/1.591 | 1.818/1.909 |
| plan_loop_ops vs plan_loop | edit operations offered in the loop (vs whole-plan revisions; M6 onward) | 22/22 (22) | 22 | 0.7542 | 0.7502 | +0.0039 [-0.0031, +0.0118] | 3/18/1 | 1.136/1.182 | 1.727/1.818 |
| plan_loop vs plan_bo4 | feedback vs the same number of independent model samples | 22/22 (22) | 22 | 0.7502 | 0.7611 | -0.0109 [-0.048, +0.0229] | 5/10/7 | 1.182/0.409 | 1.818/1.773 |
| plan_bo4 vs rules_redraw | four model plans vs the rule arrangement, both through the plan path | 22/22 (22) | 22 | 0.7611 | 0.6243 | +0.1368 [+0.0621, +0.2092] | 17/4/1 | 0.409/2.773 | 1.773/3.318 |
| plan vs rules_redraw | the model's floor plan vs the rule arrangement through the same plan path | 22/22 (22) | 22 | 0.756 | 0.6243 | +0.1317 [+0.0538, +0.2078] | 18/2/2 | 1.591/2.773 | 1.909/3.318 |
| plan_loop vs plan_loop_noimg | the picture of the saved drawing | 22/22 (22) | 22 | 0.7502 | 0.7455 | +0.0047 [-0.007, +0.0208] | 3/16/3 | 1.182/0.864 | 1.818/1.636 |
| plan_loop vs plan_loop_norules | the house rules | 22/22 (22) | 22 | 0.7502 | 0.725 | +0.0252 [-0.0409, +0.0875] | 11/6/5 | 1.182/2.364 | 1.818/1.227 |
| plan_loop vs plan_loop_nobrief | the analysis brief | 22/22 (22) | 22 | 0.7502 | 0.799 | -0.0487 [-0.1074, +0.0047] | 5/9/8 | 1.182/1 | 1.818/1.636 |
| plan_loop vs plan_loop_housesel | structure-preserving delivery vs house score | 22/22 (22) | 22 | 0.7502 | 0.7521 | -0.0019 [-0.0056, +0.0] | 0/21/1 | 1.182/1 | 1.818/1.955 |
| plan_loop vs plan_loop_last | delivery rule vs the last version | 22/22 (22) | 22 | 0.7502 | 0.7479 | +0.0024 [-0.0079, +0.0176] | 1/18/3 | 1.182/1.273 | 1.818/2.045 |
| plan vs rules | the model's floor plan vs the rule-based search | 22/22 (22) | 22 | 0.756 | 0.6237 | +0.1323 [+0.0561, +0.2042] | 18/2/2 | 1.591/2.864 | 1.909/3.591 |
| rules_x2 vs rules | twice the search budget | 0/22 (22) | 0 | | | | | | |
| rules_redraw vs rules | redrawing the rule draft through the plan path | 22/22 (22) | 22 | 0.6243 | 0.6237 | +0.0006 [-0.0142, +0.0147] | 3/17/2 | 2.773/2.864 | 3.318/3.591 |
| rules_fix vs rules_redraw | deterministic house-rule repair | 22/22 (22) | 22 | 0.6243 | 0.6243 | +0.0 [+0.0, +0.0] | 0/22/0 | 2.773/2.773 | 3.273/3.318 |
| review vs rules_redraw | model review of the rule drawing | 22/22 (22) | 22 | 0.71 | 0.6243 | +0.0857 [+0.0447, +0.127] | 12/9/1 | 0.909/2.773 | 1.818/3.318 |
| plan_loop vs rules | ours vs the rule-based engine | 22/22 (22) | 22 | 0.7502 | 0.6237 | +0.1265 [+0.0519, +0.1979] | 18/2/2 | 1.182/2.864 | 1.818/3.591 |
| plan_loop vs direct_loop | ours vs the model drawing every wire itself (with loop) | 22/22 (22) | 22 | 0.7502 | 0.7217 | +0.0285 [-0.0255, +0.0796] | 11/4/7 | 1.182/1.818 | 1.818/1.091 |
| direct_loop vs direct | the loop for the direct-drawing baseline | 22/0 (22) | 0 | | | | | | |
| plan_loop vs elk | ours vs generic layered drawing | 22/22 (22) | 22 | 0.7502 | 0.2191 | +0.5311 [+0.421, +0.6365] | 21/0/1 | 1.182/24.455 | 1.818/29.682 |
