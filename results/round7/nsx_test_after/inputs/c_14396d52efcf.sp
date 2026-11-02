* top
*n2s:version 1
*.ipin vdd_hi
*.opin out_p
*.opin out_n
*.ipin vdd_lo
*.ipin in_p
*.ipin in_n
*.ipin vss_lo
.model sky130_fd_pr__nfet_01v8 nmos
.model sky130_fd_pr__nfet_05v0_nvt nmos
.model sky130_fd_pr__pfet_g5v0d10v5 pmos
.subckt top vdd_hi out_p out_n vdd_lo in_p in_n vss_lo
M6 casc2 in_n vss_lo vss_lo sky130_fd_pr__nfet_01v8 l=0.15 w=20 nf=10 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M3 out_n out_p vdd_hi vdd_hi sky130_fd_pr__pfet_g5v0d10v5 l=0.5 w=10 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M5 out_n vdd_lo casc1 vss_lo sky130_fd_pr__nfet_05v0_nvt l=0.9 w=50 nf=5 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M1 casc1 in_p vss_lo vss_lo sky130_fd_pr__nfet_01v8 l=0.15 w=20 nf=10 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M2 out_p out_n vdd_hi vdd_hi sky130_fd_pr__pfet_g5v0d10v5 l=0.5 w=10 nf=1 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
M4 out_p vdd_lo casc2 vss_lo sky130_fd_pr__nfet_05v0_nvt l=0.9 w=50 nf=5 ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
.ends top
.end
