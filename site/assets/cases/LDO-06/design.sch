v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 680 80 680 90 {lab=VDD}
N 760 80 760 90 {lab=VDD}
N 1200 80 1200 90 {lab=VDD}
N 520 80 520 90 {lab=VDD}
N 920 80 920 90 {lab=VDD}
N 520 480 520 490 {lab=VSS}
N 300 620 300 630 {lab=VSS}
N 1320 620 1320 630 {lab=VSS}
N 1320 480 1320 490 {lab=VSS}
N 920 480 920 490 {lab=VSS}
N 760 480 760 490 {lab=VSS}
N 680 480 680 490 {lab=VSS}
N 440 620 440 630 {lab=VSS}
N 1200 370 1200 420 {lab=net143}
N 630 450 630 640 {lab=Vref}
N 630 450 640 450 {lab=Vref}
N 800 450 810 450 {lab=net131}
N 810 450 880 450 {lab=net131}
N 810 410 810 450 {lab=net131}
N 760 410 810 410 {lab=net131}
N 760 410 760 420 {lab=net131}
N 760 150 760 410 {lab=net131}
N 920 240 920 420 {lab=net133}
N 920 150 920 240 {lab=net133}
N 920 240 1020 240 {lab=net133}
N 1020 240 1030 240 {lab=net133}
N 1020 120 1020 240 {lab=net133}
N 1020 120 1160 120 {lab=net133}
N 1200 300 1200 310 {lab=Vout}
N 1290 410 1320 410 {lab=Vout}
N 1290 410 1290 540 {lab=Vout}
N 1290 540 1320 540 {lab=Vout}
N 1320 410 1320 420 {lab=Vout}
N 1320 290 1320 410 {lab=Vout}
N 1200 290 1320 290 {lab=Vout}
N 1090 310 1100 310 {lab=Vout}
N 1090 240 1100 240 {lab=Vout}
N 1100 240 1100 310 {lab=Vout}
N 1320 540 1320 560 {lab=Vout}
N 1200 290 1200 300 {lab=Vout}
N 1200 150 1200 290 {lab=Vout}
N 1100 310 1180 310 {lab=Vout}
N 1180 300 1180 310 {lab=Vout}
N 1180 300 1200 300 {lab=Vout}
N 1320 540 1340 540 {lab=Vout}
N 800 120 810 120 {lab=net135}
N 810 120 810 170 {lab=net135}
N 680 170 680 420 {lab=net135}
N 810 310 1030 310 {lab=net135}
N 810 170 810 310 {lab=net135}
N 680 150 680 170 {lab=net135}
N 680 170 810 170 {lab=net135}
N 960 120 970 120 {lab=net128}
N 970 120 970 180 {lab=net128}
N 520 180 970 180 {lab=net128}
N 560 120 570 120 {lab=net128}
N 520 160 520 180 {lab=net128}
N 520 160 570 160 {lab=net128}
N 570 120 570 160 {lab=net128}
N 520 150 520 160 {lab=net128}
N 520 180 520 420 {lab=net128}
N 570 120 640 120 {lab=net128}
N 440 540 570 540 {lab=net130}
N 440 540 440 560 {lab=net130}
N 390 540 440 540 {lab=net130}
N 390 540 390 550 {lab=net130}
N 1200 480 1200 540 {lab=net130}
N 570 540 1200 540 {lab=net130}
N 300 550 300 560 {lab=net130}
N 300 550 390 550 {lab=net130}
N 570 450 570 540 {lab=net130}
N 560 450 570 450 {lab=net130}
N 390 550 390 590 {lab=net130}
N 390 590 400 590 {lab=net130}
N 510 80 520 80 {lab=VDD}
N 520 80 680 80 {lab=VDD}
N 680 80 760 80 {lab=VDD}
N 760 80 860 80 {lab=VDD}
N 860 80 920 80 {lab=VDD}
N 920 80 1200 80 {lab=VDD}
N 1200 80 1210 80 {lab=VDD}
C {n2s_iopin.sym} 1340 540 0 1 {name=n2s_p1 lab=Vout}
C {n2s_iopin.sym} 630 640 0 0 {name=n2s_p2 lab=Vref}
C {n2s_iopin.sym} 260 80 0 0 {name=n2s_p3 lab=VDD}
C {n2s_iopin.sym} 260 110 0 0 {name=n2s_p4 lab=VSS}
C {n2s_nmos3.sym} 560 420 0 1 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 880 420 0 0 {name=M6 disp=M6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 800 420 0 1 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 800 90 0 1 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 1160 90 0 0 {name=MPASS disp=MPASS model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 640 420 0 0 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 560 90 0 1 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 960 90 0 1 {name=M8 disp=M8 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 400 560 0 0 {name=MREG disp=MREG model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 640 90 0 0 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_res_v.sym} 290 560 0 0 {name=RREG disp=RREG value=""}
C {n2s_cap_v.sym} 1310 560 0 0 {name=CL disp=CL value=""}
C {n2s_res_v.sym} 1310 420 0 0 {name=RL disp=RL value=""}
C {n2s_res_v.sym} 1190 370 2 1 {name=R1 disp=R1 value=""}
C {n2s_res_v.sym} 1190 480 2 1 {name=R2 disp=R2 value=""}
C {n2s_cap_h.sym} 1030 230 0 0 {name=CM2 disp=CM2 value=""}
C {n2s_cap_h.sym} 1030 300 0 0 {name=CM1 disp=CM1 value=""}
C {n2s_gnd.sym} 520 490 0 0 {name=n2s_g5 lab=VSS}
C {n2s_gnd.sym} 920 490 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 760 490 0 0 {name=n2s_g7 lab=VSS}
C {n2s_gnd.sym} 680 490 0 0 {name=n2s_g8 lab=VSS}
C {n2s_gnd.sym} 440 630 0 0 {name=n2s_g9 lab=VSS}
C {n2s_gnd.sym} 300 630 0 0 {name=n2s_g10 lab=VSS}
C {n2s_gnd.sym} 1320 630 0 0 {name=n2s_g11 lab=VSS}
C {n2s_gnd.sym} 1320 490 0 0 {name=n2s_g12 lab=VSS}
C {n2s_vdd.sym} 860 80 0 0 {name=n2s_v13 lab=VDD}
