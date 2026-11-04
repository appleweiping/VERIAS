# 39 例逐项索引

源文件与官方原图在 [原始数据](../../data/align_pairs/manifest.json) 中按 ID 对应；原始 93 文件哈希均保持不变。

| 案例 ID | 器件数 | 保存图/原生检查 | 官方来源图审计 | 图文件 |
|---|---:|---|---|---|
| ex_double_tail_sense_amplifier | 14 | passed | mismatch | [SVG](evidence/ex_double_tail_sense_amplifier/schematic.svg) · [draw.io](evidence/ex_double_tail_sense_amplifier/schematic.drawio) |
| ex_high_speed_comparator | 15 | passed | core_only | [SVG](evidence/ex_high_speed_comparator/schematic.svg) · [draw.io](evidence/ex_high_speed_comparator/schematic.drawio) |
| ex_high_speed_comparator_charge_flow | 15 | passed | core_only | [SVG](evidence/ex_high_speed_comparator_charge_flow/schematic.svg) · [draw.io](evidence/ex_high_speed_comparator_charge_flow/schematic.drawio) |
| ex_switched_capacitor_filter | 32 | passed | core_only | [SVG](evidence/ex_switched_capacitor_filter/schematic.svg) · [draw.io](evidence/ex_switched_capacitor_filter/schematic.drawio) |
| ex_telescopic_ota | 10 | passed | core_only | [SVG](evidence/ex_telescopic_ota/schematic.svg) · [draw.io](evidence/ex_telescopic_ota/schematic.drawio) |
| ex_telescopic_ota_guard_ring | 10 | passed | core_only | [SVG](evidence/ex_telescopic_ota_guard_ring/schematic.svg) · [draw.io](evidence/ex_telescopic_ota_guard_ring/schematic.drawio) |
| cdb_tb_single_ended_ota_testbench_2s_ota | 10 | passed | visible_topology_match | [SVG](evidence/cdb_tb_single_ended_ota_testbench_2s_ota/schematic.svg) · [draw.io](evidence/cdb_tb_single_ended_ota_testbench_2s_ota/schematic.drawio) |
| cdb_tb_single_ended_ota_testbench_5t_ota | 6 | passed | visible_topology_match | [SVG](evidence/cdb_tb_single_ended_ota_testbench_5t_ota/schematic.svg) · [draw.io](evidence/cdb_tb_single_ended_ota_testbench_5t_ota/schematic.drawio) |
| cdb_tb_single_ended_ota_testbench_cascode_ota | 10 | passed | visible_topology_match | [SVG](evidence/cdb_tb_single_ended_ota_testbench_cascode_ota/schematic.svg) · [draw.io](evidence/cdb_tb_single_ended_ota_testbench_cascode_ota/schematic.drawio) |
| cdb_tb_single_ended_ota_testbench_cm_ota | 10 | passed | visible_topology_match | [SVG](evidence/cdb_tb_single_ended_ota_testbench_cm_ota/schematic.svg) · [draw.io](evidence/cdb_tb_single_ended_ota_testbench_cm_ota/schematic.drawio) |
| cdb_tb_single_ended_ota_testbench_lv_cas_ota | 8 | passed | mismatch | [SVG](evidence/cdb_tb_single_ended_ota_testbench_lv_cas_ota/schematic.svg) · [draw.io](evidence/cdb_tb_single_ended_ota_testbench_lv_cas_ota/schematic.drawio) |
| cdb_lfa_cascode_current_mirror_ota | 27 | passed | core_only | [SVG](evidence/cdb_lfa_cascode_current_mirror_ota/schematic.svg) · [draw.io](evidence/cdb_lfa_cascode_current_mirror_ota/schematic.drawio) |
| cdb_lfa_comparator_clocked | — | blocked | unresolved | 2 problem(s) flattening cdb_lfa_comparator_clocked:
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_lfa_comparator_clocked.sp:27: M0: subckt 'pch_25' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_lfa_comparator_clocked.sp:28: M1: subckt 'pch_25' is not defined (flatten; allow_blackbox=True keeps it as a black box) |
| cdb_lfa_comparator_not_clocked | 22 | passed | unresolved | [SVG](evidence/cdb_lfa_comparator_not_clocked/schematic.svg) · [draw.io](evidence/cdb_lfa_comparator_not_clocked/schematic.drawio) |
| cdb_lfa_current_mirror_ota | 17 | passed | core_only | [SVG](evidence/cdb_lfa_current_mirror_ota/schematic.svg) · [draw.io](evidence/cdb_lfa_current_mirror_ota/schematic.drawio) |
| cdb_lfa_five_transistor_ota | 6 | passed | core_only | [SVG](evidence/cdb_lfa_five_transistor_ota/schematic.svg) · [draw.io](evidence/cdb_lfa_five_transistor_ota/schematic.drawio) |
| cdb_lfa_five_transistor_ota_stacked_single_ended | 17 | passed | mismatch | [SVG](evidence/cdb_lfa_five_transistor_ota_stacked_single_ended/schematic.svg) · [draw.io](evidence/cdb_lfa_five_transistor_ota_stacked_single_ended/schematic.drawio) |
| cdb_lfa_five_transistor_ota_v2 | 11 | passed | core_only | [SVG](evidence/cdb_lfa_five_transistor_ota_v2/schematic.svg) · [draw.io](evidence/cdb_lfa_five_transistor_ota_v2/schematic.drawio) |
| cdb_lfa_fully_differential_telescopic_ota | 12 | passed | mismatch | [SVG](evidence/cdb_lfa_fully_differential_telescopic_ota/schematic.svg) · [draw.io](evidence/cdb_lfa_fully_differential_telescopic_ota/schematic.drawio) |
| cdb_lfa_non_overlapping_clock_generator | 28 | passed | unresolved | [SVG](evidence/cdb_lfa_non_overlapping_clock_generator/schematic.svg) · [draw.io](evidence/cdb_lfa_non_overlapping_clock_generator/schematic.drawio) |
| cdb_lfa_switched_capacitor_filter | 76 | passed | core_only | [SVG](evidence/cdb_lfa_switched_capacitor_filter/schematic.svg) · [draw.io](evidence/cdb_lfa_switched_capacitor_filter/schematic.drawio) |
| cdb_lfa_telescopic_ota_fully_differential | 10 | passed | mismatch | [SVG](evidence/cdb_lfa_telescopic_ota_fully_differential/schematic.svg) · [draw.io](evidence/cdb_lfa_telescopic_ota_fully_differential/schematic.drawio) |
| cdb_lfa_telescopic_ota_fully_differential_sc_cmfb | 10 | passed | mismatch | [SVG](evidence/cdb_lfa_telescopic_ota_fully_differential_sc_cmfb/schematic.svg) · [draw.io](evidence/cdb_lfa_telescopic_ota_fully_differential_sc_cmfb/schematic.drawio) |
| cdb_lfa_telescopic_ota_stacked_single_ended | 36 | passed | core_only | [SVG](evidence/cdb_lfa_telescopic_ota_stacked_single_ended/schematic.svg) · [draw.io](evidence/cdb_lfa_telescopic_ota_stacked_single_ended/schematic.drawio) |
| cdb_pm_charge_pump | — | blocked | unresolved | 7 problem(s) flattening cdb_pm_charge_pump:
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_pm_charge_pump.sp:59: C3: subckt 'mimcap' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_pm_charge_pump.sp:60: C1: subckt 'mimcap' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_pm_charge_pump.sp:61: C4: subckt 'mimcap' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_pm_charge_pump.sp:62: C5: subckt 'mimcap' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_pm_charge_pump.sp:63: C0: subckt 'mimcap' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_pm_charge_pump.sp:67: M4: subckt 'pch_hvt' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_pm_charge_pump.sp:68: M9: subckt 'nch_hvt' is not defined (flatten; allow_blackbox=True keeps it as a black box) |
| cdb_pm_gate_driver_dldo | — | blocked | unresolved | unresolved flat primitive/subcircuit: M5: master Canon(kind='id', text='pch_hvt', value=None, scope=None, dialect='spectre'), pins {'p0': 'Dout', 'p1': 'Din', 'p2': 'Vdd', 'p3': 'Vdd'} |
| cdb_pm_sc_dc_dc_converter_3_1 | 9 | passed | core_only | [SVG](evidence/cdb_pm_sc_dc_dc_converter_3_1/schematic.svg) · [draw.io](evidence/cdb_pm_sc_dc_dc_converter_3_1/schematic.drawio) |
| cdb_rf_bandpass_filter | — | blocked | core_only | 23 problem(s) flattening cdb_rf_bandpass_filter:
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:75: xc4: subckt 'moscap' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:76: xc0: subckt 'moscap' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:27: xi5/xc3: subckt 'mimcap' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:28: xi5/xc2: subckt 'mimcap' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:29: xi5/xc1: subckt 'mimcap' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:30: xi5/xc0: subckt 'mimcap' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:16: xi5/xi16/xr4: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:17: xi5/xi16/xr2: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:18: xi5/xi16/xr1: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:19: xi5/xi16/xr0: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:16: xi5/xi17/xr4: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:17: xi5/xi17/xr2: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:18: xi5/xi17/xr1: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:19: xi5/xi17/xr0: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:16: xi5/xi18/xr4: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:17: xi5/xi18/xr2: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:18: xi5/xi18/xr1: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:19: xi5/xi18/xr0: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:16: xi5/xi19/xr4: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:17: xi5/xi19/xr2: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:18: xi5/xi19/xr1: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:19: xi5/xi19/xr0: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_bandpass_filter.sp:82: xl4: subckt 'spiral_sym_ct_mu_z' is not defined (flatten; allow_blackbox=True keeps it as a black box) |
| cdb_rf_lna | — | blocked | core_only | 3 unsupported statement(s) in /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_lna.sp:
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_lna.sp:42: xl8: 3 nodes for the PDK primitive ind (p n): xl8 net047 outp vss ind w=3e-6 rad=45.5e-6 nr=3.75
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_lna.sp:43: xl9: 3 nodes for the PDK primitive ind (p n): xl9 net059 outn vss ind w=3e-6 rad=42.4e-6 nr=3.75
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_lna.sp:44: xl7: 3 nodes for the PDK primitive ind (p n): xl7 in in_int vss ind w=3e-6 rad=30e-6 nr=3.5 |
| cdb_rf_mixer | — | blocked | mismatch | 45 problem(s) flattening cdb_rf_mixer:
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:16: xi29/xr3: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:18: xi29/xr0: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:20: xi29/xr1: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:22: xi29/xr2: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:31: xi12/xr5: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:33: xi12/xr4: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:35: xi12/xr9: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:37: xi12/xr6: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:39: xi12/xr7: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:41: xi12/xr8: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:43: xi12/xr0: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:45: xi12/xr1: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:47: xi12/xr3: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:49: xi12/xr2: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:31: xi21/xr5: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:33: xi21/xr4: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:35: xi21/xr9: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:37: xi21/xr6: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:39: xi21/xr7: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:41: xi21/xr8: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:43: xi21/xr0: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:45: xi21/xr1: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:47: xi21/xr3: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:49: xi21/xr2: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:58: xi33/xr4: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:60: xi33/xr0: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:62: xi33/xr1: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:64: xi33/xr3: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:58: xi17/xr4: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:60: xi17/xr0: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:62: xi17/xr1: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:64: xi17/xr3: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:98: xr1<1>: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:100: xr1<2>: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:102: xr1<3>: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:104: xr1<4>: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:106: xc15: subckt 'mimcap' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:107: xc7: subckt 'mimcap' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:108: xc14: subckt 'mimcap' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:109: xr2: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:111: xr5<1>: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:113: xr5<2>: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:115: xr5<3>: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:117: xr5<4>: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box)
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_mixer.sp:119: xr0: subckt 'resistor' is not defined (flatten; allow_blackbox=True keeps it as a black box) |
| cdb_rf_oscillator | — | blocked | core_only | 1 unsupported statement(s) in /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_oscillator.sp:
  /workspace/n2s-cloud/round5/input-preparation/normalized/cdb_rf_oscillator.sp:81: xl0: 4 nodes for the PDK primitive ind (p n): xl0 outp outm vss vdd_vco0p5 ind w=9e-6 nr=2 rad=35.5e-6 |
