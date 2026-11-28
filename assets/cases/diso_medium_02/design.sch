v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 160 60 580 60 {lab=VDD}
N 200 60 200 80 {lab=VDD}
N 200 80 200 110 {lab=VDD}
N 340 60 340 80 {lab=VDD}
N 340 80 340 110 {lab=VDD}
N 440 60 440 80 {lab=VDD}
N 440 80 440 110 {lab=VDD}
N 580 60 580 80 {lab=VDD}
N 580 80 580 110 {lab=VDD}
N 240 110 300 110 {lab=A}
N 380 110 400 110 {lab=A}
N 200 140 200 180 {lab=A}
N 200 180 200 210 {lab=A}
N 240 110 240 160 {lab=A}
N 200 160 240 160 {lab=A}
N 170 160 200 160 {lab=A}
N 170 160 170 280 {lab=A}
N 170 280 200 280 {lab=A}
N 200 280 200 300 {lab=A}
N 340 140 340 210 {lab=BIAS}
N 340 210 340 230 {lab=BIAS}
N 240 210 340 210 {lab=BIAS}
N 340 210 400 210 {lab=BIAS}
N 440 140 440 180 {lab=B}
N 440 180 440 210 {lab=B}
N 440 160 470 160 {lab=B}
N 470 160 470 280 {lab=B}
N 440 280 470 280 {lab=B}
N 440 280 440 300 {lab=B}
N 470 110 470 160 {lab=B}
N 470 110 540 110 {lab=B}
N 200 330 200 360 {lab=TAIL}
N 440 330 440 360 {lab=TAIL}
N 200 360 200 370 {lab=TAIL}
N 200 370 440 370 {lab=TAIL}
N 440 360 440 370 {lab=TAIL}
N 320 370 320 380 {lab=TAIL}
N 200 240 200 260 {lab=VSS}
N 440 240 440 260 {lab=VSS}
N 340 290 340 310 {lab=VSS}
N 320 440 320 450 {lab=VSS}
N 270 450 320 450 {lab=VSS}
N 580 140 640 140 {lab=OUT}
N 600 140 600 490 {lab=OUT}
N 120 490 600 490 {lab=OUT}
N 120 330 120 490 {lab=OUT}
N 120 330 160 330 {lab=OUT}
N 480 330 520 330 {lab=IN}
C {n2s_iopin.sym} 160 60 0 0 {name=n2s_p1 lab=VDD}
C {n2s_iopin.sym} 270 450 0 0 {name=n2s_p2 lab=VSS}
C {n2s_opin.sym} 640 140 0 1 {name=n2s_p3 lab=OUT}
C {n2s_ipin.sym} 520 330 0 1 {name=n2s_p4 lab=IN}
C {n2s_iopin.sym} 100 450 0 0 {name=n2s_p5 lab=GND}
C {n2s_pmos4.sym} 240 80 0 1 {name=M13 disp=M13 model=pmos}
C {n2s_pmos4.sym} 300 80 0 0 {name=M7 disp=M7 model=pmos}
C {n2s_pmos4.sym} 400 80 0 0 {name=M4 disp=M4 model=pmos}
C {n2s_pmos4.sym} 540 80 0 0 {name=M1_2 disp=M1_2 model=pmos}
C {n2s_pmos4.sym} 240 180 0 1 {name=M5 disp=M5 model=pmos}
C {n2s_isrc.sym} 320 230 0 0 {name=IBIAS disp=IBIAS value=""}
C {n2s_pmos4.sym} 400 180 0 0 {name=M6 disp=M6 model=pmos}
C {n2s_nmos4.sym} 160 300 0 0 {name=M2 disp=M2 model=nmos}
C {n2s_nmos4.sym} 480 300 0 1 {name=M1_1 disp=M1_1 model=nmos}
C {n2s_isrc.sym} 300 380 0 0 {name=ITAIL disp=ITAIL value=""}
C {n2s_vdd.sym} 360 60 0 0 {name=n2s_v6 lab=VDD}
C {n2s_lab_pin.sym} 270 110 0 0 {name=n2s_l7 lab=A}
C {n2s_lab_pin.sym} 380 110 0 1 {name=n2s_l8 lab=A}
C {n2s_gnd.sym} 200 260 0 0 {name=n2s_g9 lab=VSS}
C {n2s_gnd.sym} 440 260 0 0 {name=n2s_g10 lab=VSS}
C {n2s_gnd.sym} 340 310 0 0 {name=n2s_g11 lab=VSS}
C {n2s_gnd.sym} 320 450 0 0 {name=n2s_g12 lab=VSS}
