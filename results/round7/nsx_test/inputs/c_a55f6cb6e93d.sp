* top
*n2s:version 1
*.ipin IREF
*.opin out
*.ipin CLK
*.ipin nCLK
*.ipin nCLK
*.ipin nCLK
*.ipin in
*.ipin VDD
*.ipin VSS
.model cap_cmim c
.model rppd r
.model sg13_lv_nmos nmos
.model sg13_lv_pmos pmos
.subckt top IREF out CLK nCLK nCLK nCLK in VDD VSS
C2 VDD out cap_cmim w=7.0e-6 l=7.0e-6 m=1
M2 net1 IREF VDD VDD sg13_lv_pmos w=0.15u l=0.13u ng=1 m=1
R1 VDD net4 rppd w=0.5e-6 l=0.5e-6 m=1 b=0 n2s_b=sub!
M5 out nCLK out net5 sg13_lv_nmos w=0.15u l=0.13u ng=1 m=1
C1 net2 in cap_cmim w=7.0e-6 l=7.0e-6 m=1
M8 net2 nCLK net3 VSS sg13_lv_nmos w=0.15u l=0.13u ng=1 m=1
M6 net1 net2 out VSS sg13_lv_nmos w=0.15u l=0.13u ng=1 m=1
M7 net3 net1 VSS VSS sg13_lv_nmos w=0.15u l=0.13u ng=1 m=1
M4 out CLK net3 VSS sg13_lv_nmos w=0.15u l=0.13u ng=1 m=1
M3 net2 nCLK net4 VDD sg13_lv_pmos w=0.15u l=0.13u ng=1 m=1
M1 IREF IREF VDD VDD sg13_lv_pmos w=0.15u l=0.13u ng=1 m=1
.ends top
.end
