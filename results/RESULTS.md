## Table 1 — AnalogGenie tiers (exact %, crossings, bends, wirelength/dev, labels; readability over exact drawings)

| method | S(<=10) ex% | x | bends | WL/dev | lab | M(11-25) ex% | x | bends | WL/dev | lab | L(26-45) ex% | x | bends | WL/dev | lab | XL(>45) ex% | x | bends | WL/dev | lab |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Weave | 100 | 0.8 | 11.5 | 250 | 3.0 | 100 | 19.5 | 76.1 | 699 | 7.5 | 100 | 67.1 | 130.5 | 930 | 11.0 | 100 | 234.6 | 224.8 | 1167 | 12.6 |
| ELK | 100 | 1.3 | 17.5 | 276 | 0.0 | 100 | 37.2 | 81.8 | 721 | 0.0 | 100 | 125.2 | 141.8 | 1089 | 0.0 | 100 | 381.1 | 233.8 | 1555 | 0.0 |
| LLM-direct | 13 | 0.2 | 8.0 | 206 | 3.2 | 0 | -- | -- | -- | -- | 0 | -- | -- | -- | -- | 0 | -- | -- | -- | -- |
| EEschematic | 20 | 1.3 | 7.3 | 533 | 0.0 | 0 | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- | -- |
| Rules | 100 | 0.3 | 8.8 | 193 | 0.3 | 100 | 7.3 | 49.3 | 339 | 0.7 | 100 | 16.0 | 84.8 | 412 | 0.4 | 100 | 47.4 | 172.6 | 562 | 0.5 |
| Rules-BoN | 100 | 0.3 | 8.7 | 194 | 0.3 | 100 | 5.8 | 45.7 | 338 | 0.7 | 100 | 12.6 | 76.8 | 387 | 0.4 | 100 | 37.1 | 158.8 | 534 | 0.2 |
| ANCHOR (plan) | 100 | 0.2 | 7.5 | 178 | 0.8 | 100 | 5.8 | 43.4 | 325 | 3.6 | 100 | 13.4 | 79.2 | 394 | 5.0 | 100 | 42.4 | 166.6 | 550 | 5.5 |
| ANCHOR | 100 | 0.1 | 7.3 | 179 | 1.0 | 100 | 5.0 | 37.9 | 319 | 4.9 | 100 | 12.8 | 79.0 | 397 | 5.3 | 100 | 37.5 | 156.3 | 525 | 5.6 |

### Paired (both exact): ANCHOR vs baselines, all AG tiers

