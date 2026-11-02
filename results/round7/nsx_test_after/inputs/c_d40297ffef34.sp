* top
*n2s:version 1
*.iopin VDD
*.ipin di_tg_ctrl
*.iopin VSS
*.iopin v_b
*.iopin v_a
*.ipin di_tg_ctrl_n
.model sky130_fd_pr__nfet_01v8 nmos
.model sky130_fd_pr__pfet_01v8 pmos
.subckt top VDD di_tg_ctrl VSS v_b v_a di_tg_ctrl_n
Mdummy4 v_b di_tg_ctrl_n v_b VSS sky130_fd_pr__nfet_01v8 l=0.15 w=4.0 nf=4 ad=expr('int((4+1)/2)*4.0/4*0.29') as=expr('int((4+2)/2)*4.0/4*0.29') pd=expr('2*int((4+1)/2)*(4.0/4+0.29)') ps=expr('2*int((4+2)/2)*(4.0/4+0.29)') nrd=expr('0.29/4.0') nrs=expr('0.29/4.0') sa=0 sb=0 sd=0 mult=1 m=1
M1 v_a di_tg_ctrl v_b VSS sky130_fd_pr__nfet_01v8 l=0.15 w=19.0 nf=19 ad=expr('int((19+1)/2)*19.0/19*0.29') as=expr('int((19+2)/2)*19.0/19*0.29') pd=expr('2*int((19+1)/2)*(19.0/19+0.29)') ps=expr('2*int((19+2)/2)*(19.0/19+0.29)') nrd=expr('0.29/19.0') nrs=expr('0.29/19.0') sa=0 sb=0 sd=0 mult=1 m=1
Mdummy3 v_b di_tg_ctrl v_b VDD sky130_fd_pr__pfet_01v8 l=0.15 w=12.0 nf=4 ad=expr('int((4+1)/2)*12.0/4*0.29') as=expr('int((4+2)/2)*12.0/4*0.29') pd=expr('2*int((4+1)/2)*(12.0/4+0.29)') ps=expr('2*int((4+2)/2)*(12.0/4+0.29)') nrd=expr('0.29/12.0') nrs=expr('0.29/12.0') sa=0 sb=0 sd=0 mult=1 m=1
Mdummy2 v_a di_tg_ctrl_n v_a VSS sky130_fd_pr__nfet_01v8 l=0.15 w=4.0 nf=4 ad=expr('int((4+1)/2)*4.0/4*0.29') as=expr('int((4+2)/2)*4.0/4*0.29') pd=expr('2*int((4+1)/2)*(4.0/4+0.29)') ps=expr('2*int((4+2)/2)*(4.0/4+0.29)') nrd=expr('0.29/4.0') nrs=expr('0.29/4.0') sa=0 sb=0 sd=0 mult=1 m=1
M2 v_a di_tg_ctrl_n v_b VDD sky130_fd_pr__pfet_01v8 l=0.15 w=57.0 nf=19 ad=expr('int((19+1)/2)*57.0/19*0.29') as=expr('int((19+2)/2)*57.0/19*0.29') pd=expr('2*int((19+1)/2)*(57.0/19+0.29)') ps=expr('2*int((19+2)/2)*(57.0/19+0.29)') nrd=expr('0.29/57.0') nrs=expr('0.29/57.0') sa=0 sb=0 sd=0 mult=1 m=1
Mdummy1 v_a di_tg_ctrl v_a VDD sky130_fd_pr__pfet_01v8 l=0.15 w=12.0 nf=4 ad=expr('int((4+1)/2)*12.0/4*0.29') as=expr('int((4+2)/2)*12.0/4*0.29') pd=expr('2*int((4+1)/2)*(12.0/4+0.29)') ps=expr('2*int((4+2)/2)*(12.0/4+0.29)') nrd=expr('0.29/12.0') nrs=expr('0.29/12.0') sa=0 sb=0 sd=0 mult=1 m=1
.ends top
.end
