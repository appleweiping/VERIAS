* top
*n2s:version 1
*.iopin itail
*.ipin ena
*.iopin vcasc
*.ipin nbias
*.iopin avss
.model sky130_fd_pr__nfet_05v0_nvt nmos
.model sky130_fd_pr__nfet_g5v0d10v5 nmos
.subckt top itail ena vcasc nbias avss
M3 net1 nbias avss avss sky130_fd_pr__nfet_g5v0d10v5 l=1 w=3 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M12 itail ena vcasc avss sky130_fd_pr__nfet_g5v0d10v5 l=1 w=3 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M6 vcasc nbias net1 avss sky130_fd_pr__nfet_05v0_nvt l=1 w=3 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
D1 avss ena sky130_fd_pr__diode_pw2nd_05v5 area=2.025e11 pj=4e6
.ends top
.end