- vs Weave          crossings            n=107 ours 10.98 vs 61.79 better/worse 83/1 p=1.9e-15
- vs Weave          bends                n=107 ours 59.66 vs 96.88 better/worse 94/13 p=3.7e-17
- vs Weave          wirelength_per_dev   n=107 ours 334.52 vs 712.28 better/worse 96/11 p=5.9e-18
- vs Weave          area_per_dev         n=107 ours 33611.78 vs 42650.49 better/worse 80/27 p=1e-08
- vs ELK            crossings            n=107 ours 10.98 vs 106.45 better/worse 90/0 p=1.7e-16
- vs ELK            bends                n=107 ours 59.66 vs 104.76 better/worse 107/0 p=2.7e-19
- vs ELK            wirelength_per_dev   n=107 ours 334.52 vs 832.18 better/worse 104/3 p=4.9e-19
- vs ELK            area_per_dev         n=107 ours 33611.78 vs 36013.90 better/worse 59/48 p=0.098
- vs EEschematic    crossings            n=  3 ours 0.00 vs 1.33 better/worse 1/0 p=nan
- vs EEschematic    bends                n=  3 ours 2.00 vs 7.33 better/worse 3/0 p=nan
- vs EEschematic    wirelength_per_dev   n=  3 ours 126.48 vs 532.96 better/worse 3/0 p=nan
- vs EEschematic    area_per_dev         n=  3 ours 23007.41 vs 35454.44 better/worse 3/0 p=nan
- vs Rules          crossings            n=107 ours 10.98 vs 14.16 better/worse 60/10 p=5.3e-08
- vs Rules          bends                n=107 ours 59.66 vs 67.49 better/worse 72/12 p=4.4e-09
- vs Rules          wirelength_per_dev   n=107 ours 334.52 vs 354.06 better/worse 58/28 p=0.00055
- vs Rules          area_per_dev         n=107 ours 33611.78 vs 28453.06 better/worse 22/60 p=3.8e-07
- vs Rules-BoN      crossings            n=107 ours 10.98 vs 11.15 better/worse 40/27 p=0.36
- vs Rules-BoN      bends                n=107 ours 59.66 vs 62.01 better/worse 53/27 p=0.027
- vs Rules-BoN      wirelength_per_dev   n=107 ours 334.52 vs 342.60 better/worse 52/35 p=0.11
- vs Rules-BoN      area_per_dev         n=107 ours 33611.78 vs 28806.14 better/worse 27/57 p=6.5e-06
- vs ANCHOR (plan)  crossings            n=107 ours 10.98 vs 12.16 better/worse 36/17 p=0.05
- vs ANCHOR (plan)  bends                n=107 ours 59.66 vs 62.95 better/worse 40/24 p=0.01
- vs ANCHOR (plan)  wirelength_per_dev   n=107 ours 334.52 vs 338.91 better/worse 42/26 p=0.15
- vs ANCHOR (plan)  area_per_dev         n=107 ours 33611.78 vs 31630.64 better/worse 26/33 p=0.074

## Table 2 — ALIGN real designs

| method | n | exact% (strict) | exact% (no bulk) | crossings mean | crossings median | bends | WL/dev | conv |
|---|---|---|---|---|---|---|---|---|
| Weave | 33 | 91 | 94 | 99.5 | 3.0 | 53.6 | 729 | 0.38 |
| ELK | 33 | 100 | 100 | 207.7 | 4.0 | 74.6 | 890 | 0.65 |
| LLM-direct | 33 | 3 | 6 | 0.0 | 0.0 | 5.5 | 214 | 1.00 |
| Rules | 33 | 100 | 100 | 7.8 | 1.0 | 37.5 | 298 | 0.94 |
| Rules-BoN | 33 | 100 | 100 | 6.4 | 1.0 | 36.2 | 294 | 0.94 |
| ANCHOR (plan) | 33 | 100 | 100 | 4.9 | 0.0 | 32.0 | 267 | 0.93 |
| ANCHOR | 33 | 100 | 100 | 3.2 | 0.0 | 28.1 | 246 | 0.93 |
- ALIGN vs Weave: crossings n=31 better/worse 19/1 p=0.00015
- ALIGN vs ELK: crossings n=33 better/worse 20/0 p=8.8e-05
- ALIGN vs Rules-BoN: crossings n=33 better/worse 12/2 p=0.0057

## Table 3 — Circuits-LTSpice (generic, human references)

