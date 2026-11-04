* top
*n2s:version 1
*.iopin VDD_3v3
*.iopin VDD_1v2
*.iopin GND
*.ipin in
*.opin out
.model sg13_hv_nmos nmos
.model sg13_hv_pmos pmos
.model sg13_lv_nmos nmos
.model sg13_lv_pmos pmos
.subckt top VDD_3v3 VDD_1v2 GND in out
M2 lvlsh in_b GND GND sg13_hv_nmos w=2u l=0.45u ng=1 m=1
M1 lvlsh lvlsh_b VDD_3v3 VDD_3v3 sg13_hv_pmos w=0.3u l=0.45u ng=1 m=1
M5 lvlsh_b in GND GND sg13_hv_nmos w=2u l=0.45u ng=1 m=1
M4 out lvlsh_b VDD_3v3 VDD_3v3 sg13_hv_pmos w=2u l=0.4u ng=1 m=2
M3 out lvlsh_b GND GND sg13_hv_nmos w=2u l=0.45u ng=1 m=1
M8 lvlsh_b lvlsh VDD_3v3 VDD_3v3 sg13_hv_pmos w=0.3u l=0.45u ng=1 m=1
M6 in_b in VDD_1v2 VDD_1v2 sg13_lv_pmos w=1.12u l=0.13u ng=1 m=1
M7 in_b in GND GND sg13_lv_nmos w=0.74u l=0.13u ng=1 m=1
.ends top
.end
