# ngspice equivalence of the delivered drawings (scripts/r6_ngspice_check.py)

55/55 drawings electrically equivalent to their original deck (DC operating point at 5 port vectors and AC at 5 frequencies per vector).

| pair | verdict | devices | terminal checks | worst DC V diff | worst AC diff | unresolved params | mutants as expected |
|---|---|---|---|---|---|---|---|
| a2019_telescopic_ota_virtuoso | EQUIVALENT | 11/11 | 210 | 0.0e+00 | 0.0e+00 | 1 | 18/18 |
| a2019_telescopic_ota_visio | EQUIVALENT | 11/11 | 210 | 0.0e+00 | 0.0e+00 | 1 | 18/18 |
| cdb_lfa_cascode_current_mirror_ota | EQUIVALENT | 20/20 | 400 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_lfa_comparator_clocked | EQUIVALENT | 20/20 | 400 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_lfa_comparator_clocked_alt | EQUIVALENT | 20/20 | 400 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_lfa_comparator_not_clocked | EQUIVALENT | 22/22 | 440 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_lfa_current_mirror_ota | EQUIVALENT | 12/12 | 240 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_lfa_five_transistor_ota | EQUIVALENT | 8/8 | 140 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_lfa_five_transistor_ota_stacked_single_ended | EQUIVALENT | 14/14 | 260 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_lfa_five_transistor_ota_v2 | EQUIVALENT | 8/8 | 140 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_lfa_fully_differential_telescopic_ota | EQUIVALENT | 12/12 | 220 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_lfa_non_overlapping_clock_generator | EQUIVALENT | 28/28 | 560 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_lfa_switched_capacitor_filter | EQUIVALENT | 32/32 | 540 | 2.2e-16 | 6.9e-12 | 0 | 18/18 |
| cdb_lfa_telescopic_ota_fully_differential | EQUIVALENT | 11/11 | 210 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_lfa_telescopic_ota_fully_differential_sc_cmfb | EQUIVALENT | 11/11 | 210 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_lfa_telescopic_ota_stacked_single_ended | EQUIVALENT | 38/38 | 740 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_pm_charge_pump | EQUIVALENT | 35/35 | 650 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_pm_gate_driver_dldo | EQUIVALENT | 10/10 | 200 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_pm_sc_dc_dc_converter_3_1 | EQUIVALENT | 9/9 | 160 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_rf_bandpass_filter | EQUIVALENT | 61/61 | 1110 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_rf_lna | EQUIVALENT | 30/30 | 470 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_rf_mixer | EQUIVALENT | 66/66 | 885 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_rf_oscillator | EQUIVALENT | 71/71 | 1270 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_tb_single_ended_ota_testbench_2s_ota | EQUIVALENT | 10/10 | 180 | 0.0e+00 | 0.0e+00 | 18 | 18/18 |
| cdb_tb_single_ended_ota_testbench_5t_ota | EQUIVALENT | 6/6 | 120 | 0.0e+00 | 0.0e+00 | 12 | 18/18 |
| cdb_tb_single_ended_ota_testbench_cascode_ota | EQUIVALENT | 10/10 | 200 | 0.0e+00 | 0.0e+00 | 20 | 18/18 |
| cdb_tb_single_ended_ota_testbench_cm_ota | EQUIVALENT | 10/10 | 200 | 0.0e+00 | 0.0e+00 | 20 | 18/18 |
| cdb_tb_single_ended_ota_testbench_lv_cas_ota | EQUIVALENT | 8/8 | 160 | 0.0e+00 | 0.0e+00 | 16 | 18/18 |
| cdb_wl_adder | EQUIVALENT | 9/9 | 130 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_wl_double_tail_sense_amplifier | EQUIVALENT | 12/12 | 240 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_wl_linear_equalizer_2_switches | EQUIVALENT | 18/18 | 300 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_wl_linear_equalizer_4_switches | EQUIVALENT | 24/24 | 380 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_wl_single_to_differential_converter | EQUIVALENT | 6/6 | 80 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_wl_transimpedance_amplifier | EQUIVALENT | 5/5 | 90 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_wl_variable_gain_amplifier | EQUIVALENT | 18/18 | 340 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| cdb_wl_variable_gain_amplifier_4_level | EQUIVALENT | 26/26 | 500 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| ex_double_tail_sense_amplifier | EQUIVALENT | 14/14 | 280 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| ex_high_speed_comparator | EQUIVALENT | 15/15 | 300 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| ex_high_speed_comparator_charge_flow | EQUIVALENT | 15/15 | 300 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| ex_switched_capacitor_filter | EQUIVALENT | 32/32 | 540 | 2.6e-18 | 1.2e-16 | 0 | 18/18 |
| ex_telescopic_ota | EQUIVALENT | 10/10 | 200 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| ex_telescopic_ota_guard_ring | EQUIVALENT | 10/10 | 200 | 0.0e+00 | 0.0e+00 | 0 | 18/18 |
| prim_ccp | EQUIVALENT | 2/2 | 40 | 0.0e+00 | 0.0e+00 | 2 | 18/18 |
| prim_ccp_s | EQUIVALENT | 2/2 | 40 | 0.0e+00 | 0.0e+00 | 2 | 18/18 |
| prim_cm | EQUIVALENT | 2/2 | 40 | 0.0e+00 | 0.0e+00 | 2 | 18/18 |
| prim_cmc | EQUIVALENT | 2/2 | 40 | 0.0e+00 | 0.0e+00 | 2 | 18/18 |
| prim_cmc_s | EQUIVALENT | 2/2 | 40 | 0.0e+00 | 0.0e+00 | 2 | 18/18 |
| prim_cmfb | EQUIVALENT | 2/2 | 40 | 0.0e+00 | 0.0e+00 | 3 | 18/18 |
| prim_dcl | EQUIVALENT | 1/1 | 20 | 0.0e+00 | 0.0e+00 | 1 | 16/16 |
| prim_decap | EQUIVALENT | 1/1 | 20 | 0.0e+00 | 0.0e+00 | 1 | 18/18 |
| prim_dp | EQUIVALENT | 2/2 | 40 | 0.0e+00 | 0.0e+00 | 2 | 18/18 |
| prim_dummy | EQUIVALENT | 1/1 | 20 | 0.0e+00 | 0.0e+00 | 1 | 4/4 |
| prim_dummy1 | EQUIVALENT | 1/1 | 20 | 0.0e+00 | 0.0e+00 | 1 | 18/18 |
| prim_ls | EQUIVALENT | 2/2 | 40 | 0.0e+00 | 0.0e+00 | 2 | 18/18 |
| prim_switch | EQUIVALENT | 1/1 | 20 | 0.0e+00 | 0.0e+00 | 2 | 17/17 |
