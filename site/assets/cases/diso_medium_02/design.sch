v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 490 90 490 100 {lab=VDD}
N 290 90 290 100 {lab=VDD}
N 170 90 170 100 {lab=VDD}
N 610 90 610 100 {lab=VDD}
N 610 380 620 380 {lab=OUT}
N 610 160 610 380 {lab=OUT}
N 530 380 610 380 {lab=OUT}
N 170 200 170 350 {lab=BIAS}
N 170 160 170 200 {lab=BIAS}
N 170 200 340 200 {lab=BIAS}
N 340 200 340 250 {lab=BIAS}
N 340 250 450 250 {lab=BIAS}
N 330 250 340 250 {lab=BIAS}
N 160 90 170 90 {lab=VDD}
N 170 90 290 90 {lab=VDD}
N 290 90 390 90 {lab=VDD}
N 390 90 490 90 {lab=VDD}
N 490 90 610 90 {lab=VDD}
N 610 90 620 90 {lab=VDD}
N 170 410 170 510 {lab=VSS}
N 170 510 280 510 {lab=VSS}
N 280 510 390 510 {lab=VSS}
N 290 280 290 290 {lab=VSS}
N 390 500 390 510 {lab=VSS}
N 490 280 490 290 {lab=VSS}
N 210 130 250 130 {lab=A}
N 250 130 450 130 {lab=A}
N 450 130 450 170 {lab=A}
N 450 170 490 170 {lab=A}
N 490 160 490 170 {lab=A}
N 490 170 490 210 {lab=A}
N 490 210 490 220 {lab=A}
N 490 210 520 210 {lab=A}
N 490 350 520 350 {lab=A}
N 520 210 520 350 {lab=A}
N 260 210 260 350 {lab=B}
N 260 210 290 210 {lab=B}
N 260 350 290 350 {lab=B}
N 290 160 290 190 {lab=B}
N 290 190 290 210 {lab=B}
N 290 190 560 190 {lab=B}
N 290 210 290 220 {lab=B}
N 560 130 560 190 {lab=B}
N 560 130 570 130 {lab=B}
N 290 410 290 430 {lab=TAIL}
N 290 430 390 430 {lab=TAIL}
N 390 430 390 440 {lab=TAIL}
N 390 430 490 430 {lab=TAIL}
N 490 410 490 430 {lab=TAIL}
N 230 380 250 380 {lab=IN}
C {n2s_iopin.sym} 230 380 0 0 {name=n2s_p1 lab=IN}
C {n2s_iopin.sym} 620 380 0 1 {name=n2s_p2 lab=OUT}
C {n2s_iopin.sym} 110 90 0 0 {name=n2s_p3 lab=GND}
C {n2s_iopin.sym} 380 50 0 0 {name=n2s_p4 lab=VDD}
C {n2s_iopin.sym} 380 550 0 0 {name=n2s_p5 lab=VSS}
C {n2s_nmos3.sym} 530 350 0 1 {name=M2 disp=M2 model=nmos format="@name @pinlist @@s @model"}
C {n2s_isrc.sym} 150 350 0 0 {name=IBIAS disp=IBIAS value=""}
C {n2s_pmos3.sym} 450 100 0 0 {name=M13 disp=M13 model=pmos format="@name @pinlist @@s @model"}
C {n2s_nmos3.sym} 250 350 0 0 {name=M1_1 disp=M1_1 model=nmos format="@name @pinlist @@s @model"}
C {n2s_isrc.sym} 370 440 0 0 {name=ITAIL disp=ITAIL value=""}
C {n2s_pmos3.sym} 250 100 0 0 {name=M4 disp=M4 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 330 220 0 1 {name=M6 disp=M6 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 210 100 0 1 {name=M7 disp=M7 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 570 100 0 0 {name=M1_2 disp=M1_2 model=pmos format="@name @pinlist @@s @model"}
C {n2s_pmos3.sym} 450 220 0 0 {name=M5 disp=M5 model=pmos format="@name @pinlist @@s @model"}
C {n2s_gnd.sym} 290 290 0 0 {name=n2s_g6 lab=VSS}
C {n2s_gnd.sym} 490 290 0 0 {name=n2s_g7 lab=VSS}
C {n2s_vdd.sym} 390 90 0 0 {name=n2s_v8 lab=VDD}
C {n2s_gnd.sym} 280 510 0 0 {name=n2s_g9 lab=VSS}
