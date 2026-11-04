* top
*n2s:version 1
*n2s:map inst M.x1.M2 x1/M2
*n2s:map inst M.x1.M3 x1/M3
*n2s:map inst M.x1.M4 x1/M4
*n2s:map inst M.x1.M5 x1/M5
*n2s:map inst M.x2.M2 x2/M2
*n2s:map inst M.x2.M3 x2/M3
*n2s:map inst M.x2.M4 x2/M4
*n2s:map inst M.x2.M5 x2/M5
*n2s:map inst M.x3.x1.M1__ x3/x1/M1__
*n2s:map inst M.x3.x1.M3__ x3/x1/M3__
*n2s:map inst M.x3.x2.M1__ x3/x2/M1__
*n2s:map inst M.x3.x2.M3__ x3/x2/M3__
*n2s:map inst M.x3.x3.M1_ x3/x3/M1_
*n2s:map inst M.x3.x3.M2_ x3/x3/M2_
*n2s:map inst M.x3.x3.M3_ x3/x3/M3_
*n2s:map inst M.x3.x3.M5_ x3/x3/M5_
*n2s:map inst M.x3.x4.M1_ x3/x4/M1_
*n2s:map inst M.x3.x4.M2_ x3/x4/M2_
*n2s:map inst M.x3.x4.M3_ x3/x4/M3_
*n2s:map inst M.x3.x4.M5_ x3/x4/M5_
*n2s:map inst M.x3.x5.M1__ x3/x5/M1__
*n2s:map inst M.x3.x5.M3__ x3/x5/M3__
*n2s:map inst M.x3.x6.M1__ x3/x6/M1__
*n2s:map inst M.x3.x6.M3__ x3/x6/M3__
*n2s:map inst M.x3.x7.M1__ x3/x7/M1__
*n2s:map inst M.x3.x7.M3__ x3/x7/M3__
*.iopin VDD
*.iopin VSS
*.ipin UP
*.ipin DN
*.opin VCTRL
.model sky130_fd_pr__nfet_01v8 nmos
.model sky130_fd_pr__pfet_01v8 pmos
.subckt top VDD VSS UP DN VCTRL
M.x3.x1.M3__ DN1 x3/net3 VSS VSS sky130_fd_pr__nfet_01v8 l=1.4 w=1.2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.x7.M1__ x3/net5 DN VDD VDD sky130_fd_pr__pfet_01v8 l=1.4 w=2.4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.x6.M3__ DNB x3/net4 VSS VSS sky130_fd_pr__nfet_01v8 l=1.4 w=1.2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.x4.M5_ x3/net2 DN x3/x4/net1 VDD sky130_fd_pr__pfet_01v8 l=0.2 w=4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.x2.M3__ x3/net3 x3/net1 VSS VSS sky130_fd_pr__nfet_01v8 l=1.4 w=1.2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
C1 VCTRL VSS 20p m=1
M.x1.M5 CP UP VCTRL VSS sky130_fd_pr__nfet_01v8 l=1 w=0.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x1.M2 x1/net1 UP VDD VDD sky130_fd_pr__pfet_01v8 l=0.2 w=4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M10 CP UP VDD VDD sky130_fd_pr__pfet_01v8 l=1 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.x5.M1__ x3/net4 x3/net2 VDD VDD sky130_fd_pr__pfet_01v8 l=1.4 w=2.4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.x3.M2_ x3/x3/net1 x3/net5 VDD VDD sky130_fd_pr__pfet_01v8 l=0.2 w=4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.x3.M3_ x3/net1 DNB VSS VSS sky130_fd_pr__nfet_01v8 l=0.2 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.x3.M5_ x3/net1 DNB x3/x3/net1 VDD sky130_fd_pr__pfet_01v8 l=0.2 w=4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
C2 CP net1 150f m=1
M.x1.M4 x1/net1 UP VSS VSS sky130_fd_pr__nfet_01v8 l=0.2 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.x3.M1_ x3/net1 x3/net5 VSS VSS sky130_fd_pr__nfet_01v8 l=0.2 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.x5.M3__ x3/net4 x3/net2 VSS VSS sky130_fd_pr__nfet_01v8 l=1.4 w=1.2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.x2.M1__ x3/net3 x3/net1 VDD VDD sky130_fd_pr__pfet_01v8 l=1.4 w=2.4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M1 net1 DNB VSS VSS sky130_fd_pr__nfet_01v8 l=1 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.x6.M1__ DNB x3/net4 VDD VDD sky130_fd_pr__pfet_01v8 l=1.4 w=2.4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.x4.M3_ x3/net2 DN VSS VSS sky130_fd_pr__nfet_01v8 l=0.2 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x2.M2 x2/net1 DN1 VDD VDD sky130_fd_pr__pfet_01v8 l=0.2 w=4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x1.M3 CP x1/net1 VCTRL VDD sky130_fd_pr__pfet_01v8 l=1 w=0.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.x1.M1__ DN1 x3/net3 VDD VDD sky130_fd_pr__pfet_01v8 l=1.4 w=2.4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.x4.M2_ x3/x4/net1 DN1 VDD VDD sky130_fd_pr__pfet_01v8 l=0.2 w=4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x2.M3 net1 x2/net1 VCTRL VDD sky130_fd_pr__pfet_01v8 l=1 w=0.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x2.M5 net1 DN1 VCTRL VSS sky130_fd_pr__nfet_01v8 l=1 w=0.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.x7.M3__ x3/net5 DN VSS VSS sky130_fd_pr__nfet_01v8 l=1.4 w=1.2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x2.M4 x2/net1 DN1 VSS VSS sky130_fd_pr__nfet_01v8 l=0.2 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x3.x4.M1_ x3/net2 DN1 VSS VSS sky130_fd_pr__nfet_01v8 l=0.2 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
.ends top
.end
