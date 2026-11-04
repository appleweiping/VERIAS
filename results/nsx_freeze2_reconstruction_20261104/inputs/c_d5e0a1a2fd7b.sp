* top
*n2s:version 1
*n2s:map inst C.x2.C1 x2/C1
*n2s:map inst C.x2.C2 x2/C2
*n2s:map inst M.x1.M1 x1/M1
*n2s:map inst M.x1.M2 x1/M2
*n2s:map inst M.x2.x1.M1____ x2/x1/M1____
*n2s:map inst M.x2.x1.M2____ x2/x1/M2____
*n2s:map inst M.x2.x2.M1____ x2/x2/M1____
*n2s:map inst M.x2.x2.M2____ x2/x2/M2____
*n2s:map inst M.x2.x3.M1____ x2/x3/M1____
*n2s:map inst M.x2.x3.M2____ x2/x3/M2____
*n2s:map inst M.x2.x4.M1____ x2/x4/M1____
*n2s:map inst M.x2.x4.M2____ x2/x4/M2____
*n2s:map inst M.x2.x5.M1 x2/x5/M1
*n2s:map inst M.x2.x5.M2 x2/x5/M2
*n2s:map inst M.x2.x6.M1 x2/x6/M1
*n2s:map inst M.x2.x6.M2 x2/x6/M2
*n2s:map inst M.xM1.M1_ xM1/M1_
*n2s:map inst M.xM1.M2_ xM1/M2_
*n2s:map inst M.xM1c.M1_ xM1c/M1_
*n2s:map inst M.xM1c.M2_ xM1c/M2_
*n2s:map inst M.xM2.M1_ xM2/M1_
*n2s:map inst M.xM2.M2_ xM2/M2_
*n2s:map inst M.xM2c.M1_ xM2c/M1_
*n2s:map inst M.xM2c.M2_ xM2c/M2_
*n2s:map inst M.xM3.M1__ xM3/M1__
*n2s:map inst M.xM3.M2__ xM3/M2__
*n2s:map inst M.xM3.M3 xM3/M3
*n2s:map inst M.xM3.M4 xM3/M4
*n2s:map inst M.xM4.M1__ xM4/M1__
*n2s:map inst M.xM4.M2__ xM4/M2__
*n2s:map inst M.xM4.M3 xM4/M3
*n2s:map inst M.xM4.M4 xM4/M4
*n2s:map inst M.xMSU1.M1___ xMSU1/M1___
*n2s:map inst M.xMSU1.M2___ xMSU1/M2___
*n2s:map inst M.xMSU1.M3_ xMSU1/M3_
*n2s:map inst M.xMSU1.M4_ xMSU1/M4_
*n2s:map inst M.xMSU2.M1___ xMSU2/M1___
*n2s:map inst M.xMSU2.M2___ xMSU2/M2___
*n2s:map inst M.xMSU2.M3_ xMSU2/M3_
*n2s:map inst M.xMSU2.M4_ xMSU2/M4_
*.ipin di_phi_2
*.ipin di_phi_1
*.iopin VDD
*.iopin VSS
*.opin Vbiasc
*.opin Vbias
*.ipin di_bias_en
.model sg13_lv_nmos nmos
.model sg13_lv_pmos pmos
.subckt top di_phi_2 di_phi_1 VDD VSS Vbiasc Vbias di_bias_en
M.xM4.M2__ xM4/net3 Vgs_m34 xM4/net1 net2 sg13_lv_pmos w=0.0000200 l=0.0000100 ng=20 m=1
M.x1.M1 bias_en_n di_bias_en VDD VDD sg13_lv_pmos w=0.0000010 l=1.3E-7 ng=1 m=1
VIdd VDD net2 0
MPD4 Vbias bias_en_n VSS VSS sg13_lv_nmos w=1.0u l=0.13u ng=1 m=1
VIout net6 Vbiasc 0
M.x2.x3.M1____ Vres di_phi_2 x2/net2 VSS sg13_lv_nmos w=0.0000010 l=1.3E-7 ng=1 m=1
M.xM1c.M1_ xM1c/net1 Vbiasc net4 VSS sg13_lv_nmos w=0.0000050 l=0.0000100 ng=5 m=1
M.xMSU1.M4_ net7 Vsu xMSU1/net2 VSS sg13_lv_nmos w=0.0000010 l=0.0000100 ng=1 m=1
M.xM3.M2__ xM3/net3 Vgs_m34 xM3/net1 net2 sg13_lv_pmos w=0.0000200 l=0.0000100 ng=20 m=1
M.xM3.M4 net3 Vgs_m34 xM3/net2 net2 sg13_lv_pmos w=0.0000200 l=0.0000100 ng=20 m=1
C.x2.C2 x2/net2 VSS 1.8E-12 m=1
MDEC1 VSS Vres VSS VSS sg13_lv_nmos w=43.0u l=40.0u ng=43 m=1
M.xM3.M1__ xM3/net1 Vgs_m34 net2 net2 sg13_lv_pmos w=0.0000200 l=0.0000100 ng=20 m=1
M.x1.M2 bias_en_n di_bias_en VSS VSS sg13_lv_nmos w=0.0000010 l=1.3E-7 ng=1 m=1
M.xMSU2.M1___ xMSU2/net1 net8 VSS VSS sg13_lv_nmos w=0.0000010 l=0.0000100 ng=1 m=1
M.xM2.M2_ Vbias Vbias xM2/net1 VSS sg13_lv_nmos w=0.0000050 l=0.0000100 ng=5 m=1
M.xM4.M4 net6 Vgs_m34 xM4/net2 net2 sg13_lv_pmos w=0.0000200 l=0.0000100 ng=20 m=1
M.xMSU2.M3_ xMSU2/net2 net8 xMSU2/net3 VSS sg13_lv_nmos w=0.0000010 l=0.0000100 ng=1 m=1
MPD2 Vsu bias_en_n VSS VSS sg13_lv_nmos w=1.0u l=0.13u ng=1 m=1
M.xM2.M1_ xM2/net1 Vbias VSS VSS sg13_lv_nmos w=0.0000050 l=0.0000100 ng=5 m=1
M.xMSU1.M3_ xMSU1/net2 Vsu xMSU1/net3 VSS sg13_lv_nmos w=0.0000010 l=0.0000100 ng=1 m=1
MPD7 Vbias bias_en_n VSS VSS sg13_lv_nmos w=1.0u l=0.13u ng=1 m=1
MPD5 Vsu di_bias_en net9 net9 sg13_lv_pmos w=1.0u l=0.13u ng=1 m=1
M.xMSU1.M1___ xMSU1/net1 Vsu net8 VSS sg13_lv_nmos w=0.0000010 l=0.0000100 ng=1 m=1
MPD1 net9 bias_en_n net2 net2 sg13_lv_pmos w=1.0u l=0.13u ng=1 m=1
M.xM4.M1__ xM4/net1 Vgs_m34 net2 net2 sg13_lv_pmos w=0.0000200 l=0.0000100 ng=20 m=1
VIref net3 net5 0
M.x2.x2.M1____ x2/net1 di_phi_2 VSS VSS sg13_lv_nmos w=0.0000010 l=1.3E-7 ng=1 m=1
M.x2.x4.M2____ x2/net2 x2/di_phi_1_n VSS VDD sg13_lv_pmos w=0.0000010 l=1.3E-7 ng=1 m=1
M.xM1.M1_ xM1/net1 Vbias Vres VSS sg13_lv_nmos w=0.0000200 l=0.0000100 ng=20 m=1
CSU1 net9 Vsu 35f m=1
M.xMSU1.M2___ xMSU1/net3 Vsu xMSU1/net1 VSS sg13_lv_nmos w=0.0000010 l=0.0000100 ng=1 m=1
M.x2.x2.M2____ x2/net1 x2/di_phi_2_n VSS VDD sg13_lv_pmos w=0.0000010 l=1.3E-7 ng=1 m=1
M.xM1c.M2_ net5 Vbiasc xM1c/net1 VSS sg13_lv_nmos w=0.0000050 l=0.0000100 ng=5 m=1
M.x2.x4.M1____ x2/net2 di_phi_1 VSS VSS sg13_lv_nmos w=0.0000010 l=1.3E-7 ng=1 m=1
VIref5 net1 VSS 0
MDEC3 net1 Vbias net1 net1 sg13_lv_nmos w=100.0u l=40.0u ng=100 m=1
MDEC2 net2 Vgs_m34 net2 net2 sg13_lv_pmos w=25.0u l=40.0u ng=25 m=1
M.x2.x5.M2 x2/di_phi_1_n di_phi_1 VSS VSS sg13_lv_nmos w=0.0000010 l=1.3E-7 ng=1 m=1
MPD3 Vgs_m34 di_bias_en net2 net2 sg13_lv_pmos w=1.0u l=0.13u ng=1 m=1
Vmeas1 Vbias net8 0
M.x2.x1.M1____ Vres di_phi_1 x2/net1 VSS sg13_lv_nmos w=0.0000010 l=1.3E-7 ng=1 m=1
Vmeas2 net3 net7 0
M.x2.x6.M1 x2/di_phi_2_n di_phi_2 VDD VDD sg13_lv_pmos w=0.0000010 l=1.3E-7 ng=1 m=1
M.xM2c.M2_ Vbiasc Vbiasc xM2c/net1 VSS sg13_lv_nmos w=0.0000050 l=0.0000100 ng=5 m=1
MPD6 net3 bias_en_n Vgs_m34 net2 sg13_lv_pmos w=1.0u l=0.13u ng=1 m=1
M.x2.x6.M2 x2/di_phi_2_n di_phi_2 VSS VSS sg13_lv_nmos w=0.0000010 l=1.3E-7 ng=1 m=1
M.x2.x1.M2____ Vres x2/di_phi_1_n x2/net1 VDD sg13_lv_pmos w=0.0000010 l=1.3E-7 ng=1 m=1
M.x2.x5.M1 x2/di_phi_1_n di_phi_1 VDD VDD sg13_lv_pmos w=0.0000010 l=1.3E-7 ng=1 m=1
M.xMSU2.M2___ xMSU2/net3 net8 xMSU2/net1 VSS sg13_lv_nmos w=0.0000010 l=0.0000100 ng=1 m=1
M.xM2c.M1_ xM2c/net1 Vbiasc Vbias VSS sg13_lv_nmos w=0.0000050 l=0.0000100 ng=5 m=1
M.xM3.M3 xM3/net2 Vgs_m34 xM3/net3 net2 sg13_lv_pmos w=0.0000200 l=0.0000100 ng=20 m=1
C.x2.C1 x2/net1 VSS 1.8E-12 m=1
M.xMSU2.M4_ Vsu net8 xMSU2/net2 VSS sg13_lv_nmos w=0.0000010 l=0.0000100 ng=1 m=1
M.x2.x3.M2____ Vres x2/di_phi_2_n x2/net2 VDD sg13_lv_pmos w=0.0000010 l=1.3E-7 ng=1 m=1
M.xM1.M2_ net4 Vbias xM1/net1 VSS sg13_lv_nmos w=0.0000200 l=0.0000100 ng=20 m=1
M.xM4.M3 xM4/net2 Vgs_m34 xM4/net3 net2 sg13_lv_pmos w=0.0000200 l=0.0000100 ng=20 m=1
.ends top
.end
