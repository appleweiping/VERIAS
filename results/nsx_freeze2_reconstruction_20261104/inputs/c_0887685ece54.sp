* top
*n2s:version 1
*.ipin vin
*.opin vout
*.iopin VN
.model rhigh r
.model sg13_lv_nmos nmos
.subckt top vin vout VN
M5 VN net1 VN VN sg13_lv_nmos w=0.5u l=0.650u ng=1 m=15
M4 VN vin VN VN sg13_lv_nmos w=1.5u l=0.650u ng=1 m=15
M3 VN vin VN VN sg13_lv_nmos w=1.5u l=0.650u ng=1 m=15
M2 VN vout VN VN sg13_lv_nmos w=0.15u l=0.13u ng=1 m=1
R2 vout vin rhigh w=0.6e-6 l=0.96e-6 m=1 b=0 n2s_b=sub!
R1 net1 vin rhigh w=0.5e-6 l=0.96e-6 m=1 b=0 n2s_b=sub!
M1 VN net1 VN VN sg13_lv_nmos w=0.5u l=0.650u ng=1 m=15
M6 VN vout VN VN sg13_lv_nmos w=0.15u l=0.13u ng=1 m=1
.ends top
.end
