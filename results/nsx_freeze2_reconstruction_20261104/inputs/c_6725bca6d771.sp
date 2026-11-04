* top
*n2s:version 1
*.iopin avdd
*.iopin offb
*.iopin Vpb
*.iopin onb
*.iopin Vpc
*.iopin Iout
.model sky130_fd_pr__pfet_g5v0d10v5 pmos
.subckt top avdd offb Vpb onb Vpc Iout
Vbulk avdd well 0
Mon Vpc onb vsw avdd sky130_fd_pr__pfet_g5v0d10v5 l={lon} w={won} nf={nfon} ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
Moff vsw offb avdd avdd sky130_fd_pr__pfet_g5v0d10v5 l={loff} w={woff} nf={nfoff} ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
Msrc vd Vpb avdd avdd sky130_fd_pr__pfet_g5v0d10v5 l={l} w={w} nf={nf} ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
Mcasc Iout vsw vd well sky130_fd_pr__pfet_g5v0d10v5 l={lc} w={wc} nf={nfc} ad='int((nf+1)/2)*W/nf*0.29' as='int((nf+2)/2)*W/nf*0.29' pd='2*int((nf+1)/2)*(W/nf+0.29)' ps='2*int((nf+2)/2)*(W/nf+0.29)' nrd='0.29/W' nrs='0.29/W' sa=0 sb=0 sd=0 mult=1 m=1
.ends top
.end
