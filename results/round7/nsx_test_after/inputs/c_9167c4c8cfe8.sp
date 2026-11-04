* top
*n2s:version 1
*.ipin vdd
*.opin out
*.ipin ena
*.ipin vss
*.ipin inp
*.ipin inm
.model sky130_fd_pr__nfet_03v3_nvt nmos
.model sky130_fd_pr__nfet_g5v0d10v5 nmos
.model sky130_fd_pr__pfet_g5v0d10v5 pmos
.model sky130_fd_pr__res_xhigh_po_0p35 r
.subckt top vdd out ena vss inp inm
D3 vss inp sky130_fd_pr__diode_pw2nd_05v5 area=3.6e11 pj=4e6
M25 vcomn2 nbias vss vss sky130_fd_pr__nfet_g5v0d10v5 l=0.5 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M3 vcomp pbias vdd vdd sky130_fd_pr__pfet_g5v0d10v5 l=0.5 w=2 nf=2 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M24 ndrv net2 vss vss sky130_fd_pr__nfet_g5v0d10v5 l=0.5 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M5 vss net2 net2 vss sky130_fd_pr__nfet_g5v0d10v5 l=0.5 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M9 vdd pbias pbias vdd sky130_fd_pr__pfet_g5v0d10v5 l=0.5 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M27 vdd net3 net3 vdd sky130_fd_pr__pfet_g5v0d10v5 l=0.5 w=2 nf=2 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M11 vcomp inp ndrv vdd sky130_fd_pr__pfet_g5v0d10v5 l=0.5 w=2 nf=2 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M28 net3 inm vcomn2 vss sky130_fd_pr__nfet_03v3_nvt l=0.5 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M2 net2 inm vcomp vdd sky130_fd_pr__pfet_g5v0d10v5 l=0.5 w=2 nf=2 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M10 net4 ena nbias vss sky130_fd_pr__nfet_g5v0d10v5 l=0.5 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M30 pdrv2 net3 vdd vdd sky130_fd_pr__pfet_g5v0d10v5 l=0.5 w=2 nf=2 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M6 out ndrv vss vss sky130_fd_pr__nfet_g5v0d10v5 l=0.5 w=120 nf=120 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M7 pdrv1 net1 vdd vdd sky130_fd_pr__pfet_g5v0d10v5 l=0.5 w=2 nf=2 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M29 vss nbias nbias vss sky130_fd_pr__nfet_g5v0d10v5 l=0.5 w=4 nf=4 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
D1 vss ena sky130_fd_pr__diode_pw2nd_05v5 area=3.6e11 pj=4e6
M26 pbias nbias vss vss sky130_fd_pr__nfet_g5v0d10v5 l=0.5 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M20 vcomn1 nbias vss vss sky130_fd_pr__nfet_g5v0d10v5 l=0.5 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M12 vcomn2 inp pdrv2 vss sky130_fd_pr__nfet_03v3_nvt l=0.5 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M8 vdd net1 net1 vdd sky130_fd_pr__pfet_g5v0d10v5 l=0.5 w=2 nf=2 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
D2 vss inm sky130_fd_pr__diode_pw2nd_05v5 area=3.6e11 pj=4e6
M4 out pdrv1 vdd vdd sky130_fd_pr__pfet_g5v0d10v5 l=0.5 w=200 nf=200 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M1 vcomn1 inp pdrv1 vss sky130_fd_pr__nfet_g5v0d10v5 l=0.5 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M22 vdd pdrv2 out vdd sky130_fd_pr__pfet_g5v0d10v5 l=0.5 w=200 nf=200 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M13 net1 inm vcomn1 vss sky130_fd_pr__nfet_g5v0d10v5 l=0.5 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
R1 net4 vdd sky130_fd_pr__res_xhigh_po_0p35 l=100 mult=1 m=1 n2s_b=vss
.ends top
.end
