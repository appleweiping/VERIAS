| arm | DF DEV | DF TEST | DF ALL | verified | visible | J | bends | vs ref (ALL): mean diff [95% CI], W/T/L, p |
|---|---|---|---|---|---|---|---|---|
| Rule intent | 0.575 | 0.666 | 0.626 | 1.000 | 1.000 | 5.222 | 35.139 | reference |
| LLM + skills (T=0, frozen) | 0.572 | 0.600 | 0.588 | 1.000 | 1.000 | 7.500 | 28.500 | -0.038 [-0.113, 0.037], 3/1/5, p=0.312 |
| LLM + skills (T=1, sample 1) | 0.574 | 0.622 | 0.601 | 1.000 | 1.000 | 9.139 | 28.556 | -0.025 [-0.112, 0.052], 3/1/5, p=0.742 |
| LLM + skills (T=1, sample 2) | 0.563 | 0.597 | 0.582 | 1.000 | 1.000 | 8.972 | 29.472 | -0.043 [-0.106, 0.017], 1/2/6, p=0.156 |

| arm | telescopic_ota | high_speed_comparator | double_tail_sense_amplifier | switched_capacitor_filter | telescopic_ota_with_bias | current_mirror_ota | cascode_current_mirror_ota | five_transistor_ota | sc_dc_dc_converter |
|---|---|---|---|---|---|---|---|---|---|
| Rule intent | 0.809 | 0.721 | 0.434 | 0.336 | 0.676 | 0.850 | 0.508 | 1.000 | 0.296 |
| LLM + skills (T=0, frozen) | 0.670 | 0.710 | 0.564 | 0.345 | 0.526 | 0.623 | 0.426 | 1.000 | 0.423 |
| LLM + skills (T=1, sample 1) | 0.699 | 0.739 | 0.575 | 0.283 | 0.666 | 0.541 | 0.479 | 1.000 | 0.423 |
| LLM + skills (T=1, sample 2) | 0.674 | 0.710 | 0.564 | 0.305 | 0.640 | 0.623 | 0.426 | 1.000 | 0.296 |
