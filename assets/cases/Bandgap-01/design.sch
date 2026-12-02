v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 500 490 500 550 {lab=net31}
N 1160 490 1160 550 {lab=net40}
N 1160 190 1180 190 {lab=Vref}
N 1160 150 1160 190 {lab=Vref}
N 1160 190 1160 210 {lab=Vref}
N 620 150 620 200 {lab=net29}
N 620 200 670 200 {lab=net29}
N 670 200 670 240 {lab=net29}
N 620 200 620 210 {lab=net29}
N 670 240 700 240 {lab=net29}
N 660 240 670 240 {lab=net29}
N 390 360 500 360 {lab=net27}
N 500 360 500 430 {lab=net27}
N 500 150 500 360 {lab=net27}
N 620 540 620 550 {lab=net39}
N 620 540 670 540 {lab=net39}
N 670 540 670 580 {lab=net39}
N 620 270 620 540 {lab=net39}
N 660 580 670 580 {lab=net39}
N 670 580 700 580 {lab=net39}
N 1040 150 1040 280 {lab=net37}
N 1040 280 1160 280 {lab=net37}
N 1160 270 1160 280 {lab=net37}
N 1160 280 1160 430 {lab=net37}
N 970 120 1000 120 {lab=net35}
N 920 150 920 160 {lab=net35}
N 920 160 920 550 {lab=net35}
N 920 160 970 160 {lab=net35}
N 970 120 970 160 {lab=net35}
N 960 120 970 120 {lab=net35}
N 780 420 780 580 {lab=net38}
N 780 580 880 580 {lab=net38}
N 780 420 810 420 {lab=net38}
N 810 420 810 430 {lab=net38}
N 740 420 780 420 {lab=net38}
N 740 420 740 550 {lab=net38}
N 740 270 740 420 {lab=net38}
N 620 80 620 90 {lab=net30}
N 920 80 920 90 {lab=net30}
N 920 80 1040 80 {lab=net30}
N 740 80 920 80 {lab=net30}
N 270 80 500 80 {lab=net30}
N 500 80 500 90 {lab=net30}
N 500 80 620 80 {lab=net30}
N 130 200 130 210 {lab=net30}
N 130 200 240 200 {lab=net30}
N 1160 80 1160 90 {lab=net30}
N 1040 80 1160 80 {lab=net30}
N 740 80 740 210 {lab=net30}
N 620 80 740 80 {lab=net30}
N 240 80 270 80 {lab=net30}
N 240 80 240 200 {lab=net30}
N 270 80 270 90 {lab=net30}
N 1040 80 1040 90 {lab=net30}
N 270 200 270 210 {lab=net30}
N 240 200 270 200 {lab=net30}
N 130 610 130 620 {lab=VSS}
N 130 620 210 620 {lab=VSS}
N 210 580 210 620 {lab=VSS}
N 210 580 230 580 {lab=VSS}
N 210 620 270 620 {lab=VSS}
N 270 610 270 620 {lab=VSS}
N 270 620 440 620 {lab=VSS}
N 440 580 440 620 {lab=VSS}
N 440 580 460 580 {lab=VSS}
N 440 620 500 620 {lab=VSS}
N 500 610 500 620 {lab=VSS}
N 500 620 620 620 {lab=VSS}
N 620 610 620 620 {lab=VSS}
N 620 620 660 620 {lab=VSS}
N 660 620 740 620 {lab=VSS}
N 740 610 740 620 {lab=VSS}
N 740 620 920 620 {lab=VSS}
N 810 490 810 500 {lab=VSS}
N 920 610 920 620 {lab=VSS}
N 920 620 1100 620 {lab=VSS}
N 1100 580 1100 620 {lab=VSS}
N 1100 580 1120 580 {lab=VSS}
N 1100 620 1160 620 {lab=VSS}
N 1160 610 1160 620 {lab=VSS}
N 270 150 290 150 {lab=net26}
N 270 270 270 280 {lab=net26}
N 270 280 270 340 {lab=net26}
N 270 280 290 280 {lab=net26}
N 270 340 270 550 {lab=net26}
N 270 340 330 340 {lab=net26}
N 290 150 290 280 {lab=net26}
N 310 120 400 120 {lab=net28}
N 390 340 400 340 {lab=net28}
N 400 120 400 340 {lab=net28}
N 400 120 460 120 {lab=net28}
N 460 120 570 120 {lab=net28}
N 570 70 570 120 {lab=net28}
N 570 70 1120 70 {lab=net28}
N 570 120 580 120 {lab=net28}
N 1120 70 1120 120 {lab=net28}
N 90 540 90 580 {lab=net32}
N 90 540 130 540 {lab=net32}
N 130 270 130 280 {lab=net32}
N 130 280 130 540 {lab=net32}
N 130 280 230 280 {lab=net32}
N 130 540 130 550 {lab=net32}
N 230 240 230 280 {lab=net32}
C {n2s_iopin.sym} 1180 190 0 1 {name=n2s_p1 lab=Vref}
C {n2s_iopin.sym} 50 70 0 0 {name=n2s_p2 lab=VSS}
C {n2s_sub3.sym} 390 320 0 1 {name=XU1 disp=XU1 model=opamp}
C {n2s_pmos3.sym} 580 90 0 0 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_res_v.sym} 490 490 2 1 {name=Rptat disp=Rptat value=""}
C {n2s_pmos3.sym} 310 90 0 1 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 230 210 0 0 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 90 550 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 1000 90 0 0 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_res_v.sym} 120 210 0 0 {name=Rs disp=Rs value=""}
C {n2s_res_v.sym} 1150 210 0 0 {name=R1 disp=R1 value=""}
C {n2s_pmos3.sym} 1120 90 0 0 {name=M8 disp=M8 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 460 90 0 0 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_npn.sym} 700 210 0 0 {name=Q6 disp=Q6 model=npn}
C {n2s_npn.sym} 880 550 0 0 {name=Q7 disp=Q7 model=npn}
C {n2s_pnp.sym} 460 550 0 0 {name=Q2 disp=Q2 model=pnp}
C {n2s_npn.sym} 660 210 0 1 {name=Q5 disp=Q5 model=npn}
C {n2s_res_v.sym} 800 430 0 0 {name=Rctat disp=Rctat value=""}
C {n2s_pnp.sym} 230 550 0 0 {name=Q1 disp=Q1 model=pnp}
C {n2s_pmos3.sym} 960 90 0 1 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_npn.sym} 660 550 0 1 {name=Q3 disp=Q3 model=npn}
C {n2s_res_v.sym} 1150 430 0 0 {name=R2 disp=R2 value=""}
C {n2s_npn.sym} 700 550 0 0 {name=Q4 disp=Q4 model=npn}
C {n2s_pnp.sym} 1120 550 0 0 {name=Q8 disp=Q8 model=pnp}
C {n2s_gnd.sym} 810 500 0 0 {name=n2s_g3 lab=VSS}
C {n2s_gnd.sym} 660 620 0 0 {name=n2s_g4 lab=VSS}
