* top
*n2s:version 1
*.iopin VDD
*.opin IBIAS1
*.opin IBIAS2
*.opin VREF
*.iopin VSS
.model sky130_fd_pr__nfet_01v8 nmos
.model sky130_fd_pr__res_xhigh_po_0p69 r
.subckt top VDD IBIAS1 IBIAS2 VREF VSS
R11 net2 net3 sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
R2 net4 net5 sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
R5 VSS VSS sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
R22 net2 net1 sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
R20 net7 net6 sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
R4 net14 net15 sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
R8 VREF net1 sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
R12 net12 net11 sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
R3 net14 net13 sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
M1 IBIAS2 VREF VSS VSS sky130_fd_pr__nfet_01v8 l=2 w=3 nf=4 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=2 m=2
R18 net12 net13 sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
R14 net19 VDD sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
R1 net10 net11 sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
R21 net9 net8 sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
R19 net19 net18 sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
R7 net15 net16 sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
R13 net7 net8 sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
M2 VREF VREF VSS VSS sky130_fd_pr__nfet_01v8 l=2 w=3 nf=4 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=2 m=2
R17 net5 net6 sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
R6 net17 net16 sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
R15 net17 net18 sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
R16 net9 net10 sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
R9 net4 net3 sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
M3 IBIAS1 VREF VSS VSS sky130_fd_pr__nfet_01v8 l=2 w=3 nf=4 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=2 m=2
R10 VSS VSS sky130_fd_pr__res_xhigh_po_0p69 l=6.9 mult=1 m=1 n2s_b=VSS
.ends top
.end
