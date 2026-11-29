v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 200 90 200 100 {lab=VDD}
N 420 90 420 100 {lab=VDD}
N 320 90 320 100 {lab=VDD}
N 570 90 570 100 {lab=VDD}
N 320 340 320 350 {lab=VSS}
N 320 520 320 530 {lab=VSS}
N 420 260 420 270 {lab=VSS}
N 200 260 200 270 {lab=VSS}
N 510 390 580 390 {lab=IN}
N 320 230 320 280 {lab=BIAS}
N 320 220 320 230 {lab=BIAS}
N 320 230 380 230 {lab=BIAS}
N 240 230 310 230 {lab=BIAS}
N 310 220 310 230 {lab=BIAS}
N 310 220 320 220 {lab=BIAS}
N 320 160 320 220 {lab=BIAS}
N 420 190 450 190 {lab=B}
N 450 190 450 230 {lab=B}
N 420 230 450 230 {lab=B}
N 420 170 420 190 {lab=B}
N 420 190 420 200 {lab=B}
N 470 130 470 360 {lab=B}
N 470 130 530 130 {lab=B}
N 450 130 470 130 {lab=B}
N 450 130 450 170 {lab=B}
N 420 170 450 170 {lab=B}
N 420 160 420 170 {lab=B}
N 460 390 470 390 {lab=TAIL}
N 460 390 460 430 {lab=TAIL}
N 460 430 470 430 {lab=TAIL}
N 470 420 470 430 {lab=TAIL}
N 320 450 320 460 {lab=TAIL}
N 160 450 320 450 {lab=TAIL}
N 160 430 160 450 {lab=TAIL}
N 320 440 320 450 {lab=TAIL}
N 320 440 470 440 {lab=TAIL}
N 470 430 470 440 {lab=TAIL}
N 160 430 170 430 {lab=TAIL}
N 170 390 170 430 {lab=TAIL}
N 160 390 170 390 {lab=TAIL}
N 160 420 160 430 {lab=TAIL}
N 240 130 250 130 {lab=A}
N 180 190 180 230 {lab=A}
N 180 190 200 190 {lab=A}
N 180 230 200 230 {lab=A}
N 160 230 180 230 {lab=A}
N 160 230 160 360 {lab=A}
N 200 190 200 200 {lab=A}
N 200 170 200 190 {lab=A}
N 250 130 270 130 {lab=A}
N 250 130 250 170 {lab=A}
N 200 170 250 170 {lab=A}
N 350 130 380 130 {lab=A}
N 350 50 350 130 {lab=A}
N 270 50 350 50 {lab=A}
N 270 50 270 130 {lab=A}
N 200 160 200 170 {lab=A}
N 270 130 280 130 {lab=A}
N 110 390 120 390 {lab=OUT}
N 110 40 110 390 {lab=OUT}
N 110 40 600 40 {lab=OUT}
N 600 40 600 170 {lab=OUT}
N 570 170 600 170 {lab=OUT}
N 570 160 570 170 {lab=OUT}
N 600 170 610 170 {lab=OUT}
C {n2s_iopin.sym} 580 390 0 1 {name=n2s_p1 lab=IN}
C {n2s_iopin.sym} 610 170 0 1 {name=n2s_p2 lab=OUT}
C {n2s_iopin.sym} 80 40 0 0 {name=n2s_p3 lab=VDD}
C {n2s_iopin.sym} 80 70 0 0 {name=n2s_p4 lab=VSS}
C {n2s_iopin.sym} 80 100 0 0 {name=n2s_p5 lab=GND}
C {n2s_nmos4.sym} 120 360 0 0 {name=M2 disp=M2 model=nmos}
C {n2s_isrc.sym} 300 280 0 0 {name=IBIAS disp=IBIAS value=""}
C {n2s_pmos3.sym} 240 100 0 1 {name=M13 disp=M13 model=pmos body=VDD}
C {n2s_nmos4.sym} 510 360 0 1 {name=M1_1 disp=M1_1 model=nmos}
C {n2s_isrc.sym} 300 460 0 0 {name=ITAIL disp=ITAIL value=""}
C {n2s_pmos3.sym} 380 100 0 0 {name=M4 disp=M4 model=pmos body=VDD}
C {n2s_pmos4.sym} 380 200 0 0 {name=M6 disp=M6 model=pmos}
C {n2s_pmos3.sym} 280 100 0 0 {name=M7 disp=M7 model=pmos body=VDD}
C {n2s_pmos3.sym} 530 100 0 0 {name=M1_2 disp=M1_2 model=pmos body=VDD}
C {n2s_pmos4.sym} 240 200 0 1 {name=M5 disp=M5 model=pmos}
C {n2s_gnd.sym} 320 350 0 0 {name=n2s_g6 lab=VSS}
C {n2s_vdd.sym} 200 90 0 0 {name=n2s_v7 lab=VDD}
C {n2s_gnd.sym} 320 530 0 0 {name=n2s_g8 lab=VSS}
C {n2s_vdd.sym} 420 90 0 0 {name=n2s_v9 lab=VDD}
C {n2s_gnd.sym} 420 270 0 0 {name=n2s_g10 lab=VSS}
C {n2s_vdd.sym} 320 90 0 0 {name=n2s_v11 lab=VDD}
C {n2s_vdd.sym} 570 90 0 0 {name=n2s_v12 lab=VDD}
C {n2s_gnd.sym} 200 270 0 0 {name=n2s_g13 lab=VSS}
