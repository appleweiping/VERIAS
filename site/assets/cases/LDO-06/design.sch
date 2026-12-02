v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 630 90 630 100 {lab=VDD}
N 790 90 790 100 {lab=VDD}
N 1100 90 1100 100 {lab=VDD}
N 510 90 510 100 {lab=VDD}
N 940 90 940 100 {lab=VDD}
N 470 260 470 270 {lab=VSS}
N 270 260 270 270 {lab=VSS}
N 1160 470 1160 480 {lab=VSS}
N 1230 470 1230 480 {lab=VSS}
N 940 260 940 270 {lab=VSS}
N 830 260 830 270 {lab=VSS}
N 630 260 630 270 {lab=VSS}
N 360 260 360 270 {lab=VSS}
N 580 230 590 230 {lab=Vref}
N 830 190 880 190 {lab=net131}
N 880 190 880 230 {lab=net131}
N 790 190 830 190 {lab=net131}
N 790 160 790 190 {lab=net131}
N 830 190 830 200 {lab=net131}
N 870 230 880 230 {lab=net131}
N 880 230 900 230 {lab=net131}
N 940 160 940 190 {lab=net133}
N 1000 190 1000 200 {lab=net133}
N 940 190 940 200 {lab=net133}
N 1000 130 1060 130 {lab=net133}
N 1000 130 1000 190 {lab=net133}
N 940 190 1000 190 {lab=net133}
N 690 190 690 200 {lab=net135}
N 630 190 630 200 {lab=net135}
N 690 130 690 190 {lab=net135}
N 690 130 750 130 {lab=net135}
N 630 190 690 190 {lab=net135}
N 630 160 630 190 {lab=net135}
N 500 90 510 90 {lab=VDD}
N 510 90 630 90 {lab=VDD}
N 630 90 790 90 {lab=VDD}
N 790 90 800 90 {lab=VDD}
N 800 90 940 90 {lab=VDD}
N 940 90 1100 90 {lab=VDD}
N 1100 90 1110 90 {lab=VDD}
N 1150 480 1160 480 {lab=VSS}
N 1160 480 1200 480 {lab=VSS}
N 1200 480 1230 480 {lab=VSS}
N 1230 480 1240 480 {lab=VSS}
N 190 310 190 330 {lab=Vout}
N 190 310 690 310 {lab=Vout}
N 690 260 690 310 {lab=Vout}
N 690 310 1000 310 {lab=Vout}
N 1000 260 1000 270 {lab=Vout}
N 1000 270 1000 310 {lab=Vout}
N 1000 270 1100 270 {lab=Vout}
N 1100 160 1100 270 {lab=Vout}
N 1100 270 1160 270 {lab=Vout}
N 1160 270 1160 400 {lab=Vout}
N 1160 400 1160 410 {lab=Vout}
N 1160 400 1230 400 {lab=Vout}
N 1230 400 1230 410 {lab=Vout}
N 1230 400 1250 400 {lab=Vout}
N 470 170 470 200 {lab=net128}
N 470 170 510 170 {lab=net128}
N 510 160 510 170 {lab=net128}
N 510 170 560 170 {lab=net128}
N 550 130 560 130 {lab=net128}
N 560 130 560 170 {lab=net128}
N 560 130 590 130 {lab=net128}
N 560 170 900 170 {lab=net128}
N 900 130 900 170 {lab=net128}
N 190 260 230 260 {lab=net130}
N 230 190 230 260 {lab=net130}
N 230 190 270 190 {lab=net130}
N 270 190 270 200 {lab=net130}
N 270 190 360 190 {lab=net130}
N 360 190 360 200 {lab=net130}
N 360 190 410 190 {lab=net130}
N 400 230 410 230 {lab=net130}
N 410 190 410 230 {lab=net130}
N 410 230 430 230 {lab=net130}
N 170 200 170 390 {lab=net143}
N 170 200 190 200 {lab=net143}
N 170 390 190 390 {lab=net143}
C {n2s_iopin.sym} 1250 400 0 1 {name=n2s_p1 lab=Vout}
C {n2s_iopin.sym} 580 230 0 0 {name=n2s_p2 lab=Vref}
C {n2s_iopin.sym} 140 90 0 0 {name=n2s_p3 lab=VDD}
C {n2s_iopin.sym} 140 120 0 0 {name=n2s_p4 lab=VSS}
C {n2s_nmos3.sym} 430 200 0 0 {name=M1 disp=M1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 900 200 0 0 {name=M6 disp=M6 model=nmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 870 200 0 1 {name=M5 disp=M5 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 750 100 0 0 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 1060 100 0 0 {name=MPASS disp=MPASS model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 590 200 0 0 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 550 100 0 1 {name=M3 disp=M3 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 900 100 0 0 {name=M8 disp=M8 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 400 200 0 1 {name=MREG disp=MREG model=nmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 590 100 0 0 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_res_v.sym} 260 200 0 0 {name=RREG disp=RREG value=""}
C {n2s_cap_v.sym} 1150 410 0 0 {name=CL disp=CL value=""}
C {n2s_res_v.sym} 1220 410 0 0 {name=RL disp=RL value=""}
C {n2s_res_v.sym} 180 390 2 1 {name=R1 disp=R1 value=""}
C {n2s_res_v.sym} 180 260 2 1 {name=R2 disp=R2 value=""}
C {n2s_cap_v.sym} 990 200 0 0 {name=CM2 disp=CM2 value=""}
C {n2s_cap_v.sym} 680 200 0 0 {name=CM1 disp=CM1 value=""}
C {n2s_gnd.sym} 470 270 0 0 {name=n2s_g5 lab=VSS}
C {n2s_gnd.sym} 940 270 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 830 270 0 0 {name=n2s_g7 lab=VSS}
C {n2s_gnd.sym} 630 270 0 0 {name=n2s_g8 lab=VSS}
C {n2s_gnd.sym} 360 270 0 0 {name=n2s_g9 lab=VSS}
C {n2s_gnd.sym} 270 270 0 0 {name=n2s_g10 lab=VSS}
C {n2s_vdd.sym} 800 90 0 0 {name=n2s_v11 lab=VDD}
C {n2s_gnd.sym} 1200 480 0 0 {name=n2s_g12 lab=VSS}
