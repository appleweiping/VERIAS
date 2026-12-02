v {xschem version=3.4.4 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
N 260 110 260 120 {lab=VDD}
N 110 110 110 120 {lab=VDD}
N 180 360 180 370 {lab=VSS}
N 60 240 70 240 {lab=VIN+}
N 300 240 310 240 {lab=VIN-}
N 260 200 260 210 {lab=OUT2}
N 260 180 260 200 {lab=OUT2}
N 260 200 310 200 {lab=OUT2}
N 180 290 180 300 {lab=TAIL}
N 180 280 180 290 {lab=TAIL}
N 110 280 180 280 {lab=TAIL}
N 110 270 110 280 {lab=TAIL}
N 180 290 260 290 {lab=TAIL}
N 260 270 260 290 {lab=TAIL}
N 110 180 110 190 {lab=OUT1}
N 110 190 110 210 {lab=OUT1}
N 110 190 280 190 {lab=OUT1}
N 280 170 280 190 {lab=OUT1}
N 280 170 310 170 {lab=OUT1}
N 100 110 110 110 {lab=VDD}
N 110 110 180 110 {lab=VDD}
N 180 110 260 110 {lab=VDD}
N 260 110 270 110 {lab=VDD}
C {n2s_iopin.sym} 310 170 0 1 {name=n2s_p1 lab=OUT1}
C {n2s_iopin.sym} 310 200 0 1 {name=n2s_p2 lab=OUT2}
C {n2s_iopin.sym} 60 240 0 0 {name=n2s_p3 lab=VIN+}
C {n2s_iopin.sym} 310 240 0 1 {name=n2s_p4 lab=VIN-}
C {n2s_iopin.sym} 30 110 0 0 {name=n2s_p5 lab=VDD}
C {n2s_iopin.sym} 30 140 0 0 {name=n2s_p6 lab=VSS}
C {n2s_isrc.sym} 160 300 0 0 {name=I1 disp=I1 value=""}
C {n2s_npn.sym} 300 210 0 1 {name=Q1 disp=Q1 model=npn}
C {n2s_res_v.sym} 270 120 0 1 {name=R1 disp=R1 value=""}
C {n2s_res_v.sym} 100 120 0 0 {name=R2 disp=R2 value=""}
C {n2s_npn.sym} 70 210 0 0 {name=Q2 disp=Q2 model=npn}
C {n2s_gnd.sym} 180 370 0 0 {name=n2s_g7 lab=VSS}
C {n2s_vdd.sym} 180 110 0 0 {name=n2s_v8 lab=VDD}
