* top
*n2s:version 1
*n2s:map inst M.x1.M1 x1/M1
*n2s:map inst M.x1.M2 x1/M2
*n2s:map inst M.x10.M1 x10/M1
*n2s:map inst M.x10.M2 x10/M2
*n2s:map inst M.x11.M1 x11/M1
*n2s:map inst M.x11.M2 x11/M2
*n2s:map inst M.x12.M1 x12/M1
*n2s:map inst M.x12.M2 x12/M2
*n2s:map inst M.x13.M1 x13/M1
*n2s:map inst M.x13.M2 x13/M2
*n2s:map inst M.x14.M1 x14/M1
*n2s:map inst M.x14.M2 x14/M2
*n2s:map inst M.x15.M1 x15/M1
*n2s:map inst M.x15.M2 x15/M2
*n2s:map inst M.x16.M1 x16/M1
*n2s:map inst M.x16.M2 x16/M2
*n2s:map inst M.x17.M1 x17/M1
*n2s:map inst M.x17.M2 x17/M2
*n2s:map inst M.x18.M1 x18/M1
*n2s:map inst M.x18.M2 x18/M2
*n2s:map inst M.x19.M1 x19/M1
*n2s:map inst M.x19.M2 x19/M2
*n2s:map inst M.x2.M1 x2/M1
*n2s:map inst M.x2.M2 x2/M2
*n2s:map inst M.x20.M1 x20/M1
*n2s:map inst M.x20.M2 x20/M2
*n2s:map inst M.x21.M1 x21/M1
*n2s:map inst M.x21.M2 x21/M2
*n2s:map inst M.x22.M1 x22/M1
*n2s:map inst M.x22.M2 x22/M2
*n2s:map inst M.x23.M1 x23/M1
*n2s:map inst M.x23.M2 x23/M2
*n2s:map inst M.x24.M1 x24/M1
*n2s:map inst M.x24.M2 x24/M2
*n2s:map inst M.x25.M1 x25/M1
*n2s:map inst M.x25.M2 x25/M2
*n2s:map inst M.x26.M1 x26/M1
*n2s:map inst M.x26.M2 x26/M2
*n2s:map inst M.x27.M1 x27/M1
*n2s:map inst M.x27.M2 x27/M2
*n2s:map inst M.x28.M1 x28/M1
*n2s:map inst M.x28.M2 x28/M2
*n2s:map inst M.x29.M1 x29/M1
*n2s:map inst M.x29.M2 x29/M2
*n2s:map inst M.x3.M1 x3/M1
*n2s:map inst M.x3.M2 x3/M2
*n2s:map inst M.x30.M1 x30/M1
*n2s:map inst M.x30.M2 x30/M2
*n2s:map inst M.x4.M1 x4/M1
*n2s:map inst M.x4.M2 x4/M2
*n2s:map inst M.x5.M1 x5/M1
*n2s:map inst M.x5.M2 x5/M2
*n2s:map inst M.x6.M1 x6/M1
*n2s:map inst M.x6.M2 x6/M2
*n2s:map inst M.x7.M1 x7/M1
*n2s:map inst M.x7.M2 x7/M2
*n2s:map inst M.x8.M1 x8/M1
*n2s:map inst M.x8.M2 x8/M2
*n2s:map inst M.x9.M1 x9/M1
*n2s:map inst M.x9.M2 x9/M2
*.ipin in_0000
*.ipin in_0001
*.ipin in_0010
*.ipin in_0011
*.ipin in_0100
*.ipin in_0101
*.ipin in_0110
*.iopin avdd
*.iopin vss
*.ipin in_0111
*.ipin vtrip_3
*.ipin vtrip_3_b
*.ipin vtrip_2
*.ipin in_1000
*.ipin in_1001
*.ipin in_1010
*.ipin in_1011
*.ipin in_1110
*.ipin in_1111
*.ipin in_1100
*.ipin in_1101
*.opin out
*.ipin vtrip_2_b
*.ipin vtrip_1
*.ipin vtrip_1_b
*.ipin vtrip_0
*.ipin vtrip_0_b
.model sky130_fd_pr__nfet_g5v0d10v5 nmos
.model sky130_fd_pr__pfet_g5v0d10v5 pmos
.subckt top in_0000 in_0001 in_0010 in_0011 in_0100 in_0101 in_0110 avdd vss in_0111 vtrip_3 vtrip_3_b vtrip_2 in_1000 in_1001 in_1010 in_1011 in_1110 in_1111 in_1100 in_1101 out vtrip_2_b vtrip_1 vtrip_1_b vtrip_0 vtrip_0_b
M.x7.M1 net7 vtrip_1_b net1 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x5.M2 net3 vtrip_2_b net6 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x12.M1 net12 vtrip_1 net2 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x13.M1 net13 vtrip_1_b net3 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x16.M1 in_0001 vtrip_0 net7 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x14.M2 net14 vtrip_1_b net3 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x11.M1 net11 vtrip_1_b net2 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
D10 vss vtrip_1_b sky130_fd_pr__diode_pw2nd_05v5 area=3.15e11 pj=4e6
M.x19.M1 in_0100 vtrip_0_b net9 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x15.M2 in_0000 vtrip_0 net7 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x20.M2 in_0101 vtrip_0_b net9 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
D8 vss vtrip_1 sky130_fd_pr__diode_pw2nd_05v5 area=3.15e11 pj=4e6
M.x24.M2 in_1001 vtrip_0_b net11 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
D6 vss vtrip_2 sky130_fd_pr__diode_pw2nd_05v5 area=3.15e11 pj=4e6
M.x9.M2 net9 vtrip_1 net4 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x8.M1 net8 vtrip_1 net1 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
D12 vss vtrip_3 sky130_fd_pr__diode_pw2nd_05v5 area=3.15e11 pj=4e6
M.x3.M2 net2 vtrip_2 net6 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
D1 vss vtrip_2_b sky130_fd_pr__diode_pw2nd_05v5 area=3.15e11 pj=4e6
D4 vss vtrip_3_b sky130_fd_pr__diode_pw2nd_05v5 area=3.15e11 pj=4e6
D3 vss vtrip_0 sky130_fd_pr__diode_pw2nd_05v5 area=3.15e11 pj=4e6
M.x11.M2 net11 vtrip_1 net2 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x27.M1 in_1100 vtrip_0_b net13 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x12.M2 net12 vtrip_1_b net2 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x5.M1 net3 vtrip_2 net6 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
D9 vss vtrip_1_b sky130_fd_pr__diode_pw2nd_05v5 area=3.15e11 pj=4e6
M.x25.M1 in_1010 vtrip_0_b net12 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x18.M1 in_0011 vtrip_0 net8 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.M1 net2 vtrip_2_b net6 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
D2 vss vtrip_0_b sky130_fd_pr__diode_pw2nd_05v5 area=3.15e11 pj=4e6
M.x28.M2 in_1101 vtrip_0_b net13 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x22.M2 in_0111 vtrip_0_b net10 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x4.M2 net4 vtrip_2_b net5 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x2.M2 net6 vtrip_3_b out avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x13.M2 net13 vtrip_1 net3 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x21.M1 in_0110 vtrip_0_b net10 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x25.M2 in_1010 vtrip_0 net12 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
D7 vss vtrip_1 sky130_fd_pr__diode_pw2nd_05v5 area=3.15e11 pj=4e6
M.x22.M1 in_0111 vtrip_0 net10 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x23.M2 in_1000 vtrip_0 net11 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x24.M1 in_1001 vtrip_0 net11 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x1.M2 net5 vtrip_3 out avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x18.M2 in_0011 vtrip_0_b net8 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x10.M1 net10 vtrip_1 net4 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
D5 vss vtrip_0 sky130_fd_pr__diode_pw2nd_05v5 area=3.15e11 pj=4e6
M.x2.M1 net6 vtrip_3 out vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x23.M1 in_1000 vtrip_0_b net11 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x10.M2 net10 vtrip_1_b net4 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x20.M1 in_0101 vtrip_0 net9 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x14.M1 net14 vtrip_1 net3 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x29.M1 in_1110 vtrip_0_b net14 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x19.M2 in_0100 vtrip_0 net9 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x21.M2 in_0110 vtrip_0 net10 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x26.M1 in_1011 vtrip_0 net12 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x9.M1 net9 vtrip_1_b net4 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x7.M2 net7 vtrip_1 net1 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x26.M2 in_1011 vtrip_0_b net12 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
D11 vss vtrip_0_b sky130_fd_pr__diode_pw2nd_05v5 area=3.15e11 pj=4e6
M.x16.M2 in_0001 vtrip_0_b net7 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x28.M1 in_1101 vtrip_0 net13 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x8.M2 net8 vtrip_1_b net1 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x6.M2 net1 vtrip_2 net5 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x27.M2 in_1100 vtrip_0 net13 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x1.M1 net5 vtrip_3_b out vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x29.M2 in_1110 vtrip_0 net14 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x17.M2 in_0010 vtrip_0 net8 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x30.M1 in_1111 vtrip_0 net14 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x6.M1 net1 vtrip_2_b net5 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x4.M1 net4 vtrip_2 net5 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x15.M1 in_0000 vtrip_0_b net7 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x30.M2 in_1111 vtrip_0_b net14 avdd sky130_fd_pr__pfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x17.M1 in_0010 vtrip_0_b net8 vss sky130_fd_pr__nfet_g5v0d10v5 l=3 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
.ends top
.end
