* top
*n2s:version 1
*.iopin VDD
*.ipin vbias
*.opin out
*.ipin in
*.iopin GND
.model sg13_lv_nmos nmos
.model sg13_lv_pmos pmos
.subckt top VDD vbias out in GND
M4 net1 in GND GND sg13_lv_nmos w=500.0n l=150.0n ng=1 m=1 rfmode=1
M3 out vbias VDD VDD sg13_lv_pmos w=1.7u l=150.0n ng=1 m=1 rfmode=1
M1 net1 vbias VDD VDD sg13_lv_pmos w=1.7u l=150.0n ng=1 m=1 rfmode=1
M2 out net1 GND GND sg13_lv_nmos w=500.0n l=150.0n ng=1 m=1 rfmode=1
.ends top
.end
