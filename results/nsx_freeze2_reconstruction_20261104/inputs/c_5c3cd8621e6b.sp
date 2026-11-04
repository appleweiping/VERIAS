* top
*n2s:version 1
*.iopin avdd
*.opin vbreg
*.ipin xin
*.iopin avss
.model sky130_fd_pr__cap_mim_m3_1 c
.model sky130_fd_pr__nfet_g5v0d10v5 nmos
.model sky130_fd_pr__pfet_g5v0d10v5 pmos
.model sky130_fd_pr__res_xhigh_po_0p35 r
.subckt top avdd vbreg xin avss
M8 vbreg vg2 vrb avss sky130_fd_pr__nfet_g5v0d10v5 l=2 w=4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=4 m=4
C3 avss vg2 sky130_fd_pr__cap_mim_m3_1 w=18 l=18 mf=4 m=4
M3 net1 net1 avss avss sky130_fd_pr__nfet_g5v0d10v5 l=8 w=0.42 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M6 vg1 vbreg avdd avdd sky130_fd_pr__pfet_g5v0d10v5 l=2 w=4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
RD1 avss avss sky130_fd_pr__res_xhigh_po_0p35 l=82 mult=2 m=2 n2s_b=avss
M4 net3 icnode net1 avss sky130_fd_pr__nfet_g5v0d10v5 l=8 w=0.42 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M5 vbreg icnode net3 avss sky130_fd_pr__nfet_g5v0d10v5 l=8 w=0.42 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
C2 avdd icnode sky130_fd_pr__cap_mim_m3_1 w=20 l=20 mf=1 m=1
C1 vg1 xin sky130_fd_pr__cap_mim_m3_1 w=22 l=22 mf=5 m=5
MD2 vbreg vg1 vbreg avss sky130_fd_pr__nfet_g5v0d10v5 l=2 w=4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M7 icnode vg2 avss avss sky130_fd_pr__nfet_g5v0d10v5 l=1 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
MD1 avdd vbreg avdd avdd sky130_fd_pr__pfet_g5v0d10v5 l=2 w=4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=4 m=4
R2 vg2 vg1 sky130_fd_pr__res_xhigh_po_0p35 l=1968 mult=1 m=1 n2s_b=avss
MD3 avss avss avss avss sky130_fd_pr__nfet_g5v0d10v5 l=2 w=4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=4 m=4
R3 avss vrb sky130_fd_pr__res_xhigh_po_0p35 l=150 mult=1 m=1 n2s_b=avss
MD4 net2 vbreg net2 avdd sky130_fd_pr__pfet_g5v0d10v5 l=2 w=4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M2 vbreg vbreg avdd avdd sky130_fd_pr__pfet_g5v0d10v5 l=2 w=4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
RD2 avss avss sky130_fd_pr__res_xhigh_po_0p35 l=75 mult=2 m=2 n2s_b=avss
M1 vg1 vg1 avss avss sky130_fd_pr__nfet_g5v0d10v5 l=2 w=4 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
.ends top
.end
