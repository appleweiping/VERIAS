# Backbone pilot (5 dev pairs: ag-1446, ag-972, ag-1077, ag-1474, ag-1211)

DF-X version 2 (the endpoint); failures count 0. Same code for every backbone (the method and harness files are identical between the run commits); only the model profile differs.

| backbone | arm | n | deliverable | DF_X_all | calls | out_tokens | Valid % | S_cross | S_bend | S_rel | S_orient | code |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| opus55 | llm_draft_loop | 5 | 5/5 | 0.566 | 2.600 | 19394 | 100 | 0.800 | 0.559 | 0.488 | 0.591 | 83eefe70 |
| opus55 | draft_only@llm_draft_loop | 5 | 5/5 | 0.540 | 1.200 | 17897 | 100 | 0.733 | 0.647 | 0.499 | 0.571 | 83eefe70 |
| opus55 | draft_plan_only@llm_draft_loop | 5 | 5/5 | 0.561 | 1.200 | 17897 | 100 | 0.617 | 0.495 | 0.489 | 0.567 | 83eefe70 |
| opus55 | llm_direct | 5 | 5/5 | 0.528 | 1.600 | 16469 | 100 | 0.600 | 0.758 | 0.480 | 0.657 | 83eefe70 |
| opus55 | amschem | 5 | 5/5 | 0.581 | 7.000 | 36822 | 100 | 0.400 | 0.690 | 0.503 | 0.469 | 1ae03573 |
| sonnet55 | llm_draft_loop | 5 | 5/5 | 0.548 | 3.800 | 22149 | 100 | 0.600 | 0.552 | 0.531 | 0.527 | 029c670a |
| sonnet55 | draft_only@llm_draft_loop | 5 | 5/5 | 0.522 | 2.200 | 21335 | 100 | 0.600 | 0.557 | 0.553 | 0.547 | 029c670a |
| sonnet55 | draft_plan_only@llm_draft_loop | 5 | 5/5 | 0.592 | 2.200 | 21335 | 100 | 0.267 | 0.513 | 0.540 | 0.506 | 029c670a |
| sonnet55 | llm_direct | 5 | 5/5 | 0.458 | 2.000 | 21862 | 100 | 0.400 | 0.354 | 0.574 | 0.538 | 029c670a |
| sonnet55 | amschem | 5 | 5/5 | 0.459 | 7.000 | 31648 | 100 | 0.200 | 0.520 | 0.490 | 0.551 | 1ae03573 |
| haiku55 | llm_draft_loop | 5 | 5/5 | 0.390 | 4.600 | 94992 | 100 | 0.600 | 0.150 | 0.462 | 0.569 | 029c670a |
| haiku55 | draft_only@llm_draft_loop | 5 | 5/5 | 0.390 | 2.400 | 88402 | 100 | 0.600 | 0.150 | 0.462 | 0.569 | 029c670a |
| haiku55 | draft_plan_only@llm_draft_loop | 5 | 5/5 | 0.420 | 2.400 | 88402 | 100 | 0.400 | 0.446 | 0.476 | 0.597 | 029c670a |
| haiku55 | llm_direct | 5 | 5/5 | 0.448 | 2.200 | 89734 | 100 | 0.600 | 0.075 | 0.448 | 0.603 | 029c670a |
| haiku55 | amschem | 5 | 5/5 | 0.436 | 7.400 | 104383 | 100 | 0.600 | 0.366 | 0.511 | 0.544 | 1ae03573 |

## Paired, within a backbone (ours minus the arm; wins/ties/losses for ours)

| backbone | difference | n | mean | w/t/l |
|---|---|---|---|---|
| opus55 | llm_draft_loop − draft_only@llm_draft_loop | 5 | +0.026 | 2/3/0 |
| opus55 | llm_draft_loop − draft_plan_only@llm_draft_loop | 5 | +0.005 | 2/2/1 |
| opus55 | llm_draft_loop − llm_direct | 5 | +0.038 | 3/0/2 |
| opus55 | llm_draft_loop − amschem | 5 | -0.015 | 2/0/3 |
| sonnet55 | llm_draft_loop − draft_only@llm_draft_loop | 5 | +0.027 | 3/2/0 |
| sonnet55 | llm_draft_loop − draft_plan_only@llm_draft_loop | 5 | -0.043 | 1/2/2 |
| sonnet55 | llm_draft_loop − llm_direct | 5 | +0.091 | 4/0/1 |
| sonnet55 | llm_draft_loop − amschem | 5 | +0.089 | 5/0/0 |
| haiku55 | llm_draft_loop − draft_only@llm_draft_loop | 5 | +0.000 | 0/5/0 |
| haiku55 | llm_draft_loop − draft_plan_only@llm_draft_loop | 5 | -0.029 | 0/0/5 |
| haiku55 | llm_draft_loop − llm_direct | 5 | -0.057 | 1/0/4 |
| haiku55 | llm_draft_loop − amschem | 5 | -0.046 | 2/0/3 |

Five pairs is a pilot: it shows whether the ordering of the arms survives a change of backbone, not a significant difference.
