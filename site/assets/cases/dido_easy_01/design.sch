v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 270 120 270 130 {lab=VDD}
N 120 120 120 130 {lab=VDD}
N 190 360 190 370 {lab=VSS}
N 70 240 80 240 {lab=VIN+}
N 310 240 320 240 {lab=VIN-}
N 120 200 120 210 {lab=OUT1}
N 120 190 120 200 {lab=OUT1}
N 70 200 120 200 {lab=OUT1}
N 270 200 270 210 {lab=OUT2}
N 270 190 270 200 {lab=OUT2}
N 270 200 320 200 {lab=OUT2}
N 190 290 190 300 {lab=TAIL}
N 190 280 190 290 {lab=TAIL}
N 120 280 190 280 {lab=TAIL}
N 120 270 120 280 {lab=TAIL}
N 190 290 270 290 {lab=TAIL}
N 270 270 270 290 {lab=TAIL}
N 110 120 120 120 {lab=VDD}
N 120 120 200 120 {lab=VDD}
N 200 120 270 120 {lab=VDD}
N 270 120 280 120 {lab=VDD}
C {n2s_iopin.sym} 70 200 0 0 {name=n2s_p1 lab=OUT1}
C {n2s_iopin.sym} 320 200 0 1 {name=n2s_p2 lab=OUT2}
C {n2s_iopin.sym} 70 240 0 0 {name=n2s_p3 lab=VIN+}
C {n2s_iopin.sym} 320 240 0 1 {name=n2s_p4 lab=VIN-}
C {n2s_iopin.sym} 40 120 0 0 {name=n2s_p5 lab=VDD}
C {n2s_iopin.sym} 40 150 0 0 {name=n2s_p6 lab=VSS}
C {n2s_isrc.sym} 170 300 0 0 {name=I1 disp=I1 value=""}
C {n2s_npn.sym} 310 210 0 1 {name=Q1 disp=Q1 model=npn}
C {n2s_res_v.sym} 280 130 0 1 {name=R1 disp=R1 value=""}
C {n2s_res_v.sym} 110 130 0 0 {name=R2 disp=R2 value=""}
C {n2s_npn.sym} 80 210 0 0 {name=Q2 disp=Q2 model=npn}
C {n2s_gnd.sym} 190 370 0 0 {name=n2s_g7 lab=VSS}
C {n2s_vdd.sym} 200 120 0 0 {name=n2s_v8 lab=VDD}