| method | n | exact% | crossings | bends | WL/dev | area/dev | labels | ref-agree |
|---|---|---|---|---|---|---|---|---|
| Human | 52 | 100 | 0.35 | 5.1 | 136 | 20001 | 2.0 | 1.000 |
| Weave | 52 | 100 | 0.10 | 6.7 | 82 | 13244 | 4.3 | 0.468 |
| ELK | 52 | 100 | 3.56 | 26.1 | 248 | 19873 | 0.0 | 0.500 |
| Rules | 52 | 100 | 0.52 | 15.6 | 177 | 20176 | 0.0 | 0.589 |
| Rules-BoN | 52 | 100 | 0.40 | 14.8 | 174 | 19991 | 0.0 | 0.597 |
| ANCHOR | 52 | 100 | 0.19 | 13.2 | 158 | 25016 | 0.7 | 0.593 |
- LT ANCHOR vs Weave crossings: n=52 ours 0.192 vs 0.096 ours lower/higher 3/6 p=0.42
- LT ANCHOR vs Weave bends: n=52 ours 13.231 vs 6.731 ours lower/higher 4/47 p=1.7e-07
- LT ANCHOR vs Weave ref_agree: n=52 ours 0.593 vs 0.468 ours lower/higher 17/31 p=0.0025
- LT ANCHOR vs ELK crossings: n=52 ours 0.192 vs 3.558 ours lower/higher 23/0 p=2.6e-05
- LT ANCHOR vs ELK bends: n=52 ours 13.231 vs 26.135 ours lower/higher 51/1 p=4.3e-10
- LT ANCHOR vs ELK ref_agree: n=52 ours 0.593 vs 0.500 ours lower/higher 13/33 p=0.0012
- LT ANCHOR vs Rules-BoN crossings: n=52 ours 0.192 vs 0.404 ours lower/higher 7/1 p=0.11
- LT ANCHOR vs Rules-BoN bends: n=52 ours 13.231 vs 14.827 ours lower/higher 26/10 p=0.039
- LT ANCHOR vs Rules-BoN ref_agree: n=52 ours 0.593 vs 0.597 ours lower/higher 18/17 p=0.88

## Table 4 — Ablations (AG subset, 15 S/M/L each)

| variant | n | exact% | crossings | bends | WL/dev | conv | labels |
|---|---|---|---|---|---|---|---|
| ANCHOR (full) | 45 | 100 | 6.09 | 42.4 | 304 | 0.918 | 3.8 |
| - critic (plan only) | 45 | 100 | 6.36 | 44.2 | 301 | 0.932 | 3.1 |
| - visual (text critic) | 45 | 100 | 6.24 | 43.1 | 300 | 0.937 | 2.8 |
| - structure hints | 45 | 100 | 5.38 | 41.3 | 300 | 0.927 | 4.0 |
| - rail roles | 45 | 100 | 5.53 | 40.9 | 300 | 0.925 | 4.0 |
| - block constraints | 45 | 100 | 6.07 | 40.9 | 302 | 0.933 | 3.5 |
| Rules-BoN (matched budget) | 45 | 100 | 6.49 | 45.2 | 306 | 0.960 | 0.3 |
| Rules | 45 | 100 | 8.00 | 48.7 | 318 | 0.956 | 0.3 |
| Rules - symmetry | 45 | 100 | 7.76 | 46.7 | 299 | 0.897 | 0.3 |
| Rules - rip-up&reroute | 45 | 100 | 11.18 | 45.1 | 296 | 0.955 | 0.3 |
| Rules - gate-side search | 45 | 100 | 7.31 | 48.8 | 315 | 0.957 | 0.3 |
| Rules - islands | 45 | 100 | 8.22 | 49.1 | 320 | 0.958 | 0.0 |

## Table 5 — LLM backbones (AG subset)

| backbone | method | n | exact% | crossings | bends | calls | tokens in | tokens out | LLM s |
|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5-20251001 | ANCHOR (no hints) | 45 | 100 | 6.07 | 43.7 | 3.0 | 7176 | 3359 | 14.7 |
| claude-haiku-4-5-20251001 | ANCHOR (plan) | 45 | 100 | 7.36 | 45.2 | 1.0 | 1193 | 974 | 0.0 |
| claude-haiku-4-5-20251001 | ANCHOR | 45 | 100 | 6.47 | 43.2 | 3.0 | 7286 | 3420 | 16.8 |
| claude-sonnet-5 | ANCHOR (plan) | 45 | 100 | 6.36 | 44.2 | 1.0 | 1193 | 1018 | 0.0 |
| claude-sonnet-5 | ANCHOR | 45 | 100 | 6.09 | 42.4 | 3.0 | 7536 | 3246 | 21.4 |
| claude-sonnet-5 | LLM-direct | 45 | 4 | 0.50 | 6.5 | 1.0 | 1460 | 2175 | 11.8 |
| deepseek-chat | ANCHOR (text critic) | 45 | 100 | 5.02 | 38.0 | 3.0 | 4868 | 3135 | 4.8 |
| deepseek-chat | ANCHOR (plan) | 45 | 100 | 5.44 | 38.9 | 1.0 | 1120 | 992 | 0.0 |
| gpt-6-astra | ANCHOR | 45 | 100 | 4.89 | 36.1 | 3.0 | 23540 | 7570 | 153.4 |
| gpt-6-astra | LLM-direct | 45 | 13 | 0.67 | 3.2 | 1.0 | 5951 | 4394 | 0.0 |

