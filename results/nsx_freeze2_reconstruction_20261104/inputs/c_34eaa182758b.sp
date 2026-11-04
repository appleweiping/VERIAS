* top
*n2s:version 1
*n2s:map inst M.x1.M1 x1/M1
*n2s:map inst M.x1.M2 x1/M2
*n2s:map inst M.x1.M3 x1/M3
*n2s:map inst M.x1.M4 x1/M4
*n2s:map inst M.x1.M5 x1/M5
*n2s:map inst M.x1.M6 x1/M6
*n2s:map inst M.x1.M7 x1/M7
*n2s:map inst M.x1.M8 x1/M8
*n2s:map inst M.x1.M9 x1/M9
*n2s:map inst M.x2.M1_ x2/M1_
*n2s:map inst M.x2.M2_ x2/M2_
*n2s:map inst M.x2.M3_ x2/M3_
.model sky130_fd_pr__nfet_01v8 nmos
.model sky130_fd_pr__pfet_01v8 pmos
.subckt top 
M.x1.M5 x1/net3 net2 net1 net1 sky130_fd_pr__pfet_01v8 l=0.5 w=3 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x2.M1_ x2/net1 net7 net6 net6 sky130_fd_pr__pfet_01v8 l=0.5 w=3 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x1.M7 x1/net2 x1/net2 net5 net5 sky130_fd_pr__nfet_01v8 l=0.5 w=5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x1.M4 net4 net4 net1 net1 sky130_fd_pr__pfet_01v8 l=6 w=4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x2.M2_ x2/net2 net8 x2/net1 net6 sky130_fd_pr__pfet_01v8 l=0.5 w=6 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x1.M8 net4 x1/net2 net5 net5 sky130_fd_pr__nfet_01v8 l=0.5 w=3.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x2.M3_ net10 net9 x2/net2 net6 sky130_fd_pr__pfet_01v8 l=0.5 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x1.M1 net3 net3 net1 net1 sky130_fd_pr__pfet_01v8 l=0.5 w=6 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x1.M2 x1/net1 net3 net1 net1 sky130_fd_pr__pfet_01v8 l=0.5 w=6 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x1.M6 net2 net4 x1/net3 net1 sky130_fd_pr__pfet_01v8 l=0.5 w=6 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x1.M3 x1/net2 x1/net2 x1/net1 net1 sky130_fd_pr__pfet_01v8 l=0.5 w=4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M.x1.M9 net2 x1/net2 net5 net5 sky130_fd_pr__nfet_01v8 l=0.5 w=3.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
.ends top
.end
