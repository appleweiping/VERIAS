* top
*n2s:version 1
*.iopin D
*.iopin G
*.iopin B
*.iopin S
.model sg13_lv_pmos pmos
.subckt top D G B S
M4 net6 G net7 B sg13_lv_pmos w=W_P l=L_P/8 ng=NG_P m=M_P
M8 net3 G net1 B sg13_lv_pmos w=W_P l=L_P/8 ng=NG_P m=M_P
M6 D G net6 B sg13_lv_pmos w=W_P l=L_P/8 ng=NG_P m=M_P
M7 net2 G net3 B sg13_lv_pmos w=W_P l=L_P/8 ng=NG_P m=M_P
M2 net5 G net2 B sg13_lv_pmos w=W_P l=L_P/8 ng=NG_P m=M_P
M3 net1 G S B sg13_lv_pmos w=W_P l=L_P/8 ng=NG_P m=M_P
M5 net4 G net5 B sg13_lv_pmos w=W_P l=L_P/8 ng=NG_P m=M_P
M1 net7 G net4 B sg13_lv_pmos w=W_P l=L_P/8 ng=NG_P m=M_P
.ends top
.end
