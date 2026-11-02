* top
*n2s:version 1
*n2s:map net bias[2]_bias[1]_bias[0] bias[2],bias[1],bias[0]
*.iopin VPWR
*.iopin VGND
*.opin Vbias
*.ipin bias[2]
*.ipin bias[1]
*.ipin bias[0]
.model sky130_fd_pr__nfet_g5v0d10v5 nmos
.model sky130_fd_pr__pfet_01v8 pmos
.model sky130_fd_pr__res_xhigh_po_5p73 r
.subckt top VPWR VGND bias[2]_bias[1]_bias[0] Vbias bias[2] bias[1] bias[0]
Mmirror2 VPWR net1 Vbias Vbias sky130_fd_pr__nfet_g5v0d10v5 l=1 w=10 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
Mmirror net1 net1 VGND VGND sky130_fd_pr__nfet_g5v0d10v5 l=1 w=2.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
R1 VGND Vbias sky130_fd_pr__res_xhigh_po_5p73 l=5.73e1 mult=1 m=1 n2s_b=VGND
M1 net1 bias[2] VPWR VPWR sky130_fd_pr__pfet_01v8 l=1 w=0.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M2 net1 bias[1] VPWR VPWR sky130_fd_pr__pfet_01v8 l=2 w=0.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M4 net1 bias[0] VPWR VPWR sky130_fd_pr__pfet_01v8 l=4 w=0.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M3 net1 VGND VPWR VPWR sky130_fd_pr__pfet_01v8 l=4 w=0.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
.ends top
.end
