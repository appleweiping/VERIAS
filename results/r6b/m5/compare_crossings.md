# Paired comparisons (crossings; exact on both; tie band 0.01)

| A vs B | what | exact A/B (of n) | n | mean A | mean B | diff [95% CI] | W/T/L | warnings A/B | crossings A/B |
|---|---|---|---|---|---|---|---|---|---|
| plan_loop vs plan | the review loop (feedback on the saved drawing) over the first plan | 22/22 (22) | 22 | 1.2727 | 1.7273 | -0.4545 [-0.9091, -0.0455] | 5/16/1 | 0.909/1.136 | 1.273/1.727 |
| plan_loop vs plan_loop_planonly | edit operations (vs whole-plan revisions only = round-6 loop) | 22/22 (22) | 22 | 1.2727 | 1.6364 | -0.3636 [-0.8182, +0.0455] | 6/15/1 | 0.909/0.5 | 1.273/1.636 |
| plan_loop vs plan_bo4 | feedback vs the same number of independent model samples | 22/22 (22) | 22 | 1.2727 | 1.8182 | -0.5455 [-1.3636, +0.0455] | 6/14/2 | 0.909/0.727 | 1.273/1.818 |
| plan_bo2_loop2 vs plan_bo4 | two samples + two review rounds vs four samples (same four model calls) | 22/22 (22) | 22 | 1.5909 | 1.8182 | -0.2273 [-1.0455, +0.3182] | 1/19/2 | 0.682/0.727 | 1.591/1.818 |
| plan_bo2_loop2 vs plan_loop | two samples before the review vs one (loop budget minus one round) | 22/22 (22) | 22 | 1.5909 | 1.2727 | +0.3182 [-0.0455, +0.7273] | 2/15/5 | 0.682/0.909 | 1.591/1.273 |
| plan_bo4 vs rules_redraw | four model plans vs the rule arrangement, both through the plan path | 22/22 (22) | 22 | 1.8182 | 3.3182 | -1.5 [-2.6364, -0.4545] | 12/9/1 | 0.727/1.909 | 1.818/3.318 |
| plan vs rules_redraw | the model's floor plan vs the rule arrangement through the same plan path | 22/22 (22) | 22 | 1.7273 | 3.3182 | -1.5909 [-2.9091, -0.4091] | 12/9/1 | 1.136/1.909 | 1.727/3.318 |
| plan_loop vs plan_loop_noimg | the picture of the saved drawing | 22/22 (22) | 22 | 1.2727 | 1.5455 | -0.2727 [-0.6364, +0.0455] | 4/17/1 | 0.909/0.545 | 1.273/1.545 |
| plan_loop vs plan_loop_norules | the house rules | 22/22 (22) | 22 | 1.2727 | 1.2273 | +0.0455 [-0.5, +0.6364] | 5/13/4 | 0.909/1.727 | 1.273/1.227 |
| plan_loop vs plan_loop_nobrief | the analysis brief | 22/22 (22) | 22 | 1.2727 | 1.6364 | -0.3636 [-0.9091, +0.1364] | 6/13/3 | 0.909/1.091 | 1.273/1.636 |
| plan_loop vs plan_loop_housesel | structure-preserving delivery vs house score | 22/22 (22) | 22 | 1.2727 | 1.2727 | +0 [+0, +0] | 0/22/0 | 0.909/0.864 | 1.273/1.273 |
| plan_loop vs plan_loop_last | delivery rule vs the last version | 22/22 (22) | 22 | 1.2727 | 1.3182 | -0.0455 [-0.1364, +0] | 1/21/0 | 0.909/0.864 | 1.273/1.318 |
| plan vs rules | the model's floor plan vs the rule-based search | 22/22 (22) | 22 | 1.7273 | 3.5909 | -1.8636 [-3.1818, -0.7273] | 13/8/1 | 1.136/2 | 1.727/3.591 |
| rules_redraw vs rules | redrawing the rule draft through the plan path | 22/22 (22) | 22 | 3.3182 | 3.5909 | -0.2727 [-0.8182, +0.1364] | 4/17/1 | 1.909/2 | 3.318/3.591 |
| rules_fix vs rules_redraw | deterministic house-rule repair | 22/22 (22) | 22 | 3.3182 | 3.3182 | +0 [+0, +0] | 0/22/0 | 1.909/1.909 | 3.318/3.318 |
| review vs rules_redraw | model review of the rule drawing | 22/22 (22) | 22 | 1.6818 | 3.3182 | -1.6364 [-2.8636, -0.5909] | 10/11/1 | 0.909/1.909 | 1.682/3.318 |
| plan_loop vs rules | ours vs the rule-based engine | 22/22 (22) | 22 | 1.2727 | 3.5909 | -2.3182 [-3.7727, -1.1364] | 13/9/0 | 0.909/2 | 1.273/3.591 |
| plan_loop vs direct_loop | ours vs the model drawing every wire itself (with loop) | 22/21 (22) | 21 | 1.3333 | 1.2857 | +0.0476 [-0.4762, +0.5714] | 6/10/5 | 0.952/2.286 | 1.333/1.286 |
| direct_loop vs direct | the loop for the direct-drawing baseline | 21/20 (22) | 20 | 1.35 | 1.35 | +0 [+0, +0] | 0/20/0 | 2.4/7.65 | 1.35/1.35 |
| plan_loop vs elk | ours vs generic layered drawing | 22/22 (22) | 22 | 1.2727 | 29.6818 | -28.4091 [-48.1818, -14] | 18/4/0 | 0.909/23.909 | 1.273/29.682 |
