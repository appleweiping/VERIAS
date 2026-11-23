# B3: ALIGN designs, reference-free (data/r8_align/manifest.json)

Root `runs/r8_b3_c4d5a81c`. Delivered drawings only for the counts; failures (no record, an error, not deliverable) stay in every denominator. 'view hierarchical' = the designs as shipped (cells kept).

| group | arm | pairs | ran | deliverable | valid | crossings | bends | R_overlap | util | time_s | calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all | llm_draft | 50 | 48 | 48 | 48 | 0.25 | 10 | 0 | 0.212 | 659.465 | 1.292 |
| all | draft_only | 50 | 48 | 48 | 48 | 0.354 | 12.25 | 0 | 0.211 | 12.13 | 1.292 |
| all | llm_draft-nosel | 50 | 48 | 48 | 48 | 1.021 | 19.958 | 0 | 0.203 | 357.358 | 1.292 |
| all | llm_direct | 50 | 38 | 38 | 38 | 0.447 | 10.632 | 0 | 0.216 | 110.871 | 1.316 |
| all | amschem | 50 | 38 | 38 | 38 | 3.053 | 13.395 | 0 | 0.206 | 285.219 | 6.684 |
| all | amschem_direct | 50 | 38 | 35 | 35 | 0.314 | 4.971 | 0 | 0.223 | 41.891 | 1 |
| all | amschem_direct_fewshot | 50 | 38 | 35 | 35 | 0.114 | 4.143 | 0 | 0.242 | 50.42 | 1 |
| all | rules | 50 | 50 | 43 | 43 | 3.93 | 32.07 | 0 | 0.252 | 64.911 | – |
| all | prior | 50 | 50 | 43 | 43 | 6.372 | 45.256 | 0 | 0.245 | 72.04 | – |
| all | elk | 50 | 50 | 38 | 38 | 10319 | 132.026 | 0 | 0.194 | 55.551 | – |
| all | vb_planner | 50 | 50 | 33 | 33 | 0 | 0 | 0 | 0.191 | 16.12 | – |
| all | ac_shelf | 50 | 50 | 39 | 39 | 0 | 0 | 0 | 0.209 | 15.374 | – |
| all | weave | 50 | 50 | 44 | 44 | 263.909 | 92 | 0 | 0.137 | 23.035 | – |
| view hierarchical | llm_draft | 39 | 38 | 38 | 38 | 0.316 | 7.684 | 0 | 0.216 | 660.787 | 1.289 |
| view hierarchical | draft_only | 39 | 38 | 38 | 38 | 0.368 | 9.974 | 0 | 0.211 | 13.188 | 1.289 |
| view hierarchical | llm_draft-nosel | 39 | 38 | 38 | 38 | 0.842 | 13.868 | 0 | 0.209 | 425.682 | 1.289 |
| view hierarchical | llm_direct | 39 | 38 | 38 | 38 | 0.447 | 10.632 | 0 | 0.216 | 110.871 | 1.316 |
| view hierarchical | amschem | 39 | 38 | 38 | 38 | 3.053 | 13.395 | 0 | 0.206 | 285.219 | 6.684 |
| view hierarchical | amschem_direct | 39 | 38 | 35 | 35 | 0.314 | 4.971 | 0 | 0.223 | 41.891 | 1 |
| view hierarchical | amschem_direct_fewshot | 39 | 38 | 35 | 35 | 0.114 | 4.143 | 0 | 0.242 | 50.42 | 1 |
| view hierarchical | rules | 39 | 39 | 34 | 34 | 1.882 | 22.029 | 0 | 0.257 | 55.673 | – |
| view hierarchical | prior | 39 | 39 | 34 | 34 | 1.618 | 21.059 | 0 | 0.255 | 55.18 | – |
| view hierarchical | elk | 39 | 39 | 28 | 28 | 11.036 | 27.071 | 0 | 0.213 | 33.104 | – |
| view hierarchical | vb_planner | 39 | 39 | 27 | 27 | 0 | 0 | 0 | 0.194 | 17.58 | – |
| view hierarchical | ac_shelf | 39 | 39 | 28 | 28 | 0 | 0 | 0 | 0.227 | 17.623 | – |
| view hierarchical | weave | 39 | 39 | 35 | 35 | 270.771 | 92.971 | 0 | 0.142 | 15.715 | – |
| view flattened | llm_draft | 11 | 10 | 10 | 10 | 0 | 18.8 | 0 | 0.197 | 654.443 | 1.3 |
| view flattened | draft_only | 11 | 10 | 10 | 10 | 0.3 | 20.9 | 0 | 0.21 | 8.112 | 1.3 |
| view flattened | llm_draft-nosel | 11 | 10 | 10 | 10 | 1.7 | 43.1 | 0 | 0.181 | 97.725 | 1.3 |
| view flattened | llm_direct | 11 | 0 | 0 | 0 | – | – | – | – | – | – |
| view flattened | amschem | 11 | 0 | 0 | 0 | – | – | – | – | – | – |
| view flattened | amschem_direct | 11 | 0 | 0 | 0 | – | – | – | – | – | – |
| view flattened | amschem_direct_fewshot | 11 | 0 | 0 | 0 | – | – | – | – | – | – |
| view flattened | rules | 11 | 11 | 9 | 9 | 11.667 | 70 | 0 | 0.233 | 97.665 | – |
| view flattened | prior | 11 | 11 | 9 | 9 | 24.333 | 136.667 | 0 | 0.207 | 131.815 | – |
| view flattened | elk | 11 | 11 | 10 | 10 | 39181.3 | 425.9 | 0 | 0.139 | 135.137 | – |
| view flattened | vb_planner | 11 | 11 | 6 | 6 | 0 | 0 | 0 | 0.179 | 10.946 | – |
| view flattened | ac_shelf | 11 | 11 | 11 | 11 | 0 | 0 | 0 | 0.164 | 7.402 | – |
| view flattened | weave | 11 | 11 | 9 | 9 | 237.222 | 88.222 | 0 | 0.116 | 48.986 | – |
| size <=10 | llm_draft | 25 | 25 | 25 | 25 | 0 | 5.52 | 0 | 0.267 | 145.047 | 1.08 |
| size <=10 | draft_only | 25 | 25 | 25 | 25 | 0 | 6.08 | 0 | 0.256 | 6.09 | 1.08 |
| size <=10 | llm_draft-nosel | 25 | 25 | 25 | 25 | 0.2 | 8.36 | 0 | 0.262 | 62.967 | 1.08 |
| size <=10 | llm_direct | 25 | 22 | 22 | 22 | 0 | 6.955 | 0 | 0.259 | 58.759 | 1.136 |
| size <=10 | amschem | 25 | 22 | 22 | 22 | 0.273 | 6.545 | 0 | 0.252 | 157.439 | 6.545 |
| size <=10 | amschem_direct | 25 | 22 | 21 | 21 | 0.429 | 5.095 | 0 | 0.265 | 26.715 | 1 |
| size <=10 | amschem_direct_fewshot | 25 | 22 | 21 | 21 | 0 | 3.857 | 0 | 0.273 | 28.293 | 1 |
| size <=10 | rules | 25 | 25 | 24 | 24 | 0.667 | 12.167 | 0 | 0.303 | 9.008 | – |
| size <=10 | prior | 25 | 25 | 24 | 24 | 0.583 | 11.333 | 0 | 0.294 | 7.767 | – |
| size <=10 | elk | 25 | 25 | 22 | 22 | 3.136 | 17.455 | 0 | 0.228 | 1.536 | – |
| size <=10 | vb_planner | 25 | 25 | 21 | 21 | 0 | 0 | 0 | 0.197 | 0.955 | – |
| size <=10 | ac_shelf | 25 | 25 | 22 | 22 | 0 | 0 | 0 | 0.226 | 0.977 | – |
| size <=10 | weave | 25 | 25 | 23 | 23 | 6.652 | 23.609 | 0 | 0.177 | 1.354 | – |
| size 11-25 | llm_draft | 14 | 14 | 14 | 14 | 0.786 | 10.071 | 0 | 0.179 | 708.258 | 1.714 |
| size 11-25 | draft_only | 14 | 14 | 14 | 14 | 1.143 | 12.429 | 0 | 0.189 | 26.383 | 1.714 |
| size 11-25 | llm_draft-nosel | 14 | 14 | 14 | 14 | 1.214 | 20 | 0 | 0.17 | 371.381 | 1.714 |
| size 11-25 | llm_direct | 14 | 11 | 11 | 11 | 1.455 | 14 | 0 | 0.169 | 156.618 | 1.636 |
| size 11-25 | amschem | 14 | 11 | 11 | 11 | 6.364 | 16.636 | 0 | 0.163 | 369.969 | 6.727 |
| size 11-25 | amschem_direct | 14 | 11 | 9 | 9 | 0.222 | 4.222 | 0 | 0.188 | 61.632 | 1 |
| size 11-25 | amschem_direct_fewshot | 14 | 11 | 10 | 10 | 0.4 | 6.1 | 0 | 0.23 | 70.694 | 1 |
| size 11-25 | rules | 14 | 14 | 11 | 11 | 2.909 | 25.273 | 0 | 0.226 | 45.924 | – |
| size 11-25 | prior | 14 | 14 | 12 | 12 | 2.583 | 24.5 | 0 | 0.214 | 32.924 | – |
| size 11-25 | elk | 14 | 14 | 11 | 11 | 17.727 | 45.545 | 0 | 0.178 | 5.954 | – |
| size 11-25 | vb_planner | 14 | 14 | 10 | 10 | 0 | 0 | 0 | 0.178 | 4.818 | – |
| size 11-25 | ac_shelf | 14 | 14 | 11 | 11 | 0 | 0 | 0 | 0.205 | 4.907 | – |
| size 11-25 | weave | 14 | 14 | 14 | 14 | 520.429 | 158.857 | 0 | 0.097 | 3.226 | – |
| size 26-63 | llm_draft | 7 | 7 | 7 | 7 | 0.143 | 23 | 0 | 0.109 | 916.953 | 1.143 |
| size 26-63 | draft_only | 7 | 7 | 7 | 7 | 0.143 | 31.714 | 0 | 0.119 | 4.861 | 1.143 |
| size 26-63 | llm_draft-nosel | 7 | 7 | 7 | 7 | 3.143 | 40 | 0 | 0.102 | 381.849 | 1.143 |
| size 26-63 | llm_direct | 7 | 4 | 4 | 4 | 0.25 | 16.75 | 0 | 0.151 | 255.625 | 1.5 |
| size 26-63 | amschem | 7 | 4 | 4 | 4 | 0.75 | 37.5 | 0 | 0.113 | 570.748 | 7.25 |
| size 26-63 | amschem_direct | 7 | 4 | 4 | 4 | 0 | 7.25 | 0 | 0.116 | 63.795 | 1 |
| size 26-63 | amschem_direct_fewshot | 7 | 4 | 3 | 3 | 0 | 1 | 0 | 0.117 | 96.455 | 1 |
| size 26-63 | rules | 7 | 7 | 6 | 6 | 13.667 | 82.167 | 0 | 0.145 | 39.374 | – |
| size 26-63 | prior | 7 | 7 | 6 | 6 | 15.667 | 95.5 | 0 | 0.143 | 45.457 | – |
| size 26-63 | elk | 7 | 7 | 4 | 4 | 931.5 | 162.75 | 0 | 0.097 | 72.699 | – |
| size 26-63 | vb_planner | 7 | 7 | 2 | 2 | 0 | 0 | 0 | 0.195 | 0.354 | – |
| size 26-63 | ac_shelf | 7 | 7 | 4 | 4 | 0 | 0 | 0 | 0.156 | 0.356 | – |
| size 26-63 | weave | 7 | 7 | 7 | 7 | 596.143 | 183 | 0 | 0.082 | 5.066 | – |
| size >63 | llm_draft | 4 | 2 | 2 | 2 | 0 | 20 | 0 | 0.119 | 5846.94 | 1.5 |
| size >63 | draft_only | 4 | 2 | 2 | 2 | 0 | 20 | 0 | 0.119 | 13.31 | 1.5 |
| size >63 | llm_draft-nosel | 4 | 2 | 2 | 2 | 2.5 | 94.5 | 0 | 0.045 | 3853.36 | 1.5 |
| size >63 | llm_direct | 4 | 1 | 1 | 1 | 0 | 30 | 0 | 0.046 | 175.1 | 1 |
| size >63 | amschem | 4 | 1 | 1 | 1 | 37 | 32 | 0 | 0.054 | 1022.02 | 7 |
| size >63 | amschem_direct | 4 | 1 | 1 | 1 | 0 | 0 | 0 | 0.08 | 70.99 | 1 |
| size >63 | amschem_direct_fewshot | 4 | 1 | 1 | 1 | 0 | 0 | 0 | 0.082 | 130.07 | 1 |
| size >63 | rules | 4 | 4 | 2 | 2 | 19.5 | 158 | 0 | 0.089 | 525.452 | – |
| size >63 | prior | 4 | 4 | 1 | 1 | 135 | 807 | 0 | 0.046 | 657.17 | – |
| size >63 | elk | 4 | 4 | 1 | 1 | 388132 | 3481 | 0 | 0.007 | 536.728 | – |
| size >63 | vb_planner | 4 | 4 | 0 | 0 | – | – | – | – | 178.055 | – |
| size >63 | ac_shelf | 4 | 4 | 2 | 2 | 0 | 0 | 0 | 0.152 | 168.27 | – |
| size >63 | weave | 4 | 4 | 0 | 0 | – | – | – | – | 259.315 | – |

