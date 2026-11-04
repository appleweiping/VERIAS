* top
*n2s:version 1
*.ipin VDD
*.ipin VSS
*.ipin V1
*.ipin V2
*.opin VOUT
.model sky130_fd_pr__cap_mim_m3_1 c
.model sky130_fd_pr__nfet_g5v0d10v5 nmos
.model sky130_fd_pr__pfet_g5v0d10v5 pmos
.model sky130_fd_pr__res_high_po_0p69 r
.subckt top VDD VSS V1 V2 VOUT
M1 VDD VDD net8 VSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=0.69 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M4 net4 net4 VSS VSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=15.44 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M9 net2 V2 net1 VSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=16.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M5 net7 net4 VSS VSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=19 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
V_iout VOUT net7 0
M8 net2 net2 VDD VDD sky130_fd_pr__pfet_g5v0d10v5 l=1 w=30 nf=2 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
C1 net5 net3 sky130_fd_pr__cap_mim_m3_1 w=6.9 l=6.9 mf=1 m=1
M3 net3 net2 VDD VDD sky130_fd_pr__pfet_g5v0d10v5 l=1 w=30 nf=2 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
V_ibias1 net1 net6 0
M2 net3 V1 net1 VSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=16.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M7 VOUT net3 VDD VDD sky130_fd_pr__pfet_g5v0d10v5 l=1 w=76 nf=4 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M6 net6 net4 VSS VSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=15.44 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
R3 net5 VOUT sky130_fd_pr__res_high_po_0p69 l=3.04 mult=1 m=1 n2s_b=VSS
V_ibias net8 net4 0
.ends top
.end
