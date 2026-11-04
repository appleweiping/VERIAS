* top
*n2s:version 1
*.iopin VDD
*.opin out
*.ipin in0
*.ipin in1
*.iopin GND
.model sg13_lv_nmos nmos
.model sg13_lv_pmos pmos
.subckt top VDD out in0 in1 GND
M1 net3 in0 GND GND sg13_lv_nmos w=500.0n l=150.0n ng=1 m=1 rfmode=1
M4 net4 net2 net3 GND sg13_lv_nmos w=500.0n l=150.0n ng=1 m=1 rfmode=1
M3 net2 in1 net1 GND sg13_lv_nmos w=500.0n l=150.0n ng=1 m=1 rfmode=1
M6 net4 net2 VDD VDD sg13_lv_pmos w=1.5u l=150.0n ng=1 m=1 rfmode=1
M7 out net4 GND GND sg13_lv_nmos w=500.0n l=150.0n ng=1 m=1 rfmode=1
M2 net2 in0 VDD VDD sg13_lv_pmos w=1.5u l=150.0n ng=1 m=1 rfmode=1
M5 out net4 VDD VDD sg13_lv_pmos w=1.5u l=150.0n ng=1 m=1 rfmode=1
M9 net1 in0 GND GND sg13_lv_nmos w=500.0n l=150.0n ng=1 m=1 rfmode=1
.ends top
.end