## Failures

| arm | pair | devices | why |
|---|---|---|---|
| llm_draft | al_mimo_bulk | 978 | no record |
| llm_draft | alf_mimo_bulk | 978 | no record |
| draft_only | al_mimo_bulk | 978 | no record |
| draft_only | alf_mimo_bulk | 978 | no record |
| llm_draft-nosel | al_mimo_bulk | 978 | no record |
| llm_draft-nosel | alf_mimo_bulk | 978 | no record |
| llm_direct | alf_adder | 9 | no record |
| llm_direct | alf_comparator1 | 22 | no record |
| llm_direct | alf_linear_equalizer | 18 | no record |
| llm_direct | al_mimo_bulk | 978 | no record |
| llm_direct | alf_mimo_bulk | 978 | no record |
| llm_direct | alf_powertrain_binary | 63 | no record |
| llm_direct | alf_powertrain_thermo | 16 | no record |
| llm_direct | alf_ring_oscillator | 10 | no record |
| llm_direct | alf_single_to_differential_converter | 8 | no record |
| llm_direct | alf_switched_capacitor_filter | 32 | no record |
| llm_direct | alf_test_vga | 156 | no record |
| llm_direct | alf_unity_gain_buffers | 50 | no record |
| amschem | alf_adder | 9 | no record |
| amschem | alf_comparator1 | 22 | no record |
| amschem | alf_linear_equalizer | 18 | no record |
| amschem | al_mimo_bulk | 978 | no record |
| amschem | alf_mimo_bulk | 978 | no record |
| amschem | alf_powertrain_binary | 63 | no record |
| amschem | alf_powertrain_thermo | 16 | no record |
| amschem | alf_ring_oscillator | 10 | no record |
| amschem | alf_single_to_differential_converter | 8 | no record |
| amschem | alf_switched_capacitor_filter | 32 | no record |
| amschem | alf_test_vga | 156 | no record |
| amschem | alf_unity_gain_buffers | 50 | no record |
| amschem_direct | alf_adder | 9 | no record |
| amschem_direct | alf_comparator1 | 22 | no record |
| amschem_direct | al_current_mirror_ota | 12 | ['source net net27 is split over drawn nets (net4: m18.g, m18s.g, m19.g; net3: m15.d, m19. |
| amschem_direct | al_double_tail_sense_amplifier | 14 | ['source net VON is split over drawn nets (VON: MINV_N_P.g, MINV_P_P.g; net4: MINV_N_N.d,  |
| amschem_direct | al_inverter_current_starved | 7 | ['source net von is split over drawn nets (von: mmn1.d, mmp1.d; net2: mmn2.d, mmp2.d)'] |
| amschem_direct | alf_linear_equalizer | 18 | no record |
| amschem_direct | al_mimo_bulk | 978 | no record |
| amschem_direct | alf_mimo_bulk | 978 | no record |
| amschem_direct | alf_powertrain_binary | 63 | no record |
| amschem_direct | alf_powertrain_thermo | 16 | no record |
| amschem_direct | alf_ring_oscillator | 10 | no record |
| amschem_direct | alf_single_to_differential_converter | 8 | no record |
| amschem_direct | alf_switched_capacitor_filter | 32 | no record |
| amschem_direct | alf_test_vga | 156 | no record |
| amschem_direct | alf_unity_gain_buffers | 50 | no record |
| amschem_direct_fewshot | alf_adder | 9 | no record |
| amschem_direct_fewshot | alf_comparator1 | 22 | no record |
| amschem_direct_fewshot | al_current_mirror_ota | 12 | ['source net net16 is split over drawn nets (net3: m17.d, m20.g, m21.d, m21.g; net6: m20s. |
| amschem_direct_fewshot | al_five_transistor_ota_Bulk | 5 | ['source net vdd is split over drawn nets (vdd: mp4.b, mp4.s, mp5.s; net3: mp5.b)'] |
| amschem_direct_fewshot | alf_linear_equalizer | 18 | no record |
| amschem_direct_fewshot | al_mimo_bulk | 978 | no record |
| amschem_direct_fewshot | alf_mimo_bulk | 978 | no record |
| amschem_direct_fewshot | alf_powertrain_binary | 63 | no record |
| amschem_direct_fewshot | alf_powertrain_thermo | 16 | no record |
| amschem_direct_fewshot | alf_ring_oscillator | 10 | no record |
| amschem_direct_fewshot | alf_single_to_differential_converter | 8 | no record |
| amschem_direct_fewshot | alf_switched_capacitor_filter | 32 | no record |
| amschem_direct_fewshot | al_telescopic_ota_with_bias | 36 | ['source net net10 is split over drawn nets (net26: m0s.s, m3s.s; net27: m11s.s, m4.d)'] |
| amschem_direct_fewshot | alf_test_vga | 156 | no record |
| amschem_direct_fewshot | alf_unity_gain_buffers | 50 | no record |
| rules | al_linear_equalizer | 18 | ['source net vgnd is split over drawn nets (vgnd: MN6.b, MN9.b, xI0.MN0.b, xI0.MN1.b, xI1. |
| rules | al_mimo_bulk | 978 | ['source net _net17 is split over drawn nets (xi1.xi0.net5: xi1.xi0.xi0.c3.n, xi1.xi0.xi0. |
| rules | alf_mimo_bulk | 978 | MemoryError:  |
| rules | alf_powertrain_binary | 63 | RuntimeError: placement infeasible: UNKNOWN |
| rules | al_vco_dtype_12_hierarchical | 10 | ['source net VSS is split over drawn nets (VSS: xI0.xI1<1>.MN33.b, xI0.xI1<1>.MN33.s, xI0. |
| rules | al_vco_dtype_12_hierarchical_res | 24 | ['source net VDD is split over drawn nets (VDD: xI0.xI1<1>.MP33.b, xI0.xI1<1>.MP33.s, xI0. |
| rules | al_vco_dtype_12_hierarchical_res_constrained | 17 | ['source net on<1> is split over drawn nets (on<1>: xI0.xI1<1>.MN33.g, xI0.xI1<1>.MN34.g,  |
| prior | al_mimo_bulk | 978 | ['source net _net17 is split over drawn nets (xi1.xi0.net5: xi1.xi0.xi0.c3.n, xi1.xi0.xi0. |
| prior | alf_mimo_bulk | 978 | MemoryError:  |
| prior | alf_powertrain_binary | 63 | RuntimeError: placement infeasible: UNKNOWN |
| prior | al_test_vga | 156 | ['source net gain_ctrlb_bf[1] is split over drawn nets (gain_ctrlb_bf[1]: mmp10.g, mmp91.g |
| prior | al_vco_dtype_12_hierarchical | 10 | ['source net VSS is split over drawn nets (VSS: xI0.xI1<1>.MN33.b, xI0.xI1<1>.MN33.s, xI0. |
| prior | al_vco_dtype_12_hierarchical_res | 24 | ['source net VSS is split over drawn nets (VSS: xI0.xI1<1>.MN33.b, xI0.xI1<1>.MN33.s, xI0. |
| prior | al_vco_dtype_12_hierarchical_res_constrained | 17 | ['source net on<3> is split over drawn nets (on<3>: xI2.R0<2>.n, xI2.R1<3>.p, xI3.xI6<3>.M |
| elk | al_VCO_type2_65 | 8 | ['port o<1> should be on drawn net net1 but is on o<1>'] |
| elk | al_five_transistor_ota_high_frequency | 6 | ['port vinn_ota should be on drawn net net3 but is on vinn_ota'] |
| elk | al_mimo_bulk | 978 | ['source net _net17 is split over drawn nets (xi1.xi0.net5: xi1.xi0.xi0.c3.n, xi1.xi0.xi0. |
| elk | al_powertrain_binary | 63 | ['port on_d[0] should be on drawn net net1 but is on on_d[0]'] |
| elk | al_switched_capacitor_filter | 32 | ['port id should be on drawn net net11 but is on id'] |
| elk | al_test_vga | 156 | ['port gain_ctrl[1] should be on drawn net net21 but is on gain_ctrl[1]'] |
| elk | alf_test_vga | 156 | [None] |
| elk | al_unity_gain_buffers | 50 | ['port vref_hs should be on drawn net net10 but is on vref_hs'] |
| elk | al_variable_gain_amplifier | 19 | ['port s0 should be on drawn net net9 but is on s0'] |
| elk | al_vco_dtype_12_hierarchical | 10 | ['port op<6> should be on drawn net net1 but is on op<6>'] |
| elk | al_vco_dtype_12_hierarchical_res | 24 | ['port oo<3> should be on drawn net net1 but is on oo<3>'] |
| elk | al_vco_dtype_12_hierarchical_res_constrained | 17 | ["drawn net oo<3> joins source nets ['oo<2>', 'oo<3>'] (oo<3>: xI3.xI6<3>.MN0.d, xI3.xI6<3 |
| vb_planner | al_VCO_type2_65 | 8 | [None] |
| vb_planner | alf_comparator1 | 22 | ['source net xI1_net60 is split over drawn nets (xI1_net60: MxI1_m6.d; xI1_net67: MxI1_m5. |
| vb_planner | al_mimo_bulk | 978 | ['source net _net17 is split over drawn nets (xi1.xi0.net5: xi1.xi0.xi0.c3.n, xi1.xi0.xi0. |
| vb_planner | alf_mimo_bulk | 978 | ['XschemError: xschem netlisting failed (rc=-9): TIMEOUT after 60s '] |
| vb_planner | al_powertrain_binary | 63 | ['GeometryMismatch: powertrain_cell: instances xu_pmos_1[2] (blk_powertrain_cell_L1_R1_T1_ |
| vb_planner | al_powertrain_thermo | 16 | [None] |
| vb_planner | al_ring_oscillator | 10 | [None] |
| vb_planner | alf_ring_oscillator | 10 | ['source net n1 is split over drawn nets (n1: Mxi0_mn0.d, Mxi0_mp0.d; vo: Mxi1_mn0.g, Mxi1 |
| vb_planner | al_switched_capacitor_filter | 32 | ['source net agnd is split over drawn nets (agnd: m4.s, m8.s; voutn: m11.d, m5.d; voutp: m |
| vb_planner | alf_switched_capacitor_filter | 32 | ['source net agnd is split over drawn nets (agnd: m4.s, m8.s; net66: m3.d, m9.d; voutn: m1 |
| vb_planner | al_telescopic_ota_with_bias | 36 | ['source net netm11s is split over drawn nets (netm11s: m11.s; netm3s: m11s.d)'] |
| vb_planner | al_test_vga | 156 | [None] |
| vb_planner | alf_test_vga | 156 | ['source net net076 is split over drawn nets (net076: mmp91.d; net078: Mxmp18_mi8.s, Mxmp1 |
| vb_planner | al_unity_gain_buffers | 50 | ['source net v_n1 is split over drawn nets (v_n1: xmn22.mi1.d; vcc: xmp22.mi1.g, xmp22.mi2 |
| vb_planner | al_variable_gain_amplifier | 19 | ['source net net4 is split over drawn nets (net4: Msw2.d; net3: M20.s, M21.s)'] |
| vb_planner | al_vco_dtype_12_hierarchical | 10 | [None] |
| vb_planner | al_vco_dtype_12_hierarchical_res | 24 | [None] |
| ac_shelf | al_VCO_type2_65 | 8 | [None] |
| ac_shelf | al_mimo_bulk | 978 | ['source net _net17 is split over drawn nets (xi1.xi0.net5: xi1.xi0.xi0.c3.n, xi1.xi0.xi0. |
| ac_shelf | al_powertrain_binary | 63 | ['GeometryMismatch: powertrain_cell: instances xu_pmos_1[2] (blk_powertrain_cell_L1_R1_T1_ |
| ac_shelf | al_powertrain_thermo | 16 | [None] |
| ac_shelf | al_ring_oscillator | 10 | [None] |
| ac_shelf | al_switched_capacitor_filter | 32 | [None] |
| ac_shelf | al_test_vga | 156 | ['source net gain_ctrl_bf[1] is split over drawn nets (gain_ctrl_bf[1]: mmn19.g, mmn20.g,  |
| ac_shelf | al_unity_gain_buffers | 50 | ['source net v_n1 is split over drawn nets (vcc: xmp22.mi1.g, xmp22.mi2.g, xmp22.mi3.g, xm |
| ac_shelf | al_vco_dtype_12_hierarchical | 10 | ['source net VDD is split over drawn nets (VDD: xI6<1>.MP0.b, xI6<1>.MP1.b, xI6<1>.MP2.b,  |
| ac_shelf | al_vco_dtype_12_hierarchical_res | 24 | ['source net VDD is split over drawn nets (VDD: xI6<1>.MP0.b, xI6<1>.MP1.b, xI6<1>.MP2.b,  |
| ac_shelf | al_vco_dtype_12_hierarchical_res_constrained | 17 | ["drawn net on<8> joins source nets ['on<8>', 'oo<1>'] (on<8>: xI0.xI1<7>.MN34.d, xI0.xI1< |
| weave | al_fixed_height | 5 | ValueError: unsupported for Weave: subckt |
| weave | al_mimo_bulk | 978 | TimeoutExpired: Command '['node', 'weave.js', 'convert', '/tmp/tmp_wmfnh8g/mimo_bulk.net', |
| weave | alf_mimo_bulk | 978 | TimeoutExpired: Command '['node', 'weave.js', 'convert', '/tmp/tmpkn2lwlz0/alf_mimo_bulk.n |
| weave | al_test_vga | 156 | [None] |
| weave | alf_test_vga | 156 | [None] |
| weave | al_vco_dtype_12_hierarchical | 10 | [None] |