## Table 6 — Name robustness (anonymized nets) vs original names, same circuits

| method | names | n | exact% | crossings | bends | conv | signal flow | rail orient. |
|---|---|---|---|---|---|---|---|---|
| Rules | original | 45 | 100 | 8.00 | 48.7 | 0.956 | 0.92 | 1.00 |
| Rules | anonymized | 45 | 100 | 8.36 | 56.1 | 0.865 | 0.53 | 1.00 |
| Rules-BoN | original | 45 | 100 | 6.49 | 45.2 | 0.960 | 0.95 | 1.00 |
| Rules-BoN | anonymized | 45 | 100 | 6.22 | 52.5 | 0.862 | 0.44 | 1.00 |
| ANCHOR | original | 45 | 100 | 6.09 | 42.4 | 0.918 | 0.86 | 1.00 |
| ANCHOR | anonymized | 45 | 100 | 8.29 | 56.1 | 0.876 | 0.62 | 1.00 |
- anon ANCHOR vs Rules-BoN crossings: n=45 ours 8.289 vs 6.222 ours lower/higher 3/21 p=0.00029
- anon ANCHOR vs Rules-BoN bends: n=45 ours 56.067 vs 52.489 ours lower/higher 8/27 p=0.011
- anon ANCHOR vs Rules-BoN convention_score: n=45 ours 0.876 vs 0.862 ours lower/higher 7/12 p=0.35
- anon ANCHOR vs Rules-BoN conv_signal_flow: n=36 ours 0.625 vs 0.444 ours lower/higher 3/10 p=0.092
- anon ANCHOR vs Rules crossings: n=45 ours 8.289 vs 8.356 ours lower/higher 14/11 p=0.79
- anon ANCHOR vs Rules bends: n=45 ours 56.067 vs 56.067 ours lower/higher 16/14 p=0.84
- anon ANCHOR vs Rules convention_score: n=45 ours 0.876 vs 0.865 ours lower/higher 8/7 p=0.57
- anon ANCHOR vs Rules conv_signal_flow: n=36 ours 0.625 vs 0.528 ours lower/higher 0/4 p=nan
- ANCHOR anonymized vs original crossings: n=45 anon 8.289 vs orig 6.089 anon lower/higher 5/27 p=3.8e-05
- ANCHOR anonymized vs original conv_signal_flow: n=36 anon 0.625 vs orig 0.861 anon lower/higher 12/3 p=0.017
- Rules-BoN anonymized vs original crossings: n=45 anon 6.222 vs orig 6.489 anon lower/higher 15/16 p=0.72
- Rules-BoN anonymized vs original conv_signal_flow: n=36 anon 0.444 vs orig 0.951 anon lower/higher 19/0 p=2e-05

## Table 7 — Visual round-trip (VLM reads only the image; bulk-agnostic)

