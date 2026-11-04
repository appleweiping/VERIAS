* top
*n2s:version 1
*.ipin di_clk_n
*.ipin di_clk
*.iopin VDD
*.opin voutp
*.ipin vinp
*.iopin VSS
*.opin voutn
*.ipin vinn
.model sg13_lv_nmos nmos
.model sg13_lv_pmos pmos
.subckt top di_clk_n di_clk VDD voutp vinp VSS voutn vinn
M7 vcpp vinn vs VSS sg13_lv_nmos w=1.0u l=0.13u ng=1 m=1
M2 vs di_clk VSS VSS sg13_lv_nmos w=1.0u l=0.13u ng=1 m=1
CPp vcpp VSS 300f m=1
M13 net2 voutp VDD VDD sg13_lv_pmos w=2.0u l=0.13u ng=2 m=1
M6 voutp vcpn net1 VDD sg13_lv_pmos w=2.0u l=0.13u ng=2 m=1
M3 vcpn di_clk VDD VDD sg13_lv_pmos w=1.0u l=0.13u ng=1 m=1
M1 vcpp di_clk VDD VDD sg13_lv_pmos w=1.0u l=0.13u ng=1 m=1
M5 voutn di_clk_n VSS VSS sg13_lv_nmos w=1.0u l=0.13u ng=1 m=1
M9 voutn voutp VSS VSS sg13_lv_nmos w=1.0u l=0.13u ng=1 m=1
M8 voutp di_clk_n VSS VSS sg13_lv_nmos w=1.0u l=0.13u ng=1 m=1
M4 vcpn vinp vs VSS sg13_lv_nmos w=1.0u l=0.13u ng=1 m=1
CPn vcpn VSS 300f m=1
M11 voutp voutn VSS VSS sg13_lv_nmos w=1.0u l=0.13u ng=1 m=1
M10 net1 voutn VDD VDD sg13_lv_pmos w=2.0u l=0.13u ng=2 m=1
M12 voutn vcpp net2 VDD sg13_lv_pmos w=2.0u l=0.13u ng=2 m=1
.ends top
.end
