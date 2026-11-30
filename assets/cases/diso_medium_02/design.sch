v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 180 80 180 90 {lab=VDD}
N 420 80 420 90 {lab=VDD}
N 300 80 300 90 {lab=VDD}
N 520 80 520 90 {lab=VDD}
N 180 400 180 410 {lab=VSS}
N 300 400 300 410 {lab=VSS}
N 420 270 420 280 {lab=VSS}
N 180 270 180 280 {lab=VSS}
N 50 240 60 240 {lab=IN}
N 520 150 520 190 {lab=OUT}
N 520 190 570 190 {lab=OUT}
N 570 190 570 240 {lab=OUT}
N 570 240 580 240 {lab=OUT}
N 560 240 570 240 {lab=OUT}
N 180 330 180 340 {lab=BIAS}
N 180 330 230 330 {lab=BIAS}
N 230 240 230 330 {lab=BIAS}
N 230 240 300 240 {lab=BIAS}
N 300 150 300 240 {lab=BIAS}
N 300 240 380 240 {lab=BIAS}
N 220 240 230 240 {lab=BIAS}
N 220 120 240 120 {lab=A}
N 240 160 240 170 {lab=A}
N 240 170 370 170 {lab=A}
N 240 120 240 160 {lab=A}
N 180 160 240 160 {lab=A}
N 240 120 260 120 {lab=A}
N 370 120 380 120 {lab=A}
N 370 120 370 170 {lab=A}
N 370 170 430 170 {lab=A}
N 430 170 430 200 {lab=A}
N 430 200 520 200 {lab=A}
N 520 200 520 210 {lab=A}
N 180 160 180 210 {lab=A}
N 180 150 180 160 {lab=A}
N 460 120 480 120 {lab=B}
N 460 120 460 160 {lab=B}
N 420 160 460 160 {lab=B}
N 420 150 420 160 {lab=B}
N 100 200 100 210 {lab=B}
N 100 200 420 200 {lab=B}
N 420 200 420 210 {lab=B}
N 420 160 420 200 {lab=B}
N 300 330 300 340 {lab=TAIL}
N 300 320 300 330 {lab=TAIL}
N 100 320 300 320 {lab=TAIL}
N 100 270 100 320 {lab=TAIL}
N 300 330 520 330 {lab=TAIL}
N 520 270 520 330 {lab=TAIL}
N 170 80 180 80 {lab=VDD}
N 180 80 300 80 {lab=VDD}
N 300 80 350 80 {lab=VDD}
N 350 80 420 80 {lab=VDD}
N 420 80 520 80 {lab=VDD}
N 520 80 530 80 {lab=VDD}
N 170 410 180 410 {lab=VSS}
N 180 410 240 410 {lab=VSS}
N 240 410 300 410 {lab=VSS}
N 300 410 310 410 {lab=VSS}
C {n2s_iopin.sym} 50 240 0 0 {name=n2s_p1 lab=IN}
C {n2s_iopin.sym} 580 240 0 1 {name=n2s_p2 lab=OUT}
C {n2s_iopin.sym} 20 80 0 0 {name=n2s_p3 lab=VDD}
C {n2s_iopin.sym} 20 110 0 0 {name=n2s_p4 lab=VSS}
C {n2s_iopin.sym} 20 140 0 0 {name=n2s_p5 lab=GND}
C {n2s_nmos3.sym} 560 210 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_isrc.sym} 160 340 0 0 {name=IBIAS disp=IBIAS value=""}
C {n2s_pmos3.sym} 220 90 0 1 {name=M13 disp=M13 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 60 210 0 0 {name=M1_1 disp=M1_1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_isrc.sym} 280 340 0 0 {name=ITAIL disp=ITAIL value=""}
C {n2s_pmos3.sym} 380 90 0 0 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 380 210 0 0 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 260 90 0 0 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 480 90 0 0 {name=M1_2 disp=M1_2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 220 210 0 1 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 420 280 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 180 280 0 0 {name=n2s_g7 lab=VSS}
C {n2s_vdd.sym} 350 80 0 0 {name=n2s_v8 lab=VDD}
C {n2s_gnd.sym} 240 410 0 0 {name=n2s_g9 lab=VSS}
