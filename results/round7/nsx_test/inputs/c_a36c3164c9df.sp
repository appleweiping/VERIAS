* top
*n2s:version 1
*n2s:map inst C.x1.C1 x1/C1
*n2s:map inst C.x2.C1 x2/C1
*n2s:map inst C.x3.C1_ x3/C1_
*n2s:map inst M.x1.M1 x1/M1
*n2s:map inst M.x1.M10 x1/M10
*n2s:map inst M.x1.M12 x1/M12
*n2s:map inst M.x1.M2 x1/M2
*n2s:map inst M.x1.M3 x1/M3
*n2s:map inst M.x1.M5 x1/M5
*n2s:map inst M.x1.M6 x1/M6
*n2s:map inst M.x1.M7 x1/M7
*n2s:map inst M.x1.M8 x1/M8
*n2s:map inst M.x2.M1 x2/M1
*n2s:map inst M.x2.M10 x2/M10
*n2s:map inst M.x2.M12 x2/M12
*n2s:map inst M.x2.M2 x2/M2
*n2s:map inst M.x2.M3 x2/M3
*n2s:map inst M.x2.M5 x2/M5
*n2s:map inst M.x2.M6 x2/M6
*n2s:map inst M.x2.M7 x2/M7
*n2s:map inst M.x2.M8 x2/M8
*n2s:map inst M.x3.M10_ x3/M10_
*n2s:map inst M.x3.M12_ x3/M12_
*n2s:map inst M.x3.M1_ x3/M1_
*n2s:map inst M.x3.M2_ x3/M2_
*n2s:map inst M.x3.M3_ x3/M3_
*n2s:map inst M.x3.M5_ x3/M5_
*n2s:map inst M.x3.M6_ x3/M6_
*n2s:map inst M.x3.M7_ x3/M7_
*n2s:map inst M.x3.M8_ x3/M8_
*n2s:map inst R.x1.R2 x1/R2
*n2s:map inst R.x2.R2 x2/R2
*n2s:map inst R.x3.R1 x3/R1
*n2s:map inst V.x1.VD1 x1/VD1
*n2s:map inst V.x1.VIBIAS x1/VIBIAS
*n2s:map inst V.x1.VID1 x1/VID1
*n2s:map inst V.x1.VID2 x1/VID2
*n2s:map inst V.x1.VID3 x1/VID3
*n2s:map inst V.x1.VISink x1/VISink
*n2s:map inst V.x1.VIVDD x1/VIVDD
*n2s:map inst V.x2.VD1 x2/VD1
*n2s:map inst V.x2.VIBIAS x2/VIBIAS
*n2s:map inst V.x2.VID1 x2/VID1
*n2s:map inst V.x2.VID2 x2/VID2
*n2s:map inst V.x2.VID3 x2/VID3
*n2s:map inst V.x2.VISink x2/VISink
*n2s:map inst V.x2.VIVDD x2/VIVDD
*n2s:map inst V.x3.VD1 x3/VD1
*n2s:map inst V.x3.VIBIAS x3/VIBIAS
*n2s:map inst V.x3.VID1 x3/VID1
*n2s:map inst V.x3.VID2 x3/VID2
*n2s:map inst V.x3.VID3 x3/VID3
*n2s:map inst V.x3.VISink x3/VISink
*n2s:map inst V.x3.VIVDD x3/VIVDD
*.iopin AVDD
*.iopin VINP
*.iopin VOUT1
*.iopin VINN
*.iopin CM
*.iopin AVSS
*.iopin VBIAS
.model sky130_fd_pr__cap_mim_m3_1 c
.model sky130_fd_pr__nfet_01v8_lvt nmos
.model sky130_fd_pr__nfet_05v0_nvt nmos
.model sky130_fd_pr__nfet_g5v0d10v5 nmos
.model sky130_fd_pr__pfet_01v8_lvt pmos
.model sky130_fd_pr__pfet_g5v0d10v5 pmos
.model sky130_fd_pr__res_high_po_0p69 r
.model sky130_fd_pr__res_xhigh_po_0p35 r
.subckt top AVDD VINP VOUT1 VINN CM AVSS VBIAS
R.x1.R2 x1/net13 VONEG sky130_fd_pr__res_high_po_0p69 l=41 mult=1 m=1 n2s_b=AVSS
M.x2.M5 x2/net12 x2/net10 AVSS AVSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=20 m=20
V.x2.VID2 x2/net7 x2/net9 0
V.x1.VIBIAS VBIAS x1/net10 0
V.x3.VD1 x3/net5 x3/net8 0
M.x1.M12 x1/net9 VINN x1/net3 x1/net3 sky130_fd_pr__nfet_05v0_nvt l=2 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=25 m=25
V.x1.VID3 x1/net11 VONEG 0
M.x2.M12 x2/net9 VINP x2/net3 x2/net3 sky130_fd_pr__nfet_05v0_nvt l=2 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=25 m=25
V.x3.VISink x3/net1 x3/net2 0
VI13 AVDD net7 0
C.x1.C1 x1/net7 x1/net13 sky130_fd_pr__cap_mim_m3_1 w=10 l=10 mf=15 m=15
VI2 AVDD net5 0
M.x1.M3 x1/net2 x1/net10 AVSS AVSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=10 m=10
V.x2.VIBIAS VBIAS x2/net10 0
R10 CM net1 sky130_fd_pr__res_xhigh_po_0p35 l=278 mult=1 m=1 n2s_b=AVSS
M.x2.M3 x2/net2 x2/net10 AVSS AVSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=10 m=10
M.x1.M10 x1/net8 VONEG x1/net4 x1/net4 sky130_fd_pr__nfet_05v0_nvt l=2 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=25 m=25
M.x2.M8 x2/net11 x2/net7 x2/net6 x2/net6 sky130_fd_pr__pfet_g5v0d10v5 l=0.5 w=10 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=10 m=10
V.x2.VID1 VOPOS x2/net12 0
R.x2.R2 x2/net13 VOPOS sky130_fd_pr__res_high_po_0p69 l=41 mult=1 m=1 n2s_b=AVSS
V.x1.VID2 x1/net7 x1/net9 0
R6 VINP CM sky130_fd_pr__res_xhigh_po_0p35 l=860 mult=1 m=1 n2s_b=AVSS
M.x1.M6 x1/net5 x1/net5 x1/net6 x1/net6 sky130_fd_pr__pfet_01v8_lvt l=5 w=20 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=2 m=2
M.x1.M1 x1/net4 VONEG x1/net1 x1/net1 sky130_fd_pr__nfet_01v8_lvt l=0.15 w=7.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.M12_ x3/net9 net1 x3/net3 x3/net3 sky130_fd_pr__nfet_05v0_nvt l=2 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=25 m=25
V.x1.VD1 x1/net5 x1/net8 0
V.x3.VID3 x3/net11 net4 0
VI3 AVDD net6 0
M.x3.M1_ x3/net4 net2 x3/net1 x3/net1 sky130_fd_pr__nfet_01v8_lvt l=0.15 w=7.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
V.x3.VIVDD net6 x3/net6 0
V.x3.VID2 x3/net7 x3/net9 0
M.x3.M3_ x3/net2 x3/net10 AVSS AVSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=20 m=20
R7 net3 net2 sky130_fd_pr__res_xhigh_po_0p35 l=278 mult=1 m=1 n2s_b=AVSS
V.x2.VIVDD net7 x2/net6 0
M.x1.M8 x1/net11 x1/net7 x1/net6 x1/net6 sky130_fd_pr__pfet_g5v0d10v5 l=0.5 w=10 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=10 m=10
R.x3.R1 x3/net13 net4 sky130_fd_pr__res_high_po_0p69 l=41 mult=1 m=1 n2s_b=AVSS
M.x1.M5 x1/net12 x1/net10 AVSS AVSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=20 m=20
V.x3.VIBIAS VBIAS x3/net10 0
C.x3.C1_ x3/net7 x3/net13 sky130_fd_pr__cap_mim_m3_1 w=10 l=10 mf=15 m=15
M.x3.M8_ x3/net11 x3/net7 x3/net6 x3/net6 sky130_fd_pr__pfet_g5v0d10v5 l=0.5 w=10 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=10 m=10
VI1 net4 VOUT1 0
M.x1.M7 x1/net7 x1/net5 x1/net6 x1/net6 sky130_fd_pr__pfet_01v8_lvt l=5 w=20 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=2 m=2
M.x3.M10_ x3/net8 net2 x3/net4 x3/net4 sky130_fd_pr__nfet_05v0_nvt l=2 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=25 m=25
M.x2.M10 x2/net8 VOPOS x2/net4 x2/net4 sky130_fd_pr__nfet_05v0_nvt l=2 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=25 m=25
M.x3.M6_ x3/net5 x3/net5 x3/net6 x3/net6 sky130_fd_pr__pfet_01v8_lvt l=5 w=20 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=2 m=2
V.x1.VISink x1/net1 x1/net2 0
M.x2.M2 x2/net3 VINP x2/net1 x2/net1 sky130_fd_pr__nfet_01v8_lvt l=0.15 w=7.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
V.x2.VD1 x2/net5 x2/net8 0
R9 net1 VOPOS sky130_fd_pr__res_xhigh_po_0p35 l=34.5 mult=1 m=1 n2s_b=AVSS
M.x1.M2 x1/net3 VINN x1/net1 x1/net1 sky130_fd_pr__nfet_01v8_lvt l=0.15 w=7.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.M2_ x3/net3 net1 x3/net1 x3/net1 sky130_fd_pr__nfet_01v8_lvt l=0.15 w=7.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.M7_ x3/net7 x3/net5 x3/net6 x3/net6 sky130_fd_pr__pfet_01v8_lvt l=5 w=20 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=2 m=2
V.x1.VIVDD net5 x1/net6 0
V.x2.VID3 x2/net11 VOPOS 0
V.x3.VID1 net4 x3/net12 0
R5 net2 VONEG sky130_fd_pr__res_xhigh_po_0p35 l=34.5 mult=1 m=1 n2s_b=AVSS
M.x3.M5_ x3/net12 x3/net10 AVSS AVSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=100 m=100
R8 CM VINN sky130_fd_pr__res_xhigh_po_0p35 l=860 mult=1 m=1 n2s_b=AVSS
V.x2.VISink x2/net1 x2/net2 0
VI4 net3 net4 0
M.x2.M7 x2/net7 x2/net5 x2/net6 x2/net6 sky130_fd_pr__pfet_01v8_lvt l=5 w=20 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=2 m=2
V.x1.VID1 VONEG x1/net12 0
M.x2.M6 x2/net5 x2/net5 x2/net6 x2/net6 sky130_fd_pr__pfet_01v8_lvt l=5 w=20 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=2 m=2
C.x2.C1 x2/net7 x2/net13 sky130_fd_pr__cap_mim_m3_1 w=10 l=10 mf=15 m=15
M.x2.M1 x2/net4 VOPOS x2/net1 x2/net1 sky130_fd_pr__nfet_01v8_lvt l=0.15 w=7.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
.ends top
.end
