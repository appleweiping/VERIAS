* top
*n2s:version 1
*.ipin clk
*.opin VOUT
*.ipin VAPWR
*.ipin VGND
.model sky130_fd_pr__cap_mim_m3_1 c
.model sky130_fd_pr__nfet_g5v0d10v5 nmos
.model sky130_fd_pr__pfet_g5v0d10v5 pmos
.subckt top clk VOUT VAPWR VGND
M4 clka clkina VGND VGND sky130_fd_pr__nfet_g5v0d10v5 l=1 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M8 clkina clkinb VGND VGND sky130_fd_pr__nfet_g5v0d10v5 l=1 w=0.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M7 clkb clkinb VAPWR VAPWR sky130_fd_pr__pfet_g5v0d10v5 l=1 w=1.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M1 clkina clkinb VAPWR VAPWR sky130_fd_pr__pfet_g5v0d10v5 l=1 w=0.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M5 clka clkina VAPWR VAPWR sky130_fd_pr__pfet_g5v0d10v5 l=1 w=1.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M11 VOUT VOUT stage2 VOUT sky130_fd_pr__nfet_g5v0d10v5 l=0.5 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
C1 clka stage1 sky130_fd_pr__cap_mim_m3_1 w=25 l=25 mf=1 m=1
C2 clkb stage2 sky130_fd_pr__cap_mim_m3_1 w=25 l=25 mf=1 m=1
M6 clkb clkinb VGND VGND sky130_fd_pr__nfet_g5v0d10v5 l=1 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M9 stage1 stage1 VGND stage1 sky130_fd_pr__nfet_g5v0d10v5 l=0.5 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M3 stage2 stage2 stage1 stage2 sky130_fd_pr__nfet_g5v0d10v5 l=0.5 w=1 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
C3 VOUT VGND sky130_fd_pr__cap_mim_m3_1 w=30 l=25 mf=1 m=1
M10 clkinb clk VGND VGND sky130_fd_pr__nfet_g5v0d10v5 l=1 w=0.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M2 clkinb clk VAPWR VAPWR sky130_fd_pr__pfet_g5v0d10v5 l=1 w=0.5 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
.ends top
.end