| cdb_wl_adder | 9 | passed | core_only | [SVG](evidence/cdb_wl_adder/schematic.svg) · [draw.io](evidence/cdb_wl_adder/schematic.drawio) |
| cdb_wl_double_tail_sense_amplifier | 12 | passed | mismatch | [SVG](evidence/cdb_wl_double_tail_sense_amplifier/schematic.svg) · [draw.io](evidence/cdb_wl_double_tail_sense_amplifier/schematic.drawio) |
| cdb_wl_linear_equalizer_2_switches | 18 | passed | mismatch | [SVG](evidence/cdb_wl_linear_equalizer_2_switches/schematic.svg) · [draw.io](evidence/cdb_wl_linear_equalizer_2_switches/schematic.drawio) |
| cdb_wl_linear_equalizer_4_switches | 24 | passed | mismatch | [SVG](evidence/cdb_wl_linear_equalizer_4_switches/schematic.svg) · [draw.io](evidence/cdb_wl_linear_equalizer_4_switches/schematic.drawio) |
| cdb_wl_single_to_differential_converter | 6 | passed | unresolved | [SVG](evidence/cdb_wl_single_to_differential_converter/schematic.svg) · [draw.io](evidence/cdb_wl_single_to_differential_converter/schematic.drawio) |
| cdb_wl_transimpedance_amplifier | 5 | passed | visible_topology_match | [SVG](evidence/cdb_wl_transimpedance_amplifier/schematic.svg) · [draw.io](evidence/cdb_wl_transimpedance_amplifier/schematic.drawio) |
| cdb_wl_variable_gain_amplifier | 18 | passed | unresolved | [SVG](evidence/cdb_wl_variable_gain_amplifier/schematic.svg) · [draw.io](evidence/cdb_wl_variable_gain_amplifier/schematic.drawio) |
| cdb_wl_variable_gain_amplifier_4_level | 26 | passed | unresolved | [SVG](evidence/cdb_wl_variable_gain_amplifier_4_level/schematic.svg) · [draw.io](evidence/cdb_wl_variable_gain_amplifier_4_level/schematic.drawio) |
