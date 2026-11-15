# Loop statistics (test split)

| arm | sessions | versions_mean | exact_version_share | revisions | revision_exact | revision_better_house | revision_dDF_mean | revision_dDF_up | revision_dDF_down | first_plan_honoured | label_rollbacks_mean | gate_mismatch_mean | port_side_mismatch_mean | plan_repairs_mean | plans_with_repairs | delivered_first_version | delivered_none | actions |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| plan_loop | 113 | 1.947 | 1.000 | 107 | 1.000 | 0.692 | -0.018 | 17 | 21 | 0.867 | 0.150 | 0.000 | 0.000 | 0.938 | 11 | 0.513 | 0 | {'revise': 107, 'accept': 106} |
| direct_loop | 72 | 2.347 | 0.964 | 97 | 0.990 | 0.677 | -0.008 | 13 | 16 | None | None | None | None | None | 0 | 0.347 | 1 | {} |
| plan_loop_noimg | 113 | 1.814 | 1.000 | 92 | 1.000 | 0.696 | -0.009 | 13 | 16 | 0.867 | 0.150 | 0.000 | 0.000 | 0.938 | 11 | 0.566 | 0 | {'revise': 92, 'accept': 108} |
| plan_loop_norules | 113 | 1.814 | 0.998 | 92 | 0.989 | 0.533 | -0.009 | 11 | 19 | 0.823 | 0.221 | 0.000 | 0.000 | 0.956 | 13 | 0.637 | 0 | {'revise': 92, 'accept': 108} |
| plan_loop_nobrief | 112 | 2.036 | 0.993 | 116 | 0.974 | 0.637 | -0.008 | 20 | 17 | 0.848 | 0.179 | 0.000 | 0.000 | 2.411 | 18 | 0.562 | 0 | {'revise': 116, 'accept': 102} |
