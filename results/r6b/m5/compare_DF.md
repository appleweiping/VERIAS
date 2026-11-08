# Paired comparisons (DF; exact on both; tie band 0.01)

| A vs B | what | exact A/B (of n) | n | mean A | mean B | diff [95% CI] | W/T/L | warnings A/B | crossings A/B |
|---|---|---|---|---|---|---|---|---|---|
| plan_loop vs plan | the review loop (feedback on the saved drawing) over the first plan | 22/22 (22) | 22 | 0.7572 | 0.757 | +0.0002 [-0.0162, +0.0188] | 2/16/4 | 0.909/1.136 | 1.273/1.727 |
| plan_loop vs plan_loop_planonly | edit operations (vs whole-plan revisions only = round-6 loop) | 22/22 (22) | 22 | 0.7572 | 0.7727 | -0.0155 [-0.0596, +0.0165] | 3/13/6 | 0.909/0.5 | 1.273/1.636 |
| plan_loop vs plan_bo4 | feedback vs the same number of independent model samples | 22/22 (22) | 22 | 0.7572 | 0.7695 | -0.0123 [-0.0569, +0.0189] | 5/11/6 | 0.909/0.727 | 1.273/1.818 |
| plan_bo2_loop2 vs plan_bo4 | two samples + two review rounds vs four samples (same four model calls) | 22/22 (22) | 22 | 0.7508 | 0.7695 | -0.0187 [-0.0607, +0.0073] | 5/13/4 | 0.682/0.727 | 1.591/1.818 |
| plan_bo2_loop2 vs plan_loop | two samples before the review vs one (loop budget minus one round) | 22/22 (22) | 22 | 0.7508 | 0.7572 | -0.0064 [-0.0281, +0.0122] | 4/13/5 | 0.682/0.909 | 1.591/1.273 |
| plan_bo4 vs rules_redraw | four model plans vs the rule arrangement, both through the plan path | 22/22 (22) | 22 | 0.7695 | 0.6243 | +0.1452 [+0.0864, +0.2078] | 19/2/1 | 0.727/1.909 | 1.818/3.318 |
| plan vs rules_redraw | the model's floor plan vs the rule arrangement through the same plan path | 22/22 (22) | 22 | 0.757 | 0.6243 | +0.1327 [+0.062, +0.2001] | 18/2/2 | 1.136/1.909 | 1.727/3.318 |
| plan_loop vs plan_loop_noimg | the picture of the saved drawing | 22/22 (22) | 22 | 0.7572 | 0.7585 | -0.0013 [-0.0172, +0.0174] | 3/14/5 | 0.909/0.545 | 1.273/1.545 |
| plan_loop vs plan_loop_norules | the house rules | 22/22 (22) | 22 | 0.7572 | 0.7216 | +0.0356 [-0.0232, +0.0823] | 13/5/4 | 0.909/1.727 | 1.273/1.227 |
| plan_loop vs plan_loop_nobrief | the analysis brief | 22/22 (22) | 22 | 0.7572 | 0.8034 | -0.0462 [-0.1025, +0.0007] | 8/5/9 | 0.909/1.091 | 1.273/1.636 |
| plan_loop vs plan_loop_housesel | structure-preserving delivery vs house score | 22/22 (22) | 22 | 0.7572 | 0.7558 | +0.0014 [+0.0, +0.0041] | 1/21/0 | 0.909/0.864 | 1.273/1.273 |
| plan_loop vs plan_loop_last | delivery rule vs the last version | 22/22 (22) | 22 | 0.7572 | 0.756 | +0.0011 [-0.0023, +0.0054] | 2/19/1 | 0.909/0.864 | 1.273/1.318 |
| plan vs rules | the model's floor plan vs the rule-based search | 22/22 (22) | 22 | 0.757 | 0.6237 | +0.1333 [+0.0643, +0.1992] | 18/2/2 | 1.136/2 | 1.727/3.591 |
| rules_redraw vs rules | redrawing the rule draft through the plan path | 22/22 (22) | 22 | 0.6243 | 0.6237 | +0.0006 [-0.0142, +0.0147] | 3/17/2 | 1.909/2 | 3.318/3.591 |
| rules_fix vs rules_redraw | deterministic house-rule repair | 22/22 (22) | 22 | 0.6243 | 0.6243 | +0.0 [+0.0, +0.0] | 0/22/0 | 1.909/1.909 | 3.318/3.318 |
| review vs rules_redraw | model review of the rule drawing | 22/22 (22) | 22 | 0.7043 | 0.6243 | +0.08 [+0.0414, +0.122] | 13/8/1 | 0.909/1.909 | 1.682/3.318 |
| plan_loop vs rules | ours vs the rule-based engine | 22/22 (22) | 22 | 0.7572 | 0.6237 | +0.1335 [+0.0688, +0.1986] | 18/2/2 | 0.909/2 | 1.273/3.591 |
| plan_loop vs direct_loop | ours vs the model drawing every wire itself (with loop) | 22/21 (22) | 21 | 0.7538 | 0.7224 | +0.0314 [-0.0145, +0.0715] | 13/3/5 | 0.952/2.286 | 1.333/1.286 |
| direct_loop vs direct | the loop for the direct-drawing baseline | 21/20 (22) | 20 | 0.7367 | 0.7221 | +0.0145 [+0.0004, +0.0363] | 4/16/0 | 2.4/7.65 | 1.35/1.35 |
| plan_loop vs elk | ours vs generic layered drawing | 22/22 (22) | 22 | 0.7572 | 0.2191 | +0.5381 [+0.4318, +0.6388] | 22/0/0 | 0.909/23.909 | 1.273/29.682 |
