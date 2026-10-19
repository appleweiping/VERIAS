| arm | DF DEV | DF TEST | DF ALL | verified | visible | J | bends | vs ref (ALL): mean diff [95% CI], W/T/L, p |
|---|---|---|---|---|---|---|---|---|
| Primary (LLM intent + skills) | 0.570 | 0.610 | 0.592 | 1.000 | 1.000 | 7.792 | 28.292 | reference |
| E3: no gate-side heuristic | 0.461 | 0.453 | 0.456 | 1.000 | 0.833 | 7.667 | 35.833 | -0.136 [-0.186, -0.090], 0/0/9, p=0.004 |
| E3: no mirror symmetry | 0.455 | 0.491 | 0.475 | 1.000 | 1.000 | 7.222 | 27.667 | -0.117 [-0.181, -0.055], 1/0/8, p=0.012 |
| E3: no row order | 0.549 | 0.651 | 0.605 | 1.000 | 0.889 | 9.778 | 27.889 | 0.013 [-0.020, 0.065], 2/4/3, p=0.812 |
| E3: no rail rows | 0.527 | 0.559 | 0.545 | 1.000 | 1.000 | 7.056 | 27.000 | -0.048 [-0.080, -0.015], 2/2/5, p=0.109 |
| E3: no rip-up and reroute | 0.565 | 0.616 | 0.593 | 1.000 | 0.944 | 10.056 | 25.000 | 0.001 [-0.009, 0.013], 1/6/2, p=1.000 |
| E3: no satellites/bands | 0.570 | 0.628 | 0.602 | 1.000 | 1.000 | 8.278 | 25.389 | 0.010 [0.000, 0.030], 1/8/0, p=- |

| arm | telescopic_ota | high_speed_comparator | double_tail_sense_amplifier | switched_capacitor_filter | telescopic_ota_with_bias | current_mirror_ota | cascode_current_mirror_ota | five_transistor_ota | sc_dc_dc_converter |
|---|---|---|---|---|---|---|---|---|---|
| Primary (LLM intent + skills) | 0.665 | 0.735 | 0.562 | 0.318 | 0.551 | 0.650 | 0.426 | 1.000 | 0.423 |
| E3: no gate-side heuristic | 0.573 | 0.624 | 0.414 | 0.232 | 0.289 | 0.501 | 0.317 | 0.750 | 0.405 |
| E3: no mirror symmetry | 0.645 | 0.496 | 0.340 | 0.340 | 0.299 | 0.562 | 0.307 | 0.902 | 0.387 |
| E3: no row order | 0.680 | 0.705 | 0.530 | 0.279 | 0.755 | 0.650 | 0.426 | 1.000 | 0.423 |
| E3: no rail rows | 0.559 | 0.650 | 0.569 | 0.329 | 0.486 | 0.574 | 0.431 | 1.000 | 0.307 |
| E3: no rip-up and reroute | 0.665 | 0.711 | 0.562 | 0.320 | 0.537 | 0.693 | 0.426 | 1.000 | 0.423 |
| E3: no satellites/bands | 0.665 | 0.735 | 0.562 | 0.318 | 0.640 | 0.650 | 0.426 | 1.000 | 0.423 |
