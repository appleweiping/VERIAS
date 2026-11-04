* top
*n2s:version 1
*.iopin avdd
*.ipin pbias
*.ipin pcasc
*.iopin vcasc
*.ipin enb
*.iopin avss
*.iopin itail
.model sky130_fd_pr__pfet_g5v0d10v5 pmos
.subckt top avdd pbias pcasc vcasc enb avss itail
M14 net1 pbias avdd avdd sky130_fd_pr__pfet_g5v0d10v5 l=1 w=3 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M18 vcasc pcasc net1 avdd sky130_fd_pr__pfet_g5v0d10v5 l=1 w=3 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
D1 avss enb sky130_fd_pr__diode_pw2nd_05v5 area=2.025e11 pj=4e6
M13 itail enb vcasc avdd sky130_fd_pr__pfet_g5v0d10v5 l=1 w=3 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
.ends top
.end
