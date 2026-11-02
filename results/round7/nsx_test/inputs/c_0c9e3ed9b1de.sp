* top
*n2s:version 1
*.iopin vdd
*.iopin vss
*.iopin ibias_curr
*.iopin ibias_bg
.model sky130_fd_pr__nfet_01v8_lvt nmos
.model sky130_fd_pr__pfet_01v8_lvt pmos
.model sky130_fd_pr__pnp_05v5_W0p68L0p68 pnp
.subckt top vdd vss ibias_curr ibias_bg
M8 vbn vb vdd vdd sky130_fd_pr__pfet_01v8_lvt l=1 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=4 m=4
Q1 vss vss vbe sky130_fd_pr__pnp_05v5_W0p68L0p68 m=1
M4 vbn vbn vbe vss sky130_fd_pr__nfet_01v8_lvt l=1 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=8 m=8
vibg net1 ibias_bg 0
M6 net1 vb vdd vdd sky130_fd_pr__pfet_01v8_lvt l=1 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=2 m=2
viamp net2 ibias_curr 0
M1 vb vbn vres vss sky130_fd_pr__nfet_01v8_lvt l=1 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=32 m=32
M10 net2 vb vdd vdd sky130_fd_pr__pfet_01v8_lvt l=1 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=2 m=2
M7 vb vb vdd vdd sky130_fd_pr__pfet_01v8_lvt l=1 w=2 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=8 m=8
r0 vres vss 500k m=1
.ends top
.end
