* top
*n2s:version 1
*n2s:map net ctl[15]_ctl[14]_ctl[13]_ctl[12]_ctl[11]_ctl[10]_ctl[9]_ctl[8]_ctl[7]_ctl[6]_ctl[5]_ctl[4]_ctl[3]_ctl[2]_ctl[1]_ctl[0] ctl[15],ctl[14],ctl[13],ctl[12],ctl[11],ctl[10],ctl[9],ctl[8],ctl[7],ctl[6],ctl[5],ctl[4],ctl[3],ctl[2],ctl[1],ctl[0]
*.iopin top
*.iopin bot
*.iopin vss
*.ipin ctl[15]_ctl[14]_ctl[13]_ctl[12]_ctl[11]_ctl[10]_ctl[9]_ctl[8]_ctl[7]_ctl[6]_ctl[5]_ctl[4]_ctl[3]_ctl[2]_ctl[1]_ctl[0]
.model sky130_fd_pr__nfet_01v8 nmos
.model sky130_fd_pr__res_high_po_1p41 r
.subckt top top bot vss ctl[15]_ctl[14]_ctl[13]_ctl[12]_ctl[11]_ctl[10]_ctl[9]_ctl[8]_ctl[7]_ctl[6]_ctl[5]_ctl[4]_ctl[3]_ctl[2]_ctl[1]_ctl[0]
M2 net14 ctl[9] bot vss sky130_fd_pr__nfet_01v8 l=0.5 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
R15 net14 net15 sky130_fd_pr__res_high_po_1p41 l=2.92 mult=1 m=1 n2s_b=vss
R1 net2 net3 sky130_fd_pr__res_high_po_1p41 l=2.92 mult=1 m=1 n2s_b=vss
M4 top ctl[15] bot vss sky130_fd_pr__nfet_01v8 l=0.5 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
R14 net3 net4 sky130_fd_pr__res_high_po_1p41 l=2.92 mult=1 m=1 n2s_b=vss
M9 net13 ctl[8] bot vss sky130_fd_pr__nfet_01v8 l=0.5 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
R11 net7 net8 sky130_fd_pr__res_high_po_1p41 l=2.92 mult=1 m=1 n2s_b=vss
R16 net13 net14 sky130_fd_pr__res_high_po_1p41 l=2.92 mult=1 m=1 n2s_b=vss
M10 net12 ctl[14] bot vss sky130_fd_pr__nfet_01v8 l=0.5 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
R5 net15 net9 sky130_fd_pr__res_high_po_1p41 l=2.92 mult=1 m=1 n2s_b=vss
R10 net9 net10 sky130_fd_pr__res_high_po_1p41 l=2.92 mult=1 m=1 n2s_b=vss
M11 net10 ctl[12] bot vss sky130_fd_pr__nfet_01v8 l=0.5 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M7 net9 ctl[11] bot vss sky130_fd_pr__nfet_01v8 l=0.5 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
R7 net1 net2 sky130_fd_pr__res_high_po_1p41 l=2.92 mult=1 m=1 n2s_b=vss
M6 net2 ctl[1] bot vss sky130_fd_pr__nfet_01v8 l=0.5 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
R9 net4 net5 sky130_fd_pr__res_high_po_1p41 l=2.92 mult=1 m=1 n2s_b=vss
M5 net4 ctl[3] bot vss sky130_fd_pr__nfet_01v8 l=0.5 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M0 net3 ctl[2] bot vss sky130_fd_pr__nfet_01v8 l=0.5 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M13 net8 ctl[7] bot vss sky130_fd_pr__nfet_01v8 l=0.5 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
R8 net12 top sky130_fd_pr__res_high_po_1p41 l=2.92 mult=1 m=1 n2s_b=vss
M15 net6 ctl[5] bot vss sky130_fd_pr__nfet_01v8 l=0.5 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
R13 net10 net11 sky130_fd_pr__res_high_po_1p41 l=2.92 mult=1 m=1 n2s_b=vss
M8 net11 ctl[13] bot vss sky130_fd_pr__nfet_01v8 l=0.5 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M3 net1 ctl[0] bot vss sky130_fd_pr__nfet_01v8 l=0.5 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M14 net7 ctl[6] bot vss sky130_fd_pr__nfet_01v8 l=0.5 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
R12 net8 net13 sky130_fd_pr__res_high_po_1p41 l=2.92 mult=1 m=1 n2s_b=vss
M1 net5 ctl[4] bot vss sky130_fd_pr__nfet_01v8 l=0.5 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M12 net15 ctl[10] bot vss sky130_fd_pr__nfet_01v8 l=0.5 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
R2 net5 net6 sky130_fd_pr__res_high_po_1p41 l=2.92 mult=1 m=1 n2s_b=vss
R3 net6 net7 sky130_fd_pr__res_high_po_1p41 l=2.92 mult=1 m=1 n2s_b=vss
R4 bot net1 sky130_fd_pr__res_high_po_1p41 l=2.92 mult=1 m=1 n2s_b=vss
R6 net11 net12 sky130_fd_pr__res_high_po_1p41 l=2.92 mult=1 m=1 n2s_b=vss
.ends top
.end