| method | reader | n | exact% | conn. F1 | GED sim |
|---|---|---|---|---|---|
| ANCHOR | claude-opus-5-5 | 60 | 12 | 0.439 | 67.4 |
| ANCHOR | gpt-6-astra | 60 | 40 | 0.610 | 76.9 |
| ELK | claude-opus-5-5 | 60 | 0 | 0.306 | 58.7 |
| ELK | gpt-6-astra | 60 | 20 | 0.477 | 67.2 |
| Rules-BoN | claude-opus-5-5 | 60 | 12 | 0.437 | 66.8 |
| Rules-BoN | gpt-6-astra | 60 | 42 | 0.604 | 76.2 |
| Weave | claude-opus-5-5 | 60 | 2 | 0.363 | 62.7 |
| Weave | gpt-6-astra | 60 | 23 | 0.491 | 67.9 |
- VRT claude-opus-5-5 ANCHOR vs Weave vrt_f1: n=60 ours 0.439 vs 0.363 better/worse 35/23 p=0.038
- VRT claude-opus-5-5 ANCHOR vs Weave vrt_ged: n=60 ours 67.421 vs 62.682 better/worse 41/17 p=0.004
- VRT claude-opus-5-5 ANCHOR vs ELK vrt_f1: n=60 ours 0.439 vs 0.306 better/worse 44/15 p=1.7e-05
- VRT claude-opus-5-5 ANCHOR vs ELK vrt_ged: n=60 ours 67.421 vs 58.708 better/worse 45/14 p=3.2e-07
- VRT claude-opus-5-5 ANCHOR vs Rules-BoN vrt_f1: n=60 ours 0.439 vs 0.437 better/worse 20/24 p=0.96
- VRT claude-opus-5-5 ANCHOR vs Rules-BoN vrt_ged: n=60 ours 67.421 vs 66.802 better/worse 23/23 p=0.57
- VRT gpt-6-astra ANCHOR vs Weave vrt_f1: n=60 ours 0.610 vs 0.491 better/worse 35/11 p=0.00091
- VRT gpt-6-astra ANCHOR vs Weave vrt_ged: n=60 ours 76.932 vs 67.943 better/worse 38/9 p=1.8e-05
- VRT gpt-6-astra ANCHOR vs ELK vrt_f1: n=60 ours 0.610 vs 0.477 better/worse 37/11 p=0.00017
- VRT gpt-6-astra ANCHOR vs ELK vrt_ged: n=60 ours 76.932 vs 67.246 better/worse 38/10 p=9.4e-06
- VRT gpt-6-astra ANCHOR vs Rules-BoN vrt_f1: n=60 ours 0.610 vs 0.604 better/worse 17/16 p=0.72
- VRT gpt-6-astra ANCHOR vs Rules-BoN vrt_ged: n=60 ours 76.932 vs 76.193 better/worse 19/14 p=0.54

## Table 8 — Blind pairwise preference (ANCHOR win rate; ties count 0.5; both orders)

| comparison | judge | n | win rate | 95% CI (sign test on decisive) |
|---|---|---|---|---|
| agent_vis>elk | gpt-6-astra | 90 | 99.4% | [96, 100]% (w/l 89/0) |
| agent_vis>elk | grok-4.6 | 90 | 65.6% | [76, 98]% (w/l 31/3) |
| agent_vis>rules_bon | gpt-6-astra | 90 | 49.7% | [36, 64]% (w/l 26/26) |
| agent_vis>rules_bon | grok-4.6 | 90 | 53.6% | [44, 80]% (w/l 19/11) |
| agent_vis>weave | gpt-6-astra | 90 | 100.0% | [96, 100]% (w/l 90/0) |
| agent_vis>weave | grok-4.6 | 90 | 77.8% | [90, 100]% (w/l 51/1) |

## Table 9 — Cost per schematic (ANCHOR, Sonnet 5) and runtime

| tier | LLM calls | tokens in | tokens out | LLM latency s | total wall s (ours) | Weave s | Rules s |
|---|---|---|---|---|---|---|---|
| S(<=10) | 3.0 | 4769 | 1487 | 2.5 | 6.8 | 0.9 | 0.6 |
| M(11-25) | 3.0 | 8398 | 3681 | 17.8 | 73.7 | 6.6 | 21.1 |
| L(26-45) | 3.0 | 9074 | 4664 | 45.6 | 279.7 | 20.8 | 74.6 |
| XL(>45) | 3.0 | 10038 | 5635 | 92.4 | 3232.6 | 753.8 | 1228.8 |