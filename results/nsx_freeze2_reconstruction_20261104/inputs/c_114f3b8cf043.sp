* top
*n2s:version 1
*.iopin VDD
*.iopin VOUT
*.iopin VINN
*.iopin VINP
*.iopin VBIAS
*.iopin VSS
.model sky130_fd_pr__cap_mim_m3_1 c
.model sky130_fd_pr__nfet_01v8_lvt nmos
.model sky130_fd_pr__nfet_05v0_nvt nmos
.model sky130_fd_pr__nfet_g5v0d10v5 nmos
.model sky130_fd_pr__pfet_01v8_lvt pmos
.model sky130_fd_pr__pfet_g5v0d10v5 pmos
.model sky130_fd_pr__res_high_po_0p69 r
.subckt top VDD VOUT VINN VINP VBIAS VSS
VISink net1 net2 0
VIVDD VDD net6 0
M1 net3 VINP net1 net1 sky130_fd_pr__nfet_01v8_lvt l=0.15 w=7.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M12 net12 net10 VSS VSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=20 m=20
VD1 net5 net8 0
VID2 net11 VOUT 0
M2 net2 net10 VSS VSS sky130_fd_pr__nfet_g5v0d10v5 l=1 w=5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=10 m=10
M3 net4 VINN net1 net1 sky130_fd_pr__nfet_01v8_lvt l=0.15 w=7.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M10 net11 net7 net6 net6 sky130_fd_pr__pfet_g5v0d10v5 l=0.5 w=10 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=10 m=10
M6 net9 VINP net3 net3 sky130_fd_pr__nfet_05v0_nvt l=2 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=25 m=25
VID3 VOUT net12 0
M8 net8 VINN net4 net4 sky130_fd_pr__nfet_05v0_nvt l=2 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=25 m=25
VID1 net7 net9 0
C1 net7 net13 sky130_fd_pr__cap_mim_m3_1 w=10 l=10 mf=15 m=15
R2 net13 VOUT sky130_fd_pr__res_high_po_0p69 l=41 mult=1 m=1 n2s_b=VSS
M5 net5 net5 net6 net6 sky130_fd_pr__pfet_01v8_lvt l=5 w=20 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=2 m=2
VIBIAS VBIAS net10 0
M7 net7 net5 net6 net6 sky130_fd_pr__pfet_01v8_lvt l=5 w=20 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=2 m=2
.ends top
.end
