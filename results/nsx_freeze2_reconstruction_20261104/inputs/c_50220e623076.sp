* top
*n2s:version 1
*.iopin 2V0
*.iopin INP
*.iopin INN
*.iopin OUT
*.iopin GND
.model rppd r
.model sg13_hv_nmos nmos
.model sg13_hv_pmos pmos
.model sg13_lv_nmos nmos
.model sg13_lv_pmos pmos
.subckt top 2V0 INP INN OUT GND
M6D 2V0 vg_5_6 2V0 2V0 sg13_lv_pmos w=15.9u l=5u ng=12 m=2
M2 vs_4c vg_3_4 GND GND sg13_lv_nmos w=0.5u l=1u ng=1 m=1
M6 vg_5_6 vg_5_6 2V0 2V0 sg13_lv_pmos w=13.25u l=5u ng=10 m=1
M12D GND vg_5_6 GND GND sg13_lv_nmos w=2.6u l=5u ng=13 m=2
M1C vg_3_4 vg_1c_2c vs_1c 2V0 sg13_lv_pmos w=4u l=0.25u ng=20 m=1
M7D GND 2V0 GND GND sg13_hv_nmos w=8.4u l=0.6u ng=14 m=56
M13 OUT OUT1 GND GND sg13_hv_nmos w=8.4u l=0.6u ng=14 m=1
M5 vg_3c_4c vg_3c_4c vg_1c_2c GND sg13_lv_nmos w=15u l=5u ng=20 m=1
M12 vg_13 vg_13 GND GND sg13_lv_nmos w=1.6u l=5u ng=8 m=1
M10 vs_2c INN vs_1_2 2V0 sg13_lv_pmos w=29u l=0.25u ng=29 m=1
M4 OUT OUT1 2V0 2V0 sg13_hv_pmos w=0.6u l=0.6u ng=1 m=1
M3 vg_5_6 vg_5_6 vg_13 GND sg13_lv_nmos w=1.6u l=5u ng=8 m=1
M10D GND vg_3c_4c GND GND sg13_lv_nmos w=5.25u l=5u ng=7 m=2
M9 vg_3c_4c vg_3c_4c vs_1_2 2V0 sg13_lv_pmos w=0.84u l=6u ng=4 m=1
M3C vg_3_4 vg_3c_4c vs_3c GND sg13_lv_nmos w=0.5u l=1u ng=2 m=1
M2CD 2V0 vg_1c_2c 2V0 2V0 sg13_lv_pmos w=22u l=0.25u ng=110 m=1
M13D GND vg_13 GND GND sg13_lv_nmos w=2.6u l=5u ng=13 m=2
M2D 2V0 vs_1_2 2V0 2V0 sg13_lv_pmos w=115u l=0.25u ng=115 m=1
M2C OUT1 vg_1c_2c vs_2c 2V0 sg13_lv_pmos w=4u l=0.25u ng=20 m=1
M1CD 2V0 vg_1c_2c 2V0 2V0 sg13_lv_pmos w=22u l=0.25u ng=110 m=1
M4CD GND vg_3c_4c GND GND sg13_lv_nmos w=15.25u l=1u ng=61 m=1
M4D GND GND GND GND sg13_lv_nmos w=0.5u l=1u ng=1 m=86
M8 vs_1c INP vs_1_2 2V0 sg13_lv_pmos w=29u l=0.25u ng=29 m=1
M1D 2V0 vs_1_2 2V0 2V0 sg13_lv_pmos w=115u l=0.25u ng=115 m=1
M3CD GND vg_3c_4c GND GND sg13_lv_nmos w=15.25u l=1u ng=61 m=1
R21 OUT OUT1 rppd w=2.21e-6 l=10.0e-6 m=1 b=0 n2s_b=sub!
M11D GND vg_1c_2c GND GND sg13_lv_nmos w=2.6u l=6u ng=13 m=2
M9D 2V0 vg_3c_4c 2V0 2V0 sg13_lv_pmos w=2.52u l=6u ng=12 m=2
M8D 2V0 GND 2V0 2V0 sg13_hv_pmos w=0.6u l=0.6u ng=1 m=56
M4C OUT1 vg_3c_4c vs_4c GND sg13_lv_nmos w=0.5u l=1u ng=2 m=1
M3D GND GND GND GND sg13_lv_nmos w=0.5u l=1u ng=1 m=86
M1 vs_3c vg_3_4 GND GND sg13_lv_nmos w=0.5u l=1u ng=1 m=1
M11 vg_1c_2c vg_1c_2c GND GND sg13_lv_nmos w=0.4u l=6u ng=2 m=1
M7 vs_1_2 vg_5_6 2V0 2V0 sg13_lv_pmos w=26.5u l=5u ng=20 m=1
M5D 2V0 vs_1_2 2V0 2V0 sg13_lv_pmos w=9.275u l=5u ng=7 m=2
.ends top
.end
