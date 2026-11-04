* top
*n2s:version 1
*n2s:map inst M.xM3.M1__ xM3/M1__
*n2s:map inst M.xM3.M2__ xM3/M2__
*n2s:map inst M.xM3.M3 xM3/M3
*n2s:map inst M.xM3.M4 xM3/M4
*n2s:map inst M.xM4.M1__ xM4/M1__
*n2s:map inst M.xM4.M2__ xM4/M2__
*n2s:map inst M.xM4.M3 xM4/M3
*n2s:map inst M.xM4.M4 xM4/M4
*n2s:map inst M.xM5.M1_ xM5/M1_
*n2s:map inst M.xM5.M2_ xM5/M2_
*n2s:map inst M.xM5c.M1_ xM5c/M1_
*n2s:map inst M.xM5c.M2_ xM5c/M2_
*n2s:map inst M.xM6.M1_ xM6/M1_
*n2s:map inst M.xM6.M2_ xM6/M2_
*n2s:map inst M.xM6c.M1_ xM6c/M1_
*n2s:map inst M.xM6c.M2_ xM6c/M2_
*n2s:map inst M.xM7.M1_ xM7/M1_
*n2s:map inst M.xM7.M2_ xM7/M2_
*n2s:map inst M.xM8.M1___ xM8/M1___
*n2s:map inst M.xM8.M2___ xM8/M2___
*n2s:map inst M.xM8c.M1___ xM8c/M1___
*n2s:map inst M.xM8c.M2___ xM8c/M2___
*n2s:map inst M.xM9.M1___ xM9/M1___
*n2s:map inst M.xM9.M2___ xM9/M2___
*n2s:map inst M.xM9c.M1___ xM9c/M1___
*n2s:map inst M.xM9c.M2___ xM9c/M2___
*.ipin vmiln
*.ipin vmilp
*.opin voutp
*.opin voutn
*.iopin VDD
*.ipin vinn
*.ipin vinp
*.iopin VSS
*.ipin Vcm
*.ipin di_tele_en
*.ipin di_tele_en_n
*.ipin Vbiasc
*.ipin Vbias
.model sg13_hv_pmos pmos
.model sg13_lv_nmos nmos
.model sg13_lv_pmos pmos
.subckt top vmiln vmilp voutp voutn VDD vinn vinp VSS Vcm di_tele_en di_tele_en_n Vbiasc Vbias
Vmeas5 Vtail net9 0
M1 vmilp vinn net5 net6 sg13_lv_pmos w=250.0u l=10.0u ng=250 m=1
M1c voutn net7 vmiln vmiln sg13_lv_pmos w=15.0u l=10.0u ng=15 m=1
Vmeas1 net7 net14 0
Mpd2 Vgs_m56 di_tele_en VDD VDD sg13_hv_pmos w=1.0u l=0.5u ng=1 m=1
Vmeas net9 net4 0
M.xM8.M1___ xM8/net1 Vbias VSS VSS sg13_lv_nmos w=0.0000200 l=0.0000100 ng=20 m=1
M2 vmiln vinp net4 net6 sg13_lv_pmos w=250.0u l=10.0u ng=250 m=1
M.xM9.M1___ xM9/net1 Vbias VSS VSS sg13_lv_nmos w=0.0000100 l=0.0000100 ng=10 m=1
M.xM8c.M1___ xM8c/net1 Vbiasc net11 VSS sg13_lv_nmos w=0.0000200 l=0.0000100 ng=20 m=1
Mdec1 VDD net10 VDD VDD sg13_lv_pmos w=10.0u l=40.0u ng=10 m=1
M.xM9c.M1___ xM9c/net1 Vbiasc net13 VSS sg13_lv_nmos w=0.0000100 l=0.0000100 ng=10 m=1
M.xM4.M4 voutp net1 xM4/net2 VSS sg13_lv_nmos w=0.0000015 l=0.0000100 ng=1 m=1
M.xM6.M2_ net3 Vgs_m56 xM6/net1 VDD sg13_lv_pmos w=0.0000010 l=0.0000100 ng=1 m=1
M.xM4.M1__ xM4/net1 net1 VSS VSS sg13_lv_nmos w=0.0000015 l=0.0000100 ng=1 m=1
Mpd3 net8 di_tele_en_n Vgs_m56 VDD sg13_hv_pmos w=1.0u l=0.5u ng=1 m=1
M.xM9c.M2___ net14 Vbiasc xM9c/net1 VSS sg13_lv_nmos w=0.0000100 l=0.0000100 ng=10 m=1
M.xM8c.M2___ net12 Vbiasc xM8c/net1 VSS sg13_lv_nmos w=0.0000200 l=0.0000100 ng=20 m=1
M.xM4.M3 xM4/net2 net1 xM4/net3 VSS sg13_lv_nmos w=0.0000015 l=0.0000100 ng=1 m=1
M.xM9.M2___ net13 Vbias xM9/net1 VSS sg13_lv_nmos w=0.0000100 l=0.0000100 ng=10 m=1
M.xM3.M3 xM3/net2 net1 xM3/net3 VSS sg13_lv_nmos w=0.0000015 l=0.0000100 ng=1 m=1
Vmeas4 net8 net12 0
Mpd4 Vcm di_tele_en_n net10 VDD sg13_hv_pmos w=1.0u l=0.5u ng=1 m=1
M.xM7.M1_ xM7/net1 net7 net6 net6 sg13_lv_pmos w=5E-7 l=0.0000100 ng=1 m=1
Vmeas3 net9 net6 0
M.xM5c.M1_ xM5c/net1 net10 net2 net2 sg13_lv_pmos w=0.0000080 l=0.0000100 ng=8 m=1
Vmeas2 net9 net5 0
M.xM6.M1_ xM6/net1 Vgs_m56 VDD VDD sg13_lv_pmos w=0.0000010 l=0.0000100 ng=1 m=1
M.xM8.M2___ net11 Vbias xM8/net1 VSS sg13_lv_nmos w=0.0000200 l=0.0000100 ng=20 m=1
M.xM5.M2_ net2 Vgs_m56 xM5/net1 VDD sg13_lv_pmos w=0.0000080 l=0.0000100 ng=8 m=1
M.xM5.M1_ xM5/net1 Vgs_m56 VDD VDD sg13_lv_pmos w=0.0000080 l=0.0000100 ng=8 m=1
C2 net1 voutn 900f m=1
M.xM4.M2__ xM4/net3 net1 xM4/net1 VSS sg13_lv_nmos w=0.0000015 l=0.0000100 ng=1 m=1
C1 voutp net1 900f m=1
R2 voutp net1 25.5Meg m=1
Mpd1 net10 di_tele_en VDD VDD sg13_hv_pmos w=1.0u l=0.5u ng=1 m=1
M.xM7.M2_ net7 net7 xM7/net1 net6 sg13_lv_pmos w=5E-7 l=0.0000100 ng=1 m=1
M.xM6c.M1_ xM6c/net1 net10 net3 net3 sg13_lv_pmos w=0.0000010 l=0.0000100 ng=1 m=1
M.xM3.M2__ xM3/net3 net1 xM3/net1 VSS sg13_lv_nmos w=0.0000015 l=0.0000100 ng=1 m=1
M.xM3.M4 voutn net1 xM3/net2 VSS sg13_lv_nmos w=0.0000015 l=0.0000100 ng=1 m=1
M.xM6c.M2_ net8 net10 xM6c/net1 net3 sg13_lv_pmos w=0.0000010 l=0.0000100 ng=1 m=1
Mdec3 VDD Vgs_m56 VDD VDD sg13_lv_pmos w=10.0u l=40.0u ng=10 m=1
R1 net1 voutn 25.5Meg m=1
M.xM5c.M2_ Vtail net10 xM5c/net1 net2 sg13_lv_pmos w=0.0000080 l=0.0000100 ng=8 m=1
M2c voutp net7 vmilp vmilp sg13_lv_pmos w=15.0u l=10.0u ng=15 m=1
M.xM3.M1__ xM3/net1 net1 VSS VSS sg13_lv_nmos w=0.0000015 l=0.0000100 ng=1 m=1
.ends top
.end
