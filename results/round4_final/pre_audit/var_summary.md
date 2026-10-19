| arm | DF DEV | DF TEST | DF ALL | verified | visible | J | bends | vs ref (ALL): mean diff [95% CI], W/T/L, p |
|---|---|---|---|---|---|---|---|---|
| Rule intent | 0.567 | 0.652 | 0.614 | 1.000 | 1.000 | 5.222 | 36.556 | reference |
| LLM + skills (T=0, frozen) | 0.572 | 0.578 | 0.575 | 1.000 | 1.000 | 7.389 | 30.444 | -0.039 [-0.104, 0.032], 3/0/6, p=0.250 |
| LLM + skills (T=1, sample 1) | 0.574 | 0.625 | 0.602 | 1.000 | 1.000 | 9.111 | 29.861 | -0.012 [-0.084, 0.055], 3/1/5, p=0.844 |
| LLM + skills (T=1, sample 2) | 0.570 | 0.575 | 0.573 | 1.000 | 1.000 | 8.833 | 31.500 | -0.041 [-0.089, 0.013], 1/1/7, p=0.109 |

| arm | telescopic_ota | high_speed_comparator | double_tail_sense_amplifier | switched_capacitor_filter | telescopic_ota_with_bias | current_mirror_ota | cascode_current_mirror_ota | five_transistor_ota | sc_dc_dc_converter |
|---|---|---|---|---|---|---|---|---|---|
| Rule intent | 0.776 | 0.721 | 0.434 | 0.336 | 0.676 | 0.781 | 0.508 | 1.000 | 0.296 |
| LLM + skills (T=0, frozen) | 0.670 | 0.710 | 0.564 | 0.345 | 0.526 | 0.623 | 0.373 | 0.944 | 0.423 |
| LLM + skills (T=1, sample 1) | 0.699 | 0.739 | 0.575 | 0.283 | 0.666 | 0.541 | 0.495 | 1.000 | 0.423 |
| LLM + skills (T=1, sample 2) | 0.701 | 0.710 | 0.564 | 0.305 | 0.640 | 0.623 | 0.373 | 0.944 | 0.296 |
