* top
*n2s:version 1
*n2s:map inst M.x1.M1_ x1/M1_
*n2s:map inst M.x1.M2_ x1/M2_
*.iopin VP
*.ipin bias_p
*.ipin up
*.opin vout
*.ipin down
*.ipin bias_n
*.iopin VN
.model sg13_lv_nmos nmos
.model sg13_lv_pmos pmos
.subckt top VP bias_p up vout down bias_n VN
M3 net1 bias_n VN VN sg13_lv_nmos w=1.2u l=0.13u ng=1 m=1
M.x1.M1_ net3 up VN VN sg13_lv_nmos w=0.15u l=0.13u ng=1 m=1
M4 net2 bias_p VP VP sg13_lv_pmos w=0.15u l=0.13u ng=1 m=1
M2 vout net3 net2 VP sg13_lv_pmos w=0.15u l=0.13u ng=1 m=1
M1 vout down net1 VN sg13_lv_nmos w=1.2u l=0.13u ng=1 m=1
M.x1.M2_ net3 up VP VP sg13_lv_pmos w=0.3u l=0.13u ng=1 m=1
.ends top
.end
