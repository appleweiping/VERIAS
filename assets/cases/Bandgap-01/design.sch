v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 120 380 120 390 {lab=VSS}
N 1340 720 1340 730 {lab=VSS}
N 1040 600 1040 610 {lab=VSS}
N 630 600 630 610 {lab=VSS}
N 920 600 920 610 {lab=VSS}
N 340 380 340 390 {lab=VSS}
N 750 600 750 610 {lab=VSS}
N 860 600 860 610 {lab=VSS}
N 1280 690 1280 700 {lab=VSS}
N 1280 690 1300 690 {lab=VSS}
N 570 570 590 570 {lab=VSS}
N 570 570 570 580 {lab=VSS}
N 280 350 280 360 {lab=VSS}
N 280 350 300 350 {lab=VSS}
N 630 380 630 540 {lab=net31}
N 1340 500 1340 660 {lab=net40}
N 1340 150 1340 300 {lab=Vref}
N 1340 300 1340 320 {lab=Vref}
N 1340 300 1390 300 {lab=Vref}
N 630 240 630 320 {lab=net27}
N 630 150 630 240 {lab=net27}
N 530 240 630 240 {lab=net27}
N 750 310 750 320 {lab=net29}
N 800 350 820 350 {lab=net29}
N 790 350 800 350 {lab=net29}
N 750 150 750 310 {lab=net29}
N 750 310 800 310 {lab=net29}
N 800 310 800 350 {lab=net29}
N 750 380 750 530 {lab=net39}
N 750 530 750 540 {lab=net39}
N 800 530 800 570 {lab=net39}
N 750 530 800 530 {lab=net39}
N 790 570 800 570 {lab=net39}
N 800 570 820 570 {lab=net39}
N 120 310 120 320 {lab=net32}
N 70 310 120 310 {lab=net32}
N 70 310 70 350 {lab=net32}
N 70 350 80 350 {lab=net32}
N 120 160 120 310 {lab=net32}
N 120 160 160 160 {lab=net32}
N 160 120 160 160 {lab=net32}
N 160 120 180 120 {lab=net32}
N 120 150 120 160 {lab=net32}
N 1220 150 1220 390 {lab=net37}
N 1220 390 1340 390 {lab=net37}
N 1340 380 1340 390 {lab=net37}
N 1340 390 1340 440 {lab=net37}
N 860 380 860 530 {lab=net38}
N 920 530 920 540 {lab=net38}
N 980 570 1000 570 {lab=net38}
N 980 530 980 570 {lab=net38}
N 920 530 980 530 {lab=net38}
N 860 530 860 540 {lab=net38}
N 860 530 920 530 {lab=net38}
N 340 220 340 320 {lab=net26}
N 340 220 410 220 {lab=net26}
N 410 220 470 220 {lab=net26}
N 410 150 410 220 {lab=net26}
N 340 200 340 220 {lab=net26}
N 220 200 340 200 {lab=net26}
N 220 150 220 200 {lab=net26}
N 1110 150 1110 160 {lab=net35}
N 1040 160 1040 540 {lab=net35}
N 1040 160 1110 160 {lab=net35}
N 1160 120 1180 120 {lab=net35}
N 1110 160 1160 160 {lab=net35}
N 1160 120 1160 160 {lab=net35}
N 1150 120 1160 120 {lab=net35}
N 530 220 540 220 {lab=net28}
N 540 120 540 220 {lab=net28}
N 450 120 540 120 {lab=net28}
N 540 120 580 120 {lab=net28}
N 700 70 700 120 {lab=net28}
N 700 120 710 120 {lab=net28}
N 700 70 1390 70 {lab=net28}
N 1390 70 1390 120 {lab=net28}
N 1380 120 1390 120 {lab=net28}
N 580 70 700 70 {lab=net28}
N 580 70 580 120 {lab=net28}
N 580 120 590 120 {lab=net28}
N 860 80 860 320 {lab=net30}
N 1220 80 1220 90 {lab=net30}
N 1220 80 1340 80 {lab=net30}
N 1340 80 1340 90 {lab=net30}
N 1110 80 1220 80 {lab=net30}
N 860 80 1110 80 {lab=net30}
N 750 80 860 80 {lab=net30}
N 220 80 410 80 {lab=net30}
N 410 80 410 90 {lab=net30}
N 410 80 630 80 {lab=net30}
N 750 80 750 90 {lab=net30}
N 220 80 220 90 {lab=net30}
N 120 70 120 90 {lab=net30}
N 120 70 220 70 {lab=net30}
N 220 70 220 80 {lab=net30}
N 630 80 750 80 {lab=net30}
N 630 80 630 90 {lab=net30}
N 1110 80 1110 90 {lab=net30}
C {n2s_iopin.sym} 1390 300 0 1 {name=n2s_p1 lab=Vref}
C {n2s_iopin.sym} 40 70 0 0 {name=n2s_p2 lab=VSS}
C {n2s_sub3.sym} 530 200 0 1 {name=XU1 disp=XU1 model=opamp}
C {n2s_pmos3.sym} 710 90 0 0 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_res_v.sym} 620 380 2 1 {name=Rptat disp=Rptat value=""}
C {n2s_pmos3.sym} 450 90 0 1 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 180 90 0 0 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 80 320 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 1180 90 0 0 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_res_v.sym} 110 90 0 0 {name=Rs disp=Rs value=""}
C {n2s_res_v.sym} 1330 320 0 0 {name=R1 disp=R1 value=""}
C {n2s_pmos3.sym} 1380 90 0 1 {name=M8 disp=M8 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 590 90 0 0 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_npn.sym} 820 320 0 0 {name=Q6 disp=Q6 model=npn}
C {n2s_npn.sym} 1000 540 0 0 {name=Q7 disp=Q7 model=npn}
C {n2s_pnp.sym} 590 540 0 0 {name=Q2 disp=Q2 model=pnp}
C {n2s_npn.sym} 790 320 0 1 {name=Q5 disp=Q5 model=npn}
C {n2s_res_v.sym} 910 540 0 0 {name=Rctat disp=Rctat value=""}
C {n2s_pnp.sym} 300 320 0 0 {name=Q1 disp=Q1 model=pnp}
C {n2s_pmos3.sym} 1150 90 0 1 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_npn.sym} 790 540 0 1 {name=Q3 disp=Q3 model=npn}
C {n2s_res_v.sym} 1330 440 0 0 {name=R2 disp=R2 value=""}
C {n2s_npn.sym} 820 540 0 0 {name=Q4 disp=Q4 model=npn}
C {n2s_pnp.sym} 1300 660 0 0 {name=Q8 disp=Q8 model=pnp}
C {n2s_gnd.sym} 120 390 0 0 {name=n2s_g3 lab=VSS}
C {n2s_gnd.sym} 1040 610 0 0 {name=n2s_g4 lab=VSS}
C {n2s_gnd.sym} 630 610 0 0 {name=n2s_g5 lab=VSS}
C {n2s_gnd.sym} 570 580 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 920 610 0 0 {name=n2s_g7 lab=VSS}
C {n2s_gnd.sym} 340 390 0 0 {name=n2s_g8 lab=VSS}
C {n2s_gnd.sym} 280 360 0 0 {name=n2s_g9 lab=VSS}
C {n2s_gnd.sym} 750 610 0 0 {name=n2s_g10 lab=VSS}
C {n2s_gnd.sym} 860 610 0 0 {name=n2s_g11 lab=VSS}
C {n2s_gnd.sym} 1340 730 0 0 {name=n2s_g12 lab=VSS}
C {n2s_gnd.sym} 1280 700 0 0 {name=n2s_g13 lab=VSS}
