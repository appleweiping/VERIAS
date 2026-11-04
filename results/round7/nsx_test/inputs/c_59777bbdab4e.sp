* top
*n2s:version 1
*.iopin VGND
*.iopin VAPWR
*.iopin mod
*.iopin pin
.model sky130_fd_pr__nfet_g5v0d10v5 nmos
.model sky130_fd_pr__pfet_g5v0d10v5 pmos
.subckt top VGND VAPWR mod pin
C2 pin VGND 1p m=1
M4 net3 VAPWR mod VGND sky130_fd_pr__nfet_g5v0d10v5 l=0.5 w=60 nf=12 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
R3 net3 net2 50 m=1
M2 net3 VGND mod VAPWR sky130_fd_pr__pfet_g5v0d10v5 l=0.5 w=100 nf=20 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M3 net3 VAPWR VGND VAPWR sky130_fd_pr__pfet_g5v0d10v5 l=0.5 w=100 nf=20 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=15 m=15
R2 net1 pin 1 m=1
C3 net3 VGND 250f m=1
L7 net2 net1 1n m=1
C4 mod VGND 250f m=1
C5 net2 VGND 2p m=1
M1 net3 VGND VGND VGND sky130_fd_pr__nfet_g5v0d10v5 l=0.5 w=60 nf=12 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=15 m=15
.ends top
.end
