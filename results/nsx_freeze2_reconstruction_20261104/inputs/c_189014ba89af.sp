* top
*n2s:version 1
*.ipin VSS
*.iopin R1
*.iopin R2
*.ipin D0
*.ipin D1
*.ipin D2
*.ipin D3
*.ipin D4
*.ipin VDD
.model sky130_fd_pr__nfet_g5v0d10v5 nmos
.model sky130_fd_pr__res_high_po_0p69 r
.subckt top VSS R1 R2 D0 D1 D2 D3 D4 VDD
R3 net2 R2 sky130_fd_pr__res_high_po_0p69 l=12.22 mult=16 m=16 n2s_b=VSS
M9 net7 VDD net6 VSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=4.77 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M11 net12 D1 net5 VSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=9.74 nf=2 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
Vmeas2 R1 net8 0
M10 net8 D0 net1 VSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=4.77 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M7 net9 D2 net4 VSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=18.60 nf=4 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
Vmeas5 R1 net12 0
Vmeas R1 net7 0
R5 net3 R2 sky130_fd_pr__res_high_po_0p69 l=12.22 mult=8 m=8 n2s_b=VSS
Vmeas4 R1 net11 0
M6 net11 D4 net2 VSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=61.60 nf=14 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
Vmeas1 R1 net10 0
R4 net4 R2 sky130_fd_pr__res_high_po_0p69 l=12.22 mult=4 m=4 n2s_b=VSS
R6 net6 R2 sky130_fd_pr__res_high_po_0p69 l=12.22 mult=1 m=1 n2s_b=VSS
M8 net10 D3 net3 VSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=35.04 nf=8 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
R1 net5 R2 sky130_fd_pr__res_high_po_0p69 l=12.22 mult=2 m=2 n2s_b=VSS
Vmeas3 R1 net9 0
R2 net1 R2 sky130_fd_pr__res_high_po_0p69 l=12.22 mult=1 m=1 n2s_b=VSS
.ends top
.end
