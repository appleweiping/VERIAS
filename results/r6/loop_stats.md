# Loop statistics (test split)

| arm | sessions | versions_mean | exact_version_share | revisions | revision_exact | revision_better_house | revision_dDF_mean | revision_dDF_up | revision_dDF_down | first_plan_honoured | label_rollbacks_mean | gate_mismatch_mean | port_side_mismatch_mean | plan_repairs_mean | plans_with_repairs | delivered_first_version | delivered_none | actions |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| plan_loop | 113 | 2.354 | 1.000 | 153 | 1.000 | 0.575 | -0.000 | 21 | 21 | 0.894 | 0.080 | 0.000 | 0.000 | 0.221 | 7 | 0.398 | 0 | {'revise': 153, 'accept': 95} |
| review | 113 | 3.920 | 1.000 | 330 | 1.000 | 0.385 | 0.051 | 86 | 24 | None | None | None | None | None | 0 | 0.018 | 0 | {'revise': 217, 'accept': 82} |
| direct_loop | 113 | 2.336 | 0.678 | 151 | 0.563 | 0.910 | 0.004 | 7 | 6 | None | None | None | None | None | 0 | 0.195 | 34 | {} |
| plan_loop_noimg | 33 | 2.576 | 1.000 | 52 | 1.000 | 0.462 | -0.006 | 5 | 7 | 0.818 | 0.091 | 0.000 | 0.000 | 0.030 | 1 | 0.545 | 0 | {'accept': 26, 'revise': 52} |
| plan_loop_norules | 33 | 2.364 | 1.000 | 45 | 1.000 | 0.400 | -0.010 | 1 | 5 | 0.697 | 0.273 | 0.000 | 0.000 | 0.061 | 1 | 0.485 | 0 | {'revise': 45, 'accept': 25} |
| plan_loop_nobrief | 33 | 2.636 | 1.000 | 54 | 1.000 | 0.500 | 0.009 | 8 | 11 | 0.788 | 0.121 | 0.000 | 0.000 | 1.758 | 4 | 0.455 | 0 | {'revise': 54, 'accept': 27} |
| plan_loop_tcl | 33 | 2.879 | 0.927 | 62 | 0.887 | 0.623 | -0.008 | 7 | 8 | 0.818 | 0.091 | 0.000 | 0.000 | 0.030 | 1 | 0.273 | 0 | {'edit': 24, 'accept': 27, 'revise': 38} |
| rules_fix | 113 | 2.673 | 1.000 | 189 | 1.000 | 0.291 | 0.004 | 24 | 12 | None | None | None | None | None | 0 | 0.027 | 0 | {'autofix:act': 76, 'autofix:none': 107} |
